import type { Course } from './core';

/**
 * Hand-offs: where one hill's pusher passes the buggy to the next (Hill 1 -> 2, Hill 3 -> 4, Hill 4 -> 5), the
 * racer calls it. Each change has a transition zone between two painted lines across the road (src/race/markers.ts).
 * The zones come from data/race/course.json's `transitions` ([{ id: 't12' | 't34' | 't45', from, to, lane? }], m along
 * the course; `lane` = how far each lane's lines are staggered, m per lane; data/race/RESEARCH.md "Transition-zone
 * lines": 45 ft zones from the end of the outgoing hill to the start of the next). Without that array, a zone
 * HANDOFF_ZONE m long is centred on each boundary where one push section ends and the next begins. Either way the
 * pushers push all through the zone (physics.ts pusherOn), also where it opens a gap between the two hills.
 *
 * The next hill's pusher runs up alongside, and the hand-off is a stride: the racer's tap (W, the stride key:
 * src/race/rhythm.ts) on a beat whose footfall lands with the buggy in the zone's green (HANDOFF_GREEN, the middle
 * two thirds; u = 0 at the zone's first line, 1 at the second) makes the swap (the drawn pushers follow `holder`).
 * Graded by the tap's timing on that beat (gradeBeatHandoff):
 *  - perfect on the beat: 'perfect', a short boost (HANDOFF.boost x the push for HANDOFF.boostS s)
 *  - on the beat: 'good', the push as usual
 *  - an off-beat tap is only a stride (the next green beat can still make it)
 *  - leaving the green without an on-beat tap: 'missed' (reported as the buggy leaves the zone): the old pusher keeps
 *    the bar, tired (HANDOFF.tired x the push), to the end of the next hill, and the next hill's pusher drops away.
 * 'early' / 'late' (a fumble: no push for HANDOFF.fumbleS s) are the old position-graded press (gradeHandoff), kept
 * for press() without a grade.
 * The other changes stay automatic: Hill 2 lets go at the free roll, and the Hill 3 pusher picks the buggy up in the
 * rollout. Bots, the 'auto' setting and remote racers don't call hand-offs: theirs is automatic, in the middle of
 * the zone (src/race/pushers.ts ownerAt).
 *
 * Pure (type-only imports): the browser and the Node tests run the same code.
 */

/** zone length (m): 45 ft (CMU Buggy rules, Definitions), the fallback when course.json has no `transitions` */
export const HANDOFF_ZONE = 13.72;
/** the zone's green (share of its length): a beat whose footfall lands here can hand off */
export const HANDOFF_GREEN: readonly [number, number] = [1 / 6, 5 / 6];
/** the HUD prompt shows from this far before a zone (m) */
export const HANDOFF_PROMPT = 45;

export const HANDOFF = {
  /** perfect: push multiplier and how long (s) */
  boost: 1.3,
  boostS: 1.0,
  /** early / late: the push lost while the new pusher fumbles the bar (s), and what's left of it */
  fumbleS: 0.5,
  fumble: 0,
  /** missed: the old pusher's push to the end of the next hill */
  tired: 0.7,
};

export type HandoffGrade = 'perfect' | 'good' | 'early' | 'late' | 'missed';

export interface HandoffZone {
  /** 't12', 't34', 't45' */
  id: string;
  /** the outgoing and incoming hill ids */
  from: string;
  to: string;
  /** the centre and the two lines (m along the course, Lane 1) */
  at: number;
  a: number;
  b: number;
  length: number;
  /** the lines' stagger per lane (m; Lane 2 is this much further along, Lane 3 twice) */
  lane: number;
  /** where the incoming hill ends (a missed hand-off's tired pusher pushes to here) */
  end: number;
  /** "Hill 1 -> 2" */
  label: string;
}

const num = (s: string) => s.replace(/^\D+/, '');

/**
 * The hand-off zones of a course, in course order: course.json's `transitions` when it has them, else one
 * HANDOFF_ZONE m zone centred on each boundary where a push section starts as the previous one ends.
 */
