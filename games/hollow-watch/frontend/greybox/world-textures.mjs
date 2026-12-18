import * as T from 'three';

const wrap = (n, p) => ((n % p) + p) % p;
const mix = T.MathUtils.lerp;
const unit = x => Math.max(0, Math.min(1, x));
const smooth = x => { const t = unit(x); return t * t * (3 - 2 * t); };
const hash = (x, y, seed) => {
	let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041);
	n = Math.imul(n ^ (n >>> 13), 1274126177);
	return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
};
export function tileNoise(u, v, period, seed) {
	const x = u * period, y = v * period;
	const ix = Math.floor(x), iy = Math.floor(y);
	const tx = smooth(x - ix), ty = smooth(y - iy);
	const at = (dx, dy) => hash(wrap(ix + dx, period), wrap(iy + dy, period), seed);
	return mix(mix(at(0, 0), at(1, 0), tx), mix(at(0, 1), at(1, 1), tx), ty);
}

const cache = new Map();
const harborArt = new Map();
const cached = (key, build) => {
	if (!cache.has(key)) cache.set(key, build());
	return cache.get(key);
};
function texture(bytes, width, height, { repeat = false, srgb = true } = {}) {
	const tex = new T.DataTexture(bytes, width, height);
	tex.colorSpace = srgb ? T.SRGBColorSpace : T.NoColorSpace;
	if (repeat) tex.wrapS = tex.wrapT = T.RepeatWrapping;
	tex.generateMipmaps = true;
	tex.minFilter = T.LinearMipmapLinearFilter;
	tex.magFilter = T.LinearFilter;
	tex.anisotropy = repeat ? 4 : 1;
	tex.needsUpdate = true;
	return tex;
}
const rgba = (bytes, i, r, g, b, a = 255) => {
	bytes[i] = r; bytes[i + 1] = g; bytes[i + 2] = b; bytes[i + 3] = a;
};

export async function prepareHarborArt(sources) {
	const loader = new T.TextureLoader();
	const ready = await Promise.allSettled(Object.entries(sources).map(async ([name, url]) => {
		const map = await loader.loadAsync(url);
		map.colorSpace = T.SRGBColorSpace;
		if (name.startsWith('sky-')) {
			harborArt.set(name, { map });
			return;
		}
		map.wrapS = map.wrapT = T.RepeatWrapping;
		map.anisotropy = 4;
		const bumpMap = map.clone();
		bumpMap.colorSpace = T.NoColorSpace;
		harborArt.set(name, { map, bumpMap });
	}));
	return ready.every(result => result.status === 'fulfilled');
}

export const harborSkyMap = mode => harborArt.get(`sky-${mode}`)?.map;

export function harborTile(role) {
	return cached(role, () => {
		const stone = role === 'cobblestone', brick = role === 'brick', wood = role === 'clapboard';
		const size = stone || brick ? 256 : 128;
		const color = new Uint8ClampedArray(size * size * 4);
		const relief = stone || brick ? new Uint8ClampedArray(color.length) : null;
		const rough = stone ? new Uint8ClampedArray(color.length) : null;
		for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
			const u = x / size, v = y / size, i = (y * size + x) * 4;
			const cloud = tileNoise(u, v, 4, 41), grain = hash(x, y, 37) - .5;
			const runoff = tileNoise(u * 4, v, 4, 79);
			if (stone || brick) {
				const cols = stone ? 7 : 5, rows = stone ? 8 : 14;
				const row = Math.floor(v * rows), stagger = wrap(u * cols + (row % 2) * .5, cols);
				const col = Math.floor(stagger), variation = hash(col, row, 67);
				const dx = Math.abs(stagger - col - .5 + (variation - .5) * .083);
				const dy = Math.abs(v * rows - row - .5);
				const edge = stone ? .475 - ((dx ** 4 + dy ** 4) ** .25) : Math.min(.47 - dx, .445 - dy);
				const top = smooth((edge + grain * .023) / .12);
				const grime = 11 * cloud + 17 * runoff;
				const base = mix(stone ? 26 : 47, (stone ? 89 : 119) + 50 * variation - grime, top) + 13 * grain;
				const lip = stone ? 9 * top : 8 * smooth(edge / .035) * (1 - top) * Number(v * rows - row < .5);
				if (stone) rgba(color, i, base * .77 + lip, base * .93 + lip, base + lip);
				else rgba(color, i, base * (1 + .13 * top) + lip, base * (1 - .23 * top) + lip, base * (1 - .32 * top) + lip);
				const height = 32 + 180 * top + 16 * grain;
				rgba(relief, i, height, height, height);
				if (rough) {
					const wet = smooth((cloud + .25 * runoff - .26) / .57);
					const r = mix(174, 109 - 42 * wet, top);
					rgba(rough, i, r, r, r);
				}
			} else if (wood) {
				const row = Math.floor(v * 6), seam = smooth(wrap(v * 6, 1) / .13);
				const longGrain = tileNoise(u, v * 10, 4, 13);
				const base = mix(24, 72 + 42 * hash(0, row, 75) + 28 * longGrain - 15 * cloud, seam) + 8 * grain;
				rgba(color, i, base * 1.17, base * .86, base * .65);
			} else {
				const plaster = role === 'plaster';
				const base = (plaster ? 133 : 68) + 36 * cloud - (plaster ? 45 : 24) * runoff + 15 * grain;
				const rust = role === 'rusted_metal' ? smooth((cloud - .57) * 5) : 0;
				rgba(color, i, base * .91 + 30 * rust, base + 5 * rust, base * 1.03 - 14 * rust);
			}
		}
		const data = bytes => texture(bytes, size, size, { repeat: true, srgb: false });
		return { map: texture(color, size, size, { repeat: true }),
			...(relief && { bumpMap: data(relief) }), ...(rough && { roughnessMap: data(rough) }) };
	});
}

