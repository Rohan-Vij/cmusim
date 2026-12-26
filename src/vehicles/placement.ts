/**
 * Where a spawned buggy may go: on a road, path, sidewalk, plaza or parking surface, on a gentle grade,
 * clear of walls, furniture and other buggies, with nothing overhead at body height. On a road the buggy
 * lines up with the carriageway (whichever direction is nearer the player's view).
 *
 * Pure except for the duck-typed ground map (src/groundcover.ts GroundMap) and street data passed in.
 */
import * as THREE from 'three';
import type { BoxHit } from '../physics/boxes';
import type { BuggyWorld } from './physics';
import type { BuggySpec } from './specs';

const _bh: BoxHit = { t: 0, nx: 0, nz: 0, depth: 0, id: 0 };

/** GroundMap shape (src/groundcover.ts): RGBA texels, R = slot index into slots[].cls */
export interface GroundClassMap {
  readonly res: number;
  readonly ids: Uint8Array;
  readonly slots: { cls: string }[];
  readonly b: { x0: number; y0: number; w: number; d: number };
}

export interface RoadLike { width: number; path: [number, number][] }

export interface PlacementOptions {
  ground?: GroundClassMap | null;
  roads?: RoadLike[] | null;
  /** classes a buggy may be put on */
  rideable?: Set<string>;
  maxGrade?: number;
  maxCross?: number;
}

export interface Placement { ok: boolean; x: number; z: number; yaw: number; reason: string; surface?: string }

const RIDEABLE = new Set(['road', 'sidewalk', 'path', 'paved_area', 'parking', 'plaza', 'concrete', 'asphalt', 'footway', 'pedestrian',
  'aggregate', 'pavers_light', 'pavers_dark', 'pavers_red', 'brick_pavers', 'granite']);

/** Ground class at three.js (x, z), or null when there is no map / outside it. */
export function classAt(map: GroundClassMap | null | undefined, x: number, z: number): string | null {
  if (!map) return null;
  const { x0, y0, w, d } = map.b;
  const i = Math.floor(((x - x0) / w) * map.res), j = Math.floor(((-z - y0) / d) * map.res);
  if (i < 0 || j < 0 || i >= map.res || j >= map.res) return null;
  return map.slots[map.ids[(j * map.res + i) * 4]]?.cls ?? null;
}

/** Nearest road whose carriageway contains (x, z): returns its direction (local frame) or null. */
export function roadAt(roads: RoadLike[] | null | undefined, x: number, z: number): { ux: number; uy: number } | null {
  if (!roads) return null;
  const px = x, py = -z;
  let best: { ux: number; uy: number } | null = null, bestD = Infinity;
  for (const r of roads) {
    const half = r.width * 0.5;
    for (let i = 0; i + 1 < r.path.length; i++) {
      const [ax, ay] = r.path[i], [bx, by] = r.path[i + 1];
      if (Math.max(ax, bx) < px - half || Math.min(ax, bx) > px + half || Math.max(ay, by) < py - half || Math.min(ay, by) > py + half) continue;
      const sx = bx - ax, sy = by - ay, l2 = sx * sx + sy * sy;
      if (l2 < 1e-6) continue;
      const t = Math.max(0, Math.min(1, ((px - ax) * sx + (py - ay) * sy) / l2));
      const d = Math.hypot(ax + sx * t - px, ay + sy * t - py);
      if (d <= half && d < bestD) { bestD = d; const l = Math.sqrt(l2); best = { ux: sx / l, uy: sy / l }; }
    }
  }
  return best;
}

const _o = new THREE.Vector3();
const _d = new THREE.Vector3();

/**
 * Check one pose. Returns '' when the buggy fits, else the reason it does not.
 */
