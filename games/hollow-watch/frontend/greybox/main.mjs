import { mountWatch } from './watch.mjs';
import { AgXToneMapping, PCFSoftShadowMap, REVISION, SRGBColorSpace, WebGLRenderer } from 'three';
import layout from '../../layout/hollow-watch-layout.json';
import { buildWorld } from './scene.mjs';
import { project } from './layout.mjs';
import { baseApproach, baseLanding, buildTimeline, cases, cellId, countFrame } from './timeline.mjs';
import { makeCues } from './cues.mjs';
import { makeGradePass } from './boss-grade.mjs';
import { canSkipResult, landingFrame } from './ui-motion.mjs';
import { symbolArt, symbolLabel } from './ui-symbols.mjs';
import { prepareHarborArt } from './world-textures.mjs';
import gullWing from './art/gull-wing-horror.webp?inline';
import tideCrawler from './art/tide-crawler.webp?inline';
import bottomFeeder from './art/bottom-feeder.webp?inline';
import harborBrick from './art/harbor-brick.webp?inline';
import harborCobbles from './art/harbor-cobbles.webp?inline';
import harborPlaster from './art/harbor-plaster.webp?inline';
import harborSkyWide from './art/harbor-sky-wide.webp?inline';
import harborSkyTall from './art/harbor-sky-tall.webp?inline';
import recorded from 'virtual:recorded-preview';
import './style.css';

const $ = id => document.getElementById(id);
const stage = $('stage');
const spin = $('spin');
const sound = $('sound');
const cues = makeCues();
const soundKey = 'hw-greybox-sound';
let wantsSound = false;
try { wantsSound = localStorage.getItem(soundKey) === 'on'; } catch { /* optional preference */ }
const replay = $('replay');
const menu = $('case');
const status = $('status');
const banner = $('banner');
const win = $('win');
const glyphs = $('glyphs');
const portraits = { M1: gullWing, M2: tideCrawler, M3: bottomFeeder };
const bossHud = $('boss-hud');
const bossHp = $('boss-hp');
const nightHud = $('night-hud');
const nightLog = $('night-log');
const nightBoard = $('night-board');
const descentHud = $('descent-hud');
const descentReveal = $('descent-reveal');
const descentRail = $('descent-rail');
const nightCells = Array.from({ length: 15 }, () => {
	const element = document.createElement('span');
	element.setAttribute('role', 'listitem');
	return nightBoard.appendChild(element);
});
const media = matchMedia('(prefers-reduced-motion: reduce)');
const publicPreview = import.meta.env.MODE === 'preview-public';
const wallet = 'http://127.0.0.1:8787';
const labels = Array.from({ length: 15 }, () => {
	const element = document.createElement('div');
	element.className = 'cell-seal';
	element.hidden = true;
	element.setAttribute('role', 'img');
	element.innerHTML = '<div class="cell-face"></div><div class="cell-tags" aria-hidden="true"><span class="cell-lock"></span><span class="cell-hole"></span><span class="cell-boost"></span></div>';
	glyphs.appendChild(element);
	const [lock, holeTag, boostTag] = element.lastElementChild.children;
	return { element, face: element.firstElementChild, lock, holeTag, boostTag };
});
const multiplier = amount => `${(amount / 100).toFixed(2)}x`;
const clock = () => performance.now();
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const initial = phase => ({ phase, since: clock(), grid: null, landed: [], hits: new Set(), hitTimes: new Map(), scatter: new Set() });
const diag = { revision: REVISION, trace: [], samples: [] };
if (!publicPreview) window.greybox = diag;
let state = initial('idle');
let renderer, world, look = null, settings = null, session, busy = true, tier, requestBusy, hasApproached = false;
let nightTally, presentedWin = 0, bannerSince;
// Boss Hunt frame grade, built the first time a Boss beat is drawn. Base never uses it.
let watch;
let gradePass = null;
let currency;

