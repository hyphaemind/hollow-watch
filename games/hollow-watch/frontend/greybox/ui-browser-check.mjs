// Browser smoke test for an already built, standalone preview. Pass the path to its HTML.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';
import { cases } from './timeline.mjs';

const { cases: books } = JSON.parse(readFileSync(new URL('../../mock/outcomes.json', import.meta.url)));
const layout = JSON.parse(readFileSync(new URL('../../layout/hollow-watch-layout.json', import.meta.url)));
const html = pathToFileURL(process.argv[2]).href;
const browser = await chromium.launch({ channel: 'msedge', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
try {
	for (const [mode, width, height] of [['16x9', 1280, 720], ['9x16', 360, 640]]) {
		const context = await browser.newContext({ viewport: { width, height }, offline: true });
		try {
			const page = await context.newPage();
			const errors = [];
			page.on('pageerror', error => errors.push(error.message));
			page.on('console', line => { if (line.type() === 'error') errors.push(line.text()); });
			page.on('request', request => { if (/^https?:/.test(request.url())) errors.push(`External request: ${request.url()}`); });
			const start = new Date('2026-01-01T12:00:00Z');
			await page.clock.install({ time: start });
			await page.clock.pauseAt(new Date(+start + 1000));
			await page.goto(html);
			await page.waitForSelector('#spin:enabled');
			const tick = ms => page.clock.fastForward(ms);
			const node = id => page.locator(`#${id}`);
			const text = id => node(id).textContent();
			const click = id => node(id).evaluate(button => button.click());
			const phase = () => node('stage').getAttribute('data-phase');
			const until = async (target, stride = 2000) => {
				for (let i = 0; i < 140; i++) {
					const current = await phase();
					if (current === 'error') assert.fail(await text('status'));
					if (current === target && (target !== 'settled' || await node('case').isEnabled())) return;
					await tick(stride);
				}
				assert.fail(`Expected phase ${target}; got ${await phase()}`);
			};
			const open = async (key, button = 'spin') => {
				await node('case').selectOption(key);
				await click(button);
			};
			const checkLayout = async () => {
				const overlap = await page.evaluate(({ cells, width, height }) => {
					const bounds = cells.map(({ quad }) => {
						const x = quad.map(p => p[0] * width), y = quad.map(p => p[1] * height);
						return { left: Math.min(...x), right: Math.max(...x), top: Math.min(...y), bottom: Math.max(...y) };
					});
					const seals = Array.from(document.querySelectorAll('.cell-seal:not([hidden])'), el => el.getBoundingClientRect());
					const intersect = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
					return Array.from(document.querySelectorAll('h1, #status:not([data-toasted]), #hud, #boss-hud, #night-hud, #night-log, #descent-hud, #banner'))
						.filter(el => el.checkVisibility({ visibilityProperty: true }) && [...bounds, ...seals].some(r => intersect(r, el.getBoundingClientRect())))
						.map(el => el.id || el.localName);
				}, { cells: Object.values(layout[mode].cells), width, height });
				assert.deepEqual(overlap, [], `${mode} ${await phase()} has overlays in openings`);
			};
			assert.deepEqual(await page.locator('#case option').evaluateAll(options => options.map(option => option.value)), Object.keys(cases));
			assert.doesNotMatch(await page.locator('body').innerText(), /WebGLRenderer|Working/);
			for (const control of ['case', 'spin', 'replay', 'sound']) {
				const box = await node(control).boundingBox();
				assert.ok(box.width >= 44 && box.height >= 44, `${mode} ${control} is too small`);
			}
			for (const [key, book] of Object.entries(books)) {
				await open(key);
				if (key === 'night_watch_retrigger') {
					await until('night-checkpoint', 350);
					await checkLayout();
					await until('night-retrigger', 350);
					assert.match(await text('status'), /\+5 spins/);
					assert.equal(await node('night-wilds').textContent(), '1');
					assert.equal(await page.locator('#night-hud[data-retrigger]').count(), 1);
					await checkLayout();
				}
				if (key === 'descent_win') {
					await until('descent-checkpoint', 350);
					await checkLayout();
					await until('descent-floor', 350);
					assert.match(await text('descent-reveal'), /spare bullet spent/);
					await checkLayout();
				}
				if (key === 'max_win') {
					await until('tier');
					await tick(7600);
					assert.equal(await node('banner').getAttribute('data-rank'), 'big');
					assert.ok(await node('banner').isDisabled());
					await click('banner');
					assert.equal(await text('banner-action'), 'Skip count');
					await tick(2500);
					assert.equal(await node('banner').getAttribute('data-rank'), 'mega');
					await tick(2500);
					assert.equal(await node('banner').getAttribute('data-rank'), 'epic');
					await checkLayout();
					await click('banner');
					assert.equal(await node('banner').getAttribute('data-rank'), 'max');
					assert.equal(await text('win'), '10000.00x');
					await tick(450);
					await click('banner');
				}
				await until('settled');
				assert.equal(await text('win'), `${(book.payoutMultiplier / 100).toFixed(2)}x`, key);
				assert.ok(await node('banner').isHidden(), key);
				await checkLayout();
			}
			await page.emulateMedia({ reducedMotion: 'reduce' });
			await open('max_win', 'replay');
			await until('tier');
			assert.equal(await text('win'), '10000.00x');
			assert.equal(await node('banner').evaluate(el => getComputedStyle(el).animationName), 'result-fade');
			assert.equal(await node('banner').evaluate(el => getComputedStyle(el).transform), 'none');
			await until('settled');
			assert.equal(await text('win'), '10000.00x');
			assert.deepEqual(errors, []);
			console.log(`${mode}: ${Object.keys(books).length} exact results; layout, retrigger, Descent, banner skip and reduced-motion replay verified offline`);
		} finally { await context.close(); }
	}
} finally { await browser.close(); }