export function harborCladding(role, { side, tint }) {
	const painted = harborArt.get(role);
	return new T.MeshStandardMaterial({
		...(painted ?? harborTile(role)), side, color: tint ?? '#ffffff', vertexColors: true,
		roughness: role === 'cobblestone' ? painted ? .64 : 1 : role === 'rusted_metal' ? .48 : .83,
		bumpScale: painted ? .047 : role === 'cobblestone' ? .085 : .037,
		metalness: role === 'rusted_metal' ? .23 : 0,
	});
}

export function harborSignMap() {
	if (typeof document === 'undefined') return null;
	return cached('harbor-sign', () => {
		const canvas = document.createElement('canvas');
		canvas.width = 640;
		canvas.height = 128;
		const ctx = canvas.getContext('2d');
		if (!ctx) return null;
		const enamel = ctx.createLinearGradient(0, 0, 0, canvas.height);
		enamel.addColorStop(0, '#334a49');
		enamel.addColorStop(.6, '#14292c');
		enamel.addColorStop(1, '#0a181b');
		ctx.fillStyle = enamel;
		ctx.fillRect(0, 0, canvas.width, canvas.height);
		for (let i = 0; i < 320; i++) {
			ctx.fillStyle = i % 2 ? '#141b19a0' : '#b88b6840';
			ctx.fillRect(hash(i, 0, 73) * 640, hash(i, 1, 73) * 128, 1 + hash(i, 2, 73) * 4, 2);
		}
		ctx.strokeStyle = '#b18b55';
		ctx.lineWidth = 6;
		ctx.strokeRect(6, 6, 628, 116);
		ctx.strokeStyle = '#5d543e';
		ctx.lineWidth = 2;
		ctx.strokeRect(15, 15, 610, 98);
		ctx.fillStyle = '#dfc79b';
		ctx.font = 'bold 61px Georgia, serif';
		ctx.textAlign = 'center';
		ctx.textBaseline = 'middle';
		ctx.fillText('HARBOUR OFFICE', 320, 66, 545);
		for (const x of [26, 614]) for (const y of [25, 103]) {
			ctx.beginPath();
			ctx.fillStyle = '#c09a62';
			ctx.arc(x, y, 4, 0, Math.PI * 2);
			ctx.fill();
		}
		const map = new T.CanvasTexture(canvas);
		map.colorSpace = T.SRGBColorSpace;
		map.anisotropy = 4;
		return map;
	});
}

