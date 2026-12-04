/**
 * The pre-rendered street as a plate, composited live.
 *
 * Blender writes one pass per room lamp plus a base with every lamp off, so lamp states
 * are just per-pass gains here: idle, landed, flicker, all without re-rendering
 * anything. The plate also writes the Blender depth into the depth buffer, so live
 * monsters standing inside a room are occluded by the window frame and the wall exactly
 * as the offline render would have occluded them.
 *
 * Two measured facts shape this file.
 *
 * Textures are composited additively over several draws rather than sampled together in
 * one shader. Fifteen lamps plus base, street lamps and depth is eighteen samplers; this
 * machine reports MAX_TEXTURE_IMAGE_UNITS 32, but the WebGL2 floor is 16 and mid-range
 * phones sit at that floor. Additive passes also cost nothing for a dark lamp, and most
 * of the time most rooms are dark.
 *
 * Colour arrives as RGBM in 8-bit PNG, not 16-bit linear. A browser decodes any PNG to
 * 8 bits per channel: a 16-bit ramp carrying 512 distinct levels came back with 256, and
 * RGBA16UI cannot be uploaded from an image element at all.
 */

const DECODE = /* glsl */ `
vec3 decodeRgbm(vec4 packed, float span) {
	return pow(packed.rgb, vec3(2.2)) * packed.a * span;
}`;

const PASS_VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
	vUv = uv;
	gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

const PASS_FRAGMENT = /* glsl */ `
precision highp float;
uniform sampler2D map;
uniform float span;
uniform float gain;
uniform vec4 placement;   // x, y, width, height of the crop in 0..1 plate space
varying vec2 vUv;
${DECODE}
void main() {
	vec2 local = (vUv - placement.xy) / placement.zw;
	if (any(lessThan(local, vec2(0.0))) || any(greaterThan(local, vec2(1.0)))) discard;
	gl_FragColor = vec4(decodeRgbm(texture2D(map, local), span) * gain, 1.0);
}`;

const SCREEN_VERTEX = /* glsl */ `
out vec2 vUv;
void main() {
	vUv = uv;
	gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

// GLSL3 has no gl_FragColor and no texture2D. three.js injects the attribute and uniform
// declarations but not a colour output, so this declares its own; writing gl_FragColor
// here failed to compile and left the plate undrawn while the occlusion test still
// reported a pass, because a cube on an empty black frame looks the same as a cube seen
// through a window.
const SCREEN_FRAGMENT = /* glsl */ `
precision highp float;
layout(location = 0) out vec4 fragColour;
uniform sampler2D plate;
uniform sampler2D depthMap;
uniform float near;       // camera near, for the depth conversion
uniform float far;
uniform float depthNear;  // metres encoded by 0 in the depth pass
uniform float depthFar;
uniform float skyUnitMin; // at or above this the pixel carries NO geometry
uniform float exposure;
in vec2 vUv;

