/**
 * Tree trunks as vertical cylinders for the character controller, in a 2D spatial hash (8 m cells).
 * Trees are instanced and never go into the triangle BVH; a trunk is a circle (local east / north) from the
 * ground up to its fork. Radii follow src/landscape/trees.ts (trunk ≈ 0.075 × crown radius).
 */
export interface TrunkTree { x: number; y: number; h: number; r: number; kind?: string }

const CELL = 8;
const key = (i: number, j: number) => i * 73856093 ^ j * 19349663;

export class TrunkSet {
  /** per trunk: x, y (local), radius, base elevation, top elevation */
  private readonly data: Float32Array;
  private readonly cells = new Map<number, number[]>();
  readonly count: number;

  constructor(trees: TrunkTree[], ground: (x: number, y: number) => number) {
    this.data = new Float32Array(trees.length * 5);
    let n = 0;
    for (const t of trees) {
      if (!(t.h > 1.5) || !Number.isFinite(t.x) || !Number.isFinite(t.y)) continue;
      const r = Math.min(0.55, Math.max(0.12, (t.kind === 'conifer' ? 0.06 : 0.075) * t.r));
      const base = ground(t.x, t.y);
      const o = n * 5;
      this.data[o] = t.x; this.data[o + 1] = t.y; this.data[o + 2] = r;
      this.data[o + 3] = base - 0.5; this.data[o + 4] = base + Math.max(1.8, t.h * 0.3);
      const k = key(Math.floor(t.x / CELL), Math.floor(t.y / CELL));
      (this.cells.get(k) ?? this.cells.set(k, []).get(k)!).push(n);
      n++;
    }
    this.count = n;
  }

  /**
   * Push a vertical capsule (local x, y; vertical span y0..y1 in three.js Y; radius) out of every trunk it
   * overlaps. Writes the corrected position into `out` ([x, y]) and returns the number of trunks touched.
   */
  resolve(x: number, y: number, y0: number, y1: number, radius: number, out: number[]): number {
    const d = this.data;
    let hits = 0;
    const i0 = Math.floor((x - radius - 0.6) / CELL), i1 = Math.floor((x + radius + 0.6) / CELL);
    const j0 = Math.floor((y - radius - 0.6) / CELL), j1 = Math.floor((y + radius + 0.6) / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const list = this.cells.get(key(i, j));
      if (!list) continue;
      for (const n of list) {
        const o = n * 5;
        if (y1 < d[o + 3] || y0 > d[o + 4]) continue;
        const dx = x - d[o], dy = y - d[o + 1];
        const min = radius + d[o + 2];
        const q = dx * dx + dy * dy;
        if (q >= min * min) continue;
        const l = Math.sqrt(q);
        if (l < 1e-6) { x += min; continue; }
        x = d[o] + (dx / l) * min;
        y = d[o + 1] + (dy / l) * min;
        hits++;
      }
    }
    out[0] = x; out[1] = y;
    return hits;
  }

  /**
   * Every trunk whose circle comes within `reach` m of (x, y) (local frame): visit(cx, cy, r, base, top), with the
   * vertical span in three.js Y. For swept tests by other bodies (the buggies, src/vehicles/physics.ts).
   */
  near(x: number, y: number, reach: number, visit: (cx: number, cy: number, r: number, base: number, top: number) => void): void {
    const d = this.data;
    const pad = reach + 0.6;
    const i0 = Math.floor((x - pad) / CELL), i1 = Math.floor((x + pad) / CELL);
    const j0 = Math.floor((y - pad) / CELL), j1 = Math.floor((y + pad) / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const list = this.cells.get(key(i, j));
      if (!list) continue;
      for (const n of list) {
        const o = n * 5;
        const dx = d[o] - x, dy = d[o + 1] - y, m = reach + d[o + 2];
        if (dx * dx + dy * dy > m * m) continue;
        visit(d[o], d[o + 1], d[o + 2], d[o + 3], d[o + 4]);
      }
    }
  }

  /** Nearest trunk hit by a horizontal-ish ray (local frame, 2D), for raycasts: distance along the 2D ray or -1. */
  raycast2D(x: number, y: number, dx: number, dy: number, max: number): number {
    const l = Math.hypot(dx, dy);
    if (l < 1e-6) return -1;
    dx /= l; dy /= l;
    let best = -1;
    const steps = Math.ceil(max / CELL) + 1;
    const seen = new Set<number>();
    for (let s = 0; s <= steps; s++) {
      const px = x + dx * s * CELL, py = y + dy * s * CELL;
      for (let i = Math.floor(px / CELL) - 1; i <= Math.floor(px / CELL) + 1; i++) for (let j = Math.floor(py / CELL) - 1; j <= Math.floor(py / CELL) + 1; j++) {
        const list = this.cells.get(key(i, j));
        if (!list) continue;
        for (const n of list) {
          if (seen.has(n)) continue;
          seen.add(n);
          const o = n * 5, d = this.data;
          const cx = d[o] - x, cy = d[o + 1] - y, r = d[o + 2];
          const t = cx * dx + cy * dy;
          const q = cx * cx + cy * cy - t * t;
          if (q > r * r) continue;
          const hit = t - Math.sqrt(r * r - q);
          if (hit >= 0 && hit <= max && (best < 0 || hit < best)) best = hit;
        }
      }
    }
    return best;
  }
}
