import * as THREE from 'three';
import type { ModeContext, RayHit } from './contracts';
import { SWING } from './tuning';

const DEG = Math.PI / 180;

export interface Anchor {
  /** world point the web sticks to */
  point: THREE.Vector3;
  normal: THREE.Vector3;
  /** distance from the hand when found */
  distance: number;
  score: number;
  kind: 'surface' | 'point';
}

/**
 * Extra anchor points that are not in the colliders (tree crowns, lamp posts, sculptures): world points in a
 * coarse grid, queried around the player. Each is still checked for line of sight against the colliders.
 */
export class AnchorPoints {
  private readonly cells = new Map<string, THREE.Vector3[]>();
  constructor(points: Iterable<THREE.Vector3>, private readonly cell = 32) {
    for (const p of points) {
      const k = this.key(p.x, p.z);
      let list = this.cells.get(k);
      if (!list) this.cells.set(k, (list = []));
      list.push(p.clone());
    }
  }
  private key(x: number, z: number) { return `${Math.floor(x / this.cell)},${Math.floor(z / this.cell)}`; }
  /** points within `r` metres (horizontal) of (x, z) */
  *near(x: number, z: number, r: number): Generator<THREE.Vector3> {
    const c = this.cell, i0 = Math.floor((x - r) / c), i1 = Math.floor((x + r) / c), j0 = Math.floor((z - r) / c), j1 = Math.floor((z + r) / c);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const list = this.cells.get(`${i},${j}`);
      if (list) for (const p of list) if ((p.x - x) ** 2 + (p.z - z) ** 2 <= r * r) yield p;
    }
  }
  get size() { let n = 0; for (const l of this.cells.values()) n += l.length; return n; }
}

/**
 * Tree crowns as anchor points, from public/data/trees.json records (local x east, y north, z ground, h height).
 * Only trees at least `minHeight` tall: a web on a 6 m street tree doesn't carry anyone.
 */
export function treeAnchorPoints(trees: { x: number; y: number; z?: number; h?: number }[], minHeight = 9): THREE.Vector3[] {
  const out: THREE.Vector3[] = [];
  for (const t of trees) {
    if (t.z == null || !t.h || t.h < minHeight) continue;
    out.push(new THREE.Vector3(t.x, t.z + t.h * 0.82, -t.y));
  }
  return out;
}

const _dir = new THREE.Vector3();
const _hand = new THREE.Vector3();
const _fwd = new THREE.Vector3();
const _right = new THREE.Vector3();
const _to = new THREE.Vector3();

/**
 * Score of a candidate anchor seen from the hand, or 0 when it is unusable. Exported for tests.
 * The best anchor is 12-40 m ahead along `forward` (horizontal unit vector), close to the travel line,
 * 30-60 degrees up and 15-60 m away; anything behind, below the hand, too flat or out of reach scores 0.
 */
export function scoreAnchor(hand: THREE.Vector3, p: THREE.Vector3, forward: THREE.Vector3): number {
  const dx = p.x - hand.x, dy = p.y - hand.y, dz = p.z - hand.z;
  const d = Math.hypot(dx, dy, dz);
  if (d < SWING.minAnchorDist || d > SWING.rayMax || dy < SWING.minAnchorRise) return 0;
  const hd = Math.hypot(dx, dz);
  const f = dx * forward.x + dz * forward.z;
  if (f < -2) return 0;
  const lat = Math.sqrt(Math.max(0, hd * hd - f * f));
  const e = Math.atan2(dy, hd) / DEG;
  if (e < SWING.minElevation) return 0;
  const sd = d < SWING.preferNear ? 0.6 + 0.4 * (d - SWING.minAnchorDist) / (SWING.preferNear - SWING.minAnchorDist)
    : d <= SWING.preferFar ? 1 : Math.max(0.04, 1 - (d - SWING.preferFar) / 45);
  const sf = f < 12 ? 0.25 + 0.75 * Math.max(0, f) / 12 : f <= 40 ? 1 : Math.max(0.2, 1 - (f - 40) / 50);
  const sl = 1 / (1 + (lat / 18) ** 2);
  const se = e < 30 ? Math.max(0.1, e / 30) : e <= 62 ? 1 : Math.max(0.3, 1 - (e - 62) / 40);
  return sd * sf * sl * se;
}

