import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';

/**
 * A hero's LOD2 far level, computed off the main thread (src/heroes/farWorker.ts; HeroManager falls back to
 * calling computeFar itself without Workers). The input is the shadow proxy's massing (SHADOW_<SLUG>, a few
 * hundred triangles) and the LOD1 shell's buffers (proxies.ts farInput); the output is a flat-shaded copy of the
 * massing whose triangles carry every shell attribute averaged over rays cast at them from outside
 * (area-scaled samples; the nearest shell point when a ray misses): colour, roughness / metalness, which is what
 * the facade averages to from far away (windows darken their wall; openings, RECESS, read as shaded interior).
 * Walls are sampled in BAND-high horizontal bands and cut into runs of bands that look alike, so a facade keeps
 * its floor lines (slab edges, window rows, a garage's decks) while a plain wall stays one face; the likeness
 * threshold coarsens (MERGE) until the level fits its budget (FAR_MAX_TRIS, a quarter of the shell). `cmGlass` becomes the share of lit
 * glazing: a face of only walls is 0 (uplit at night), mostly glazing keeps its role, a mix is 5 + share (lit
 * as punched windows scaled by the share; CM_ARCH_LIGHT in src/render/shaderchunks.ts).
 * Three and three-mesh-bvh only: this module is the worker's whole graph.
 */

export const FAR_MAX_TRIS = 4000;
const OUT = 2.5, IN = 3, NEAREST = 6, AREA_PER_RAY = 6, MIN_RAYS = 2, MAX_RAYS = 16;
const LIT_MIN = 0.08, LIT_ALL = 0.9;
/** a wall sample that lands deeper than RECESS behind the massing face (through an opening: a garage deck, an
 * arcade, a loggia) sees a shaded interior: its colour is scaled by RECESS_SHADE */
const RECESS = 1, RECESS_SHADE = 0.3;
/** wall band height (m); band runs merge while their colours differ by less than the threshold (per channel) */
const BAND = 1;
const MERGE = [0.025, 0.05, 0.09, 0.15, Infinity];

export interface FarAttr { name: string; itemSize: number; array: Float32Array }
export interface FarInput {
  position: Float32Array;
  index: Uint16Array | Uint32Array;
  /** every shell attribute but position and normal */
  attrs: FarAttr[];
  shadowPosition: Float32Array;
  shadowIndex: Uint16Array | Uint32Array | null;
  /** triangle budget of the result (bands merge coarser until it fits) */
  budget?: number;
}
/** `fit`: area shares of the massing whose samples hit the shell straight on, only near it, or not at all */
export interface FarOutput { position: Float32Array; normal: Float32Array; attrs: FarAttr[]; fit: { direct: number; near: number; missed: number } }

/** samples of a face or band: per-attribute sums, glazing roles, hit count */
interface Acc { sums: Float64Array[]; roles: Float64Array; hits: number }
type P3 = [number, number, number];
interface Face { pts: P3[]; n: P3; acc: Acc }
interface Wall { pts: P3[]; n: P3; bands: { y0: number; y1: number; acc: Acc }[] }

