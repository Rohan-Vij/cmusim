import type { Body, NavData, NpcPart } from './types';

/**
 * The roads are closed for a buggy race this player is in (src/race). Traffic goes at once as they are put on the grid:
 * the view cuts to the start line then, so nobody sees it go, and the vehicles leave the map while none are drawn, felt
 * or let in. After the race they are drawn again once none of those left would appear in view, and new ones drive in
 * from out of sight. People stay, as spectators: nobody steps onto a crosswalk over the course until the race is over.
 * Decides nothing in the race itself. No three.js: src/npc/tests/closure.test.mjs runs it.
 */
export interface RaceLike {
  controller: { phase: string };
  course: { project(x: number, y: number): { s: number; d: number }; sample(s: number): { w: number } };
}
type Near = NpcPart['near'];
/** seconds between two looks for a moment to bring the traffic back */
const LOOK = 0.25;

export class RaceClosure {
  /** a race is on */
  closed = false;
  /** the vehicles are neither drawn nor felt, and no new ones come */
  empty = false;
  /** middle of each crosswalk over the course and the unit vector along the road there */
  private walks: { x: number; y: number; vx: number; vy: number }[] | null = null;
  private wait = 0;
  private readonly found: Body[] = [];
  private readonly nav: NavData;
  private readonly race: () => RaceLike | null | undefined;
  private readonly cars: Near;
  private readonly seen: (x: number, y: number) => boolean;

  /** `cars`: the vehicles that are there, drawn or not; `seen`: would one at (x, y) be noticed as it appears? */
  constructor(nav: NavData, race: () => RaceLike | null | undefined, cars: Near, seen: (x: number, y: number) => boolean) {
    this.nav = nav; this.race = race; this.cars = cars; this.seen = seen;
  }

  update(dt: number) {
    const race = this.race();
    this.closed = !!race && race.controller.phase !== 'idle';
    if (this.closed) {
      this.empty = true; this.wait = 0;
      this.walks ??= crossings(this.nav, race!);
    } else if (this.empty && (this.wait -= dt) <= 0) {
      this.wait = LOOK;
      const n = this.cars(0, 0, 1e5, this.found);
      let free = true;
      for (let i = 0; i < n && free; i++) free = !this.seen(this.found[i].x, this.found[i].y);
      this.empty = !free;
    }
  }

  /**
   * What walkers are told of the vehicles near (x, y). One who asks whether to step onto a crosswalk (over its middle, a
   * long way to both sides: PeopleSim.gate) over a closed course hears of one that is always just arriving.
   */
  near(x: number, y: number, r: number, out: Body[]): number {
    if (this.closed && r > 60) for (const w of this.walks!) {
      if (Math.abs(w.x - x) > 1 || Math.abs(w.y - y) > 1) continue;
      const b = (out[0] ??= { x: 0, y: 0, vx: 0, vy: 0, radius: 0 });
      b.x = w.x; b.y = w.y; b.vx = w.vx; b.vy = w.vy; b.radius = 50; b.open = false; b.box = undefined; b.yields = undefined;
      return 1;
    }
    return this.empty ? 0 : this.cars(x, y, r, out);
  }
}

/** the crosswalks that touch the course's carriageway */
export function crossings(nav: NavData, race: RaceLike) {
  const out: { x: number; y: number; vx: number; vy: number }[] = [];
  for (const e of nav.edges) {
    if (e.kind !== 'crosswalk') continue;
    const [ax, ay] = e.path[0], [bx, by] = e.path[e.path.length - 1], L = Math.hypot(bx - ax, by - ay) || 1;
    for (let q = 0; q <= 8; q++) {
      const p = race.course.project(ax + ((bx - ax) * q) / 8, ay + ((by - ay) * q) / 8);
      if (p.d >= race.course.sample(p.s).w / 2) continue;
      out.push({ x: (ax + bx) / 2, y: (ay + by) / 2, vx: (by - ay) / L, vy: -(bx - ax) / L });
      break;
    }
  }
  return out;
}
