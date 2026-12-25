// Moving box velocities (src/physics/boxes.ts), Node >= 22.18, no dependencies:
//   node --test src/physics/tests/boxes.test.mjs
// 1. a box moving in a straight line: velocityAt is its speed, everywhere on it
// 2. a box turning about its centre: a point off the centre moves at omega x r
// 3. no previous frame, an unknown id, or a stall longer than MAX_DT: zero velocity
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { MovingBoxes } from '../boxes.ts';

const near = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

test('straight motion', () => {
  const b = new MovingBoxes(), out = [0, 0];
  for (let k = 0; k < 3; k++) { b.clear(k * 0.1); b.add(7, 6.7 * k * 0.1, -2 * k * 0.1, 1, 0, 8, 1.5, 0, 4); }
  assert.ok(b.velocityAt(7, 1, 0.5, out));
  near(out[0], 6.7); near(out[1], -2);
});

test('turning', () => {
  const b = new MovingBoxes(), out = [0, 0], om = 0.3, dt = 0.05;
  b.clear(0); b.add(1, 0, 0, 1, 0, 8, 1.5, 0, 4);
  b.clear(dt); b.add(1, 0, 0, Math.cos(om * dt), Math.sin(om * dt), 8, 1.5, 0, 4);
  b.velocityAt(1, 5, 0, out);            // r = (5, 0): v = (-om * rz, om * rx)
  near(out[0], 0); near(out[1], om * 5, 1e-6);
  b.velocityAt(1, 0, 2, out);            // r = (0, 2)
  near(out[0], -om * 2, 1e-6); near(out[1], 0);
});

test('no velocity without a usable previous frame', () => {
  const b = new MovingBoxes(), out = [9, 9];
  b.clear(0); b.add(1, 0, 0, 1, 0, 8, 1.5, 0, 4);
  assert.ok(b.velocityAt(1, 0, 0, out)); near(out[0], 0); near(out[1], 0);
  assert.equal(b.velocityAt(2, 0, 0, out), false); near(out[0], 0);
  b.clear(5); b.add(1, 10, 0, 1, 0, 8, 1.5, 0, 4);   // 5 s later: a stall, not 2 m/s
  b.velocityAt(1, 10, 0, out); near(out[0], 0);
});

test('addAll takes another set in, velocities included, past the first allocation', () => {
  const train = new MovingBoxes(), all = new MovingBoxes();
  for (const t of [1, 1.1]) { train.clear(t); for (let i = 0; i < 20; i++) train.add(i, i * 20 + t * 10, 0, 1, 0, 8, 1.5, 0, 4); }
  all.clear(1.1);
  all.add(1000, 0, 50, 1, 0, 2, 1, 0, 1.5);
  all.addAll(train);
  const v = [0, 0];
  assert.equal(all.n, 21);
  assert.ok(all.velocityAt(19, 0, 0, v) && Math.abs(v[0] - 10) < 1e-6);
  assert.ok(all.toLocal(1000, 0, 50, v));
});
