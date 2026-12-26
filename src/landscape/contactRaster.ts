import type { Building, LandLine, LandObject, Tree, XY } from '../data';
import { gridHeight, type HeightGrid } from '../heightGrid';
import type { Stain } from './wear';

/**
 * The static contact shadows' raster (what and why: ./contact.ts), without three.js or a DOM: src/ground.worker.ts runs it off
 * the main thread.
 */
export interface ContactJob {
  raster: Raster;
  heights: Float32Array;
  grid: HeightGrid;
  buildings: Pick<Building, 'parts'>[];
  /** hero collision proxies: positions, triangle index and world matrix (column-major) */
  walls: { pos: Float32Array; index: ArrayLike<number> | null; m: ArrayLike<number> }[];
  lines: LandLine[];
  objects: LandObject[];
  trees: Pick<Tree, 'x' | 'y' | 'h'>[];
  /** oil and tyre marks on the roads and lots (./wear.ts) */
  stains?: Stain[];
}

/** darkening at the wall foot and band width (m) for building walls */
const WALL_AO = 0.42, WALL_R = 1.6;
/** footprint edges are trusted to ~0.3 m: the band starts that far inside the footprint */
const WALL_IN = 0.3;

interface LineRule { a: number; r: number }
const LINE_AO: Record<string, LineRule> = {
  wall: { a: 0.3, r: 0.6 }, retaining_wall: { a: 0.3, r: 0.6 }, seat_wall: { a: 0.28, r: 0.45 },
  planter_edge: { a: 0.22, r: 0.35 }, hedge: { a: 0.32, r: 0.55 }, gabion_wall: { a: 0.3, r: 0.55 },
};

/** per object type: footprint [w across, d along the heading] m (the spec's size wins), darkening, falloff (m) */
interface ObjRule { w: number; d: number; a: number; r: number }
const OBJ_AO: Record<string, ObjRule> = {
  bench: { w: 1.8, d: 0.6, a: 0.32, r: 0.35 }, bench_backless: { w: 1.8, d: 0.5, a: 0.3, r: 0.32 },
  cafe_set: { w: 1.2, d: 1.2, a: 0.26, r: 0.35 }, picnic_table: { w: 1.9, d: 1.6, a: 0.32, r: 0.4 },
  chair: { w: 0.5, d: 0.5, a: 0.22, r: 0.25 }, trash: { w: 0.55, d: 0.55, a: 0.36, r: 0.28 },
  trash_recycling: { w: 1.1, d: 0.55, a: 0.36, r: 0.3 }, dumpster: { w: 2.0, d: 1.5, a: 0.42, r: 0.5 },
  bollard: { w: 0.24, d: 0.24, a: 0.32, r: 0.25 }, bollard_light: { w: 0.26, d: 0.26, a: 0.32, r: 0.25 },
  planter: { w: 1.2, d: 1.2, a: 0.36, r: 0.4 }, planter_round: { w: 1.1, d: 1.1, a: 0.36, r: 0.4 },
  bike_rack: { w: 2.0, d: 0.5, a: 0.18, r: 0.3 }, fire_hydrant: { w: 0.35, d: 0.35, a: 0.3, r: 0.22 },
  mailbox: { w: 0.5, d: 0.5, a: 0.28, r: 0.25 }, electrical_box: { w: 0.9, d: 0.6, a: 0.34, r: 0.3 },
  info_board: { w: 1.2, d: 0.3, a: 0.24, r: 0.3 }, parking_meter: { w: 0.25, d: 0.25, a: 0.22, r: 0.2 },
  emergency_phone: { w: 0.4, d: 0.4, a: 0.26, r: 0.25 }, bus_shelter: { w: 4.0, d: 1.6, a: 0.3, r: 0.55 },
  shrub: { w: 1.4, d: 1.4, a: 0.36, r: 0.45 }, boulder: { w: 1.2, d: 1.0, a: 0.36, r: 0.35 },
  statue: { w: 1.2, d: 1.2, a: 0.32, r: 0.4 }, sculpture: { w: 1.5, d: 1.5, a: 0.3, r: 0.45 },
  lamp: { w: 0.3, d: 0.3, a: 0.22, r: 0.22 }, light_post_tall: { w: 0.35, d: 0.35, a: 0.22, r: 0.25 },
  kiosk: { w: 2.5, d: 2.0, a: 0.34, r: 0.5 }, umbrella: { w: 2.4, d: 2.4, a: 0.12, r: 0.6 },
};
/** bands are drawn in pieces at most this long (m) */
const BAND_PIECE = 4;
/** tree trunk foot: darkening and reach beyond the trunk (m) */
const TRUNK_AO = 0.3, TRUNK_R = 0.7;

