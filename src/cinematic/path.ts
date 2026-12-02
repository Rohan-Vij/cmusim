/**
 * Camera path math for the cinematic mode: easing, centripetal Catmull-Rom / cubic Bezier segments, an
 * arc-length table for constant-speed moves, and sampling a keyframed path at a time. Pure functions on
 * number tuples (no three.js, no DOM), so scripts/cinematic/test.mjs runs them in Node and every sample is a
 * function of its time alone: the same t always gives the same pose, whatever was sampled before.
 *
 * Coordinates are whatever the caller passes (src/cinematic/shots.ts resolves to three.js world: X east,
 * Y up, Z south). Angles are degrees.
 */
export type Vec3 = [number, number, number];

export const EASES = {
  linear: (x: number) => x,
  inSine: (x: number) => 1 - Math.cos((x * Math.PI) / 2),
  outSine: (x: number) => Math.sin((x * Math.PI) / 2),
  inOutSine: (x: number) => -(Math.cos(Math.PI * x) - 1) / 2,
  inQuad: (x: number) => x * x,
  outQuad: (x: number) => 1 - (1 - x) * (1 - x),
  inOutQuad: (x: number) => (x < 0.5 ? 2 * x * x : 1 - (-2 * x + 2) ** 2 / 2),
  inCubic: (x: number) => x * x * x,
  outCubic: (x: number) => 1 - (1 - x) ** 3,
  inOutCubic: (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2),
  inOutQuint: (x: number) => (x < 0.5 ? 16 * x ** 5 : 1 - (-2 * x + 2) ** 5 / 2),
  /** smoothstep */
  smooth: (x: number) => x * x * (3 - 2 * x),
  /** smootherstep (zero acceleration at both ends) */
  smoother: (x: number) => x * x * x * (x * (x * 6 - 15) + 10),
} as const;

export type EaseName = keyof typeof EASES;

export const isEase = (v: unknown): v is EaseName => typeof v === 'string' && v in EASES;

const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

export function ease(name: EaseName | undefined, x: number): number {
  return (EASES[name ?? 'linear'] ?? EASES.linear)(clamp01(x)) + 0; // + 0: never -0
}

export type Interp = 'catmull' | 'bezier' | 'linear';
export type Timing = 'keys' | 'constant';

export interface PathKey {
  /** seconds from the start of the shot */
  t: number;
  pos: Vec3;
  look: Vec3;
  /** vertical field of view (deg) */
  fov: number;
  /** camera roll (deg, + = clockwise as seen by the viewer) */
  roll: number;
  /** easing of the segment that starts at this key */
  ease?: EaseName;
  /** Bezier handles (offsets from pos); missing ones come from the centripetal Catmull-Rom tangent */
  inH?: Vec3;
  outH?: Vec3;
}

export interface Pose {
  pos: Vec3;
  look: Vec3;
  fov: number;
  roll: number;
}

export interface CameraPath {
  keys: PathKey[];
  interp: Interp;
  timing: Timing;
  duration: number;
  /** constant timing: cumulative arc length at each table sample (segment-major, SAMPLES + 1 per segment) */
  table: Float64Array | null;
  length: number;
}

const SAMPLES = 48;

