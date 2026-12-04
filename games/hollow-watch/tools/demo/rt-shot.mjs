// Real-time screenshots: node tools/rt-shot.mjs <html> <case> <outPrefix> <w> <h> ms,ms,...
import path from 'node:path'; import { pathToFileURL, fileURLToPath } from 'node:url'; import { writeFileSync } from 'node:fs';
const here = path.dirname(fileURLToPath(import.meta.url));
const [html, name, prefix, w, h, marks] = process.argv.slice(2);
const greybox = path.resolve(here, '../../frontend/greybox');
const { chromium } = await import(pathToFileURL(path.join(greybox, 'node_modules/playwright-core/index.mjs')));
const browser = await chromium.launch({ executablePath: process.env.HW_BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true });
const ctx = await browser.newContext({ viewport: { width: +w, height: +h }, offline: true }); const p = await ctx.newPage();
await p.goto(pathToFileURL(path.resolve(html)).href); await p.waitForSelector('#spin:enabled', { timeout: 20000 });
await p.selectOption('#case', name); const cdp = await ctx.newCDPSession(p);
const t0 = Date.now(); await p.click('#spin');
for (const m of marks.split(',').map(Number)) {
  const wait = m - (Date.now() - t0); if (wait > 0) await p.waitForTimeout(wait);
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
  const f = `${prefix}-${m}ms.png`; writeFileSync(f, Buffer.from(data, 'base64')); console.log(f, await p.evaluate(() => document.querySelector('#status').textContent));
}
await browser.close();
