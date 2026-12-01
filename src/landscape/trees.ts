import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Tree, TreeForm } from '../data';
import { finalizeMaterial } from '../render/materials';
import { foliageDepthMaterial, foliageMaterial } from './foliage';
import { ramp } from './season';
import { hashStr, rng, type Ground } from './util';

/**
 * Stylized instanced trees. Each tree gets a species profile (from its `species` text, or a
 * deterministic, plausible pick from kind / size / street context), which drives the crown
 * archetype (round, oval, columnar, vase, spreading, weeping, ornamental, conifer), bark and
 * the seasonal leaf state: spring blossom / flush, summer green, autumn colour + thinning,
 * winter bare twigs (pin/red oaks keep some brown leaves; conifers stay green).
 * Instanced per archetype x variant: ~40 draw calls for thousands of trees.
 */

interface Species {
  form: TreeForm;
  green: string;
  autumn?: string[];
  /** days later (+) / earlier (-) than the average autumn colour onset */
  fall?: number;
  /** extra days the leaves hang on after peak */
  hold?: number;
  /** fraction of dead leaves kept through winter (pin oak) */
  marcescent?: number;
  blossom?: string;
  evergreen?: boolean;
  bark?: string;
  /** leaf-out offset days */
  leafOut?: number;
}

export const SPECIES: Record<string, Species> = {
  red_maple: { form: 'oval', green: '#4d7a32', autumn: ['#b52e1c', '#c9452a', '#d4652a'], fall: -8 },
  sugar_maple: { form: 'round', green: '#4a7b2f', autumn: ['#e2861c', '#d8601a', '#e6ae28'] },
  norway_maple: { form: 'round', green: '#3d682a', autumn: ['#d6b12c', '#c99a28'], fall: 10, hold: 6 },
  pin_oak: { form: 'oval', green: '#3e6a2b', autumn: ['#8a3a1c', '#7d4524', '#94502a'], fall: 12, hold: 14, marcescent: 0.5, leafOut: 6 },
  red_oak: { form: 'spreading', green: '#42702d', autumn: ['#8c3a1e', '#9c5a2a', '#7a3a22'], fall: 10, hold: 12, marcescent: 0.3, leafOut: 6 },
  white_oak: { form: 'spreading', green: '#45722f', autumn: ['#8a4a2a', '#7a3a2a'], fall: 12, hold: 12, marcescent: 0.25, leafOut: 8 },
  london_plane: { form: 'round', green: '#587e37', autumn: ['#b49a4a', '#9b7c3e'], fall: 8, hold: 10, bark: '#a19a86' },
  honey_locust: { form: 'vase', green: '#759a39', autumn: ['#e0c23a', '#d4b030'], fall: -4, hold: -6 },
  zelkova: { form: 'vase', green: '#4c7833', autumn: ['#c2662a', '#b5502a', '#c88a3a'], fall: 4 },
  elm: { form: 'vase', green: '#4b7631', autumn: ['#c8a83a'], fall: 2 },
  linden: { form: 'oval', green: '#4b7a32', autumn: ['#cdb23a', '#b8a03a'] },
  ginkgo: { form: 'columnar', green: '#5b8a39', autumn: ['#f0c828'], fall: 8, hold: 0 },
  sweetgum: { form: 'oval', green: '#3f6e2c', autumn: ['#8a1e3a', '#b0302a', '#6a2040'], fall: 10, hold: 6 },
  tulip_tree: { form: 'oval', green: '#557f33', autumn: ['#d8b83a'], fall: -2 },
  birch: { form: 'oval', green: '#6a9238', autumn: ['#e2c43a'], fall: -6, hold: -4, bark: '#d9d4c7' },
  callery_pear: { form: 'oval', green: '#456e2d', autumn: ['#9e2a2a', '#b8502a', '#7a2030'], fall: 22, hold: 16, blossom: '#f5f3ea' },
  cherry: { form: 'ornamental', green: '#4d7230', autumn: ['#c0502a', '#a8342a'], fall: -6, blossom: '#f2bfd0', bark: '#5a3b33' },
  crabapple: { form: 'ornamental', green: '#4a712f', autumn: ['#c4842a'], blossom: '#ef9fbb' },
  magnolia: { form: 'ornamental', green: '#3e692d', autumn: ['#a8843a'], fall: 6, blossom: '#f3dbe2', bark: '#8a8478' },
  dogwood: { form: 'ornamental', green: '#49712f', autumn: ['#9a2a30', '#b03a30'], fall: -6, blossom: '#f6f3e8' },
  redbud: { form: 'ornamental', green: '#4f7a33', autumn: ['#d0b03a'], blossom: '#c25a9e' },
  willow: { form: 'weeping', green: '#89a448', autumn: ['#c8b440'], fall: 15, hold: 12, leafOut: -12 },
  white_pine: { form: 'conifer', green: '#3a5f34', evergreen: true },
  spruce: { form: 'conifer', green: '#2e4f37', evergreen: true },
  hemlock: { form: 'conifer', green: '#33553a', evergreen: true },
  arborvitae: { form: 'columnar', green: '#3c5e2d', evergreen: true },
};

