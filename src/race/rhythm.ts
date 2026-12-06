/**
 * Stride rhythm: while a pusher has the bar, the racer taps STRIDE_KEY on each of the pusher's footfalls, and how
 * well they keep time sets how hard the pusher drives (the push force's `effort`, src/race/physics.ts).
 *
 * The beat is the pusher's own: StrideClock is the stride the drawn pusher runs to (src/race/pushers.ts pins the
 * avatar's run clip to `clipPhase`), and a footfall is each whole step of the clock. In the run clip
 * (blender/characters/src/build_student.py pose_run, measured on the exported glb: the foot_L bone's height over the
 * cycle) the left foot comes down onto its low stance plateau at FOOTFALL_PHASE of the cycle (within 1.5 cm of its
 * lowest; lowest at 0.275, off the ground again by 0.375), the right half a cycle later; so step k lands the left
 * foot at clip phase FOOTFALL_PHASE + k / 2 (k even) and the right at + 1/2 (k odd). The cadence follows the buggy's speed
 * (`cadence`): a slow beat as Hill 1 pushes off from standing, quicker as it gets going.
 *
 * Scoring (RhythmMeter), per footfall: each footfall owns the taps nearest to it (half an interval either side).
 *  - one tap within windowFor(interval) of the footfall: on the beat ('perfect' within perfectFor(interval), else 'good')
 *  - no tap: 'miss'; a tap but off the window, or two or more taps (mashing): 'off'
 * Each graded footfall moves `effort` a share (RHYTHM.rate) of the way to its target: RHYTHM.top for perfect,
 * RHYTHM.good for good, RHYTHM.floor for a miss or an off-beat. So mashing (two taps every beat) is exactly as good as
 * not tapping at all, and steady perfect timing pushes a little harder than the default effort (1, the bots' and
 * the 'auto' setting's).
 *
 * Pure (no imports): the browser and the Node tests run the same code. Allocation-free per call.
 */

export const RHYTHM = {
  /** s either side of a footfall that count as on the beat (at most `windowShare` of the interval: windowFor) */
  window: 0.15,
  windowShare: 0.3,
  /** s either side: perfect (at most `perfectShare` of the interval) */
  perfect: 0.07,
  perfectShare: 0.12,
  /** effort targets: perfect, good, and missed / off-beat */
  top: 1.1,
  good: 1.04,
  floor: 0.6,
  /** share of the way to a footfall's target each graded footfall moves the effort */
  rate: 0.3,
  /** effort at the start of a run */
  start: 1,
};

/** s either side of a footfall that count as on the beat, at a footfall interval of `interval` s (narrower at a sprint) */
export function windowFor(interval: number): number { return Math.min(RHYTHM.window, RHYTHM.windowShare * interval); }
/** s either side of a footfall that count as perfect */
export function perfectFor(interval: number): number { return Math.min(RHYTHM.perfect, RHYTHM.perfectShare * interval); }

/**
 * The racer taps on every BEAT_STEPS-th footfall of the pusher (the feet alternate, so the beat does too), not on
 * every one: 0.48 taps/s from standing to 1.02 at the pushers' sprint.
 */
export const BEAT_STEPS = 3;
/** is the stride clock's step k a beat (a footfall the racer taps)? */
export function isBeat(k: number): boolean { return ((k % BEAT_STEPS) + BEAT_STEPS) % BEAT_STEPS === 0; }

/**
 * A tap now, against the nearest beat of a stride clock at `step` with the buggy at speed v: the signed time to that
 * beat's footfall (s; + = the tap is after it, - = before). Used to grade a tap at once (the hand-off: handoff.ts);
 * the rhythm meter grades the same taps a footfall later.
 */
export function beatOffset(step: number, v: number): number {
  const rate = cadence(v);
  const kb = Math.floor(step / BEAT_STEPS) * BEAT_STEPS;
  const after = (step - kb) / rate, before = (kb + BEAT_STEPS - step) / rate;
  return after <= before ? after : -before;
}

/** the key the racer taps on the footfalls (KeyboardEvent.code) */
export const STRIDE_KEY = 'KeyW';

/** The effort of a pusher nobody times: bots, remote racers, the 'auto' setting (the push force as it always was). */
export const DEFAULT_EFFORT = 1;

/** Run-clip phase of the left foot's footfall (the right lands half a cycle later). */
export const FOOTFALL_PHASE = 0.23;

/** footfalls per second at buggy speed v (m/s): 1.44 from standing to 3.06 at the pushers' sprint (long, loping strides) */
export const CADENCE = { base: 1.44, perMs: 0.198, max: 3.06 };
export function cadence(v: number): number {
  return Math.min(CADENCE.max, CADENCE.base + CADENCE.perMs * Math.max(0, v));
}

export type BeatGrade = 'perfect' | 'good' | 'off' | 'miss';

/** The pusher's stride: a continuous step count, a footfall at each whole step. */
export class StrideClock {
  /** steps run (a footfall at each integer) */
  step = 0;

  reset() { this.step = 0; }

  /**
   * Run `dt` s at buggy speed `v`. Returns how long ago (s, 0..dt) a footfall landed in this interval, or -1 when
   * none did (at most one per call for dt under 1 / CADENCE.max s; longer calls report the last).
   */
  advance(dt: number, v: number): number {
    if (dt <= 0) return -1;
    const rate = cadence(v);
    const s0 = this.step, s1 = s0 + rate * dt;
    this.step = s1;
    const k = Math.floor(s1);
    if (k <= Math.floor(s0)) return -1;
    return (s1 - k) / rate;
  }

  /** the clock's phase in the run clip (0..1) */
  get clipPhase(): number {
    const p = (this.step / 2 + FOOTFALL_PHASE) % 1;
    return p < 0 ? p + 1 : p;
  }

