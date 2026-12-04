// Procedural timing cues for the greybox. No media downloads or production audio assets.
export function makeCues() {
	let ctx, output;
	let enabled = false;
	const level = .38;
	const roundTones = {
		advance: [[110, 82, .13, .12], [94, 72, .095, .08, .28], [110, 80, .11, .10, .56]],
		anticipate: [[74, 148, .81, .085], [110, 164, .62, .035, .19]],
		hit: [[174, 84, .07, .12]],
		neutral: [[130, 100, .14, .085]],
		award: [[220, 220, .15, .092], [277.18, 277.18, .14, .08, .10], [329.63, 329.63, .18, .075, .20]],
		'night-retrigger': [[392, 391, .26, .05], [587.33, 586, .32, .034, .13]],
		settled: [[99, 74, .09, .055]],
	};
	function volume() {
		if (ctx) output.gain.setTargetAtTime(enabled && !document.hidden ? level : 0, ctx.currentTime, .012);
	}
	document.addEventListener('visibilitychange', volume);
	return {
		get enabled() { return enabled; },
		async enable() {
			try {
				if (!ctx) {
					ctx = new AudioContext();
					output = ctx.createGain();
					output.gain.value = 0;
					output.connect(ctx.destination);
				}
				if (ctx.state !== 'running') await ctx.resume();
				enabled = ctx.state === 'running';
				volume();
			} catch {
				enabled = false;
			}
			return enabled;
		},
		mute() { enabled = false; volume(); },
		play(name, column = 0) {
			if (!enabled || ctx.state !== 'running' || document.hidden) return false;
			const pitch = 2 ** (column / 12);
			const notes = name === 'land' ? [[172 * pitch, 100 * pitch, .095, .13],
				[435 * pitch, 285 * pitch, .055, .075, .025]] : roundTones[name];
			if (!notes) return false;
			for (const [from, to, duration, gain, delay = 0] of notes) {
				const start = ctx.currentTime + .006 + delay;
				const oscillator = ctx.createOscillator();
				const envelope = ctx.createGain();
				oscillator.type = name === 'anticipate' || name === 'award' || name === 'night-retrigger' ? 'sine' : 'triangle';
				oscillator.frequency.setValueAtTime(from, start);
				oscillator.frequency.exponentialRampToValueAtTime(to, start + duration);
				envelope.gain.setValueAtTime(.0001, start);
				envelope.gain.linearRampToValueAtTime(gain, start + (name === 'anticipate' ? .18 : .012));
				envelope.gain.exponentialRampToValueAtTime(.0001, start + duration);
				oscillator.connect(envelope).connect(output);
				oscillator.onended = () => { oscillator.disconnect(); envelope.disconnect(); };
				oscillator.start(start);
				oscillator.stop(start + duration + .01);
			}
			return true;
		},
	};
}
