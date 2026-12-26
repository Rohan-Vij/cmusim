import type { Quality } from './quality';

/**
 * The graphics-quality choice and Auto's step-down, as pure logic (no DOM, storage or WebGL: unit-tested by
 * src/render/tests/qualityAuto.test.mjs). The runtime around it is src/render/qualityControl.ts.
 *
 * Which preset a session starts at (resolveStartQuality):
 *   1. ?quality= in the URL (low | medium | high | ultra; cinema runs ultra's content)
 *   2. the choice saved by the picker (localStorage LS_CHOICE: 'auto' or a preset)
 *   3. Auto: the preset measured on this device with this build (localStorage LS_MEASURED), else the detected one
 *      (phones / tablets and older integrated GPUs low, newer integrated ones medium, others high; src/render/gpuTier.ts), capped by the level Auto
 *      stepped down to earlier this session (sessionStorage SS_STEPPED), so a reload doesn't start high again and stutter
 *
 * Measured Auto (AUTO, nextPreset): once the scene's shaders are all ready and the player is still or paused,
 * the running preset's frame is timed around the current position (CPU, and CPU + GPU to completion), next to the game's
 * own time per frame (people, traffic, physics). AUTO.cost predicts the other presets from it. Auto moves up one preset at
 * a time, only when the prediction clears AUTO.upFps, and measures again there; it moves down when the running preset
 * itself measures under AUTO.keepFps: the best preset that holds about 30 fps. The gap between the two, one step per
 * measurement, and a ceiling under any preset that failed on this device (AUTO.retryDays) keep it from oscillating.
 *
 * Auto's step-down (StepDown): only while the choice is Auto. A smoothed frame time slower than STEP_DOWN.fps for
 * STEP_DOWN.holdS seconds in a row steps down one preset (ultra → high → medium → low, never below low), at most one
 * step per STEP_DOWN.cooldownS. Nothing counts during STEP_DOWN.graceS after load, a quality change, a teleport or a
 * hidden tab, or while something blocks measuring (a panel open, a switch compiling); a lone long frame (a compile
 * stall) is skipped.
 */

export type QualityChoice = 'auto' | Quality;

/** presets from cheapest to dearest (a local copy: this module imports nothing at runtime) */
export const QUALITY_ORDER: readonly Quality[] = ['low', 'medium', 'high', 'ultra'];
export const CHOICES: readonly QualityChoice[] = ['auto', ...QUALITY_ORDER];

/** localStorage: the picker's choice ('auto' or a preset) */
export const LS_CHOICE = 'cmusim:quality';
/** sessionStorage: the preset Auto stepped down to this session */
export const SS_STEPPED = 'cmusim:quality:stepped';
/** localStorage: what Auto measured on this device (MeasuredRecord as JSON) */
export const LS_MEASURED = 'cmusim:quality:measured';

/** Every number of the measured Auto. Tune here. */
export const AUTO = {
  /** cost of a frame relative to low, at the same window size: CPU ms and GPU ms, as the probe sees them (Ryzen 4750U at
   *  1080p, people and traffic on, Forbes and above campus, 2026-12-26; medium's is the former
   *  medium's 1.5 less what its cuts saved, ultra's an estimate: Auto never picks it) */
  cost: {
    low: { cpu: 1, gpu: 1 },
    medium: { cpu: 1.25, gpu: 1.45 },
    high: { cpu: 1.45, gpu: 1.6 },
    ultra: { cpu: 1.6, gpu: 4 },
  } as Record<Quality, { cpu: number; gpu: number }>,
  /** a dearer preset is taken when it is predicted to run at this rate or better … */
  upFps: 33,
  /** … and the running one is left for the next cheaper when it measures below this */
  keepFps: 27,
  /** ms per frame that neither the probe nor the game's own time shows (moving shadows, the browser) */
  extraMs: 2,
  /** the part of the CPU's submission during which the GPU isn't drawing yet: GPU ms = total - this x CPU */
  lead: 0.5,
  /** days until a preset that failed here is tried again (a new build tries at once) */
  retryDays: 7,
  /** a raise counts as good once the new preset has run this long (s); until then the store says it failed */
  trialS: 20,
  /** the dearest preset Auto picks (ultra stays opt-in) */
  max: 'high' as Quality,
  /** drawn pixels may change by this factor before a stored result is measured again */
  pixels: 1.4,
  /** seconds between a change (or a measurement that changed nothing) and the next measurement, times 2 per quiet one */
  againS: 45,
  /** the camera must have been still this long (s), or the game paused, for a probe or a step up */
  stillS: 3,
  /** frames timed per probe (the first is dropped: caches), over headings around the current position */
  frames: 9,
};
export type AutoConfig = typeof AUTO;

