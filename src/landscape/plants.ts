import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Surface } from '../data';
import { foliageDepthMaterial, foliageMaterial } from './foliage';
import type { Season } from './season';
import { bbox, hashN, hashStr, inRings, rng, type Ground } from './util';

/**
 * Deterministic instanced scatter of shrubs, grasses, perennials, groundcover and flowers inside
 * planting / mulch / flower_bed / groundcover / meadow surfaces. Species mix and density come from
 * the surface (`mix`, `density`, `seed`) or per-type defaults. Instances are bucketed per species x
 * 64 m grid cell (one InstancedMesh each, tight bounds, frustum + distance culled), sorted by a
 * per-instance hash so a quality preset thins a bucket by lowering `count` (no rebuild).
 * Seasonal leaf / bloom colours are baked into each species' vertex colours, so a plant in leaf
 * is ONE draw (leaf + blooms merged) with a no-discard material; per-instance colour is a tint.
 */

type Winter = 'keep' | 'gone' | 'straw' | 'twigs';
interface PlantDef {
  size: [number, number];
  green: string;
  autumn?: string;
  winter: Winter;
  bloom?: { colour: string; from: number; to: number; dried?: string };
  build: (rand: () => number) => { leaf: THREE.BufferGeometry; bloom?: THREE.BufferGeometry };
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
function heads(rand: () => number, n: number, r: number, spread: number, y0: number, y1: number, detail = 0) {
  const parts: THREE.BufferGeometry[] = [];
  for (let k = 0; k < n; k++) {
    const a = rand() * Math.PI * 2, d = spread * Math.sqrt(rand());
    const g = clean(new THREE.IcosahedronGeometry(r * (0.7 + rand() * 0.5), detail));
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
  build: (r) => ({ leaf: merge2(blades(r, 9, 0.45, 0.25, 0.05, 0.1), mound(r, 0.22, 0.18, 2, 0)), bloom: heads(r, 7, 0.05, 0.22, 0.35, 0.5) }),
});
function merge2(a: THREE.BufferGeometry, b: THREE.BufferGeometry) {
  const A = a.index ? a.toNonIndexed() : a, B = b.index ? b.toNonIndexed() : b;
  for (const g of [A, B]) if (g.getAttribute('normal')) g.deleteAttribute('normal');
  const m = mergeGeometries([A, B], false)!;
  m.computeVertexNormals();
  return m;
}

/** unit shapes shared by a family (mound(r, h) == mound(1, 1) scaled (r, h, r)) */
const FAMILIES = {
  /** low mounds, never cast: 60 tris */
  'low-mound': (r: () => number) => mound(r, 1, 1, 2, 0),
  /** shrub mounds (cast): 120 tris */
  mound: (r: () => number) => mound(r, 1, 1, 2, 1),
  /** blade fans (grasses): 54 tris */
  blades: (r: () => number) => blades(r, 18, 1, 0.6, 0.065),
};

export const PLANTS: Record<string, PlantDef> = {
  boxwood: { size: [0.55, 0.95], green: '#4b7b37', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.5, 0.55, 1) }), family: { name: 'low-mound', xz: 0.5, y: 0.55 } },
  yew: { size: [0.8, 1.3], green: '#365c2d', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.6, 0.75, 2) }), family: { name: 'mound', xz: 0.6, y: 0.75 } },
  juniper: { size: [0.8, 1.4], green: '#4b6c4c', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.75, 0.35, 2) }), family: { name: 'low-mound', xz: 0.75, y: 0.35 } },
  shrub: { size: [0.8, 1.4], green: '#4d7a33', autumn: '#a8502a', winter: 'twigs', build: (r) => ({ leaf: mound(r, 0.6, 0.95, 2) }), family: { name: 'mound', xz: 0.6, y: 0.95 } },
  azalea: { size: [0.6, 1.0], green: '#3b6230', winter: 'keep', bloom: { colour: '#e2508c', from: 118, to: 140 }, build: (r) => ({ leaf: mound(r, 0.5, 0.6, 2), bloom: heads(r, 14, 0.07, 0.45, 0.35, 0.62) }), family: { name: 'low-mound', xz: 0.5, y: 0.6 } },
  hydrangea: { size: [0.8, 1.2], green: '#4d7e38', autumn: '#7a7a3a', winter: 'twigs', bloom: { colour: '#e9eef8', from: 168, to: 262, dried: '#b89a6a' }, build: (r) => ({ leaf: mound(r, 0.55, 0.85, 2), bloom: heads(r, 11, 0.1, 0.42, 0.62, 0.95, 0) }) },
  rose: { size: [0.6, 1.0], green: '#3f6a2f', winter: 'twigs', bloom: { colour: '#c4203a', from: 150, to: 285 }, build: (r) => ({ leaf: mound(r, 0.45, 0.7, 2), bloom: heads(r, 10, 0.05, 0.4, 0.4, 0.75) }) },
  grass: { size: [0.6, 1.0], green: '#7d9c4a', autumn: '#c7a862', winter: 'straw', build: (r) => ({ leaf: blades(r, 16, 0.75, 0.45, 0.05) }), family: { name: 'blades', xz: 0.75, y: 0.75 } },
  tall_grass: { size: [0.9, 1.5], green: '#83a050', autumn: '#c9ab6a', winter: 'straw', build: (r) => ({ leaf: blades(r, 20, 1.3, 0.55, 0.06) }), family: { name: 'blades', xz: 0.92, y: 1.3 } },
  perennial: { size: [0.6, 1.0], green: '#4f8a3a', autumn: '#8a7a3a', winter: 'gone', build: (r) => ({ leaf: rosette(r, 9, 0.38, 0.22, 0.28) }) },
  fern: { size: [0.6, 1.0], green: '#4f8a35', autumn: '#9a7a3a', winter: 'gone', build: (r) => ({ leaf: rosette(r, 8, 0.5, 0.14, 0.35) }) },
  groundcover: { size: [0.7, 1.2], green: '#3a6028', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.45, 0.14, 2, 0) }), family: { name: 'low-mound', xz: 0.45, y: 0.14 } },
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
};
const DEFAULT_DENSITY: Record<string, number> = { planting: 1.1, mulch: 0.35, flower_bed: 4, groundcover: 3, meadow: 2.5 };