// Small, baked cards. Alpha replaces full-screen bloom and expensive real reflections.
export function atmosphereMap(kind, moon = [.6, .1], aspect = 1) {
	return cached(`atmosphere:${kind}:${kind === 'sky' ? `${moon.join(',')}:${aspect}` : ''}`, () => {
		const width = kind === 'sky' || kind === 'reflection' ? 256 : 128;
		const height = kind === 'sky' ? 256 : 128;
		const bytes = new Uint8ClampedArray(width * height * 4);
		for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
			const u = (x + .5) / width, v = (y + .5) / height, i = (y * width + x) * 4;
			const dx = 2 * u - 1, dy = 2 * v - 1;
			const grain = tileNoise(u * .8, v * 2.1, 6, 91);
			if (kind === 'sky') {
				const h = smooth(v * 1.45), d = Math.hypot((u - moon[0]) * aspect, v - (1 - moon[1]));
				const radius = aspect > 1 ? .019 : .016;
				const disc = 1 - smooth((d - radius + .0015) / .005);
				const cloud = smooth((grain + .19 * tileNoise(u, v * 3, 9, 117) - .34) / .65);
				const halo = 41 * Math.exp(-d * 11) + 37 * Math.exp(-d * 48);
				const moonlight = halo + disc * (109 + 40 * grain) * (1 - .28 * cloud);
				rgba(bytes, i, mix(31, 8, h) + cloud * 14 + moonlight * .77,
					mix(62, 19, h) + cloud * 22 + moonlight * .92, mix(76, 36, h) + cloud * 27 + moonlight);
			} else if (kind === 'reflection') {
				const strips = Math.floor(v * 49), shift = (hash(0, strips, 79) - .5) * .29;
				const core = Math.exp(-1.6 * ((dx + shift) / (.15 + .48 * v)) ** 2);
				const breakage = (.18 + .82 * tileNoise(u * 2, v * 8, 10, 81)) * hash(0, strips, 37);
				const seam = smooth(Math.sin(Math.PI * wrap(v * 49, 1)) * 4);
				const fade = smooth(v * 8) * smooth((1 - v) * 5) * smooth((1 - Math.abs(dx)) * 8);
				rgba(bytes, i, 255, 191 + 37 * v, 124 + 65 * v, 230 * core * breakage * seam * fade);
			} else {
				const falloff = Math.max(0, 1 - dx * dx - dy * dy);
				const alpha = kind === 'mist' ? falloff ** 2 * (.17 + .83 * grain) : falloff ** 4;
				rgba(bytes, i, 255, 255, 255, 255 * alpha);
			}
		}
		return texture(bytes, width, height);
	});
}

