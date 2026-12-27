import type { Body, NavData, Signals } from '../types';
import { swingAt } from './busPlan';
import type { BusService, Service } from './buses';
import { footprint } from './pose';
import { buildNetwork, type Conflict, type Junction, type Network, Track } from './tracks';

/**
 * The traffic simulation: vehicles follow lanes and turns (src/npc/cars/tracks.ts) by odometer. No three.js, no DOM,
 * no allocation per step once the pool is warm; the headless tests drive an hour of it in Node.
 *
 * Following and speed. IDM behind the vehicle ahead (looked up through the coming turn into the next lane), blended
 * with a braking envelope toward every point the vehicle must stop at. Each vehicle decides ~10 times a second
 * (staggered) and is integrated every step; a last-resort clamp keeps any step from closing the last 0.4 m.
 *
 * Junctions. The end of a lane is a wall until the vehicle is GRANTED its turn. A grant needs: a light that lets it
 * go (or its turn at a stop sign, or a gap where it must yield), room for its whole length past the junction, and
 * no crossing vehicle it would have to wait for in the middle. Grants are numbered: inside a junction the later one
 * waits before the stretch where its path crosses an earlier one's, so there is always one that can go and no
 * circle of waiting. A left turn on green may creep up to the first path that crosses it and leaves on the change.
 * A lane too short for the vehicle is taken together with the turn after it.
 *
 * Lasting jams can then only come from a ring of full lanes: a driver who waits long for room takes another turn,
 * and (off screen) one who has stood for minutes leaves.
 */
export interface VehicleType {
  id: string; kind: 'car' | 'van' | 'bus' | 'bike';
  length: number; width: number; height: number;
  /** front bumper to front axle, wheelbase; articulated: front bumper to the joint and to the last axle */
  fo: number; wb: number; joint?: number; axle3?: number;
  wheelR: number; weight: number; accel: number; rmin: number;
}

/** speed under which a vehicle counts as standing */
const STOPPED = 0.25;
/** gap kept behind a standing vehicle, and room asked for past a junction */
const GAP = 2.2, ROOM = 2.4, SNUG = 1.8;
const HEADWAY = 1.35, B_COMF = 2.0, B_MAX = 7;
const THINK = 0.1;
/** who has stood at a junction this long (s) is let in by crossing traffic that can stop for them */
const PATIENCE = 40;
/** seconds at the line after which a left turn is let through on the yellow */
const GAPLESS = 8;

export class Car {
  id = 0;
  /** index of this object in the pool: stays with it for good */
  readonly slot: number;
  constructor(slot: number) { this.slot = slot; }
  type!: VehicleType;
  typeIndex = 0;
  /** paint and driver: a stable random 32-bit number */
  look = 0;
  /** a scheduled bus's trip (buses.ts) */
  service: Service | null = null;
  /** distance driven by the front bumper */
  odo = 0;
  v = 0;
  a = 0;
  /** the acceleration being aimed at */
  want = 0;
  factor = 1;
  /** tracks under the vehicle, the front one first, with the odometer reading at each one's start */
  readonly on: Track[] = [];
  readonly on0: number[] = [];
  /** a lane being left sideways, until the vehicle has cleared it */
  ghost: Track | null = null;
  ghost0 = 0;
  /** the next turns; route[0].from is the front lane (or the lane this turn leads to) */
  readonly route: Track[] = [];
  /** how many of them are granted, and when */
  granted = 0;
  seq = 0;
  /** waiting left turn, past the line but not granted */
  creeping = false;
  /** side step from the lane's centre line (m, + right): lane changes decay it with the distance, stops ease it */
  lat = 0;
  latFrom = 0; latOdo = -1; latLen = 1;
  /** odometer at the start of the lane it moves to: what is still behind that is not moved */
  latOn = 0;
  curb = 0;
  leader: Car | null = null;
  leaderGap = Infinity;
  /** nearest point it must not pass (m ahead of the front) */
  wall = Infinity;
  arrived = -1;
  waited = 0;
  /** `waited` when the last grant came, given back when it is revoked */
  waitedFor = 0;
  /** no room only because cars keep driving through the short lane beyond, which has to be empty for a vehicle this long */
  shut = false;
  /** standing for lack of room past the junction */
  noRoom = false;
  still = 0;
  /** what stops it: for the lights and the honk */
  blocker = 0;
  honk = 0;
  honked = 0;
  // ---- lights
  brake = false;
  signal: -1 | 0 | 1 = 0;
  hazard = false;
  // ---- stops
  stopAt = -1;
  stopLane: Track | null = null;
  dwell = 0;
  /** 0 closed .. 1 open */
  doors = 0;
  /** how long the doors were held for people still on their way (s) */
  hold = 0;
  /** the lane whose queue it has left for a bus bay beside it (then it is in the lane's `bayed`, not in its `cars`) */
  bayed: Track | null = null;
  /** ready to drive out of the bay, and waiting for a gap (s) */
  gapFor = 0;
  phase = 0;
  gone = false;
  spawned = 0;
  /** passes courtesy: a crosswalk it already waited at */
  courtesy = -1; courtesyT = 0;
  /** seconds it has stood for people */
  forPeople = 0;

  get front(): Track { return this.on[0]; }
  /** the front bumper's arc length on its track */
  get s() { return this.odo - this.on0[0]; }
  /** the front bumper's arc length on a track the vehicle is on */
  sOn(t: Track) {
    for (let i = 0; i < this.on.length; i++) if (this.on[i] === t) return this.odo - this.on0[i];
    return this.ghost === t ? this.odo - this.ghost0 : -Infinity;
  }
  rearOn(t: Track) { return this.sOn(t) - this.type.length; }
}

export interface SimOptions {
  nav: NavData;
  signals: Signals;
  types: VehicleType[];
  /** built beforehand (networkSteps) */
  net?: Network;
  seed?: number;
  /** is this spot on screen (a vehicle must not appear or vanish there)? default: never */
  visible?: (x: number, y: number) => boolean;
  /** people and players near a point (fills out, returns the count) */
  /** z: height of the road there (NaN: unknown) */
  bodies?: (x: number, y: number, r: number, out: Body[], z: number) => number;
  /** too far away for its driving to be judged: decides half as often */
  far?: (c: Car) => boolean;
  /** only vehicles this close to the focus look out for people */
  focus?: () => { x: number; y: number };
}

export class Traffic {
  readonly net: Network;
  readonly cars: Car[] = [];
  private readonly free: Car[] = [];
  /** the scheduled buses, if they run: then no others do, and they are not counted in `target` */
  buses: BusService | null = null;
  /** vehicles wanted on the map */
  target = 0;
  time = 0;
  /** people are looked for within this of the focus (m) */
  awareness = 110;
  readonly counts = { spawned: 0, left: 0, clamps: 0, grants: 0, stuck: 0, changes: 0, served: 0, honks: 0, dropped: 0 };
  /** vehicles ever built (slots) */
  made = 0;
  private seqNo = 1;
  private ids = 1;
  private tick = 0;
  private spawnWait = 0;
  /** share of the traffic standing for long (smoothed) */
  queued = 0;
  private rng: number;
  readonly types: VehicleType[];
  private readonly entryWeight: number[] = [];
  private readonly out: Body[] = Array.from({ length: 48 }, () => ({ x: 0, y: 0, vx: 0, vy: 0, radius: 0.3 }));
  private readonly p = new Float64Array(4);
  private readonly ways = new Map<VehicleType, Set<Track>>();
  private readonly walkAt = new Float64Array(8);
  private readonly box = new Float64Array(12);
  private readonly beside = new Int32Array(24);
  private readonly deep = new Float64Array(24);
  private readonly turnByLane: Track[] = [];

  private readonly o: SimOptions;
  /** seconds between two decisions of the vehicle that is deciding */
  beat = THINK;

  constructor(o: SimOptions) {
    this.o = o;
    this.net = o.net ?? buildNetwork(o.nav);
    this.types = o.types;
    this.rng = (o.seed ?? 1) >>> 0 || 1;
    for (const e of this.net.entries) this.entryWeight.push(e.speed * e.speed * (e.bus ? 0.12 : 1));
  }

