import { CLEARANCE, type Clearance } from './clearance';
import type { NavData, XY } from '../types';

/**
 * The road network as the traffic simulation reads it: every lane and every turn is a Track, resampled to about a
 * metre with a speed limit per sample (curves are taken at a comfortable sideways acceleration, and the approach to
 * one is slowed in advance), plus what the geometry implies: which turns cross or merge and over which part of each,
 * how far two turns out of the same lane still overlap, how far a waiting left turn may creep into the junction, and
 * which lanes run side by side.
 *
 * No three.js and no DOM: the tests run it in Node.
 */

/** centre lines closer than this (m) can't be driven at the same time */
const CLEAR = 2.75;
/** sideways acceleration drivers accept in a curve (m/s²) and the braking they plan with */
const A_LAT = 2.1, B_PLAN = 1.7;

export interface Conflict { other: Track; /** this track's stretch where the two overlap */ a0: number; a1: number; /** the other's */ b0: number; b1: number; /** this track gives way to the other */ yields: boolean; /** apart for cars, but two long vehicles would touch in the bend */ long?: boolean; /** they touch on the wider line a scheduled bus takes round this turn */ wide?: Track; /** and only then */ only?: boolean }

/** A bus goes wide round a corner: up to `by` m to the right of the turn's line, from `lead` m before it to `tail` m after it, most at `peak` (0..1) of that. */
export interface Swing { by: number; lead: number; tail: number; peak: number }

export class Track {
  readonly x: Float32Array;
  readonly y: Float32Array;
  /** speed limit per sample (m/s), braking for the curves ahead included */
  readonly v: Float32Array;
  readonly n: number;
  readonly len: number;
  readonly ds: number;
  /** road height per sample at the centre and its rise per metre to the right; filled by the view when first needed */
  z: Float32Array | null = null;
  cross: Float32Array | null = null;
  /** tightest radius (m) */
  rmin = 1e3;

  /** vehicles with any part on this track, the foremost first (V: the simulation's Car) */
  readonly cars: any[] = [];

  // ---- lanes
  readonly outs: Track[] = [];
  readonly ins: Track[] = [];
  width = 3.3;
  speed = 11;
  junction = -1;
  stops: readonly number[] = [];
  /** buses only */
  bus = false;
  /** a stop or give-way sign at its end */
  sign: 'stop' | 'yield' | null = null;
  edgeIn = false;
  edgeOut = false;
  /** that end is a dead end inside the map, not its edge */
  innerIn = false;
  innerOut = false;
  /** the largest vehicle that fits: 0 none, 1 cars, 2 trucks, 3 buses, 4 articulated ones too */
  takes = 4;
  left: Track | null = null;
  right: Track | null = null;
  /** routes from here go on for ever or leave the map */
  alive = true;
  /** crosswalks over this track: arc length, and the two ends */
  readonly walks: { s: number; edge: number; ax: number; ay: number; bx: number; by: number }[] = [];

  /** a scheduled bus beside this lane that has to get in, and until when it asks: the next one behind lets it */
  asked: any = null;
  /** buses that stand in a bay beside the lane: not in `cars`, the traffic drives past */
  readonly bayed: any[] = [];
  askedTill = 0;

  // ---- turns
  from: Track | null = null;
  to: Track | null = null;
  /** right of way between turns that are open together: straight 3, right 2, left 1, u 0 */
  rank = 3;
  kind: 'left' | 'right' | 'straight' | 'u' = 'straight';
  readonly conflicts: Conflict[] = [];
  /** other turns out of the same lane and how far along the two still overlap */
  readonly siblings: { t: Track; s: number }[] = [];
  /** how far in (m) a left turn may wait without being in anyone's way */
  creep = 0;
  /** vehicles allowed onto this turn and not yet clear of it */
  readonly holders: any[] = [];
  /** the wider line of the scheduled buses round this corner; one the clearance table bars for the plain line may be open with it (buses.ts) */
  swing: Swing | null = null;
  opened = false;
  /** what even that line takes from the kerb (m): routes go another way if there is one */
  scrape = 0;

  readonly index: number;
  /** the lane's or turn's id in the nav data */
  readonly id: number;
  readonly isLane: boolean;

