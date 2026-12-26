import { panels } from '../ui/panels';
import { detectQuality, measuredFor, startQuality, type Quality, type Tier } from './quality';
import {
  AUTO, choiceLabel, isChoice, LS_CHOICE, LS_MEASURED, minQuality, nextPreset, rank, readMeasured, SS_STEPPED, StepDown, summarize,
  type QualityChoice,
} from './qualityAuto';

/**
 * The Graphics quality picker's runtime (the rules are pure, in src/render/qualityAuto.ts). One instance, `graphics`:
 *   - attach(pipeline) at boot (src/main.ts): the start state ?quality= > saved choice > Auto, as the pipeline used it
 *   - choose(choice) from the pickers (the weather & time panel, src/atmosphere/ui.ts; the touch menu's GRAPHICS,
 *     src/ui/touch/index.ts): saved in localStorage and applied live through RenderPipeline.setQuality, with an
 *     "applying" state (two frames painted first, then the compile, then the swap's first frames)
 *   - frame() per rendered frame (src/main.ts): Auto's step-down (StepDown), Auto's probe (below) and the
 *     ?slowframes=<ms> busy-wait
 *   - subscribe(fn) for the pickers; window.cmusim.graphics in the console
 * Auto's probe: with every shader ready and the camera still for AUTO.stillS, one extra frame is timed in each of
 * AUTO.frames frames (RenderPipeline.probeFrame), and nextPreset() says whether to move one preset. The next preset compiles
 * in the background and is swapped in at the next still moment. The result is kept per device and build (LS_MEASURED).
 * A step-down is remembered for the session (sessionStorage) and announced by a small toast with UNDO (back up, as a
 * manual choice) and KEEP (this level, as a manual choice); it fades by itself and Auto stays on. Auto's step-down is
 * off under ?bench, ?stress, ?cinematic and automation (navigator.webdriver) unless ?autostep=on; ?autostep=off turns it off.
 */

interface PipelineLike {
  readonly gpu: string;
  readonly quality: Quality;
  readonly cinema: boolean;
  /** shaders still compiling in the background */
  readonly compiling: boolean;
  setQuality(t: Tier, moment?: () => Promise<void>): Promise<void>;
  probeFrame(turn: number): { cpuMs: number; totalMs: number };
}

export interface GraphicsState {
  /** the picker's selection */
  choice: QualityChoice;
  /** the preset running */
  quality: Quality;
  /** what Auto resolves to (detected, capped by this session's step-down) */
  auto: Quality;
  /** the preset compiling now, or null */
  applying: Quality | null;
  /** ?quality= set the start preset (it wins over the saved choice on every load) */
  url: boolean;
  /** Auto's step-down runs on this page */
  autoStep: boolean;
}

const lsGet = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* storage blocked */ } };
const ssSet = (k: string, v: string) => { try { sessionStorage.setItem(k, v); } catch { /* storage blocked */ } };
const nextFrame = () => new Promise<void>((res) => requestAnimationFrame(() => res()));
/** a camera move longer than this between two frames (m) is a teleport */
const TELEPORT_M = 100;
const TOAST_S = 20;

export class QualityControl {
  state: GraphicsState = { choice: 'auto', quality: 'high', auto: 'high', applying: null, url: false, autoStep: false };
  private pipeline: PipelineLike | null = null;
  private detected: Quality = 'high';
  private monitor: StepDown | null = null;
  private readonly listeners = new Set<() => void>();
  private token = 0;
  private last = 0;
  private px = NaN;
  private py = 0;
  private pz = 0;
  private look = 0;
  private slowMs = 0;
  private teleports = 0;
  private soon = 0;
  private toastEl: HTMLDivElement | null = null;
  private toastTimer = 0;
  // the probe: frames timed so far, when the next may start (s), how long to wait after it, since when the camera is still
  private frames: { cpuMs: number; totalMs: number }[] = [];
  private probeAt = 0;
  private wait = AUTO.againS;
  private stillSince = Infinity;
  private ceiling: Quality = 'ultra';
  /** when the ceiling was last lowered (ms since 1970) */
  private failedAt = 0;
  /** the game's own ms per frame (everything before the render), smoothed */
  private logicMs = 0;
  private lastProbe: { preset: Quality; cpuMs: number; totalMs: number; next: Quality } | null = null;

