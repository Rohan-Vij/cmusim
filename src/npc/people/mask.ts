import type { NavData, XY } from '../types';

/**
 * Where a person cannot stand: a 0.25 m bitmap over the map with building footprints, trunks, walls and furniture,
 * grown by a body's radius, so one bit lookup answers "is a person's centre here inside something?". Tiles are
 * allocated only where something stands. Pure (runs in Node); built in slices by src/npc/people/index.ts.
 */
export interface ObstacleSource {
  buildings?: readonly { groundMin: number; parts: readonly { outer: readonly XY[]; bottom: number; minHeight: number }[] }[];
  trees?: readonly { x: number; y: number; r: number }[];
  objects?: readonly { type: string; x: number; y: number; heading: number; size?: readonly number[] }[];
  lines?: readonly { type: string; path: readonly XY[]; width: number; closed: boolean }[];
  /** public/data/parked_cars.json: every stall with a car type counts as full */
  parked?: ParkedCars;
}
export interface ParkedCars { types: readonly { length: number; width: number }[]; fields: readonly string[]; stalls: readonly (readonly (number | null)[])[] }

const RES = 0.25;
const TILE = 256; // cells
const WORDS = (TILE * TILE) / 32;
/** how much every obstacle grows: a person's half depth */
export const BODY_GROW = 0.24;

/** half extents (along the facing axis' side, along the facing) or a radius for furniture without a `size` */
const SHAPE: Record<string, number | [number, number]> = {
  bench: [0.85, 0.3], bench_backless: [0.8, 0.25], cafe_set: 0.42, picnic_table: [0.9, 0.75], planter: [0.7, 0.7], planter_round: 0.5,
  bike_rack: [1.2, 0.4], trash: 0.3, trash_recycling: [0.55, 0.3], recycling: 0.3, light_post_tall: 0.14, lamp: 0.12, lamp_globe: 0.12,
  lamp_double: 0.12, utility_pole: 0.18, traffic_signal: 0.18, ped_signal: 0.1, fire_hydrant: 0.18, mailbox: 0.32, parking_meter: 0.1,
  pay_station: 0.25, stop_sign: 0.06, street_sign: 0.06, sign: 0.06, bus_stop_pole: 0.06, bollard: 0.14, bollard_light: 0.12, flagpole: 0.15,
  info_board: [0.7, 0.12], fountain: 1, sculpture: 1, dumpster: [0.9, 0.6], emergency_phone: 0.22, boulder: 0.5, cross: 0.3, plaque: 0.25,
  electrical_box: [0.4, 0.3], field_light: 0.25, statue: 0.8, column: 0.8, newspaper_box: 0.25, bike_repair_station: 0.25, scoreboard: [1.8, 0.2],
  booth: [1.6, 1.6], bleachers: [4, 1.7], soccer_goal: [3.7, 1], shrub: 0.4,
};
const WALLS = new Set(['retaining_wall', 'wall', 'fence', 'hedge', 'railing', 'seat_wall', 'guardrail', 'chainlink_fence', 'split_rail_fence', 'lattice_screen', 'tennis_net', 'picket_fence']);

export class ObstacleMask {
  private tiles = new Map<number, Uint32Array>();
  private xs: number[] = [];

  /** true when a person centred here overlaps something solid */
  blocked(x: number, y: number): boolean {
    const cx = Math.floor(x / RES), cy = Math.floor(y / RES);
    const t = this.tiles.get(((cx >> 8) + 2048) * 4096 + (cy >> 8) + 2048);
    if (t === undefined) return false;
    const k = (cy & 255) * TILE + (cx & 255);
    return (t[k >> 5] & (1 << (k & 31))) !== 0;
  }

