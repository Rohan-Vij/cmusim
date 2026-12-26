// Bakes the bounced-light grid the ground, buildings, trees and people are shaded with (docs/BOUNCE_LIGHT.md):
//   node scripts/bounce-bake.mjs                         the whole campus → public/data/bounce.bin (a few minutes)
//   node scripts/bounce-bake.mjs --area 60,-120,150      only 150 m around local (60, -120): a quick look
//   node scripts/bounce-bake.mjs --check                 is the file still what the models and the ground would give?
// Options: --out <file>, --threads <1-2> (2), --cell <m> (3), --rays <n> (96).
// Run it after changing a hero, buildings.json, the ground, the landscape's walls or the bridges. Reads public/ only.
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';
import zlib from 'node:zlib';
import { baseAt, emptyData, joinFile, layerAt, layerHeight, LAYERS, LIT_MAX, packBody, SUN_NODES } from '../src/render/bounceGrid.ts';
import { buildTree, tracer } from './bounce-trace.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const shared = (Type, n) => new Type(new SharedArrayBuffer(n * Type.BYTES_PER_ELEMENT));
/** rays blocked this near count for less: the screen-space AO (2.5 m, strength 0.8) already darkens for them */
const NEAR = [1.5, 3], NEAR_WEIGHT = 0.2;
/** share of the sun a crown lets through (between bare and in leaf) */
const CROWN = 0.45;
/** more of a probe's upward rays than this meet the inside of a wall: it stands in a building */
const INSIDE = 0.35;
const NODES = SUN_NODES.length, SUN_TEXEL = 1;
/** parts the sun's bounce is stored in (of NODES): 6 leave an error of about 0.014 of the light received */
const PARTS = 6;

/** n directions spread evenly over the sphere, the upper half first */
export function directions(n) {
  const d = [];
  for (let i = 0; i < n; i++) { const y = 1 - (2 * i + 1) / n, r = Math.sqrt(1 - y * y), a = i * Math.PI * (3 - Math.sqrt(5)); d.push([r * Math.cos(a), y, r * Math.sin(a)]); }
  return d;
}
export const nearWeight = (t) => { const s = Math.min(1, Math.max(0, (t - NEAR[0]) / (NEAR[1] - NEAR[0]))); return NEAR_WEIGHT + (1 - NEAR_WEIGHT) * s * s * (3 - 2 * s); };

// ---------------------------------------------------------------- the work, cut into jobs any thread can take

const BLOCK = 12; // probes: neighbours are traced together, ray by ray, so the tree stays in the cache

function heightAt(s, x, z) {
  const { nx, ny, cell, x0, y0 } = s.grid;
  const i = Math.min(nx - 1, Math.max(0, Math.round((x - x0) / cell))), j = Math.min(ny - 1, Math.max(0, Math.round((-z - y0) / cell)));
  return s.heights[j * nx + i];
}
/** height of a probe: its layer over the base map, never under the ground */
const probeY = (s, base, k, x, z) => Math.max(base + layerHeight(k), heightAt(s, x, z) + 0.4);

