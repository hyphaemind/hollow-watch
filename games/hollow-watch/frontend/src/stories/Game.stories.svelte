<script module lang="ts">
	import { defineMeta } from '@storybook/addon-svelte-csf';
	import GameHarness from './GameHarness.svelte';
	import { FIXTURES } from './harness';

	const { Story } = defineMeta({ title: 'Game/Full game (fixture RGS)', component: GameHarness });
	const resumeBook = FIXTURES.modes.base?.find((b) => b.label === 'feature')?.book ?? FIXTURES.modes.base?.[0]?.book;
</script>

<Story name="Normal (USD)" args={{ currency: 'USD' }} />
<Story name="Social mode (XSC)" args={{ currency: 'XSC', search: '?social=true' }} />
<Story name="Gold coins (XGC)" args={{ currency: 'XGC', search: '?social=true' }} />
<Story name="Spanish" args={{ search: '?lang=es' }} />
<Story name="Insufficient balance" args={{ balance: 50_000 }} />
<Story name="Authentication error" args={{ failAuth: true }} />
<Story name="Forced feature round" args={{ queue: { mode: 'base', label: 'feature' } }} />
<Story
	name="Resume unfinished round"
	args={{ activeRound: resumeBook ? { betID: 1, amount: 1_000_000, payout: Math.round((1_000_000 * resumeBook.payoutMultiplier) / 100), payoutMultiplier: resumeBook.payoutMultiplier / 100, active: true, mode: 'base', event: '2', state: resumeBook.events } : null }}
/>