function setPhase(phase, text, detail = {}) {
	stage.dataset.phase = state.phase = phase;
	state.since = clock();
	if (text) status.textContent = text;
	status.toggleAttribute('data-toasted', phase.startsWith('descent-'));
	nightHud.toggleAttribute('data-retrigger', phase === 'night-retrigger');
	drawSpinLabel();
	if (busy) diag.trace.push({ phase, ms: Math.round(state.since - diag.start), ...(state.target == null ? {} : { target: state.target }), ...detail });
}
function cellText(c, r) {
	const symbol = state.grid?.[c]?.[r];
	const boost = cellBoost(c * 3 + r);
	return boost == null ? symbol : `${symbol} ×${boost}`;
}
const cellBoost = id => state.boss?.multipliers?.find(m => cellId(m.cell) === id)?.value;
function updateGrid() {
	$('grid').textContent = state.grid && state.landed.length ? Array.from({ length: 3 }, (_, r) =>
		Array.from({ length: state.boss ? 2 : 5 }, (_, c) => (state.landed[c] == null ? '·' : cellText(c, r) || '·').padEnd(state.boss ? 9 : 3)).join(' ')).join('\n') :
		state.feature?.kind === 'nightWatch' ? 'Recorded checkpoint · No grid returned.' : 'No reels landed yet.';
}
function showBoss(step, snap) {
	const boss = state.boss = step.boss;
	stage.toggleAttribute('data-boss', Boolean(boss));
	bossHud.hidden = !boss;
	if (!boss) return;
	const fraction = n => `${n / boss.maxHp * 100}%`;
	bossHp.style.setProperty('--hp', fraction(boss.hp));
	bossHp.style.setProperty('--trail', fraction(media.matches || snap ? boss.hp : step.hpBefore ?? boss.hp));
	bossHp.setAttribute('aria-valuemax', boss.maxHp);
	bossHp.setAttribute('aria-valuenow', boss.hp);
	bossHp.lastElementChild.textContent = `${boss.hp} / ${boss.maxHp} HP`;
	$('boss-rounds').textContent = `${boss.roundsRemaining} ${boss.roundsRemaining === 1 ? 'round' : 'rounds'}`;
	$('boss-bank').textContent = `Banked ${multiplier(boss.banked)}`;
}
function featureDetail(id, text) {
	const line = $(id);
	line.textContent = text;
	line.hidden = !text;
}
function showFeature(step, snap) {
	const f = state.feature = step?.feature;
	const night = f?.kind === 'nightWatch';
	nightHud.hidden = !night;
	nightLog.hidden = true;
	descentHud.hidden = f?.kind !== 'descent';
	descentReveal.hidden = true;
	if (!f) { delete stage.dataset.feature; return; }
	stage.dataset.feature = f.kind;
	let message, detail = '', outcome;
	if (night) {
		$('night-title').textContent = f.eclipse ? 'Eclipse Watch' : 'Night Watch';
		$('night-count').textContent = `${f.spin}/${f.awarded} played · ${f.remaining} left`;
		$('night-elders').textContent = f.elderCount;
		$('night-wilds').textContent = f.sticky.length;
		$('night-madness').textContent = f.madness;
		nightBoard.hidden = Boolean(f.grid);
		state.nightHoles = new Map(f.holes.map(h => [cellId(h.cell), h.value]));
		state.nightSticky = new Set(f.sticky.map(cellId));
		state.nightScatter = new Set(f.scatter.map(cellId));
		for (const [i, element] of nightCells.entries()) {
			const col = i % 5, row = Math.floor(i / 5), id = cellId([col, row]);
			const hole = state.nightHoles.get(id), sticky = state.nightSticky.has(id);
			element.textContent = [sticky ? 'W' : '', hole ? `×${hole}` : ''].filter(Boolean).join(' ') || '–';
			element.toggleAttribute('data-marked', !!hole);
			element.toggleAttribute('data-sticky', sticky);
			element.title = `Reel ${col + 1}, row ${row + 1}: ${hole ? `hole ×${hole}` : 'no hole'}${sticky ? ', sticky wild' : ''}`;
			element.setAttribute('aria-label', element.title);
		}
		if (['night-start', 'night-spin', 'night-checkpoint'].includes(step.phase)) {
			state.grid = f.grid;
			state.hits.clear(); state.hitTimes.clear();
			state.landed = f.grid ? Array(5).fill(snap || step.phase === 'night-start' ? -Infinity : clock()) : [];
			updateGrid();
		}
		if (step.phase === 'night-start') message = f.elderCount ? 'Elder Lanterns seeded bullet holes' : 'Lanterns trigger free spins';
		if (step.phase === 'night-spin') message = `Free spin ${f.spin}`;
		if (step.phase === 'night-checkpoint') { message = 'Recorded checkpoint'; detail = f.context; }
		if (step.phase === 'night-win') {
			message = `Recorded win · ${multiplier(f.roundWin)} total`;
			detail = f.wins.map(w => `+${multiplier(w.amount)}${w.multiplier == null ? '' : ` (×${w.multiplier})`}`).join(' · ');
		}
		if (step.phase === 'night-marks') {
			message = f.cap && f.changes.some(h => h.value === f.cap) ? `Bullet holes capped at ×${f.cap}` : 'Bullet holes updated';
		}
		if (step.phase === 'night-retrigger') message = `Lantern retrigger · +${f.added} spins`;
		if (step.phase === 'night-end') message = f.reason === 'maxWin' ? 'Maximum win reached' : 'Free spins complete';
		if (step.phase === 'night-win' && !snap && !media.matches && f.roundWin > presentedWin) {
			nightTally = { from: presentedWin, amount: f.roundWin, at: clock(), ms: step.ms };
		} else {
			nightTally = null;
			showWin(f.roundWin);
		}
		featureDetail('night-detail', detail);
		nightLog.hidden = nightBoard.hidden && !detail;
	} else {
		$('descent-count').textContent = `Floor ${f.floor} / ${f.floorCount}`;
		$('descent-pot').textContent = multiplier(f.pot);
		$('descent-bullets').textContent = f.bullets;
		while (descentRail.children.length < f.floorCount) descentRail.appendChild(document.createElement('i'));
		for (const [i, mark] of [...descentRail.children].entries()) {
			mark.hidden = i >= f.floorCount;
			mark.toggleAttribute('data-current', i + 1 === f.floor);
		}
		if (step.phase === 'descent-start') message = 'Sigils open the stairwell';
		if (step.phase === 'descent-checkpoint') { message = 'Recorded checkpoint'; detail = f.context; outcome = 'checkpoint'; }
		if (step.phase === 'descent-floor') {
			outcome = f.outcome;
			if (f.outcome === 'ammo') {
				message = `Ammo · +${multiplier(f.credit)} to pot`;
				if (f.uncappedAmount != null) { detail = `Before cap: +${multiplier(f.uncappedAmount)}`; outcome = 'cap'; }
			} else {
				message = f.survived ? 'Lurker repelled · spare bullet spent' : 'Lurker · no spare bullet';
				if (!f.survived) outcome = 'loss';
			}
		}
		if (step.phase === 'descent-end') {
			message = { bottomReached: 'Bottom reached', lurker: 'Descent stopped by a Lurker', maxWin: 'Maximum win reached' }[f.reason];
			detail = `${multiplier(f.roundWin)} banked`;
			outcome = f.reason;
		}
		featureDetail('descent-detail', detail);
		descentReveal.dataset.outcome = outcome ?? 'enter';
		descentReveal.textContent = message;
		descentReveal.hidden = false;
	}
	setPhase(step.phase, message, { snap, feature: f });
}
function setBusy(value) {
	busy = value;
	spin.disabled = menu.disabled = value;
	replay.disabled = value;
	watch?.lock(value);
	drawSpinLabel();
}
function drawSpinLabel() {
	const text = !busy ? publicPreview || settings ? 'Spin' : 'Connect' :
		tier ? tier.final ? 'Close result' : 'Skip count' :
		['advance', 'land', 'anticipate', 'boss-grid', 'night-spin'].includes(state.phase) ? 'Spinning' : 'Playing round';
	const caption = watch && busy ? tier ? 'Skip' : '•••' : text;
	if (spin.textContent !== caption) spin.textContent = caption;
}
function showWin(amount) {
	if (amount === presentedWin) return;
	presentedWin = amount;
	win.textContent = multiplier(amount);
	win.toggleAttribute('data-profit', amount > 100);
}
function showBalance(balance) {
	currency = new Intl.NumberFormat('en', { style: 'currency', currency: balance.currency });
	$('balance').textContent = currency.format(balance.amount / 1e6);
}
async function receive(path, data) {
	const response = await fetch(`${wallet}${path}`, data === undefined ? { signal: AbortSignal.timeout(7000) } : {
		method: 'POST', headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ sessionID: session, ...data }), signal: AbortSignal.timeout(7000),
	});
	if (!response.ok) throw new Error(`Local wallet returned ${response.status}.`);
	return response.json();
}
function trace(detail) { diag.trace.push({ ...detail, ms: Math.round(clock() - diag.start) }); }

