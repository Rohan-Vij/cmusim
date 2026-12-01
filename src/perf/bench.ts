import * as THREE from 'three';
import type { BenchSegmentDef } from '../app/places';
import type { RenderPipeline } from '../render/pipeline';
import { heapMB, percentile, type FrameSample, type FrameStats } from './stats';

/**
 * ?bench — deterministic camera-path benchmark (~30 s per quality preset).
 *
 *   warm-up (not recorded): at least 2 s AND until renderer.info.programs has been stable for 20 frames
 *   (max 120 s; the time spent compiling is reported as compileStallMs), then the segments from
 *   public/data/places.json (bench.segments), each 0.5 s settle + 9 s recorded:
 *     tepper-quad   eye-level walk across the Tepper Quad lawn (SE corner to NW, looking around)
 *     forbes        eye-level along the south sidewalk of Forbes Ave, Craig-side to Morewood-side
 *     aerial-orbit  360° orbit, 230 m radius, 150 m up, looking at the Tepper Quad
 * The camera pose is a pure function of segment progress, so every run sees the same views; dt is clamped to
 * 0.1 s so a stall (GC, tab switch) can't skip half a segment.
 * Hygiene: page-visibility transitions are recorded; a segment with < 30 frames or any hidden time is
 * valid:false (and so is the run). config.viteMode says whether this was the dev server or a build.
 * Results: window.cmusim.benchResult (last run), window.cmusim.benchResults (all runs), a panel,
 * and a `[bench]` console line with the JSON.
 */
type XY = [number, number];
export type BenchQuality = 'low' | 'medium' | 'high' | 'ultra';
type Pose = { pos: THREE.Vector3; target: THREE.Vector3 };

export interface BenchSegmentResult {
  name: string;
  /** false when the segment has < 30 frames or the page was hidden while it recorded */
  valid: boolean;
  /** ms the page was hidden while this segment recorded */
  hiddenMs: number;
  seconds: number;
  frames: number;
  fps: number;
  p50: number;
  p95: number;
  p99: number;
  worstMs: number;
  cpuP50: number;
  gpuP50: number | null;
  calls: number;
  triangles: number;
}

export interface BenchResult {
  fps: number;
  p50: number;
  p95: number;
  worstMs: number;
  /** mean per frame (all passes incl. shadow cascades) */
  calls: number;
  triangles: number;
  programs: number;
  textures: number;
  geometries: number;
  heapMB: number | null;
  /** navigation start → loading finished (shaders compiled), ms */
  loadMs: number;
  quality: BenchQuality;
  /** every segment valid (enough frames, page never hidden) */
  valid: boolean;
  /** ms the page was hidden during the recorded segments */
  hiddenMs: number;
  /** warm-up after setQuality: ms until the program count stopped changing, and how many programs that was */
  compileStallMs: number;
  programsCompiled: number;
  warmupMs: number;
  /** document.visibilityState transitions during the run: [ms since run start, state] */
  visibility: [number, string][];
  cpuP50: number;
  gpuP50: number | null;
  segments: BenchSegmentResult[];
  /** load phase durations (ms) */
  load: Record<string, number>;
  config: Record<string, unknown>;
}

const EYE = 1.65;
const r2 = (v: number) => Math.round(v * 100) / 100;

/** point + unit tangent at arclength fraction u along a polyline */
function along(pts: XY[], u: number): { x: number; y: number; dx: number; dy: number } {
  const lens = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
  let d = THREE.MathUtils.clamp(u, 0, 1) * lens.reduce((a, b) => a + b, 0);
  for (let i = 0; i < lens.length; i++) {
    if (d <= lens[i] || i === lens.length - 1) {
      const t = lens[i] ? Math.min(d / lens[i], 1) : 0;
      const [a, b] = [pts[i], pts[i + 1]];
      return { x: a[0] + (b[0] - a[0]) * t, y: a[1] + (b[1] - a[1]) * t, dx: (b[0] - a[0]) / lens[i], dy: (b[1] - a[1]) / lens[i] };
    }
    d -= lens[i];
  }
  return { x: pts[0][0], y: pts[0][1], dx: 1, dy: 0 };
}

interface Segment { name: string; pose(u: number, out: Pose): void }

