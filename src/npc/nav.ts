import type { NavData, NavEdge, SpotKind } from './types';
import { SPOT_KINDS } from './kinds';

/**
 * Runtime queries on public/data/npc_nav.json (docs/NPC.md). Everything is packed into typed arrays once; no query
 * allocates. Ids are the indices of NavData's arrays.
 *
 *   WalkGraph   nodes, edges with arc lengths, the nearest node / edge / spots around a point, a point along an edge
 *   Router      where to turn at every node to reach a goal: one shortest-path field per goal, shared by everybody
 *               going there, computed a few hundred nodes per frame and kept for the goals used last
 *   Surface     the height people stand at: terrain, steps and ramps, bridge decks
 */
const CELL = 16;

/** npc_nav.json parsed line by line (the builder breaks it every ~24 KB; it is plain JSON all the same), awaiting `pause`
 * between lines so that no frame waits for all of it. */
export async function parseNav(text: string, pause: () => Promise<void>): Promise<NavData> {
  const out: Record<string, unknown[]> = {};
  let list: unknown[] = [];
  for (const line of text.split('\n')) {
    const key = /^"(\w+)":\[$/.exec(line);
    if (key) { list = out[key[1]] = []; continue; }
    if (line.length < 3) continue;   // brackets
    for (const it of JSON.parse(`[${line.endsWith(',') ? line.slice(0, -1) : line}]`) as unknown[]) list.push(it);
    await pause();
  }
  return out as unknown as NavData;
}

/** Items in a uniform grid, as one start table and one item list. */
class Grid {
  readonly start: Uint32Array; readonly items: Uint32Array;
  readonly x0: number; readonly y0: number; readonly nx: number; readonly ny: number;
  constructor(x0: number, y0: number, nx: number, ny: number, entries: [cell: number, item: number][]) {
    this.x0 = x0; this.y0 = y0; this.nx = nx; this.ny = ny;
    this.start = new Uint32Array(nx * ny + 1);
    for (const [c] of entries) this.start[c + 1]++;
    for (let i = 0; i < nx * ny; i++) this.start[i + 1] += this.start[i];
    const at = this.start.slice();
    this.items = new Uint32Array(entries.length);
    for (const [c, i] of entries) this.items[at[c]++] = i;
  }
  static bounds(xy: ArrayLike<number>) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i < xy.length; i += 2) {
      if (xy[i] < x0) x0 = xy[i]; if (xy[i] > x1) x1 = xy[i];
      if (xy[i + 1] < y0) y0 = xy[i + 1]; if (xy[i + 1] > y1) y1 = xy[i + 1];
    }
    if (!(x1 >= x0)) x0 = y0 = x1 = y1 = 0;
    return { x0, y0, nx: Math.floor((x1 - x0) / CELL) + 1, ny: Math.floor((y1 - y0) / CELL) + 1 };
  }
}

/** a position on a path: written by the queries that return one */
export interface PathPoint { x: number; y: number; /** unit direction of travel */ dx: number; dy: number }

export class WalkGraph {
  readonly nodeXY: Float32Array;
  /** edges at node n: adj[adjStart[n] .. adjStart[n + 1]): the edge id * 2, + 1 when it is walked from b to a */
  readonly adjStart: Uint32Array; readonly adj: Uint32Array;
  readonly edgeA: Uint32Array; readonly edgeB: Uint32Array; readonly edgeLen: Float32Array;
  /** walking effort: length, more on steps and at crosswalks */
  readonly edgeCost: Float32Array;
  readonly spotXY: Float32Array; readonly spotKind: Uint8Array;
  private pts: Float32Array; private arc: Float32Array; private ptStart: Uint32Array;
  private nodeGrid: Grid; private spotGrid: Grid; private edgeGrid: Grid;

  readonly nav: Pick<NavData, 'nodes' | 'edges' | 'spots'>;