  rand() {
    // xorshift32
    let x = this.rng;
    x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
    this.rng = x >>> 0;
    return this.rng / 4294967296;
  }

  // ---------------------------------------------------------------- coming and going

  private pickType(lane: Track): number {
    let sum = 0;
    const fits = (t: VehicleType) => !(this.buses && t.kind === 'bus') && this.goes(t, lane) && (!lane.bus || t.kind === 'bus') && t.width + 0.35 <= lane.width && (t.kind !== 'bus' || (lane.speed > 9.5 && lane.width >= 2.85)) && (t.id !== 'boxtruck' || lane.width >= 2.9);
    for (const t of this.types) if (fits(t)) sum += t.weight;
    if (!sum) return -1;
    let r = this.rand() * sum;
    for (let i = 0; i < this.types.length; i++) { if (!fits(this.types[i])) continue; r -= this.types[i].weight; if (r <= 0) return i; }
    return -1;
  }

  /** may this vehicle drive this turn and the lane after it, and get on from there? */
  private fits(type: VehicleType, turn: Track) { return this.suits(type, turn) && this.goes(type, turn.to!); }

  private suits(type: VehicleType, turn: Track) {
    const to = turn.to!;
    return to.alive && turn.takes >= sizeOf(type) && (type.kind === 'bus' || !(turn.bus || to.bus)) && type.width + 0.3 <= to.width && (turn.rmin >= type.rmin * 0.8 || turn.kind === 'straight') && (type.kind !== 'bus' || (to.speed > 8 && to.width >= 2.85));
  }

  /** the lanes from which a vehicle of this type always finds a way on that suits it */
  private goes(type: VehicleType, lane: Track): boolean {
    let ways = this.ways.get(type);
    if (!ways) {
      this.ways.set(type, (ways = new Set(this.net.lanes.filter((l) => l.alive && l.takes >= sizeOf(type)))));
      for (let changed = true; changed;) {
        changed = false;
        for (const l of ways) if (!(l.edgeOut && !l.outs.length) && !l.outs.some((t) => ways!.has(t.to!) && this.suits(type, t))) { ways.delete(l); changed = true; }
      }
    }
    return ways.has(lane);
  }

  make(typeIndex: number, lane: Track, s: number, v: number, service: Service | null = null): Car {
    const c = this.free.pop() ?? new Car(this.made++);
    c.id = this.ids++;
    c.type = this.types[typeIndex]; c.typeIndex = typeIndex;
    c.look = service ? service.trip.seed : (this.rand() * 4294967296) >>> 0;
    c.service = service;
    c.odo = s; c.v = v; c.a = c.want = 0;
    c.factor = 0.9 + this.rand() * 0.2;
    c.on.length = c.on0.length = 0;
    c.on.push(lane); c.on0.push(0);
    c.ghost = null; c.route.length = 0; c.granted = 0; c.creeping = false;
    c.lat = c.latFrom = 0; c.latOdo = -1; c.curb = 0;
    c.leader = null; c.leaderGap = c.wall = Infinity;
    c.arrived = -1; c.waited = c.waitedFor = c.still = c.blocker = c.honk = c.honked = 0; c.noRoom = c.shut = false;
    c.brake = c.hazard = false; c.signal = 0;
    c.bayed = null; c.gapFor = 0;
    c.stopAt = -1; c.stopLane = null; c.dwell = c.doors = 0; c.phase = Math.floor(this.rand() * 97); c.gone = false; c.spawned = this.time; c.courtesy = -1; c.courtesyT = 0; c.forPeople = 0;
    // its place in the lane's order
    let i = 0;
    while (i < lane.cars.length && lane.cars[i].sOn(lane) > s) i++;
    lane.cars.splice(i, 0, c);
    this.cars.push(c);
    this.counts.spawned++;
    this.plan(c);
    this.enterLane(c, lane);
    return c;
  }

  /** a vehicle drives in over the map's edge */
  private spawnAtEdge(): boolean {
    const E = this.net.entries;
    if (!E.length) return false;
    let sum = 0;
    for (const w of this.entryWeight) sum += w;
    let r = this.rand() * sum, k = 0;
    while (k < E.length - 1 && (r -= this.entryWeight[k]) > 0) k++;
    const lane = E[k];
    if (lane.innerIn && (!this.o.visible || this.seen(lane, 0))) return false;
    const last = lane.cars[lane.cars.length - 1] as Car | undefined;
    const ti = this.pickType(lane);
    if (ti < 0) return false;
    const v = lane.limit(0) * 0.85;
    if (last) {
      const gap = last.rearOn(lane);
      if (gap < GAP + v * HEADWAY + Math.max(0, (v * v - last.v * last.v) / (2 * B_COMF))) return false;
    }
    this.make(ti, lane, 0, v);
    return true;
  }

  /** a vehicle appears in the middle of a lane nobody can see */
  private spawnInside(first: boolean): boolean {
    const L = this.net.lanes;
    for (let k = 0; k < 6; k++) {
      const lane = L[Math.floor(this.rand() * L.length)];
      if (!lane.alive || this.rand() * 130 > lane.len || this.rand() * 16 > lane.speed) continue;
      const ti = this.pickType(lane);
      if (ti < 0) continue;
      const len = this.types[ti].length;
      if (lane.len < len + 26) continue;
      const s = len + 4 + this.rand() * (lane.len - len - 24);
      lane.at(s - len / 2, this.p);
      if (!first && this.o.visible?.(this.p[0], this.p[1])) continue;
      if (!this.clear(lane, s, len)) continue;
      this.make(ti, lane, s, lane.limit(s) * 0.7);
      return true;
    }
    return false;
  }

  /** room for a vehicle `len` m long to appear with its front at s? */
  clear(lane: Track, s: number, len: number): boolean {
    const v = lane.limit(s) * 0.7;
    for (const c of lane.cars as Car[]) {
      const f = c.sOn(lane), b = f - c.type.length;
      if (b < s + 5 + v * 1.6 && f > s - len - 5 - c.v * 1.8) return false;
    }
    return true;
  }
  /** would something that appears there be seen? */
  shows(x: number, y: number) { return this.o.visible?.(x, y) ?? false; }

  /** Fill the map to `target` at once (the start; `anywhere` ignores what is on screen). */
  fill(anywhere: boolean) {
    for (let k = 0; k < this.target * 12 && this.cars.length < this.target; k++) this.spawnInside(anywhere);
  }

  /** Take those `which` says off the map now. */
  removeAll(which: (c: Car) => boolean) {
    for (let i = this.cars.length - 1; i >= 0; i--) if (which(this.cars[i])) this.remove(i);
  }

  private remove(i: number) {
    const c = this.cars[i];
    c.gone = true;
    for (const t of c.on) drop(t.cars, c);
    if (c.bayed) { drop(c.bayed.bayed, c); c.bayed = null; }
    if (c.ghost) drop(c.ghost.cars, c);
    for (let k = 0; k < c.granted; k++) drop(c.route[k].holders, c);
    for (const t of c.on) if (!t.isLane) drop(t.holders, c);
    this.cars[i] = this.cars[this.cars.length - 1];
    this.cars.pop();
    this.free.push(c);
    this.counts.left++;
  }

  // ---------------------------------------------------------------- routes

  /** keep three turns planned ahead (none past a lane that leaves the map) */
  private plan(c: Car) {
    let lane = c.route.length ? c.route[c.route.length - 1].to! : c.front.isLane ? c.front : c.front.to!;
    while (c.route.length < 3 && !(lane.edgeOut && !lane.outs.length)) {
      const t = this.choose(c, lane, null);
      if (!t) break;
      c.route.push(t);
      lane = t.to!;
    }
  }

