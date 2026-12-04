import { AgXToneMapping, PCFSoftShadowMap, REVISION, SRGBColorSpace, WebGLRenderer } from 'three';
import layout from '../../layout/hollow-watch-layout.json';
import { buildWorld } from './scene.mjs';
import { project } from './layout.mjs';
import { buildTimeline, cases, cellId, countFrame, tierFor } from './timeline.mjs';
import { makeCues } from './cues.mjs';
import { makeGradePass } from './boss-grade.mjs';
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
const credit = $('credit');
const glyphs = $('glyphs');
const bossHud = $('boss-hud');
const bossHp = $('boss-hp');
const nightHud = $('night-hud');
const descentHud = $('descent-hud');
const descentReveal = $('descent-reveal');
const nightCells = Array.from({ length: 15 }, () => {
	const element = document.createElement('span');
	element.setAttribute('role', 'listitem');
	return $('night-board').appendChild(element);
});
const media = matchMedia('(prefers-reduced-motion: reduce)');
const publicPreview = import.meta.env.MODE === 'preview-public';
const baseRotation = ['small_win', 'no_win', 'two_scatter_tease', 'big_win', 'disconnect_mid_round'];
let nextDemo = 0, lastRotation;
const wallet = 'http://127.0.0.1:8787';
const labels = Array.from({ length: 15 }, () => glyphs.appendChild(document.createElement('span')));
const multiplier = amount => `${(amount / 100).toFixed(2)}x`;
const clock = () => performance.now();
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const initial = phase => ({ phase, since: clock(), grid: null, landed: [], hits: new Set(), hitTimes: new Map(), scatter: new Set() });
const diag = { revision: REVISION, trace: [], samples: [] };
if (!publicPreview) window.greybox = diag;
let state = initial('idle');
let renderer, world, look = null, settings = null, session, busy = true, tier, requestBusy;
// Boss Hunt frame grade, built the first time a Boss beat is drawn. Base never uses it.
let gradePass = null;
let currency;