const KEYWORDS: [RegExp, string][] = [
  [/sugar.*maple|acer saccharum/i, 'sugar_maple'], [/norway.*maple|platanoides/i, 'norway_maple'], [/maple|acer/i, 'red_maple'],
  [/pin oak|palustris/i, 'pin_oak'], [/white oak|quercus alba/i, 'white_oak'], [/oak|quercus/i, 'red_oak'],
  [/plane|sycamore|platanus/i, 'london_plane'], [/locust|gleditsia/i, 'honey_locust'], [/zelkova/i, 'zelkova'],
  [/elm|ulmus/i, 'elm'], [/linden|basswood|tilia/i, 'linden'], [/ginkgo/i, 'ginkgo'], [/sweetgum|liquidambar/i, 'sweetgum'],
  [/tulip|liriodendron/i, 'tulip_tree'], [/birch|betula/i, 'birch'], [/pear|pyrus/i, 'callery_pear'],
  [/cherry|prunus/i, 'cherry'], [/crab/i, 'crabapple'], [/magnolia/i, 'magnolia'], [/dogwood|cornus/i, 'dogwood'],
  [/redbud|cercis/i, 'redbud'], [/willow|salix/i, 'willow'], [/spruce|picea|fir|abies/i, 'spruce'],
  [/hemlock|tsuga/i, 'hemlock'], [/arborvitae|thuja|cypress|juniper/i, 'arborvitae'], [/pine|pinus/i, 'white_pine'],
];

function pick<T>(r: number, table: [T, number][]): T {
  const tot = table.reduce((s, [, w]) => s + w, 0);
  let a = r * tot;
  for (const [v, w] of table) { if ((a -= w) < 0) return v; }
  return table[table.length - 1][0];
}

export function speciesFor(t: Tree, nearRoad: boolean): string {
  if (t.species) {
    const k = t.species.toLowerCase().replace(/\s+/g, '_');
    if (k in SPECIES) return k;
    for (const [re, sp] of KEYWORDS) if (re.test(t.species)) return sp;
  }
  const r = hashStr(t.id + 'sp');
  if (t.kind === 'conifer') return pick(r, [['white_pine', 5], ['spruce', 4], ['hemlock', 1]]);
  if (t.kind === 'ornamental') return pick(r, [['cherry', 3], ['crabapple', 2], ['callery_pear', 2], ['magnolia', 1], ['dogwood', 1], ['redbud', 1]]);
  if (nearRoad && t.h < 18) {
    return pick(r, [['honey_locust', 4], ['london_plane', 4], ['zelkova', 2], ['linden', 2], ['callery_pear', 1.5], ['red_maple', 2], ['ginkgo', 0.6], ['pin_oak', 1]]);
  }
  if (t.h < 6.5 && hashStr(t.id + 'orn') < 0.3) return pick(r, [['cherry', 2], ['crabapple', 2], ['dogwood', 1], ['redbud', 1]]);
  return pick(r, [['pin_oak', 4], ['red_oak', 2.5], ['red_maple', 4], ['sugar_maple', 3], ['norway_maple', 1.5], ['london_plane', 1.5],
    ['linden', 1.5], ['sweetgum', 1.2], ['tulip_tree', 1.2], ['honey_locust', 0.8], ['white_oak', 0.8], ['birch', 0.4]]);
}