function segments(defs: BenchSegmentDef[], ground: (x: number, y: number) => number): Segment[] {
  /** eye-level walk: look along the path, turned by `yaw` degrees (+ = left) */
  const walk = (name: string, pts: XY[], yaw: (u: number) => number, pitchDeg: number): Segment => ({
    name,
    pose(u, o) {
      const p = along(pts, u);
      const a = Math.atan2(p.dy, p.dx) + THREE.MathUtils.degToRad(yaw(u));
      const h = ground(p.x, p.y) + EYE;
      o.pos.set(p.x, h, -p.y);
      o.target.set(p.x + Math.cos(a) * 20, h + Math.tan(THREE.MathUtils.degToRad(pitchDeg)) * 20, -(p.y + Math.sin(a) * 20));
    },
  });
  const orbit = (name: string, centre: XY, radius: number, height: number, startTurn: number): Segment => ({
    name,
    pose(u, o) {
      const g = ground(centre[0], centre[1]);
      const a = Math.PI * 2 * startTurn + u * Math.PI * 2; // counter-clockwise from startTurn (east = 0)
      o.pos.set(centre[0] + Math.cos(a) * radius, g + height, -(centre[1] + Math.sin(a) * radius));
      o.target.set(centre[0], g, -centre[1]);
    },
  });
  return defs.map((d) => d.kind === 'orbit'
    ? orbit(d.name, d.centre, d.radius, d.height, d.startTurn)
    : walk(d.name, d.path, (u) => d.yaw.base + d.yaw.amp * Math.sin(u * Math.PI * d.yaw.freq), d.pitch));
}

export interface BenchOptions {
  camera: THREE.PerspectiveCamera;
  pipeline: RenderPipeline;
  stats: FrameStats;
  ground: (x: number, y: number) => number;
  presets: BenchQuality[];
  /** camera-path segments (places.json bench.segments) */
  segments: BenchSegmentDef[];
  /** renderer.info.programs.length */
  programs: () => number;
  /** recorded seconds per segment (default 9) */
  segSeconds: number;
  /** extra context for the result (load timings, config) */
  context: () => { loadMs: number; load: Record<string, number>; config: Record<string, unknown> };
}

const WARMUP = 2;
const SETTLE = 0.5;
/** warm-up ends once the program count has been stable this many frames (and WARMUP has passed) … */
const STABLE_FRAMES = 20;
/** … or after this long, whatever happens */
const WARMUP_MAX = 120;
const MIN_FRAMES = 30;
const MAX_DT = 0.1;

export class Bench {
  active = false;
  readonly results: BenchResult[] = [];
  /** resolves with all runs when the bench finishes */
  readonly done: Promise<BenchResult[]>;
  private resolve!: (r: BenchResult[]) => void;
  private readonly segs: Segment[];
  private readonly pose: Pose = { pos: new THREE.Vector3(), target: new THREE.Vector3() };
  private run = 0;
  private seg = 0;
  private phase: 'warmup' | 'settle' | 'record' = 'warmup';
  private t = 0;
  private recording = false;
  private frames: FrameSample[][] = [];
  private gpu: number[][] = [];
  private hidden: number[] = [];
  private gpuWas = false;
  // warm-up / hygiene bookkeeping (wall clock, ms)
  private runStart = 0;
  private warmStart = 0;
  private lastProgramChange = 0;
  private programsAtStart = 0;
  private programsSeen = 0;
  private stableFrames = 0;
  private compileStallMs = 0;
  private warmupMs = 0;
  private hiddenSince = 0;
  private visibility: [number, string][] = [];
  private readonly onVisibility = () => {
    const now = performance.now();
    this.visibility.push([Math.round(now - this.runStart), document.visibilityState]);
    if (document.visibilityState === 'hidden') this.hiddenSince = now;
    else if (this.hiddenSince) { this.addHidden(now - this.hiddenSince); this.hiddenSince = 0; }
  };

  constructor(private readonly o: BenchOptions) {
    this.segs = segments(o.segments, o.ground);
    this.done = new Promise((res) => (this.resolve = res));
    o.stats.onFrame = (s) => { if (this.recording) this.frames[this.seg].push(s); };
    o.stats.onGpu = (ms) => { if (this.recording) this.gpu[this.seg].push(ms); };
  }

  /** nominal wall-clock length in seconds (the warm-up can take longer while shaders compile) */
  get seconds() { return this.o.presets.length * (WARMUP + this.segs.length * (SETTLE + this.o.segSeconds)); }

  /** where the bench is (for scripts / tests): run, segment, phase and the segment timer (s) */
  get timer() { return { run: this.run, seg: this.seg, phase: this.phase, t: this.t }; }

  start() {
    this.active = true;
    this.gpuWas = this.o.stats.measureGpu;
    this.o.stats.measureGpu = true;
    document.addEventListener('visibilitychange', this.onVisibility);
    this.beginRun();
  }

  private addHidden(ms: number) {
    if (this.recording) this.hidden[this.seg] += ms;
  }

