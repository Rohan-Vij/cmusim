import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import type { Collider } from '../../../physics/colliders';
import type { ModeContext } from '../contracts';
import { colliderContext } from '../harness';

/**
 * Test worlds for the swing tests. A World is a ModeContext plus an "is this point inside something solid"
 * oracle, so the tests can prove the player never clipped into a building.
 */
export interface World {
  name: string;
  ctx: ModeContext;
  /** true when a world point is inside a solid (building massing) */
  inside(p: THREE.Vector3): boolean;
  /** terrain height at local (east, north), for placing things */
  ground(x: number, y: number): number;
  /** horizontal distance from a world point to the nearest solid's bounding box (0 inside or on it) */
  solidDistance(p: THREE.Vector3): number;
}

interface Solid { minX: number; maxX: number; minZ: number; maxZ: number; bottom: number; top: number; poly?: number[][] }

function pointInPoly(x: number, y: number, poly: number[][]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function solidDistance(solids: Solid[], p: THREE.Vector3): number {
  let best = Infinity;
  for (const s of solids) {
    const dx = Math.max(s.minX - p.x, 0, p.x - s.maxX), dz = Math.max(s.minZ - p.z, 0, p.z - s.maxZ);
    best = Math.min(best, Math.hypot(dx, dz));
  }
  return best;
}

function insideSolids(solids: Solid[], p: THREE.Vector3, margin = 0.05): boolean {
  for (const s of solids) {
    if (p.x < s.minX + margin || p.x > s.maxX - margin || p.z < s.minZ + margin || p.z > s.maxZ - margin) continue;
    if (p.y < s.bottom + margin || p.y > s.top - margin) continue;
    if (!s.poly || pointInPoly(p.x, -p.z, s.poly)) return true;
  }
  return false;
}

/**
 * A synthetic downtown on flat ground (y = 0): two rows of towers along a 40 m wide avenue running north (-Z)
 * from z = 0 to z = -600, a thin 0.2 m wall across the avenue's far end, and nothing at all east of x = 400.
 */
export function syntheticWorld(): World {
  const geos: THREE.BufferGeometry[] = [];
  const solids: Solid[] = [];
  const box = (cx: number, cz: number, w: number, d: number, h: number, y0 = 0) => {
    const g = new THREE.BoxGeometry(w, h, d);
    g.translate(cx, y0 + h / 2, cz);
    geos.push(g);
    solids.push({ minX: cx - w / 2, maxX: cx + w / 2, minZ: cz - d / 2, maxZ: cz + d / 2, bottom: y0, top: y0 + h });
  };
  // towers 30 m wide with 10 m gaps, heights cycling 28-45 m (CMU-like)
  const heights = [32, 40, 28, 45, 34, 38, 30, 42, 36, 33, 44, 29, 39, 35, 41];
  for (let i = 0; i < 15; i++) {
    const z = -20 - i * 40;
    box(-35, z, 30, 30, heights[i]);
    box(35, z, 30, 30, heights[(i + 5) % 15]);
  }
  // thin wall across the avenue at z = -640 (tunnelling test), 30 m tall
  box(0, -640, 40, 0.2, 30);
  const geo = mergeGeometries(geos);
  const collider = new MeshBVH(geo) as unknown as Collider;
  const ctx = colliderContext({ collider, heightAt: () => 0 });
  return { name: 'synthetic', ctx, inside: (p) => insideSolids(solids, p), ground: () => 0, solidDistance: (p) => solidDistance(solids, p) };
}

/** Minimal merge of non-indexed / indexed position-only geometries into one indexed geometry. */
export function mergeGeometries(geos: THREE.BufferGeometry[]): THREE.BufferGeometry {
  let nv = 0, ni = 0;
  for (const g of geos) { nv += g.getAttribute('position').count; ni += g.index ? g.index.count : g.getAttribute('position').count; }
  const pos = new Float32Array(nv * 3), idx = new Uint32Array(ni);
  let vo = 0, io = 0;
  for (const g of geos) {
    const p = g.getAttribute('position');
    for (let i = 0; i < p.count; i++) { pos[(vo + i) * 3] = p.getX(i); pos[(vo + i) * 3 + 1] = p.getY(i); pos[(vo + i) * 3 + 2] = p.getZ(i); }
    if (g.index) for (let i = 0; i < g.index.count; i++) idx[io++] = g.index.getX(i) + vo;
    else for (let i = 0; i < p.count; i++) idx[io++] = vo + i;
    vo += p.count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  return out;
}

export interface CampusData {
  buildings: { id: string; name?: string; parts: { outer: number[][]; holes?: number[][][]; bottom: number; wallTop: number[]; top?: number }[] }[];
  meta: { terrain: { nx: number; ny: number; cell: number; x0: number; y0: number } };
  heights: Float32Array;
}

/**
 * The CMU campus as massing: every OSM building part of public/data/buildings.json extruded from its base to its
 * wall tops (flat roofs at the wall tops, holes kept), over the real lidar terrain. Heroes are their footprints
 * at their measured heights, which is what the swing anchors on anyway.
 */
export function campusWorld(data: CampusData): World {
  const t = data.meta.terrain;
  const H = data.heights;
  const ground = (x: number, y: number) => {
    const fx = THREE.MathUtils.clamp((x - t.x0) / t.cell, 0, t.nx - 1.001), fy = THREE.MathUtils.clamp((y - t.y0) / t.cell, 0, t.ny - 1.001);
    const i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j;
    const k = j * t.nx + i;
    return (H[k] * (1 - u) + H[k + 1] * u) * (1 - v) + (H[k + t.nx] * (1 - u) + H[k + t.nx + 1] * u) * v;
  };
  const pos: number[] = [];
  const solids: Solid[] = [];
  const tri = (a: number[], b: number[], c: number[]) => pos.push(...a, ...b, ...c);
  for (const b of data.buildings) {
    for (const part of b.parts) {
      const ring = part.outer.slice();
      if (ring.length > 2 && ring[0][0] === ring[ring.length - 1][0] && ring[0][1] === ring[ring.length - 1][1]) ring.pop();
      if (ring.length < 3) continue;
      const tops = part.wallTop;
      const bottom = part.bottom;
      const loops = [ring, ...(part.holes ?? []).map((h) => h.slice())];
      let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity, top = -Infinity;
      loops.forEach((loop, li) => {
        for (let i = 0; i < loop.length; i++) {
          const [x0, y0] = loop[i], [x1, y1] = loop[(i + 1) % loop.length];
          const t0 = li === 0 ? (tops[i] ?? part.top ?? bottom + 10) : (part.top ?? tops[0]);
          const t1 = li === 0 ? (tops[(i + 1) % loop.length] ?? t0) : t0;
          const A = [x0, bottom - 1, -y0], B = [x1, bottom - 1, -y1], C = [x1, t1, -y1], D = [x0, t0, -y0];
          tri(A, B, C); tri(A, C, D);
          minX = Math.min(minX, x0); maxX = Math.max(maxX, x0); minZ = Math.min(minZ, -y0); maxZ = Math.max(maxZ, -y0);
          top = Math.max(top, t0);
        }
      });
      // roof cap (flat at each vertex's wall top)
      const contour = ring.map(([x, y]) => new THREE.Vector2(x, y));
      const holes = (part.holes ?? []).map((h) => h.map(([x, y]) => new THREE.Vector2(x, y)));
      const all = [...ring, ...(part.holes ?? []).flat()];
      const allTops = [...ring.map((_, i) => tops[i] ?? part.top ?? bottom + 10), ...(part.holes ?? []).flat().map(() => part.top ?? tops[0])];
      for (const [a, b2, c] of THREE.ShapeUtils.triangulateShape(contour, holes)) {
        tri([all[a][0], allTops[a], -all[a][1]], [all[b2][0], allTops[b2], -all[b2][1]], [all[c][0], allTops[c], -all[c][1]]);
      }
      solids.push({ minX, maxX, minZ, maxZ, bottom, top: Math.min(top, ...ring.map((_, i) => tops[i] ?? top)), poly: ring });
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3));
  geo.setIndex(Array.from({ length: pos.length / 3 }, (_, i) => i));
  const collider = new MeshBVH(geo) as unknown as Collider;
  const ctx = colliderContext({ collider, heightAt: (x, z) => ground(x, -z) });
  return { name: 'campus', ctx, inside: (p) => insideSolids(solids, p), ground, solidDistance: (p) => solidDistance(solids, p) };
}
