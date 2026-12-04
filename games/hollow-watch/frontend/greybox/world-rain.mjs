import * as T from 'three';

const wrap = (n, period) => ((n % period) + period) % period;

// Clip conservatively in current camera space. Protect the complete streak and
// its rasterized fringe, even when both endpoints lie outside a room.
export function rainCrossesCell(a, b, cells) {
	const left = Math.min(a.x, b.x), right = Math.max(a.x, b.x);
	const bottom = Math.min(a.y, b.y), top = Math.max(a.y, b.y);
	for (const cell of cells) {
		if (left <= cell.right && right >= cell.left && bottom <= cell.top && top >= cell.bottom) return true;
	}
	return false;
}

export function harborRain(f) {
	const phone = f.mode === '9x16';
	const count = phone ? 175 : 300;
	let seed = 1939;
	const noise = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
	const drops = Array.from({ length: count }, () => {
		const depth = 5.0 + 4.6 * noise();
		const x = -.14 + 1.13 * noise();
		const start = f.cast([x, -.07], depth), end = f.cast([x, 1.04], depth);
		const height = start.y - end.y;
		return { start, height, offset: height * noise(), speed: 2.9 + 2.6 * noise(),
			length: .036 + .060 * noise(), tint: .22 + .53 * noise() };
	});
	const cells = f.anchors.map(() => ({ left: 0, right: 0, bottom: 0, top: 0 }));
	const geometry = new T.BufferGeometry();
	const attributes = ['position', 'color'].map(name => {
		const data = new T.BufferAttribute(new Float32Array(count * 4 * 3), 3).setUsage(T.DynamicDrawUsage);
		geometry.setAttribute(name, data);
		return data;
	});
	const [positions, colors] = attributes;
	const object = new T.LineSegments(geometry, new T.LineBasicMaterial({ vertexColors: true,
		transparent: true, blending: T.AdditiveBlending, opacity: .20, depthWrite: false, toneMapped: false, fog: false }));
	object.name = 'harbor_rain';
	object.visible = false;
	object.frustumCulled = false;
	const matrix = new T.Matrix4(), point = new T.Vector3(), a = new T.Vector3(), b = new T.Vector3();
	const wind = new T.Vector3(1, 0, 0).applyQuaternion(f.camera.quaternion).multiplyScalar(.093);
	return { object, pose(at, reduced, graded) {
		object.visible = !reduced;
		if (reduced) return;
		const time = at / 1000;
		matrix.multiplyMatrices(f.camera.projectionMatrix, f.camera.matrixWorldInverse);
		for (const [i, { corners }] of f.anchors.entries()) {
			const cell = cells[i];
			let left = Infinity, right = -Infinity, bottom = Infinity, top = -Infinity;
			for (const vertex of corners) {
				point.copy(vertex).applyMatrix4(matrix);
				left = Math.min(left, point.x); right = Math.max(right, point.x);
				bottom = Math.min(bottom, point.y); top = Math.max(top, point.y);
			}
			cell.left = left - .033; cell.right = right + .033;
			cell.bottom = bottom - .035; cell.top = top + .035;
		}
		object.material.opacity = graded ? .16 : .20;
		let n = 0;
		for (const { start, height, offset, speed, length, tint } of drops) {
			const fall = wrap(offset + time * speed, height);
			const x = start.x + wind.x * fall, y = start.y - fall, z = start.z + wind.z * fall;
			const dx = wind.x * length, dz = wind.z * length;
			a.set(x, y, z).applyMatrix4(matrix);
			b.set(x + dx, y - length, z + dz).applyMatrix4(matrix);
			if (rainCrossesCell(a, b, cells)) continue;
			positions.setXYZ(n, x, y, z);
			positions.setXYZ(n + 1, x + dx * .72, y - length * .72, z + dz * .72);
			positions.setXYZ(n + 2, x + dx * .72, y - length * .72, z + dz * .72);
			positions.setXYZ(n + 3, x + dx, y - length, z + dz);
			colors.setXYZ(n, 0, 0, 0);
			colors.setXYZ(n + 1, tint * .49, tint * .66, tint * .78);
			colors.setXYZ(n + 2, tint * .49, tint * .66, tint * .78);
			colors.setXYZ(n + 3, tint * .063, tint * .086, tint * .11);
			n += 4;
		}
		geometry.setDrawRange(0, n);
		for (const attribute of attributes) {
			attribute.clearUpdateRanges();
			if (!n) continue;
			attribute.addUpdateRange(0, n * 3);
			attribute.needsUpdate = true;
		}
	} };
}
