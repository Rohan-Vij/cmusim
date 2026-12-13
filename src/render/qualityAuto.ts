import type { Quality } from './quality';

/**
 * The graphics-quality choice and Auto's step-down, as pure logic (no DOM, storage or WebGL: unit-tested by
 * src/render/tests/qualityAuto.test.mjs). The runtime around it is src/render/qualityControl.ts.
 *
 * Which preset a session starts at (resolveStartQuality):
 *   1. ?quality= in the URL (low | medium | high | ultra; cinema runs ultra's content)
 *   2. the choice saved by the picker (localStorage LS_CHOICE: 'auto' or a preset)
 *   3. Auto: the detected preset (phones / tablets and integrated GPUs low, other GPUs high; src/render/gpuTier.ts),
 *      capped by the level Auto stepped down to earlier this session (sessionStorage SS_STEPPED), so a reload
 *      doesn't start high again and stutter
 *
 * Auto's step-down (StepDown): only while the choice is Auto. A smoothed frame time slower than STEP_DOWN.fps for
 * STEP_DOWN.holdS seconds in a row steps down one preset (ultra → high → medium → low, never below low), at most one
 * step per STEP_DOWN.cooldownS. Nothing counts during STEP_DOWN.graceS after load, a quality change, a teleport or a
 * hidden tab, or while something blocks measuring (a panel open, a switch compiling); a lone long frame (a compile
 * stall) is skipped. Never steps up; on low at a steady STEP_DOWN.hintFps for STEP_DOWN.hintS it raises a one-time hint.
 */

export type QualityChoice = 'auto' | Quality;

/** presets from cheapest to dearest (a local copy: this module imports nothing at runtime) */
export const QUALITY_ORDER: readonly Quality[] = ['low', 'medium', 'high', 'ultra'];
export const CHOICES: readonly QualityChoice[] = ['auto', ...QUALITY_ORDER];

/** localStorage: the picker's choice ('auto' or a preset) */
export const LS_CHOICE = 'cmusim:quality';
/** sessionStorage: the preset Auto stepped down to this session */
export const SS_STEPPED = 'cmusim:quality:stepped';
/** localStorage: the "running smoothly, try medium" hint was shown */
export const LS_HINTED = 'cmusim:quality:hinted';

export const STEP_DOWN = {
  /** step down when the smoothed frame rate stays below this … */
  fps: 24,
  /** … for this many seconds of measured frames in a row */
  holdS: 5,
  /** seconds ignored after load, a quality change, a teleport, a hidden tab, a long frame or a panel closing */
  graceS: 10,
  /** at most one step per this many seconds */
  cooldownS: 30,
  /** a frame longer than this (s) after a normal one is a stall (a shader compile, a hero streaming in, GC), not
   *  slowness: skipped. Two or more in a row are slowness (a machine at 1 fps), and count */
  stallS: 1,
  /** a gap longer than this (s) between frames (a hidden tab, a debugger, sleep) restarts the grace */
  gapS: 10,
  /** smoothing time constant of the frame time (s) */
  tauS: 1,
  /** frame times fed to the smoothing are clamped to this (s), so one hitch can't swing it */
  clampS: 0.25,
  /** the one-time hint: on low at this frame rate or better … */
  hintFps: 57,
  /** … for this many seconds in a row */
  hintS: 60,
};
export type StepDownConfig = typeof STEP_DOWN;

export const isChoice = (v: unknown): v is QualityChoice => typeof v === 'string' && (CHOICES as readonly string[]).includes(v);
export const isPreset = (v: unknown): v is Quality => typeof v === 'string' && (QUALITY_ORDER as readonly string[]).includes(v);
export const rank = (q: Quality) => QUALITY_ORDER.indexOf(q);
/** the cheaper of two presets */
export const minQuality = (a: Quality, b: Quality): Quality => (rank(a) <= rank(b) ? a : b);
/** one preset cheaper, or null on low */
export const stepBelow = (q: Quality): Quality | null => (rank(q) > 0 ? QUALITY_ORDER[rank(q) - 1] : null);

export interface StartInputs {
  /** ?quality= (null when absent) */
  url: string | null;
  /** localStorage LS_CHOICE */
  saved: string | null;
  /** sessionStorage SS_STEPPED */
  stepped: string | null;
  /** what Auto detects for this device (src/render/quality.ts detectQuality) */
  detected: Quality;
}

export interface StartQuality {
  /** the preset to start at */
  quality: Quality;
  /** what the picker shows: 'auto' or the manual preset (the URL's, when it set one) */
  choice: QualityChoice;
  /** where it came from */
  source: 'url' | 'saved' | 'auto';
  /** what Auto resolves to now (detected, capped by this session's step-down) */
  auto: Quality;
}

