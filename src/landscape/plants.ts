import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Surface } from '../data';
import { foliageDepthMaterial, foliageMaterial } from './foliage';
import type { Season } from './season';
import { bbox, hashN, hashStr, inRings, rng, type Ground } from './util';

/**
 * Deterministic instanced scatter of shrubs, grasses, perennials, groundcover and flowers inside
 * planting / mulch / flower_bed / groundcover / meadow surfaces. Species mix and density come from
 * the surface (`mix`, `density`, `seed`) or per-type defaults. Instances are bucketed into 32 m
 * chunks per species so distant chunks are culled (see PlantScatter.update).
 */

type Winter = 'keep' | 'gone' | 'straw' | 'twigs';
interface PlantDef {
  size: [number, number];
  green: string;
  autumn?: string;
  winter: Winter;
  bloom?: { colour: string; from: number; to: number; dried?: string };
  build: (rand: () => number) => { leaf: THREE.BufferGeometry; bloom?: THREE.BufferGeometry };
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
function lump(rand: () => number, r: number, sy: number, x = 0, y = 0, z = 0) {
  const g = mergeVertices(clean(new THREE.IcosahedronGeometry(1, 1)), 1e-4);
  const p = g.getAttribute('position');
  const ph = rand() * 9;
  for (let i = 0; i < p.count; i++) {
    const vx = p.getX(i), vy = p.getY(i), vz = p.getZ(i);
    const n = 1 + 0.14 * Math.sin(vx * 4 + ph) * Math.sin(vz * 3.7 + ph) + 0.08 * Math.sin(vy * 6 + ph);
    p.setXYZ(i, x + vx * r * n, y + Math.max(vy, -0.6) * r * sy * n, z + vz * r * n);
  }
  return g;
}
function mound(rand: () => number, r: number, h: number, lumps: number) {
  const parts = [lump(rand, r * 0.75, h / r * 0.9, 0, h * 0.5, 0)];
  for (let k = 0; k < lumps; k++) {
    const a = rand() * Math.PI * 2, d = r * (0.3 + rand() * 0.3);
    parts.push(lump(rand, r * (0.45 + rand() * 0.2), h / r * 0.9, Math.cos(a) * d, h * (0.35 + rand() * 0.25), Math.sin(a) * d));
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
  build: (r) => ({ leaf: merge2(blades(r, 9, 0.45, 0.25, 0.05, 0.1), mound(r, 0.22, 0.18, 2)), bloom: heads(r, 7, 0.05, 0.22, 0.35, 0.5) }),
});
function merge2(a: THREE.BufferGeometry, b: THREE.BufferGeometry) {
  const A = a.index ? a.toNonIndexed() : a, B = b.index ? b.toNonIndexed() : b;
  for (const g of [A, B]) if (g.getAttribute('normal')) g.deleteAttribute('normal');
  const m = mergeGeometries([A, B], false)!;
  m.computeVertexNormals();
  return m;
}

export const PLANTS: Record<string, PlantDef> = {
  boxwood: { size: [0.55, 0.95], green: '#4b7b37', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.5, 0.55, 1) }) },
  yew: { size: [0.8, 1.3], green: '#365c2d', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.6, 0.75, 2) }) },
  juniper: { size: [0.8, 1.4], green: '#4b6c4c', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.75, 0.35, 2) }) },
  shrub: { size: [0.8, 1.4], green: '#4d7a33', autumn: '#a8502a', winter: 'twigs', build: (r) => ({ leaf: mound(r, 0.6, 0.95, 2) }) },
  azalea: { size: [0.6, 1.0], green: '#3b6230', winter: 'keep', bloom: { colour: '#e2508c', from: 118, to: 140 }, build: (r) => ({ leaf: mound(r, 0.5, 0.6, 2), bloom: heads(r, 14, 0.07, 0.45, 0.35, 0.62) }) },
  hydrangea: { size: [0.8, 1.2], green: '#4d7e38', autumn: '#7a7a3a', winter: 'twigs', bloom: { colour: '#e9eef8', from: 168, to: 262, dried: '#b89a6a' }, build: (r) => ({ leaf: mound(r, 0.55, 0.85, 2), bloom: heads(r, 11, 0.09, 0.42, 0.62, 0.95, 1) }) },
  rose: { size: [0.6, 1.0], green: '#3f6a2f', winter: 'twigs', bloom: { colour: '#c4203a', from: 150, to: 285 }, build: (r) => ({ leaf: mound(r, 0.45, 0.7, 2), bloom: heads(r, 10, 0.05, 0.4, 0.4, 0.75) }) },
  grass: { size: [0.6, 1.0], green: '#7d9c4a', autumn: '#c7a862', winter: 'straw', build: (r) => ({ leaf: blades(r, 16, 0.75, 0.45, 0.05) }) },
  tall_grass: { size: [0.9, 1.5], green: '#83a050', autumn: '#c9ab6a', winter: 'straw', build: (r) => ({ leaf: blades(r, 20, 1.3, 0.55, 0.06) }) },
  perennial: { size: [0.6, 1.0], green: '#4f8a3a', autumn: '#8a7a3a', winter: 'gone', build: (r) => ({ leaf: rosette(r, 9, 0.38, 0.22, 0.28) }) },
  fern: { size: [0.6, 1.0], green: '#4f8a35', autumn: '#9a7a3a', winter: 'gone', build: (r) => ({ leaf: rosette(r, 8, 0.5, 0.14, 0.35) }) },
  groundcover: { size: [0.7, 1.2], green: '#3a6028', winter: 'keep', build: (r) => ({ leaf: mound(r, 0.45, 0.14, 2) }) },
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