  constructor(index: number, id: number, isLane: boolean, path: XY[], speed: number) {
    this.index = index; this.id = id; this.isLane = isLane;
    const { x, y, len } = resample(path);
    this.x = x; this.y = y; this.len = len;
    this.n = x.length;
    this.ds = len / (this.n - 1);
    this.speed = speed;
    this.v = new Float32Array(this.n);
    this.limits();
  }

  private limits() {
    const { x, y, n, v, ds } = this;
    const w = Math.max(1, Math.round(2.5 / ds));
    for (let i = 0; i < n; i++) {
      const a = Math.max(0, i - w), b = Math.min(n - 1, i + w), m = (a + b) >> 1;
      let lim = this.speed;
      if (m > a && b > m) {
        const ux = x[m] - x[a], uy = y[m] - y[a], wx = x[b] - x[m], wy = y[b] - y[m];
        const turn = Math.abs(Math.atan2(ux * wy - uy * wx, ux * wx + uy * wy));
        const r = ((b - a) * ds * 0.5) / Math.max(turn, 1e-4);
        if (r < this.rmin) this.rmin = r;
        lim = Math.min(lim, Math.max(2.2, Math.sqrt(A_LAT * r)));
      }
      v[i] = lim;
    }
    for (let i = n - 2; i >= 0; i--) v[i] = Math.min(v[i], Math.sqrt(v[i + 1] * v[i + 1] + 2 * B_PLAN * ds));
  }

  limit(s: number) {
    const i = Math.max(0, Math.min(this.n - 1, Math.round(s / this.ds)));
    return this.v[i];
  }

  /** the point at arc length s (extended straight past both ends) into out [x, y, tx, ty] */
  at(s: number, out: Float64Array | number[]) {
    const f = s / this.ds, i = Math.max(0, Math.min(this.n - 2, Math.floor(f))), k = f - i;
    const x0 = this.x[i], y0 = this.y[i], dx = this.x[i + 1] - x0, dy = this.y[i + 1] - y0;
    out[0] = x0 + dx * k; out[1] = y0 + dy * k;
    const l = Math.sqrt(dx * dx + dy * dy) || 1;
    out[2] = dx / l; out[3] = dy / l;
  }

  /** height at s, `right` m to the right of the centre line (0 without heights) */
  height(s: number, right: number) {
    if (!this.z) return 0;
    const f = s / this.ds, i = Math.max(0, Math.min(this.n - 2, Math.floor(f)));
    const k = Math.max(-1, Math.min(2, f - i));
    return this.z[i] + (this.z[i + 1] - this.z[i]) * k + (this.cross![i] + (this.cross![i + 1] - this.cross![i]) * Math.max(0, Math.min(1, k))) * right;
  }
}

/** about a metre per sample, corners eased (the ends stay where they are) */
function resample(path: XY[], step = 1, passes = 6) {
  const cum = [0];
  for (let i = 1; i < path.length; i++) cum.push(cum[i - 1] + Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]));
  const total = Math.max(cum[cum.length - 1], 0.5);
  const n = Math.max(3, Math.round(total / step) + 1);
  let x = new Float64Array(n), y = new Float64Array(n);
  let k = 0;
  for (let i = 0; i < n; i++) {
    const s = (total * i) / (n - 1);
    while (k < path.length - 2 && cum[k + 1] < s) k++;
    const l = cum[k + 1] - cum[k] || 1, t = (s - cum[k]) / l;
    x[i] = path[k][0] + (path[k + 1][0] - path[k][0]) * t;
    y[i] = path[k][1] + (path[k + 1][1] - path[k][1]) * t;
  }
  for (let pass = 0; pass < passes; pass++) {
    const x2 = x.slice(), y2 = y.slice();
    for (let i = 1; i < n - 1; i++) { x2[i] = (x[i - 1] + 2 * x[i] + x[i + 1]) / 4; y2[i] = (y[i - 1] + 2 * y[i] + y[i + 1]) / 4; }
    x = x2; y = y2;
  }
  let len = 0;
  for (let i = 1; i < n; i++) len += Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
  return { x: Float32Array.from(x), y: Float32Array.from(y), len };
}