export function handoffZones(course: Course): HandoffZone[] {
  const hills = course.data.sections.filter((x) => x.kind === 'push').sort((a, b) => a.from - b.from);
  const hill = (id: string) => hills.find((h) => h.id === id);
  const out: HandoffZone[] = [];
  const add = (id: string, prevId: string, nextId: string, a: number, b: number, lane = 0) => {
    const next = hill(nextId);
    out.push({ id, from: prevId, to: nextId, at: (a + b) / 2, a, b, length: b - a, lane, end: next ? next.to : b, label: `Hill ${num(prevId)} -> ${num(nextId)}` });
  };
  const trans = course.data.transitions;
  if (trans?.length) {
    for (const t of trans) {
      if (!(t.to > t.from)) continue;
      // 't34' names Hill 3 -> Hill 4; otherwise the hills whose end / start are nearest the zone's lines
      const m = /^t(\d)(\d)$/i.exec(t.id);
      let prev = m && hill(`hill${m[1]}`), next = m && hill(`hill${m[2]}`);
      if (!prev || !next) {
        const near = (f: (h: (typeof hills)[number]) => number) => hills.reduce((best, h) => (Math.abs(f(h)) < Math.abs(f(best)) ? h : best), hills[0]);
        prev = near((h) => h.to - t.from);
        next = near((h) => h.from - t.to);
      }
      if (prev && next && prev !== next) add(t.id, prev.id, next.id, t.from, t.to, t.lane ?? 0);
    }
    return out.sort((x, y) => x.a - y.a);
  }
  for (let i = 1; i < hills.length; i++) {
    const prev = hills[i - 1], h = hills[i];
    if (Math.abs(h.from - prev.to) > 0.5) continue;
    add(`t${num(prev.id)}${num(h.id)}`, prev.id, h.id, h.from - HANDOFF_ZONE / 2, h.from + HANDOFF_ZONE / 2);
  }
  return out;
}

/** the zone containing s (Lane 1 lines), or null: the pushers push all through it */
export function zoneAt(zones: readonly HandoffZone[], s: number): HandoffZone | null {
  for (const z of zones) if (s >= z.a && s <= z.b) return z;
  return null;
}

/** `zones` for a racer in `lane` (0-based): the lines staggered by each zone's `lane` m per lane */
export function zonesForLane(zones: readonly HandoffZone[], lane: number): HandoffZone[] {
  return zones.map((z) => {
    const d = z.lane * lane;
    return d ? { ...z, at: z.at + d, a: z.a + d, b: z.b + d } : z;
  });
}

/** Grade a press at s (m) in `zone`; null outside it. */
export function gradeHandoff(zone: HandoffZone, s: number): HandoffGrade | null {
  if (s < zone.a || s > zone.b) return null;
  const d = (s - zone.a) / zone.length - 0.5;
  if (Math.abs(d) <= 1 / 6) return 'perfect';
  if (Math.abs(d) <= 1 / 3) return 'good';
  return d < 0 ? 'early' : 'late';
}

/**
 * A stride tap as a hand-off: `sBeat` is where the buggy is at the beat's footfall (m), `offset` the tap's time from
 * that footfall (s, rhythm.ts beatOffset), `perfect` / `window` the on-beat windows at this cadence (s, rhythm.ts
 * perfectFor / windowFor). 'perfect' / 'good' when the footfall is in the green and the tap on the beat; null
 * otherwise (only a stride).
 */
export function gradeBeatHandoff(zone: HandoffZone, sBeat: number, offset: number, perfect: number, window: number): HandoffGrade | null {
  const u = (sBeat - zone.a) / zone.length;
  if (u < HANDOFF_GREEN[0] || u > HANDOFF_GREEN[1]) return null;
  const d = Math.abs(offset);
  if (d <= perfect) return 'perfect';
  if (d <= window) return 'good';
  return null;
}

/** what the race does with a result: the push multiplier and how long it lasts (s; Infinity = to the hill's end) */
export function handoffEffect(g: HandoffGrade): { mul: number; s: number } {
  if (g === 'perfect') return { mul: HANDOFF.boost, s: HANDOFF.boostS };
  if (g === 'early' || g === 'late') return { mul: HANDOFF.fumble, s: HANDOFF.fumbleS };
  if (g === 'missed') return { mul: HANDOFF.tired, s: Infinity };
  return { mul: 1, s: 0 };
}

export interface HandoffEvent { zone: HandoffZone; grade: HandoffGrade }

/**
 * One run's hand-offs: which zone the buggy is in, the presses and their grades, who has the bar (`holder`) and
 * the push multiplier now (`mul`). Feed it the racer's progress every step (`update`) and the presses (`press`).
 */
