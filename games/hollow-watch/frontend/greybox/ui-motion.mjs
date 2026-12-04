const rest = Object.freeze({ y: 0, squash: 1, opacity: 1 });

// Time since the corresponding aperture exposed its recorded symbol.
export function landingFrame(age, reduced = false) {
	if (reduced || age >= 220 || !Number.isFinite(age)) return rest;
	if (age < 45) {
		const t = Math.max(0, age) / 45;
		const lift = 1 - (1 - t) ** 2;
		return { y: -12 * lift || 0, squash: 1, opacity: .52 + .48 * lift };
	}
	if (age < 120) {
		const drop = ((age - 45) / 75) ** 2;
		return { y: -12 + 20 * drop, squash: 1 - .08 * drop, opacity: 1 };
	}
	const overshoot = (1 - (age - 120) / 100) ** 3;
	return { y: 8 * overshoot, squash: 1 - .08 * overshoot, opacity: 1 };
}

export const canSkipResult = (started, now) => started != null && now - started >= 400;
