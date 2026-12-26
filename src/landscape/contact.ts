import * as THREE from 'three';
import type { Building, Landscape, LandLine, LandObject, Tree, XY } from '../data';
import type { GroundMap } from '../groundcover';
import { QUALITY, isQuality } from '../render/quality';
import { onQuality } from './util';

/**
 * Contact shadows on the ground, on every preset (low included): soft ambient-occlusion darkening where things
 * meet the ground, drawn by the terrain's own ground shader (src/groundcover.ts), so they cost no draw and no
 * program.
 *
 * Static (baked once at load into the ground map's contact texture, `GroundMap.contactTex`, R8, ~0.41 m a texel):
 *   - a band where building walls meet the ground (~1.6 m out): along the footprints of the procedural buildings,
 *     and along the ground edges of each hero's collision proxy (heroWalls),
 *   - a narrower band both sides of landscape walls, retaining / seat walls, planter edges and hedges,
 *   - a soft blob under site furniture (benches, bins, bollards, planters, tables, shelters, boxes, shrubs ...),
 *     its oriented footprint from the type (or the spec's `size`) and heading,
 *   - a small one round each tree trunk.
 * A texel holds the darkening (0..1, the strongest of the sources over it); bilinear filtering keeps it soft.
 *
 * Moving bodies (avatars, buggies): the CONTACT_BODIES nearest to the camera get a soft disc through a uniform array
 * (`GroundMap.bodies`, `uGOcc`), refreshed per frame by ContactBodies.update() with no allocation; the ground shader
 * draws them within 60 m of the camera.
 */

/** max moving bodies with a contact disc (G_OCC in src/groundcover.ts) */
export const CONTACT_BODIES = 6;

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
interface Raster { data: Uint8Array; w: number; h: number; x0: number; y0: number; sx: number; sy: number }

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
function heroWalls(r: Raster, roots: THREE.Object3D[], heightAt: (x: number, y: number) => number) {
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), e = new THREE.Vector3();
  const v = [a, b, c];
  for (const root of roots) {
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh || mesh.userData.collider !== 'proxy') return;
      const pos = mesh.geometry.getAttribute('position') as THREE.BufferAttribute | undefined;
      if (!pos) return;
      const idx = mesh.geometry.index;
      const tris = (idx ? idx.count : pos.count) / 3;
      for (let t = 0; t < tris; t++) {
        for (let k = 0; k < 3; k++) v[k].fromBufferAttribute(pos, idx ? idx.getX(t * 3 + k) : t * 3 + k).applyMatrix4(mesh.matrixWorld);
        n.subVectors(b, a).cross(e.subVectors(c, a));
        const len = n.length();
        if (len < 1e-6 || Math.abs(n.y) > 0.35 * len) continue; // walls only
        for (let k = 0; k < 3; k++) {
          const p = v[k], q = v[(k + 1) % 3];
          const gp = heightAt(p.x, -p.z), gq = heightAt(q.x, -q.z);
          // an edge on the ground of a face that stands well above it (not kerbs, plinths, steps or walls below grade)
          if (Math.abs(p.y - gp) > 0.6 || Math.abs(q.y - gq) > 0.6) continue;
          const o3 = v[(k + 2) % 3];
          if (o3.y < heightAt(o3.x, -o3.z) + 1.5) continue;
          // local east / north; band() darkens the right-hand side most: walk the edge so that is the face's side
          const px = p.x, py = -p.z, qx = q.x, qy = -q.z;
          const right = (qy - py) * n.x + -(qx - px) * -n.z; // right-hand normal (dy, -dx) . face normal (x, north)
          if (right >= 0) band(r, px, py, qx, qy, WALL_AO, WALL_R, 0.15);
          else band(r, qx, qy, px, py, WALL_AO, WALL_R, 0.15);
        }
      }
    });
  }
}

function objectAO(r: Raster, o: LandObject) {
  const rule = OBJ_AO[o.type];
  if (!rule) return;
  const w = o.size?.[0] ?? rule.w, d = o.size?.[1] ?? rule.d;
  box(r, o.x, o.y, w / 2, d / 2, o.heading ?? 0, rule.a, rule.r);
}