const sub = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dist = (a: Vec3, b: Vec3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** neighbours with mirrored end points (p[-1] = 2 p0 - p1) */
function at(points: Vec3[], i: number): Vec3 {
  const n = points.length;
  if (i < 0) { const a = points[0], b = points[Math.min(1, n - 1)]; return [2 * a[0] - b[0], 2 * a[1] - b[1], 2 * a[2] - b[2]]; }
  if (i >= n) { const a = points[n - 1], b = points[Math.max(0, n - 2)]; return [2 * a[0] - b[0], 2 * a[1] - b[1], 2 * a[2] - b[2]]; }
  return points[i];
}

/**
 * Hermite tangents of the centripetal Catmull-Rom segment p1 → p2 (Yuksel et al.), scaled to the segment's
 * unit parameter, so the Bezier control points are p1 + m1 / 3 and p2 - m2 / 3. Centripetal (alpha 0.5)
 * never forms cusps or self-intersections inside a segment, which matters for slow camera moves.
 */
export function catmullTangents(p0: Vec3, p1: Vec3, p2: Vec3, p3: Vec3, alpha = 0.5): [Vec3, Vec3] {
  const eps = 1e-6;
  const d0 = Math.max(dist(p0, p1) ** alpha, eps), d1 = Math.max(dist(p1, p2) ** alpha, eps), d2 = Math.max(dist(p2, p3) ** alpha, eps);
  const m1: Vec3 = [0, 0, 0], m2: Vec3 = [0, 0, 0];
  for (let k = 0; k < 3; k++) {
    const t1 = (p1[k] - p0[k]) / d0 - (p2[k] - p0[k]) / (d0 + d1) + (p2[k] - p1[k]) / d1;
    const t2 = (p2[k] - p1[k]) / d1 - (p3[k] - p1[k]) / (d1 + d2) + (p3[k] - p2[k]) / d2;
    m1[k] = t1 * d1;
    m2[k] = t2 * d1;
  }
  return [m1, m2];
}

export function bezier(p0: Vec3, c0: Vec3, c1: Vec3, p1: Vec3, u: number): Vec3 {
  const v = 1 - u, a = v * v * v, b = 3 * v * v * u, c = 3 * v * u * u, d = u * u * u;
  return [
    a * p0[0] + b * c0[0] + c * c1[0] + d * p1[0],
    a * p0[1] + b * c0[1] + c * c1[1] + d * p1[1],
    a * p0[2] + b * c0[2] + c * c1[2] + d * p1[2],
  ];
}

/** point on segment i (keys i → i+1) of a vector track at u ∈ [0, 1] */
function segPoint(points: Vec3[], keys: PathKey[] | null, interp: Interp, i: number, u: number, handles: boolean): Vec3 {
  const p1 = points[i], p2 = points[Math.min(i + 1, points.length - 1)];
  if (interp === 'linear' || points.length < 2) return [p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u, p1[2] + (p2[2] - p1[2]) * u];
  if (dist(p1, p2) < 1e-9) return [p1[0], p1[1], p1[2]];
  const [m1, m2] = catmullTangents(at(points, i - 1), p1, p2, at(points, i + 2));
  const out = handles && interp === 'bezier' ? keys?.[i]?.outH : undefined;
  const inn = handles && interp === 'bezier' ? keys?.[i + 1]?.inH : undefined;
  const c0: Vec3 = out ? [p1[0] + out[0], p1[1] + out[1], p1[2] + out[2]] : [p1[0] + m1[0] / 3, p1[1] + m1[1] / 3, p1[2] + m1[2] / 3];
  const c1: Vec3 = inn ? [p2[0] + inn[0], p2[1] + inn[1], p2[2] + inn[2]] : [p2[0] - m2[0] / 3, p2[1] - m2[1] / 3, p2[2] - m2[2] / 3];
  return bezier(p1, c0, c1, p2, u);
}

/** uniform Catmull-Rom on a scalar track (fov, roll): C1 through every key, no flat spots at keys */
function segScalar(values: number[], interp: Interp, i: number, u: number): number {
  const n = values.length;
  const v = (j: number) => values[Math.max(0, Math.min(n - 1, j))];
  const a = v(i - 1), b = v(i), c = v(i + 1), d = v(i + 2);
  if (interp === 'linear') return b + (c - b) * u;
  // end segments: mirror so the curve doesn't overshoot past the last key
  const a2 = i - 1 < 0 ? 2 * b - c : a, d2 = i + 2 > n - 1 ? 2 * c - b : d;
  const u2 = u * u, u3 = u2 * u;
  return 0.5 * (2 * b + (-a2 + c) * u + (2 * a2 - 5 * b + 4 * c - d2) * u2 + (-a2 + 3 * b - 3 * c + d2) * u3);
}

/** Build a path (keys sorted by t; a single key is a locked-off camera). */
export function buildPath(keys: PathKey[], interp: Interp, timing: Timing, duration: number): CameraPath {
  const sorted = [...keys].sort((a, b) => a.t - b.t);
  const path: CameraPath = { keys: sorted, interp, timing, duration, table: null, length: 0 };
  if (timing === 'constant' && sorted.length >= 2) {
    const pts = sorted.map((k) => k.pos);
    const nSeg = sorted.length - 1;
    const table = new Float64Array(nSeg * SAMPLES + 1);
    let prev = pts[0], acc = 0;
    for (let s = 0; s < nSeg; s++) {
      for (let j = 1; j <= SAMPLES; j++) {
        const p = segPoint(pts, sorted, interp, s, j / SAMPLES, true);
        acc += dist(prev, p);
        table[s * SAMPLES + j] = acc;
        prev = p;
      }
    }
    path.table = table;
    path.length = acc;
  }
  return path;
}

/** (segment, u) for a time τ in the shot, by key times (with each segment's own easing) */
function locateByKeys(path: CameraPath, tau: number): [number, number] {
  const k = path.keys;
  if (k.length < 2 || tau <= k[0].t) return [0, 0];
  const last = k.length - 1;
  if (tau >= k[last].t) return [last - 1, 1];
  let i = 0;
  while (i < last - 1 && tau >= k[i + 1].t) i++;
  const span = k[i + 1].t - k[i].t;
  const u = span > 0 ? (tau - k[i].t) / span : 1;
  return [i, ease(k[i].ease, u)];
}

/** (segment, u) at a fraction s ∈ [0, 1] of the arc length */
function locateByLength(path: CameraPath, s: number): [number, number] {
  const tab = path.table!;
  const target = clamp01(s) * path.length;
  let lo = 0, hi = tab.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (tab[mid] < target) lo = mid; else hi = mid;
  }
  const span = tab[hi] - tab[lo];
  const f = span > 0 ? (target - tab[lo]) / span : 0;
  const idx = lo + f; // fractional table index
  const nSeg = path.keys.length - 1;
  const seg = Math.min(nSeg - 1, Math.floor(idx / SAMPLES));
  return [seg, Math.min(1, idx / SAMPLES - seg)];
}

