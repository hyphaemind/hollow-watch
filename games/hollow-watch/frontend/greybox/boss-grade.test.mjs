import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import * as T from 'three';
import { buildWorld } from './scene.mjs';
import { buildTimeline } from './timeline.mjs';
import { BOSS_BACKDROP, BOSS_GLOW, BOSS_GRADE, BOSS_KEEP, BOSS_KEY, FIRING_LAMP, liveLights } from './boss-grade.mjs';

const json = path => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const layout = json('../../layout/hollow-watch-layout.json');
const { cases } = json('../../mock/outcomes.json');
const HUNTS = ['boss_tier_1', 'boss_tier_2', 'boss_tier_3', 'boss_failed'];
const aspects = [['16x9', 1280], ['9x16', 360]];

// The state main.mjs holds on a snapped step: state.boss comes from the timeline beat.
const snapped = (book, step) => ({
	phase: step.phase, since: 0, hits: new Set(), hitTimes: new Map(), scatter: new Set(), winners: new Set(),
	boss: step.boss ?? undefined, base: book[1]?.type !== 'bossStart',
	grid: step.boss?.firingGrid ?? book[0].grid,
	landed: step.phase === 'boss-breach' ? [] : step.boss ? [0, 70] : [0, 0, 0, 0, 0],
});
// Everything the grade touches, so a Base frame can be compared before and after a Hunt.
const snapshot = world => ({
	background: world.scene.background.getHex(),
	fog: [world.scene.fog.color.getHex(), world.scene.fog.density],
	lights: world.scene.children.filter(o => o.isLight).map(l => [l.type, l.visible, l.intensity, l.distance ?? null,
		l.position.toArray(), l.color.getHex()]),
	poolColors: world.bossRig.lampPool.map(light => light.color.getHex()),
	breach: world.breach.group.visible,
});
const lamps = world => liveLights(world.scene).filter(l => l.isPointLight || l.isSpotLight);

