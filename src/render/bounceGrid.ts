/**
 * The bounced-light grid (docs/BOUNCE_LIGHT.md): its file, its layout and the arithmetic that the bake
 * (scripts/bounce-bake.mjs), the runtime (src/render/bounce.ts), its shader (CM_BOUNCE) and the tests share. No three.js,
 * no DOM: Node imports this file as it is.
 *
 * Probes stand on a horizontal grid in LAYERS heights over a smooth copy of the ground (the base map). Two sets:
 *   vis (fine)   how much sky a surface sees there: facing up, facing sideways on average, and which way is more open
 *   lit (coarse) the light the surroundings throw back, per unit of light: sky (once), sun (one value per SUN_NODE,
 *                blended for the sun's place), and its colour
 * World frame: three.js (x east, y up, z south).
 */
export const LAYERS = 6;
/** height of a layer over the base map (m): 0.6, 2.1, 4.7, 9.2, 17, 30.6 */
const H0 = 0.6, HA = 2, HB = 1.25;
export const layerHeight = (k: number) => H0 + HA * (2 ** (k / HB) - 1);
export const layerAt = (h: number) => Math.log2(1 + Math.max(h - H0, 0) / HA) * HB;
/** GLSL of layerAt() */
export const LAYER_GLSL = `log2( 1.0 + max( h - ${H0.toFixed(2)}, 0.0 ) * ${(1 / HA).toFixed(3)} ) * ${HB.toFixed(3)}`;
/** a surface looks its light up this far out along its normal (m), so a wall never reads the probes behind it */
export const REACH = 1.25;
/** height over the base map where the grid's effect starts to end, and where it has ended (m) */
export const TOP: [number, number] = [30, 45];
/** a stored lit value of 1 (255) is this much light sent back per unit of light received */
export const LIT_MAX = 0.6;

// ---------------------------------------------------------------- the sun's places

const LAT = 40.4443 * Math.PI / 180;
const DECL = [-23.44, 0, 23.44].map((d) => d * Math.PI / 180);
/** share of the half day from noon (negative: morning) */
const HOURS = [-0.92, -0.62, -0.3, 0, 0.3, 0.62, 0.92];
const halfDay = (decl: number) => Math.acos(Math.min(1, Math.max(-1, -Math.tan(LAT) * Math.tan(decl))));

export function sunDirection(decl: number, hour: number): [number, number, number] {
  const cd = Math.cos(decl), sd = Math.sin(decl), ch = Math.cos(hour);
  return [-cd * Math.sin(hour), Math.sin(LAT) * sd + Math.cos(LAT) * cd * ch, -(Math.cos(LAT) * sd - Math.sin(LAT) * cd * ch)];
}
/** directions the sun's bounce is baked for: three seasons × seven times of day */
export const SUN_NODES: [number, number, number][] = DECL.flatMap((d) => HOURS.map((u) => sunDirection(d, u * halfDay(d))));

/** The four nodes round a direction toward the sun (or the moon) and their weights, into `idx` and `w`. */
export function sunWeights(x: number, y: number, z: number, idx: Int32Array | number[], w: Float32Array | number[]) {
  const n = -z, l = Math.hypot(x, y, z) || 1;
  const decl = Math.asin(Math.min(1, Math.max(-1, (Math.sin(LAT) * y + Math.cos(LAT) * n) / l)));
  const hour = Math.atan2(-x, Math.cos(LAT) * y - Math.sin(LAT) * n);
  const at = (list: number[], v: number): [number, number] => {
    if (v <= list[0]) return [0, 0];
    for (let i = 1; i < list.length; i++) if (v < list[i]) return [i - 1, (v - list[i - 1]) / (list[i] - list[i - 1])];
    return [list.length - 2, 1];
  };
  const d = Math.min(DECL[2], Math.max(DECL[0], decl));
  const [di, dt] = at(DECL, d), [hi, ht] = at(HOURS, hour / halfDay(d)), H = HOURS.length;
  idx[0] = di * H + hi; idx[1] = di * H + hi + 1; idx[2] = (di + 1) * H + hi; idx[3] = (di + 1) * H + hi + 1;
  w[0] = (1 - dt) * (1 - ht); w[1] = (1 - dt) * ht; w[2] = dt * (1 - ht); w[3] = dt * ht;
}

/** For the sun toward (x, y, z): the bounce's constant and the factor of each stored part, into `out` (constant first). */
export function sunMix(h: BounceHeader, x: number, y: number, z: number, out: Float32Array) {
  const idx = [0, 0, 0, 0], w = [0, 0, 0, 0], { mean, basis, step } = h.sun;
  sunWeights(x, y, z, idx, w);
  out.fill(0);
  for (let k = 0; k < 4; k++) {
    out[0] += w[k] * mean[idx[k]];
    for (let c = 0; c < basis.length; c++) out[c + 1] += w[k] * basis[c][idx[k]] * step;
  }
}

