// Engravings from the harbor's evidence plates. Shared ink strokes are cut into
// each silhouette; the enamel and brass mount are styled separately in CSS.
const metal = d => `<path class="etch-metal" d="${d}"/>`;
const ink = d => `<path class="etch-ink" d="${d}"/>`;
const line = d => `<path class="etch-line" d="${d}"/>`;
const ring = (x, y, r) => `<circle class="etch-ring" cx="${x}" cy="${y}" r="${r}"/>`;
const svg = body => `<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">${body}</svg>`;

const art = new Map(Object.entries({
	L1: ['Spent Shell', 'brass', metal('M12 32 30 10l8 6-17 22-3-2-2 3-8-6 2-3Z') +
		ink('m14 32 16-20m-12 23 16-20M27 14l8 6M12 29l9 7') + line('m30 8 5 1m2 1 4 5')],
	L2: ['Storm Lantern', 'amber', metal('M15 14h18l-3 5 2 15 4 4H12l4-4 2-15Z') +
		line('M18 14v-2a6 6 0 0 1 12 0v2') + ink('M18 34h12M19 19h10l1 13H18Z') +
		`<path class="etch-light" d="M24 21c1 4 5 5 3 8-1 3-6 3-7 0-1-2 3-4 4-8Z"/>`],
	L3: ['Torn Journal', 'copper', metal('m12 13 22-4 2 22-5-2-4 6-5-3-8 6-4-2Z') +
		ink('m15 14 2 20m2-16 12-3m-11 8 11-3m-11 8 7-2') + line('m16 38 19-5 3-4')],
	L4: ['Salt Ward Coin', 'silver', ring(24, 24, 15) + ring(24, 24, 12) +
		metal('M24 13l3 8 8 3-8 3-3 8-3-8-8-3 8-3Z') + ink('M24 18v12m-6-6h12') +
		line('M13 15l2-2m18 0 2 2m0 18-2 2m-18 0-2-2')],
	M1: ['Gull-Wing Horror', 'bone', metal('M5 13q12-4 17 8l2-4 2 4q5-12 17-8l-6 10-6 1-7 13-7-13-6-1Z') +
		ink('m11 15 6 6m-2-7 5 6m17-5-6 6m2-7-5 6m-7 5 3 6 3-6')],
	M2: ['Tide Crawler', 'verdigris', metal('M17 18q7-7 14 0l4 10-5 8H18l-5-8Zm-5 7L6 18l2-8 5 6 3-2-1 8Zm24 0 6-7-2-8-5 6-3-2 1 8Z') +
		line('m15 26-7 3-3 5m11-4-5 6-1 3m23-13 7 3 3 5m-11-4 5 6 1 3') + ink('M18 23q6-4 12 0m-12 4q6-3 12 0m-12 4h12')],
	M3: ['Bottom Feeder', 'juniper', metal('M7 32q3-12 18-14l8 2 5-5 1 12 4 7-10 3-6-2-7 4-5-4-6 1Z') +
		line('M25 21q1-14-9-11') + ring(15, 11, 2) + ink('M12 30q10-9 16-6l-4 7-5-4-2 6-4-2m17-2 3 1m1-3 3 2')],
	H1: ['Brine Priest', 'verdigris', metal('M24 7l9 11-3 6 7 13H11l7-13-3-6Z') +
		ink('M19 19h10M24 13v20m-4-9-4 9m12-9 4 9')],
	H2: ['Many-Mouthed Swarm', 'lilac', metal('M24 7l5 5 7-1 1 8 5 6-6 5-2 8-8-2-7 4-4-6-8-2 3-8-3-6 8-2 3-7Z') +
		ink('M12 23q5-8 10-2-3 5-10 2Zm13-7q4-6 9 0-5 4-9 0Zm-3 14q6-8 13-3-3 8-13 3Z')],
	H3: ['The Sunken Colossus', 'abyssal', metal('M8 34l5-13 4 1 1-12 6-3 6 3 1 12 4-1 5 13-9 3-7-3-7 3Z') +
		ink('m20 13-1 11-3 6m12-17 1 11 3 6m-11-8 3 4 3-4') + line('M7 39q5 3 11 0t12 0 11 0')],
	W: ['Risen Deckhand', 'oxblood', ring(24, 10, 3) +
		line('M24 13v23m-13-7-1 4q14 13 28 0l-1-4m-27 4 5-2m23 2-5-2') +
		metal('M8 16h32v14H8Z') + ink('m13 20 4 6 7-6 7 6 4-6')],
	Z1: ['Bloated Revenant', 'lichen', metal('M24 7l4 8 8-4-2 9 8 4-8 4 2 9-8-4-4 8-4-8-8 4 2-9-8-4 8-4-2-9 8 4Z') +
		ink('m18 20 5 4-5 5m12-9-5 4 5 5M23 15l2 6-3 6 3 6')],
	Z2: ['Hollow-Eyed Ghoul', 'lilac', metal('M9 33q1-17 15-24 14 7 15 24l-11-3-4 4-4-4Z') +
		ink('m15 22 7 1-2 4-4-1Zm18 0-7 1 2 4 4-1Zm-10 6h2') + line('M15 37h18m-15 3h12')],
	Z3: ['Lantern Bearer', 'violet', metal('M9 36q3-18 15-27 12 9 15 27l-11 3-4-4-4 4Z') +
		ink('m13 33 5-10m17 10-5-10m-10-6 4-4 4 4-4 4Z') +
		`<path class="etch-light" d="m24 22 5 3-2 8h-6l-2-8Z"/>` + ink('M24 25v5')],
	Z3E: ['Elder Lantern', 'gilt', line('M24 4v5m0 30v5M4 24h5m30 0h5M10 10l4 4m20 20 4 4m0-28-4 4M14 34l-4 4') +
		metal('m24 10 11 7-3 15-8 6-8-6-3-15Z') + ink('m15 19 9-4 9 4m-17 11h16m-11 4h6') +
		`<path class="etch-light" d="M24 18q8 8 0 12-8-4 0-12Z"/>`],
	Z4: ['Cracked Sigil', 'abyssal', ring(24, 24, 16) + metal('M25 8l12 25-12 6-14-7Z') +
		ink('m25 10-4 12 7 4-5 5 2 6m-9-8 4-8m10 0 4 8') + line('M9 24h3m24 0h3')],
}).map(([code, [name, finish, body]]) => [code, { name, finish, svg: svg(body) }]));

export const symbolArt = code => art.get(code);

export function symbolLabel(code, { sticky, hole, boost, scatter } = {}) {
	const name = symbolArt(code)?.name;
	return [name ? `${code}: ${name}` : code,
		sticky ? 'sticky wild' : null, hole == null ? null : `bullet hole ×${hole}`,
		boost == null ? null : `multiplier ×${boost}`, scatter ? 'recorded scatter' : null,
	].filter(Boolean).join(', ');
}