  constructor(nav: Pick<NavData, 'nodes' | 'edges' | 'spots'>) {
    this.nav = nav;
    const { nodes, edges, spots } = nav, N = nodes.length, E = edges.length;
    this.nodeXY = new Float32Array(N * 2);
    nodes.forEach((p, i) => { this.nodeXY[i * 2] = p[0]; this.nodeXY[i * 2 + 1] = p[1]; });
    this.edgeA = new Uint32Array(E); this.edgeB = new Uint32Array(E);
    this.edgeLen = new Float32Array(E); this.edgeCost = new Float32Array(E);
    this.ptStart = new Uint32Array(E + 1);
    edges.forEach((e, i) => { this.ptStart[i + 1] = this.ptStart[i] + e.path.length; });
    this.pts = new Float32Array(this.ptStart[E] * 2); this.arc = new Float32Array(this.ptStart[E]);
    const degree = new Uint32Array(N + 1);
    const B = Grid.bounds(this.nodeXY);
    const inEdges: [number, number][] = [];
    const cellAt = (x: number, y: number) => Math.min(Math.max(Math.floor((y - B.y0) / CELL), 0), B.ny - 1) * B.nx + Math.min(Math.max(Math.floor((x - B.x0) / CELL), 0), B.nx - 1);
    edges.forEach((e, i) => {
      this.edgeA[i] = e.a; this.edgeB[i] = e.b;
      degree[e.a + 1]++; degree[e.b + 1]++;
      let s = 0;
      const cells = new Set<number>();
      e.path.forEach((p, k) => {
        const j = this.ptStart[i] + k;
        this.pts[j * 2] = p[0]; this.pts[j * 2 + 1] = p[1];
        if (k) {
          const q = e.path[k - 1], l = Math.hypot(p[0] - q[0], p[1] - q[1]);
          s += l;
          for (let t = 0, n = Math.ceil(l / 4) + 1; t <= n; t++) cells.add(cellAt(q[0] + (p[0] - q[0]) * t / n, q[1] + (p[1] - q[1]) * t / n));
        }
        this.arc[j] = s;
      });
      for (const c of cells) inEdges.push([c, i]);
      this.edgeLen[i] = s;
      this.edgeCost[i] = edgeCost(e, s);
    });
    for (let i = 0; i < N; i++) degree[i + 1] += degree[i];
    this.adjStart = degree.slice();
    this.adj = new Uint32Array(E * 2);
    const at = degree;
    edges.forEach((e, i) => { this.adj[at[e.a]++] = i * 2; this.adj[at[e.b]++] = i * 2 + 1; });
    this.spotXY = new Float32Array(spots.length * 2); this.spotKind = new Uint8Array(spots.length);
    spots.forEach((s, i) => { this.spotXY[i * 2] = s.at[0]; this.spotXY[i * 2 + 1] = s.at[1]; this.spotKind[i] = SPOT_KINDS.indexOf(s.kind); });
    this.edgeGrid = new Grid(B.x0, B.y0, B.nx, B.ny, inEdges);
    this.nodeGrid = pointGrid(this.nodeXY);
    this.spotGrid = pointGrid(this.spotXY);
  }

  /** the nearest node within `r` m, or -1 */
  nearestNode(x: number, y: number, r = 40): number { return nearest(this.nodeGrid, this.nodeXY, x, y, r); }