const jobs = {
  /** what of the sky each fine probe sees */
  vis: {
    count: (s) => Math.ceil(s.h.nx / BLOCK) * Math.ceil(s.h.nz / BLOCK),
    run(s, n) {
      const { nx, nz, cell, x0, z0 } = s.h, dirs = directions(s.rays).filter((d) => d[1] > 0), T = s.trace;
      const across = Math.ceil(nx / BLOCK), bi = (n % across) * BLOCK, bj = Math.floor(n / across) * BLOCK;
      const list = [];
      for (let k = 0; k < LAYERS; k++) for (let j = bj; j < Math.min(nz, bj + BLOCK); j++) for (let i = bi; i < Math.min(nx, bi + BLOCK); i++) {
        const x = x0 + (i + 0.5) * cell, z = z0 + (j + 0.5) * cell, base = s.h.base[0] + s.base[j * nx + i] * s.h.base[1];
        list.push({ x, z, y: probeY(s, base, k, x, z), o: (k * nz + j) * nx + i, back: 0, a: new Float64Array(10) }); // sums per axis (up, +x, -x, +z, -z): seen, all
      }
      const plain = [0, 0, 0, 0, 0];
      for (const [dx, dy, dz] of dirs) {
        const c = [dy, Math.max(dx, 0), Math.max(-dx, 0), Math.max(dz, 0), Math.max(-dz, 0)];
        for (let q = 0; q < 5; q++) plain[q] += c[q];
        for (const p of list) {
          const t = T(p.x, p.y, p.z, dx, dy, dz), w = t < 1e9 ? nearWeight(t) : 1;
          if (t < 1e9 && T.back) p.back++;
          for (let q = 0; q < 5; q++) { p.a[q * 2 + 1] += c[q] * w; if (t > 1e9) p.a[q * 2] += c[q]; }
        }
      }
      for (const p of list) {
        s.inside[p.o] = p.back > INSIDE * dirs.length ? 1 : 0;
        // (the half below the horizon never sees sky, and counts whole)
        const v = [0, 1, 2, 3, 4].map((q) => p.a[q * 2] / (p.a[q * 2 + 1] + (q ? plain[q] : 0) || 1));
        const put = (c, x) => { s.vis[p.o * 4 + c] = Math.round(Math.min(1, Math.max(0, x)) * 255); };
        put(0, v[0]); put(1, (v[1] + v[2] + v[3] + v[4]) / 4); put(2, 0.5 + (v[1] - v[2]) / 2); put(3, 0.5 + (v[3] - v[4]) / 2);
      }
    },
  },
  /** what each coarse probe has around it: triangle and distance per ray */
  hits: {
    count: (s) => Math.ceil(s.h.lx / BLOCK) * Math.ceil(s.h.lz / BLOCK),
    run(s, n) {
      const { lx, lz } = s.h, cx = s.h.nx * s.h.cell / lx, cz = s.h.nz * s.h.cell / lz, dirs = directions(s.litRays), T = s.trace;
      const across = Math.ceil(lx / BLOCK), bi = (n % across) * BLOCK, bj = Math.floor(n / across) * BLOCK, list = [];
      for (let k = 0; k < LAYERS; k++) for (let j = bj; j < Math.min(lz, bj + BLOCK); j++) for (let i = bi; i < Math.min(lx, bi + BLOCK); i++) {
        const x = s.h.x0 + (i + 0.5) * cx, z = s.h.z0 + (j + 0.5) * cz, o = (k * lz + j) * lx + i;
        list.push([x, s.litY[o] = probeY(s, baseAt(s, x, z), k, x, z), z, o, 0]);
      }
      dirs.forEach(([dx, dy, dz], r) => {
        for (const p of list) {
          const t = T(p[0], p[1], p[2], dx, dy, dz), o = p[3] * dirs.length + r;
          s.hitT[o] = t; s.hitId[o] = T.hit;
          if (dy > 0 && T.hit >= 0 && T.back) p[4]++;
        }
      });
      for (const p of list) s.litInside[p[3]] = p[4] > INSIDE * dirs.length / 2 ? 1 : 0;
    },
  },
  /** one place of the sun: a shadow map of the world from there, then what each coarse probe gets thrown back */
  sun: {
    count: () => NODES,
    run(s, node) {
      const [sx, sy, sz] = SUN_NODES[node], b = s.bounds, l = Math.hypot(sx, sz) || 1;
      const ux = -sz / l, uz = sx / l, vx = -sy * uz, vy = uz * sx - ux * sz, vz = sy * ux; // u level, v up the map
      let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
      for (let c = 0; c < 8; c++) { const x = b[c & 1 ? 3 : 0], y = b[c & 2 ? 4 : 1], z = b[c & 4 ? 5 : 2], u = x * ux + z * uz, v = x * vx + y * vy + z * vz; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); }
      const W = Math.ceil((u1 - u0) / SUN_TEXEL) + 2, H = Math.ceil((v1 - v0) / SUN_TEXEL) + 2, K = 1 / SUN_TEXEL;
      const solid = new Float32Array(W * H).fill(-1e9), leaves = new Float32Array(W * H).fill(-1e9), t = s.tris;
      for (let i = 0; i < t.length; i += 9) {
        const ax = (t[i] * ux + t[i + 2] * uz - u0) * K, ay = (t[i] * vx + t[i + 1] * vy + t[i + 2] * vz - v0) * K, ad = t[i] * sx + t[i + 1] * sy + t[i + 2] * sz;
        const bx = (t[i + 3] * ux + t[i + 5] * uz - u0) * K, by = (t[i + 3] * vx + t[i + 4] * vy + t[i + 5] * vz - v0) * K, bd = t[i + 3] * sx + t[i + 4] * sy + t[i + 5] * sz;
        const cx = (t[i + 6] * ux + t[i + 8] * uz - u0) * K, cy = (t[i + 6] * vx + t[i + 7] * vy + t[i + 8] * vz - v0) * K, cd = t[i + 6] * sx + t[i + 7] * sy + t[i + 8] * sz;
        const det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
        if (Math.abs(det) < 1e-9) continue;
        const i0 = Math.ceil(Math.min(ax, bx, cx) - 0.5), i1 = Math.floor(Math.max(ax, bx, cx) - 0.5), j0 = Math.ceil(Math.min(ay, by, cy) - 0.5), j1 = Math.floor(Math.max(ay, by, cy) - 0.5);
        for (let j = j0; j <= j1; j++) for (let q = i0; q <= i1; q++) {
          const px = q + 0.5 - ax, py = j + 0.5 - ay, f = (px * (cy - ay) - (cx - ax) * py) / det, g = ((bx - ax) * py - px * (by - ay)) / det;
          if (f < 0 || g < 0 || f + g > 1) continue;
          const d = ad + f * (bd - ad) + g * (cd - ad), o = j * W + q;
          if (d > solid[o]) solid[o] = d;
        }
      }
      for (let i = 0; i < s.trees.length; i += 5) {
        const [x, y, z, r, hh] = s.trees.subarray(i, i + 5), cu = (x * ux + z * uz - u0) * K, cv = (x * vx + y * vy + z * vz - v0) * K, d = x * sx + y * sy + z * sz;
        const rv = Math.hypot(r * sy, hh * l) * K, ru = r * K, deep = Math.hypot(r * l, hh * sy);
        for (let j = Math.max(0, Math.ceil(cv - rv)); j <= Math.min(H - 1, cv + rv); j++) for (let q = Math.max(0, Math.ceil(cu - ru)); q <= Math.min(W - 1, cu + ru); q++) {
          const e = 1 - ((q + 0.5 - cu) / ru) ** 2 - ((j + 0.5 - cv) / rv) ** 2;
          if (e > 0) leaves[j * W + q] = Math.max(leaves[j * W + q], d - deep * Math.sqrt(e)); // the crown's shaded side: what lies beyond it is under the tree
        }
      }
      const n = s.litInside.length, R = s.litRays, dirs = directions(R), out = s.sunLit;
      for (let p = 0; p < n; p++) {
        if (s.litInside[p]) continue;
        const [x, y, z] = probeAt(s, p);
        let sum = 0, all = 0;
        for (let r = 0; r < R; r++) {
          const o = p * R + r, id = s.hitId[o];
          const w = blocked(s, o, id, dirs[r][1]);
          if (!w) continue;
          all += w;
          if (id < 0) { sum += w * s.openAlbedo * sy; continue; }
          const nd = s.normal[id * 3] * sx + s.normal[id * 3 + 1] * sy + s.normal[id * 3 + 2] * sz, facing = s.flip(id, dirs[r]) * nd;
          if (facing <= 0.01) continue;
          const T = s.hitT[o], hx = x + dirs[r][0] * T, hy = y + dirs[r][1] * T, hz = z + dirs[r][2] * T, d = hx * sx + hy * sy + hz * sz;
          const q = Math.floor((hx * ux + hz * uz - u0) * K), j = Math.floor((hx * vx + hy * vy + hz * vz - v0) * K), m = j * W + q;
          const bias = 0.6 + SUN_TEXEL * Math.min(4, Math.sqrt(1 - Math.min(1, facing * facing)) / facing);
          if (solid[m] > d + bias) continue;
          sum += w * s.lum[id] * facing * (leaves[m] > d + 0.5 ? CROWN : 1);
        }
        out[node * n + p] = all ? sum / all : 0;
      }
    },
  },
};
const probeAt = (s, p) => {
  const { lx, lz } = s.h, i = p % lx, j = Math.floor(p / lx) % lz;
  return [s.h.x0 + (i + 0.5) * s.h.nx * s.h.cell / lx, s.litY[p], s.h.z0 + (j + 0.5) * s.h.nz * s.h.cell / lz];
};
/** weight of a ray that ends on something (0: it ends in the sky); past the edge of the world lies more ground */
const blocked = (s, o, id, dy) => (id < 0 ? (dy < 0 ? 1 : 0) : id < s.ground ? 1 : nearWeight(s.hitT[o]));

