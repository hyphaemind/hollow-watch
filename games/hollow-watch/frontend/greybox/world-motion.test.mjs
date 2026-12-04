import assert from 'node:assert/strict';
import { test } from 'node:test';
import { lampFlicker, muzzleCue, roomWake } from './world-motion.mjs';

const recorded = (target, entries, extra) => ({ phase: 'hit', target,
	hits: new Set(entries.map(([id]) => id)), hitTimes: new Map(entries), ...extra });

test('a muzzle cue requires the current recorded impact, never aim or a miss', () => {
	const state = recorded(1, [[1, 100]]);
	assert.equal(muzzleCue(state, 99, false), 0);
	assert.equal(muzzleCue(state, 100, true), 0);
	assert.ok(muzzleCue(state, 101, false) > 0);
	assert.equal(muzzleCue(state, 180, false), 0);
	assert.equal(muzzleCue({ ...state, phase: 'fire' }, 101, false), 0);
	assert.equal(muzzleCue({ ...state, target: 2 }, 101, false), 0);
	assert.equal(muzzleCue({ ...state, hits: new Set() }, 101, false), 0);
	assert.equal(muzzleCue({ phase: 'boss-impact', boss: { damage: 0 }, since: 100 }, 101, false), 0);
	assert.ok(muzzleCue({ phase: 'boss-impact', boss: { damage: 1 }, since: 100 }, 101, false) > 0);
});

test('dense recorded hit trains cannot produce four flashes within a second', () => {
	const entries = Array.from({ length: 20 }, (_, i) => [i, i * 80 + 20]);
	const peaks = entries.filter(([id, at]) => muzzleCue(recorded(id, entries.slice(0, id + 1)), at, false)).map(([, at]) => at);
	assert.ok(peaks.length > 1);
	for (let i = 3; i < peaks.length; i++) assert.ok(peaks[i] - peaks[i - 3] >= 1000);
});

test('window wake ramps only after landing, remains bounded, and is static under reduced motion', () => {
	assert.equal(roomWake(undefined, 100, false), 0);
	assert.equal(roomWake(140, 100, true), 0);
	assert.equal(roomWake(140, 140, false), 0);
	assert.ok(roomWake(140, 300, false) > roomWake(140, 220, false));
	assert.equal(roomWake(-Infinity, 300, false), 1);
	assert.equal(roomWake(140, 150, true), 1);
	assert.equal(roomWake(140, 350, true), 1);
});

test('gas flicker is bounded and pinned to unity when motion is reduced', () => {
	assert.equal(lampFlicker(0, 1, true), lampFlicker(5000, 1, true));
	assert.notEqual(lampFlicker(0, 1, false), lampFlicker(5000, 1, false));
	for (let t = 0; t <= 5000; t += 10) assert.ok(Math.abs(lampFlicker(t, 1, false) - 1) < .062);
});
