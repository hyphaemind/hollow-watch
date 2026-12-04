// Usage: node audio-verify.mjs <portable html> <screenshot dir> <meter capture dir>
// Instrument native Web Audio in Playwright only; the portable page exposes no hook.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';
import { buildTimeline } from './timeline.mjs';

const [html, shots, meter] = process.argv.slice(2);
if (!html || !shots || !meter) throw new Error('Supply the portable HTML, screenshot directory and meter directory.');
const audioDir = new URL('./audio/', import.meta.url);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const packaged = readFileSync(html, 'utf8');
const clips = [...packaged.matchAll(/data:audio\/[\w+-]+;base64,([\w+/=]+)/g)].map(([, data]) => data);
const assets = readdirSync(audioDir).filter(file => file.endsWith('.mp3')).map(file => {
	const bytes = readFileSync(new URL(file, audioDir));
	return { name: file.slice(0, -4), bytes: bytes.length, hash: hash(bytes) };
});
assert.equal(clips.length, 9);
assert.deepEqual(clips.map(c => hash(Buffer.from(c, 'base64'))).sort(), assets.map(a => a.hash).sort());
const embedded = clips.reduce((total, clip) => total + clip.length, 0);
assert.ok(embedded < 450_000);
assert.ok(!/https?:[^"'\s]+\.(?:mp3|ogg|wav|webm)(?=["'?\s])/i.test(packaged));
console.log(`Portable audio: ${clips.length} inline MP3s, ${embedded} base64 bytes, 0 external audio URLs`);

mkdirSync(shots, { recursive: true });
mkdirSync(meter, { recursive: true });
const books = JSON.parse(readFileSync(new URL('../../mock/outcomes.json', import.meta.url), 'utf8')).cases;
const browser = await chromium.launch({ headless: true,
	executablePath: process.env.STUDIO_BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' });
try {
	const context = await browser.newContext({ viewport: { width: 1280, height: 720 }, offline: true });
	await context.addInitScript(takes => {
		const audit = window.audioProbe = { decoded: [], samples: [], tones: [], stops: [] };
		const bySize = new Map(takes.map(({ bytes, name }) => [bytes, name]));
		const names = new WeakMap();
		const decode = AudioContext.prototype.decodeAudioData;
		AudioContext.prototype.decodeAudioData = async function (bytes, ...args) {
			const name = bySize.get(bytes.byteLength);
			const buffer = await decode.call(this, bytes, ...args);
			names.set(buffer, name);
			audit.decoded.push(name);
			return buffer;
		};
		const stamp = (node, at) => ({ at, now: node.context.currentTime, phase: document.querySelector('#stage')?.dataset.phase });
		const startSample = AudioBufferSourceNode.prototype.start;
		AudioBufferSourceNode.prototype.start = function (at, ...args) {
			audit.samples.push({ ...stamp(this, at), name: names.get(this.buffer), loop: this.loop });
			return startSample.call(this, at, ...args);
		};
		const stopSample = AudioBufferSourceNode.prototype.stop;
		AudioBufferSourceNode.prototype.stop = function (at, ...args) {
			audit.stops.push({ ...stamp(this, at), name: names.get(this.buffer) });
			return stopSample.call(this, at, ...args);
		};
		const startTone = OscillatorNode.prototype.start;
		OscillatorNode.prototype.start = function (at) {
			audit.tones.push(stamp(this, at));
			return startTone.call(this, at);
		};
		const connect = AudioNode.prototype.connect;
		AudioNode.prototype.connect = function (destination, ...args) {
			if (this instanceof GainNode && destination instanceof AudioDestinationNode) {
				audit.output = this.context.createMediaStreamDestination();
				connect.call(this, audit.output);
			}
			return connect.call(this, destination, ...args);
		};
	}, assets);
	const page = await context.newPage();
	const errors = [], requests = [];
	page.on('pageerror', e => errors.push(String(e)));
	page.on('console', item => { if (item.type() === 'error') errors.push(item.text()); });
	page.on('request', request => {
		if (/^https?:/i.test(request.url()) || request.resourceType() === 'media') requests.push(request.url());
	});
	await page.goto(pathToFileURL(resolve(html)).href);
	await page.waitForSelector('#spin:enabled');
	assert.equal(await page.locator('#sound').getAttribute('aria-pressed'), 'false');
	assert.deepEqual(await page.evaluate(() => [audioProbe.decoded.length, audioProbe.samples.length, typeof window.greybox]),
		[0, 0, 'undefined']);
	await page.locator('#sound').click();
	await page.waitForSelector('#sound[aria-pressed="true"]:enabled');
	const decoded = await page.evaluate(() => ({ names: audioProbe.decoded, rain: audioProbe.samples.filter(s => s.loop) }));
	assert.deepEqual(decoded.names.sort(), assets.map(a => a.name).sort());
	assert.deepEqual(decoded.rain.map(s => s.name), ['harbor_rain_ambience_loop']);
	const cdp = await context.newCDPSession(page);
	const scenarios = [
		['big_win', '#banner:not([hidden])'],
		['boss_tier_1', '#stage[data-phase="boss-impact"] #status:text-matches("[1-9][0-9]* damage")'],
		['night_watch_retrigger', '#stage[data-phase="night-retrigger"]'],
		['descent_win', '#stage[data-phase="descent-floor"]'],
		['no_win', null],
	];
	assert.equal(new Set(assets.map(x => x.bytes)).size, assets.length);
	for (const [name, selector] of scenarios) {
		await page.selectOption('#case', name);
		await page.evaluate(() => {
			audioProbe.samples = [];
			audioProbe.tones = [];
			const chunks = [];
			const recorder = new MediaRecorder(audioProbe.output.stream, { mimeType: 'audio/webm;codecs=opus' });
			recorder.ondataavailable = e => chunks.push(e.data);
			audioProbe.capture = recorder;
			audioProbe.captured = new Promise(resolve => { recorder.onstop = () => resolve(new Blob(chunks).arrayBuffer()); });
			recorder.start();
		});
		await page.locator('#spin').press('Enter');
		if (selector) {
			await page.waitForSelector(selector, { timeout: 25_000 });
			const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
			writeFileSync(join(shots, `desktop-${name}.png`), Buffer.from(data, 'base64'));
		}
		await page.waitForSelector('#stage[data-phase="settled"] #spin:enabled', { timeout: 90_000 });
		const { samples, tones, recording } = await page.evaluate(async () => {
			audioProbe.capture.stop();
			return { samples: audioProbe.samples, tones: audioProbe.tones,
				recording: Array.from(new Uint8Array(await audioProbe.captured)) };
		});
		writeFileSync(join(meter, `${name}.webm`), Buffer.from(recording));
		const steps = buildTimeline(books[name].events);
		const count = cue => samples.filter(s => s.name === cue).length;
		for (const [cue, phase, expected] of [
			['revolver_shot', 'fire', steps.filter(s => s.phase === 'fire')],
			['bullet_wood_impact', 'hit', steps.filter(s => s.phase === 'hit')],
			['painting_tear', 'boss-impact', steps.filter(s => s.phase === 'boss-impact' && s.boss.damage > 0)],
		]) {
			const played = samples.filter(s => s.name === cue);
			assert.equal(played.length, expected.length, `${name}: ${cue}`);
			assert.ok(played.every(s => s.phase === phase && Math.abs(s.at - s.now) <= .005), `${name}: immediate ${cue}`);
		}
		assert.equal(count('foghorn'), /^(boss|night|descent)/.test(name) ? 1 : 0);
		assert.equal(samples.filter(s => s.name === 'shutter_slam' && s.phase === 'land').length, 5);
		assert.equal(samples.filter(s => s.name === 'ship_bell' && s.phase === 'night-retrigger').length,
			name === 'night_watch_retrigger' ? 1 : 0);
		const result = steps.find(step => step.phase === 'tier');
		assert.equal(samples.filter(s => s.name === 'ship_bell' && s.phase === 'tier').length, result.banner ? 1 : 0);
		const ticks = samples.filter(s => s.name === 'brass_counter_tick' && s.phase === 'tier');
		assert.equal(ticks.length, result.amount > 100 ? Math.max(4, Math.round(result.ms / 170)) : 0);
		const resultTones = tones.filter(s => s.phase === 'tier');
		assert.ok(result.amount > 100 ? resultTones.length > 1 : resultTones.length === 1);
		assert.equal(await page.locator('#win').textContent(), `${(result.amount / 100).toFixed(2)}x`);
		assert.deepEqual(errors, []);
		assert.deepEqual(requests, []);
		console.log(`${name}: ${samples.length} samples + ${tones.length} tones; ${ticks.length} result ticks; 0 HTTP requests; 0 browser errors`);
	}
	await page.selectOption('#case', 'big_win');
	await page.locator('#spin').press('Enter');
	await page.waitForSelector('#stage[data-phase="tier"] #spin:text-is("Skip count"):enabled');
	await page.locator('#spin').press('Enter');
	await page.waitForSelector('#spin:text-is("Close result"):enabled');
	assert.ok(await page.evaluate(() => audioProbe.stops.some(s => s.phase === 'tier' && s.name === 'brass_counter_tick')));
	await page.locator('#spin').press('Enter');
	await page.waitForSelector('#stage[data-phase="settled"] #spin:enabled');
	console.log('Skip count cancels scheduled future ticks.');
	await page.locator('#sound').click();
	assert.equal(await page.locator('#sound').getAttribute('aria-pressed'), 'false');
	await page.locator('#sound').click();
	await page.waitForSelector('#sound[aria-pressed="true"]:enabled');
	assert.deepEqual((await page.evaluate(() => audioProbe.decoded)).sort(), assets.map(a => a.name).sort());
	await page.locator('#sound').click();
	assert.equal(await page.evaluate(() => localStorage.getItem('hw-greybox-sound')), 'off');
	assert.deepEqual(errors, []);
	assert.deepEqual(requests, []);
	console.log('Sound off by default; toggle persists; one decode per take across mute/unmute.');
} finally { await browser.close(); }
