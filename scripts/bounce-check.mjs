// How good is the baked bounced light? Compares what the shader's lookup gives at random places on the ground, walls and
// ceilings with rays traced from those very places:
//   node scripts/bounce-check.mjs --area 60,-120,150 [--file public/data/bounce.bin] [--points 4000] [--height 14]
// Prints the error of the sky share and of the sun's bounce, how many places leak (dark in truth, light in the grid), and
// how the campus's mean ambient light changes for a few skies (it should stay about where it was).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import zlib from 'node:zlib';
import { composeLit, litAt, lookup, splitFile, SUN_NODES, sunMix, unpackBody, visAt } from '../src/render/bounceGrid.ts';
import { bounceLight, openVis, relight } from '../src/render/bounceLight.ts';
import { directions, loadScene, nearWeight } from './bounce-bake.mjs';
import { buildTree, tracer } from './bounce-trace.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const opt = (name, or) => { const i = process.argv.indexOf(`--${name}`); return i < 0 ? or : process.argv[i + 1]; };
const [ax, ay, ar] = opt('area', '60,-120,150').split(',').map(Number), points = +opt('points', 4000), top = +opt('height', 14);
const { h, deflated } = splitFile(new Uint8Array(fs.readFileSync(opt('file', path.join(ROOT, 'public/data/bounce.bin')))));
const d = unpackBody(h, new Uint8Array(zlib.inflateRawSync(deflated)));

