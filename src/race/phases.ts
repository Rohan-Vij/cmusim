import type { Course } from './core';

/**
 * Race phases: the stretches of the Sweepstakes a racer goes through, in order, with the callout each one
 * announces (the banner over the screen) and the label the race HUD shows while in it.
 *
 * Every boundary comes from the course definition (data/race/course.json): the hill sections (hill1..hill5), the
 * freeroll section, the Chute's flagger and Window 0 (`chute.flag`, `chute.window0`, also the 'chute' section) and
 * the finish. Two are derived: the Chute's turn-in, where the centre line starts bending into the apex (`chuteTurnIn`:
 * the last point before `chute.apex` with less than 1/100 m of curvature, 19 m before it on this course), and the
 * final push, FINAL_PUSH m before the finish line. The start (Hill 1) is called at the go signal; the finish, a DNF
 * and a DSQ are called by the race controller (src/race/session.ts) from the race state.
 *
 * Pure (type-only imports): the browser and Node tests run the same code.
 */

export type PhaseKind = 'push' | 'roll' | 'end';

export interface RacePhase {
  id: string;
  /** arc length (m along the course) where the phase begins; the start fires at the go signal instead */
  at: number;
  /** callout title and its sub-line */
  title: string;
  sub: string;
  /** what the race HUD shows while in it */
  label: string;
  kind: PhaseKind;
}

/** How far past a boundary the racer must be before its phase counts (m): checkpoint jitter never fires it twice. */
export const PHASE_HYSTERESIS = 1.0;
/** A boundary only counts within this far of the centre line beyond the road edge (m): no phases from off the map. */
export const PHASE_NEAR = 12;

/** The final push: the last stretch of Hill 5 before the finish line (m), where the finish gantry is in plain view. */
export const FINAL_PUSH = 60;

/** Where the line starts bending into the Chute's apex (m). */
export function chuteTurnIn(course: Course): number {
  const { apex, flag } = course.data.chute;
  let s = apex;
  while (s > flag && Math.abs(course.curvature(s)) > 0.01) s -= 1;
  return s;
}

/**
 * Where a rollout got to, in the club's terms (data/race/RESEARCH.md "Section 5"): Porter Hall's windows along Frew
 * St, Window n at `chute.window1` + `chute.windowPitch` (n - 1), Window 0 the driveway edge before them; past the
 * west wing's 11 bays, "the stairs" (the spine's front stair, `marks.porterSpine` ± 6 m). Null before Window 0,
 * beyond the stairs, or without the window data.
 */
export function rolloutMark(course: Course, s: number): string | null {
  const { window0, window1, windowPitch = 3.6 } = course.data.chute;
  if (window1 == null || s < window0) return null;
  const n = Math.max(0, Math.floor((s - window1) / windowPitch) + 1);
  if (n <= 11) return `Window ${n}`;
  const stairs = course.data.marks?.porterSpine;
  return stairs != null && Math.abs(s - stairs) <= 6 ? 'the stairs' : null;
}

/** The phase list for a course, in race order. */
export function racePhases(course: Course): RacePhase[] {
  const sec = (id: string) => course.data.sections.find((x) => x.id === id);
  const at = (id: string, fallback: number) => sec(id)?.from ?? fallback;
  const { flag, window0 } = course.data.chute;
  const out: RacePhase[] = [
    { id: 'hill1', at: course.start, title: 'START', sub: 'Hill 1: the pushers are away up Tech St', label: 'Hill 1', kind: 'push' },
    { id: 'hill2', at: at('hill2', course.start + 111), title: 'HILL 2', sub: 'hand-off at the stop sign: over the crest', label: 'Hill 2', kind: 'push' },
    { id: 'freeroll', at: at('freeroll', course.start + 176), title: 'FREE ROLL', sub: 'the pusher lets go: Schenley Drive', label: 'Free roll', kind: 'roll' },
    { id: 'chuteflag', at: flag, title: 'CHUTE AHEAD', sub: "the flagger's up: brake, set up wide", label: 'Chute flag', kind: 'roll' },
    { id: 'chute', at: chuteTurnIn(course), title: 'THE CHUTE', sub: 'hard right onto Frew', label: 'The Chute', kind: 'roll' },
    { id: 'rollout', at: window0, title: 'ROLLOUT', sub: 'Window 0: along Porter Hall', label: 'Rollout', kind: 'roll' },
    { id: 'hill3', at: at('hill3', window0 + 36), title: 'HILL 3', sub: 'pushers on: up Frew past Porter', label: 'Hill 3', kind: 'push' },
    { id: 'hill4', at: at('hill4', window0 + 104), title: 'HILL 4', sub: 'hand-off along Baker Hall', label: 'Hill 4', kind: 'push' },
    { id: 'hill5', at: at('hill5', window0 + 227), title: 'HILL 5', sub: 'last hand-off: past Hunt Library', label: 'Hill 5', kind: 'push' },
    { id: 'final', at: course.finish - FINAL_PUSH, title: 'FINAL PUSH', sub: 'the line in front of CFA: everything left', label: 'Final push', kind: 'push' },
  ];
  return out.sort((a, b) => a.at - b.at);
}

/**
 * Tracks the racer's phase from their progress along the course. Phases only move forward and each fires once per
 * run: a phase begins when the racer is PHASE_HYSTERESIS m past its boundary and within PHASE_NEAR m of the road,
 * so rolling back over a boundary, projection jitter at a checkpoint or a detour off the course never repeats or
 * skips a callout (a racer who comes back to the line further on gets the phases they missed, in order).
 */
export class PhaseTracker {
  readonly phases: RacePhase[];
  /** index of the current phase, -1 before the go signal */
  index = -1;

  constructor(phases: RacePhase[]) {
    this.phases = phases;
  }

  get current(): RacePhase | null { return this.index >= 0 ? this.phases[this.index] : null; }

  reset() { this.index = -1; }

  /** The go signal: the first phase (Hill 1). Returns it, or null when already past it. */
  go(): RacePhase | null {
    if (this.index >= 0) return null;
    this.index = 0;
    return this.phases[0];
  }

  /**
   * Progress `s` (m along the course) at `offLine` m beyond the road edge (negative = on the road). Returns the
   * phases begun by this update, in order (usually none, at most one at racing speed).
   */
  update(s: number, offLine = 0): RacePhase[] {
    if (this.index < 0 || offLine > PHASE_NEAR) return [];
    const fired: RacePhase[] = [];
    while (this.index + 1 < this.phases.length && s >= this.phases[this.index + 1].at + PHASE_HYSTERESIS) {
      this.index++;
      fired.push(this.phases[this.index]);
    }
    return fired;
  }

  /** Test hook: put the tracker in the phase that contains `s` (no callout). */
  seek(s: number) {
    this.index = 0;
    while (this.index + 1 < this.phases.length && s >= this.phases[this.index + 1].at + PHASE_HYSTERESIS) this.index++;
  }
}