/**
 * Finds the best web anchor for a player at `feet`, looking along yaw/pitch and moving with `vel`:
 * a fan of rays ahead and above (building walls, roof edges, heroes, bridges, anything in the colliders),
 * plus `points` (tree crowns) with line of sight. Returns null when nothing usable is in reach: no anchor,
 * no swing (the web never sticks to the sky).
 */
export function findAnchor(ctx: Pick<ModeContext, 'raycast'>, feet: THREE.Vector3, vel: THREE.Vector3, yaw: number,
  points?: AnchorPoints | null, out?: Anchor): Anchor | null {
  const hand = _hand.copy(feet); hand.y += SWING.hand;
  // forward basis: the look direction, pulled toward the travel direction when moving fast
  _fwd.set(-Math.sin(yaw), 0, -Math.cos(yaw));
  const hs = Math.hypot(vel.x, vel.z);
  if (hs > 6) {
    const w = Math.min(0.35, (hs - 6) / 30);
    _fwd.multiplyScalar(1 - w).add(_to.set(vel.x / hs * w, 0, vel.z / hs * w));
    if (_fwd.lengthSq() < 1e-6) _fwd.set(-Math.sin(yaw), 0, -Math.cos(yaw));
    _fwd.normalize();
  }
  const baseYaw = Math.atan2(-_fwd.x, -_fwd.z);
  let best: RayHit | null = null, bestScore = 0, bestKind: Anchor['kind'] = 'surface';
  let bestPoint: THREE.Vector3 | null = null;
  for (const py of SWING.fanPitch) {
    const cp = Math.cos(py * DEG), sp = Math.sin(py * DEG);
    for (const yo of SWING.fanYaw) {
      const a = baseYaw + yo * DEG;
      _dir.set(-Math.sin(a) * cp, sp, -Math.cos(a) * cp);
      const hit = ctx.raycast(hand, _dir, SWING.rayMax);
      if (!hit) continue;
      let s = scoreAnchor(hand, hit.point, _fwd);
      // a hit on the underside of something (normal pointing down) is a soffit / overhang: fine but less natural
      if (hit.normal.y < -0.5) s *= 0.8;
      // a wall square across the travel direction swings you into it; a wall alongside carries you past it
      else if (Math.abs(hit.normal.y) < 0.5) {
        const across = (hit.normal.x * _fwd.x + hit.normal.z * _fwd.z) / Math.max(1e-6, Math.hypot(hit.normal.x, hit.normal.z));
        s *= 1 - SWING.facingPenalty * across * across;
      }
      if (s > bestScore) { bestScore = s; best = hit; bestKind = 'surface'; bestPoint = null; }
    }
  }
  if (points) {
    for (const p of points.near(hand.x, hand.z, SWING.rayMax)) {
      const s = scoreAnchor(hand, p, _fwd) * 0.95;
      if (s <= bestScore) continue;
      const d = _to.subVectors(p, hand).length();
      _dir.copy(_to).divideScalar(d);
      const block = ctx.raycast(hand, _dir, d - 1);
      if (block) continue;
      bestScore = s; best = null; bestPoint = p; bestKind = 'point';
    }
  }
  if (!best && !bestPoint) return null;
  const res = out ?? { point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: 0, score: 0, kind: 'surface' };
  if (best) { res.point.copy(best.point); res.normal.copy(best.normal); }
  else { res.point.copy(bestPoint!); res.normal.set(0, 1, 0); }
  res.distance = res.point.distanceTo(hand);
  res.score = bestScore;
  res.kind = bestKind;
  return res;
}

