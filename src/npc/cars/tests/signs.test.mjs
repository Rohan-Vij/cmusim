// The buses' destination signs stand a little outside the body, on both of its models, and go with it on a slope.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { HERE } from './drive.mjs';
const { BusSigns } = await import('../busSigns.ts');
const { basis } = await import('../mask.ts');

/** the panels of a bus at the origin, seen from (cx, cz): middle, half along the text, half up */
function panels(cx, cz, gf = 0, gr = 0, roll = 0, pitch = 0, p = { x: 0, y: 0, hx: 0, hy: 1 }) {
  const s = Object.assign(Object.create(BusSigns.prototype), { n: 0, max: 9, data: new Float32Array(9 * 12), stand: new Float32Array(16) });
  s.add(0, p, 0, gf, gr, roll, pitch, -1e9, 1e9, 10, cx, cz);
  return Array.from({ length: s.n }, (_, i) => { const d = [...s.data.slice(i * 12, i * 12 + 12)]; return { c: d.slice(0, 3), a: d.slice(4, 7), b: d.slice(8, 11) }; });
}
const VIEWS = { front: [0, -20, 2, -1], side: [20, 0, 0, 1], rear: [0, 20, 2, 1] }; // where from, the axis it faces along and which way

/** triangles of a bus model: right, up, back (m) */
function body(lod) {
  const b = fs.readFileSync(path.join(HERE, '../../../../public/models/npc/vehicles.bin')), n = b.readUInt32LE(4), head = JSON.parse(b.subarray(8, 8 + n)), at = 8 + n;
  const [v, , i, ni] = head.models.bus[lod];
  return Array.from({ length: ni / 3 }, (_, t) => [0, 1, 2].map((e) => { const k = b.readUInt16LE(at + i + (t * 3 + e) * 2); return [0, 1, 2].map((c) => b.readInt16LE(at + v + k * 8 + c * 2) / head.scale); }));
}
/** how far out the body is at a point of the other two axes, towards `way` */
function outer(tris, axis, way, at) {
  const [a, c] = [0, 1, 2].filter((x) => x !== axis);
  let far = -1e9;
  for (const [A, B, C] of tris) {
    const d = (B[a] - A[a]) * (C[c] - A[c]) - (B[c] - A[c]) * (C[a] - A[a]);
    if (Math.abs(d) < 1e-9) continue;
    const u = ((at[a] - A[a]) * (C[c] - A[c]) - (at[c] - A[c]) * (C[a] - A[a])) / d, w = ((B[a] - A[a]) * (at[c] - A[c]) - (B[c] - A[c]) * (at[a] - A[a])) / d;
    if (u >= 0 && w >= 0 && u + w <= 1) far = Math.max(far, way * (A[axis] + u * (B[axis] - A[axis]) + w * (C[axis] - A[axis])));
  }
  return far;
}

test('each sign stands 2 to 80 mm outside the body, near and far, and faces outward', () => {
  for (const lod of ['lod0', 'lod1']) {
    const tris = body(lod);
    for (const [name, [cx, cz, axis, way]] of Object.entries(VIEWS)) {
      const seen = panels(cx, cz);
      assert.equal(seen.length, 1, name);
      const { c, a, b } = seen[0];
      const out = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
      assert.ok(out[axis] * way > 0, `${name} faces inward`);
      for (const u of [-0.95, 0, 0.95]) for (const w of [-0.95, 0, 0.95]) {
        const at = c.map((v, k) => v + a[k] * u + b[k] * w), gap = way * at[axis] - outer(tris, axis, way, at);
        assert.ok(gap > 0.002 && gap < 0.08, `${lod} ${name} at ${u},${w}: ${(gap * 1000).toFixed(0)} mm`);
      }
    }
  }
});

test('on a slope, rolling and braking, the signs stay where they are on the body', () => {
  const p = { x: 12, y: -7, hx: 0.6, hy: 0.8 }, gf = 0.09, gr = -0.04, roll = 0.03, pitch = -0.02, M = new Float32Array(16);
  basis(M, 0, p.x, 0, -p.y, p.hx, p.hy, gf, gr, 1, 1, 1);
  // as material.ts places a vertex: a rise with roll and pitch, then the matrix
  const put = ([x, y, z]) => { const h = y + roll * x + pitch * z; return [0, 1, 2].map((k) => M[k] * x + M[4 + k] * h + M[8 + k] * z + M[12 + k]); };
  for (const [name, [cx, cz]] of Object.entries(VIEWS)) {
    const [flat] = panels(cx, cz), far = put([cx, 0, cz]), [here] = panels(far[0], far[2], gf, gr, roll, pitch, p);
    for (const u of [-1, 1]) for (const w of [-1, 1]) {
      const want = put(flat.c.map((v, k) => v + flat.a[k] * u + flat.b[k] * w)), got = here.c.map((v, k) => v + here.a[k] * u + here.b[k] * w);
      assert.ok(Math.hypot(...want.map((v, k) => v - got[k])) < 0.001, `${name}: ${want} but ${got}`);
    }
  }
});