  /** nothing solid on the straight line, ignoring the first and last metres given (a door, a seat) */
  clear(ax: number, ay: number, bx: number, by: number, skipA = 0, skipB = 0): boolean {
    const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy);
    for (let s = skipA; s <= L - skipB; s += 0.2) if (this.blocked(ax + (dx * s) / L, ay + (dy * s) / L)) return false;
    return true;
  }

  /** sets or clears the cells x0 .. x1 of one row, a word at a time */
  private run(cy: number, x0: number, x1: number, on: boolean) {
    const row = (cy & 255) * TILE, ty = (cy >> 8) + 2048;
    while (x0 <= x1) {
      const tx = x0 >> 8, last = Math.min(x1, tx * TILE + 255), key = (tx + 2048) * 4096 + ty;
      let t = this.tiles.get(key);
      if (!t && on) this.tiles.set(key, (t = new Uint32Array(WORDS)));
      if (t) for (let k = row + (x0 & 255), e = row + (last & 255); k <= e; ) {
        const w = k >> 5, hi = Math.min(e, w * 32 + 31), m = (hi - k === 31 ? -1 : ((1 << (hi - k + 1)) - 1) << (k & 31));
        if (on) t[w] |= m; else t[w] &= ~m;
        k = hi + 1;
      }
      x0 = last + 1;
    }
  }

  /** every cell centre within R of a segment: each row of a capsule is one run */
  private capsule(ax: number, ay: number, bx: number, by: number, R: number, on: boolean) {
    const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy), nx = L ? (-dy / L) * R : 0, ny = L ? (dx / L) * R : 0;
    for (let cy = Math.ceil((Math.min(ay, by) - R) / RES - 0.5), top = (Math.max(ay, by) + R) / RES - 0.5; cy <= top; cy++) {
      const y = (cy + 0.5) * RES;
      let lo = Infinity, hi = -Infinity;
      const da = R * R - (y - ay) * (y - ay), db = R * R - (y - by) * (y - by);
      if (da > 0) { const w = Math.sqrt(da); lo = ax - w; hi = ax + w; }
      if (db > 0) { const w = Math.sqrt(db); lo = Math.min(lo, bx - w); hi = Math.max(hi, bx + w); }
      if (Math.abs(dy) > 1e-6) for (let sg = -1; sg <= 1; sg += 2) {
        const u = (y - ay - sg * ny) / dy; // the two long sides
        if (u >= 0 && u <= 1) { const x = ax + sg * nx + u * dx; if (x < lo) lo = x; if (x > hi) hi = x; }
      }
      if (hi >= lo) this.run(cy, Math.ceil(lo / RES - 0.5), Math.floor(hi / RES - 0.5), on);
    }
  }

  disc(x: number, y: number, r: number) { this.capsule(x, y, x, y, r + BODY_GROW, true); }
  /** a thick segment (half width without the body) */
  segment(ax: number, ay: number, bx: number, by: number, half: number) { this.capsule(ax, ay, bx, by, half + BODY_GROW, true); }

  polygon(ring: readonly XY[]) {
    let y0 = Infinity, y1 = -Infinity;
    for (const p of ring) { if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1]; }
    const n = ring.length, xs = this.xs;
    for (let cy = Math.floor(y0 / RES); cy <= y1 / RES; cy++) {
      const y = (cy + 0.5) * RES;
      xs.length = 0;
      for (let i = 0, j = n - 1; i < n; j = i++) {
        const a = ring[j], b = ring[i];
        if (a[1] > y !== b[1] > y) xs.push(a[0] + ((y - a[1]) / (b[1] - a[1])) * (b[0] - a[0]));
      }
      xs.sort((p, q) => p - q);
      for (let k = 0; k + 1 < xs.length; k += 2) this.run(cy, Math.ceil(xs[k] / RES - 0.5), Math.ceil(xs[k + 1] / RES - 0.5) - 1, true);
    }
    for (let i = 0, j = n - 1; i < n; j = i++) this.segment(ring[j][0], ring[j][1], ring[i][0], ring[i][1], 0);
  }

  /** frees a strip: the navigation data was measured on the real models, so its walks are open (arcades, gates) */
  private carve(ax: number, ay: number, bx: number, by: number, r: number) { this.capsule(ax, ay, bx, by, r, false); }
  private *open(nav: Pick<NavData, 'nodes' | 'edges' | 'spots'>, most: number): Generator<void> {
    let n = 0;
    for (const e of nav.edges) {
      if (e.kind === 'crosswalk') continue;
      const r = Math.max(0.35, Math.min(most, e.width / 2 - BODY_GROW + 0.12));
      for (let k = 1; k < e.path.length; k++) this.carve(e.path[k - 1][0], e.path[k - 1][1], e.path[k][0], e.path[k][1], r);
      if (++n % 40 === 0) yield;
    }
    for (const s of nav.spots) {
      const p = nav.nodes[s.node];
      if (Math.hypot(p[0] - s.at[0], p[1] - s.at[1]) < 6) this.carve(p[0], p[1], s.at[0], s.at[1], 0.35);
      if (++n % 80 === 0) yield;
    }
  }

  /** rasterises everything; yields between small batches so the caller can spread it over idle time */
  *build(src: ObstacleSource, nav?: Pick<NavData, 'nodes' | 'edges' | 'spots'>): Generator<void> {
    for (const b of src.buildings ?? []) {
      for (const p of b.parts) if (p.bottom - b.groundMin < 2.2 && p.outer.length > 2) this.polygon(p.outer);
      yield;
    }
    if (nav) yield* this.open(nav, 6);
    let n = 0;
    for (const l of src.lines ?? []) {
      if (!WALLS.has(l.type)) continue;
      const m = l.path.length, half = Math.max(0.05, (l.width || 0.1) / 2);
      for (let i = 1; i < m + (l.closed ? 1 : 0); i++) this.segment(l.path[i - 1][0], l.path[i - 1][1], l.path[i % m][0], l.path[i % m][1], half);
      yield;
    }
    if (nav) yield* this.open(nav, 0.4);
    for (const t of src.trees ?? []) { this.disc(t.x, t.y, Math.min(0.45, Math.max(0.15, t.r * 0.06))); if (++n % 100 === 0) yield; }
    for (const o of src.objects ?? []) {
      const s = SHAPE[o.type];
      if (s === undefined) continue;
      if (typeof s === 'number' && !o.size) this.disc(o.x, o.y, s);
      else {
        const hw = o.size ? o.size[0] / 2 : (s as [number, number])[0], hd = o.size ? (o.size[1] || 0.1) / 2 : (s as [number, number])[1];
        this.box(o.x, o.y, o.heading, hw, hd);
      }
      if (++n % 40 === 0) yield;
    }
    const cars = src.parked;
    if (cars) {
      const [T, X, Y, H, Z] = ['type', 'x', 'y', 'heading', 'z'].map((k) => cars.fields.indexOf(k));
      for (const s of cars.stalls) {
        const t = s[T] === null ? undefined : cars.types[s[T]!];
        if (!t || s[X] === null || s[Y] === null || (s[Z] ?? 0) > 100) continue; // (on the garage's roof)
        this.box(s[X]!, s[Y]!, s[H] ?? 0, t.width / 2, t.length / 2);
        if (++n % 40 === 0) yield;
      }
    }
  }

  /** a rectangle by its middle, heading (degrees) and half extents */
  private box(x: number, y: number, heading: number, hw: number, hd: number) {
    const h = (heading * Math.PI) / 180, fx = Math.sin(h), fy = Math.cos(h), rx = fy, ry = -fx;
    this.polygon([[x + rx * hw + fx * hd, y + ry * hw + fy * hd], [x + rx * hw - fx * hd, y + ry * hw - fy * hd],
      [x - rx * hw - fx * hd, y - ry * hw - fy * hd], [x - rx * hw + fx * hd, y - ry * hw + fy * hd]]);
  }
}
