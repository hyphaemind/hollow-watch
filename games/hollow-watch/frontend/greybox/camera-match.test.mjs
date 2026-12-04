import assert from 'node:assert/strict';
import test from 'node:test';
import * as cameraMatch from './camera-match.mjs';

const anchors = [{ id: 'c0_r0', x: 15, y: 20 }, { id: 'c1_r0', x: 100, y: 50 }];
const markers = [{ x: 14.5, y: 20 }, { x: 100, y: 51 }];

test('accepts distinct rendered markers within one pixel, independent of order', () => {
	assert.equal(typeof cameraMatch.compareMarkers, 'function', 'the H1 gate needs a raster-to-raster comparator');
	const compare = cameraMatch.compareMarkers(anchors, [...markers].reverse());
	assert.equal(compare.ok, true);
	assert.equal(compare.worst, 1);
});

test('rejects a marker shifted outside the allowance', () => {
	assert.equal(cameraMatch.compareMarkers(anchors, [markers[0], { x: 100, y: 51.01 }]).ok, false);
});

test('rejects missing, shared and extra markers', () => {
	assert.equal(cameraMatch.compareMarkers(anchors, [markers[0]]).ok, false);
	assert.equal(cameraMatch.compareMarkers(anchors, [...markers, { x: 300, y: 200 }]).ok, false);
	assert.equal(cameraMatch.compareMarkers([{ x: 15, y: 20 }, { x: 15.1, y: 20 }], markers).ok, false);
	assert.equal(cameraMatch.compareMarkers(anchors, []).ok, false);
});
