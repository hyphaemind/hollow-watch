import { chromium } from 'playwright-core';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const [packed, out, mode] = process.argv.slice(2);
if (!packed || !out || !['16x9', '9x16'].includes(mode)) {
	throw new Error('Usage: node qa/run-plate-test.mjs <packed> <out> <16x9|9x16>');
}
const root = fileURLToPath(new URL('../', import.meta.url));
const layout = join(root, '../../layout/hollow-watch-layout-v2.json');
const [width, height] = JSON.parse(await readFile(layout, 'utf8'))[mode].canvas;
const manifest = `manifest-${mode}.json`;
const files = new Map([
	['/plate-test.html', join(root, 'plate-test.html')],
	['/plate.mjs', join(root, 'plate.mjs')],
	['/layout.json', layout],
	...['three.core.js', 'three.module.js'].map(name => [`/three/${name}`, join(root, 'node_modules/three/build', name)]),
]);
await mkdir(out, { recursive: true });
const errors = [];
const report = { mode, pass: false, shader_errors: 0, errors };
let browser;
try {
	const data = JSON.parse(await readFile(join(packed, manifest), 'utf8'));
	if (data.mode !== mode) throw new Error('Wrong plate orientation');
	files.set(`/packed/${manifest}`, join(packed, manifest));
	for (const { file } of Object.values(data.passes)) {
		if (!file) continue;
		if (!/^[\w-]+\.png$/.test(file)) throw new Error(`Unexpected plate filename: ${file}`);
		files.set(`/packed/${file}`, join(packed, file));
	}
	browser = await chromium.launch({
		executablePath: process.env.CHROME_PATH,
		args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
	});
	const page = await browser.newPage({ viewport: { width, height } });
	page.on('pageerror', error => errors.push(error.message));
	page.on('console', message => {
		if (message.type() !== 'error') return;
		if (/shader|webglprogram/i.test(message.text())) report.shader_errors++;
		errors.push(message.text());
	});
	await page.route('**/*', route => {
		const url = new URL(route.request().url());
		const path = url.origin === 'http://localhost' && files.get(url.pathname);
		return path ? route.fulfill({ path }) : route.abort();
	});
	await page.goto(`http://localhost/plate-test.html?mode=${mode}`);
	await page.waitForFunction(() => Boolean(window.__plateTest));
	Object.assign(report, await page.evaluate(() => window.__plateTest));
	await page.locator('canvas').first().screenshot({ path: join(out, 'plate.png') });
	report.pass = report.mode === mode && report.occlusion_pass === true && !errors.length
		&& report.camera_worst_delta_px <= 1 && report.plate_size[0] * height === report.plate_size[1] * width;
} catch (error) {
	errors.push(error.message);
} finally {
	await browser?.close();
	await writeFile(join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
}
console.log(JSON.stringify(report));
if (!report.pass) process.exitCode = 1;