function layoutBox(element, [l, t, r, b]) {
	Object.assign(element.style, { left: `${l * 100}%`, top: `${t * 100}%`, width: `${(r - l) * 100}%`, height: `${(b - t) * 100}%` });
}
function setPhase(phase, text, detail = {}) {
	stage.dataset.phase = state.phase = phase;
	state.since = clock();
	if (text) status.textContent = text;
	if (busy) diag.trace.push({ phase, ms: Math.round(state.since - diag.start), ...(state.target == null ? {} : { target: state.target }), ...detail });
}
function cellText(c, r) {
	const symbol = state.grid?.[c]?.[r];
	const boost = state.boss?.multipliers?.find(m => cellId(m.cell) === cellId([c, r]));
	return boost ? `${symbol} ×${boost.value}` : symbol;
}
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
	descentHud.hidden = f?.kind !== 'descent';
	descentReveal.hidden = true;
	if (!f) { delete stage.dataset.feature; return; }
	stage.dataset.feature = f.kind;
	let message, detail = '', outcome;
	if (night) {
		$('night-title').textContent = f.eclipse ? 'Eclipse Watch' : 'Night Watch';
		$('night-count').textContent = `${f.spin}/${f.awarded} spins played · ${f.remaining} left`;
		$('night-state').textContent = `${f.elderCount} ${f.elderCount === 1 ? 'Elder' : 'Elders'} · ${f.sticky.length} locked W · Madness ${f.madness}`;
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
			state.hits.clear(); state.hitTimes.clear(); state.credit = null;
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
		$('win').textContent = multiplier(f.roundWin);
		featureDetail('night-detail', detail);
	} else {
		$('descent-count').textContent = f.floor ? `Floor ${f.floor} / ${f.floorCount}` : `${f.floorCount} floors scheduled`;
		$('descent-state').textContent = `Pot ${multiplier(f.pot)} · ${f.bullets} spare ${f.bullets === 1 ? 'bullet' : 'bullets'}`;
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
			detail = `${message} · ${multiplier(f.roundWin)} banked`;
			outcome = f.reason;
		}
		featureDetail('descent-detail', detail);
		descentReveal.dataset.outcome = outcome ?? 'enter';
		descentReveal.firstElementChild.textContent = f.floor ? `Floor ${f.floor} / ${f.floorCount}` : 'The Descent';
		descentReveal.lastElementChild.textContent = message;
		descentReveal.hidden = false;
	}
	setPhase(step.phase, message, { snap, feature: f });
}
function setBusy(value) {
	busy = value;
	spin.disabled = menu.disabled = value;
	replay.disabled = value;
	spin.textContent = value ? 'Working' : publicPreview || settings ? 'Spin' : 'Connect';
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

function playCue(name, column) {
	if (cues.play(name, column) && !publicPreview) trace({ audio: name });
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
	for (const [id, box] of [['logo', world.spec.ui.logo], ['feature', world.spec.ui.feature_bar], ['banner', world.spec.ui.win_banner], ['hud', world.spec.ui.hud]]) layoutBox($(id), box);
	$('hero-tag').style.left = `${(world.spec.hero.bbox[0] + .025) * 100}%`;
	$('hero-tag').style.top = `${(world.spec.hero.bbox[3] - .045) * 100}%`;
	renderer.setSize(w, h, false);
	diag.frame = { mode, width: w, height: h, camera: world.camera.name };
}
function draw(at) {
	requestAnimationFrame(draw);
	if (!world) return;
	const reduced = media.matches;
	world.pose(state, at, reduced);
	if (state.phase !== 'idle' && state.phase !== 'settled' && state.phase !== 'error' && busy && diag.lastAt != null) diag.samples.push(at - diag.lastAt);
	diag.lastAt = at;
	const elapsed = Math.max(0, at - state.since);
	$('veil').style.opacity = state.phase === 'advance' ? String((reduced ? .17 : .4) * Math.sin(Math.PI * Math.min(1, elapsed / 1500))) : '0';
	for (const [i, label] of labels.entries()) {
		const cell = world.cellMeshes[i];
		const text = cellText(cell.a.column, cell.a.row);
		label.hidden = !cell.actor.visible || !text;
		if (!label.hidden) {
			const [x, y] = project(world.camera, cell.actor.position);
			label.style.left = `${x * 100}%`;
			label.style.top = `${y * 100}%`;
			if (label.textContent !== text) label.textContent = text;
			label.classList.toggle('hit', (state.phase === 'settled' ? state.winners : state.hits).has(i));
			const id = cellId([cell.a.column, cell.a.row]);
			label.classList.toggle('elder', text === 'Z3E');
			label.classList.toggle('sigil', text === 'Z4');
			label.classList.toggle('feature-scatter', state.nightScatter?.has(id) ?? false);
			label.classList.toggle('sticky', state.nightSticky?.has(id) ?? false);
			const hole = state.nightHoles?.get(id);
			if (hole) label.dataset.hole = `×${hole}`;
			else delete label.dataset.hole;
		}
	}
	const earned = state.credit;
	const creditAge = earned ? at - earned.at : 0;
	credit.hidden = !earned || creditAge >= 340 || state.phase === 'settled' || !banner.hidden;
	if (!credit.hidden) {
		const [x, y] = project(world.camera, world.cellMeshes[earned.target].base);
		credit.textContent = earned.text;
		credit.style.left = `${x * 100}%`;
		credit.style.top = `${(y - (reduced ? 0 : .026 * Math.max(0, creditAge) / 340)) * 100}%`;
	}
	if (tier && !tier.final) {
		const presented = countFrame(tier.amount, elapsed / tier.ms, reduced);
		tier.presented = Math.max(tier.presented, presented);
		showCount(tier.presented, !reduced);
	}
	if (state.phase === 'boss-impact' && state.boss && !reduced) {
		const { hp, maxHp } = state.boss;
		const t = Math.max(0, 1 - elapsed / 400);
		bossHp.style.setProperty('--trail', `${(hp + (state.hpBefore - hp) * t ** 2) / maxHp * 100}%`);
	}
	// world.pose set world.grade from the round state (state.boss, from the timeline's
	// boss beats). The grade pass is GLSL, so the WebGPU renderer keeps the plain render
	// (the Boss lights still apply there; the frame grade does not).
	if (world.grade.active && renderer.isWebGLRenderer) {
		gradePass ??= makeGradePass();
		gradePass.render(renderer, world.scene, world.camera);
	} else renderer.render(world.scene, world.camera);
}
function showCount(amount, motion = false) {
	const value = multiplier(amount);
	if ($('win').textContent !== value) $('win').textContent = value;
	const current = tierFor(amount);
	if (current.banner && banner.hidden && motion) state.bannerSince = clock();
	banner.hidden = !current.banner;
	if (banner.dataset.rank !== current.id) {
		banner.dataset.rank = current.id;
		banner.firstElementChild.textContent = current.name;
		if (current.banner && motion) {
			banner.getAnimations().forEach(a => a.cancel());
			banner.animate([{ transform: 'scale(.975)' }, { transform: 'scale(1)' }], { duration: 220, easing: 'ease-out' });
		}
	}
	if (banner.lastElementChild.textContent !== value) banner.lastElementChild.textContent = value;
}
async function presentTier(step) {
	if (step.amount <= 100) {
		showCount(step.amount);
		await sleep(step.ms);
		return;
	}
	spin.disabled = false;
	spin.textContent = 'Skip count';
	const hold = (ms, final) => new Promise(resolve => {
		const timer = setTimeout(() => { tier.finish = null; resolve(); }, ms);
		tier = { ...step, ms, presented: countFrame(step.amount, 0, media.matches), final,
			finish: () => { clearTimeout(timer); tier.finish = null; resolve(); } };
	});
	showCount(countFrame(step.amount, 0, media.matches));
	await hold(media.matches ? Math.min(step.ms, 900) : step.ms, false);
	showCount(step.amount, !media.matches);
	status.textContent = step.name;
	spin.textContent = 'Close result';
	await hold(2500, true);
	tier = null;
	spin.disabled = true;
	spin.textContent = 'Working';
	banner.hidden = true;
}
async function playRound(book, { active = false, acknowledged = null } = {}) {
	const steps = buildTimeline(book);
	const prefix = acknowledged == null ? -1 : steps.findIndex(s => s.ack === Number(acknowledged));
	if (acknowledged != null && prefix < 0) throw new Error('Unknown acknowledgement in the mock round.');
	let won = 0;
	state = initial('idle');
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
			case 'advance': state.grid = step.grid; $('win').textContent = multiplier(0); updateGrid(); setPhase('advance', 'Advancing'); break;
			case 'land': setPhase('land', `Reel ${step.column + 1} landed`, { column: step.column, snap }); state.landed[step.column] = snap ? -Infinity : state.since; updateGrid(); break;
			case 'anticipate': state.scatter = new Set(step.scatter); setPhase('anticipate', `Anticipation · reel ${step.column + 1}`, { column: step.column, snap }); break;
			case 'aim': setPhase('aim', step.boss ? `Tier ${step.boss.tier} · Lining up` : 'Lining up'); break;
			case 'fire':
				if (step.boss) state.hits.add(step.target);
				setPhase('fire', step.boss ? `Tier ${step.boss.tier} · Recorded shot` : 'Recorded shot'); break;
			case 'impact': setPhase('impact'); break;
			case 'hit': {
				state.hits.add(step.target);
				setPhase('hit', 'Recorded hit');
				state.hitTimes.set(step.target, snap ? 0 : state.since);
				const text = step.credits.filter(w => w.amount > 0).map(w => `+${multiplier(w.amount)}`).join(' ');
				if (text && !snap) state.credit = { text, at: state.since, target: step.target };
				break;
			}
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
				won = step.amount; setPhase('tier', won <= 100 ? 'Result ready' : 'Counting result');
				if (!snap) {
					playCue(won <= 100 ? 'neutral' : 'award');
					await presentTier(step);
				} else showCount(won);
				continue;
			case 'settled':
				state.winners = new Set(step.winners); banner.hidden = true;
				setPhase('settled', `Settled · ${multiplier(won)}`);
				state.closeAt = snap ? -Infinity : state.since; break;
		}
		if (!snap) playCue(step.phase, step.column);
		if (step.ms && !snap && !(media.matches && (step.phase === 'impact' || step.phase === 'settled'))) await sleep(step.ms);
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
			const rotation = menu.value === 'rotation';
			const key = !rotation ? menu.value : kind === 'replay' ? lastRotation ?? baseRotation[0] : baseRotation[nextDemo % baseRotation.length];
			await playRound(recorded[key]);
			if (rotation && kind !== 'replay') { lastRotation = key; nextDemo++; }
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
async function start() {
	if (!publicPreview && !['localhost', '127.0.0.1'].includes(location.hostname)) throw new Error('Loopback development only.');
	const params = new URLSearchParams(location.search);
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
	// Look development is suspended: the baked atlas failed P3. The scene is a
	// greybox dressed with CC0 PBR sets served from /cc0; with none present it falls
	// back to the flat greys, so the public preview build is unaffected.
	const { loadMaterials } = await import('./materials.mjs');
	look = await loadMaterials().catch(() => null);
	if (look) stage.dataset.look = 'cc0';
	diag.look = look ? `CC0 PBR · ${Object.keys(look.manifest).length} sets` : 'Greybox · flat greys';
	diag.materials = look?.manifest ?? null;
	diag.render = () => world?.grade.active && gradePass ? { ...gradePass.info, graded: true } : { ...renderer.info.render, ...renderer.info.memory };
	diag.lights = () => world?.lights();
	$('backend').textContent = look ? `${diag.look} · ${diag.backend}` : diag.backend;
	$('view').append(renderer.domElement);
	renderer.setPixelRatio(Math.min(2, devicePixelRatio));
	// Step 2 output: AgX, sRGB, shadows on, exposure set so the greys sit mid-dark.
	renderer.outputColorSpace = SRGBColorSpace;
	renderer.toneMapping = AgXToneMapping;
	renderer.toneMappingExposure = 1.45;
	renderer.shadowMap.enabled = true;
	renderer.shadowMap.type = PCFSoftShadowMap;
	new ResizeObserver(resize).observe(stage);
	requestAnimationFrame(draw);
	if (publicPreview) menu.add(new Option('Base rotation', 'rotation'));
	for (const [value, text] of Object.entries(cases)) menu.add(new Option(text, value));
	spin.addEventListener('click', () => tier ? tier.finish?.() : run('spin'));
	replay.addEventListener('click', () => run('replay'));
	sound.disabled = false;
	sound.addEventListener('click', toggleSound);
	if (publicPreview) {
		stage.dataset.preview = 'recorded';
		$('disclosure').textContent = 'DEMO / RECORDED ROUNDS';
		$('balance').parentElement.hidden = true;
		$('bet').parentElement.hidden = true;
		menu.value = 'rotation';
		setPhase('idle', 'Demo ready · Spin or Replay');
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
start().catch(error => { status.textContent = error.message; });
