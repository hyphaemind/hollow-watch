import { layout, projector, solveSigns } from './camera-match.mjs';

/**
 * Layout v2 check: the built opening, not just its centre, has to land in its quad.
 *
 * H1 proved the cameras agree on a point. This proves the geometry the layout asks for
 * actually fits the frame it asks for. Each opening is a rectangle of `size_m` centred
 * on `world_center_m`, lying on its house's facade plane, and all four corners are
 * projected. If a corner falls outside the quad the layout's own rule applies: report
 * it, never resize the wall to fit.
 */

const rad = d => d * Math.PI / 180;
const quadBox = quad => [Math.min(...quad.map(p => p[0])), Math.min(...quad.map(p => p[1])),
	Math.max(...quad.map(p => p[0])), Math.max(...quad.map(p => p[1]))];

/** Facade basis for a house: +Z local faces the camera, so right is +X local. */
function facade(house) {
	const yaw = rad(house.yaw_deg);
	return { right: [Math.cos(yaw), 0, -Math.sin(yaw)], up: [0, 1, 0] };
}

export function check(mode) {
	const spec = layout[mode];
	const [width, height] = spec.canvas;
	const project = projector(mode, solveSigns(mode));
	const houses = new Map(spec.houses.map(h => [h.reel, h]));
	const tol = layout.tolerance;
	const rows = Object.entries(spec.cells).map(([id, cell]) => {
		const house = houses.get(cell.reel);
		const { right, up } = facade(house);
		const [w, h] = cell.size_m;
		const corners = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([sx, sy]) =>
			cell.world_center_m.map((v, i) => v + right[i] * sx * w / 2 + up[i] * sy * h / 2));
		const screen = corners.map(project);
		const [x0, y0, x1, y1] = quadBox(cell.quad);
		const out = screen.filter(([x, y]) => x < x0 - tol || x > x1 + tol || y < y0 - tol || y > y1 + tol);
		const got = quadBox(screen.map(p => [p[0], p[1]]));
		// Short side in CSS pixels at the canvas the layout declares.
		const shortPx = Math.min((got[2] - got[0]) * width, (got[3] - got[1]) * height);
		return { id, kind: cell.kind, reel: cell.reel, got, want: [x0, y0, x1, y1], outside: out.length, shortPx, depth: project(cell.world_center_m)[2] };
	});
	return { rows, width, height, failures: rows.filter(r => r.outside > 0) };
}

if (process.argv[1]?.endsWith('check-layout-v2.mjs')) {
	let bad = 0;
	for (const mode of ['16x9', '9x16']) {
		const { rows, width, height, failures } = check(mode);
		console.log(`=== ${mode} ${width}x${height} tolerance ${layout.tolerance}`);
		for (const r of rows) {
			const fit = r.outside ? `${r.outside} CORNER(S) OUTSIDE` : 'inside';
			console.log(`  ${r.id} ${r.kind.padEnd(6)} reel ${r.reel} depth ${r.depth.toFixed(2)} m  opening ${(r.got[2] - r.got[0]).toFixed(4)} x ${(r.got[3] - r.got[1]).toFixed(4)}  quad ${(r.want[2] - r.want[0]).toFixed(4)} x ${(r.want[3] - r.want[1]).toFixed(4)}  short ${r.shortPx.toFixed(1)} px  ${fit}`);
		}
		const short = Math.min(...rows.map(r => r.shortPx));
		console.log(`  ${rows.length - failures.length}/${rows.length} openings inside their quad, smallest short side ${short.toFixed(1)} px at ${width}x${height}`);
		// Layout rule: 44 CSS px minimum on the short side of the smallest screen.
		// Normalized sizes are resolution independent, so this is the same opening
		// measured against a 360 CSS px wide phone rather than the render canvas.
		const css = mode === '16x9' ? [800, 450] : [360, 640];
		const shortCss = Math.min(...rows.map(r => Math.min((r.got[2] - r.got[0]) * css[0], (r.got[3] - r.got[1]) * css[1])));
		const verdict = shortCss >= 44 ? 'meets' : 'BELOW';
		console.log(`  at ${css[0]}x${css[1]} CSS px the smallest short side is ${shortCss.toFixed(1)} CSS px, which ${verdict} the 44 px floor`);
		bad += failures.length;
	}
	console.log(bad ? `\nFAIL: ${bad} opening(s) land outside their quad` : '\nPASS: every opening lands inside its quad');
	process.exit(bad ? 1 : 0);
}
