import assert from 'node:assert/strict';
import { test } from 'node:test';
import { LinearMipmapLinearFilter, RepeatWrapping } from 'three';
import { rainCrossesCell } from './world-rain.mjs';
import { woolMap } from './world-wool.mjs';

test('rain rejects crossing and grazing streaks even if neither endpoint enters a cell', () => {
	const cells = [{ left: .1, right: .2, bottom: .3, top: .4 }, { left: .5, right: .6, bottom: .4, top: .5 }];
	assert.equal(rainCrossesCell({ x: .15, y: .29 }, { x: .15, y: .41 }, cells), true);
	assert.equal(rainCrossesCell({ x: .2, y: .29 }, { x: .23, y: .30 }, cells), true);
	assert.equal(rainCrossesCell({ x: .3, y: .28 }, { x: .32, y: .43 }, cells), false);
	assert.equal(rainCrossesCell({ x: .55, y: .39 }, { x: .56, y: .47 }, cells), true);
});

test('the cached wool map has mipmaps and distinct contrast and roughness channels', () => {
	const tex = woolMap();
	assert.equal(tex, woolMap());
	assert.ok(tex.isDataTexture && tex.generateMipmaps);
	assert.equal(tex.wrapS, RepeatWrapping);
	assert.equal(tex.wrapT, RepeatWrapping);
	assert.equal(tex.minFilter, LinearMipmapLinearFilter);
	const { data } = tex.image;
	const weave = new Set(), roughness = new Set();
	for (let i = 0; i < data.length; i += 4) {
		weave.add(data[i]);
		roughness.add(data[i + 1]);
	}
	assert.ok(weave.size > 40 && roughness.size > 30);
	assert.notDeepEqual(weave, roughness);
});
