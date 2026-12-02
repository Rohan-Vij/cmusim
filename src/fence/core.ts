/**
 * The Fence: everything the browser and the Node server must agree on, bit for bit.
 *
 * - the paint atlas layout (one UV island per post and per rail bay, derived from the placement spec),
 * - the op schema (strokes, admin repaint / rollback) and its validation and rate limits,
 * - stroke expansion into dabs (spray discs + drips) and the dab coverage formula,
 * - a CPU rasterizer of that formula (the server's snapshot atlas; the GPU shader in atlas.ts mirrors it),
 * - the base coat (overnight repaint) image.
 *
 * No imports, erasable TypeScript only: Node 24 runs this file directly (server/keys/fence.mjs imports it).
 *
 * Atlas coordinates: x right, y "up" in texels, row y of the CPU buffer = GL texel row y = v (y + 0.5) / H.
 * PNG snapshots are written in buffer row order and uploaded without a flip.
 */

export const ATLAS_W = 2048;
export const ATLAS_H = 1024;
/** texels per metre on every island (≈ 6 mm texels) */
export const TEXELS_PER_M = 160;
/** empty texels between islands; base coat and paint run GUTTER / 2 into it so mipmaps don't bleed */
export const GUTTER = 8;
export const BLEED = GUTTER / 2;
/** stroke points are fixed point: quarter texels */
export const PT_SCALE = 4;

export interface FenceSpec {
  length: number;
  bays: number;
  post: { width: number; height: number };
  rail: { height: number; thickness: number; centers: number[] };
}

export interface Island {
  id: number;
  kind: 'post' | 'rail';
  /** post index, or rail bay index */
  index: number;
  /** rail number (0 = lower) for rails, -1 for posts */
  rail: number;
  x: number; y: number; w: number; h: number;
}

export interface Layout {
  spec: FenceSpec;
  islands: Island[];
  /** rail cross-section arc-length table: theta at t = k / (ARC_N) */
  railTheta: Float64Array;
  /** perimeters (m) */
  railCirc: number;
  postCirc: number;
  /** post meridian: [radius scale, height (m)] from the foot to the apex, and the cumulative length */
  postMeridian: number[][];
  postMeridianLen: number[];
}

// ---------------------------------------------------------------- cross-sections

/** superellipse exponent: 2 = ellipse, larger = squarer */
export const RAIL_EXP = 3.2;
export const POST_EXP = 2.8;
const ARC_N = 256;

const spow = (c: number, e: number) => Math.sign(c) * Math.pow(Math.abs(c), 2 / e);

/** rail cross-section at angle theta (0 = bottom, pi/2 = front (+z), pi = top): [z, y] for half-sizes a (z), b (y) */
export function railSection(theta: number, a: number, b: number): [number, number] {
  return [a * spow(Math.sin(theta), RAIL_EXP), -b * spow(Math.cos(theta), RAIL_EXP)];
}

/** post cross-section at angle phi (0 = +x, pi/2 = +z): [x, z] */
export function postSection(phi: number, a: number): [number, number] {
  return [a * spow(Math.cos(phi), POST_EXP), a * spow(Math.sin(phi), POST_EXP)];
}

function perimeter(f: (t: number) => [number, number]): { len: number; theta: Float64Array } {
  const M = 2048;
  const cum = new Float64Array(M + 1);
  let [px, py] = f(0);
  for (let i = 1; i <= M; i++) {
    const [x, y] = f((i / M) * Math.PI * 2);
    cum[i] = cum[i - 1] + Math.hypot(x - px, y - py);
    px = x; py = y;
  }
  const len = cum[M];
  const theta = new Float64Array(ARC_N + 1);
  let j = 0;
  for (let k = 0; k <= ARC_N; k++) {
    const target = (k / ARC_N) * len;
    while (j < M && cum[j + 1] < target) j++;
    const seg = cum[j + 1] - cum[j] || 1;
    theta[k] = ((j + (target - cum[j]) / seg) / M) * Math.PI * 2;
  }
  return { len, theta };
}

/** theta on the rail cross-section at arc-length fraction t in [0, 1] */
export function railThetaAt(layout: Layout, t: number): number {
  const f = Math.min(Math.max(t, 0), 1) * ARC_N;
  const k = Math.min(Math.floor(f), ARC_N - 1);
  return layout.railTheta[k] + (layout.railTheta[k + 1] - layout.railTheta[k]) * (f - k);
}

