import * as T from 'three';
import { portraitHit, portraitTexture } from './boss-portrait.mjs';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { center, frame, project } from './layout.mjs';
import { baseApproach, baseLanding, baseSettle } from './timeline.mjs';
import { TILE, mapSurface, surface } from './materials.mjs';
import { apertureMap, atmosphereMap, harborCladding, harborSignMap } from './world-textures.mjs';
import { harborAtmosphere } from './world-atmosphere.mjs';
import { investigator } from './world-investigator.mjs';
import { investigatorMotion, muzzleCue, roomWake } from './world-motion.mjs';
import { apertureUV, roomBacks } from './world-rooms.mjs';
import { facadeDetail } from './facade-detail.mjs';
import { streetDressing } from './street-dressing.mjs';
import { buildingMass } from './building-mass.mjs';
import { KINDS, creature } from './creatures.mjs';
import { roomBank } from './harbor-lamps.mjs';
import { BOSS_BACKDROP, BOSS_BACKGROUND, BOSS_FRAME, BOSS_GLOW, BOSS_GRADE, BOSS_KEEP, BOSS_KEY, FIRING_LAMP, glowTexture, liveLights } from './boss-grade.mjs';

// One merged mesh per creature kind. Fifteen openings showing an unmerged figure
// would cost over two hundred draw calls; the figures are backlit silhouettes in a
// shallow room, so a single body with a whole-body idle reads the same at 45 px.
function creatureGeometries() {
	const material = () => new T.MeshStandardMaterial();
	return new Map(KINDS.map(kind => {
		const { object } = creature({ T, kind, material });
		object.updateMatrixWorld(true);
		const parts = [];
		object.traverse(node => {
			if (!node.isMesh) return;
			const geometry = node.geometry.clone().applyMatrix4(node.matrixWorld);
			for (const name of Object.keys(geometry.attributes)) {
				if (!['position', 'normal', 'uv'].includes(name)) geometry.deleteAttribute(name);
			}
			if (!geometry.getAttribute('uv')) {
				geometry.setAttribute('uv', new T.BufferAttribute(new Float32Array(geometry.getAttribute('position').count * 2), 2));
			}
			parts.push(geometry.toNonIndexed());
		});
		return [kind, mergeGeometries(parts)];
	}));
}

const flat = color => new T.MeshBasicMaterial({ color, side: T.DoubleSide });

const cube = new T.BoxGeometry(1, 1, 1);
const live = flat('#e8b767');
const marked = flat('#faf0ad');
const closed = flat('#516271');
const dim = flat('#566162');
const lampColor = new T.Color('#ff9d5c');
const printRest = new T.Color('#fff1d8');
const printImpact = new T.Color('#ff6047');
const clamp = n => Math.max(0, Math.min(1, n));

// The Base night: sky, fog colour and fog density. Boss Hunt swaps these and puts them back.
const NIGHT = '#16222e';
const NIGHT_FOG = .055;
// A room lamp's reach in Base. The room is 1.5 m deep; a longer reach spills onto the
// street and blows out the facade next to it, which is what the right wall was doing.
const ROOM_REACH = 2.6;

function mesh(points, indices, material) {
	const geo = new T.BufferGeometry();
	geo.setAttribute('position', new T.Float32BufferAttribute(points.flatMap(v => v.toArray()), 3));
	geo.setIndex(indices.flat());
	return new T.Mesh(geo, material);
}
const plate = (points, material) => mesh(points, [0, 1, 2, 0, 2, 3], material);
const vec2 = q => q.map(p => new T.Vector2(...p));
const resized = (q, size) => {
	const o = center(q);
	return q.map(p => p.map((v, i) => o[i] + (v - o[i]) * size));
};
const localSize = (f, x, y, w, h, d) => f.cast([x + w, y - h], d).sub(f.cast([x, y], d)).applyQuaternion(f.camera.quaternion.clone().invert());

