/**
 * Presentation config for Hollow Watch. Everything title-specific lives in this folder; shared behaviour
 * comes from the studio packages. Symbol art paths point to static/assets (listed in assets/manifest.yaml);
 * missing art renders as development placeholders that `studio package` refuses to ship.
 */
import type { SlotGameConfig } from 'studio-slot-game';
import { GAME } from '../generated/game';
import { messages, social } from '../i18n';
import { guards } from './events';
import { handlers } from './handlers';

const sfx = (name: string, volume = 1) => ({ src: [`assets/audio/${name}.webm`, `assets/audio/${name}.mp3`], channel: 'sfx' as const, volume });

export const config: SlotGameConfig = {
	game: GAME,
	assets: {
		symbols: {},
		scenes: { base: { landscape: 'assets/backgrounds/base_landscape.webp', portrait: 'assets/backgrounds/base_portrait.webp' } },
		particles: { spark: 'assets/particles/spark.webp', ember: 'assets/particles/ember.webp', glow: 'assets/particles/glow.webp' },
		fonts: [],
	},
	symbolStyles: Object.fromEntries(
		GAME.symbols.map((s) => [s.id, { glow: s.kind === 'scatter' ? 0x7cc7ff : s.kind === 'wild' ? 0xffb347 : 0xffe2a8, special: s.kind === 'wild' || s.kind === 'scatter' }]),
	),
	cell: { width: 220, height: 210, gap: 8 },
	filler: GAME.symbols.filter((s) => s.kind === 'high' || s.kind === 'low').map((s) => s.id),
	sounds: {
		spin_start: sfx('spin_start', 0.6), reel_stop: sfx('reel_stop', 0.7), reel_stop_scatter: sfx('reel_stop_scatter'),
		win_small: sfx('win_small'), win_medium: sfx('win_medium'), win_big: sfx('win_big'), counter_tick: sfx('counter_tick', 0.4),
		freespins_intro: sfx('freespins_intro'), button: sfx('button', 0.5),
		music_base: { src: ['assets/audio/music_base.webm', 'assets/audio/music_base.mp3'], channel: 'music', loop: true, volume: 0.5 },
		music_free: { src: ['assets/audio/music_free.webm', 'assets/audio/music_free.mp3'], channel: 'music', loop: true, volume: 0.5 },
	},
	tiers: [
		{ id: 'big', minMultiplier: 15, labelKey: 'tierBig', durationMs: 2600, color: 0xffd36b },
		{ id: 'mega', minMultiplier: 50, labelKey: 'tierMega', durationMs: 4200, color: 0xff9f3a },
		{ id: 'epic', minMultiplier: 250, labelKey: 'tierEpic', durationMs: 6000, color: 0xff5a36 },
	],
	i18n: { messages, social },
	text: {
		title: { fontFamily: 'sans-serif', fontSize: 120, fontWeight: '900', fill: 0xffd36b, stroke: { color: 0x2a1200, width: 10 }, dropShadow: { color: 0x000000, blur: 12, distance: 6, alpha: 0.7 } },
		amount: { fontFamily: 'sans-serif', fontSize: 96, fontWeight: '800', fill: 0xffffff, stroke: { color: 0x1a0d00, width: 8 } },
		heading: { fontFamily: 'sans-serif', fontSize: 110, fontWeight: '900', fill: 0xffd36b, stroke: { color: 0x2a1200, width: 10 } },
		detail: { fontFamily: 'sans-serif', fontSize: 64, fontWeight: '700', fill: 0xffffff },
		hint: { fontFamily: 'sans-serif', fontSize: 30, fontWeight: '600', fill: 0xd9d2c5, letterSpacing: 4 },
		floating: { fontFamily: 'sans-serif', fontSize: 56, fontWeight: '800', fill: 0xffffff, stroke: { color: 0x000000, width: 6 } },
	},
	ember: { tints: [0xffb347, 0xff7a1a, 0xffe2a8] },
	handlers,
	guards,
	rules: ({ t }) => [
		{ heading: t('rulesHowToWin'), text: t('rulesHowToWinText') },
		{ heading: t('rulesFeature'), text: t('rulesFeatureText') },
	],
};
