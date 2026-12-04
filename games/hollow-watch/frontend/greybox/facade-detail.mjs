// Projecting architecture for the three facades: cornice, parapet, piers, hoods,
// downpipes, hanging signs and door awnings. Every piece is placed from the frame, so
// it follows both camera poses and the enlarged phone openings without new numbers.

// The scene's opening surround is 2.5% larger than the opening; detail clears that, not
// just the bare hole, so no frame edge is ever hidden.
const RIM = 1.025;
// Normalised screen gap between any piece and a keep-out, about 1 px at 720 p.
const GAP = .001;
// Fallback depths for each element, largest first. The side walls are seen almost along
// their length, so a piece that clears at full depth on the front can slide across an
// opening there; the first scale that clears everything is kept.
const SCALES = [1, .75, .55, .4, .28];
// Sill drop below a window, as built by scene.mjs.
const SILL = .08;
const CORNICE = .24, PARAPET = .5, PIPE = .045;
const fract = x => x - Math.floor(x);
const tone = i => .86 + .14 * fract(Math.sin(i * 12.9898) * 43758.5453);

const grow = (q, k) => {
	const c = q.reduce((v, p) => [v[0] + p[0] / 4, v[1] + p[1] / 4], [0, 0]);
	return q.map(p => [c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k]);
};
const rect = ([l, t, r, b]) => [[l, t], [r, t], [r, b], [l, b]];
const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
function hull(points) {
	const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
	const chain = list => list.reduce((h, p) => {
		while (h.length > 1 && cross(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop();
		h.push(p);
		return h;
	}, []);
	const lower = chain(sorted), upper = chain(sorted.reverse());
	return [...lower.slice(0, -1), ...upper.slice(0, -1)];
}
// Separating axis test for two convex polygons.
export function apart(a, b, gap = 0) {
	return [a, b].some(poly => poly.some((p, i) => {
		const q = poly[(i + 1) % poly.length];
		const nx = q[1] - p[1], ny = p[0] - q[0], len = Math.hypot(nx, ny);
		if (len < 1e-12) return false;
		const span = list => list.map(([x, y]) => (x * nx + y * ny) / len);
		const [s, t] = [span(a), span(b)];
		return Math.min(...s) > Math.max(...t) + gap || Math.min(...t) > Math.max(...s) + gap;
	}));
}

export function facadeDetail({ T, f, material }) {
	const up = new T.Vector3(0, 1, 0);
	const screen = p => {
		const v = p.clone().project(f.camera);
		return [(v.x + 1) / 2, (1 - v.y) / 2];
	};
	const keepOut = [...f.anchors.map(a => grow(a.opening, RIM)), rect(f.spec.hero.bbox), rect(f.spec.ui.hud)];
	const clear = piece => {
		const h = hull(piece.map(screen));
		return keepOut.every(k => apart(h, k, GAP));
	};

	const buckets = new Map();
	let count = 0;
	// One mesh per role across all three walls: each also draws in the shadow pass, and
	// the scene has fifteen draw calls of headroom.
	const bucket = role => {
		if (!buckets.has(role)) buckets.set(role, { role, pieces: [], parts: {} });
		return buckets.get(role);
	};
	const tally = (wall, role, kind) => {
		const parts = bucket(role).parts[wall] ??= {};
		parts[kind] = (parts[kind] ?? 0) + 1;
	};
	// Parts are [role, eight corners, kind], or null when the element has no room. The
	// element is counted once, on the mesh of its first part. Returns the scale used,
	// or 0 if none cleared.
	const fit = (wall, build) => {
		for (const k of SCALES) {
			const parts = build(k);
			if (!parts?.every(([, points]) => clear(points))) continue;
			for (const [role, points, kind] of parts) bucket(role).pieces.push({ points, kind, wall, tone: tone(count++) });
			tally(wall, parts[0][0], parts[0][2]);
			return k;
		}
		return 0;
	};

	for (const wall of ['left', 'front', 'right']) {
		// The wall as (s, y): metres along it from its screen-left edge, and world height.
		// The walls are vertical planes, so u x up is the face normal toward the street.
		const q = f.walls[wall].map(p => f.surface(wall, p));
		const origin = q[0].clone().setY(0);
		const u = q[1].clone().sub(q[0]).setY(0).normalize();
		const n = new T.Vector3().crossVectors(u, up);
		const along = p => p.clone().sub(origin).dot(u);
		const line = (a, b) => x => a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0]);
		const at = (x, y, d) => origin.clone().addScaledVector(u, x).setY(y).addScaledVector(n, d);
		const length = along(q[1]);
		const head = line([0, q[0].y], [length, q[1].y]);
		const ground = line([0, q[3].y], [length, q[2].y]);
		const front = wall === 'front';
		// Sign of s pointing away from the camera along a side wall.
		const away = q[0].distanceTo(f.camera.position) < q[1].distanceTo(f.camera.position) ? 1 : -1;
		const masonry = wall === 'left' ? 'plaster' : 'brick';

		const ops = f.anchors.filter(a => a.wall === wall).map(a => {
			const [tl, tr, br, bl] = a.corners.map(p => [along(p), p.y]);
			return { a, tl, tr, top: line(tl, tr), bottom: line(bl, br), width: tr[0] - tl[0], height: tl[1] - bl[1] };
		});
		const columns = [...new Set(ops.map(o => o.a.column))].sort((a, b) => a - b).map(c => {
			const list = ops.filter(o => o.a.column === c);
			return { c, s0: Math.min(...list.map(o => o.tl[0])), s1: Math.max(...list.map(o => o.tr[0])) };
		});
		// Solid wall beside and between the opening columns, as [start, end] in s.
		const gaps = [[0, columns[0].s0], ...columns.slice(1).map((c, i) => [columns[i].s1, c.s0]), [columns.at(-1).s1, length]];
		const columnOf = o => columns.findIndex(c => c.c === o.a.column);
		const sideRoom = o => Math.min(...[columnOf(o), columnOf(o) + 1].map(i => gaps[i][1] - gaps[i][0]));
		const above = o => ops.find(p => p.a.column === o.a.column && p.a.row === o.a.row - 1);
		const block = (quad, d0, d1) => [...quad.map(([x, y]) => at(x, y, d0)), ...quad.map(([x, y]) => at(x, y, d1))];
		const level = (s0, s1, y0, y1) => [[s0, y1], [s1, y1], [s1, y0], [s0, y0]];
		// A band whose bottom follows a sloped line, as the side-wall openings do.
		const band = (s0, s1, base, h0, h1) => [[s0, base(s0) + h1], [s1, base(s1) + h1], [s1, base(s1) + h0], [s0, base(s0) + h0]];
		const strip = (s0, s1, lower, upper) => [[s0, upper(s0)], [s1, upper(s1)], [s1, lower(s1)], [s0, lower(s0)]];

		// Hoods: a projecting stone lintel with a thin drip cap, over every opening. The
		// side-wall heads run steeply across the screen, so a fallback lifts the hood too.
		const hoodTop = new Map();
		for (const o of ops) {
			const over = above(o);
			const room = over ? Math.min(...[o.tl[0], o.tr[0]].map(x => over.bottom(x) - SILL - o.top(x))) : Infinity;
			const reach = Math.min(o.width * .07 + .03, sideRoom(o) * .3);
			let crown = null;
			fit(wall, k => {
				const gap = .035 + o.height * (RIM - 1) / 2 + .05 * (1 / k - 1);
				const lintel = Math.min(Math.max(o.height * .12, .08), .2, o.a.row === 2 ? room * .28 : (room - gap) * .55);
				const s0 = o.tl[0] - reach * k, s1 = o.tr[0] + reach * k;
				crown = x => o.top(x) + gap + lintel + .035;
				return lintel < .04 ? null : [
					['slate', block(band(s0, s1, o.top, gap, gap + lintel), 0, .075 * k), 'hood'],
					['slate', block(band(s0 - .03 * k, s1 + .03 * k, o.top, gap + lintel, gap + lintel + .035), 0, .11 * k), 'hood'],
				];
			}) && hoodTop.set(o, crown);
			if (o.a.row !== 2 || !hoodTop.has(o)) continue;
			// Door awning: a corrugated iron canopy sloping off the wall above the lintel.
			const base = x => hoodTop.get(o)(x) + .03;
			const spare = over ? Math.min(...[o.tl[0], o.tr[0]].map(x => over.bottom(x) - SILL - base(x))) : .6;
			const rise = Math.min(spare * .55, .3);
			fit(wall, k => {
				const out = .62 * k, s0 = o.tl[0] - reach, s1 = o.tr[0] + reach;
				const sheet = [at(s0, base(s0) + rise, 0), at(s1, base(s1) + rise, 0),
					at(s1, base(s1) + rise * .25, out), at(s0, base(s0) + rise * .25, out)];
				return [['rusted_metal', [...sheet, ...sheet.map(p => p.clone().setY(p.y - .035))], 'awning']];
			});
		}

		// Piers on the solid strips. The front has one per gap: corner piers carrying the
		// downpipes, inner piers carrying the signs. A side wall's only strips are its ends:
		// the near one wraps the corner, the far one carries a pipe and the blade sign.
		const piers = gaps.map(([g0, g1], i) => {
			const width = g1 - g0, edge = i === 0 || i === gaps.length - 1;
			if (front) {
				if (!edge) return { s0: g0 + width * .3, s1: g1 - width * .3, sign: 'board' };
				return i === 0 ? { s0: g0 - .1, s1: g0 + width * .55, pipe: .5 } : { s0: g1 - width * .55, s1: g1 + .1, pipe: .5 };
			}
			const near = (i === 0) === (away === 1);
			if (near) {
				const wrap = Math.min(.3, Math.max(width, .2));
				return i === 0 ? { s0: g0 - wrap, s1: g0, corner: true } : { s0: g1, s1: g1 + wrap, corner: true };
			}
			// Pipe at the end of the pier away from the opening, sign at the end beside it.
			return i === 0 ? { s0: g0, s1: g0 + width * .6, pipe: .25, sign: 'blade', at: .78 }
				: { s0: g1 - width * .6, s1: g1, pipe: .75, sign: 'blade', at: .22 };
		});

		// Cornice line: at the wall head where the wall is tall enough, raised clear of
		// the top hoods where it is not, which is the far end of the side walls.
		const tops = ops.filter(o => o.a.row === 0);
		const seat = x => Math.max(head(x) - CORNICE, ...tops.map(o => (hoodTop.get(o)?.(x) ?? o.top(x) + .1) + .04));
		const ends = [seat(0), seat(length)];
		const cornice = x => ends[0] + (ends[1] - ends[0]) * x / length;
		// Run past the corners so the wall heads read as returns, not cut card.
		const c0 = Math.min(front ? -.22 : 0, ...piers.map(p => p.s0 - .04));
		const c1 = Math.max(length + (front ? .22 : 0), ...piers.map(p => p.s1 + .04));
		const crown = lift => x => Math.max(head(x), ...tops.map(o => o.top(x) + .02 + lift));
		if (Math.max(cornice(0) - crown(0)(0), cornice(length) - crown(0)(length)) > .015) {
			// Fill between the wall head and a raised cornice, so no sky shows under it.
			fit(wall, k => {
				const from = crown(.05 * (1 / k - 1));
				return [[masonry, block(strip(c0, c1, from, x => Math.max(cornice(x), from(x) + .01)), -.3 * k, .03), 'frieze']];
			});
		}
		// The roof pieces run back into the building so the corners read solid; on the
		// side walls that depth drops toward the top windows, so the fallback thins it.
		fit(wall, k => [
			['slate', block(band(c0, c1, cornice, 0, CORNICE * .4), -.3 * k, .08), 'cornice'],
			['slate', block(band(c0, c1, cornice, CORNICE * .4, CORNICE), -.3 * k, .16), 'cornice'],
		]);
		const roof = x => cornice(x) + CORNICE;
		fit(wall, k => [
			[masonry, block(band(c0 + .04, c1 - .04, roof, 0, PARAPET), -.4 * k, .035 * k), 'parapet'],
			['slate', block(band(c0, c1, roof, PARAPET, PARAPET + .07), -.45 * k, .08 * k), 'parapet'],
		]);
		// Silhouette breaks: a raised name panel over the centre bay and chimney stacks
		// set back on the roof, so the roofline is not one ruled edge against the sky.
		if (front) {
			const mid = columns[Math.floor(columns.length / 2)];
			fit(wall, () => [
				[masonry, block(band(mid.s0 - .1, mid.s1 + .1, roof, PARAPET, PARAPET + .38), -.4, .035), 'pediment'],
				['slate', block(band(mid.s0 - .14, mid.s1 + .14, roof, PARAPET + .38, PARAPET + .45), -.45, .08), 'pediment'],
			]);
		}
		const stacks = piers.filter(p => p.sign).map(p => (p.s0 + p.s1) / 2);
		for (const x of stacks) {
			const y = Math.max(roof(x - .3), roof(x + .3)) + PARAPET;
			fit(wall, k => [
				[masonry, block(level(x - .3, x + .3, y - .02, y + .75), -.4 - .9 * k, -.4), 'chimney'],
				['slate', block(level(x - .34, x + .34, y + .75, y + .83), -.44 - .9 * k, -.36), 'chimney'],
			]);
		}

		for (const p of piers) {
			// The hero and the HUD sit over the street, so a pier or pipe stops above them.
			const footing = (d0, d1) => {
				const reach = [p.s0 - .2, p.s1 + .2].flatMap(x => [d0, d1].map(d => screen(at(x, ground(x), d))[0]));
				const [lo, hi] = [Math.min(...reach), Math.max(...reach)];
				const limit = Math.min(1, ...[f.spec.hero.bbox, f.spec.ui.hud].filter(([l, , r]) => r > lo && l < hi).map(b => b[1] - GAP * 8));
				return x => Math.max(ground(x), f.surface(wall, [screen(at(x, ground(x), 0))[0], limit]).y);
			};
			const cap = (s0, s1, d0, d1, foot, kind) => [
				['slate', block(strip(s0, s1, foot, () => Math.min(foot(s0), foot(s1)) + .38), d0, d1), kind],
				['slate', block(band(s0, s1, cornice, -.14, 0), d0, d1), kind],
			];
			if (p.corner) {
				// The near end is seen almost edge-on, so anything standing proud of the face
				// there slides across the first openings. The corner takes its volume as a
				// return running back into the building, with the pipe on the end face.
				const outer = away === 1 ? p.s0 : p.s1, inner = away === 1 ? p.s1 : p.s0;
				const corner = (k, clamp) => {
					const deep = .45 * k, foot = clamp ? footing(-deep - .1, 0) : ground;
					const tube = (a, b, y0, y1, d0, d1) => block(level(outer - away * a, outer - away * b, y0, y1), d0, d1);
					const mid = -deep / 2, top = cornice(outer) - .16, x = outer - away * (PIPE + .015);
					return [
						[masonry, block(strip(outer, inner, foot, cornice), -deep, 0), 'corner'],
						...cap(outer - away * .02, inner, -deep - .02, 0, foot, 'corner'),
						['rusted_metal', tube(.015, .015 + 2 * PIPE, foot(x) + .12, top, mid - PIPE, mid + PIPE), 'downpipe'],
						['rusted_metal', tube(.005, .2, top, top + .16, mid - .1, mid + .1), 'downpipe'],
						['rusted_metal', tube(.015, .015 + 2 * PIPE + .05 + .1 * k, foot(x), foot(x) + .12, mid - PIPE, mid + PIPE), 'downpipe'],
					];
				};
				// The pipe is its own element even though it is placed with its corner.
				if (fit(wall, k => corner(k, false)) || fit(wall, k => corner(k, true))) tally(wall, 'rusted_metal', 'downpipe');
				continue;
			}
			const foot = footing(0, .4);
			const pipe = (x, d, k) => {
				const top = cornice(x) - .16;
				return [
					['rusted_metal', block(level(x - PIPE, x + PIPE, foot(x) + .12, top), d, d + 2 * PIPE), 'downpipe'],
					['rusted_metal', block(level(x - .1, x + .1, top, top + .16), d - .01, d + .19), 'downpipe'],
					['rusted_metal', block(level(x - PIPE, x + PIPE, foot(x), foot(x) + .12), d, d + 2 * PIPE + .05 + .1 * k), 'downpipe'],
				];
			};
			// Pier with a stone plinth and cap, and the pipe it carries.
			const depth = fit(wall, k => {
				const d = .09 * k;
				return [
					[masonry, block(strip(p.s0, p.s1, foot, cornice), 0, d), 'pier'],
					...cap(p.s0 - .02, p.s1 + .02, 0, d + .03, foot, 'pier'),
					...p.pipe === undefined ? [] : pipe(p.s0 + (p.s1 - p.s0) * p.pipe, d + .012, k),
				];
			}) * .09;
			if (depth && p.pipe !== undefined) tally(wall, 'rusted_metal', 'downpipe');
			if (!p.sign || !depth) continue;

			// Hanging signs on L-brackets: boards parallel to the front, so the frontal camera
			// sees their face; blades square to the side walls, seen along their length.
			const beside = ops.filter(o => o.a.row === 1).sort((a, b) =>
				Math.min(Math.abs(a.tr[0] - p.s0), Math.abs(a.tl[0] - p.s1)) - Math.min(Math.abs(b.tr[0] - p.s0), Math.abs(b.tl[0] - p.s1)))[0];
			const xs = p.s0 + (p.s1 - p.s0) * (p.at ?? .5);
			const top = beside.top(xs) - beside.height * .05, drop = beside.height * .55;
			fit(wall, k => {
				const out = depth + .38 * k;
				if (p.sign === 'board') {
					const half = (p.s1 - p.s0) * .75;
					const edge = Math.min(half * .20, .032);
					return [
						['clapboard', block(level(xs - half, xs + half, top - drop, top - .08), out - .04, out), 'sign'],
						...[[top - drop, top - drop + .026], [top - .106, top - .08]].map(([lo, hi]) =>
							['rusted_metal', block(level(xs - half, xs + half, lo, hi), out, out + .012), 'sign']),
						...[xs - half, xs + half - edge].map(x =>
							['rusted_metal', block(level(x, x + edge, top - drop, top - .08), out, out + .012), 'sign']),
						...[xs - half * .7, xs + half * .7].flatMap(x => [
							['rusted_metal', block(level(x - .015, x + .015, top - .02, top + .015), depth, out + .02), 'sign'],
							['rusted_metal', block(level(x - .03, x + .03, top - .22, top + .06), depth, depth + .02), 'sign'],
							['rusted_metal', block(level(x - .008, x + .008, top - .08, top - .02), out - .025, out - .015), 'sign'],
						]),
					];
				}
				const blade = (d0, d1, y0, y1, t) => block(level(xs - t, xs + t, y0, y1), d0, d1);
				return [
					['clapboard', blade(depth + .08 * k, out, top - drop, top - .02, .02), 'sign'],
					['rusted_metal', blade(depth + .08 * k, out, top - drop, top - drop + .023, .025), 'sign'],
					['rusted_metal', blade(depth, out + .02, top - .02, top + .015, .012), 'sign'],
					['rusted_metal', blade(depth, depth + .02, top - .24, top + .06, .03), 'sign'],
				];
			});
		}
	}

	const objects = [];
	let triangles = 0;
	const materials = new Map();
	const surface = role => {
		if (!materials.has(role)) materials.set(role, material(role, { side: T.FrontSide, tint: role === 'plaster' ? '#5d6260' : null }));
		return materials.get(role);
	};
	for (const { role, pieces, parts } of buckets.values()) {
		const geometry = merge(T, pieces);
		const mesh = new T.Mesh(geometry, surface(role));
		mesh.name = `facade_${role}`;
		// Vertex ranges of each block, so a check can test pieces rather than the
		// merged bounds, which span the whole street.
		mesh.userData = { role, parts, pieces: geometry.userData.pieces };
		mesh.castShadow = mesh.receiveShadow = true;
		objects.push(mesh);
		triangles += geometry.index.count / 3;
	}
	return { objects, triangles };
}