void main() {
	vec3 light = texture(plate, vUv).rgb * exposure;
	fragColour = vec4(light, 1.0);

	// The depth pass is planar: distance along the camera axis, verified against a plane
	// square to the axis that read the same value at centre and corner. So this is a
	// view-space z, and the standard perspective mapping turns it into a window depth.
	vec4 packed = texture(depthMap, vUv);
	float unit = packed.r * (255.0 / 256.0) + packed.g * (255.0 / 65536.0);
	if (unit >= skyUnitMin) {
		// Nothing was hit by this pixel's ray offline, so the plate has no surface to
		// report. Converting the reserved code to metres instead made the sky a solid
		// wall at depthFar: measured, a cube 60 m away on a patch of plate the test
		// confirmed was entirely no-geometry was not drawn at all. The far plane lets
		// everything the runtime puts out there through.
		gl_FragDepth = 1.0;
		return;
	}
	float metres = depthNear + unit * (depthFar - depthNear);
	float ndc = (far + near - 2.0 * far * near / max(metres, 1e-4)) / (far - near);
	gl_FragDepth = clamp(ndc * 0.5 + 0.5, 0.0, 1.0);
}`;

/** Fetch the manifest and every pass image it names. */
export async function loadPlate(base, mode) {
	const manifest = await (await fetch(`${base}/manifest-${mode}.json`)).json();
	const entries = Object.entries(manifest.passes).filter(([, pass]) => pass.file);
	const images = await Promise.all(entries.map(async ([name, pass]) => {
		const image = new Image();
		image.src = `${base}/${pass.file}`;
		await image.decode();
		return [name, image];
	}));
	return { manifest, images: new Map(images) };
}

export function createPlate({ T, renderer, manifest, images, size }) {
	const [width, height] = size;
	const target = new T.WebGLRenderTarget(width, height, {
		type: T.HalfFloatType,
		format: T.RGBAFormat,
		depthBuffer: false,
		generateMipmaps: false,
	});
	target.texture.colorSpace = T.NoColorSpace;

	const texture = (image, linear) => {
		const map = new T.Texture(image);
		// These are encoded numbers, not colours: no sRGB decode on the way in.
		map.colorSpace = T.NoColorSpace;
		map.minFilter = linear ? T.LinearFilter : T.NearestFilter;
		map.magFilter = linear ? T.LinearFilter : T.NearestFilter;
		map.generateMipmaps = false;
		map.flipY = true;
		map.needsUpdate = true;
		return map;
	};

	const quad = new T.PlaneGeometry(2, 2);
	const scene = new T.Scene();
	const camera = new T.Camera();

	// One mesh per pass, each knowing where its crop sits in the plate.
	const layers = [];
	for (const [name, pass] of Object.entries(manifest.passes)) {
		if (!pass.file || name === 'depth') continue;
		const [fullWidth, fullHeight] = pass.full ?? [width, height];
		const crop = pass.crop ?? [0, 0, fullWidth, fullHeight];
		const material = new T.ShaderMaterial({
			vertexShader: PASS_VERTEX,
			fragmentShader: PASS_FRAGMENT,
			transparent: false,
			depthTest: false,
			depthWrite: false,
			blending: T.CustomBlending,
			blendEquation: T.AddEquation,
			blendSrc: T.OneFactor,
			blendDst: T.OneFactor,
			uniforms: {
				map: { value: texture(images.get(name), true) },
				span: { value: pass.span ?? 1 },
				gain: { value: name === 'base' ? 1 : 0 },
				placement: {
					value: new T.Vector4(
						crop[0] / fullWidth,
						// The crop is measured from the top of the picture; uv runs up.
						1 - crop[3] / fullHeight,
						(crop[2] - crop[0]) / fullWidth,
						(crop[3] - crop[1]) / fullHeight,
					),
				},
			},
		});
		const mesh = new T.Mesh(quad, material);
		mesh.frustumCulled = false;
		// The base must land first; it is the only pass drawn with blending replaced.
		mesh.renderOrder = name === 'base' ? 0 : 1;
		scene.add(mesh);
		layers.push({ name, mesh, material });
	}

	const depthPass = manifest.passes.depth;
	const screen = new T.ShaderMaterial({
		vertexShader: SCREEN_VERTEX,
		fragmentShader: SCREEN_FRAGMENT,
		// The plate must never be rejected by the depth buffer, but it must still WRITE
		// depth. GL ties the two together: with GL_DEPTH_TEST disabled the depth buffer
		// is not updated at all, so depthTest false silently threw gl_FragDepth away and
		// live objects drew over the masonry. Measured: with depthTest false a cube whose
		// nearest face sits at 20.4 m drew on top of a wall the depth pass puts at
		// 20.000 m. Always-pass depth testing keeps the plate unconditionally visible and
		// keeps the write.
		depthTest: true,
		depthFunc: T.AlwaysDepth,
		depthWrite: true,
		glslVersion: T.GLSL3,
		uniforms: {
			plate: { value: target.texture },
			depthMap: { value: texture(images.get('depth'), false) },
			near: { value: 0.1 },
			far: { value: 100 },
			depthNear: { value: depthPass?.near_m ?? 0 },
			depthFar: { value: depthPass?.far_m ?? 1 },
			// A pack that does not declare a reserved no-geometry code gets 2.0, which
			// no decoded unit can reach, so the old behaviour is kept rather than
			// guessed at: a wrong threshold would silently punch holes in the plate.
			skyUnitMin: { value: depthPass?.sky_unit_min ?? 2 },
			exposure: { value: 1 },
		},
	});
	const screenMesh = new T.Mesh(quad, screen);
	screenMesh.frustumCulled = false;
	screenMesh.renderOrder = -1000;

	return {
		layers,
		target,
		screenMesh,
		/** Set a lamp's contribution; 0 skips it entirely. */
		setGain(name, gain) {
			const layer = layers.find(item => item.name === name);
			if (layer) layer.material.uniforms.gain.value = gain;
		},
		/** Re-add the lit passes into the offscreen plate. */
		composite() {
			for (const layer of layers) layer.mesh.visible = layer.material.uniforms.gain.value > 0;
			const previous = renderer.getRenderTarget();
			renderer.setRenderTarget(target);
			renderer.setClearColor(0x000000, 1);
			renderer.clear(true, false, false);
			renderer.render(scene, camera);
			renderer.setRenderTarget(previous);
		},
		/** Match the depth conversion to whatever camera the live objects use. */
		matchCamera(liveCamera) {
			screen.uniforms.near.value = liveCamera.near;
			screen.uniforms.far.value = liveCamera.far;
		},
		setExposure(value) {
			screen.uniforms.exposure.value = value;
		},
		dispose() {
			target.dispose();
			quad.dispose();
			for (const layer of layers) {
				layer.material.uniforms.map.value.dispose();
				layer.material.dispose();
			}
			screen.uniforms.depthMap.value.dispose();
			screen.dispose();
		},
	};
}
