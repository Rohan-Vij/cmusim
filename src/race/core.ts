/**
 * Race core: course geometry and the race rules (a reducer over the shared 'race' key).
 *
 * Pure and dependency-free on purpose: the browser (online races and the offline time trial), the Node server
 * (server/keys/race.mjs imports this file directly; Node strips the types) and the Node tests all run this same code.
 * Keep it to erasable TypeScript (no enums, namespaces or parameter properties) and without value imports.
 *
 * Frame: local metres (x east, y north), as in data/race/course.json and pipeline/config.py.
 */

// ---------------------------------------------------------------- course

export interface CourseSection { id: string; name: string; kind: 'push' | 'roll'; from: number; to: number; note?: string }
export interface CourseCheckpoint { id: string; name: string; s: number }
/**
 * A hand-off transition zone between two hills' pushers ('t12', 't34', 't45'): from / to m along the course (Lane 1
 * lines), `lane` = the lines' stagger per lane (m). See src/race/handoff.ts.
 */
export interface CourseTransition { id: string; from: number; to: number; lane?: number }
/**
 * The three painted lanes on Hills 1 and 2 (data/race/RESEARCH.md "Painted markings"): Lane 1 is on the right (the
 * west curb going south), Lane 3 on the left. `start` = each lane's start line (m along the course: staggered 6 ft
 * per lane for the right turn onto Schenley Dr), `end` = the single line that ends them, `width` = one lane (m),
 * `right` = [s, lat] samples of Lane 1's right edge (lat + = left of travel).
 */
export interface CourseLanes { start: number[]; end: number; width: number; right: [number, number][] }
/** a Type III barricade across a closed side street: centre, the compass direction it faces (along the side street), its span (m) */
export interface CourseClosure { x: number; y: number; heading: number; width: number; s: number; note?: string }
export interface CourseData {
  name: string;
  /** start -> finish, m */
  length: number;
  /** arc length of the start and finish lines along `points` */
  start: number;
  finish: number;
  /** spacing of `points`, m */
  step: number;
  /** centre line [x, y, z] every `step` m (z = ground, NAVD88 - 272 m) */
  points: [number, number, number][];
  /** road width per point, m */
  width: number[];
  sections: CourseSection[];
  checkpoints: CourseCheckpoint[];
  /**
   * The Chute: its apex, the flagger callout and Window 0 (m along the course); optional: the flagger's stand, Porter
   * Hall's Window 1 and the window pitch (Window n = window1 + windowPitch (n - 1)).
   */
  chute: { apex: number; flag: number; window0: number; flagger?: number; window1?: number; windowPitch?: number };
  /** the hand-off zones (optional: without them src/race/handoff.ts centres one on each hill-to-hill boundary) */
  transitions?: CourseTransition[];
  /** the painted lanes and staggered start lines (optional: without them the grid is three abreast behind `start`) */
  lanes?: CourseLanes;
  /** the Bigelow monument: the legal (unpainted) end of Hill 2 */
  bigelow?: { s: number; x: number; y: number; lat: number };
  /** named spots along the course (m): techFrew, crest, releaseCrosswalk, frewCrosswalk, scaifeDriveway, porterSpine, bakerGable */
  marks?: Record<string, number>;
  /** Raceday road closures */
  closures?: CourseClosure[];
  /** the Chute's hay-bale walls: [from, to] runs (m) along the left and right curbs */
  bales?: { left: [number, number][]; right: [number, number][] };
  osmWays?: number[];
  /** this course's own limits instead of RACE's (the race car's: src/race/street.ts); slack: GATE_SLACK's */
  limits?: RaceLimits;
  startWgs?: [number, number];
  finishWgs?: [number, number];
}

export interface RaceLimits { maxSpeed?: number; runTtlMs?: number; slack?: number }
export interface CourseSample { x: number; y: number; z: number; tx: number; ty: number; w: number; s: number }
export interface Projection { s: number; /** + = left of the direction of travel */ lat: number; d: number }
export interface Gate { i: number; id: string; name: string; s: number; x: number; y: number; tx: number; ty: number; hw: number }

/** Extra half-width beyond the road edge that still counts as passing a gate (verges, cut corners). */
export const GATE_SLACK = 4;

