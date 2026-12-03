import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { finalizeMaterial } from '../render/materials';
import type { TreeInner, TreeItem, TreeSet } from './trees';
import { GLSL_NOISE, rng } from './util';

/**
 * Leaf-off deciduous trees at medium / high / ultra (src/landscape/trees.ts LOD0 + LOD1; low draws its own solid strokes,
 * src/landscape/solidTrees.ts). A bare tree is its branch structure plus a fine twig haze:
 *
 *   wood   tapered tubes with smooth normals: the archetype's trunk and main limbs (the same segments the leafy wood and
 *          the string lights use), its secondary branches (the leafy wood's three twigs per leaf blob, now tapering and
 *          sagging a little, plus one more) and short tertiary twigs off each secondary that curve gently upward
 *          (weeping forms: down). Colour lightens and greys toward the tips (vertex colour × the per-tree bark colour);
 *          thin pieces bend their normals toward the crown's outside so they light evenly instead of flickering
 *          between facets. Per-vertex `aAxis` = (point on the branch axis, fineness): 0 trunk / limbs, 1 secondaries,
 *          2 tertiaries. Fine pieces are kept round under the tree's non-uniform scale and narrow away in the vertex
 *          shader once they would draw thinner than ~0.4 px (uBarePx), so they fade into the haze instead of
 *          aliasing; tertiaries never cast (the depth variant collapses them).
 *   haze   the crown's outline (a star-shaped shell round the archetype's leaf blobs, in crown-box space; LOD1 an
 *          ellipsoid), drawn double-sided and alpha-blended in grey-brown: densest through the crown's middle, fading
 *          out well inside the silhouette, broken into streaks that radiate from the crown's centre (faded to their
 *          mean once they would alias), and gone within a few metres of the camera where the real twigs show. No depth
 *          write, never casts. One pass (forceSinglePass): both faces in one draw.
 *
 * Its own chunk: src/landscape.ts imports it once the trees are built (when any tree is bare) and installBareTrees() adds
 * the meshes to each cell's LOD0 / LOD1 groups, before src/landscape/treeLow.ts installs (land.ready, awaited before
 * the warm-up). Three programs (wood, its depth variant, haze), compiled in the loader's warm-up with the other trees.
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

type Tint = readonly [number, number, number];
const T_WOOD: Tint = [1, 1, 1];
const T_SEC: Tint = [1.22, 1.26, 1.34];
const T_TIP: Tint = [1.9, 1.95, 2.15];

/** indexed tube soup: position, normal, color, aAxis */
class Tubes {
  readonly p: number[] = [];
  readonly n: number[] = [];
  readonly c: number[] = [];
  readonly a: number[] = [];
  readonly i: number[] = [];
  private readonly u = new THREE.Vector3();
  private readonly v = new THREE.Vector3();
  private readonly t = new THREE.Vector3();
  private readonly d = new THREE.Vector3();
  private readonly o = new THREE.Vector3();