const CHUNK = 32;
const VIEW = 130;

export class PlantScatter {
  readonly group = new THREE.Group();
  private chunks: { centre: THREE.Vector3; meshes: THREE.Object3D[] }[] = [];
  count = 0;

  constructor(surfaces: Surface[], ground: Ground, season: Season) {
    this.group.name = 'plants';
    type Inst = { x: number; y: number; s: number; rot: number; tint: number };
    const buckets = new Map<string, Inst[]>();
    for (const s of surfaces) {
      const mix = s.mix ?? DEFAULT_MIX[s.type];
      if (!mix) continue;
      const density = s.density ?? DEFAULT_DENSITY[s.type] ?? 1;
      if (density <= 0) continue;
      const cell = 1 / Math.sqrt(density);
      const b = bbox(s.rings);
      const seed = (s.seed ?? 0) * 7919 + Math.floor(hashStr(s.id) * 100000);
      for (let gy = Math.floor(b.y0 / cell); gy * cell <= b.y1; gy++) {
        for (let gx = Math.floor(b.x0 / cell); gx * cell <= b.x1; gx++) {
          const x = (gx + 0.15 + 0.7 * hashN(gx, gy, seed)) * cell, y = (gy + 0.15 + 0.7 * hashN(gx, gy, seed + 1)) * cell;
          if (!inRings(s.rings, x, y)) continue;
          const sp = weighted(mix, hashN(gx, gy, seed + 2));
          const def = PLANTS[sp];
          const sz = def.size[0] + (def.size[1] - def.size[0]) * hashN(gx, gy, seed + 3);
          const key = `${sp}|${Math.floor(x / CHUNK)},${Math.floor(y / CHUNK)}`;
          (buckets.get(key) ?? buckets.set(key, []).get(key)!).push({ x, y, s: sz, rot: hashN(gx, gy, seed + 4) * Math.PI * 2, tint: hashN(gx, gy, seed + 5) });
        }
      }
    }
    const leafMat = foliageMaterial({ thinning: true, leafScale: 9, sway: 0.08, side: THREE.DoubleSide, clump: 0.7, twig: "#6e6156" });
    const leafDepth = foliageDepthMaterial({ thinning: true, leafScale: 9, sway: 0.08, side: THREE.DoubleSide });
    const geoCache = new Map<string, ReturnType<PlantDef['build']>>();
    const chunkMap = new Map<string, { centre: THREE.Vector3; meshes: THREE.Object3D[] }>();
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    for (const [key, items] of buckets) {
      const [sp, ck] = key.split('|');
      const def = PLANTS[sp];
      const st = plantSeason(def, season);
      if (st.scale <= 0) continue;
      if (!geoCache.has(sp)) geoCache.set(sp, def.build(rng(hashStr(sp))));
      const geo = geoCache.get(sp)!;
      const layers: [THREE.BufferGeometry, (inst: Inst) => THREE.Color][] = [[geo.leaf, (it) => c.set(st.leaf).offsetHSL((it.tint - 0.5) * 0.04, 0, (it.tint - 0.5) * 0.08)]];
      if (geo.bloom && st.bloom) layers.push([geo.bloom, (it) => c.set(st.bloom!).offsetHSL(0, 0, (it.tint - 0.5) * 0.08)]);
      let chunk = chunkMap.get(ck);
      if (!chunk) {
        const [cx, cy] = ck.split(',').map(Number);
        chunk = { centre: new THREE.Vector3((cx + 0.5) * CHUNK, 0, -(cy + 0.5) * CHUNK), meshes: [] };
        chunkMap.set(ck, chunk);
      }
      for (const [g, colour] of layers) {
        const gg = g.clone();
        gg.setAttribute("aLeaf", new THREE.InstancedBufferAttribute(new Float32Array(items.length).fill(g === geo.leaf ? st.density : 1), 1));
        const im = new THREE.InstancedMesh(gg, leafMat, items.length);
        items.forEach((it, k) => {
          q.setFromAxisAngle(up, it.rot);
          p.set(it.x, ground(it.x, it.y) - 0.03, -it.y);
          sc.set(it.s, it.s * st.scale, it.s);
          im.setMatrixAt(k, m.compose(p, q, sc));
          im.setColorAt(k, colour(it));
        });
        im.instanceColor!.needsUpdate = true;
        im.castShadow = true;
        im.receiveShadow = true;
        im.customDepthMaterial = leafDepth;
        im.name = `plants:${sp}`;
        im.computeBoundingSphere();
        chunk.meshes.push(im);
        this.group.add(im);
      }
      chunk.centre.y = ground(chunk.centre.x, -chunk.centre.z);
      this.count += items.length;
    }
    this.chunks = [...chunkMap.values()];
  }

  /** distance culling per chunk (call every frame; cheap) */
  update(cam: THREE.Vector3) {
    for (const ch of this.chunks) {
      const vis = Math.hypot(ch.centre.x - cam.x, ch.centre.z - cam.z) < VIEW + Math.max(0, cam.y - ch.centre.y) * 0.5;
      for (const m of ch.meshes) m.visible = vis;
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