const scene = await loadScene(), near = [], pick = [];
for (let i = 0; i < scene.tris.length / 9; i++) {
  const x = scene.tris[i * 9], y = -scene.tris[i * 9 + 2];
  if (Math.abs(x - ax) < ar + 250 && Math.abs(y - ay) < ar + 250) near.push(i);
}
const tris = new Float32Array(near.length * 9);
near.forEach((i, o) => tris.set(scene.tris.subarray(i * 9, i * 9 + 9), o * 9));
const T = tracer(buildTree(tris)), rnd = (() => { let a = 7; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })();
const normal = (t) => {
  const o = t * 9, a = [0, 1, 2].map((c) => tris[o + 3 + c] - tris[o + c]), b = [0, 1, 2].map((c) => tris[o + 6 + c] - tris[o + c]);
  const n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], l = Math.hypot(...n);
  return l ? n.map((v) => v / l) : null;
};
const groundAt = (x, z) => scene.heights[Math.round(-z - scene.grid.y0) * scene.grid.nx + Math.round(x - scene.grid.x0)];
const UP = directions(64).filter((D) => D[1] > 0);
// places a walker sees: shoot from eye height in random directions and take what is hit
while (pick.length < points) {
  const x = ax + (rnd() * 2 - 1) * (ar - 12), z = -ay + (rnd() * 2 - 1) * (ar - 12), y = groundAt(x, z) + 1.7;
  let inner = 0; // inside a building: many of the rays upward meet the back of something
  for (const D of UP) if (T(x, y, z, ...D) < 1e9 && T.back) inner++;
  if (inner > UP.length * 0.3) continue;
  const cy = rnd() * 1.6 - 0.8, a = rnd() * 2 * Math.PI, r = Math.sqrt(1 - cy * cy), D = [r * Math.cos(a), cy, r * Math.sin(a)], t = T(x, y, z, ...D);
  if (t > 60 || T.back) continue;
  const id = T.hit, n = normal(id), p = [x + D[0] * t, y + D[1] * t, z + D[2] * t];
  if (!n || Math.abs(p[0] - ax) > ar - 4 || Math.abs(p[2] + ay) > ar - 4 || p[1] - groundAt(p[0], p[2]) > top) continue;
  if (n[0] * D[0] + n[1] * D[1] + n[2] * D[2] > 0) continue;
  pick.push({ p, n });
}
const N = 200, suns = [9, 16, 12], kinds = { ground: [], wall: [], ceiling: [] };
const lits = suns.map((k) => { const out = new Uint8Array(h.lx * h.lz * h.layers * 4), mix = new Float32Array(h.sun.basis.length + 1); sunMix(h, ...SUN_NODES[k], mix); composeLit(d, mix, out, 0, out.length / 4); return out; });
for (const { p, n } of pick) {
  const u = Math.abs(n[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
  let t1 = [u[1] * n[2] - u[2] * n[1], u[2] * n[0] - u[0] * n[2], u[0] * n[1] - u[1] * n[0]]; const l = Math.hypot(...t1); t1 = t1.map((v) => v / l);
  const t2 = [n[1] * t1[2] - n[2] * t1[1], n[2] * t1[0] - n[0] * t1[2], n[0] * t1[1] - n[1] * t1[0]], o = p.map((v, c) => v + n[c] * 0.05);
  let sky = 0, all = 0; const back = suns.map(() => 0);
  for (let i = 0; i < N; i++) {
    const r = Math.sqrt((i + 0.5) / N), a = i * 2.39996 , c = Math.sqrt(1 - r * r), D = [0, 1, 2].map((q) => t1[q] * r * Math.cos(a) + t2[q] * r * Math.sin(a) + n[q] * c);
    const t = T(...o, ...D);
    if (t > 1e9) { all++; if (D[1] > 0) sky++; continue; }
    const id = near[T.hit], w = id < scene.ground ? 1 : nearWeight(t), m = normal(T.hit), f = m && m[0] * D[0] + m[1] * D[1] + m[2] * D[2] > 0 ? -1 : 1;
    all += w;
    if (!m) continue;
    const lum = (scene.albedo[id * 3] + scene.albedo[id * 3 + 1] + scene.albedo[id * 3 + 2]) / 3, q = o.map((v, k) => v + D[k] * t + m[k] * f * 0.1);
    suns.forEach((s, k) => { const S = SUN_NODES[s], e = f * (m[0] * S[0] + m[1] * S[1] + m[2] * S[2]); if (e > 0 && T(...q, ...S) > 1e9) back[k] += w * lum * e; });
  }
  const at = lookup(d, ...p, ...n), vis = visAt(d, at, ...n);
  const row = { p, n, vis, ref: sky / all, sun: lits.map((L) => (1 - vis) * litAt(d, L, at)[1]), sunRef: back.map((b) => b / all), at };
  kinds[n[1] > 0.6 ? 'ground' : n[1] < -0.6 ? 'ceiling' : 'wall'].push(row);
}
const mean = (a) => a.reduce((s, v) => s + v, 0) / (a.length || 1);
for (const [k, rows] of Object.entries(kinds)) {
  if (!rows.length) continue;
  const err = rows.map((r) => r.vis - r.ref), dark = rows.filter((r) => r.ref < 0.1);
  console.log(`${k}: ${rows.length} places, sky seen ${mean(rows.map((r) => r.ref)).toFixed(3)} traced, ${mean(rows.map((r) => r.vis)).toFixed(3)} grid; rms ${Math.sqrt(mean(err.map((e) => e * e))).toFixed(3)}; leaks ${dark.filter((r) => r.vis > r.ref + 0.2).length} of ${dark.length} dark places; ` +
    `sun's bounce ${mean(rows.map((r) => mean(r.sunRef))).toFixed(4)} traced, ${mean(rows.map((r) => mean(r.sun))).toFixed(4)} grid, rms ${Math.sqrt(mean(rows.map((r) => mean(r.sun.map((v, i) => (v - r.sunRef[i]) ** 2))))).toFixed(4)}`);
}
if (process.argv.includes('--worst')) for (const r of Object.values(kinds).flat().sort((a, b) => Math.abs(b.vis - b.ref) - Math.abs(a.vis - a.ref)).slice(0, 25)) console.log(r.p.map((v) => v.toFixed(1)).join(', '), '| n', r.n.map((v) => v.toFixed(2)).join(' '), '| traced', r.ref.toFixed(2), 'grid', r.vis.toFixed(2), 'height', r.at[3].toFixed(1));

// ---- the mean ambient light before and after
const SKIES = {
  'clear noon, June': { sun: 16, sunColor: [1, 0.95, 0.88], sunIntensity: 2.7, skyColor: [0.78, 0.88, 1], ambientIntensity: 1.3, groundColor: [0.153, 0.127, 0.08], snowCover: 0, wetness: 0, night: 0 },
  'clear afternoon, winter': { sun: 5, sunColor: [1, 0.85, 0.66], sunIntensity: 1.9, skyColor: [0.75, 0.86, 1], ambientIntensity: 0.9, groundColor: [0.137, 0.114, 0.072], snowCover: 0, wetness: 0, night: 0 },
  overcast: { sun: 9, sunColor: [1, 0.95, 0.9], sunIntensity: 0.15, skyColor: [0.95, 0.98, 1], ambientIntensity: 0.9, groundColor: [0.1, 0.085, 0.053], snowCover: 0, wetness: 0, night: 0 },
  'snow, sunny': { sun: 2, sunColor: [1, 0.9, 0.78], sunIntensity: 2.2, skyColor: [0.78, 0.88, 1], ambientIntensity: 1, groundColor: [0.7, 0.73, 0.76], snowCover: 1, wetness: 0, night: 0 },
};
for (const [name, s] of Object.entries(SKIES)) {
  const L = bounceLight(s), lit = new Uint8Array(h.lx * h.lz * h.layers * 4), mix = new Float32Array(h.sun.basis.length + 1);
  sunMix(h, ...SUN_NODES[s.sun], mix); composeLit(d, mix, lit, 0, lit.length / 4);
  const out = [], bands = {};
  for (const [k, rows] of Object.entries(kinds)) {
    let was = 0, now = 0; const tint = [0, 0, 0], tint0 = [0, 0, 0];
    for (const r of rows) {
      const o = openVis(r.n[1]), e = [0, 1, 2].map((c) => s.ambientIntensity * 1.2 * (s.skyColor[c] * o + 0.85 * s.groundColor[c] * (1 - o)));
      const v = relight(e, r.n[1], r.vis, L.tint(litAt(d, lit, r.at)), L);
      r.was = e[0] + e[1] + e[2]; r.now = v[0] + v[1] + v[2];
      for (let c = 0; c < 3; c++) { was += e[c]; now += v[c]; tint[c] += v[c]; tint0[c] += e[c]; }
    }
    for (const r of rows) for (const [name, on] of [['open', r.vis > 0.92 * openVis(r.n[1])], ['half covered', r.vis < 0.7 * openVis(r.n[1]) && r.vis > 0.3 * openVis(r.n[1])], ['deep', r.vis < 0.15 * openVis(r.n[1])]]) if (on && k !== 'ceiling') {
      const b = (bands[name] ??= [0, 0, 0]);
      b[0] += r.was; b[1] += r.now; b[2]++;
    }
    if (rows.length) out.push(`${k} ${(now / was * 100).toFixed(0)} % (red/blue ${(tint0[0] / tint0[2]).toFixed(2)} → ${(tint[0] / tint[2]).toFixed(2)})`);
  }
  console.log(`${name}: ambient light now ${out.join(', ')} of before; ${Object.entries(bands).map(([n, b]) => `${n} places (${b[2]}) ${(b[1] / b[0] * 100).toFixed(0)} %`).join(', ')}`);
}
process.exit(0);
