<script lang="ts">
	import { SlotGame } from 'studio-slot-game';
	import { createHarness, type HarnessOptions } from './harness';
	const props: HarnessOptions = $props();
	const { controller } = createHarness(props);
</script>

<SlotGame {controller} production={false} />