/** what every thread adds for itself to the shared arrays */
function join(s) {
  s.trace = tracer(s.tree);
  s.flip = (id, d) => (s.normal[id * 3] * d[0] + s.normal[id * 3 + 1] * d[1] + s.normal[id * 3 + 2] * d[2] > 0 ? -1 : 1);
  return s;
}
function take(s, name, counter) {
  const job = jobs[name], n = job.count(s);
  for (let i; (i = Atomics.add(counter, 0, 1)) < n;) job.run(s, i);
}

if (!isMainThread && workerData?.bounce) {
  os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL);
  const s = join(workerData.bounce);
  parentPort.on('message', ({ name, counter }) => { take(s, name, counter); parentPort.postMessage(name); });
}

// ---------------------------------------------------------------- the bake

const DATA = ['meta.json', 'buildings.json', 'ground.json', 'landscape.json', 'trees.json', 'bridges.json', 'railway.json', 'terrain.u16d.bin'];
const CODE = ['scripts/bounce-bake.mjs', 'scripts/bounce-scene.ts', 'scripts/bounce-trace.mjs', 'src/render/bounceGrid.ts'];
/** hash of everything the bake reads */
export function inputKey(root = ROOT) {
  const h = crypto.createHash('sha256'), text = (f) => h.update(fs.readFileSync(path.join(root, f), 'utf8').replace(/\r\n/g, '\n'));
  for (const f of CODE) text(f);
  for (const f of DATA) f.endsWith('.json') ? h.update(JSON.stringify(JSON.parse(fs.readFileSync(path.join(root, 'public/data', f), 'utf8')), (k, v) => (k === 'generated' ? undefined : v))) : h.update(fs.readFileSync(path.join(root, 'public/data', f)));
  for (const b of JSON.parse(fs.readFileSync(path.join(root, 'public/data/buildings.json'), 'utf8')).buildings) {
    const f = b.model && path.join(root, 'public', b.model);
    if (f && fs.existsSync(f)) h.update(b.id).update(fs.readFileSync(f));
  }
  return h.digest('hex').slice(0, 16);
}

