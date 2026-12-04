export const cases = {
	no_win: 'No win', small_win: 'Small win', big_win: 'Big win', two_scatter_tease: 'Two-scatter tease', disconnect_mid_round: 'Two-shot groups / resume',
	boss_tier_1: 'Boss: 1 clear', boss_tier_2: 'Boss: 2 clears', boss_tier_3: 'Boss: 3 clears', boss_failed: 'Boss: failed',
};
const tiers = [
	{ id: 'result', max: 100, name: 'Result', ms: 500 }, { id: 'small', max: 500, name: 'Small win', ms: 1200 },
	{ id: 'nice', max: 1500, name: 'Nice win', ms: 2000 }, { id: 'big', max: 5000, name: 'Big win', ms: 5000, banner: true },
	{ id: 'mega', max: 25000, name: 'Mega win', ms: 7500, banner: true }, { id: 'epic', max: 999999, name: 'Epic win', ms: 10500, banner: true },
	{ id: 'max', max: 1000000, name: 'Max win', ms: 15000, banner: true },
];
export const tierFor = amount => tiers.find(t => amount <= t.max);
const thresholds = tiers.slice(0, -1).map(t => t.max + 1);

// Give each crossed tier a visible interval, even if the target is much larger.
export function countFrame(target, progress, reduced = false) {
	if (reduced || target <= 100 || progress >= 1) return target;
	const stops = [0, ...thresholds.filter(n => n < target), target];
	const u = Math.max(0, progress) * (stops.length - 1);
	const i = Math.floor(u);
	const delta = stops[i + 1] - stops[i];
	return stops[i] + Math.min(delta - 1, Math.floor(delta * (1 - (1 - (u - i)) ** 2)));
}
export const cellId = ([c, r]) => c * 3 + r;
const whole = (n, max) => Number.isSafeInteger(n) && n >= 0 && n <= max;
const coords = a => Array.isArray(a) && a.length === 2 && whole(a[0], 4) && whole(a[1], 2);
const listOf = (a, rule) => Array.isArray(a) && a.length > 0 && a.every(rule);
const symbol = value => typeof value === 'string' && /^[A-Z][0-9]?$/.test(value);
const amount = n => whole(n, 1_000_000);
const firingCell = p => coords(p) && p[0] < 2;
const firingSymbol = value => value === null || ['W', 'Z1', 'Z2'].includes(value);
const firingGrid = grid => Array.isArray(grid) && grid.length === 2 &&
	grid.every(col => Array.isArray(col) && col.length === 3 && col.every(firingSymbol));

function bossBeats(book, out, bad) {
	// Each beat carries the recorded state at that point. Reapplying a prefix
	// on resume needs neither damage simulation nor a running bounty sum.
	let boss, last;
	for (const e of book.slice(1, -1)) {
		switch (e.type) {
			case 'bossStart':
				if (!(boss ? last === 'bossTierClear' && e.tier === boss.tier + 1 : e.tier === 1) ||
					!whole(e.tier, 3) || !amount(e.hp) || !e.hp || e.hp !== e.maxHp || e.roundsRemaining !== 3 ||
					!amount(e.bounty) || e.banked !== (boss?.banked ?? 0)) bad();
				boss = { tier: e.tier, maxHp: e.maxHp, hp: e.hp, roundsRemaining: e.roundsRemaining, bounty: e.bounty, banked: e.banked };
				out.push({ phase: 'boss-breach', ms: 800, boss });
				break;
			case 'bossDamage': {
				if (!['bossStart', 'bossDamage'].includes(last) || e.tier !== boss.tier || !boss.hp || !boss.roundsRemaining ||
					e.hpBefore !== boss.hp || !whole(e.hpAfter, e.hpBefore) || !whole(e.roundsRemaining, 3) ||
					!amount(e.damage) || !firingGrid(e.firingGrid) || !Array.isArray(e.shots) ||
					!e.shots.every(p => firingCell(p) && ['W', 'Z1'].includes(e.firingGrid[p[0]][p[1]])) ||
					!Array.isArray(e.multipliers) || !e.multipliers.every(m => m && firingCell(m.cell) &&
						e.firingGrid[m.cell[0]][m.cell[1]] === 'Z2' && amount(m.value) && m.value > 0) ||
					(e.damage > 0 ? !e.shots.length || e.hpAfter >= e.hpBefore : e.shots.length || e.hpAfter !== e.hpBefore)) bad();
				boss = { ...boss, firingGrid: e.firingGrid, multipliers: e.multipliers, damage: null };
				out.push({ phase: 'boss-grid', ms: 300, boss });
				for (const p of e.shots) {
					const target = cellId(p);
					out.push({ phase: 'aim', ms: 100, target, boss }, { phase: 'fire', ms: 90, target, credits: [], boss });
				}
				boss = { ...boss, hp: e.hpAfter, roundsRemaining: e.roundsRemaining, damage: e.damage };
				out.push({ phase: 'boss-impact', ms: 420, boss, hpBefore: e.hpBefore });
				break;
			}
			case 'bossTierClear':
				if (last !== 'bossDamage' || e.tier !== boss.tier || boss.hp !== 0 ||
					e.bounty !== boss.bounty || !amount(e.banked) || e.banked < boss.banked) bad();
				boss = { ...boss, banked: e.banked };
				out.push({ phase: 'boss-clear', ms: 900, boss, credit: e.bounty });
				break;
			case 'bossEnd': {
				const cleared = last === 'bossTierClear' && boss.tier === 3 && e.reason === 'allTiersCleared';
				const exhausted = last === 'bossDamage' && boss.hp > 0 && boss.roundsRemaining === 0 && e.reason === 'roundsExhausted';
				if (!(cleared || exhausted) || e.tier !== boss.tier || e.hp !== boss.hp ||
					e.roundsRemaining !== boss.roundsRemaining || e.banked !== boss.banked) bad();
				boss = { ...boss, reason: e.reason };
				out.push({ phase: 'boss-exit', ms: 750, boss });
				break;
			}
			default: bad();
		}
		out.push({ ack: e.index });
		last = e.type;
	}
	if (last !== 'bossEnd') bad();
	return boss.banked;
}

