import type { FrameStats } from './stats';

const n = (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(2)}M` : v >= 1e4 ? `${(v / 1e3).toFixed(1)}k` : String(Math.round(v)));
const ms = (v: number | null) => (v == null || !Number.isFinite(v) ? '  -  ' : v.toFixed(1).padStart(5, ' '));

/** ?perf — small always-on stats box (bottom right), refreshed 4x a second. */
export class PerfOverlay {
  private readonly el = document.createElement('pre');
  private next = 0;

  constructor(private readonly stats: FrameStats, private readonly info: () => string) {
    this.el.id = 'perf'; // styles: #perf in src/style.css
    this.el.className = 'ui-panel';
    document.body.appendChild(this.el);
  }

  update() {
    const now = performance.now();
    if (now < this.next) return;
    this.next = now + 250;
    const s = this.stats.summary();
    const heap = s.heapMB != null ? `${s.heapMB.toFixed(0)} MB` : 'n/a';
    this.el.textContent = [
      `${s.fps.toFixed(1).padStart(5, ' ')} fps   ${this.info()}`,
      `frame p50 ${ms(s.p50)}  p95 ${ms(s.p95)} ms`,
      `cpu   p50 ${ms(s.cpuP50)}  gpu ${ms(s.gpuP50)} ms`,
      `calls ${n(s.calls).padStart(6, ' ')}  tris ${n(s.triangles)}`,
      `progs ${String(s.programs).padStart(6, ' ')}  tex ${s.textures}  geo ${s.geometries}`,
      `heap  ${heap}`,
    ].join('\n');
  }
}