  /** Spots within `r` m of a kind (or any): their ids into `out`; returns how many (at most out.length). */
  spotsNear(x: number, y: number, r: number, out: Uint32Array | Int32Array, kind?: SpotKind): number {
    const g = this.spotGrid, want = kind === undefined ? -1 : SPOT_KINDS.indexOf(kind);
    const i0 = Math.max(Math.floor((x - r - g.x0) / CELL), 0), i1 = Math.min(Math.floor((x + r - g.x0) / CELL), g.nx - 1);
    const j0 = Math.max(Math.floor((y - r - g.y0) / CELL), 0), j1 = Math.min(Math.floor((y + r - g.y0) / CELL), g.ny - 1);
    let n = 0;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const c = j * g.nx + i;
      for (let k = g.start[c]; k < g.start[c + 1]; k++) {
        const s = g.items[k], dx = this.spotXY[s * 2] - x, dy = this.spotXY[s * 2 + 1] - y;
        if (dx * dx + dy * dy > r * r || (want >= 0 && this.spotKind[s] !== want)) continue;
        if (n === out.length) return n;
        out[n++] = s;
      }
    }
    return n;
  }

  /** arc length on the edge found by the last nearestEdge() */
  hitS = 0;
  /** The edge whose path passes nearest to a point (within `r` m), or -1; its arc length there is left in `hitS`. */
  nearestEdge(x: number, y: number, r = 24): number {
    const g = this.edgeGrid;
    const i0 = Math.max(Math.floor((x - r - g.x0) / CELL), 0), i1 = Math.min(Math.floor((x + r - g.x0) / CELL), g.nx - 1);
    const j0 = Math.max(Math.floor((y - r - g.y0) / CELL), 0), j1 = Math.min(Math.floor((y + r - g.y0) / CELL), g.ny - 1);
    let best = -1, bd = r * r;
    const P = this.pts;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const c = j * g.nx + i;
      for (let k = g.start[c]; k < g.start[c + 1]; k++) {
        const e = g.items[k];
        for (let p = this.ptStart[e]; p < this.ptStart[e + 1] - 1; p++) {
          const ax = P[p * 2], ay = P[p * 2 + 1], ux = P[p * 2 + 2] - ax, uy = P[p * 2 + 3] - ay, l2 = ux * ux + uy * uy;
          const t = l2 > 0 ? Math.min(Math.max(((x - ax) * ux + (y - ay) * uy) / l2, 0), 1) : 0;
          const dx = ax + ux * t - x, dy = ay + uy * t - y, d = dx * dx + dy * dy;
          if (d < bd) { bd = d; best = e; this.hitS = this.arc[p] + Math.sqrt(l2) * t; }
        }
      }
    }
    return best;
  }

  /** The point `s` m along an edge (from b when `reverse`). */
  along(edge: number, s: number, reverse: boolean, out: PathPoint): PathPoint {
    const L = this.edgeLen[edge], q = Math.min(Math.max(reverse ? L - s : s, 0), L);
    let lo = this.ptStart[edge], hi = this.ptStart[edge + 1] - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (this.arc[m] <= q) lo = m; else hi = m; }
    const P = this.pts, l = this.arc[hi] - this.arc[lo] || 1, t = (q - this.arc[lo]) / l, sg = reverse ? -1 : 1;
    const ux = P[hi * 2] - P[lo * 2], uy = P[hi * 2 + 1] - P[lo * 2 + 1];
    out.x = P[lo * 2] + ux * t; out.y = P[lo * 2 + 1] + uy * t;
    out.dx = (ux / l) * sg; out.dy = (uy / l) * sg;
    return out;
  }

  /** the node at the far end of a directed edge (id * 2 + reversed) */
  headOf(de: number) { return de & 1 ? this.edgeA[de >> 1] : this.edgeB[de >> 1]; }
}

function edgeCost(e: NavEdge, length: number) {
  if (e.kind === 'steps') return length * 1.6;
  if (e.kind === 'crosswalk') return length + (e.junction !== undefined ? 10 : 3);   // the wait at the kerb
  return length * (e.width < 1.4 ? 1.15 : 1);
}

function pointGrid(xy: Float32Array) {
  const b = Grid.bounds(xy);
  const entries: [number, number][] = [];
  for (let i = 0; i < xy.length / 2; i++) entries.push([Math.floor((xy[i * 2 + 1] - b.y0) / CELL) * b.nx + Math.floor((xy[i * 2] - b.x0) / CELL), i]);
  return new Grid(b.x0, b.y0, b.nx, b.ny, entries);
}

function nearest(g: Grid, xy: Float32Array, x: number, y: number, r: number): number {
  const ci = Math.floor((x - g.x0) / CELL), cj = Math.floor((y - g.y0) / CELL), rings = Math.ceil(r / CELL);
  let best = -1, bd = r * r;
  for (let ring = 0; ring <= rings; ring++) {
    if (best >= 0 && (ring - 1) * CELL > Math.sqrt(bd)) break;
    for (let j = cj - ring; j <= cj + ring; j++) {
      if (j < 0 || j >= g.ny) continue;
      const step = j === cj - ring || j === cj + ring ? 1 : Math.max(2 * ring, 1);
      for (let i = ci - ring; i <= ci + ring; i += step) {
        if (i < 0 || i >= g.nx) continue;
        const c = j * g.nx + i;
        for (let k = g.start[c]; k < g.start[c + 1]; k++) {
          const n = g.items[k], dx = xy[n * 2] - x, dy = xy[n * 2 + 1] - y, d = dx * dx + dy * dy;
          if (d < bd) { bd = d; best = n; }
        }
      }
    }
  }
  return best;
}