/** Raster target: the ground map's contact buffer in local metres (GroundMap.contactRaster()). */
export interface Raster { data: Uint8Array; w: number; h: number; x0: number; y0: number; sx: number; sy: number }

/** 1 at 0, 0 at 1 (smoothstep falloff) */
const fall = (t: number) => (t <= 0 ? 1 : t >= 1 ? 0 : 1 - t * t * (3 - 2 * t));
function put(r: Raster, i: number, j: number, v: number) {
  const o = j * r.w + i, b = Math.round(v * 255);
  if (b > r.data[o]) r.data[o] = b;
}

/**
 * A band along segment a-b: darkening `a` at the segment, falling to 0 at `reach` m. `inner` (m): how far it
 * reaches onto the left side (the inside of a CCW footprint) at full strength; Infinity = both sides alike.
 */
function band(r: Raster, ax: number, ay: number, bx: number, by: number, a: number, reach: number, inner: number) {
  const dx = bx - ax, dy = by - ay, len2 = dx * dx + dy * dy;
  if (len2 < 1e-6) return;
  const len = Math.sqrt(len2);
  if (len > BAND_PIECE) {
    // long (diagonal) edges in pieces, so each piece scans a small box: the strongest of the pieces is the same band
    const n = Math.ceil(len / BAND_PIECE);
    for (let k = 0; k < n; k++) band(r, ax + (dx * k) / n, ay + (dy * k) / n, ax + (dx * (k + 1)) / n, ay + (dy * (k + 1)) / n, a, reach, inner);
    return;
  }
  const nx = dy / len, ny = -dx / len; // right-hand normal: the outside of a CCW ring
  const m = reach + 1 / r.sx;
  const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - m - r.x0) * r.sx)), i1 = Math.min(r.w - 1, Math.ceil((Math.max(ax, bx) + m - r.x0) * r.sx));
  const j0 = Math.max(0, Math.floor((Math.min(ay, by) - m - r.y0) * r.sy)), j1 = Math.min(r.h - 1, Math.ceil((Math.max(ay, by) + m - r.y0) * r.sy));
  for (let j = j0; j <= j1; j++) {
    const py = r.y0 + (j + 0.5) / r.sy - ay;
    for (let i = i0; i <= i1; i++) {
      const px = r.x0 + (i + 0.5) / r.sx - ax;
      const side = px * nx + py * ny; // > 0 outside
      if (side < -inner) continue;
      const t = Math.max(0, Math.min(1, (px * dx + py * dy) / len2));
      const ex = px - t * dx, ey = py - t * dy;
      const d = inner === Infinity ? Math.sqrt(ex * ex + ey * ey) : side < 0 ? 0 : Math.sqrt(ex * ex + ey * ey);
      if (d >= reach) continue;
      put(r, i, j, a * fall(d / reach));
    }
  }
}

