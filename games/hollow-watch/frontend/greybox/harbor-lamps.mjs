import { baseLanding } from './timeline.mjs';

const unit = n => Math.max(0, Math.min(1, n));
// Two banks of three rooms. A bank fades out before it is reassigned, so even
// adjacent columns cannot briefly produce a ninth light. The book owns land times.
export function roomBank(landed, bank, at, reduced = false) {
	let col = -1;
	for (let c = bank; c < 5; c += 2) {
		if (landed[c] != null && at >= landed[c] + baseLanding.open) col = c;
	}
	if (col < 0) return null;
	const since = at - landed[col] - baseLanding.open;
	const next = col + 2 < 5 ? landed[col + 2] : null;
	const gain = reduced ? 1 : unit(since / 95) * (next == null ? 1 : unit((next + baseLanding.open - at) / 95));
	return { col, gain };
}