export interface ContactInput {
  /** OSM buildings drawn procedurally (their footprints are the walls) */
  buildings: Building[];
  /** hero model roots (their collision proxies give the walls) */
  heroes: THREE.Object3D[];
  heightAt: (x: number, y: number) => number;
  landscape: Landscape;
  trees: Tree[];
}

/** Bake the static contact shadows into the ground map's contact texture (once, at load). */
export function bakeContactShadows(ground: GroundMap, input: ContactInput) {
  const t0 = performance.now();
  const r = ground.contactRaster();
  for (const b of input.buildings) {
    for (const p of b.parts) {
      if ((p.minHeight ?? 0) > 0.5 || p.outer.length < 3) continue; // held up off the ground (a skyway, an overhang)
      footprint(r, p.outer, false);
      for (const h of p.holes) if (h.length >= 3) footprint(r, h, true);
    }
  }
  heroWalls(r, input.heroes, input.heightAt);
  for (const l of input.landscape.lines) lineAO(r, l);
  for (const o of input.landscape.objects) objectAO(r, o);
  for (const t of input.trees) {
    const tr = 0.1 + 0.012 * (t.h || 8); // about the trunk src/landscape/trees.ts draws
    box(r, t.x, t.y, tr, tr, 0, TRUNK_AO, TRUNK_R);
  }
  ground.contactUploaded();
  // where GTAO runs (medium and up) it already darkens these corners: the baked bands ease off so they don't double
  onQuality((q) => { ground.contactK.value = isQuality(q) && QUALITY[q].ao === 'off' ? 1 : 0.65; });
  try { performance.measure('cm:contact-shadows', { start: t0, end: performance.now() }); } catch { /* no User Timing L3 */ }
}

/**
 * Per-frame contact discs for moving bodies: the CONTACT_BODIES nearest to the camera (within 60 m) of what the
 * `collect` callback reports (avatars, buggies), each fading out as it rises off the ground. No allocation per
 * frame: `collect` fills a preallocated pool through `add(x, y, z, radius, darkening)` (three.js world, feet); `first`: before anybody nearer.
 */
export class ContactBodies {
  private readonly px = new Float32Array(32);
  private readonly pz = new Float32Array(32);
  private readonly pr = new Float32Array(32);
  private readonly pa = new Float32Array(32);
  private readonly d2 = new Float32Array(32);
  private n = 0;
  private cx = 0;
  private cz = 0;
  constructor(private readonly ground: GroundMap, private readonly groundAt: (x: number, z: number) => number) {}

  readonly add = (x: number, y: number, z: number, radius: number, a: number, first = false) => {
    if (this.n >= this.px.length) return;
    // fade out as the body rises off the ground (a jump, flying, the web swing)
    const lift = Math.max(0, y - this.groundAt(x, z));
    const k = a * Math.max(0, 1 - lift / (radius * 1.5));
    if (k < 0.005) return;
    const i = this.n++;
    this.px[i] = x; this.pz[i] = z; this.pr[i] = radius; this.pa[i] = k;
    this.d2[i] = first ? 0 : (x - this.cx) ** 2 + (z - this.cz) ** 2;
  };

  update(camera: THREE.Camera, collect: (add: ContactBodies['add']) => void) {
    this.n = 0;
    this.cx = camera.position.x;
    this.cz = camera.position.z;
    collect(this.add);
    const occ = this.ground.bodies;
    for (let k = 0; k < occ.length; k++) {
      // the k-th nearest within 60 m (n is tiny); active discs first, so the shader skips the loop when [0] is empty
      let best = -1, bd = 3600;
      for (let i = 0; i < this.n; i++) if (this.d2[i] < bd) { bd = this.d2[i]; best = i; }
      if (best < 0) { occ[k].set(0, 0, 1, 0); continue; }
      this.d2[best] = Infinity;
      occ[k].set(this.px[best], -this.pz[best], this.pr[best], this.pa[best]); // local east / north
    }
  }
}
