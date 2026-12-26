import type { NavData, NavEdge, SpotKind } from '../types';

/**
 * The walking graph for people: flat arrays, routes (A* with a personal taste per walker), and the usable corridor of
 * every edge. Pure (runs in Node).
 *
 * A route is a list of codes: edge * 2 + direction (0 = from a to b). Along an edge, `s` is the arc length in the
 * walking direction and a lateral offset is positive to the walker's right.
 */
export const KIND = { sidewalk: 0, path: 1, plaza: 2, steps: 3, crosswalk: 4 } as const;
export const SPOT: Record<SpotKind, number> = { door: 0, bench: 1, cafe: 2, busstop: 3, lawn: 4, stand: 5, court: 6, edge: 7 };

/** cost per metre by kind: people prefer campus walks and plazas */
const COST = [1.05, 1, 0.95, 1.25, 1.15];
const STEP = 1; // m between corridor samples

/** cost a metre assumed for the rest of a route: high enough that long searches stay short; routes keep their length */
const GUESS = 1.12;

export class WalkGraph {
  readonly nNodes: number;
  readonly nEdges: number;
  readonly nx: Float32Array;
  readonly ny: Float32Array;
  readonly ea: Int32Array;
  readonly eb: Int32Array;
  readonly len: Float32Array;
  readonly kind: Uint8Array;
  readonly width: Float32Array;
  readonly junction: Int32Array;
  /** connected component of a node (the biggest one is `main`) */
  readonly comp: Int32Array;
  main = 0;
  /** points of edge e: pts[p0[e] .. p0[e + 1] - 1], with their arc length */
  private p0: Int32Array;
  private px: Float32Array;
  private py: Float32Array;
  private ps: Float32Array;
  /** deck height of each point and node on a bridge, else NaN */
  private pz: Float32Array;
  readonly nz: Float32Array;
  /** codes leaving node n: adj[a0[n] .. a0[n + 1] - 1] */
  readonly a0: Int32Array;
  readonly adj: Int32Array;
  /** corridor samples (5 cm units, positive to the right walking a -> b), from cor0[e], made on first use */
  private cor: Int8Array[] = [];
  /** 1: something solid stands across the whole width somewhere (found by the sweep): walked only when there is no other way */
  readonly bad: Uint8Array;
  cliffs = 0;
  /** 1: open ground beside it (no road, no bridge): people may step off it to pass each other */
  readonly soft: Uint8Array;
  private nav: NavData;
  /** result of at() / corridor() */
  x = 0; y = 0; tx = 0; ty = 1; lo = 0; hi = 0;
  // A*
  private g: Float32Array;
  private from: Int32Array;
  private seen: Uint32Array;
  private stamp = 0;
  private heap: Int32Array;
  private key: Float32Array;
  private heapN = 0;

  private readonly blocked: ((x: number, y: number) => boolean) | null;