/** Soft oriented box (centre, half extents across / along, compass heading deg): ~a inside, 0 at `reach` m out. */
function box(r: Raster, cx: number, cy: number, hw: number, hd: number, headingDeg: number, a: number, reach: number) {
  const th = headingDeg * Math.PI / 180;
  // heading 0: across = east, along = north; the heading turns it clockwise
  const ux = Math.cos(th), uy = -Math.sin(th), vx = Math.sin(th), vy = Math.cos(th);
  const m = Math.hypot(hw, hd) + reach + 1 / r.sx;
  const i0 = Math.max(0, Math.floor((cx - m - r.x0) * r.sx)), i1 = Math.min(r.w - 1, Math.ceil((cx + m - r.x0) * r.sx));
  const j0 = Math.max(0, Math.floor((cy - m - r.y0) * r.sy)), j1 = Math.min(r.h - 1, Math.ceil((cy + m - r.y0) * r.sy));
  const inner = Math.max(Math.min(hw, hd), 0.05);
  for (let j = j0; j <= j1; j++) {
    const py = r.y0 + (j + 0.5) / r.sy - cy;
    for (let i = i0; i <= i1; i++) {
      const px = r.x0 + (i + 0.5) / r.sx - cx;
      const qx = Math.abs(px * ux + py * uy) - hw, qy = Math.abs(px * vx + py * vy) - hd;
      const out = Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0);
      if (out >= reach) continue;
      // a little lighter in the middle of a big footprint: light reaches under it from the sides
      const v = out <= 0 ? 1 - 0.25 * Math.min(1, -out / inner) : fall(out / reach);
      put(r, i, j, a * v);
    }
  }
}

/** A soft oriented stain: `a` inside its half extents, 0 at `r` m outside them. */
function stain(r: Raster, s: Stain) {
  const m = Math.max(s.hl, s.hw) + s.r;
  const i0 = Math.max(0, Math.floor((s.x - m - r.x0) * r.sx)), i1 = Math.min(r.w - 1, Math.ceil((s.x + m - r.x0) * r.sx));
  const j0 = Math.max(0, Math.floor((s.y - m - r.y0) * r.sy)), j1 = Math.min(r.h - 1, Math.ceil((s.y + m - r.y0) * r.sy));
  for (let j = j0; j <= j1; j++) {
    const py = r.y0 + (j + 0.5) / r.sy - s.y;
    for (let i = i0; i <= i1; i++) {
      const px = r.x0 + (i + 0.5) / r.sx - s.x;
      const l = Math.max(0, Math.abs(px * s.ux + py * s.uy) - s.hl), w = Math.max(0, Math.abs(py * s.ux - px * s.uy) - s.hw);
      put(r, i, j, s.a * fall(Math.hypot(l, w) / s.r));
    }
  }
}

const ringArea = (ring: XY[]) => {
  let s = 0;
  for (let i = 0, n = ring.length; i < n; i++) { const [x0, y0] = ring[i], [x1, y1] = ring[(i + 1) % n]; s += x0 * y1 - x1 * y0; }
  return s / 2;
};

/** The wall-foot band round a closed footprint ring, outside the solid (outer ring or hole, either winding). */
function footprint(r: Raster, ring: XY[], hole: boolean) {
  const n = ring.length;
  const forward = (ringArea(ring) > 0) !== hole; // walk the solid counter-clockwise: its outside is on the right
  for (let k = 0; k < n; k++) {
    const p = forward ? ring[k] : ring[n - 1 - k], q = forward ? ring[(k + 1) % n] : ring[(2 * n - 2 - k) % n];
    band(r, p[0], p[1], q[0], q[1], WALL_AO, WALL_R, WALL_IN);
  }
}

function lineAO(r: Raster, l: LandLine) {
  const rule = LINE_AO[l.type];
  if (!rule || l.path.length < 2) return;
  const half = Math.max(0, (l.width || 0.3) / 2);
  const reach = rule.r * Math.min(1.4, Math.max(0.6, (l.height || 0.6) / 0.6)) + half;
  const n = l.path.length, segs = l.closed ? n : n - 1;
  for (let i = 0; i < segs; i++) {
    const p = l.path[i], q = l.path[(i + 1) % n];
    band(r, p[0], p[1], q[0], q[1], rule.a, reach, Infinity);
  }
}

