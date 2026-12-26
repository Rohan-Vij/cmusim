// The crowd's file and looks: it decodes, every part a look can ask for exists, a person fits the triangle budgets and
// planted feet stay planted.
//   node --test src/npc/people/tests/people.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
// own cache dir: node_modules/.vite is shared by every worktree
const vite = await createServer({ root, logLevel: 'error', configFile: false, cacheDir: path.join(os.tmpdir(), 'cmusim-people-test-vite'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] } });
after(() => vite.close());
const { decodePeople } = await vite.ssrLoadModule('/src/npc/people/data.ts');
const { person } = await vite.ssrLoadModule('/src/npc/people/look.ts');
const { gaitFor, overlayOf, seatedClip, standingClip, strideFor } = await vite.ssrLoadModule('/src/npc/people/motion.ts');
const { ACTIVITIES } = await vite.ssrLoadModule('/src/npc/types.ts');
const { BONES, LOOK_W } = await vite.ssrLoadModule('/src/npc/people/shaders.ts');
const file = fs.readFileSync(path.join(root, 'public/models/characters/npc_people.bin'));
const { meta, index, rows } = await decodePeople(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength));

const CLIMATES = [
  { temp: -5, rain: false, snow: true, sunny: false }, { temp: 4, rain: true, snow: false, sunny: false }, { temp: 10, rain: false, snow: false, sunny: true },
  { temp: 18, rain: true, snow: false, sunny: false }, { temp: 28, rain: false, snow: false, sunny: true },
];
function* everybody(n) {
  for (let i = 0; i < n; i++) for (const c of CLIMATES) for (let a = 0; a < ACTIVITIES.length; a++) yield [person(Math.imul(i + 1, 0x9e3779b1) >>> 0, a, c), ACTIVITIES[a]];
}
const tris = (names, level) => names.reduce((s, p) => s + meta.parts[p][level][1], 0) / 3;

test('the file fits the download budget and the shaders', () => {
  assert.ok(file.byteLength <= 1.5e6, `${file.byteLength} bytes`);
  assert.ok(meta.verts <= 65536);
  assert.equal(meta.bones.names.length, BONES);
  for (const i of index) assert.ok(i < meta.verts);
  meta.bones.parent.forEach((p, i) => assert.ok(p < i));
});

test('every look uses parts that exist, with finite numbers and within the triangle budgets', () => {
  const max = [0, 0, 0, 0];
  let sum = 0, n = 0;
  const clips = new Map(meta.clips.map((c) => [c.name, c]));
  for (const [p, a] of everybody(120)) {
    for (const x of p.parts) assert.ok(meta.parts[x]?.[0] && meta.parts[x]?.[1], x);
    for (const x of p.far) assert.ok(meta.parts[`l2_${x}`]?.[2] && meta.parts[`l3_${x}`]?.[3], x);
    assert.equal(new Set(p.parts).size, p.parts.length, p.parts.join());
    assert.equal(p.look.length, LOOK_W * 4);
    for (const v of p.look) assert.ok(Number.isFinite(v));
for (const c of [standingClip(p, a, 0.5), standingClip(p, a, 0.99), seatedClip(p), overlayOf(p, a, true, false)?.clip ?? 'f_idle', gaitFor(clips, p, 1.3, null), gaitFor(clips, p, 3, null)]) assert.ok(clips.has(c), c);
    max[0] = Math.max(max[0], tris(p.parts, 0)); max[1] = Math.max(max[1], tris(p.parts, 1));
    max[2] = Math.max(max[2], tris(p.far.map((x) => `l2_${x}`), 2)); max[3] = Math.max(max[3], tris(p.far.map((x) => `l3_${x}`), 3));
    sum += tris(p.parts, 0); n++;
  }
  console.log(`triangles: worst ${max.map(Math.round).join(' / ')}, mean close ${Math.round(sum / n)}`);
  assert.ok(sum / n <= 9000);
  assert.ok(max[1] <= 3000 && max[2] <= 1000 && max[3] <= 500, max.join());
});

test('the same seed is the same person', () => {
  const a = person(12345, 0, CLIMATES[2]), b = person(12345, 0, CLIMATES[2]);
  assert.deepEqual(a.parts, b.parts);
  assert.deepEqual([...a.look], [...b.look]);
});