/** post meridian, foot to apex: [radius scale, height] (height as a fraction of post.height up to the shoulder) */
function meridian(h: number): number[][] {
  return [
    [1.3, 0], [1.17, 0.05], [1.06, 0.12], [1.02, 0.25], [1.03, 0.4], [1.0, 0.55], [1.03, 0.72], [1.0, 0.85],
    [0.99, h - 0.11], [0.93, h - 0.05], [0.78, h - 0.01], [0.55, h + 0.03], [0.28, h + 0.05], [0, h + 0.06],
  ];
}

export function makeLayout(spec: FenceSpec): Layout {
  const D = TEXELS_PER_M;
  const rail = perimeter((th) => railSection(th, spec.rail.thickness / 2, spec.rail.height / 2));
  const post = perimeter((ph) => postSection(ph, spec.post.width / 2));
  const mer = meridian(spec.post.height);
  const merLen = [0];
  for (let i = 1; i < mer.length; i++) {
    const dr = (mer[i][0] - mer[i - 1][0]) * spec.post.width / 2;
    merLen.push(merLen[i - 1] + Math.hypot(dr, mer[i][1] - mer[i - 1][1]));
  }
  const bayLen = spec.length / spec.bays;
  const islands: Island[] = [];
  const railW = Math.ceil(bayLen * D), railH = Math.ceil(rail.len * D);
  const postW = Math.ceil(post.len * D * 1.08), postH = Math.ceil(merLen[merLen.length - 1] * D);
  // shelf packing: rail bays first (wide), then posts
  let x = GUTTER, y = GUTTER, rowH = 0;
  const place = (w: number, h: number) => {
    if (x + w + GUTTER > ATLAS_W) { x = GUTTER; y += rowH + GUTTER; rowH = 0; }
    const at = { x, y };
    x += w + GUTTER;
    rowH = Math.max(rowH, h);
    return at;
  };
  for (let r = 0; r < spec.rail.centers.length; r++) {
    for (let b = 0; b < spec.bays; b++) {
      const p = place(railW, railH);
      islands.push({ id: islands.length, kind: 'rail', index: b, rail: r, x: p.x, y: p.y, w: railW, h: railH });
    }
  }
  for (let i = 0; i <= spec.bays; i++) {
    const p = place(postW, postH);
    islands.push({ id: islands.length, kind: 'post', index: i, rail: -1, x: p.x, y: p.y, w: postW, h: postH });
  }
  if (y + rowH + GUTTER > ATLAS_H) throw new Error(`fence atlas overflow: ${y + rowH} > ${ATLAS_H}`);
  return {
    spec, islands, railTheta: rail.theta, railCirc: rail.len, postCirc: post.len, postMeridian: mer, postMeridianLen: merLen,
  };
}

/** the island containing atlas point (x, y), or -1 */
export function islandAt(layout: Layout, x: number, y: number): number {
  for (const isl of layout.islands) {
    if (x >= isl.x && x < isl.x + isl.w && y >= isl.y && y < isl.y + isl.h) return isl.id;
  }
  return -1;
}

/**
 * Downhill direction for running paint at an atlas point: [dx, dy, strength]. Posts run straight down
 * (−y). A rail island's y goes round the cross-section from the bottom (t = 0) over the front, top and
 * back: on the front paint runs to −y, on the back to +y, and the top and the underside don't run.
 */
export function downAt(layout: Layout, island: Island, y: number): [number, number, number] {
  if (island.kind === 'post') return [0, -1, 1];
  const t = (y - island.y) / island.h;
  const s = Math.sin(railThetaAt(layout, t));
  return [0, s >= 0 ? -1 : 1, Math.abs(s)];
}

// ---------------------------------------------------------------- ops

export interface StrokeOp {
  t: 's';
  /** client-chosen id, unique per author (dedupe + local echo matching) */
  id: string;
  /** island id; every point must lie on it */
  i: number;
  /** colour 0xRRGGBB (sRGB) */
  c: number;
  /** nozzle radius, texels */
  r: number;
  /** points, flat [x0, y0, x1, y1, …] in quarter texels */
  p: number[];
  /** client timestamp (ms) */
  ts?: number;
  /** author id, stamped by the server */
  a?: string;
  /** server sequence number, stamped by the server */
  q?: number;
}