  /** Bind the running pipeline (right after it is built: it started at startQuality()'s preset). */
  attach(pipeline: PipelineLike, params = new URLSearchParams(location.search)) {
    this.pipeline = pipeline;
    const start = startQuality(params, pipeline.gpu);
    this.detected = detectQuality(pipeline.gpu);
    const as = params.get('autostep');
    const automated = typeof navigator !== 'undefined' && navigator.webdriver;
    const autoStep = as === 'on' || (as !== 'off' && !automated && !['bench', 'stress', 'cinematic'].some((k) => params.has(k)));
    this.state = { choice: start.choice, quality: pipeline.quality, auto: start.auto, applying: null, url: start.source === 'url', autoStep };
    this.slowMs = Math.max(0, Math.min(1000, Number(params.get('slowframes')) || 0));
    this.monitor = new StepDown(performance.now() / 1000);
    const known = readMeasured(lsGet(LS_MEASURED), measuredFor(pipeline.gpu));
    this.ceiling = known?.ceiling ?? 'ultra';
    this.failedAt = known?.at ?? 0;
    addEventListener('cmusim:quality', (e) => {
      const q = (e as CustomEvent<{ quality?: Quality }>).detail?.quality;
      if (q && q !== this.state.quality) { this.state.quality = q; this.emit(); }
    });
    // a hidden tab: rAF stops, and the first frames back are no measure
    document.addEventListener('visibilitychange', () => this.monitor?.hold(performance.now() / 1000));
    this.emit();
  }

