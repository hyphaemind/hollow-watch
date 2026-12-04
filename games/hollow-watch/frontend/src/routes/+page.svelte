<script lang="ts">
	import { SlotController, SlotGame } from 'studio-slot-game';
	import { config } from '../game/config';
	import { createLaunch } from '../game/launch';

	let controller = $state<SlotController | null>(null);
	let failure = $state<string | null>(null);

	async function init() {
		if (__STUDIO_DEMO__) {
			const { createDemo } = await import('../game/demo');
			const { launch, transport } = await createDemo(window.location.search);
			return new SlotController({ config, launch, transport, production: false });
		}
		const { launch, transport } = createLaunch(window.location.search);
		return new SlotController({ config, launch, transport, production: !__STUDIO_DEV__ });
	}
	init()
		.then((c) => {
			controller = c;
			// Development and demo builds expose the controller for debugging and browser smoke tests.
			if (__STUDIO_DEV__ || __STUDIO_DEMO__) (window as unknown as { __studio: SlotController }).__studio = c;
		})
		.catch((err) => (failure = String(err?.message ?? err)));
</script>

{#if controller}
	<SlotGame {controller} production={!__STUDIO_DEV__ && !__STUDIO_DEMO__} />
{/if}
{#if failure}
	<p class="failure">{failure}</p>
{/if}
{#if __STUDIO_DEMO__}
	<div class="demo">DEMO - play money - development build, not approved for real-money use</div>
{/if}

<style>
	.demo {
		position: fixed;
		top: 0;
		left: 50%;
		transform: translateX(-50%);
		z-index: 300;
		padding: 3px 10px;
		font: 600 11px/1.4 system-ui, sans-serif;
		letter-spacing: 0.04em;
		color: #fff;
		background: rgba(185, 28, 28, 0.85);
		border-radius: 0 0 6px 6px;
		pointer-events: none;
		white-space: nowrap;
	}
	.failure {
		position: fixed;
		inset: 40% 10% auto;
		color: #fff;
		font: 14px system-ui, sans-serif;
		text-align: center;
	}
</style>