// `bossGrade: false` keeps the pre-grade Boss Hunt look; only the harbor review page
// (boss-grade-review.html), which lights Boss Hunt itself, asks for it.
export function buildWorld(layout, mode, width, library = null, { bossGrade = true } = {}) {
	const f = frame(layout, mode, width);
	// The portable HTML never requests the external review library.
	const cladding = new Map();
	const clad = (role, side = T.FrontSide, tint = null) => {
		const key = `${role}|${side}|${tint}`;
		if (!cladding.has(key)) cladding.set(key, surface(library, role, { side, tint }) ?? harborCladding(role, { side, tint }));
		return cladding.get(key);
	};
	// Real-world tiling: the unwrap is in metres, so one facade never stretches.
	const dress = (object, role) => {
		mapSurface(object.geometry, TILE[role]);
		return object;
	};
	const scene = new T.Scene();
	// Step 2 lighting: cool night sky, warm rooms. The fog is blue-grey so the far end
	// of the street dissolves while the calibrated front facade stays readable.
	scene.background = new T.Color(NIGHT);
	scene.fog = new T.FogExp2(NIGHT, NIGHT_FOG);
	const street = new T.Group();
	scene.add(street);
	// The street is a real horizontal plane at one height, not screen quads cast at
	// independent depths. The old loop advanced screen-y and depth separately, which
	// is unconstrained by any ground, so the surface dipped to -1.48 m at 9 m out and
	// rose again to -0.51 m near the camera: a curved ramp that bulged in the middle.
	// Its height comes from the street doors, so the buildings actually meet it.
	const GROUND_Y = f.anchors.filter(a => a.row === 2)
		.reduce((sum, a) => sum + Math.min(...a.corners.map(c => c.y)), 0) / 5;
	const backZ = Math.min(...f.anchors.map(a => a.point.z)) - .2;
	const cobbles = clad('cobblestone', T.DoubleSide, library ? '#9aa3ab' : null);
	const walls = {};
	const halfWidth = 8.5;
	const nearZ = f.camera.position.z - .68;
	const cobbledStreet = dress(plate([
		new T.Vector3(-halfWidth, GROUND_Y, backZ), new T.Vector3(halfWidth, GROUND_Y, backZ),
		new T.Vector3(halfWidth, GROUND_Y, nearZ), new T.Vector3(-halfWidth, GROUND_Y, nearZ),
	], cobbles), 'cobblestone');
	cobbledStreet.renderOrder = -10;
	street.add(cobbledStreet);
	const floor = [cobbledStreet];
	const edges = clad('slate', T.DoubleSide);
	const inner = clad('plaster', T.DoubleSide, '#3a3a38');
	for (const [side, edge, frontEdge] of [['left', [1, 2], [0, 3]], ['right', [0, 3], [1, 2]]]) {
		const connect = [f.surface(side, f.walls[side][edge[0]]), f.surface('front', f.walls.front[frontEdge[0]]),
			f.surface('front', f.walls.front[frontEdge[1]]), f.surface(side, f.walls[side][edge[1]])];
		street.add(dress(plate(connect, inner), 'plaster'));
	}
	for (const [wall, box] of Object.entries(f.walls)) {
		const holes = f.anchors.filter(a => a.wall === wall).map(a => resized(a.opening, 1.025));
		const shape = vec2(box), cutouts = holes.map(vec2);
		const faces = T.ShapeUtils.triangulateShape(shape, cutouts);
		// The left building is plastered, the other two are brick: three businesses,
		// not one mirrored flat. The plaster albedo is far brighter than the brick,
		// so it is tinted down to sit in the same night rather than read as whitewash.
		const role = wall === 'left' ? 'plaster' : 'brick';
		walls[wall] = dress(mesh([shape, ...cutouts].flat().map(p => f.surface(wall, p.toArray())), faces,
			clad(role, T.DoubleSide, role === 'plaster' ? library ? '#5d6260' : '#93b0b5' : null)), role);
		street.add(walls[wall]);
		const trimY = f.spec.front.facade[1];
		if (wall === 'front') street.add(dress(plate([[box[0][0], trimY], [box[1][0], trimY], [box[1][0], trimY + .016], [box[0][0], trimY + .016]].map(p => f.surface(wall, p).lerp(f.camera.position, .003)), edges), 'slate'));
	}
	const signMap = !library && bossGrade ? harborSignMap() : null;
	if (signMap) {
		const [left, top, right] = f.spec.front.facade;
		const gap = f.spec.front.rows[0][0] - top;
		const aspect = f.camera.aspect;
		const height = gap * .48;
		const width = Math.min((right - left) * .64, height * 5 / aspect);
		const x = (left + right - width) / 2;
		const y = top + gap * .34;
		const corners = [[x, y], [x + width, y], [x + width, y + height], [x, y + height]];
		const sign = plate(corners.map(point => f.surface('front', point).lerp(f.camera.position, .011)),
			new T.MeshBasicMaterial({ map: signMap, side: T.DoubleSide, toneMapped: false }));
		sign.geometry.setAttribute('uv', new T.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2));
		sign.name = 'harbour_office_sign';
		street.add(sign);
	}
	// Real openings: the wall is already cut, so every cell gets a 0.30 m reveal, an
	// 0.08 m frame, a sill on the windows, and a 1.5 m room box behind it. The symbol
	// stands inside that room, not in front of the facade.
	const REVEAL = .30, FRAME = .08, ROOM = 1.5, SILL = .10, SYMBOL_BACK = .40;
	const away = new T.Vector3();
	// Metres along the camera ray, so a recess is a real depth and not a screen fraction.
	const push = (p, metres) => p.clone().addScaledVector(away.copy(p).sub(f.camera.position).normalize(), metres);
	const ring = (outerQuad, innerQuad, material) => {
		const points = [...outerQuad, ...innerQuad];
		const faces = [];
		for (let i = 0; i < 4; i++) {
			const j = (i + 1) % 4;
			faces.push([i, j, 4 + j], [i, 4 + j, 4 + i]);
		}
		return mesh(points, faces, material);
	};
	const tube = (nearQuad, farQuad, material) => {
		const points = [...nearQuad, ...farQuad];
		const faces = [];
		for (let i = 0; i < 4; i++) {
			const j = (i + 1) % 4;
			faces.push([i, 4 + i, 4 + j], [i, 4 + j, j]);
		}
		return mesh(points, faces, material);
	};
	// Static per-cell shell merged by role: fifteen cells times four pieces was 60 of
	// the scene's draw calls, and none of those pieces ever move.
	const shell = { clapboard: [], plaster: [], slate: [] };
	const firingJambs = [];
	const firingBacks = [[], []];
	const bodies = creatureGeometries();
	const creatureSkin = new T.MeshStandardMaterial({ color: '#312c26', roughness: .88 });
	const noBody = new T.MeshBasicMaterial({ visible: false });
	const shutter = role => new T.MeshBasicMaterial({ map: apertureMap(role), side: T.DoubleSide, toneMapped: false });
	const panelMaterials = library ? [closed, closed] : ['amber', 'sea', 'ember', 'oak', 'teak'].map(shutter);
	const huntPanels = bossGrade ? [shutter('boss-shutter'), shutter('boss-door')] : [];
	const backlights = !library && bossGrade ? roomBacks(f.anchors.map(a => resized(a.opening, 1.22)
		.map(p => push(f.surface(a.wall, p), .63)))) : null;
	if (backlights) scene.add(backlights.object);
	const cellMeshes = f.anchors.map(a => {
		const anchor = new T.Object3D();
		anchor.position.copy(a.point);
		anchor.name = a.id;
		scene.add(anchor);
		const face = q => q.map(p => f.surface(a.wall, p));
		const mouth = face(a.opening);
		const outer = face(resized(a.opening, 1.085));
		const casing = outer.map(p => push(p, -.105));
		shell.slate.push(tube(outer, casing).geometry);
		shell.clapboard.push(ring(casing, mouth.map(p => push(p, -.105))).geometry);
		const hood = face(resized(a.opening, 1.13));
		const crown = [hood[0], hood[1], outer[1], outer[0]];
		shell.slate.push(tube(crown, crown.map(p => push(p, -.17))).geometry);
		shell.slate.push(plate(crown.map(p => push(p, -.17))).geometry);
		// Frame: a raised surround on the wall face, standing proud of the masonry.
		const rim = dress(ring(outer.map(p => push(p, -FRAME * .5)), mouth.map(p => push(p, -FRAME * .5)), dim), 'slate');
		// Reveal: the thickness of the wall, visible as the opening turns away.
		shell.clapboard.push(tube(mouth, mouth.map(p => push(p, REVEAL))).geometry);
		// Room box: a shallow interior so a lit window reads as a room, not a hole.
		const roomNear = mouth.map(p => push(p, REVEAL));
		const roomFar = resized(a.opening, 1.35).map(p => push(f.surface(a.wall, p), REVEAL + ROOM));
		shell.plaster.push(tube(roomNear, roomFar).geometry);
		const backs = bossGrade ? firingBacks[a.column] ?? shell.plaster : shell.plaster;
		backs.push(plate(roomFar).geometry);
		if (bossGrade && a.column < 2) {
			// Inset the timber lining behind the mouth so the perspective shows its
			// sides and lintel, even at the stop camera's head-on view of the facade.
			const lining = face(resized(a.opening, .86)).map(p => push(p, REVEAL + .19));
			firingJambs.push(dress(tube(mouth.map(p => push(p, .05)), lining), 'clapboard').geometry);
		}
		street.add(rim);
		if (a.row !== 2) {
			// Windows get a sill; the street doors do not.
			const [bl, br] = [a.opening[3], a.opening[2]].map(p => f.surface(a.wall, p));
			const lip = [bl, br].map(p => push(p, -SILL));
			shell.slate.push(tube([bl, br, lip[1], lip[0]], [bl, br, lip[1], lip[0]].map(p => push(p, 0).setY(p.y - FRAME))).geometry);
		}
		// Lamp: a small mesh inside the room, the thing a PointLight will sit in.
		const lampAt = push(a.point, REVEAL + ROOM * .62);
		const lamp = new T.Mesh(cube, flat(lampColor));
		lamp.position.copy(lampAt);
		lamp.quaternion.copy(f.camera.quaternion);
		const unit = Math.min(a.corners[0].distanceTo(a.corners[1]), a.corners[1].distanceTo(a.corners[2])) * .42;
		lamp.scale.setScalar(unit * .30);
		// Shutter or door leaf, hung just inside the jamb rather than floating in front.
		const root = new T.Group();
		const quad = face(resized(a.opening, .985)).map(p => push(p, .02));
		root.position.copy(quad[a.row === 2 ? 0 : 1]);
		root.quaternion.copy(f.camera.quaternion);
		const inv = root.quaternion.clone().invert();
		const panelPoints = quad.map(p => p.clone().sub(root.position).applyQuaternion(inv));
		const finish = library ? 0 : a.row === 2 ? 3 + a.column % 2 : [1,0,2,1,0,2,1,0,2,1][a.column + a.row * 5];
		const panel = plate(panelPoints, panelMaterials[finish]);
	apertureUV(panel.geometry);
		root.add(panel);
		const edge = new T.Vector3();
		let doorWidth = 1;
		const setDoorWidth = width => {
			if (doorWidth === width) return;
			doorWidth = width;
			const positions = panel.geometry.attributes.position;
			// Foreshorten toward the actual jamb; rotating about camera-up can fling an oblique door across the street.
			for (const [hinge, moving] of [[0, 1], [3, 2]]) {
				edge.lerpVectors(panelPoints[hinge], panelPoints[moving], width);
				positions.setXYZ(moving, edge.x, edge.y, edge.z);
			}
			positions.needsUpdate = true;
		};
		// The symbol stands inside its room, behind the opening plane.
		const actor = new T.Mesh(bodies.get('M1'), creatureSkin);
		actor.quaternion.copy(f.camera.quaternion);
		actor.position.copy(push(a.point, SYMBOL_BACK));
		street.add(actor, root, lamp);
		return { a, anchor, rim, root, panel, finish, actor, lamp, lampAt, unit, setDoorWidth, base: actor.position.clone() };
	});
	let roomBounce;
	for (const [role, parts] of Object.entries(shell)) {
		if (!parts.length) continue;
		const tint = role === 'plaster' ? '#3a3a38' : null;
		const material = clad(role, T.DoubleSide, tint);
		const banks = role === 'plaster' && bossGrade ? [parts, ...firingBacks] : null;
		const geometry = mergeGeometries(banks ? banks.flat() : parts);
		const merged = dress(new T.Mesh(geometry, material), role);
		if (banks) {
			let start = 0;
			for (const [i, bank] of banks.entries()) {
				const count = bank.reduce((n, part) => n + part.index.count, 0);
				geometry.addGroup(start, count, i);
				start += count;
			}
			// The sconce and its falloff use each back wall's own 0..1 coordinates,
			// independent of the tiled plaster and its world-space grain.
			const uv = new Float32Array(geometry.attributes.position.count * 2);
			let offset = parts.reduce((n, part) => n + part.attributes.position.count * 2, 0);
			for (const back of firingBacks.flat()) {
				uv.set([0, 1, 1, 1, 1, 0, 0, 0], offset);
				offset += back.attributes.position.count * 2;
			}
			geometry.setAttribute('uv2', new T.BufferAttribute(uv, 2));
			const roomLight = apertureMap('boss-room');
			const bounce = firingBacks.map(() => {
				const back = material.clone();
				back.emissive.set('#fff0d9');
				back.emissiveMap = roomLight;
				back.emissiveIntensity = 0;
				return back;
			});
			roomBounce = { mesh: merged, material, bounce, active: [material, ...bounce], strength: .38 };
		}
		street.add(merged);
	}
	const huntJambs = firingJambs.length ? new T.Mesh(mergeGeometries(firingJambs), clad('clapboard', T.DoubleSide)) : null;
	if (huntJambs) {
		huntJambs.name = 'boss_room_jambs';
		huntJambs.visible = false;
		street.add(huntJambs);
	}
	// Authored volume and street props, built by their own modules against the same
	// frame. Both guarantee by test that nothing they add covers an opening or the HUD.
	const material = (role, { side = T.FrontSide, tint = null } = {}) => clad(role, side, tint);
	const detail = facadeDetail({ T, f, material });
	const dressing = streetDressing({ T, f, material });
	// Mass around the playfield: the layout only describes 6.5 m of building that stops
	// 7.5 m short of the camera, which is why the street read as empty and unreal.
	const massing = buildingMass({ T, f, material, groundY: GROUND_Y });
	for (const ob of massing.objects) street.add(ob);
	// The props were authored against the old curved pseudo-ground, so each one is
	// dropped onto the real plane instead of being left buried or floating.
	const lift = new T.Box3();
	for (const ob of dressing.objects) {
		lift.setFromObject(ob);
		ob.position.y += GROUND_Y - lift.min.y;
	}
	// The lantern head rides at street-lamp height above the real ground.
	for (const [i, spec] of dressing.lamps.entries()) {
		const post = dressing.objects[i];
		spec.position.y += post.position.y;
	}
	for (const ob of [...detail.objects, ...dressing.objects]) {
		// The host materials read vertex colour, so a piece without one renders black.
		if (!ob.geometry.getAttribute('color')) {
			const count = ob.geometry.getAttribute('position').count;
			ob.geometry.setAttribute('color', new T.BufferAttribute(new Float32Array(count * 3).fill(1), 3));
		}
		street.add(ob);
	}
	// B3.4 allows six live lamps plus the muzzle. Two of them are the street's own gas
	// lamps, which burn constantly, so the reassignable room pool is four.
	const streetLamps = dressing.lamps.map(spec => {
		const post = new T.PointLight(spec.color, library ? spec.intensity : mode === '9x16' ? 9.2 : 14, library ? spec.distance : 7.6, 1.9);
		post.position.copy(spec.position);
		scene.add(post);
		return post;
	});
	const atmosphere = !library && bossGrade ? harborAtmosphere({ scene, f, lamps: streetLamps, groundY: GROUND_Y }) : null;
	const lampPool = Array.from({ length: 4 }, () => {
		const light = new T.PointLight(lampColor.getHex(), 0, ROOM_REACH, 1.9);
		light.visible = false;
		scene.add(light);
		return light;
	});
	const { hero, animate, muzzle, lightForHunt } = investigator(f);
	const dome = new T.SphereGeometry(.5, 12, 8);
	// Moonlight is the key: high, behind and to the right, the only shadow caster.
	// Fill stays low so the rooms, not the sky, carry the warmth. The textured albedos
	// are far darker than the step 1 greys, so this is tuned against them, not the greybox.
	const moonInk = library ? '#a8c6e8' : '#75c8f9';
	const fillInk = library ? '#4d6f8f' : '#87afdf';
	const moon = new T.DirectionalLight(moonInk, library ? 3.4 : 1.66);
	moon.castShadow = true;
	const fill = new T.HemisphereLight(fillInk, library ? '#070b0d' : '#704333', library ? 1.1 : 1.04);
	const [moonLevel, fillLevel] = [moon.intensity, fill.intensity];
	scene.add(hero, moon, moon.target, fill);
	scene.updateMatrixWorld(true);
	// Fit the shadow camera to the built block, so its texels are not spent on empty street.
	const bounds = new T.Box3().setFromObject(street);
	const focus = bounds.getCenter(new T.Vector3());
	const span = bounds.getSize(new T.Vector3()).length();
	// Raking, not frontal: a steep key washes the facades flat and throws one hard
	// diagonal across the cobbles. Low and off to the right gives the normal maps
	// something to catch and pushes the cast shadow out of the playfield.
	// Raking but not grazing: at 0.55 elevation the key hit the left building square on
	// and blew it to flat white. Pulled round so it skims both facades instead.
	const sun = new T.Vector3(.72, .78, .34).normalize();
	moon.position.copy(focus).addScaledVector(sun, span * .62);
	moon.target.position.copy(focus);
	moon.shadow.mapSize.set(1024, 1024);
	const cam = moon.shadow.camera;
	cam.near = span * .05;
	cam.far = span * 1.3;
	const half = span * .32;
	Object.assign(cam, { left: -half, right: half, top: half, bottom: -half });
	cam.updateProjectionMatrix();
	moon.shadow.bias = -.0012;
	moon.shadow.normalBias = .02;
	// Soft enough that the cast edge reads as a building shadow, not a seam.
	moon.shadow.radius = 4;
	// No portable shadow caster moves. Cache the moon map until a new world is built.
	if (atmosphere) {
		moon.shadow.autoUpdate = false;
		moon.shadow.needsUpdate = true;
	}
	// Only the big masses cast: adding the frames and reveals to the shadow pass
	// doubled the draw calls for shadows nothing can see.
	for (const ob of street.children) {
		if (ob.isMesh) ob.receiveShadow = true;
	}
	for (const ob of Object.values(walls)) ob.castShadow = true;
	const heroSamples = () => {
		const samples = [];
		hero.traverse(obj => {
			if (!obj.isMesh) return;
			const source = obj.geometry.attributes.position;
			for (let i = 0; i < source.count; i++) samples.push(obj.localToWorld(new T.Vector3().fromBufferAttribute(source, i)));
		});
		return samples;
	};
	const stop = f.camera.position.clone();
	const muzzleGlow = new T.Sprite(new T.SpriteMaterial({ map: atmosphereMap('halo'), color: '#ffce88',
		blending: T.AdditiveBlending, depthWrite: false, fog: false, opacity: 0 }));
	muzzleGlow.name = 'recorded_muzzle_cue';
	muzzleGlow.scale.setScalar(mode === '9x16' ? .092 : .13);
	scene.add(muzzleGlow);
	const motionAxis = new T.Vector3(0, 0, 1).applyQuaternion(f.camera.quaternion);
	const breach = new T.Group();
	breach.visible = false;
	scene.add(breach);
	const mount = cellMeshes.find(({ a }) => a.column === 2 && a.row === 1);
	const hole = mount.a.point;
	const print = bossGrade ? portraitTexture() : null;
	const bossPlate = new T.MeshLambertMaterial(print ? { map: print, emissiveMap: print, emissive: printRest } : { color: '#975654' });
	let core, poseProxy;
	if (bossGrade) {
		// Fill this unused opening only during the hunt, in the surrounding brick.
		// The print now has a wall behind it, not a bright unlit shutter or a void.
		const panel = plate(mount.a.corners, walls.front.material);
		panel.name = 'boss_portrait_wall';
		panel.geometry.computeVertexNormals();
		breach.add(dress(panel, 'brick'));
		core = new T.Mesh(new T.PlaneGeometry(BOSS_FRAME.width, BOSS_FRAME.height), bossPlate);
		core.name = 'boss_portrait';
		core.quaternion.copy(f.camera.quaternion); // parallel to the front wall
		core.position.copy(hole).addScaledVector(motionAxis, BOSS_FRAME.depth);
		breach.add(core);
	} else {
		// The historical harbor review fixture still poses its original breach proxy.
		const bossBackground = flat('#241923');
		const centreX = center(f.anchors.find(a => a.column === 2 && a.row === 1).opening)[0];
		const front = f.spec.front.facade;
		const baseY = front[1] + (front[3] - front[1]) * .53;
		const depth = 6;
		const block = (x, y, w, h, material, geometry = cube) => {
			const obj = new T.Mesh(geometry, material);
			const size = localSize(f, x, y, w, h, depth);
			obj.scale.set(size.x, size.y, .3);
			obj.position.copy(f.cast([x, y], depth));
			obj.quaternion.copy(f.camera.quaternion);
			breach.add(obj);
			return obj;
		};
		const widthOnScreen = (front[2] - front[0]) * .24;
		const heightOnScreen = (front[3] - front[1]) * .70;
		core = block(centreX, baseY, widthOnScreen * 1.65, heightOnScreen, bossPlate, dome);
		const coreY = core.position.y;
		const coreHeight = core.scale.y;
		const debris = [2, 3, 4].map(c => {
			const [x, y] = center(f.anchors.find(a => a.column === c && a.row === 1).opening);
			const obj = block(x, y, widthOnScreen * .46, heightOnScreen * .21, bossBackground);
			return { obj, x: obj.position.x, y: obj.position.y };
		});
		poseProxy = (boss, hp, push) => {
			core.scale.z = (.25 + boss.tier * .13) * Math.max(.1, push);
			core.scale.y = coreHeight * (.55 + push * .45) * (hp === 0 ? .62 : 1);
			core.position.y = coreY - (1 - push) * .6 - (hp === 0 ? .28 : 0);
			for (const [i, { obj, x, y }] of debris.entries()) {
				obj.position.x = x + push * (i + 1) * .08;
				obj.position.y = y - push * (i + 1) * .32;
				obj.quaternion.copy(f.camera.quaternion);
				obj.rotateZ(push * (i + 1) * .27);
			}
		};
	}
	const glowSprite = new T.Sprite(new T.SpriteMaterial({
		map: glowTexture(), color: '#ffffff', blending: T.AdditiveBlending, transparent: true, depthWrite: false,
	}));
	glowSprite.name = 'boss_glow';
	if (bossGrade) {
		glowSprite.position.copy(core.position).addScaledVector(motionAxis, .002);
		glowSprite.scale.set(BOSS_GLOW.width, BOSS_GLOW.height, 1);
		breach.add(glowSprite);
	}
	const bossKey = new T.PointLight(BOSS_KEY.color, 0, BOSS_KEY.range[mode], BOSS_KEY.decay);
	bossKey.name = 'boss_key';
	bossKey.position.copy(hole).addScaledVector(motionAxis, BOSS_KEY.offset);
	bossKey.visible = false;
	if (bossGrade) scene.add(bossKey);
	// Firing-zone lamps (reels 1 and 2): a ray from the stop camera through the middle
	// opening of the column finds the first surface behind it, and the lamp hangs at
	// FIRING_LAMP.depth of that distance, so it lights the room and not a wall's back face.
	// Ignore fittings: the probe is for the back wall, not the aperture trim.
	const moving = new Set([huntJambs, ...cellMeshes.flatMap(c => [c.actor, c.root, c.lamp, c.rim])]);
	const probe = new T.Raycaster();
	// Cast against the Boss Hunt layout: the warehouse backdrop stands where Boss Hunt puts
	// it (BOSS_BACKDROP), so the column 1 lamp hangs in its room, not in the reveal. The
	// culling sphere is taken at rest first, so Base keeps the bounds it always had.
	massing.backdrop.mesh.geometry.computeBoundingSphere();
	if (bossGrade) massing.backdrop.setPush(BOSS_BACKDROP.push);
	const firing = [0, 1].map(column => {
		const { a } = cellMeshes.find(m => m.a.column === column && m.a.row === 1);
		const facade = a.point.distanceTo(stop);
		const dir = a.point.clone().sub(stop).normalize();
		probe.set(stop, dir);
		const hit = probe.intersectObjects(street.children.filter(ob => !moving.has(ob)), true)
			.find(h => h.distance > facade + .05);
		const depth = hit ? hit.distance - facade : .6;
		return { column, depth, hit: hit?.object.name || hit?.object.type || null,
			at: a.point.clone().addScaledVector(dir, depth * FIRING_LAMP.depth) };
	});
	massing.backdrop.setPush(0);
	const grade = { active: false, key: 0, firing: firing.map(({ column, depth, hit }) =>
		({ column, depth: Number(depth.toFixed(2)), lampDepth: Number((depth * FIRING_LAMP.depth).toFixed(2)), hit })),
	keyDistance: Number(bossKey.position.distanceTo(stop).toFixed(2)), facadeDistance: Number(hole.distanceTo(stop).toFixed(2)) };
	function pose(state, at, reduced) {
		const progress = d => Math.max(0, Math.min(1, (at - state.since) / d));
		const advance = state.phase === 'advance' ? (1 - progress(state.beatMs ?? baseApproach.first)) ** 3 : 0;
		const anticipation = state.phase === 'anticipate' ? Math.sin(progress(state.beatMs ?? baseApproach.anticipation) * Math.PI) : 0;
		const boss = state.boss;
		const graded = bossGrade && Boolean(boss);
		lightForHunt(graded);
		const push = state.phase === 'boss-breach' && !reduced ? 1 - (1 - progress(BOSS_KEY.ramp)) ** 3 : 1;
		breach.visible = Boolean(boss);
		scene.background.set(boss ? bossGrade ? BOSS_BACKGROUND : '#2b1a24' : NIGHT);
		if (boss) {
			const hp = boss.hp / boss.maxHp;
			if (poseProxy) {
				bossPlate.color.set(hp === 0 ? '#4b333d' : hp < .35 ? '#b3423d' : hp < .70 ? '#954753' : ['#975654', '#a46646', '#864f71'][boss.tier - 1]);
				poseProxy(boss, hp, push);
			}
		}
		const drift = reduced ? 0 : advance * (state.approachDistance ?? 1.65) - anticipation * .22;
		f.camera.position.copy(stop).addScaledVector(motionAxis, drift);
		if (!reduced) f.camera.position.y += Math.sin(advance * 28) * .023 * advance;
		f.camera.updateMatrixWorld(true);
		hero.position.copy(f.camera.position).sub(stop);
		for (const [i, cell] of cellMeshes.entries()) {
			const { a, actor, rim, root, panel, lamp, unit, base } = cell;
			const start = state.landed[a.column];
			const symbol = state.grid?.[a.column]?.[a.row];
			const settled = state.phase === 'settled';
			const selected = (settled || state.winners?.size ? state.winners : state.hits).has(i);
			const winFocus = state.phase === 'tier' && state.winners?.size && !selected && !graded;
			const closing = settled && !selected;
			const cue = state.phase === 'anticipate' && state.scatter.has(i);
			const baseBeat = state.base !== false && !boss;
			const landed = start != null && at >= start;
			const age = landed ? at - start : 0;
			const fade = clamp(age / (baseBeat ? baseLanding.open : 145));
			const closeAge = closing ? reduced ? Infinity : at - state.closeAt : 0;
			const closeT = baseBeat ? clamp((closeAge - baseSettle.dim) / (baseSettle.closed - baseSettle.dim)) : clamp(closeAge / 145);
			const firingCell = a.column < 2;
			const reveal = !landed || (graded && !firingCell) ? 0 : (reduced ? 1 : 1 - (1 - fade) ** 2) * (1 - closeT ** 2);
			const emerge = !landed ? 0 : !baseBeat || reduced ? 1 : clamp((age - baseLanding.emerge) / (baseLanding.ready - baseLanding.emerge));
			backlights?.setLevel(i, .14 + .86 * roomWake(start, at, reduced) * (1 - closeT ** 2) * (winFocus ? .52 : 1));
			root.scale.y = a.row === 2 ? 1 : Math.max(.001, 1 - reveal);
			if (a.row === 2) cell.setDoorWidth(Math.cos(reveal * Math.PI / 2));
			root.visible = (graded ? cell !== mount : !boss || firingCell) && (a.row === 2 ? reveal < .99 : reveal < .999);
			panel.material = graded ? huntPanels[Number(a.row === 2)] : panelMaterials[cell.finish];
			actor.visible = Boolean(symbol && reveal > .35 && emerge > 0);
			// Each kind is one merged body, so landing a symbol swaps geometry rather
			// than building a figure, and the draw call count stays flat.
			const geometry = bodies.get(symbol);
			actor.material = geometry ? creatureSkin : noBody;
			if (actor.visible && geometry && actor.geometry !== geometry) actor.geometry = geometry;
			const collapse = state.hitTimes.get(i);
			const recoil = collapse == null ? (boss && selected ? 1 : 0) : reduced ? 1 : Math.max(0, Math.min(1, (at - collapse) / 120));
			const arrival = (1 - (1 - emerge) ** 2) * (baseBeat ? 1 - closeT : 1);
			actor.scale.setScalar(unit * (1 - .29 * recoil) * (.58 + .42 * arrival));
			actor.position.copy(base).addScaledVector(motionAxis, -.5 * (1 - arrival));
			actor.rotation.y = f.camera.rotation.y + (reduced ? 0 : .34 + (1 - reveal) * .75);
			lamp.visible = baseBeat;
			if (baseBeat) {
				// Only the small lamp inset dips, never the whole frame or symbol.
				const lit = landed && (reduced || age >= baseLanding.open);
				const ignitionDip = !reduced && (age >= 177 && age < 196 || age >= 207 && age < 226);
				const dimming = 1 - (1 - baseSettle.lamp) * clamp(closeAge / baseSettle.dim);
				const level = lit ? (ignitionDip ? .72 : 1) * dimming : .16;
				lamp.material.color.copy(lampColor).multiplyScalar(level);
				// The portable room cards supply bounce without lighting every pixel with
				// four changing point lights. Keep the pool for the review and Boss Hunt.
				if (lit && !backlights) burning.push({ cell, level, start });
			}
			rim.material = graded ? edges : selected || cue ? marked : baseBeat ? dim : reveal > 0 && !closing ? live : dim;
		}
		const target = cellMeshes[state.target];
		// Hand the six pooled lights to the most recently lit rooms, so the live-light
		// count is bounded by the pool and older lamps fade out as newer reels land.
		burning.sort((p, q) => q.start - p.start);
		for (const [i, light] of lampPool.entries()) {
			const claim = burning[i];
			light.visible = Boolean(claim);
			light.distance = ROOM_REACH;
			light.color.copy(lampColor);
			if (!claim) {
				light.position.set(0, 0, 0);
				light.intensity = 0;
				continue;
			}
			light.position.copy(claim.cell.lampAt);
			light.intensity = claim.level * 1.5 * (1 - i / lampPool.length * .45);
		}
		burning.length = 0;
		// Boss Hunt grade, driven by the recorded round state: main.mjs sets state.boss from
		// the timeline's boss beats (boss-breach to boss-exit) and clears it at the result.
		if (backlights) backlights.object.visible = !graded;
		if (huntJambs) huntJambs.visible = graded;
		const mood = !graded && state.phase !== 'settled' ? state.feature?.kind : null;
		if (bossGrade) {
			// Keep one low real gas pool; the far lamp still has a flame, halo and
			// reflection. Both firing banks and the portrait key fit under six lights.
			for (const [i, light] of streetLamps.entries()) light.visible = !graded || i === 0;
			moon.intensity = moonLevel * (graded ? BOSS_KEEP : mood === 'descent' ? .58 : 1);
			fill.intensity = fillLevel * (graded ? BOSS_KEEP : mood ? 1.16 : 1);
			moon.color.set(mood === 'nightWatch' ? '#cf9bff' : mood === 'descent' ? '#71e1b2' : moonInk);
			fill.color.set(mood === 'nightWatch' ? '#ac7aca' : mood === 'descent' ? '#559b90' : fillInk);
			scene.fog.color.set(graded ? BOSS_GRADE.fog : mood === 'nightWatch' ? '#23223a' : mood === 'descent' ? '#122e2e' : NIGHT);
			scene.fog.density = graded ? BOSS_GRADE.density : mood ? NIGHT_FOG * 1.13 : NIGHT_FOG;
			// Reel 2's rooms: the backdrop steps back for Boss Hunt only, exact Base vertices otherwise.
			massing.backdrop.setPush(graded ? BOSS_BACKDROP.push : 0);
			roomBounce.mesh.material = roomBounce.material;
			for (const material of roomBounce.bounce) material.emissiveIntensity = 0;
		}
		atmosphere?.pose(at, reduced, graded, mood);
		let key = 0;
		if (graded) {
			// Only the firing zone (reels 1 and 2) relights after the breach. Pool lights 0
			// and 1 are free here (no Base room burns in Boss Hunt), so no light is added.
			for (let bank = 0; bank < 2; bank++) {
				const on = roomBank(state.landed.slice(0, 2), bank, at, reduced);
				const light = lampPool[bank];
				light.visible = Boolean(on && on.gain > 0);
				if (!light.visible) continue;
				roomBounce.mesh.material = roomBounce.active;
				roomBounce.bounce[bank].emissiveIntensity = roomBounce.strength * on.gain;
				light.position.copy(firing[on.col].at);
				if (mode === '9x16') light.color.set(FIRING_LAMP.portraitColor);
				light.distance = FIRING_LAMP.range;
				light.intensity = FIRING_LAMP.intensity * on.gain;
			}
			// The key ramps with the breach push and gutters once the tier is killed.
			key = push * (boss.hp === 0 ? BOSS_KEY.kill : 1);
			const hit = portraitHit(state, at, reduced);
			glowSprite.material.opacity = key * BOSS_GLOW.opacity;
			bossPlate.emissive.copy(printRest).lerp(printImpact, hit);
			bossPlate.emissiveIntensity = BOSS_GLOW.emissive + BOSS_GLOW.emissiveGain * key + BOSS_GLOW.hitGain * hit;
		}
		bossKey.visible = key > 0;
		bossKey.intensity = BOSS_KEY.intensity * key;
		grade.active = graded;
		grade.key = Number(key.toFixed(3));
		const motion = investigatorMotion(state, at, reduced);
		let angle = 0;
		if (motion.aim && (boss || target)) {
			const [x, y] = project(f.camera, boss ? core.position : target.base);
			angle = Math.max(.035, Math.min(.22, .055 + (f.spec.hero.muzzle_idle[1] - y) / Math.max(.1, x) * .32));
		}
		animate(motion, angle);
		const flash = muzzleCue(state, at, reduced);
		muzzleGlow.visible = flash > 0;
		if (muzzleGlow.visible) {
			muzzle.getWorldPosition(muzzleGlow.position);
			muzzleGlow.material.opacity = flash * .56;
		}
	}
