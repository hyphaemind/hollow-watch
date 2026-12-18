import * as T from 'three';
import { atmosphereMap, harborSkyMap } from './world-textures.mjs';
import { lampFlicker, reflectionShimmer } from './world-motion.mjs';
import { harborRain } from './world-rain.mjs';

export function harborAtmosphere({ scene, f, lamps, groundY }) {
	const phone = f.mode === '9x16';
	const skyDepth = 75;
	const sky = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({
		map: harborSkyMap(f.mode) ?? atmosphereMap('sky', phone ? [.63, .125] : [.60, .047], f.camera.aspect),
		fog: false, toneMapped: false,
	}));
	sky.name = 'harbor_moon_sky';
	sky.position.copy(f.cast([.5, .5], skyDepth));
	sky.quaternion.copy(f.camera.quaternion);
	sky.scale.set(f.cast([0, .5], skyDepth).distanceTo(f.cast([1, .5], skyDepth)) * 1.02,
		f.cast([.5, 0], skyDepth).distanceTo(f.cast([.5, 1], skyDepth)) * 1.02, 1);
	sky.material.depthWrite = false;
	sky.renderOrder = -100;
	scene.add(sky);

	// A fixed-depth waterfront seen between the roofs. All sections of rigging and
	// breakwater are one color-buffered mesh, without lighting or shadows.
	const positions = [], colors = [];
	const facet = (points, color, depth) => {
		const ink = new T.Color(color);
		const indices = T.ShapeUtils.triangulateShape(points.map(p => new T.Vector2(...p)), []);
		for (const idx of indices.flat()) {
			positions.push(...f.cast(points[idx], depth).toArray());
			colors.push(ink.r, ink.g, ink.b);
		}
	};
	const span = (a, b, width, ink, depth) => {
		const x = (a[1] - b[1]) * f.camera.aspect ** -1, y = (b[0] - a[0]) * f.camera.aspect;
		const len = Math.hypot(x * f.camera.aspect, y);
		const dx = width * x / len, dy = width * y / len;
		facet([[a[0] - dx, a[1] - dy], [b[0] - dx, b[1] - dy], [b[0] + dx, b[1] + dy], [a[0] + dx, a[1] + dy]], ink, depth);
	};
	const horizon = phone ? .46 : .49;
	facet([[.64, horizon], [.79, horizon], [.79, horizon - .012], [.84, horizon - .012], [.84, horizon - .034],
		[.87, horizon - .057], [.90, horizon - .034], [.90, horizon - .019], [.97, horizon - .019],
		[.97, horizon - .041], [1.02, horizon - .053], [1.03, .8], [.64, .8]], '#1d323e', 50);
	const crane = (x, y, w, h, ink, depth) => {
		const bottom = y + h, mastTop = [x, y], tip = [x - w, y + h * .27];
		const foot = [x, bottom], elbow = [x, y + h * .32], back = [x + w * .30, y + h * .31];
		span(mastTop, foot, .0035, ink, depth);
		span(elbow, tip, .0026, ink, depth);
		span(elbow, back, .0037, ink, depth);
		span(mastTop, tip, .00105, ink, depth);
		span(mastTop, back, .001, ink, depth);
		span(tip, [tip[0], tip[1] + h * .52], .00085, ink, depth);
		for (let n = 0; n < 4; n++) {
			const t = n / 4;
			span([x - w * t, y + h * (.32 - .05 * t)], [x - w * (t + .18), y + h * (.32 - .27 * (t + .18))], .0008, ink, depth);
		}
	};
	crane(phone ? .70 : .948, phone ? .145 : .205, phone ? .19 : .092, phone ? .28 : .31, '#172835', 39);
	crane(phone ? .43 : 1.018, phone ? .150 : .30, phone ? .14 : .071, phone ? .28 : .23, '#263d48', 43);
	if (!phone) {
		facet([[.81,.57],[.86,.57],[.86,.535],[.902,.50],[.938,.535],[.938,.557],[1.03,.557],[1.03,.8],[.81,.8]], '#122632', 33);
		for (const [x, y] of [[.874,.551],[.890,.551],[.912,.551],[.928,.551],[.973,.568],[.991,.568]]) {
			facet([[x,y],[x+.004,y],[x+.004,y+.008],[x,y+.008]], '#91664a', 32.9);
		}
	}
	const rect = (x, y, w, h, ink, depth) => facet([[x,y],[x+w,y],[x+w,y+h],[x,y+h]], ink, depth);
	const iron = '#101921';
	const wire = (left, top, end, sag, depth) => {
		const at = t => [t, top + (end - top) * t + 4 * sag * t * (1 - t)];
		for (let i = 0; i < 40; i++) span(at(i / 40), at((i + 1) / 40), left, iron, depth);
		return at;
	};
	const line = wire(.0012, phone ? .065 : -.12, phone ? .105 : -.07, phone ? .072 : .192, 7.6);
	wire(.00065, phone ? .115 : -.16, phone ? .078 : -.01, phone ? .05 : .126, 7.9);
	for (const t of [.266,.309,.354,.407,.63,.681,.745,.802]) {
		const [x,y] = line(t);
		const length = (phone ? .017 : .032) * (1.1 + .36 * Math.sin(t * 76));
		const w = length * .62 / f.camera.aspect;
		facet([[x,y],[x+w,y],[x+w*.78,y+length],[x+w*.42,y+length*.71],[x-w*.21,y+length*.9]], t < .4 || t > .7 ? '#753622' : '#84613b',7.58);
	}
	if (!phone) {
		const depth = 3.35;
		const brass = '#b17a44';
		const rim = '#ffdf8a';
		const ironwork = '#100f16';
		const cx = .155;
		span([-.01,.205],[.199,.205],.006,ironwork,depth);
		span([-.01,.201],[.199,.201],.0016,brass,depth-.01);
		span([.009,.344],[.128,.205],.005,ironwork,depth);
		for (let i=0; i<46; i++) {
			const spiral = j => {
				const r = .054 * (1 - j / 53), a = j * .21;
				return [.126 + r * Math.cos(a) / f.camera.aspect, .259 + r * Math.sin(a)];
			};
			span(spiral(i),spiral(i+1),.003,ironwork,depth);
		}
		for (const side of [-1,1]) {
			span([cx,.205],[cx+side*.015,.284],.002,ironwork,depth);
			span([cx,.206],[cx+side*.015,.284],.0007,brass,depth-.01);
		}
		for (const [size,color,d] of [[.088,ironwork,3.35],[.082,brass,3.34],[.077,'#113438',3.33],[.068,rim,3.32],[.066,'#102027',3.31]]) {
			facet(Array.from({length:48},(_,i)=>[cx + Math.cos(i*Math.PI/24)*size/f.camera.aspect,.36+Math.sin(i*Math.PI/24)*size]),color,d);
		}
		span([cx,.327],[cx,.404],.004,rim,3.28);
		span([cx-.015,.345],[cx+.015,.345],.003,rim,3.28);
		for (const side of [-1,1]) {
			span([cx,.403],[cx+.019*side,.382],.003,rim,3.28);
			facet([[cx+.023*side,.37],[cx+.021*side,.391],[cx+.012*side,.377]],rim,3.27);
		}
		for (let i=0;i<20;i++) {
			const angle = i * Math.PI / 10;
			const x=cx+.043*Math.cos(angle), y=.36+.076*Math.sin(angle);
			rect(x-.0009,y-.0017,.0018,.0034,rim,3.26);
		}
		for (const x of [.872,.9,.945,.975,.998]) {
			rect(x,.446,.007,.074,iron,32);
			rect(x-.001,.445,.009,.004,'#42616a',31.9);
		}
		for (let i = 0; i < 86; i++) {
			const x = .86 + .148 * ((i * 37) % 89) / 89;
			const y = .59 + .114 * ((i * 31) % 87) / 87;
			rect(x,y,.002 + .014 * (i%5)/5,.0016, Math.abs(x-.925)<.007 ? '#bb7944' : '#284c59',31);
		}
		for (let i=0; i<8; i++) {
			const y=.314+i*.021;
			span([.941,y],[.955,y+.021],.001,iron,38);
			span([.955,y],[.941,y+.021],.001,iron,38);
		}
		rect(.94,.30,.002,.198,iron,38);
		rect(.955,.30,.002,.198,iron,38);
		rect(.935,.288,.026,.03,iron,37);
		for (const x of [.937,.944,.951]) rect(x,.292,.005,.011,'#ffbe73',36);
	}
	const harbor = new T.BufferGeometry();
	harbor.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
	harbor.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
	const silhouette = new T.Mesh(harbor, new T.MeshBasicMaterial({ vertexColors: true, side: T.DoubleSide, fog: false, toneMapped: false }));
	silhouette.name = 'harbor_cranes';
	scene.add(silhouette);

	const mist = (x, y, depth, size, opacity) => {
		const object = new T.Sprite(new T.SpriteMaterial({ map: atmosphereMap('mist'), color: '#547f88',
			fog: false, toneMapped: false, depthWrite: false, opacity }));
		object.position.copy(f.cast([x, y], depth));
		object.scale.set(...size, 1);
		object.name = 'harbor_mist';
		scene.add(object);
		return { object, rest: object.position.clone(), opacity };
	};
	const banks = [mist(phone ? .63 : .92, phone ? .19 : .46, 29, phone ? [17, 3.8] : [22, 3.4], .33),
		mist(.54, phone ? .72 : .80, 8.7, phone ? [7.4, .44] : [12, .48], .25)];
	const reflectionGeometry = new T.PlaneGeometry(1, 1);
	const right = new T.Vector3(1, 0, 0).applyQuaternion(f.camera.quaternion);
	const rain = harborRain(f);
	scene.add(rain.object);
	const practicals = lamps.map(light => {
		const halo = new T.Sprite(new T.SpriteMaterial({ map: atmosphereMap('halo'), color: '#ffb15e',
			blending: T.AdditiveBlending, fog: false, depthWrite: false, toneMapped: false }));
		halo.name = 'harbor_lamp_halo';
		halo.position.copy(light.position).lerp(f.camera.position, .018);
		halo.scale.setScalar(phone ? .81 : 1.35);
		const reflection = new T.Mesh(reflectionGeometry, new T.MeshBasicMaterial({ map: atmosphereMap('reflection'),
			color: '#f3be88', transparent: true, blending: T.AdditiveBlending, depthWrite: false, polygonOffset: true,
			polygonOffsetFactor: -1, polygonOffsetUnits: -1 }));
		reflection.name = 'harbor_wet_reflection';
		const toward = f.camera.position.clone().sub(light.position).setY(0).normalize();
		reflection.position.copy(light.position).addScaledVector(toward, phone ? 2.0 : 2.7).setY(groundY + .005);
		reflection.rotation.order = 'YXZ';
		reflection.rotation.set(-Math.PI / 2, Math.atan2(-toward.x, -toward.z), 0);
		reflection.scale.set(phone ? .77 : 1.40, phone ? 4.45 : 5.9, 1);
		scene.add(halo, reflection);
		return { light, halo, reflection, rest: reflection.position.clone(), width: reflection.scale.x, intensity: light.intensity };
	});

	return { pose(at, reduced, graded, grade) {
		const time = reduced ? 0 : at / 1000;
		rain.pose(at, reduced, graded);
		sky.material.color.set(graded ? '#bb859c' : grade === 'nightWatch' ? '#d996ff' : grade === 'descent' ? '#82ebbe' : '#ffffff');
		silhouette.material.color.set(graded ? '#bdabb3' : '#ffffff');
		for (const [i, { object, rest, opacity }] of banks.entries()) {
			object.position.copy(rest).addScaledVector(right, reduced ? 0 : Math.sin(time * (.17 + i * .09) + i) * (.8 + .45 * i));
			object.material.opacity = opacity * (graded ? 1.16 : grade ? 1.65 : 1.62);
			object.material.color.set(graded ? '#ad546c' : grade === 'nightWatch' ? '#a27ac1' : grade === 'descent' ? '#66ae8d' : '#58a5ac');
		}
		for (const [i, { light, halo, reflection, rest, width, intensity }] of practicals.entries()) {
			const flicker = lampFlicker(at, i, reduced);
			const shimmer = reflectionShimmer(at, i, reduced);
			const gain = flicker * (grade === 'nightWatch' ? .72 : grade === 'descent' ? .60 : 1);
			light.intensity = intensity * (graded ? .34 : 1) * gain;
			halo.material.opacity = (graded ? .25 : .79) * gain;
			reflection.position.copy(rest).addScaledVector(right, .037 * shimmer);
			reflection.scale.x = width * (1 + .067 * shimmer);
			reflection.material.opacity = (graded ? .48 : .97) * gain * (1 + .081 * shimmer);
		}
	} };
}