import * as T from 'three';

// Step 3 materials: CC0 PBR sets from ambientCG, applied on UV0 at real-world scale.
// Provenance is recorded in docs/ASSETS.md. The packs live outside the repository and
// the dev server maps them to /cc0, so the public preview build never carries them.
const ROOT = '/cc0/';
// Metres covered by one tile of the 1024 px map. Brick courses need to read as
// courses at the stop camera's distance, so the tile is sized to the masonry module
// rather than to the maximum texel density the map could support.
export const TILE = { brick: 1.3, plaster: 1.8, clapboard: 1.1, cobblestone: 1.6, slate: 1.2, rusted_metal: .9 };
const MAPS = [['color', 'map', T.SRGBColorSpace], ['normal', 'normalMap', T.NoColorSpace],
	['roughness', 'roughnessMap', T.NoColorSpace], ['ao', 'aoMap', T.NoColorSpace]];

export async function loadMaterials(roles = Object.keys(TILE)) {
	const loader = new T.TextureLoader();
	const manifest = await fetch(`${ROOT}materials.json`).then(r => r.ok ? r.json() : null).catch(() => null);
	if (!manifest) return null;
	const sets = await Promise.all(roles.map(async role => {
		const have = manifest[role]?.maps ?? {};
		const slots = {};
		await Promise.all(MAPS.map(async ([short, slot, space]) => {
			if (!have[short]) return;
			const texture = await loader.loadAsync(`${ROOT}${role}_${short}.jpg`);
			// Colour is sRGB; normal, roughness and occlusion are data and stay linear.
			texture.colorSpace = space;
			texture.wrapS = texture.wrapT = T.RepeatWrapping;
			texture.anisotropy = 4;
			slots[slot] = texture;
		}));
		return [role, slots];
	}));
	return { manifest, slots: Object.fromEntries(sets) };
}

export function surface(library, role, { side = T.FrontSide, tint = null } = {}) {
	const slots = library?.slots?.[role];
	if (!slots?.map) return null;
	const material = new T.MeshStandardMaterial({
		...slots, side, roughness: 1, metalness: role === 'rusted_metal' ? .55 : 0,
		// Per-vertex variation multiplies the albedo, so a full facade never shows
		// the same tile twice at the same brightness.
		vertexColors: true,
	});
	if (tint) material.color = new T.Color(tint);
	// Relief is the only thing that makes brick read as brick under a near-frontal
	// moon, so the normal is pushed well past unity.
	if (slots.normalMap) material.normalScale = new T.Vector2(2.4, 2.4);
	return material;
}

// A deterministic value noise in world space: the same wall always breaks up the
// same way, so a screenshot comparison stays stable between runs.
const hash = (x, y, z) => {
	const n = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453;
	return n - Math.floor(n);
};
const smooth = t => t * t * (3 - 2 * t);
function noise(x, y, z) {
	const [ix, iy, iz] = [Math.floor(x), Math.floor(y), Math.floor(z)];
	const [fx, fy, fz] = [smooth(x - ix), smooth(y - iy), smooth(z - iz)];
	let total = 0;
	for (let dx = 0; dx < 2; dx++) for (let dy = 0; dy < 2; dy++) for (let dz = 0; dz < 2; dz++) {
		const weight = (dx ? fx : 1 - fx) * (dy ? fy : 1 - fy) * (dz ? fz : 1 - fz);
		total += weight * hash(ix + dx, iy + dy, iz + dz);
	}
	return total;
}

/**
 * Planar UV0 in metres plus the variation colour, for a flat piece of geometry.
 * The basis comes from the piece's own averaged normal, so a wall, a reveal and a
 * sill each get their own unstretched projection without an authored unwrap.
 */
export function mapSurface(geometry, metresPerTile, { variation = .22, scale = .55 } = {}) {
	const position = geometry.getAttribute('position');
	if (!geometry.getAttribute('normal')) geometry.computeVertexNormals();
	const normals = geometry.getAttribute('normal');
	const average = new T.Vector3();
	for (let i = 0; i < normals.count; i++) average.add(new T.Vector3().fromBufferAttribute(normals, i));
	if (average.lengthSq() < 1e-9) average.set(0, 0, 1);
	average.normalize();
	// Any axis not parallel to the normal gives a stable in-plane basis.
	const helper = Math.abs(average.y) > .92 ? new T.Vector3(1, 0, 0) : new T.Vector3(0, 1, 0);
	const uAxis = new T.Vector3().crossVectors(helper, average).normalize();
	const vAxis = new T.Vector3().crossVectors(average, uAxis).normalize();
	const uv = new Float32Array(position.count * 2);
	const colors = new Float32Array(position.count * 3);
	const p = new T.Vector3();
	for (let i = 0; i < position.count; i++) {
		p.fromBufferAttribute(position, i);
		uv[i * 2] = p.dot(uAxis) / metresPerTile;
		uv[i * 2 + 1] = p.dot(vAxis) / metresPerTile;
		const shade = 1 - variation + variation * 2 * noise(p.x * scale, p.y * scale, p.z * scale);
		colors[i * 3] = colors[i * 3 + 1] = colors[i * 3 + 2] = shade;
	}
	geometry.setAttribute('uv', new T.BufferAttribute(uv, 2));
	// aoMap reads the second UV set; this geometry has one unwrap, so share it.
	geometry.setAttribute('uv1', new T.BufferAttribute(uv, 2));
	geometry.setAttribute('color', new T.BufferAttribute(colors, 3));
	return geometry;
}
