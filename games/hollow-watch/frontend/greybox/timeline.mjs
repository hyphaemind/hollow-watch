export const cases = {
	no_win: 'No win', small_win: 'Small win', big_win: 'Big win', two_scatter_tease: 'Two-scatter tease', disconnect_mid_round: 'Two-shot groups / resume',
	night_watch_0_elder: 'Night Watch: 0 Elders', night_watch_1_elder: 'Night Watch: 1 Elder',
	night_watch_2_elder: 'Night Watch: 2 Elders', night_watch_3_elder: 'Eclipse Watch: 3 Elders',
	night_watch_retrigger: 'Night Watch: retrigger', bullet_hole_cap: 'Night Watch: hole cap',
	boss_tier_1: 'Boss: 1 clear', boss_tier_2: 'Boss: 2 clears', boss_tier_3: 'Boss: 3 clears', boss_failed: 'Boss: failed',
	descent_win: 'Descent: win', descent_loss: 'Descent: loss', max_win: 'Descent: max win',
};
const tiers = [
	{ id: 'result', max: 100, name: 'Result', ms: 240 }, { id: 'small', max: 500, name: 'Small win', ms: 450 },
	{ id: 'nice', max: 1500, name: 'Nice win', ms: 500 }, { id: 'big', max: 5000, name: 'Big win', ms: 1500, banner: true },
	{ id: 'mega', max: 25000, name: 'Mega win', ms: 1800, banner: true }, { id: 'epic', max: 999999, name: 'Epic win', ms: 2200, banner: true },
	{ id: 'max', max: 1000000, name: 'Max win', ms: 2500, banner: true },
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
const symbol = value => typeof value === 'string' && (value === 'Z3E' || /^[A-Z][0-9]?$/.test(value));
const reelGrid = grid => Array.isArray(grid) && grid.length === 5 &&
	grid.every(c => Array.isArray(c) && c.length === 3 && c.every(symbol));
const maxWin = 1_000_000;
const amount = n => whole(n, maxWin);
const atCell = (grid, [c, r]) => grid[c][r];
const lantern = s => s === 'Z3' || s === 'Z3E';
const scatterList = (cells, grid, matches) => listOf(cells, p => coords(p) && matches(atCell(grid, p))) &&
	cells.length >= 3 && new Set(cells.map(([c]) => c)).size === cells.length;
const uniqueCells = (cells, rule, position = p => p) => Array.isArray(cells) && cells.every(rule) &&
	new Set(cells.map(p => cellId(position(p)))).size === cells.length;
const holeCap = 256;
const holeValue = n => [2, 4, 8, 16, 32, 64, 128, holeCap].includes(n);
const holeList = holes => uniqueCells(holes, h => h && coords(h.cell) && holeValue(h.value), h => h.cell);
const holeAt = (holes, p) => holes.find(h => cellId(h.cell) === cellId(p))?.value ?? 0;
const hasCell = (cells, p) => cells.some(c => cellId(c) === cellId(p));
const checkpoint = e => typeof e.context === 'string' && e.context.trim().length > 0;

// Validate transitions; display the values in the book rather than evaluating a grid,
// selecting a floor outcome, or reconstructing the omitted part of a round.
function nightBeats(book, out, bad) {
	const [base, entry] = book;
	if (!scatterList(entry.scatterCells, base.grid, lantern)) bad();
	const elders = entry.scatterCells.filter(p => atCell(base.grid, p) === 'Z3E').length;
	const eclipse = elders >= 3;
	if (entry.elderCount !== elders || (entry.eclipse ?? false) !== eclipse ||
		entry.spinsAwarded !== [8, 12, 16][entry.scatterCells.length - 3] ||
		!holeList(entry.holes) || entry.holes.length !== (eclipse ? 15 : elders * 3) || entry.holes.some(h => h.value !== 2) ||
		!Array.isArray(entry.stickyWilds) || entry.stickyWilds.length || entry.madness !== 0) bad();
	let feature = { kind: 'nightWatch', grid: base.grid, elderCount: entry.elderCount, eclipse, spin: 0,
		awarded: entry.spinsAwarded, remaining: entry.spinsAwarded, holes: entry.holes, sticky: entry.stickyWilds,
		madness: entry.madness, roundWin: 0, scatter: entry.scatterCells };
	const beat = (phase, ms, changes = {}) => {
		feature = { ...feature, ...changes };
		out.push({ phase, ms, feature });
	};
	beat('night-start', 950);
	out.push({ ack: entry.index });
	let last = entry.type, win;
	const spinOpen = () => ['reveal', 'winInfo', 'bulletHoles'].includes(last);
	for (const e of book.slice(2, -1)) {
		if (last === 'nightWatchEnd') bad();
		switch (e.type) {
			case 'snapshot':
				if (e.feature !== 'nightWatch' || !checkpoint(e) || !whole(e.spinsPlayed, feature.awarded) ||
					e.spinsPlayed <= feature.spin || e.spinsAwarded !== feature.awarded || !holeList(e.holes) ||
					feature.holes.some(h => holeAt(e.holes, h.cell) < h.value) || !uniqueCells(e.stickyWilds, coords) ||
					feature.sticky.some(p => !hasCell(e.stickyWilds, p)) || !whole(e.madness, 12) || e.madness < feature.madness ||
					!amount(e.roundWin) || e.roundWin < feature.roundWin) bad();
				beat('night-checkpoint', 1250, { grid: null, spin: e.spinsPlayed, remaining: e.spinsAwarded - e.spinsPlayed,
					holes: e.holes, sticky: e.stickyWilds, madness: e.madness, roundWin: e.roundWin, context: e.context, scatter: [] });
				break;
			case 'reveal':
				if (e.feature !== 'nightWatch' || !feature.remaining || feature.roundWin === maxWin ||
					e.spin !== feature.spin + 1 || e.spinsRemaining !== feature.remaining - 1 || !reelGrid(e.grid) ||
					feature.sticky.some(p => atCell(e.grid, p) !== 'W')) bad();
				win = null;
				beat('night-spin', 650, { grid: e.grid, spin: e.spin, remaining: e.spinsRemaining, scatter: [] });
				break;
			case 'winInfo':
				if (last !== 'reveal' || !amount(e.roundWin) || !listOf(e.shots, coords) ||
					!listOf(e.wins, w => w && amount(w.amount) && listOf(w.cells, coords) &&
						(w.multiplier == null || Number.isSafeInteger(w.multiplier) && w.multiplier > 0)) ||
					e.roundWin !== feature.roundWin + e.wins.reduce((sum, w) => sum + w.amount, 0)) bad();
				win = e;
				for (const p of e.shots) {
					const target = cellId(p);
					out.push({ phase: 'aim', ms: 100, target }, { phase: 'fire', ms: 35, target },
						{ phase: 'hit', ms: 100, target, credits: [] });
				}
				beat('night-win', 560, { roundWin: e.roundWin, wins: e.wins });
				break;
			case 'bulletHoles': {
				if (last !== 'winInfo' || ('cap' in e && e.cap !== holeCap) || !e.changes?.length ||
					!uniqueCells(e.changes, h => h && coords(h.cell) && hasCell(win.shots, h.cell) &&
						h.before === holeAt(feature.holes, h.cell) && h.value === Math.min(holeCap, (h.before || 1) * 2), h => h.cell)) bad();
				const holes = new Map(feature.holes.map(h => [cellId(h.cell), h]));
				for (const { cell, value } of e.changes) holes.set(cellId(cell), { cell, value });
				beat('night-marks', 800, { holes: [...holes.values()], changes: e.changes, cap: e.cap });
				break;
			}
			case 'nightWatchRetrigger':
				if (!spinOpen() || feature.roundWin === maxWin || !scatterList(e.scatterCells, feature.grid, lantern) ||
					e.addedSpins !== 5 || e.spinsAwarded !== feature.awarded + e.addedSpins ||
					e.spinsRemaining !== feature.remaining + e.addedSpins || !holeList(e.holes) || e.holes.length !== feature.holes.length ||
					e.holes.some(h => holeAt(feature.holes, h.cell) !== h.value) ||
					!uniqueCells(e.stickyWilds, p => coords(p) && atCell(feature.grid, p) === 'W') ||
					feature.sticky.some(p => !hasCell(e.stickyWilds, p)) || e.madness !== feature.madness) bad();
				beat('night-retrigger', 1000, { awarded: e.spinsAwarded, remaining: e.spinsRemaining, added: e.addedSpins,
					holes: e.holes, sticky: e.stickyWilds, madness: e.madness, scatter: e.scatterCells });
				break;
			case 'nightWatchEnd':
				if (e.spinsRemaining !== feature.remaining || !(e.reason === 'spinsExhausted' && !feature.remaining && feature.roundWin < maxWin ||
					e.reason === 'maxWin' && feature.roundWin === maxWin)) bad();
				beat('night-end', 750, { reason: e.reason, scatter: [] });
				break;
			default: bad();
		}
		out.push({ ack: e.index });
		last = e.type;
	}
	if (last !== 'nightWatchEnd') bad();
	return feature.roundWin;
}

function descentBeats(book, out, bad) {
	const [base, entry] = book;
	if (!scatterList(entry.scatterCells, base.grid, s => s === 'Z4') || entry.scatterCells.length !== 3 ||
		entry.scatterCells.some(([c]) => c % 2 !== 0) ||
		entry.floorCount !== 10 || entry.floor !== 0 || entry.pot !== 0 || entry.bullets !== 0) bad();
	let feature = { kind: 'descent', floorCount: entry.floorCount, floor: entry.floor, pot: entry.pot, bullets: entry.bullets };
	const beat = (phase, ms, changes = {}) => {
		feature = { ...feature, ...changes };
		out.push({ phase, ms, feature });
	};
	beat('descent-start', 950);
	out.push({ ack: entry.index });
	let last = entry.type;
	for (const e of book.slice(2, -1)) {
		if (last === 'descentEnd') bad();
		const stopped = feature.survived === false || feature.floor === feature.floorCount || feature.pot === maxWin;
		switch (e.type) {
			case 'snapshot':
				if (stopped || e.feature !== 'descent' || !checkpoint(e) || !whole(e.floor, feature.floorCount - 1) ||
					e.floor <= feature.floor || !amount(e.pot) || e.pot < feature.pot || e.pot === maxWin || !whole(e.bullets, 1)) bad();
				beat('descent-checkpoint', 1250, { floor: e.floor, pot: e.pot, bullets: e.bullets, context: e.context, outcome: null });
				break;
			case 'descentFloor': {
				if (stopped || e.floor !== feature.floor + 1 || e.potBefore !== feature.pot || e.bulletsBefore !== feature.bullets ||
					!amount(e.potAfter) || !whole(e.bulletsAfter, 1) || typeof e.survived !== 'boolean') bad();
				if (e.outcome === 'lurker') {
					if (e.survived !== (e.bulletsBefore > 0) || e.bulletsAfter !== 0 || e.potAfter !== e.potBefore ||
						'amount' in e || 'uncappedAmount' in e) bad();
				} else if (e.outcome === 'ammo') {
					if (!e.survived || e.bulletsAfter !== e.bulletsBefore || !amount(e.amount) || e.amount === 0 ||
						e.potAfter !== e.potBefore + e.amount || ('uncappedAmount' in e &&
							(!Number.isSafeInteger(e.uncappedAmount) || e.uncappedAmount <= e.amount || e.potAfter !== maxWin))) bad();
				} else bad();
				beat('descent-floor', 1150, { floor: e.floor, outcome: e.outcome, pot: e.potAfter, potBefore: e.potBefore,
					bullets: e.bulletsAfter, bulletsBefore: e.bulletsBefore, survived: e.survived,
					credit: e.amount, uncappedAmount: e.uncappedAmount });
				break;
			}
			case 'descentEnd': {
				const reason = feature.survived === false ? 'lurker' : feature.pot === maxWin ? 'maxWin' : 'bottomReached';
				if (last !== 'descentFloor' || !stopped || e.reason !== reason || e.floor !== feature.floor || e.amount !== feature.pot) bad();
				beat('descent-end', 850, { reason: e.reason, roundWin: e.amount });
				break;
			}
			default: bad();
		}
		out.push({ ack: e.index });
		last = e.type;
	}
	if (last !== 'descentEnd') bad();
	return feature.roundWin;
}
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

export const baseApproach = { first: 950, repeat: 550, reduced: 180, anticipation: 720 };
export const baseLanding = { gap: 150, open: 140, emerge: 220, ready: 300 };
export const baseSettle = { dim: 55, closed: 180, lamp: .30 };

export function buildTimeline(book) {
	const bad = () => { throw new Error('Unsupported or invalid P1 book.'); };
	if (!Array.isArray(book) || book.length < 2 || book[0]?.type !== 'reveal' || book.at(-1)?.type !== 'finalWin') bad();
	if (book.some((e, i) => e?.index !== i)) bad();
	const { grid } = book[0];
	if (!reelGrid(grid)) bad();
	const cue = book[1]?.type === 'anticipate' ? book[1] : null;
	if (cue && (!listOf(cue.scatterCells, p => coords(p) && grid[p[0]][p[1]] === 'Z3') ||
		new Set(cue.scatterCells.map(cellId)).size < 2 || !listOf(cue.pendingReels, n => whole(n, 4)) ||
		new Set(cue.pendingReels).size !== cue.pendingReels.length || typeof cue.triggered !== 'boolean' ||
		cue.pendingReels.some(c => cue.scatterCells.some(([sc]) => sc >= c)))) bad();
	const hunt = book[1]?.type === 'bossStart';
	const out = [{ phase: 'advance', ms: baseApproach.first, grid }];
	for (let column = 0; column < 5; column++) {
		if (cue?.pendingReels.includes(column)) out.push({ phase: 'anticipate', ms: baseApproach.anticipation, scatter: cue.scatterCells.map(cellId), column });
		out.push({ phase: 'land', ms: !hunt && column === 4 ? baseLanding.ready : baseLanding.gap, column });
	}
	out.push({ ack: 0 });
	const end = book.at(-1);
	if (!amount(end.amount)) bad();
	const quietBase = end.amount <= 100;
	const winners = new Set();
	const continuation = { nightWatchStart: nightBeats, descentStart: descentBeats, bossStart: bossBeats };
	const featureBeats = Object.hasOwn(continuation, book[1].type) ? continuation[book[1].type] : null;
	let roundWin = featureBeats ? featureBeats(book, out, bad) : 0;
	for (const event of featureBeats ? [] : book.slice(1, -1)) {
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
	const paidCells = [...winners];
	out.push({ phase: 'tier', ...tierFor(end.amount), amount: end.amount, winners: paidCells },
		{ phase: 'settled', ms: hunt ? 145 : baseSettle.closed, winners: paidCells }, { ack: end.index });
	return out;
}
