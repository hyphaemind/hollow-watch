import { readFileSync } from 'node:fs';

import { layout, solveSigns } from './camera-match.mjs';

/**
 * H1 gate: compare the Blender marker renders with the runtime projection.
 *
 * Each measured blob is matched to its nearest expected anchor pixel, and the match is
 * reported both ways so a missing or merged marker cannot hide behind a good average.
 */

const report = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const LIMIT = 1.0;

let failed = false;
console.log(`Blender ${report.blender}  engine ${report.engine}`);
for (const mode of ['16x9', '9x16']) {
	const measured = report.modes[mode].markers;
	const [width, height] = layout[mode].canvas;
	const solved = solveSigns(mode);
	const expected = solved.rows.map(r => ({ id: r.id, x: r.got[0] * width, y: r.got[1] * height }));
	console.log(`\n=== ${mode}  ${width}x${height}  expected ${expected.length}  measured ${measured.length}`);
	const cam = report.modes[mode].camera;
	console.log(`    blender lens ${cam.lens.toFixed(4)} mm, sensor_height ${cam.sensor_height}, fit ${cam.sensor_fit}, shift ${cam.shift_x.toFixed(6)}, ${cam.shift_y.toFixed(6)}`);
	const used = new Set();
	let worst = 0;
	for (const want of expected) {
		let best = null;
		for (const [index, blob] of measured.entries()) {
			const distance = Math.hypot(blob.x - want.x, blob.y - want.y);
			if (!best || distance < best.distance) best = { index, blob, distance };
		}
		if (!best) { console.log(`    ${want.id} NO MARKER`); failed = true; continue; }
		const duplicate = used.has(best.index);
		used.add(best.index);
		worst = Math.max(worst, best.distance);
		const verdict = best.distance <= LIMIT && !duplicate ? 'ok' : 'FAIL';
		if (verdict === 'FAIL') failed = true;
		console.log(`    ${want.id} want ${want.x.toFixed(2)}, ${want.y.toFixed(2)}  got ${best.blob.x.toFixed(2)}, ${best.blob.y.toFixed(2)}  delta ${best.distance.toFixed(3)} px  ${best.blob.pixels} px area  ${duplicate ? 'SHARED BLOB ' : ''}${verdict}`);
	}
	const orphans = measured.filter((_, i) => !used.has(i));
	if (orphans.length) {
		failed = true;
		console.log(`    ${orphans.length} measured blob(s) matched no anchor: ${orphans.map(b => `${b.x.toFixed(1)},${b.y.toFixed(1)}`).join('  ')}`);
	}
	console.log(`    worst delta ${worst.toFixed(3)} px against a ${LIMIT} px limit`);
}
console.log(`\nH1 ${failed ? 'FAIL' : 'PASS'}`);
process.exit(failed ? 1 : 0);
