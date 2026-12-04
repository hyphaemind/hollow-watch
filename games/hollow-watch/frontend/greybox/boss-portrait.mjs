import * as T from 'three';

// An original two-tone harbor watchman's print. Frame, mat and ink share one flat
// face, so the beam lands on the picture and its silhouette never becomes a mesh.
// A tiny indexed illustration also builds in Node without an image loader.
const colors = ['#4b3528', '#ba985e', '#36271f', '#d9ba82', '#705457', '#242632', '#967c70', '#f3d4a3'];
const shapes = [
	[5, [[6,41],[8,35],[16,30],[18,26],[23,26],[25,31],[31,35],[31,41]]], // coat
	[6, [[13,18],[24,17],[24,21],[27,24],[24,25],[23,29],[19,30],[15,26]]], // profile
	[5, [[12,20],[22,20],[20,23],[17,23],[17,26],[14,26]]], // temple in shadow
	[5, [[9,18],[13,16],[14,12],[20,10],[24,13],[25,16],[28,17],[26,19],[10,20]]], // peaked cap
	[1, [[14,16],[24,15],[25,16],[13,18]]], // cap braid
	[7, [[21,21],[24,21],[23,22],[21,22]]], // eye
	[3, [[15,28],[20,32],[18,36],[13,31]]], // collar
	[6, [[23,29],[25,31],[20,35],[21,32]]],
];
function inside(x, y, polygon) {
	let hit = false;
	for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
		const [a,b] = polygon[i], [c,d] = polygon[j];
		if ((b > y) !== (d > y) && x < (c-a) * (y-b) / (d-b) + a) hit = !hit;
	}
	return hit;
}
export function portraitTexture() {
	const w = 72, h = 96, data = new Uint8Array(w * h * 4);
	const palette = colors.map(hex => parseInt(hex.slice(1), 16));
	for (let row = 0; row < h; row++) for (let col = 0; col < w; col++) {
		const x = (col + .5) / 2, y = (row + .5) / 2;
		const edge = Math.min(x, 36-x, y, 48-y);
		let index = edge < .6 ? 0 : edge < 1.4 ? 1 : edge < 2.5 ? 0 : edge < 3 ? 1 : edge < 4 ? 2 : 3;
		if (((x-18)/13)**2 + ((y-24)/18)**2 < 1) {
			index = 4;
			for (const [ink, polygon] of shapes) if (inside(x, y, polygon)) index = ink;
		}
		const rgb = palette[index];
		data.set([rgb >> 16, rgb >> 8 & 255, rgb & 255, 255], ((h-1-row)*w+col)*4);
	}
	const map = new T.DataTexture(data, w, h);
	map.colorSpace = T.SRGBColorSpace;
	map.generateMipmaps = true;
	map.minFilter = T.LinearMipmapLinearFilter;
	map.magFilter = T.LinearFilter;
	map.needsUpdate = true;
	return map;
}
