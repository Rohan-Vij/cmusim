// node --test src/landscape/tests/lawn.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { hash, leafTile, tuftArrays, turfTile, TILE, TUFTS, TUFT_TRIS } from '../lawn.ts';

const mean = (d, c) => { let s = 0; for (let i = c; i < d.length; i += 4) s += d[i]; return s / (d.length / 4) / 255; };
/** spread (standard deviation) of a channel's b x b block means */
function spread(d, c, b) {
  const n = TILE / b, m = new Float64Array(n * n);
  for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) m[((y / b) | 0) * n + ((x / b) | 0)] += d[(y * TILE + x) * 4 + c] / 255 / (b * b);
  const u = m.reduce((a, v) => a + v, 0) / m.length;
  return Math.sqrt(m.reduce((a, v) => a + (v - u) ** 2, 0) / m.length);
}

let turf, leaf;
test('the close-up tiles build repeatably', () => {
  const t0 = performance.now();
  turf = turfTile();
  const t1 = performance.now();
  leaf = leafTile();
  const t2 = performance.now();
  console.log(`# turf ${(t1 - t0).toFixed(1)} ms, leaves ${(t2 - t1).toFixed(1)} ms`);
  assert.ok(t2 - t0 < 2000); // a worker's time, not the page's
  assert.deepEqual(turf.subarray(0, 4000), turfTile().subarray(0, 4000));
});

test('turf: visible blades up close, one even tone from further away (no ring, no tiling pattern)', () => {
  for (const c of [0, 1]) assert.ok(Math.abs(mean(turf, c) - 0.5) < 0.01, `channel ${c} mean ${mean(turf, c)}`);
  assert.ok(spread(turf, 0, 1) > 0.12, `contrast ${spread(turf, 0, 1)}`);
  assert.ok(spread(turf, 0, 32) < 0.03, `10 cm patches ${spread(turf, 0, 32)}`);
  let cover = 0;
  for (let i = 2; i < turf.length; i += 4) cover += turf[i] > 0;
  cover /= TILE * TILE;
  assert.ok(cover > 0.15 && cover < 0.6, `clover cover ${cover}`);
});

test('leaves: they hide the inside almost everywhere', () => {
  let bare = 0;
  for (let i = 2; i < leaf.length; i += 4) bare += leaf[i] === 0;
  assert.ok(bare / (TILE * TILE) < 0.12, `bare ${bare / (TILE * TILE)}`);
  assert.ok(spread(leaf, 0, 32) < 0.06, `6 cm patches ${spread(leaf, 0, 32)}`);
  console.log(`# leaf light ${mean(leaf, 0).toFixed(3)}, depth ${mean(leaf, 2).toFixed(3)}`);
});

test('tufts: crowns of six standing blades that share their feet', () => {
  const g = tuftArrays();
  assert.equal(g.index.length, TUFTS * TUFT_TRIS * 3);
  assert.equal(g.position.length / 3, TUFTS * TUFT_TRIS * 2);
  for (let t = 0; t < g.index.length; t += 3) {
    const v = [...g.index.subarray(t, t + 3)];
    // two feet and a tip of the crown this part of the draw range belongs to
    assert.deepEqual(v.map((i) => g.color[i * 3]).sort(), [0, 0, 1]);
    for (const i of v) assert.equal(g.color[i * 3 + 2], Math.floor(t / 3 / TUFT_TRIS));
  }
  for (let i = 0; i < g.position.length; i += 3) {
    const [x, y, z] = g.position.subarray(i, i + 3);
    if (g.color[i] === 0) assert.ok(Math.abs(Math.hypot(x, z) - 1) < 1e-6 && y === 0);
    else assert.ok(y > 0.3 && y <= 1.1 && Math.hypot(x, z) < 1, `tip ${x} ${y} ${z}`);
  }
  assert.ok(hash(1, 2, 3) !== hash(2, 1, 3));
});
