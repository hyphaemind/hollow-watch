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

// Presentation-only timing: consume the current beat and its recorded start,
// so a skipped render frame doesn't restart the animation on the next beat.
export function investigatorMotion(state, at, reduced) {
	if (reduced) return { breath: 0, sway: 0, aim: 0, kick: 0 };
	const time = at / 1000;
	const age = at - state.since;
	let aim = 0, shotAge = Infinity;
	if (age >= 0) {
		if (state.phase === 'boss-impact' && state.boss?.damage > 0) {
			shotAge = 90 + age;
			aim = 1 - smooth(saturate(age / 165));
		} else if (Number.isInteger(state.target)) {
			switch (state.phase) {
				case 'aim': aim = 1 - (1 - saturate(age / (state.beatMs || 100))) ** 2; break;
				case 'fire': aim = 1; shotAge = age; break;
				case 'impact': aim = 1; shotAge = 20 + age; break;
				case 'hit': {
					const hit = state.hitTimes?.get(state.target);
					if (state.hits?.has(state.target) && Number.isFinite(hit) && at >= hit) {
						aim = 1;
						// Base uses the late tail for both shot patterns so impact
						// cannot restart the kick. Night Watch has no separate impact beat.
						const lead = state.feature?.kind === 'nightWatch' ? 35 : 55;
						shotAge = lead + at - hit;
					}
					break;
				}
			}
		}
	}
	const kick = (1 - smooth(saturate(shotAge / 130))) * (.78 + .22 * saturate(shotAge / 12));
	return { breath: Math.sin(time * 1.65), sway: Math.sin(time * 1.08 + .8), aim, kick };
}

export function reflectionShimmer(at, index, reduced) {
	if (reduced) return 0;
	const time = at / 1000;
	return .66 * Math.sin(time * 2.25 + index * 2.1) + .34 * Math.sin(time * 4.6 + index * 3.7);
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
