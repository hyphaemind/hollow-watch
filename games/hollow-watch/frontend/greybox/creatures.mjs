export const KINDS = ['M1', 'M2', 'M3', 'L1', 'L2', 'L3', 'L4', 'W'];

export function creature({ T, kind, material }) {
	const order = KINDS.indexOf(kind);
	if (order < 0) throw new RangeError(`Unknown creature: ${kind}`);
	const object = new T.Group();
	object.name = kind;
	const sway = new T.Group(), body = new T.Group();
	object.add(sway);
	sway.add(body);
	const flesh = new T.MeshStandardMaterial({ color: '#4d5853', flatShading: true, roughness: .86 });
	const cloth = new T.MeshStandardMaterial({ color: '#333a3d', flatShading: true, roughness: .96 });
	const cube = new T.BoxGeometry(1, 1, 1);
	const dome = new T.SphereGeometry(.5, 8, 5);
	const sleeve = new T.CylinderGeometry(.36, .5, 1, 5);
	const spike = new T.ConeGeometry(.5, 1, 5);
	const up = new T.Vector3(0, 1, 0);
	let triangles = 0, lantern;

	function part(geometry, x, y, z, w, h, d, mat, tilt = 0, parent = body) {
		const mesh = new T.Mesh(geometry, mat);
		mesh.position.set(x, y, z);
		mesh.scale.set(w, h, d);
		mesh.rotation.z = tilt;
		parent.add(mesh);
		triangles += (geometry.index?.count ?? geometry.attributes.position.count) / 3;
		return mesh;
	}
	const box = (x, y, z, w, h, d, mat = cloth, tilt = 0, parent = body) =>
		part(cube, x, y, z, w, h, d, mat, tilt, parent);
	const lump = (x, y, z, w, h, d, tilt = 0, mat = flesh) =>
		part(dome, x, y, z, w, h, d, mat, tilt);
	function limb(from, to, width, mat = flesh, geometry = sleeve, parent = body) {
		const a = new T.Vector3(...from), b = new T.Vector3(...to);
		const length = a.distanceTo(b);
		const mesh = part(geometry, ...a.lerp(b, .5).toArray(), width, length, width, mat, 0, parent);
		mesh.quaternion.setFromUnitVectors(up, b.sub(a).normalize());
		return mesh;
	}

	switch (kind) {
		case 'M1': {
			box(-.09, .05, .07, .12, .10, .19);
			box(.11, .05, .12, .12, .10, .19);
			limb([-.09, .07, .05], [-.08, .31, -.06], .12, cloth);
			limb([.11, .07, .10], [.03, .31, -.06], .13, cloth);
			lump(-.035, .385, -.06, .31, .34, .23, .42, cloth);
			lump(.096, .493, .056, .19, .21, .20, .36);
			box(.106, .556, .092, .23, .047, .185, cloth, -.21);
			limb([-.16, .43, -.05], [-.224, .28, .03], .10, cloth);
			limb([-.224, .29, .03], [-.20, .17, .14], .083);
			limb([.08, .385, -.03], [.22, .30, .12], .09, cloth);
			limb([.218, .30, .12], [.225, .21, .19], .078);
			break;
		}
		case 'M2': {
			for (const x of [-.17, .17]) {
				box(x, .055, .09, .16, .11, .21);
				limb([x, .075, .06], [x * .82, .24, -.02], .17, cloth);
			}
			lump(0, .277, -.02, .62, .44, .37, 0, cloth);
			lump(-.032, .467, .087, .24, .217, .22, -.18);
			lump(-.018, .421, .158, .18, .113, .13);
			for (const s of [-1, 1]) {
				limb([s * .223, .37, -.01], [s * .327, .245, .06], .155);
				limb([s * .327, .245, .06], [s * .248, .144, .18], .135);
			}
			break;
		}
		case 'M3': {
			lump(0, .124, -.04, .43, .254, .46, -.11, cloth);
			lump(.075, .132, .184, .22, .165, .19, -.23);
			for (const s of [-1, 1]) {
				limb([s * .12, .146, -.12], [s * .26, .228, -.11], .104);
				limb([s * .26, .228, -.11], [s * .328, .04, -.17], .093);
				limb([s * .138, .126, .105], [s * .27, .175, .19], .102);
				limb([s * .27, .175, .19], [s * .349, .035, .27], .085);
				box(s * .351, .031, .271, .11, .062, .12, flesh);
			}
			break;
		}
		case 'L1': {
			box(-.084, .053, .08, .13, .106, .19);
			box(.095, .053, .07, .13, .106, .19);
			limb([-.084, .07, .035], [-.069, .34, -.012], .12, cloth);
			limb([.095, .07, .03], [.069, .34, -.012], .12, cloth);
			part(sleeve, 0, .428, -.03, .28, .33, .24, cloth).rotateZ(Math.PI);
			for (const s of [-1, 1]) {
				limb([s * .091, .544, -.026], [s * .298, .61, .035], .124, cloth);
				limb([s * .298, .61, .035], [s * .361, .407, .129], .091);
				limb([s * .361, .438, .129], [s * .37, .314, .166], .096, flesh, spike);
			}
			const iron = material('rusted_metal', { side: T.FrontSide, tint: '#5c5244' });
			lantern = new T.Group();
			lantern.position.set(0, .59, .052);
			body.add(lantern);
			box(0, .021, 0, .36, .055, .245, iron, 0, lantern);
			box(0, .106, -.066, .21, .155, .05, iron, 0, lantern);
			part(sleeve, 0, .187, 0, .39, .081, .27, iron, 0, lantern);
			for (const s of [-1, 1]) {
				box(s * .138, .097, .061, .053, .16, .185, iron, 0, lantern);
				limb([s * .096, .214, 0], [s * .063, .301, 0], .046, iron, sleeve, lantern);
			}
			box(0, .302, 0, .157, .038, .047, iron, 0, lantern);
			break;
		}
		case 'L2': {
			lump(-.035, .253, -.04, .86, .525, .49, .13, cloth);
			lump(.15, .49, -.031, .68, .63, .46, .49, cloth);
			lump(.195, .721, .046, .24, .24, .25, .34);
			lump(-.27, .234, .174, .29, .389, .26, -.36);
			lump(.31, .229, .166, .30, .35, .28, .51);
			const knots = [[-.416, .11, .044], [-.293, .349, .23], [-.128, .615, .16], [.025, .756, .045],
				[.261, .814, .022], [.418, .615, .155], [.463, .327, .182], [.357, .105, .096]];
			for (let i = 0; i < knots.length - 1; i++) limb(knots[i], knots[i + 1], .058, cloth);
			limb(knots[1], [.235, .508, .25], .05, cloth);
			limb(knots[2], [.423, .307, .23], .05, cloth);
			limb(knots[5], [-.184, .196, .241], .05, cloth);
			const caughtFloat = [-.329, .61, .084];
			limb(knots[3], caughtFloat, .046, cloth);
			limb(caughtFloat, [-.381, .374, .114], .046, cloth);
			lump(...caughtFloat, .127, .097, .133, -.39, cloth);
			box(-.19, .059, .08, .31, .118, .28, cloth);
			box(.23, .054, .07, .25, .108, .30, cloth);
			body.scale.x = .91;
			break;
		}
		case 'L3': {
			lump(0, .415, -.04, .26, .56, .26, -.13, cloth);
			part(spike, .016, .724, .036, .233, .316, .207, flesh, -.09);
			lump(.021, .643, .067, .229, .212, .195, -.09);
			for (const s of [-1, 1]) {
				const drop = s < 0 ? 0 : .041;
				for (const [y, elbow, tip, w] of [
					[.59, [.29, .663, -.035], [.432, .858, .065], .12],
					[.464, [.438, .474, .017], [.481, .347, .115], .13],
					[.338, [.307, .262, .016], [.394, .113, .141], .12],
				]) {
					const bend = [elbow[0] * s, elbow[1] - drop, elbow[2]];
					limb([.071 * s, y - drop, -.035], bend, w);
					limb(bend, [tip[0] * s, tip[1] - drop, tip[2]], w, flesh, spike);
				}
				limb([s * .055, .229, -.06], [s * .115, .063, .049], .11, cloth);
				box(s * .123, .043, .088, .112, .086, .149);
			}
			body.scale.x = .87;
			break;
		}
		case 'L4': {
			lump(-.09, .21, -.072, .60, .295, .42, -.21, cloth);
			lump(-.218, .285, -.081, .32, .31, .37, .30);
			for (const [hip, knee, foot] of [
				[[-.25, .215, -.162], [-.38, .204, -.20], [-.43, .045, -.17]],
				[[-.214, .204, .055], [-.314, .146, .17], [-.29, .04, .23]],
				[[.095, .177, .06], [.251, .167, .166], [.33, .045, .24]],
			]) {
				limb(hip, knee, .14);
				limb(knee, foot, .116);
				box(foot[0], .036, foot[2], .12, .072, .16, flesh);
			}
			const neck = [[-.22, .294, -.10], [-.185, .535, -.11], [-.018, .712, -.024], [.217, .829, .087], [.34, .783, .137]];
			for (let i = 0; i < neck.length - 1; i++) limb(neck[i], neck[i + 1], .185 - i * .014);
			lump(.328, .81, .148, .30, .206, .23, -.36);
			box(.394, .755, .206, .17, .072, .17, flesh, -.43);
			part(spike, .278, .747, .143, .139, .182, .152, flesh, 2.76);
			break;
		}
		case 'W': {
			for (const s of [-1, 1]) {
				box(s * .178, .064, .086, .206, .128, .30);
				limb([s * .174, .085, .042], [s * .127, .423, -.024], .204, cloth);
			}
			part(sleeve, -.011, .354, -.039, .717, .419, .359, cloth, -.035);
			part(sleeve, -.009, .608, -.026, .57, .353, .371, cloth).rotateZ(Math.PI);
			box(-.01, .748, -.01, .571, .142, .323, cloth, -.07);
			limb([-.225, .71, -.012], [-.386, .47, .063], .193, cloth);
			limb([-.386, .478, .063], [-.393, .298, .155], .169, cloth);
			lump(-.397, .28, .176, .157, .156, .149, -.10);
			limb([.206, .707, -.018], [.382, .628, .072], .219, cloth);
			limb([.381, .63, .072], [.367, .478, .206], .204, cloth);
			lump(.37, .445, .224, .196, .184, .166, .18);
			lump(-.019, .806, .097, .268, .258, .274, -.10);
			const brim = new T.CylinderGeometry(.5, .5, 1, 8);
			part(brim, -.04, .89, .054, .497, .061, .399, cloth, -.089).rotateX(.16);
			part(sleeve, -.064, .937, .031, .323, .104, .283, cloth, -.089);
			body.scale.y = .981;
			break;
		}
	}

	// A shared floor pivot lets the host place every symbol without knowing its proportions.
	const bounds = new T.Box3().setFromObject(body, true);
	const center = bounds.getCenter(new T.Vector3());
	body.position.set(-center.x, -bounds.min.y, -center.z);
	function pose(t) {
		const beat = t * (.0015 + order * .00007);
		sway.rotation.y = Math.sin(beat * .67) * .039;
		sway.scale.y = 1 + Math.sin(beat) * .011;
		if (lantern) lantern.rotation.z = Math.sin(beat * .83) * .047;
	}
	return { object, pose, triangles };
}
