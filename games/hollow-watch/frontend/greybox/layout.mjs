import { PerspectiveCamera, Vector3 } from 'three';

export const phoneWidth = 360;
export const canvasAspect = { '16x9': 16 / 9, '9x16': 9 / 16 };
export const wallOf = c => c === 0 ? 'left' : c === 4 ? 'right' : 'front';
export const rect = ([l, t, r, b]) => [[l, t], [r, t], [r, b], [l, b]];
export const bounds = q => [Math.min(...q.map(p => p[0])), Math.min(...q.map(p => p[1])),
	Math.max(...q.map(p => p[0])), Math.max(...q.map(p => p[1]))];
export const center = q => q.reduce((v, p) => v.map((x, i) => x + p[i] / q.length), [0, 0]);
export const canonical = q => {
	const [a, b, c, d] = q.map(p => [...p]);
	return a[0] > b[0] ? [b, a, d, c] : [a, b, c, d];
};
export const signedEdge = (a, b, p) => ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / Math.hypot(b[0] - a[0], b[1] - a[1]);
export const inside = (p, q, tolerance = 0) => {
	const ordered = canonical(q);
	return ordered.every((a, i) => signedEdge(a, ordered[(i + 1) % 4], p) >= -tolerance);
};
export function shortSide(quad, width, height) {
	const q = quad.map(([x, y]) => [x * width, y * height]);
	return Math.min(...q.map((a, i) => Math.max(...q.map(p => signedEdge(a, q[(i + 1) % 4], p)))));
}

function phoneOpening(q, c, width) {
	// Enlarge the openings at the narrow stop without moving their identity/order.
	// At 360 CSS px, the source front quads are only 43.2 px across.
	const [x, y] = center(q);
	const extra = Math.max(0, (46 / Math.max(phoneWidth, width) - .12) / 2);
	if (wallOf(c) === 'front') return q.map(([u, v]) => [u + Math.sign(u - x) * extra, v]);
	// Reduce the pronounced perspective slope of the side windows enough for their
	// oblique short side, keeping the opening on the same architectural plane.
	const ends = [(q[0][1] + q[3][1]) / 2, (q[1][1] + q[2][1]) / 2];
	return q.map(([u, v], i) => {
		const end = ends[i === 0 || i === 3 ? 0 : 1];
		return [u + Math.sign(u - x) * extra * .25, v + (y - end) * .23];
	});
}

export function frame(layout, mode, width) {
	const spec = layout[mode];
	const portrait = mode === '9x16';
	const camera = new PerspectiveCamera(portrait ? 54 : 46, canvasAspect[mode], .1, 100);
	camera.name = portrait ? 'cam_stop_portrait' : 'cam_stop';
	camera.position.set(...(portrait ? [2, 2.5, 3] : [0, 1.6, 0]));
	camera.rotation.y = portrait ? -.12 : 0;
	camera.updateMatrixWorld(true);
	const walls = {
		front: rect(spec.front.facade),
		left: [[spec.left.near_x, spec.left.rows_near[0][0] - .052], [spec.left.far_x, spec.front.facade[1] + .045],
			[spec.left.far_x, spec.front.facade[3] + .016], [spec.left.near_x, spec.left.rows_near[2][1] + .024]],
	};
	walls.right = canonical(walls.left.map(([x, y]) => [2 * spec.vanishing_point[0] - x, y]));
	const cast = ([x, y], depth) => {
		const p = new Vector3(2 * x - 1, 1 - 2 * y, .5).applyMatrix4(camera.projectionMatrixInverse);
		return p.multiplyScalar(depth / -p.z).applyQuaternion(camera.quaternion).add(camera.position);
	};
	const depthAt = (wall, x) => {
		if (wall === 'front') return portrait ? 12 : 14;
		const edges = spec[wall];
		const t = (x - edges.near_x) / (edges.far_x - edges.near_x);
		return 1 / ((1 - t) / (portrait ? 6.9 : 7.5) + t / (portrait ? 12 : 14));
	};
	const surface = (wall, p) => cast(p, depthAt(wall, p[0]));
	const anchors = Object.entries(spec.cells).map(([id, cell]) => {
		const column = cell.reel - 1;
		const wall = wallOf(column);
		const source = canonical(cell.quad);
		const opening = portrait && width <= 420 ? phoneOpening(source, column, width) : source;
		const corners = opening.map(p => surface(wall, p));
		const point = corners.reduce((v, p) => v.add(p), new Vector3()).multiplyScalar(.25);
		return { id: `cell_${id}`, source, opening, corners, point, wall, column, row: cell.row - 1 };
	});
	return { mode, spec, camera, walls, cast, surface, anchors };
}

export function project(camera, point) {
	const p = point.clone().project(camera);
	return [(p.x + 1) / 2, (1 - p.y) / 2, p.z];
}