/** The scene, built by the app's own modules (scripts/bounce-scene.ts). */
export async function loadScene(log = () => {}, root = ROOT) {
  Object.assign(globalThis, { self: globalThis, window: globalThis, addEventListener() {}, removeEventListener() {}, dispatchEvent: () => true, location: { search: '' } });
  // modules the scene doesn't need are left loading when the runner closes
  process.on('unhandledRejection', (e) => { if (!/transport was disconnected|runner has been closed/.test(String(e?.message))) throw e; });
  const { runnerImport } = await import('vite');
  const { module } = await runnerImport(path.join(root, 'scripts/bounce-scene.ts'), {
    root, configFile: false, logLevel: 'error',
    plugins: [{ name: 'no-pack', resolveId: (id) => (id === 'virtual:hero-pack' ? '\0pack' : null), load: (id) => (id === '\0pack' ? 'export default null;' : null) }],
  });
  return module.buildScene(root, log);
}

/** triangles within `r` m of (x, y), the ground's still first */
function clip(scene, x, y, r) {
  const { tris, albedo } = scene, keep = [];
  let ground = 0;
  for (let i = 0; i < tris.length / 9; i++) if (Math.abs(tris[i * 9] - x) < r && Math.abs(-tris[i * 9 + 2] - y) < r) { keep.push(i); if (i < scene.ground) ground++; }
  const t = shared(Float32Array, keep.length * 9), a = shared(Float32Array, keep.length * 3);
  keep.forEach((i, o) => { t.set(tris.subarray(i * 9, i * 9 + 9), o * 9); a.set(albedo.subarray(i * 3, i * 3 + 3), o * 3); });
  return { ...scene, tris: t, albedo: a, ground };
}