  private choose(c: Car, lane: Track, not: Track | null): Track | null {
    if (c.service) return this.buses!.choose(c, lane);
    let sum = 0;
    const w = (t: Track) => {
      if (t === not || !this.fits(c.type, t)) return 0;
      const k = t.rank === 3 ? 7 : t.rank === 0 ? 0.02 : 1.7;
      const to = t.to!;
      // busier streets draw more traffic; buses keep to them
      const main = Math.pow(to.speed / 11, c.type.kind === 'bus' ? 8 : 2);
      return k * main * (turnBus(t) ? 6 : 1) * (to.cars.length * 7 > to.len ? 0.25 : 1) * (to.innerOut ? 0.15 : 1);
    };
    for (const t of lane.outs) sum += w(t);
    if (sum > 0) {
      let r = this.rand() * sum;
      for (const t of lane.outs) { r -= w(t); if (r <= 0) return t; }
    }
    // nothing suits it: any way that goes on
    let best: Track | null = null;
    for (const t of lane.outs) if (t !== not && t.to!.alive && (c.type.kind === 'bus' || !turnBus(t)) && (!best || t.rmin * t.to!.width > best.rmin * best.to!.width)) best = t;
    return best;
  }

  /** what the vehicle means to do on the lane it has just entered */
  private enterLane(c: Car, lane: Track) {
    c.arrived = -1; c.waited = c.waitedFor = 0; c.noRoom = c.shut = false; c.courtesy = -1;
    c.stopAt = -1; c.stopLane = null;
    const s = c.odo - c.on0[0];
    if (c.service) this.buses!.enterLane(this, c, lane);
    else if (c.type.kind === 'bus') {
      for (const a of lane.stops) if (a > s + 18 && a < lane.len - 1) { c.stopAt = a; c.stopLane = lane; c.dwell = 9 + this.rand() * 13; c.hold = 0; break; }
    } else if (c.type.kind === 'van' && lane.left && !lane.right && lane.len > 75 && !c.hazard && this.rand() < 0.16) {
      c.stopAt = Math.max(s + 30, 28) + this.rand() * Math.max(0, lane.len - 60 - Math.max(s + 30, 28));
      if (c.stopAt > lane.len - 28) c.stopAt = -1;
      else { c.stopLane = lane; c.dwell = 25 + this.rand() * 45; }
    }
  }

  // ---------------------------------------------------------------- the vehicle ahead

  private lead(c: Car, l: Car, gap: number) {
    if (l === c) return;
    // long bodies cut and swing where ways meet
    if ((c.type.kind === 'bus' || l.type.kind === 'bus') && l.on[l.on.length - 1] !== c.front) gap -= 3;
    // the one that limits the most: distance first, then speed
    const need = gap - Math.max(0, (c.v * c.v - l.v * l.v) / (2 * B_COMF));
    const cur = c.leader ? c.leaderGap - Math.max(0, (c.v * c.v - c.leader.v * c.leader.v) / (2 * B_COMF)) : Infinity;
    if (need < cur) { c.leader = l; c.leaderGap = gap; }
  }

  private follow(c: Car) {
    c.leader = null; c.leaderGap = Infinity;
    const t = c.front, s = c.s;
    if (c.service && c.stopLane === t) for (const l of t.bayed as Car[]) if (l !== c && l.sOn(t) > s) this.lead(c, l, l.rearOn(t) - s);
    if (c.bayed) {
      // one that pulled out and stands at the light still has its tail in the bay
      for (const o of t.cars as Car[]) if (o.service && o.sOn(t) > s && this.buses!.bay(o, o.odo - o.type.length) > 0.3) this.lead(c, o, o.rearOn(t) - s);
      return;
    }
    const i = t.cars.indexOf(c);
    if (i > 0) { const l = t.cars[i - 1] as Car; this.lead(c, l, l.rearOn(t) - s); }
    for (const b of t.siblings) for (const l of b.t.cars as Car[]) {
      const r = l.rearOn(b.t);
      if (r < b.s && l.sOn(b.t) > s) this.lead(c, l, r - s);
    }
    if (t.asked && this.time < t.askedTill && t.asked !== c && !t.asked.gone) {
      const b = t.asked as Car, r = (b.s - b.type.length) * (t.len / b.front.len) - 3;
      if (b.front.isLane && r > s) this.lead(c, b, r - s);
    }
    if (c.ghost) {
      const g = c.ghost, gs = c.odo - c.ghost0, k = g.cars.indexOf(c);
      if (k > 0) { const l = g.cars[k - 1] as Car; this.lead(c, l, l.rearOn(g) - gs); }
    }
    let d = t.len - s;
    const far = 25 + c.v * 5;
    let k = t.isLane ? 0 : -1; // on a turn: its lane comes first
    let lane: Track | null = t.isLane ? null : t.to;
    while (d < far && (i <= 0 || d < c.leaderGap)) {
      if (lane) {
        const l = lane.cars[lane.cars.length - 1] as Car | undefined;
        if (l) { this.lead(c, l, d + l.rearOn(lane)); return; }
        d += lane.len;
      }
      const u = c.route[++k - (t.isLane ? 1 : 0)];
      if (!u) return;
      const l = u.cars[u.cars.length - 1] as Car | undefined;
      if (l) this.lead(c, l, d + l.rearOn(u));
      for (const b of u.siblings) for (const m of b.t.cars as Car[]) {
        const r = m.rearOn(b.t);
        if (r < b.s) this.lead(c, m, d + r);
      }
      if (l) return;
      d += u.len;
      lane = u.to;
    }
  }

  // ---------------------------------------------------------------- junctions

  /** free length at the start of a lane, less what vehicles already granted will take */
  private room(lane: Track, c: Car): number {
    if (lane.edgeOut && !lane.outs.length) return Infinity;
    const last = lane.cars[lane.cars.length - 1] as Car | undefined;
    let free = last && last !== c ? last.rearOn(lane) + Math.min(6, last.v * 0.8) : lane.len;
    for (const t of lane.ins) for (const h of t.holders as Car[]) {
      if (h === c || h.sOn(lane) > -1e8) continue;
      free -= h.type.length + ROOM;
    }
    return free;
  }

  /** seconds until a holder has cleared the end `b1` of its overlap (0: it has) */
  private clearIn(h: Car, u: Track, b1: number, big: boolean): number {
    const on = h.sOn(u);
    let front: number;
    if (on > -1e8) front = on;
    else {
      // passed it already, or still before it
      const k = h.route.indexOf(u);
      if (k < 0) return 0;
      front = this.distanceTo(h, k) * -1;
    }
    const left = b1 + (h.type.joint ? 6 : big || h.type.kind === 'bus' ? 3.2 : 0.8) - (front - h.type.length);
    if (left <= 0) return 0;
    return left / Math.max(h.v, 1.2);
  }

  /** from the front bumper to the start of route[k] */
  private distanceTo(c: Car, k: number) {
    let d = c.front.len - c.s;
    if (!c.front.isLane) d += c.front.to!.len;
    for (let i = 0; i < k; i++) d += c.route[i].len + c.route[i].to!.len;
    return d;
  }

  private canStop(c: Car, d: number, b: number) { return d > (c.v * c.v) / (2 * b); }

