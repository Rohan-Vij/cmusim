// The boxes the temporal resolve gets for moving vehicles: matrices of this frame and the one before.
//   node --test src/npc/cars/tests/mask.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { MaskBoxes } from '../mask.ts';

test('mask boxes keep the frame before, per vehicle', () => {
  const m = new MaskBoxes(8, 4);
  const put = (key, tick, x) => m.add(key, tick, x, 0, 0, 0, 1, 0, 0, 2, 1.5, 4.5);
  const now = () => m.mesh.instanceMatrix.array, was = () => m.mesh.geometry.getAttribute('instanceMatrixWas').array;
  m.begin(); put(0, 1, 10); put(2, 1, 50); m.end();
  assert.equal(m.mesh.count, 2);
  assert.equal(was()[12], 10, 'first seen: no motion');
  assert.ok(now()[13] >= 0, 'nothing of the road inside');
  // the rows change places: each still finds its own past
  m.begin(); put(2, 2, 52); put(0, 2, 11); m.end();
  assert.deepEqual([now()[12], was()[12], now()[28], was()[28]], [52, 50, 11, 10]);
  m.begin(); put(0, 4, 20); m.end();
  assert.equal(was()[12], 20, 'out of view for a frame: no motion');
  m.forget(0); m.begin(); put(0, 5, 90); m.end();
  assert.equal(was()[12], 90, 'another vehicle in the slot: no motion');
  m.begin(); m.end();
  assert.equal(m.mesh.visible, false);
});
