import * as THREE from 'three';
import type { Streets } from '../data';
import * as materials from '../render/materials';
import { HIP, personLod0, personLod1, SHOULDER } from './geometry';

/**
 * CrowdSystem — pedestrians walking the sidewalks of every OSM road. The template for future characters:
 *
 *  - State is structure-of-arrays (typed arrays indexed by agent), so a tick touches flat memory and allocates
 *    nothing.
 *  - Agents are bucketed into 64 m grid cells (C3: floor(x/64), floor(y/64) in local east/north). Every cell owns
 *    ONE instance-matrix / colour / walk-phase buffer and TWO InstancedMeshes sharing those buffers: LOD0
 *    (≤ 700 tris) near the camera and LOD1 (≤ 120 tris) beyond. Exactly one of them is visible per non-empty cell,
 *    so a cell costs one main-pass draw. Meshes keep frustumCulled = true with tight cell bounds (+ margin), so
 *    the crowd is culled in the main pass and in every shadow cascade.
 *  - Ticks are tiered by the cell's distance to the camera: < 40 m every step, < 120 m every 4th, beyond every
 *    16th (staggered by agent index). A ticked agent integrates the time since its last tick, so far agents move
 *    the same distance, just in coarser jumps nobody can see.
 *  - Only matrices that changed are written, and only the dirty slot range of each cell is uploaded
 *    (BufferAttribute.updateRanges, the addUpdateRange mechanism, with preallocated range objects).
 *  - Limbs swing in the vertex shader (onBeforeCompile on a clone of the shared object material, and on an
 *    explicit instanced depth material), driven by a time uniform and a per-instance phase/frequency, so walking
 *    animation costs no CPU.
 *  - Shadows (C2): LOD0 cells carry userData.shadowCascade = 'near' and userData.shadowMaxDist (low 0, medium 25,
 *    high 40 m); casting is also switched per cell here by distance. LOD1 never casts.
 *  - group.userData.dynamic = true (C5), so the static matrix freeze skips it.
 *
 *   const crowd = new CrowdSystem({ streets, ground, half, camera });
 *   crowd.spawn(1000, 7); scene.add(crowd.group); … crowd.update(dt) per frame; crowd.stats()
 */
export interface CrowdOptions {
  streets: Streets;
  ground: (x: number, y: number) => number;
  /** half extent of the world (m); sidewalks are clipped 5 m inside it */
  half: number;
  camera: THREE.Camera;
  /** initial quality preset (later changes arrive as window 'cmusim:quality' events) */
  quality?: string;
}

export const CELL = 64;
/** tick tiers (m from the camera to the cell): every step / every 4th / every 16th */
const NEAR = 40, MID = 120;
/** LOD0 while the cell is closer than this (m) */
const LOD0_DIST = 60;
/** shadow casting distance per quality (C1 table: read T[q] ?? T.high) */
const SHADOW_MAX: Record<string, number> = { low: 0, medium: 25, high: 40 };
const MARGIN = 2.5;
/** horizontal slack around the sampled sidewalk extent of a cell (samples are 2 m apart) */
const PATH_MARGIN = 3;
/** person height + bob */
const BODY = 1.85;
const STRIDE_FREQ = 4.0; // rad/s of the limb swing per m/s of walking speed

const SWING_PARS = /* glsl */ `
attribute float aLimb;
#ifdef USE_INSTANCING
attribute vec2 aWalk;
#endif
uniform float uCrowdTime;
`;
const SWING = /* glsl */ `
#ifdef USE_INSTANCING
{
  float cmPh = uCrowdTime * aWalk.y + aWalk.x;
  float cmS = sin( cmPh );
  float cmL = abs( aLimb );
  if ( cmL > 0.5 ) {
    float cmPivot = cmL > 1.5 ? ${SHOULDER.toFixed(3)} : ${HIP.toFixed(3)};
    float cmA = ( cmL > 1.5 ? 0.45 : 0.42 ) * sign( aLimb ) * cmS;
    vec2 cmP = transformed.xy - vec2( 0.0, cmPivot );
    float cmC = cos( cmA ), cmSn = sin( cmA );
    transformed.xy = vec2( cmC * cmP.x - cmSn * cmP.y, cmSn * cmP.x + cmC * cmP.y ) + vec2( 0.0, cmPivot );
  }
  transformed.y += abs( cmS ) * 0.035;
}
#endif
`;