  subscribe(fn: () => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private emit() { for (const fn of this.listeners) fn(); }

  /** The picker's label for the current choice, e.g. 'Auto (low)', 'Medium'. */
  get label() { return choiceLabel(this.state.choice, this.state.auto); }

  /** Pick 'auto' or a preset: saved, then applied live. `delayMs` waits for a pause in taps (the touch menu's cycling). */
  choose(choice: QualityChoice, delayMs = 0) {
    if (!isChoice(choice)) throw new Error(`unknown graphics choice ${choice} (auto | low | medium | high | ultra)`);
    clearTimeout(this.soon);
    this.state.choice = choice;
    this.state.url = false;
    lsSet(LS_CHOICE, choice);
    this.hideToast();
    this.monitor?.hold(performance.now() / 1000);
    this.emit();
    const go = () => void this.apply(choice === 'auto' ? this.state.auto : choice);
    if (delayMs > 0) this.soon = window.setTimeout(go, delayMs);
    else go();
  }

  /** Switch the pipeline to `q`, showing the applying state while it compiles. */
  private async apply(q: Quality, moment?: () => Promise<void>) {
    const p = this.pipeline;
    if (!p) return;
    const token = ++this.token;
    if (p.quality === q && !p.cinema && !this.state.applying) { // (a switch in flight is superseded below instead)
      this.emit();
      return;
    }
    this.state.applying = q;
    this.emit();
    await nextFrame(); // the "applying" state paints before any compile work
    await nextFrame();
    if (token !== this.token) return;
    try {
      await p.setQuality(q, moment);
      await nextFrame(); // the swap's first frames: content rebuilt for the preset compiles here
      await nextFrame();
    } catch (e) {
      console.warn('[graphics] quality switch failed', e);
    }
    if (token !== this.token) return;
    this.state.applying = null;
    this.state.quality = p.quality;
    this.monitor?.hold(performance.now() / 1000);
    this.emit();
  }

  /**
   * Per rendered frame, `nowMs` its start (performance.now()), x / y / z the camera, `look` anything that changes when it turns: Auto's step-down, then the
   * ?slowframes busy-wait. Allocation-free.
   */
  frame(nowMs: number, x: number, y: number, z: number, look: number) {
    const m = this.monitor, p = this.pipeline;
    if (m && p && this.state.autoStep) {
      const now = nowMs / 1000;
      this.logicMs += (Math.min(performance.now() - nowMs, 50) - this.logicMs) * 0.05;
      const dt = this.last ? now - this.last : 0;
      this.last = now;
      const dx = x - this.px, dy = y - this.py, dz = z - this.pz;
      if (!(dx * dx + dy * dy + dz * dz < TELEPORT_M * TELEPORT_M)) { m.hold(now); this.teleports++; } // a teleport (or the first frame)
      if (dx * dx + dy * dy + dz * dz > 1e-6 || Math.abs(look - this.look) > 1e-4 || dt > 1) this.stillSince = now;
      else if (this.stillSince === Infinity) this.stillSince = now;
      this.px = x; this.py = y; this.pz = z; this.look = look;
      if (this.state.choice === 'auto' && !p.cinema) {
        const blocked = this.state.applying !== null || panels.any() || document.hidden;
        const ev = m.sample(now, dt, p.quality, blocked);
        if (ev === 'step') this.stepDown(m.target);
        else if (!blocked && !p.compiling && now >= this.probeAt && this.still(now)) this.probe(p, now);
        else if (this.frames.length) this.frames.length = 0; // moved off mid-probe: start again
      }
    }
    if (this.slowMs > 0) {
      const end = performance.now() + this.slowMs;
      while (performance.now() < end) { /* ?slowframes: a slow GPU, simulated */ }
    }
  }

  private stepDown(to: Quality) {
    const from = this.pipeline?.quality ?? 'high';
    ssSet(SS_STEPPED, to);
    this.state.auto = to;
    this.failed(to);
    this.remember(to); // or the next visit would start too high and stutter again
    void this.apply(to);
    console.info(`[graphics] Auto: ${from} → ${to} (under ${this.monitor?.cfg.fps} fps)`);
    this.toast(`Lowered graphics to ${to} for smoother play`, [
      [`UNDO`, `Back to ${from}, and stay there`, () => this.choose(from)],
      ['KEEP', `Stay at ${to}`, () => this.choose(to)],
    ]);
  }

  /** what is above `to` failed here: Auto leaves it alone for AUTO.retryDays, or until the next build */
  private failed(to: Quality) {
    this.ceiling = minQuality(this.ceiling, to);
    this.failedAt = Date.now();
  }

  private remember(preset: Quality) {
    if (this.pipeline) lsSet(LS_MEASURED, JSON.stringify({ ...measuredFor(this.pipeline.gpu), preset, ceiling: this.ceiling, at: this.failedAt }));
  }

  private still(now: number) { return now - this.stillSince >= AUTO.stillS; }

  /** One timed frame; after the last, keep the result and move one preset if it says so. */
  private probe(p: PipelineLike, now: number) {
    this.frames.push(p.probeFrame(this.frames.length * Math.PI / 2));
    this.monitor?.hold(now); // these frames are slow by our own doing
    if (this.frames.length < AUTO.frames) return;
    const from = p.quality, m = { preset: from, logicMs: this.logicMs, ...summarize(this.frames) }, to = nextPreset(m, this.ceiling);
    this.frames.length = 0;
    this.lastProbe = { ...m, next: to };
    if (rank(to) < rank(from)) this.failed(to);
    this.wait = to === from ? this.wait * 2 : AUTO.againS;
    this.probeAt = now + this.wait;
    this.remember(to);
    if (to === from) return;
    this.state.auto = to;
    if (rank(to) < rank(from)) ssSet(SS_STEPPED, to);
    console.info(`[graphics] Auto: ${from} → ${to} (measured ${m.cpuMs.toFixed(1)} ms CPU, ${m.totalMs.toFixed(1)} ms with the GPU)`);
    const quiet = async () => { while (this.state.choice === 'auto' && !this.still(performance.now() / 1000) && !document.hidden) await nextFrame(); };
    void this.apply(to, quiet).then(() => {
      this.probeAt = performance.now() / 1000 + AUTO.againS;
      if (this.state.choice !== 'auto' || p.quality !== to) return;
      this.toast(rank(to) > rank(from) ? `Graphics raised to ${to}: this device has room for it` : `Lowered graphics to ${to} for smoother play`, [
        ['UNDO', `Back to ${from}, and stay there`, () => this.choose(from)],
        ['KEEP', `Stay at ${to}`, () => this.choose(to)],
      ]);
    });
  }

  /** a small toast at the top centre, over the pause screen so it can be clicked there too */
  private toast(text: string, actions: [string, string, () => void][]) {
    let el = this.toastEl;
    if (!el) {
      el = this.toastEl = document.createElement('div');
      el.id = 'q-toast';
      el.className = 'ui-panel ui-toast';
      el.setAttribute('role', 'status');
      el.addEventListener('pointerdown', (e) => e.stopPropagation());
      document.body.append(el);
    }
    el.replaceChildren();
    const span = document.createElement('span');
    span.textContent = text;
    el.append(span);
    for (const [label, title, fn] of actions) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'ui-btn';
      b.textContent = label;
      b.title = title;
      b.addEventListener('click', (e) => { (e.currentTarget as HTMLElement).blur(); fn(); this.hideToast(); });
      el.append(b);
    }
    el.hidden = false;
    clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => this.hideToast(), TOAST_S * 1000);
  }

  private hideToast() {
    clearTimeout(this.toastTimer);
    if (this.toastEl) this.toastEl.hidden = true;
  }

  /** console / tests: the monitor's numbers */
  debug() {
    const m = this.monitor, now = performance.now() / 1000;
    return m ? { ...this.state, detected: this.detected, fps: +m.fps.toFixed(1), slowS: +m.slowS.toFixed(2), grace: +m.graceLeft(now).toFixed(1), stalls: m.stalls, holds: m.holds, teleports: this.teleports, slowframes: this.slowMs, ceiling: this.ceiling, probe: this.lastProbe } : null;
  }
}

/** the one picker runtime */
export const graphics = new QualityControl();
