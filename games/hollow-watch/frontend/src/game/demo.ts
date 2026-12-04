/**
 * Play-money demo transport (`studio demo` builds only; `__STUDIO_DEMO__` is false in release builds, so
 * this module is dropped from them). Rounds are real SDK books sampled by weight into demo/books.json.
 */
import { FixtureTransport, parseLaunchParams, type Book } from 'studio-slot-core';
import { GAME } from '../generated/game';

export async function createDemo(search: string) {
	const res = await fetch('./demo/books.json');
	if (!res.ok) throw new Error(`demo books missing (${res.status})`);
	const data = (await res.json()) as { modeCosts: Record<string, number>; modes: Record<string, Book[]> };
	// Ignore any session/RGS parameters: the demo never talks to an RGS.
	const params = new URLSearchParams(search);
	for (const key of ['sessionID', 'rgs_url']) params.delete(key);
	const launch = parseLaunchParams(`?${params}`, { supportedLanguages: GAME.languages });
	const currency = params.get('currency') ?? (launch.social ? 'XSC' : 'USD');
	const transport = new FixtureTransport({ books: data.modes, modeCosts: data.modeCosts, currency, balance: 1_000_000_000 });
	return { launch, transport };
}
