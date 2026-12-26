import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Surface } from '../data';
import { foliageDepthMaterial, foliageMaterial } from './foliage';
import { skipNearVegetation } from './impostors';
import type { Season } from './season';
import { bbox, hashN, hashStr, inRings, rng, type Ground } from './util';

/**
 * Deterministic instanced scatter of shrubs, grasses, perennials, groundcover and flowers inside
 * planting / mulch / flower_bed / groundcover / meadow / rain_garden surfaces. Species mix and density come from
 * the surface (`mix`, `density`, `seed`) or per-type defaults. Instances are bucketed per species x
 * 64 m grid cell (one InstancedMesh each, tight bounds, frustum + distance culled), sorted by a
 * per-instance hash so a quality preset thins a bucket by lowering `count` (no rebuild).
 * Seasonal leaf / bloom colours are baked into each species' vertex colours, so a plant in leaf
 * is ONE draw (leaf + blooms merged) with a no-discard material; per-instance colour is a tint.
 *
 * Budget (PLANT_QUALITY): every bucket also has a `lite` geometry (fewer lumps / blades / bloom
 * heads, roughly half the triangles, same footprint) that low draws everywhere and medium beyond
 * `lite` metres; swapping it is a property assignment (same material, so no new program). Past
 * `merge` metres a whole cell (all species) draws as ONE instanced mesh of a single 40-tri mound per
 * plant, scaled and tinted like the species (blooms tint it), two with small-only plants split off:
 * 'merged cells'. Buckets of only small plants (flowers, perennials, ferns, groundcover) have their own,
 * shorter view distance, and low / medium give little or no extra view distance to a camera high
 * above the beds.
 * Beyond `thin` metres a bed thins smoothly by plant (src/landscape/foliage.ts LS_FAR): a growing share of the plants
 * shrinks away while the rest grow to keep the bed covered, and all shrink to nothing at the view distance, so neither
 * thinning nor the edge of the view pops. Each bucket's `count` follows its nearest plant, so dropped ones cost nothing.
 *
 * low draws no scattered plants at all (`enabled: false`; hedges, walls and lawns are other modules), and
 * below ultra the whole scatter is skipped while flying (src/landscape/impostors.ts skipNearVegetation):
 * no draws, no shadow casters and no per-bucket work.
 */

type Winter = 'keep' | 'gone' | 'straw' | 'twigs';
interface PlantDef {
  size: [number, number];
  green: string;
  autumn?: string;
  winter: Winter;
  bloom?: { colour: string; from: number; to: number; dried?: string };
  /** `lite`: the cheap variant drawn at low / medium (fewer lumps, blades and bloom heads; same footprint) */
  build: (rand: () => number, lite?: boolean) => { leaf: THREE.BufferGeometry; bloom?: THREE.BufferGeometry };
  /**
   * shape family: while not in bloom the species is drawn with the family's unit geometry scaled
   * by (xz, y) per instance (exactly its own mound / blade fan up to the random lumps), so several
   * species share one InstancedMesh per grid cell, coloured per instance
   */
  family?: { name: keyof typeof FAMILIES; xz: number; y: number };
}

// ---------------------------------------------------------------------------- geometry helpers
function colourise(g: THREE.BufferGeometry, fn: (x: number, y: number, z: number) => number) {
  const p = g.getAttribute('position');
  const col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = fn(p.getX(i), p.getY(i), p.getZ(i));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}
