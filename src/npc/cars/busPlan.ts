import type { NavData } from '../types';
import type { BusData } from './timetable';
import type { Network, Swing, Track } from './tracks';

/**
 * A bus route on the road network: which way on from every lane (cheapest first), which lane for the next stop, when to
 * change lanes. The data name streets, the two map edges and the stops; the lanes are found here, so that a rebuilt
 * npc_nav.json needs nothing done to the routes. No three.js, no DOM.
 */
export interface Stop { id: string; name: string; lane: Track; /** where the front bumper stops */ s: number; leg: number; index: number; /** and how far to the right of the lane's middle (m) */ pull: number; /** over how many metres in and out */ ease: number; out: number; /** and a second bus behind the first; 0: the bay is too short for two */ pull2: number; ease2: number }
/** the state of a lane on the way: the street it is on is leg `leg` of the path */
interface Option { cost: number; /** first lane to move over to */ to: Track | null; stop: Stop | null }

/** a 12 m bus: metres of road one lane change takes, its own length behind included */
export const CHANGE = 44;
/** and the least it does with */
export const SHORT = 24;
export const LENGTH = 12.2;
/** what missing a stop is worth in metres of detour, and one lane change */
const MISS = 900, MOVE = 25;
/** a second lane change in the same block: in traffic it stands and waits for a gap, better one block earlier */
const AGAIN = 60;
/** and a lane change in less room than one likes */
const HASTE = 200;
const NONE: Option = { cost: Infinity, to: null, stop: null };

export class BusPlan {
  readonly path: string;
  readonly stops: Stop[] = [];
  /** stops the data name that no usable kerb lane reaches */
  readonly missed: string[] = [];
  readonly entry: Track | null = null;
  /** index of the stop after which the sign shows the way back; -1 none */
  readonly turnAt: number = -1;
  private readonly road: string[];
  private readonly streets: string[];
  private readonly exits = new Set<Track>();
  /** cost to the map's edge from the start of a lane, per leg */
  private readonly cost = new Map<Track, Float64Array>();

  constructor(net: Network, nav: NavData, data: BusData, path: string) {
    const p = data.paths[path];
    this.path = path;
    this.streets = p.streets;
    this.road = [];
    for (const l of nav.lanes) this.road[l.id] = l.road;
    const at = [0, 0, 0, 0], last = p.streets.length - 1;
    const mine = net.lanes.filter((l) => usable(l) && p.streets.includes(this.road[l.id]));
    for (const l of mine) {
      this.cost.set(l, new Float64Array(p.streets.length).fill(Infinity));
      if (!l.edgeOut || l.outs.length || this.road[l.id] !== p.streets[last]) continue;
      l.at(l.len, at);
      if (Math.hypot(at[0] - p.to[0], at[1] - p.to[1]) < 40) this.exits.add(l);
    }
    this.relax(mine);
    // the stops: the nearest kerb lane with the pole on its right, on a leg no earlier than the stop before's
    let leg = 0;
    for (const id of p.stops) {
      const q = data.stops.find((o) => o.id === id)!;
      let best = 15, lane: Track | null = null, pos = 0, on = 0;
      // (the second time round: a pole in front of the first metres of a street at the map's corner)
      for (const behind of [14, 26]) if (!lane) for (const l of mine) {
        if (l.right) continue;
        const k = this.legFrom(l, leg);
        if (k < 0) continue;
        for (let i = 0; i < l.n; i++) {
          l.at(i * l.ds, at);
          const dx = q.at[0] - at[0], dy = q.at[1] - at[1], right = dx * at[3] - dy * at[2], ahead = dx * at[2] + dy * at[3];
          // beside the lane, or a little past its end: a pole on the corner is served before the junction, one in the bend just after it
          if (right < 1 || right > best || Math.abs(ahead) > (i === l.n - 1 && ahead > 0 && !l.edgeOut ? 26 : i === 0 && ahead < 0 && !l.edgeIn ? behind : 2)) continue;
          best = right; lane = l; pos = i * l.ds; on = k;
        }
      }
      // (a pole at the very edge of the map is served beyond it)
      if (!lane || (lane.edgeOut && pos > lane.len - 4)) { this.missed.push(id); continue; }
      leg = on;
      const s = Math.min(lane.len - 1.5, Math.max(Math.min(LENGTH + 1.5, lane.len - 1.5), pos + 2));
      if (id === p.turn) (this as { turnAt: number }).turnAt = this.stops.length;
      const b = data.bays?.[`${path}:${id}`] ?? data.bays?.[id] ?? 0.35, [pull, ease, out, pull2, ease2] = typeof b === 'number' ? [b, easing(b), easing(b), 0, 0] : b;
      this.stops.push({ id, name: q.name, lane, s, leg, index: this.stops.length, pull, ease, out, pull2, ease2 });
    }
    for (const c of this.cost.values()) c.fill(Infinity);
    this.relax(mine);
    let low = Infinity;
    for (const l of mine) {
      if (!l.edgeIn || this.road[l.id] !== p.streets[0]) continue;
      l.at(0, at);
      const c = this.cost.get(l)![0];
      // (100 m: without its clearance table a new network's lanes begin at the map's edge itself, 80 m further out on Forbes)
      if (Math.hypot(at[0] - p.from[0], at[1] - p.from[1]) < 100 && c < low) { low = c; this.entry = l; }
    }
    if (!Number.isFinite(low)) this.entry = null;
  }

