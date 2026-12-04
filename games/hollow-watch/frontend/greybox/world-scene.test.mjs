import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { inside, project } from './layout.mjs';
import { buildWorld } from './scene.mjs';
import { investigatorLight } from './world-investigator.mjs';

const layout = JSON.parse(readFileSync(new URL('../../layout/hollow-watch-layout.json', import.meta.url)));
const state = () => ({ phase: 'idle', since: 0, landed: [], hits: new Set(), hitTimes: new Map(), scatter: new Set() });

test('the investigator keeps soft front fill and takes a rim only on the firing side', () => {
	const facingRooms = investigatorLight(1, 0, 0);
	const away = investigatorLight(-1, 0, 0);
	const backOfCoat = investigatorLight(0, 0, 1);
	assert.ok(backOfCoat.fill > away.fill && away.fill > 0);
	assert.ok(facingRooms.key > .5 && facingRooms.rim > .8);
	assert.equal(away.key + away.rim, 0);
	assert.equal(backOfCoat.rim, 0);
	assert.ok(investigatorLight(.8, 0, .6).rim < .1 * facingRooms.rim);
});

for (const [mode, width, height] of [['16x9', 1280, 720], ['9x16', 360, 640]]) {
	test(`${mode}: the two-mesh Investigator never enters an opening during the round`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			let meshes = 0;
			world.hero.traverse(node => { if (node.isMesh) meshes++; });
			assert.equal(meshes, 2);
			const poses = [{ phase: 'idle' }, { phase: 'advance' }, { phase: 'anticipate' },
				...world.cellMeshes.map((_, target) => ({ phase: 'aim', target, beatMs: 100 }))];
			for (const pose of poses) for (const at of [0, 100, 525]) {
				world.pose({ ...state(), ...pose }, at, false);
				const openings = world.anchors.map(a => a.corners.map(point => project(world.camera, point).slice(0, 2)));
				const samples = world.heroSamples().map(point => project(world.camera, point).slice(0, 2));
				for (const [i, quad] of openings.entries()) assert.ok(samples.every(p => !inside(p, quad)), `${pose.phase}, ${at} ms, aperture ${i}`);
				const muzzle = world.scene.getObjectByName('recorded_muzzle_cue');
				assert.equal(muzzle.visible, false);
				if (pose.phase === 'idle') {
					const xs = samples.map(p => p[0]), ys = samples.map(p => p[1]);
					assert.ok((Math.max(...xs) - Math.min(...xs)) * width > 65);
					assert.ok((Math.max(...ys) - Math.min(...ys)) * height > 100);
				}
			}
		} finally { world.dispose(); }
	});
}

test('world lamps and fog banks move in base play, but are pinned under reduced motion', () => {
	const world = buildWorld(layout, '9x16', 360);
	try {
		const snapshot = () => [world.bossRig.streetLamps[0].intensity, world.scene.getObjectByName('harbor_mist').position.toArray()];
		world.pose(state(), 0, false);
		const normal = snapshot();
		world.pose(state(), 1200, false);
		assert.notDeepEqual(snapshot(), normal);
		world.pose(state(), 0, true);
		const reduced = snapshot();
		world.pose(state(), 1200, true);
		assert.deepEqual(snapshot(), reduced);
		const fog = world.scene.fog.color.getHex();
		world.pose({ ...state(), feature: { kind: 'nightWatch' } }, 1200, true);
		assert.notEqual(world.scene.fog.color.getHex(), fog);
		world.pose({ ...state(), phase: 'settled', winners: new Set(), closeAt: 0, feature: { kind: 'nightWatch' } }, 1200, true);
		assert.equal(world.scene.fog.color.getHex(), fog);
	} finally { world.dispose(); }
});

test('the rendered muzzle cue and recoilless reduced-motion pose agree with the recorded hit', () => {
	const world = buildWorld(layout, '16x9', 1280);
	try {
		const s = { ...state(), phase: 'hit', target: 0, since: 100, hits: new Set([0]), hitTimes: new Map([[0, 100]]) };
		const glow = world.scene.getObjectByName('recorded_muzzle_cue');
		world.pose(s, 108, false);
		assert.equal(glow.visible, true);
		assert.ok(glow.material.opacity > 0);
		world.pose(s, 108, true);
		assert.equal(glow.visible, false);
		world.pose({ ...s, hitTimes: new Map() }, 108, false);
		assert.equal(glow.visible, false);
	} finally { world.dispose(); }
});