/** Write the coarse probes [from, to) as the GPU reads them (RGBA: from the sky, from the sun, red share, blue share). */
export function composeLit(d: BounceData, mix: Float32Array, out: Uint8Array | Uint8ClampedArray, from: number, to: number) {
  const n = d.h.lx * d.h.lz * d.h.layers, parts = mix.length - 1, s = d.sun;
  for (let p = from; p < to; p++) {
    let v = mix[0];
    for (let c = 0, o = p; c < parts; c++, o += n) v += s[o] * mix[c + 1];
    const o = p * 4;
    out[o] = d.sky[p]; out[o + 1] = v < 0 ? 0 : v > 255 ? 255 : v; out[o + 2] = d.red[p]; out[o + 3] = d.blue[p];
  }
}

// ---------------------------------------------------------------- the file

export interface BounceHeader {
  /** hash of what it was baked from (scripts/bounce-bake.mjs --check) */
  key: string;
  /** west and north edge of the grid in three.js x / z, probes at the centres of `cell` m squares */
  x0: number; z0: number;
  nx: number; nz: number; cell: number;
  /** the coarse set covers the same rectangle */
  lx: number; lz: number;
  layers: number;
  /** base height = min + byte * step */
  base: [number, number];
  /** quantisation steps (of 255) of vis, sky and colour values in the file */
  q: [number, number, number];
  /** the sun's bounce over SUN_NODES (bytes) = mean + sum of parts * step * basis: neighbouring suns light much the same */
  sun: { mean: number[]; basis: number[][]; step: number };
}
export interface BounceData {
  h: BounceHeader;
  /** nx * nz */
  base: Uint8Array;
  /** RGBA per probe (x fastest, then z, then layer): sky seen facing up, facing sideways (mean), lean to +x, lean to +z (128 = none) */
  vis: Uint8Array;
  /** per coarse probe: light sent back from the sky (LIT_MAX), share of red, share of blue */
  sky: Uint8Array; red: Uint8Array; blue: Uint8Array;
  /** per coarse probe and part of the sun's bounce (part slowest) */
  sun: Int8Array;
}
const MAGIC = 0x4e424d43; // 'CMBN'

/** Paeth-free planar prediction (left + up - upleft, clamped): writes / reads a w × h plane of small integers. */
function predict(p: ArrayLike<number>, o: number, i: number, j: number, w: number) {
  if (!i && !j) return 0;
  if (!j) return p[o - 1];
  if (!i) return p[o - w];
  const a = p[o - 1], b = p[o - w], c = p[o - w - 1];
  return c >= Math.max(a, b) ? Math.min(a, b) : c <= Math.min(a, b) ? Math.max(a, b) : a + b - c;
}

/** every plane of the file in order: [source, first element, stride, width, height, quantisation step] */
function* planes(d: BounceData): Generator<[Uint8Array | Int8Array, number, number, number, number, number]> {
  const { nx, nz, lx, lz, layers, sun, q } = d.h;
  yield [d.base, 0, 1, nx, nz, 1];
  for (let c = 0; c < 4; c++) for (let k = 0; k < layers; k++) yield [d.vis, k * nx * nz * 4 + c, 4, nx, nz, q[0]];
  for (const [a, s] of [[d.sky, q[1]], [d.red, q[2]], [d.blue, q[2]]] as [Uint8Array, number][]) for (let k = 0; k < layers; k++) yield [a, k * lx * lz, 1, lx, lz, s];
  for (let k = 0; k < layers * sun.basis.length; k++) yield [d.sun, k * lx * lz, 1, lx, lz, 0]; // (whole numbers already, signed)
}
const levels = (step: number) => (step ? Math.round(255 / step) : 0);

/** the body before compression: one byte per value, the difference from its prediction */
export function packBody(d: BounceData): Uint8Array {
  const out: Uint8Array[] = [];
  for (const [src, first, stride, w, h, step] of planes(d)) {
    const n = levels(step), v = step ? new Uint8Array(w * h) : new Int8Array(w * h), r = new Uint8Array(w * h);
    for (let i = 0; i < v.length; i++) v[i] = step ? Math.round(src[first + i * stride] / 255 * n) : src[first + i * stride];
    for (let j = 0, o = 0; j < h; j++) for (let i = 0; i < w; i++, o++) r[o] = v[o] - predict(v, o, i, j, w);
    out.push(r);
  }
  const body = new Uint8Array(out.reduce((s, r) => s + r.length, 0));
  let at = 0;
  for (const r of out) { body.set(r, at); at += r.length; }
  return body;
}

export function emptyData(h: BounceHeader): BounceData {
  const a = h.nx * h.nz, b = h.lx * h.lz * h.layers;
  return { h, base: new Uint8Array(a), vis: new Uint8Array(a * h.layers * 4), sky: new Uint8Array(b), red: new Uint8Array(b), blue: new Uint8Array(b), sun: new Int8Array(b * h.sun.basis.length) };
}

