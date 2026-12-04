import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { buildTimeline, cases } from './timeline.mjs';
const books = JSON.parse(readFileSync(new URL('../../mock/outcomes.json', import.meta.url))).cases;
const get = key => structuredClone(books[key].events);

test('every recorded selector option plays exactly its indexed records and final multiplier', () => {
 assert.deepEqual(Object.keys(cases).sort(), Object.keys(books).sort());
 for (const [name, fixture] of Object.entries(books)) {
  const beats = buildTimeline(fixture.events);
  assert.deepEqual(beats.flatMap(s => 'ack' in s ? [s.ack] : []), fixture.events.map(e => e.index), name);
  assert.equal(beats.find(s => s.phase === 'tier').amount, fixture.payoutMultiplier, name);
 }
});

test('Descent shows only recorded floors, checkpoints, spent bullet, loss and credited cap', () => {
 for (const key of ['descent_win', 'descent_loss', 'max_win']) {
  const book = get(key), beats = buildTimeline(book);
  assert.deepEqual(beats.filter(s => s.phase === 'descent-floor').map(s => s.feature.floor), book.filter(e => e.type === 'descentFloor').map(e => e.floor));
  assert.deepEqual(beats.filter(s => s.phase === 'descent-checkpoint').map(s => s.feature.floor), book.filter(e => e.type === 'snapshot').map(e => e.floor));
  const exit = beats.find(s => s.phase === 'descent-end').feature;
  assert.equal(exit.reason, book.at(-2).reason);
  assert.equal(exit.roundWin, book.at(-1).amount);
 }
 const [lurker, ammo] = buildTimeline(get('descent_win')).filter(s => s.phase === 'descent-floor').map(s => s.feature);
 assert.deepEqual([lurker.bulletsBefore, lurker.bullets, lurker.survived, ammo.pot], [1, 0, true, 4500]);
 const cap = buildTimeline(get('max_win')).find(s => s.phase === 'descent-floor').feature;
 assert.deepEqual([cap.credit, cap.uncappedAmount, cap.pot], [10000, 20000, 1000000]);
});

const reject = (name, key, mutate) => test(name, () => {
 const book = get(key);
 buildTimeline(book); // Invalid cases must not pass just because the whole mode is unsupported.
 mutate(book);
 assert.throws(() => buildTimeline(book), /invalid/);
});
reject('Descent rejects a trigger sigil on the wrong reel', 'descent_loss', b => {
 b[0].grid[1][0] = 'Z4';
 b[0].grid[2][1] = 'L2';
 b[1].scatterCells[1] = [1,0];
});
reject('Descent rejects a floor gap without a checkpoint', 'descent_win', b => b[3].floor--);
reject('Descent rejects stale pot and bullet state', 'descent_win', b => b[3].potBefore++);
reject('Descent rejects survival without a bullet', 'descent_loss', b => b[2].survived = true);
reject('Descent rejects uncapped credit replacing capped credit', 'max_win', b => b[3].amount = b[3].uncappedAmount);
reject('Descent rejects a false terminal payout', 'descent_win', b => b.at(-2).amount++);
reject('Night Watch rejects a missing locked wild', 'night_watch_retrigger', b => b[6].grid[4][2] = 'M3');
reject('Night Watch rejects an incorrect Elder count', 'night_watch_3_elder', b => b[1].elderCount--);
reject('Night Watch rejects stale retrigger state', 'night_watch_retrigger', b => b[4].spinsRemaining--);
reject('Night Watch rejects an over-cap mark', 'bullet_hole_cap', b => b[5].changes[0].value = 512);
reject('Night Watch rejects a checkpoint that drops recorded stickies', 'night_watch_retrigger', b => b[5].stickyWilds = []);

test('Night Watch plays all recorded spins, restores checkpoint holes and never invents omitted spins', () => {
 for (const [name, fixture] of Object.entries(books).filter(([,v]) => v.events[1]?.type === 'nightWatchStart')) {
  const book = fixture.events, beats = buildTimeline(book);
  assert.ok(Object.hasOwn(cases,name));
  assert.deepEqual(beats.filter(s=>s.phase==='night-spin').map(s=>s.feature.grid), book.filter(e=>e.type==='reveal' && e.feature).map(e=>e.grid));
  assert.deepEqual(beats.filter(s=>'ack' in s).map(s=>s.ack),book.map(e=>e.index));
  assert.equal(beats.find(s=>s.phase==='tier').amount,fixture.payoutMultiplier);
 }
 const cap=buildTimeline(get('bullet_hole_cap'));
 assert.equal(cap.find(s=>s.phase==='night-checkpoint').feature.holes[0].value,128);
 assert.equal(cap.filter(s=>s.phase==='night-marks').at(-1).feature.holes[0].value,256);
 const re=buildTimeline(get('night_watch_retrigger')).find(s=>s.phase==='night-retrigger');
 assert.equal(re.feature.remaining,5); assert.deepEqual(re.feature.sticky,[[4,2]]);
});
test('Night Watch refuses a stale hole, false final credit or skipped spin',()=>{
 for(const change of [b=>b[5].changes[0].before=16,b=>b.at(-1).amount++,b=>b[3].spin--]) {
  const b=get('bullet_hole_cap');change(b);assert.throws(()=>buildTimeline(b),/invalid/);
 }
});
