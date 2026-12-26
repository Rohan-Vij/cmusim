import type { GroundFeature, Streets, XY } from '../data';

/**
 * Wear of the roads and lots, as data for the ground map (no draw, no shader work of its own):
 *   roadPatches()  patches and utility cuts in the asphalt, painted into the class map like any paving: crisp edges with
 *                  a sealed seam, and in the far colour map too (GroundFeature.onto, src/groundRaster.ts)
 *   roadStains()   soft darkening for the contact texture (src/landscape/contactRaster.ts): the oily strip between the
 *                  wheel tracks of a lane, stronger where cars wait at a stop line, and oil drips in parking stalls
 * Everything follows from the street and parking data and a hash, so it is the same on every load.
 */

/** an oriented soft-edged stain: centre, half extents along / across its axis (unit vector u), falloff and darkening */
export interface Stain { x: number; y: number; ux: number; uy: number; hl: number; hw: number; r: number; a: number }

/** asphalt laid later: fresh and dark, or older than the road and bleached */
const PATCH_COLOURS = ['#45474b', '#494b4f', '#5a5b5d'];
const ONTO = ['road', 'parking', 'asphalt'];

/** a deterministic stream of numbers in [0, 1) */
function stream(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface Station { x: number; y: number; ux: number; uy: number }
/** points every `step` m along a path, with its direction */
function stations(path: XY[], step: number, first = step / 2): Station[] {
  const out: Station[] = [];
  let at = first;
  for (let i = 0, s = 0; i + 1 < path.length; i++) {
    const [x0, y0] = path[i], [x1, y1] = path[i + 1], l = Math.hypot(x1 - x0, y1 - y0);
    if (l < 1e-6) continue;
    const ux = (x1 - x0) / l, uy = (y1 - y0) / l;
    for (; at <= s + l; at += step) out.push({ x: x0 + ux * (at - s), y: y0 + uy * (at - s), ux, uy });
    s += l;
  }
  return out;
}

/** centres of a road's driving lanes, m left of its path (lanes run from the middle out; the rest is kerbside parking) */
export function laneCentres(width: number, lanes: [number, number]): number[] {
  const n = lanes[0] + lanes[1];
  if (!n) return [];
  const w = Math.min(width / n, 3.4);
  return Array.from({ length: n }, (_, i) => (i + 0.5 - n / 2) * w);
}

/** a road has a patch about every this many metres, and a cut across half of it */
const PATCH_EVERY = 38, CUT_EVERY = 95;

export function roadPatches(streets: Pick<Streets, 'roads' | 'fixtures'>): GroundFeature[] {
  const out: GroundFeature[] = [];
  const rnd = stream(1907);
  const rect = (x: number, y: number, ux: number, uy: number, hl: number, hw: number) => {
    const P = (l: number, w: number): XY => [x + ux * l - uy * w, y + uy * l + ux * w];
    out.push({
      cls: 'asphalt', colour: PATCH_COLOURS[Math.floor(rnd() * PATCH_COLOURS.length)], angle: (Math.atan2(uy, ux) * 180) / Math.PI,
      rings: [[P(-hl, -hw), P(hl, -hw), P(hl, hw), P(-hl, hw)]], onto: ONTO,
    });
  };
  for (const r of streets.roads) {
    const half = r.width / 2;
    for (const s of stations(r.path, PATCH_EVERY)) {
      const l = 0.9 + 2.6 * rnd() ** 2, w = 0.6 + 0.7 * rnd(), side = (rnd() * 2 - 1) * Math.max(0, half - w - 1.1), keep = rnd() < 0.7;
      if (keep) rect(s.x - s.uy * side, s.y + s.ux * side, s.ux, s.uy, l, w);
    }
    // a service trench from near the middle to near one kerb
    for (const s of stations(r.path, CUT_EVERY, CUT_EVERY * 0.35)) {
      const hl = (half - 1.3) / 2, side = (rnd() < 0.5 ? -1 : 1) * (hl + 0.15), hw = 0.42 + 0.2 * rnd(), keep = rnd() < 0.8;
      if (keep && hl > 0.7) rect(s.x - s.uy * side, s.y + s.ux * side, -s.uy, s.ux, hl, hw);
    }
  }
  // manholes were set again in a square of new asphalt, a few with the trench of their main
  for (const f of streets.fixtures) {
    const p = rnd(), q = rnd();
    if (f.type !== 'manhole' || p > 0.45) continue;
    const h = (f.heading * Math.PI) / 180, ux = Math.sin(h), uy = Math.cos(h);
    if (p < 0.13) rect(f.x + ux * (2 + 3 * q), f.y + uy * (2 + 3 * q), ux, uy, 3 + 3 * q, 0.6);
    else rect(f.x, f.y, ux, uy, 0.75 + 0.3 * q, 0.75 + 0.15 * q);
  }
  return out;
}

/** public/data/parked_cars.json, what is needed of it */
export interface Stalls { fields: string[]; stalls: (number | null)[][] }

/** darkening of the strip between the wheel tracks: on the open road, and at a stop line (over the last QUEUE m) */
const STRIP = 0.07, STRIP_STOP = 0.15, QUEUE = 14;
/** a stop bar: a solid white line at least this wide (m) */
const STOP_W = 0.4;

export function roadStains(streets: Pick<Streets, 'roads' | 'markings'>, parked?: Stalls | null): Stain[] {
  const out: Stain[] = [], rnd = stream(41);
  for (const r of streets.roads) {
    const lanes = laneCentres(r.width, r.lanes);
    for (const s of stations(r.path, 3)) for (const o of lanes) {
      out.push({ x: s.x - s.uy * o, y: s.y + s.ux * o, ux: s.ux, uy: s.uy, hl: 1.55, hw: 0.2, r: 0.75, a: STRIP * (0.6 + 0.8 * rnd()) });
    }
  }
  for (const m of streets.markings) {
    if (m.style !== 'solid' || m.colour !== 'white' || (m.width ?? 0) < STOP_W || m.path.length < 2) continue;
    const [a, b] = [m.path[0], m.path[m.path.length - 1]], w = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (w < 1.5) continue;
    // the traffic it stops drives on the right: with the road's middle on its left (a one-way road: along its path)
    const cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2, mid = nearestRoad(streets.roads, cx, cy);
    if (!mid) continue;
    let ux = -(b[1] - a[1]) / w, uy = (b[0] - a[0]) / w; // along the road
    if (mid.oneway ? ux * mid.ux + uy * mid.uy < 0 : (mid.x - cx) * -uy + (mid.y - cy) * ux < 0) { ux = -ux; uy = -uy; }
    const n = Math.max(1, Math.round(w / 3.4));
    for (let k = 0; k < n; k++) {
      const t = (k + 0.5) / n, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t;
      for (let d = 1.5; d < QUEUE; d += 1.5) {
        out.push({ x: x - ux * d, y: y - uy * d, ux, uy, hl: 0.8, hw: 0.2, r: 0.7, a: STRIP_STOP * (1 - d / QUEUE) * (0.75 + 0.5 * rnd()) });
      }
      // drips under the engine of the first cars in the queue
      for (const d of [2.1, 8.6]) out.push({ x: x - ux * d + (rnd() - 0.5) * 0.5, y: y - uy * d + (rnd() - 0.5) * 0.5, ux, uy, hl: 0.25, hw: 0.12, r: 0.45, a: 0.22 });
    }
  }
  if (parked) {
    const F = Object.fromEntries(parked.fields.map((f, i) => [f, i]));
    for (const s of parked.stalls) {
      const p = rnd(), q = rnd(), e = rnd();
      if (s[F.z] != null || p > 0.72) continue; // (a garage's deck is not the ground)
      const h = ((s[F.sh] as number) * Math.PI) / 180, ux = Math.sin(h), uy = Math.cos(h), l = (s[F.sd] as number) * 0.22, side = (q - 0.5) * 0.5;
      // sx, sy is the middle of the stall; most park nose in
      const f = (e < 0.8 ? 1 : -1) * l;
      out.push({ x: (s[F.sx] as number) + ux * f + uy * side, y: (s[F.sy] as number) + uy * f - ux * side, ux, uy, hl: 0.1 + 0.3 * e, hw: 0.08 + 0.1 * q, r: 0.4 + 0.2 * q, a: 0.12 + 0.2 * (p / 0.72) });
    }
  }
  return out;
}

/** the point of the nearest road's middle line within 12 m, its direction there, and whether traffic runs one way */
function nearestRoad(roads: Streets['roads'], x: number, y: number) {
  let best: { x: number; y: number; ux: number; uy: number; oneway: boolean } | null = null, bd = 12;
  for (const r of roads) for (let i = 0; i + 1 < r.path.length; i++) {
    const [ax, ay] = r.path[i], [bx, by] = r.path[i + 1], l = Math.hypot(bx - ax, by - ay);
    if (l < 1e-6) continue;
    const ux = (bx - ax) / l, uy = (by - ay) / l, t = Math.max(0, Math.min(l, (x - ax) * ux + (y - ay) * uy));
    const px = ax + ux * t, py = ay + uy * t, d = Math.hypot(px - x, py - y);
    if (d < bd) { bd = d; best = { x: px, y: py, ux, uy, oneway: r.lanes[0] === 0 }; }
  }
  return best;
}
