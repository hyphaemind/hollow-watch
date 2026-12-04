import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { buildTimeline, cases, countFrame, tierFor } from './timeline.mjs';

const { cases: fixtures } = JSON.parse(readFileSync(new URL('../../mock/outcomes.json', import.meta.url)));
const get = name => structuredClone(fixtures[name].events);

test('Base shots attribute recorded credits and the result highlights every paid cell', () => {
	const book = get('big_win');
	const steps = buildTimeline(book);
	const first = steps.findIndex(s => s.phase === 'aim');
	assert.deepEqual(steps.slice(first, first + 4).map(s => [s.phase, s.ms]),
		[['aim', 100], ['fire', 20], ['impact', 35], ['hit', 25]]);
	assert.deepEqual(steps.filter(s => s.phase === 'hit').flatMap(s => s.credits), book[1].wins);
	const winners = [...new Set(book[1].wins.flatMap(w => w.cells.map(([c, r]) => c * 3 + r)))];
	assert.deepEqual(steps.find(s => s.phase === 'tier').winners, winners);
	assert.deepEqual(steps.find(s => s.phase === 'settled').winners, winners);
});

test('nine or more Base targets still resolve in order with an 80 ms shot, without the long hold', () => {
	const book = get('big_win');
	book[1].shots = Array.from({ length: 9 }, (_, n) => [Math.floor(n / 3), n % 3]);
	const steps = buildTimeline(book);
	assert(!steps.some(s => s.phase === 'impact'));
	assert.deepEqual(steps.filter(s => s.phase === 'hit').map(s => s.target), Array.from({ length: 9 }, (_, i) => i));
	for (let i = steps.findIndex(s => s.phase === 'aim'); i < steps.findIndex(s => s.phase === 'subtotal'); i += 3) {
		assert.equal(steps.slice(i, i + 3).reduce((total, s) => total + s.ms, 0), 80);
	}
});

test('an at-stake Base result keeps paid cells but presents the amount without reward shots', () => {
	const book = get('small_win');
	book[1].roundWin = book[1].wins[0].amount = book.at(-1).amount = 100;
	const steps = buildTimeline(book);
	assert(!steps.some(s => ['aim', 'fire', 'impact', 'hit'].includes(s.phase)));
	assert(steps.find(s => s.phase === 'settled').winners.length > 0);
	assert.equal(steps.find(s => s.phase === 'tier').amount, 100);
});

test('win roll-up crosses every threshold in order without displaying more than the recorded win', () => {
	const results = Array.from({ length: 301 }, (_, i) => countFrame(1_000_000, i / 300));
	assert.equal(results[0], 0);
	assert.equal(results.at(-1), 1_000_000);
	assert(results.every((n, i) => n <= 1_000_000 && (!i || n >= results[i - 1])));
	assert.deepEqual([...new Set(results.map(n => tierFor(n).name))],
		['Result', 'Small win', 'Nice win', 'Big win', 'Mega win', 'Epic win', 'Max win']);
	assert.equal(tierFor(100_001).name, 'Epic win');
});

test('reduced motion and at-stake amounts are final immediately, with no at-stake banner', () => {
	assert.equal(countFrame(2800, .125, true), 2800);
	assert.equal(countFrame(100, 0), 100);
	assert.equal(tierFor(100).banner, undefined);
	assert.equal(countFrame(240, 2), 240);
});

for (const key of Object.keys(cases)) test(`${key}: preserves event and shot order`, () => {
	const events = get(key);
	const cues = buildTimeline(events);
	assert.deepEqual(cues.filter(s => s.phase === 'land').map(s => s.column), [0, 1, 2, 3, 4]);
	assert.deepEqual(cues.filter(s => 'ack' in s).map(s => s.ack), events.map(e => e.index));
	assert.deepEqual(cues.filter(s => s.phase === 'fire').map(s => s.target),
		events.flatMap(e => e.shots || []).map(([c, r]) => c * 3 + r));
	assert.equal(cues.find(s => s.phase === 'tier').amount, events.at(-1).amount);
});

test('anticipation is cued by book only, and occurs before the named pending reel', () => {
	const book = get('two_scatter_tease');
	const steps = buildTimeline(book);
	const i = steps.findIndex(s => s.phase === 'anticipate');
	assert.deepEqual(steps[i], { phase: 'anticipate', ms: 720, scatter: [3, 10], column: 4 });
	assert.equal(steps[i + 1].column, 4);
	book.splice(1,1);
	book[1].index = 1;
	assert(!buildTimeline(book).some(s => s.phase === 'anticipate'));
});

test('rejects malformed coordinates and unimplemented feature books', () => {
	const book = get('small_win');
	book[1].shots[0] = [5, 0];
	assert.throws(() => buildTimeline(book), /invalid/);
	for (const name of Object.keys(fixtures).filter(name => !(name in cases) && !name.startsWith('boss_'))) {
		assert.throws(() => buildTimeline(get(name)), /Unsupported/, name);
	}
});

test('all recorded Boss Hunt results expose ordered beats and only book credits', () => {
	for (const name of ['boss_tier_1', 'boss_tier_2', 'boss_tier_3', 'boss_failed']) {
		const book = get(name);
		const steps = buildTimeline(book);
		assert(name in cases);
		assert.deepEqual(steps.filter(s => 'ack' in s).map(s => s.ack), book.map(e => e.index));
		for (const event of book.slice(1, -1)) {
			const from = steps.findIndex(s => s.ack === event.index - 1) + 1;
			const beat = steps.slice(from, steps.findIndex(s => s.ack === event.index));
			if (event.type === 'bossDamage') {
				assert.equal(beat[0].phase, 'boss-grid');
				assert.deepEqual(beat[0].boss.firingGrid, event.firingGrid);
				assert.deepEqual(beat[0].boss.multipliers, event.multipliers);
				assert.deepEqual(beat.filter(s => s.phase === 'fire').map(s => s.target), event.shots.map(([c,r]) => c * 3 + r));
				assert.equal(beat[0].boss.hp, event.hpBefore);
				assert.equal(beat.at(-1).boss.hp, event.hpAfter);
				assert.equal(beat.at(-1).boss.damage, event.damage);
			} else {
				assert.equal(beat[0].phase, { bossStart: 'boss-breach', bossTierClear: 'boss-clear', bossEnd: 'boss-exit' }[event.type]);
				assert.equal(beat[0].boss.banked, event.banked);
				if (event.type === 'bossTierClear') assert.equal(beat[0].credit, event.bounty);
				if (event.type === 'bossEnd') assert.equal(beat[0].boss.reason, event.reason);
			}
			assert.equal(beat.at(-1).boss.roundsRemaining, event.roundsRemaining ?? 3);
		}
		assert.equal(steps.find(s => s.phase === 'tier').amount, book.at(-1).amount);
	}
});

test('Boss Hunt rejects broken state transitions or out-of-zone firing cues', () => {
	for (const mutate of [
		b => { b[2].shots[0] = [2, 0]; },
		b => { b[2].multipliers[0].cell = [1, 0]; },
		b => { b[2].hpBefore = 9; },
		b => { b[3].type = 'nightWatchStart'; },
		b => { b[4].tier = 3; },
		b => { b.at(-2).reason = 'allTiersCleared'; },
		b => { b.at(-1).amount = 4999; },
	]) {
		const book = get('boss_tier_1');
		mutate(book);
		assert.throws(() => buildTimeline(book), /Unsupported or invalid/);
	}
});

test('stake or lower uses result-only presentation; big case reaches banner', () => {
	assert.equal(tierFor(100).name, 'Result');
	assert.equal(tierFor(2800).banner, true);
});