/**
 * Pose at shot time `tau` (seconds, already eased by the shot). Constant timing moves at an even speed along
 * the position curve over the whole shot (key times are ignored; look / fov / roll follow the same parameter).
 */
export function samplePath(path: CameraPath, tau: number): Pose {
  const k = path.keys;
  if (k.length === 0) return { pos: [0, 0, 0], look: [0, 0, -1], fov: 50, roll: 0 };
  if (k.length === 1) return { pos: [...k[0].pos], look: [...k[0].look], fov: k[0].fov, roll: k[0].roll };
  const [seg, u] = path.timing === 'constant' && path.table && path.length > 1e-6
    ? locateByLength(path, path.duration > 0 ? tau / path.duration : 1)
    : locateByKeys(path, tau);
  const pos = segPoint(k.map((x) => x.pos), k, path.interp, seg, u, true);
  const look = segPoint(k.map((x) => x.look), null, path.interp === 'linear' ? 'linear' : 'catmull', seg, u, false);
  const fov = segScalar(k.map((x) => x.fov), path.interp, seg, u);
  const roll = segScalar(k.map((x) => x.roll), path.interp, seg, u);
  return { pos, look, fov, roll };
}

/**
 * Deterministic handheld shake: a sum of incommensurate sines per axis, so it never repeats visibly and is
 * a pure function of t. Returns [dx, dy, dz] (position, metres) for amplitude `amp`.
 */
export function shake(t: number, amp: number, freq = 1, seed = 0): Vec3 {
  if (!amp) return [0, 0, 0];
  const f = freq;
  const s = (a: number, b: number, c: number) => 0.55 * Math.sin(t * f * a + seed * 1.7 + b) + 0.3 * Math.sin(t * f * a * 2.31 + c) + 0.15 * Math.sin(t * f * a * 5.13 + b + c);
  return [amp * s(1.13, 0.2, 1.9), amp * 0.6 * s(0.87, 2.1, 0.4), amp * s(1.41, 4.3, 2.7)];
}

/** heading (compass deg, 0 = north = -Z) and pitch (deg up) → a look target `d` metres ahead of `pos` */
export function lookFromAngles(pos: Vec3, headingDeg: number, pitchDeg: number, d = 50): Vec3 {
  const h = (headingDeg * Math.PI) / 180, p = (pitchDeg * Math.PI) / 180;
  return [pos[0] + Math.sin(h) * Math.cos(p) * d, pos[1] + Math.sin(p) * d, pos[2] - Math.cos(h) * Math.cos(p) * d];
}

export { sub as vsub, dist as vdist };