export function tangents(t: Track) {
  const o = new Float32Array(t.n * 2);
  for (let i = 0; i < t.n; i++) {
    const a = Math.max(0, i - 1), b = Math.min(t.n - 1, i + 1), x = t.x[b] - t.x[a], y = t.y[b] - t.y[a], l = Math.hypot(x, y) || 1;
    o[i * 2] = x / l; o[i * 2 + 1] = y / l;
  }
  return o;
}

/** a path led `by` m to the right between s0 and s1, eased in and out over EASE m */
const EASE = 14;
function aside(p: XY[], list: [number, number, number][]): XY[] {
  let s = 0;
  return p.map(([x, y], i): XY => {
    if (i) s += Math.hypot(x - p[i - 1][0], y - p[i - 1][1]);
    let by = 0;
    for (const [s0, s1, m] of list) {
      const k = Math.max(0, Math.min(1, Math.min(s - s0, s1 - s) / EASE + 1)), e = k * k * (3 - 2 * k) * m;
      if (Math.abs(e) > Math.abs(by)) by = e;
    }
    if (!by) return [x, y];
    const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [x + ((b[1] - a[1]) / l) * by, y - ((b[0] - a[0]) / l) * by];
  });
}

/** a path without its first s m */
function after(p: XY[], s: number): XY[] {
  for (let i = 1; i < p.length; i++) {
    const [ax, ay] = p[i - 1], [bx, by] = p[i], l = Math.hypot(bx - ax, by - ay);
    if (s < l) return [[ax + ((bx - ax) * s) / l, ay + ((by - ay) * s) / l], ...p.slice(i)];
    s -= l;
  }
  return p;
}

/**
 * Where one lane runs on as the next over a few metres (a crossing in mid-block) the two may lie a metre or so to the side of
 * each other: the step is spread over the lanes' ends, where the data has it all in the gap and cars would jerk aside. (90 passes: 2 m aside takes some 25 m.)
 */
function* join(nav: NavData, paths: { lanes: XY[][]; turns: XY[][] }): Generator<void> {
  const index = new Map(nav.lanes.map((l, i) => [l.id, i])), on = nav.turns.filter((u) => u.kind === 'straight');
  const length = (p: XY[]) => { let l = 0; for (let i = 1; i < p.length; i++) l += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return l; };
  for (let k = 0; k < nav.turns.length; k++) {
    const u = nav.turns[k], a = index.get(u.from) ?? -1, b = index.get(u.to) ?? -1, mid = paths.turns[k];
    if (u.kind !== 'straight' || a < 0 || b < 0 || a === b || length(mid) > 8 || on.some((o) => o !== u && (o.from === u.from || o.to === u.to))) continue;
    const la = length(paths.lanes[a]), lb = length(paths.lanes[b]), ea = Math.min(16, la * 0.45), eb = Math.min(16, lb * 0.45);
    const head = [...paths.lanes[a]].reverse(), tail = after(head, ea).reverse(), rest = after(paths.lanes[b], eb);
    // both ends and the gap between them, a point a metre, evened out
    const cut = (p: XY[], e: number) => { const r = resample(p, 1, 0), n = Math.max(1, Math.round((e / r.len) * (r.x.length - 1))); return Array.from({ length: n + 1 }, (_, i): XY => [r.x[i], r.y[i]]); };
    const A = cut(head, ea).reverse(), g = resample(mid, 1, 0), M = Array.from(g.x, (x, i): XY => [x, g.y[i]]), B = cut(paths.lanes[b], eb);
    let q = [...A, ...M.slice(1, -1), ...B];
    for (let pass = 0; pass < 90; pass++) q = q.map((v, i): XY => (i && i < q.length - 1 ? [(q[i - 1][0] + 2 * v[0] + q[i + 1][0]) / 4, (q[i - 1][1] + 2 * v[1] + q[i + 1][1]) / 4] : v));
    const i1 = A.length - 1, i2 = q.length - B.length;
    paths.lanes[a] = [...tail.slice(0, -1), ...q.slice(0, i1 + 1)];
    paths.turns[k] = q.slice(i1, i2 + 1);
    paths.lanes[b] = [...q.slice(i2), ...rest.slice(1)];
    yield;
  }
}