/** One probe: the preset it ran on, the CPU ms to submit a frame, the ms until the GPU had finished it, and the game's own ms per frame. */
export interface Probe { preset: Quality; cpuMs: number; totalMs: number; logicMs?: number }

export interface MeasuredRecord {
  /** the build that measured (the entry chunk's hashed name): another build measures again */
  build: string;
  gpu: string;
  /** window size in device pixels (w x h) */
  pixels: number;
  preset: Quality;
  /** the dearest preset that hasn't failed here */
  ceiling: Quality;
  /** when the last one failed (ms since 1970; 0: none did) */
  at: number;
}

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
  /** what Auto measured here with this build (readMeasured), if anything */
  measured?: Quality | null;
}

export interface StartQuality {
  /** the preset to start at */
  quality: Quality;
  /** what the picker shows: 'auto' or the manual preset (the URL's, when it set one) */
  choice: QualityChoice;
  /** where it came from */
  source: 'url' | 'saved' | 'auto';
  /** what Auto resolves to now (measured or detected, capped by this session's step-down) */
  auto: Quality;
}

/** What Auto resolves to: the detected preset, capped by the level it stepped down to this session. */
export function autoLevel(detected: Quality, stepped: string | null): Quality {
  return isPreset(stepped) ? minQuality(detected, stepped) : detected;
}

/** Precedence: ?quality= > the saved choice > Auto (measured, else detected, capped by this session's step-down). */
export function resolveStartQuality(i: StartInputs): StartQuality {
  const auto = autoLevel(i.measured ?? i.detected, i.stepped);
  const url = i.url === 'cinema' ? 'ultra' : i.url;
  if (isPreset(url)) return { quality: url, choice: url, source: 'url', auto };
  if (isPreset(i.saved)) return { quality: i.saved, choice: i.saved, source: 'saved', auto };
  return { quality: auto, choice: 'auto', source: i.saved === 'auto' ? 'saved' : 'auto', auto };
}

/** The stored measurement when it still applies: same build, same GPU, about as many pixels. Junk reads as null. */
export function readMeasured(json: string | null, now: { build: string; gpu: string; pixels: number; at: number }, cfg: AutoConfig = AUTO): MeasuredRecord | null {
  let m: Partial<MeasuredRecord> | null = null;
  try { m = JSON.parse(json ?? 'null'); } catch { return null; }
  if (!m || typeof m !== 'object' || !isPreset(m.preset) || !isPreset(m.ceiling) || !(Number(m.pixels) > 0)) return null;
  if (m.build !== now.build || m.gpu !== now.gpu) return null;
  const k = now.pixels / m.pixels!;
  if (k > cfg.pixels || k < 1 / cfg.pixels) return null;
  const at = Number(m.at) || 0, old = now.at - at > cfg.retryDays * 864e5;
  return { build: m.build, gpu: m.gpu, pixels: m.pixels!, preset: minQuality(m.preset, m.ceiling), ceiling: old ? 'ultra' : m.ceiling, at };
}

/** Frames per second `q` should run at, from a probe of the running preset: CPU and GPU work on neighbouring frames, the slower one sets the pace. */
export function predictFps(p: Probe, q: Quality, cfg: AutoConfig = AUTO): number {
  const a = cfg.cost[p.preset], b = cfg.cost[q];
  const gpu = Math.max(0, p.totalMs - cfg.lead * p.cpuMs);
  return 1000 / (Math.max((p.logicMs ?? 0) + p.cpuMs * (b.cpu / a.cpu), gpu * (b.gpu / a.gpu)) + cfg.extraMs);
}

/**
 * The preset to run after a probe of the running one: one dearer when that is predicted to hold cfg.upFps (never past
 * `ceiling` or cfg.max), one cheaper when the running one measures under cfg.keepFps, else the same.
 */
export function nextPreset(p: Probe, ceiling: Quality, cfg: AutoConfig = AUTO): Quality {
  if (!(p.totalMs > 0) || !(p.cpuMs >= 0)) return p.preset;
  if (predictFps(p, p.preset, cfg) < cfg.keepFps) return stepBelow(p.preset) ?? p.preset;
  const up = QUALITY_ORDER[rank(p.preset) + 1];
  if (up && rank(up) <= rank(minQuality(ceiling, cfg.max)) && predictFps(p, up, cfg) >= cfg.upFps) return up;
  return p.preset;
}