export class Course {
  readonly data: CourseData;
  readonly n: number;
  readonly step: number;
  readonly xs: Float64Array;
  readonly ys: Float64Array;
  readonly zs: Float64Array;
  readonly tx: Float64Array;
  readonly ty: Float64Array;
  readonly gates: Gate[];

  constructor(data: CourseData) {
    this.data = data;
    const n = (this.n = data.points.length);
    this.step = data.step;
    this.xs = new Float64Array(n); this.ys = new Float64Array(n); this.zs = new Float64Array(n);
    this.tx = new Float64Array(n); this.ty = new Float64Array(n);
    data.points.forEach(([x, y, z], i) => { this.xs[i] = x; this.ys[i] = y; this.zs[i] = z; });
    for (let i = 0; i < n; i++) {
      const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1);
      const dx = this.xs[b] - this.xs[a], dy = this.ys[b] - this.ys[a];
      const l = Math.hypot(dx, dy) || 1;
      this.tx[i] = dx / l; this.ty[i] = dy / l;
    }
    this.gates = data.checkpoints.map((c, i) => {
      const p = this.sample(c.s);
      return { i, id: c.id, name: c.name, s: c.s, x: p.x, y: p.y, tx: p.tx, ty: p.ty, hw: p.w / 2 + (data.limits?.slack ?? GATE_SLACK) };
    });
  }

  get length(): number { return this.data.length; }
  get start(): number { return this.data.start; }
  get finish(): number { return this.data.finish; }
  /** arc length of the last point */
  get end(): number { return (this.n - 1) * this.step; }

  /** Interpolated centre-line sample at arc length s (clamped to the line). */
  sample(s: number, out?: CourseSample): CourseSample {
    const f = Math.min(Math.max(s / this.step, 0), this.n - 1.000001);
    const i = Math.floor(f), t = f - i;
    const lerp = (a: Float64Array) => a[i] + (a[i + 1] - a[i]) * t;
    let tx = lerp(this.tx), ty = lerp(this.ty);
    const l = Math.hypot(tx, ty) || 1;
    tx /= l; ty /= l;
    const w = this.data.width[i] + (this.data.width[i + 1] - this.data.width[i]) * t;
    const o = out ?? { x: 0, y: 0, z: 0, tx: 0, ty: 0, w: 0, s: 0 };
    o.x = lerp(this.xs); o.y = lerp(this.ys); o.z = lerp(this.zs); o.tx = tx; o.ty = ty; o.w = w; o.s = s;
    return o;
  }

  /**
   * Nearest point of the centre line to (x, y). With a hint (last known s) only ±window m around it is searched,
   * which keeps per-frame tracking O(window) and stops the projection jumping to a nearby stretch of the loop.
   */
  project(x: number, y: number, hint = -1, window = 60): Projection {
    let k0 = 0, k1 = this.n - 2;
    if (hint >= 0) {
      k0 = Math.max(0, Math.floor((hint - window) / this.step));
      k1 = Math.min(this.n - 2, Math.ceil((hint + window) / this.step));
    }
    let best = Infinity, bs = 0, blat = 0;
    for (let k = k0; k <= k1; k++) {
      const ax = this.xs[k], ay = this.ys[k];
      const dx = this.xs[k + 1] - ax, dy = this.ys[k + 1] - ay;
      const l2 = dx * dx + dy * dy || 1e-9;
      const t = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / l2));
      const px = ax + dx * t, py = ay + dy * t;
      const d2 = (x - px) * (x - px) + (y - py) * (y - py);
      if (d2 < best) {
        best = d2;
        bs = (k + t) * this.step;
        const l = Math.sqrt(l2);
        blat = (dx * (y - py) - dy * (x - px)) / l;
      }
    }
    return { s: bs, lat: blat, d: Math.sqrt(best) };
  }

  /** Did the move a -> b cross gate g forwards (from its back side to its front side, within its width)? */
  crossed(g: Gate, ax: number, ay: number, bx: number, by: number): boolean {
    const da = (ax - g.x) * g.tx + (ay - g.y) * g.ty;
    const db = (bx - g.x) * g.tx + (by - g.y) * g.ty;
    if (!(da < 0 && db >= 0)) return false;
    const t = da / (da - db);
    const cx = ax + (bx - ax) * t, cy = ay + (by - ay) * t;
    return Math.abs(-(cx - g.x) * g.ty + (cy - g.y) * g.tx) <= g.hw;
  }

  /** a hand-off transition zone (data `transitions`, Lane 1 lines) containing s, or null */
  transitionAt(s: number): CourseTransition | null {
    const ts = this.data.transitions;
    if (!ts) return null;
    for (let i = 0; i < ts.length; i++) if (s >= ts[i].from && s <= ts[i].to) return ts[i];
    return null;
  }

  sectionAt(s: number): CourseSection | null {
    // the Chute overlaps the freeroll; it wins where both apply
    let hit: CourseSection | null = null;
    for (const sec of this.data.sections) if (s >= sec.from && s < sec.to && (!hit || sec.id === 'chute')) hit = sec;
    return hit;
  }

  /** Signed curvature (1/m, + = turning left) of the centre line around s, over ±span m. */
  curvature(s: number, span = 6): number {
    const a = this.sample(s - span), b = this.sample(s + span);
    let da = Math.atan2(b.ty, b.tx) - Math.atan2(a.ty, a.tx);
    while (da > Math.PI) da -= 2 * Math.PI;
    while (da < -Math.PI) da += 2 * Math.PI;
    return da / (2 * span);
  }

  /**
   * The racing corridor: a test for "within `halfWidth` m of the centre line between arc lengths `from` and `to`"
   * (default: the start grid to just past the finish). The buggies open the kerbs inside it (src/vehicles/curbs.ts):
   * where the street data puts a kerb across the race line (the Chute corner), the race goes over flat road.
   */
  corridor(halfWidth: number, from = this.start - 30, to = this.finish + 10): (x: number, y: number) => boolean {
    const CELL = 8;
    const k0 = Math.max(0, Math.floor(from / this.step)), k1 = Math.min(this.n - 2, Math.ceil(to / this.step));
    const cells = new Map<number, number[]>();
    const key = (i: number, j: number) => (i + 4096) * 8192 + (j + 4096);
    for (let k = k0; k <= k1; k++) {
      const x0 = Math.min(this.xs[k], this.xs[k + 1]) - halfWidth, x1 = Math.max(this.xs[k], this.xs[k + 1]) + halfWidth;
      const y0 = Math.min(this.ys[k], this.ys[k + 1]) - halfWidth, y1 = Math.max(this.ys[k], this.ys[k + 1]) + halfWidth;
      for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(y0 / CELL); j <= Math.floor(y1 / CELL); j++) {
        const c = key(i, j);
        const list = cells.get(c);
        if (list) list.push(k); else cells.set(c, [k]);
      }
    }
    const r2 = halfWidth * halfWidth;
    return (x, y) => {
      const list = cells.get(key(Math.floor(x / CELL), Math.floor(y / CELL)));
      if (!list) return false;
      for (const k of list) {
        const ax = this.xs[k], ay = this.ys[k], dx = this.xs[k + 1] - ax, dy = this.ys[k + 1] - ay;
        const t = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1e-9)));
        const ex = ax + dx * t - x, ey = ay + dy * t - y;
        if (ex * ex + ey * ey <= r2) return true;
      }
      return false;
    };
  }

  /**
   * Lateral offset (m, + = left) of painted lane k's centre (0 = Lane 1, the right-hand one) at s, or of its right
   * edge with edge = true; null without lane data.
   */
  laneLat(k: number, s: number, edge = false): number | null {
    const L = this.data.lanes;
    if (!L?.right.length) return null;
    const r = L.right;
    let right: number;
    if (s <= r[0][0]) right = r[0][1];
    else if (s >= r[r.length - 1][0]) right = r[r.length - 1][1];
    else {
      let i = 1;
      while (r[i][0] < s) i++;
      const [s0, a] = r[i - 1], [s1, b] = r[i];
      right = a + ((b - a) * (s - s0)) / (s1 - s0 || 1);
    }
    return right + L.width * (k + (edge ? 0 : 0.5));
  }

  /**
   * Start-grid slot `lane` (0-based): three abreast, rows 5 m apart. With painted lanes, racer lane 0, 1, 2 takes
   * Lane 1, 2, 3 (right to left), each just behind its own staggered start line; without, the centre first behind
   * `start`.
   */
  gridSlot(lane: number): { x: number; y: number; heading: number; s: number } {
    const row = Math.floor(lane / 3), k = lane % 3;
    const L = this.data.lanes;
    const s = Math.max(0, (L ? L.start[k] ?? this.start : this.start) - 3 - row * 5);
    const p = this.sample(s);
    const off = L ? this.laneLat(k, s)! : ([1, 0, 2][k] - 1) * Math.min(2.6, p.w / 3.2);
    return { x: p.x - p.ty * off, y: p.y + p.tx * off, heading: compassDeg(p.tx, p.ty), s };
  }
}