/**
 * Hero buildings: the wall feet of the always-resident collision proxy (userData.collider === 'proxy'), whose walls
 * follow the model (OSM footprints can be metres off a hand-built facade): every near-vertical triangle edge lying
 * on the terrain becomes a band on the side its face looks at.
 */
function heroWalls(r: Raster, walls: ContactJob['walls'], heightAt: (x: number, y: number) => number) {
  const v = new Float64Array(9);
  for (const { pos, index, m } of walls) {
    const tris = (index ? index.length : pos.length / 3) / 3;
    for (let t = 0; t < tris; t++) {
      for (let k = 0; k < 3; k++) {
        const o = (index ? index[t * 3 + k] : t * 3 + k) * 3, x = pos[o], y = pos[o + 1], z = pos[o + 2];
        for (let c = 0; c < 3; c++) v[k * 3 + c] = m[c] * x + m[4 + c] * y + m[8 + c] * z + m[12 + c];
      }
      const ax = v[3] - v[0], ay = v[4] - v[1], az = v[5] - v[2], bx = v[6] - v[0], by = v[7] - v[1], bz = v[8] - v[2];
      const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
      const len = Math.sqrt(nx * nx + ny * ny + nz * nz);
      if (len < 1e-6 || Math.abs(ny) > 0.35 * len) continue; // walls only
      for (let k = 0; k < 3; k++) {
        // local east / north
        const p = k * 3, q = ((k + 1) % 3) * 3, o3 = ((k + 2) % 3) * 3;
        const px = v[p], py = -v[p + 2], qx = v[q], qy = -v[q + 2];
        // an edge on the ground of a face that stands well above it (not kerbs, plinths, steps or walls below grade)
        if (Math.abs(v[p + 1] - heightAt(px, py)) > 0.6 || Math.abs(v[q + 1] - heightAt(qx, qy)) > 0.6) continue;
        if (v[o3 + 1] < heightAt(v[o3], -v[o3 + 2]) + 1.5) continue;
        // band() darkens the right-hand side most: walk the edge so that is the face's side
        const right = (qy - py) * nx + -(qx - px) * -nz; // right-hand normal (dy, -dx) . face normal (x, north)
        if (right >= 0) band(r, px, py, qx, qy, WALL_AO, WALL_R, 0.15);
        else band(r, qx, qy, px, py, WALL_AO, WALL_R, 0.15);
      }
    }
  }
}

function objectAO(r: Raster, o: LandObject) {
  const rule = OBJ_AO[o.type];
  if (!rule) return;
  const w = o.size?.[0] ?? rule.w, d = o.size?.[1] ?? rule.d;
  box(r, o.x, o.y, w / 2, d / 2, o.heading ?? 0, rule.a, rule.r);
}

/** Draw everything into job.raster.data, and return that. */
export function rasterContact(job: ContactJob): Uint8Array {
  const r = job.raster;
  for (const b of job.buildings) {
    for (const p of b.parts) {
      if ((p.minHeight ?? 0) > 0.5 || p.outer.length < 3) continue; // held up off the ground (a skyway, an overhang)
      footprint(r, p.outer, false);
      for (const h of p.holes) if (h.length >= 3) footprint(r, h, true);
    }
  }
  heroWalls(r, job.walls, (x, y) => gridHeight(job.heights, job.grid, x, y));
  for (const l of job.lines) lineAO(r, l);
  for (const o of job.objects) objectAO(r, o);
  for (const t of job.trees) {
    const tr = 0.1 + 0.012 * (t.h || 8); // about the trunk src/landscape/trees.ts draws
    box(r, t.x, t.y, tr, tr, 0, TRUNK_AO, TRUNK_R);
  }
  for (const s of job.stains ?? []) stain(r, s);
  return r.data;
}