  /**
   * May c drive turn u (its route[k]), d m ahead (negative: already creeping on it)? Checks only; commit() takes it.
   * Returns 0 yes, 1 the light / sign says no, 2 a crossing or priority vehicle, 3 no room.
   */
  private allowed(c: Car, u: Track, d: number, k: number): number {
    const from = u.from!, j = this.net.junctions.get(u.junction);
    const control = j?.control ?? 'none';
    const inside = d < 0;
    if (control === 'signal' && !inside && (k === 0 || from.len >= 14)) {
      const light = this.o.signals.lane(from.id, this.time);
      if (light === 'red') return 1;
      // (a left turn that found no gap all through the green goes as the oncoming cars stop)
      if (light === 'yellow' && this.canStop(c, d, 2.6) && !(k === 0 && u.kind === 'left' && c.waited > GAPLESS && d < 1.5 && this.o.signals.lane(from.id, this.time + 1.5) !== 'red')) return 1;
      // let into two junctions at once, there is no stopping between them: the second light must still be on by then
      if (k > 0 && this.o.signals.lane(from.id, this.time + d / Math.max(6, c.v)) === 'red') return 1;
    }
    if (from.sign === 'stop' && k === 0 && !inside) {
      if (c.arrived < 0 || this.time - c.arrived < 0.9) return 1;
      // first come, first served among the ones standing at the junction with crossing ways
      for (const l of j!.lanes) {
        if (l === from) continue;
        const h = headOf(l);
        if (!h || h === c || h.arrived < 0 || h.arrived >= c.arrived || h.noRoom || h.granted || !h.route.length) continue;
        if (crosses(u, h.route[0])) return 2;
      }
    }
    // never behind a left turn still waiting on it: that one may be waiting for somebody who would then wait for us
    for (const h of u.cars as Car[]) if (h !== c && h.creeping) return 2;
    // vehicles already let in: go only when they will be out of the way on arrival
    const reach = Math.max(c.v, 3.2);
    for (const x of u.conflicts) {
      const at = Math.max(0, d + x.a0);
      for (const h of x.other.holders as Car[]) {
        if (h === c || apart(x, c, h, c.waited > 25)) continue;
        const t = this.clearIn(h, x.other, x.b1, c.type.kind === 'bus');
        if (t > 0 && (t > at / reach - 0.2 || h.v < 1)) return 2;
      }
      for (const h of x.other.cars as Car[]) {
        if (x.wide && h !== c && onWide(x, c, h)) return 2;
        // a waiting left turn whose light has gone: let it out first
        if (!x.long && h !== c && h.creeping && !c.creeping && h.front === x.other && this.o.signals.lane(x.other.from!.id, this.time) !== 'green') return 2;
      }
    }
    // someone has waited there for a gap that never comes (a left turn against a full road): let them go first. The longer
    // wait counts, so no two ever hold back for each other
    if (!inside && this.canStop(c, d, 2)) for (const x of u.conflicts) {
      const L = x.other.from!;
      if (x.wide === x.other && !c.service) { // a bus that needs both lanes for its corner is let out first
        const b = headOf(L);
        if (b?.service && b.waited > 3 && b.route[0] === x.other && !b.noRoom && !b.stopLane && this.o.signals.lane(L.id, this.time) !== 'red') return 2;
      }
      const h = x.long ? undefined : headOf(L);
      if (h && h !== c && h.waited > PATIENCE && h.waited > c.waited && h.route[0] === x.other && (!h.noRoom || h.shut) && !h.granted && !h.stopLane &&
        (control !== 'signal' || this.o.signals.lane(L.id, this.time) === 'green')) return 2;
    }
    // vehicles on their way that go first
    const impatient = c.waited > 20 ? 0.5 : 1;
    for (const x of u.conflicts) {
      const w = x.other, L = w.from!;
      if (x.long || !x.yields || (L.sign === 'stop' && from.sign === 'stop')) continue;
      if (control === 'signal' && this.o.signals.lane(L.id, this.time) === 'red') continue;
      const clear = (Math.max(0, d) + x.a1 + c.type.length) / Math.max(3.4, (c.v + 5.5) / 2) + (c.v < 1 ? 1 : 0);
      let seen = 0;
      for (let i = 0; i < L.cars.length && seen < 3; i++) {
        const h = L.cars[i] as Car;
        if (h.front !== L) continue;
        if (h.route[0] !== w) { if (!h.granted && h.v < 1 && L.len - h.s < 40) break; continue; } // the queue behind it is going nowhere
        seen++;
        if (h.granted) continue; // counted among the holders
        if (h.v < 1 && ((h.noRoom && !(h.shut && h.waited > PATIENCE)) || (h.waited > 5 && c.waited > h.waited))) continue; // it can't go itself: the longer wait goes first
        const dist = L.len - h.s;
        if (c.waited > PATIENCE && c.waited > h.waited && this.canStop(h, dist, 2)) continue; // they let us in
        if (control === 'signal' && this.o.signals.lane(L.id, this.time) === 'yellow' && this.canStop(h, dist, 2.6)) continue;
        const eta = (dist + x.b0) / Math.max(h.v, 4);
        if (eta < (clear + 0.6) * impatient) return 2;
      }
    }
    return 0;
  }

  /** ask for the next ungranted turn; true when it (and what must be taken with it) is granted */
  private request(c: Car, d: number): boolean {
    c.noRoom = c.shut = false;
    const list = this.turnByLane;
    list.length = 0;
    let at = d;
    const need = c.type.length + ROOM;
    for (let k = 0; ; k++) {
      const u = c.route[c.granted + k];
      if (!u) break;
      const r = this.allowed(c, u, at, k);
      if (r) { c.blocker = r === 1 ? 1 : 2; return false; }
      const to = u.to!;
      list.push(u);
      let room = this.room(to, c);
      // a crosswalk on the way out is kept free: count on nobody ahead moving up
      if (u.walks.length && to.cars.length) { const l = to.cars[to.cars.length - 1] as Car; if (l !== c) room -= Math.min(6, l.v * 0.8) + 1; }
      if (to.len >= need) {
        if (room < need) { c.noRoom = true; c.shut = to.len < need + 8 && to.cars.length > 0 && (to.cars[to.cars.length - 1] as Car).v > 1; c.blocker = 2; return false; }
        break;
      }
      if (to.edgeOut && !to.outs.length) break;
      // it just fits, with nobody else on it: it may stand there (a bus on the short links between two junctions)
      if (to.len >= c.type.length + SNUG && room >= to.len - 0.1) break;
      // shorter than the vehicle: only right through, and only when it is empty
      if (room < to.len - 0.5) { c.noRoom = c.shut = true; c.blocker = 2; return false; }
      at += u.len + to.len;
      if (k >= 3) break;
    }
    if (!list.length) return false;
    if (!c.granted) c.seq = this.seqNo++;
    for (const u of list) { u.holders.push(c); c.granted++; }
    c.creeping = false;
    c.waitedFor = c.waited;
    c.waited = 0;
    this.counts.grants++;
    return true;
  }

  private revoke(c: Car) {
    c.waited = Math.max(c.waited, c.waitedFor); // they still stand there: their turn is not lost with the light
    while (c.granted > 0) drop(c.route[--c.granted].holders, c);
  }

  /** the nearest wall inside a granted turn: an earlier vehicle's path that is not clear yet */
  private crossing(c: Car, u: Track, d: number): number {
    let wall = Infinity;
    for (const x of u.conflicts) {
      const at = d + x.a0;
      if (at < -1.5) continue;
      for (const h of x.other.holders as Car[]) {
        if (h === c || h.seq > c.seq || apart(x, c, h, false)) continue;
        if (this.clearIn(h, x.other, x.b1, c.type.kind === 'bus') > 0) wall = Math.min(wall, Math.max(0, at - (h.type.kind === 'bus' || c.type.kind === 'bus' ? 2.2 : 0.7)));
      }
    }
    return wall;
  }

  // ---------------------------------------------------------------- people in the way

