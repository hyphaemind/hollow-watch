import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Vector3 } from 'three';
import { project, bounds } from './layout.mjs';
import { buildWorld } from './scene.mjs';
import { buildTimeline, cellId } from './timeline.mjs';

const json = path => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const layout = json('../../layout/hollow-watch-layout.json');
const { cases } = json('../../mock/outcomes.json');
const book = cases.small_win.events;
const state = () => ({ grid: book[0].grid, phase: 'land', since: 1000, landed: [1000], hits: new Set(), hitTimes: new Map() });

for (const [mode, width] of [['16x9', 1280], ['9x16', 360]]) {
	test(`${mode}: the recorded reel opens before its lamp ignition and symbol emergence`, () => {
		const world = buildWorld(layout, mode, width);
		try {
			const s = state();
			const opening = world.cellMeshes.find(c => c.a.column === 0 && c.a.row === 0);
			const door = world.cellMeshes.find(c => c.a.column === 0 && c.a.row === 2);
			const pending = world.cellMeshes.find(c => c.a.column === 1 && c.a.row === 0);
			world.pose(s, 1000, false);
			const doorPanel = door.root.children[0].geometry.attributes.position;
			const doorWidth = () => new Vector3().fromBufferAttribute(doorPanel, 1).distanceTo(new Vector3().fromBufferAttribute(doorPanel, 0));
			const closedWidth = doorWidth();
			world.pose(s, 1070, false);
			assert(opening.root.visible && opening.root.scale.y < 1 && doorWidth() < closedWidth);
			assert(!opening.actor.visible, 'symbol must wait for the shutter to clear');
			world.pose(s, 1140, false);
			assert(!opening.root.visible && !door.root.visible);
			assert(!opening.actor.visible);
			const lampAt = ms => { world.pose(s, 1000 + ms, false); return opening.lamp.material.color.r; };
			assert(lampAt(170) > lampAt(185) && lampAt(200) > lampAt(215) && lampAt(230) > lampAt(215));
			world.pose(s, 1300, false);
			assert(opening.actor.visible && door.actor.visible && !pending.actor.visible && pending.root.visible);
			world.pose(s, 1000, true);
			assert(opening.actor.visible && !opening.root.visible && !pending.actor.visible);
		} finally { world.dispose(); }
	});
}

test('side door swings stay inside their own projected aperture', () => {
	for (const [mode, width] of [['16x9', 1280], ['9x16', 360]]) {
		const world = buildWorld(layout, mode, width);
		try {
			const s = { ...state(), landed: [1000, 1000, 1000, 1000, 1000] };
			for (const ms of [1000, 1030, 1070, 1110, 1130]) {
				world.pose(s, ms, false);
				world.scene.updateMatrixWorld(true);
				for (const { a, root } of world.cellMeshes.filter(c => c.a.row === 2 && c.a.wall !== 'front' && c.root.visible)) {
					const [left, , right] = bounds(a.opening);
					const panel = root.children[0];
					const points = panel.geometry.attributes.position;
					for (let i = 0; i < points.count; i++) {
						const [x] = project(world.camera, panel.localToWorld(new Vector3().fromBufferAttribute(points, i)));
						assert(x >= left && x <= right, `${mode} ${a.id} at ${ms}: ${x} outside [${left}, ${right}]`);
					}
				}
			}
		} finally { world.dispose(); }
	}
});

test('settle dims losing lamps to 30% before closing and leaves recorded winners open', () => {
	const world = buildWorld(layout, '9x16', 360);
	try {
		const s = { ...state(), landed: [0, 0, 0, 0, 0], phase: 'settled', closeAt: 2000,
			winners: new Set(book[1].wins.flatMap(w => w.cells.map(cellId))) };
		const [win, loss] = [true, false].map(paid => world.cellMeshes.find(c =>
			s.winners.has(cellId([c.a.column, c.a.row])) === paid));
		world.pose(s, 2000, false);
		const bright = loss.lamp.material.color.r;
		assert(!loss.root.visible && loss.actor.visible);
		world.pose(s, 2055, false);
		assert(!loss.root.visible && Math.abs(loss.lamp.material.color.r / bright - .30) < 1e-9);
		world.pose(s, 2100, false);
		assert(loss.root.visible);
		world.pose(s, 2180, false);
		assert(loss.root.visible && !loss.actor.visible);
		assert(!win.root.visible && win.actor.visible && win.lamp.material.color.r >= bright);
		world.pose(s, 2000, true);
		assert(loss.root.visible && !loss.actor.visible && win.actor.visible);
		assert(Math.abs(loss.lamp.material.color.r / bright - .30) < 1e-9);
	} finally { world.dispose(); }
});

test('recorded Base landing has 150 ms stop gaps and finishes the last opening before resolving', () => {
	for (const key of ['small_win', 'big_win', 'no_win', 'two_scatter_tease', 'disconnect_mid_round']) {
		const steps = buildTimeline(cases[key].events);
		assert.deepEqual(buildTimeline(cases[key].events), steps);
		assert.deepEqual(steps.filter(s => s.phase === 'land').map(s => [s.column, s.ms]),
			[[0, 150], [1, 150], [2, 150], [3, 150], [4, 300]], key);
	}
});
