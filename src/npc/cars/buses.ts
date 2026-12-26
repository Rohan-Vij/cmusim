import type { NavData } from '../types';
import { type Bay, bayAt, BEHIND, BusPlan, CLEAR, LENGTH, SHORT, type Stop, swingAt } from './busPlan';
import type { Car, Traffic } from './sim';
import { type BusData, headway, Timetable, type Trip, type Wall, weekdayOf } from './timetable';
import { type Network, overlap, tangents, type Track } from './tracks';

/**
 * The scheduled buses (docs/BUSES.md): one vehicle per trip of the timetable, let in at the map's edge when it is due and
 * driven by the traffic simulation like everybody else. This decides only what a bus means to do: the turn to take, the
 * lane to be in, the stop to serve. No three.js: the tests run it in Node.
 */
export interface Service { trip: Trip; plan: BusPlan; /** street of the path it is on */ leg: number; /** the next stop's index */ next: number; /** index into BusService.signs, and after the turning point */ sign: number; back: number; /** waited to get over to the kerb for the next stop (s) */ waited: number; /** its way in to the kerb and out again, at the stop it serves or has just left */ bay: Bay | null; /** its doors have been open with nobody at them for this long (s) */ idle: number }
export interface Sign { no: string; to: string }

/** the way in under the building over Forbes Avenue: it begins this far (m) behind where the lane does */
export const UNDER = 5.5;
/** a bus waits this long (s) at most to be let over to its stop's lane; then it drives on */
const PATIENT = 60;
/** the doors stay open this long (s) after the last passenger */
const IDLE = 4;
/** a trip that found no room to drive in for this long (s) is dropped */
const LATE = 240;
/** a bus takes this long (s) at most from edge to edge when the map is filled */
const LONGEST = 900;

export class BusService {
  readonly plans = new Map<string, BusPlan>();
  readonly signs: Sign[] = [];
  readonly table: Timetable;
  readonly counts = { trips: 0, late: 0, skipped: 0, filled: 0, strayed: 0 };
  private readonly signOf: [number, number][][] = [];
  private readonly nominal = new Map<BusPlan, { at: ReturnType<BusPlan['walk']>; t: number[]; total: number }>();
  private readonly waiting: { trip: Trip; since: number }[] = [];
  private readonly due: Trip[] = [];
  private readonly ages: number[] = [];
  private last: Wall | null = null;
  private poll = 0;
  private off = false;
  private readonly type: number;
  private readonly data: BusData;
  private readonly p = [0, 0, 0, 0];

  /** `type`: the standard bus's index in the simulation's list. Ready once `steps` has run through. */
  constructor(data: BusData, type: number) {
    this.data = data; this.type = type; this.table = new Timetable(data);
    const sign = (no: string, to: string) => {
      const k = this.signs.findIndex((s) => s.no === no && s.to === to);
      return k >= 0 ? k : this.signs.push({ no, to }) - 1;
    };
    for (const r of data.routes) this.signOf.push(r.go.map(([, to, back]) => { const a = sign(r.no, to); return [a, back ? sign(r.no, back) : a]; }));
  }

  /** find the routes on the network, in slices of a few ms */
  *steps(net: Network, nav: NavData): Generator<void, this> {
    swings(net, this.data);
    for (const path of new Set(this.data.routes.flatMap((r) => r.go.map((g) => g[0])))) { yield; this.plans.set(path, new BusPlan(net, nav, this.data, path)); }
    return this;
  }

  private service(trip: Trip): Service | null {
    const plan = this.plans.get(this.data.routes[trip.route].go[trip.dir][0])!, [sign, back] = this.signOf[trip.route][trip.dir];
    return plan.ok ? { trip, plan, leg: 0, next: 0, sign, back, waited: 0, bay: null, idle: 0 } : null;
  }

  /** the sign it shows now */
  static signNow(s: Service) { return s.plan.turnAt >= 0 && s.next > s.plan.turnAt ? s.back : s.sign; }
  routeOf(s: Service) { return this.data.routes[s.trip.route]; }

  // ---------------------------------------------------------------- coming in