  /** distance to the first person or player in (or walking into) the vehicle's way */
  private people(c: Car): number {
    const f = this.o.focus?.();
    if (!f || !this.o.bodies) return Infinity;
    if (this.o.far?.(c)) return Infinity;
    const t = c.front, p = this.p;
    t.at(c.s, p);
    const x0 = p[0], y0 = p[1];
    if (Math.abs(x0 - f.x) > this.awareness || Math.abs(y0 - f.y) > this.awareness) return Infinity;
    const look = Math.min(32, 6 + c.v * 0.8 + (c.v * c.v) / (2 * B_COMF)) + Math.max(0, c.type.length - 5);
    const n = this.o.bodies(x0 + p[2] * look * 0.5, y0 + p[3] * look * 0.5, look * 0.5 + 5, this.out, t.z ? t.height(c.s, 0) : NaN);
    let best = Infinity;
    if (n) {
      const half = c.type.width / 2 + 0.3; // beside it there is room to walk past
      for (let d = 0.2; d < look && d < best; d += 1.1) {
        this.ahead(c, d);
        const eta = Math.min(2.2, d / Math.max(c.v, 1.5));
        for (let i = 0; i < n; i++) {
          const b = this.out[i];
          for (let k = 0; k < 2; k++) {
            const bx = b.x + b.vx * eta * k - p[0], by = b.y + b.vy * eta * k - p[1];
            const across = Math.abs(bx * p[3] - by * p[2]), along = bx * p[2] + by * p[3];
            if (across < (b.yields ? half - 0.15 : k ? half + 0.25 : half) && Math.abs(along) < 0.7 + b.radius) { best = d; break; }
          }
        }
      }
    }
    // somebody on a crosswalk ahead, in the way or coming to it: wait in front of it, and not with the tail over an earlier one
    if (n) {
      const L0 = c.type.length + 4, W = this.walkAt;
      let q: Track | null | undefined = t, at = -c.s, k = 0, m = 0, stop = Infinity;
      while (q && at < look && stop === Infinity) {
        for (const w of q.walks) {
          const d = at + w.s - 2.3;
          if (d < -0.8 || d > look) continue;
          if (m < W.length) W[m++] = d;
          if (d > best - 1.6 + L0) break;
          const lx = w.bx - w.ax, ly = w.by - w.ay, L = Math.hypot(lx, ly) || 1, ux = lx / L, uy = ly / L;
          q.at(w.s, p);
          const mine = (p[0] - w.ax) * ux + (p[1] - w.ay) * uy, reach = c.type.width / 2 + 0.7;
          let taken = d > best - 1.6; // stopped behind something past it already
          for (let i = 0; i < n && !taken; i++) {
            const b = this.out[i];
            if (b.yields) continue;
            const dx = b.x - w.ax, dy = b.y - w.ay, a = dx * ux + dy * uy;
            if (a < -0.2 || a > L + 0.2 || Math.abs(dx * uy - dy * ux) > 2) continue;
            const off = a - mine, v = b.vx * ux + b.vy * uy;
            taken = Math.abs(off) < reach + b.radius || (off * v < 0 && Math.abs(off) - reach < Math.abs(v) * 3.5);
          }
          if (taken) { stop = Math.min(d, best - 1.6); break; }
        }
        at += q.len;
        q = q.isLane ? c.route[k++] : q.to;
      }
      // nor in a queue: behind a slow one, wait before a crosswalk the tail would not clear
      const l = c.leader, slow = l && (l.v < 2 || (l.v < 5 && l.a < -0.3)) ? c.leaderGap - 1.6 + (l.v * l.v) / 5 : Infinity, person = stop;
      if (slow < look) stop = Math.min(stop, slow);
      if (stop < Infinity) {
        for (let i = m - 1; i >= 0; i--) if (W[i] < stop && stop - W[i] < L0 && this.canStop(c, Math.max(0.1, W[i]), 3.4)) stop = W[i];
        if ((stop < slow || person <= slow) && this.canStop(c, Math.max(0.1, stop), 3.4)) best = Math.min(best, Math.max(0, stop) + 1.6);
      }
    }
    // someone waiting at the kerb of a crosswalk without lights: let them go first, once
    const j = t.isLane && t.outs.length ? this.net.junctions.get(t.outs[0].junction) : undefined;
    if (n && j?.control !== 'signal') {
      for (const w of t.walks) {
        const d = w.s - 2.2 - c.s;
        if (d < 0 || d > look || w.edge === c.courtesy || !this.canStop(c, d, 2.4)) continue;
        let waiting = false;
        for (let i = 0; i < n && !waiting; i++) {
          const b = this.out[i];
          if (b.yields || b.vx * b.vx + b.vy * b.vy > 0.3) continue;
          waiting = (b.x - w.ax) ** 2 + (b.y - w.ay) ** 2 < 2 || (b.x - w.bx) ** 2 + (b.y - w.by) ** 2 < 2;
        }
        if (!waiting) continue;
        if (c.v < STOPPED) c.courtesyT += this.beat;
        if (c.courtesyT > 5) { c.courtesy = w.edge; c.courtesyT = 0; continue; }
        best = Math.min(best, d + 1);
      }
    }
    if (!t.isLane || c.on.length > 1) best = Math.min(best, this.swept(c, best)); // last: it asks for its own list
    return best - 1.6;
  }

  /** in a bend the rear cuts the corner: how far the body can go before its side reaches somebody */
  private swept(c: Car, best: number): number {
    const box = this.box, far = Math.min(best, 1.2 + (c.v * c.v) / (2 * B_COMF) + c.v * this.beat), R = c.type.length + 3 + far, p = this.p;
    this.pathPoint(c, c.type.length / 2, p);
    const n = this.o.bodies!(p[0], p[1], R - c.type.length / 2, this.out, c.front.z ? this.heightAt(c, c.type.length / 2) : NaN);
    const m = Math.min(n, this.beside.length);
    for (let i = 0; i < m; i++) { this.beside[i] = i; this.deep[i] = 0; }
    if (!m) return Infinity;
    for (let d = 0; d <= far; d += 0.6) {
      const k = footprint(this, c, box, 0, d);
      for (let j = 0; j < m; j++) {
        const i = this.beside[j];
        if (i < 0) continue;
        const b = this.out[i];
        for (let q = 0; q < k; q++) {
          const o = q * 6, dx = b.x - box[o], dy = b.y - box[o + 1];
          const in1 = box[o + 4] + 0.15 - Math.abs(dx * box[o + 2] + dy * box[o + 3]), in2 = box[o + 5] + (b.yields ? 0.2 : 0.25) - Math.abs(dx * box[o + 3] - dy * box[o + 2]);
          if (in1 < 0 || in2 < 0) continue;
          const deep = Math.min(in1, in2);
          if (d === 0) this.deep[j] = deep; // brushing already: go on only if that leads away
          else if (deep > this.deep[j] + 0.01) return Math.max(0, d - 0.6) + 1.6;
          else this.beside[j] = -1;
          break;
        }
      }
    }
    return Infinity;
  }

  /** close enough to the camera for the people around it to be there */
  private near(c: Car): boolean {
    const f = this.o.focus?.();
    if (!f || !this.o.bodies) return false;
    this.pathPoint(c, c.type.length * 0.45, this.p);
    return Math.abs(this.p[0] - f.x) < this.awareness && Math.abs(this.p[1] - f.y) < this.awareness;
  }

  /** is somebody still walking to the open doors (or just out of them)? */
  private boarding(c: Car): boolean {
    const p = this.p, t = c.front, L = c.type.length;
    this.pathPoint(c, L * 0.45, p);
    const n = this.o.bodies!(p[0], p[1], L * 0.5 + 6, this.out, t.z ? t.height(c.s, 0) : NaN), half = c.type.width / 2;
    for (let i = 0; i < n; i++) {
      const b = this.out[i], dx = b.x - p[0], dy = b.y - p[1], side = dx * p[3] - dy * p[2], along = dx * p[2] + dy * p[3];
      if (Math.abs(along) > L * 0.5 + 2 || side > half + 5) continue;
      // in the doorway, on the way to it, or on the kerb side and coming closer
      if (b.boards || Math.abs(side) < half + 0.35 || (side > 0 && b.vx * p[3] - b.vy * p[2] < -0.35)) return true;
    }
    return false;
  }

  /** the lane point d m ahead of the front bumper, along the route, into this.p */
  private ahead(c: Car, d: number) {
    let t = c.front, s = c.s + d, k = 0;
    while (s > t.len) {
      const nx: Track | null | undefined = t.isLane ? c.route[k++] : t.to;
      if (!nx) break;
      s -= t.len; t = nx;
    }
    t.at(s, this.p);
    const lat = c.lat + (c.service && this.buses ? this.buses.bay(c, c.odo + d) : 0);
    if (lat) { this.p[0] += this.p[3] * lat; this.p[1] -= this.p[2] * lat; }
  }

  // ---------------------------------------------------------------- lane changes

  private maybeChange(c: Car) {
    const lane = c.front;
    if (c.ghost || c.granted || c.hazard || c.latOdo >= 0 || c.type.kind === 'bus' || !lane.isLane || c.stopLane || c.on.length > 1) return;
    const s = c.s;
    if (c.v < 3 || s < c.type.length + 3 || lane.len - s < 32 + c.v * 1.5) return;
    const l = c.leader;
    if (!l || c.leaderGap > 14 + c.v * 3.2 || l.v > c.front.speed * c.factor * 0.72) return;
    // enough road left to be out of the way before reaching the one ahead
    const need = 15 + c.v * 0.9;
    if (c.leaderGap + (l.v / Math.max(c.v, 1)) * need < need) return;
    for (const to of [lane.left, lane.right]) {
      if (!to || to.bus || to.width < c.type.width + 0.35) continue;
      if (this.moveOver(c, to, need, c.leaderGap + 12)) return;
    }
  }

