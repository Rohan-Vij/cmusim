import * as THREE from 'three';
import type { Handrails, Ramp, Steps, XY } from '../data';
import { landscapeMaterial } from '../render/materials';
import { Kit, TiledKit } from './objects';
import { lerp2, lodByTile, measureStep, shadowBySize, TiledBuilder, type Ground } from './util';

/** Outdoor stairs (with landings, cheek walls, handrails) and ramps (sloped slabs with curbs/rails). */

const MAT_COLOUR: Record<string, string> = { concrete: '#c8c4bb', stone: '#b9b0a0', brick: '#a46552', granite: '#a9a59f' };
const RAIL = '#55595d';

/** nosing profile along the run: [run fraction t, z] points */
type Profile = [number, number][];

/** Douglas-Peucker on a (distance, z) profile: keeps the points a straight rail can't follow within `tol` m. */
function simplifyProfile(p: Profile, run: number, tol = 0.03): Profile {
  if (p.length <= 2) return p;
  const keep = new Uint8Array(p.length);
  keep[0] = keep[p.length - 1] = 1;
  const stack: [number, number][] = [[0, p.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop()!;
    if (b - a < 2) continue;
    const [ta, za] = p[a], [tb, zb] = p[b];
    const dx = (tb - ta) * run, dz = zb - za, L = Math.hypot(dx, dz) || 1e-9;
    let worst = 0, wi = -1;
    for (let k = a + 1; k < b; k++) {
      const e = Math.abs(((p[k][0] - ta) * run) * dz - (p[k][1] - za) * dx) / L;
      if (e > worst) { worst = e; wi = k; }
    }
    if (worst > tol) { keep[wi] = 1; stack.push([a, wi], [wi, b]); }
  }
  return p.filter((_, k) => keep[k]);
}

/**
 * Handrails 0.9 m above the nosing line: one straight rail per flight (kinks only at landings and
 * slope changes), posts every ~1.8 m. `nosing` = [t, z] points the rail follows.
 */
function rails(kit: Kit, s: { bottom: XY[]; top: XY[]; handrails?: Handrails }, nosing: Profile, run: number) {
  if (!s.handrails) return;
  const sides: number[] = [];
  if (s.handrails === 'left' || s.handrails === 'both' || s.handrails === 'all') sides.push(0.08);
  if (s.handrails === 'right' || s.handrails === 'both' || s.handrails === 'all') sides.push(0.92);
  if (s.handrails === 'center' || s.handrails === 'all') sides.push(0.5);
  // left/right as seen walking UP the stair: bottom[0]..bottom[1] runs left->right if (top - bottom) x (b1 - b0) < 0
  const bm = lerp2(s.bottom[0], s.bottom[1], 0.5), tm = lerp2(s.top[0], s.top[1], 0.5);
  const fx = tm[0] - bm[0], fy = tm[1] - bm[1];
  const ex = s.bottom[1][0] - s.bottom[0][0], ey = s.bottom[1][1] - s.bottom[0][1];
  const flip = fx * ey - fy * ex > 0; // bottom[1] is on the left
  const prof = simplifyProfile(nosing, Math.max(run, 0.1));
  for (const f0 of sides) {
    const f = flip ? 1 - f0 : f0;
    const P = (t: number) => lerp2(lerp2(s.bottom[0], s.bottom[1], f), lerp2(s.top[0], s.top[1], f), t);
    const V = (t: number, z: number) => { const p = P(t); return new THREE.Vector3(p[0], z + 0.9, -p[1]); };
    const pts = prof.map(([t, z]) => V(t, z));
    kit.rail(pts, 0.024, RAIL, 6);
    // posts at even spacing along the rail
    const seg = pts.slice(1).map((p, i) => p.distanceTo(pts[i]));
    const total = seg.reduce((a, b) => a + b, 0);
    const n = Math.max(1, Math.round(total / 1.8));
    for (let k = 0, i = 0, acc = 0; k <= n; k++) {
      const d = (k / n) * total;
      while (i < seg.length - 1 && acc + seg[i] < d) acc += seg[i++];
      const u = seg[i] > 1e-6 ? Math.min(Math.max((d - acc) / seg[i], 0), 1) : 0;
      const top = pts[i].clone().lerp(pts[Math.min(i + 1, pts.length - 1)], u);
      kit.bar(top.clone().setY(top.y - 0.95), top, 0.022, RAIL, 5);
    }
  }
}

export function buildStructures(steps: Steps[], ramps: Ramp[], ground: Ground): { meshes: THREE.Object3D[]; colliders: THREE.Mesh[] } {
  const t0 = performance.now();
  // steps and ramps in separate 64 m tile meshes (also their colliders); handrails tiled the same way
  let gb = new TiledBuilder();
  const stepGeo = gb;
  const kit = new TiledKit();
  for (const s of steps) {
    const zB = s.zBottom ?? (ground(...s.bottom[0]) + ground(...s.bottom[1])) / 2;
    const zT = s.zTop ?? (ground(...s.top[0]) + ground(...s.top[1])) / 2;
    const c = new THREE.Color(MAT_COLOUR[s.material] ?? MAT_COLOUR.concrete);
    const top = c.clone().multiplyScalar(1.06), riser = c.clone().multiplyScalar(0.88);
    const run = Math.hypot(...([0, 1].map((i) => (s.top[0][i] + s.top[1][i]) / 2 - (s.bottom[0][i] + s.bottom[1][i]) / 2)) as [number, number]);
    const lands = new Map((s.landings ?? []).map((l) => [l.after, l.depth]));
    const landSum = [...lands.values()].reduce((a, b) => a + b, 0);
    const tread = Math.max((run - landSum) / s.risers, 0.05);
    const zMin = Math.min(zB, zT) - 0.6;
    let d = 0;
    const nosing: Profile = [];
    for (let k = 0; k < s.risers; k++) {
      const z = zB + ((zT - zB) * (k + 1)) / s.risers;
      const d1 = Math.min(d + tread + (lands.get(k + 1) ?? 0), run);
      const t0 = d / run, t1 = k === s.risers - 1 ? 1 : d1 / run;
      const quad: XY[] = [lerp2(s.bottom[0], s.top[0], t0), lerp2(s.bottom[1], s.top[1], t0), lerp2(s.bottom[1], s.top[1], t1), lerp2(s.bottom[0], s.top[0], t1)];
      gb.prism(quad, zMin, z, riser, top);
      nosing.push([t0, z]);
      // a landing keeps the rail level until one tread before the next nosing
      if (lands.has(k + 1) && k < s.risers - 1) nosing.push([Math.max(t0, t1 - tread / run), z]);
      d = d1;
    }
    if (s.cheeks) {
      for (const i of [0, 1]) {
        const a = s.bottom[i], b = s.top[i];
        gb.wallSegment(a, b, 0.25, ground(...a) - 0.4, ground(...b) - 0.4, zB + 0.3, zT + 0.3, c.clone().multiplyScalar(0.95));
      }
    }
    nosing.push([1, zT]);
    rails(kit, s, nosing, run);
  }
  gb = new TiledBuilder();
  const rampGeo = gb;
  for (const r of ramps) {
    const zB = r.zBottom ?? (ground(...r.bottom[0]) + ground(...r.bottom[1])) / 2;
    const zT = r.zTop ?? (ground(...r.top[0]) + ground(...r.top[1])) / 2;
    const c = new THREE.Color(MAT_COLOUR[r.material] ?? MAT_COLOUR.concrete);
    const run = Math.hypot(...([0, 1].map((i) => (r.top[0][i] + r.top[1][i]) / 2 - (r.bottom[0][i] + r.bottom[1][i]) / 2)) as [number, number]);
    const n = Math.max(1, Math.ceil(run / 1.0));
    const prof: Profile = [];
    for (let k = 0; k < n; k++) {
      const t0 = k / n, t1 = (k + 1) / n;
      const z0 = zB + (zT - zB) * t0, z1 = zB + (zT - zB) * t1;
      const q: XY[] = [lerp2(r.bottom[0], r.top[0], t0), lerp2(r.bottom[1], r.top[1], t0), lerp2(r.bottom[1], r.top[1], t1), lerp2(r.bottom[0], r.top[0], t1)];
      gb.slab(q, [z0, z0, z1, z1], c);
      // side skirts down into the ground
      for (const [i, j] of [[0, 3], [1, 2]]) {
        gb.wallSegment(q[i], q[j], 0.05, ground(...q[i]) - 0.3, ground(...q[j]) - 0.3, z0 - 0.01, z1 - 0.01, c.clone().multiplyScalar(0.9));
      }
      if (r.curbs) for (const [i, j] of [[0, 3], [1, 2]]) gb.wallSegment(q[i], q[j], 0.12, z0 - 0.05, z1 - 0.05, z0 + 0.1, z1 + 0.1, c.clone().multiplyScalar(0.96));
      prof.push([t0, z0]);
    }
    prof.push([1, zT]);
    rails(kit, r, prof, run);
  }
  const meshes: THREE.Object3D[] = [];
  const colliders: THREE.Mesh[] = [];
  const stepMat = landscapeMaterial('step');
  const flights = [...stepGeo.meshes('steps', stepMat), ...rampGeo.meshes('ramps', stepMat)];
  for (const m of flights) {
    // short flights (< 0.8 m above the ground) don't cast; the rest only into the near cascade
    shadowBySize(m, ground, 0.8, 1e9);
    colliders.push(m);
  }
  // drawn out to the curb distance: further off, a flight on its terrain slope is the walk's paving (colliders stay)
  meshes.push(...lodByTile('steps', flights, 'detail'));
  // handrails: thin, so only the near cascade
  const railMeshes = kit.meshes('handrails', landscapeMaterial('object'));
  for (const m of railMeshes) m.userData.shadowCascade = 'near';
  meshes.push(...lodByTile('handrails', railMeshes, 'detail'));
  measureStep('structures', t0);
  return { meshes, colliders };
}