  /** every step: `now` is the New York clock of the day shown */
  step(sim: Traffic, dt: number, now: Wall) {
    if (!sim.target) { this.off = true; this.waiting.length = 0; return; }   // no traffic: a race, or switched off
    if (this.off) { this.off = false; this.fill(sim, now); return; }
    if ((this.poll -= dt) > 0) return;
    this.poll = 0.5;
    const l = this.last, gone = l ? (now.day - l.day) * 1440 + now.minute - l.minute : 0;
    this.last = { day: now.day, minute: now.minute };
    if (gone > 0 && gone < 10) {   // (else the clock was set: go on from there)
      this.table.due(now, gone, this.due, this.ages);
      for (const trip of this.due) this.waiting.push({ trip, since: sim.time });
    }
    for (let i = 0; i < this.waiting.length; i++) {
      const w = this.waiting[i], s = this.service(w.trip);
      if (s && sim.time - w.since < LATE && !this.enter(sim, s)) continue;
      if (!s) this.counts.skipped++; else if (sim.time - w.since >= LATE) this.counts.late++;
      this.waiting.splice(i--, 1);
    }
  }

  private enter(sim: Traffic, s: Service): boolean {
    const lane = s.plan.entry!, last = lane.cars[lane.cars.length - 1] as Car | undefined, at = lane.innerIn ? -UNDER : 0, v = lane.limit(0) * 0.75;
    if (last && last.rearOn(lane) - at < 4 + v * 1.4 + Math.max(0, (v * v - last.v * last.v) / 4)) return false;
    sim.make(this.type, lane, at, v, s);
    this.counts.trips++;
    return true;
  }

  /** the buses already under way at `now`, about where the timetable has them */
  fill(sim: Traffic, now: Wall) {
    this.last = { day: now.day, minute: now.minute };
    this.table.due(now, LONGEST / 60, this.due, this.ages);
    for (let i = 0; i < this.due.length; i++) {
      const s = this.service(this.due[i]);
      if (s) this.place(sim, s, this.ages[i]);
    }
  }

  private place(sim: Traffic, s: Service, age: number) {
    let n = this.nominal.get(s.plan);
    if (!n) {
      const at = s.plan.walk(), t: number[] = [];
      let sum = 0;
      for (const w of at) {
        t.push(sum);
        sum += (w.to - w.from) / (w.lane.speed * 0.7) + (w.stop ? 20 : 0) + (w.turn ? w.turn.len / 5 + (w.lane.junction >= 0 && !w.lane.sign ? 5 : 2) : 0);
      }
      this.nominal.set(s.plan, (n = { at, t, total: sum }));
    }
    if (age >= n.total) return;
    let k = 0;
    while (k + 1 < n.t.length && n.t[k + 1] <= age) k++;
    let f = (age - n.t[k]) / Math.max(0.1, (n.t[k + 1] ?? n.total) - n.t[k]);
    const L = sim.types[this.type].length;
    // here, else a little further on
    for (let tries = 0; tries < 6 && k < n.at.length; tries++, k++, f = 0) {
      const w = n.at[k], lane = w.lane, a = Math.max(w.from, L + 1), b = Math.min(w.to, lane.len - 8);
      if (b <= a) continue;
      const at = a + (b - a) * f;
      lane.at(at - L / 2, this.p);
      if (sim.shows(this.p[0], this.p[1]) || !sim.clear(lane, at, L)) continue;
      s.leg = w.leg; s.next = 0;
      for (let q = 0; q < k; q++) if (n.at[q].stop) s.next = n.at[q].stop!.index + 1;
      sim.make(this.type, lane, at, lane.limit(at) * 0.6, s);
      this.counts.filled++;
      return;
    }
    this.counts.skipped++;
  }

  // ---------------------------------------------------------------- what the simulation asks

  /** the turn after `lane`, the last lane of the bus's way so far */
  choose(c: Car, lane: Track): Track | null {
    const s = c.service!;
    let leg = s.leg;
    if (!c.front.isLane) leg = after(s.plan, c.front, leg);
    for (const t of c.route) leg = after(s.plan, t, leg);
    return s.plan.turn(lane, leg);
  }