export const baseLanding = { gap: 150, open: 140, emerge: 220, ready: 300 };
export const baseSettle = { dim: 55, closed: 180, lamp: .30 };

export function buildTimeline(book) {
	const bad = () => { throw new Error('Unsupported or invalid P1 book.'); };
	if (!Array.isArray(book) || book.length < 2 || book[0]?.type !== 'reveal' || book.at(-1)?.type !== 'finalWin') bad();
	if (book.some((e, i) => e?.index !== i)) bad();
	const { grid } = book[0];
	if (!Array.isArray(grid) || grid.length !== 5 || !grid.every(c => Array.isArray(c) && c.length === 3 && c.every(symbol))) bad();
	const cue = book[1]?.type === 'anticipate' ? book[1] : null;
	if (cue && (!listOf(cue.scatterCells, p => coords(p) && grid[p[0]][p[1]] === 'Z3') ||
		new Set(cue.scatterCells.map(cellId)).size < 2 || !listOf(cue.pendingReels, n => whole(n, 4)) ||
		new Set(cue.pendingReels).size !== cue.pendingReels.length || typeof cue.triggered !== 'boolean' ||
		cue.pendingReels.some(c => cue.scatterCells.some(([sc]) => sc >= c)))) bad();
	const hunt = book[1]?.type === 'bossStart';
	const out = [{ phase: 'advance', ms: 1500, grid }];
	for (let column = 0; column < 5; column++) {
		if (cue?.pendingReels.includes(column)) out.push({ phase: 'anticipate', ms: 1050, scatter: cue.scatterCells.map(cellId), column });
		out.push({ phase: 'land', ms: !hunt && column === 4 ? baseLanding.ready : baseLanding.gap, column });
	}
	out.push({ ack: 0 });
	const end = book.at(-1);
	if (!amount(end.amount)) bad();
	const quietBase = end.amount <= 100;
	const winners = new Set();
	let roundWin = hunt ? bossBeats(book, out, bad) : 0;
	for (const event of hunt ? [] : book.slice(1, -1)) {
		if (event === cue) { out.push({ ack: event.index }); continue; }
		if (event.type !== 'winInfo' || !amount(event.roundWin) || event.roundWin < roundWin || !listOf(event.shots, coords) ||
			!listOf(event.wins, w => w && amount(w.amount) && listOf(w.cells, coords))) bad();
		const fast = event.shots.length >= 9;
		for (const win of event.wins) if (win.amount > 0) win.cells.forEach(p => winners.add(cellId(p)));
		for (const [i, spot] of quietBase ? [] : event.shots.entries()) {
			const target = cellId(spot);
			const credits = event.wins.filter(w => cellId(w.cells.at(-1)) === target && !event.shots.slice(i + 1).some(p => cellId(p) === target));
			out.push({ phase: 'aim', ms: fast ? 40 : 100, target }, { phase: 'fire', ms: fast ? 15 : 20, target });
			if (!fast) out.push({ phase: 'impact', ms: 35, target });
			out.push({ phase: 'hit', ms: 25, target, credits });
		}
		roundWin = event.roundWin;
		out.push({ phase: 'subtotal', ms: 0, amount: roundWin }, { ack: event.index });
	}
	if (end.amount !== roundWin) bad();
	out.push({ phase: 'tier', ...tierFor(end.amount), amount: end.amount },
		{ phase: 'settled', ms: hunt ? 145 : baseSettle.closed, winners: [...winners] }, { ack: end.index });
	return out;
}