  /** 0 = the left foot lands on the next footfall, 1 = the right */
  get nextFoot(): 0 | 1 { return (Math.floor(this.step) + 1) % 2 === 0 ? 0 : 1; }

  /** seconds between footfalls at speed v */
  static interval(v: number): number { return 1 / cadence(v); }
  /** s between beats (the footfalls the racer taps: BEAT_STEPS apart) at buggy speed v */
  static beatInterval(v: number): number { return BEAT_STEPS / cadence(v); }
}

const MAX_PENDING = 8;

/** Times the racer's taps against the footfalls and keeps the effort (see the module comment). */
export class RhythmMeter {
  effort = RHYTHM.start;
  /** consecutive footfalls on the beat, and off it / missed */
  streak = 0;
  missStreak = 0;
  best = 0;
  perfects = 0;
  goods = 0;
  offs = 0;
  misses = 0;
  /** the last graded footfall: its grade, when it was graded (s), and the tap's offset from the footfall (s) */
  lastGrade: BeatGrade | null = null;
  lastAt = -1e9;
  lastOffset = 0;
  /** the last tap (s): the HUD flashes it */
  lastTap = -1e9;

  /** the footfall being collected: its time (s; NaN before the first) and the step interval then */
  private beatT = NaN;
  private beatI = 0.5;
  private beatTaps = 0;
  private beatBest = Infinity;
  /** taps not yet given to a footfall (before the next one arrives) */
  private readonly pending = new Float64Array(MAX_PENDING);
  private nPending = 0;

  reset(effort = RHYTHM.start) {
    this.effort = effort;
    this.streak = this.missStreak = this.best = this.perfects = this.goods = this.offs = this.misses = 0;
    this.lastGrade = null;
    this.lastAt = this.lastTap = -1e9;
    this.lastOffset = 0;
    this.beatT = NaN;
    this.beatTaps = 0;
    this.beatBest = Infinity;
    this.nPending = 0;
  }

  /** A tap at time t (s). Taps arrive in time order. */
  tap(t: number) {
    this.lastTap = t;
    // after the current footfall and within half an interval of it: that footfall's; else wait for the next one
    if (!Number.isNaN(this.beatT) && t >= this.beatT && t < this.beatT + this.beatI / 2) this.give(t);
    else if (this.nPending < MAX_PENDING) this.pending[this.nPending++] = t;
    else { this.pending.copyWithin(0, 1); this.pending[MAX_PENDING - 1] = t; }
  }

  /** A footfall at time t (s), `interval` s since the last at the current cadence. Grades the previous footfall. */
  footfall(t: number, interval: number) {
    const mid = Number.isNaN(this.beatT) ? -Infinity : (this.beatT + t) / 2;
    // the waiting taps: before the midpoint the previous footfall's, after it this one's
    let i = 0;
    for (; i < this.nPending && this.pending[i] < mid; i++) if (!Number.isNaN(this.beatT)) this.give(this.pending[i]);
    const rest0 = i;
    if (!Number.isNaN(this.beatT)) this.grade(t);
    this.beatT = t;
    this.beatI = Math.max(0.05, interval);
    this.beatTaps = 0;
    this.beatBest = Infinity;
    for (let j = rest0; j < this.nPending; j++) if (this.pending[j] >= t - this.beatI / 2) this.give(this.pending[j]);
    this.nPending = 0;
  }

  /** The push ends (a free roll, the finish) at time t: grade the footfall being collected; stray taps are dropped. */
  end(t: number) {
    if (!Number.isNaN(this.beatT)) {
      for (let i = 0; i < this.nPending; i++) if (this.pending[i] < this.beatT + this.beatI / 2) this.give(this.pending[i]);
      this.grade(t);
    }
    this.beatT = NaN;
    this.nPending = 0;
  }

  /** Is the tap at time t on the beat of the footfall collecting now (for the HUD's flash before it's graded)? */
  onBeat(t: number): boolean {
    return !Number.isNaN(this.beatT) && Math.abs(t - this.beatT) <= windowFor(this.beatI) && this.beatTaps <= 1;
  }

  private give(t: number) {
    this.beatTaps++;
    const d = t - this.beatT;
    if (Math.abs(d) < Math.abs(this.beatBest)) this.beatBest = d;
  }

  private grade(now: number) {
    const n = this.beatTaps, d = Math.abs(this.beatBest);
    const g: BeatGrade = n === 0 ? 'miss' : n > 1 || d > windowFor(this.beatI) ? 'off' : d <= perfectFor(this.beatI) ? 'perfect' : 'good';
    const target = g === 'perfect' ? RHYTHM.top : g === 'good' ? RHYTHM.good : RHYTHM.floor;
    this.effort += (target - this.effort) * RHYTHM.rate;
    if (g === 'perfect' || g === 'good') {
      this.streak++;
      this.missStreak = 0;
      this.best = Math.max(this.best, this.streak);
      if (g === 'perfect') this.perfects++; else this.goods++;
    } else {
      this.streak = 0;
      this.missStreak++;
      if (g === 'off') this.offs++; else this.misses++;
    }
    this.lastGrade = g;
    this.lastAt = now;
    this.lastOffset = n ? this.beatBest : 0;
  }
}

/**
 * The drawn pusher's form from the rhythm: +1 driving hard (a long streak on the beat), -1 losing their stride
 * (a run of misses), 0 in between or when nobody times them.
 */
export function pusherForm(m: RhythmMeter): number {
  if (m.streak >= 4) return Math.min(1, (m.streak - 3) / 6);
  if (m.missStreak >= 2) return -Math.min(1, (m.missStreak - 1) / 3);
  return 0;
}
