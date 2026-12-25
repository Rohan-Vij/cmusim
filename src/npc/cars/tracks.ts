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

export interface Conflict { other: Track; /** this track's stretch where the two overlap */ a0: number; a1: number; /** the other's */ b0: number; b1: number; /** this track gives way to the other */ yields: boolean }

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
  left: Track | null = null;
  right: Track | null = null;
  /** routes from here go on for ever or leave the map */
  alive = true;
  /** crosswalks over this track: arc length, and the two ends */
  readonly walks: { s: number; edge: number; ax: number; ay: number; bx: number; by: number }[] = [];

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
    const l = Math.hypot(dx, dy) || 1;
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
function resample(path: XY[]) {
  const cum = [0];
  for (let i = 1; i < path.length; i++) cum.push(cum[i - 1] + Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]));
  const total = Math.max(cum[cum.length - 1], 0.5);
  const n = Math.max(3, Math.round(total) + 1);
  let x = new Float64Array(n), y = new Float64Array(n);
  let k = 0;
  for (let i = 0; i < n; i++) {
    const s = (total * i) / (n - 1);
    while (k < path.length - 2 && cum[k + 1] < s) k++;
    const l = cum[k + 1] - cum[k] || 1, t = (s - cum[k]) / l;
    x[i] = path[k][0] + (path[k + 1][0] - path[k][0]) * t;
    y[i] = path[k][1] + (path[k + 1][1] - path[k][1]) * t;
  }
  for (let pass = 0; pass < 6; pass++) {
    const x2 = x.slice(), y2 = y.slice();
    for (let i = 1; i < n - 1; i++) { x2[i] = (x[i - 1] + 2 * x[i] + x[i + 1]) / 4; y2[i] = (y[i - 1] + 2 * y[i] + y[i + 1]) / 4; }
    x = x2; y = y2;
  }
  let len = 0;
  for (let i = 1; i < n; i++) len += Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
  return { x: Float32Array.from(x), y: Float32Array.from(y), len };
}

/** the stretches of a and b that come within `d` m of each other, or null */
function overlap(a: Track, b: Track, d: number): Conflict | null {
  let a0 = Infinity, a1 = -1, b0 = Infinity, b1 = -1;
  for (let i = 0; i < a.n; i++) {
    for (let j = 0; j < b.n; j++) {
      const dx = a.x[i] - b.x[j], dy = a.y[i] - b.y[j];
      if (dx * dx + dy * dy > d * d) continue;
      if (i < a0) a0 = i; if (i > a1) a1 = i;
      if (j < b0) b0 = j; if (j > b1) b1 = j;
    }
  }
  return a1 < 0 ? null : { other: b, a0: a0 * a.ds, a1: a1 * a.ds, b0: b0 * b.ds, b1: b1 * b.ds, yields: false };
}

export interface Junction { id: number; control: 'signal' | 'stop' | 'yield' | 'none'; lanes: Track[]; turns: Track[]; x: number; y: number }

export interface Network { tracks: Track[]; lanes: Track[]; turns: Track[]; junctions: Map<number, Junction>; entries: Track[]; laneById: Map<number, Track>; /** m of lane */ laneLength: number }

export function buildNetwork(nav: NavData): Network {
  const tracks: Track[] = [], lanes: Track[] = [], turns: Track[] = [];
  const laneById = new Map<number, Track>(), turnById = new Map<number, Track>();
  for (const l of nav.lanes) {
    const t = new Track(tracks.length, l.id, true, l.path, l.speed);
    t.width = l.width; t.junction = l.junction; t.stops = [...(l.stops ?? [])].sort((p, q) => p - q);
    t.edgeIn = l.edgeIn; t.edgeOut = l.edgeOut; t.bus = l.bus ?? false;
    tracks.push(t); lanes.push(t); laneById.set(l.id, t);
  }
  const junctions = new Map<number, Junction>();
  for (const j of nav.junctions) junctions.set(j.id, { id: j.id, control: j.control, lanes: [], turns: [], x: j.at[0], y: j.at[1] });
  for (const u of nav.turns) {
    const from = laneById.get(u.from), to = laneById.get(u.to);
    if (!from || !to || u.path.length < 2) continue;
    const t = new Track(tracks.length, u.id, false, u.path, Math.min(from.speed, to.speed));
    t.from = from; t.to = to; t.kind = u.kind; t.bus = u.bus ?? false; t.junction = u.junction; t.width = Math.min(from.width, to.width);
    t.rank = u.kind === 'straight' ? 3 : u.kind === 'right' ? 2 : u.kind === 'left' ? 1 : 0;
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
    return [x0 - CLEAR, y0 - CLEAR, x1, y1];
  });
  const listed = new Set<string>(), first = new Set<string>();
  let ruled = false;
  for (const u of nav.turns) for (const c of u.yieldTo ?? []) { first.add(`${u.id},${c}`); ruled = true; }
  // without the data's own rules: straight on before right before left where the lights open both, the faster road elsewhere
  const main = (t: Track) => Math.round(t.from!.speed) * 10 + t.rank * 2 + (t.from!.id % 97) * 0.001;
  const yields = (a: Track, b: Track) => ruled ? first.has(`${a.id},${b.id}`) : junctions.get(a.junction)?.control === 'signal' ? b.rank > a.rank : main(b) > main(a);
  for (const u of nav.turns) for (const c of u.conflicts ?? []) { listed.add(`${u.id},${c}`); listed.add(`${c},${u.id}`); }
  for (let i = 0; i < turns.length; i++) {
    for (let j = i + 1; j < turns.length; j++) {
      const a = turns[i], b = turns[j];
      if (box[i][0] > box[j][2] || box[j][0] > box[i][2] || box[i][1] > box[j][3] || box[j][1] > box[i][3]) continue;
      if (a.to === b.from || b.to === a.from) continue;
      const o = overlap(a, b, a.from === b.from ? 2.5 : CLEAR);
      if (a.from === b.from) {
        // the overlap measured from the start: later stretches (both into the same lane) count too
        const sa = a.to === b.to ? a.len : o?.a1 ?? 2, sb = a.to === b.to ? b.len : o?.b1 ?? 2;
        a.siblings.push({ t: b, s: sb }); b.siblings.push({ t: a, s: sa });
        continue;
      }
      const c = o ?? (listed.has(`${a.id},${b.id}`) ? overlap(a, b, CLEAR + 1.2) : null);
      if (!c) continue;
      if (a.to === b.to) { c.a1 = a.len; c.b1 = b.len; }
      c.yields = yields(a, b);
      a.conflicts.push(c);
      b.conflicts.push({ other: a, a0: c.b0, a1: c.b1, b0: c.a0, b1: c.a1, yields: yields(b, a) });
    }
  }
  for (const t of turns) {
    let c = t.len;
    for (const k of t.conflicts) c = Math.min(c, k.a0);
    t.creep = t.kind === 'left' && c < t.len ? Math.max(0, c - 0.6) : 0;
  }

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

  // lanes that only lead to a dead end are never driven into
  for (let changed = true; changed;) {
    changed = false;
    for (const l of lanes) {
      if (!l.alive || l.edgeOut) continue;
      if (!l.outs.some((t) => t.to!.alive && (l.bus || !(t.bus || t.to!.bus)))) { l.alive = false; changed = true; }
    }
  }
  return { tracks, lanes, turns, junctions, laneById, entries: lanes.filter((l) => l.edgeIn && l.alive), laneLength: lanes.reduce((n, l) => n + (l.alive ? l.len : 0), 0) };
}