function patchSwing(shader: THREE.WebGLProgramParametersWithUniforms, uniforms: Record<string, THREE.IUniform>) {
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = SWING_PARS + shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n${SWING}`);
}

interface Cell {
  index: number;
  cx: number;
  cy: number;
  cap: number;
  count: number;
  agents: Int32Array;
  mat: THREE.InstancedBufferAttribute;
  col: THREE.InstancedBufferAttribute;
  walk: THREE.InstancedBufferAttribute;
  lod0: THREE.InstancedMesh;
  lod1: THREE.InstancedMesh;
  zMin: number;
  zMax: number;
  /** dirty slot ranges since the last step end: matrices / membership (colour + walk) */
  dLo: number; dHi: number;
  mLo: number; mHi: number;
  /** preallocated update-range objects, one per attribute */
  rMat: { start: number; count: number };
  rCol: { start: number; count: number };
  rWalk: { start: number; count: number };
}

/** Sidewalk centrelines: every road offset to both sides by half its width + 2.2 m, clipped to the world. */
function sidewalks(streets: Streets, half: number): [number, number][][] {
  const out: [number, number][][] = [];
  for (const r of streets.roads) {
    for (const side of [1, -1]) {
      const off = (r.width / 2 + 2.2) * side;
      const pts: [number, number][] = [];
      for (let i = 0; i < r.path.length; i++) {
        const a = r.path[Math.max(0, i - 1)], b = r.path[Math.min(r.path.length - 1, i + 1)];
        const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
        const x = r.path[i][0] - (dy / l) * off, y = r.path[i][1] + (dx / l) * off;
        if (Math.abs(x) < half - 5 && Math.abs(y) < half - 5) pts.push([x, y]);
      }
      // drop zero-length segments, keep paths longer than 20 m
      const clean = pts.filter((p, i) => i === 0 || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 0.05);
      let len = 0;
      for (let i = 1; i < clean.length; i++) len += Math.hypot(clean[i][0] - clean[i - 1][0], clean[i][1] - clean[i - 1][1]);
      if (clean.length >= 2 && len > 20) out.push(clean);
    }
  }
  return out;
}

const mulberry32 = (seed: number) => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

export class CrowdSystem {
  readonly group = new THREE.Group();
  readonly material: THREE.MeshStandardMaterial;
  readonly depthMaterial: THREE.MeshDepthMaterial;
  private readonly uniforms = { uCrowdTime: { value: 0 } };
  private readonly geo0 = personLod0();
  private readonly geo1 = personLod1();
  private readonly ground: (x: number, y: number) => number;
  private readonly camera: THREE.Camera;

  // ---- paths (flattened): points px/py, cumulative length, unit direction of the segment starting at the point
  private readonly pStart: Int32Array;
  private readonly pCount: Int32Array;
  private readonly pLen: Float32Array;
  private readonly pCum: Float64Array; // prefix sum of path lengths (weighted spawn)
  private readonly px: Float32Array;
  private readonly py: Float32Array;
  private readonly cum: Float32Array;
  private readonly sdx: Float32Array;
  private readonly sdy: Float32Array;
  private readonly segLen: Float32Array;

  // ---- agents (structure of arrays)
  private n = 0;
  private path = new Int32Array(0);
  private seg = new Int32Array(0);
  private s = new Float32Array(0);
  private dir = new Float32Array(0);
  private speed = new Float32Array(0);
  private last = new Float64Array(0);
  private x = new Float32Array(0);
  private y = new Float32Array(0);
  private z = new Float32Array(0);
  private colour = new Float32Array(0);
  private walk = new Float32Array(0);
  private cell = new Int32Array(0);
  private slot = new Int32Array(0);

  // ---- cells
  private readonly cells: Cell[] = [];
  private readonly cellByKey = new Map<number, Cell>();

  private time = 0;
  private step = 0;
  private quality: string;
  private ticked = 0;
  private uploaded = 0;
  private lastMs = 0;
  private readonly ms = new Float32Array(120);
  private readonly msSorted = new Float32Array(120);

  constructor(o: CrowdOptions) {
    this.ground = o.ground;
    this.camera = o.camera;
    this.quality = o.quality ?? 'high';
    this.group.name = 'crowd';
    this.group.userData.dynamic = true;

    // material: a clone of the shared object material (same shading), plus the limb swing
    const base = materials.landscapeMaterial('object');
    const mat = base.clone();
    mat.defines = { ...(base.defines ?? {}) };
    const baseCompile = base.onBeforeCompile.bind(base);
    const baseKey = base.customProgramCacheKey.bind(base);
    mat.onBeforeCompile = (shader, renderer) => { baseCompile(shader, renderer); patchSwing(shader, this.uniforms); };
    mat.customProgramCacheKey = () => `${baseKey()}|crowd-swing`;
    (materials as unknown as { finalizedMaterials?: Set<THREE.Material> }).finalizedMaterials?.add(mat);
    mat.name = 'crowd';
    this.material = mat;
    const depth = new THREE.MeshDepthMaterial();
    depth.onBeforeCompile = (shader) => patchSwing(shader, this.uniforms);
    depth.customProgramCacheKey = () => 'crowd-swing-depth';
    depth.name = 'crowd:depth';
    this.depthMaterial = depth;

    // paths
    const paths = sidewalks(o.streets, o.half);
    const total = paths.reduce((a, p) => a + p.length, 0);
    this.pStart = new Int32Array(paths.length);
    this.pCount = new Int32Array(paths.length);
    this.pLen = new Float32Array(paths.length);
    this.pCum = new Float64Array(paths.length);
    this.px = new Float32Array(total);
    this.py = new Float32Array(total);
    this.cum = new Float32Array(total);
    this.sdx = new Float32Array(total);
    this.sdy = new Float32Array(total);
    this.segLen = new Float32Array(total);
    let k = 0, acc = 0;
    // per cell: the extent of the sidewalk polylines inside it [minX, maxX, minY, maxY, minZ, maxZ], so the cell
    // bounds hug the paths agents can stand on (a camera standing off-path in the same cell can cull them)
    const extents = new Map<number, number[]>();
    const grow = (x: number, y: number) => {
      const key = this.key(x, y), z = this.ground(x, y);
      const e = extents.get(key);
      if (!e) { extents.set(key, [x, x, y, y, z, z]); return; }
      if (x < e[0]) e[0] = x; if (x > e[1]) e[1] = x;
      if (y < e[2]) e[2] = y; if (y > e[3]) e[3] = y;
      if (z < e[4]) e[4] = z; if (z > e[5]) e[5] = z;
    };
    paths.forEach((p, pi) => {
      this.pStart[pi] = k;
      this.pCount[pi] = p.length;
      let c = 0;
      for (let i = 0; i < p.length; i++, k++) {
        this.px[k] = p[i][0];
        this.py[k] = p[i][1];
        this.cum[k] = c;
        if (i < p.length - 1) {
          const dx = p[i + 1][0] - p[i][0], dy = p[i + 1][1] - p[i][1], l = Math.hypot(dx, dy);
          this.sdx[k] = dx / l;
          this.sdy[k] = dy / l;
          this.segLen[k] = l;
          // every cell the segment passes through (4 m steps) gets a bucket up front
          for (let d = 0; d <= l; d += 2) grow(p[i][0] + (dx / l) * d, p[i][1] + (dy / l) * d);
          c += l;
        }
      }
      grow(p[p.length - 1][0], p[p.length - 1][1]);
      this.pLen[pi] = c;
      acc += c;
      this.pCum[pi] = acc;
    });
    for (const [key, e] of extents) this.addCell(key, 8, e);

    addEventListener('cmusim:quality', this.onQuality);
    addEventListener('cmusim:warmup', this.onWarmup);
    dispatchEvent(new Event('cmusim:quality-request'));
  }

  private readonly onQuality = (e: Event) => {
    const q = (e as CustomEvent<{ quality?: string }>).detail?.quality;
    if (q) this.quality = q;
  };

  /** loader warm-up (src/main.ts): show both LODs and let LOD0 cast, so every program compiles up front */
  private readonly onWarmup = (e: Event) => {
    const phase = (e as CustomEvent<{ phase?: string }>).detail?.phase;
    if (phase === 'begin') {
      for (const c of this.cells) {
        if (!c.count) continue;
        c.lod0.visible = c.lod1.visible = true;
        c.lod0.castShadow = true;
      }
    } else this.updateVisibility();
  };

  get agents() { return this.n; }
  get paths() { return this.pLen.length; }

  private key(x: number, y: number) {
    return (Math.floor(x / CELL) + 2048) * 4096 + (Math.floor(y / CELL) + 2048);
  }

  /** `ext` = sidewalk extent inside the cell (see the constructor); without it the whole square is used */
  private addCell(key: number, cap: number, ext?: number[]): Cell {
    const cx = Math.floor(key / 4096) - 2048, cy = (key % 4096) - 2048;
    let zMin = Infinity, zMax = -Infinity;
    let x0 = cx * CELL - MARGIN, x1 = (cx + 1) * CELL + MARGIN, y0 = cy * CELL - MARGIN, y1 = (cy + 1) * CELL + MARGIN;
    if (ext) {
      x0 = Math.max(x0, ext[0] - PATH_MARGIN); x1 = Math.min(x1, ext[1] + PATH_MARGIN);
      y0 = Math.max(y0, ext[2] - PATH_MARGIN); y1 = Math.min(y1, ext[3] + PATH_MARGIN);
      zMin = ext[4] - 0.5; zMax = ext[5] + 0.5;
    } else {
      // vertical extent of the cell: sample the ground on a 9×9 grid
      for (let i = 0; i <= 8; i++) {
        for (let j = 0; j <= 8; j++) {
          const h = this.ground(cx * CELL + (i / 8) * CELL, cy * CELL + (j / 8) * CELL);
          zMin = Math.min(zMin, h);
          zMax = Math.max(zMax, h);
        }
      }
      zMin -= MARGIN; zMax += MARGIN;
    }
    const cell: Cell = {
      index: this.cells.length, cx, cy, cap: 0, count: 0, agents: new Int32Array(0),
      mat: null!, col: null!, walk: null!, lod0: null!, lod1: null!, zMin, zMax,
      dLo: Infinity, dHi: -1, mLo: Infinity, mHi: -1,
      rMat: { start: 0, count: 0 }, rCol: { start: 0, count: 0 }, rWalk: { start: 0, count: 0 },
    };
    const mk = (geo: THREE.BufferGeometry, lod: number) => {
      const g = new THREE.BufferGeometry();
      for (const name of Object.keys(geo.attributes)) g.setAttribute(name, geo.getAttribute(name));
      g.boundingBox = geo.boundingBox;
      g.boundingSphere = geo.boundingSphere;
      const m = new THREE.InstancedMesh(g, this.material, 1);
      m.name = `crowd:${cx},${cy}:lod${lod}`;
      m.frustumCulled = true;
      m.matrixAutoUpdate = false;
      m.receiveShadow = true;
      m.castShadow = false;
      m.visible = false;
      m.count = 0;
      m.boundingBox = new THREE.Box3(
        new THREE.Vector3(x0, zMin, -y1),
        new THREE.Vector3(x1, zMax + BODY, -y0),
      );
      m.boundingSphere = m.boundingBox.getBoundingSphere(new THREE.Sphere());
      // cull by the (tighter) cell box first — a 64 m cell's sphere reaches 45 m into the sky — then by whatever
      // the prototype does (a shadow policy may patch it), looked up at call time
      m.intersectsFrustum = function (this: THREE.InstancedMesh, f: THREE.Frustum) {
        return f.intersectsBox(this.boundingBox!) && THREE.InstancedMesh.prototype.intersectsFrustum.call(this, f);
      };
      if (lod === 0) {
        m.customDepthMaterial = this.depthMaterial;
        m.userData.shadowCascade = 'near';
        m.userData.shadowMaxDist = SHADOW_MAX[this.quality] ?? SHADOW_MAX.high;
      }
      m.userData.dynamic = true;
      return m;
    };
    cell.lod0 = mk(this.geo0, 0);
    cell.lod1 = mk(this.geo1, 1);
    this.resize(cell, cap);
    this.group.add(cell.lod0, cell.lod1);
    this.cells.push(cell);
    this.cellByKey.set(key, cell);
    return cell;
  }

  /** (re)allocate a cell's buffers for `cap` instances, keeping its current contents */
  private resize(c: Cell, cap: number) {
    const mat = new Float32Array(cap * 16), col = new Float32Array(cap * 3), walk = new Float32Array(cap * 2), agents = new Int32Array(cap);
    if (c.cap) {
      mat.set(c.mat.array.subarray(0, c.count * 16));
      col.set(c.col.array.subarray(0, c.count * 3));
      walk.set(c.walk.array.subarray(0, c.count * 2));
      agents.set(c.agents.subarray(0, c.count));
    }
    c.cap = cap;
    c.agents = agents;
    c.mat = new THREE.InstancedBufferAttribute(mat, 16).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    c.col = new THREE.InstancedBufferAttribute(col, 3).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    c.walk = new THREE.InstancedBufferAttribute(walk, 2).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    for (const m of [c.lod0, c.lod1]) {
      m.instanceMatrix = c.mat;
      m.instanceColor = c.col;
      m.geometry.setAttribute('aWalk', c.walk);
    }
  }

  /**
   * (Re)spawn `n` agents, deterministically from `seed`: a path picked by length, a position along it, a
   * direction, a walking speed (1.1-1.7 m/s), a stride phase and a shirt tint.
   */
  spawn(n: number, seed = 1) {
    const rand = mulberry32(seed >>> 0);
    if (n > this.path.length) {
      this.path = new Int32Array(n); this.seg = new Int32Array(n); this.s = new Float32Array(n);
      this.dir = new Float32Array(n); this.speed = new Float32Array(n); this.last = new Float64Array(n);
      this.x = new Float32Array(n); this.y = new Float32Array(n); this.z = new Float32Array(n);
      this.colour = new Float32Array(n * 3); this.walk = new Float32Array(n * 2);
      this.cell = new Int32Array(n); this.slot = new Int32Array(n);
    }
    for (const c of this.cells) { c.count = 0; c.lod0.count = c.lod1.count = 0; c.lod0.visible = c.lod1.visible = false; }
    this.n = this.pLen.length ? n : 0;
    this.time = 0;
    this.step = 0;
    this.uniforms.uCrowdTime.value = 0;
    const tint = new THREE.Color();
    const total = this.pCum.length ? this.pCum[this.pCum.length - 1] : 0;
    const want = new Map<Cell, number>();
    for (let i = 0; i < this.n; i++) {
      // weighted path pick (binary search in the length prefix sum)
      const pick = rand() * total;
      let lo = 0, hi = this.pCum.length - 1;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (this.pCum[mid] < pick) lo = mid + 1; else hi = mid; }
      this.path[i] = lo;
      this.s[i] = rand() * this.pLen[lo];
      this.seg[i] = 0;
      this.dir[i] = rand() < 0.5 ? 1 : -1;
      this.speed[i] = 1.1 + rand() * 0.6;
      this.last[i] = 0;
      this.walk[i * 2] = rand() * Math.PI * 2;
      this.walk[i * 2 + 1] = this.speed[i] * STRIDE_FREQ;
      tint.setHSL(rand(), 0.35 + rand() * 0.3, 0.42 + rand() * 0.4);
      this.colour[i * 3] = tint.r; this.colour[i * 3 + 1] = tint.g; this.colour[i * 3 + 2] = tint.b;
      this.advance(i, 0);
      const c = this.cellAt(this.x[i], this.y[i]);
      want.set(c, (want.get(c) ?? 0) + 1);
    }
    // size every bucket with slack (agents drift between cells), then place
    for (const [c, k] of want) if (c.cap < k + 4) this.resize(c, Math.ceil(k * 1.5) + 8);
    for (let i = 0; i < this.n; i++) this.insert(i, this.cellAt(this.x[i], this.y[i]));
    this.updateVisibility();
    this.flush();
  }

  private cellAt(x: number, y: number): Cell {
    const key = this.key(x, y);
    const c = this.cellByKey.get(key);
    if (c) return c;
    // a path corner the 4 m sampling missed: add the bucket late and tell listeners (C4)
    const added = this.addCell(key, 8);
    dispatchEvent(new Event('cmusim:scene-changed'));
    return added;
  }

  /** move agent i along its path by its speed × dt (bouncing at the ends) and recompute x, y, z */
  private advance(i: number, dt: number) {
    const p = this.path[i], base = this.pStart[p], nseg = this.pCount[p] - 1, len = this.pLen[p];
    let s = this.s[i] + this.dir[i] * this.speed[i] * dt;
    if (s < 0) { s = Math.min(-s, len); this.dir[i] = 1; }
    if (s > len) { s = Math.max(2 * len - s, 0); this.dir[i] = -1; }
    this.s[i] = s;
    let g = this.seg[i];
    while (g > 0 && this.cum[base + g] > s) g--;
    while (g < nseg - 1 && this.cum[base + g + 1] < s) g++;
    this.seg[i] = g;
    const k = base + g;
    const t = Math.min(Math.max(s - this.cum[k], 0), this.segLen[k]);
    const x = this.px[k] + this.sdx[k] * t, y = this.py[k] + this.sdy[k] * t;
    this.x[i] = x;
    this.y[i] = y;
    this.z[i] = this.ground(x, y);
  }

  /** write agent i's instance matrix (yaw along the walking direction, then translate) */
  private writeMatrix(i: number) {
    const c = this.cells[this.cell[i]], k = this.slot[i];
    const seg = this.pStart[this.path[i]] + this.seg[i], d = this.dir[i];
    const cs = this.sdx[seg] * d, sn = this.sdy[seg] * d; // facing +X rotated by the heading about +Y
    const m = c.mat.array as Float32Array, o = k * 16;
    m[o] = cs; m[o + 1] = 0; m[o + 2] = -sn; m[o + 3] = 0;
    m[o + 4] = 0; m[o + 5] = 1; m[o + 6] = 0; m[o + 7] = 0;
    m[o + 8] = sn; m[o + 9] = 0; m[o + 10] = cs; m[o + 11] = 0;
    m[o + 12] = this.x[i]; m[o + 13] = this.z[i]; m[o + 14] = -this.y[i]; m[o + 15] = 1;
    if (k < c.dLo) c.dLo = k;
    if (k > c.dHi) c.dHi = k;
  }

  private insert(i: number, c: Cell) {
    if (c.count >= c.cap) this.resize(c, c.cap * 2);
    const k = c.count++;
    c.agents[k] = i;
    this.cell[i] = c.index;
    this.slot[i] = k;
    const col = c.col.array as Float32Array, walk = c.walk.array as Float32Array;
    col[k * 3] = this.colour[i * 3]; col[k * 3 + 1] = this.colour[i * 3 + 1]; col[k * 3 + 2] = this.colour[i * 3 + 2];
    walk[k * 2] = this.walk[i * 2]; walk[k * 2 + 1] = this.walk[i * 2 + 1];
    if (k < c.mLo) c.mLo = k;
    if (k > c.mHi) c.mHi = k;
    c.lod0.count = c.lod1.count = c.count;
    this.writeMatrix(i);
  }

  /** swap-remove agent i from its cell: the cell's last agent takes its slot */
  private remove(i: number) {
    const c = this.cells[this.cell[i]], k = this.slot[i], last = --c.count;
    if (k !== last) {
      const j = c.agents[last];
      c.agents[k] = j;
      this.slot[j] = k;
      (c.mat.array as Float32Array).copyWithin(k * 16, last * 16, last * 16 + 16);
      (c.col.array as Float32Array).copyWithin(k * 3, last * 3, last * 3 + 3);
      (c.walk.array as Float32Array).copyWithin(k * 2, last * 2, last * 2 + 2);
      if (k < c.dLo) c.dLo = k;
      if (k > c.dHi) c.dHi = k;
      if (k < c.mLo) c.mLo = k;
      if (k > c.mHi) c.mHi = k;
    }
    c.lod0.count = c.lod1.count = c.count;
  }

  /** distance (m, plan view) from the camera to a cell's square */
  private cellDist(c: Cell, camX: number, camY: number) {
    const x0 = c.cx * CELL, y0 = c.cy * CELL;
    const dx = Math.max(x0 - camX, 0, camX - x0 - CELL), dy = Math.max(y0 - camY, 0, camY - y0 - CELL);
    return Math.sqrt(dx * dx + dy * dy);
  }

  private updateVisibility() {
    const camX = this.camera.position.x, camY = -this.camera.position.z;
    const maxShadow = SHADOW_MAX[this.quality] ?? SHADOW_MAX.high;
    for (const c of this.cells) {
      const any = c.count > 0, d = this.cellDist(c, camX, camY), near = d < LOD0_DIST;
      c.lod0.visible = any && near;
      c.lod1.visible = any && !near;
      c.lod0.castShadow = near && d < maxShadow;
      c.lod0.userData.shadowMaxDist = maxShadow;
    }
  }

  /** One simulation step (call once per frame; deterministic for a given sequence of dt and camera poses). */
  update(dt: number) {
    if (!this.n) return;
    const t0 = performance.now();
    dt = Math.min(Math.max(dt, 0), 0.1);
    this.time += dt;
    this.step++;
    this.uniforms.uCrowdTime.value = this.time;
    const camX = this.camera.position.x, camY = -this.camera.position.z;
    const maxShadow = SHADOW_MAX[this.quality] ?? SHADOW_MAX.high;
    let ticked = 0;
    for (let ci = 0; ci < this.cells.length; ci++) {
      const c = this.cells[ci];
      const d = this.cellDist(c, camX, camY), near = d < LOD0_DIST, any = c.count > 0;
      c.lod0.visible = any && near;
      c.lod1.visible = any && !near;
      c.lod0.castShadow = near && d < maxShadow;
      c.lod0.userData.shadowMaxDist = maxShadow;
      if (!any) continue;
      const mask = d < NEAR ? 0 : d < MID ? 3 : 15;
      // backwards: a swap-remove only moves an already-visited agent into the current slot
      for (let k = c.count - 1; k >= 0; k--) {
        const i = c.agents[k];
        if (((this.step + i) & mask) !== 0) continue;
        this.advance(i, this.time - this.last[i]);
        this.last[i] = this.time;
        ticked++;
        const key = (Math.floor(this.x[i] / CELL) + 2048) * 4096 + (Math.floor(this.y[i] / CELL) + 2048);
        const home = (c.cx + 2048) * 4096 + (c.cy + 2048);
        if (key !== home) {
          this.remove(i);
          this.insert(i, this.cellAt(this.x[i], this.y[i]));
        } else this.writeMatrix(i);
      }
    }
    this.ticked = ticked;
    this.flush();
    this.lastMs = performance.now() - t0;
    this.ms[this.step % this.ms.length] = this.lastMs;
  }

  /** mark the dirty slot ranges of every touched cell for upload (merged with any not-yet-uploaded range) */
  private flush() {
    let floats = 0;
    for (const c of this.cells) {
      if (c.dHi >= 0) { floats += mark(c.mat, c.rMat, c.dLo, c.dHi); c.dLo = Infinity; c.dHi = -1; }
      if (c.mHi >= 0) { floats += mark(c.col, c.rCol, c.mLo, c.mHi) + mark(c.walk, c.rWalk, c.mLo, c.mHi); c.mLo = Infinity; c.mHi = -1; }
    }
    this.uploaded = floats;
  }

  /** agent positions [x0, y0, x1, y1, …] in the local frame (east, north) */
  positions(): Float32Array {
    const out = new Float32Array(this.n * 2);
    for (let i = 0; i < this.n; i++) { out[i * 2] = this.x[i]; out[i * 2 + 1] = this.y[i]; }
    return out;
  }

  stats() {
    let nonEmpty = 0, lod0 = 0, lod1 = 0, casting = 0, maxPerCell = 0, inView = 0;
    const cam = this.camera;
    cam.updateMatrixWorld();
    const frustum = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    for (const c of this.cells) {
      if (c.count) nonEmpty++;
      if (c.lod0.visible) lod0++;
      if (c.lod1.visible) lod1++;
      if (c.count && frustum.intersectsBox(c.lod0.boundingBox!)) inView++;
      if (c.lod0.visible && c.lod0.castShadow) casting++;
      maxPerCell = Math.max(maxPerCell, c.count);
    }
    this.msSorted.set(this.ms);
    const filled = Math.min(this.step, this.ms.length);
    const sorted = Array.from(this.msSorted.subarray(0, filled)).sort((a, b) => a - b);
    return {
      agents: this.n, paths: this.pLen.length, cells: this.cells.length, nonEmptyCells: nonEmpty, maxPerCell,
      /** non-empty cells whose bounds intersect the camera frustum (= main-pass crowd draws) */
      nonEmptyInView: inView,
      lod0Cells: lod0, lod1Cells: lod1, castingCells: casting, quality: this.quality,
      lod0Tris: (this.geo0.getAttribute('position').count / 3), lod1Tris: (this.geo1.getAttribute('position').count / 3),
      step: this.step, tickedLastStep: this.ticked, uploadedFloatsLastStep: this.uploaded,
      lastStepMs: this.lastMs, medianStepMs: sorted.length ? sorted[sorted.length >> 1] : 0,
    };
  }

  dispose() {
    removeEventListener('cmusim:quality', this.onQuality);
    removeEventListener('cmusim:warmup', this.onWarmup);
    for (const c of this.cells) { c.lod0.geometry.dispose(); c.lod1.geometry.dispose(); c.lod0.dispose(); c.lod1.dispose(); }
    this.geo0.dispose();
    this.geo1.dispose();
    this.material.dispose();
    this.depthMaterial.dispose();
    this.group.removeFromParent();
  }
}

/** add slots lo..hi to the attribute's pending update range (one preallocated range object per attribute) */
function mark(attr: THREE.BufferAttribute, range: { start: number; count: number }, lo: number, hi: number): number {
  const size = attr.itemSize, start = lo * size, end = (hi + 1) * size;
  // three clears updateRanges after uploading; while ours is still queued, widen it instead of adding another
  if (attr.updateRanges.length === 0 || attr.updateRanges[0] !== range) {
    attr.updateRanges.length = 0;
    range.start = start;
    range.count = end - start;
    attr.updateRanges.push(range);
  } else {
    const e = Math.max(range.start + range.count, end);
    range.start = Math.min(range.start, start);
    range.count = e - range.start;
  }
  attr.needsUpdate = true;
  return end - start;
}