// One BufferGeometry per role. Every face gets its own four vertices so the
// normals stay flat, and the piece's centre decides which way each face looks, so a
// sloped or sheared block never renders inside out.
function merge(T, pieces) {
	const position = [], normal = [], uv = [], color = [], index = [];
	const faces = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]];
	const e1 = new T.Vector3(), e2 = new T.Vector3(), n = new T.Vector3(), mid = new T.Vector3();
	const uAxis = new T.Vector3(), vAxis = new T.Vector3(), helper = new T.Vector3();
	const ranges = [];
	for (const { points, tone, kind, wall } of pieces) {
		const start = position.length / 3;
		const centre = points.reduce((v, p) => v.add(p), new T.Vector3()).multiplyScalar(1 / points.length);
		for (const face of faces) {
			let quad = face.map(i => points[i]);
			n.crossVectors(e1.subVectors(quad[1], quad[0]), e2.subVectors(quad[2], quad[0]));
			if (n.lengthSq() < 1e-14) n.crossVectors(e1.subVectors(quad[2], quad[0]), e2.subVectors(quad[3], quad[0]));
			if (n.lengthSq() < 1e-14) continue;
			mid.copy(quad[0]).add(quad[1]).add(quad[2]).add(quad[3]).multiplyScalar(.25);
			if (n.dot(mid.sub(centre)) < 0) {
				quad = [quad[0], quad[3], quad[2], quad[1]];
				n.negate();
			}
			n.normalize();
			helper.set(...(Math.abs(n.y) > .9 ? [1, 0, 0] : [0, 1, 0]));
			uAxis.crossVectors(helper, n).normalize();
			vAxis.crossVectors(n, uAxis);
			const first = position.length / 3;
			for (const p of quad) {
				position.push(p.x, p.y, p.z);
				normal.push(n.x, n.y, n.z);
				// Planar UV in metres; the host material decides the tiling.
				uv.push(p.dot(uAxis), p.dot(vAxis));
				// Host materials may read vertex colour, and a missing attribute renders black.
				color.push(tone, tone, tone);
			}
			index.push(first, first + 1, first + 2, first, first + 2, first + 3);
		}
		ranges.push([start, position.length / 3 - start, kind, wall]);
	}
	const geometry = new T.BufferGeometry();
	geometry.setAttribute('position', new T.Float32BufferAttribute(position, 3));
	geometry.setAttribute('normal', new T.Float32BufferAttribute(normal, 3));
	geometry.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
	geometry.setAttribute('uv1', new T.Float32BufferAttribute(uv, 2));
	geometry.setAttribute('color', new T.Float32BufferAttribute(color, 3));
	geometry.setIndex(index);
	geometry.userData.pieces = ranges;
	geometry.computeBoundingBox();
	geometry.computeBoundingSphere();
	return geometry;
}