/** Everything the threads share, for a grid over `rect` = [x0, z0, x1, z1] (three.js frame). */
export function prepare(scene, rect, { cell = 3, rays = 96, litRays = 64 } = {}) {
  const nx = 2 * Math.ceil((rect[2] - rect[0]) / cell / 2), nz = 2 * Math.ceil((rect[3] - rect[1]) / cell / 2), lx = nx / 2, lz = nz / 2;
  const min = Math.floor(scene.heights.reduce((a, b) => Math.min(a, b), Infinity)), max = scene.heights.reduce((a, b) => Math.max(a, b), -Infinity);
  const h = { key: '', x0: rect[0], z0: rect[1], nx, nz, cell, lx, lz, layers: LAYERS, base: [min, Math.ceil((max - min) / 255 * 1000) / 1000], q: [6.375, 5, 8.5], sun: { mean: [], basis: Array.from({ length: PARTS }, () => []), step: 8 } };
  const s = { ...scene, h, rays, litRays, tree: buildTree(scene.tris) };
  const T = scene.tris.length / 9, n = lx * lz * LAYERS;
  s.normal = shared(Float32Array, T * 3); s.lum = shared(Float32Array, T);
  s.bounds = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
  for (let i = 0; i < T; i++) {
    const t = scene.tris, o = i * 9, ax = t[o + 3] - t[o], ay = t[o + 4] - t[o + 1], az = t[o + 5] - t[o + 2], bx = t[o + 6] - t[o], by = t[o + 7] - t[o + 1], bz = t[o + 8] - t[o + 2];
    const x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx, l = Math.hypot(x, y, z) || 1;
    s.normal[i * 3] = x / l; s.normal[i * 3 + 1] = y / l; s.normal[i * 3 + 2] = z / l;
    s.lum[i] = (scene.albedo[i * 3] + scene.albedo[i * 3 + 1] + scene.albedo[i * 3 + 2]) / 3;
    for (let c = 0; c < 9; c++) { s.bounds[c % 3] = Math.min(s.bounds[c % 3], t[o + c]); s.bounds[3 + (c % 3)] = Math.max(s.bounds[3 + (c % 3)], t[o + c]); }
  }
  s.openAlbedo = 0; s.openColour = [0, 0, 0];
  for (let i = 0; i < scene.ground; i++) for (let c = 0; c < 3; c++) s.openColour[c] += scene.albedo[i * 3 + c] / scene.ground;
  s.openAlbedo = (s.openColour[0] + s.openColour[1] + s.openColour[2]) / 3;
  // the base map: the ground's mean height over 9 m
  s.base = shared(Uint8Array, nx * nz);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    let sum = 0;
    for (let b = -3; b <= 3; b++) for (let a = -3; a <= 3; a++) sum += heightAt(s, rect[0] + (i + 0.5) * cell + a * 1.5, rect[1] + (j + 0.5) * cell + b * 1.5);
    s.base[j * nx + i] = Math.round((sum / 49 - h.base[0]) / h.base[1]);
  }
  s.vis = shared(Uint8Array, nx * nz * LAYERS * 4); s.inside = shared(Uint8Array, nx * nz * LAYERS);
  s.litInside = shared(Uint8Array, n); s.litY = shared(Float32Array, n);
  s.hitT = shared(Float32Array, n * litRays); s.hitId = shared(Int32Array, n * litRays); s.sunLit = shared(Float32Array, n * NODES);
  return join(s);
}

