import assert from 'node:assert/strict';
import { test } from 'node:test';
import { RepeatWrapping, SRGBColorSpace } from 'three';
import { harborTile, tileNoise } from './world-textures.mjs';

test('procedural noise wraps in both axes, including negative UVs', () => {
	const value = tileNoise(-.27, .37, 8, 19);
	assert.ok(Math.abs(value - tileNoise(.73, -.63, 8, 19)) < 1e-12);
	assert.ok(value >= 0 && value <= 1);
});

test('offline cladding is cached, wrapped, mipmapped, and distinct by surface', () => {
	const brick = harborTile('brick');
	const ground = harborTile('cobblestone');
	assert.equal(harborTile('brick'), brick);
	assert.equal(brick.map.image.width, 256);
	assert.equal(brick.map.wrapS, RepeatWrapping);
	assert.equal(brick.map.colorSpace, SRGBColorSpace);
	assert.equal(brick.map.generateMipmaps, true);
	assert.notDeepEqual(brick.map.image.data, ground.map.image.data);
	assert.ok(ground.bumpMap && ground.roughnessMap);
});