  constructor(nav: NavData, blocked: ((x: number, y: number) => boolean) | null) {
    this.blocked = blocked;
    const N = (this.nNodes = nav.nodes.length), E = (this.nEdges = nav.edges.length);
    this.nx = new Float32Array(N); this.ny = new Float32Array(N);
    nav.nodes.forEach((p, i) => { this.nx[i] = p[0]; this.ny[i] = p[1]; });
    this.ea = new Int32Array(E); this.eb = new Int32Array(E); this.len = new Float32Array(E); this.kind = new Uint8Array(E);
    this.width = new Float32Array(E); this.junction = new Int32Array(E).fill(-1); this.bad = new Uint8Array(E); this.soft = new Uint8Array(E); this.nav = nav; this.p0 = new Int32Array(E + 1);
    let np = 0;
    nav.edges.forEach((e) => (np += Math.max(2, e.path.length)));
    this.px = new Float32Array(np); this.py = new Float32Array(np); this.ps = new Float32Array(np); this.pz = new Float32Array(np).fill(NaN); this.nz = new Float32Array(N).fill(NaN);
    const deg = new Int32Array(N + 1);
    let k = 0;
    nav.edges.forEach((e: NavEdge, i) => {
      this.ea[i] = e.a; this.eb[i] = e.b; this.kind[i] = KIND[e.kind]; this.width[i] = e.width;
      if (e.junction !== undefined && e.junction !== null) this.junction[i] = e.junction;
      this.p0[i] = k;
      const path = e.path.length >= 2 ? e.path : [nav.nodes[e.a], nav.nodes[e.b]];
      const z = e.z && e.z.length === path.length ? e.z : null;
      let s = 0;
      path.forEach((p, j) => {
        if (j) s += Math.hypot(p[0] - path[j - 1][0], p[1] - path[j - 1][1]);
        if (z) this.pz[k] = z[j];
        this.px[k] = p[0]; this.py[k] = p[1]; this.ps[k++] = s;
      });
      if (z) { this.nz[e.a] = z[0]; this.nz[e.b] = z[path.length - 1]; }
      this.len[i] = Math.max(s, 0.01);
      deg[e.a]++; deg[e.b]++;
    });
    this.p0[E] = k;
    this.a0 = new Int32Array(N + 1);
    for (let i = 0; i < N; i++) this.a0[i + 1] = this.a0[i] + deg[i];
    this.adj = new Int32Array(this.a0[N]);
    const at = this.a0.slice();
    for (let i = 0; i < E; i++) { this.adj[at[this.ea[i]]++] = i * 2; this.adj[at[this.eb[i]]++] = i * 2 + 1; }
    this.comp = new Int32Array(N).fill(-1);
    const stack: number[] = [], size: number[] = [];
    for (let i = 0; i < N; i++) {
      if (this.comp[i] >= 0) continue;
      const c = size.length;
      size.push(0); stack.push(i); this.comp[i] = c;
      while (stack.length) {
        const n = stack.pop()!;
        size[c]++;
        for (let q = this.a0[n]; q < this.a0[n + 1]; q++) { const m = this.end(this.adj[q]); if (this.comp[m] < 0) { this.comp[m] = c; stack.push(m); } }
      }
    }
    for (let c = 1; c < size.length; c++) if (size[c] > size[this.main]) this.main = c;
    this.g = new Float32Array(N); this.from = new Int32Array(N); this.seen = new Uint32Array(N);
    this.heap = new Int32Array(E * 2 + 16); this.key = new Float32Array(E * 2 + 16);
  }

  /** node a code ends / starts at */
  end(code: number) { return code & 1 ? this.ea[code >> 1] : this.eb[code >> 1]; }
  start(code: number) { return code & 1 ? this.eb[code >> 1] : this.ea[code >> 1]; }

  /** centre-line point and unit tangent at arc length s of a code -> x, y, tx, ty */
  at(code: number, s: number): void {
    const e = code >> 1, rev = code & 1, L = this.len[e], a = this.p0[e], b = this.p0[e + 1] - 1;
    let q = rev ? L - s : s;
    q = q < 0 ? 0 : q > L ? L : q;
    let i = a;
    while (i < b - 1 && this.ps[i + 1] < q) i++;
    const dx = this.px[i + 1] - this.px[i], dy = this.py[i + 1] - this.py[i], l = this.ps[i + 1] - this.ps[i] || 1, u = (q - this.ps[i]) / l;
    this.x = this.px[i] + dx * u; this.y = this.py[i] + dy * u;
    const sg = rev ? -1 : 1, d = Math.hypot(dx, dy) || 1;
    this.tx = (sg * dx) / d; this.ty = (sg * dy) / d;
  }

  /** the bridge deck's height at s of a code; NaN on the ground */
  deck(code: number, s: number): number {
    const e = code >> 1, a = this.p0[e], b = this.p0[e + 1] - 1;
    if (Number.isNaN(this.pz[a])) return NaN;
    const q = code & 1 ? this.len[e] - s : s;
    let i = a;
    while (i < b - 1 && this.ps[i + 1] < q) i++;
    const u = (q - this.ps[i]) / (this.ps[i + 1] - this.ps[i] || 1);
    return this.pz[i] + (this.pz[i + 1] - this.pz[i]) * (u < 0 ? 0 : u > 1 ? 1 : u);
  }

  /** usable lateral range at s of a code -> lo, hi (m, right positive) */
  corridor(code: number, s: number): void {
    const e = code >> 1, c = this.cor[e] ?? this.sweep(e), rev = code & 1, n = c.length >> 1;
    let i = Math.round((rev ? this.len[e] - s : s) / STEP);
    i = i < 0 ? 0 : i >= n ? n - 1 : i;
    const lo = c[i * 2] * 0.05, hi = c[i * 2 + 1] * 0.05;
    this.lo = rev ? -hi : lo; this.hi = rev ? -lo : hi;
  }