/**
 * Half-width (m) of the race corridor kept free of kerbs for the buggies (Course.corridor; src/app/play.ts passes it to
 * buggies.openCurbs). A buggy is ~1 m wide and the bots hold the line within ~0.6 m.
 */
export const COURSE_KERB_FREE = 1.75;

/** Compass heading (0 = north, 90 = east) of a local-frame direction. */
export function compassDeg(dx: number, dy: number): number {
  const h = (Math.atan2(dx, dy) * 180) / Math.PI;
  return h < 0 ? h + 360 : h;
}

// ---------------------------------------------------------------- race rules

export const RACE = {
  countdownMs: 5000,
  maxRacers: 8,
  maxRaces: 12,
  /** a lobby nobody starts is dropped after this */
  lobbyTtlMs: 15 * 60_000,
  /** a running race is closed (remaining racers DNF) after this */
  runTtlMs: 8 * 60_000,
  /** finished races stay visible this long */
  keepFinishedMs: 3 * 60_000,
  /** fastest plausible average speed between two checkpoints, m/s (record buggies peak near 18 m/s) */
  maxSpeed: 28,
  /** reported crossing point must lie this close to the gate, m */
  positionTolerance: 12,
  falseStartPenaltyMs: 5000,
  leaderboardSize: 20,
  nameMax: 24,
  /** live (not finished) races one IP may host at once (server/keys/race.mjs) */
  maxRacesPerIp: 3,
  /** ops per second per client on the key (a checkpoint every few seconds at most; lobby clicks) */
  opsPerSec: 4,
} as const;

