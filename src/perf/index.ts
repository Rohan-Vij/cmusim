import * as THREE from 'three';
import type { BenchSegmentDef } from '../app/places';
import type { RenderPipeline } from '../render/pipeline';
import type { Bench, BenchQuality, BenchResult } from './bench';
import type { PerfOverlay } from './overlay';
import { FrameStats, percentile, type FrameSample } from './stats';
import type { Stress, StressOptions } from './stress';

/**
 * Performance instrumentation. The core (this file + stats.ts) is always loaded and costs one
 * renderer.info.reset() per frame; the overlay, the bench and the stress load are dynamic imports (a separate
 * perf chunk in the build) fetched only when ?perf, ?bench or ?stress / &crowd is present.
 *
 *   ?perf                     overlay: fps, frame ms p50/p95 (2 s window), cpu/gpu ms, renderer.info
 *                             calls/triangles (whole frame incl. shadow + post passes), programs,
 *                             textures, geometries, JS heap
 *   ?bench                    fixed camera path at the current quality (see bench.ts; segments come from
 *                             public/data/places.json), then a results panel and window.cmusim.benchResult
 *   ?bench=low,medium,high    one run per preset (?bench=all = those three; 'ultra' is opt-in by name);
 *                             benchResults has every run
 *     &benchlen=S             recorded seconds per segment (default 9; small values for smoke tests)
 *     defaults when absent:   &weather=clear &time=14:00 &date=2026-07-15 (full summer canopy, so
 *                             results don't drift with the calendar; &season= also overrides)
 *   ?stress=N [&crowd=M]      synthetic content load (see stress.ts); also &stressshare=1, &crowddraw=mesh
 *
 * Real-GPU numbers: run them under `node scripts/render-lock.mjs acquire <label> --gpu` (nothing else
 * rendering on the machine), preferably on `vite preview` (config.viteMode tells which it was).
 *
 * window.cmusim additions:
 *   perf.snapshot()           rolling-window summary (same numbers as the overlay)
 *   perf.counts()             last frame's calls / triangles (all passes) + programs / textures / geometries
 *   perf.ab(a, b, {rounds, frames})  A/B in the same page: alternately applies a() and b(), waits for
 *                             `frames` frames after each, and reports median frame / cpu / gpu ms, calls and
 *                             triangles per side plus b/a ratios (counts are exact even headless; timings
 *                             only mean something on a real GPU)
 *   perf.load / perf.loadMs   load phase durations (ms) / navigation start → ready
 *   bench, benchResult, benchResults (await cmusim.bench.done in scripts)
 *   stress                    { source, sourceTriangles, group, crowd } when ?stress / &crowd is set
 *   layers()                  top-level scene objects and landscape sub-groups with triangle counts
 *   setLayer(name, visible)   hide/show by exact name or prefix (e.g. 'grass-ring', 'plants', 'trees',
 *                             'SkyDome', 'model:', 'stress') for attribution; returns objects changed
 *   pipeline.toggle(name, on?) / pipeline.passes() / pipeline.override({...})  (src/render/pipeline.ts)
 * Load phases are also performance.measure('cm:<phase>') entries.
 */

/** URL defaults for ?bench — call before anything reads location.search. */
export function applyBenchDefaults() {
  const p = new URLSearchParams(location.search);
  if (!p.has('bench')) return;
  const defaults: [string, string][] = [['weather', 'clear'], ['time', '14:00']];
  if (!p.has('season')) defaults.push(['date', '2026-07-15']);
  let changed = false;
  for (const [k, v] of defaults) if (!p.has(k)) { p.set(k, v); changed = true; }
  if (changed) history.replaceState(history.state, '', `${location.pathname}?${p.toString().replace(/%3A/g, ':').replace(/%2C/g, ',').replace(/=(?=&|$)/g, '')}${location.hash}`);
}

/** Load-phase stopwatch: lap('data') records ms since the previous lap (and a 'cm:data' performance measure). */
export class LoadTimer {
  readonly phases: Record<string, number> = {};
  private t = performance.now();
  loadMs = 0;
  constructor() { this.phases.boot = Math.round(this.t); }
  lap(name: string) {
    const now = performance.now();
    this.phases[name] = Math.round((this.phases[name] ?? 0) + now - this.t);
    try { performance.measure(`cm:${name}`, { start: this.t, end: now }); } catch { /* old browsers */ }
    this.t = now;
  }
  done() { this.loadMs = Math.round(performance.now()); }
}