/** What Auto resolves to: the detected preset, capped by the level it stepped down to this session. */
export function autoLevel(detected: Quality, stepped: string | null): Quality {
  return isPreset(stepped) ? minQuality(detected, stepped) : detected;
}

/** Precedence: ?quality= > the saved choice > Auto (detected, capped by this session's step-down). */
export function resolveStartQuality(i: StartInputs): StartQuality {
  const auto = autoLevel(i.detected, i.stepped);
  const url = i.url === 'cinema' ? 'ultra' : i.url;
  if (isPreset(url)) return { quality: url, choice: url, source: 'url', auto };
  if (isPreset(i.saved)) return { quality: i.saved, choice: i.saved, source: 'saved', auto };
  return { quality: auto, choice: 'auto', source: i.saved === 'auto' ? 'saved' : 'auto', auto };
}

export type StepDownEvent = 'step' | 'hint' | null;

/**
 * Auto's step-down state machine. Feed it every rendered frame with sample(); it answers 'step' (switch to
 * `target`), 'hint' (once: plenty of headroom on low) or null. Allocation-free. The caller applies the step and calls
 * hold() when the switch finishes (and on teleports, visibility changes, panels closing), and passes blocked = true
 * while measuring makes no sense (a panel open, a switch compiling, a hidden tab).
 */
export class StepDown {
  readonly cfg: StepDownConfig;
  /** smoothed frame time (s); 0 = no sample yet */
  frameS = 0;
  /** seconds in a row below cfg.fps (counted only outside the grace) */
  slowS = 0;
  /** seconds in a row at cfg.hintFps or better on low */
  fastS = 0;
  /** frames skipped as stalls, and grace restarts (diagnostics) */
  stalls = 0;
  holds = 0;
  /** the preset the step would go to (valid when sample() returned 'step') */
  target: Quality = 'low';
  private graceUntil: number;
  private lastStall = false;
  private lastStep = -Infinity;
  private hinted: boolean;

  constructor(now: number, cfg: StepDownConfig = STEP_DOWN, hinted = false) {
    this.cfg = cfg;
    this.graceUntil = now + cfg.graceS;
    this.hinted = hinted;
  }

  /** Restart the grace: nothing counts for cfg.graceS from `now` (a quality change finished, a teleport …). */
  hold(now: number) {
    this.graceUntil = Math.max(this.graceUntil, now + this.cfg.graceS);
    this.holds++;
    this.slowS = 0;
    this.fastS = 0;
  }

  /** seconds of grace left at `now` */
  graceLeft(now: number) { return Math.max(0, this.graceUntil - now); }

  /** smoothed frames per second (0 before the first sample) */
  get fps() { return this.frameS > 0 ? 1 / this.frameS : 0; }

  /**
   * One rendered frame: `now` (s) when it started, `dt` (s) since the previous one, `current` the active preset,
   * `blocked` while measuring is off (it holds the grace open).
   */
  sample(now: number, dt: number, current: Quality, blocked: boolean): StepDownEvent {
    const c = this.cfg;
    if (blocked || !(dt > 0)) { this.hold(now); return null; }
    if (dt > c.gapS) { this.hold(now); return null; } // a gap: a hidden tab, a debugger, the machine asleep
    const stall = dt > c.stallS;
    if (stall && !this.lastStall) { this.lastStall = true; this.stalls++; return null; } // a lone stall: not the frame rate
    this.lastStall = stall;
    const d = Math.min(dt, c.clampS);
    this.frameS = this.frameS > 0 ? this.frameS + (d - this.frameS) * Math.min(1, d / c.tauS) : d;
    if (now < this.graceUntil) { this.slowS = 0; this.fastS = 0; return null; }

    if (this.frameS > 1 / c.fps) this.slowS += Math.min(dt, c.gapS);
    else this.slowS = 0;
    if (this.slowS >= c.holdS) {
      const next = stepBelow(current);
      if (next && now - this.lastStep >= c.cooldownS) {
        this.lastStep = now;
        this.target = next;
        this.hold(now);
        return 'step';
      }
      this.slowS = c.holdS; // on low, or cooling down: keep the condition, check again later
    }

    if (current === 'low' && !this.hinted && this.frameS <= 1 / c.hintFps) {
      this.fastS += d;
      if (this.fastS >= c.hintS) { this.hinted = true; return 'hint'; }
    } else this.fastS = 0;
    return null;
  }
}

const TITLE: Record<Quality, string> = { low: 'Low', medium: 'Medium', high: 'High', ultra: 'Ultra' };
export const qualityTitle = (q: Quality) => TITLE[q];

/** The picker's name for a choice: 'Auto (low)' for Auto (with what it resolved to), else the preset's name. */
export function choiceLabel(choice: QualityChoice, auto: Quality): string {
  return choice === 'auto' ? `Auto (${auto})` : TITLE[choice];
}