export type RaceStatus = 'lobby' | 'countdown' | 'running' | 'finished';
export type RacerStatus = 'racing' | 'finished' | 'dnf' | 'dsq';

export interface Racer {
  id: string;
  name: string;
  lane: number;
  /** index of the next checkpoint this racer must cross */
  next: number;
  /** ms after the go signal at each checkpoint crossed (server clock) */
  splits: number[];
  penaltyMs: number;
  /** final time incl. penalties, ms */
  finishMs: number | null;
  status: RacerStatus;
  reason?: string;
}

export interface Race {
  id: string;
  host: string;
  solo: boolean;
  status: RaceStatus;
  createdAt: number;
  /** server time the start op was applied, and the go signal (startAt + countdown) */
  startAt: number | null;
  goAt: number | null;
  endedAt: number | null;
  racers: Racer[];
  /** racer ids in finishing order */
  results: string[];
}

export interface LeaderEntry { name: string; ms: number; at: number; race: string; solo: boolean }

export interface RaceState {
  v: 1;
  seq: number;
  /** server time of the last applied op (clients estimate clock skew from it) */
  now: number;
  races: Race[];
  leaderboard: LeaderEntry[];
}

export type RaceOp =
  | { t: 'create'; name?: string; solo?: boolean }
  | { t: 'join'; race: string; name?: string }
  | { t: 'leave'; race: string }
  | { t: 'start'; race: string }
  | { t: 'cp'; race: string; i: number; x: number; y: number }
  | { t: 'dnf'; race: string };

/** An op after the server stamped it: who sent it and when (server clock, ms). */
export type StampedOp = RaceOp & { by: string; at: number };

/** uid: the stable identity (server/src/world.ts); id: the connection, used when there is no uid */
export interface RaceClient { id?: string | number; uid?: string; [k: string]: unknown }

