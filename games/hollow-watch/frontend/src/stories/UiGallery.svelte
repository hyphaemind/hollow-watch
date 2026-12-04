<script lang="ts">
	import { createI18n, formatMoney } from 'studio-slot-core';
	import { buildInfo } from 'studio-slot-game';
	import { AutoplayDialog, BetSelector, ConfirmDialog, ControlBar, InfoPanel, LoadingScreen, ReplayBar } from 'studio-slot-ui';
	import 'studio-slot-ui/tokens.css';
	import { config } from '../game/config';
	import { messages, social as socialMessages } from '../i18n';

	type Props = { view: string; orientation?: 'landscape' | 'portrait'; compact?: boolean; spinning?: boolean; social?: boolean };
	const { view, orientation = 'landscape', compact = false, spinning = false, social = false }: Props = $props();
	const i18n = createI18n({ messages, social: socialMessages }, 'en', social);
	const t = i18n.t;
	const currency = social ? 'XSC' : 'USD';
	const money = (v: number) => formatMoney(v, currency);
	const levels = [100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000, 20_000_000, 50_000_000, 100_000_000];
	const noop = () => {};
	const info = buildInfo(config, t, money, 1_000_000, (m) => config.game.betModes[m]?.cost ?? 1);
</script>

<div class="studio-ui" style="position:fixed;inset:0;background:radial-gradient(ellipse at 50% 30%,#3a2412,#050505)">
	{#if view === 'bar'}
		<ControlBar
			labels={{ balance: t('balance'), bet: t('bet'), win: t('win'), spin: t('spin'), stop: t('stop'), menu: t('menu'), info: t('info'), sound: t('sound'), turbo: t('turbo'), autoplay: t('autoplay'), increase: t('increase'), decrease: t('decrease'), feature: t('featureTitle'), fullscreen: t('fullscreen') }}
			balance={money(1_234_560_000)} bet={money(1_000_000)} win={money(12_500_000)} winHighlight
			spinState={spinning ? 'spinning' : 'idle'} autoplayRemaining={0} canChangeBet={!spinning} muted={false} turbo={false}
			showTurbo showAutoplay showFeature showFullscreen featureLabel={t('featureTitle')} {orientation} {compact}
			onspin={noop} onstop={noop} onbetup={noop} onbetdown={noop} onbetopen={noop} oninfo={noop} onmenu={noop} onsound={noop} onturbo={noop} onautoplay={noop} onfeature={noop} onfullscreen={noop}
		/>
	{:else if view === 'info'}
		<InfoPanel open content={info} onclose={noop} />
	{:else if view === 'bet'}
		<BetSelector open title={t('selectBet')} closeLabel={t('close')} {levels} selected={3} format={money} onselect={noop} onclose={noop} />
	{:else if view === 'autoplay'}
		<AutoplayDialog open title={t('autoplayTitle')} message={t('autoplayMessage')} confirmLabel={t('autoplayStart')} cancelLabel={t('cancel')} onconfirm={noop} oncancel={noop} />
	{:else if view === 'feature'}
		<ConfirmDialog open title={t('featureTitle')} message={t('featureMessage', { mode: 'Feature', cost: money(100_000_000), multiplier: 100 })} confirmLabel={t('featureConfirm', { cost: money(100_000_000) })} cancelLabel={t('cancel')} onconfirm={noop} oncancel={noop} />
	{:else if view === 'loading'}
		<LoadingScreen progress={0.62} title={config.game.title} label={t('loading')} logo={config.assets.logo} />
	{:else if view === 'replay'}
		<ReplayBar status="done" playLabel={t('replayPlay')} playAgainLabel={t('replayAgain')} costLabel={t('modeCost')} realCostLabel={t('replayRealCost')} winLabel={t('win')} mode="bonus" cost={money(1_000_000)} realCost={money(100_000_000)} win={money(250_000_000)} onplay={noop} />
	{/if}
</div>
