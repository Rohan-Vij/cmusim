/**
 * Curb faces for the buggy. Curbs are drawn by src/landscape/streets.ts but are not in the ColliderSet (the
 * walker steps over a 15 cm kerb). A buggy cannot: its wheels are ~15 cm across and the belly rides a few
 * centimetres off the road, so a full-height kerb is a wall from the road side and a drop from the sidewalk
 * side. (The race car rides up them: BuggySpec.climbsKerbs.) Dropped stretches (crosswalk ramps, driveways: `drops` in streets.json) are open.
 *
 * Pure: imports nothing at runtime. Coordinates in and out are three.js (x, z); the index works in the local
 * frame (east, north = -z) like streets.json.
 */
export interface CurbRunLike { path: [number, number][]; closed?: boolean; drops?: [number, number, string][] }

export interface CurbIndexOptions {
  /**
   * kerb is open (flat) where this says so, local frame (east, north): e.g. the race corridor, where the street data
   * puts a kerb across the Sweepstakes line. Tested every OPEN_STEP m along each run.
   */
  open?: ((x: number, y: number) => boolean) | null;
}

export interface CurbHit {
  /** fraction of the move (0..1) where it crosses the curb line */
  t: number;
  /** horizontal unit normal (three.js x, z) pointing to the road side */
  nx: number; nz: number;
  /** true when climbing from the road onto the sidewalk (blocked); false when dropping off it */
  up: boolean;
}

export interface CurbQuery {
  cross(x0: number, z0: number, x1: number, z1: number): CurbHit | null;
}

const CELL = 8;
/** the ramp either side of a drop is passable for this much of its length (streets.ts FLARE = 1.2 m) */
const DROP_PAD = 0.6;
/** resolution of the `open` mask along a run, m */
const OPEN_STEP = 0.25;

export class CurbIndex implements CurbQuery {
  /** segments as flat floats: ax, ay, bx, by (local frame) */
  private readonly seg: number[] = [];
  private readonly cells = new Map<number, number[]>();
  readonly count: number;

  constructor(runs: CurbRunLike[], opts: CurbIndexOptions = {}) {
    const mask = opts.open ?? null;
    for (const run of runs) {
      const pts = run.closed ? [...run.path, run.path[0]] : run.path;
      const open = (run.drops ?? []).map(([a, b]) => [a - DROP_PAD, b + DROP_PAD] as const);
      let s = 0;
      for (let i = 0; i + 1 < pts.length; i++) {
        const [ax, ay] = pts[i], [bx, by] = pts[i + 1];
        const len = Math.hypot(bx - ax, by - ay);
        if (len < 1e-3) continue;
        // split the segment around open (dropped) intervals
        let cuts: [number, number][] = [[0, len]];
        for (const [o0, o1] of open) {
          const lo = o0 - s, hi = o1 - s;
          if (hi <= 0 || lo >= len) continue;
          const next: [number, number][] = [];
          for (const [c0, c1] of cuts) {
            if (hi <= c0 || lo >= c1) { next.push([c0, c1]); continue; }
            if (lo > c0) next.push([c0, lo]);
            if (hi < c1) next.push([hi, c1]);
          }
          cuts = next;
        }
        const ux = (bx - ax) / len, uy = (by - ay) / len;
        if (mask) {
          // split again where the mask opens the kerb (tested at the middle of each OPEN_STEP piece)
          const next: [number, number][] = [];
          for (const [c0, c1] of cuts) {
            let run0 = -1;
            const steps = Math.max(1, Math.ceil((c1 - c0) / OPEN_STEP));
            for (let k = 0; k <= steps; k++) {
              const a = c0 + ((c1 - c0) * k) / steps, b = c0 + ((c1 - c0) * (k + 1)) / steps;
              const m = (a + b) / 2;
              const closed = k < steps && !mask(ax + ux * m, ay + uy * m);
              if (closed && run0 < 0) run0 = a;
              if (!closed && run0 >= 0) { next.push([run0, a]); run0 = -1; }
            }
          }
          cuts = next;
        }
        for (const [c0, c1] of cuts) {
          if (c1 - c0 < 0.05) continue;
          this.add(ax + ux * c0, ay + uy * c0, ax + ux * c1, ay + uy * c1);
        }
        s += len;
      }
    }
    this.count = this.seg.length / 4;
  }

  private key(i: number, j: number) { return (i + 4096) * 8192 + (j + 4096); }

  private add(ax: number, ay: number, bx: number, by: number) {
    const id = this.seg.length;
    this.seg.push(ax, ay, bx, by);
    const i0 = Math.floor(Math.min(ax, bx) / CELL), i1 = Math.floor(Math.max(ax, bx) / CELL);
    const j0 = Math.floor(Math.min(ay, by) / CELL), j1 = Math.floor(Math.max(ay, by) / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const k = this.key(i, j);
      let list = this.cells.get(k);
      if (!list) this.cells.set(k, (list = []));
      list.push(id);
    }
  }

  /** First curb line crossed by the move (x0, z0) → (x1, z1) in three.js coordinates, or null. */
  cross(x0: number, z0: number, x1: number, z1: number): CurbHit | null {
    const px = x0, py = -z0, qx = x1, qy = -z1;
    const i0 = Math.floor(Math.min(px, qx) / CELL), i1 = Math.floor(Math.max(px, qx) / CELL);
    const j0 = Math.floor(Math.min(py, qy) / CELL), j1 = Math.floor(Math.max(py, qy) / CELL);
    let best: CurbHit | null = null;
    const rx = qx - px, ry = qy - py;
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const list = this.cells.get(this.key(i, j));
      if (!list) continue;
      for (const id of list) {
        const ax = this.seg[id], ay = this.seg[id + 1], bx = this.seg[id + 2], by = this.seg[id + 3];
        const sx = bx - ax, sy = by - ay;
        const den = rx * sy - ry * sx;
        if (Math.abs(den) < 1e-12) continue;
        const t = ((ax - px) * sy - (ay - py) * sx) / den;
        const u = ((ax - px) * ry - (ay - py) * rx) / den;
        if (t < 0 || t > 1 || u < 0 || u > 1) continue;
        if (best && t >= best.t) continue;
        // road on the LEFT of the run direction: left normal (-sy, sx)
        const len = Math.hypot(sx, sy);
        const lx = -sy / len, ly = sx / len;
        const startLeft = (px - ax) * lx + (py - ay) * ly > 0;
        best = { t, nx: lx, nz: -ly, up: startLeft };
      }
    }
    return best;
  }
}