/** no way from here to the goal */
export const NO_WAY = 0xffffffff;

interface Field { goal: number; next: Uint32Array; cost: Float32Array; used: number; ready: boolean }

/**
 * Routes as next-step fields. `field(goal)` gives, once ready, for every node the directed edge (id * 2 + reversed) to take
 * towards the goal; until then null (ask again next frame: stand, or walk on). `update()` does the work, at most `budget`
 * nodes a call. Fields are pooled: the one unused longest is recomputed for a new goal, so hold the goal, not the array.
 */
export class Router {
  private fields: Field[] = [];
  private byGoal = new Map<number, Field>();
  private queue: Field[] = [];
  private heap: Uint32Array; private pos: Int32Array; private size = 0;
  private running: Field | null = null;
  private tick = 0;
  /** fields computed so far */
  made = 0;

  private g: WalkGraph;
  readonly capacity: number;

  constructor(g: WalkGraph, capacity = 96) {
    this.g = g; this.capacity = capacity;
    const n = g.nodeXY.length / 2;
    this.heap = new Uint32Array(n + 1);
    this.pos = new Int32Array(n).fill(-1);
  }

  field(goal: number): Uint32Array | null {
    let f = this.byGoal.get(goal);
    if (!f) {
      if (this.queue.length >= 32) return null; // ask again later
      f = this.take();
      if (!f) return null;
      f.goal = goal; f.ready = false;
      this.byGoal.set(goal, f);
      this.queue.push(f);
    }
    f.used = this.tick;
    return f.ready ? f.next : null;
  }

  /** effort (about metres) from a node to the goal, Infinity while unknown */
  cost(goal: number, node: number): number {
    const f = this.byGoal.get(goal);
    return f?.ready ? f.cost[node] : Infinity;
  }

  private take(): Field | undefined {
    const n = this.pos.length;
    if (this.fields.length < this.capacity) {
      const f: Field = { goal: -1, next: new Uint32Array(n), cost: new Float32Array(n), used: 0, ready: false };
      this.fields.push(f);
      return f;
    }
    let old: Field | undefined;
    for (const f of this.fields) if (f.ready && f.used < this.tick - 2 && (!old || f.used < old.used)) old = f;
    if (old) this.byGoal.delete(old.goal);
    return old;
  }

  update(budget = 400): void {
    this.tick++;
    const { g } = this;
    while (budget > 0) {
      let f = this.running;
      if (!f) {
        f = this.queue.shift() ?? null;
        if (!f) return;
        this.running = f;
        f.next.fill(NO_WAY); f.cost.fill(Infinity);
        this.pos.fill(-1);
        this.size = 0;
        f.cost[f.goal] = 0;
        this.push(f.goal, f.cost);
      }
      while (this.size && budget-- > 0) {
        const n = this.pop(f.cost), c = f.cost[n];
        for (let k = g.adjStart[n]; k < g.adjStart[n + 1]; k++) {
          const de = g.adj[k], m = g.headOf(de), d = c + g.edgeCost[de >> 1];
          if (d < f.cost[m]) {
            f.cost[m] = d;
            f.next[m] = de ^ 1;   // from m back over the same edge
            this.push(m, f.cost);
          }
        }
      }
      if (!this.size) { f.ready = true; f.used = this.tick; this.running = null; this.made++; }
    }
  }

  // a binary heap on cost, with positions for decrease-key
  private push(n: number, cost: Float32Array) {
    let i = this.pos[n];
    if (i < 0) i = this.size++;
    const h = this.heap;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (cost[h[p]] <= cost[n]) break;
      h[i] = h[p]; this.pos[h[i]] = i; i = p;
    }
    h[i] = n; this.pos[n] = i;
  }
  private pop(cost: Float32Array): number {
    const h = this.heap, top = h[0], last = h[--this.size];
    this.pos[top] = -1;
    if (this.size) {
      let i = 0;
      for (;;) {
        let c = i * 2 + 1;
        if (c >= this.size) break;
        if (c + 1 < this.size && cost[h[c + 1]] < cost[h[c]]) c++;
        if (cost[h[c]] >= cost[last]) break;
        h[i] = h[c]; this.pos[h[i]] = i; i = c;
      }
      h[i] = last; this.pos[last] = i;
    }
    return top;
  }
}

