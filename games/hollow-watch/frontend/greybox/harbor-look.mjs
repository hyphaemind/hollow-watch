import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { roomBank } from './harbor-lamps.mjs';

// The exported mesh already lives in this scene's world space: the layout export maps
// three.js (x,y,z) to Blender (x,-z,y), and the glTF +Y-up conversion maps it straight back.
const poses = { '16x9': 'landscape', '9x16': 'portrait' };
// Two room banks, the muzzle, and the Boss Hunt key (the breach itself). The bake holds
// every lamp at its "off" state, so these are the only lights that move. With the hero's
// rim spot that is five live lights at most, inside the brief's ceiling of six.
const LIGHTS = 4;
const BOSS_KEY = 3;
// Boss Hunt grade (B1: "Boss Hunt = deep red"; every monster backlit and rim lit). The
// street is crushed toward black so the breach is the only strong light in frame: lower
// exposure on the bake, a steeper curve pivoted lower, a red-black shadow tint instead of
// teal, darker and denser distance, and a heavier vignette to carry the depth.
const BOSS_GRADE = {
	exposure: .78, contrast: 1.7, pivot: .1, lift: 0,
	fog: '#0b0304', density: .034, tint: '#0c0103', vignette: .62,
};
const BOSS_KEY_COLOR = '#ff2e12';
// Kept low and short: at 2.6 over 7.5 m the key flooded both side walls and the cobbles.
const KEY_GAIN = 1.2;
const RIM_COLOR = '#ffb36b';
// Room banks: base reach, and the Boss Hunt firing-zone lamp, hung at this fraction of
// the measured room depth behind the middle opening of reels 1 and 2. Depth and range
// came from a 3 x 3 sweep (0.3/0.5/0.8 by 3.0/4.0/5.5 m) scored with
// tools/opening-contrast.py on both aspects; 0.3 by 5.5 m is the only one that takes all
// three reel 1 openings past 1.5x in both. One lamp per column cannot light the top and
// bottom rooms more than the wall between them, so a short range starves rows 0 and 2.
const ROOM_LAMP_RANGE = 4.0;
const FIRING_LAMP_DEPTH = .3;
const FIRING_LAMP_RANGE = 5.5;
const litVertexShader = `
varying vec3 worldPos;
varying vec3 worldNormal;
varying vec2 vUv;
varying float viewDepth;
varying vec2 ndc;
void main() {
	vec4 world = modelMatrix * vec4(position, 1.0);
	worldPos = world.xyz;
	worldNormal = normalize(mat3(modelMatrix) * normal);
	vUv = uv;
	vec4 view = viewMatrix * world;
	viewDepth = -view.z;
	gl_Position = projectionMatrix * view;
	ndc = gl_Position.xy / gl_Position.w;
}`;
// Per fragment, not per vertex: the baked mesh is no longer subdivided, so a large
// wall has too few vertices to interpolate a lamp pool without banding.
// Order matches the B8 stack: lamps, then fog, then grade, then vignette.
const litFragmentShader = `
uniform sampler2D atlas;
uniform vec3 lampPos[${LIGHTS}];
uniform vec3 lampColor[${LIGHTS}];
uniform float lampGain[${LIGHTS}];
uniform float lampRange[${LIGHTS}];
uniform vec3 fogColor;
uniform float fogDensity;
uniform vec3 shadowTint;
uniform float exposure;
uniform float contrast;
uniform float pivot;
uniform float lift;
uniform float vignette;
varying vec3 worldPos;
varying vec3 worldNormal;
varying vec2 vUv;
varying float viewDepth;
varying vec2 ndc;
void main() {
	vec3 lit = texture2D(atlas, vUv).rgb * exposure;
	vec3 n = normalize(worldNormal);
	for (int i = 0; i < ${LIGHTS}; i++) {
		if (lampGain[i] <= 0.0) continue;
		vec3 to = lampPos[i] - worldPos;
		// Quadratic falloff clipped to a range, so a lamp cannot wash the whole street.
		float reach = max(0.0, 1.0 - length(to) / lampRange[i]);
		float facing = 0.35 + 0.65 * max(0.0, dot(n, normalize(to)));
		lit += lampColor[i] * (lampGain[i] * reach * reach * facing);
	}
	// Sea fog: the depth falloff the surface bake cannot carry.
	lit = mix(lit, fogColor, 1.0 - exp(-fogDensity * viewDepth));
	// Crush toward night and push the shadows teal, the way the concept reads.
	// The pivot sits near the night's own level, not at 0.5, so the curve deepens the
	// shadows and still lifts the lamp accents instead of flattening the whole frame.
	lit = max(vec3(0.0), (lit - pivot) * contrast + pivot + lift);
	float shade = 1.0 - clamp(dot(lit, vec3(0.2126, 0.7152, 0.0722)) * 3.2, 0.0, 1.0);
	lit += shadowTint * shade;
	lit *= 1.0 - vignette * smoothstep(0.55, 1.65, dot(ndc, ndc));
	gl_FragColor = vec4(max(vec3(0.0), lit), 1.0);
	#include <colorspace_fragment>
}`;
const vertexShader = `
uniform mat4 stopProjection;
varying vec4 atStop;
void main() {
	vec4 world = modelMatrix * vec4(position, 1.0);
	atStop = stopProjection * world;
	gl_Position = projectionMatrix * viewMatrix * world;
}`;
const fragmentShader = `
uniform sampler2D plate;
uniform vec3 unlit;
varying vec4 atStop;
void main() {
	vec2 uv = atStop.xy / max(atStop.w, 0.00001) * 0.5 + 0.5;
	vec2 edge = min(uv, 1.0 - uv);
	float lit = smoothstep(-0.04, 0.012, min(edge.x, edge.y)) * step(0.0, atStop.w);
	gl_FragColor = vec4(mix(unlit, texture2D(plate, clamp(uv, 0.0, 1.0)).rgb, lit), 1.0);
	#include <colorspace_fragment>
}`;

