// Capture the LIVE game (index.html + main.mjs, default URL, no ?look=) at a recorded
// Boss Hunt step and a Base step, both aspects, the way a player runs a round: connect
// to the loopback P1 wallet, pick the case, press Spin. A fake clock holds the frame.
// Usage: node qa/boss-live-capture.mjs <dev-server-url> <out-dir> <label>
// Needs the P1 mock wallet on 127.0.0.1:8787 (mock/serve.py) and, for the CC0 look the
// dev server serves, HOLLOW_WATCH_CC0_DIR set on the dev server.
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [url, out, label] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({
	headless: true,
	executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
	args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
// `after` is the time spent inside the phase before the still: boss-grid lands reel 2
// 70 ms after reel 1 and a firing lamp lights 140 ms after its reel, so 240 ms is the
// first fully lit frame; the beat lasts 300 ms.
const shots = [
	{ name: 'boss', book: 'boss_tier_1', phase: 'boss-grid', after: 240 },
	{ name: 'base', book: 'big_win', phase: 'aim', after: 0 },
];
const probe = () => {
	const g = window.greybox;
	const phase = document.getElementById('stage').dataset.phase;
	const visible = document.querySelectorAll('#glyphs span:not([hidden])').length;
	// The public preview build does not expose window.greybox; time in phase is then
	// counted by the harness from the fake clock.
	if (!g) return { phase, inPhase: null, visible };
	const last = g.trace.filter(t => t.phase).at(-1);
	return {
		phase, visible,
		inPhase: last ? Math.round(performance.now() - g.start - last.ms) : null,
		look: g.look, frame: g.frame, render: g.render?.(), grade: g.grade ? { ...g.grade } : null,
		lights: g.lights ? g.lights() : null,
	};
};
const report = [];
async function reach(page, shot) {
	await page.selectOption('#case', shot.book);
	await page.clock.runFor(64);
	await page.locator('#spin').press('Enter');
	let state, t = 0, entered = null;
	// Both recorded beats are reached within about 4 s of round time; 600 frames is 9.6 s.
	for (let i = 0; i < 600; i++) {
		await page.clock.runFor(16);
		t += 16;
		state = await page.evaluate(probe);
		if (state.phase === shot.phase && entered == null) entered = t;
		const inPhase = state.inPhase ?? (entered == null ? null : t - entered);
		if (state.phase === shot.phase && inPhase >= shot.after) break;
	}
	if (state.phase !== shot.phase) {
		const status = await page.evaluate(() => document.getElementById('status').textContent);
		throw new Error(`${shot.name}: never reached ${shot.phase} (${state.phase}, status "${status}")`);
	}
	// One more frame so the canvas holds the posed state, then confirm it did not move on.
	await page.clock.runFor(17);
	state = await page.evaluate(probe);
	if (state.phase !== shot.phase) throw new Error(`${shot.name}: left ${shot.phase} before capture (${state.phase})`);
	return state;
}
async function finish(page) {
	// Let the round settle so the next Spin is accepted (Spin is disabled while busy).
	for (let i = 0; i < 4000; i++) {
		await page.clock.runFor(32);
		const s = await page.evaluate(() => ({ phase: document.getElementById('stage').dataset.phase,
			label: document.getElementById('spin').textContent, disabled: document.getElementById('spin').disabled }));
		if (s.label === 'Close result' && !s.disabled) await page.locator('#spin').press('Enter');
		if (s.phase === 'settled' && !s.disabled && s.label === 'Spin') return;
	}
	throw new Error('round did not settle');
}
try {
	for (const [aspect, viewport] of [['landscape', { width: 1280, height: 720 }], ['portrait', { width: 360, height: 640 }]]) {
		const shoot = async (page, shot, name, errors) => {
			const state = await reach(page, shot);
			// What the player sees (canvas plus the HTML HUD over it) ...
			const file = join(out, `${label}-${name}-${aspect}-player.png`);
			await page.locator('#view canvas').screenshot({ path: file, timeout: 240000 });
			// ... and the canvas alone, so the contrast and pixel checks measure the render,
			// not the labels and HUD drawn over it. The clock is paused, so it is one frame.
			const hide = await page.addStyleTag({ content: '#stage > :not(#view) { visibility: hidden !important; }' });
			const canvas = join(out, `${label}-${name}-${aspect}.png`);
			await page.locator('#view canvas').screenshot({ path: canvas, timeout: 240000 });
			await hide.evaluate(node => node.remove());
			report.push({ label, shot: name, book: shot.book, aspect, file: canvas, player: file, errors: [...errors], ...state });
			console.log('CAPTURE', JSON.stringify(report.at(-1)));
		};
		// SHOTS=boss limits a run to the Boss still (tuning sweeps); the default takes all.
		for (const shot of shots.filter(s => !process.env.SHOTS || process.env.SHOTS.split(',').includes(s.name))) {
			const context = await browser.newContext({ viewport, deviceScaleFactor: 1, reducedMotion: 'reduce' });
			const page = await context.newPage();
			const errors = [];
			page.on('pageerror', e => errors.push(e.message));
			page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
			page.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
			await page.clock.install({ time: new Date('2026-01-01T00:00:00Z') });
			await page.clock.pauseAt(new Date('2026-01-01T00:05:00Z'));
			await page.goto(url);
			await page.locator('#spin:enabled').waitFor({ timeout: 60000 });
			// Vite can reload the first page served after a source edit about a second after
			// it loads; settle on the document that stays before driving it.
			await page.waitForTimeout(4000);
			await page.locator('#spin:enabled').waitFor({ timeout: 60000 });
			// First Spin authenticates ("Connect"); the case is played by the second.
			if ((await page.locator('#spin').textContent()) === 'Connect') {
				await page.locator('#spin').press('Enter');
				await page.locator('#spin:enabled').waitFor({ timeout: 60000 });
			}
			await shoot(page, shot, shot.name, errors);
			// Same page, after the Boss round settles: Base must come back exactly.
			if (shot.name === 'boss' && !process.env.SHOTS) {
				await finish(page);
				await shoot(page, shots[1], 'base-after-boss', errors);
			}
			await context.close();
		}
	}
} finally {
	await browser.close();
}
writeFileSync(join(out, `${label}-report.json`), JSON.stringify(report, null, 2));