function weighted(mix: Record<string, number>, r: number) {
  const entries = Object.entries(mix).filter(([k]) => k in PLANTS);
  const tot = entries.reduce((s, [, w]) => s + w, 0);
  let a = r * tot;
  for (const [k, w] of entries) if ((a -= w) < 0) return k;
  return entries[entries.length - 1]?.[0] ?? 'shrub';
}

// ---------------------------------------------------------------------------- quality + grid
export interface PlantQuality {
  /** max horizontal distance (m) from the camera to a bucket's bounds before it is hidden */
  view: number;
  /** fraction of each bucket drawn (instances are hash-sorted, so this thins evenly) */
  density: number;
  shadows: 'none' | 'near';
}
/** read as PLANT_QUALITY[q] ?? PLANT_QUALITY.high */
export const PLANT_QUALITY: Record<string, PlantQuality> = {
  low: { view: 55, density: 0.5, shadows: 'none' },
  medium: { view: 90, density: 0.75, shadows: 'near' },
  high: { view: 130, density: 1, shadows: 'near' },
  ultra: { view: 130, density: 1, shadows: 'near' },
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
/** instances this leafy draw (and cast) without the leaf-gap discard */
const FULL_LEAF = 0.95;

/** multiply a geometry's (shading) vertex colours by a linear colour */
function bake(g: THREE.BufferGeometry, colour: THREE.Color) {
  const c = g.getAttribute('color');
  for (let i = 0; i < c.count; i++) c.setXYZ(i, c.getX(i) * colour.r, c.getY(i) * colour.g, c.getZ(i) * colour.b);
  return g;
}
function nonIndexed(g: THREE.BufferGeometry) { return g.index ? g.toNonIndexed() : g; }
function topOf(g: THREE.BufferGeometry) {
  g.computeBoundingSphere();
  g.computeBoundingBox();
  return g.boundingBox!.max.y;
}
/** a geometry sharing `src`'s attributes / index plus its own per-instance aLeaf */
function withLeaf(src: THREE.BufferGeometry, leaf: Float32Array) {
  const g = new THREE.BufferGeometry();
  g.setIndex(src.index);
  for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a);
  g.setAttribute('aLeaf', new THREE.InstancedBufferAttribute(leaf, 1));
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
}
/** geometry of a bucket group (species groups have their colours baked in) */
interface GroupGeo {
  leaf: THREE.BufferGeometry;
  /** blooms drawn separately (only while a species' leaves are thinned) */
  bloom?: THREE.BufferGeometry;
}

interface Bucket {
  meshes: THREE.InstancedMesh[];
  /** instances in the bucket (each mesh draws ceil(n * density)) */
  n: number;
  sphere: THREE.Sphere;
  casts: boolean;
}

export class PlantScatter {
  readonly group = new THREE.Group();
  private buckets: Bucket[] = [];
  /** plants placed (all buckets, before quality thinning) */
  count = 0;
  private q: PlantQuality;