  /** change to the lane beside this one over the next `need` m, if there is a gap (and nobody ahead there within `free` m) */
  moveOver(c: Car, to: Track, need: number, free = 0, gap = 5): boolean {
    if (c.ghost || c.latOdo >= 0) return false;
    const lane = c.front, s = c.s;
    {
      const s2 = s * (to.len / lane.len);
      let ok = true, k = 0, ahead = Infinity;
      for (let i = 0; i < to.cars.length; i++) {
        const o = to.cars[i] as Car, f = o.sOn(to), b = f - o.type.length;
        if (f > s2) k = i + 1;
        if (b > s2) { ahead = Math.min(ahead, b - s2); if (b - s2 < gap + Math.max(0, (c.v * c.v - o.v * o.v) / (2 * B_COMF)) + c.v * 0.5) ok = false; }
        else if (f > s2 - c.type.length) ok = false;
        else if (s2 - c.type.length - f < 4 + Math.max(0, (o.v * o.v - c.v * c.v) / (2 * B_COMF)) + o.v * 0.7) ok = false;
      }
      if (!ok || ahead < free) return false;
      this.revoke(c);
      // sideways distance between the two centre lines here
      const p = this.p;
      lane.at(s, p);
      const x = p[0], y = p[1];
      to.at(s2, p);
      const off = (x - p[0]) * p[3] - (y - p[1]) * p[2];
      if (Math.abs(off) > 4.8) return false;
      c.ghost = lane; c.ghost0 = c.on0[0];
      c.on[0] = to; c.on0[0] = c.odo - s2;
      to.cars.splice(k, 0, c);
      c.latFrom = c.lat = off; c.latOdo = c.odo; c.latLen = need; c.latOn = c.on0[0];
      c.route.length = 0;
      this.plan(c);
      this.enterLane(c, to);
      this.counts.changes++;
      return true;
    }
  }

  /** out of a bus bay: back into the lane's queue, if nobody is beside it and those behind can brake without haste */
  private merge(c: Car): boolean {
    const t = c.front, s = c.s, tail = s - c.type.length;
    let k = 0, ok = true;
    // (one that stands before it in the bay goes first)
    for (const o of t.bayed as Car[]) if (o !== c && o.sOn(t) > s && o.rearOn(t) - s < 25) ok = false;
    for (let i = 0; i < t.cars.length; i++) {
      const o = t.cars[i] as Car, f = o.sOn(t);
      if (f > s) k = i + 1;
      if (f - o.type.length > s ? f - o.type.length - s < 2 : f > tail || tail - f < 3 + o.v * 1.2 + (o.v * o.v) / (2 * B_COMF)) ok = false;
    }
    for (const u of t.ins) for (const o of u.cars as Car[]) if (o.front === u && tail + u.len - o.sOn(u) < 3 + o.v * 1.2 + (o.v * o.v) / (2 * B_COMF)) ok = false;
    if (!ok) {
      // after a while somebody lets it out
      if ((c.gapFor += this.beat) > 3) { t.asked = c; t.askedTill = this.time + 1; }
      return false;
    }
    drop(t.bayed, c); c.bayed = null;
    t.cars.splice(k, 0, c);
    return true;
  }

  // ---------------------------------------------------------------- deciding

  private think(c: Car) {
    const t = c.front, s = c.s;
    c.blocker = 0;
    this.plan(c);
    this.follow(c);
    // where the front must stop, nearest first
    let wall = Infinity;
    const toEnd = t.len - s;

    // its stop: a bus stop, or a delivery
    if (c.stopLane) {
      if (c.stopLane !== t) { c.stopLane = null; c.stopAt = -1; }
      else {
        const d = c.stopAt - s;
        wall = Math.min(wall, Math.max(0, d));
        const side = c.service ? 0 : Math.max(0, Math.min(c.type.kind === 'bus' ? 0.5 : 0.65, (t.width - c.type.width) / 2 - 0.1));
        c.curb = d < 22 ? side : 0;
        if (c.type.kind === 'van' && d < 35) c.hazard = true;
        if (d < 0.7 && c.v < 0.15) {
          c.dwell -= this.beat;
          // a delivery with a queue as far back as the last junction moves on
          if (c.type.kind === 'van' && c.dwell > 2) { const l = t.cars[t.cars.length - 1] as Car; if (l !== c && l.v < 1 && l.rearOn(t) < 14) c.dwell = 2; }
          if (c.type.kind === 'bus' && c.doors > 0.5 && this.near(c)) {
            const busy = c.hold < 40 && (c.service || c.dwell < 1.5) && this.boarding(c);
            if (busy) c.hold += this.beat;
            if (c.service) this.buses!.watched(c, busy, this.beat); else if (busy) c.dwell = 1.5;
          }
          if (c.dwell < 0 && c.doors <= 0 && (!c.bayed || this.merge(c))) { c.stopLane = null; c.stopAt = -1; c.curb = 0; c.hazard = false; this.counts.served++; if (c.service) this.buses!.served(c); }
        }
      }
      if (c.service && !c.bayed && c.stopLane && this.buses!.aside(c)) { drop(t.cars, c); t.bayed.push(c); c.bayed = t; c.gapFor = 0; }
    } else c.curb = 0;
    const meant = c.service ? this.buses!.drive(this, c) : Infinity;
    if (c.front !== t) { this.speedUp(c); return; } // moved over: the rest at the next decision
    wall = Math.min(wall, meant);

    // the junction ahead
    const turn = t.isLane ? c.route[0] : null;
    if (t.isLane) {
      if (turn) {
        // a light that changed while there is room to stop: the grant is off
        if (c.granted && this.net.junctions.get(turn.junction)?.control === 'signal' && this.canStop(c, toEnd, 3) && toEnd > 0.1) {
          const light = this.o.signals.lane(t.id, this.time);
          if (light === 'red' || (light === 'yellow' && !(turn.kind === 'left' && c.waitedFor > GAPLESS && toEnd < 1.5))) this.revoke(c);
        }
        const line = Math.max(0, toEnd - 0.5);
        const near = 8 + c.v * 1.2 + (c.v * c.v) / (2 * 1.5);
        const first = !this.ungrantedAhead(c, t);
        // someone without a grant has changed lanes to in front of us: ours would only keep the room they need
        if (c.granted && !first) this.revoke(c);
        if (!c.granted && toEnd < near && first && !c.stopLane) {
          if (t.sign === 'stop' && c.arrived < 0 && c.v < 0.6 && toEnd < 3.5) c.arrived = this.time;
          if (!this.request(c, toEnd)) {
            if (toEnd < 14 && c.v < 1) c.waited += this.beat;
            // a left turn on green moves up into the junction (one at a time)
            if (c.blocker === 2 && !c.noRoom && turn.creep > 2.5 && c.type.length < 8 && toEnd < 9 && !turn.cars.length && !turn.holders.length &&
              this.net.junctions.get(turn.junction)?.control === 'signal' && this.o.signals.lane(t.id, this.time) === 'green' && this.room(turn.to!, c) > c.type.length + ROOM && this.standFree(turn, c)) c.creeping = true;
            else c.creeping = false;
            if (!c.service && c.waited > 14 && c.waited % 5 < this.beat && c.noRoom && t.outs.length > 1) this.reroute(c, t);
          }
        }
        if (!c.granted) wall = Math.min(wall, c.creeping ? toEnd + turn.creep - 0.2 : line);
        else {
          let d = toEnd;
          for (let k = 0; k < c.granted; k++) { wall = Math.min(wall, this.crossing(c, c.route[k], d)); d += c.route[k].len + c.route[k].to!.len; }
          if (c.granted < c.route.length) wall = Math.min(wall, d - 0.5);
        }
      } else if (!t.edgeOut || (t.innerOut && toEnd > 0.5 && this.o.visible && this.seen(t, t.len))) wall = Math.min(wall, Math.max(0, toEnd - 1));
    } else {
      if (c.creeping) {
        // route[0] is the turn after the next lane; this one is asked for from inside
        if (!this.requestInside(c, t)) { c.waited += this.beat; wall = Math.min(wall, Math.max(0, t.creep - 0.2 - s)); }
      }
      if (!c.creeping) {
        wall = Math.min(wall, this.crossing(c, t, -s));
        let d = toEnd + t.to!.len;
        for (let k = 0; k < c.granted; k++) { wall = Math.min(wall, this.crossing(c, c.route[k], d)); d += c.route[k].len + c.route[k].to!.len; }
        // the next junction, seen from inside this one (short lanes)
        const u = c.route[c.granted];
        if (u) wall = Math.min(wall, Math.max(0, d - 0.5));
      }
    }

    // people
    const ped = this.people(c);
    if (ped < wall) { wall = Math.max(0, ped); if (ped < 12) c.blocker = 3; }
    if (c.v < 0.3) { if (c.blocker === 3) c.forPeople += this.beat; } else if (c.v > 1.2) c.forPeople = 0;
    c.wall = wall;

    // indicators: the coming turn, the kerb, a lane change
    let sig = 0;
    const next = t.isLane ? turn : t;
    if (next && (t.isLane ? toEnd < 12 + c.v * 3.2 : true)) sig = next.kind === 'left' || next.kind === 'u' ? -1 : next.kind === 'right' ? 1 : 0;
    if (c.latOdo >= 0) sig = c.latFrom > 0 ? -1 : 1;
    if (c.type.kind === 'bus' && c.stopLane && c.stopAt - s < 30) sig = c.dwell > 1.5 ? 1 : -1;
    if (c.service) sig = this.buses!.blink(c) || sig;
    if (!sig && c.service) for (const l of [t.left, t.right]) if (l?.asked === c && this.time < l.askedTill) sig = l === t.left ? -1 : 1;
    c.signal = sig as -1 | 0 | 1;

    if (t.isLane && c.leader && this.time - c.spawned > 3) this.maybeChange(c);
    this.speedUp(c);

    // the horn (lights only): someone stands in the road
    if (c.blocker === 3 && c.v < STOPPED && ped < 7) {
      c.honked += this.beat;
      if (c.honked > 3.5) { c.honk = 0.9; c.honked = -6 - this.rand() * 6; this.counts.honks++; }
    } else if (c.honked > 0) c.honked = Math.max(0, c.honked - this.beat);
  }