export function initialRaceState(): RaceState {
  return { v: 1, seq: 0, now: 0, races: [], leaderboard: [] };
}

export function cleanName(name: unknown): string {
  const s = typeof name === 'string' ? name : '';
  // printable, no markup, collapsed spaces
  const clean = s.replace(/[^\p{L}\p{N} _.'-]/gu, '').replace(/\s+/g, ' ').trim().slice(0, RACE.nameMax);
  return clean || 'Racer';
}

const isId = (v: unknown) => typeof v === 'string' && /^[a-z0-9]{1,16}$/i.test(v);
const fin = (v: unknown) => typeof v === 'number' && Number.isFinite(v);

/**
 * Shape check of an incoming op, plus the server stamp: `by` (the client's id) and `at` (server time). Anything a
 * client wrote into by / at is overwritten. Returns false for malformed ops (the server drops them).
 */
export function validateRaceOp(op: unknown, client: RaceClient | undefined, now: number): op is StampedOp {
  if (!op || typeof op !== 'object') return false;
  const o = op as Record<string, unknown>;
  const by = client?.uid ?? client?.id;
  if (by == null || String(by).length === 0 || String(by).length > 64) return false;
  switch (o.t) {
    case 'create': if (o.name != null && typeof o.name !== 'string') return false; break;
    case 'join': if (!isId(o.race) || (o.name != null && typeof o.name !== 'string')) return false; break;
    case 'leave': case 'start': case 'dnf': if (!isId(o.race)) return false; break;
    case 'cp': if (!isId(o.race) || !Number.isInteger(o.i) || (o.i as number) < 0 || (o.i as number) > 64 || !fin(o.x) || !fin(o.y)) return false; break;
    default: return false;
  }
  o.by = String(by);
  o.at = now;
  return true;
}

function racerOf(race: Race, id: string): Racer | undefined {
  return race.racers.find((r) => r.id === id);
}

function closeIfDone(race: Race, now: number) {
  if (race.status !== 'running' && race.status !== 'countdown') return;
  if (race.racers.length && race.racers.every((r) => r.status !== 'racing')) {
    race.status = 'finished';
    race.endedAt = now;
  }
}

/** Time-driven transitions: countdown -> running at the go signal, stale races closed or dropped. */
export function refreshRaces(state: RaceState, now: number, lim?: RaceLimits): void {
  for (const race of state.races) {
    if (race.status === 'countdown' && race.goAt != null && now >= race.goAt) race.status = 'running';
    if (race.status === 'running' && race.goAt != null && now - race.goAt > (lim?.runTtlMs ?? RACE.runTtlMs)) {
      for (const r of race.racers) if (r.status === 'racing') { r.status = 'dnf'; r.reason = 'time limit'; }
      race.status = 'finished';
      race.endedAt = now;
    }
  }
  state.races = state.races.filter((r) =>
    !(r.status === 'finished' && r.endedAt != null && now - r.endedAt > RACE.keepFinishedMs) &&
    !(r.status === 'lobby' && now - r.createdAt > RACE.lobbyTtlMs));
}

function addToLeaderboard(state: RaceState, e: LeaderEntry) {
  const lb = state.leaderboard;
  const mine = lb.findIndex((x) => x.name === e.name);
  if (mine >= 0) {
    if (lb[mine].ms <= e.ms) return;
    lb.splice(mine, 1);
  }
  lb.push(e);
  lb.sort((a, b) => a.ms - b.ms || a.at - b.at);
  lb.length = Math.min(lb.length, RACE.leaderboardSize);
}

function dsq(race: Race, r: Racer, reason: string, now: number) {
  r.status = 'dsq';
  r.reason = reason;
  closeIfDone(race, now);
}

/**
 * Applies a stamped op to the state (mutating and returning it). Invalid or out-of-turn ops leave the state
 * unchanged. Anti-cheat lives here because it needs the state: checkpoints must be crossed in order (a skipped
 * one disqualifies), each split must be physically possible (course distance / RACE.maxSpeed) and the reported
 * crossing point must lie on the gate.
 */
export function applyRaceOp(state: RaceState, op: StampedOp, gates: Gate[], lim?: RaceLimits): RaceState {
  const now = op.at;
  state.now = Math.max(state.now, now);
  refreshRaces(state, now, lim);
  const race = 'race' in op ? state.races.find((r) => r.id === op.race) : undefined;
  switch (op.t) {
    case 'create': {
      // one live race per host; creating again leaves the old one
      for (const r of state.races) if (r.status !== 'finished' && racerOf(r, op.by)) leave(r, op.by, now);
      if (state.races.filter((r) => r.status !== 'finished').length >= RACE.maxRaces) return state;
      const id = `r${++state.seq}`;
      state.races.push({
        id, host: op.by, solo: !!op.solo, status: 'lobby', createdAt: now, startAt: null, goAt: null, endedAt: null,
        racers: [newRacer(op.by, op.name, 0)], results: [],
      });
      return state;
    }
    case 'join': {
      if (!race || race.status !== 'lobby' || race.solo || racerOf(race, op.by) || race.racers.length >= RACE.maxRacers) return state;
      for (const r of state.races) if (r !== race && r.status !== 'finished' && racerOf(r, op.by)) leave(r, op.by, now);
      const lanes = new Set(race.racers.map((r) => r.lane));
      let lane = 0;
      while (lanes.has(lane)) lane++;
      race.racers.push(newRacer(op.by, op.name, lane));
      return state;
    }
    case 'leave': case 'dnf': {
      if (race) leave(race, op.by, now);
      return state;
    }
    case 'start': {
      if (!race || race.status !== 'lobby' || race.host !== op.by) return state;
      race.status = 'countdown';
      race.startAt = now;
      race.goAt = now + RACE.countdownMs;
      return state;
    }
    case 'cp': {
      if (!race || (race.status !== 'countdown' && race.status !== 'running') || race.goAt == null) return state;
      const r = racerOf(race, op.by);
      if (!r || r.status !== 'racing') return state;
      if (op.i < r.next) return state; // duplicate (resent) crossing
      const g = gates[op.i];
      if (!g) return state;
      if (op.i > r.next) { dsq(race, r, `skipped ${gates[r.next]?.name ?? `checkpoint ${r.next}`}`, now); return state; }
      // the reported crossing point must be on the gate
      const along = (op.x - g.x) * g.tx + (op.y - g.y) * g.ty;
      const across = -(op.x - g.x) * g.ty + (op.y - g.y) * g.tx;
      if (Math.abs(along) > RACE.positionTolerance || Math.abs(across) > g.hw + RACE.positionTolerance) {
        dsq(race, r, `off course at ${g.name}`, now);
        return state;
      }
      let t = now - race.goAt;
      if (op.i === 0) {
        if (t < 0) { r.penaltyMs += RACE.falseStartPenaltyMs; r.reason = 'false start +5 s'; }
        t = Math.max(0, t);
      } else {
        const prevT = r.splits[op.i - 1] ?? 0;
        const minDt = ((g.s - gates[op.i - 1].s) / (lim?.maxSpeed ?? RACE.maxSpeed)) * 1000;
        if (t - prevT < minDt) { dsq(race, r, `impossible split to ${g.name}`, now); return state; }
      }
      r.splits[op.i] = t;
      r.next = op.i + 1;
      if (r.next >= gates.length) {
        r.status = 'finished';
        r.finishMs = t + r.penaltyMs;
        race.results.push(r.id);
        addToLeaderboard(state, { name: r.name, ms: r.finishMs, at: now, race: race.id, solo: race.solo });
        closeIfDone(race, now);
      }
      if (race.status === 'countdown' && now >= race.goAt) race.status = 'running';
      return state;
    }
  }
  return state;
}

function newRacer(id: string, name: unknown, lane: number): Racer {
  return { id, name: cleanName(name), lane, next: 0, splits: [], penaltyMs: 0, finishMs: null, status: 'racing' };
}

function leave(race: Race, id: string, now: number) {
  const r = racerOf(race, id);
  if (!r) return;
  if (race.status === 'lobby') {
    race.racers = race.racers.filter((x) => x !== r);
    if (!race.racers.length) race.status = 'finished', race.endedAt = now;
    else if (race.host === id) race.host = race.racers[0].id;
    return;
  }
  if (r.status === 'racing') { r.status = 'dnf'; r.reason = 'left'; }
  closeIfDone(race, now);
}

/**
 * Current order: finishers by time, then racers still out by checkpoints passed and (when given) live progress
 * along the course, then the time they reached their last checkpoint; DNF / DSQ last.
 */
export function standings(race: Race, progress?: (id: string) => number | undefined): Racer[] {
  const rank = (r: Racer) => (r.status === 'finished' ? 0 : r.status === 'racing' ? 1 : 2);
  return [...race.racers].sort((a, b) => {
    const ra = rank(a), rb = rank(b);
    if (ra !== rb) return ra - rb;
    if (ra === 0) return (a.finishMs ?? 0) - (b.finishMs ?? 0);
    if (a.next !== b.next) return b.next - a.next;
    const pa = progress?.(a.id), pb = progress?.(b.id);
    if (pa != null && pb != null && pa !== pb) return pb - pa;
    return (a.splits[a.next - 1] ?? 0) - (b.splits[b.next - 1] ?? 0);
  });
}

/** The shared-state key definition (server and offline store): registerKey('race', raceKey(course)). */
/**
 * True when applying the (stamped) op changes anything beyond the clock: a 'leave' of a race the sender isn't in,
 * a second 'start', a 'create' when the list is full... change nothing, and the key's validate refuses them, so they
 * are neither logged nor broadcast (and the sender hears 'invalid').
 */
export function raceOpChanges(state: RaceState, op: StampedOp, gates: Gate[], lim?: RaceLimits): boolean {
  const before = JSON.parse(JSON.stringify(state)) as RaceState;
  refreshRaces(before, op.at, lim);
  const after = JSON.parse(JSON.stringify(state)) as RaceState;
  applyRaceOp(after, JSON.parse(JSON.stringify(op)) as StampedOp, gates, lim);
  before.now = after.now = 0;
  return JSON.stringify(before) !== JSON.stringify(after);
}

/** Identities holding a place in a live race (racers of races not finished). */
export function raceMembers(state: RaceState): string[] {
  const out: string[] = [];
  for (const r of state?.races ?? []) if (r.status !== 'finished') for (const x of r.racers) if (x.status === 'racing') out.push(x.id);
  return out;
}

export function raceKey(course: Course, clock: () => number = Date.now) {
  return {
    initial: initialRaceState(),
    validate: (op: unknown, client?: RaceClient, state?: RaceState) =>
      validateRaceOp(op, client, clock()) && (state == null || raceOpChanges(state, op, course.gates, course.data.limits)),
    apply: (state: RaceState, op: unknown, client?: RaceClient) => {
      const o = op as StampedOp;
      // registries that hand apply() a copy of the op lose the stamp: take it from the client argument / clock
      const who = client?.uid ?? client?.id;
      if (o.by == null && who != null) o.by = String(who);
      if (typeof o.at !== 'number') o.at = clock();
      if (o.by == null) return state;
      return applyRaceOp(state ?? initialRaceState(), o, course.gates, course.data.limits);
    },
    maxOpsPerSec: RACE.opsPerSec,
    persist: true,
    // a racer whose player is gone (disconnected past the grace, or never back after a restart) leaves: a lobby
    // drops them (and hands the host on, or closes), a running race marks them DNF
    members: (state: RaceState) => raceMembers(state),
    onGone: (state: RaceState, who: string): RaceOp[] =>
      (state?.races ?? []).filter((r) => r.status !== 'finished' && r.racers.some((x) => x.id === who && x.status === 'racing'))
        .map((r) => ({ t: 'leave', race: r.id })),
  };
}

export function fmtTime(ms: number | null | undefined, plus = false): string {
  if (ms == null || !Number.isFinite(ms)) return '--:--.--';
  const neg = ms < 0;
  const a = Math.abs(ms);
  const m = Math.floor(a / 60000), s = Math.floor((a % 60000) / 1000), cs = Math.floor((a % 1000) / 10);
  return `${neg ? '-' : plus ? '+' : ''}${m}:${String(s).padStart(2, '0')}.${String(cs).padStart(2, '0')}`;
}