/** Leaf density (0 bare .. 1 full) and crown colour for a day of the year. */
export function leafState(sp: Species, doy: number, rand: number, out: THREE.Color): number {
  const green = out.set(sp.green);
  if (sp.evergreen) {
    if (doy < 75 || doy > 335) green.multiplyScalar(0.85);
    return 1;
  }
  const lo = 112 + (sp.leafOut ?? 0) + rand * 12;
  const start = 270 + (sp.fall ?? 0) + rand * 14;
  const peak = start + 18;
  const end = peak + 14 + (sp.hold ?? 0) + rand * 10;
  const auto = new THREE.Color(sp.autumn?.[Math.floor(rand * 997) % (sp.autumn?.length || 1)] ?? '#b08a3a');
  const brown = new THREE.Color('#8a6840');
  const marc = (sp.marcescent ?? 0) * (0.6 + 0.8 * ((rand * 7.3) % 1));
  if (sp.blossom && doy >= lo - 20 && doy < lo + 4) {
    out.set(sp.blossom);
    return 0.92 * ramp(doy, lo - 20, lo - 14);
  }
  if (doy < lo) {
    if (marc > 0 && doy < lo - 10) { out.copy(brown).multiplyScalar(0.95); return Math.min(marc, 0.6); }
    out.set('#7d9a40');
    return 0;
  }
  if (doy < lo + 25) {
    const t = (doy - lo) / 25;
    out.set('#93c24d').lerp(green.set(sp.green), t);
    return 0.35 + 0.65 * t;
  }
  if (doy < start) { out.set(sp.green); return 1; }
  if (doy < peak) {
    const t = (doy - start) / (peak - start);
    out.set(sp.green).lerp(auto, t * t * (3 - 2 * t));
    return 1 - 0.1 * t;
  }
  if (doy < end) {
    const t = (doy - peak) / (end - peak);
    out.copy(auto).lerp(brown, t * 0.45);
    return Math.max((1 - t) * 0.9, marc * 0.8);
  }
  if (marc > 0) { out.copy(brown); return Math.min(marc * 0.8, 0.6); }
  return 0;
}

// ---------------------------------------------------------------------------- archetype geometry
/** Unit space: crown spans radius 1 horizontally, tree height = 1 (y up, base at 0). */
interface Archetype { crown: THREE.BufferGeometry; wood: THREE.BufferGeometry }
interface Blob { x: number; y: number; z: number; rx: number; ry: number }

const UP = new THREE.Vector3(0, 1, 0);

/** position-only indexed geometry (shared vertices, so displacement never cracks and normals are smooth) */
function welded(g: THREE.BufferGeometry) {
  for (const k of Object.keys(g.attributes)) if (k !== 'position') g.deleteAttribute(k);
  return mergeVertices(g, 1e-4);
}

function blobGeo(b: Blob, rand: () => number, crown: { y0: number; y1: number }): THREE.BufferGeometry {
  const g = welded(new THREE.IcosahedronGeometry(1, 1));
  const p = g.getAttribute('position');
  const col = new Float32Array(p.count * 3);
  const v = new THREE.Vector3();
  const phase = rand() * 10;
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const n = 1 + 0.16 * Math.sin(v.x * 3.1 + phase) * Math.sin(v.y * 2.7 + phase * 1.3) * Math.sin(v.z * 3.3 + phase * 0.7)
      + 0.08 * Math.sin(v.x * 7 + v.z * 5 + phase);
    const ny = v.y;
    v.multiplyScalar(n);
    const x = b.x + v.x * b.rx, y = b.y + v.y * b.ry, z = b.z + v.z * b.rx;
    p.setXYZ(i, x, y, z);
    // ambient occlusion: darker underneath and toward the crown's base / interior
    const hgt = THREE.MathUtils.clamp((y - crown.y0) / (crown.y1 - crown.y0), 0, 1);
    const out = Math.min(Math.hypot(x, z), 1);
    const ao = (0.55 + 0.3 * (0.5 + 0.5 * ny)) * (0.78 + 0.22 * hgt) * (0.85 + 0.2 * out);
    col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = Math.min(ao * 1.12, 1.15);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}

