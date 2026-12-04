import assert from 'node:assert/strict';
import { test } from 'node:test';
import { investigatorMotion, lampFlicker, muzzleCue, reflectionShimmer, roomWake } from './world-motion.mjs';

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

test('the investigator raises the arm before fire, without anticipating recoil', () => {
	const aim = { phase: 'aim', target: 4, since: 100, beatMs: 100 };
	assert.equal(investigatorMotion(aim, 99, false).aim, 0);
	assert.equal(investigatorMotion(aim, 100, false).aim, 0);
	assert.ok(investigatorMotion(aim, 140, false).aim > investigatorMotion(aim, 120, false).aim);
	assert.equal(investigatorMotion(aim, 199, false).kick, 0);
	assert.ok(investigatorMotion(aim, 199, false).aim > .99);
});

test('impact and hit carry the recorded kick forward rather than firing again', () => {
	const motion = (phase, since, at, extra) => investigatorMotion({ phase, target: 4, since, ...extra }, at, false);
	const fire = motion('fire', 200, 219);
	const impact = motion('impact', 220, 220);
	assert.ok(fire.kick > impact.kick && impact.kick > 0);
	const hit = motion('hit', 255, 255, recorded(4, [[4, 255]]));
	assert.ok(hit.kick > 0 && motion('impact', 220, 254).kick > hit.kick);
	assert.equal(motion('hit', 255, 255, recorded(4, [[1, 250]])).kick, 0);
	assert.equal(motion('hit', 255, 330, recorded(4, [[4, 255]])).kick, 0);
	for (const phase of ['idle', 'land', 'anticipate', 'boss-grid', 'boss-clear', 'settled']) {
		const { aim, kick } = motion(phase, 255, 256);
		assert.equal(aim + kick, 0, phase);
	}
});

test('a damaging Boss impact releases the last shot; a miss and reduced motion stay still', () => {
	const impact = { phase: 'boss-impact', since: 400, boss: { damage: 2 } };
	const active = investigatorMotion(impact, 405, false);
	assert.ok(active.kick > 0 && active.aim > 0);
	assert.equal(investigatorMotion(impact, 440, false).kick, 0);
	assert.equal(investigatorMotion(impact, 570, false).aim, 0);
	const miss = investigatorMotion({ ...impact, boss: { damage: 0 } }, 405, false);
	assert.equal(miss.aim + miss.kick, 0);
	assert.deepEqual(investigatorMotion(impact, 405, true), { breath: 0, sway: 0, aim: 0, kick: 0 });
	assert.notEqual(investigatorMotion(impact, 600, false).breath, active.breath);
});

test('wet shimmer is bounded, staggered across lamps, and disabled under reduced motion', () => {
	assert.equal(reflectionShimmer(5000, 1, true), 0);
	assert.notEqual(reflectionShimmer(0, 1, false), reflectionShimmer(500, 1, false));
	assert.notEqual(reflectionShimmer(500, 0, false), reflectionShimmer(500, 1, false));
	for (let t = 0; t < 6000; t += 25) assert.ok(Math.abs(reflectionShimmer(t, 1, false)) <= 1);
});