test('skin, height and build vary; coats in the snow, none in summer', () => {
  const skin = new Set(), h = [];
  let coats = 0, summer = 0;
  for (let i = 0; i < 500; i++) {
    const s = Math.imul(i + 1, 0x9e3779b1) >>> 0, w = person(s, 0, CLIMATES[0]), p = person(s, 0, CLIMATES[4]);
    skin.add(p.look[4].toFixed(2)); h.push(p.scale * 1.78);
    const coat = (x) => x.parts.some((q) => /coat|puffer|jacket/.test(q) && q !== 'top_labcoat');
    if (coat(w)) coats++;
    if (coat(p)) summer++;
  }
  assert.ok(skin.size > 20, `${skin.size}`);
  assert.ok(Math.min(...h) < 1.58 && Math.max(...h) > 1.85 && Math.min(...h) > 1.35 && Math.max(...h) < 2.1, `${Math.min(...h)} ${Math.max(...h)}`);
  assert.ok(coats > 400 && summer === 0, `${coats} ${summer}`);
});

test('people keep a natural tempo at every walking and running speed', () => {
  const clips = new Map(meta.clips.map((c) => [c.name, c]));
  for (let i = 0; i < 200; i++) {
    const p = person(Math.imul(i + 1, 0x9e3779b1) >>> 0, 0, CLIMATES[2]);
    for (const v of [0.9, 1.1, 1.3, 1.5, 1.7, 2.4, 2.8, 3.3]) {
      const own = v / (p.scale * p.leg), c = clips.get(gaitFor(clips, p, own, null)), k = own / (c.stride / c.seconds);
      assert.ok(k > 0.7 && k < 1.5, `${c.name} at ${v} m/s: tempo ${k.toFixed(2)}`);
    }
  }
});

test('slow steps are short, never the long stride in slow motion', () => {
  const clips = new Map(meta.clips.map((c) => [c.name, c])), p = person(5, 0, CLIMATES[2]);
  let last = 0;
  for (let v = 0.15; v < 1.6; v += 0.05) {
    const c = clips.get(gaitFor(clips, p, v, null)), k = v / (c.stride / c.seconds), s = strideFor(k), step = s * c.stride;
    assert.ok(s > 0.2 && s <= 1);
    assert.ok(k / s > 0.42, `tempo ${(k / s).toFixed(2)} at ${v.toFixed(2)} m/s`);
    assert.ok(step > last - 0.25, `stride falls from ${last.toFixed(2)} to ${step.toFixed(2)} m at ${v.toFixed(2)} m/s`);
    last = step;
  }
  for (const k of [0.8, 1, 1.3]) assert.equal(strideFor(k), 1);
});

test('gaits plant their feet: the standing foot moves back at the ground speed', () => {
  const data = new Int16Array(rows.buffer), at = (row, col) => data.subarray((row * meta.cols + col) * 4, (row * meta.cols + col) * 4 + 4);
  const rot = (q, v) => { const [x, y, z, w] = q, t = [2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])]; return [v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2], v[2] + w * t[2] + x * t[1] - y * t[0]]; };
  const B = meta.bones;
  const foot = (row, bone, sole) => {
    let p = sole.map((v, k) => v - B.head[bone][k]);
    for (let b = bone; b >= 0; b = B.parent[b]) {
      const q = Array.from(at(row, b)), l = Math.hypot(...q);
      p = rot(q.map((v) => v / l), p);
      const o = b === 0 ? Array.from(at(row, BONES)).slice(0, 3).map((v, k) => v * 1e-4 + B.head[0][k]) : B.head[b].map((v, k) => v - B.head[B.parent[b]][k]);
      p = p.map((v, k) => v + o[k]);
    }
    return p;
  };
  for (const c of meta.clips.filter((x) => x.kind === 'gait')) {
    const slip = [], low = [];
    for (let f = 0; f < c.frames; f++) for (const b of [15, 19]) {
      // the sole rolls: whichever of heel and ball is the lower one
      const [s, p] = [-0.055, 0.112].map((z) => { const at = [B.head[b][0], 0, B.head[b][2] + z]; return [at, foot(c.row + f, b, at)]; }).sort((x, y) => x[1][1] - y[1][1])[0];
      const q = foot(c.row + (f + 1) % c.frames, b, s);
      low.push(p[1]);
      if (p[1] < 0.015 && q[1] < 0.015) slip.push(Math.abs((q[2] - p[2]) + c.stride / c.frames) * c.frames / c.stride);
    }
    slip.sort((a, b) => a - b);
    const mid = slip[slip.length >> 1];
    console.log(`${c.name}: lowest ${Math.min(...low).toFixed(3)} m, ${slip.length} planted samples, slip ${(100 * mid).toFixed(0)}% of the speed`);
    assert.ok(slip.length > 4 && mid < 0.2 && Math.min(...low) > -0.03, c.name);
  }
});
