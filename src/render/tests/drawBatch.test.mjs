// node --test src/render/tests/drawBatch.test.mjs
// A batch must draw exactly its members' triangles (world space), in every format it stores them in.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { batchKey, batchTwins, buildBatches, installMultiDraw } from '../drawBatch.ts';

const coloured = (g) => {
  g.clearGroups(); // (three's boxes come with one group per side)
  const n = g.getAttribute('position').count, c = new Float32Array(n * 3);
  for (let i = 0; i < n * 3; i++) c[i] = ((i * 37) % 101) / 100;
  return g.deleteAttribute('uv').setAttribute('color', new THREE.BufferAttribute(c, 3));
};
/** [position, normal, colour] of every corner of a member's visible triangles, in world space */
function corners(m) {
  const g = m.geometry, p = g.getAttribute('position'), n = g.getAttribute('normal'), c = g.getAttribute('color'), out = [];
  const total = g.index ? g.index.count : p.count, s = g.drawRange.start, e = Math.min(total, s + g.drawRange.count);
  for (let k = 0; k < (m.isInstancedMesh ? m.count : 1); k++) {
    const w = m.matrixWorld.clone(), tint = new THREE.Color(1, 1, 1);
    if (m.isInstancedMesh) { const i = new THREE.Matrix4(); m.getMatrixAt(k, i); w.multiply(i); if (m.instanceColor) m.getColorAt(k, tint); }
    const nm = new THREE.Matrix3().getNormalMatrix(w);
    for (let i = s; i < e; i++) {
      const v = g.index ? g.index.getX(i) : i;
      const N = new THREE.Vector3().fromBufferAttribute(n, v).applyMatrix3(nm).normalize();
      out.push([...new THREE.Vector3().fromBufferAttribute(p, v).applyMatrix4(w), ...N, c.getX(v) * tint.r, c.getY(v) * tint.g, c.getZ(v) * tint.b]);
    }
  }
  return out;
}
/** the same from the ranges a pass would draw */
function drawn(b, ids) {
  b.begin(1);
  for (const i of ids) b.push(1, i, 0);
  const m = b.end(1), v = b.views[1], g = m.geometry, p = g.getAttribute('position'), n = g.getAttribute('normal'), c = g.getAttribute('color'), out = [];
  const unit = g.index ? g.index.array.BYTES_PER_ELEMENT : 1;
  for (let k = 0; k < v.n; k++) for (let j = 0, s = k ? v.starts[k] / unit : v.starts[k]; j < v.counts[k]; j++) {
    const i = g.index ? g.index.getX(s + j) : s + j;
    out.push([p.getX(i), p.getY(i), p.getZ(i), n.getX(i), n.getY(i), n.getZ(i), c.getX(i), c.getY(i), c.getZ(i)]);
  }
  return out;
}
function same(a, b) {
  assert.equal(a.length, b.length);
  a.forEach((x, i) => x.forEach((y, k) => assert.ok(Math.abs(y - b[i][k]) < (k < 3 ? 1e-3 : k < 6 ? 0.012 : 1e-4), `corner ${i}.${k}: ${y} != ${b[i][k]}`)));
}
const place = (m, i) => { m.position.set(i * 40 - 60, i, 300 - i * 90); m.rotation.y = i * 0.7; m.updateMatrixWorld(true); return m; };

test('indexed and non-indexed meshes, any subset', () => {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true });
  for (const plain of [false, true]) {
    const list = Array.from({ length: 6 }, (_, i) => {
      const g = coloured(new THREE.BoxGeometry(1 + i, 2, 3));
      return place(new THREE.Mesh(plain ? g.toNonIndexed() : g, mat), i);
    });
    const [b, ...rest] = buildBatches(list);
    assert.equal(rest.length, 0);
    for (const ids of [[0, 1, 2, 3, 4, 5], [1, 4], [0, 2, 3]]) same(drawn(b, ids), ids.flatMap((i) => corners(b.members[i])));
  }
});

test('instanced meshes with a twin are written out, welded', () => {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true }), twin = mat.clone();
  batchTwins.set(mat, twin);
  const list = Array.from({ length: 5 }, (_, i) => {
    const im = new THREE.InstancedMesh(coloured(new THREE.CylinderGeometry(1, 1, 2, 7)).toNonIndexed(), mat, 3);
    for (let k = 0; k < 3; k++) { im.setMatrixAt(k, new THREE.Matrix4().makeRotationX(k).setPosition(k * 5, 0, i)); im.setColorAt(k, new THREE.Color(0.2 * k, 0.5, 1)); }
    return place(im, i);
  });
  const [b] = buildBatches(list);
  assert.equal(b.material, twin);
  same(drawn(b, [0, 2, 3]), [0, 2, 3].flatMap((i) => corners(b.members[i])));
});

test('meshes that change stay out', () => {
  const mat = new THREE.MeshStandardMaterial(), g = coloured(new THREE.BoxGeometry());
  const m = place(new THREE.Mesh(g, mat), 1);
  assert.ok(batchKey(m));
  m.userData.noBatch = true;
  assert.equal(batchKey(m), null);
  const twin = new THREE.MeshStandardMaterial();
  batchTwins.set(twin, twin);
  const part = new THREE.InstancedMesh(coloured(new THREE.BoxGeometry()), twin, 1);
  assert.ok(batchKey(part));
  part.geometry.setDrawRange(0, 6);
  assert.equal(batchKey(part), null);
});

