import * as T from 'three';
import { apertureMap } from './world-textures.mjs';

export const apertureUV = geometry => {
	geometry.setAttribute('uv', new T.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2));
	return geometry;
};

// Room backs are opaque, recessed behind the actor and clipped naturally by the
// existing masonry. Every cell reads from the same dim, painted plaster texture.
export function roomBacks(quads) {
	const positions = [], uv = [], indices = [];
	for (const [i, quad] of quads.entries()) {
		for (const point of quad) positions.push(...point.toArray());
		uv.push(0, 1, 1, 1, 1, 0, 0, 0);
		const k = i * 4;
		indices.push(k, k + 1, k + 2, k, k + 2, k + 3);
	}
	const geometry = new T.BufferGeometry();
	const color = new T.BufferAttribute(new Float32Array(quads.length * 12), 3).setUsage(T.DynamicDrawUsage);
	geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
	geometry.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
	geometry.setAttribute('color', color);
	geometry.setIndex(indices);
	const object = new T.Mesh(geometry, new T.MeshBasicMaterial({ map: apertureMap('room'),
		side: T.DoubleSide, vertexColors: true, toneMapped: false }));
	object.name = 'harbor_room_backs';
	const levels = new Float32Array(quads.length).fill(-1);
	return { object, setLevel(i, gain) {
		const level = Math.fround(gain);
		if (levels[i] === level) return;
		levels[i] = level;
		for (let v = i * 4; v < (i + 1) * 4; v++) color.setXYZ(v, level, level, level);
		color.needsUpdate = true;
	} };
}