function shutterTexture() {
	const canvas = document.createElement('canvas');
	canvas.width = 256;
	canvas.height = 384;
	const ctx = canvas.getContext('2d');
	let n = 321871;
	const rand = () => (n = (Math.imul(n, 1664525) + 1013904223) >>> 0) / 4294967296;
	ctx.fillStyle = '#231d18';
	ctx.fillRect(0, 0, 256, 384);
	const planks = ['#584638', '#625040', '#4d4238', '#5e4b3c', '#554334'];
	for (let i = 0; i < 5; i++) {
		ctx.fillStyle = planks[i];
		ctx.fillRect(i * 51 + 2, 0, 49, 384);
		ctx.fillStyle = '#8e694c';
		ctx.fillRect(i * 51 + 2, 0, 2, 384);
	}
	for (let i = 0; i < 1700; i++) {
		ctx.fillStyle = i % 3 ? '#17141138' : '#b59a6a35';
		ctx.fillRect(rand() * 256, rand() * 384, 1 + rand(), 2 + rand() * 37);
	}
	for (const y of [30, 303]) {
		ctx.fillStyle = '#242c29';
		ctx.fillRect(3, y, 250, 31);
		ctx.fillStyle = '#67726a';
		ctx.fillRect(3, y + 1, 250, 2);
		for (let i = 0; i < 5; i++) {
			ctx.fillStyle = '#97856a';
			ctx.beginPath();
			ctx.arc(26 + i * 51, y + 12, 3, 0, Math.PI * 2);
			ctx.fill();
		}
	}
	const texture = new T.CanvasTexture(canvas);
	texture.colorSpace = T.SRGBColorSpace;
	return texture;
}

