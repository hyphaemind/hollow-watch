import { bounds } from './layout.mjs';

export function streetDressing({ T, f, material }) {
	const objects = [], lamps = [];
	let triangles = 0;
	const mat = (role, tint) => {
		const m = material(role, { side: T.FrontSide, tint });
		m.vertexColors = true;
		return m;
	};
	const iron = mat('rusted_metal', '#727674');
	const wood = mat('clapboard', '#ad9573');
	const glass = mat('slate', '#a89879');
	const amber = '#ffae65';
	const flame = mat('plaster', amber);
	const water = mat('cobblestone', '#253646');
	// These tints reserve separate factory variants; stone maps would make the panes and water read as opaque rock.
	for (const m of [glass, flame, water]) {
		m.map = m.bumpMap = m.normalMap = m.roughnessMap = m.aoMap = null;
	}
	Object.assign(glass, { transparent: true, opacity: .27, depthWrite: false, roughness: .11 });
	flame.color?.set(amber);
	flame.emissive?.set(amber);
	flame.emissiveIntensity = 2.2;
	Object.assign(water, { roughness: .07, metalness: .14 });
	water.color?.set('#253646');

	const { camera, spec } = f;
	const forward = camera.getWorldDirection(new T.Vector3());
	const right = new T.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
	const grade = Array.from({ length: 11 }, (_, i) =>
		f.cast([.5, spec.horizon_y + i / 10 * .52], 16 - i / 10 * 12).y);
	// The ten cobble plates make a longitudinal profile, not a level plane.
	const strip = depth => Math.min(9, Math.max(0, Math.floor((16 - depth) / 1.2)));
	const depthOf = p => (p.x - camera.position.x) * forward.x + (p.z - camera.position.z) * forward.z;
	const floorY = depth => {
		const n = strip(depth);
		return T.MathUtils.lerp(grade[n], grade[n + 1], (16 - depth) / 1.2 - n);
	};
	const floorPoint = (x, k) => f.cast([x, spec.horizon_y + k * .52], 16 - k * 12);
	const placed = (origin, p) => {
		const v = origin.clone().addScaledVector(right, p.x).addScaledVector(forward, -p.z);
		v.y = floorY(depthOf(v)) + p.y + .004;
		return v;
	};

	// Merge a local group, not the whole street: its conservative projected bounds must stay out of play.
	const batch = (name, origin, yaw = 0, scale = 1) => {
		const parts = new Map();
		const axis = new T.Vector3(0, 1, 0);
		const add = (m, shape, at, shade, rx = 0, ry = 0, rz = 0, base = origin) => {
			if (!parts.has(m)) parts.set(m, []);
			shape.rotateX(rx).rotateY(ry).rotateZ(rz).translate(...at);
			const position = shape.attributes.position, normal = shape.attributes.normal;
			const p = new T.Vector3();
			for (let i = 0; i < position.count; i++) {
				p.fromBufferAttribute(position, i).multiplyScalar(scale).applyAxisAngle(axis, yaw);
				p.copy(placed(base, p));
				position.setXYZ(i, p.x, p.y, p.z);
				const n = strip(depthOf(p));
				p.fromBufferAttribute(normal, i).applyAxisAngle(axis, yaw);
				// Apply the inverse transpose of the grade shear so a puddle reflects like its strip.
				p.z += p.y * (grade[n] - grade[n + 1]) / 1.2;
				p.applyQuaternion(camera.quaternion).normalize();
				normal.setXYZ(i, p.x, p.y, p.z);
			}
			parts.get(m).push([shape, shade]);
		};
		const box = (m, size, at, shade, ry = 0, rz = 0) => add(m, new T.BoxGeometry(...size), at, shade, 0, ry, rz);
		const lathe = (m, profile, at, shade, sides = 12, tilt = 0) => add(m,
			new T.LatheGeometry(profile.map(p => new T.Vector2(...p)), sides), at, shade, 0, 0, tilt);
		const finish = () => {
			const geo = new T.BufferGeometry();
			const attributes = { position: [], normal: [], uv: [], color: [] }, indices = [];
			let vertices = 0, group = 0;
			for (const shapes of parts.values()) {
				const start = indices.length;
				for (const [shape, shade] of shapes) {
					for (const key of ['position', 'normal', 'uv']) attributes[key].push(...shape.attributes[key].array);
					for (let i = 0; i < shape.attributes.position.count; i++) {
						attributes.color.push(shade, shade, shade);
						if (!shape.index) indices.push(vertices + i);
					}
					if (shape.index) for (const i of shape.index.array) indices.push(vertices + i);
					vertices += shape.attributes.position.count;
				}
				geo.addGroup(start, indices.length - start, group++);
			}
			for (const [key, data] of Object.entries(attributes)) {
				geo.setAttribute(key, new T.Float32BufferAttribute(data, key === 'uv' ? 2 : 3));
			}
			geo.setAttribute('uv1', geo.attributes.uv);
			geo.setIndex(indices);
			const mats = [...parts.keys()];
			const ob = new T.Mesh(geo, mats.length === 1 ? mats[0] : mats);
			ob.name = name;
			ob.receiveShadow = true;
			objects.push(ob);
			triangles += indices.length / 3;
		};
		return { add, box, lathe, finish };
	};

	const phone = f.mode === '9x16';
	const doors = f.anchors.filter(a => a.row === 2).sort((a, b) => a.column - b.column).map(a => bounds(a.opening));
	const gap = i => (doors[i][2] + doors[i + 1][0]) / 2;
	const leftLane = gap(gap(0) > spec.hero.bbox[2] ? 0 : 1);
	const rightLane = gap(3);
	const center = spec.vanishing_point[0];
	const rightPost = phone ? T.MathUtils.lerp(rightLane, doors[4][0], 1.42) : rightLane;
	for (const [i, x, k] of [[0, leftLane, phone ? .471 : .411], [1, rightPost, phone ? .469 : .403]]) {
		const origin = floorPoint(x, k), scale = phone ? .71 : 1;
		const { box, lathe, finish } = batch(i ? 'Right gas lamp' : 'Left gas lamp', origin, 0, scale);
		const arm = i ? -.105 : .105;
		lathe(iron, [[0, 0], [.13, 0], [.13, .05], [.086, .075], [.067, .25], [.044, .29],
			[.025, 1.54], [.049, 1.58], [.038, 1.63], [0, 1.64]], [0, 0, 0], .83);
		box(iron, [.25, .036, .048], [arm * .53, 1.49, 0], .9);
		box(iron, [.14, .022, .025], [arm * .45, 1.44, 0], .75, 0, i ? -.58 : .58);
		lathe(iron, [[0, 1.51], [.078, 1.51], [.091, 1.55], [0, 1.56]], [arm, 0, 0], 1, 4);
		lathe(glass, [[.080, 1.55], [.133, 1.76]], [arm, 0, 0], 1, 4);
		for (const [dx, dz] of [[1, 0], [0, 1], [-1, 0], [0, -1]]) {
			box(iron, [.012, .216, .013], [arm + dx * .106, 1.655, dz * .106], .9);
		}
		lathe(iron, [[0, 1.76], [.14, 1.76], [.138, 1.78], [.064, 1.836], [.026, 1.836],
			[.022, 1.86], [0, 1.88]], [arm, 0, 0], .75, 4);
		lathe(flame, [[0, 1.58], [.022, 1.605], [.020, 1.636], [0, 1.683]], [arm, 0, 0], 1, 7);
		finish();
		lamps.push({ position: placed(origin, new T.Vector3(arm * scale, 1.63 * scale, 0)), color: amber, intensity: .65, distance: 2.2 });
	}

	function crate(box, x, y, z, angle, tilt) {
		const w = .46, h = .22, d = .34;
		const plank = (size, a, b, c, shade) => box(wood, size, [x + a * Math.cos(angle) + c * Math.sin(angle),
			y + b + a * tilt, z - a * Math.sin(angle) + c * Math.cos(angle)], shade, angle, tilt);
		for (let i = 0; i < 3; i++) {
			const slot = (i - 1) * .071;
			for (const side of [-1, 1]) {
				plank([w, .061, .026], 0, h / 2 + slot, side * d / 2, .81 + i * .08);
				plank([.026, .061, d], side * w / 2, h / 2 + slot, 0, .76 + i * .09);
			}
			plank([w, .025, .098], 0, .022, slot * 1.54, .67);
		}
		for (const a of [-1, 1]) for (const b of [-1, 1]) {
			plank([.04, h, .04], a * .196, h / 2, b * .144, .68);
		}
	}
	const storage = phone ? [[0, .371, .13, .82], [1, .401, .12, .82], [1, .331, .58, .82]]
		: [[0, .374, .26, .82], [1, .329, .036, .57], [1, .322, .58, .82]];
	for (const [i, [side, k, inset, scale]] of storage.entries()) {
		const lane = side ? rightLane : leftLane;
		const x = T.MathUtils.lerp(lane, center, inset);
		const { box, lathe, finish } = batch(`Fish crate and barrel stack ${i + 1}`, floorPoint(x, k), [.30, -.44, .17][i], scale);
		crate(box, -.22, 0, .025, [-.14, .12, .25][i], 0);
		crate(box, -.20, .225, -.005, [.22, -.12, -.18][i], [.08, -.058, .065][i]);
		lathe(wood, [[0, 0], [.14, 0], [.171, .14], [.168, .28], [.139, .40], [0, .40]], [.27, 0, -.015], .83);
		for (const [y, radius] of [[.057, .156], [.143, .174], [.274, .171], [.345, .156]]) {
			lathe(wood, [[radius, y], [radius, y + .024]], [.27, 0, -.015], .23);
		}
		box(wood, [.055, .012, .025], [.27, .405, -.015], .45);
		finish();
	}

	const cartX = T.MathUtils.lerp(center, rightLane, phone ? .775 : .71);
	const cart = batch('Hand cart', floorPoint(cartX, phone ? .47 : .394), phone ? -.16 : -.12, .81);
	for (const x of [-.33, .33]) {
		cart.add(iron, new T.TorusGeometry(.204, .028, 6, 18), [x, .232, -.18], .62, 0, Math.PI / 2);
		for (let i = 0; i < 8; i++) {
			const a = i * Math.PI / 4;
			cart.add(wood, new T.BoxGeometry(.023, .20, .024),
				[x, .232 + .10 * Math.cos(a), -.18 + .10 * Math.sin(a)], .66, a);
		}
		cart.box(wood, [.052, .060, 1.13], [x * .64, .38, .12], .79);
		cart.box(wood, [.059, .34, .064], [x * .67, .17, .4], .69);
		cart.box(wood, [.025, .10, .61], [x * .8, .505, -.082], .96);
	}
	cart.add(iron, new T.CylinderGeometry(.031, .031, .72, 8), [0, .232, -.18], .85, 0, 0, Math.PI / 2);
	for (let i = 0; i < 6; i++) cart.box(wood, [.52, .034, .096], [0, .426, -.324 + i * .101], .77 + (i % 3) * .11);
	cart.box(wood, [.53, .10, .024], [0, .505, -.375], .85);
	cart.finish();

	const bollards = [[T.MathUtils.lerp(leftLane, center, phone ? .83 : .54), phone ? .418 : .409],
		[T.MathUtils.lerp(center, rightLane, phone ? .26 : .41), phone ? .474 : .415]];
	for (const [i, [x, k]] of bollards.entries()) {
		const { add, lathe, finish } = batch(`Mooring bollard and rope ${i + 1}`, floorPoint(x, k), i ? .62 : -.38, .85);
		lathe(iron, [[0, 0], [.16, 0], [.16, .042], [.094, .06], [.073, .31], [.113, .335],
			[.113, .37], [.09, .389], [0, .389]], [-.11, 0, 0], .70);
		const turns = Array.from({ length: 53 }, (_, j) => {
			const a = j * Math.PI / 8, r = .065 + j * .003;
			return new T.Vector3(.22 + r * Math.cos(a), .022, .01 + r * Math.sin(a) * .72);
		});
		turns.push(new T.Vector3(.38, .022, .24), new T.Vector3(.21, .022, .30));
		add(iron, new T.TubeGeometry(new T.CatmullRomCurve3(turns), 64, .017, 5), [0, 0, 0], 1);
		finish();
	}

	const debris = batch('Loose planks and tipped bucket', floorPoint(T.MathUtils.lerp(center, rightLane, phone ? .39 : .19),
		phone ? .411 : .356), -.37, .8);
	debris.box(wood, [.52, .027, .078], [-.20, .0135, .012], .72, .20);
	debris.box(wood, [.34, .021, .089], [-.13, .0105, .16], .91, -.34);
	debris.box(wood, [.17, .018, .061], [-.34, .009, .235], .61, .64);
	debris.lathe(wood, [[0, 0], [.097, 0], [.126, .21], [.134, .213], [.134, .233], [.117, .233],
		[.087, .024], [0, .024]], [.15, .135, -.15], .61, 12, -Math.PI / 2);
	debris.add(wood, new T.TorusGeometry(.116, .009, 5, 14, Math.PI), [.388, .148, -.15], .33, 0, Math.PI / 2);
	debris.finish();

	const puddles = batch('Cobbled street puddles');
	for (const [i, [along, k, w, d]] of [[.18, .35, .51, .28], [.61, .36, .81, .44],
		[.40, .414, .72, .37], [.83, .394, .52, .29], [.12, .418, .41, .26]].entries()) {
		const x = T.MathUtils.lerp(leftLane, rightLane, along);
		const quad = new T.PlaneGeometry(w, d).rotateX(-Math.PI / 2);
		quad.attributes.position.setX(0, -w * .33);
		quad.attributes.position.setX(3, w * .42);
		quad.attributes.position.setZ(1, -d * .35);
		puddles.add(water, quad, [0, 0, 0], .83 + i * .035, 0, (i - 2) * .27, 0, floorPoint(x, k));
	}
	puddles.finish();
	return { objects, lamps, triangles };
}