const shared = new Set([live, marked, closed, dim, glowSprite.geometry, muzzleGlow.geometry]);
	const burning = [];
	function dispose() {
		print?.dispose();
		const seen = new Set([...(roomBounce?.bounce ?? []), ...huntPanels, ...panelMaterials.filter(m => m !== closed)]);
		seen.add(creatureSkin);
		seen.add(noBody);
		for (const material of seen) material.dispose();
		for (const geometry of bodies.values()) geometry.dispose();
		scene.traverse(({ geometry, material }) => {
			// A merged mesh can carry an array of materials, which is not disposable itself.
			for (const resource of [geometry, ...(Array.isArray(material) ? material : [material])]) {
				if (!resource || resource === cube || shared.has(resource) || seen.has(resource)) continue;
				if (bodies && [...bodies.values()].includes(resource)) continue;
				seen.add(resource);
				if (typeof resource.dispose === 'function') resource.dispose();
			}
		});
	}
	// The look modules decorate this world from outside, so they need the pieces they
	// replace (walls, floor, street, hero) and the Boss Hunt breach they light.
	// `grade` tells main.mjs whether the Boss Hunt frame grade runs this frame; `lights`
	// lists what is actually lit, for the B3.4 ceiling.
	const lights = () => liveLights(scene).map(l => ({ type: l.type, name: l.name || undefined,
		intensity: Number(l.intensity.toFixed(3)), ...(l.distance != null && { distance: l.distance }) }));
	const bossRig = { key: bossKey, glow: glowSprite, firing, streetLamps, lampPool, moon, fill };
	return { ...f, scene, pose, dispose, cellMeshes, heroSamples, street, walls, floor, hero, breach: { group: breach, core },
		grade, lights, bossRig, backdrop: massing.backdrop };
}