// Halo around the breach body: the glow reads as the light source the street is lit by.
function glowTexture() {
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = 128;
	const ctx = canvas.getContext('2d');
	const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
	g.addColorStop(0, 'rgba(255,70,34,1)');
	g.addColorStop(.35, 'rgba(210,22,10,.55)');
	g.addColorStop(1, 'rgba(90,0,0,0)');
	ctx.fillStyle = g;
	ctx.fillRect(0, 0, 128, 128);
	const texture = new T.CanvasTexture(canvas);
	texture.colorSpace = T.SRGBColorSpace;
	return texture;
}

export async function harborLook(diag, { plate: wantsPlate = false, grade = {} } = {}) {
	const root = new URL('./harbor-local/', location.href);
	const loader = new GLTFLoader();
	const images = new T.TextureLoader();
	// Only one pose is ever on screen, and each GLB carries its own atlas, so fetching
	// both up front doubled the download. Load a pose the first time it is framed.
	const assets = new Map();
	const pending = new Map();
	const poseAssets = async mode => {
		const slug = poses[mode];
		const [gltf, plate] = await Promise.all([
			loader.loadAsync(new URL(`${slug}.glb`, root).href),
			wantsPlate ? images.loadAsync(new URL(`${slug}.webp`, root).href) : null,
		]);
		const art = gltf.scene.getObjectByName('geo_harbor_review');
		if (!art?.isMesh) throw new Error(`${slug}.glb has no geo_harbor_review mesh`);
		const atlas = art.material?.map ?? null;
		if (!wantsPlate && !atlas) throw new Error(`${slug}.glb has no baked atlas texture`);
		if (!wantsPlate && !art.geometry.getAttribute('uv')) throw new Error(`${slug}.glb has no uv set`);
		if (!wantsPlate && !art.geometry.getAttribute('normal')) art.geometry.computeVertexNormals();
		if (plate) {
			plate.colorSpace = T.SRGBColorSpace;
			plate.anisotropy = 4;
		}
		if (atlas) atlas.anisotropy = 8;
		assets.set(mode, { scene: gltf.scene, plate, atlas });
	};
	const timber = shutterTexture();
	const glow = glowTexture();
	return {
		label: `Harbor · ${wantsPlate ? 'projected plate' : 'baked atlas'}`,
		// The world is rebuilt on every resize, so a pose swap is one await, not a reload.
		prepare(mode) {
			if (assets.has(mode)) return null;
			if (!pending.has(mode)) pending.set(mode, poseAssets(mode));
			return pending.get(mode);
		},
		decorate({ f, scene, street, walls, floor, cellMeshes, hero, breach = null }) {
			const source = assets.get(f.mode);
			let material, lamps = null;
			if (wantsPlate) {
				f.camera.updateMatrixWorld(true);
				const stopProjection = new T.Matrix4().multiplyMatrices(
					f.camera.projectionMatrix, f.camera.matrixWorldInverse.clone());
				material = new T.ShaderMaterial({
					uniforms: {
						stopProjection: { value: stopProjection },
						plate: { value: source.plate },
						unlit: { value: new T.Color('#243133') },
					},
					vertexShader, fragmentShader, side: T.DoubleSide,
				});
			} else {
				// The bake holds the night; these uniforms add the lights that must move.
				lamps = {
					atlas: { value: source.atlas },
					lampPos: { value: Array.from({ length: LIGHTS }, () => new T.Vector3()) },
					lampColor: { value: [new T.Color('#f0b365'), new T.Color('#f0b365'), new T.Color('#ffe6b4'), new T.Color(BOSS_KEY_COLOR)] },
					lampGain: { value: new Array(LIGHTS).fill(0) },
					lampRange: { value: [ROOM_LAMP_RANGE, ROOM_LAMP_RANGE, 5.2, 4.6] },
					// Grade tuned against the concept plate's own histogram, not by eye:
					// the target is true blacks, most of the frame under 0.15, shadows teal.
					// Distance in the concept goes dark, not grey: a dense grey fog lifted the
					// far field and flattened the lamp accents, so this stays thin and dim.
					// Exposure comes first: crushing the curve hid the side buildings entirely.
					exposure: { value: Number(grade.exposure ?? 1.75) },
					fogColor: { value: new T.Color(grade.fog ?? '#101c22') },
					fogDensity: { value: Number(grade.density ?? .016) },
					shadowTint: { value: new T.Color(grade.tint ?? '#05131a') },
					contrast: { value: Number(grade.contrast ?? 1.3) },
					pivot: { value: Number(grade.pivot ?? .2) },
					lift: { value: Number(grade.lift ?? .012) },
					vignette: { value: Number(grade.vignette ?? .3) },
				};
				material = new T.ShaderMaterial({
					uniforms: lamps,
					vertexShader: litVertexShader,
					fragmentShader: litFragmentShader,
					side: T.DoubleSide,
				});
			}
			const art = source.scene.clone(true);
			art.name = 'harbor_art';
			let triangles = 0;
			art.traverse(ob => {
				if (!ob.isMesh) return;
				ob.material = material;
				ob.frustumCulled = false;
				triangles += (ob.geometry.index?.count ?? ob.geometry.attributes.position.count) / 3;
			});
			scene.add(art);
			// The greybox proxy planes are replaced, not hidden per frame: the runtime loop
			// only drives the shutter leaf, the symbol cube and the lamp inset.
			const hidden = [...Object.values(walls), ...floor];
			for (const cell of cellMeshes) hidden.push(cell.rim);
			for (const ob of street.children) {
				if (ob.isMesh && ob.material?.color?.getHex() === 0x131c26) hidden.push(ob);
			}
			for (const ob of hidden) ob.visible = false;
			// A lamp sits in the room behind the middle opening of its column, so the
			// glow spills out through the reveal instead of painting the facade flat.
			const roomLamp = Array.from({ length: 5 }, (_, c) => {
				const cell = cellMeshes.find(m => m.a.column === c && m.a.row === 1) ?? cellMeshes.find(m => m.a.column === c);
				return cell.a.point.clone().lerp(f.camera.position, -.12);
			});
			// Boss Hunt firing zone (reels 1 and 2): the lamp above sits 12 percent of the
			// camera distance behind the opening, 1.1 to 1.7 m, but the bake's room back wall
			// is only 0.56 to 1.11 m deep, so that lamp is behind the room's back wall and
			// lights its rear face. Measure the room along the ray through the middle opening
			// and hang the lamp inside it. Base keeps the old placement (0 changed pixels).
			const firingLamp = [], firingDepth = [];
			if (lamps && breach) {
				art.updateMatrixWorld(true);
				const probe = new T.Raycaster();
				for (let c = 0; c < 2; c++) {
					const cell = cellMeshes.find(m => m.a.column === c && m.a.row === 1);
					const facade = cell.a.point.distanceTo(f.camera.position);
					const dir = cell.a.point.clone().sub(f.camera.position).normalize();
					probe.set(f.camera.position, dir);
					const back = probe.intersectObject(art, true).find(h => h.distance > facade + .05);
					const depth = back ? back.distance - facade : .6;
					firingDepth[c] = depth;
					firingLamp[c] = cell.a.point.clone().addScaledVector(dir, depth * FIRING_LAMP_DEPTH);
				}
			}
			const muzzle = f.cast(f.spec.hero.muzzle_idle, 3);
			const flashAt = new T.Vector3();
			const shutter = new T.MeshBasicMaterial({ map: timber, color: '#b4a692', side: T.DoubleSide });
			for (const { root: leaf } of cellMeshes) {
				const panel = leaf.children[0];
				panel.geometry.setAttribute('uv', new T.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2));
				panel.material = shutter;
			}
			hero.children.forEach((part, i) => part.material.color.set(i === 2 || i === 3 ? '#2c2b28' : '#2f3f46'));
			diag.harbor = { mode: f.mode, triangles, plate: poses[f.mode] };
			// Boss Hunt keeps the baked street and regrades it, instead of falling back to
			// the greybox proxy. Needs the atlas shader and the breach from the world.
			const graded = Boolean(lamps && breach);
			const uniformsOf = g => ({
				exposure: g.exposure, contrast: g.contrast, pivot: g.pivot, lift: g.lift,
				fogDensity: g.density, vignette: g.vignette,
			});
			const baseGrade = lamps && {
				...Object.fromEntries(Object.keys(uniformsOf(BOSS_GRADE)).map(k => [k, lamps[k].value])),
				fogColor: lamps.fogColor.value.clone(), shadowTint: lamps.shadowTint.value.clone(),
			};
			const bossGrade = { ...uniformsOf(BOSS_GRADE), fogColor: new T.Color(BOSS_GRADE.fog), shadowTint: new T.Color(BOSS_GRADE.tint) };
			// Scene lights the grade has to crush: the moon key, the sky fill and the street
			// lamps (B6.4: the lamps blow out on the breach). Pool lights are already off in
			// Boss Hunt. Intensities go to zero rather than visible = false, so the light
			// count and the compiled shaders do not change at the transition.
			const crushed = [];
			scene.traverse(ob => {
				if (ob.isDirectionalLight || ob.isHemisphereLight || (ob.isPointLight && ob.visible)) {
					crushed.push({ light: ob, intensity: ob.intensity, keep: ob.isPointLight ? 0 : .1 });
				}
			});
			const sceneFog = scene.fog?.color.clone();
			let glowSprite = null, rim = null, coreGlow = null, heroCentre = null, keyAt = null;
			if (graded) {
				// The breach body is self lit: emissive, so it reads as the source of the red.
				coreGlow = breach.core.material;
				coreGlow.emissive?.set(BOSS_KEY_COLOR);
				glowSprite = new T.Sprite(new T.SpriteMaterial({
					map: glow, color: '#ffffff', blending: T.AdditiveBlending, transparent: true, depthWrite: false,
				}));
				glowSprite.name = 'boss_glow';
				breach.group.add(glowSprite);
				// Breach chunks are silhouettes against the glow, not lit greybox.
				for (const chunk of breach.group.children) {
					if (chunk !== breach.core && chunk !== glowSprite) chunk.material.color?.set('#0a0406');
				}
				// One warm rim on the hero, from in front of him and above, so only edges
				// turned away from the camera catch it. A short spot rather than a directional:
				// a directional would also rake every side facade in the scene.
				heroCentre = new T.Box3().setFromObject(hero).getCenter(new T.Vector3());
				const forward = f.camera.getWorldDirection(new T.Vector3());
				rim = new T.SpotLight(RIM_COLOR, 0, 3.6, .24, .55, 1);
				rim.position.copy(heroCentre).addScaledVector(forward, 1.2).addScaledVector(f.camera.up, 1.8);
				rim.target.position.copy(heroCentre);
				scene.add(rim, rim.target);
				// The key sits in the breach itself, just proud of the c2 facade, so the
				// creature is backlit from the hole it came through and the stone around the
				// hole takes the red; the proxy body stands nearer the camera than the wall.
				const hole = cellMeshes.find(m => m.a.column === 2 && m.a.row === 1).a.point;
				keyAt = hole.clone().lerp(f.camera.position, .06);
				diag.harbor.breach = {
					core: Number(breach.core.position.distanceTo(f.camera.position).toFixed(2)),
					facade: Number(hole.distanceTo(f.camera.position).toFixed(2)),
					key: Number(keyAt.distanceTo(f.camera.position).toFixed(2)),
				};
			}
			let boss;
			return {
				pose(state, at, reduced) {
					if (lamps) {
						const gains = lamps.lampGain.value;
						// Base: every landed reel. Boss Hunt: only the firing zone (reels 1 and 2)
						// reignites after the breach, so those openings stay readable in the dark.
						const live = graded && state.boss ? state.landed.slice(0, 2) : state.base !== false && !state.boss ? state.landed : null;
						for (let bank = 0; bank < 2; bank++) {
							const on = live ? roomBank(live, bank, at, reduced) : null;
							// The atlas already carries far more light than the vertex bake did,
							// so the live lamp only has to add the difference.
							gains[bank] = on ? on.gain * .85 : 0;
							const inRoom = on && graded && state.boss && firingLamp[on.col];
							if (on) lamps.lampPos.value[bank].copy(inRoom ? firingLamp[on.col] : roomLamp[on.col]);
							lamps.lampRange.value[bank] = inRoom ? FIRING_LAMP_RANGE : ROOM_LAMP_RANGE;
							diag.harbor[`bank${bank}`] = on ? { column: on.col, gain: Number(on.gain.toFixed(3)),
								...(inRoom && { roomDepth: Number(firingDepth[on.col].toFixed(2)),
									lampDepth: Number((firingDepth[on.col] * FIRING_LAMP_DEPTH).toFixed(2)), range: FIRING_LAMP_RANGE }) } : null;
						}
						// The muzzle flash is one frame of light, not a lamp: it decays in ~110 ms.
						const firing = state.phase === 'fire' || state.phase === 'impact';
						const flash = firing && !reduced ? Math.max(0, 1 - (at - state.since) / 110) : 0;
						gains[2] = flash * 2.4;
						if (flash) lamps.lampPos.value[2].copy(flashAt.copy(muzzle).add(hero.position));
						// The breach is the key light: it ramps with the breach push and gutters
						// once the tier is killed.
						let key = 0;
						if (graded && state.boss) {
							const push = state.phase === 'boss-breach' && !reduced ? 1 - (1 - Math.max(0, Math.min(1, (at - state.since) / 550))) ** 3 : 1;
							key = push * (state.boss.hp === 0 ? .35 : 1) * KEY_GAIN;
							lamps.lampPos.value[BOSS_KEY].copy(keyAt);
							glowSprite.position.copy(breach.core.position);
							glowSprite.scale.set(breach.core.scale.x * 2.4, breach.core.scale.y * 1.5, 1);
							glowSprite.material.opacity = Math.min(1, key / KEY_GAIN) * .9;
							coreGlow.emissiveIntensity = .12 + .16 * Math.min(1, key / KEY_GAIN);
							rim.intensity = 10;
						}
						gains[BOSS_KEY] = key;
						diag.harbor.bossKey = Number(key.toFixed(3));
					}
					// scene.mjs no longer delegates its background to a look, so restate it per frame.
					if (boss !== undefined) scene.background.set(boss && graded ? '#060203' : boss ? '#2b1a24' : '#1d2b2d');
					if (Boolean(state.boss) === boss) return;
					boss = Boolean(state.boss);
					if (!graded) {
						// Projected-plate path: no grade uniforms, so keep the greybox proxy.
						art.visible = !boss;
						for (const ob of hidden) ob.visible = boss;
						scene.background.set(boss ? '#2b1a24' : '#1d2b2d');
						return;
					}
					const g = boss ? bossGrade : baseGrade;
					for (const k of Object.keys(uniformsOf(BOSS_GRADE))) lamps[k].value = g[k];
					lamps.fogColor.value.copy(g.fogColor);
					lamps.shadowTint.value.copy(g.shadowTint);
					for (const { light, intensity, keep } of crushed) light.intensity = boss ? intensity * keep : intensity;
					if (scene.fog) scene.fog.color.copy(boss ? bossGrade.fogColor : sceneFog);
					scene.background.set(boss ? '#060203' : '#1d2b2d');
					if (!boss) rim.intensity = 0;
					diag.harbor.grade = boss ? 'boss' : 'base';
				},
				dispose() {
					art.removeFromParent();
					material.dispose();
					shutter.dispose();
					glowSprite?.material.dispose();
					rim?.removeFromParent();
					rim?.target.removeFromParent();
				},
			};
		},
	};
}