/**
 * The anchor under the crosshair, if usable: the aim ray (camera → crosshair) hits geometry (or passes within
 * AIM_POINT_TOL of a tree-crown point) within reach, above the hand, and the hand can see it. The web goes exactly
 * where the player points; null (sky, too far, below the hand, blocked) lets the caller fall back to findAnchor.
 */
const AIM_POINT_TOL = 2.5; // m from the aim ray for a tree-crown point to count as aimed at
export function findAimedAnchor(ctx: Pick<ModeContext, 'raycast'>, origin: THREE.Vector3, dir: THREE.Vector3,
  feet: THREE.Vector3, points?: AnchorPoints | null, out?: Anchor): Anchor | null {
  const hand = _hand.copy(feet); hand.y += SWING.hand;
  const hit = ctx.raycast(origin, dir, SWING.rayMax + 15);
  let p: THREE.Vector3 | null = hit ? hit.point : null;
  let normal: THREE.Vector3 | null = hit ? hit.normal : null;
  let kind: Anchor['kind'] = 'surface';
  if (points) {
    // a tree crown the ray passes close to, nearer than any geometry hit
    let bestT = hit ? hit.distance : Infinity;
    for (const q of points.near(hand.x, hand.z, SWING.rayMax)) {
      _to.subVectors(q, origin);
      const t = _to.dot(dir);
      if (t <= 0 || t >= bestT) continue;
      if (_to.addScaledVector(dir, -t).length() > AIM_POINT_TOL) continue;
      bestT = t; p = q; normal = null; kind = 'point';
    }
  }
  if (!p) return null;
  const d = p.distanceTo(hand);
  if (d < SWING.minAnchorDist || d > SWING.rayMax || p.y - hand.y < SWING.minAnchorRise) return null;
  // the hand must see it (the camera can see past a corner the hand can't)
  _dir.subVectors(p, hand).divideScalar(d);
  const block = ctx.raycast(hand, _dir, d - 0.6);
  if (block) return null;
  const res = out ?? { point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: 0, score: 0, kind: 'surface' };
  res.point.copy(p);
  if (normal) res.normal.copy(normal); else res.normal.set(0, 1, 0);
  res.distance = d;
  res.score = 1;
  res.kind = kind;
  return res;
}

/**
 * Web-zip target along the aim ray (camera → crosshair). A wall hit near its top becomes a perch on the roof
 * edge above it. Returns the feet position to arrive at and whether it is a perch (land there).
 */
export function findZipTarget(ctx: Pick<ModeContext, 'raycast'>, origin: THREE.Vector3, dir: THREE.Vector3, feet: THREE.Vector3)
  : { target: THREE.Vector3; anchor: THREE.Vector3; perch: boolean } | null {
  const hit = ctx.raycast(origin, dir, SWING.zipRange);
  if (!hit) return null;
  if (hit.point.distanceTo(feet) < 3) return null;
  const anchor = hit.point.clone();
  if (hit.normal.y > 0.6) return { target: hit.point.clone().addScaledVector(dir, -0.3).setY(hit.point.y + 0.02), anchor, perch: true };
  // wall: look for a roof edge within 3 m above the hit
  _right.set(hit.normal.x, 0, hit.normal.z).normalize();
  _to.copy(hit.point).addScaledVector(_right, -0.6); _to.y += 3.2;
  const down = ctx.raycast(_to, _dir.set(0, -1, 0), 3.4);
  if (down && down.normal.y > 0.6 && down.point.y > hit.point.y) {
    return { target: down.point.clone().setY(down.point.y + 0.02), anchor, perch: true };
  }
  // otherwise stop just off the wall, body hanging below the hit
  const target = hit.point.clone().addScaledVector(_right, SWING.radius + 0.25);
  target.y -= 1.2;
  return { target, anchor, perch: false };
}
