import assert from 'node:assert/strict';
import test from 'node:test';
import { landingFrame, canSkipResult } from './ui-motion.mjs';

const rest = { y: 0, squash: 1, opacity: 1 };
test('landing lifts, drops past the resting line and settles inside one short beat', () => {
	assert.equal(landingFrame(0).y, 0);
	assert(landingFrame(45).y < -8);
	assert(landingFrame(120).y > 6);
	assert(landingFrame(120).squash < 1);
	assert.deepEqual(landingFrame(220), rest);
	assert.deepEqual(landingFrame(Infinity), rest);
});

test('reduced-motion reveal stays fixed from the first visible frame', () => {
	for (const age of [0, 45, 120, 220]) assert.deepEqual(landingFrame(age, true), rest);
});

test('result dismissal unlocks after exactly 400 ms and only for an active hold', () => {
	assert.equal(canSkipResult(null, 3000), false);
	assert.equal(canSkipResult(1000, 1399), false);
	assert.equal(canSkipResult(1000, 1400), true);
	assert.equal(canSkipResult(0, 400), true);
});
