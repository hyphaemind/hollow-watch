<script lang="ts">
	import { SlotGame } from 'studio-slot-game';
	import { createHarness, fixtureBook, modeCosts } from './harness';

	/** Plays one fixture book end to end (or a single event of it when `eventType` is set). */
	type Props = { mode: string; label: string; eventType?: string; autoplay?: boolean };
	const { mode, label, eventType, autoplay = true }: Props = $props();
	const { controller } = createHarness();
	let status = $state('loading');

	async function run() {
		const book = fixtureBook(mode, label);
		if (!book) {
			status = `no fixture ${mode}/${label}; run studio fixtures`;
			return;
		}
		status = 'playing';
		try {
			if (eventType) {
				const index = book.events.findIndex((e) => e.type === eventType);
				await controller.presentEvent(book.events, index, 1_000_000, modeCosts[mode] ?? 1);
			} else await controller.present(book.events, 1_000_000, modeCosts[mode] ?? 1);
			status = 'done';
		} catch (err) {
			status = `error: ${(err as Error).message}`;
		}
	}
	$effect(() => {
		if (controller.ui.phase === 'ready' && status === 'loading' && autoplay) void run();
	});
</script>

<SlotGame {controller} production={false} />
<div class="status" data-testid="book-status">{mode}/{label}{eventType ? `/${eventType}` : ''}: {status} <button onclick={run}>replay</button></div>

<style>
	.status {
		position: fixed;
		left: 8px;
		top: 8px;
		z-index: 500;
		font: 12px monospace;
		color: #fff;
		background: rgba(0, 0, 0, 0.7);
		padding: 4px 8px;
		border-radius: 4px;
	}
</style>