export interface BaseCoat { rail: number; post: number }

export interface RepaintOp { t: 'repaint'; token?: string; base?: BaseCoat; a?: string; q?: number; ts?: number }
/** admin: remove strokes of the current epoch by author, by id, or from a sequence number on */
export interface RollbackOp { t: 'rollback'; token?: string; author?: string; ids?: string[]; since?: number; a?: string; q?: number; ts?: number }
export type FenceOp = StrokeOp | RepaintOp | RollbackOp;

export interface FenceSnapshot { seq: number; url?: string; data?: string }

/** the shared value of key 'fence' */
export interface FenceState {
  v: 1;
  /** bumps on every repaint */
  epoch: number;
  /** bumps on every rollback (clients reload) */
  rev: number;
  base: BaseCoat;
  /** atlas image covering every stroke with q <= snap.seq of this epoch; null = base coat only */
  snap: FenceSnapshot | null;
  /** last sequence number handed out */
  seq: number;
  /** strokes after the snapshot, in order */
  ops: StrokeOp[];
}

export const LIMITS = {
  maxPoints: 64,
  minR: 3,
  maxR: 48,
  /** total path length of one stroke, texels */
  maxLen: 2400,
  maxIdLen: 40,
  /** token buckets per author */
  strokesPerSec: 8,
  strokeBurst: 24,
  pointsPerSec: 90,
  pointsBurst: 360,
  /** registry-level cap */
  maxOpsPerSec: 12,
};

export const SAMPLE_HZ = 30;

const isInt = (n: unknown): n is number => typeof n === 'number' && Number.isInteger(n);

/** Validates a stroke and returns a clean copy (only known fields), or a reason string. */
export function cleanStroke(op: unknown, layout: Layout): StrokeOp | string {
  if (!op || typeof op !== 'object') return 'not an object';
  const o = op as Record<string, unknown>;
  if (o.t !== 's') return 'not a stroke';
  if (typeof o.id !== 'string' || !o.id || o.id.length > LIMITS.maxIdLen) return 'bad id';
  if (!isInt(o.i) || o.i < 0 || o.i >= layout.islands.length) return 'bad island';
  if (!isInt(o.c) || o.c < 0 || o.c > 0xffffff) return 'bad colour';
  if (!isInt(o.r) || o.r < LIMITS.minR || o.r > LIMITS.maxR) return 'bad size';
  const p = o.p;
  if (!Array.isArray(p) || p.length < 2 || p.length % 2 || p.length > LIMITS.maxPoints * 2) return 'bad points';
  const isl = layout.islands[o.i];
  let len = 0;
  for (let k = 0; k < p.length; k += 2) {
    const x = p[k], y = p[k + 1];
    if (!isInt(x) || !isInt(y)) return 'bad point';
    const fx = x / PT_SCALE, fy = y / PT_SCALE;
    if (fx < isl.x || fx > isl.x + isl.w || fy < isl.y || fy > isl.y + isl.h) return 'point off island';
    if (k) len += Math.hypot(x - (p[k - 2] as number), y - (p[k - 1] as number)) / PT_SCALE;
  }
  if (len > LIMITS.maxLen) return 'stroke too long';
  const out: StrokeOp = { t: 's', id: o.id, i: o.i, c: o.c, r: o.r, p: (p as number[]).slice() };
  if (typeof o.ts === 'number' && Number.isFinite(o.ts)) out.ts = Math.round(o.ts);
  return out;
}

export class TokenBucket {
  private tokens: number;
  private at: number;
  private cap: number;
  private rate: number;
  constructor(cap: number, rate: number, now: number) { this.cap = cap; this.rate = rate; this.tokens = cap; this.at = now; }
  take(n: number, now: number): boolean {
    this.tokens = Math.min(this.cap, this.tokens + ((now - this.at) / 1000) * this.rate);
    this.at = now;
    if (this.tokens < n) return false;
    this.tokens -= n;
    return true;
  }
  /** tokens available at `now` (no change) */
  peek(now: number): number { return Math.min(this.cap, this.tokens + ((now - this.at) / 1000) * this.rate); }
}

