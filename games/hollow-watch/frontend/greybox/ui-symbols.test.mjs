import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { buildTimeline } from './timeline.mjs';
import { symbolArt, symbolLabel } from './ui-symbols.mjs';

const { cases } = JSON.parse(readFileSync(new URL('../../mock/outcomes.json', import.meta.url)));

test('every symbol in every recorded grid and firing grid has distinct offline art', () => {
	const codes = new Set();
	for (const { events } of Object.values(cases)) {
		for (const step of buildTimeline(events)) {
			for (const grid of [step.grid, step.feature?.grid, step.boss?.firingGrid]) {
				for (const code of grid?.flat() ?? []) if (code != null) codes.add(code);
			}
		}
	}
	const drawings = new Set();
	for (const code of codes) {
		const art = symbolArt(code);
		assert.match(art.svg, /^<svg .*viewBox="0 0 48 48"/);
		assert.doesNotMatch(art.svg, /(?:<image|<script|(?:href|id)=)/i);
		assert.match(symbolLabel(code), new RegExp(`^${code}: `));
		drawings.add(art.svg);
	}
	assert.equal(drawings.size, codes.size);
	assert.equal(symbolArt(null), undefined);
	assert.equal(symbolArt('constructor'), undefined);
});

test('cell accessible label identifies independent recorded marks and excludes absent marks', () => {
	assert.equal(symbolLabel('W', { sticky: true, hole: 256, boost: 5 }), 'W: Risen Deckhand, sticky wild, bullet hole ×256, multiplier ×5');
	assert.equal(symbolLabel('Z3E', { scatter: true }), 'Z3E: Elder Lantern, recorded scatter');
	assert.equal(symbolLabel('Z3'), 'Z3: Lantern Bearer');
	assert.equal(symbolLabel('Q7'), 'Q7');
});