export class HandoffTracker {
  /** the zones for the racer's lane (setLane) */
  zones: HandoffZone[];
  private readonly base: HandoffZone[];
  /** per zone (same order): the grade, or null while not reached / skipped by a jump */
  readonly results: (HandoffGrade | null)[];
  /** the zone the buggy is in or approaching next (index), zones.length when past them all */
  index = 0;
  /** a hill's pusher carrying on past their hill after a missed hand-off (and where that ends, m) */
  carry: string | null = null;
  private carryEnd = 0;
  /** the press in the current zone happened (its grade is in results) */
  private pressed = false;
  /** the effect of the last result: multiplier until (s, the caller's clock) */
  private effMul = 1;
  private effUntil = -Infinity;

  constructor(zones: HandoffZone[]) {
    this.zones = this.base = zones;
    this.results = zones.map(() => null);
  }

  /** the racer's grid lane (0-based; three abreast, so lane 3 is Lane 1 again): each zone's lines staggered for it */
  setLane(lane: number) {
    this.zones = zonesForLane(this.base, lane % 3);
  }

  reset() {
    this.results.fill(null);
    this.index = 0;
    this.carry = null;
    this.pressed = false;
    this.effMul = 1;
    this.effUntil = -Infinity;
  }

  /** a jump (debug placement): zones behind s are skipped (no result), a zone s is in starts over */
  seek(s: number) {
    this.reset();
    while (this.index < this.zones.length && s > this.zones[this.index].b) this.index++;
  }

  /** the zone the buggy is in at s, or null */
  inZone(s: number): HandoffZone | null {
    const z = this.zones[this.index];
    return z && s >= z.a && s <= z.b && !this.pressed ? z : null;
  }

  /** the next zone not yet passed (for the HUD prompt), or null */
  get next(): HandoffZone | null { return this.zones[this.index] ?? null; }

  /** Progress to s (m). Returns a 'missed' event when the buggy leaves a zone without a press. */
  update(s: number): HandoffEvent | null {
    const z = this.zones[this.index];
    // a tired pusher lets go at the end of their extra hill (or carries on into the next zone until its press)
    if (this.carry && s >= this.carryEnd && !(z && s >= z.a)) this.carry = null;
    if (!z || s <= z.b) return null;
    const i = this.index++;
    const was = this.pressed;
    this.pressed = false;
    if (was) return null;
    this.results[i] = 'missed';
    // the old pusher (or one already carrying on) keeps the bar to the end of the next hill
    this.carry = this.carry ?? z.from;
    this.carryEnd = z.end;
    this.effMul = 1;
    this.effUntil = -Infinity;
    return { zone: z, grade: 'missed' };
  }

  /**
   * A hand-off at s (m), time t (s), graded `grade` (a stride on a green beat: gradeBeatHandoff), or by where in the
   * zone when no grade is given: the event, or null outside a zone (or handed off already).
   */
  press(s: number, t: number, grade?: HandoffGrade): HandoffEvent | null {
    const z = this.inZone(s);
    if (!z) return null;
    const g = grade ?? gradeHandoff(z, s)!;
    this.results[this.index] = g;
    this.pressed = true;
    this.carry = null;
    const e = handoffEffect(g);
    this.effMul = e.mul;
    this.effUntil = t + e.s;
    return { zone: z, grade: g };
  }

  /** the push multiplier at time t (s) */
  mul(t: number): number {
    if (this.carry) return HANDOFF.tired;
    return t < this.effUntil ? this.effMul : 1;
  }

  /** a fumble is on (the new pusher reaching for the bar) at time t */
  fumbling(t: number): boolean { return t < this.effUntil && this.effMul < 1 && !this.carry; }

  /**
   * The hill whose pusher has the bar at s, when the hand-offs decide it: the old pusher while a zone waits for the
   * press, the new one once pressed (to the end of their hill), a tired one carrying on after a miss; null = the usual
   * rule (src/race/pushers.ts ownerAt).
   */
  holder(s: number): string | null {
    const z = this.zones[this.index];
    // (past the zone's end but before update() has called the miss: already the old pusher's)
    if (z && s >= z.a) return this.pressed ? z.to : this.carry ?? z.from;
    if (this.carry) return this.carry;
    // a hand-off made: the new pusher has it to the end of their hill (whatever the section data says in between)
    const p = this.zones[this.index - 1];
    return p && this.results[this.index - 1] !== 'missed' && this.results[this.index - 1] != null && s < p.end ? p.to : null;
  }

  /** the next hill's pusher who gave up after a miss (dropped by the drawn crew), or null */
  get dropped(): string | null {
    if (!this.carry) return null;
    for (let i = this.index - 1; i >= 0; i--) if (this.results[i] === 'missed') return this.zones[i].to;
    return null;
  }
}
