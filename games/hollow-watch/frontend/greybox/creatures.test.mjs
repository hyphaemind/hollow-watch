import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { creature, KINDS } from './creatures.mjs';

const iron = new T.MeshStandardMaterial();
const build = kind => creature({ T, kind, material: () => iron });

function silhouette(object, size) {
	// Use one floor and one scale for the whole cast so differences in stature survive projection.
	const cells = new Uint8Array(size * size);
	const points = Array.from({ length: 3 }, () => new T.Vector3());
	const edge = (a, b, x, y) => (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x);
	object.updateMatrixWorld(true);
	object.traverse(mesh => {
		if (!mesh.isMesh) return;
		const { index, attributes: { position } } = mesh.geometry;
		for (let i = 0; i < (index?.count ?? position.count); i += 3) {
			for (let j = 0; j < 3; j++) {
				points[j].fromBufferAttribute(position, index ? index.getX(i + j) : i + j).applyMatrix4(mesh.matrixWorld);
			}
			const [a, b, c] = points;
			const area = edge(a, b, c.x, c.y);
			if (Math.abs(area) < 1e-12) continue;
			const left = Math.max(0, Math.floor((Math.min(a.x, b.x, c.x) + .5) * size));
			const right = Math.min(size - 1, Math.floor((Math.max(a.x, b.x, c.x) + .5) * size));
			const floor = Math.max(0, Math.floor(Math.min(a.y, b.y, c.y) * size));
			const top = Math.min(size - 1, Math.floor(Math.max(a.y, b.y, c.y) * size));
			const sign = Math.sign(area);
			for (let row = floor; row <= top; row++) {
				for (let col = left; col <= right; col++) {
					const x = (col + .5) / size - .5, y = (row + .5) / size;
					if (sign * edge(a, b, x, y) >= 0 && sign * edge(b, c, x, y) >= 0 && sign * edge(c, a, x, y) >= 0) cells[row * size + col] = 1;
				}
			}
		}
	});
	return cells;
}

test('each symbol has geometry within the triangle budget', t => {
	assert.deepEqual(KINDS, ['M1', 'M2', 'M3', 'L1', 'L2', 'L3', 'L4', 'W']);
	const counts = [];
	for (const kind of KINDS) {
		const { object, triangles } = build(kind);
		assert(object.isGroup, kind);
		let actual = 0;
		object.traverse(({ geometry }) => {
			if (geometry) actual += (geometry.index?.count ?? geometry.attributes.position.count) / 3;
		});
		assert.equal(triangles, actual, kind);
		assert(actual > 0 && actual < 900, `${kind}: ${actual} triangles`);
		counts.push(`${kind} ${actual}`);
	}
	t.diagnostic(`Triangles: ${counts.join(', ')}`);
});

test('the cast is centred on the floor inside the metre box', () => {
	const heights = KINDS.map(kind => {
		const { object, pose } = build(kind);
		const box = new T.Box3().setFromObject(object, true);
		const size = box.getSize(new T.Vector3());
		const center = box.getCenter(new T.Vector3());
		assert(Math.abs(center.x) <= .001 && Math.abs(center.z) <= .001, `${kind}: not centred`);
		const padded = new T.Box3().setFromObject(object).getSize(new T.Vector3());
		assert(Math.max(...padded.toArray()) <= 1, `${kind}: rest box ${padded.toArray()}`);
		for (const t of [0, 500, 950, 1350, 2000, 3100, 4000]) {
			pose(t);
			box.setFromObject(object, true);
			const extent = box.getSize(new T.Vector3());
			assert(Math.abs(box.min.y) <= .001, `${kind} at ${t}: floor at ${box.min.y}`);
			assert(Math.max(...extent.toArray()) <= 1, `${kind} at ${t}: ${extent.toArray()}`);
		}
		return size.y;
	});
	assert(Math.max(...heights.slice(0, 3)) < Math.min(...heights.slice(3, 7)));
	assert(Math.max(...heights.slice(3, 7)) < heights.at(-1));
});

test('every pair differs in at least 12% of front silhouette cells', t => {
	for (const size of [24, 45]) {
		const masks = KINDS.map(kind => silhouette(build(kind).object, size));
		let closest = { changed: Infinity };
		for (let i = 0; i < masks.length; i++) {
			for (let j = i + 1; j < masks.length; j++) {
				const changed = masks[i].reduce((sum, cell, k) => sum + (cell !== masks[j][k]), 0);
				if (changed < closest.changed) closest = { changed, pair: `${KINDS[i]}/${KINDS[j]}` };
			}
		}
		const percent = (100 * closest.changed / (size * size)).toFixed(2);
		const report = `${size} x ${size}: minimum ${percent}% (${closest.changed}/${size * size}, ${closest.pair})`;
		t.diagnostic(report);
		assert(closest.changed >= .12 * size * size, report);
	}
});

test('idle transforms depend only on time, not prior calls or instance', () => {
	for (const kind of KINDS) {
		const matrices = ({ object, pose }, time) => {
			pose(time);
			object.updateMatrixWorld(true);
			const values = [];
			object.traverse(node => values.push(node.matrixWorld.toArray()));
			return values;
		};
		const instance = build(kind);
		const at1000 = matrices(instance, 1000);
		assert.deepEqual(matrices(instance, 1000), at1000, kind);
		assert.notDeepEqual(matrices(instance, 2000), at1000, kind);
		assert.deepEqual(matrices(instance, 1000), at1000, kind);
		assert.deepEqual(matrices(build(kind), 1000), at1000, kind);
	}
});