  /** is there a way from the entry to the exit at all? */
  get ok() { return this.entry !== null; }

  private legFrom(l: Track, from: number) {
    const c = this.cost.get(l)!;
    for (let k = from; k < this.streets.length; k++) if (this.streets[k] === this.road[l.id] && c[k] < Infinity) return k;
    return -1;
  }

  private relax(lanes: Track[]) {
    for (let changed = true, pass = 0; changed && pass < 200; pass++) {
      changed = false;
      for (let i = lanes.length - 1; i >= 0; i--) {
        const l = lanes[i], c = this.cost.get(l)!;
        for (let k = 0; k < this.streets.length; k++) {
          if (this.streets[k] !== this.road[l.id]) continue;
          const v = this.best(l, 0, k, 0).cost;
          if (v < c[k] - 0.01) { c[k] = v; changed = true; }
        }
      }
    }
  }

  /** the leg a turn leads to, or -1: not on this path */
  legAfter(turn: Track, leg: number): number {
    const name = this.road[turn.to!.id];
    return name === this.streets[leg] ? leg : name === this.streets[leg + 1] ? leg + 1 : -1;
  }

  /** the turn to take at the end of a lane; null: none leads there */
  turn(lane: Track, leg: number): Track | null {
    let best: Track | null = null, low = Infinity;
    for (const t of lane.outs) {
      const c = this.turnCost(t, leg);
      if (c < low) { low = c; best = t; }
    }
    return best;
  }

  /** how many lanes over (+ right, - left) the nearest one is that the way goes on from; 0: this one, or none */
  over(lane: Track, leg: number): number {
    if (this.turn(lane, leg)) return 0;
    let l = lane.left, r = lane.right;
    for (let n = 1; n < 5 && (l || r); n++) {
      if (l && usable(l) && this.turn(l, leg)) return -n;
      if (r && usable(r) && this.turn(r, leg)) return n;
      l = l?.left ?? null; r = r?.right ?? null;
    }
    return 0;
  }

  private turnCost(t: Track, leg: number) {
    if (!drives(t)) return Infinity;
    const k = this.legAfter(t, leg), c = k < 0 ? undefined : this.cost.get(t.to!);
    return c ? t.len + 8 + (t.scrape ? 150 + t.scrape * 1000 : 0) + this.passed(t, k) + c[k] : Infinity;
  }

  /** the stops that another turn out of the same lane leads to and this one does not */
  private passed(t: Track, leg: number) {
    let cost = 0;
    for (const u of t.from!.outs) {
      if (u === t || u.to === t.to || !drives(u)) continue;
      for (const q of this.stops) {
        if (q.leg !== leg || q.lane !== u.to) continue;
        const n = steps(t.to!, q.lane);
        if (n === null || Math.abs(n) * SHORT > q.s) cost += MISS;
      }
    }
    return cost;
  }

  /** to the end of this lane and on */
  private stay(lane: Track, leg: number, from: number) {
    const own = (lane.len - from) * (lane.bus ? 0.6 : 1);
    if (this.exits.has(lane) && leg === this.streets.length - 1) return own;
    let low = Infinity;
    for (const t of lane.outs) low = Math.min(low, this.turnCost(t, leg));
    return own + low;
  }

