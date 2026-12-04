import * as T from 'three';

// Boss Hunt grade for the live game. The values are the ones validated on the harbor
// review page (docs/P3_BOSS_GRADE_CHECKPOINT.md); harbor-look.mjs itself is not used,
// because main.mjs does not mount it. B1: "Boss Hunt = deep red"; B6.4: the lamps blow
// out on the breach and reels 1 and 2 are the firing zone.
export const BOSS_GRADE = {
	exposure: .78, contrast: 1.7, pivot: .1, lift: 0,
	fog: '#0b0304', density: .034, tint: '#0c0103', vignette: .62,
};
export const BOSS_BACKGROUND = '#060203';
// Moon key and sky fill keep 10 percent; the street gas lamps blow out (B6.4).
export const BOSS_KEEP = .1;
// A wall print, not a body. Short edge is the facade hanging-board drop beside
// a 1.43 m window (.55 * height - .08); turn it upright in a 3:4 frame.
export const BOSS_FRAME = { width: .72, height: .96, depth: .04 };
// The narrower portrait camera needs less world-space reach for the same screen spill.
export const BOSS_KEY = { color: '#f1b887', range: { '16x9': 1.25, '9x16': .50 }, offset: .38, intensity: .65, decay: 2, kill: .35, ramp: 550 };
// Absolute metres, inside the printed border. Only the ink flashes on a damaging hit.
export const BOSS_GLOW = { emissive: .34, emissiveGain: .24, hitGain: 1.8, opacity: .24, width: .56, height: .78 };
// One warm rim on the hero, from in front and above, so only edges turned away catch it.
export const BOSS_RIM = { color: '#ffb36b', intensity: 10, distance: 3.6, angle: .24, penumbra: .55, decay: 1, ahead: 1.2, above: 1.8 };
// Firing-zone room lamps (reels 1 and 2): hung at this fraction of the ray-cast depth to
// the first surface behind the middle opening of the column, with the longer reach. The
// intensity is the Base room pool's full level (scene.mjs), not a new value.
// In the tighter portrait crop the two amber rooms themselves cross the red
// threshold even with the key disabled. Keep them warm straw, distinct from the print.
export const FIRING_LAMP = { depth: .3, range: 5.5, intensity: 1.5, portraitColor: '#fffadf' };
// Reel 2 (column 1) occlusion: the building-mass.mjs warehouse backdrop's front face sits
// about 0.7 m behind the front facade, inside the 0.3 m reveal + 1.5 m room box of the
// column 1 openings, so it, not the room, fills them. Moving it permanently changes the
// Base skyline, so it moves back by this many metres only while Boss Hunt is graded and
// returns to its exact Base vertices on exit. 1.5 m puts the face 2.2 m back, behind the
// room boxes (1.8 m).
export const BOSS_BACKDROP = { push: 1.5 };

// The halo is built as data, not on a canvas, so the world still builds under node.
let glow = null;
export function glowTexture() {
	if (glow) return glow;
	const size = 64, data = new Uint8Array(size * size * 4);
	const stops = [[0, [255, 191, 124, 1]], [.35, [185, 115, 59, .45]], [1, [91, 48, 32, 0]]];
	for (let y = 0; y < size; y++) {
		for (let x = 0; x < size; x++) {
			const r = Math.min(1, Math.hypot(x + .5 - size / 2, y + .5 - size / 2) / (size / 2));
			const k = r <= stops[1][0] ? 0 : 1;
			const [[r0, c0], [r1, c1]] = [stops[k], stops[k + 1]];
			const u = (r - r0) / (r1 - r0);
			const c = c0.map((v, i) => v + (c1[i] - v) * u);
			data.set([c[0], c[1], c[2], Math.round(c[3] * 255)], (y * size + x) * 4);
		}
	}
	glow = new T.DataTexture(data, size, size);
	glow.colorSpace = T.SRGBColorSpace;
	glow.magFilter = glow.minFilter = T.LinearFilter;
	glow.needsUpdate = true;
	return glow;
}

// Full-frame state grade. Base never goes through this pass, so its frame is unchanged.
// The scene renders to a linear HDR target; the pass applies the game's own AgX and
// exposure (the frame the player sees in Base stands where the baked atlas stood on the
// review page), then the validated curve, shadow tint and vignette, then sRGB output.
export function makeGradePass() {
	const g = BOSS_GRADE;
	const material = new T.ShaderMaterial({
		uniforms: {
			frame: { value: null },
			exposure: { value: g.exposure }, contrast: { value: g.contrast }, pivot: { value: g.pivot },
			lift: { value: g.lift }, shadowTint: { value: new T.Color(g.tint) }, vignette: { value: g.vignette },
		},
		vertexShader: `
varying vec2 vUv;
void main() {
	vUv = uv;
	gl_Position = vec4(position.xy, 0.0, 1.0);
}`,
		fragmentShader: `
uniform sampler2D frame;
uniform float exposure;
uniform float contrast;
uniform float pivot;
uniform float lift;
uniform vec3 shadowTint;
uniform float vignette;
varying vec2 vUv;
void main() {
	vec3 lit = texture2D(frame, vUv).rgb;
	#ifdef TONE_MAPPING
	lit = toneMapping(lit);
	#endif
	lit *= exposure;
	lit = max(vec3(0.0), (lit - pivot) * contrast + pivot + lift);
	float shade = 1.0 - clamp(dot(lit, vec3(0.2126, 0.7152, 0.0722)) * 3.2, 0.0, 1.0);
	lit += shadowTint * shade;
	vec2 ndc = vUv * 2.0 - 1.0;
	lit *= 1.0 - vignette * smoothstep(0.55, 1.65, dot(ndc, ndc));
	gl_FragColor = vec4(max(vec3(0.0), lit), 1.0);
	#include <colorspace_fragment>
}`,
		depthTest: false, depthWrite: false,
	});
	const quad = new T.Mesh(new T.PlaneGeometry(2, 2), material);
	quad.frustumCulled = false;
	const screen = new T.Scene();
	screen.add(quad);
	const view = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
	const size = new T.Vector2();
	let target = null;
	const pass = {
		// Draw calls and triangles of the scene render, before the full-screen grade pass.
		info: null,
		render(renderer, scene, camera) {
			renderer.getDrawingBufferSize(size);
			if (!target || target.width !== size.x || target.height !== size.y) {
				target?.dispose();
				target = new T.WebGLRenderTarget(size.x, size.y, { type: T.HalfFloatType, samples: 4 });
			}
			renderer.setRenderTarget(target);
			renderer.render(scene, camera);
			pass.info = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
			renderer.setRenderTarget(null);
			material.uniforms.frame.value = target.texture;
			renderer.render(screen, view);
		},
		dispose() {
			target?.dispose();
			material.dispose();
			quad.geometry.dispose();
		},
	};
	return pass;
}

// Lights that actually contribute to a frame: visible down the whole parent chain and
// with a non-zero intensity. This is what the B3.4 ceiling is checked against.
export function liveLights(scene) {
	const out = [];
	scene.traverse(ob => {
		if (!ob.isLight || !(ob.intensity > 0)) return;
		for (let p = ob; p; p = p.parent) if (!p.visible) return;
		out.push(ob);
	});
	return out;
}
