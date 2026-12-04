<script module lang="ts">
	import { defineMeta } from '@storybook/addon-svelte-csf';
	import UiGallery from './UiGallery.svelte';
	const { Story } = defineMeta({ title: 'UI/Components', component: UiGallery });
</script>

<Story name="Control bar landscape" args={{ view: 'bar', orientation: 'landscape' }} />
<Story name="Control bar portrait" args={{ view: 'bar', orientation: 'portrait' }} />
<Story name="Control bar popout" args={{ view: 'bar', orientation: 'landscape', compact: true }} />
<Story name="Spinning" args={{ view: 'bar', spinning: true }} />
<Story name="Info panel" args={{ view: 'info' }} />
<Story name="Info panel (social)" args={{ view: 'info', social: true }} />
<Story name="Bet selector" args={{ view: 'bet' }} />
<Story name="Autoplay confirmation" args={{ view: 'autoplay' }} />
<Story name="Feature confirmation" args={{ view: 'feature' }} />
<Story name="Feature confirmation (social)" args={{ view: 'feature', social: true }} />
<Story name="Loading screen" args={{ view: 'loading' }} />
<Story name="Replay bar" args={{ view: 'replay' }} />
