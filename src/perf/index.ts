import * as THREE from 'three';
import type { RenderPipeline } from '../render/pipeline';
import type { Quality } from '../render/quality';
import { Bench, showBenchPanel, type BenchResult } from './bench';
import { PerfOverlay } from './overlay';
import { FrameStats } from './stats';
import { buildStress, type Stress, type StressOptions } from './stress';

/**
 * Performance instrumentation (permanent; costs nothing unless a flag is set, apart from one
 * renderer.info.reset() per frame).
 *
 *   ?perf                     overlay: fps, frame ms p50/p95 (2 s window), cpu/gpu ms, renderer.info
 *                             calls/triangles (whole frame incl. shadow + post passes), programs,
 *                             textures, geometries, JS heap
 *   ?bench                    ~30 s fixed camera path at the current quality (see bench.ts), then a
 *                             results panel and window.cmusim.benchResult
 *   ?bench=low,medium,high    one run per preset (?bench=all = all three); benchResults has every run
 *     &benchlen=S             recorded seconds per segment (default 9; small values for smoke tests)
 *     defaults when absent:   &weather=clear &time=14:00 &date=2026-07-15 (full summer canopy, so
 *                             results don't drift with the calendar; &season= also overrides)
 *   ?stress=N [&crowd=M]      synthetic content load (see stress.ts); also &stressshare=1, &crowddraw=mesh
 *
 * window.cmusim additions:
 *   perf.snapshot()           rolling-window summary (same numbers as the overlay)
 *   perf.load / perf.loadMs   load phase durations (ms) / navigation start → ready
 *   bench, benchResult, benchResults (await cmusim.bench.done in scripts)
 *   stress                    { source, sourceTriangles, group } when ?stress / &crowd is set
 *   layers()                  top-level scene objects and landscape sub-groups with triangle counts
 *   setLayer(name, visible)   hide/show by exact name or prefix (e.g. 'grass-ring', 'plants', 'trees',
 *                             'SkyDome', 'model:', 'stress') for attribution; returns objects changed
 *   pipeline.toggle(name, on?) / pipeline.passes() / pipeline.override({...})  (src/render/pipeline.ts)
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

/** Load-phase stopwatch: lap('data') records ms since the previous lap. */
export class LoadTimer {
  readonly phases: Record<string, number> = {};
  private t = performance.now();
  loadMs = 0;
  constructor() { this.phases.boot = Math.round(this.t); }
  lap(name: string) {
    const now = performance.now();
    this.phases[name] = Math.round((this.phases[name] ?? 0) + now - this.t);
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
}

export class Perf {
  readonly stats: FrameStats;
  readonly overlay: PerfOverlay | null = null;
  bench: Bench | null = null;
  stress: Stress | null = null;

  constructor(private readonly o: PerfOptions) {
    this.stats = new FrameStats(o.renderer);
    if (o.params.has('perf')) {
      this.stats.measureGpu = true;
      this.overlay = new PerfOverlay(this.stats, () => {
        const r = o.renderer, s = r.getSize(new THREE.Vector2());
        return `${o.pipeline.quality} ${s.x}x${s.y}@${r.getPixelRatio()}`;
      });
    }
  }

  /** ?stress / &crowd: add the synthetic load (after the hand-built models are in). */
  addStress(models: StressOptions['models'], streets: StressOptions['streets'], half: number) {
    const p = this.o.params;
    const n = Math.max(0, Math.floor(Number(p.get('stress') || 0)));
    const crowd = Math.max(0, Math.floor(Number(p.get('crowd') || 0)));
    if (!n && !crowd) return null;
    this.stress = buildStress({
      scene: this.o.scene, models, streets, ground: this.o.ground, half, buildings: n, crowd,
      shareGeometry: p.get('stressshare') === '1', crowdMeshes: p.get('crowddraw') === 'mesh',
    });
    this.o.scene.add(this.stress.group);
    return { buildings: n, crowd, ...this.stress };
  }

  /** ?bench: create the runner (start() it once loading has finished). */
  createBench(): Bench | null {
    const p = this.o.params;
    if (!p.has('bench')) return null;
    const v = (p.get('bench') || '').toLowerCase();
    const all: Quality[] = ['low', 'medium', 'high'];
    let presets = v === 'all' ? all : v.split(',').filter((q): q is Quality => (all as string[]).includes(q));
    if (!presets.length) presets = [this.o.pipeline.quality];
    const gl = this.o.renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    const gpu = String(gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
    this.bench = new Bench({
      camera: this.o.camera, pipeline: this.o.pipeline, stats: this.stats, ground: this.o.ground, presets,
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
    b.start();
    const results = await b.done;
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

  api() {
    const load = this.o.load;
    return {
      stats: this.stats,
      snapshot: () => this.stats.summary(),
      get load() { return { ...load.phases }; },
      get loadMs() { return load.loadMs; },
    };
  }
}