function limb(a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, seg = 5): THREE.BufferGeometry {
  const len = a.distanceTo(b);
  const g = new THREE.CylinderGeometry(r1, r0, len, seg, 1, true).translate(0, len / 2, 0);
  const q = new THREE.Quaternion().setFromUnitVectors(UP, b.clone().sub(a).normalize());
  g.applyQuaternion(q).translate(a.x, a.y, a.z);
  g.deleteAttribute('uv');
  return g;
}

function cone(y0: number, h: number, r: number, rand: () => number): THREE.BufferGeometry {
  const g = welded(new THREE.ConeGeometry(r, h, 10, 2, false).translate(0, y0 + h / 2, 0));
  const p = g.getAttribute('position');
  const col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const rr = Math.hypot(x, z);
    const j = 1 + (rand() - 0.5) * 0.25;
    p.setXYZ(i, x * j, y - (rr / Math.max(r, 1e-3)) * h * 0.12, z * j); // drooping tier edges
    const ao = 0.6 + 0.4 * ((y - y0) / h);
    col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = ao;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}

/** Merge parts; smooth = keep indexed (smooth normals), else flat. */
function finish(gs: THREE.BufferGeometry[], smooth = false) {
  const list = gs.map((g) => (smooth ? (g.index ? g : mergeVertices(g)) : g.index ? g.toNonIndexed() : g));
  for (const g of list) if (!g.getAttribute('color')) {
    const n = g.getAttribute('position').count;
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
  }
  for (const g of list) if (g.getAttribute('normal')) g.deleteAttribute('normal');
  const m = mergeGeometries(list, false)!;
  m.computeVertexNormals();
  m.computeBoundingSphere();
  return m;
}