export function computeFar(input: FarInput): FarOutput {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(input.position, 3));
  geo.setIndex(new THREE.BufferAttribute(input.index, 1));
  const bvh = new MeshBVH(geo); // reorders input.index (a copy): vertex numbers stay
  const pIdx = input.index;

  const src = input.attrs, sp = input.shadowPosition, si = input.shadowIndex;
  const tris = si ? si.length / 3 : Math.floor(sp.length / 9);
  const glassAt = src.findIndex((a) => a.name === 'cmGlass');
  const colourAt = src.findIndex((a) => a.name === 'color');
  const newAcc = (): Acc => ({ sums: src.map((a) => new Float64Array(a.itemSize)), roles: new Float64Array(5), hits: 0 });

  const ray = new THREE.Ray();
  const near = { point: new THREE.Vector3(), distance: 0, faceIndex: -1 };
  const p = new THREE.Vector3(), nv = new THREE.Vector3();
  let aDirect = 0, aNear = 0, aMissed = 0;

  /** one sample at p (normal nv, wall or not) into acc, weighing `share` m² for the fit */
  const sample = (acc: Acc, wall: boolean, share: number) => {
    ray.origin.copy(p).addScaledVector(nv, OUT);
    ray.direction.copy(nv).negate();
    const hit = bvh.raycastFirst(ray, THREE.DoubleSide, 0, OUT + IN);
    let v = -1;
    if (hit?.face) { v = hit.face.a; aDirect += share; }
    else if (bvh.closestPointToPoint(p, near, 0, NEAREST) && near.faceIndex >= 0) { v = pIdx[near.faceIndex * 3]; aNear += share; }
    if (v < 0) { aMissed += share; return; }
    const shade = hit && wall && hit.distance > OUT + RECESS ? RECESS_SHADE : 1;
    src.forEach((attr, k) => {
      const m = k === colourAt ? shade : 1, w = attr.itemSize;
      for (let j = 0; j < w; j++) acc.sums[k][j] += attr.array[v * w + j] * m;
    });
    if (glassAt >= 0) acc.roles[Math.min(4, Math.max(0, Math.round(src[glassAt].array[v])))]++;
    acc.hits++;
  };
  /** `rays` R2 low-discrepancy samples over triangle abc */
  const sampleTri = (a: P3, b: P3, c: P3, rays: number, acc: Acc, wall: boolean, area: number) => {
    for (let i = 0; i < rays; i++) {
      let u = (0.5 + (i + 1) * 0.7548776662466927) % 1, w = (0.5 + (i + 1) * 0.5698402909980532) % 1;
      if (u + w > 1) { u = 1 - u; w = 1 - w; }
      p.set(a[0] + (b[0] - a[0]) * u + (c[0] - a[0]) * w, a[1] + (b[1] - a[1]) * u + (c[1] - a[1]) * w, a[2] + (b[2] - a[2]) * u + (c[2] - a[2]) * w);
      sample(acc, wall, area / rays);
    }
  };
  const rayCount = (area: number, min: number) => Math.min(MAX_RAYS, Math.max(min, Math.ceil(area / AREA_PER_RAY)));

  const faces: Face[] = [], walls: Wall[] = [];
  const pt = (i: number): P3 => [sp[i * 3], sp[i * 3 + 1], sp[i * 3 + 2]];
  for (let t = 0; t < tris; t++) {
    const pts = [0, 1, 2].map((k) => pt(si ? si[t * 3 + k] : t * 3 + k));
    const n = normalOf(pts);
    nv.set(n[0], n[1], n[2]);
    const area = polyArea(pts);
    const ys = pts.map((q) => q[1]), y0 = Math.min(...ys), y1 = Math.max(...ys);
    if (Math.abs(n[1]) >= 0.5 || y1 - y0 <= BAND * 1.5) {
      const acc = newAcc();
      sampleTri(pts[0], pts[1], pts[2], rayCount(area, MIN_RAYS), acc, Math.abs(n[1]) < 0.5, area);
      faces.push({ pts, n, acc });
      continue;
    }
    const nb = Math.ceil((y1 - y0) / BAND), h = (y1 - y0) / nb;
    const bands: Wall['bands'] = [];
    for (let j = 0; j < nb; j++) {
      const b0 = y0 + j * h, b1 = j === nb - 1 ? y1 : b0 + h;
      const poly = clipY(pts, b0, b1);
      const acc = newAcc();
      const fan = fanOf(poly), total = fan.reduce((s, f) => s + f.area, 0);
      const rays = rayCount(total, MIN_RAYS);
      for (const f of fan) if (f.area > 1e-6) sampleTri(f.a, f.b, f.c, Math.max(1, Math.round((rays * f.area) / total)), acc, true, f.area);
      bands.push({ y0: b0, y1: b1, acc });
    }
    walls.push({ pts, n, bands });
  }

  // emit: faces as they are, walls as runs of alike bands; the threshold coarsens until the budget holds
  const budget = Math.max(tris, input.budget ?? FAR_MAX_TRIS);
  let out: { pos: number[]; nrm: number[]; acc: Acc[] } | null = null;
  for (const thr of MERGE) {
    const pos: number[] = [], nrm: number[] = [], accs: Acc[] = [];
    const tri = (a: P3, b: P3, c: P3, n: P3, acc: Acc) => { pos.push(...a, ...b, ...c); for (let k = 0; k < 3; k++) nrm.push(...n); accs.push(acc); };
    for (const f of faces) tri(f.pts[0], f.pts[1], f.pts[2], f.n, f.acc);
    for (const w of walls) {
      let run = { y0: w.bands[0].y0, y1: w.bands[0].y1, acc: cloneAcc(w.bands[0].acc) };
      const flush = () => { for (const f of fanOf(clipY(w.pts, run.y0, run.y1))) if (f.area > 1e-6) tri(f.a, f.b, f.c, w.n, run.acc); };
      for (let j = 1; j < w.bands.length; j++) {
        const b = w.bands[j];
        if (alike(run.acc, b.acc, thr, colourAt, glassAt)) { run.y1 = b.y1; addAcc(run.acc, b.acc); }
        else { flush(); run = { y0: b.y0, y1: b.y1, acc: cloneAcc(b.acc) }; }
      }
      flush();
    }
    out = { pos, nrm, acc: accs };
    if (accs.length <= budget) break;
  }
  const { pos, nrm, acc } = out!;
  const n = acc.length;
  const attrs = src.map((s, k) => {
    const w = s.itemSize, dst = new Float32Array(n * 3 * w);
    for (let t = 0; t < n; t++) {
      const a = acc[t];
      for (let j = 0; j < w; j++) {
        const val = k === glassAt ? (a.hits ? glassShare(a.roles, a.hits) : 0) : a.hits ? a.sums[k][j] / a.hits : missed(s.name, j);
        for (let q = 0; q < 3; q++) dst[(t * 3 + q) * w + j] = val;
      }
    }
    return { name: s.name, itemSize: w, array: dst };
  });
  const total = aDirect + aNear + aMissed || 1;
  return {
    position: Float32Array.from(pos), normal: Float32Array.from(nrm), attrs,
    fit: { direct: aDirect / total, near: aNear / total, missed: aMissed / total },
  };
}

