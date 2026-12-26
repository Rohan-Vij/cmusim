import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { cutHole } from '../../terrainHole.ts';

/** an 8 x 8 grid of 1 m cells over a bumpy field, wound upward (+y) */
function field(height) {
  const pos = [], nrm = [], idx = [], n = 9;
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { pos.push(i, height(i, j), -j); nrm.push(0, 32767, 0, 0); }
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, b = a + 1, c = a + n, e = c + 1; idx.push(a, b, e, a, e, c); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Int16Array(nrm), 4, true));
  g.setIndex(new THREE.BufferAttribute(new Uint16Array(idx), 1));
  return g;
}
/** [plan area, summed signed area is positive for every triangle, boundary edges used once] */
function measure(g) {
  const p = g.attributes.position, ix = g.index.array, edges = new Map();
  let area = 0, down = 0;
  for (let t = 0; t < ix.length; t += 3) {
    const [a, b, c] = [ix[t], ix[t + 1], ix[t + 2]];
    const s = ((p.getX(b) - p.getX(a)) * -(p.getZ(c) - p.getZ(a)) + (p.getZ(b) - p.getZ(a)) * (p.getX(c) - p.getX(a))) / 2;
    area += s;
    if (s < -1e-6) down++;
    for (const [u, v] of [[a, b], [b, c], [c, a]]) { const k = u < v ? `${u},${v}` : `${v},${u}`; edges.set(k, (edges.get(k) ?? 0) + 1); }
  }
  return { area, down, over: [...edges.values()].filter((n) => n > 2).length, open: [...edges].filter(([, n]) => n === 1).map(([k]) => k.split(',').map(Number)) };
}
const inside = (h, x, y) => { const rx = x - h.x, ry = y - h.y, u = rx * h.dx + ry * h.dy, v = h.dx * ry - h.dy * rx; return u > h.u0 + 1e-4 && u < h.u1 - 1e-4 && Math.abs(v) < h.half - 1e-4; };

test('a turned box is cut exactly, without cracks or flipped triangles', () => {
  const c = Math.cos(0.4), s = Math.sin(0.4), h = { x: 2.3, y: 2.1, dx: c, dy: s, u0: 0, u1: 3.3, half: 1.2, zTop: 50 };
  const g = field((i, j) => Math.sin(i) + Math.cos(j * 1.3));
  assert.equal(cutHole(g, h), true);
  const m = measure(g);
  assert.ok(Math.abs(m.area - (64 - 3.3 * 2.4)) < 1e-3, `area ${m.area}`);
  assert.equal(m.down, 0);
  assert.equal(m.over, 0);
  // every open edge lies on the field's border or on the hole's own edge: anything else would be a crack
  const p = g.attributes.position;
  for (const [a, b] of m.open) {
    const x = (p.getX(a) + p.getX(b)) / 2, y = -(p.getZ(a) + p.getZ(b)) / 2;
    const border = Math.min(x, y, 8 - x, 8 - y) < 1e-5, rx = x - h.x, ry = y - h.y, u = rx * c + ry * s, v = Math.abs(c * ry - s * rx);
    const rim = Math.min(Math.abs(u), Math.abs(u - 3.3), Math.abs(v - 1.2)) < 1e-4;
    assert.ok(border || rim, `crack at ${x}, ${y}`);
  }
  for (let t = 0; t < g.index.count; t += 3) {
    const v = [0, 1, 2].map((k) => g.index.getX(t + k)), x = v.reduce((q, k) => q + p.getX(k), 0) / 3, y = -v.reduce((q, k) => q + p.getZ(k), 0) / 3;
    assert.ok(!inside(h, x, y));
  }
});

test('ground above the top stays; a tile the box misses is left alone', () => {
  const h = { x: 2, y: 4, dx: 1, dy: 0, u0: 0, u1: 4, half: 1, zTop: 5 };
  const g = field((i) => (i < 4 ? 0 : 10)); // steps up between x = 3 and 4: crosses 5 m at x = 3.5
  assert.equal(cutHole(g, h), true);
  assert.ok(Math.abs(measure(g).area - (64 - 1.5 * 2)) < 1e-3);
  const far = field(() => 0), before = far.index;
  assert.equal(cutHole(far, { ...h, x: 100 }), false);
  assert.equal(far.index, before);
});
