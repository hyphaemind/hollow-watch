import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import * as T from 'three';
import { bounds, frame, project } from './layout.mjs';
import { streetDressing } from './street-dressing.mjs';

const layout = JSON.parse(readFileSync(new URL('../../layout/hollow-watch-layout.json', import.meta.url)));
const roles = ['brick', 'plaster', 'clapboard', 'cobblestone', 'slate', 'rusted_metal'];
const material = (role, { side, tint }) => {
	assert(roles.includes(role), `unexpected material role: ${role}`);
	return new T.MeshStandardMaterial({ side, color: tint });
};
const intersects = ([l, t, r, b], [x, y, u, v]) => l <= u && r >= x && t <= v && b >= y;
const corners = ({ min, max }) => [min.x, max.x].flatMap(x =>
	[min.y, max.y].flatMap(y => [min.z, max.z].map(z => new T.Vector3(x, y, z))));

function streetSurface(f) {
	const points = [];
	const cast = (k, sign) => f.cast([.5 + sign * (.1 + k * .65), f.spec.horizon_y + k * .52], 16 - k * 12);
	for (let i = 0; i < 10; i++) {
		const a = cast(i / 10, -1), b = cast(i / 10, 1);
		const c = cast((i + 1) / 10, 1), d = cast((i + 1) / 10, -1);
		points.push(a, b, c, a, c, d);
	}
	const geometry = new T.BufferGeometry().setFromPoints(points);
	const street = new T.Mesh(geometry, new T.MeshBasicMaterial({ side: T.DoubleSide }));
	const ray = new T.Raycaster(new T.Vector3(), new T.Vector3(0, -1, 0));
	return p => {
		ray.ray.origin.set(p.x, f.camera.position.y + 10, p.z);
		return ray.intersectObject(street)[0]?.point.y;
	};
}

for (const [mode, width] of [['16x9', 1280], ['9x16', 360]]) {
	test(`${mode}: street dressing stays clear of openings, hero and HUD through camera drift`, () => {
		const f = frame(layout, mode, width);
		const { objects, lamps } = streetDressing({ T, f, material });
		const screen = points => bounds(points.map(p => project(f.camera, p)));
		assert.equal(f.anchors.length, 15);
		assert(objects.length > 0);
		const props = objects.map(ob => {
			assert(ob.isMesh && ob.parent === null && ob.children.length === 0);
			ob.updateMatrixWorld(true);
			ob.geometry.computeBoundingBox();
			return [ob.name, corners(ob.geometry.boundingBox).map(p => ob.localToWorld(p))];
		});
		const stop = f.camera.position.clone(), forward = f.camera.getWorldDirection(new T.Vector3());
		// scene.mjs moves from -1.02 to +1.9 m with up to 0.023 m of vertical bob.
		for (const drift of [0, ...Array.from({ length: 74 }, (_, i) => T.MathUtils.lerp(-1.02, 1.9, i / 73))]) {
			for (const bob of [-.023, 0, .023]) {
				f.camera.position.copy(stop).addScaledVector(forward, drift);
				f.camera.position.y += bob;
				f.camera.updateMatrixWorld(true);
				const protectedAreas = [['hero', f.spec.hero.bbox], ['HUD', f.spec.ui.hud],
					...f.anchors.map(a => [a.id, screen(a.corners)])];
				for (const [prop, points] of props) {
					const projected = screen(points);
					assert(projected[0] >= 0 && projected[1] >= 0 && projected[2] <= 1 && projected[3] <= 1,
						`${prop} is clipped at ${drift} m drift: ${projected}`);
					for (const [name, box] of protectedAreas) assert(!intersects(projected, box),
						`${prop} overlaps ${name} at ${drift} m drift: ${projected} vs ${box}`);
				}
			}
		}
		f.camera.position.copy(stop);
		f.camera.updateMatrixWorld(true);
		assert.equal(lamps.length, 2);
		for (const [i, lamp] of lamps.entries()) {
			const [x] = project(f.camera, lamp.position);
			assert(i === 0 ? x < f.spec.vanishing_point[0] : x > f.spec.vanishing_point[0]);
			assert(lamp.position.isVector3 && /^#[\da-f]{6}$/i.test(lamp.color));
			assert(Number.isFinite(lamp.intensity) && lamp.intensity > 0);
			assert(Number.isFinite(lamp.distance) && lamp.distance > 0);
		}
	});

	test(`${mode}: street dressing is grounded and stays within the geometry budgets`, () => {
		const f = frame(layout, mode, width);
		const { objects, triangles } = streetDressing({ T, f, material });
		const ground = streetSurface(f);
		const p = new T.Vector3(), lowest = new T.Vector3();
		let actualTriangles = 0, draws = 0;
		for (const ob of objects) {
			ob.updateMatrixWorld(true);
			const { geometry } = ob;
			const positions = geometry.getAttribute('position');
			actualTriangles += (geometry.index?.count ?? positions.count) / 3;
			draws += Array.isArray(ob.material) ? geometry.groups.length : 1;
			lowest.y = Infinity;
			let contact = Infinity;
			for (let i = 0; i < positions.count; i++) {
				ob.localToWorld(p.fromBufferAttribute(positions, i));
				const surface = ground(p);
				assert(Number.isFinite(surface), `${ob.name} extends beyond the cobbles`);
				assert(p.y >= surface - 1e-5, `${ob.name} sinks ${surface - p.y} m below the cobbles`);
				contact = Math.min(contact, p.y - surface);
				if (p.y < lowest.y) lowest.copy(p);
			}
			assert(Math.abs(lowest.y - ground(lowest)) <= .02, `${ob.name} bounding-box minimum misses the cobbles`);
			assert(contact <= .02, `${ob.name} floats above the cobbles`);
		}
		assert(objects.length > 0 && objects.length < 25);
		assert(draws <= 15, `${draws} draw calls exceed the remaining street budget`);
		assert.equal(triangles, actualTriangles);
		assert(triangles > 0 && triangles < 30000);
	});
}
