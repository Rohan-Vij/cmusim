import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { rng } from './util';

/**
 * Leaf-off deciduous trees: the branch structure and the twig haze of an archetype, as data for the pulled tree
 * renderer (src/landscape/treeField.ts), which draws every tree's wood as segments (tapered prisms) from one texture.
 *
 *   wood   the archetype's trunk and main limbs (the same segments the leafy wood and the string lights use), its secondary
 *          branches (the leafy wood's three twigs per leaf blob, plus one more) and short tertiary twigs off each
 *          secondary that curve gently upward (weeping forms: down). Classes: 0 trunk / limbs, 1 secondaries, 2 tertiaries.
 *          Tint u lightens and greys the bark toward the tips.
 *   haze   the crown's outline (a star-shaped shell round the archetype's leaf blobs, in crown-box space), alpha-blended in
 *          grey-brown: densest through the crown's middle, fading out well inside the silhouette, broken into streaks that
 *          radiate from the crown's centre (faded to their mean once they would alias), and gone within a few metres of the
 *          camera where the real twigs show.
 */

const UP = new THREE.Vector3(0, 1, 0);

/** an ellipsoidal leaf blob of an archetype (unit tree space) */
export interface BareBlob { x: number; y: number; z: number; rx: number; ry: number; rz?: number }

/** what an archetype's bare wood grows from (recorded by trees.ts buildArchetype) */
export interface BareSource {
  blobs: BareBlob[];
  /** per blob: where its main limb ends (secondaries start here) and the tips of the leafy wood's twigs */
  limbEnds: THREE.Vector3[];
  tips: THREE.Vector3[][];
  /** trunk / limb segments [ax, ay, az, bx, by, bz, r0, r1] (the archetype's strands without the twigs) */
  limbs: number[];
  trunkR: number;
  weeping: boolean;
  seed: number;
}

/** wood segments, SEG floats each: ax ay az r0, bx by bz r1, class, tint u at a, tint u at b, 0 (unit tree space) */
export const SEG = 12;
/** tint u of a secondary's tip (a tertiary runs from here to 1) */
const U_SEC = 0.27;

/** a random unit vector perpendicular to `d` */
function perp(d: THREE.Vector3, rand: () => number, out: THREE.Vector3) {
  out.crossVectors(d, Math.abs(d.y) < 0.9 ? UP : new THREE.Vector3(1, 0, 0)).normalize();
  return out.applyAxisAngle(d, rand() * Math.PI * 2);
}

/** The secondaries and tertiary twigs of an archetype's bare wood (the trunk and limbs are src.limbs). */
export function bareSegments(src: BareSource): { secondaries: number[]; twigs: number[] } {
  const rand = rng(src.seed);
  const secondaries: number[] = [], twigSegs: number[] = [];
  const tr = src.trunkR;
  const put = (out: number[], a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, cls: number, u0: number, u1: number) =>
    out.push(a.x, a.y, a.z, r0, b.x, b.y, b.z, r1, cls, u0, u1, 0);
  const dir = new THREE.Vector3(), side = new THREE.Vector3();
  /** tertiary twigs along a secondary a -> z */
  const twigs = (a: THREE.Vector3, z: THREE.Vector3, r0: number, n: number) => {
    const len = a.distanceTo(z);
    const sd = new THREE.Vector3().subVectors(z, a).normalize();
    for (let k = 0; k < n; k++) {
      const t = (k + 0.6 + (rand() - 0.5) * 0.5) / (n + 0.4);
      const P = a.clone().lerp(z, t);
      const ang = 0.5 + rand() * 0.45; // 30..55 degrees off the parent
      perp(sd, rand, side);
      dir.copy(sd).multiplyScalar(Math.cos(ang)).addScaledVector(side, Math.sin(ang));
      if (src.weeping) dir.addScaledVector(UP, -0.7);
      else dir.addScaledVector(UP, 0.2);
      dir.normalize();
      const L = len * (0.5 - 0.28 * t) * (0.75 + 0.5 * rand()) * (src.weeping ? 1.5 : 1);
      const mid = P.clone().addScaledVector(dir, L * 0.5);
      // bend: upward (gravitropism), weeping twigs hang
      dir.addScaledVector(UP, src.weeping ? -0.9 : 0.45).normalize();
      const tip = mid.clone().addScaledVector(dir, L * 0.5);
      const rb = Math.max(r0 * (1 - t * 0.6) * 0.55, tr * 0.018), um = (U_SEC + 1) / 2;
      put(twigSegs, P, mid, rb, rb * 0.6, 2, U_SEC, um);
      put(twigSegs, mid, tip, rb * 0.6, tr * 0.01, 2, um, 1);
      // a fork off the twig's middle, angled away to the other side
      perp(dir, rand, side);
      const fork = mid.clone().addScaledVector(dir, L * 0.15);
      const ftip = fork.clone().addScaledVector(dir.clone().multiplyScalar(0.7).addScaledVector(side, 0.7).normalize(), L * 0.4);
      put(twigSegs, fork, ftip, rb * 0.45, tr * 0.008, 2, U_SEC, 1);
    }
  };
  const secondary = (a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, nTwigs: number) => {
    put(secondaries, a, b, r0, r1, 1, 0, U_SEC);
    twigs(a, b, r0, nTwigs);
  };
  src.blobs.forEach((b, i) => {
    const c = src.limbEnds[i];
    for (const tip of src.tips[i]) secondary(c, tip, tr * 0.16, tr * 0.035, 4);
    // one more secondary toward the outer, upper part of the blob (not a light strand)
    const a = rand() * Math.PI * 2;
    const out = new THREE.Vector3(b.x, 0, b.z);
    const ol = out.length();
    if (ol > 1e-3) out.divideScalar(ol);
    const dx = Math.cos(a) * 0.6 + out.x * 0.6, dz = Math.sin(a) * 0.6 + out.z * 0.6;
    const tip = new THREE.Vector3(b.x + dx * b.rx * 0.85, b.y + (0.25 + rand() * 0.6) * b.ry * (src.weeping ? -0.6 : 1), b.z + dz * (b.rz ?? b.rx) * 0.85);
    secondary(c, tip, tr * 0.13, tr * 0.03, 3);
  });
  return { secondaries, twigs: twigSegs };
}

