// Export the exact calibrated greybox camera and aperture geometry for offline art review.
import { readFileSync, writeFileSync } from 'node:fs';
import { ShapeUtils, Vector2 } from 'three';
import { frame } from './layout.mjs';

const out = process.argv[2];
if (!out) throw new Error('Usage: node export-look-layout.mjs OUTPUT.json');
const layout = JSON.parse(readFileSync(new URL('../../layout/hollow-watch-layout.json', import.meta.url), 'utf8'));
const poses = {};
const xyz = v => [v.x, -v.z, v.y];
for (const [mode, width] of [['16x9', 1280], ['9x16', 360]]) {
	const f = frame(layout, mode, width);
	const walls = Object.entries(f.walls).map(([name, outer]) => {
		const cells = f.anchors.filter(a => a.wall === name);
		const holes = cells.map(a => a.opening);
		const to2D = points => points.map(p => new Vector2(...p));
		const faces = ShapeUtils.triangulateShape(to2D(outer), holes.map(to2D));
		return {
			name, outer: outer.map(p => xyz(f.surface(name, p))),
			verts: [outer, ...holes].flat().map(p => xyz(f.surface(name, p))), faces,
			cells: cells.map(a => ({ id: a.id, column: a.column, row: a.row, corners: a.corners.map(xyz), screen: a.opening })),
		};
	});
	poses[mode] = { walls, camera: {
		position: xyz(f.camera.position), target: xyz(f.cast([.5,.5], 9)), verticalFov: f.camera.fov,
		path: xyz(f.cast([.5,.5], -1.8)), aspect: f.camera.aspect, name: f.camera.name,
	} };
}
writeFileSync(out, JSON.stringify(poses));