  private beginRun() {
    const q = this.o.presets[this.run];
    if (q !== this.o.pipeline.quality) {
      try { this.o.pipeline.setQuality(q as RenderPipeline['quality']); } catch (e) { console.warn(`[bench] ${String(e)}; staying at ${this.o.pipeline.quality}`); }
    }
    this.seg = 0;
    this.phase = 'warmup';
    this.t = 0;
    this.frames = this.segs.map(() => []);
    this.gpu = this.segs.map(() => []);
    this.hidden = this.segs.map(() => 0);
    this.visibility = document.visibilityState === 'hidden' ? [[0, 'hidden']] : [];
    this.hiddenSince = document.visibilityState === 'hidden' ? performance.now() : 0;
    this.runStart = this.warmStart = this.lastProgramChange = performance.now();
    this.programsAtStart = this.programsSeen = this.o.programs();
    this.stableFrames = 0;
    this.compileStallMs = this.warmupMs = 0;
  }

  /** Per frame, before rendering. Returns true while the bench owns the camera. dt is clamped to 0.1 s. */
  drive(dt: number): boolean {
    if (!this.active) return false;
    dt = Math.min(Math.max(dt, 0), MAX_DT);
    this.t += dt;
    const S = this.o.segSeconds;
    if (this.phase === 'warmup') {
      const now = performance.now(), progs = this.o.programs();
      if (progs !== this.programsSeen) { this.programsSeen = progs; this.lastProgramChange = now; this.stableFrames = 0; }
      else this.stableFrames++;
      const waited = (now - this.warmStart) / 1000;
      if ((this.t >= WARMUP && this.stableFrames >= STABLE_FRAMES) || waited >= WARMUP_MAX) {
        this.compileStallMs = this.programsSeen !== this.programsAtStart ? Math.round(this.lastProgramChange - this.warmStart) : 0;
        this.warmupMs = Math.round(now - this.warmStart);
        this.phase = 'settle';
        this.t = 0;
      }
    }
    if (this.phase === 'settle' && this.t >= SETTLE) { this.phase = 'record'; this.t = 0; }
    if (this.phase === 'record' && this.t >= S) {
      this.seg++;
      this.phase = 'settle';
      this.t = 0;
      if (this.seg >= this.segs.length) {
        this.finishRun();
        if (!this.active) return false;
      }
    }
    this.recording = this.phase === 'record';
    const u = this.phase === 'record' ? Math.min(this.t / S, 1) : 0;
    this.segs[this.seg].pose(u, this.pose);
    const cam = this.o.camera;
    cam.position.copy(this.pose.pos);
    cam.lookAt(this.pose.target);
    return true;
  }

  private finishRun() {
    if (this.hiddenSince) { this.addHidden(performance.now() - this.hiddenSince); this.hiddenSince = performance.now(); }
    this.recording = false;
    const ctx = this.o.context();
    const counts = this.o.stats.counts();
    const sum = (a: FrameSample[], k: 'calls' | 'triangles') => a.reduce((s, f) => s + f[k], 0);
    const summarise = (fr: FrameSample[], gpu: number[]) => {
      const ms = Float64Array.from(fr, (f) => f.ms).sort();
      const cpu = Float64Array.from(fr, (f) => f.cpu).sort();
      const g = Float64Array.from(gpu).sort();
      const total = ms.reduce((a, b) => a + b, 0);
      return {
        seconds: r2(total / 1000), frames: fr.length, fps: r2(total ? (fr.length * 1000) / total : 0),
        p50: r2(percentile(ms, 0.5)), p95: r2(percentile(ms, 0.95)), p99: r2(percentile(ms, 0.99)), worstMs: r2(ms[ms.length - 1] ?? NaN),
        cpuP50: r2(percentile(cpu, 0.5)), gpuP50: g.length ? r2(percentile(g, 0.5)) : null,
        calls: Math.round(fr.length ? sum(fr, 'calls') / fr.length : 0),
        triangles: Math.round(fr.length ? sum(fr, 'triangles') / fr.length : 0),
      };
    };
    const segments = this.segs.map((s, i) => {
      const hiddenMs = Math.round(this.hidden[i]);
      return { name: s.name, valid: this.frames[i].length >= MIN_FRAMES && hiddenMs === 0, hiddenMs, ...summarise(this.frames[i], this.gpu[i]) };
    });
    const all = summarise(this.frames.flat(), this.gpu.flat());
    const env = (import.meta as unknown as { env?: { MODE?: string; DEV?: boolean } }).env;
    const result: BenchResult = {
      fps: all.fps, p50: all.p50, p95: all.p95, worstMs: all.worstMs,
      calls: all.calls, triangles: all.triangles,
      programs: counts.programs, textures: counts.textures, geometries: counts.geometries,
      heapMB: heapMB(), loadMs: Math.round(ctx.loadMs), quality: this.o.pipeline.quality as BenchQuality,
      valid: segments.every((sg) => sg.valid), hiddenMs: segments.reduce((a, sg) => a + sg.hiddenMs, 0),
      compileStallMs: this.compileStallMs, programsCompiled: this.programsSeen - this.programsAtStart, warmupMs: this.warmupMs,
      visibility: this.visibility,
      cpuP50: all.cpuP50, gpuP50: all.gpuP50,
      segments, load: ctx.load,
      config: { ...ctx.config, segSeconds: this.o.segSeconds, viteMode: env?.MODE ?? null, dev: env?.DEV ?? null },
    };
    this.results.push(result);
    console.log('[bench]', JSON.stringify(result));
    if (++this.run < this.o.presets.length) { this.beginRun(); return; }
    this.active = false;
    this.o.stats.measureGpu = this.gpuWas;
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.resolve(this.results);
  }
}