/**
 * What Auto knows about this device, as it goes to the store (MeasuredRecord's preset, ceiling and at). A raise is stored
 * as failed before it starts: if it takes the tab down (out of memory), the next visit starts at the old preset and does
 * not try again for cfg.retryDays. It is stored as good once the new preset has run for cfg.trialS; leaving the page
 * normally before that stores what was known before the raise.
 */
export class AutoMemory {
  ceiling: Quality = 'ultra';
  /** when the ceiling was last lowered (ms since 1970) */
  at = 0;
  /** the raise under way: `ran` counts the new preset's seconds, -1 while the old one still runs */
  trial: { from: Quality; to: Quality; ran: number } | null = null;

  private readonly cfg: AutoConfig;

  constructor(cfg: AutoConfig = AUTO) { this.cfg = cfg; }

  load(m: MeasuredRecord | null) { this.ceiling = m?.ceiling ?? 'ultra'; this.at = m?.at ?? 0; }
  known(preset: Quality) { return { preset, ceiling: this.ceiling, at: this.at }; }
  /** what is above `to` failed at `now` */
  failed(to: Quality, now: number) { this.trial = null; this.ceiling = minQuality(this.ceiling, to); this.at = now; return this.known(to); }
  raise(from: Quality, to: Quality, now: number) { this.trial = { from, to, ran: -1 }; return { preset: from, ceiling: minQuality(this.ceiling, from), at: now }; }
  /** the new preset is on screen */
  swapped() { if (this.trial) this.trial.ran = 0; }
  /** a frame of `dt` seconds; what to store when the raise has proved itself */
  frame(dt: number) {
    const t = this.trial;
    if (!t || t.ran < 0 || (t.ran += Math.min(dt, 0.25)) < this.cfg.trialS) return null;
    this.trial = null;
    return this.known(t.to);
  }
  /** the raise is called off, or the page closes before it has proved itself: no failure */
  settle() { const t = this.trial; this.trial = null; return t && this.known(t.from); }
}

/** The middle of the timed frames, the first dropped: { cpuMs, totalMs }. */
export function summarize(frames: readonly { cpuMs: number; totalMs: number }[]): { cpuMs: number; totalMs: number } {
  const mid = (k: 'cpuMs' | 'totalMs') => {
    const v = (frames.length > 1 ? frames.slice(1) : [...frames]).map((f) => f[k]).sort((a, b) => a - b);
    return v.length ? v[v.length >> 1] : 0;
  };
  return { cpuMs: mid('cpuMs'), totalMs: mid('totalMs') };
}

export type StepDownEvent = 'step' | null;

/**
 * Auto's step-down state machine. Feed it every rendered frame with sample(); it answers 'step' (switch to
 * `target`) or null. Allocation-free. The caller applies the step and calls
 * hold() when the switch finishes (and on teleports, visibility changes, panels closing), and passes blocked = true
 * while measuring makes no sense (a panel open, a switch compiling, a hidden tab).
 */
export class StepDown {
  readonly cfg: StepDownConfig;
  /** smoothed frame time (s); 0 = no sample yet */
  frameS = 0;
  /** seconds in a row below cfg.fps (counted only outside the grace) */
  slowS = 0;
  /** frames skipped as stalls, and grace restarts (diagnostics) */
  stalls = 0;
  holds = 0;
  /** the preset the step would go to (valid when sample() returned 'step') */
  target: Quality = 'low';
  private graceUntil: number;
  private lastStall = false;
  private lastStep = -Infinity;

  constructor(now: number, cfg: StepDownConfig = STEP_DOWN) {
    this.cfg = cfg;
    this.graceUntil = now + cfg.graceS;
  }

  /** Restart the grace: nothing counts for cfg.graceS from `now` (a quality change finished, a teleport …). */
  hold(now: number) {
    this.graceUntil = Math.max(this.graceUntil, now + this.cfg.graceS);
    this.holds++;
    this.slowS = 0;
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
    if (now < this.graceUntil) { this.slowS = 0; return null; }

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
    return null;
  }
}

const TITLE: Record<Quality, string> = { low: 'Low', medium: 'Medium', high: 'High', ultra: 'Ultra' };
export const qualityTitle = (q: Quality) => TITLE[q];

/** The picker's name for a choice: 'Auto (low)' for Auto (with what it resolved to), else the preset's name. */
export function choiceLabel(choice: QualityChoice, auto: Quality): string {
  return choice === 'auto' ? `Auto (${auto})` : TITLE[choice];
}