  /** it has just come onto `lane` */
  enterLane(sim: Traffic, c: Car, lane: Track) {
    const s = c.service!, from = c.on[1];
    if (from && !from.isLane && from.to === lane) s.leg = after(s.plan, from, s.leg);
    this.aim(sim, c, s.plan.best(lane, Math.max(0, c.s), s.leg, s.next).stop, lane);
  }

  /** where on the stop's lane it stops: at the front, or behind a bus that stands there or is about to, if the bay is long enough */
  private berth(sim: Traffic, c: Car, stop: Stop) {
    if (stop.ease2) for (const o of sim.cars) if (o !== c && o.service && o.stopLane === stop.lane && Math.abs(o.stopAt - stop.s) < 0.5 && (c.front !== stop.lane || stop.s - BEHIND > c.s)) return { pos: stop.s - BEHIND, pull: stop.pull2, ease: stop.ease2 };
    return { pos: stop.s, pull: stop.pull, ease: stop.ease };
  }

  /** the way over to the kerb, `to` m before the start of the stop's lane; with little road left, only as far as it comes round */
  private way(sim: Traffic, c: Car, stop: Stop, to: number): Bay | null {
    const p = this.berth(sim, c, stop), room = to + p.pos - LENGTH - 0.8, ease = Math.max(8, Math.min(p.ease, room));
    return room < 8 ? null : { at: c.odo + to + p.pos, pull: p.pull * Math.min(1, ease / p.ease), ease, out: stop.out };
  }

  private aim(sim: Traffic, c: Car, stop: Stop | null, lane: Track) {
    if (!stop || stop.lane !== lane) return;
    const s = c.service!;
    s.next = stop.index;
    // (on its way in already: it began in the junction)
    let b = s.bay;
    if (!b || b.at <= c.odo + 1) b = s.bay = this.way(sim, c, stop, -c.s);
    c.stopAt = b ? b.at - c.odo + c.s : this.berth(sim, c, stop).pos; c.stopLane = lane; c.hold = 0; s.idle = 0;
    c.dwell = s.plan.turnAt === stop.index ? 26 : 9 + ((s.trip.seed >>> (stop.index * 3)) & 7);
  }

  /** it has left its stop */
  served(c: Car) { c.service!.next++; c.service!.waited = 0; }

  /** how far to the right of its line the bay takes it at odometer reading o */
  bay(c: Car, o: number): number { const b = c.service!.bay; return b ? bayAt(b, o) : 0; }

  /** the whole of it, tail too, stands or rolls in a bay, clear of the lane */
  aside(c: Car): boolean {
    const b = c.service!.bay;
    return b !== null && b.pull >= CLEAR && c.on.length === 1 && c.latOdo < 0 && !c.ghost && bayAt(b, c.odo) >= CLEAR && bayAt(b, c.odo - c.type.length) >= CLEAR;
  }

  /** the indicator on its way in to the kerb (1) and out again (-1), where that is more than a step to the side */
  blink(c: Car): -1 | 0 | 1 {
    const b = c.service!.bay;
    if (!b || b.pull < 1 || c.latOdo >= 0) return 0;
    if (c.stopLane) return c.dwell > 1.5 ? (c.odo > b.at - LENGTH - b.ease - 10 ? 1 : 0) : -1;
    return c.odo >= b.at - 1 && c.odo < b.at + b.out ? -1 : 0;
  }

  /** the speed (m/s) at which it swings into a bay and out again: no faster than standing passengers like it */
  pace(c: Car): number {
    const b = c.service!.bay;
    if (!b || b.pull < CLEAR) return Infinity;
    const to = b.at - LENGTH - 0.5 - b.ease - c.odo;
    if (c.odo < b.at) return Math.sqrt((0.25 * b.ease * b.ease) / b.pull + 2 * Math.max(0, to));
    return c.odo < b.at + b.out + 4 ? (0.5 * b.out) / Math.sqrt(b.pull) : Infinity;
  }

  /** Doors open, somebody near enough to see: they close once everybody is through, not by the clock. */
  watched(c: Car, busy: boolean, beat: number) {
    const s = c.service!;
    s.idle = busy ? 0 : s.idle + beat;
    if (s.plan.turnAt === s.next) return; // the driver's break
    if (s.idle < IDLE) c.dwell = Math.max(c.dwell, 1.5); else c.dwell = Math.min(c.dwell, 1.2);
  }