function triCount(o: THREE.Object3D): number {
  let n = 0;
  o.traverse((c) => {
    const m = c as THREE.Mesh;
    if (!m.isMesh || !m.geometry) return;
    const g = m.geometry;
    const t = (g.index ? g.index.count : g.getAttribute('position')?.count ?? 0) / 3;
    n += t * ((m as THREE.InstancedMesh).isInstancedMesh ? (m as THREE.InstancedMesh).count : 1);
  });
  return Math.round(n);
}

export interface PerfOptions {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  pipeline: RenderPipeline;
  params: URLSearchParams;
  ground: (x: number, y: number) => number;
  load: LoadTimer;
  /** groups whose children are listed as separate layers (e.g. the landscape group) */
  layerGroups: THREE.Object3D[];
  /** ?bench camera-path segments (places.json) */
  benchSegments?: BenchSegmentDef[];
}

export interface AbSide { frameMs: number; cpuMs: number; gpuMs: number | null; calls: number; triangles: number; frames: number }

const BENCH_PRESETS: BenchQuality[] = ['low', 'medium', 'high', 'ultra'];

export class Perf {
  readonly stats: FrameStats;
  overlay: PerfOverlay | null = null;
  bench: Bench | null = null;
  stress: Stress | null = null;

  constructor(private readonly o: PerfOptions) {
    this.stats = new FrameStats(o.renderer);
    if (o.params.has('perf')) {
      this.stats.measureGpu = true;
      void import('./perf').then(({ PerfOverlay }) => {
        this.overlay = new PerfOverlay(this.stats, () => {
          const r = o.renderer, s = r.getSize(new THREE.Vector2());
          return `${o.pipeline.quality} ${s.x}x${s.y}@${r.getPixelRatio()}`;
        });
      });
    }
  }

  /** ?stress / &crowd: add the synthetic load (after the hand-built models are in). */
  async addStress(models: StressOptions['models'], streets: StressOptions['streets'], half: number) {
    const p = this.o.params;
    const n = Math.max(0, Math.floor(Number(p.get('stress') || 0)));
    const crowd = Math.max(0, Math.floor(Number(p.get('crowd') || 0)));
    if (!n && !crowd) return null;
    const { buildStress } = await import('./perf');
    this.stress = buildStress({
      scene: this.o.scene, models, streets, ground: this.o.ground, half, buildings: n, crowd,
      shareGeometry: p.get('stressshare') === '1', crowdMeshes: p.get('crowddraw') === 'mesh',
      camera: this.o.camera, quality: this.o.pipeline.quality, crowdSeed: Number(p.get('crowdseed') || 1),
    });
    this.o.scene.add(this.stress.group);
    return { ...this.stress, buildings: n, people: crowd };
  }

