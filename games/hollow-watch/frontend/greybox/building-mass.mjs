import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TILE, mapSurface } from './materials.mjs';

/**
 * Building mass around the authored playfield.
 *
 * The fifteen openings and the three wall planes they sit on come from the layout and
 * are never touched here. What the layout does not describe is everything that makes a
 * street feel like a place: the side buildings only span 6.5 m of depth and stop 7.5 m
 * from the camera, leaving the foreground empty, and they are two storeys tall with
 * nothing above the cornice. This module continues those same planes toward the camera,
 * stacks upper storeys on them, and closes the far end, so the player is standing in a
 * corridor rather than looking at a diorama that begins in mid-air.
 *
 * Everything is derived from the measured world geometry of `f`, so portrait and
 * landscape each get mass that matches their own camera.
 */

const STOREY = 3.1;

// The near and far vertical edges of a wall, as world points, found by depth rather
// than by quad winding, which differs between the mirrored left and right walls.
function edges(f, wall) {
	const points = f.walls[wall].map(p => f.surface(wall, p));
	const sorted = [...points].sort((a, b) => b.z - a.z);
	const byHeight = pair => [...pair].sort((a, b) => b.y - a.y);
	return { near: byHeight(sorted.slice(0, 2)), far: byHeight(sorted.slice(2)) };
}