/**
 * The twig-haze shell of an archetype in its crown-box space (unit box [-1, 1]^3 = the crown's bounds, see trees.ts
 * withFits): an icosphere whose every vertex is pushed out to where its ray from the box centre leaves the last leaf blob.
 */
export function hazeShellGeometry(blobs: BareBlob[], fitCrown: THREE.Matrix4): THREE.BufferGeometry {
  const g = sphere(1);
  const c = new THREE.Vector3(), s = new THREE.Vector3(), qq = new THREE.Quaternion();
  fitCrown.decompose(c, qq, s);
  const p = g.getAttribute('position');
  const d = new THREE.Vector3(), o = new THREE.Vector3(), e = new THREE.Vector3();
  const rad = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    d.fromBufferAttribute(p, i).normalize();
    // the ray from the crown centre along d in box units, in unit tree space; its exit from the furthest blob
    e.set(d.x * s.x, d.y * s.y, d.z * s.z);
    let tMax = 0.35;
    for (const b of blobs) {
      const rz = b.rz ?? b.rx;
      o.set((c.x - b.x) / b.rx, (c.y - b.y) / b.ry, (c.z - b.z) / rz);
      const ex = e.x / b.rx, ey = e.y / b.ry, ez = e.z / rz;
      const A = ex * ex + ey * ey + ez * ez, B = o.x * ex + o.y * ey + o.z * ez, C = o.dot(o) - 1, disc = B * B - A * C;
      if (disc > 0) tMax = Math.max(tMax, (-B + Math.sqrt(disc)) / A);
    }
    rad[i] = Math.min(tMax, 1.15);
  }
  // one smoothing pass over the neighbours (the star shape has notches between blobs)
  const idx = g.index!.array, sum = new Float32Array(p.count), cnt = new Float32Array(p.count);
  for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) {
    const a = idx[t + k], b = idx[t + ((k + 1) % 3)];
    sum[a] += rad[b]; cnt[a]++; sum[b] += rad[a]; cnt[b]++;
  }
  for (let i = 0; i < p.count; i++) {
    // a little inside the blobs' outline: the twig tips reach ~0.9 of a blob
    const r = (rad[i] * 0.5 + (sum[i] / Math.max(cnt[i], 1)) * 0.5) * 0.9;
    d.fromBufferAttribute(p, i).normalize().multiplyScalar(r);
    p.setXYZ(i, d.x, d.y, d.z);
  }
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

/** welded icosphere (smooth normals), radius r */
function sphere(r: number) {
  const g = new THREE.IcosahedronGeometry(r, 2);
  g.deleteAttribute('uv');
  g.deleteAttribute('normal');
  const m = mergeVertices(g, 1e-4);
  m.computeVertexNormals();
  return m;
}

const _grey = new THREE.Color('#857b74');
/** haze colour of a tree from its bark (a lighter, greyer twig tone) */
export function hazeColour(bark: THREE.Color, out = new THREE.Color()) {
  return out.copy(bark).lerp(_grey, 0.7);
}
