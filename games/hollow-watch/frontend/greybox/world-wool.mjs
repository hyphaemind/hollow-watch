import * as T from 'three';
import { tileNoise } from './world-textures.mjs';

let cloth;
export function woolMap() {
	if (cloth) return cloth;
	const size = 128;
	const pixels = new Uint8Array(size * size * 4);
	for (let y = 0, i = 0; y < size; y++) for (let x = 0; x < size; x++, i += 4) {
		const u = x / size, v = y / size;
		const slub = tileNoise(u, v, 9, 29);
		const fibre = tileNoise(u * 4, v, 20, 113);
		const twill = Math.cos(2 * Math.PI * (u * 16 + v * 24) + fibre * .65);
		pixels[i] = 119 + 48 * slub + 43 * fibre + 26 * twill;
		pixels[i + 1] = 161 + 52 * slub + 16 * fibre - 12 * twill;
		pixels[i + 2] = pixels[i];
		pixels[i + 3] = 255;
	}
	cloth = new T.DataTexture(pixels, size, size);
	cloth.wrapS = cloth.wrapT = T.RepeatWrapping;
	cloth.generateMipmaps = true;
	cloth.minFilter = T.LinearMipmapLinearFilter;
	cloth.magFilter = T.LinearFilter;
	cloth.needsUpdate = true;
	return cloth;
}

// Two batches share a single sample: R is heathered wool, G its roughness.
// The lobe approximates the street lamps without paying for any more scene lights.
export function investigatorMaterial() {
	const material = new T.MeshBasicMaterial({ map: woolMap(), vertexColors: true, toneMapped: false, fog: false, side: T.DoubleSide });
	material.onBeforeCompile = shader => {
		const varyings = 'varying vec3 clothNormal;\nvarying vec3 clothFinish;\n';
		shader.vertexShader = 'attribute vec3 finish;\n' + varyings + shader.vertexShader.replace('#include <begin_vertex>', `
			#include <begin_vertex>
			clothNormal = normalMatrix * normal;
			clothFinish = finish;
		`);
		shader.fragmentShader = varyings + shader.fragmentShader.replace('#include <map_fragment>', `
			vec2 weave = texture2D(map, vMapUv).rg;
			diffuseColor.rgb *= mix(1.0, mix(0.35, 1.34, weave.r), clothFinish.x);
		`).replace('#include <envmap_fragment>', `
			vec3 n = normalize(clothNormal) * (gl_FrontFacing ? 1.0 : -1.0);
			float incidence = max(dot(n, vec3(0.56, 0.32, 0.764)), 0.0);
			float rough = mix(clothFinish.y, weave.g, clothFinish.x);
			float glint = pow(incidence, mix(86.0, 6.0, rough)) * (1.0 - 0.82 * rough) * clothFinish.z;
			outgoingLight += glint * vec3(0.87, 0.65, 0.43);
		`);
	};
	return material;
}