test('ranges are drawn only once the buffers are merged', () => {
  const mat = new THREE.MeshStandardMaterial();
  const [b] = buildBatches(Array.from({ length: 5 }, (_, i) => place(new THREE.Mesh(coloured(new THREE.BoxGeometry()), mat), i)));
  let multi = 0;
  const gl = { TRIANGLES: 4 }, ext = { multiDrawElementsWEBGL: (...a) => { multi += a.at(-1); } };
  const renderer = { renderBufferDirect() {}, getContext: () => gl, extensions: { get: () => ext }, info: { render: { triangles: 0 } } };
  installMultiDraw(renderer);
  const walk = (dry) => { b.begin(0); for (const i of [0, 2, 4]) b.push(0, i, i); return b.end(0, dry); };
  walk(true);
  renderer.renderBufferDirect(null, null, null, mat, b.stand, null); // what the depth warm-up does
  assert.equal(multi, 0);
  renderer.renderBufferDirect(null, null, null, mat, walk(false), null);
  assert.equal(multi, 2); // (the first range is three's own draw)
});

test('16-bit normals of four components (terrain), rotated', () => {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true });
  const list = Array.from({ length: 4 }, (_, i) => {
    const g = coloured(new THREE.CylinderGeometry(1, 2, 2, 9)), n = g.getAttribute('normal'), a = new Int16Array(n.count * 4);
    for (let v = 0; v < n.count; v++) for (let c = 0; c < 3; c++) a[v * 4 + c] = Math.round(n.getComponent(v, c) * 32767);
    return place(new THREE.Mesh(g.setAttribute('normal', new THREE.BufferAttribute(a, 4, true)), mat), i);
  });
  const [b] = buildBatches(list);
  same(drawn(b, [0, 1, 3]), [0, 1, 3].flatMap((i) => corners(b.members[i])));
});

test('merged in steps, separate meshes until then', () => {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true });
  const make = () => buildBatches(Array.from({ length: 6 }, (_, i) => {
    const m = place(new THREE.Mesh(coloured(new THREE.SphereGeometry(2, 90, 60)), mat), i);
    m.userData.archRow = i;
    return m;
  }))[0];
  const a = make(), b = make(), ids = [0, 3, 5], out = [];
  assert.ok(b.waiting);
  a.warm();
  let steps = 1;
  while (!b.warm(0)) {
    steps++;
    out.length = 0;
    b.begin(1); for (const i of ids) b.push(1, i, 0);
    assert.ok(!b.ready && !b.settle());
    b.singles(1, out);
    assert.deepEqual(out, ids.map((i) => b.members[i]));
    out.forEach((m, k) => assert.equal(m.geometry.getAttribute('archRow').getX(7), ids[k]));
  }
  assert.ok(steps > 5, `${steps} steps`);
  let freed = 0;
  for (const m of b.members) m.geometry.addEventListener('dispose', () => freed++);
  assert.ok(b.settle());
  assert.equal(freed, ids.length); // (what drew alone gives its buffers back)
  for (const m of b.members) assert.equal(m.geometry.getAttribute('archRow'), undefined);
  assert.deepEqual(drawn(b, ids), drawn(a, ids));
  for (const [i, m] of b.members.entries()) { const r = b.stand.geometry.getAttribute('archRow'); assert.equal(r.getX(i * m.geometry.getAttribute('position').count + 7), i); }
  // the upload ahead of time draws nothing, once
  const c = make();
  c.warm();
  assert.equal(c.touch().geometry.drawRange.count, 0);
  assert.equal(c.touch(), null);
  assert.ok(!c.waiting);
});

test('what a triangle has one value of stays equal at its corners (flat varyings: building id, night row)', () => {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true });
  // small and large: 16-bit and 32-bit indices, and no index at all (the procedural buildings)
  for (const [detail, plain, unit] of [[8, false, 2], [120, false, 4], [8, true, 0]]) {
    const list = Array.from({ length: 6 }, (_, i) => {
      let g = coloured(new THREE.SphereGeometry(2, detail, detail));
      if (plain) g = g.toNonIndexed();
      const n = g.getAttribute('position').count;
      // (two buildings in one mesh, the way buildings.ts writes them: whole triangles)
      if (plain) g.setAttribute('bid', new THREE.BufferAttribute(Float32Array.from({ length: n }, (_, v) => i * 10 + (Math.floor(v / 3) % 2)), 1));
      const m = place(new THREE.Mesh(g, mat), i);
      m.userData.archRow = i + 3;
      return m;
    });
    const [b] = buildBatches(list), ids = [0, 2, 5];
    b.begin(1); for (const i of ids) b.push(1, i, 0);
    const g = b.end(1).geometry, v = b.views[1];
    assert.equal(g.index?.array.BYTES_PER_ELEMENT ?? 0, unit);
    const rows = new Set(), bids = new Set();
    for (let k = 0; k < v.n; k++) for (let j = 0, s = k && unit ? v.starts[k] / unit : v.starts[k]; j < v.counts[k]; j += 3) {
      const c = [0, 1, 2].map((q) => (unit ? g.index.getX(s + j + q) : s + j + q));
      for (const [name, set] of [['archRow', rows], ['bid', bids]]) {
        const a = g.getAttribute(name);
        if (!a) continue;
        const x = c.map((q) => a.getX(q));
        assert.ok(x[0] === x[1] && x[1] === x[2], `${name} ${x}`);
        set.add(x[0]);
      }
    }
    assert.deepEqual([...rows].sort((p, q) => p - q), ids.map((i) => i + 3));
    if (plain) assert.deepEqual([...bids].sort((p, q) => p - q), ids.flatMap((i) => [i * 10, i * 10 + 1]));
  }
});