function cloneAcc(a: Acc): Acc { return { sums: a.sums.map((s) => s.slice()), roles: a.roles.slice(), hits: a.hits }; }
function addAcc(a: Acc, b: Acc) {
  a.sums.forEach((s, k) => { for (let j = 0; j < s.length; j++) s[j] += b.sums[k][j]; });
  for (let j = 0; j < 5; j++) a.roles[j] += b.roles[j];
  a.hits += b.hits;
}
/** two band runs look alike: mean colours within thr per channel and lit-glazing shares within 0.3 (no samples: alike) */
function alike(a: Acc, b: Acc, thr: number, colourAt: number, glassAt: number) {
  if (!a.hits || !b.hits || thr === Infinity) return true;
  if (colourAt >= 0) {
    const ca = a.sums[colourAt], cb = b.sums[colourAt];
    for (let j = 0; j < 3; j++) if (Math.abs(ca[j] / a.hits - cb[j] / b.hits) > thr) return false;
  }
  if (glassAt >= 0) {
    const la = (a.roles[1] + a.roles[2] + a.roles[3]) / a.hits, lb = (b.roles[1] + b.roles[2] + b.roles[3]) / b.hits;
    if (Math.abs(la - lb) > 0.3) return false;
  }
  return true;
}

function normalOf(pts: P3[]): P3 {
  const [a, b, c] = pts;
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
  const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
  const l = Math.hypot(x, y, z);
  return l > 1e-12 ? [x / l, y / l, z / l] : [0, 1, 0];
}
function polyArea(pts: P3[]) { return fanOf(pts).reduce((s, f) => s + f.area, 0); }
/** fan triangulation of a convex polygon, with areas */
function fanOf(poly: P3[]) {
  const out: { a: P3; b: P3; c: P3; area: number }[] = [];
  for (let i = 1; i + 1 < poly.length; i++) {
    const a = poly[0], b = poly[i], c = poly[i + 1];
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    out.push({ a, b, c, area: Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2 });
  }
  return out;
}
/** a convex polygon clipped to y0 <= y <= y1 (Sutherland-Hodgman, two planes) */
function clipY(poly: P3[], y0: number, y1: number): P3[] {
  const clip = (pts: P3[], keep: (y: number) => boolean, at: number): P3[] => {
    const out: P3[] = [];
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      const ka = keep(a[1]), kb = keep(b[1]);
      if (ka) out.push(a);
      if (ka !== kb) {
        const t = (at - a[1]) / (b[1] - a[1]);
        out.push([a[0] + (b[0] - a[0]) * t, at, a[2] + (b[2] - a[2]) * t]);
      }
    }
    return out;
  };
  return clip(clip(poly, (y) => y >= y0, y0), (y) => y <= y1, y1);
}

/** a face with no shell near it: mid grey, rough */
function missed(name: string, j: number) {
  if (name === 'color') return 0.35;
  if (name === 'cmRM') return j === 0 ? 0.9 : 0;
  return 0;
}

/** cmGlass of a far face from its samples' roles (0 wall, 1 punched, 2 open, 3 atrium, 4 unlit glass) */
function glassShare(roles: Float64Array, hits: number) {
  const lit = roles[1] + roles[2] + roles[3];
  const share = lit / hits;
  if (share < LIT_MIN) return 0;
  if (share >= LIT_ALL) return roles[3] >= roles[1] && roles[3] >= roles[2] ? 3 : roles[2] > roles[1] ? 2 : 1;
  return 5 + share;
}
