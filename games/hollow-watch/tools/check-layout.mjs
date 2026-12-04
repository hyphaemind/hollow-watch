import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { bounds, inside, project, shortSide } from '../frontend/greybox/layout.mjs';
import { buildWorld } from '../frontend/greybox/scene.mjs';

const layout = JSON.parse(readFileSync(new URL('../layout/hollow-watch-layout.json', import.meta.url)));
const overlap = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
const datasets = [['16x9', 1280, 720], ['9x16', 608, 608 * 16 / 9], ['9x16', 360, 640]];
const cameras = new Map();
for (const [mode, width, height] of datasets) {
	const world = buildWorld(layout, mode, width);
	cameras.set(mode, [...world.camera.position.toArray(), world.camera.fov]);
	assert.equal(world.cellMeshes.length, 15);
	const openings = world.cellMeshes.map(({ a, anchor }) => {
		assert.equal(anchor, world.scene.getObjectByName(a.id));
		const hit = project(world.camera, anchor.getWorldPosition(anchor.position.clone()));
		assert(hit[2] > -1 && hit[2] < 1 && inside(hit, a.source, layout.tolerance), `${mode} ${a.id}: anchor outside source`);
		const projected = a.corners.map(p => project(world.camera, p));
		assert(inside(hit, projected), `${mode} ${a.id}: anchor outside opening`);
		assert(projected.every(p => p[2] > -1 && p[2] < 1 && inside(p, a.source, layout.tolerance)), `${mode} ${a.id}: opening outside source tolerance`);
		for (const zone of ['hud', 'feature_bar', 'logo']) assert(!overlap(bounds(projected), world.spec.ui[zone]), `${mode} ${a.id}: ${zone} overlap`);
		return projected;
	});
	for (const target of [undefined, ...world.cellMeshes.keys()]) {
		world.pose({ phase: target == null ? 'idle' : 'aim', target, since: 0, beatMs: 100,
		hits: new Set(), hitTimes: new Map(), scatter: new Set(), landed: [] }, 100, false);
		const silhouette = bounds(world.heroSamples().map(p => project(world.camera, p)));
		assert(openings.every(q => !overlap(bounds(q), silhouette)), `${mode}: hero intersects opening in pose ${target}`);
	}
	const smallest = Math.min(...openings.map(q => shortSide(q, width, height)));
	assert(smallest >= 44, `${mode} ${width}: opening minimum ${smallest.toFixed(2)} CSS px`);
	console.log(`${mode} ${width}×${Math.round(height)} ${world.camera.name}: ${openings.length}/15 anchors, min opening ${smallest.toFixed(2)} CSS px, no hero/HUD overlap at stop or aim`);
	world.dispose();
}
assert.notDeepEqual(cameras.get('16x9'), cameras.get('9x16'), 'Camera framings must be separate');
