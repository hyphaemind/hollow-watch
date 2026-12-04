// Audio-only mapping from recorded presentation beats. Seconds, linear gain and playback rate.
const sample = (id, bus, gain, offset = 0, rate = 1) => ({ id, bus, gain, offset, rate });
const note = (bus, from, to, duration, gain, offset = 0, wave = 'sine', attack = .008) =>
	({ bus, from, to, duration, gain, offset, wave, attack });
const music = (...args) => note('music', ...args);
const knock = (...args) => note('sfx', ...args);
const tick = (gain, offset = 0, rate = 1) => sample('brass_counter_tick', 'ui', gain, offset, rate);
const slam = (gain, rate = 1) => sample('shutter_slam', 'sfx', gain, 0, rate);
const cock = (gain, offset = 0, rate = 1) => sample('revolver_cock', 'sfx', gain, offset, rate);
const entry = (rate = 1) => [sample('foghorn', 'music', .34, 0, rate)];
export const rain = sample('harbor_rain_ambience_loop', 'ambience', .85);
export const duckLevel = 10 ** (-6 / 20);
export const duckRelease = .4;

// A common flutter per spin keeps all five positions in order, even at the jitter extremes.
export const reelRate = (column, flutter) => 2 ** (column / 12) * (1 + .04 * flutter);
const tierRank = ['small', 'nice', 'big', 'mega', 'epic', 'max'];
const rankOf = id => Math.max(0, tierRank.indexOf(id));
const countTicks = (count, span, gain, lift = 0) => Array.from({ length: count }, (_, i) => {
	const t = i / (count - 1);
	return tick(gain * (.8 + .2 * t), .04 + span * (1 - (1 - t) ** 1.38), 2 ** ((lift + 6 * t) / 12));
});
const underBet = ({ amount }) => !(amount > 100);
const quiet = () => [note('ui', 140, 114, .18, .075)];
const award = ({ id }) => {
	const rank = rankOf(id);
	const lift = 2 ** (rank / 12);
	const tones = [146.83, 220, 293.66, 349.23, 440, 587.33].slice(0, Math.min(3 + rank, 6));
	return [
		...tones.map((hz, i) => music(hz * lift, hz * lift, .45 + .065 * rank + .04 * i,
			(.21 + .024 * rank) / (1 + .34 * i), .028 * i, i === 0 ? 'triangle' : 'sine', .017)),
		...(rank >= 2 ? [sample('ship_bell', 'music', .54 + .08 * (rank - 2), 0, 1 + .045 * (rank - 2))] : []),
	];
};

const sheet = {
	advance: () => [tick(.54), cock(.63, .055)],
	land: ({ column }, flutter) => {
		const rate = reelRate(column, flutter);
		return [slam(.79, rate), knock(172 * rate, 100 * rate, .095, .19, 0, 'triangle'),
			knock(435 * rate, 285 * rate, .055, .092, .025, 'triangle')];
	},
	anticipate: () => [music(66, 127, .66, .16, 0, 'sine', .16), music(89, 54, .20, .17, .08),
		music(94, 55, .19, .20, .41)],
	// Fire is the only report. In Base the extra impact beat is just a visual hold.
	fire: ({ boss }) => [sample('revolver_shot', 'sfx', boss ? .66 : .74)],
	hit: ({ boss, hit, miss }) => boss || hit === false || miss ? [] : [sample('bullet_wood_impact', 'sfx', .62)],
	tier: event => underBet(event) ? quiet() : event.countMs > 0 ?
		countTicks(Math.max(4, Math.round(event.countMs / 170)), Math.max(0, event.countMs / 1000 - .21),
			.48, rankOf(event.id) * .65) : [],
	award: event => underBet(event) ? [] : award(event),
	'night-start': () => entry(1),
	'night-spin': () => [tick(.39), slam(.36, 1.18)],
	'night-win': ({ feature, countMs }) => feature?.roundWin > 100 && countMs > 0 ? countTicks(3, .32, .31) : [],
	'night-marks': () => [tick(.32, 0, .78)],
	'night-retrigger': () => [sample('ship_bell', 'music', .58, 0, 1.08),
		music(196, 293.66, .32, .15, .07), music(293.66, 440, .45, .155, .25)],
	'descent-start': () => entry(.87),
	'descent-floor': ({ feature }) => feature?.outcome === 'ammo' ? [cock(.47, 0, 1.10), tick(.39, .085, 1.13)] :
		feature?.outcome === 'lurker' ? [knock(106, 56, .39, .24, 0, 'triangle')] : [],
	'boss-breach': ({ boss }) => [slam(.66, .84), ...(boss?.tier === 1 ? entry(.78) : [])],
	'boss-grid': () => [cock(.34, 0, 1.18)],
	'boss-impact': ({ boss }) => boss?.damage > 0 ? [sample('painting_tear', 'sfx', .76, 0, 1 - .04 * (boss.tier - 1))] : [],
	'boss-clear': () => [slam(.45, .77)],
};

const duckHold = {
	anticipate: .68, fire: .14, 'night-start': .9, 'night-retrigger': .72,
	'descent-start': .9, 'boss-breach': .65, 'boss-impact': .40,
};
export function resolveCue(event, flutter = 0) {
	const rule = Object.hasOwn(sheet, event.phase) ? sheet[event.phase] : null;
	const layers = rule?.(event, flutter) ?? [];
	const hold = event.phase === 'award' ? (rankOf(event.id) >= 2 ? .85 : .35) : duckHold[event.phase];
	return { layers, duck: layers.length ? hold ?? 0 : 0 };
}

// One audible substitute per sampled voice, preserving the timing and pitch of its beat.
const standIns = {
	brass_counter_tick: [1480, 680, .034, 'triangle'],
	bullet_wood_impact: [174, 74, .095, 'triangle'],
	foghorn: [97, 86, .94, 'triangle', .12],
	painting_tear: [540, 148, .19, 'sawtooth'],
	revolver_cock: [880, 240, .085, 'triangle'],
	revolver_shot: [240, 54, .14, 'sawtooth'],
	ship_bell: [523, 520, .72, 'sine'],
	shutter_slam: [128, 61, .14, 'triangle'],
};
export function proceduralFallback(layer) {
	const substitute = standIns[layer.id];
	if (!substitute) return null;
	const [from, to, duration, wave, attack] = substitute;
	return note(layer.bus, from * layer.rate, to * layer.rate, duration, layer.gain * .32, layer.offset, wave, attack);
}