/**
 * Probes inside a building take the light of their open neighbours, spreading inward: under a floor (its lower
 * neighbour stands in a passage) from below, else from the side.
 */
export function fillInside(inside, nx, nz, layers, channels, get, set, covered) {
  const n = nx * nz, todo = new Uint8Array(inside);
  for (let k = 1; k < layers; k++) for (let i = 0; i < n; i++) {
    const p = k * n + i;
    if (todo[p] && !todo[p - n] && covered(p - n)) { for (let c = 0; c < channels; c++) set(p, c, get(p - n, c)); todo[p] = 0; }
  }
  for (let k = 0; k < layers; k++) {
    let list = [];
    for (let i = 0; i < n; i++) if (todo[k * n + i]) list.push(k * n + i);
    while (list.length) {
      const next = [], done = [];
      for (const p of list) {
        const i = p % nx, j = Math.floor(p / nx) % nz, near = [];
        if (i > 0) near.push(p - 1);
        if (i < nx - 1) near.push(p + 1);
        if (j > 0) near.push(p - nx);
        if (j < nz - 1) near.push(p + nx);
        const from = near.filter((q) => !todo[q]);
        if (!from.length) { next.push(p); continue; }
        done.push([p, Array.from({ length: channels }, (_, c) => from.reduce((s, q) => s + get(q, c), 0) / from.length)]);
      }
      if (!done.length) break; // nothing but walls in this layer
      for (const [p, v] of done) { v.forEach((x, c) => set(p, c, x)); todo[p] = 0; }
      list = next;
    }
  }
}

