import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import * as T from 'three';
import { frame, project } from './layout.mjs';
import { facadeDetail } from './facade-detail.mjs';

const layout = JSON.parse(readFileSync(new URL('../../layout/hollow-watch-layout.json', import.meta.url)));
const ROLES = new Set(['brick', 'plaster', 'clapboard', 'cobblestone', 'slate', 'rusted_metal']);
const MODES = [['16x9', 1280], ['9x16', 360]];

function build(mode, width) {
	const f = frame(layout, mode, width);
	const calls = [];
	const material = (role, options) => {
		calls.push([role, options]);
		return new T.MeshStandardMaterial();
	};
	return { f, calls, ...facadeDetail({ T, f, material }) };
}
const vertex = (mesh, i) => new T.Vector3().fromBufferAttribute(mesh.geometry.attributes.position, i);
const pieces = mesh => mesh.userData.pieces.map(([start, count, kind, wall]) =>
	({ start, count, kind, wall, mesh, points: Array.from({ length: count }, (_, i) => vertex(mesh, start + i)) }));
const onWall = (objects, wall) => objects.flatMap(pieces).filter(p => p.wall === wall);
const box = points => [Math.min(...points.map(p => p[0])), Math.min(...points.map(p => p[1])),
	Math.max(...points.map(p => p[0])), Math.max(...points.map(p => p[1]))];
const overlaps = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
// Separating axis test between two convex polygons in screen space.
const separated = (a, b) => [a, b].some(poly => poly.some((p, i) => {
	const q = poly[(i + 1) % poly.length];
	const [nx, ny] = [q[1] - p[1], p[0] - q[0]];
	if (Math.hypot(nx, ny) < 1e-12) return false;
	const span = list => list.map(([x, y]) => x * nx + y * ny);
	const [s, t] = [span(a), span(b)];
	return Math.min(...s) >= Math.max(...t) || Math.min(...t) >= Math.max(...s);
}));
// Outward unit normal and a point of a wall plane, from the frame's own wall quad.
function plane(f, wall) {
	const [a, b, , d] = f.walls[wall].map(p => f.surface(wall, p));
	const n = new T.Vector3().crossVectors(b.clone().sub(a), d.clone().sub(a)).normalize();
	if (n.dot(f.camera.position.clone().sub(a)) < 0) n.negate();
	return v => v.clone().sub(a).dot(n);
}