  /**
   * A tube along `pts` (radius per point), `sides` sided, open at both ends. `fine` goes to aAxis.w, tint per point
   * runs from t0 to t1; `soft` (0..1) bends the normals toward `outward(point)`.
   */
  tube(pts: THREE.Vector3[], rad: number[], sides: number, fine: number, t0: Tint, t1: Tint, soft = 0,
    outward?: (p: THREE.Vector3, out: THREE.Vector3) => THREE.Vector3) {
    const { u, v, t, d, o } = this;
    const K = pts.length;
    const base = this.p.length / 3;
    for (let k = 0; k < K; k++) {
      const a = pts[Math.max(k - 1, 0)], b = pts[Math.min(k + 1, K - 1)];
      t.subVectors(b, a).normalize();
      if (k === 0) u.crossVectors(t, Math.abs(t.y) < 0.95 ? UP : d.set(1, 0, 0)).normalize();
      else u.addScaledVector(t, -u.dot(t)).normalize(); // parallel transport: no twist along the tube
      v.crossVectors(t, u);
      const f = K > 1 ? k / (K - 1) : 0;
      const tr = t0[0] + (t1[0] - t0[0]) * f, tg = t0[1] + (t1[1] - t0[1]) * f, tb = t0[2] + (t1[2] - t0[2]) * f;
      if (soft > 0 && outward) outward(pts[k], o);
      for (let j = 0; j < sides; j++) {
        const ang = (j / sides) * Math.PI * 2;
        d.copy(u).multiplyScalar(Math.cos(ang)).addScaledVector(v, Math.sin(ang));
        const P = pts[k];
        this.p.push(P.x + d.x * rad[k], P.y + d.y * rad[k], P.z + d.z * rad[k]);
        if (soft > 0 && outward) d.multiplyScalar(1 - soft).addScaledVector(o, soft).normalize();
        this.n.push(d.x, d.y, d.z);
        this.c.push(tr, tg, tb);
        this.a.push(P.x, P.y, P.z, fine);
      }
    }
    for (let k = 0; k < K - 1; k++) for (let j = 0; j < sides; j++) {
      const j1 = (j + 1) % sides;
      const a = base + k * sides + j, b = base + k * sides + j1, c = base + (k + 1) * sides + j, e = base + (k + 1) * sides + j1;
      this.i.push(a, b, c, b, e, c);
    }
  }

  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.setAttribute('aAxis', new THREE.Float32BufferAttribute(this.a, 4));
    g.setIndex(this.i);
    g.computeBoundingSphere();
    return g;
  }
}

/** a random unit vector perpendicular to `d` */
function perp(d: THREE.Vector3, rand: () => number, out: THREE.Vector3) {
  out.crossVectors(d, Math.abs(d.y) < 0.9 ? UP : new THREE.Vector3(1, 0, 0)).normalize();
  return out.applyAxisAngle(d, rand() * Math.PI * 2);
}

