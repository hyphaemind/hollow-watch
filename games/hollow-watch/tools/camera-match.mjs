import { readFileSync } from 'node:fs';

/**
 * H1 camera match, runtime side.
 *
 * Layout v2 gives the camera in metres and degrees plus a normalized lens shift, and
 * states that the normalized quads are the result to verify rather than something to
 * fit geometry to. So the shift convention is not guessed: all four sign combinations
 * are projected and the one that lands every anchor inside its own quad wins. That
 * measurement is what docs/CAMERA_MATCH.md records.
 *
 * The projection is written out by hand rather than taken from three, so this tool has
 * no dependency and can run from anywhere, and so the exact formula the renderer and
 * Blender both have to reproduce sits in one readable place.
 */

// Which layout the gate runs against. Defaults to v2 so existing invocations are
// unchanged; set HW_LAYOUT to an absolute or repo-relative path to gate a newer one.
const layoutPath = process.env.HW_LAYOUT
	? new URL(process.env.HW_LAYOUT, `file://${process.cwd()}/`)
	: new URL('../layout/hollow-watch-layout-v2.json', import.meta.url);
export const layout = JSON.parse(readFileSync(layoutPath, 'utf8'));

// Blender is Z-up and its camera looks along its local -Z; Three.js is Y-up and looks
// along world -Z. Mapping three (x, y, z) to blender (x, -z, y) sends the three view
// direction (0, 0, -1) to blender +Y, which is where a camera rotated +90 deg about X
// points, and sends three up (0, 1, 0) to blender +Z, that same camera's up.
export const toBlender = ([x, y, z]) => [x, -z, y];

const rad = d => d * Math.PI / 180;

/** World metres to normalized screen, origin top-left, for one sign convention. */
export function projector(mode, { signX = 1, signY = 1 } = {}) {
	const cam = layout[mode].camera;
	const eye = cam.position_m;
	const [sx, sy] = cam.lens_shift_normalized;
	const halfV = Math.tan(rad(cam.vfov_deg) / 2);
	const [cosP, sinP] = [Math.cos(rad(cam.pitch_deg)), Math.sin(rad(cam.pitch_deg))];
	const [cosY, sinY] = [Math.cos(rad(cam.yaw_deg)), Math.sin(rad(cam.yaw_deg))];
	return point => {
		const [dx, dy, dz] = point.map((v, i) => v - eye[i]);
		// Inverse camera rotation: undo yaw about Y, then pitch about X.
		const x1 = cosY * dx - sinY * dz, z1 = sinY * dx + cosY * dz;
		const y2 = cosP * dy + sinP * z1, z2 = -sinP * dy + cosP * z1;
		const depth = -z2;
		const ndcX = x1 / (depth * halfV * cam.aspect), ndcY = y2 / (depth * halfV);
		// An image shift translates the projected image, which is what keeps verticals
		// vertical; screen y runs down while ndc y runs up.
		return [(ndcX + 1) / 2 + signX * sx, (1 - ndcY) / 2 + signY * sy, depth];
	};
}

const quadBox = quad => [Math.min(...quad.map(p => p[0])), Math.min(...quad.map(p => p[1])),
	Math.max(...quad.map(p => p[0])), Math.max(...quad.map(p => p[1]))];

export function evaluate(mode, signs) {
	const project = projector(mode, signs);
	const tol = layout.tolerance;
	const rows = Object.entries(layout[mode].cells).map(([id, cell]) => {
		const [x, y, depth] = project(cell.world_center_m);
		const [x0, y0, x1, y1] = quadBox(cell.quad);
		const want = [(x0 + x1) / 2, (y0 + y1) / 2];
		return {
			id, got: [x, y], want, depth,
			inside: x >= x0 - tol && x <= x1 + tol && y >= y0 - tol && y <= y1 + tol,
			error: Math.hypot(x - want[0], y - want[1]),
		};
	});
	return { rows, hits: rows.filter(r => r.inside).length, worst: Math.max(...rows.map(r => r.error)) };
}

export const SIGN_COMBOS = [[1, 1], [1, -1], [-1, 1], [-1, -1]];

/** The sign convention that seats every anchor in its quad, or null if none does. */
export function solveSigns(mode) {
	for (const [signX, signY] of SIGN_COMBOS) {
		const result = evaluate(mode, { signX, signY });
		if (result.hits === 15) return { signX, signY, ...result };
	}
	return null;
}

if (process.argv[1]?.endsWith('camera-match.mjs')) {
	for (const mode of ['16x9', '9x16']) {
		const cam = layout[mode].camera;
		console.log(`=== ${mode} canvas ${layout[mode].canvas.join('x')} vfov ${cam.vfov_deg} aspect ${cam.aspect} shift ${cam.lens_shift_normalized.join(', ')} tol ${layout.tolerance}`);
		for (const [signX, signY] of SIGN_COMBOS) {
			const { hits, worst } = evaluate(mode, { signX, signY });
			console.log(`  shift x ${signX > 0 ? '+' : '-'} y ${signY > 0 ? '+' : '-'} -> ${hits}/15 inside quad, worst centre offset ${worst.toFixed(4)}`);
		}
		const solved = solveSigns(mode);
		if (!solved) { console.log('  NO sign convention seats all 15 anchors'); continue; }
		const [w, h] = layout[mode].canvas;
		console.log(`  SOLVED x ${solved.signX > 0 ? '+' : '-'} y ${solved.signY > 0 ? '+' : '-'}, worst centre offset ${(solved.worst * w).toFixed(2)} px`);
		for (const r of solved.rows) {
			console.log(`   ${r.id} px ${(r.got[0] * w).toFixed(2)}, ${(r.got[1] * h).toFixed(2)} depth ${r.depth.toFixed(2)} m offset ${(r.error * w).toFixed(2)} px`);
		}
	}
}