  constructor(surfaces: Surface[], ground: Ground, season: Season, quality = 'high') {
    this.group.name = 'plants';
    this.q = plantQuality(quality);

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
          if (!groups.has(fam.name)) groups.set(fam.name, { leaf: g });
          const h = topOf(g) * fam.y * def.size[1] * st.scale;
          look = { group: fam.name, xz: fam.xz, y: fam.y, colour: new THREE.Color(st.leaf), baked: false, leaf: st.density, casts: h >= MIN_CASTER && !NEVER_CASTS.test(sp) };
        } else {
          // own geometry with the season's leaf (+ bloom) colours baked in
          const raw = def.build(rng(hashStr(sp)));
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
          const top = Math.max(topOf(leaf), bloom ? topOf(bloom) : 0);
          groups.set(sp, { leaf, bloom });
          look = { group: sp, xz: 1, y: 1, colour: new THREE.Color(1, 1, 1), baked: true, leaf: st.density, casts: top * def.size[1] * st.scale >= MIN_CASTER && !NEVER_CASTS.test(sp) };
        }
        look.y *= st.scale;
      }
      looks.set(sp, look);
      return look;
    };

    // ---- scatter into group x 64 m cell buckets
    type Inst = { x: number; y: number; s: number; rot: number; tint: number; order: number; sp: string; look: SpeciesLook };
    const buckets = new Map<string, Inst[]>();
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
          const key = `${look.group}|${bedCell ?? chunkKey(x, y)}`;
          (buckets.get(key) ?? buckets.set(key, []).get(key)!).push({
            x, y, s: sz, rot: hashN(gx, gy, seed + 4) * Math.PI * 2, tint: hashN(gx, gy, seed + 5), order: hashN(gx, gy, seed + 6), sp, look,
          });
        }
      }
    }

    const opts = { leafScale: 9, side: THREE.DoubleSide, clump: 0.7, twig: '#6e6156' };
    const thinMat = foliageMaterial({ ...opts, thinning: true });
    const thinDepth = foliageDepthMaterial({ ...opts, thinning: true });
    const fullMat = foliageMaterial({ ...opts, thinning: false });
    const fullDepth = foliageDepthMaterial({ ...opts, thinning: false });

    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    for (const key of [...buckets.keys()].sort()) {
      const items = buckets.get(key)!;
      const group = key.slice(0, key.indexOf('|'));
      const geo = groups.get(group)!;
      // hash order: the first ceil(n * density) instances are an even thinning of the bucket
      items.sort((a, b) => a.order - b.order);
      const casts = items.every((it) => it.look.casts);
      const thin = items.some((it) => it.look.leaf < FULL_LEAF);
      const layers: [THREE.BufferGeometry, boolean][] = [[thin ? withLeaf(geo.leaf, Float32Array.from(items, (it) => it.look.leaf)) : geo.leaf, thin]];
      if (geo.bloom) layers.push([geo.bloom, false]);
      const bucket: Bucket = { meshes: [], n: items.length, sphere: new THREE.Sphere(), casts };
      for (const [g, thinLayer] of layers) {
        const im = new THREE.InstancedMesh(g, thinLayer ? thinMat : fullMat, items.length);
        items.forEach((it, k) => {
          q.setFromAxisAngle(up, it.rot);
          p.set(it.x, ground(it.x, it.y) - 0.03, -it.y);
          sc.set(it.s * it.look.xz, it.s * it.look.y, it.s * it.look.xz);
          im.setMatrixAt(k, m.compose(p, q, sc));
          // hue / lightness jitter around the species colour; baked colours get a brightness jitter
          if (it.look.baked) c.setScalar(1 + (it.tint - 0.5) * 0.14);
          else c.copy(it.look.colour).offsetHSL((it.tint - 0.5) * 0.04, 0, (it.tint - 0.5) * 0.08);
          im.setColorAt(k, c);
        });
        im.instanceColor!.needsUpdate = true;
        im.computeBoundingSphere(); // over all n instances, before thinning
        im.castShadow = casts;
        im.receiveShadow = true;
        im.customDepthMaterial = thinLayer ? thinDepth : fullDepth;
        if (casts) { im.userData.shadowCascade = 'near'; im.userData.shadowMaxDist = SHADOW_MAX_DIST; }
        im.userData.species = [...new Set(items.map((it) => it.sp))];
        im.name = `plants:${group}`;
        im.matrixAutoUpdate = false;
        bucket.sphere.union(im.boundingSphere!);
        bucket.meshes.push(im);
        this.group.add(im);
      }
      this.buckets.push(bucket);
      this.count += items.length;
    }
    this.group.matrixAutoUpdate = false;
    this.setQuality(quality);
  }

  /** apply a quality preset: view distance, density (instance count) and shadow casting */
  setQuality(quality: string) {
    this.q = plantQuality(quality);
    for (const b of this.buckets) {
      const n = Math.min(b.n, Math.ceil(b.n * this.q.density));
      for (const im of b.meshes) im.count = n;
    }
  }

  /** distance culling + near-only shadow casting per bucket (every frame; no allocations) */
  update(cam: THREE.Vector3) {
    const view = this.q.view, shadows = this.q.shadows !== 'none';
    for (let i = 0; i < this.buckets.length; i++) {
      const b = this.buckets[i], c = b.sphere.center;
      const dx = c.x - cam.x, dz = c.z - cam.z, dy = c.y - cam.y;
      const flat = Math.sqrt(dx * dx + dz * dz) - b.sphere.radius;
      const vis = flat < view + Math.max(0, -dy) * 0.5;
      const cast = vis && shadows && b.casts && Math.sqrt(dx * dx + dy * dy + dz * dz) - b.sphere.radius < SHADOW_MAX_DIST;
      for (let k = 0; k < b.meshes.length; k++) {
        const im = b.meshes[k];
        im.visible = vis && im.count > 0;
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