for (const [mode, width] of aspects) {
	test(`${mode}: every recorded Boss Hunt beat is graded and stays inside the B3.4 light ceiling`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			for (const key of HUNTS) {
				const book = cases[key].events;
				for (const step of buildTimeline(book).filter(s => s.boss && s.phase)) {
					for (const reduced of [true, false]) {
						world.pose(snapped(book, step), 10000, reduced);
						assert.equal(world.grade.active, true, `${key} ${step.phase}`);
						assert.ok(lamps(world).length <= 6, `${key} ${step.phase}: ${lamps(world).length} lamps`);
						assert.ok(liveLights(world.scene).length <= 6, `${key} ${step.phase}: ${liveLights(world.scene).length} lights`);
						assert.ok(world.bossRig.streetLamps.every(l => !l.visible), 'street lamps blow out');
						assert.equal(world.scene.fog.density, BOSS_GRADE.density);
					}
				}
			}
		} finally { world.dispose(); }
	});

	test(`${mode}: the result beats and every Base case leave the grade off`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			for (const key of [...HUNTS, 'no_win', 'small_win', 'big_win', 'two_scatter_tease', 'disconnect_mid_round']) {
				const book = cases[key].events;
				for (const step of buildTimeline(book).filter(s => s.phase && !s.boss)) {
					world.pose(snapped(book, step), 10000, true);
					assert.equal(world.grade.active, false, `${key} ${step.phase}`);
					assert.equal(world.bossRig.key.visible || world.bossRig.rim.visible, false);
				}
			}
		} finally { world.dispose(); }
	});

	test(`${mode}: Base after a Boss Hunt is exactly Base before it`, () => {
		const fresh = buildWorld(layout, mode, width);
		const hunted = buildWorld(layout, mode, width);
		try {
			const base = cases.big_win.events;
			const aim = snapped(base, buildTimeline(base).find(s => s.phase === 'aim'));
			const hunt = cases.boss_tier_1.events;
			fresh.pose(aim, 10000, true);
			hunted.pose(snapped(hunt, buildTimeline(hunt).find(s => s.phase === 'boss-grid')), 10000, true);
			assert.notDeepEqual(snapshot(hunted), snapshot(fresh));
			hunted.pose(aim, 10000, true);
			assert.deepEqual(snapshot(hunted), snapshot(fresh));
		} finally { fresh.dispose(); hunted.dispose(); }
	});

	test(`${mode}: bossGrade false leaves Boss Hunt as it was for the harbor review page`, () => {
		const world = buildWorld(layout, mode, width, null, { bossGrade: false });
		try {
			const book = cases.boss_tier_1.events;
			world.pose(snapped(book, buildTimeline(book).find(s => s.phase === 'boss-grid')), 10000, true);
			assert.equal(world.grade.active, false);
			assert.equal(world.scene.getObjectByName('boss_key'), undefined);
			assert.equal(world.scene.getObjectByName('boss_rim'), undefined);
			assert.equal(world.scene.getObjectByName('boss_glow'), undefined);
			assert.equal(world.scene.background.getHexString(), '2b1a24');
			assert.deepEqual([world.scene.fog.color.getHexString(), world.scene.fog.density], ['16222e', .055]);
			assert.ok(world.bossRig.streetLamps.every(l => l.visible));
		} finally { world.dispose(); }
	});

	test(`${mode}: breach key, kill state and firing lamps follow the validated values`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			const book = cases.boss_tier_1.events;
			const steps = buildTimeline(book);
			const { key, rim, moon, fill, lampPool, firing } = world.bossRig;
			const breach = steps.find(s => s.phase === 'boss-breach');
			// The key ramps with the 550 ms breach push and is full when motion is reduced.
			world.pose({ ...snapped(book, breach), since: 0 }, 0, false);
			assert.equal(key.visible, false);
			world.pose({ ...snapped(book, breach), since: 0 }, BOSS_KEY.ramp, false);
			assert.equal(key.intensity, BOSS_KEY.intensity);
			assert.equal(key.distance, BOSS_KEY.range[mode]);
			assert.ok(BOSS_KEY.range['9x16'] < BOSS_KEY.range['16x9'] && BOSS_KEY.range['16x9'] < 1.5);
			assert.ok(rim.visible && rim.intensity > 0);
			const grid = steps.find(s => s.phase === 'boss-grid');
			world.pose(snapped(book, grid), 10000, true);
			assert.equal(world.scene.fog.color.getHexString(), BOSS_GRADE.fog.slice(1));
			const base = buildWorld(layout, mode, width);
			assert.ok(Math.abs(moon.intensity - base.bossRig.moon.intensity * BOSS_KEEP) < 1e-12);
			assert.ok(Math.abs(fill.intensity - base.bossRig.fill.intensity * BOSS_KEEP) < 1e-12);
			base.dispose();
			for (const c of [0, 1]) {
				const light = lampPool[c];
				assert.ok(light.visible && light.distance === FIRING_LAMP.range && light.intensity === FIRING_LAMP.intensity);
				assert.equal(light.color.getHexString(), mode === '9x16' ? FIRING_LAMP.portraitColor.slice(1) : 'ff9d5c');
				assert.ok(light.position.equals(firing[c].at));
				assert.ok(firing[c].depth > 0, `column ${c} has a surface behind its middle opening`);
			}
			const killed = steps.find(s => s.phase === 'boss-clear');
			world.pose(snapped(book, killed), 10000, true);
			assert.equal(killed.boss.hp, 0);
			assert.ok(Math.abs(key.intensity - BOSS_KEY.intensity * BOSS_KEY.kill) < 1e-12);
		} finally { world.dispose(); }
	});

	test(`${mode}: the shot hits a fixed framed print; only recorded damage brightens its ink`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			const book = cases.boss_tier_1.events;
			const steps = buildTimeline(book);
			const grid = steps.find(s => s.phase === 'boss-grid');
			const impacts = buildTimeline(cases.boss_failed.events).filter(s => s.phase === 'boss-impact');
			const hit = impacts.find(s => s.boss.damage), miss = impacts.find(s => !s.boss.damage);
			const { core } = world.breach, { glow } = world.bossRig;
			const mount = world.cellMeshes.find(c => c.a.column === 2 && c.a.row === 1);
			world.pose(snapped(book, grid), 1000, true);
			const panel = world.breach.group.getObjectByName('boss_portrait_wall');
			assert.equal(panel.material, world.walls.front.material, 'matching masonry behind print');
			assert.ok(core.position.distanceTo(mount.a.point) < .08);
			assert.equal(core.geometry.type, 'PlaneGeometry');
			const { width: w, height: h } = core.geometry.parameters;
			assert.ok(w >= .6 && w <= .9 && h >= .9 && h <= 1.3);
			assert.deepEqual(glow.scale.toArray(), [BOSS_GLOW.width, BOSS_GLOW.height, 1]);
			assert.ok(glow.scale.x < w && glow.scale.y < h && glow.scale.y > glow.scale.x);
			const idle = core.material.emissiveIntensity, centre = core.position.clone();
			world.pose(snapped(cases.boss_failed.events, hit), 20, false);
			assert.ok(core.material.emissiveIntensity > idle);
			world.pose(snapped(cases.boss_failed.events, miss), 20, false);
			assert.equal(core.material.emissiveIntensity, idle);
			world.pose(snapped(book, steps.find(s => s.phase === 'boss-clear')), 1000, false);
			assert.ok(core.position.equals(centre) && core.scale.equals(new T.Vector3(1, 1, 1)));
		} finally { world.dispose(); }
	});

	// Reel 2 occlusion: the first static surface behind each column 1 opening, from the stop camera.
	const behind = (world, column, row) => {
		const moving = new Set(world.cellMeshes.flatMap(c => [c.actor, c.root, c.lamp, c.rim]));
		const { a } = world.cellMeshes.find(m => m.a.column === column && m.a.row === row);
		const eye = world.camera.position;
		const facade = a.point.distanceTo(eye);
		world.scene.updateMatrixWorld(true);
		const ray = new T.Raycaster(eye.clone(), a.point.clone().sub(eye).normalize());
		const hit = ray.intersectObjects(world.street.children.filter(o => !moving.has(o)), true).find(h => h.distance > facade + .05);
		assert.ok(hit, `c${column}_r${row} has a static surface behind it`);
		const material = Array.isArray(hit.object.material) ? hit.object.material[hit.face.materialIndex] : hit.object.material;
		return { name: hit.object.name || null, depth: hit.distance - facade, material };
	};
	const positions = world => Array.from(world.backdrop.mesh.geometry.getAttribute('position').array);

	test(`${mode}: recessed firing-room surfaces gain warm bounce only with their own live bank`, () => {
		const world = buildWorld(layout, mode, width);
		const review = buildWorld(layout, mode, width, null, { bossGrade: false });
		try {
			const hunt = cases.boss_tier_1.events;
			const steps = buildTimeline(hunt);
			const grid = snapped(hunt, steps.find(s => s.phase === 'boss-grid'));
			const read = (w, c) => [0, 1, 2].map(r => {
				const { depth, material } = behind(w, c, r);
				assert.ok(depth > .3, `c${c}_r${r} is behind the reveal`);
				return material.emissive?.clone().multiplyScalar(material.emissiveIntensity).toArray() ?? [0, 0, 0];
			});
			const dark = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
			const warm = ([r, g, b]) => r > g && g > b && b > r * .5;
			world.pose(grid, 0, false);
			assert.deepEqual(read(world, 0), dark);
			assert.deepEqual(read(world, 1), dark);
			world.pose(grid, 180, false);
			const ramp = read(world, 0);
			assert.ok(ramp.every(warm), 'all three first-bank room backs gain a warm-neutral bounce');
			assert.deepEqual(read(world, 1), dark, 'bank 2 has not lit');
			world.pose(grid, 300, false);
			assert.ok(read(world, 0).every((rgb, r) => warm(rgb) && rgb[0] > ramp[r][0]), 'bounce follows the bank ramp');
			assert.ok(read(world, 1).every(warm), 'all three second-bank room backs gain bounce');
			assert.deepEqual(read(world, 3), dark, 'nonfiring rooms do not gain bounce');
			world.pose(snapped(hunt, steps.find(s => s.phase === 'boss-breach')), 10000, true);
			assert.deepEqual(read(world, 0), dark, 'clearing the firing grid clears the bounce');
			assert.deepEqual(read(world, 1), dark);
			review.pose(grid, 10000, true);
			assert.deepEqual(read(review, 0), dark, 'review opt-out stays dark');
			const base = cases.big_win.events;
			world.pose(snapped(base, buildTimeline(base).find(s => s.phase === 'aim')), 10000, true);
			assert.deepEqual(read(world, 0), dark, 'Base does not inherit bounce');
		} finally { world.dispose(); review.dispose(); }
	});

	test(`${mode}: in Boss Hunt the column 1 rooms are not filled by the warehouse backdrop`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			const base = cases.big_win.events;
			const hunt = cases.boss_tier_1.events;
			const aim = snapped(base, buildTimeline(base).find(s => s.phase === 'aim'));
			// Negative control: in Base the backdrop still stands inside the column 1 rooms.
			world.pose(aim, 10000, true);
			for (const row of [0, 1, 2]) assert.equal(behind(world, 1, row).name, 'mass_brick', `Base c1_r${row}`);
			world.pose(snapped(hunt, buildTimeline(hunt).find(s => s.phase === 'boss-grid')), 10000, true);
			assert.equal(world.backdrop.push, BOSS_BACKDROP.push);
			for (const row of [0, 1, 2]) {
				const hit = behind(world, 1, row);
				assert.notEqual(hit.name, 'mass_brick', `Boss c1_r${row}`);
				assert.ok(hit.depth > 1.5, `Boss c1_r${row} first surface ${hit.depth.toFixed(2)} m behind the opening`);
			}
			assert.notEqual(world.grade.firing[1].hit, 'mass_brick');
			assert.ok(world.bossRig.firing[1].depth > 1.5, 'column 1 lamp hangs in its room');
		} finally { world.dispose(); }
	});

	test(`${mode}: the backdrop returns to its exact Base vertices after Boss Hunt, and never moves without the grade`, () => {
		const fresh = buildWorld(layout, mode, width);
		const hunted = buildWorld(layout, mode, width);
		const review = buildWorld(layout, mode, width, null, { bossGrade: false });
		try {
			const rest = positions(fresh);
			const base = cases.big_win.events;
			const aim = snapped(base, buildTimeline(base).find(s => s.phase === 'aim'));
			const hunt = cases.boss_tier_1.events;
			for (const step of buildTimeline(hunt).filter(s => s.phase)) {
				hunted.pose(snapped(hunt, step), 10000, true);
				review.pose(snapped(hunt, step), 10000, true);
				assert.equal(hunted.backdrop.push, step.boss ? BOSS_BACKDROP.push : 0, step.phase);
				assert.equal(review.backdrop.push, 0, `review ${step.phase}`);
				if (step.boss) assert.notDeepEqual(positions(hunted), rest);
			}
			hunted.pose(aim, 10000, true);
			assert.deepEqual(positions(hunted), rest);
			assert.deepEqual(positions(review), rest);
		} finally { fresh.dispose(); hunted.dispose(); review.dispose(); }
	});
}