  /** Once per decision: moves over when the way asks for it. Returns how far (m) the bus may go, as far as this knows. */
  drive(sim: Traffic, c: Car): number {
    const s = c.service!, plan = s.plan, t = c.front, at = c.s;
    if (t.isLane && !c.stopLane) {
      const o = plan.best(t, Math.max(0, at), s.leg, s.next, SHORT), moving = c.latOdo >= 0;
      // lanes to cross before the way goes on at all; what there is no more room for is done in shorter steps, at a crawl
      const n = t.edgeOut ? 0 : plan.over(t, s.leg), to = o.to ?? (n && !o.stop ? (n > 0 ? t.right : t.left) : null);
      if (o.stop && o.stop.lane === t) this.aim(sim, c, o.stop, t);   // (the lane it moved to, once it is there)
      // (its tail may still be in the junction it comes from)
      else if (to && !moving && at > 5 && !c.on[1]?.isLane) {
        // a move is over when the tail is across too
        const over = n ? Math.max(9, Math.min(SHORT - 4, (t.len - at - 1) / Math.abs(n) - LENGTH)) : SHORT - 4;
        if (sim.moveOver(c, to, over, 0, 2.5)) return Infinity;
        to.asked = c; to.askedTill = sim.time + 1;
      }
      const lost = !t.edgeOut && !plan.turn(t, s.leg);
      // nothing helps: it gives its route up and drives off with the traffic, rather than stand there for good
      if (lost && c.still > 90) { c.service = null; this.counts.strayed++; return Infinity; }
      // (a move under way goes on only while the bus rolls: it is never held then)
      if (!moving) {
        // its stop is over there: slow down where there is still room to get to it, and wait to be let in
        if (o.stop && o.to && s.waited < PATIENT) {
          const last = o.stop.s * (t.len / o.stop.lane.len) - SHORT * Math.max(1, beside(t, o.stop.lane)) - 1;
          if (last - at < 1 && c.v < 1) s.waited += sim.beat;
          if (last > at - 2) return Math.max(0, last - at);
        }
        // no way on from this lane: keep the room to move over, for every lane there is to cross
        if (lost) return Math.max(0, t.len - at - Math.max(1, Math.abs(n)) * SHORT - 7);
      }
    }
    // a stop just behind the next junction
    if (!c.stopLane) {
      const u = t.isLane ? c.route[0] : t, d = t.isLane ? t.len - at + (u?.len ?? 0) : t.len - at;
      if (u && d < 45) {
        const o = plan.best(u.to!, 0, after(plan, u, s.leg), s.next);
        if (o.stop && o.stop.lane === u.to) {
          // a bay whose way in begins in the junction
          if (!t.isLane && o.stop.pull >= CLEAR && (!s.bay || s.bay.at + s.bay.out < c.odo) && d + o.stop.s - (o.stop.ease2 ? BEHIND : 0) - LENGTH - Math.max(o.stop.ease, o.stop.ease2) < 6) s.bay = this.way(sim, c, o.stop, d);
          return d + o.stop.s;
        }
      }
    }
    return Infinity;
  }

  // ---------------------------------------------------------------- the map

