/**
 * When the buses run: departures as a pure function of the date (New York wall clock), so that every player sees the
 * same ones without anything being sent. A trip's time is the minute it enters the map. Pure; Node runs it.
 */
export interface RouteData {
  no: string; name: string;
  /** minutes between buses on a weekday, Saturday, Sunday; 0: none that day */
  every: [number, number, number];
  /** first and last minute after midnight (past 1440: the next morning) */
  span: [number, number];
  /** where in its headway the route starts, 0..1 */
  phase: number;
  /** the same headway all day */
  flat?: boolean;
  /** [path, sign, sign after the path's `turn` stop] per direction */
  go: [string, string, string?][];
}
export interface BusData {
  /** [from minute, headway factor] */
  shape: { weekday: [number, number][]; weekend: [number, number][] };
  stops: { id: string; name: string; at: [number, number] }[];
  paths: Record<string, { from: [number, number]; to: [number, number]; streets: string[]; stops: string[]; turn?: string }>;
  /** the line round the corners (scripts/bus-corners.mjs): the turn's two ends, [by, lead, tail, peak] of its Swing, what it still takes from the kerb (m), and whether it only fits this way */
  corners?: { a: [number, number]; b: [number, number]; swing: [number, number, number, number]; scrape?: number; only?: boolean }[];
  /** how far to the right of its lane's middle a bus stands at a stop, so that its doors are at the kerb (m; bus-corners.mjs) */
  bays?: Record<string, number | [pull: number, ease: number, out: number, pull2: number, ease2: number]>;
  routes: RouteData[];
}
/** a New York wall clock reading: days since 1970-01-01 of its date, minutes since its midnight */
export interface Wall { day: number; minute: number }

export interface Trip { route: number; dir: number; /** service day and running number */ day: number; n: number; /** minutes after the service day's midnight */ at: number; /** 32 stable random bits */ seed: number }

export function hash(a: number, b: number, c: number, d: number): number {
  let h = 2166136261;
  for (const v of [a, b, c, d]) { h = Math.imul(h ^ (v | 0), 16777619); h ^= h >>> 13; h = Math.imul(h, 0x5bd1e995); h ^= h >>> 15; }
  return h >>> 0;
}

/** 0 = Sunday (1970-01-01 was a Thursday) */
export const weekdayOf = (day: number) => (((day + 4) % 7) + 7) % 7;

/** the headway (min) of a route at a minute of its service day; 0 = it does not run that day */
export function headway(data: BusData, r: RouteData, weekday: number, minute: number): number {
  const base = r.every[weekday === 6 ? 1 : weekday === 0 ? 2 : 0];
  if (!base || r.flat) return base;
  let k = 1;
  for (const [from, f] of weekday === 0 || weekday === 6 ? data.shape.weekend : data.shape.weekday) if (minute >= from) k = f;
  // (a service day's last hours are the night after it, not the early morning)
  if (minute >= 1440) k = 2;
  return base * k;
}

/** all trips of one route and direction on a service day, in order */
export function trips(data: BusData, route: number, dir: number, day: number): Trip[] {
  const r = data.routes[route], w = weekdayOf(day), out: Trip[] = [];
  let t = r.span[0] + headway(data, r, w, r.span[0]) * ((r.phase + dir * 0.37) % 1);
  for (let n = 0; t <= r.span[1]; n++) {
    const h = headway(data, r, w, t);
    if (!h) break;
    const seed = hash(route, dir, day, n);
    // a minute early or late: buses are
    out.push({ route, dir, day, n, at: t + ((seed & 1023) / 1023 - 0.5) * 2, seed });
    t += h;
  }
  return out;
}

export class Timetable {
  private readonly days = new Map<number, Trip[]>();
  readonly data: BusData;
  constructor(data: BusData) { this.data = data; }

  /** a service day's trips, by time */
  day(day: number): Trip[] {
    let l = this.days.get(day);
    if (!l) {
      if (this.days.size > 3) this.days.clear();
      l = this.data.routes.flatMap((r, i) => r.go.flatMap((_, d) => trips(this.data, i, d, day)));
      l.sort((a, b) => a.at - b.at || a.route - b.route || a.dir - b.dir);
      this.days.set(day, l);
    }
    return l;
  }

  /** trips due in (now - back, now], the late ones of the evening before included; `out` gets them, `ages` the seconds since each */
  due(now: Wall, back: number, out: Trip[], ages: number[]) {
    out.length = ages.length = 0;
    for (const [day, m] of [[now.day - 1, now.minute + 1440], [now.day, now.minute]]) {
      const L = this.day(day);
      let a = 0, b = L.length;
      while (a < b) { const k = (a + b) >> 1; if (L[k].at <= m - back) a = k + 1; else b = k; }
      for (; a < L.length && L[a].at <= m; a++) { out.push(L[a]); ages.push((m - L[a].at) * 60); }
    }
  }
}

/**
 * The clock the buses keep. It is the scene's own while that runs at its normal pace, so everybody on the live clock has
 * the same buses. With the time of day stopped or sped up it runs on by itself from there (buses still come) and falls
 * back in step when the two are ten minutes apart.
 */
export class BusClock {
  readonly wall: Wall = { day: 0, minute: 0 };
  /** the last look at how fast the scene's time runs: the real time (s), the scene's and ours (min) */
  private real = NaN;
  private scene = NaN;
  private ours = 0;

  /** `scene`: New York minutes since 1970-01-01 as shown, `now`: the real time (s) */
  at(scene: number, now: number): Wall {
    const dt = (now - this.real) / 60;
    let m = this.ours + dt;
    if (!(Math.abs(scene - m) < 10)) this.anchor((m = scene), scene, now);
    else if (dt >= 1 / 60) {
      if (Math.abs(scene - this.scene - dt) < 0.1 * dt + 0.001) m = scene;
      this.anchor(m, scene, now);
    }
    this.wall.day = Math.floor(m / 1440); this.wall.minute = m - this.wall.day * 1440;
    return this.wall;
  }
  private anchor(ours: number, scene: number, now: number) { this.ours = ours; this.scene = scene; this.real = now; }
}