export function checkPose(spec: BuggySpec, x: number, z: number, yaw: number, world: BuggyWorld, opts: PlacementOptions = {}): string {
  const rideable = opts.rideable ?? RIDEABLE;
  const s = Math.sin(yaw), c = Math.cos(yaw);
  const L = spec.length;
  // surface under the nose, middle and tail
  if (opts.ground || opts.roads) {
    for (const f of [L * 0.45, 0, -L * 0.45]) {
      const px = x - s * f, pz = z - c * f;
      const cls = classAt(opts.ground, px, pz);
      if (!(cls && rideable.has(cls)) && !roadAt(opts.roads, px, pz)) return 'no road or path here';
    }
  }
  // grade along and across
  const hN = world.heightAt(x - s * L * 0.5, z - c * L * 0.5), hT = world.heightAt(x + s * L * 0.5, z + c * L * 0.5);
  const hw = spec.width * 0.5;
  const hL = world.heightAt(x - c * hw, z + s * hw), hR = world.heightAt(x + c * hw, z - s * hw);
  if (Math.abs(hN - hT) / L > (opts.maxGrade ?? 0.2)) return 'too steep';
  if (Math.abs(hL - hR) / spec.width > (opts.maxCross ?? 0.15)) return 'too much side slope';
  const y = world.heightAt(x, z);
  if (world.raycast) {
    // walls / furniture inside the footprint: rays along the body at two heights and across it at three stations
    for (const hgt of [0.12, 0.45]) {
      _o.set(x - s * L * 0.55, y + hgt, z - c * L * 0.55);
      _d.set(s, 0, c);
      if (world.raycast(_o, _d, L * 1.1)) return 'blocked';
      for (const f of [L * 0.3, 0, -L * 0.3]) {
        _o.set(x - s * f - c * (hw + 0.1), y + hgt, z - c * f + s * (hw + 0.1));
        _d.set(c, 0, -s);
        if (world.raycast(_o, _d, 2 * hw + 0.2)) return 'blocked';
      }
    }
    // nothing overhead at body height (tables, benches, low roofs)
    for (const f of [L * 0.35, 0, -L * 0.35]) {
      _o.set(x - s * f, y + 0.08, z - c * f);
      _d.set(0, 1, 0);
      if (world.raycast(_o, _d, 2.4)) return 'something overhead';
    }
  }
  // a vehicle standing or passing there
  if (world.boxes?.n) {
    for (const f of spec.circles) if (world.boxes.sweep(x - s * f, z - c * f, 0, 0, 0, y, y + 1, spec.radius + 0.3, _bh)) return 'a car is in the way';
  }
  // other buggies
  if (world.bodies) {
    for (const b of world.bodies) {
      if (Math.hypot(b.pos.x - x, b.pos.z - z) > (L + b.spec.length) * 0.5 + 0.2) continue;
      for (const f1 of spec.circles) for (const f2 of b.spec.circles) {
        const ax = x - s * f1, az = z - c * f1;
        const bx = b.pos.x - Math.sin(b.yaw) * f2, bz = b.pos.z - Math.cos(b.yaw) * f2;
        if (Math.hypot(ax - bx, az - bz) < spec.radius + b.spec.radius + 0.1) return 'another buggy is in the way';
      }
    }
  }
  return '';
}

/**
 * Find a spot in front of a player standing at (x, z) looking along `viewYaw`: tries a fan of distances and
 * sideways offsets, nearest first. On a road the buggy faces along it.
 */
export function findSpawn(spec: BuggySpec, x: number, z: number, viewYaw: number, world: BuggyWorld, opts: PlacementOptions = {}): Placement {
  const s = Math.sin(viewYaw), c = Math.cos(viewYaw);
  let reason = 'no room';
  const dists = [spec.length * 0.5 + 1.2, spec.length * 0.5 + 2.5, spec.length * 0.5 + 4, spec.length * 0.5 + 6];
  const sides = [0, -1.5, 1.5, -3, 3];
  for (const dist of dists) for (const side of sides) {
    const px = x - s * dist + c * side, pz = z - c * dist - s * side;
    let yaw = viewYaw;
    const road = roadAt(opts.roads, px, pz);
    if (road) {
      // three.js yaw of local direction (ux, uy): forward = (-sin yaw, -cos yaw) in (x, z) = (ux, -uy)
      const along = Math.atan2(-road.ux, road.uy);
      const back = along + Math.PI;
      yaw = Math.abs(wrap(along - viewYaw)) <= Math.abs(wrap(back - viewYaw)) ? along : back;
    }
    let r = checkPose(spec, px, pz, yaw, world, opts);
    if (!r && world.raycast) {
      // the spot must be in view of the player (not through a wall, not inside a building)
      const y0 = world.heightAt(x, z), y1 = world.heightAt(px, pz);
      _o.set(x, y0 + 0.6, z);
      _d.set(px - x, y1 + 0.35 - (y0 + 0.6), pz - z);
      const len = _d.length();
      if (world.raycast(_o, _d.divideScalar(len), len)) r = 'out of reach behind something';
    }
    if (!r) return { ok: true, x: px, z: pz, yaw, reason: '', surface: road ? 'road' : classAt(opts.ground, px, pz) ?? undefined };
    if (dist === dists[0] && side === 0) reason = r;
  }
  return { ok: false, x, z, yaw: viewYaw, reason };
}

function wrap(a: number) { return Math.atan2(Math.sin(a), Math.cos(a)); }