export function unpackBody(h: BounceHeader, body: Uint8Array): BounceData {
  const d = emptyData(h);
  let at = 0;
  for (const [dst, first, stride, w, hh, step] of planes(d)) {
    const n = levels(step), v = step ? new Uint8Array(w * hh) : new Int8Array(w * hh), lut = Uint8Array.from({ length: 256 }, (_, i) => Math.round(Math.min(i, n) / n * 255));
    for (let j = 0, o = 0; j < hh; j++) for (let i = 0; i < w; i++, o++) { v[o] = body[at + o] + predict(v, o, i, j, w); dst[first + o * stride] = step ? lut[v[o]] : v[o]; }
    at += v.length;
  }
  if (at !== body.length) throw new Error(`bounce grid: ${body.length} bytes, expected ${at}`);
  return d;
}

/** file = magic, header length, JSON header, deflate-raw body */
export function joinFile(h: BounceHeader, deflated: Uint8Array): Uint8Array {
  const head = new TextEncoder().encode(JSON.stringify(h));
  const out = new Uint8Array(8 + head.length + deflated.length), v = new DataView(out.buffer);
  v.setUint32(0, MAGIC, true);
  v.setUint32(4, head.length, true);
  out.set(head, 8);
  out.set(deflated, 8 + head.length);
  return out;
}
export function splitFile(file: Uint8Array): { h: BounceHeader; deflated: Uint8Array } {
  const v = new DataView(file.buffer, file.byteOffset, file.byteLength);
  if (file.length < 8 || v.getUint32(0, true) !== MAGIC) throw new Error('not a bounce grid');
  const n = v.getUint32(4, true);
  return { h: JSON.parse(new TextDecoder().decode(file.subarray(8, 8 + n))) as BounceHeader, deflated: file.subarray(8 + n) };
}

// ---------------------------------------------------------------- the lookup (what CM_BOUNCE does on the GPU)

/** trilinear read of one channel, clamped at the edges; u, v in 0..1, k = layer (fractional) */
export function tri(a: Uint8Array, first: number, stride: number, nx: number, nz: number, layers: number, u: number, v: number, k: number): number {
  const fx = Math.min(Math.max(u * nx - 0.5, 0), nx - 1), fz = Math.min(Math.max(v * nz - 0.5, 0), nz - 1), fk = Math.min(Math.max(k, 0), layers - 1);
  const i = Math.min(Math.floor(fx), nx - 2), j = Math.min(Math.floor(fz), nz - 2), l = Math.min(Math.floor(fk), Math.max(layers - 2, 0));
  const tx = fx - i, tz = fz - j, tk = fk - l;
  const at = (ii: number, jj: number, kk: number) => a[first + ((kk * nz + jj) * nx + ii) * stride];
  const plane = (kk: number) => (at(i, j, kk) * (1 - tx) + at(i + 1, j, kk) * tx) * (1 - tz) + (at(i, j + 1, kk) * (1 - tx) + at(i + 1, j + 1, kk) * tx) * tz;
  const p = plane(l);
  return (layers > 1 && tk > 0 ? p + (plane(l + 1) - p) * tk : p) / 255;
}

/** base height under three.js (x, z) */
export function baseAt(d: BounceData, x: number, z: number): number {
  const { x0, z0, nx, nz, cell, base } = d.h;
  return base[0] + tri(d.base, 0, 1, nx, nz, 1, (x - x0) / (nx * cell), (z - z0) / (nz * cell), 0) * 255 * base[1];
}

/** where a surface point p with normal n looks up: [u, v, layer, height over the base] */
export function lookup(d: BounceData, x: number, y: number, z: number, nx: number, ny: number, nz: number): [number, number, number, number] {
  const X = x + nx * REACH, Y = y + ny * REACH, Z = z + nz * REACH, h = Y - baseAt(d, X, Z);
  return [(X - d.h.x0) / (d.h.nx * d.h.cell), (Z - d.h.z0) / (d.h.nz * d.h.cell), layerAt(h), h];
}

/** share of the sky a surface sees, in the terms of openVis() */
export function visAt(d: BounceData, l: [number, number, number, number], nx: number, ny: number, nz: number): number {
  const g = d.h, c = (k: number) => tri(d.vis, k, 4, g.nx, g.nz, g.layers, l[0], l[1], l[2]);
  const up = ny * ny;
  const v = (ny > 0 ? up * c(0) : 0) + (1 - up) * c(1) + (c(2) - 128 / 255) * nx + (c(3) - 128 / 255) * nz;
  return Math.min(1, Math.max(0, v));
}

/** light a coarse lookup gives back for a unit of sky and of sun light: [from sky, from sun, red, green, blue shares] */
export function litAt(d: BounceData, lit: Uint8Array, l: [number, number, number, number]): [number, number, number, number, number] {
  const g = d.h, c = (k: number) => tri(lit, k, 4, g.lx, g.lz, g.layers, l[0], l[1], l[2]);
  const r = c(2), b = c(3);
  return [c(0) * LIT_MAX, c(1) * LIT_MAX, r, 1 - r - b, b];
}