/** stroke + point buckets for one author (the server keeps one per client; the tool keeps its own) */
export class StrokeLimiter {
  private strokes: TokenBucket;
  private points: TokenBucket;
  constructor(now: number) {
    this.strokes = new TokenBucket(LIMITS.strokeBurst, LIMITS.strokesPerSec, now);
    this.points = new TokenBucket(LIMITS.pointsBurst, LIMITS.pointsPerSec, now);
  }
  allow(nPoints: number, now: number): boolean {
    if (this.strokes.peek(now) < 1 || this.points.peek(now) < nPoints) return false;
    this.strokes.take(1, now);
    this.points.take(nPoints, now);
    return true;
  }
  canPoints(nPoints: number, now: number): boolean {
    return this.strokes.peek(now) >= 1 && this.points.peek(now) >= nPoints;
  }
}

// ---------------------------------------------------------------- dabs

/** one spray disc (kind 0) or drip (kind 1); x, y in texels */
export interface Dab {
  kind: 0 | 1;
  x: number; y: number;
  /** disc radius, or drip width */
  r: number;
  /** disc flow, or drip opacity */
  a: number;
  /** drip direction and length (texels) */
  dx: number; dy: number; len: number;
  seed: number;
  col: number;
  /** clip rect (island + bleed) */
  x0: number; y0: number; x1: number; y1: number;
}

export const FLOW = 0.2;
export const HARD = 0.35;
export const DRIP_ALPHA = 0.88;
const MAX_DABS = 480;

export function fnv1a(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return h >>> 0;
}

/** integer hash → [0, 1]; atlas.ts has the same function in GLSL (uint arithmetic) */
export function hash01(x: number, y: number, seed: number): number {
  let h = (Math.imul(x, 0x27d4eb2d) ^ Math.imul(y, 0x165667b1) ^ Math.imul(seed, 0x9e3779b9)) >>> 0;
  h ^= h >>> 15; h = Math.imul(h, 0x85ebca6b) >>> 0;
  h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35) >>> 0;
  h ^= h >>> 16;
  return (h & 0xffff) / 65535;
}

const seed24 = (a: number, b: number) => (Math.imul(a ^ Math.imul(b + 1, 0x9e3779b9), 0x85ebca6b) >>> 8) & 0xffffff;

/** Expand a (clean) stroke into its dabs, deterministically: discs along the path, then drips where paint pooled. */
export function expandStroke(op: StrokeOp, layout: Layout): Dab[] {
  const isl = layout.islands[op.i];
  const clip = { x0: isl.x - BLEED, y0: isl.y - BLEED, x1: isl.x + isl.w + BLEED, y1: isl.y + isl.h + BLEED };
  const r = op.r;
  const pts: number[] = [];
  for (let k = 0; k < op.p.length; k++) pts.push(op.p[k] / PT_SCALE);
  const n = pts.length / 2;
  let total = 0;
  for (let k = 1; k < n; k++) total += Math.hypot(pts[2 * k] - pts[2 * k - 2], pts[2 * k + 1] - pts[2 * k - 1]);
  const spacing = Math.max(r * 0.3, 1, total / Math.max(1, MAX_DABS - n));
  const base = fnv1a(op.id) ^ Math.imul(op.i + 1, 0x632be5ab);
  const dabs: Dab[] = [];
  const disc = (x: number, y: number) => {
    dabs.push({ kind: 0, x, y, r, a: FLOW, dx: 0, dy: 0, len: 0, seed: seed24(base, dabs.length), col: op.c, ...clip });
  };
  disc(pts[0], pts[1]);
  for (let k = 1; k < n; k++) {
    const ax = pts[2 * k - 2], ay = pts[2 * k - 1], bx = pts[2 * k], by = pts[2 * k + 1];
    const L = Math.hypot(bx - ax, by - ay);
    const m = Math.floor(L / spacing);
    for (let j = 1; j <= m; j++) {
      const t = (j * spacing) / L;
      if (t >= 1) break;
      disc(ax + (bx - ax) * t, ay + (by - ay) * t);
    }
    disc(bx, by);
  }
  // drips: where many dabs piled up (the can lingered), paint runs downhill
  const discs = dabs.length;
  const near2 = (r * 0.5) * (r * 0.5);
  const drips: number[] = [];
  for (let k = 0; k < discs; k++) {
    const d = dabs[k];
    let pile = 0;
    for (let j = 0; j < discs; j++) {
      const e = dabs[j];
      if ((e.x - d.x) * (e.x - d.x) + (e.y - d.y) * (e.y - d.y) <= near2) pile++;
    }
    if (pile < 8) continue;
    const [dx, dy, s] = downAt(layout, isl, d.y);
    if (s < 0.35) continue;
    const p = Math.min(1, (pile - 8) / 14) * s * 0.55;
    if (hash01(k, 7, base & 0xffffff) >= p) continue;
    // one drip per ~r of width
    let close = false;
    for (const q of drips) if (Math.abs(q - d.x) < r * 0.7) { close = true; break; }
    if (close) continue;
    drips.push(d.x);
    const h2 = hash01(k, 11, base & 0xffffff), h3 = hash01(k, 13, base & 0xffffff), h4 = hash01(k, 17, base & 0xffffff);
    const x = d.x + (h4 - 0.5) * r * 0.9;
    const y = d.y + dy * r * 0.35;
    dabs.push({
      kind: 1, x, y, r: Math.max(1.2, r * (0.07 + 0.06 * h3)), a: DRIP_ALPHA,
      dx, dy, len: r * (0.9 + 2.6 * h2) * s, seed: seed24(base, dabs.length), col: op.c, ...clip,
    });
  }
  return dabs;
}

