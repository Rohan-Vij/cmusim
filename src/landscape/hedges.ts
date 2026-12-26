import * as THREE from 'three';
import type { LandLine, XY } from '../data';
import { foliageMaterial } from './foliage';
import { skipNearVegetation } from './impostors';
import { hash } from './lawn';
import { densify, freeze, offsetPath, vnoise2, type Ground } from './util';

/**
 * Clipped hedges. Each is one swept mesh with a clipped-box profile (`lines:hedge`: caster, collider, every preset),
 * faced with baked leaves from medium up. Within a few metres of the camera HedgeLeaves adds sprigs of real leaves on that
 * face, so the outline is leafy and the face has depth.
 */

/** a hedge's swept face, for the sprigs: `sections` rings of `k` points (world, three.js coords) */
export interface HedgeFace {
  pos: Float32Array;
  /** added to pos */
  origin: THREE.Vector3;
  sections: number;
  k: number;
  colour: THREE.Color;
  x: number; z: number; r: number;
  /** sprig density: under 1 on tall hedges, which show more face at once */
  dense: number;
  seed: number;
}

/** (share of the width from the middle, share of the height): straight sides, a flat top, softly rounded shoulders */
const PROFILE: [number, number][] = [[0.47, -0.1], [0.5, 0.3], [0.5, 0.68], [0.46, 0.9], [0.32, 0.985], [0, 1.0], [-0.32, 0.985], [-0.46, 0.9], [-0.5, 0.68], [-0.5, 0.3], [-0.47, -0.1]];
const MID = 5, STEP = 0.35;