export function buildingMass({ T, f, material, groundY }) {
	const objects = [];
	const parts = new Map();
	const add = (role, geometry) => {
		if (!parts.has(role)) parts.set(role, []);
		parts.get(role).push(geometry);
	};
	// A quad as two triangles, with the planar unwrap and the white vertex colour the
	// host materials expect.
	const quad = (role, a, b, c, d) => {
		const position = [a, b, c, a, c, d].flatMap(v => [v.x, v.y, v.z]);
		const geometry = new T.BufferGeometry();
		geometry.setAttribute('position', new T.Float32BufferAttribute(position, 3));
		// Every piece must carry the same attribute set, or mergeGeometries rejects it.
		mapSurface(geometry, TILE[role]);
		add(role, geometry);
		return geometry;
	};
	const box = (role, centre, size, rotationY = 0) => {
		const geometry = new T.BoxGeometry(size.x, size.y, size.z).toNonIndexed();
		geometry.setAttribute('color', new T.Float32BufferAttribute(new Array(geometry.getAttribute('position').count * 3).fill(1), 3));
		const uv = geometry.attributes.uv;
		const p = geometry.attributes.position, n = geometry.attributes.normal;
		for (let i = 0; i < uv.count; i++) {
			uv.setXY(i, (n.getX(i) ? p.getZ(i) : p.getX(i)) / TILE[role],
				(n.getY(i) ? -p.getZ(i) : p.getY(i)) / TILE[role]);
		}
		geometry.setAttribute('uv1', uv);
		if (rotationY) geometry.rotateY(rotationY);
		geometry.translate(centre.x, centre.y, centre.z);
		add(role, geometry);
		return geometry;
	};
	/**
	 * A window recessed into a wall plane. An axis-aligned box cannot do this job:
	 * these walls are angled, so a box sits proud of the surface and reads as a slab
	 * stuck to the outside. This builds the opening in the wall's own basis instead.
	 */
	const recess = (origin, along, up, normal, halfWidth, halfHeight, depth) => {
		const face = sign => [
			origin.clone().addScaledVector(along, -halfWidth).addScaledVector(up, halfHeight).addScaledVector(normal, sign),
			origin.clone().addScaledVector(along, halfWidth).addScaledVector(up, halfHeight).addScaledVector(normal, sign),
			origin.clone().addScaledVector(along, halfWidth).addScaledVector(up, -halfHeight).addScaledVector(normal, sign),
			origin.clone().addScaledVector(along, -halfWidth).addScaledVector(up, -halfHeight).addScaledVector(normal, sign),
		];
		const mouth = face(0), back = face(depth);
		quad('plaster', back[0], back[1], back[2], back[3]);
		for (let i = 0; i < 4; i++) {
			const j = (i + 1) % 4;
			quad('plaster', mouth[i], mouth[j], back[j], back[i]);
		}
	};

	const camZ = f.camera.position.z;
	const up = new T.Vector3(0, 1, 0);
	// Leave a camera-side gap past the right warehouse on the wide stop, facing the quay.
const wallReach = (wall, z) => wall === 'right' && f.mode === '16x9' ? 2.2 : Math.max(2.5, Math.abs(z - camZ) - 1.4);
	for (const wall of ['left', 'right']) {
		const { near, far } = edges(f, wall);
		const inward = near[0].clone().sub(far[0]).setY(0).normalize();
		// Continue the wall's own plane, stopping short of the camera.
		const reach = wallReach(wall, near[0].z);
		const top = near[0].y, base = groundY - .05;
		const endTop = near[0].clone().addScaledVector(inward, reach).setY(top);
		const endBase = endTop.clone().setY(base);
		const nearBase = near[0].clone().setY(base);
		quad('brick', near[0].clone().setY(top), endTop, endBase, nearBase);
		// Into the wall is away from the camera; deriving it from the camera rather
		// than from a hand-picked sign stops the recess inverting into a slab.
		const normal = new T.Vector3().crossVectors(inward, up).normalize();
		if (normal.dot(f.camera.position.clone().sub(near[0])) > 0) normal.negate();
		for (let i = 0; i < 4; i++) {
			const t = (i + .6) / 4.6;
			const at = near[0].clone().addScaledVector(inward, reach * t);
			for (const level of [0, 1]) {
				recess(at.clone().setY(base + 1.6 + level * 2.4), inward, up, normal, .42, .62, .3);
			}
		}
	}
	// Upper storeys on all three walls, stacked on the authored cornice line so the
	// buildings have a silhouette instead of ending at the top of the top window.
	for (const wall of ['left', 'front', 'right']) {
		const { near, far } = edges(f, wall);
		const top = Math.max(near[0].y, far[0].y);
		const levels = wall === 'front' ? 1 : 2;
	const height = wall === 'front' ? (f.mode === '9x16' ? .53 : .27) : STOREY;
		const inward = wall === 'front' ? null : near[0].clone().sub(far[0]).setY(0).normalize();
		const reach = inward ? wallReach(wall, near[0].z) : 0;
		const a = far[0].clone();
		const b = inward ? near[0].clone().addScaledVector(inward, reach) : near[0].clone();
		const along = b.clone().sub(a).setY(0).normalize();
		// The upper storeys sit on the same plane as the wall below, so their windows
		// use that plane's basis too rather than world-axis boxes.
		const into = new T.Vector3().crossVectors(along, up).normalize();
		if (into.dot(f.camera.position.clone().sub(a)) > 0) into.negate();
		for (let level = 0; level < levels; level++) {
			const y0 = top + level * height, y1 = top + (level + 1) * height;
			quad('brick', a.clone().setY(y1), b.clone().setY(y1), b.clone().setY(y0), a.clone().setY(y0));
			const count = wall === 'front' ? 0 : 6;
			for (let i = 0; i < count; i++) {
				const at = a.clone().lerp(b, (i + .5) / count).setY(y0 + STOREY * .52);
				recess(at, along, up, into, .36, .58, .28);
			}
		}
		// Coping cap, so the roofline is a line and not a raw polygon edge.
		const capY = top + levels * height;
		const thickness = a.distanceTo(b);
		const mid = a.clone().lerp(b, .5).setY(capY + .12);
		// The front is already finished by the calibrated facade parapet. A second
	// slab projecting over it can enter a side aperture at the portrait stop.
	if (wall !== 'front') box('slate', mid, new T.Vector3(.5, .24, thickness + .5));
	}
	// Far backdrop: a warehouse block and masts behind the closed end, so the sky above
	// the front building is not empty. Placed beyond the front wall, never in front.
	const frontFar = edges(f, 'front').far[0];
	const backZ = frontFar.z - 2.2;
	const front = f.walls.front.map(p => f.surface('front', p));
	const warehouseHeight = Math.max(...front.map(p => p.y)) - groundY + (f.mode === '9x16' ? .16 : .40);
	const west = Math.min(...front.map(p => p.x)) - 1.8, east = Math.max(...front.map(p => p.x)) + .76;
	const warehouse = box('brick', new T.Vector3((west + east) / 2, groundY + warehouseHeight / 2, backZ),
		new T.Vector3(east - west, warehouseHeight, 3));
	for (const [x, rise, width] of [[-.78, 1.03, .20], [2.0, .60, .13], [3.59, 1.38, .11]]) {
		box('rusted_metal', new T.Vector3(frontFar.x + x, groundY + warehouseHeight + rise / 2, backZ - .7), new T.Vector3(width, rise, width));
	}

	for (const [role, group] of parts) {
		const mesh = new T.Mesh(mergeGeometries(group), material(role, { side: T.DoubleSide }));
		mesh.name = `mass_${role}`;
		objects.push(mesh);
	}
	const triangles = objects.reduce((sum, m) => sum + m.geometry.getAttribute('position').count / 3, 0);
	// The warehouse block stays merged into mass_brick (same draw call, same Base frame);
	// mergeGeometries concatenates the non-indexed pieces in order, so its vertices are one
	// contiguous run. `backdrop.setPush(m)` moves that run m metres further from the camera
	// and `setPush(0)` writes the saved Base floats back, bit for bit. Boss Hunt uses it to
	// clear the column 1 rooms (BOSS_BACKDROP in boss-grade.mjs).
	const brick = objects.find(m => m.name === 'mass_brick');
	const pieces = parts.get('brick');
	const first = pieces.slice(0, pieces.indexOf(warehouse)).reduce((n, g) => n + g.getAttribute('position').count, 0);
	const count = warehouse.getAttribute('position').count;
	const position = brick.geometry.getAttribute('position');
	const rest = position.array.slice(first * 3, (first + count) * 3);
	let pushed = 0;
	const backdrop = {
		mesh: brick, first, count,
		get push() { return pushed; },
		setPush(metres) {
			if (metres === pushed) return;
			pushed = metres;
			for (let i = 0; i < count; i++) position.setZ(first + i, metres ? rest[i * 3 + 2] - metres : rest[i * 3 + 2]);
			position.needsUpdate = true;
		},
	};
	return { objects, triangles, backdrop };
}