/** the stretches of a and b that come within `d` m of each other, or null */
export function overlap(a: Track, b: Track, d: number, ta: Float32Array, tb: Float32Array): Conflict | null {
  let a0 = Infinity, a1 = -1, b0 = Infinity, b1 = -1;
  for (let i = 0; i < a.n; i++) {
    for (let j = 0; j < b.n; j++) {
      const dx = a.x[i] - b.x[j], dy = a.y[i] - b.y[j];
      const q = dx * dx + dy * dy;
      // side by side a little apart is fine; at an angle long bodies need more
      if (q > d * d && (q > (d + 0.65) * (d + 0.65) || Math.abs(ta[i * 2] * tb[j * 2] + ta[i * 2 + 1] * tb[j * 2 + 1]) > 0.92)) continue;
      if (i < a0) a0 = i; if (i > a1) a1 = i;
      if (j < b0) b0 = j; if (j > b1) b1 = j;
    }
  }
  return a1 < 0 ? null : { other: b, a0: a0 * a.ds, a1: a1 * a.ds, b0: b0 * b.ds, b1: b1 * b.ds, yields: false };
}

/** centre lines side by side keep this far apart (m): two buses with their mirrors pass each other */
const APART = 3.15;

/** The lanes' and turns' paths, with lanes that run closer together than two wide vehicles eased apart. */
function* spread(nav: NavData): Generator<void, { lanes: XY[][]; turns: XY[][] }> {
  const n = nav.lanes.length;
  const P = nav.lanes.map((l) => {
    const r = resample(l.path, 2, 0);
    return { x: r.x, y: r.y, dx: new Float32Array(r.x.length), dy: new Float32Array(r.x.length), wide: l.width >= 2.85 };
  });
  const grid = new Map<number, number[]>(), C = 5, key = (x: number, y: number) => Math.floor(x / C) * 4096 + Math.floor(y / C);
  P.forEach((p, i) => { if (p.wide) for (let k = 0; k < p.x.length; k++) { const q = key(p.x[k], p.y[k]); let g = grid.get(q); if (!g) grid.set(q, (g = [])); g.push(i, k); } });
  const dir = (p: { x: Float32Array; y: Float32Array }, k: number) => {
    const a = Math.max(0, k - 1), b = Math.min(p.x.length - 1, k + 1), x = p.x[b] - p.x[a], y = p.y[b] - p.y[a], l = Math.hypot(x, y) || 1;
    return [x / l, y / l];
  };
  for (let pass = 0; pass < 5; pass++) {
    for (let i = 0; i < n; i++) {
      const p = P[i];
      if (!p.wide) continue;
      if (i % 24 === 0) yield;
      const m = p.x.length, push = new Float32Array(m);
      for (let k = 0; k < m; k++) {
        const [tx, ty] = dir(p, k);
        let l = 0, r = 0;
        for (let gx = -1; gx <= 1; gx++) for (let gy = -1; gy <= 1; gy++) {
          const g = grid.get(key(p.x[k] + gx * C, p.y[k] + gy * C));
          if (g) for (let e = 0; e < g.length; e += 2) {
            if (g[e] === i) continue;
            const q = P[g[e]], j = g[e + 1], ox = q.x[j] + q.dx[j] - p.x[k] - p.dx[k], oy = q.y[j] + q.dy[j] - p.y[k] - p.dy[k];
            if (Math.abs(ox * tx + oy * ty) > 1.2) continue;
            const [ux, uy] = dir(q, j), across = ox * ty - oy * tx;
            if (Math.abs(ux * tx + uy * ty) < 0.9 || Math.abs(across) < 1.2 || Math.abs(across) > APART) continue;
            if (across > 0) r = Math.max(r, APART - across); else l = Math.max(l, APART + across);
          }
        }
        push[k] = (l - r) / 2;
      }
      // away from the neighbour, eased in and out along the lane
      for (let k = 0; k < m; k++) {
        let sum = 0, w = 0;
        for (let e = -4; e <= 4; e++) { const q = Math.max(0, Math.min(m - 1, k + e)), z = 5 - Math.abs(e); sum += push[q] * z; w += z; }
        const [tx, ty] = dir(p, k);
        p.dx[k] += (ty * sum) / w; p.dy[k] -= (tx * sum) / w;
        const d = Math.hypot(p.dx[k], p.dy[k]);
        if (d > 0.6) { p.dx[k] *= 0.6 / d; p.dy[k] *= 0.6 / d; }
      }
    }
  }
  const index = new Map(nav.lanes.map((l, i) => [l.id, i]));
  return {
    lanes: P.map((p) => Array.from(p.x, (x, k): XY => [x + p.dx[k], p.y[k] + p.dy[k]])),
    // a turn follows the lane ends it joins
    turns: nav.turns.map((u) => {
      const a = P[index.get(u.from) ?? -1], b = P[index.get(u.to) ?? -1];
      if (!a || !b || u.path.length < 2) return u.path;
      const cum = [0];
      for (let k = 1; k < u.path.length; k++) cum.push(cum[k - 1] + Math.hypot(u.path[k][0] - u.path[k - 1][0], u.path[k][1] - u.path[k - 1][1]));
      const e = a.x.length - 1, L = cum[cum.length - 1] || 1;
      return u.path.map(([x, y], k): XY => { const t = cum[k] / L; return [x + a.dx[e] * (1 - t) + b.dx[0] * t, y + a.dy[e] * (1 - t) + b.dy[0] * t]; });
    }),
  };
}