/** Mean and the `keep` strongest principal directions of `k` values per probe (value slowest), by Jacobi rotations. */
export function principal(x, k, keep) {
  const n = x.length / k, mean = [], C = Array.from({ length: k }, () => new Float64Array(k)), V = Array.from({ length: k }, (_, i) => Float64Array.from({ length: k }, (_, j) => +(i === j)));
  for (let a = 0; a < k; a++) { let m = 0; for (let p = 0; p < n; p++) m += x[a * n + p]; mean.push(+(m / n).toFixed(3)); }
  for (let a = 0; a < k; a++) for (let b = a; b < k; b++) { let m = 0; for (let p = 0; p < n; p++) m += (x[a * n + p] - mean[a]) * (x[b * n + p] - mean[b]); C[a][b] = C[b][a] = m / n; }
  for (let round = 0; round < 30; round++) for (let p = 0; p < k; p++) for (let q = p + 1; q < k; q++) {
    if (Math.abs(C[p][q]) < 1e-9) continue;
    const h = (C[q][q] - C[p][p]) / (2 * C[p][q]), t = Math.sign(h || 1) / (Math.abs(h) + Math.sqrt(h * h + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
    const turn = (get, set) => { for (let i = 0; i < k; i++) { const a = get(i, p), b = get(i, q); set(i, p, c * a - s * b); set(i, q, s * a + c * b); } };
    turn((i, j) => C[i][j], (i, j, v) => { C[i][j] = v; });
    turn((i, j) => C[j][i], (i, j, v) => { C[j][i] = v; });
    turn((i, j) => V[i][j], (i, j, v) => { V[i][j] = v; });
  }
  const order = Array.from({ length: k }, (_, i) => i).sort((a, b) => C[b][b] - C[a][a]);
  return { mean, basis: order.slice(0, keep).map((j) => V.map((r) => +r[j].toFixed(5))) };
}

/** Light from the sky thrown back, twice round, then both sets as bytes. */
function finish(s) {
  const { nx, nz, lx, lz } = s.h, n = lx * lz * LAYERS, R = s.litRays, dirs = directions(R);
  const d = emptyData(s.h);
  d.base.set(s.base);
  fillInside(s.inside, nx, nz, LAYERS, 4, (p, c) => s.vis[p * 4 + c], (p, c, v) => { s.vis[p * 4 + c] = v; }, (p) => s.vis[p * 4] < 96);
  // the outermost probes see open country, so the grid's edge doesn't show
  for (let k = 0; k < LAYERS; k++) for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) if (!i || !j || i === nx - 1 || j === nz - 1) s.vis.set([255, 128, 128, 128], ((k * nz + j) * nx + i) * 4);
  d.vis.set(s.vis);

  const colour = new Float32Array(n * 3), sky = new Float32Array(n), sun = s.sunLit, seen = new Float32Array(n * R), at = new Int32Array(n * R).fill(-1);
  for (let p = 0; p < n; p++) {
    if (s.litInside[p]) continue;
    const [x, y, z] = probeAt(s, p);
    for (let r = 0; r < R; r++) {
      const o = p * R + r, id = s.hitId[o], w = blocked(s, o, id, dirs[r][1]);
      if (!w) continue;
      for (let c = 0; c < 3; c++) colour[p * 3 + c] += w * (id < 0 ? s.openColour[c] : s.albedo[id * 3 + c]);
      if (id < 0) { seen[o] = 1; continue; }
      const T = s.hitT[o], f = s.flip(id, dirs[r]), ax = s.normal[id * 3] * f, ay = s.normal[id * 3 + 1] * f, az = s.normal[id * 3 + 2] * f;
      const px = x + dirs[r][0] * T + ax, py = y + dirs[r][1] * T + ay, pz = z + dirs[r][2] * T + az;
      const i = Math.floor((px - s.h.x0) / s.h.cell), j = Math.floor((pz - s.h.z0) / s.h.cell);
      if (i < 0 || j < 0 || i >= nx || j >= nz) { seen[o] = 0.5 + 0.5 * ay; continue; }
      const k = Math.min(LAYERS - 1, Math.round(layerAt(py - (s.h.base[0] + s.base[j * nx + i] * s.h.base[1])))), v = ((k * nz + j) * nx + i) * 4;
      const up = ay * ay;
      seen[o] = Math.min(1, Math.max(0, ((ay > 0 ? up * s.vis[v] : 0) + (1 - up) * s.vis[v + 1] + (s.vis[v + 2] - 128) * ax + (s.vis[v + 3] - 128) * az) / 255));
      const q = (k * lz + (j >> 1)) * lx + (i >> 1);
      at[o] = s.litInside[q] ? -1 : q;
    }
  }
  const first = Float32Array.from(sun);
  for (let round = 0; round < 3; round++) { // (the first round is the light that comes straight from the sky)
    const skyWas = sky.slice(), sunWas = sun.slice();
    for (let p = 0; p < n; p++) {
      if (s.litInside[p]) continue;
      let sum = 0, all = 0;
      const more = new Float64Array(NODES);
      for (let r = 0; r < R; r++) {
        const o = p * R + r, id = s.hitId[o], w = blocked(s, o, id, dirs[r][1]);
        if (!w) continue;
        all += w;
        const l = w * (id < 0 ? s.openAlbedo : s.lum[id]), q = at[o], back = (1 - seen[o]) * l;
        sum += l * seen[o] + (q < 0 ? 0 : back * skyWas[q]);
        if (round && q >= 0 && back > 0.002) for (let k = 0; k < NODES; k++) more[k] += back * sunWas[k * n + q];
      }
      sky[p] = all ? sum / all : 0;
      if (round && all) for (let k = 0; k < NODES; k++) sun[k * n + p] = first[k * n + p] + more[k] / all;
    }
  }
  const share = (p, c) => colour[p * 3 + c] / (colour[p * 3] + colour[p * 3 + 1] + colour[p * 3 + 2] || 1);
  const lit = new Float32Array(n * (3 + NODES)); // sky, red, blue, sun ...
  for (let p = 0; p < n; p++) { lit[p] = sky[p] / LIT_MAX; lit[n + p] = share(p, 0); lit[2 * n + p] = share(p, 2); for (let k = 0; k < NODES; k++) lit[(3 + k) * n + p] = sun[k * n + p] / LIT_MAX; }
  const upSeen = (p) => { const i = p % lx, j = Math.floor(p / lx) % lz, k = Math.floor(p / (lx * lz)); return s.vis[((k * nz + j * 2) * nx + i * 2) * 4] < 96; };
  fillInside(s.litInside, lx, lz, LAYERS, 3 + NODES, (p, c) => lit[c * n + p], (p, c, v) => { lit[c * n + p] = v; }, upSeen);
  const byte = (v) => Math.round(Math.min(1, Math.max(0, v)) * 255);
  for (let p = 0; p < n; p++) { d.sky[p] = byte(lit[p]); d.red[p] = byte(lit[n + p]); d.blue[p] = byte(lit[2 * n + p]); }
  const nodes = lit.subarray(3 * n).map((v) => v * 255), { mean, basis } = principal(nodes, NODES, PARTS), { step } = d.h.sun;
  d.h.sun = { mean, basis, step };
  for (let c = 0; c < PARTS; c++) for (let p = 0; p < n; p++) {
    let v = 0;
    for (let k = 0; k < NODES; k++) v += (nodes[k * n + p] - mean[k]) * basis[c][k];
    d.sun[c * n + p] = Math.max(-127, Math.min(127, Math.round(v / step)));
  }
  return d;
}

export async function bake(s, { threads = 2, log = () => {} } = {}) {
  const { trace, flip, ...plain } = s;
  const helpers = Array.from({ length: threads - 1 }, () => new Worker(fileURLToPath(import.meta.url), { workerData: { bounce: plain } }));
  try {
    for (const name of ['vis', 'hits', 'sun']) {
      const t0 = Date.now(), counter = shared(Int32Array, 1);
      const others = helpers.map((w) => new Promise((res, rej) => { w.once('message', res); w.once('error', rej); w.postMessage({ name, counter }); }));
      take(s, name, counter);
      await Promise.all(others);
      log(`${name}: ${((Date.now() - t0) / 1000).toFixed(1)} s`);
    }
  } finally { for (const w of helpers) await w.terminate(); }
  const t0 = Date.now(), d = finish(s);
  log(`finish: ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  return d;
}

export const deflate = (body) => zlib.deflateRawSync(body, { level: 9, memLevel: 9 });

if (isMainThread && process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const opt = (name, or) => { const i = process.argv.indexOf(`--${name}`); return i < 0 ? or : process.argv[i + 1]; };
  const out = path.resolve(opt('out', path.join(ROOT, 'public/data/bounce.bin')));
  if (process.argv.includes('--check')) {
    const { splitFile } = await import('../src/render/bounceGrid.ts');
    const now = inputKey(), was = fs.existsSync(out) ? splitFile(fs.readFileSync(out)).h.key : 'missing';
    console.log(now === was ? `bounce grid: up to date (${now})` : `bounce grid: baked from other data (${was}, now ${now}): run node scripts/bounce-bake.mjs`);
    process.exit(now === was ? 0 : 1);
  }
  os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL);
  const t0 = Date.now(), log = (m) => console.log(`[${((Date.now() - t0) / 1000).toFixed(0).padStart(3)} s] ${m}`);
  let scene = await loadScene(log);
  const area = opt('area', '')?.split(',').map(Number);
  const [cx, cy] = scene.aoi.center, [hx, hy] = scene.aoi.half;
  let rect = [cx - hx, -cy - hy, cx + hx, -cy + hy];
  if (area?.length === 3) { const [x, y, r] = area; rect = [x - r, -y - r, x + r, -y + r]; scene = clip(scene, x, y, r + 250); }
  const s = prepare(scene, rect, { cell: +opt('cell', 3), rays: +opt('rays', 96) });
  log(`${(scene.tris.length / 9e6).toFixed(2)} M triangles, ${s.h.nx} x ${s.h.nz} x ${LAYERS} probes at ${s.h.cell} m`);
  const d = await bake(s, { threads: Math.min(2, Math.max(1, +opt('threads', 2))), log });
  d.h.key = area?.length === 3 ? 'area' : inputKey();
  const file = joinFile(d.h, deflate(packBody(d)));
  fs.writeFileSync(out, file);
  const share = (a) => (a.reduce((n, v) => n + v, 0) / a.length * 100).toFixed(0);
  log(`${path.relative(ROOT, out)}: ${(file.length / 1e6).toFixed(2)} MB; inside buildings ${share(s.inside)} %`);
  process.exit(0);
}
