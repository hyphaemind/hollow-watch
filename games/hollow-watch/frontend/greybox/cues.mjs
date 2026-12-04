import { duckLevel, duckRelease, proceduralFallback, rain, resolveCue } from './audio-sheet.mjs';

// Optional takes: removing a file switches that voice to its procedural fallback.
const inlineTakes = import.meta.glob('./audio/*.mp3', { eager: true, query: '?inline', import: 'default' });
const masterLevel = .84;

function rainFallback(ctx) {
	const buffer = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate);
	const data = buffer.getChannelData(0);
	let drift = 0;
	for (let i = 0; i < data.length; i++) {
		drift += .19 * (Math.random() * 2 - 1 - drift);
		data[i] = .075 * drift * Math.min(1, i / 64, (data.length - 1 - i) / 64);
	}
	return buffer;
}

export function makeCues() {
	let ctx, master, mix, rainVoice, pending, decoded, enabled = false, flutter = 0, duckUntil = 0;
	const buffers = new Map();
	const voices = new Map();
	const audible = () => enabled && ctx.state === 'running' && !document.hidden;

	function setup() {
		ctx = new AudioContext({ latencyHint: 'interactive' });
		master = ctx.createGain();
		master.gain.value = 0;
		master.connect(ctx.destination);
		const limiter = ctx.createDynamicsCompressor();
		limiter.threshold.value = -8;
		limiter.knee.value = 0;
		limiter.ratio.value = 20;
		limiter.attack.value = .003;
		limiter.release.value = .10;
		limiter.connect(master);
		mix = Object.fromEntries(Object.entries({ ambience: 1, music: .95, sfx: .89, ui: .72 }).map(([name, level]) => {
			const bus = ctx.createGain();
			bus.gain.value = level;
			bus.connect(limiter);
			return [name, bus];
		}));
	}

	async function load() {
		await Promise.all(Object.entries(inlineTakes).map(async ([path, url]) => {
			try {
				const bytes = Uint8Array.from(atob(url.slice(url.indexOf(',') + 1)), c => c.charCodeAt(0));
				buffers.set(path.slice('./audio/'.length, -4), await ctx.decodeAudioData(bytes.buffer));
			} catch { /* The mixer substitutes procedural voices for absent or undecodable takes. */ }
		}));
		if (!buffers.has(rain.id)) buffers.set(rain.id, rainFallback(ctx));
	}

	function playLayer(layer, at, group) {
		const buffer = buffers.get(layer.id);
		if (layer.id && !buffer) layer = proceduralFallback(layer);
		if (!layer) return false;
		const start = at + layer.offset;
		const envelope = ctx.createGain();
		let voice;
		if (buffer) {
			voice = ctx.createBufferSource();
			voice.buffer = buffer;
			voice.playbackRate.value = layer.rate;
			envelope.gain.value = layer.gain;
		} else {
			voice = ctx.createOscillator();
			voice.type = layer.wave;
			voice.frequency.setValueAtTime(layer.from, start);
			voice.frequency.exponentialRampToValueAtTime(layer.to, start + layer.duration);
			envelope.gain.setValueAtTime(.0001, start);
			envelope.gain.linearRampToValueAtTime(layer.gain, start + layer.attack);
			envelope.gain.exponentialRampToValueAtTime(.0001, start + layer.duration);
		}
		voice.connect(envelope).connect(mix[layer.bus]);
		voices.set(voice, { group, start });
		voice.onended = () => { voices.delete(voice); voice.disconnect(); envelope.disconnect(); };
		voice.start(start);
		if (!buffer) voice.stop(start + layer.duration);
		return true;
	}

	function cancelVoices(group) {
		for (const [voice, { start, group: tag }] of voices) {
			if (group && (tag !== group || start <= ctx.currentTime)) continue;
			voice.stop(ctx.currentTime + (group ? 0 : .03));
			voices.delete(voice);
		}
	}

	function sync() {
		if (!ctx) return;
		const at = ctx.currentTime;
		const on = audible();
		master.gain.cancelScheduledValues(at);
		master.gain.setTargetAtTime(on ? masterLevel : 0, at, .009);
		if (on && !rainVoice && buffers.has(rain.id)) {
			const voice = ctx.createBufferSource();
			const level = ctx.createGain();
			voice.buffer = buffers.get(rain.id);
			voice.loop = true;
			level.gain.value = rain.gain;
			voice.connect(level).connect(mix.ambience);
			voice.onended = () => { voice.disconnect(); level.disconnect(); };
			voice.start(at);
			rainVoice = voice;
		} else if (!on) {
			rainVoice?.stop(at + .045);
			rainVoice = null;
			cancelVoices();
			duckUntil = 0;
			mix.ambience.gain.cancelScheduledValues(at);
			mix.ambience.gain.setValueAtTime(1, at + .045);
		}
	}

	function duck(at, hold) {
		const gain = mix.ambience.gain;
		duckUntil = Math.max(duckUntil, at + hold);
		if (gain.cancelAndHoldAtTime) gain.cancelAndHoldAtTime(at);
		else {
			gain.cancelScheduledValues(at);
			gain.setValueAtTime(gain.value, at);
		}
		gain.linearRampToValueAtTime(duckLevel, at + .025);
		gain.setValueAtTime(duckLevel, duckUntil);
		gain.linearRampToValueAtTime(1, duckUntil + duckRelease);
	}

	document.addEventListener('visibilitychange', sync);
	return {
		get enabled() { return enabled; },
		enable() {
			if (pending) return pending;
			pending = (async () => {
				try {
					if (!ctx) setup();
					if (ctx.state !== 'running') await ctx.resume();
					await (decoded ??= load());
					enabled = ctx.state === 'running';
					sync();
				} catch { enabled = false; }
				return enabled;
			})().finally(() => { pending = null; });
			return pending;
		},
		mute() { enabled = false; sync(); },
		play(event) {
			if (event.phase === 'advance') flutter = Math.random() * 2 - 1;
			if (!audible()) return false;
			if (event.phase === 'award') cancelVoices('count');
			const { layers, duck: hold } = resolveCue(event, flutter);
			const at = ctx.currentTime;
			if (hold) duck(at, hold);
			const group = event.phase === 'tier' && event.amount > 100 ? 'count' : null;
			let played = false;
			for (const layer of layers) played = playLayer(layer, at, group) || played;
			return played;
		},
	};
}
