import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const INVESTIGATOR_DEPTH = 3;

export function investigator(f) {
	const distance = INVESTIGATOR_DEPTH;
	const [left, top, right, bottom] = f.spec.hero.bbox;
	const origin = f.cast([left, top], distance);
	const w = f.cast([right, top], distance).distanceTo(origin);
	const h = f.cast([left, bottom], distance).distanceTo(origin);
	const point = (x, y, z = 0) => new T.Vector3(w * x, -h * y, z);
	const rig = new T.Group(), body = new T.Group(), arm = new T.Group();
	rig.name = 'Investigator';
	body.position.copy(origin);
	body.quaternion.copy(f.camera.quaternion);
	rig.add(body);

	let parts = [];
	const add = (shape, ink, rim = null) => {
		const geometry = shape.index ? shape.toNonIndexed() : shape;
		const c = new T.Color(ink), edge = new T.Color(rim ?? ink), color = [];
		const normals = geometry.attributes.normal;
		for (let i = 0; i < normals.count; i++) {
			const exposure = Math.max(0, .83 * normals.getX(i) + .44 * normals.getY(i) - .12 * normals.getZ(i));
			color.push(c.r + (edge.r - c.r) * exposure ** 2, c.g + (edge.g - c.g) * exposure ** 2, c.b + (edge.b - c.b) * exposure ** 2);
		}
		geometry.deleteAttribute('uv');
		geometry.setAttribute('color', new T.Float32BufferAttribute(color, 3));
		parts.push(geometry);
	};
	const ellipsoid = (x, y, z, sx, sy, depth, ink, rim = null, tilt = 0) => {
		add(new T.SphereGeometry(.5, 12, 8).scale(sx * w, sy * h, depth).rotateZ(tilt).translate(...point(x, y, z)), ink, rim);
	};
	const loft = (rings, ink, rim, count = 14) => {
		const positions = [], indices = [];
		for (const [x, y, z, rx, rz, bend = 0] of rings) for (let i = 0; i < count; i++) {
			const angle = 2 * Math.PI * i / count;
			positions.push(...point(x + rx * Math.cos(angle), y + bend * Math.cos(angle) ** 2, z + rz * Math.sin(angle)));
		}
		for (let j = 0; j + 1 < rings.length; j++) for (let i = 0; i < count; i++) {
			const a = j * count + i, b = j * count + (i + 1) % count;
			indices.push(a, b, a + count, b, b + count, a + count);
		}
		const geo = new T.BufferGeometry();
		geo.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
		geo.setIndex(indices);
		geo.computeVertexNormals();
		add(geo, ink, rim);
	};
	const face = (polygon, ink) => {
		const geo = new T.BufferGeometry();
		geo.setAttribute('position', new T.Float32BufferAttribute(polygon.flatMap(p => point(...p).toArray()), 3));
		geo.setIndex(T.ShapeUtils.triangulateShape(polygon.map(([x, y]) => new T.Vector2(x, -y)), []).flat());
		geo.computeVertexNormals();
		add(geo, ink);
	};
	const bar = (from, to, wide, narrow, ink, rim) => {
		const a = point(...from), b = point(...to), d = b.clone().sub(a);
		const q = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.clone().normalize());
		add(new T.CylinderGeometry(narrow, wide, d.length(), 8).applyQuaternion(q).translate(...a.lerp(b, .5)), ink, rim);
	};
	const bronze = '#9a7350', canvas = '#263a43', slate = '#3b4b4a';
	const material = new T.MeshLambertMaterial({ vertexColors: true, emissive: '#10191d', side: T.DoubleSide });
	const finish = name => {
		const object = new T.Mesh(mergeGeometries(parts), material);
		object.name = name;
		parts = [];
		return object;
	};
	// Tailored long coat: structured shoulders, narrowed belt, heavy skirt and a rear vent.
	loft([[.36,.36,0,.11,.067], [.35,.43,-.01,.23,.125], [.34,.49,-.015,.255,.155],
		[.34,.61,-.02,.20,.137], [.34,.72,-.02,.183,.119], [.317,.86,-.018,.218,.138], [.294,1.01,-.023,.27,.139]], '#24343a', '#6c5942');
	ellipsoid(.152,.62,.007,.165,.40,.17, '#1a2a33', '#546361', -.08);
	loft([[.35,.386,.006,.133,.085], [.35,.434,.008,.18,.116], [.35,.465,.014,.205,.122]], slate, bronze);
	loft([[.34,.710,-.010,.188,.119], [.34,.74,-.01,.191,.122]], '#17262b', '#655740');
	face([[.20,.493,.124],[.36,.57,.144],[.52,.48,.096],[.46,.535,.117],[.352,.596,.147],[.282,.559,.14]], '#344347');
	face([[.329,.745,.121],[.347,.745,.122],[.331,1.0,.12],[.305,1.024,.12]], '#15272e');
	face([[.309,.722,.123],[.373,.722,.123],[.379,.735,.124],[.309,.735,.127]], '#534a3b');
	// Fedora crown, contrasting grosgrain band and dipped brim over a turned head.
	ellipsoid(.35,.285,.012,.233,.245,.187, '#344143', '#ae8059', -.13);
	loft([[.325,.060,-.013,.033,.030], [.33,.076,-.013,.105,.074], [.337,.111,-.010,.129,.09],
		[.345,.205,-.007,.148,.108]], '#263338', '#846244');
	loft([[.343,.173,-.007,.142,.106], [.345,.205,-.007,.15,.111]], '#3c3229', '#b48b5f');
	loft([[.345,.195,-.006,.145,.103], [.346,.209,-.002,.224,.139,.013],
		[.346,.226,-.002,.219,.135,.014], [.345,.219,-.006,.142,.103]], '#303b3c', '#b38f5a');
	body.add(finish('Coat and fedora'));

	// Thin profile on a shoulder pivot: the revolver is only a silhouette prop.
	const [mx, my] = f.spec.hero.muzzle_idle;
	const x = (mx - left) / (right - left), y = (my - top) / (bottom - top);
	const pivot = point(.505, .462, -.037);
	bar([.49,.47,-.049], [.64,.457,-.058], h * .084, h * .069, canvas, bronze);
	bar([.64,.457,-.058], [x - .145,y + .075,-.04], h * .071, h * .042, canvas, bronze);
	ellipsoid(x - .133,y + .063,-.041,.120,.089,.082,'#302b25','#886a46', .19);
	const barrel = [[x-.193,y-.027,-.04],[x-.075,y-.03,-.04],[x-.073,y-.016,-.04],[x,y-.018,-.04],
		[x,y+.011,-.04],[x-.094,y+.023,-.04],[x-.106,y+.05,-.04],[x-.15,y+.065,-.04],
		[x-.185,y+.05,-.04],[x-.165,y+.018,-.04]];
	face(barrel, '#535c59');
	face([[x-.190,y-.031,-.037],[x,y-.021,-.037],[x,y-.013,-.037],[x-.188,y-.022,-.037]], '#ad9061');
	const sleeve = finish('Raised sleeve and sidearm');
	sleeve.position.copy(pivot).negate();
	arm.position.copy(pivot);
	arm.add(sleeve);
	body.add(arm);
	const muzzle = new T.Object3D();
	muzzle.position.copy(point(x, y, -.039)).sub(pivot);
	arm.add(muzzle);
	return { hero: rig, arm, muzzle };
}