function playCue(event) {
	if (cues.play(event) && !publicPreview) trace({ audio: event.phase });
}

function drawSoundButton() {
	sound.setAttribute('aria-pressed', String(cues.enabled));
}

async function toggleSound() {
	sound.disabled = true;
	try {
		if (cues.enabled) { cues.mute(); wantsSound = false; }
		else wantsSound = await cues.enable();
		try { localStorage.setItem(soundKey, wantsSound ? 'on' : 'off'); } catch { /* session toggle still works */ }
		drawSoundButton();
	} finally { sound.disabled = false; }
}

function resize() {
	const { clientWidth: w, clientHeight: h } = stage;
	if (!w || !h) return;
	const mode = w >= h ? '16x9' : '9x16';
	world?.dispose();
	world = buildWorld(layout, mode, w, look);
	diag.grade = world.grade;
	renderer.setSize(w, h, false);
	diag.frame = { mode, width: w, height: h, camera: world.camera.name };
}
function drawCell(label, cell, at, reduced) {
	const { column, row } = cell.a;
	const id = column * 3 + row;
	const code = state.grid?.[column]?.[row];
	const { element, face, lock, holeTag, boostTag } = label;
	const hidden = !code || (watch ? !(state.landed[column] <= at) : !cell.actor.visible);
	if (element.hidden !== hidden) element.hidden = hidden;
	if (hidden) return;
	const [x, y] = watch ? [.5,.5] : project(world.camera, cell.base);
	if (label.x !== x || label.y !== y) {
		element.style.left = `${x * 100}%`;
		element.style.top = `${y * 100}%`;
		label.x = x; label.y = y;
	}
	const start = state.landed[column];
	const age = at - start - (state.base !== false && !state.boss ? baseLanding.emerge : 30);
	const frame = landingFrame(age, reduced);
	if (label.frame !== frame) {
		element.style.setProperty('--drop', `${frame.y}%`);
		element.style.setProperty('--squash', frame.squash);
		element.style.opacity = frame.opacity;
		label.frame = frame;
	}
	if (label.code !== code) {
		const art = symbolArt(code);
		const portrait = portraits[code];
		if (watch) {
			face.innerHTML = watch.faceFor(code);
			element.dataset.symbol = code;
		}
		else if (portrait) face.innerHTML = `<img src="${portrait}" alt="" draggable="false">`;
		else if (art) face.innerHTML = art.svg;
		else face.textContent = code;
		element.toggleAttribute('data-portrait', Boolean(portrait));
		element.dataset.finish = art?.finish ?? 'brass';
		label.code = code;
		label.description = null;
	}
	const sticky = state.nightSticky?.has(id) ?? false;
	const scatter = state.nightScatter?.has(id) || (state.phase === 'anticipate' && state.scatter.has(id));
	const hole = state.nightHoles?.get(id);
	const boost = cellBoost(id);
	const selected = (state.phase === 'settled' || state.winners?.size ? state.winners : state.hits).has(id);
	const marks = `${sticky}/${scatter}/${hole}/${boost}/${selected}`;
	if (label.description !== marks) {
		element.toggleAttribute('data-sticky', sticky);
		element.toggleAttribute('data-scatter', scatter);
		element.toggleAttribute('data-selected', selected);
		lock.hidden = !sticky;
		holeTag.hidden = hole == null;
		holeTag.textContent = hole == null ? '' : `×${hole}`;
		boostTag.hidden = boost == null;
		boostTag.textContent = boost == null ? '' : `×${boost}`;
		const description = symbolLabel(code, { sticky, scatter, hole, boost });
		element.setAttribute('aria-label', description);
		element.title = description;
		label.description = marks;
	}
}
function draw(at) {
	requestAnimationFrame(draw);
	if (!world && !watch) return;
	const reduced = media.matches;
	if (watch) watch.pose(state);
	else world.pose(state, at, reduced);
	if (state.phase !== 'idle' && state.phase !== 'settled' && state.phase !== 'error' && busy && diag.lastAt != null) diag.samples.push(at - diag.lastAt);
	diag.lastAt = at;
	const elapsed = Math.max(0, at - state.since);
	$('veil').style.opacity = state.phase === 'advance' ?
		String((reduced ? .12 : .23) * Math.sin(Math.PI * Math.min(1, elapsed / state.beatMs))) : '0';
	for (const [i, label] of labels.entries()) drawCell(label, watch ? label : world.cellMeshes[i], at, reduced);
	if (nightTally) {
		const { from, amount, at: started, ms } = nightTally;
		const t = reduced ? 1 : Math.min(1, Math.max(0, (at - started) / ms));
		showWin(from + Math.floor((amount - from) * (1 - (1 - t) ** 3)));
		if (t === 1) nightTally = null;
	}
	if (tier) {
		if (!tier.final) {
			const progress = (at - tier.started) / tier.ms;
			showResultCount(Math.max(presentedWin, countFrame(tier.result.amount, progress, reduced)), tier.result);
		}
		const locked = !resultCanSkip(at);
		spin.disabled = locked;
		banner.disabled = locked || banner.hidden;
	}
	if (state.phase === 'boss-impact' && state.boss && !reduced) {
		const { hp, maxHp } = state.boss;
		const t = Math.max(0, 1 - elapsed / 400);
		bossHp.style.setProperty('--trail', `${(hp + (state.hpBefore - hp) * t ** 2) / maxHp * 100}%`);
	}
	// world.pose set world.grade from the round state (state.boss, from the timeline's
	// boss beats). The grade pass is GLSL, so the WebGPU renderer keeps the plain render
	// (the Boss lights still apply there; the frame grade does not).
	if (watch) return;
	if (world.grade.active && renderer.isWebGLRenderer) {
		gradePass ??= makeGradePass();
		gradePass.render(renderer, world.scene, world.camera);
	} else renderer.render(world.scene, world.camera);
}
function showResultCount(amount, result) {
	showWin(amount);
	if (banner.hidden) {
		bannerSince = clock();
		banner.hidden = false;
		stage.setAttribute('data-celebration', '');
		banner.dataset.rank = result.id;
		$('banner-rank').textContent = result.name;
	}
	if ($('banner-amount').textContent !== win.textContent) $('banner-amount').textContent = win.textContent;
}
function hideBanner() {
	banner.hidden = true;
	banner.disabled = true;
	bannerSince = undefined;
	stage.removeAttribute('data-celebration');
}
function resultCanSkip(now) {
	return Boolean(tier?.finish) && canSkipResult(Math.max(tier.started, bannerSince ?? -Infinity), now);
}
function skipResult() {
	if (resultCanSkip(clock())) tier.finish();
}
async function presentTier(step) {
	if (!step.banner) {
		showWin(step.amount);
		playCue(step.amount > 100 ? { ...step, phase: 'award' } : step);
		await sleep(step.ms);
		return;
	}
	const hold = (ms, final) => new Promise(resolve => {
		const timer = setTimeout(() => { tier.finish = null; resolve(); }, ms);
		tier = { result: step, ms, started: clock(), final,
			finish: () => { clearTimeout(timer); tier.finish = null; resolve(); } };
		spin.disabled = true;
		banner.disabled = true;
		drawSpinLabel();
		$('banner-action').textContent = final ? 'Close result' : 'Skip count';
	});
	const reduced = media.matches;
	const countMs = reduced || watch?.quick() ? 550 : step.ms;
	showResultCount(Math.max(presentedWin, countFrame(step.amount, 0, reduced)), step);
	const count = hold(countMs, false);
	playCue({ ...step, countMs: reduced ? 0 : countMs });
	await count;
	showResultCount(step.amount, step);
	playCue({ ...step, phase: 'award' });
	status.textContent = step.name;
	await hold(reduced || watch?.quick() ? 750 : 1250, true);
	tier = null;
	spin.disabled = true;
	drawSpinLabel();
	hideBanner();
}
async function playRound(book, { active = false, acknowledged = null } = {}) {
	const steps = buildTimeline(book);
	const prefix = acknowledged == null ? -1 : steps.findIndex(s => s.ack === Number(acknowledged));
	if (acknowledged != null && prefix < 0) throw new Error('Unknown acknowledgement in the mock round.');
	let won = 0;
	state = initial('idle');
	stage.removeAttribute('data-win-focus');
	nightTally = null;
	hideBanner();
	showWin(0);
	state.base = book[1]?.type !== 'bossStart';
	showBoss({}, true);
	showFeature();
	for (const [i, step] of steps.entries()) {
		const snap = i <= prefix;
		if ('ack' in step) {
			if (active && !snap) { await receive('/bet/event', { event: String(step.ack) }); trace({ ack: step.ack }); }
			continue;
		}
		state.target = step.target;
		state.beatMs = step.ms;
		if (step.boss || state.boss) showBoss(step, snap);
		switch (step.phase) {
			case 'night-start': case 'night-checkpoint': case 'night-spin': case 'night-win':
			case 'night-marks': case 'night-retrigger': case 'night-end':
			case 'descent-start': case 'descent-checkpoint': case 'descent-floor': case 'descent-end':
				showFeature(step, snap); break;
			case 'advance': {
				state.grid = step.grid;
				state.approachDistance = hasApproached ? .75 : 1.65;
				state.beatMs = media.matches ? baseApproach.reduced : hasApproached ? baseApproach.repeat : step.ms;
				if (!snap) hasApproached = true;
				updateGrid();
				setPhase('advance', watch ? 'Spinning' : 'Advancing');
				break;
			}
			case 'land': setPhase('land', `Reel ${step.column + 1} landed`, { column: step.column, snap }); state.landed[step.column] = snap ? -Infinity : state.since; updateGrid(); break;
			case 'anticipate': state.scatter = new Set(step.scatter); setPhase('anticipate', `Anticipation · reel ${step.column + 1}`, { column: step.column, snap }); break;
			case 'aim': setPhase('aim', step.boss ? `Tier ${step.boss.tier} · Lining up` : 'Lining up'); break;
			case 'fire':
				if (step.boss) state.hits.add(step.target);
				setPhase('fire', step.boss ? `Tier ${step.boss.tier} · Recorded shot` : 'Recorded shot'); break;
			case 'impact': setPhase('impact'); break;
			case 'hit':
				state.hits.add(step.target);
				setPhase('hit', watch ? 'Winning symbols' : 'Recorded hit');
				state.hitTimes.set(step.target, snap ? 0 : state.since);
				break;
			case 'boss-breach':
				state.grid = null; state.landed = []; state.hits.clear(); updateGrid();
				setPhase(step.phase, `Boss Hunt · Tier ${step.boss.tier} breach`); break;
			case 'boss-grid':
				state.grid = step.boss.firingGrid; state.hits.clear();
				setPhase(step.phase, `Tier ${step.boss.tier} · Firing zone`);
				state.landed = [snap ? 0 : state.since, snap ? 0 : state.since + 70]; updateGrid(); break;
			case 'boss-impact':
				state.hpBefore = step.hpBefore;
				setPhase(step.phase, step.boss.damage ? `Tier ${step.boss.tier} · ${step.boss.damage} damage` : `Tier ${step.boss.tier} · No damage`); break;
			case 'boss-clear':
				setPhase(step.phase, `Tier ${step.boss.tier} cleared · +${multiplier(step.credit)}`); break;
			case 'boss-exit':
				setPhase(step.phase, step.boss.reason === 'allTiersCleared' ? 'All tiers cleared' : 'Rounds exhausted'); break;
			case 'subtotal': won = step.amount; break;
			case 'tier':
				descentReveal.hidden = true;
				if ((!state.grid && !state.feature) || state.grid?.length === 2) {
					state.grid = book[0].grid; state.landed = [0, 0, 0, 0, 0]; state.hits.clear(); updateGrid();
				}
				won = step.amount;
				setPhase('tier', won <= 100 ? 'Result ready' : step.banner ? 'Counting result' : step.name);
				state.winners = new Set(step.winners);
				stage.toggleAttribute('data-win-focus', won > 100 && state.winners.size > 0);
				if (!snap) await presentTier(step);
				else showWin(won);
				continue;
			case 'settled':
				state.winners = new Set(step.winners); hideBanner(); showWin(won);
				stage.removeAttribute('data-win-focus');
				if (state.nightHoles?.size || state.nightSticky?.size) nightLog.hidden = nightBoard.hidden = false;
				setPhase('settled', watch ? (won ? `Round win · ${multiplier(won)}` : 'No win · Spin again') : `Settled · ${multiplier(won)}`);
				state.closeAt = snap ? -Infinity : state.since; break;
		}
		if (!snap) playCue(step.phase === 'night-win' ? { ...step, countMs: nightTally?.ms } : step);
		if (state.beatMs && !snap && !(media.matches && (step.phase === 'impact' || step.phase === 'settled'))) await sleep(state.beatMs * (watch?.quick() && !media.matches ? .55 : 1));
	}
	if (active) { showBalance((await receive('/wallet/end-round', {})).balance); trace({ wallet: 'end-round' }); }
}
async function authenticate() {
	const data = await receive('/wallet/authenticate', { language: 'en' });
	settings = data.config;
	showBalance(data.balance);
	$('bet').textContent = currency.format(settings.defaultBetLevel / 1e6);
	if (data.round) {
		menu.value = data.round.mode;
		await playRound(data.round.state, { active: true, acknowledged: data.round.event });
		return true;
	}
	return false;
}
async function run(kind) {
	if (requestBusy || busy) return;
	requestBusy = true;
	setBusy(true);
	diag.trace = []; diag.samples = []; diag.start = clock();
	try {
		if (wantsSound && !cues.enabled) { await cues.enable(); drawSoundButton(); }
		if (publicPreview) {
			await playRound(watch ? watch.next(kind === 'replay') : recorded[menu.value]);
		} else if (kind === 'replay') {
			const result = await receive(`/bet/replay/hollow-watch/p1/${menu.value}/1`);
			await playRound(result.state);
		} else {
			const reconnect = !settings;
			if (await authenticate()) return;
			if (reconnect) { setPhase('idle', 'Connected · select a case'); return; }
			const { round, balance } = await receive('/wallet/play', { mode: menu.value, amount: settings.defaultBetLevel });
			showBalance(balance);
			await playRound(round.state, { active: round.active });
		}
	} catch (error) {
		settings = null;
		setPhase('error', error.message);
	} finally { requestBusy = false; setBusy(false); }
}
async function openStreet(params) {
	const wantsLook = publicPreview ? null : params.get('look');
	const backend = wantsLook ? 'webgl' : params.get('renderer') || 'webgl';
	if (backend === 'webgl') {
		renderer = new WebGLRenderer({ antialias: true });
		diag.backend = 'WebGLRenderer / WebGL 2';
	} else {
		const { WebGPURenderer } = await import('three/webgpu');
		renderer = new WebGPURenderer({ antialias: true, forceWebGL: backend === 'fallback' });
		await renderer.init();
		diag.backend = renderer.backend.isWebGPUBackend ? 'WebGPURenderer / WebGPU' :
			`WebGPURenderer / WebGL 2 (${backend === 'fallback' ? 'forced' : 'automatic'} fallback)`;
	}
	if (!publicPreview) {
		const { loadMaterials } = await import('./materials.mjs');
		look = await loadMaterials().catch(() => null);
	}
	const illustrated = !look && await prepareHarborArt({
		brick: harborBrick, cobblestone: harborCobbles, plaster: harborPlaster,
		'sky-16x9': harborSkyWide, 'sky-9x16': harborSkyTall,
	});
	if (look) stage.dataset.look = 'cc0';
	else if (illustrated) stage.dataset.look = 'painted-harbor';
	diag.look = look ? `CC0 PBR · ${Object.keys(look.manifest).length} sets` : illustrated ? 'Painted harbor' : 'Procedural harbor';
	diag.materials = look?.manifest ?? null;
	diag.render = () => world?.grade.active && gradePass ? { ...gradePass.info, graded: true } : { ...renderer.info.render, ...renderer.info.memory };
	diag.lights = () => world?.lights();

	$('view').append(renderer.domElement);
	renderer.setPixelRatio(Math.min(2, devicePixelRatio));
	// Step 2 output: AgX, sRGB, shadows on, exposure set so the greys sit mid-dark.
	renderer.outputColorSpace = SRGBColorSpace;
	renderer.toneMapping = AgXToneMapping;
	renderer.toneMappingExposure = 1.57;
	renderer.shadowMap.enabled = true;
	renderer.shadowMap.type = PCFSoftShadowMap;
	new ResizeObserver(resize).observe(stage);
}
async function start() {
	if (!publicPreview && !['localhost', '127.0.0.1'].includes(location.hostname)) throw new Error('Loopback development only.');
	const params = new URLSearchParams(location.search);
	if (publicPreview && params.get('view') !== 'street') {
		watch = mountWatch(stage, labels, recorded, portraits);
		for (const [i, label] of labels.entries()) label.a = { column: Math.floor(i / 3), row: i % 3 };
		state.grid = recorded.no_win[0].grid;
		state.landed = Array(5).fill(-Infinity);
	} else {
		await openStreet(params);
	}
	requestAnimationFrame(draw);
	for (const [value, text] of Object.entries(cases)) menu.add(new Option(text, value));
	spin.addEventListener('click', () => tier ? skipResult() : run('spin'));
	banner.addEventListener('click', skipResult);
	replay.addEventListener('click', () => run('replay'));
	sound.disabled = false;
	sound.addEventListener('click', toggleSound);
	if (publicPreview) {
		stage.dataset.preview = 'recorded';
		$('disclosure').textContent = 'Recorded demo · No real wagers';
		$('balance').parentElement.hidden = true;
		$('bet').parentElement.hidden = true;
		if (watch) { menu.selectedIndex = -1; updateGrid(); }
		else {
			menu.value = 'small_win';
			const back = document.createElement('a');
			back.href = location.pathname; back.textContent = 'Play the reels';
			$('logo').append(back);
		}
		setPhase('idle', watch ? 'Spin to begin' : 'Ready');
		setBusy(false);
		return;
	}
	menu.value = 'small_win';
	session = sessionStorage.getItem('hw-greybox-session') || crypto.randomUUID();
	sessionStorage.setItem('hw-greybox-session', session);
	diag.start = clock();
	try {
		if (!await authenticate()) setPhase('idle', 'Ready · select a case');
	} catch (error) {
		const wasConnected = Boolean(settings);
		settings = null;
		setPhase('error', wasConnected ? error.message : 'Start the P1 wallet, then Connect');
	} finally { setBusy(false); }
}
start().catch(error => { setPhase('error', error.message); });