  /** what src/ui/busMap.ts draws */
  readonly map: BusMapSource = {
    routes: () => this.data.routes.map((r) => ({ no: r.no, name: r.name, ends: [...new Set(r.go.flatMap((g) => g.slice(1) as string[]))], paths: r.go.map((g) => g[0]) })),
    line: (path) => {
      const out: number[] = [], add = (t: Track, a: number, b: number) => { for (let s = a, n = Math.max(1, Math.ceil((b - a) / 6)), i = 0; i <= n; i++) { t.at(s + ((b - a) * i) / n, this.p); out.push(this.p[0], this.p[1]); } };
      for (const w of this.plans.get(path)?.walk() ?? []) { add(w.lane, w.from, w.to); if (w.turn) add(w.turn, 0, w.turn.len); }
      return out;
    },
    stops: (path) => (this.plans.get(path)?.stops ?? []).map((q) => { q.lane.at(q.s - 2, this.p); return { name: q.name, x: this.p[0] + this.p[3] * 3, y: this.p[1] - this.p[2] * 3 }; }),
    every: (no) => {
      const l = this.last, r = this.data.routes.find((q) => q.no === no);
      if (!l || !r) return 0;
      // (the hours after midnight belong to the day before)
      for (const [d, m] of [[l.day, l.minute], [l.day - 1, l.minute + 1440]]) if (m >= r.span[0] && m <= r.span[1]) return headway(this.data, r, weekdayOf(d), m);
      return 0;
    },
    live: () => this.shown,
  };
  private readonly shown: LiveBus[] = [];
  private readonly spare: LiveBus[] = [];
  /** once a frame: where the buses are (x, y by slot of the simulation) */
  locate(sim: Traffic, x: ArrayLike<number>, y: ArrayLike<number>) {
    let n = 0;
    if (sim.target) for (const c of sim.cars) {
      if (!c.service) continue;
      const b = (this.spare[n] ??= { x: 0, y: 0, no: '' });
      b.x = x[c.slot]; b.y = y[c.slot]; b.no = this.routeOf(c.service).no;
      this.shown[n++] = b;
    }
    this.shown.length = n;
  }
}

export interface LiveBus { x: number; y: number; no: string }
export interface BusMapSource {
  routes(): { no: string; name: string; ends: string[]; paths: string[] }[];
  /** x, y, x, y … of a path */
  line(path: string): number[];
  stops(path: string): { name: string; x: number; y: number }[];
  /** minutes between buses now; 0: none run */
  every(no: string): number;
  live(): readonly LiveBus[];
}

/** how many lanes apart two lanes side by side are */
function beside(a: Track, b: Track) {
  for (let n = 1, l = a.left, r = a.right; n < 5 && (l || r); n++, l = l?.left ?? null, r = r?.right ?? null) if (l === b || r === b) return n;
  return 1;
}
function after(plan: BusPlan, turn: Track, leg: number) { const k = plan.legAfter(turn, leg); return k < 0 ? leg : k; }

/** the lines round the corners onto the turns they belong to, and who is in the way of the wider ones */
export function swings(net: Network, data: BusData) {
  for (const t of net.turns) {
    const n = t.n - 1;
    const own = data.corners?.find((c) => Math.hypot(c.a[0] - t.x[0], c.a[1] - t.y[0]) < 1.6 && Math.hypot(c.b[0] - t.x[n], c.b[1] - t.y[n]) < 1.6);
    if (!own) continue;
    const [by, lead, tail, peak] = own.swing;
    t.swing = by ? { by, lead, tail, peak } : null; t.scrape = own.scrape ?? 0; t.opened = !!own.only;
    if (Math.abs(by) < 0.5) continue;
    // on the wider line it comes near turns the plain one passes: long vehicles wait for each other there
    const line = Object.create(t) as Track, x = t.x.slice(), y = t.y.slice(), tan = tangents(t);
    for (let i = 0; i < t.n; i++) { const o = swingAt(t.swing!, t.len, i * t.ds); x[i] += tan[i * 2 + 1] * o; y[i] -= tan[i * 2] * o; }
    Object.defineProperties(line, { x: { value: x }, y: { value: y } });
    for (const u of net.turns) {
      if (u === t || u.from === t.from || u.to === t.from || u.from === t.to || u.junction !== t.junction) continue;
      const known = t.conflicts.find((c) => c.other === u);
      if (known && !known.long) continue;
      const c = overlap(line, u, 3.1, tan, tangents(u));
      if (!c) continue;
      if (known) {
        const back = u.conflicts.find((q) => q.other === t)!;
        known.wide = back.wide = t;
        known.a0 = back.b0 = Math.min(known.a0, c.a0); known.a1 = back.b1 = Math.max(known.a1, c.a1);
        known.b0 = back.a0 = Math.min(known.b0, c.b0); known.b1 = back.a1 = Math.max(known.b1, c.b1);
        continue;
      }
      t.conflicts.push({ ...c, other: u, long: true, wide: t, only: true });
      u.conflicts.push({ other: t, a0: c.b0, a1: c.b1, b0: c.a0, b1: c.a1, yields: false, long: true, wide: t, only: true });
    }
  }
}