  /** ?bench: create the runner (start() it once loading has finished). */
  async createBench(): Promise<Bench | null> {
    const p = this.o.params;
    if (!p.has('bench')) return null;
    const { Bench } = await import('./perf');
    const v = (p.get('bench') || '').toLowerCase();
    let presets: BenchQuality[] = v === 'all' ? ['low', 'medium', 'high'] : v.split(',').filter((q): q is BenchQuality => (BENCH_PRESETS as string[]).includes(q));
    if (!presets.length) presets = [this.o.pipeline.quality as BenchQuality];
    const gl = this.o.renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    const gpu = String(gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
    const segments = this.o.benchSegments ?? (await import('../app/places')).FALLBACK_PLACES.bench.segments;
    this.bench = new Bench({
      camera: this.o.camera, pipeline: this.o.pipeline, stats: this.stats, ground: this.o.ground, presets, segments,
      programs: () => this.o.renderer.info.programs?.length ?? 0,
      segSeconds: Number(p.get('benchlen')) > 0 ? Number(p.get('benchlen')) : 9,
      context: () => {
        const r = this.o.renderer, s = r.getSize(new THREE.Vector2());
        return {
          loadMs: this.o.load.loadMs, load: { ...this.o.load.phases },
          config: {
            weather: p.get('weather'), time: p.get('time'), date: p.get('date') ?? p.get('season'),
            resolution: `${s.x}x${s.y}`, pixelRatio: r.getPixelRatio(),
            stress: Number(p.get('stress') || 0), crowd: Number(p.get('crowd') || 0),
            stressSource: this.stress?.source ?? null, gpu, userAgent: navigator.userAgent,
          },
        };
      },
    });
    return this.bench;
  }

  /** Start the bench; resolves with all runs, after the panel is shown. */
  async runBench(api: Record<string, unknown>, onClose: () => void): Promise<BenchResult[]> {
    const b = this.bench!;
    b.start(); // synchronously, so the very next frame (and any script) already sees an active bench
    const results = await b.done;
    const { showBenchPanel } = await import('./perf');
    api.benchResult = results[results.length - 1];
    api.benchResults = results;
    showBenchPanel(results, onClose);
    return results;
  }

  // ---- per frame (main loop)
  frameStart() { this.stats.frameStart(); }
  /** true while the bench drives the camera (skip player input) */
  drive(dt: number) { return this.bench?.drive(dt) ?? false; }
  update(dt: number) { this.stress?.update(dt); }
  gpuBegin() { if (this.stats.measureGpu) this.stats.timer.begin(); }
  gpuEnd() { this.stats.timer.end(); }
  frameEnd() {
    this.stats.frameEnd();
    this.overlay?.update();
  }

  // ---- attribution helpers for window.cmusim
  private layerObjects(): THREE.Object3D[] {
    const out: THREE.Object3D[] = [];
    for (const c of this.o.scene.children) {
      if (this.o.layerGroups.includes(c)) out.push(...c.children);
      else out.push(c);
    }
    return out;
  }

  layers() {
    return this.layerObjects().map((c) => ({ name: c.name || c.type, visible: c.visible, triangles: triCount(c) }));
  }

  setLayer(name: string, visible: boolean) {
    let n = 0;
    for (const c of this.layerObjects()) {
      const id = c.name || c.type;
      if (id === name || id.startsWith(name)) { c.visible = visible; n++; }
    }
    return n;
  }

  /** resolves after `n` finished frames, with their samples */
  private frames(n: number): Promise<FrameSample[]> {
    return new Promise((res) => {
      const got: FrameSample[] = [];
      const l = (s: FrameSample) => { got.push(s); if (got.length >= n) { this.stats.listeners.delete(l); res(got); } };
      this.stats.listeners.add(l);
    });
  }

  /**
   * Same-page A/B: `rounds` × (apply a, settle, record `frames`; apply b, settle, record `frames`).
   * a / b are setup functions (they may be async), e.g.
   *   cmusim.perf.ab(() => cmusim.pipeline.toggle('gtao', true), () => cmusim.pipeline.toggle('gtao', false))
   */
  async ab(a: () => unknown, b: () => unknown, opts: { rounds?: number; frames?: number; settle?: number } = {}) {
    const rounds = opts.rounds ?? 3, frames = opts.frames ?? 60, settle = opts.settle ?? 5;
    const gpuWas = this.stats.measureGpu;
    this.stats.measureGpu = true;
    const onGpu = this.stats.onGpu;
    const sides: { s: FrameSample[]; g: number[] }[] = [{ s: [], g: [] }, { s: [], g: [] }];
    let side = -1;
    this.stats.onGpu = (ms) => { onGpu?.(ms); if (side >= 0) sides[side].g.push(ms); };
    try {
      for (let r = 0; r < rounds; r++) {
        for (const [i, fn] of [[0, a], [1, b]] as const) {
          side = -1;
          await fn();
          await this.frames(settle);
          side = i;
          sides[i].s.push(...(await this.frames(frames)));
        }
      }
    } finally {
      side = -1;
      this.stats.onGpu = onGpu;
      this.stats.measureGpu = gpuWas;
    }
    const med = (v: number[]) => percentile(Float64Array.from(v).sort(), 0.5);
    const sum = ({ s, g }: { s: FrameSample[]; g: number[] }): AbSide => ({
      frameMs: med(s.map((f) => f.ms)), cpuMs: med(s.map((f) => f.cpu)), gpuMs: g.length ? med(g) : null,
      calls: med(s.map((f) => f.calls)), triangles: med(s.map((f) => f.triangles)), frames: s.length,
    });
    const A = sum(sides[0]), B = sum(sides[1]);
    const ratio = (x: number | null, y: number | null) => (x && y != null ? Math.round((y / x) * 1000) / 1000 : null);
    return {
      a: A, b: B, rounds, frames,
      ratio: { frameMs: ratio(A.frameMs, B.frameMs), cpuMs: ratio(A.cpuMs, B.cpuMs), gpuMs: ratio(A.gpuMs, B.gpuMs), calls: ratio(A.calls, B.calls), triangles: ratio(A.triangles, B.triangles) },
    };
  }

  api() {
    const load = this.o.load;
    return {
      stats: this.stats,
      snapshot: () => this.stats.summary(),
      counts: () => this.stats.counts(),
      ab: (a: () => unknown, b: () => unknown, opts?: { rounds?: number; frames?: number; settle?: number }) => this.ab(a, b, opts),
      get load() { return { ...load.phases }; },
      get loadMs() { return load.loadMs; },
    };
  }
}