for (const [mode, width] of MODES) {
	test(`${mode}: no facade detail triangle covers any of the 15 openings on screen`, () => {
		const { f, objects } = build(mode, width);
		const openings = f.anchors.map(a => ({ id: a.id, quad: a.corners.map(c => project(f.camera, c)) }));
		for (const o of openings) o.box = box(o.quad);
		const hits = [];
		for (const mesh of objects) {
			const index = mesh.geometry.index.array;
			for (let i = 0; i < index.length; i += 3) {
				const tri = [0, 1, 2].map(k => project(f.camera, vertex(mesh, index[i + k])));
				assert(tri.every(p => p[2] < 1), `${mesh.name} has a vertex behind the camera`);
				const tbox = box(tri);
				for (const o of openings) {
					if (overlaps(tbox, o.box) && !separated(tri, o.quad)) hits.push(`${mesh.name} tri ${i / 3} over ${o.id}`);
				}
			}
		}
		assert.deepEqual(hits.slice(0, 10), [], `${hits.length} overlapping triangles`);
	});

	test(`${mode}: every detail piece's projected bounding box clears the hero and the HUD`, () => {
		const { f, objects } = build(mode, width);
		const keep = { hero: f.spec.hero.bbox, hud: f.spec.ui.hud };
		// On the front wall the openings are screen-aligned rectangles, so the box test
		// is exact there and is applied as well. On the oblique side walls each opening's
		// box swallows the strip of wall above the opening below it, so those are held
		// to the exact triangle test above instead.
		const front = f.anchors.filter(a => a.wall === 'front').map(a => ({ id: a.id, box: box(a.corners.map(c => project(f.camera, c))) }));
		const hits = [];
		for (const mesh of objects) {
			for (const [n, { kind, wall, points }] of pieces(mesh).entries()) {
				const b = box(points.map(p => project(f.camera, p)));
				for (const [name, k] of Object.entries(keep)) if (overlaps(b, k)) hits.push(`${mesh.name} piece ${n} (${wall} ${kind}) in ${name}`);
				if (wall === 'front') for (const o of front) if (overlaps(b, o.box)) hits.push(`${mesh.name} piece ${n} (${kind}) over ${o.id}`);
			}
		}
		assert.deepEqual(hits, []);
	});

	test(`${mode}: the triangle and draw-call budget holds`, () => {
		const { objects, triangles, calls } = build(mode, width);
		assert(objects.length > 0 && objects.length < 40, `${objects.length} meshes`);
		// The scene sits at 135 of 150 draw calls; a shadow caster costs a second call.
		const draws = objects.reduce((n, m) => n + 1 + (m.castShadow ? 1 : 0), 0);
		assert(draws <= 15, `${draws} added draw calls`);
		assert(triangles > 0 && triangles < 40000, `${triangles} triangles`);
		assert.equal(triangles, objects.reduce((n, m) => n + m.geometry.index.count / 3, 0));
		for (const mesh of objects) {
			assert(mesh.isMesh && mesh.position.lengthSq() === 0 && mesh.quaternion.w === 1, `${mesh.name} must be in world space`);
			assert(['position', 'normal', 'uv', 'color'].every(a => mesh.geometry.getAttribute(a)), `${mesh.name} attributes`);
			assert(!mesh.geometry.attributes.normal.array.some(Number.isNaN), `${mesh.name} normals`);
		}
		assert(calls.every(([role]) => ROLES.has(role)), 'only host roles are requested');
		assert.equal(new Set(calls.map(([role]) => role)).size, calls.length, 'each role is requested once');
	});

	test(`${mode}: every element is built on every wall`, () => {
		const { f, objects } = build(mode, width);
		const count = (wall, kind) => objects.reduce((n, m) => n + (m.userData.parts[wall]?.[kind] ?? 0), 0);
		for (const wall of ['left', 'front', 'right']) {
			const openings = f.anchors.filter(a => a.wall === wall);
			assert.equal(count(wall, 'hood'), openings.length, `${wall} hoods`);
			assert.equal(count(wall, 'awning'), openings.filter(a => a.row === 2).length, `${wall} awnings, doors only`);
			assert.equal(count(wall, 'cornice'), 1, `${wall} cornice`);
			assert.equal(count(wall, 'parapet'), 1, `${wall} parapet`);
			const pipes = count(wall, 'downpipe');
			assert(pipes >= 2 && pipes <= 4, `${wall} has ${pipes} downpipes`);
			assert.equal(count(wall, 'sign'), wall === 'front' ? 2 : 1, `${wall} signs`);
			const columns = new Set(openings.map(a => a.column)).size;
			assert(count(wall, 'pier') >= Math.max(1, columns - 1), `${wall} piers`);
		}
	});

	test(`${mode}: cornice, piers and signs project by the authored depths`, () => {
		const { f, objects } = build(mode, width);
		const ranges = { cornice: [.10, .18], pier: [.06, .12], sign: [.25, .5] };
		for (const wall of ['left', 'front', 'right']) {
			const out = plane(f, wall);
			const list = onWall(objects, wall);
			for (const [kind, [lo, hi]] of Object.entries(ranges)) {
				const reach = Math.max(...list.filter(p => p.kind === kind).flatMap(p => p.points.map(out)));
				assert(reach >= lo - 1e-6 && reach <= hi + 1e-6, `${wall} ${kind} projects ${reach.toFixed(3)} m`);
			}
			// The cornice must show its underside to the street: a face that looks down. The
			// side-wall heads are authored with a rise toward the far end, so not straight down.
			const down = list.filter(p => p.kind === 'cornice').some(({ mesh, start, count }) =>
				Array.from({ length: count }, (_, i) => mesh.geometry.attributes.normal.getY(start + i)).some(y => y < -.9));
			assert(down, `${wall} cornice underside`);
		}
	});

	test(`${mode}: each opening has a hood fully above it`, () => {
		const { f, objects } = build(mode, width);
		for (const a of f.anchors) {
			const out = plane(f, a.wall);
			const [tl, tr] = a.corners.map(c => project(f.camera, c));
			const topAt = x => tl[1] + (x - tl[0]) * (tr[1] - tl[1]) / (tr[0] - tl[0]);
			const hoods = onWall(objects, a.wall).filter(p => p.kind === 'hood').filter(p => {
				const screen = p.points.map(v => project(f.camera, v));
				const [x0, , x1] = box(screen);
				// Spans the opening, but is not a wall-long band such as the cornice.
				if (x0 > tl[0] || x1 < tr[0] || x1 - x0 > 1.8 * (tr[0] - tl[0])) return false;
				return screen.every(([x, y]) => x < tl[0] || x > tr[0] || y < topAt(x));
			});
			assert(hoods.length > 0, `${a.id} has no hood above it`);
			assert(Math.max(...hoods.flatMap(p => p.points.map(out))) >= .07, `${a.id} hood has no depth`);
		}
	});

	test(`${mode}: the parapet breaks the sky line above every wall`, () => {
		const { f, objects } = build(mode, width);
		for (const wall of ['left', 'front', 'right']) {
			const head = Math.min(...f.walls[wall].slice(0, 2).map(p => p[1]));
			const roof = onWall(objects, wall).filter(p => p.kind === 'parapet');
			const top = Math.min(...roof.flatMap(p => p.points.map(v => project(f.camera, v)[1])));
			assert(top < head, `${wall} parapet top ${top.toFixed(3)} is not above the wall head ${head.toFixed(3)}`);
		}
	});
}