function buildArchetype(form: TreeForm, variant: number): Archetype {
  const rand = rng(hashStr(form) * 1000 + variant * 7.77 + 0.5);
  const blobs: Blob[] = [];
  const wood: THREE.BufferGeometry[] = [];
  const crownGeo: THREE.BufferGeometry[] = [];
  let fork = 0.35, trunkR = 0.075;
  const ring = (n: number, rad: number, y: number, size: number, ry: number, jitter = 0.12) => {
    const a0 = rand() * Math.PI * 2;
    for (let k = 0; k < n; k++) {
      const a = a0 + (k / n) * Math.PI * 2 + (rand() - 0.5) * 0.5;
      const rr = rad * (1 + (rand() - 0.5) * jitter * 2);
      blobs.push({ x: Math.cos(a) * rr, y: y + (rand() - 0.5) * jitter, z: Math.sin(a) * rr, rx: size * (0.85 + rand() * 0.3), ry: ry * (0.85 + rand() * 0.3) });
    }
  };
  switch (form) {
    case 'round':
      fork = 0.36;
      blobs.push({ x: 0, y: 0.66, z: 0, rx: 0.68, ry: 0.3 });
      ring(5, 0.5, 0.62, 0.48, 0.24);
      ring(3, 0.28, 0.82, 0.42, 0.18);
      break;
    case 'spreading':
      fork = 0.3;
      blobs.push({ x: 0, y: 0.7, z: 0, rx: 0.6, ry: 0.24 });
      ring(7, 0.62, 0.6, 0.42, 0.2, 0.15);
      ring(3, 0.3, 0.8, 0.4, 0.17);
      break;
    case 'oval':
      fork = 0.28;
      blobs.push({ x: 0, y: 0.62, z: 0, rx: 0.6, ry: 0.34 });
      ring(4, 0.42, 0.5, 0.5, 0.2);
      ring(4, 0.38, 0.7, 0.46, 0.18);
      blobs.push({ x: 0, y: 0.88, z: 0, rx: 0.38, ry: 0.13 });
      break;
    case 'columnar':
      fork = 0.12; trunkR = 0.1;
      for (let k = 0; k < 5; k++) ring(2, 0.35, 0.26 + k * 0.15, 0.62, 0.13, 0.08);
      blobs.push({ x: 0, y: 0.92, z: 0, rx: 0.4, ry: 0.08 });
      break;
    case 'vase':
      fork = 0.36;
      ring(6, 0.62, 0.74, 0.44, 0.17, 0.1);
      ring(3, 0.25, 0.85, 0.4, 0.14);
      blobs.push({ x: 0, y: 0.68, z: 0, rx: 0.4, ry: 0.14 });
      break;
    case 'weeping':
      fork = 0.45;
      blobs.push({ x: 0, y: 0.8, z: 0, rx: 0.62, ry: 0.2 });
      ring(8, 0.72, 0.48, 0.33, 0.3, 0.08);
      ring(4, 0.45, 0.66, 0.4, 0.2);
      break;
    case 'ornamental':
      fork = 0.22; trunkR = 0.08;
      blobs.push({ x: 0, y: 0.68, z: 0, rx: 0.6, ry: 0.22 });
      ring(5, 0.55, 0.62, 0.44, 0.2, 0.15);
      break;
    case 'conifer': {
      const tiers = 5;
      for (let k = 0; k < tiers; k++) {
        const y0 = 0.08 + k * 0.17;
        const r = 1 - k * 0.18;
        crownGeo.push(cone(y0, 0.32 - k * 0.02, r, rand));
      }
      crownGeo.push(cone(0.86, 0.14, 0.18, rand));
      wood.push(limb(new THREE.Vector3(0, -0.02, 0), new THREE.Vector3(0, 0.9, 0), 0.06, 0.015, 6));
      return { crown: finish(crownGeo, true), wood: finish(wood) };
    }
  }
  const y0 = Math.min(...blobs.map((b) => b.y - b.ry)), y1 = Math.max(...blobs.map((b) => b.y + b.ry));
  for (const b of blobs) crownGeo.push(blobGeo(b, rand, { y0, y1 }));
  // trunk (multi-stem for ornamentals), main limbs to each blob, twigs out of each blob
  const base = new THREE.Vector3(0, -0.03, 0);
  const forkP = new THREE.Vector3((rand() - 0.5) * 0.05, fork, (rand() - 0.5) * 0.05);
  if (form === 'ornamental') {
    for (let k = 0; k < 3; k++) {
      const a = (k / 3) * Math.PI * 2 + rand();
      wood.push(limb(base, new THREE.Vector3(Math.cos(a) * 0.12, fork + 0.08, Math.sin(a) * 0.12), trunkR * 0.7, trunkR * 0.45));
    }
  } else {
    wood.push(limb(base, forkP, trunkR, trunkR * 0.72, 7));
  }
  for (const b of blobs) {
    const c = new THREE.Vector3(b.x * 0.85, b.y - b.ry * 0.3, b.z * 0.85);
    if (form === 'weeping') {
      const mid = new THREE.Vector3(b.x * 0.5, Math.max(b.y + 0.22, 0.75), b.z * 0.5);
      wood.push(limb(forkP, mid, trunkR * 0.45, trunkR * 0.28));
      wood.push(limb(mid, c, trunkR * 0.28, trunkR * 0.12));
    } else {
      wood.push(limb(forkP, c, trunkR * 0.5, trunkR * 0.2));
    }
    for (let k = 0; k < 3; k++) {
      const a = rand() * Math.PI * 2;
      const tip = new THREE.Vector3(b.x + Math.cos(a) * b.rx * 0.9, b.y + (rand() - 0.2) * b.ry * 0.9, b.z + Math.sin(a) * b.rx * 0.9);
      wood.push(limb(c, tip, trunkR * 0.16, trunkR * 0.05, 4));
    }
  }
  return { crown: finish(crownGeo, true), wood: finish(wood) };
}