// ---------------------------------------------------------------------------------------------- heights
type P2 = readonly number[];
export interface StairData { bottom: P2[]; top: P2[]; risers?: number; zBottom?: number; zTop?: number; landings?: { after: number; depth: number }[] }
export interface DeckData { kind: string; width: number; path: readonly (readonly (number | readonly number[] | number[])[])[]; xk?: number; walks?: [[number, number], [number, number]] }

/** quads with a height along (and for decks across) them, found through a grid */
export class Surface {
  /** per quad: four corners (left start, right start, right end, left end) and kind; heights by kind */
  private q: Float32Array; private z: Float32Array; private isStair: Uint8Array;
  private tread: Float32Array[] = [];
  private grid: Grid | null = null;
  private terrain: (x: number, y: number) => number;
  constructor(terrain: (x: number, y: number) => number, steps: readonly StairData[], ramps: readonly StairData[], decks: readonly DeckData[]) {
    this.terrain = terrain;
    const quads: number[] = [], zs: number[] = [], stair: number[] = [];
    const add = (a: P2, b: P2, c: P2, d: P2, z0: number, z1: number, z2: number, z3: number, s: number) => {
      quads.push(a[0], a[1], b[0], b[1], c[0], c[1], d[0], d[1]); zs.push(z0, z1, z2, z3); stair.push(s);
    };
    for (const [list, isSteps] of [[steps, true], [ramps, false]] as const) for (const s of list) {
      const [b0, b1] = s.bottom, [t0, t1] = s.top;
      const zB = s.zBottom ?? (terrain(b0[0], b0[1]) + terrain(b1[0], b1[1])) / 2, zT = s.zTop ?? (terrain(t0[0], t0[1]) + terrain(t1[0], t1[1])) / 2;
      let id = 0;
      if (isSteps) {   // the treads of src/landscape/structures.ts: [t where a tread begins, its height] ...
        const n = s.risers ?? 1, run = Math.hypot((t0[0] + t1[0] - b0[0] - b1[0]) / 2, (t0[1] + t1[1] - b0[1] - b1[1]) / 2);
        const lands = s.landings ?? [], sum = lands.reduce((a, l) => a + l.depth, 0), tread = Math.max((run - sum) / n, 0.05);
        const row = new Float32Array(n * 2);
        let d = 0;
        for (let k = 0; k < n; k++) {
          row[k * 2] = d / run; row[k * 2 + 1] = zB + ((zT - zB) * (k + 1)) / n;
          d = Math.min(d + tread + (lands.find((l) => l.after === k + 1)?.depth ?? 0), run);
        }
        id = this.tread.push(row);
      }
      add(b0, b1, t1, t0, zB, zB, zT, zT, id);
    }
    for (const d of decks) {
      const n = d.path.length, hw = d.width / 2, K = d.xk ?? 1;
      const px = (i: number, k: number) => d.path[i][k] as number;
      const nrm = (i: number) => { const a = Math.max(i - 1, 0), b = Math.min(i + 1, n - 1), dx = px(b, 0) - px(a, 0), dy = px(b, 1) - px(a, 1), l = Math.hypot(dx, dy) || 1; return [-dy / l, dx / l]; };
      const lo = -hw - (d.walks ? (d.walks[1][0] + d.walks[1][1]) / 2 : 0), hi = hw + (d.walks ? (d.walks[0][0] + d.walks[0][1]) / 2 : 0);
      const at = (i: number, o: number): [number[], number] => {
        const v = nrm(i), row = d.path[i][3] as number[] | undefined;
        let z = px(i, 2);
        if (row) { const x = Math.min(Math.max((o - lo) / (hi - lo), 0), 1) * K, k = Math.min(Math.floor(x), K - 1); z = row[k] + (row[k + 1] - row[k]) * (x - k); }
        return [[px(i, 0) + v[0] * o, px(i, 1) + v[1] * o], z];
      };
      for (let i = 0; i < n - 1; i++) {
        const strips = d.path[i][3] || d.path[i + 1][3] ? Math.min(K, 6) : 1;
        for (let k = 0; k < strips; k++) {
          const l = lo + ((hi - lo) * k) / strips, r = lo + ((hi - lo) * (k + 1)) / strips;
          const [a, za] = at(i, l), [b, zb] = at(i, r), [c, zc] = at(i + 1, r), [e, ze] = at(i + 1, l);
          add(a, b, c, e, za, zb, zc, ze, 0);
        }
      }
    }
    this.q = new Float32Array(quads); this.z = new Float32Array(zs); this.isStair = new Uint8Array(stair);
    if (!stair.length) return;
    const b = Grid.bounds(this.q), entries: [number, number][] = [];
    for (let i = 0; i < stair.length; i++) {
      const xs = [0, 2, 4, 6].map((k) => this.q[i * 8 + k]), ys = [1, 3, 5, 7].map((k) => this.q[i * 8 + k]);
      for (let y = Math.floor((Math.min(...ys) - b.y0) / CELL); y <= Math.floor((Math.max(...ys) - b.y0) / CELL); y++)
        for (let x = Math.floor((Math.min(...xs) - b.x0) / CELL); x <= Math.floor((Math.max(...xs) - b.x0) / CELL); x++) entries.push([y * b.nx + x, i]);
    }
    this.grid = new Grid(b.x0, b.y0, b.nx, b.ny, entries);
  }

