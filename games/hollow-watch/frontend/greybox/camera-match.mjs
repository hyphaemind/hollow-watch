import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const LIMIT = 1;
const local = path => fileURLToPath(new URL(path, import.meta.url));

// Markers are far apart in layout v2. Reject ambiguous or missing assignments
// rather than letting a good average hide an occluded/duplicated marker.
export function compareMarkers(browser, blender) {
	const assigned = new Set();
	const rows = browser.map(({ id, x, y }) => {
		let index = -1;
		let distance = Infinity;
		for (const [i, p] of blender.entries()) {
			const delta = Math.hypot(x - p.x, y - p.y);
			if (delta < distance) [index, distance] = [i, delta];
		}
		const ok = index !== -1 && !assigned.has(index) && distance <= LIMIT;
		if (index !== -1) assigned.add(index);
		return { id, browser: [x, y], blender: index === -1 ? null : [blender[index].x, blender[index].y],
			distance: Number.isFinite(distance) ? distance : null, ok };
	});
	return {
		ok: rows.length > 0 && assigned.size === blender.length && rows.every(row => row.ok),
		worst: rows.length && rows.every(row => row.distance !== null) ? Math.max(...rows.map(row => row.distance)) : null,
		rows,
	};
}

async function main() {
	const [blenderExe, out] = process.argv.slice(2);
	if (!blenderExe || !out) throw new Error('Usage: npm run check:camera -- <blender executable> <new evidence directory>');
	const outDir = resolve(out);
	mkdirSync(outDir); // A run may not reuse any render or report from a previous run.
	const layoutPath = local('../../layout/hollow-watch-layout-v2.json');
	const source = readFileSync(layoutPath);
	const layout = JSON.parse(source);
	const layoutSha256 = createHash('sha256').update(source).digest('hex');
	const offline = spawnSync(blenderExe, ['--background', '--factory-startup', '--python-exit-code', '1',
		'--python', local('../../assets/src/camera_match.py'), '--', layoutPath, outDir], { stdio: 'inherit', timeout: 120_000 });
	if (offline.error) throw offline.error;
	if (offline.status !== 0) throw new Error(`Blender render exited ${offline.status ?? offline.signal}`);
	if (!readFileSync(layoutPath).equals(source)) throw new Error('Layout changed during the Blender render; run again');
	const render = JSON.parse(readFileSync(join(outDir, 'camera-match-blender.json'), 'utf8'));

	const [{ chromium }, { createServer }] = await Promise.all([import('playwright-core'), import('vite')]);
	const server = await createServer({
		configFile: false, root: local('./'), cacheDir: join(outDir, '.vite-cache'),
		optimizeDeps: { entries: ['qa/camera-match.html'] },
		server: { host: '127.0.0.1', port: 0, hmr: false },
	});
	let browser;
	try {
		await server.listen();
		const origin = `http://127.0.0.1:${server.httpServer.address().port}`;
		const channel = process.env.HOLLOW_WATCH_BROWSER_CHANNEL || 'msedge';
		browser = await chromium.launch({ channel });
		const report = { blender: render.blender, blenderEngine: render.engine,
			browser: `${channel} ${browser.version()}`, layoutSha256, limitPx: LIMIT, modes: {} };
		for (const mode of ['16x9', '9x16']) {
			const spec = layout[mode];
			const [width, height] = spec.canvas;
			const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
			const errors = [];
			page.on('pageerror', e => errors.push(e.message));
			page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
			const markerPage = await page.goto(`${origin}/qa/camera-match.html`);
			if (!markerPage?.ok()) throw new Error('Failed to load the camera match page');
			await page.waitForFunction(() => typeof window.renderMarkers === 'function', { timeout: 10_000 });
			const raster = await page.evaluate(spec => window.renderMarkers(spec), spec);
			const shot = join(outDir, `three-${mode}.png`);
			await page.locator('canvas').screenshot({ path: shot });
			await page.close();
			const offlineMode = render.modes[mode];
			const expected = Object.keys(spec.cells).length;
			const check = compareMarkers(raster.markers, offlineMode.markers);
			const dimensionsOk = [raster.canvas, offlineMode.canvas].every(([w, h]) => w === width && h === height);
			const ok = check.ok && dimensionsOk && raster.markers.length === expected && !errors.length;
			report.modes[mode] = { ...check, ok, dimensionsOk, errors, raster, expected, offline: offlineMode, shot };
			console.log(`${mode} ${width}x${height}: ${raster.markers.length}/${expected} Three.js markers, ${offlineMode.markers.length}/${expected} Blender markers; worst delta ${check.worst?.toFixed(3) ?? 'n/a'} px; ${ok ? 'PASS' : 'FAIL'}`);
		}
		report.ok = Object.values(report.modes).every(mode => mode.ok);
		const reportPath = join(outDir, 'h1-camera-match.json');
		writeFileSync(reportPath, JSON.stringify(report, null, 2));
		console.log(`H1 ${report.ok ? 'PASS' : 'FAIL'} (${report.browser}); evidence: ${reportPath}`);
		if (!report.ok) process.exitCode = 1;
	} finally {
		try { await browser?.close(); } finally { await server.close(); }
	}
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) await main();