  /** The best from s m into a lane; stops with an index below `after` are done. */
  best(lane: Track, s: number, leg: number, after: number, change = CHANGE): Option {
    // the next stop on this stretch, on this lane or one beside it
    for (const q of this.stops) {
      if (q.index < after || q.leg !== leg) continue;
      const n = steps(lane, q.lane);
      if (n === null || q.s < s - 0.5) continue;
      const room = n ? Math.abs(n) * SHORT <= q.s - s : true, haste = Math.abs(n) * change > q.s - s ? HASTE * Math.abs(n) : 0, skip = this.best(lane, s, leg, q.index + 1, change);
      if (!room) return { cost: MISS + skip.cost, to: skip.to, stop: skip.stop };
      const then = this.best(q.lane, q.s, leg, q.index + 1, change).cost + (q.s - s) + Math.abs(n) * MOVE + haste;
      if (then > MISS + skip.cost) return { cost: MISS + skip.cost, to: skip.to, stop: skip.stop };
      return { cost: then, to: n ? (n > 0 ? lane.right : lane.left) : null, stop: q };
    }
    let low = this.stay(lane, leg, s), to: Track | null = null;
    for (const side of ['left', 'right'] as const) {
      let l = lane[side];
      for (let n = 1; l && usable(l) && n * SHORT + 2 <= lane.len - s; n++, l = l[side]) {
        const c = this.stay(l, leg, s) + n * MOVE + (n - 1) * AGAIN + (n * change + 2 > lane.len - s ? HASTE * n : 0);
        if (c < low - 1) { low = c; to = lane[side]; }
      }
    }
    return low < Infinity ? { cost: low, to, stop: null } : NONE;
  }

  /** The way as a list: for the map's line, for buses already under way, and for the tests. */
  walk(): { lane: Track; leg: number; from: number; to: number; stop: Stop | null; turn: Track | null }[] {
    const out: ReturnType<BusPlan['walk']> = [];
    let lane = this.entry, leg = 0, s = 0, done = 0;
    for (let guard = 0; lane && guard < 200; guard++) {
      const o = this.best(lane, s, leg, done);
      if (o.to) { const e = Math.min(lane.len, s + CHANGE, o.stop ? Math.max(s + SHORT, o.stop.s - SHORT) : Infinity); out.push({ lane, leg, from: s, to: e, stop: null, turn: null }); lane = o.to; s = e; continue; }
      if (o.stop) { out.push({ lane, leg, from: s, to: o.stop.s, stop: o.stop, turn: null }); s = o.stop.s; done = o.stop.index + 1; continue; }
      const t = this.exits.has(lane) && leg === this.streets.length - 1 ? null : this.turn(lane, leg);
      out.push({ lane, leg, from: s, to: lane.len, stop: null, turn: t });
      if (!t) break;
      leg = this.legAfter(t, leg); lane = t.to!; s = 0;
    }
    return out;
  }
}

/** lanes a 2.55 m wide bus fits (the narrowest of Fifth Avenue are 2.75 m) */
export const NARROW = 2.7;
const usable = (l: Track) => l.takes >= 3 && l.width >= NARROW;
/** corners down to 5.5 m on the lane's middle: buses go round them on a wider line (`Track.swing`) */
const drives = (t: Track) => (t.takes >= 3 || t.opened) && usable(t.to!) && (t.kind === 'straight' || t.rmin >= 5.5) && t.kind !== 'u';

/** lanes to the right (+) or left (-) from a to b; null: not side by side */
function steps(a: Track, b: Track): number | null {
  if (a === b) return 0;
  let r = a.right, l = a.left;
  for (let n = 1; n < 5 && (r || l); n++) {
    if (r === b) return n;
    if (l === b) return -n;
    r = r?.right ?? null; l = l?.left ?? null;
  }
  return null;
}

/** how far (m, + right) a bus is off the line u m after the start of a turn `len` m long */
export function swingAt(w: Swing, len: number, u: number): number {
  const x = (u + w.lead) / (w.lead + len + w.tail);
  if (x <= 0 || x >= 1) return 0;
  const k = Math.sin((Math.PI / 2) * (x < w.peak ? x / w.peak : (1 - x) / (1 - w.peak)));
  return w.by * k * k;
}

/** A bus at its stop: the odometer reading there, how far it pulls over (m, + right), and over how many metres in and out. */
export interface Bay { at: number; pull: number; ease: number; out: number }
/** pulled over this far (m) a bus is clear of its lane: another one gets past */
export const CLEAR = 2.9;
/** from one bus in a bay to the next, front to front */
export const BEHIND = LENGTH + 1.5;
/** the metres it takes to pull over by `pull` */
export const easing = (pull: number) => Math.max(8, Math.abs(pull) * 9);
/** how far to the right it is at odometer reading `o`: all of it, tail too, is in when the front is there; the front leaves first */
export function bayAt(b: Bay, o: number): number {
  const u = o < b.at ? (o - (b.at - LENGTH - 0.5 - b.ease)) / b.ease : 1 - (o - b.at - 0.8) / b.out;
  if (u <= 0) return 0;
  return u >= 1 ? b.pull : b.pull * u * u * (3 - 2 * u);
}
