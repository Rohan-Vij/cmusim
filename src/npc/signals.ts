import type { LightState, NavData, Signals } from './types';

/**
 * Traffic lights as a pure function of the shared wall clock (seconds): every player sees the same lights, and nothing is
 * stored or sent. A signal junction runs through its phases in order; each is green (lanes and the parallel crosswalks
 * together), then yellow, then all red. Junctions start at different points of their cycle (`offset`), stepped along the
 * main roads so that a car at the speed limit tends to meet greens.
 */
export const YELLOW = 3.5, ALL_RED = 1.5;
/** walking speed the crosswalk's countdown allows for (m/s) */
const WALK_SPEED = 1.15;
const MIN_WALK = 4;
/** seconds in which people may set off, at the least */
const START = 5;

export interface JunctionClock {
  phases: number;
  /** second within the cycle at which each phase's green begins, and the length of the green */
  start: Float32Array; green: Float32Array;
  cycle: number; offset: number;
}

export type LampState = 0 | 1 | 2;   // green | yellow | red
const STATES: readonly LightState[] = ['green', 'yellow', 'red'];

export class SignalClock implements Signals {
  readonly junctions: (JunctionClock | null)[];
  /** per lane: its junction (-1: none with lights) and phase bits; per crosswalk edge the same plus the time to cross */
  private laneJ: Int16Array; private lanePhases: Uint8Array;
  private edgeJ: Int16Array; private edgePhases: Uint8Array; private edgeTime: Float32Array;

  constructor(nav: Pick<NavData, 'lanes' | 'junctions' | 'edges'>) {
    this.laneJ = new Int16Array(nav.lanes.length).fill(-1);
    this.lanePhases = new Uint8Array(nav.lanes.length);
    this.edgeJ = new Int16Array(nav.edges.length).fill(-1);
    this.edgePhases = new Uint8Array(nav.edges.length);
    this.edgeTime = new Float32Array(nav.edges.length);
    nav.edges.forEach((e, i) => {
      if (e.kind !== 'crosswalk') return;
      const [a, b] = [e.path[0], e.path[e.path.length - 1]];
      this.edgeTime[i] = Math.hypot(a[0] - b[0], a[1] - b[1]) / WALK_SPEED;
    });
    this.junctions = nav.junctions.map((j, k) => {
      if (j.control !== 'signal' || !j.phases.length) return null;
      const n = j.phases.length;
      const start = new Float32Array(n), green = new Float32Array(n);
      let t = 0;
      for (let p = 0; p < n; p++) {
        start[p] = t;
        green[p] = Math.max(j.green?.[p] ?? 20, 6);
        for (const e of j.walk[p] ?? []) green[p] = Math.max(green[p], this.edgeTime[e] + START);  // long enough to cross
        t += green[p] + YELLOW + ALL_RED;
        for (const l of j.phases[p]) { this.laneJ[l] = k; this.lanePhases[l] |= 1 << p; }
        for (const e of j.walk[p] ?? []) { this.edgeJ[e] = k; this.edgePhases[e] |= 1 << p; }
      }
      for (const l of nav.lanes) if (l.junction === j.id && this.laneJ[l.id] < 0) this.laneJ[l.id] = k; // never green: red
      return { phases: n, start, green, cycle: t, offset: ((j.at[0] + j.at[1] * 0.4) / 10.5 % t + t) % t };
    });
  }

  /** the phase running at `time` and how far into it (s); the green ends at green[phase] */
  private at(j: JunctionClock, time: number): number {
    const t = ((time - j.offset) % j.cycle + j.cycle) % j.cycle;
    let p = j.phases - 1;
    while (p > 0 && t < j.start[p]) p--;
    this.into = t - j.start[p];
    return p;
  }
  private into = 0;

  lamp(laneId: number, time: number): LampState {
    const j = this.junctions[this.laneJ[laneId]];
    if (!j) return 0;
    const p = this.at(j, time);
    if (!(this.lanePhases[laneId] >> p & 1)) return 2;
    if (this.into < j.green[p]) return 0;
    if (this.lanePhases[laneId] >> (p + 1) % j.phases & 1) return 0; // green in the next phase too: no yellow between them
    return this.into < j.green[p] + YELLOW ? 1 : 2;
  }

  lane(laneId: number, time: number): LightState { return STATES[this.lamp(laneId, time)]; }

  /** has this crosswalk pedestrian lights at all? */
  signalled(edge: number) { return this.edgeJ[edge] >= 0; }

  /** seconds of walk time left for this crosswalk; 0 on "don't walk", Infinity without lights */
  walkLeft(edge: number, time: number): number {
    const j = this.junctions[this.edgeJ[edge]];
    if (!j) return Infinity;
    const p = this.at(j, time);
    return this.edgePhases[edge] >> p & 1 ? Math.max(j.green[p] - this.into, 0) : 0;
  }

  walk(edge: number, time: number): boolean {
    const left = this.walkLeft(edge, time);
    // the last step may fall in the yellow: nobody moves off the kerb in the all-red
    return left > 0 && left + YELLOW * 0.5 > Math.max(this.edgeTime[edge], MIN_WALK);
  }
}
