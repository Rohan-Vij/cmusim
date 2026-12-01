import type * as THREE from 'three';

/**
 * Frame statistics shared by the ?perf overlay and the ?bench runner.
 *
 * renderer.info is switched to manual reset (autoReset = false) and reset once per frame in
 * frameStart(), so `calls` / `triangles` are the totals of the WHOLE frame: shadow cascades,
 * the scene pass and every post pass (with autoReset three would only report the last pass).
 */
export interface FrameSample {
  /** wall time since the previous frame (rAF to rAF) */
  ms: number;
  /** JS time spent inside the frame callback (update + render submission) */
  cpu: number;
  calls: number;
  triangles: number;
}

export interface RendererCounts {
  calls: number;
  triangles: number;
  programs: number;
  textures: number;
  geometries: number;
}

export function percentile(sorted: ArrayLike<number>, p: number): number {
  if (!sorted.length) return NaN;
  const i = Math.min(sorted.length - 1, Math.max(0, Math.round(p * (sorted.length - 1))));
  return sorted[i];
}

export const heapMB = (): number | null => {
  const m = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
  return m ? Math.round((m.usedJSHeapSize / 1048576) * 10) / 10 : null;
};

/** GPU time of a block of GL work via EXT_disjoint_timer_query_webgl2 (null where unsupported). */
export class GpuTimer {
  private readonly gl: WebGL2RenderingContext;
  private readonly ext: { TIME_ELAPSED_EXT: number; GPU_DISJOINT_EXT: number } | null;
  private readonly free: WebGLQuery[] = [];
  private readonly pending: WebGLQuery[] = [];
  private active: WebGLQuery | null = null;
  /** called with each finished measurement (ms); results arrive a few frames late */
  onResult: ((ms: number) => void) | null = null;
  last: number | null = null;

  constructor(renderer: THREE.WebGLRenderer) {
    this.gl = renderer.getContext() as WebGL2RenderingContext;
    this.ext = this.gl.getExtension('EXT_disjoint_timer_query_webgl2');
  }

  get supported() { return !!this.ext; }

  begin() {
    if (!this.ext || this.active) return;
    this.poll();
    if (this.pending.length > 12) return; // results stalled: don't pile up queries
    const q = this.free.pop() ?? this.gl.createQuery();
    if (!q) return;
    this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, q);
    this.active = q;
  }

  end() {
    if (!this.ext || !this.active) return;
    this.gl.endQuery(this.ext.TIME_ELAPSED_EXT);
    this.pending.push(this.active);
    this.active = null;
  }

  private poll() {
    const gl = this.gl;
    // GPU_DISJOINT is a synchronous getParameter: only ask once a result is actually ready to be read
    if (!this.pending.length || !gl.getQueryParameter(this.pending[0], gl.QUERY_RESULT_AVAILABLE)) return;
    const disjoint = gl.getParameter(this.ext!.GPU_DISJOINT_EXT);
    while (this.pending.length) {
      const q = this.pending[0];
      if (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) break;
      const ns = gl.getQueryParameter(q, gl.QUERY_RESULT) as number;
      this.pending.shift();
      this.free.push(q);
      if (disjoint) continue;
      this.last = ns / 1e6;
      this.onResult?.(this.last);
    }
  }
}

/** Rolling window of frame samples (default 2 s) with percentile summaries. */
export class FrameStats {
  private readonly samples: (FrameSample & { t: number })[] = [];
  private readonly gpu: { t: number; ms: number }[] = [];
  private prev = 0;
  private start = 0;
  /** the last finished frame */
  last: FrameSample = { ms: 0, cpu: 0, calls: 0, triangles: 0 };
  /** called once per finished frame (the bench recorder hooks in here) */
  onFrame: ((s: FrameSample) => void) | null = null;
  /** more per-frame listeners (perf.ab, scripts); called after onFrame */
  readonly listeners = new Set<(s: FrameSample) => void>();
  /** called with each GPU frame time as it arrives (a few frames late) */
  onGpu: ((ms: number) => void) | null = null;
  /** time the GPU work of the frame (only while someone looks at it: costs a query per frame) */
  measureGpu = false;
  readonly timer: GpuTimer;

  constructor(private readonly renderer: THREE.WebGLRenderer, readonly windowMs = 2000) {
    renderer.info.autoReset = false;
    this.timer = new GpuTimer(renderer);
    this.timer.onResult = (ms) => {
      const t = performance.now();
      this.gpu.push({ t, ms });
      while (this.gpu.length && t - this.gpu[0].t > this.windowMs) this.gpu.shift();
      this.onGpu?.(ms);
    };
  }

  /** Call first thing in the animation-loop callback. */
  frameStart() {
    this.start = performance.now();
    this.renderer.info.reset();
  }

  /** Call last thing in the animation-loop callback. */
  frameEnd() {
    const now = performance.now();
    const r = this.renderer.info.render;
    const s: FrameSample = { ms: this.prev ? this.start - this.prev : 0, cpu: now - this.start, calls: r.calls, triangles: r.triangles };
    this.prev = this.start;
    this.last = s;
    if (!s.ms) return; // first frame has no interval
    this.samples.push({ ...s, t: now });
    while (this.samples.length && now - this.samples[0].t > this.windowMs) this.samples.shift();
    this.onFrame?.(s);
    for (const l of this.listeners) l(s);
  }

  counts(): RendererCounts {
    const i = this.renderer.info;
    return {
      calls: this.last.calls, triangles: this.last.triangles,
      programs: i.programs?.length ?? 0, textures: i.memory.textures, geometries: i.memory.geometries,
    };
  }

  /** Summary of the rolling window. */
  summary() {
    const ms = Float64Array.from(this.samples, (s) => s.ms).sort();
    const cpu = Float64Array.from(this.samples, (s) => s.cpu).sort();
    const gpu = Float64Array.from(this.gpu, (g) => g.ms).sort();
    const total = ms.reduce((a, b) => a + b, 0);
    return {
      fps: total ? (ms.length * 1000) / total : 0,
      p50: percentile(ms, 0.5), p95: percentile(ms, 0.95), worstMs: ms.length ? ms[ms.length - 1] : NaN,
      cpuP50: percentile(cpu, 0.5),
      gpuP50: gpu.length ? percentile(gpu, 0.5) : null,
      ...this.counts(),
      heapMB: heapMB(),
    };
  }
}
