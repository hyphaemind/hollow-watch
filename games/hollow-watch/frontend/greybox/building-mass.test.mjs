import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import * as T from 'three';

import { buildingMass } from './building-mass.mjs';
import { frame, project } from './layout.mjs';

const layout = JSON.parse(readFileSync(new URL('../../layout/hollow-watch-layout.json', import.meta.url), 'utf8'));
const MODES = [['16x9', 1280], ['9x16', 360]];

const material = () => new T.MeshStandardMaterial();
const groundOf = f => f.anchors.filter(a => a.row === 2)
	.reduce((sum, a) => sum + Math.min(...a.corners.map(c => c.y)), 0) / 5;

// Screen-space bounds of a world-space point list.
const screenBox = (camera, points) => {
	const xy = points.map(p => project(camera, p));
	return [Math.min(...xy.map(p => p[0])), Math.min(...xy.map(p => p[1])),
		Math.max(...xy.map(p => p[0])), Math.max(...xy.map(p => p[1]))];
};
const corners = geometry => {
	geometry.computeBoundingBox();
	const { min, max } = geometry.boundingBox;
	return [min.x, max.x].flatMap(x => [min.y, max.y].flatMap(y => [min.z, max.z].map(z => new T.Vector3(x, y, z))));
};

for (const [mode, width] of MODES) {
	const build = () => {
		const f = frame(layout, mode, width);
		return { f, ground: groundOf(f), mass: buildingMass({ T, f, material, groundY: groundOf(f) }) };
	};

	test(`${mode}: the mass is merged into few meshes and stays in budget`, () => {
		const { mass } = build();
		assert.ok(mass.objects.length <= 6, `${mass.objects.length} meshes`);
		assert.ok(mass.triangles < 20000, `${mass.triangles} triangles`);
		console.log(`${mode} mass: ${mass.objects.length} meshes, ${mass.triangles} triangles`);
	});

	test(`${mode}: no mass piece is nearer the camera than the safety standoff`, () => {
		const { f, mass } = build();
		for (const object of mass.objects) {
			const distance = Math.min(...corners(object.geometry).map(p => p.distanceTo(f.camera.position)));
			assert.ok(distance > 1.2, `${object.name} reaches ${distance.toFixed(2)} m from the camera`);
		}
	});

	test(`${mode}: the mass never rises from below the street`, () => {
		const { ground, mass } = build();
		for (const object of mass.objects) {
			object.geometry.computeBoundingBox();
			const floor = object.geometry.boundingBox.min.y;
			assert.ok(floor > ground - 1.5, `${object.name} starts ${floor.toFixed(2)} below ground ${ground.toFixed(2)}`);
		}
	});

	test(`${mode}: the backdrop sits behind the closed end, never in front of it`, () => {
		const { f, mass } = build();
		const frontZ = Math.min(...f.anchors.filter(a => a.wall === 'front').flatMap(a => a.corners.map(c => c.z)));
		const backdrop = mass.objects.find(o => o.name === 'mass_rusted_metal');
		assert.ok(backdrop, 'no masts were built');
		backdrop.geometry.computeBoundingBox();
		assert.ok(backdrop.geometry.boundingBox.max.z < frontZ,
			`masts at ${backdrop.geometry.boundingBox.max.z.toFixed(2)} are in front of ${frontZ.toFixed(2)}`);
	});

	test(`${mode}: the upper storeys clear every opening on screen`, () => {
		const { f, mass } = build();
		const top = Math.max(...f.anchors.flatMap(a => a.corners.map(c => c.y)));
		// Every opening has a 1.5 m room box with a solid back, so anything further
		// away than that cannot show through it however the screen boxes overlap.
		const ROOM_DEPTH = 1.9;
		for (const a of f.anchors) {
			const hole = screenBox(f.camera, a.corners);
			const blocked = Math.min(...a.corners.map(c => c.z)) - ROOM_DEPTH;
			for (const object of mass.objects) {
				// Only the pieces that sit entirely above the playfield are asserted here:
				// the street-level extensions legitimately share screen rows with the
				// openings, they are simply further out toward the frame edge.
				const points = corners(object.geometry);
				if (Math.min(...points.map(p => p.y)) < top) continue;
				if (Math.max(...points.map(p => p.z)) < blocked) continue;
				const piece = screenBox(f.camera, points);
				const clear = piece[2] < hole[0] || piece[0] > hole[2] || piece[3] < hole[1] || piece[1] > hole[3];
				assert.ok(clear, `${object.name} covers ${a.id} in ${mode}`);
			}
		}
	});
}
