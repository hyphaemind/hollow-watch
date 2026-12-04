const saturate = t => Math.max(0, Math.min(1, t));
const smooth = t => t * t * (3 - 2 * t);

export function lampFlicker(at, index, reduced) {
	if (reduced) return 1;
	const time = at / 1000;
	return 1 + .039 * Math.sin(time * 2.7 + index * 2) + .022 * Math.sin(time * 5.1 + index * 4);
}

export function roomWake(landed, at, reduced) {
	if (landed == null || at < landed) return 0;
	return reduced ? 1 : smooth(saturate((at - landed) / 275));
}

const FLASH_GAP = 350;
const FLASH_TIME = 74;
export function muzzleCue(state, at, reduced) {
	if (reduced) return 0;
	if (state.phase === 'boss-impact') {
		const age = at - state.since;
		return state.boss?.damage > 0 && age >= 0 && age < FLASH_TIME ? 1 - age / FLASH_TIME : 0;
	}
	if (state.phase !== 'hit' || !state.hits?.has(state.target)) return 0;
	const hit = state.hitTimes?.get(state.target), age = at - hit;
	if (!Number.isFinite(hit) || age < 0 || age >= FLASH_TIME) return 0;
	let last = -Infinity;
	// Admit hits in recorded time order, not at arbitrary clock boundaries.
	for (const time of [...state.hitTimes].filter(([id, time]) => state.hits.has(id) && Number.isFinite(time) && time < hit)
		.map(([, time]) => time).sort((a, b) => a - b)) {
		if (time - last >= FLASH_GAP) last = time;
	}
	return hit - last >= FLASH_GAP ? 1 - age / FLASH_TIME : 0;
}