/** The bare wood of an archetype (unit tree space; see the module comment). */
export function bareWoodGeometry(src: BareSource): THREE.BufferGeometry {
  const rand = rng(src.seed);
  const T = new Tubes();
  const tr = src.trunkR;
  const blobC = new THREE.Vector3();
  // crown centre for the soft normals of thin pieces: outward from the crown's middle, tilted up
  const cc = new THREE.Vector3();
  for (const b of src.blobs) cc.add(blobC.set(b.x, b.y, b.z));
  cc.divideScalar(Math.max(src.blobs.length, 1));
  const outward = (p: THREE.Vector3, out: THREE.Vector3) => out.subVectors(p, cc).setY((p.y - cc.y) * 0.6).normalize().addScaledVector(UP, 0.45).normalize();

  // trunk and main limbs: straight, as the leafy wood (string lights follow these)
  for (let s = 0; s < src.limbs.length; s += 8) {
    const a = new THREE.Vector3().fromArray(src.limbs, s), b = new THREE.Vector3().fromArray(src.limbs, s + 3);
    const r0 = src.limbs[s + 6], r1 = src.limbs[s + 7];
    const trunk = s === 0 || r0 >= tr * 0.6;
    T.tube([a, a.clone().lerp(b, 0.5), b], [r0, (r0 + r1) * 0.5, r1], trunk ? 7 : 5, 0, T_WOOD, T_WOOD);
  }

  const dir = new THREE.Vector3(), side = new THREE.Vector3(), q = new THREE.Vector3();
  /** tertiary twigs along a secondary polyline */
  const twigs = (pts: THREE.Vector3[], r0: number, n: number) => {
    const a = pts[0], z = pts[pts.length - 1];
    const len = a.distanceTo(z);
    const sd = new THREE.Vector3().subVectors(z, a).normalize();
    for (let k = 0; k < n; k++) {
      const t = (k + 0.6 + (rand() - 0.5) * 0.5) / (n + 0.4);
      const P = pts.length === 3
        ? (t < 0.5 ? pts[0].clone().lerp(pts[1], t * 2) : pts[1].clone().lerp(pts[2], t * 2 - 1))
        : a.clone().lerp(z, t);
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
      const rb = Math.max(r0 * (1 - t * 0.6) * 0.55, tr * 0.018);
      T.tube([P, mid, tip], [rb, rb * 0.6, tr * 0.01], 3, 2, T_SEC, T_TIP, 0.6, outward);
      // a fork off the twig's middle, angled away to the other side
      perp(dir, rand, side);
      const fork = mid.clone().addScaledVector(dir, L * 0.15);
      const ftip = fork.clone().addScaledVector(dir.clone().multiplyScalar(0.7).addScaledVector(side, 0.7).normalize(), L * 0.4);
      T.tube([fork, ftip], [rb * 0.45, tr * 0.008], 3, 2, T_SEC, T_TIP, 0.6, outward);
    }
  };
  /** a secondary branch a -> b, sagging slightly at its middle, with its twigs */
  const secondary = (a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, nTwigs: number) => {
    const len = a.distanceTo(b);
    const mid = a.clone().lerp(b, 0.5);
    q.subVectors(b, a).normalize();
    // sag perpendicular to the branch, mostly downward (stays well inside the string lights' helix)
    mid.y -= len * 0.025 * (1 - Math.abs(q.y));
    mid.addScaledVector(perp(q, rand, side), len * 0.015);
    const pts = [a.clone(), mid, b.clone()];
    T.tube(pts, [r0, (r0 + r1) * 0.55, r1], 4, 1, T_WOOD, T_SEC, 0.35, outward);
    twigs(pts, r0, nTwigs);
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
  return T.geometry();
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

let coarse: { wood: THREE.BufferGeometry; haze: THREE.BufferGeometry } | null = null;
/**
 * LOD1 bare tree, shared by every deciduous archetype, in crown-box space: a trunk from below the ground (like the LOD2
 * stub) to the crown base, five limbs and two secondaries each; the haze an ellipsoid in the box.
 */
export function coarseBare() {
  if (coarse) return coarse;
  const rand = rng(0.2718);
  const T = new Tubes();
  const fork = new THREE.Vector3(0, -0.95, 0);
  T.tube([new THREE.Vector3(0, -4.2, 0), new THREE.Vector3(0, -2.5, 0), fork], [0.075, 0.068, 0.058], 6, 0, T_WOOD, T_WOOD);
  const n = 5, a0 = rand() * 6.28;
  for (let k = 0; k < n; k++) {
    const a = a0 + (k / n) * Math.PI * 2 + (rand() - 0.5) * 0.6;
    const rr = 0.5 + rand() * 0.2, y = -0.15 + rand() * 0.55;
    const end = new THREE.Vector3(Math.cos(a) * rr, y, Math.sin(a) * rr);
    const mid = fork.clone().lerp(end, 0.5).add(new THREE.Vector3(0, -0.05, 0));
    T.tube([fork, mid, end], [0.04, 0.03, 0.018], 4, 1, T_WOOD, T_SEC);
    for (let j = 0; j < 2; j++) {
      const b = a + (j - 0.5) * 0.9 + (rand() - 0.5) * 0.3;
      const s0 = j ? end : mid;
      const tip = new THREE.Vector3(Math.cos(b) * 0.86, Math.min(y + 0.25 + rand() * 0.4, 0.85), Math.sin(b) * 0.86);
      const m2 = s0.clone().lerp(tip, 0.5).add(new THREE.Vector3(0, 0.04, 0));
      T.tube([s0, m2, tip], [0.016, 0.01, 0.005], 3, 1, T_SEC, T_TIP);
    }
  }
  const haze = sphere(0.85);
  haze.computeBoundingSphere();
  coarse = { wood: T.geometry(), haze };
  return coarse;
}

// ---------------------------------------------------------------------------- materials
export const bareUniforms = {
  /** drawing-buffer pixels per world unit at view distance 1 (set by bareBeforeRender) */
  uBarePx: { value: 500 },
  /** haze opacity per shell layer */
  uHazeA: { value: 0.34 },
};

const _size = new THREE.Vector2();
/** onBeforeRender of every bare-wood mesh: the pixel scale its fine branches narrow by */
export function bareBeforeRender(renderer: THREE.WebGLRenderer, _s: THREE.Scene, camera: THREE.Camera) {
  const rt = renderer.getRenderTarget();
  bareUniforms.uBarePx.value = (rt ? rt.height : renderer.getDrawingBufferSize(_size).y) * camera.projectionMatrix.elements[5] * 0.5;
}

// fine branches: round under the instance's non-uniform scale, narrowing away below ~0.4 px radius
const WOOD_VERT = /* glsl */ `
#ifdef USE_INSTANCING
if (aAxis.w > 0.5) {
  mat3 bA = mat3(modelMatrix) * mat3(instanceMatrix);
  vec3 bO = transformed - aAxis.xyz;
  vec3 bW = bA * bO;
  float bR = length(bO) * 0.5 * (length(bA[0]) + length(bA[2]));
  vec4 bC = modelMatrix * instanceMatrix * vec4(aAxis.xyz, 1.0);
  float bPx = bR * uBarePx / max(-(viewMatrix * bC).z, 0.1);
  float bK = smoothstep(0.15, 0.55, bPx) * max(bPx, 0.45) / max(bPx, 1e-4);
  transformed = aAxis.xyz + inverse(bA) * (normalize(bW) * bR * bK);
}
#endif
`;

let mats: { wood: THREE.MeshStandardMaterial; depth: THREE.MeshDepthMaterial; haze: THREE.MeshStandardMaterial } | null = null;

export function bareMaterials() {
  if (mats) return mats;
  const wood = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, vertexColors: true });
  wood.name = 'cm-tree-bare';
  wood.userData.uniforms = { uBarePx: bareUniforms.uBarePx };
  wood.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aAxis;uniform float uBarePx;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${WOOD_VERT}`);
  };
  wood.customProgramCacheKey = () => 'cmusim-tree-bare';

  // shadows: the tertiary twigs (aAxis.w = 2) collapse onto their axis; everything else casts as built
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  depth.name = 'cm-tree-bare-depth';
  depth.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aAxis;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nif (aAxis.w > 1.5) transformed = aAxis.xyz;');
  };
  depth.customProgramCacheKey = () => 'cmusim-tree-bare-depth';

  const haze = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  haze.name = 'cm-tree-haze';
  haze.forceSinglePass = true; // one draw, not back + front passes: one even tone, the order hardly shows
  haze.userData.uniforms = { uHazeA: bareUniforms.uHazeA };
  haze.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vHzN,vHzC;varying float vHzR;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
#ifdef USE_INSTANCING
{mat4 hM=modelMatrix*instanceMatrix;mat3 hA=mat3(hM);vHzN=transpose(inverse(hA))*normal;vHzC=hM[3].xyz;vHzR=.5*(length(hA[0])+length(hA[2]));}
#else
vHzN=normal;vHzC=vec3(0);vHzR=1.;
#endif
`);
    // alpha: densest through the middle, fading out well inside the silhouette, broken into radial twig streaks, gone up close
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uHazeA;varying vec3 vHzN,vHzC;varying float vHzR;\n${GLSL_NOISE}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{vec3 hV=cameraPosition-vCmW;float hD=length(hV);hV/=hD;
float ndv=abs(dot(normalize(vHzN),hV));
vec3 hX=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),hY=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);
vec3 hR=vCmW-vHzC;vec2 hP=vec2(dot(hR,hX),dot(hR,hY))/vHzR;float rho=length(hP);vec2 hU=hP/max(rho,1e-3);
float sd=fract(dot(vHzC.xz,vec2(.1031,.1973)))*37.;
float f=.6*lsNoise3(vec3(hU*11.,rho*1.5+sd))+.4*lsNoise3(vec3(hU*29.,rho*3.5+sd*1.7));
float aa=clamp(1.-fwidth(f)*2.5,0.,1.)*smoothstep(.06,.3,rho);
float fib=mix(.9,smoothstep(.3,.72,f)*1.9,aa);
diffuseColor.a*=uHazeA*smoothstep(0.,.8,ndv)*fib*smoothstep(1.5,6.,hD);
// light it as a cloud of fine twigs (mostly from above), not as the shell it is drawn on
normal=normalize(normal*.35+(viewMatrix*vec4(0,1,0,0)).xyz*.65);}`);
  };
  haze.customProgramCacheKey = () => 'cmusim-tree-haze';

  mats = { wood: finalizeMaterial(wood, 'trunk'), depth, haze: finalizeMaterial(haze, 'trunk') };
  return mats;
}

const _grey = new THREE.Color('#857b74');
/** haze colour of a tree from its bark (a lighter, greyer twig tone) */
export function hazeColour(bark: THREE.Color, out = new THREE.Color()) {
  return out.copy(bark).lerp(_grey, 0.7);
}

// ---------------------------------------------------------------------------- install
/** an archetype's bare wood + haze, made on first use (null for conifers) */
export function bareGeometry(inner: TreeInner, key: string) {
  const a = inner.arch(key);
  if (!a.bareSrc) return null;
  return (a.bare ??= { wood: bareWoodGeometry(a.bareSrc), haze: hazeShellGeometry(a.bareSrc.blobs, a.fitCrown) });
}

/**
 * Add the leaf-off trees' meshes to every cell (trees.ts left them out of the leafy wood): LOD0 one bare wood + one haze
 * InstancedMesh per archetype, LOD1 one of each for the whole cell (coarseBare). Per-tree bark / haze colours; only the
 * LOD0 wood casts (near cascade; its tertiary twigs collapse in the depth pass). Returns the number of bare trees.
 */
export function installBareTrees(set: TreeSet): number {
  const inner = set.inner;
  const rel = new THREE.Matrix4(), inv = new THREE.Matrix4(), hz = new THREE.Color();
  const m = bareMaterials();
  let count = 0;
  for (const lod of set.lods) {
    const cell = lod.name.slice('trees:cell:'.length);
    const bare = (inner.cells.get(cell) ?? []).filter((it) => inner.isBare(it));
    if (!bare.length) continue;
    inv.copy(lod.matrix).invert();
    const add = (level: number, tag: string, wood: THREE.BufferGeometry, haze: THREE.BufferGeometry, list: TreeItem[]) => {
      const w = new THREE.InstancedMesh(wood, m.wood, list.length);
      const h = new THREE.InstancedMesh(haze, m.haze, list.length);
      list.forEach((it, k) => {
        const fc = inner.arch(it.arch).fitCrown;
        // LOD0 wood in tree space, LOD1 wood and every haze in crown-box space
        rel.multiplyMatrices(inv, it.m);
        if (level > 0) rel.multiply(fc);
        w.setMatrixAt(k, rel);
        if (level === 0) rel.multiply(fc);
        h.setMatrixAt(k, rel);
        w.setColorAt(k, it.bark);
        h.setColorAt(k, hazeColour(it.bark, hz));
      });
      const group = lod.levels[level].object;
      for (const [im, kind] of [[w, 'bare'], [h, 'haze']] as const) {
        im.instanceColor!.needsUpdate = true;
        im.computeBoundingSphere();
        im.name = `trees:${kind}:${tag}:${cell}:l${level}`;
        im.userData.lodLevel = level;
        // tree id and rendered species per instance (feedback picking)
        im.userData.treeIds = list.map((it) => it.t.id);
        im.userData.treeSpecies = list.map((it) => it.sp);
        im.receiveShadow = true;
        im.castShadow = false;
        im.matrixAutoUpdate = false;
        group.add(im);
        im.updateMatrixWorld(true);
      }
      w.onBeforeRender = bareBeforeRender;
      if (level === 0) {
        w.castShadow = true;
        w.customDepthMaterial = m.depth;
        w.userData.shadowCascade = 'near';
      }
    };
    const byArch = new Map<string, TreeItem[]>();
    for (const it of bare) (byArch.get(it.arch) ?? byArch.set(it.arch, []).get(it.arch)!).push(it);
    for (const key of [...byArch.keys()].sort()) {
      const g = bareGeometry(inner, key)!;
      add(0, key, g.wood, g.haze, byArch.get(key)!);
    }
    const cb = coarseBare();
    add(1, 'coarse', cb.wood, cb.haze, bare);
    count += bare.length;
  }
  return count;
}
