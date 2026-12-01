import * as THREE from 'three';
import type { Quality } from '../render/quality';
import type { RenderPipeline } from '../render/pipeline';
import { heapMB, percentile, type FrameSample, type FrameStats } from './stats';

/**
 * ?bench — deterministic camera-path benchmark (~30 s per quality preset).
 *
 *   2 s warm-up (not recorded), then three segments, each 0.5 s settle + 9 s recorded:
 *     tepper-quad   eye-level walk across the Tepper Quad lawn (SE corner to NW, looking around)
 *     forbes        eye-level along the south sidewalk of Forbes Ave, Craig-side to Morewood-side
 *     aerial-orbit  360° orbit, 230 m radius, 150 m up, looking at the Tepper Quad
 * The camera pose is a pure function of segment progress, so every run sees the same views.
 * Results: window.cmusim.benchResult (last run), window.cmusim.benchResults (all runs), a panel,
 * and a `[bench]` console line with the JSON.
 */
type XY = [number, number];
type Pose = { pos: THREE.Vector3; target: THREE.Vector3 };

export interface BenchSegmentResult {
  name: string;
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
  quality: Quality;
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

function segments(ground: (x: number, y: number) => number): Segment[] {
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
  const centre: XY = [25, 15];
  return [
    walk('tepper-quad', [[118, -14], [97, 5], [72, 26]], (u) => 35 * Math.sin(u * Math.PI * 2), -2),
    walk('forbes', [[-62, -59.5], [-31, -59.5], [20, -57], [92, -55], [112, -54.5]], (u) => 18 + 10 * Math.sin(u * Math.PI * 3), 1),
    {
      name: 'aerial-orbit',
      pose(u, o) {
        const g = ground(centre[0], centre[1]);
        const a = -Math.PI / 2 + u * Math.PI * 2; // start south of the quad (over Forbes), counter-clockwise
        o.pos.set(centre[0] + Math.cos(a) * 230, g + 150, -(centre[1] + Math.sin(a) * 230));
        o.target.set(centre[0], g, -centre[1]);
      },
    },
  ];
}

export interface BenchOptions {
  camera: THREE.PerspectiveCamera;
  pipeline: RenderPipeline;
  stats: FrameStats;
  ground: (x: number, y: number) => number;
  presets: Quality[];
  /** recorded seconds per segment (default 9) */
  segSeconds: number;
  /** extra context for the result (load timings, config) */
  context: () => { loadMs: number; load: Record<string, number>; config: Record<string, unknown> };
}

const WARMUP = 2;
const SETTLE = 0.5;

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
  private gpuWas = false;

  constructor(private readonly o: BenchOptions) {
    this.segs = segments(o.ground);
    this.done = new Promise((res) => (this.resolve = res));
    o.stats.onFrame = (s) => { if (this.recording) this.frames[this.seg].push(s); };
    o.stats.onGpu = (ms) => { if (this.recording) this.gpu[this.seg].push(ms); };
  }

  /** total wall-clock length in seconds */
  get seconds() { return this.o.presets.length * (WARMUP + this.segs.length * (SETTLE + this.o.segSeconds)); }

  start() {
    this.active = true;
    this.gpuWas = this.o.stats.measureGpu;
    this.o.stats.measureGpu = true;
    this.beginRun();
  }

  private beginRun() {
    const q = this.o.presets[this.run];
    if (q !== this.o.pipeline.quality) this.o.pipeline.setQuality(q);
    this.seg = 0;
    this.phase = 'warmup';
    this.t = 0;
    this.frames = this.segs.map(() => []);
    this.gpu = this.segs.map(() => []);
  }

  /** Per frame, before rendering. Returns true while the bench owns the camera. */
  drive(dt: number): boolean {
    if (!this.active) return false;
    this.t += dt;
    const S = this.o.segSeconds;
    if (this.phase === 'warmup' && this.t >= WARMUP) { this.phase = 'settle'; this.t = 0; }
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
    const segments = this.segs.map((s, i) => ({ name: s.name, ...summarise(this.frames[i], this.gpu[i]) }));
    const all = summarise(this.frames.flat(), this.gpu.flat());
    const result: BenchResult = {
      fps: all.fps, p50: all.p50, p95: all.p95, worstMs: all.worstMs,
      calls: all.calls, triangles: all.triangles,
      programs: counts.programs, textures: counts.textures, geometries: counts.geometries,
      heapMB: heapMB(), loadMs: Math.round(ctx.loadMs), quality: this.o.pipeline.quality,
      cpuP50: all.cpuP50, gpuP50: all.gpuP50,
      segments, load: ctx.load, config: { ...ctx.config, segSeconds: this.o.segSeconds },
    };
    this.results.push(result);
    console.log('[bench]', JSON.stringify(result));
    if (++this.run < this.o.presets.length) { this.beginRun(); return; }
    this.active = false;
    this.o.stats.measureGpu = this.gpuWas;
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
      `<td>${f(s.cpuP50)}</td><td>${f(s.gpuP50)}</td><td>${s.calls}</td><td>${k(s.triangles)}</td></tr>`;
    for (const s of r.segments) rows.push(line(s.name, s));
    rows.push(line('<b>all</b>', { ...r, seconds: 0, frames: 0, p99: 0 }).replace('<tr>', '<tr style="border-bottom:1px solid #555">'));
  }
  const last = results[results.length - 1];
  el.innerHTML = `
    <div style="font-size:14px;margin-bottom:6px"><b>cmusim bench</b> | ${cfg.weather} ${cfg.time} ${cfg.date} | ${cfg.resolution} @${cfg.pixelRatio}x` +
    `${cfg.stress ? ` | stress ${cfg.stress}` : ''}${cfg.crowd ? ` | crowd ${cfg.crowd}` : ''}</div>
    <div style="opacity:.7;margin-bottom:8px">${cfg.gpu}</div>
    <table style="border-collapse:collapse;text-align:right" cellpadding="3">
      <tr style="opacity:.7"><td>quality</td><td>segment</td><td>fps</td><td>p50</td><td>p95</td><td>worst</td><td>cpu</td><td>gpu</td><td>calls</td><td>tris</td></tr>
      ${rows.join('')}
    </table>
    <div style="margin-top:8px;opacity:.8">load ${(last.loadMs / 1000).toFixed(1)} s | programs ${last.programs} | textures ${last.textures} | geometries ${last.geometries} | heap ${f(last.heapMB, 0)} MB | ms columns are per frame (p50 unless noted)</div>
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
