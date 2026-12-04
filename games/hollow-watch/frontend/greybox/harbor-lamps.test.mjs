import assert from 'node:assert/strict';
import { test } from 'node:test';
import { roomBank } from './harbor-lamps.mjs';
import { baseLanding } from './timeline.mjs';

const open = baseLanding.open;
// Reels land left to right, so the two banks hold columns 0/2/4 and 1/3.
const landed = [0, 150, 300, 450, 600];

test('a lamp waits for its opening and then belongs to the newest reel in its bank', () => {
	assert.equal(roomBank(landed, 0, 100), null, 'reel 1 has not opened yet');
	assert.equal(roomBank(landed, 1, 100), null, 'reel 2 has not landed yet');
	assert.equal(roomBank(landed, 0, open + 10).col, 0);
	assert.equal(roomBank(landed, 1, 150 + open + 10).col, 1);
	assert.equal(roomBank(landed, 0, 300 + open + 10).col, 2);
	assert.equal(roomBank(landed, 0, 600 + open + 10).col, 4);
	assert.equal(roomBank(landed, 1, 600 + open + 10).col, 3);
});

test('never more than one lamp per bank, so the board stays under the lamp ceiling', () => {
	for (let at = 0; at <= 900; at += 7) {
		const lit = [0, 1].map(bank => roomBank(landed, bank, at)).filter(Boolean);
		assert.ok(lit.length <= 2, `${lit.length} lamps at ${at} ms`);
		assert.equal(new Set(lit.map(l => l.col % 2)).size, lit.length, `two banks shared a parity at ${at} ms`);
	}
});

test('a lamp fades in, and fades out before its bank is reassigned', () => {
	assert.ok(roomBank(landed, 0, open + 5).gain < roomBank(landed, 0, open + 60).gain, 'should fade in');
	// Reel 3 (column 2) takes the bank at 300 ms; column 0 must be dark by then.
	assert.equal(roomBank(landed, 0, 300 + open).gain, 0);
	assert.ok(roomBank(landed, 0, 300 + open - 50).gain < .6, 'should already be fading out');
	for (let at = 0; at <= 900; at += 3) {
		for (const bank of [0, 1]) {
			const on = roomBank(landed, bank, at);
			if (on) assert.ok(on.gain >= 0 && on.gain <= 1, `gain ${on.gain} at ${at} ms`);
		}
	}
});

test('reduced motion lights the lamp without the ignition ramp', () => {
	assert.equal(roomBank(landed, 0, open + 1, true).gain, 1);
	assert.equal(roomBank(landed, 0, 10, true), null, 'still nothing before the opening');
});