  /** measures every corridor now (some 50 ms in all), in slices */
  *prepare(ground?: (x: number, y: number) => number): Generator<void> {
    // cells of 4 m that a lane or turn comes near: beside those nobody steps off the walk
    const road = new Set<number>(), cell = (x: number, y: number) => (Math.floor(x / 4) + 2048) * 4096 + Math.floor(y / 4) + 2048;
    let c = 0;
    for (const l of [...this.nav.lanes, ...this.nav.turns]) {
      for (let k = 1; k < l.path.length; k++) {
        const [ax, ay] = l.path[k - 1], [bx, by] = l.path[k], n = Math.ceil(Math.hypot(bx - ax, by - ay) / 4);
        for (let q = 0; q <= n; q++) { const x = ax + ((bx - ax) * q) / n, y = ay + ((by - ay) * q) / n; for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) road.add(cell(x + i * 4, y + j * 4)); }
      }
      if (++c % 40 === 0) yield;
    }
    for (let e = 0; e < this.nEdges; e++) {
      if ((this.kind[e] !== KIND.path && this.kind[e] !== KIND.plaza) || !Number.isNaN(this.pz[this.p0[e]])) continue;
      let free = 1;
      for (let s = 0; s <= this.len[e] + 3 && free; s += 4) { this.at(e * 2, s); if (road.has(cell(this.x, this.y))) free = 0; }
      this.soft[e] = free;
      if (e % 200 === 199) yield;
    }
    // a walk over the edge of a wall or down a cliff: only when there is no other way
    if (ground) for (let e = 0; e < this.nEdges; e++) {
      if (this.kind[e] === KIND.steps || !Number.isNaN(this.pz[this.p0[e]])) continue;
      let last = NaN;
      for (let s = 0; s <= this.len[e]; s += 1) { this.at(e * 2, s); const z = ground(this.x, this.y); if (Math.abs(z - last) > 1.5) { this.bad[e] = 1; this.cliffs++; break; } last = z; }
      if (e % 60 === 59) yield;
    }
    for (let e = 0; e < this.nEdges; e++) { if (!this.cor[e]) this.sweep(e); if (e % 8 === 7) yield; }
  }

  private row = new Uint8Array(80);
  private sweep(e: number): Int8Array {
    const n = Math.max(2, Math.round(this.len[e] / STEP) + 1), out = new Int8Array(n * 2), raw = new Float32Array(n * 2);
    const half = Math.min(6.3, Math.max(0.05, this.width[e] / 2 - 0.3)), D = 0.2, m = Math.floor(half / D);
    const dl = this.len[e] / (n - 1), row = this.row;
    for (let i = 0; i < n; i++) {
      let bl = 0, bh = 0;
      if (this.blocked) {
        // a lateral lane is free when nothing stands in it for half a step to both sides
        row.fill(1, 0, 2 * m + 1);
        for (let q = -2; q <= 2; q++) {
          this.at(e * 2, (i + q / 4) * dl);
          for (let k = -m; k <= m; k++) if (row[k + m] && this.blocked(this.x + this.ty * k * D, this.y - this.tx * k * D)) row[k + m] = 0;
        }
      }
      if (!this.blocked) { bl = -half; bh = half; }
      else {
        // the free run nearest the centre line that is wide enough, else the widest one
        let best = -1, run = NaN;
        for (let k = -m; k <= m + 1; k++) {
          const d = k * D, free = k <= m && row[k + m] === 1;
          if (free && Number.isNaN(run)) run = d;
          if (!free && !Number.isNaN(run)) {
            const hi = d - D, w = hi - run, off = run > 0 ? run : hi < 0 ? -hi : 0;
            const score = Math.min(w, 1.2) * 3 + w * 0.3 - off;
            if (best < 0 || score > best) { best = Math.max(score, 0); bl = run; bh = hi; }
            run = NaN;
          }
        }
        if (best < 0 && this.kind[e] !== KIND.crosswalk) this.bad[e] = 1;
      }
      raw[i * 2] = bl; raw[i * 2 + 1] = bh;
    }
    for (let i = 0; i < n; i++) {
      // look a sample ahead and behind so walkers move over before the obstacle
      let lo = raw[i * 2], hi = raw[i * 2 + 1];
      for (let k = Math.max(0, i - 1); k <= Math.min(n - 1, i + 1); k++) {
        const l = Math.max(lo, raw[k * 2]), h = Math.min(hi, raw[k * 2 + 1]);
        if (l <= h) { lo = l; hi = h; }
      }
      out[i * 2] = Math.round(lo / 0.05); out[i * 2 + 1] = Math.round(hi / 0.05);
    }
    this.cor[e] = out;
    return out;
  }

  /**
   * A* from node `a` to node `b` into out[at ..]; returns the number of codes (0: unreachable or the same node), -n when the
   * route was cut to `max` codes. `taste` makes walkers differ; `avoid` is a code not to start with (a U-turn);
   * `roomy` keeps off walks narrower than about 2 m where it can (joggers).
   */
  route(a: number, b: number, taste: number, avoid: number, out: Int32Array, at: number, max: number, roomy = false): number {
    if (a === b || this.comp[a] !== this.comp[b]) return 0;
    const { nx, ny, g, from, seen } = this, st = ++this.stamp, gx = nx[b], gy = ny[b];
    this.heapN = 0;
    g[a] = 0; from[a] = -1; seen[a] = st;
    this.push(a, 0);
    let found = false;
    while (this.heapN) {
      const k0 = this.key[0], n = this.pop();
      if (n === b) { found = true; break; }
      if (k0 > g[n] + Math.hypot(nx[n] - gx, ny[n] - gy) * GUESS + 0.01) continue; // stale
      for (let q = this.a0[n]; q < this.a0[n + 1]; q++) {
        const code = this.adj[q], e = code >> 1, m = this.end(code);
        let c = this.len[e] * COST[this.kind[e]] * (0.86 + 0.28 * hash01(e * 7919 + taste));
        if (n === a && code === avoid) c += 40;
        if (this.kind[e] === KIND.crosswalk) c += 6;
        if (this.bad[e]) c = c * 3 + 25;
        if (roomy && this.width[e] < 2.1 && this.kind[e] !== KIND.crosswalk) c *= 3;
        const v = g[n] + c;
        if (seen[m] === st && v >= g[m]) continue;
        seen[m] = st; g[m] = v; from[m] = code;
        this.push(m, v + Math.hypot(nx[m] - gx, ny[m] - gy) * GUESS);
      }
    }
    if (!found) return 0;
    let n = 0;
    for (let c = from[b]; c >= 0; c = from[this.start(c)]) n++;
    const keep = Math.min(n, max);
    let i = n;
    for (let c = from[b]; c >= 0; c = from[this.start(c)]) if (--i < keep) out[at + i] = c;
    return keep < n ? -keep : keep;
  }

  private push(n: number, k: number) {
    const { heap, key } = this;
    let i = this.heapN++;
    if (i >= heap.length) { this.heapN--; return; }
    while (i > 0) { const p = (i - 1) >> 1; if (key[p] <= k) break; heap[i] = heap[p]; key[i] = key[p]; i = p; }
    heap[i] = n; key[i] = k;
  }
  private pop(): number {
    const { heap, key } = this, top = heap[0], N = --this.heapN, n = heap[N], k = key[N];
    let i = 0;
    for (;;) {
      let c = 2 * i + 1;
      if (c >= N) break;
      if (c + 1 < N && key[c + 1] < key[c]) c++;
      if (key[c] >= k) break;
      heap[i] = heap[c]; key[i] = key[c]; i = c;
    }
    heap[i] = n; key[i] = k;
    return top;
  }

  /** the edge out of the end of `code` that turns least (never back unless it is a dead end) */
  onward(code: number, avoidCrossing: boolean): number {
    this.at(code, this.len[code >> 1]);
    const tx = this.tx, ty = this.ty, n = this.end(code);
    let best = -1, bv = -Infinity;
    for (let q = this.a0[n]; q < this.a0[n + 1]; q++) {
      const c = this.adj[q];
      if (c === (code ^ 1)) continue;
      this.at(c, 0);
      const v = this.tx * tx + this.ty * ty - (avoidCrossing && this.kind[c >> 1] === KIND.crosswalk ? 1.2 : 0);
      if (v > bv) { bv = v; best = c; }
    }
    return best;
  }
}

/** a stable 0..1 number from an integer */
export function hash01(n: number): number {
  n = Math.imul(n ^ (n >>> 15), 0x2c1b3c6d);
  n = Math.imul(n ^ (n >>> 12), 0x297a2d39);
  return ((n ^ (n >>> 15)) >>> 0) / 4294967296;
}