const VARIANTS: Record<TreeForm, number> = { round: 3, oval: 3, vase: 2, spreading: 2, columnar: 2, weeping: 1, ornamental: 2, conifer: 2 };

// ---------------------------------------------------------------------------- build
export interface TreeBuildOptions {
  doy: number;
  /** true if the tree stands by a street (picks street-tree species) */
  nearRoad: (x: number, y: number) => boolean;
}

export function buildTrees(trees: Tree[], ground: Ground, opts: TreeBuildOptions): THREE.Group {
  const g = new THREE.Group();
  g.name = 'trees';
  type Item = { t: Tree; sp: Species; leaf: number; colour: THREE.Color; bark: THREE.Color; form: TreeForm; variant: number };
  const buckets = new Map<string, Item[]>();
  const c = new THREE.Color();
  for (const t of trees) {
    const spName = speciesFor(t, opts.nearRoad(t.x, t.y));
    const sp = SPECIES[spName];
    let form: TreeForm = t.form ?? (t.kind === 'conifer' && !sp.evergreen ? 'conifer' : sp.form);
    if (!t.form && form !== 'conifer' && form !== 'columnar' && t.r < 0.2 * t.h && t.h > 8) form = 'oval';
    const rand = hashStr(t.id + 'v');
    const leaf = leafState(sp, opts.doy, hashStr(t.id + 'leaf'), c);
    const colour = c.clone().offsetHSL((rand - 0.5) * 0.03, (hashStr(t.id + 's') - 0.5) * 0.12, (hashStr(t.id + 'l') - 0.5) * 0.06);
    const bark = new THREE.Color(sp.bark ?? '#5a4a3d').offsetHSL(0, 0, (rand - 0.5) * 0.06);
    const variant = Math.floor(rand * VARIANTS[form]) % VARIANTS[form];
    const key = `${form}:${variant}`;
    (buckets.get(key) ?? buckets.set(key, []).get(key)!).push({ t, sp, leaf, colour, bark, form, variant });
  }
  const crownMat = foliageMaterial({ thinning: true, leafScale: 3.0, sway: 0.03 });
  const crownDepth = foliageDepthMaterial({ thinning: true, leafScale: 3.0, sway: 0.03 });
  const woodMat = finalizeMaterial(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, flatShading: true }), 'trunk');
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), pos = new THREE.Vector3(), scl = new THREE.Vector3();
  for (const [key, items] of buckets) {
    const [form, variant] = key.split(':') as [TreeForm, string];
    const arch = buildArchetype(form, Number(variant));
    const crowns = new THREE.InstancedMesh(arch.crown.clone(), crownMat, items.length);
    const woods = new THREE.InstancedMesh(arch.wood, woodMat, items.length);
    const leafAttr = new Float32Array(items.length);
    items.forEach(({ t, leaf, colour, bark }, k) => {
      const z = ground(t.x, t.y);
      const conifer = form === 'conifer';
      const r = Math.max(t.r, 1.2) * (conifer ? 1 : t.kind === 'ornamental' ? 1.0 : 1.12); // leaf-off lidar under-reports crowns
      const h = Math.max(t.h, 2.5);
      const ang = hashStr(t.id) * Math.PI * 2;
      q.setFromAxisAngle(UP, ang);
      const j = 0.92 + hashStr(t.id + 'j') * 0.16;
      pos.set(t.x, z - 0.05, -t.y);
      scl.set(r * j, h, r * (2 - j));
      m.compose(pos, q, scl);
      crowns.setMatrixAt(k, m);
      woods.setMatrixAt(k, m);
      crowns.setColorAt(k, colour);
      woods.setColorAt(k, bark);
      leafAttr[k] = leaf;
    });
    crowns.geometry.setAttribute('aLeaf', new THREE.InstancedBufferAttribute(leafAttr, 1));
    crowns.customDepthMaterial = crownDepth;
    crowns.name = `trees:crown:${key}`;
    woods.name = `trees:wood:${key}`;
    for (const im of [crowns, woods]) {
      im.castShadow = true;
      im.receiveShadow = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      im.computeBoundingSphere();
      g.add(im);
    }
  }
  return g;
}