export function apertureMap(kind) {
	return cached(`aperture:${kind}`, () => {
		const glazed = ['amber', 'sea', 'ember', 'oak', 'teak'].includes(kind);
		const w = 128, h = 192, data = new Uint8ClampedArray(w * h * 4);
		for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
			const u = (x + .5) / w, v = (y + .5) / h, i = (y * w + x) * 4;
			const grain = tileNoise(u * 3, v, 9, 361), speckle = hash(x, y, 71);
			if (glazed) {
				const door = kind === 'oak' || kind === 'teak';
				const cold = kind === 'sea' || kind === 'teak';
				const dx = Math.abs(u - .5), edge = .5 - dx;
				const radius = Math.hypot(dx, (v - .679) * 1.38);
				const arch = v > .679 ? .392 - radius : edge - .108;
				const sill = v - (door ? .608 : .119);
				const bevel = Math.min(arch, sill);
				const brass = (n) => rgba(data, i, n, n * .72, n * .38);
				const timber = 17 + grain * 23 + speckle * 9 + 8 * Math.sin(u * 121 + grain * 6);
				const bar = Math.min(dx, Math.abs(v - .679), v < .679 ? Math.abs(dx - .201) : 1,
					v > .679 ? Math.abs(dx - (v - .679) * 1.38) : Math.abs(v - .394));
				if (bevel > .014 && bar > .012 && !(v > .666 && radius < .08)) {
					const glow = Math.exp(-6 * dx ** 2 - 5 * (v - (door ? .68 : kind === 'ember' ? .28 : .48)) ** 2);
					const curtain = !door && dx > .25 + .08 * Math.sin(5 * v) ? .4 + .15 * Math.cos(u * 99) : 1;
					const n = (.31 + .69 * glow) * (.67 + .36 * grain + .1 * speckle) * curtain * (kind === 'ember' ? .75 : 1) * Math.min(1, .46 + Math.min(bar, bevel) * 9);
					if (cold) rgba(data, i, 24 + 56*n, 40 + 157*n, 48 + 159*n);
					else rgba(data, i, 64 + 223*n, 27 + 153*n, 14 + 72*n*n);
				} else if (Math.abs(bevel + .028) < .009 || Math.abs(edge - .031) < .006 || Math.abs(v - .048) < .006 || (bevel > 0 && v > .66 && radius < .062)) {
					brass(98 + 76 * grain);
				} else if (door && v < .56 && edge > .11 && dx > .033) {
					const inset = Math.min(dx - .033, edge - .11, Math.abs(v - .29), .56 - v, v - .09);
					if (Math.hypot(dx - .089, (v - .37) * 1.55) < .032) brass(222);
					else if (inset > .011 && inset < .023) brass(99);
					else rgba(data, i, timber * 1.19, timber * .81, timber * .65);
				} else {
					const n = bevel > 0 ? 19 : timber * (.63 + .38 * Number(v > .5));
					rgba(data, i, n * .79, n, n * 1.13);
				}
				continue;
			}
			if (kind === 'boss-room') {
				const x = Math.abs(u - .67), y = v - .80;
				const spread = .17 + .39 * Math.max(0, -y);
				const pool = Math.exp(-((x / spread) ** 2) - 3.0 * Math.abs(y));
				const wainscot = v < .29 ? .57 + .10 * smooth(wrap(u * 9, 1) * 7) : v < .32 ? .51 : 1;
				const corner = .4 + .60 * smooth(Math.min(u, 1 - u) * 8);
				const stains = tileNoise(u, v, 5, 191) * 18 + grain * 14 + speckle * 8;
				const n = (63 + 132 * pool + stains) * corner * wainscot;
				if (x < .084 && y > .014 && y < .05) rgba(data, i, 74, 54, 45);
				else if (x < .040 && y > -.060 && y <= .014) rgba(data, i, 255, 228 + 24 * speckle, 168 + 66 * speckle);
				else if (x < .052 && y > -.073 && y <= -.060) rgba(data, i, 90, 66, 49);
				else rgba(data, i, n, n * .78, n * .58);
				continue;
			}
			if (kind === 'room') {
				const lamp = Math.exp(-4.1 * ((u - .50) ** 2 + (v - .75) ** 2));
				const frameShadow = smooth(Math.min(u, 1 - u) * 9);
				const wood = v < .20 ? .59 + .10 * Number(wrap(u * 13, 1) > .16) : v < .228 ? .44 : 1;
				const n = (29 + 84 * lamp) * (.32 + .68 * frameShadow) * wood + grain * 7 + speckle * 4;
				rgba(data, i, n, n * .61, n * .31);
				continue;
			}
			const door = kind === 'door' || kind === 'boss-door';
			const barred = kind === 'boss-door' || kind === 'boss-shutter';
			const rail = Math.min(u, 1 - u) < .118 || Math.min(v, 1 - v) < .074;
			const mutedRail = .5 + .5 * Number(v > .08 && v < .925 && Math.min(u, 1 - u) > .035);
			const division = Math.abs(u - .5) < .022 || Math.abs(v - .54) < .033;
			const slat = wrap(v * 17, 1), plank = wrap(u * 5, 1);
			const transom = kind === 'door' && !division && !rail && v > .63 && v < .87 && Math.abs(v - .746) > .013;
			const nail = rail && Math.hypot((Math.min(u, 1 - u) - .081), (Math.abs(v - .5) - .342) * 1.35) < .015;
			const level = 17 + 13 * grain + 5 * speckle;
			const brace = Math.abs(v - .15 - .70 * u);
			if (barred && brace < .054 && !rail) {
				const n = 49 + 20 * grain + 8 * speckle + (brace > .039 ? v > .15 + .70 * u ? 15 : -21 : 0);
				rgba(data, i, n * 1.16, n, n * 1.01);
			} else if (nail) rgba(data, i, 109, 91, 58);
			else if (transom) {
				const lamplight = (.25 + .68 * Math.exp(-8 * ((u - .47) ** 2 + (v - .78) ** 2))) * (.76 + .24 * grain);
				rgba(data, i, 36 + 68 * lamplight, 28 + 38 * lamplight, 28 + 8 * lamplight);
			} else if (rail || division) {
				const n = level * mutedRail + 8;
				rgba(data, i, n * .96, n, n * 1.08);
			} else if (door) {
				const n = level + 12 * smooth(plank * 8) - 6 * Number(v < .48 && v > .23);
				rgba(data, i, n * 1.28, n * .98, n * .81);
			} else if (slat < .12) rgba(data, i, 55 + 24 * grain, 37 + 15 * grain, 25 + 5 * grain);
			else rgba(data, i, level + 10 * slat, level + 14 * slat, level + 18 * slat);
		}
		const map = texture(data, w, h);
		if (kind === 'boss-room') map.channel = 2;
		return map;
	});
}