export interface Junction { id: number; control: 'signal' | 'stop' | 'yield' | 'none'; lanes: Track[]; turns: Track[]; x: number; y: number }

export interface Network { tracks: Track[]; lanes: Track[]; turns: Track[]; junctions: Map<number, Junction>; entries: Track[]; laneById: Map<number, Track>; /** m of lane */ laneLength: number }

/** all at once (tests) */
export function buildNetwork(nav: NavData, clearance: Clearance = CLEARANCE): Network {
  const g = networkSteps(nav, clearance);
  for (;;) { const r = g.next(); if (r.done) return r.value; }
}

/** in slices of a few ms: about 0.3 s of work that must not stall a frame */
export function* networkSteps(nav: NavData, clearance: Clearance = CLEARANCE): Generator<void, Network> {
  const tracks: Track[] = [], lanes: Track[] = [], turns: Track[] = [];
  const laneById = new Map<number, Track>(), turnById = new Map<number, Track>();
  const paths = yield* spread(nav);
  const clear = clearance.count[0] === nav.lanes.length && clearance.count[1] === nav.turns.length ? clearance : null;
  if (clear) for (const k in clear.shift) paths.lanes[k] = aside(paths.lanes[k], clear.shift[k]);
  if (clear) for (const k in clear.from) paths.lanes[k] = after(paths.lanes[k], clear.from[k]);
  yield* join(nav, paths);
  // the map's edge: lanes that begin or end elsewhere are dead ends (vehicles appear and vanish there only unseen)
  const b = [Infinity, Infinity, -Infinity, -Infinity];
  for (const l of nav.lanes) for (const [x, y] of l.path) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
  const atEdge = ([x, y]: XY) => Math.min(x - b[0], y - b[1], b[2] - x, b[3] - y) < 12;
  for (let i = 0; i < nav.lanes.length; i++) {
    const l = nav.lanes[i];
    const t = new Track(tracks.length, l.id, true, paths.lanes[i], l.speed);
    t.takes = clear?.lanes[l.id] ?? 4;
    t.innerIn = l.edgeIn && (!atEdge(l.path[0]) || !!clear?.from[l.id]); t.innerOut = l.edgeOut && !atEdge(l.path[l.path.length - 1]);
    t.width = l.width; t.junction = l.junction; t.stops = [...(l.stops ?? [])].sort((p, q) => p - q);
    t.edgeIn = l.edgeIn; t.edgeOut = l.edgeOut; t.bus = l.bus ?? false;
    tracks.push(t); lanes.push(t); laneById.set(l.id, t);
  }
  const junctions = new Map<number, Junction>();
  for (const j of nav.junctions) junctions.set(j.id, { id: j.id, control: j.control, lanes: [], turns: [], x: j.at[0], y: j.at[1] });
  for (let i = 0; i < nav.turns.length; i++) {
    const u = nav.turns[i];
    const from = laneById.get(u.from), to = laneById.get(u.to);
    if (!from || !to || u.path.length < 2) continue;
    const t = new Track(tracks.length, u.id, false, paths.turns[i], Math.min(from.speed, to.speed));
    t.from = from; t.to = to; t.kind = u.kind; t.bus = u.bus ?? false; t.junction = u.junction; t.width = Math.min(from.width, to.width);
    t.rank = u.kind === 'straight' ? 3 : u.kind === 'right' ? 2 : u.kind === 'left' ? 1 : 0;
    t.takes = Math.min(clear?.turns[u.id] ?? 4, from.takes, to.takes);
    if (!t.takes) continue;
    from.outs.push(t); to.ins.push(t);
    tracks.push(t); turns.push(t); turnById.set(u.id, t);
    junctions.get(u.junction)?.turns.push(t);
  }
  for (const l of lanes) if (l.outs.length) junctions.get(l.outs[0].junction)?.lanes.push(l);
  for (const j of nav.junctions) {
    const lanesOf = junctions.get(j.id)!.lanes, listed = j.stop || j.yield;
    for (const l of lanesOf) l.sign = j.stop?.includes(l.id) || (!listed && j.control === 'stop') ? 'stop' : j.yield?.includes(l.id) ? 'yield' : null;
  }

  // crossing, merging and diverging turns (also between neighbouring junctions)
  const box = turns.map((t) => {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i < t.n; i++) { x0 = Math.min(x0, t.x[i]); x1 = Math.max(x1, t.x[i]); y0 = Math.min(y0, t.y[i]); y1 = Math.max(y1, t.y[i]); }
    return [x0 - CLEAR - 0.7, y0 - CLEAR - 0.7, x1, y1];
  });
  const listed = new Set<string>(), first = new Set<string>();
  let ruled = false;
  for (const u of nav.turns) for (const c of u.yieldTo ?? []) { first.add(`${u.id},${c}`); ruled = true; }
  // without the data's own rules: straight on before right before left where the lights open both, the faster road elsewhere
  const main = (t: Track) => Math.round(t.from!.speed) * 10 + t.rank * 2 + (t.from!.id % 97) * 0.001;
  const yields = (a: Track, b: Track) => ruled ? first.has(`${a.id},${b.id}`) : junctions.get(a.junction)?.control === 'signal' ? b.rank > a.rank : main(b) > main(a);
  for (const u of nav.turns) for (const c of u.conflicts ?? []) { listed.add(`${u.id},${c}`); listed.add(`${c},${u.id}`); }
  yield;
  const tan = turns.map(tangents);
  for (let i = 0; i < turns.length; i++) {
    if (i % 12 === 0) yield;
    for (let j = i + 1; j < turns.length; j++) {
      const a = turns[i], b = turns[j];
      if (box[i][0] > box[j][2] || box[j][0] > box[i][2] || box[i][1] > box[j][3] || box[j][1] > box[i][3]) continue;
      if (a.to === b.from || b.to === a.from) continue;
      const o = overlap(a, b, a.from === b.from ? 2.5 : CLEAR, tan[i], tan[j]);
      if (a.from === b.from) {
        // the overlap measured from the start: later stretches (both into the same lane) count too
        const sa = a.to === b.to ? a.len : o?.a1 ?? 2, sb = a.to === b.to ? b.len : o?.b1 ?? 2;
        a.siblings.push({ t: b, s: sb }); b.siblings.push({ t: a, s: sa });
        continue;
      }
      let c = o ?? (listed.has(`${a.id},${b.id}`) ? overlap(a, b, CLEAR + 1.2, tan[i], tan[j]) : null);
      if (!c && Math.min(a.rmin, b.rmin) < 16) { c = overlap(a, b, CLEAR + 1, tan[i], tan[j]); if (c) c.long = true; }
      if (!c) continue;
      if (a.to === b.to) { c.a1 = a.len; c.b1 = b.len; }
      c.yields = yields(a, b);
      a.conflicts.push(c);
      b.conflicts.push({ other: a, a0: c.b0, a1: c.b1, b0: c.a0, b1: c.a1, yields: yields(b, a), long: c.long });
    }
  }
  for (const t of turns) {
    let c = t.len;
    for (const k of t.conflicts) if (!k.long) c = Math.min(c, k.a0);
    t.creep = t.kind === 'left' && c < t.len ? Math.max(0, c - 0.6) : 0;
  }

  yield;
  // where people wait for the bus there is a stop, whether the lanes know it or not
  const at = [0, 0, 0, 0];
  for (const q of nav.spots ?? []) {
    if (q.kind !== 'busstop') continue;
    let best = 8.5, lane: Track | null = null, pos = 0;
    for (const l of lanes) {
      if (!l.alive || l.speed < 8 || l.width < 2.85 || l.len < 40) continue;
      for (let i = 0; i < l.n; i += 2) {
        const dx = q.at[0] - l.x[i], dy = q.at[1] - l.y[i];
        if (dx * dx + dy * dy > best * best) continue;
        l.at(i * l.ds, at);
        if (dx * at[3] - dy * at[2] < 1) continue; // on the wrong side of the road
        best = Math.hypot(dx, dy); lane = l; pos = i * l.ds;
      }
    }
    if (!lane) continue;
    const s = Math.min(lane.len - 3, Math.max(20, pos + 2.5));
    if (lane.stops.some((o) => Math.abs(o - s) < 45)) continue;
    lane.stops = [...lane.stops, s].sort((a, b) => a - b);
  }
  yield;

  // lanes side by side
  const p = [0, 0, 0, 0], q = [0, 0, 0, 0];
  for (const a of lanes) {
    for (const b of lanes) {
      if (a === b || a.junction !== b.junction || a.outs[0]?.junction !== b.outs[0]?.junction || a.len < 25 || Math.abs(a.len - b.len) > 12) continue;
      let side = 0, ok = true;
      for (const f of [0.15, 0.4, 0.6, 0.85]) {
        a.at(a.len * f, p); b.at(b.len * f, q);
        const dx = q[0] - p[0], dy = q[1] - p[1];
        const across = dx * p[3] - dy * p[2], along = dx * p[2] + dy * p[3];
        if (p[2] * q[2] + p[3] * q[3] < 0.97 || Math.abs(across) < 2.3 || Math.abs(across) > 4.6 || Math.abs(along) > 6 || (side && Math.sign(across) !== side)) { ok = false; break; }
        side = Math.sign(across);
      }
      if (ok) { if (side > 0) a.right = b; else a.left = b; }
    }
  }

  yield;
  // crosswalks over lanes and turns
  nav.edges.forEach((e, edge) => {
    if (e.kind !== 'crosswalk') return;
    const A = e.path[0] ?? nav.nodes[e.a], B = e.path[e.path.length - 1] ?? nav.nodes[e.b];
    const over: (Track | undefined)[] = [];
    for (const id of e.lanes ?? []) over.push(laneById.get(id));
    for (const id of e.turns ?? []) over.push(turnById.get(id));
    for (const u of nav.turns) if (u.crosswalks?.includes(edge)) over.push(turnById.get(u.id));
    for (const t of new Set(over)) {
      if (!t) continue;
      let best = 2.5, s = -1;
      const lx = B[0] - A[0], ly = B[1] - A[1], l2 = lx * lx + ly * ly || 1;
      for (let i = 0; i < t.n; i++) {
        const k = Math.max(0, Math.min(1, ((t.x[i] - A[0]) * lx + (t.y[i] - A[1]) * ly) / l2));
        const d = Math.hypot(t.x[i] - A[0] - lx * k, t.y[i] - A[1] - ly * k);
        if (d < best) { best = d; s = i * t.ds; }
      }
      if (s >= 0) t.walks.push({ s, edge, ax: A[0], ay: A[1], bx: B[0], by: B[1] });
    }
  });
  for (const t of tracks) t.walks.sort((a, b) => a.s - b.s);

  // nobody waits for a gap on top of a crosswalk
  for (const t of turns) for (const w of t.walks) if (w.s < t.creep + 6.5) { t.creep = 0; break; }

  // lanes that only lead to a dead end are never driven into
  for (let changed = true; changed;) {
    changed = false;
    for (const l of lanes) {
      if (!l.alive || (l.edgeOut && l.takes)) continue;
      if (!l.takes || !l.outs.some((t) => t.to!.alive && (l.bus || !(t.bus || t.to!.bus)))) { l.alive = false; changed = true; }
    }
  }
  return { tracks, lanes, turns, junctions, laneById, entries: lanes.filter((l) => l.edgeIn && l.alive), laneLength: lanes.reduce((n, l) => n + (l.alive ? l.len : 0), 0) };
}
