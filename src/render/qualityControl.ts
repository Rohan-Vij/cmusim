import { panels } from '../ui/panels';
import { detectQuality, measuredFor, startQuality, type Quality, type Tier } from './quality';
import {
  AUTO, AutoMemory, choiceLabel, isChoice, LS_CHOICE, LS_MEASURED, nextPreset, rank, readMeasured, SS_STEPPED, StepDown, summarize,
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
 * in the background and is swapped in at the next still moment; until then the old one plays on, step-down included.
 * The result is kept per device and build (LS_MEASURED, AutoMemory).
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
  /** the same once it has taken PREPARING_MS: what the picker tells the player (a quick switch says nothing) */
  preparing: Quality | null;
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
/** a switch longer than this is announced (ms) */
const PREPARING_MS = 700;

export class QualityControl {
  state: GraphicsState = { choice: 'auto', quality: 'high', auto: 'high', applying: null, preparing: null, url: false, autoStep: false };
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
  private hint = 0;
  private toastEl: HTMLDivElement | null = null;
  private toastTimer = 0;
  // the probe: frames timed so far, when the next may start (s), how long to wait after it, since when the camera is still
  private frames: { cpuMs: number; totalMs: number }[] = [];
  private probeAt = 0;
  private wait = AUTO.againS;
  private stillSince = Infinity;
  private readonly memory = new AutoMemory();
  /** the preset Auto is getting ready behind the running one, until the swap */
  private pending: Quality | null = null;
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
    this.state = { choice: start.choice, quality: pipeline.quality, auto: start.auto, applying: null, preparing: null, url: start.source === 'url', autoStep };
    this.slowMs = Math.max(0, Math.min(1000, Number(params.get('slowframes')) || 0));
    this.monitor = new StepDown(performance.now() / 1000);
    this.memory.load(readMeasured(lsGet(LS_MEASURED), measuredFor(pipeline.gpu)));
    addEventListener('cmusim:quality', (e) => {
      const q = (e as CustomEvent<{ quality?: Quality }>).detail?.quality;
      if (q && q !== this.state.quality) { this.state.quality = q; this.emit(); }
    });
    // a hidden tab: rAF stops, and the first frames back are no measure
    document.addEventListener('visibilitychange', () => this.monitor?.hold(performance.now() / 1000));
    addEventListener('pagehide', () => this.remember(this.memory.settle()));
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
    this.remember(this.memory.settle());
    this.hideToast();
    this.monitor?.hold(performance.now() / 1000);
    this.emit();
    const go = () => void this.apply(choice === 'auto' ? this.state.auto : choice);
    if (delayMs > 0) this.soon = window.setTimeout(go, delayMs);
    else go();
  }

  /**
   * Switch the pipeline to `q`, showing the applying state while it compiles. With `moment` it compiles unnoticed, and
   * applying is only the swap once `moment` resolves. True when `q` runs in the end (not superseded, not failed).
   */
  private async apply(q: Quality, moment?: () => Promise<void>): Promise<boolean> {
    const p = this.pipeline;
    if (!p) return false;
    const token = ++this.token;
    if (p.quality === q && !p.cinema && !this.state.applying && !this.pending) { // (a switch in flight is superseded below instead)
      this.emit();
      return true;
    }
    const show = async () => {
      if (token !== this.token) return;
      this.pending = null;
      this.state.applying = q;
      clearTimeout(this.hint);
      if (this.state.preparing) this.state.preparing = q; // another choice takes over a switch already announced
      else this.hint = window.setTimeout(() => { this.state.preparing = this.state.applying; this.emit(); }, PREPARING_MS);
      this.emit();
      await nextFrame(); // the "applying" state paints before any compile work
      await nextFrame();
    };
    this.pending = moment ? q : null;
    if (!moment) await show();
    if (token !== this.token) return false;
    try {
      await p.setQuality(q, moment && (async () => { await moment(); await show(); }));
      await nextFrame(); // the swap's first frames: content rebuilt for the preset compiles here
      await nextFrame();
    } catch (e) {
      console.warn('[graphics] quality switch failed', e);
    }
    if (token !== this.token) return false;
    this.pending = null;
    this.state.applying = this.state.preparing = null;
    clearTimeout(this.hint);
    this.state.quality = p.quality;
    this.monitor?.hold(performance.now() / 1000);
    this.emit();
    return p.quality === q;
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
      if (this.memory.trial) this.remember(this.memory.frame(dt));
      if (this.state.choice === 'auto' && !p.cinema) {
        const blocked = this.state.applying !== null || panels.any() || document.hidden;
        const ev = m.sample(now, dt, p.quality, blocked);
        if (ev === 'step') this.stepDown(m.target);
        else if (!blocked && !this.pending && !p.compiling && now >= this.probeAt && this.still(now)) this.probe(p, now);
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
    this.remember(this.memory.failed(to, Date.now())); // or the next visit would start too high and stutter again
    void this.apply(to);
    console.info(`[graphics] Auto: ${from} → ${to} (under ${this.monitor?.cfg.fps} fps)`);
    this.toast(`Lowered graphics to ${to} for smoother play`, [
      [`UNDO`, `Back to ${from}, and stay there`, () => this.choose(from)],
      ['KEEP', `Stay at ${to}`, () => this.choose(to)],
    ]);
  }

  private remember(what: ReturnType<AutoMemory['known']> | null) {
    if (what && this.pipeline) lsSet(LS_MEASURED, JSON.stringify({ ...measuredFor(this.pipeline.gpu), ...what }));
  }

  private still(now: number) { return now - this.stillSince >= AUTO.stillS; }

  /** One timed frame; after the last, keep the result and move one preset if it says so. */
  private probe(p: PipelineLike, now: number) {
    this.frames.push(p.probeFrame(this.frames.length * Math.PI / 2));
    this.monitor?.hold(now); // these frames are slow by our own doing
    if (this.frames.length < AUTO.frames) return;
    const from = p.quality, m = { preset: from, logicMs: this.logicMs, ...summarize(this.frames) }, to = nextPreset(m, this.memory.ceiling), up = rank(to) > rank(from), now0 = Date.now();
    this.frames.length = 0;
    this.lastProbe = { ...m, next: to };
    this.wait = to === from ? this.wait * 2 : AUTO.againS;
    this.probeAt = now + this.wait;
    this.remember(up ? this.memory.raise(from, to, now0) : to === from ? this.memory.known(to) : this.memory.failed(to, now0));
    if (to === from) return;
    if (!up) { this.state.auto = to; ssSet(SS_STEPPED, to); }
    console.info(`[graphics] Auto: ${from} → ${to} (measured ${m.cpuMs.toFixed(1)} ms CPU, ${m.totalMs.toFixed(1)} ms with the GPU)`);
    const quiet = async () => { while (this.state.choice === 'auto' && !this.still(performance.now() / 1000) && !document.hidden) await nextFrame(); };
    void this.apply(to, quiet).then((runs) => {
      this.probeAt = performance.now() / 1000 + AUTO.againS;
      if (this.state.choice !== 'auto' || !runs) return;
      if (up) { this.state.auto = to; this.memory.swapped(); this.emit(); }
      this.toast(up ? `Graphics raised to ${to}: this device has room for it` : `Lowered graphics to ${to} for smoother play`, [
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
    return m ? { ...this.state, detected: this.detected, fps: +m.fps.toFixed(1), slowS: +m.slowS.toFixed(2), grace: +m.graceLeft(now).toFixed(1), stalls: m.stalls, holds: m.holds, teleports: this.teleports, slowframes: this.slowMs, ceiling: this.memory.ceiling, probe: this.lastProbe } : null;
  }
}

/** the one picker runtime */
export const graphics = new QualityControl();
