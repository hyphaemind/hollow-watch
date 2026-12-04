// Complete H1 from the captured actual Blender cameras, without rendering the street.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { compareMarkers } from '../frontend/greybox/camera-match.mjs';

const root = fileURLToPath(new URL('../frontend/greybox/', import.meta.url));
const require = createRequire(join(root, 'package.json'));
const modes = ['16x9', '9x16'];
const ids = new Set(Array.from({ length: 15 }, (_, i) => `c${Math.floor(i / 3)}_r${i % 3}`));
const limitPx = 1; // compareMarkers uses the same threshold.
const outArg = process.argv[2];
if (!outArg) throw new Error('Usage: node tools/h1-08gate.mjs <capture-output-directory>');
const out = resolve(outArg);
const target = join(out, 'h1-08gate.json');
rmSync(target, { force: true });
const report = { status: 'PARTIAL', limitPx, modes: {} };

function inspect(raster, offline, spec) {
	const canvasOk = [raster.canvas, offline.canvas].every(c => c.join('x') === spec.canvas.join('x'));
	const markerIds = new Set(raster.markers.map(m => m.id));
	const absentIds = [...ids].filter(id => !markerIds.has(id));
	const extraIds = [...markerIds].filter(id => !ids.has(id));
	const countsOk = offline.expected === ids.size && offline.markers.length === ids.size
		&& raster.markers.length === ids.size && !absentIds.length && !extraIds.length;
	const border = raster.border || offline.markers.some(m => m.touches_border);
	const check = compareMarkers(raster.markers, offline.markers);
	return { ...check, ok: check.ok && canvasOk && countsOk && !border,
		canvasOk, countsOk, absentIds, extraIds, border };
}

async function capture(page, spec) {
	return page.evaluate(spec => {
		const result = window.renderMarkers(spec);
		const gl = document.querySelector('canvas').getContext('webgl2');
		const [w, h] = result.canvas;
		const edge = (x, y, width, height) => {
			const rgba = new Uint8Array(width * height * 4);
			gl.readPixels(x, y, width, height, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
			// The existing marker page has a black background and saturated red markers.
			return rgba.some((v, i) => i % 4 === 0 && v > 0);
		};
		result.border = edge(0, 0, w, 1) || edge(0, h - 1, w, 1) || edge(0, 0, 1, h) || edge(w - 1, 0, 1, h);
		if (gl.getError() !== gl.NO_ERROR) throw new Error('WebGL border readback failed');
		return result;
	}, spec);
}

let server, browser;
try {
	const layoutBytes = readFileSync(join(out, 'layout-08gate.json'));
	const layout = JSON.parse(layoutBytes);
	const offline = JSON.parse(readFileSync(join(out, 'blender-08gate.json'), 'utf8'));
	report.layoutSha256 = createHash('sha256').update(layoutBytes).digest('hex');
	report.blender = offline.blender;
	report.engine = offline.engine;
	const [{ chromium }, { createServer }] = await Promise.all([
		import(pathToFileURL(require.resolve('playwright-core'))),
		import(pathToFileURL(require.resolve('vite'))),
	]);
	server = await createServer({ configFile: false, root, cacheDir: join(out, '.vite-08gate'),
		optimizeDeps: { entries: ['qa/camera-match.html'] }, server: { host: '127.0.0.1', port: 0, hmr: false } });
	await server.listen();
	const origin = `http://127.0.0.1:${server.httpServer.address().port}`;
	const channel = process.env.HOLLOW_WATCH_BROWSER_CHANNEL || 'msedge';
	browser = await chromium.launch({ channel });
	report.browser = `${channel} ${browser.version()}`;
	for (const mode of modes) {
		const spec = layout[mode];
		const [width, height] = spec.canvas;
		const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
		const errors = [];
		page.on('pageerror', e => errors.push(e.message));
		page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
		const load = await page.goto(`${origin}/qa/camera-match.html`);
		if (!load?.ok()) throw new Error('Failed to load the existing Three.js marker page');
		await page.waitForFunction(() => typeof window.renderMarkers === 'function', null, { timeout: 10_000 });
		const raster = await capture(page, spec);
		const shot = `three-08gate-${mode}.png`;
		await page.locator('canvas').screenshot({ path: join(out, shot) });
		const negative = structuredClone(spec);
		negative.camera.lens_shift_normalized[0] += 2 / width;
		const shifted = inspect(await capture(page, negative), offline.modes[mode], spec);
		const dropped = structuredClone(spec);
		delete dropped.cells.c0_r0;
		const missing = inspect(await capture(page, dropped), offline.modes[mode], spec);
		const leftmost = [...raster.markers].sort((a, b) => a.x - b.x)[0];
		let cropped = null;
		if (leftmost) {
			const clipped = structuredClone(spec);
			clipped.camera.lens_shift_normalized[0] -= (leftmost.x - 0.5) / width;
			cropped = inspect(await capture(page, clipped), offline.modes[mode], spec);
		}
		await page.close();
		const check = inspect(raster, offline.modes[mode], spec);
		const negativeControlsOk = !shifted.ok && shifted.canvasOk && shifted.countsOk && !shifted.border
			&& shifted.worst > limitPx && !missing.ok && missing.absentIds.includes('c0_r0')
			&& cropped && !cropped.ok && cropped.border;
		const ok = Boolean(check.ok && negativeControlsOk && !errors.length);
		report.modes[mode] = { ...check, ok, shot, raster, offline: offline.modes[mode], errors,
			negativeControlsOk: Boolean(negativeControlsOk), controls: { shifted, missing, cropped } };
		console.log(`H1 ${mode}: ${raster.markers.length}/${ids.size} Three, ${offline.modes[mode].markers.length}/${ids.size} Blender; worst ${check.worst?.toFixed(3) ?? 'n/a'} px; baseline ${ok ? 'PASS' : 'FAIL'}; controls shift=${!shifted.ok} missing=${!missing.ok} crop=${cropped?.border ?? false}`);
	}
	report.status = modes.every(mode => report.modes[mode].ok) ? 'PASS' : 'FAIL';
} catch (error) {
	report.error = String(error?.stack ?? error);
	console.error(`H1 PARTIAL: ${error.message}`);
} finally {
	try { await browser?.close(); } finally { await server?.close(); }
	writeFileSync(target, JSON.stringify(report, null, 2) + '\n');
}
console.log(`H1 ${report.status}: ${target}`);
process.exitCode = report.status === 'PASS' ? 0 : 1;
