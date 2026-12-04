// Record real gameplay: node tools/rec.mjs <html> <outDir> <w> <h> case,case,...
import path from 'node:path'; import { pathToFileURL, fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const [html, outDir, w, h, list] = process.argv.slice(2);
const greybox = path.resolve(here, '../../frontend/greybox');
const { chromium } = await import(pathToFileURL(path.join(greybox, 'node_modules/playwright-core/index.mjs')));
const browser = await chromium.launch({ executablePath: process.env.HW_BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true });
const ctx = await browser.newContext({ viewport: { width: +w, height: +h }, offline: true, recordVideo: { dir: outDir, size: { width: +w, height: +h } } });
const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e)));
await p.goto(pathToFileURL(path.resolve(html)).href); await p.waitForSelector('#spin:enabled', { timeout: 20000 });
await p.waitForTimeout(1500);
for (const name of list.split(',')) {
	await p.selectOption('#case', name); await p.waitForTimeout(700);
	await p.click('#spin');
	await p.waitForFunction(() => document.querySelector('#stage').dataset.phase === 'settled' && !document.querySelector('#case').disabled, null, { timeout: 120000, polling: 200 });
	await p.waitForTimeout(1800);
	console.log(name, await p.evaluate(() => document.querySelector('#win').textContent));
}
const video = p.video(); await ctx.close(); console.log('VIDEO', await video.path()); if (errs.length) console.log('ERRORS', errs);
await browser.close();