const smooth = (e0: number, e1: number, x: number) => {
  const t = Math.min(Math.max((x - e0) / (e1 - e0), 0), 1);
  return t * t * (3 - 2 * t);
};
const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** coverage of dab d at texel (px, py) (integer texel coordinates; the centre is +0.5) */
export function dabAlpha(d: Dab, px: number, py: number): number {
  const fx = px + 0.5, fy = py + 0.5;
  if (fx < d.x0 || fx >= d.x1 || fy < d.y0 || fy >= d.y1) return 0;
  if (d.kind === 0) {
    const dist = Math.hypot(fx - d.x, fy - d.y) / d.r;
    if (dist >= 1) return 0;
    const f = 1 - smooth(HARD, 1, dist);
    return d.a * clamp01(f * 1.6 - hash01(px, py, d.seed) * 0.6);
  }
  const ex = d.x + d.dx * d.len, ey = d.y + d.dy * d.len;
  const vx = ex - d.x, vy = ey - d.y;
  const t = clamp01(((fx - d.x) * vx + (fy - d.y) * vy) / Math.max(1e-6, vx * vx + vy * vy));
  const dist = Math.hypot(fx - (d.x + vx * t), fy - (d.y + vy * t));
  const w = d.r * (1 - 0.35 * t);
  const bead = Math.hypot(fx - ex, fy - ey);
  return d.a * Math.max(clamp01(w + 0.5 - dist), clamp01(d.r * 1.45 + 0.5 - bead));
}

/** dab bounding box in texels [x0, y0, x1, y1) (integer, clipped to the atlas) */
export function dabBounds(d: Dab): [number, number, number, number] {
  let x0: number, y0: number, x1: number, y1: number;
  if (d.kind === 0) { x0 = d.x - d.r; x1 = d.x + d.r; y0 = d.y - d.r; y1 = d.y + d.r; }
  else {
    const ex = d.x + d.dx * d.len, ey = d.y + d.dy * d.len, m = d.r * 1.45 + 1;
    x0 = Math.min(d.x, ex) - m; x1 = Math.max(d.x, ex) + m; y0 = Math.min(d.y, ey) - m; y1 = Math.max(d.y, ey) + m;
  }
  return [
    Math.max(0, Math.floor(Math.max(x0, d.x0))), Math.max(0, Math.floor(Math.max(y0, d.y0))),
    Math.min(ATLAS_W, Math.ceil(Math.min(x1, d.x1))), Math.min(ATLAS_H, Math.ceil(Math.min(y1, d.y1))),
  ];
}