  private ungrantedAhead(c: Car, t: Track) {
    const i = t.cars.indexOf(c);
    for (let k = i - 1; k >= 0; k--) { const o = t.cars[k] as Car; if (o.front === t && !o.granted) return true; }
    return false;
  }

  /** nobody else's granted path runs over the spot where a left turn waits */
  private standFree(turn: Track, c: Car) {
    for (const x of turn.conflicts) if ((!x.long || x.wide) && x.a0 < turn.creep) for (const h of x.other.holders) if (h !== c && (!x.wide || onWide(x, c, h))) return false;
    return true;
  }

  /** a creeping left turn asks for the rest of its way */
  private requestInside(c: Car, t: Track): boolean {
    if (this.allowed(c, t, -c.s, 0)) return false;
    if (this.room(t.to!, c) < c.type.length + ROOM && t.to!.len >= c.type.length + ROOM) return false;
    c.seq = this.seqNo++;
    t.holders.push(c);
    c.creeping = false;
    return true;
  }

  private reroute(c: Car, t: Track) {
    const old = c.route[0];
    let u: Track | null = null, n = 0;
    for (const o of t.outs) if (o !== old && o.rank && this.fits(c.type, o) && this.room(o.to!, c) > Math.min(o.to!.len, c.type.length + ROOM + 6) - 0.6 && this.rand() * ++n < 1) u = o;
    if (!u) return;
    c.route.length = 0;
    c.route.push(u);
    this.plan(c);
  }

  /** the acceleration to aim at */
  private speedUp(c: Car) {
    const t = c.front, s = c.s, v = c.v;
    let v0 = t.limit(s + v * 0.3);
    if (t.isLane) {
      const u = c.route[0];
      if (u) { const d = t.len - s, vt = u.v[0]; v0 = Math.min(v0, Math.sqrt(vt * vt + 2 * 1.7 * Math.max(0, d))); }
    }
    if (c.service) v0 = Math.min(v0, this.buses!.pace(c));
    v0 = Math.max(1.5, v0 * (t.isLane ? c.factor : Math.min(1, c.factor)));
    if (c.type.kind === 'bus' || c.type.kind === 'van') v0 *= 0.93;
    const a0 = c.type.accel;
    let a = v < v0 ? a0 * (1 - Math.pow(v / v0, 4)) : Math.max(-2.5, (v0 - v) * 1.2);
    if (c.wall < 90) {
      // follow the curve of an even stop at the wall
      // (a bus coming in to its stop brakes for the people standing in it)
      const d = c.wall, soft = c.service !== null && c.stopLane !== null && c.blocker !== 3 && Math.abs(c.stopAt - c.s - d) < 0.3, vt = Math.sqrt(2 * (soft ? 1.05 : 1.55) * Math.max(0, d - 0.05));
      if (v > vt * 0.9) { const need = (v * v) / (2 * Math.max(d, 0.12)); a = Math.min(a, v > vt ? -Math.min(B_MAX, need * 1.05) : (vt - v) * 1.5 - need * 0.8); }
      if (d < 0.15) a = Math.min(a, v > 0 ? (soft ? -1 : -3) : 0);
    }
    if (c.leader) {
      const l = c.leader, g = Math.max(0.05, c.leaderGap), dv = v - l.v;
      const st = GAP + Math.max(0, v * HEADWAY + (v * dv) / (2 * Math.sqrt(a0 * B_COMF)));
      a = Math.min(a, a0 * (1 - Math.pow(v / v0, 4) - (st / g) * (st / g)));
    }
    c.want = Math.max(-B_MAX, a);
  }

  // ---------------------------------------------------------------- the step

  step(dt: number, now?: number) {
    this.time = now ?? this.time + dt;
    this.tick++;
    const cars = this.cars;
    const groups = Math.max(1, Math.round(THINK / dt));
    this.arrivals(dt);
    for (let i = 0; i < cars.length; i++) {
      const c = cars[i];
      if ((c.phase + this.tick) % groups !== 0) continue;
      // far away half as often
      this.beat = THINK;
      if (this.o.far && c.v > 0 && this.o.far(c)) { if (((this.tick / groups | 0) + c.id) & 1) continue; this.beat = 2 * THINK; }
      // deep in a standing queue there is nothing to decide three times out of four
      if (c.still > 1 && c.leader && c.leaderGap < 4 && c.leader.still > 0.6 && !c.stopLane && c.blocker !== 3 && (this.tick / groups + c.id & 3) !== 0) continue;
      this.think(c);
    }
    for (let i = cars.length - 1; i >= 0; i--) {
      const c = cars[i];
      this.move(c, dt);
      if (c.front.edgeOut && !c.route.length && (c.s - c.type.length > c.front.len || (c.front.innerOut && c.front.len - c.s < 1.5 && !(this.o.visible && this.seen(c.front, c.front.len))))) this.remove(i);
    }
  }

  private arrivals(dt: number) {
    this.spawnWait -= dt;
    if (this.spawnWait > 0) return;
    this.spawnWait = (0.4 + this.rand() * 0.6) * Math.min(1, 90 / Math.max(this.target, 1));
    let n = this.cars.length;
    // streets that are full already take nobody in: the queues are left to clear
    let stuck = 0;
    for (const c of this.cars) { if (c.still > 25) stuck++; if (c.service && this.target) n--; }
    this.queued += (stuck / Math.max(n, 20) - this.queued) * 0.1;
    if (n < this.target && this.queued < 0.12) {
      if (!this.spawnAtEdge() || (n < this.target * 0.9 && this.o.visible)) this.spawnInside(false);
    } else if (n > (this.target && this.target * 1.08 + 2) && this.o.visible) {
      // too many (night falls, a lower preset): the unseen ones go
      const i = Math.floor(this.rand() * this.cars.length);
      if ((!this.cars[i].service || !this.target) && this.unseen(this.cars[i])) { this.remove(i); this.counts.dropped++; }
    }
    if (this.o.visible) {
      const i = Math.floor(this.rand() * this.cars.length), c = this.cars[i];
      if (c && c.still > 150 && c.blocker !== 3 && this.unseen(c)) { this.remove(i); this.counts.stuck++; }
    }
  }