  /** the highest walking surface at local (x, y) no more than a step (0.7 m) above `near`, or too low over the ground to
   *  be walked under; the top one without `near` */
  height(x: number, y: number, near = Infinity): number {
    const ground = this.terrain(x, y);
    let best = ground;
    const g = this.grid;
    if (!g) return best;
    const i = Math.floor((x - g.x0) / CELL), j = Math.floor((y - g.y0) / CELL);
    if (i < 0 || j < 0 || i >= g.nx || j >= g.ny) return best;
    const Q = this.q, c = j * g.nx + i;
    for (let k = g.start[c]; k < g.start[c + 1]; k++) {
      const n = g.items[k], o = n * 8;
      // inside the convex quad?
      let pos = 0, neg = 0;
      for (let e = 0; e < 4; e++) {
        const a = o + e * 2, b = o + ((e + 1) & 3) * 2;
        const s = (Q[b] - Q[a]) * (y - Q[a + 1]) - (Q[b + 1] - Q[a + 1]) * (x - Q[a]);
        if (s > 1e-4) pos++; else if (s < -1e-4) neg++;
      }
      if (pos && neg) continue;
      // how far along (0 at the first pair of corners, 1 at the last) and across
      const t = between(x, y, Q, o, 0, 2, 6, 4), z = n * 4;
      let h: number;
      const st = this.isStair[n];
      if (st) {
        const row = this.tread[st - 1];
        let r = row.length - 2;
        while (r > 0 && row[r] > t) r -= 2;
        h = row[r + 1];
      } else {
        const u = between(x, y, Q, o, 0, 6, 2, 4), Z = this.z;
        h = (Z[z] * (1 - u) + Z[z + 1] * u) * (1 - t) + (Z[z + 3] * (1 - u) + Z[z + 2] * u) * t;
      }
      if (h > best && (h <= near + 0.7 || h < ground + 1.9)) best = h;
    }
    return best;
  }
}

/** where (x, y) lies between line p-q (0) and line r-s (1) of a quad's corners, by distance to the two */
function between(x: number, y: number, Q: Float32Array, o: number, p: number, q: number, r: number, s: number): number {
  const d = (a: number, b: number) => {
    const ax = Q[o + a], ay = Q[o + a + 1], ux = Q[o + b] - ax, uy = Q[o + b + 1] - ay;
    return Math.abs(ux * (y - ay) - uy * (x - ax)) / (Math.hypot(ux, uy) || 1);
  };
  const a = d(p, q), b = d(r, s);
  return a + b > 1e-6 ? a / (a + b) : 0;
}