function hedgeGeometry(l: LandLine, ground: Ground) {
  const w = Math.max(l.width, 0.3), h = Math.max(l.height, 0.3);
  const path: XY[] = densify(l.closed ? [...l.path, l.path[0]] : l.path, STEP);
  const secs = PROFILE.map(([u]) => offsetPath(path, u * w));
  const pos: number[] = [], col: number[] = [], uv: number[] = [], idx: number[] = [];
  const base = new THREE.Color(l.colour ?? '#3f6a2c');
  const c = new THREE.Color();
  const seed = l.id.length * 13.7;
  const K = PROFILE.length;
  // metres round the profile, for the leaves on it
  const round = [0];
  for (let k = 1; k < K; k++) round.push(round[k - 1] + Math.hypot((PROFILE[k][0] - PROFILE[k - 1][0]) * w, (PROFILE[k][1] - PROFILE[k - 1][1]) * h));
  let along = 0;
  for (let i = 0; i < path.length; i++) {
    if (i) along += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
    for (let k = 0; k < K; k++) {
      const [x, y] = secs[k][i];
      const n1 = vnoise2(x * 1.7, y * 1.7, seed) - 0.5, n2 = vnoise2(x * 4.1 + 3, y * 4.1, seed + 1) - 0.5;
      const v = PROFILE[k][1];
      // small hedges are clipped as true as big ones: the unevenness goes with the width
      const bulge = v > 0 ? (n1 * 0.12 + n2 * 0.07) * Math.min(1, w) : 0;
      const ux = x - secs[MID][i][0], uy = y - secs[MID][i][1];
      const ul = Math.hypot(ux, uy) || 1, side = Math.abs(PROFILE[k][0]) > 0.1 ? bulge / ul : 0;
      const hx = x + ux * side, hy = y + uy * side;
      const z = ground(x, y) + v * h + (v > 0.95 ? bulge * 0.6 : 0);
      pos.push(hx, z, -hy);
      const ao = 0.62 + 0.38 * Math.min(Math.max(v, 0), 1);
      c.copy(base).multiplyScalar(ao * (0.9 + n2 * 0.5)).offsetHSL(n1 * 0.03, 0, 0);
      col.push(c.r, c.g, c.b);
      uv.push(along, round[k]);
    }
  }
  for (let i = 0; i < path.length - 1; i++) {
    for (let k = 0; k < K - 1; k++) {
      const a = i * K + k, b = (i + 1) * K + k, cc = b + 1, d = a + 1;
      idx.push(a, b, cc, a, cc, d);
    }
  }
  if (!l.closed) {
    // rounded end caps: fan to a point pushed out along the path
    for (const [i, dir] of [[0, -1], [path.length - 1, 1]] as const) {
      const j = dir < 0 ? 1 : path.length - 2;
      const tx = path[i][0] - path[j][0], ty = path[i][1] - path[j][1];
      const tl = Math.hypot(tx, ty) || 1;
      const cx = path[i][0] + (tx / tl) * w * 0.25, cy = path[i][1] + (ty / tl) * w * 0.25;
      const ci = pos.length / 3;
      pos.push(cx, ground(cx, cy) + h * 0.55, -cy);
      c.copy(base).multiplyScalar(0.85);
      col.push(c.r, c.g, c.b);
      uv.push((dir < 0 ? 0 : along) + dir * w * 0.5, round[MID]);
      for (let k = 0; k < K - 1; k++) {
        if (dir < 0) idx.push(ci, i * K + k, i * K + k + 1);
        else idx.push(ci, i * K + k + 1, i * K + k);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setAttribute('aHedge', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return { g, sections: path.length, base };
}

export function buildHedges(lines: LandLine[], ground: Ground): { meshes: THREE.Mesh[]; faces: HedgeFace[] } {
  const meshes: THREE.Mesh[] = [], faces: HedgeFace[] = [];
  if (!lines.length) return { meshes, faces };
  const mat = foliageMaterial({ leafScale: 7, clump: 0.9, hedge: true });
  lines.forEach((l, n) => {
    const { g, sections, base } = hedgeGeometry(l, ground);
    // the origin at the hedge's base: the foliage shader shades by height above it
    g.computeBoundingBox();
    const bb = g.boundingBox!;
    const o = new THREE.Vector3((bb.min.x + bb.max.x) / 2, bb.min.y + 0.1, (bb.min.z + bb.max.z) / 2);
    const r = Math.hypot(bb.max.x - bb.min.x, bb.max.z - bb.min.z) / 2;
    g.translate(-o.x, -o.y, -o.z);
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, mat);
    m.position.copy(o);
    m.castShadow = m.receiveShadow = true;
    m.userData.shadowCascade = 'near';
    m.name = 'lines:hedge';
    meshes.push(freeze(m, false));
    faces.push({ pos: g.getAttribute('position').array as Float32Array, origin: o, sections, k: PROFILE.length, colour: base, x: o.x, z: o.z, r, dense: Math.min(1, 3.2 / (l.width + 2 * l.height)), seed: n });
  });
  return { meshes, faces };
}

// ---------------------------------------------------------------------------- sprigs
/** share of the sprigs per quality preset (0 = none), read as HEDGE_SPRIGS[q] ?? HEDGE_SPRIGS.high */
export const HEDGE_SPRIGS: Record<string, number> = { low: 0, medium: 0.6, high: 1, ultra: 1.4 };
/** sprigs per m² of face right at the camera, and the most drawn at once */
const PER_M2 = 32;
export const MAX_SPRIGS = 1800;
const LEAVES = 6;
export const SPRIG_TRIS = LEAVES * 2;
/** thinning (m from, m to, share left there) and view distance: LS_FAR's in foliage.ts, which shrinks them smoothly */
const FAR = [2, 7, 0.22] as const, VIEW = 12;
/** metres the camera moves between two packings */
const MOVE = 0.6;

const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** the shader's scale of a sprig (foliage.ts LS_FAR) at d metres */
export function sprigScale(rank: number, d: number) {
  const keep = 1 + (FAR[2] - 1) * smooth(FAR[0], FAR[1], d);
  return Math.min(1, Math.max(0, (keep * 1.12 - rank) / 0.12)) * (1 - smooth(VIEW - 14, VIEW, d));
}

/** a sprig: leaves round a twig that sticks out along +y, each two triangles folded along the midrib */
export function sprigArrays() {
  const pos: number[] = [], nrm: number[] = [], col: number[] = [], idx: number[] = [];
  for (let i = 0; i < LEAVES; i++) {
    const a = i * 2.4, up = 0.25 + 0.9 * hash(i, 1, 9), y0 = 0.004 + 0.022 * (i / (LEAVES - 1));
    const L = 0.03 + 0.012 * hash(i, 2, 9), W = L * 0.29;
    const ca = Math.cos(a), sa = Math.sin(a), cu = Math.cos(up), su = Math.sin(up);
    const d = [ca * cu, su, sa * cu], s = [-sa, 0, ca], n = [-ca * su, cu, -sa * su];
    const at = (t: number, v: number, lift: number) => [0, 1, 2].map((k) => (k === 1 ? y0 : 0) + d[k] * (0.006 + t * L) + s[k] * v * W + n[k] * lift * L);
    const o = pos.length / 3;
    for (const [t, v, lift, c] of [[0, 0, 0, 0.62], [0.45, 1, 0.1, 0.96], [1, 0, -0.08, 1.12], [0.45, -1, 0.1, 0.86]]) {
      pos.push(...at(t, v, lift));
      const q = [n[0] - s[0] * v * 0.35, n[1] + 0.6, n[2] - s[2] * v * 0.35], ql = Math.hypot(q[0], q[1], q[2]);
      nrm.push(q[0] / ql, q[1] / ql, q[2] / ql);
      col.push(c, c, c);
    }
    idx.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  return { position: new Float32Array(pos), normal: new Float32Array(nrm), color: new Float32Array(col), index: new Uint16Array(idx) };
}

/**
 * Write the sprigs a camera at (cx, cy, cz) sees into matrix (16 per sprig), colour (3) and rank (1); returns how many.
 * Every sprig has a fixed place on its hedge, so packing again never moves one. Nearest hedges need no order: the density
 * is set so that MAX_SPRIGS holds what a camera beside a hedge can see.
 */
export function packSprigs(faces: readonly HedgeFace[], cx: number, cy: number, cz: number, density: number,
  matrix: Float32Array, colour: Float32Array, rank: Float32Array): number {
  const max = Math.min(MAX_SPRIGS, rank.length);
  let n = 0;
  for (const f of faces) {
    if (Math.hypot(f.x - cx, f.z - cz) > f.r + VIEW) continue;
    const p = f.pos, ox = f.origin.x, oy = f.origin.y, oz = f.origin.z, K = f.k;
    for (let i = 0; i < f.sections - 1; i++) {
      const m = (i * K + MID) * 3;
      if (Math.hypot(p[m] + ox - cx, p[m + 2] + oz - cz) > VIEW + 1) continue;
      for (let k = 0; k < K - 1; k++) {
        const a = (i * K + k) * 3, b = a + K * 3, d = a + 3, e = b + 3;
        const ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2];
        const vx = p[d] - p[a], vy = p[d + 1] - p[a + 1], vz = p[d + 2] - p[a + 2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const area = Math.hypot(nx, ny, nz);
        if (area < 1e-5) continue;
        nx /= area; ny /= area; nz /= area;
        const cell = i * K + k, want = Math.floor(area * PER_M2 * density * f.dense + hash(cell, f.seed, 1));
        for (let q = 0; q < want; q++) {
          const j = q * 8 + 10, r = hash(cell, f.seed, j), s = hash(cell, f.seed, j + 1), t = hash(cell, f.seed, j + 2);
          // a point on the panel, bilinear over its four corners
          const wa = (1 - s) * (1 - t), wb = s * (1 - t), wd = (1 - s) * t, we = s * t;
          const x = p[a] * wa + p[b] * wb + p[d] * wd + p[e] * we + ox - nx * 0.008;
          const y = p[a + 1] * wa + p[b + 1] * wb + p[d + 1] * wd + p[e + 1] * we + oy - ny * 0.008;
          const z = p[a + 2] * wa + p[b + 2] * wb + p[d + 2] * wd + p[e + 2] * we + oz - nz * 0.008;
          const tx = cx - x, ty = cy - y, tz = cz - z, dist = Math.hypot(tx, ty, tz);
          // the far sides stay out, all but the rim that makes the outline
          if (nx * tx + ny * ty + nz * tz < -0.35 * dist - MOVE) continue;
          if (sprigScale(r, Math.max(0, Math.hypot(tx, tz) - MOVE)) < 0.05) continue;
          if (n >= max) return n;
          // axes: y out of the face (with a jitter), x and z turned about it
          let yx = nx + (hash(cell, f.seed, j + 3) - 0.5) * 0.7, yy = ny + 0.15, yz = nz + (hash(cell, f.seed, j + 4) - 0.5) * 0.7;
          let l = 1 / Math.hypot(yx, yy, yz); yx *= l; yy *= l; yz *= l;
          const w = hash(cell, f.seed, j + 5) * 6.2832;
          let ax = Math.cos(w), ay = 0.3, az = Math.sin(w);
          const g = ax * yx + ay * yy + az * yz;
          ax -= yx * g; ay -= yy * g; az -= yz * g;
          l = Math.hypot(ax, ay, az);
          if (l < 1e-3) { ax = yy; ay = -yx; az = 0; l = Math.hypot(ax, ay) || 1; }
          ax /= l; ay /= l; az /= l;
          const S = 0.8 + 0.5 * hash(cell, f.seed, j + 6), o = n * 16;
          matrix[o] = ax * S; matrix[o + 1] = ay * S; matrix[o + 2] = az * S; matrix[o + 3] = 0;
          matrix[o + 4] = yx * S; matrix[o + 5] = yy * S; matrix[o + 6] = yz * S; matrix[o + 7] = 0;
          matrix[o + 8] = (ay * yz - az * yy) * S; matrix[o + 9] = (az * yx - ax * yz) * S; matrix[o + 10] = (ax * yy - ay * yx) * S; matrix[o + 11] = 0;
          matrix[o + 12] = x; matrix[o + 13] = y; matrix[o + 14] = z; matrix[o + 15] = 1;
          // the hedge's own shade here: darker toward the foot, and a leaf's own light
          const v = PROFILE[k][1] + (PROFILE[k + 1][1] - PROFILE[k][1]) * t, h = hash(cell, f.seed, j + 7);
          const lum = (0.7 + 0.42 * Math.max(0, v)) * (0.85 + 0.35 * h);
          colour[n * 3] = f.colour.r * lum * (0.95 + 0.2 * h); colour[n * 3 + 1] = f.colour.g * lum; colour[n * 3 + 2] = f.colour.b * lum * (1.1 - 0.3 * h);
          rank[n++] = r;
        }
      }
    }
  }
  return n;
}

/**
 * The sprigs, one instanced draw, only while the camera is within VIEW of a hedge (else none and no work but a distance per
 * hedge). They use the plants' own foliage program (LS_FAR, no discard, src/landscape/plants.ts), so nothing new compiles.
 */
export class HedgeLeaves {
  readonly mesh: THREE.InstancedMesh;
  private readonly rank: THREE.InstancedBufferAttribute;
  private readonly at = new THREE.Vector3(NaN, 0, 0);
  private density = 1;
  private quality = 'high';
  private flying = false;

  constructor(private readonly faces: HedgeFace[], private readonly ground: Ground, quality = 'high') {
    const a = sprigArrays(), g = new THREE.BufferGeometry();
    for (const k of ['position', 'normal', 'color'] as const) g.setAttribute(k, new THREE.BufferAttribute(a[k], 3));
    g.setIndex(new THREE.BufferAttribute(a.index, 1));
    this.rank = new THREE.InstancedBufferAttribute(new Float32Array(MAX_SPRIGS), 1);
    g.setAttribute('aRank', this.rank);
    const mat = foliageMaterial({
      leafScale: 9, side: THREE.DoubleSide, clump: 0.35,
      far: { uFar: { value: new THREE.Vector4(...FAR, VIEW) }, uFarUp: { value: 0 } },
    });
    // clipped twigs stand still, like the face they grow from: no wind and no clock for the shared sway
    mat.userData.uniforms = { uWind: { value: new THREE.Vector2() }, uTime: { value: 0 } };
    const m = this.mesh = new THREE.InstancedMesh(g, mat, MAX_SPRIGS);
    m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(MAX_SPRIGS * 3), 3);
    for (const b of [m.instanceMatrix, m.instanceColor, this.rank]) b.setUsage(THREE.DynamicDrawUsage);
    m.name = 'lines:hedge-leaves';
    m.count = 0;
    m.visible = false;
    m.castShadow = false;
    m.receiveShadow = true;
    m.matrixAutoUpdate = false;
    m.userData.dynamic = true; // moves with the camera
    m.boundingSphere = new THREE.Sphere(new THREE.Vector3(), VIEW + 2);
    this.setQuality(quality);
  }

  setQuality(quality: string) {
    this.quality = quality;
    this.density = HEDGE_SPRIGS[quality] ?? HEDGE_SPRIGS.high;
    this.at.x = NaN;
  }

  /** follow the camera (three.js world position); no allocations */
  update(cam: THREE.Vector3) {
    const m = this.mesh;
    let near = false;
    if (this.density > 0) {
      for (let i = 0; i < this.faces.length && !near; i++) {
        const f = this.faces[i];
        near = Math.hypot(f.x - cam.x, f.z - cam.z) < f.r + VIEW;
      }
    }
    if (near) near = !(this.flying = skipNearVegetation(this.quality, cam.y - this.ground(cam.x, -cam.z), this.flying));
    if (!near) { m.visible = false; this.at.x = NaN; return; }
    if (this.at.distanceTo(cam) < MOVE) return;
    this.at.copy(cam);
    const n = packSprigs(this.faces, cam.x, cam.y, cam.z, this.density, m.instanceMatrix.array as Float32Array,
      m.instanceColor!.array as Float32Array, this.rank.array as Float32Array);
    m.count = n;
    m.visible = n > 0;
    m.boundingSphere!.center.copy(cam);
    for (const b of [m.instanceMatrix, m.instanceColor!, this.rank]) {
      b.clearUpdateRanges();
      b.addUpdateRange(0, n * b.itemSize);
      b.needsUpdate = true;
    }
  }
}
