// Capture harbor-look stills for a recorded Boss Hunt step and a Base step, both aspects.
// Usage: node qa/boss-grade-capture.mjs <dev-server-url> <out-dir> <label>
// The dev server must run with HOLLOW_WATCH_HARBOR_DIR pointing at the export folder.
import { chromium } from 'playwright-core';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [url, out, label] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const outcomes = JSON.parse(readFileSync(new URL('../../../mock/outcomes.json', import.meta.url), 'utf8'));
const browser = await chromium.launch({
	headless: true,
	executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
	args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const shots = [
	{ name: 'boss', book: 'boss_tier_1', phase: 'boss-grid' },
	{ name: 'base', book: 'big_win', phase: 'aim' },
];
const report = [];
try {
	for (const [aspect, viewport] of [['landscape', { width: 1280, height: 720 }], ['portrait', { width: 360, height: 640 }]]) {
		for (const shot of shots) {
			const page = await browser.newPage({ viewport, deviceScaleFactor: 1 });
			const errors = [];
			page.on('pageerror', e => errors.push(e.message));
			page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
			await page.goto(new URL('boss-grade-review.html', url).href);
			await page.waitForFunction(() => window.reviewReady, null, { timeout: 60000 });
			const result = await page.evaluate(args => window.review(args),
				{ book: outcomes.cases[shot.book].events, phase: shot.phase });
			const file = join(out, `${label}-${shot.name}-${aspect}.png`);
			await page.locator('canvas').screenshot({ path: file, timeout: 240000 });
			report.push({ label, shot: shot.name, aspect, file, errors, ...result });
			console.log('CAPTURE', JSON.stringify(report.at(-1)));
			await page.close();
		}
	}
} finally {
	await browser.close();
}
writeFileSync(join(out, `${label}-report.json`), JSON.stringify(report, null, 2));
