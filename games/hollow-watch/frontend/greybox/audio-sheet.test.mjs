import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { duckLevel, proceduralFallback, reelRate, resolveCue } from './audio-sheet.mjs';
import { buildTimeline } from './timeline.mjs';

const recorded = JSON.parse(readFileSync(new URL('../../mock/outcomes.json', import.meta.url), 'utf8')).cases;
const samples = event => resolveCue(event).layers.filter(layer => layer.id).map(layer => layer.id);
const beats = name => buildTimeline(recorded[name].events);

test('spin start layers keyed brass and cock; five shutter pitches rise one semitone with bounded flutter', () => {
	const { layers } = resolveCue({ phase: 'advance' });
	assert.deepEqual(layers.map(layer => [layer.id, layer.offset]), [
		['brass_counter_tick', 0], ['revolver_cock', .055],
	]);
	for (const flutter of [-1, -.5, 0, .5, 1]) {
		const rates = Array.from({ length: 5 }, (_, column) => {
			const [slam, body, accent] = resolveCue({ phase: 'land', column }, flutter).layers;
			assert.equal(slam.id, 'shutter_slam');
			assert.equal(slam.rate, reelRate(column, flutter));
			assert.equal(body.from, 172 * slam.rate);
			assert.equal(accent.from, 435 * slam.rate);
			assert.ok(Math.abs(slam.rate / reelRate(column, 0) - 1) <= .040000000000001);
			return slam.rate;
		});
		for (let i = 1; i < rates.length; i++) {
			assert.ok(rates[i] > rates[i - 1]);
			assert.ok(Math.abs(12 * Math.log2(rates[i] / rates[i - 1]) - 1) < 1e-12);
		}
	}
});

test('only fire schedules the report and hits never play for misses or dry Boss impacts', () => {
	assert.deepEqual(samples({ phase: 'aim' }), []);
	const { layers } = resolveCue({ phase: 'fire', target: 1 });
	assert.deepEqual(layers.map(layer => [layer.id, layer.offset]), [['revolver_shot', 0]]);
	assert.deepEqual(samples({ phase: 'impact', target: 1 }), []);
	assert.deepEqual(samples({ phase: 'hit', target: 1 }), ['bullet_wood_impact']);
	assert.deepEqual(samples({ phase: 'hit', target: 1, hit: false }), []);
	assert.deepEqual(samples({ phase: 'hit', target: 1, miss: true }), []);
	assert.deepEqual(samples({ phase: 'hit', boss: { tier: 1, damage: 10 } }), []);
	assert.deepEqual(resolveCue({ phase: 'boss-impact', boss: { tier: 1, damage: 0 } }), { layers: [], duck: 0 });
	assert.deepEqual(samples({ phase: 'boss-impact', boss: { tier: 1, damage: 10 } }), ['painting_tear']);
	assert.deepEqual(samples({ phase: 'descent-floor', feature: { outcome: 'lurker', survived: false } }), []);
});

test('recorded Base and Boss rounds schedule only the validated shot and damage beats', () => {
	for (const name of Object.keys(recorded)) {
		const steps = beats(name);
		for (const [cue, matching] of [
			['revolver_shot', step => step.phase === 'fire'],
			['bullet_wood_impact', step => step.phase === 'hit' && !step.boss],
			['painting_tear', step => step.phase === 'boss-impact' && step.boss.damage > 0],
		]) {
			assert.deepEqual(steps.filter(step => samples(step).includes(cue)), steps.filter(matching), `${name}: ${cue}`);
		}
	}
});

test('at or below stake only the neutral result tone plays, even if passed a celebratory tier', () => {
	for (const amount of [0, 99, 100]) {
		const payload = { amount, countMs: 15_000, id: 'max' };
		const { layers, duck } = resolveCue({ ...payload, phase: 'tier' });
		assert.equal(duck, 0);
		assert.equal(layers.length, 1);
		assert.equal(layers[0].bus, 'ui');
		assert.ok(!layers[0].id && layers[0].from > layers[0].to);
		assert.deepEqual(resolveCue({ ...payload, phase: 'award' }), { layers: [], duck: 0 });
		assert.deepEqual(resolveCue({ ...payload, phase: 'settled' }), { layers: [], duck: 0 });
	}
});

test('counter pitch rises, reduced motion skips count ticks, and resolving tiers expand into bells', () => {
	const count = { phase: 'tier', id: 'big', amount: 2500 };
	const { layers } = resolveCue({ ...count, countMs: 5000 });
	assert.ok(layers.length > 8);
	for (const [i, voice] of layers.entries()) {
		assert.equal(voice.id, 'brass_counter_tick');
		assert.ok(voice.offset < 5 && voice.offset > 0);
		if (i) assert.ok(voice.offset > layers[i - 1].offset && voice.rate > layers[i - 1].rate);
	}
	assert.deepEqual(resolveCue({ ...count, countMs: 0 }).layers, []);
	const award = id => resolveCue({ ...count, phase: 'award', id }).layers;
	assert.deepEqual(award('small').filter(x => x.id), []);
	assert.equal(award('big').find(x => x.id).id, 'ship_bell');
	assert.ok(award('max')[0].from > award('big')[0].from && award('big')[0].from > award('small')[0].from);
});

test('stingers follow recorded entries and the Night retrigger; sample fallback keeps position and pitch', () => {
	for (const name of ['night_watch_retrigger', 'descent_win', 'boss_tier_3']) {
		const fogs = beats(name).filter(step => samples(step).includes('foghorn'));
		assert.equal(fogs.length, 1, name);
		assert.ok(resolveCue(fogs[0]).duck > 0);
	}
	const stinger = beats('night_watch_retrigger').find(beat => beat.phase === 'night-retrigger');
	assert.deepEqual(samples(stinger), ['ship_bell']);
	assert.ok(resolveCue({ phase: 'anticipate' }).duck > 0);
	assert.ok(Math.abs(20 * Math.log10(duckLevel) + 6) < 1e-12);
	const source = resolveCue({ phase: 'advance' }).layers[1];
	const fallback = proceduralFallback({ ...source, rate: 2 });
	assert.equal(fallback.offset, source.offset);
	assert.equal(fallback.bus, source.bus);
	assert.equal(fallback.from, proceduralFallback(source).from * 2);
});