/** Results panel (centred, above the loading overlay). */
export function showBenchPanel(results: BenchResult[], onClose: () => void) {
  const el = document.createElement('div');
  el.id = 'bench-results';
  Object.assign(el.style, {
    position: 'fixed', left: '50%', top: '50%', transform: 'translate(-50%, -50%)', zIndex: '40',
    maxWidth: 'calc(100vw - 24px)', maxHeight: 'calc(100vh - 24px)', overflow: 'auto', padding: '14px 16px',
    font: '12px/1.45 ui-monospace, Consolas, monospace', color: '#eee', background: 'rgba(12,12,16,0.92)',
    border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px',
  } satisfies Partial<CSSStyleDeclaration>);
  const f = (v: number | null, d = 1) => (v == null || !Number.isFinite(v) ? '-' : v.toFixed(d));
  const k = (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(2)}M` : v >= 1e3 ? `${(v / 1e3).toFixed(1)}k` : String(v));
  const cfg = results[0].config;
  const rows: string[] = [];
  for (const r of results) {
    const line = (name: string, s: Omit<BenchSegmentResult, 'name'>) =>
      `<tr><td>${r.quality}</td><td>${name}</td><td>${f(s.fps)}</td><td>${f(s.p50)}</td><td>${f(s.p95)}</td><td>${f(s.worstMs)}</td>` +
      `<td>${f(s.cpuP50)}</td><td>${f(s.gpuP50)}</td><td>${s.calls}</td><td>${k(s.triangles)}</td><td>${s.valid ? '' : 'INVALID'}</td></tr>`;
    for (const s of r.segments) rows.push(line(s.name, s));
    rows.push(line('<b>all</b>', { ...r, seconds: 0, frames: 0, p99: 0 }).replace('<tr>', '<tr style="border-bottom:1px solid #555">'));
    rows.push(`<tr style="opacity:.7"><td>${r.quality}</td><td colspan="10" style="text-align:left">warm-up ${(r.warmupMs / 1000).toFixed(1)} s | compile stall ${r.compileStallMs} ms (${r.programsCompiled} programs) | hidden ${r.hiddenMs} ms</td></tr>`);
  }
  const last = results[results.length - 1];
  el.innerHTML = `
    <div style="font-size:14px;margin-bottom:6px"><b>cmusim bench</b> | ${cfg.weather} ${cfg.time} ${cfg.date} | ${cfg.resolution} @${cfg.pixelRatio}x` +
    `${cfg.stress ? ` | stress ${cfg.stress}` : ''}${cfg.crowd ? ` | crowd ${cfg.crowd}` : ''}</div>
    <div style="opacity:.7;margin-bottom:8px">${cfg.gpu}</div>
    <table style="border-collapse:collapse;text-align:right" cellpadding="3">
      <tr style="opacity:.7"><td>quality</td><td>segment</td><td>fps</td><td>p50</td><td>p95</td><td>worst</td><td>cpu</td><td>gpu</td><td>calls</td><td>tris</td><td></td></tr>
      ${rows.join('')}
    </table>
    <div style="margin-top:8px;opacity:.8">${results.every((r) => r.valid) ? 'valid' : '<b>INVALID run (hidden tab or too few frames)</b>'} | ${cfg.viteMode ?? '?'} | load ${(last.loadMs / 1000).toFixed(1)} s | programs ${last.programs} | textures ${last.textures} | geometries ${last.geometries} | heap ${f(last.heapMB, 0)} MB | ms columns are per frame (p50 unless noted)</div>
    <div style="margin-top:10px;display:flex;gap:8px">
      <button data-a="copy">copy JSON</button><button data-a="close">close</button>
    </div>`;
  el.querySelectorAll('td').forEach((td) => { (td as HTMLElement).style.padding = '2px 8px'; });
  el.addEventListener('click', (e) => {
    const a = (e.target as HTMLElement).dataset.a;
    if (a === 'copy') void navigator.clipboard?.writeText(JSON.stringify(results.length === 1 ? results[0] : results, null, 1));
    if (a === 'close') { el.remove(); onClose(); }
  });
  document.body.appendChild(el);
}