function clean(g: THREE.BufferGeometry) {
  for (const k of Object.keys(g.attributes)) if (k !== 'position') g.deleteAttribute(k);
  return g;
}
function lump(rand: () => number, r: number, sy: number, x = 0, y = 0, z = 0, detail = 1) {
  // a detail-0 icosahedron's faces sit well inside its circumsphere: grow it to keep the silhouette
  const g = mergeVertices(clean(new THREE.IcosahedronGeometry(detail ? 1 : 1.12, detail)), 1e-4);
  const p = g.getAttribute('position');
  const ph = rand() * 9;
  for (let i = 0; i < p.count; i++) {
    const vx = p.getX(i), vy = p.getY(i), vz = p.getZ(i);
    const n = 1 + 0.14 * Math.sin(vx * 4 + ph) * Math.sin(vz * 3.7 + ph) + 0.08 * Math.sin(vy * 6 + ph);
    p.setXYZ(i, x + vx * r * n, y + Math.max(vy, -0.6) * r * sy * n, z + vz * r * n);
  }
  return g;
}
/** main lump (icosa detail `main`: 80 / 20 tris) + `lumps` detail-0 side lumps (20 tris each) */
function mound(rand: () => number, r: number, h: number, lumps: number, main = 1) {
  const parts = [lump(rand, r * 0.75, h / r * 0.9, 0, h * 0.5, 0, main)];
  for (let k = 0; k < lumps; k++) {
    const a = rand() * Math.PI * 2, d = r * (0.3 + rand() * 0.3);
    parts.push(lump(rand, r * (0.45 + rand() * 0.2), h / r * 0.9, Math.cos(a) * d, h * (0.35 + rand() * 0.25), Math.sin(a) * d, 0));
  }
  const g = mergeGeometries(parts, false)!;
  colourise(g, (_x, y) => 0.55 + 0.5 * Math.min(Math.max(y / h, 0), 1));
  g.computeVertexNormals();
  return g;
}
/** fan of tapered blades (grasses, stems) */
function blades(rand: () => number, n: number, h: number, spread: number, width: number, droop = 0.25) {
  const pos: number[] = [], col: number[] = [];
  for (let k = 0; k < n; k++) {
    const a = rand() * Math.PI * 2;
    const lean = spread * (0.3 + rand() * 0.7);
    const hh = h * (0.65 + rand() * 0.35);
    const bx = Math.cos(a), bz = Math.sin(a);
    const px = -bz * width / 2, pz = bx * width / 2;
    const mid = [bx * lean * 0.45, hh * 0.6, bz * lean * 0.45];
    const tip = [bx * lean, hh * (1 - droop * rand()), bz * lean];
    const r0 = [px, 0, pz], l0 = [-px, 0, -pz];
    const r1 = [mid[0] + px * 0.6, mid[1], mid[2] + pz * 0.6], l1 = [mid[0] - px * 0.6, mid[1], mid[2] - pz * 0.6];
    for (const [v, c] of [[l0, 0.45], [r0, 0.45], [r1, 0.8], [l0, 0.45], [r1, 0.8], [l1, 0.8], [l1, 0.8], [r1, 0.8], [tip, 1.1]] as [number[], number][]) {
      pos.push(v[0], v[1], v[2]);
      col.push(c, c, c);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.computeVertexNormals();
  // blades lit like the canopy above them, not edge-on
  const nrm = g.getAttribute('normal');
  for (let i = 0; i < nrm.count; i++) nrm.setXYZ(i, nrm.getX(i) * 0.4, 0.9, nrm.getZ(i) * 0.4);
  return g;
}
/** rosette of broad leaves (hosta, fern fronds) */
function rosette(rand: () => number, n: number, len: number, w: number, h: number) {
  const pos: number[] = [], col: number[] = [];
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2 + rand() * 0.5;
    const ca = Math.cos(a), sa = Math.sin(a);
    const L = len * (0.7 + rand() * 0.4);
    const P = (t: number, s: number) => {
      const r = t * L, y = h * Math.sin(t * Math.PI * 0.85) + 0.02;
      return [ca * r - sa * s, y, sa * r + ca * s];
    };
    const pts = [P(0, 0), P(0.35, w / 2), P(0.7, w * 0.4), P(1, 0), P(0.7, -w * 0.4), P(0.35, -w / 2)];
    const tris = [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]];
    for (const t of tris) for (const i of t) { pos.push(...pts[i]); const c = i === 0 ? 0.5 : 0.95; col.push(c, c, c); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.computeVertexNormals();
  const nrm = g.getAttribute('normal');
  for (let i = 0; i < nrm.count; i++) nrm.setXYZ(i, nrm.getX(i) * 0.5, Math.abs(nrm.getY(i)) + 0.5, nrm.getZ(i) * 0.5);
  return g;
}
/** bloom heads: icosahedra (20 tris each at detail 0), or octahedra (8 tris) when `lite` */
function heads(rand: () => number, n: number, r: number, spread: number, y0: number, y1: number, detail = 0, lite = false) {
  const parts: THREE.BufferGeometry[] = [];
  for (let k = 0; k < n; k++) {
    const a = rand() * Math.PI * 2, d = spread * Math.sqrt(rand());
    const rr = r * (0.7 + rand() * 0.5);
    const g = clean(lite ? new THREE.OctahedronGeometry(rr * 1.15, 0) : new THREE.IcosahedronGeometry(rr, detail));
    g.translate(Math.cos(a) * d, y0 + rand() * (y1 - y0), Math.sin(a) * d);
    parts.push(g);
  }
  const g = mergeGeometries(parts, false)!;
  colourise(g, (_x, y) => 0.85 + 0.25 * Math.min(y / Math.max(y1, 0.01), 1));
  g.computeVertexNormals();
  return g;
}
const flowers = (colour: string, from = 140, to = 265): PlantDef => ({
  size: [0.35, 0.6], green: '#4f8236', winter: 'gone', bloom: { colour, from, to },
  build: (r, lite) => lite
    ? { leaf: merge2(blades(r, 5, 0.45, 0.25, 0.07, 0.1), mound(r, 0.22, 0.18, 0, 0)), bloom: heads(r, 7, 0.05, 0.22, 0.35, 0.5, 0, true) }
    : { leaf: merge2(blades(r, 9, 0.45, 0.25, 0.05, 0.1), mound(r, 0.22, 0.18, 2, 0)), bloom: heads(r, 7, 0.05, 0.22, 0.35, 0.5) },
});
function merge2(a: THREE.BufferGeometry, b: THREE.BufferGeometry) {
  const A = a.index ? a.toNonIndexed() : a, B = b.index ? b.toNonIndexed() : b;
  for (const g of [A, B]) if (g.getAttribute('normal')) g.deleteAttribute('normal');
  const m = mergeGeometries([A, B], false)!;
  m.computeVertexNormals();
  return m;
}

/** unit shapes shared by a family (mound(r, h) == mound(1, 1) scaled (r, h, r)); `lite` is the low / medium variant */
const FAMILIES = {
  /** low mounds, never cast: 60 tris (lite: one side lump, 40) */
  'low-mound': (r: () => number, lite = false) => mound(r, 1, 1, lite ? 1 : 2, 0),
  /** shrub mounds (cast): 120 tris (lite: the low-mound shape, 60) */
  mound: (r: () => number, lite = false) => mound(r, 1, 1, 2, lite ? 0 : 1),
  /** blade fans (grasses): 54 tris (lite: half the blades, wider, 27) */
  blades: (r: () => number, lite = false) => (lite ? blades(r, 9, 1, 0.6, 0.095) : blades(r, 18, 1, 0.6, 0.065)),
};

export const PLANTS: Record<string, PlantDef> = {
  boxwood: { size: [0.55, 0.95], green: '#4b7b37', winter: 'keep', build: (r, l) => ({ leaf: mound(r, 0.5, 0.55, 1, l ? 0 : 1) }), family: { name: 'low-mound', xz: 0.5, y: 0.55 } },
  yew: { size: [0.8, 1.3], green: '#365c2d', winter: 'keep', build: (r, l) => ({ leaf: mound(r, 0.6, 0.75, 2, l ? 0 : 1) }), family: { name: 'mound', xz: 0.6, y: 0.75 } },
  juniper: { size: [0.8, 1.4], green: '#4b6c4c', winter: 'keep', build: (r, l) => ({ leaf: mound(r, 0.75, 0.35, 2, l ? 0 : 1) }), family: { name: 'low-mound', xz: 0.75, y: 0.35 } },
  shrub: { size: [0.8, 1.4], green: '#4d7a33', autumn: '#a8502a', winter: 'twigs', build: (r, l) => ({ leaf: mound(r, 0.6, 0.95, 2, l ? 0 : 1) }), family: { name: 'mound', xz: 0.6, y: 0.95 } },
  azalea: { size: [0.6, 1.0], green: '#3b6230', winter: 'keep', bloom: { colour: '#e2508c', from: 118, to: 140 }, build: (r, l) => ({ leaf: mound(r, 0.5, 0.6, l ? 1 : 2, l ? 0 : 1), bloom: heads(r, 14, 0.07, 0.45, 0.35, 0.62, 0, l) }), family: { name: 'low-mound', xz: 0.5, y: 0.6 } },
  hydrangea: { size: [0.8, 1.2], green: '#4d7e38', autumn: '#7a7a3a', winter: 'twigs', bloom: { colour: '#e9eef8', from: 168, to: 262, dried: '#b89a6a' }, build: (r, l) => ({ leaf: mound(r, 0.55, 0.85, l ? 1 : 2, l ? 0 : 1), bloom: heads(r, 11, 0.1, 0.42, 0.62, 0.95, 0, l) }) },
  rose: { size: [0.6, 1.0], green: '#3f6a2f', winter: 'twigs', bloom: { colour: '#c4203a', from: 150, to: 285 }, build: (r, l) => ({ leaf: mound(r, 0.45, 0.7, l ? 1 : 2, l ? 0 : 1), bloom: heads(r, 10, 0.05, 0.4, 0.4, 0.75, 0, l) }) },
  grass: { size: [0.6, 1.0], green: '#7d9c4a', autumn: '#c7a862', winter: 'straw', build: (r, l) => ({ leaf: l ? blades(r, 8, 0.75, 0.45, 0.075) : blades(r, 16, 0.75, 0.45, 0.05) }), family: { name: 'blades', xz: 0.75, y: 0.75 } },
  tall_grass: { size: [0.9, 1.5], green: '#83a050', autumn: '#c9ab6a', winter: 'straw', build: (r, l) => ({ leaf: l ? blades(r, 10, 1.3, 0.55, 0.09) : blades(r, 20, 1.3, 0.55, 0.06) }), family: { name: 'blades', xz: 0.92, y: 1.3 } },
  perennial: { size: [0.6, 1.0], green: '#4f8a3a', autumn: '#8a7a3a', winter: 'gone', build: (r, l) => ({ leaf: rosette(r, l ? 5 : 9, 0.38, l ? 0.3 : 0.22, 0.28) }) },
  fern: { size: [0.6, 1.0], green: '#4f8a35', autumn: '#9a7a3a', winter: 'gone', build: (r, l) => ({ leaf: rosette(r, l ? 5 : 8, 0.5, l ? 0.19 : 0.14, 0.35) }) },
  groundcover: { size: [0.7, 1.2], green: '#3a6028', winter: 'keep', build: (r, l) => ({ leaf: mound(r, 0.45, 0.14, l ? 1 : 2, 0) }), family: { name: 'low-mound', xz: 0.45, y: 0.14 } },
  flowers_yellow: flowers('#f0c21e'),
  flowers_purple: flowers('#8a4fc8'),
  flowers_red: flowers('#d22c2c'),
  flowers_white: flowers('#f3f0e6'),
  flowers_pink: flowers('#e46aa0'),
};

const DEFAULT_MIX: Record<string, Record<string, number>> = {
  planting: { boxwood: 3, shrub: 2, grass: 2, perennial: 2, hydrangea: 1, groundcover: 2, azalea: 1, flowers_purple: 0.6, flowers_yellow: 0.6 },
  mulch: { shrub: 3, boxwood: 2, perennial: 2, hydrangea: 1, yew: 1 },
  flower_bed: { flowers_yellow: 2, flowers_purple: 2, flowers_red: 1.5, flowers_white: 1, flowers_pink: 1.5, perennial: 1 },
  groundcover: { groundcover: 6, fern: 1, perennial: 1 },
  meadow: { tall_grass: 3, grass: 3, flowers_yellow: 1, flowers_purple: 1, flowers_white: 0.5 },
  // sedges and rushes, blue flag iris, swamp milkweed / joe-pye, black-eyed susan, ferns at the edges
  rain_garden: { tall_grass: 4, grass: 3, flowers_purple: 1.2, flowers_pink: 1, flowers_yellow: 0.8, fern: 1, perennial: 1 },
};
const DEFAULT_DENSITY: Record<string, number> = { planting: 1.1, mulch: 0.35, flower_bed: 4, groundcover: 3, meadow: 2.5, rain_garden: 2.6 };

function weighted(mix: Record<string, number>, r: number) {
  const entries = Object.entries(mix).filter(([k]) => k in PLANTS);
  const tot = entries.reduce((s, [, w]) => s + w, 0);
  let a = r * tot;
  for (const [k, w] of entries) if ((a -= w) < 0) return k;
  return entries[entries.length - 1]?.[0] ?? 'shrub';
}

// ---------------------------------------------------------------------------- quality + grid
export interface PlantQuality {
  /** false: no scattered plants at all (the group is hidden and update() returns at once) */
  enabled: boolean;
  /** max horizontal distance (m) from the camera to a bucket's bounds before it is hidden */
  view: number;
  /** the same for buckets of small plants only (all under SMALL_PLANT: flowers, perennials, groundcover) */
  smallView: number;
  /** extra view distance per metre the camera is above a bucket (aerial views) */
  altitude: number;
  /** fraction of each bucket drawn (instances are hash-sorted, so this thins evenly) */
  density: number;
  /** buckets at least this far (m, 3D to the bounds) draw their lite geometry (0 = always, Infinity = never) */
  lite: number;
  /** cells at least this far (m, 3D to the cell's bounds) draw merged: one mesh per cell (Infinity = never) */
  merge: number;
  /** [start m, end m, share of the plants left from there on]: smooth thinning by distance */
  thin: [number, number, number];
  shadows: 'none' | 'near';
  /** casters only within this distance (m, 3D to the bucket's bounds); capped at SHADOW_MAX_DIST */
  shadowDist: number;
}
/** read as PLANT_QUALITY[q] ?? PLANT_QUALITY.high */
export const PLANT_QUALITY: Record<string, PlantQuality> = {
  low: { enabled: false, view: 50, smallView: 22, altitude: 0, density: 0.5, lite: 0, merge: 12, thin: [30, 50, 1], shadows: 'none', shadowDist: 0 },
  medium: { enabled: true, view: 80, smallView: 40, altitude: 0.2, density: 0.7, lite: 18, merge: 40, thin: [26, 70, 0.4], shadows: 'near', shadowDist: 25 },
  high: { enabled: true, view: 130, smallView: 130, altitude: 0.5, density: 1, lite: 45, merge: Infinity, thin: [36, 100, 0.3], shadows: 'near', shadowDist: 35 },
  ultra: { enabled: true, view: 130, smallView: 130, altitude: 0.5, density: 1, lite: Infinity, merge: Infinity, thin: [60, 130, 0.45], shadows: 'near', shadowDist: 35 },
};
const plantQuality = (q: string) => PLANT_QUALITY[q] ?? PLANT_QUALITY.high;

/** 64 m vegetation grid cell of a local (east, north) point */
const CHUNK = 64;
const chunkKey = (x: number, y: number) => `${Math.floor(x / CHUNK)},${Math.floor(y / CHUNK)}`;
/** beds up to this bbox diagonal (m) go whole into the cell of their bbox centre (fewer, fuller buckets) */
const WHOLE_BED = 64;

/** plants shorter than this never cast (C2); taller ones only near the camera, cascade 0 */
const MIN_CASTER = 0.8;
const SHADOW_MAX_DIST = 35;
const NEVER_CASTS = /grass|perennial|fern|groundcover|flowers/;
/** species whose tallest plant is under this (m) are 'small' (PlantQuality.smallView) */
const SMALL_PLANT = 0.5;
/** instances this leafy draw (and cast) without the leaf-gap discard */
const FULL_LEAF = 0.95;

/** multiply a geometry's (shading) vertex colours by a linear colour */
function bake(g: THREE.BufferGeometry, colour: THREE.Color) {
  const c = g.getAttribute('color');
  for (let i = 0; i < c.count; i++) c.setXYZ(i, c.getX(i) * colour.r, c.getY(i) * colour.g, c.getZ(i) * colour.b);
  return g;
}
function nonIndexed(g: THREE.BufferGeometry) { return g.index ? g.toNonIndexed() : g; }
/** [mean half-width in x / z, top] of one or two geometries' bounds */
function extent(a: THREE.BufferGeometry, b?: THREE.BufferGeometry): [number, number] {
  const box = new THREE.Box3();
  for (const g of [a, b]) {
    if (!g) continue;
    g.computeBoundingBox();
    box.union(g.boundingBox!);
  }
  return [(box.max.x - box.min.x + box.max.z - box.min.z) / 4, box.max.y];
}
function topOf(g: THREE.BufferGeometry) {
  g.computeBoundingSphere();
  g.computeBoundingBox();
  return g.boundingBox!.max.y;
}
/** a geometry sharing `src`'s attributes / index plus per-instance aRank (and aLeaf) */
function withInst(src: THREE.BufferGeometry, rank: THREE.InstancedBufferAttribute, leaf: THREE.InstancedBufferAttribute | null) {
  const g = new THREE.BufferGeometry();
  g.setIndex(src.index);
  for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a);
  g.setAttribute('aRank', rank);
  if (leaf) g.setAttribute('aLeaf', leaf);
  g.boundingSphere = src.boundingSphere?.clone() ?? null;
  return g;
}

/** how one species is drawn this season */
interface SpeciesLook {
  /** bucket group: the shape family, or the species itself (blooming / no family) */
  group: string;
  /** per-instance scale on top of the plant size: (xz, y) */
  xz: number;
  y: number;
  /** linear colour to tint instances with (unused when `baked`) */
  colour: THREE.Color;
  /** the season's colours are baked into the group geometry */
  baked: boolean;
  /** leaf density for aLeaf (< FULL_LEAF: discard material) */
  leaf: number;
  casts: boolean;
  /** the species' tallest plant is under SMALL_PLANT */
  small: boolean;
  /** merged cells: scale (xz, y) of the shared mound and its tint (season leaf, blooms mixed in) */
  mxz: number;
  my: number;
  flat: THREE.Color;
}
/** geometry of a bucket group (species groups have their colours baked in) */
interface GroupGeo {
  leaf: THREE.BufferGeometry;
  /** blooms drawn separately (only while a species' leaves are thinned) */
  bloom?: THREE.BufferGeometry;
  /** the cheap variants (PlantQuality.lite) */
  liteLeaf: THREE.BufferGeometry;
  liteBloom?: THREE.BufferGeometry;
}

interface Bucket {
  meshes: THREE.InstancedMesh[];
  /** per mesh: [full, lite] geometry */
  geos: [THREE.BufferGeometry, THREE.BufferGeometry][];
  /** instances in the bucket (each mesh draws ceil(n * density)) */
  n: number;
  sphere: THREE.Sphere;
  casts: boolean;
  /** only small plants: culled at PlantQuality.smallView */
  small: boolean;
  /** index into PlantScatter.cells; a merged bucket shows exactly when its cell is merged */
  cell: number;
  merged: boolean;
}

export class PlantScatter {
  /** 'plants' (its visibility belongs to callers such as cmusim.setLayer) */
  readonly group = new THREE.Group();
  /** every bucket mesh; hidden while the preset disables plants or the camera is flying */
  private readonly scatter = new THREE.Group();
  private buckets: Bucket[] = [];
  private readonly far = { uFar: { value: new THREE.Vector4() }, uFarUp: { value: 0 } };
  /** bounds of each cell's plants (all buckets of the cell) */
  private readonly cells: THREE.Sphere[] = [];
  /** per cell, this frame: 1 = draw the merged buckets, 0 = the species buckets */
  private cellMerged = new Uint8Array(0);
  /** plants placed (all buckets, before quality thinning) */
  count = 0;
  private q: PlantQuality;
  private qName: string;
  /** skipped last frame because the camera is flying (hysteresis for skipNearVegetation) */
  private flying = false;

  constructor(surfaces: Surface[], private readonly ground: Ground, season: Season, quality = 'high') {
    this.group.name = 'plants';
    this.scatter.name = 'plants:scatter';
    this.group.add(this.scatter);
    this.q = plantQuality(quality);
    this.qName = quality;

    // ---- merged cells draw every plant as this one mound (MW / MT: its half-width / top)
    const mergedGeo = FAMILIES['low-mound'](rng(hashStr('merged')), true);
    const [MW, MT] = extent(mergedGeo);

    // ---- seasonal look per species: family members share their family's unit geometry
    const looks = new Map<string, SpeciesLook | null>();
    const groups = new Map<string, GroupGeo>();
    const familyGeo = new Map<string, THREE.BufferGeometry>();
    const lookOf = (sp: string): SpeciesLook | null => {
      if (looks.has(sp)) return looks.get(sp)!;
      const def = PLANTS[sp];
      const st = plantSeason(def, season);
      let look: SpeciesLook | null = null;
      if (st.scale > 0) {
        const fam = def.family;
        if (fam && !st.bloom) {
          let g = familyGeo.get(fam.name);
          if (!g) familyGeo.set(fam.name, (g = FAMILIES[fam.name](rng(hashStr(fam.name)))));
          if (!groups.has(fam.name)) groups.set(fam.name, { leaf: g, liteLeaf: FAMILIES[fam.name](rng(hashStr(fam.name)), true) });
          const h = topOf(g) * fam.y * def.size[1] * st.scale;
          const [w, t] = extent(g);
          look = {
            group: fam.name, xz: fam.xz, y: fam.y, colour: new THREE.Color(st.leaf), baked: false, leaf: st.density, casts: h >= MIN_CASTER && !NEVER_CASTS.test(sp), small: h < SMALL_PLANT,
            mxz: (fam.xz * w) / MW, my: (fam.y * t * (fam.name === 'blades' ? 0.8 : 1)) / MT, flat: new THREE.Color(st.leaf),
          };
        } else {
          // own geometry with the season's leaf (+ bloom) colours baked in
          const baked = (lite: boolean) => {
            const raw = def.build(rng(hashStr(sp)), lite);
            let leaf = bake(raw.leaf, new THREE.Color(st.leaf)), bloom: THREE.BufferGeometry | undefined;
            if (raw.bloom && st.bloom) {
              const b = bake(raw.bloom, new THREE.Color(st.bloom));
              if (st.density < FULL_LEAF) bloom = b;
              else {
                const parts = [nonIndexed(leaf), nonIndexed(b)];
                for (const g of parts) for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal' && k !== 'color') g.deleteAttribute(k);
                leaf = mergeGeometries(parts, false)!;
              }
            }
            return { leaf, bloom };
          };
          const full = baked(false), lite = baked(true);
          const top = Math.max(topOf(full.leaf), full.bloom ? topOf(full.bloom) : 0) * def.size[1] * st.scale;
          groups.set(sp, { ...full, liteLeaf: lite.leaf, liteBloom: lite.bloom });
          const [w, t] = extent(full.leaf, full.bloom);
          const flat = new THREE.Color(st.leaf);
          if (st.bloom) flat.lerp(new THREE.Color(st.bloom), 0.4);
          look = {
            group: sp, xz: 1, y: 1, colour: new THREE.Color(1, 1, 1), baked: true, leaf: st.density, casts: top >= MIN_CASTER && !NEVER_CASTS.test(sp), small: top < SMALL_PLANT,
            mxz: w / MW, my: t / MT, flat,
          };
        }
        look.y *= st.scale;
        look.my *= st.scale;
      }
      looks.set(sp, look);
      return look;
    };

    // ---- scatter into group x 64 m cell buckets
    type Inst = { x: number; y: number; s: number; rot: number; tint: number; order: number; sp: string; look: SpeciesLook };
    const buckets = new Map<string, Inst[]>();
    /** merged cells: `${cell}|${small ? 1 : 0}` -> instances */
    const merged = new Map<string, Inst[]>();
    for (const s of surfaces) {
      const mix = s.mix ?? DEFAULT_MIX[s.type];
      if (!mix) continue;
      const density = s.density ?? DEFAULT_DENSITY[s.type] ?? 1;
      if (density <= 0) continue;
      const cell = 1 / Math.sqrt(density);
      const b = bbox(s.rings);
      const bedCell = Math.hypot(b.x1 - b.x0, b.y1 - b.y0) <= WHOLE_BED ? chunkKey((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2) : null;
      const seed = (s.seed ?? 0) * 7919 + Math.floor(hashStr(s.id) * 100000);
      for (let gy = Math.floor(b.y0 / cell); gy * cell <= b.y1; gy++) {
        for (let gx = Math.floor(b.x0 / cell); gx * cell <= b.x1; gx++) {
          const x = (gx + 0.15 + 0.7 * hashN(gx, gy, seed)) * cell, y = (gy + 0.15 + 0.7 * hashN(gx, gy, seed + 1)) * cell;
          if (!inRings(s.rings, x, y)) continue;
          const sp = weighted(mix, hashN(gx, gy, seed + 2));
          const look = lookOf(sp);
          if (!look) continue;
          const def = PLANTS[sp];
          const sz = def.size[0] + (def.size[1] - def.size[0]) * hashN(gx, gy, seed + 3);
          const cellKey = bedCell ?? chunkKey(x, y);
          const key = `${look.group}|${cellKey}`;
          const it: Inst = { x, y, s: sz, rot: hashN(gx, gy, seed + 4) * Math.PI * 2, tint: hashN(gx, gy, seed + 5), order: hashN(gx, gy, seed + 6), sp, look };
          (buckets.get(key) ?? buckets.set(key, []).get(key)!).push(it);
          const mkey = `${cellKey}|${look.small ? 1 : 0}`;
          (merged.get(mkey) ?? merged.set(mkey, []).get(mkey)!).push(it);
        }
      }
    }

    const opts = { leafScale: 9, side: THREE.DoubleSide, clump: 0.7, twig: '#6e6156' };
    const thinMat = foliageMaterial({ ...opts, thinning: true, far: this.far });
    const thinDepth = foliageDepthMaterial({ ...opts, thinning: true });
    const fullMat = foliageMaterial({ ...opts, thinning: false, far: this.far });
    const fullDepth = foliageDepthMaterial({ ...opts, thinning: false });

    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    const cellIndex = new Map<string, number>();
    const cellOf = (cellKey: string) => {
      let i = cellIndex.get(cellKey);
      if (i === undefined) { cellIndex.set(cellKey, (i = this.cells.length)); this.cells.push(new THREE.Sphere()); }
      return i;
    };
    const addBucket = (name: string, cellKey: string, items: Inst[], geo: GroupGeo, isMerged: boolean) => {
      // hash order: the first ceil(n * density) instances are an even thinning of the bucket
      items.sort((a, b) => a.order - b.order);
      const casts = !isMerged && items.every((it) => it.look.casts);
      const thin = items.some((it) => it.look.leaf < FULL_LEAF);
      const rank = new THREE.InstancedBufferAttribute(Float32Array.from(items, (_, k) => (k + 0.5) / items.length), 1);
      const aLeaf = thin ? new THREE.InstancedBufferAttribute(Float32Array.from(items, (it) => it.look.leaf), 1) : null;
      // [full, lite, thin]: both geometry variants share the instance data (matrices, colours, aLeaf)
      const layers: [THREE.BufferGeometry, THREE.BufferGeometry, boolean][] = [
        [withInst(geo.leaf, rank, aLeaf), withInst(geo.liteLeaf, rank, aLeaf), !!aLeaf],
      ];
      if (geo.bloom) layers.push([withInst(geo.bloom, rank, null), withInst(geo.liteBloom ?? geo.bloom, rank, null), false]);
      const small = items.every((it) => it.look.small);
      const cell = cellOf(cellKey);
      const bucket: Bucket = { meshes: [], geos: [], n: items.length, sphere: new THREE.Sphere(), casts, small, cell, merged: isMerged };
      for (const [g, liteG, thinLayer] of layers) {
        const im = new THREE.InstancedMesh(g, thinLayer ? thinMat : fullMat, items.length);
        items.forEach((it, k) => {
          const L = it.look;
          q.setFromAxisAngle(up, it.rot);
          p.set(it.x, ground(it.x, it.y) - 0.03, -it.y);
          if (isMerged) sc.set(it.s * L.mxz, it.s * L.my, it.s * L.mxz);
          else sc.set(it.s * L.xz, it.s * L.y, it.s * L.xz);
          im.setMatrixAt(k, m.compose(p, q, sc));
          // hue / lightness jitter around the species colour; baked colours get a brightness jitter
          if (isMerged) c.copy(L.flat).offsetHSL((it.tint - 0.5) * 0.04, 0, (it.tint - 0.5) * 0.08);
          else if (L.baked) c.setScalar(1 + (it.tint - 0.5) * 0.14);
          else c.copy(L.colour).offsetHSL((it.tint - 0.5) * 0.04, 0, (it.tint - 0.5) * 0.08);
          im.setColorAt(k, c);
        });
        im.instanceColor!.needsUpdate = true;
        im.computeBoundingSphere(); // over all n instances, before thinning
        im.castShadow = casts;
        im.receiveShadow = true;
        im.customDepthMaterial = thinLayer ? thinDepth : fullDepth;
        if (casts) { im.userData.shadowCascade = 'near'; im.userData.shadowMaxDist = SHADOW_MAX_DIST; }
        im.userData.species = [...new Set(items.map((it) => it.sp))];
        im.name = `plants:${name}`;
        im.matrixAutoUpdate = false;
        bucket.sphere.union(im.boundingSphere!);
        this.cells[cell].union(im.boundingSphere!);
        bucket.meshes.push(im);
        bucket.geos.push([g, liteG]);
        this.scatter.add(im);
      }
      this.buckets.push(bucket);
      return items.length;
    };
    for (const key of [...buckets.keys()].sort()) {
      const bar = key.indexOf('|'), group = key.slice(0, bar);
      this.count += addBucket(group, key.slice(bar + 1), buckets.get(key)!, groups.get(group)!, false);
    }
    const mergedGroup: GroupGeo = { leaf: mergedGeo, liteLeaf: mergedGeo };
    for (const key of [...merged.keys()].sort()) {
      const bar = key.indexOf('|');
      addBucket('merged', key.slice(0, bar), merged.get(key)!, mergedGroup, true);
    }
    this.cellMerged = new Uint8Array(this.cells.length);
    this.group.matrixAutoUpdate = false;
    this.scatter.matrixAutoUpdate = false;
    this.setQuality(quality);
  }

  /**
   * apply a quality preset: density (instance count) now; view distances, lite / merged geometry and
   * shadow casting on the next update(). Nothing is rebuilt and no program is compiled.
   */
  setQuality(quality: string) {
    this.q = plantQuality(quality);
    this.qName = quality;
    this.far.uFar.value.set(...this.q.thin, this.q.view);
    this.far.uFarUp.value = this.q.altitude;
    for (const b of this.buckets) {
      const n = Math.min(b.n, Math.ceil(b.n * this.q.density));
      for (const im of b.meshes) {
        im.count = n;
        // disabled: nothing casts (update() restores the casters once the scatter is back)
        if (!this.q.enabled) im.castShadow = false;
      }
    }
    this.scatter.visible = this.q.enabled;
  }

  /** false while the scatter draws nothing (disabled by the preset, or skipped while flying) */
  get active() {
    return this.scatter.visible;
  }

  /** merged cells, distance culling, lite-geometry LOD and near-only shadow casting per bucket (every frame; no allocations) */
  update(cam: THREE.Vector3) {
    if (!this.q.enabled) {
      this.scatter.visible = false;
      return;
    }
    this.flying = skipNearVegetation(this.qName, cam.y - this.ground(cam.x, -cam.z), this.flying);
    this.scatter.visible = !this.flying;
    if (this.flying) return;
    const q = this.q, shadows = q.shadows !== 'none', shadowDist = Math.min(q.shadowDist, SHADOW_MAX_DIST);
    for (let i = 0; i < this.cells.length; i++) {
      const s = this.cells[i];
      this.cellMerged[i] = Math.max(0, s.center.distanceTo(cam) - s.radius) >= q.merge ? 1 : 0;
    }
    for (let i = 0; i < this.buckets.length; i++) {
      const b = this.buckets[i], c = b.sphere.center;
      if (b.merged !== (this.cellMerged[b.cell] === 1)) {
        for (let k = 0; k < b.meshes.length; k++) b.meshes[k].visible = false;
        if (b.casts) for (let k = 0; k < b.meshes.length; k++) b.meshes[k].castShadow = false;
        continue;
      }
      const dx = c.x - cam.x, dz = c.z - cam.z, dy = c.y - cam.y;
      const flat = Math.sqrt(dx * dx + dz * dz) - b.sphere.radius;
      const vis = flat < (b.small ? q.smallView : q.view) + Math.max(0, -dy) * q.altitude;
      const d3 = Math.max(0, Math.sqrt(dx * dx + dy * dy + dz * dz) - b.sphere.radius);
      const cast = vis && shadows && b.casts && d3 < shadowDist;
      const lite = d3 >= q.lite ? 1 : 0;
      // plants past the thinning share of the bucket's nearest one are all shrunk to nothing
      const keep = 1 - (1 - q.thin[2]) * THREE.MathUtils.smoothstep(flat - Math.max(0, -dy + b.sphere.radius) * q.altitude, q.thin[0], q.thin[1]);
      const n = Math.min(b.n, Math.ceil(b.n * Math.min(q.density, keep * 1.12)));
      for (let k = 0; k < b.meshes.length; k++) {
        const im = b.meshes[k];
        im.count = n;
        im.visible = vis && n > 0;
        if (vis) {
          const g = b.geos[k][lite];
          if (im.geometry !== g) im.geometry = g;
        }
        if (b.casts) im.castShadow = cast;
      }
    }
  }
}

/** seasonal look for a plant species */
export function plantSeason(def: PlantDef, s: Season): { leaf: string; scale: number; density: number; bloom?: string } {
  const d = s.doy;
  const leaf = new THREE.Color(def.green);
  let scale = 1, density = 1;
  const autumn = THREE.MathUtils.smoothstep(d, 270, 305);
  const dormant = Math.max(1 - THREE.MathUtils.smoothstep(d, 90, 130), THREE.MathUtils.smoothstep(d, 305, 335));
  if (def.autumn) leaf.lerp(new THREE.Color(def.autumn), autumn * (1 - THREE.MathUtils.smoothstep(d, 335, 360)));
  switch (def.winter) {
    case 'gone': scale = 1 - dormant * 0.85; leaf.lerp(new THREE.Color('#7a6342'), dormant); if (dormant > 0.95) scale = 0; break;
    case 'straw': leaf.lerp(new THREE.Color('#c9b07a'), dormant); scale = 1 - 0.15 * dormant; break;
    case "twigs": leaf.lerp(new THREE.Color("#6a5a4a"), dormant); scale = 1 - 0.2 * dormant; density = 1 - 0.85 * dormant; break;
    case 'keep': leaf.multiplyScalar(1 - 0.12 * dormant); break;
  }
  let bloom: string | undefined;
  if (def.bloom) {
    if (d >= def.bloom.from && d <= def.bloom.to) bloom = def.bloom.colour;
    else if (def.bloom.dried && d > def.bloom.to && d < 318) bloom = def.bloom.dried;
  }
  return { leaf: "#" + leaf.getHexString(), scale, density, bloom };
}