/** Paint dabs into an RGBA8 atlas buffer (alpha stays 255), "over" blending with 8-bit rounding per dab. */
export function rasterDabs(img: Uint8Array, dabs: Dab[]): void {
  for (const d of dabs) {
    const cr = (d.col >> 16) & 255, cg = (d.col >> 8) & 255, cb = d.col & 255;
    const [x0, y0, x1, y1] = dabBounds(d);
    for (let py = y0; py < y1; py++) {
      let o = (py * ATLAS_W + x0) * 4;
      for (let px = x0; px < x1; px++, o += 4) {
        const a = dabAlpha(d, px, py);
        if (a <= 0) continue;
        img[o] = Math.round(img[o] + (cr - img[o]) * a);
        img[o + 1] = Math.round(img[o + 1] + (cg - img[o + 1]) * a);
        img[o + 2] = Math.round(img[o + 2] + (cb - img[o + 2]) * a);
      }
    }
  }
}

export function rasterStroke(img: Uint8Array, op: StrokeOp, layout: Layout): void {
  rasterDabs(img, expandStroke(op, layout));
}

// ---------------------------------------------------------------- base coat

export const DEFAULT_BASE: BaseCoat = { rail: 0x2b4fa3, post: 0x3c9a4a };

/** overnight repaint colours the server cycles through when an admin repaint names none */
export const REPAINT_COATS: BaseCoat[] = [
  { rail: 0x2b4fa3, post: 0x3c9a4a },
  { rail: 0xc41230, post: 0xf2f2ee },
  { rail: 0x1d1d1f, post: 0xf3c43a },
  { rail: 0x6a3fa0, post: 0xf2f2ee },
  { rail: 0xf2f2ee, post: 0xc41230 },
  { rail: 0x1f7a6d, post: 0xf08a24 },
];

export function cleanBase(b: unknown): BaseCoat | null {
  if (!b || typeof b !== 'object') return null;
  const o = b as Record<string, unknown>;
  if (!isInt(o.rail) || !isInt(o.post) || o.rail < 0 || o.rail > 0xffffff || o.post < 0 || o.post > 0xffffff) return null;
  return { rail: o.rail, post: o.post };
}

/** The freshly repainted fence: each island (plus bleed) in its coat, with faint brush streaks. Outside islands: black. */
export function baseImage(layout: Layout, base: BaseCoat, img = new Uint8Array(ATLAS_W * ATLAS_H * 4)): Uint8Array {
  for (let i = 0; i < img.length; i += 4) { img[i] = 0; img[i + 1] = 0; img[i + 2] = 0; img[i + 3] = 255; }
  for (const isl of layout.islands) {
    const col = isl.kind === 'rail' ? base.rail : base.post;
    const cr = (col >> 16) & 255, cg = (col >> 8) & 255, cb = col & 255;
    const x0 = Math.max(0, isl.x - BLEED), x1 = Math.min(ATLAS_W, isl.x + isl.w + BLEED);
    const y0 = Math.max(0, isl.y - BLEED), y1 = Math.min(ATLAS_H, isl.y + isl.h + BLEED);
    for (let y = y0; y < y1; y++) {
      for (let x = x0; x < x1; x++) {
        // brush streaks run along the rail (x) and up the post (y)
        const along = isl.kind === 'rail' ? y : x;
        const band = hash01(along >> 2, isl.id, 0x51ab) - 0.5;
        const fine = hash01(x, y, 0x77) - 0.5;
        const k = 1 + band * 0.035 + fine * 0.03;
        const o = (y * ATLAS_W + x) * 4;
        img[o] = Math.min(255, Math.round(cr * k));
        img[o + 1] = Math.min(255, Math.round(cg * k));
        img[o + 2] = Math.min(255, Math.round(cb * k));
      }
    }
  }
  return img;
}

export const hexToInt = (hex: string): number => parseInt(hex.replace('#', ''), 16) & 0xffffff;
export const intToHex = (c: number): string => `#${(c & 0xffffff).toString(16).padStart(6, '0')}`;

/** FNV-1a over a byte buffer, for comparing atlases in tests */
export function hashBytes(b: Uint8Array): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < b.length; i++) { h ^= b[i]; h = Math.imul(h, 0x01000193); }
  return (h >>> 0).toString(16).padStart(8, '0');
}
