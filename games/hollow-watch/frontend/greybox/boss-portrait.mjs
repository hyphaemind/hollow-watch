import * as T from 'three';

// An original aquatint of a harbor watchman. Frame, mat and ink share one flat face.
const colors = ['#463526', '#ab8652', '#33251e', '#bba37a', '#695849', '#262930', '#9b7b60', '#ddbc89'];
const shapes = [
	[5, [[6,41],[8,35],[16,30],[18,26],[23,26],[25,31],[31,35],[31,41]]], // coat
	[6, [[13,18],[24,17],[24,21],[27,24],[24,25],[23,29],[19,30],[15,26]]], // profile
	[5, [[12,20],[22,20],[20,23],[17,23],[17,26],[14,26]]], // temple in shadow
	[5, [[9,18],[13,16],[14,12],[20,10],[24,13],[25,16],[28,17],[26,19],[10,20]]], // peaked cap
	[1, [[14,16],[24,15],[25,16],[13,18]]], // cap braid
	[7, [[21,21],[24,21],[23,22],[21,22]]], // eye
	[3, [[15,28],[20,32],[18,36],[13,31]]], // collar
	[6, [[23,29],[25,31],[20,35],[21,32]]],
	[3, [[22,22],[24,22],[26,24],[24,24]]], // edge of the face turned into light
	[2, [[19,26],[24,25],[23,27],[21,27]]],
	[4, [[8,39],[14,35],[18,35],[10,41]]],
];
function inside(x, y, polygon) {
	let hit = false;
	for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
		const [a,b] = polygon[i], [c,d] = polygon[j];
		if ((b > y) !== (d > y) && x < (c-a) * (y-b) / (d-b) + a) hit = !hit;
	}
	return hit;
}

// One short envelope per recorded damaging impact, never an aim/fire cue.
const INK_SETTLE_MS = 240;
export function portraitHit(state, at, reduced) {
	if (reduced || state.phase !== 'boss-impact' || !(state.boss?.damage > 0)) return 0;
	const age = at - state.since;
	return age >= 0 && age < INK_SETTLE_MS ? 1 - age / INK_SETTLE_MS : 0;
}

export function portraitTexture() {
	const w = 144, h = 192, data = new Uint8ClampedArray(w * h * 4);
	const palette = colors.map(hex => parseInt(hex.slice(1), 16));
	for (let row = 0; row < h; row++) for (let col = 0; col < w; col++) {
		const x = (col + .5) / 4, y = (row + .5) / 4;
		const edge = Math.min(x, 36 - x, y, 48 - y);
		const oval = ((x - 18) / 13) ** 2 + ((y - 24) / 18) ** 2;
		let index = edge < .48 ? 0 : edge < 1.35 ? 1 : edge < 2.15 ? 0 : edge < 2.55 ? 1 : edge < 3.3 ? 2 : 3;
		let shade = 1;
		if (oval < 1) {
			index = oval > .965 ? 2 : 4;
			for (const [ink, polygon] of shapes) if (inside(x, y, polygon)) index = ink;
			const wash = Math.max(0, 1 - Math.hypot((x - 24) / 20, (y - 19) / 27));
			shade = (index === 4 ? .65 + wash * .39 : .80 + wash * .25) - .065 * Number((row + col * 2) % 9 === 0);
		} else if (edge < 3.3) {
			shade = (y <= x && y < 36 - x ? 1.18 : .92) + .09 * Math.cos(Math.PI * 2 * edge);
		}
		const grain = (((Math.imul(col + 31, 524287) ^ Math.imul(row + 7, 30929)) >>> 4) % 21 - 10) * .47;
		const rgb = palette[index];
		data.set([(rgb >> 16) * shade + grain, (rgb >> 8 & 255) * shade + grain, (rgb & 255) * shade + grain, 255], ((h - 1 - row) * w + col) * 4);
	}
	const map = new T.DataTexture(data, w, h);
	map.colorSpace = T.SRGBColorSpace;
	map.generateMipmaps = true;
	map.minFilter = T.LinearMipmapLinearFilter;
	map.magFilter = T.LinearFilter;
	map.needsUpdate = true;
	return map;
}
