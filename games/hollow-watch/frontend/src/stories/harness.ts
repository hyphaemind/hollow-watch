/**
 * Storybook-only helpers. Fixture transports are created here and nowhere in the app build
 * (src/game/launch.ts never imports them).
 */
import { FixtureTransport, RgsError, parseLaunchParams, type BaseBookEvent, type Book, type Round } from 'studio-slot-core';
import { SlotController } from 'studio-slot-game';
import { config } from '../game/config';
import { GAME } from '../generated/game';
import fixtures from '../fixtures/books.json';

export type FixtureFile = { modes: Record<string, { label: string; book: Book }[]>; eventExamples: Record<string, BaseBookEvent> };
export const FIXTURES = fixtures as unknown as FixtureFile;

export const modeCosts = Object.fromEntries(Object.entries(GAME.betModes).map(([k, v]) => [k, v.cost]));

export function fixtureBook(mode: string, label: string): Book | undefined {
	return FIXTURES.modes[mode]?.find((b) => b.label === label)?.book;
}

export interface HarnessOptions {
	search?: string;
	balance?: number;
	currency?: string;
	failAuth?: boolean;
	activeRound?: Round | null;
	queue?: { mode: string; label: string };
}

export function createHarness(opts: HarnessOptions = {}) {
	const books = Object.fromEntries(Object.entries(FIXTURES.modes).map(([m, list]) => [m, list.map((x) => x.book)]));
	const transport = new FixtureTransport({
		books,
		modeCosts,
		balance: opts.balance ?? 1_000_000_000,
		currency: opts.currency ?? 'USD',
		activeRound: opts.activeRound ?? null,
		failNext: opts.failAuth ? new RgsError('ERR_VAL', 400, 'session expired') : null,
	});
	if (opts.queue) {
		const idx = FIXTURES.modes[opts.queue.mode]?.findIndex((b) => b.label === opts.queue!.label) ?? 0;
		transport.queue(opts.queue.mode, Math.max(0, idx));
	}
	const launch = parseLaunchParams(opts.search ?? '', { supportedLanguages: GAME.languages });
	const controller = new SlotController({ config, launch, transport, production: false, silent: true });
	return { controller, transport };
}
