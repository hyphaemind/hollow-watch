import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { investigatorMaterial } from './world-wool.mjs';

const INVESTIGATOR_DEPTH = 3;
const ambient = new T.Color('#425563');
const baseEdge = new T.Color('#8bbdc8');
const bossEdge = new T.Color('#d49965');
const wool = [1, .8, .023], leather = [0, .66, .029], metal = [0, .24, .23];

// Camera-local normals: +X faces the rooms, +Z faces the viewer. The broad fill
// keeps the back of the coat whole while only grazing surfaces catch the warm key.
export function investigatorLight(x, y, z) {
	return {
		fill: .75 + .17 * Math.max(0, .32 * y + .95 * z),
		key: Math.max(0, .87 * x + .40 * y - .29 * z) ** 2,
		rim: Math.max(0, .97 * x + .24 * y) ** 3 * (1 - Math.abs(z)) ** 2,
	};
}

export function investigator(f) {
	const distance = INVESTIGATOR_DEPTH;
	const [left, top, right, bottom] = f.spec.hero.bbox;
	const origin = f.cast([left, top], distance);
	const w = f.cast([right, top], distance).distanceTo(origin);
	const h = f.cast([left, bottom], distance).distanceTo(origin);
	const point = (x, y, z = 0) => new T.Vector3(w * x, -h * y, z);
	const rig = new T.Group(), body = new T.Group(), arm = new T.Group();
	rig.name = 'Investigator';
	body.name = 'Investigator body';
	arm.name = 'Investigator shoulder';
	body.position.copy(origin);
	body.quaternion.copy(f.camera.quaternion);
	rig.add(body);

	let parts = [], huntColors = [];
	const meshes = [];
	const add = (shape, ink, edgeInk, finish = wool) => {
		const geometry = shape.index ? shape.toNonIndexed() : shape;
		const c = new T.Color(ink), edge = new T.Color(edgeInk ?? ink), color = [];
		const { position, normal } = geometry.attributes;
		const uv = [], surface = [];
		const base = new T.Color(), hunt = new T.Color();
		for (let i = 0; i < normal.count; i++) {
			const nx = normal.getX(i), ny = normal.getY(i), nz = normal.getZ(i);
			const { fill, key, rim } = investigatorLight(nx, ny, nz);
			const shade = fill * (.80 + .27 * Math.max(0, -.46 * nx + .32 * ny + .82 * nz));
			base.copy(c).multiplyScalar(shade * .67).lerp(ambient, .026).lerp(edge, .72 * key).lerp(baseEdge, .65 * rim).lerp(baseEdge, .48 * Math.max(0, -.89 * nx + .42 * ny) ** 5);
			hunt.copy(c).multiplyScalar(shade * .92).lerp(ambient, .027).lerp(edge, .43 * key).lerp(bossEdge, .25 * rim);
			color.push(base.r, base.g, base.b);
			huntColors.push(hunt.r, hunt.g, hunt.b);
			// Object-space wrap; a touch of depth keeps side-on fabric from smearing.
			uv.push((position.getX(i) + .38 * position.getZ(i)) * 2.6, position.getY(i) * 2.6);
			surface.push(...finish);
		}
		geometry.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
		geometry.setAttribute('finish', new T.Float32BufferAttribute(surface, 3));
		geometry.setAttribute('color', new T.Float32BufferAttribute(color, 3));
		parts.push(geometry);
	};
	const ellipsoid = (x, y, z, sx, sy, depth, ink, rim, tilt = 0, finish = wool) => {
		add(new T.SphereGeometry(.5, 20, 12).scale(sx * w, sy * h, depth).rotateZ(tilt).translate(...point(x, y, z)), ink, rim, finish);
	};
	const loft = (rings, ink, rim, finish = wool, count = 32) => {
		const positions = [], indices = [];
		for (const [x, y, z, rx, rz, bend = 0, fold = 0] of rings) for (let i = 0; i < count; i++) {
			const angle = 2 * Math.PI * i / count;
			const pleat = 1 + fold * Math.sin(5 * angle + .7 + y * 3);
			positions.push(...point(x + rx * Math.cos(angle) * pleat, y + bend * Math.cos(angle) ** 2, z + rz * Math.sin(angle) * pleat));
		}
		for (let j = 0; j + 1 < rings.length; j++) for (let i = 0; i < count; i++) {
			const a = j * count + i, b = j * count + (i + 1) % count;
			indices.push(a, b, a + count, b, b + count, a + count);
		}
		const geo = new T.BufferGeometry();
		geo.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
		geo.setIndex(indices);
		geo.computeVertexNormals();
		add(geo, ink, rim, finish);
	};
	const face = (polygon, ink, rim, finish) => {
		const geo = new T.BufferGeometry();
		geo.setAttribute('position', new T.Float32BufferAttribute(polygon.flatMap(p => point(...p).toArray()), 3));
		geo.setIndex(T.ShapeUtils.triangulateShape(polygon.map(([x, y]) => new T.Vector2(x, -y)), []).flat());
		geo.computeVertexNormals();
		add(geo, ink, rim, finish);
	};
	const bar = (from, to, wide, narrow, ink, rim, finish, sides = 16, flatten = 1) => {
		const a = point(...from), b = point(...to), d = b.clone().sub(a);
		const q = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.clone().normalize());
		add(new T.CylinderGeometry(narrow, wide, d.length(), sides).scale(1, 1, flatten).applyQuaternion(q)
			.translate(...a.lerp(b, .5)), ink, rim, finish);
	};
	const bronze = '#926642', canvas = '#26343d', slate = '#303839';
	const material = investigatorMaterial();
	const finish = name => {
		const object = new T.Mesh(mergeGeometries(parts), material);
		object.name = name;
		const attribute = object.geometry.attributes.color.setUsage(T.DynamicDrawUsage);
		meshes.push({ attribute, base: attribute.array.slice(), hunt: new Float32Array(huntColors) });
		parts = [];
		huntColors = [];
		return object;
	};
	// Tailored wool: a raised storm flap, popped collar/lapels, folded skirt and vent.
	loft([[.36,.34,0,.10,.063], [.35,.417,-.01,.202,.127], [.33,.488,-.009,.263,.158,0,.039],
		[.327,.591,-.018,.227,.147,0,.105], [.329,.712,-.02,.175,.116,0,.045],
		[.314,.815,-.018,.205,.147,0,.21], [.287,1.018,-.019,.258,.148,.024,.27]], '#202a34', '#735845');
	ellipsoid(.146,.625,.008,.155,.386,.183, '#202b36', '#594c3c', -.10);
	loft([[.352,.353,-.002,.119,.080,.022], [.353,.419,.006,.162,.116,-.007],
		[.343,.472,.012,.182,.128]], slate, bronze);
	face([[.159,.461,.105],[.355,.446,.147],[.543,.454,.101],[.497,.51,.122],
		[.371,.548,.158],[.208,.519,.123]], '#394148', '#705941');
	face([[.200,.508,.130],[.370,.541,.163],[.479,.510,.130],[.470,.520,.126],
		[.371,.553,.162],[.224,.527,.141]], '#242a31', '#644e3c');
	face([[.228,.384,.080],[.347,.424,.141],[.43,.390,.112],[.513,.424,.104],
		[.376,.498,.164],[.309,.482,.156]], '#313a40', '#865b3a');
	face([[.447,.387,.086],[.515,.418,.105],[.54,.494,.099],[.475,.467,.131],
		[.457,.505,.142],[.413,.458,.151]], '#393836', '#99704b');
	loft([[.329,.696,-.02,.183,.125], [.329,.737,-.02,.184,.128]], '#211f23', '#7b5d40', leather);
	face([[.283,.71,.115],[.36,.707,.126],[.38,.722,.126],[.301,.731,.116]], '#4d4034', bronze, leather);
	face([[.34,.706,.128],[.385,.704,.126],[.39,.728,.123],[.349,.732,.129]], '#625244', bronze, metal);
	face([[.350,.711,.131],[.378,.71,.130],[.38,.722,.128],[.355,.725,.132]], '#252321', bronze, leather);
	face([[.304,.750,.114],[.322,.750,.122],[.307,.841,.162],[.278,.976,.165],[.252,1.015,.146],
		[.269,.922,.164],[.288,.836,.164]], '#141e28', '#43372e');
	// Pinched crown, contrasting grosgrain band and dipped brim over a turned head.
	ellipsoid(.35,.274,.004,.212,.233,.189, '#272728', '#6c5142', -.16, leather);
	ellipsoid(.425,.288,.053,.037,.067,.045, '#3d302c', '#75533c', -.12, leather);
	loft([[.331,.066,-.014,0,0], [.331,.070,-.014,.087,.065,-.021], [.342,.104,-.01,.117,.092,-.012,.06],
		[.347,.186,-.007,.142,.109]], '#242931', '#846244');
	loft([[.346,.162,-.007,.138,.104], [.347,.205,-.007,.151,.113]], '#3d3028', '#a8794e', leather);
	loft([[.347,.184,-.007,.148,.112], [.347,.197,-.007,.150,.114]], '#292524', '#8a6647', leather);
	loft([[.347,.193,-.007,.145,.111], [.349,.198,-.003,.232,.153,.020],
		[.349,.215,-.003,.225,.151,.021], [.346,.221,-.006,.141,.107]], '#282c32', '#a57a54');
	face([[.413,.172,.100],[.450,.178,.085],[.447,.195,.087],[.411,.193,.103]], '#4d3b2d', '#a8794e', leather);
	face([[.18,.436,.131],[.218,.418,.134],[.492,.655,.136],[.466,.69,.135]], '#492e22', bronze, leather);
	bar([.192,.439,.135],[.47,.683,.142], .002, .002, '#bc925d',bronze,metal);
	for (const y of [.558,.584]) bar([.341,y,.172],[.404,y-.014,.172],.004,.004,'#bf904c',bronze,metal);
	loft([[.349,.199,-.003,.233,.154,.020],[.349,.203,-.003,.233,.154,.020]], '#796044', '#dfb06d', leather);
	body.add(finish('Coat and fedora'));

	// A beveled silhouette prop, black leather glove, and heavy turned-up cuff.
	const [mx, my] = f.spec.hero.muzzle_idle;
	const x = (mx - left) / (right - left), y = (my - top) / (bottom - top);
	const pivot = point(.505, .462, -.037);
	ellipsoid(.524,.472,-.025,.168,.171,.166, canvas, bronze, .42);
	bar([.49,.47,-.044], [.641,.473,-.057], h * .083, h * .061, canvas, bronze);
	bar([.641,.473,-.057], [x-.154,y+.075,-.039], h * .066, h * .043, canvas, bronze);
	bar([x-.198,y+.090,-.044], [x-.145,y+.071,-.038], h * .050, h * .047, '#343e46', bronze);
	bar([x-.166,y+.110,-.031], [x-.127,y+.035,-.035], h * .033, h * .035, '#43302b', bronze, leather);
	ellipsoid(x-.125,y+.065,-.008,.119,.090,.082, '#24262a', '#705842', .29, leather);
	bar([x-.11,y+.05,.027], [x-.073,y+.045,.021], h * .012, h * .012, '#382e2a', bronze, leather);
	bar([x-.189,y+.008,-.040], [x-.067,y+.008,-.040], h * .039, h * .034, '#46484d', '#9e7954', metal, 8, .8);
	bar([x-.083,y-.004,-.039], [x,y,-.039], h * .025, h * .023, '#47494a', '#ab835e', metal, 8, .72);
	face([[x-.173,y-.020,-.008],[x-.056,y-.019,-.011],[x-.014,y-.015,-.015],
		[x-.065,y-.007,-.010],[x-.174,y-.008,-.004]], '#66666a', '#94785e', metal);
	face([[x-.028,y-.021,-.029],[x-.012,y-.030,-.029],[x-.006,y-.019,-.027]], '#656264', bronze, metal);
	const sleeve = finish('Raised sleeve and sidearm');
	sleeve.position.copy(pivot).negate();
	arm.position.copy(pivot);
	arm.add(sleeve);
	body.add(arm);
	const muzzle = new T.Object3D();
	muzzle.position.copy(point(x, y, -.039)).sub(pivot);
	arm.add(muzzle);
	let boss = false;
	return { hero: rig, muzzle, animate({ breath, sway, aim, kick }, angle) {
		const slack = 1 - .62 * aim;
		body.position.copy(origin);
		body.position.y += breath * h * .006 * slack;
		body.scale.y = 1 + breath * .006 * slack;
		body.quaternion.copy(f.camera.quaternion);
		body.rotateZ(sway * .009 * slack);
		arm.position.copy(pivot);
		arm.position.x -= w * .025 * kick;
		arm.rotation.z = angle * aim + .10 * kick;
	}, lightForHunt(active) {
		if (active === boss) return;
		boss = active;
		for (const { attribute, base, hunt } of meshes) {
			attribute.array.set(active ? hunt : base);
			attribute.needsUpdate = true;
		}
	} };
}