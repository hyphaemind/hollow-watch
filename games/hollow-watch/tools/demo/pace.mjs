// Real-time pacing probe: node tools/pace.mjs <html> <case>  -> prints status/phase transitions with ms since Spin.
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const [html, name, w = '1280', h = '720'] = process.argv.slice(2);
const greybox = path.resolve(here, '../../frontend/greybox');
const { chromium } = await import(pathToFileURL(path.join(greybox, 'node_modules/playwright-core/index.mjs')));
const browser = await chromium.launch({ executablePath: process.env.HW_BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true });
const p = await (await browser.newContext({ viewport: { width: +w, height: +h }, offline: true })).newPage();
const errs = []; p.on('pageerror', e => errs.push(String(e)));
await p.goto(pathToFileURL(path.resolve(html)).href); await p.waitForSelector('#spin:enabled', { timeout: 20000 });
await p.selectOption('#case', name);
const log = await p.evaluate(() => new Promise(resolve => {
	const out = []; const t0 = performance.now(); let last = '';
	const stage = document.querySelector('#stage'), status = document.querySelector('#status');
	let frames = 0; const tick = () => { frames++; requestAnimationFrame(tick); }; requestAnimationFrame(tick);
	const poll = setInterval(() => {
		const s = `${stage.dataset.phase} | ${status.textContent}`;
		if (s !== last) { out.push(`${Math.round(performance.now() - t0)}ms ${s}`); last = s; }
		if (stage.dataset.phase === 'settled' && !document.querySelector('#case').disabled) { clearInterval(poll); out.push(`fps≈${(frames / ((performance.now() - t0) / 1000)).toFixed(1)}`); resolve(out); }
		if (performance.now() - t0 > 90000) { clearInterval(poll); out.push('TIMEOUT'); resolve(out); }
	}, 50);
	document.querySelector('#spin').click();
}));
console.log(log.join('\n')); if (errs.length) console.log('ERRORS', errs);
await browser.close();