  private seen(t: Track, s: number) {
    t.at(s, this.p);
    return this.o.visible!(this.p[0], this.p[1]);
  }

  private unseen(c: Car) {
    c.front.at(c.s - c.type.length / 2, this.p);
    return !this.o.visible!(this.p[0], this.p[1]);
  }

  private move(c: Car, dt: number) {
    // ease toward the wanted acceleration (hard braking bites at once)
    const da = c.want - c.a, jerk = (da < 0 ? (c.want < -3.5 ? 40 : 9) : 4) * dt;
    c.a += Math.max(-jerk, Math.min(jerk, da));
    if (c.v <= 0 && c.a < 0) c.a = 0;
    c.v = Math.max(0, c.v + c.a * dt);
    let ds = c.v * dt;
    if (ds > 0) {
      // never through the wall or into the one ahead, whatever the plan was
      if (c.leader && !c.leader.gone) {
        const g = c.leaderGap - 0.4;
        if (ds > g) { ds = Math.max(0, g); c.v = Math.min(c.v, Math.max(0, c.leader.v)); if (c.v > 1) this.counts.clamps++; }
      }
      // somebody steps close to a vehicle that creeps along: stopped within a few centimetres, not from one frame to the next
      if (ds > c.wall && c.blocker === 3 && c.v < 1.6) { c.v = Math.max(0, c.v - 9 * dt); ds = c.v * dt; }
      else if (ds > c.wall) { ds = Math.max(0, c.wall); if (c.v > 1.2) this.counts.clamps++; c.v = 0; }
      c.odo += ds;
      c.wall -= ds;
      c.leaderGap -= ds;
    }
    if (c.leader) c.leaderGap += c.leader.v * dt * 0.98;
    c.still = c.v < STOPPED ? c.still + dt : 0;
    c.brake = c.a < -0.35 || (c.v < STOPPED && c.want <= 0.05) || (c.stopLane !== null && c.v < 0.5);

    // sideways
    if (c.latOdo >= 0) {
      let k = Math.min(1, (c.odo - c.latOdo) / c.latLen);
      c.lat = c.latFrom * (1 - k * k * (3 - 2 * k));
      if (c.type.kind === 'bus') k = (c.odo - c.type.length - c.latOdo) / c.latLen; // over when its tail is
      if (k >= 0.78 && c.ghost) { drop(c.ghost.cars, c); c.ghost = null; }
      if (k >= 1) { c.latOdo = -1; c.lat = 0; }
    } else if (c.lat !== c.curb) {
      const m = Math.min(0.6, c.v * 0.07) * dt, d = c.curb - c.lat;
      c.lat += Math.max(-m, Math.min(m, d));
    }

    // doors
    if (c.type.kind === 'bus') {
      const open = c.stopLane !== null && c.stopAt - c.s < 0.7 && c.v < 0.05 && c.dwell > 1.2;
      c.doors = Math.max(0, Math.min(1, c.doors + (open ? dt : -dt) / 1.1));
      if (c.doors > 0) c.v = 0;
    }
    if (c.honk > 0) c.honk -= dt;

    // over a track's end, and off the last one
    while (c.s > c.front.len) {
      const t = c.front, over = c.odo - c.front.len - c.on0[0];
      let nx: Track | null | undefined;
      if (t.isLane) {
        nx = c.route[0];
        if (!nx) break; // leaving the map
        if (!c.granted && !c.creeping) { c.odo -= over; c.v = 0; break; }
        c.route.shift();
        if (c.granted) c.granted--;
      } else nx = t.to;
      if (!nx) break;
      c.on.unshift(nx); c.on0.unshift(c.odo - over);
      nx.cars.push(c);
      if (nx.isLane) this.enterLane(c, nx);
    }
    for (let i = c.on.length - 1; i > 0; i--) {
      const t = c.on[i];
      if (c.odo - c.type.length - c.on0[i] <= t.len) break;
      drop(t.cars, c);
      if (!t.isLane) drop(t.holders, c);
      c.on.pop(); c.on0.pop();
    }
  }

  // ---------------------------------------------------------------- poses

  /** the point `back` m behind the front bumper on the driven path, side step included: out = [x, y, tx, ty] */
  pathPoint(c: Car, back: number, out: Float64Array | number[]): Track {
    const o = c.odo - back;
    let i = 0;
    while (i < c.on.length - 1 && o < c.on0[i]) i++;
    let t = c.on[i];
    if (back < 0) { // ahead of the bumper: on along the route
      let q = c.s - back, k = 0;
      t = c.front;
      while (q > t.len) {
        const nx: Track | null | undefined = t.isLane ? c.route[k++] : t.to;
        if (!nx) break;
        q -= t.len; t = nx;
      }
      t.at(q, out);
    } else t.at(o - c.on0[i], out);
    let lat = c.lat;
    if (c.latOdo >= 0) {
      const k = Math.max(0, Math.min(1, (o - c.latOdo) / c.latLen));
      lat = o < c.latOn ? 0 : c.latFrom * (1 - k * k * (3 - 2 * k));
    }
    if (c.service) lat += this.wide(c, o) + (this.buses?.bay(c, o) ?? 0);
    if (lat) { out[0] += out[3] * lat; out[1] -= out[2] * lat; }
    return t;
  }
  /** a bus's wider line round the corners at odometer reading o */
  private wide(c: Car, o: number) {
    let lat = 0;
    for (let i = 0; i < c.on.length; i++) { const t = c.on[i]; if (t.swing && !t.isLane) lat += swingAt(t.swing, t.len, o - c.on0[i]); }
    const n = c.front.isLane ? c.route[0] : undefined;
    if (n?.swing) lat += swingAt(n.swing, n.len, o - c.on0[0] - c.front.len);
    return lat;
  }
  /** road height `back` m behind the front bumper */
  heightAt(c: Car, back: number): number {
    const o = c.odo - back;
    let i = 0;
    while (i < c.on.length - 1 && o < c.on0[i]) i++;
    return c.on[i].height(o - c.on0[i], c.lat);
  }
  /** arc length on the track pathPoint(c, back) returned */
  pathS(c: Car, back: number) {
    const o = c.odo - back;
    let i = 0;
    while (i < c.on.length - 1 && o < c.on0[i]) i++;
    return o - c.on0[i];
  }

  junctionOf(t: Track): Junction | undefined { return this.net.junctions.get(t.junction); }
}

const turnBus = (t: Track) => t.bus || t.to!.bus;

/** as Track.takes counts: 1 a car, 2 a van or truck, 3 a bus, 4 an articulated one */
const sizeOf = (t: VehicleType) => (t.joint ? 4 : t.kind === 'bus' ? 3 : t.kind === 'van' ? 2 : 1);

/** together too long for turns that only just clear each other: a bus with anyone, a truck with a pickup */
const long = (a: Car, b: Car) => a.type.length + b.type.length > 13;

/** the scheduled bus whose wider line makes this conflict is one of the two */
const onWide = (x: Conflict, c: Car, h: Car) => !!(x.other === x.wide ? h : c).service;
/** the two pass each other although the turns are listed as in conflict */
const apart = (x: Conflict, c: Car, h: Car, patient: boolean) => !!x.long && !(x.wide && onWide(x, c, h)) && (!!x.only || patient || !long(c, h));

function headOf(l: Track): Car | null {
  for (const c of l.cars as Car[]) if (c.front === l && !c.granted) return c;
  return null;
}
function crosses(a: Track, b: Track) {
  for (const x of a.conflicts) if (x.other === b && !x.long) return true;
  return false;
}
function drop(list: any[], c: Car) {
  const i = list.indexOf(c);
  if (i >= 0) list.splice(i, 1);
}
