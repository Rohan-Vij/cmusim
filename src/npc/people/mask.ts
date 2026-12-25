import type { XY } from '../types';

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
}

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
  bleachers: [4, 1.7], soccer_goal: [3.7, 1], shrub: 0.4,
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

  private set(cx: number, cy: number) {
    const key = ((cx >> 8) + 2048) * 4096 + (cy >> 8) + 2048;
    let t = this.tiles.get(key);
    if (!t) this.tiles.set(key, (t = new Uint32Array(WORDS)));
    const k = (cy & 255) * TILE + (cx & 255);
    t[k >> 5] |= 1 << (k & 31);
  }

  disc(x: number, y: number, r: number) {
    const R = r + BODY_GROW;
    for (let cy = Math.floor((y - R) / RES); cy <= (y + R) / RES; cy++) {
      const dy = (cy + 0.5) * RES - y, w2 = R * R - dy * dy;
      if (w2 <= 0) continue;
      const w = Math.sqrt(w2);
      for (let cx = Math.ceil((x - w) / RES - 0.5); (cx + 0.5) * RES <= x + w; cx++) this.set(cx, cy);
    }
  }

  /** a thick segment (half width without the body) */
  segment(ax: number, ay: number, bx: number, by: number, half: number) {
    const L = Math.hypot(bx - ax, by - ay), n = Math.max(1, Math.ceil(L / 0.2));
    for (let i = 0; i <= n; i++) this.disc(ax + ((bx - ax) * i) / n, ay + ((by - ay) * i) / n, half);
  }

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
      for (let k = 0; k + 1 < xs.length; k += 2)
        for (let cx = Math.ceil(xs[k] / RES - 0.5); (cx + 0.5) * RES <= xs[k + 1]; cx++) this.set(cx, cy);
    }
    for (let i = 0, j = n - 1; i < n; j = i++) this.segment(ring[j][0], ring[j][1], ring[i][0], ring[i][1], 0);
  }

  /** rasterises everything; yields between small batches so the caller can spread it over idle time */
  *build(src: ObstacleSource): Generator<void> {
    for (const b of src.buildings ?? []) {
      for (const p of b.parts) if (p.bottom - b.groundMin < 2.2 && p.outer.length > 2) this.polygon(p.outer);
      yield;
    }
    let n = 0;
    for (const t of src.trees ?? []) { this.disc(t.x, t.y, Math.min(0.45, Math.max(0.15, t.r * 0.06))); if (++n % 100 === 0) yield; }
    for (const l of src.lines ?? []) {
      if (!WALLS.has(l.type)) continue;
      const m = l.path.length, half = Math.max(0.05, (l.width || 0.1) / 2);
      for (let i = 1; i < m + (l.closed ? 1 : 0); i++) this.segment(l.path[i - 1][0], l.path[i - 1][1], l.path[i % m][0], l.path[i % m][1], half);
      yield;
    }
    for (const o of src.objects ?? []) {
      const s = SHAPE[o.type];
      if (s === undefined) continue;
      if (typeof s === 'number' && !o.size) this.disc(o.x, o.y, s);
      else {
        const hw = o.size ? o.size[0] / 2 : (s as [number, number])[0], hd = o.size ? (o.size[1] || 0.1) / 2 : (s as [number, number])[1];
        const h = (o.heading * Math.PI) / 180, fx = Math.sin(h), fy = Math.cos(h), rx = fy, ry = -fx;
        this.polygon([[o.x + rx * hw + fx * hd, o.y + ry * hw + fy * hd], [o.x + rx * hw - fx * hd, o.y + ry * hw - fy * hd],
          [o.x - rx * hw - fx * hd, o.y - ry * hw - fy * hd], [o.x - rx * hw + fx * hd, o.y - ry * hw + fy * hd]]);
      }
      if (++n % 40 === 0) yield;
    }
  }
}
