import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Tree, TreeForm } from '../data';
import { envUniforms } from '../env';
import { finalizeMaterial } from '../render/materials';
import type { BareSource } from './bareTrees';
import { foliageDepthMaterial, foliageMaterial } from './foliage';
import { impostorGeometry, impostorMaterial, impostorUniforms, isImpostorGeometry } from './impostors';
import { ramp } from './season';
import { hashStr, rng, type Ground } from './util';

/**
 * Stylized instanced trees. Each tree gets a species profile (from its `species` text, or a
 * deterministic, plausible pick from kind / size / street context), which drives the crown
 * archetype (round, oval, columnar, vase, spreading, weeping, ornamental, conifer), bark and
 * the seasonal leaf state: spring blossom / flush, summer green, autumn colour + thinning,
 * winter bare branches (pin/red oaks keep some brown leaves; conifers stay green).
 * Trees are bucketed per 64 m grid cell; each cell is a THREE.LOD (ChunkLOD, distance measured to
 * the cell's bounds) whose levels hold per-archetype InstancedMeshes with matrices relative to the
 * cell centre:  LOD0 full crown + wood (twigs), LOD1 3-blob detail-0 crown + trunk/limbs,
 * LOD2 one fitted ellipsoid crown with a trunk stub (one draw for every archetype in the cell).
 * Leaf-off deciduous trees (aLeaf < BARE_LEAF) leave the LOD0 / LOD1 wood (and the crowns, once no leaves hang on): their
 * branches + twig haze are added to the same levels by src/landscape/bareTrees.ts, its own chunk (src/landscape.ts).
 * Level distances come from TREE_QUALITY and follow the quality preset. At low / medium / high LOD2 draws
 * as impostor cards instead (src/landscape/impostors.ts: the same instances, matrices, colours and leaf
 * state, ray-cast ellipsoid crowns on 2 triangles, no shadows), from nearer than the ellipsoid used to start;
 * ultra keeps the ellipsoid. The swap is a geometry / material assignment on the LOD2 InstancedMesh (and on
 * the far-block aggregates of src/landscape/farTrees.ts), so no rebuild.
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
export interface Archetype {
  crown: THREE.BufferGeometry;
  wood: THREE.BufferGeometry;
  /** LOD1 / LOD2: unit crown box -> this crown's bounds, unit trunk -> this trunk (tree space) */
  fitCrown: THREE.Matrix4;
  fitTrunk: THREE.Matrix4;
  conifer: boolean;
  /** trunk, limb and twig segments in unit tree space, [ax, ay, az, bx, by, bz, r0, r1] each (string lights) */
  strands: number[];
  /** deciduous: what the leaf-off wood grows from, and that wood + haze once a bare tree asks for it */
  bareSrc?: BareSource;
  bare?: { wood: THREE.BufferGeometry; haze: THREE.BufferGeometry };
}
interface Blob { x: number; y: number; z: number; rx: number; ry: number; rz?: number }

const UP = new THREE.Vector3(0, 1, 0);

/** position-only indexed geometry (shared vertices, so displacement never cracks and normals are smooth) */
function welded(g: THREE.BufferGeometry) {
  for (const k of Object.keys(g.attributes)) if (k !== 'position') g.deleteAttribute(k);
  return mergeVertices(g, 1e-4);
}

function blobGeo(b: Blob, rand: () => number, crown: { y0: number; y1: number }, detail = 1): THREE.BufferGeometry {
  const g = welded(new THREE.IcosahedronGeometry(detail ? 1 : 1.1, detail));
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
    const x = b.x + v.x * b.rx, y = b.y + v.y * b.ry, z = b.z + v.z * (b.rz ?? b.rx);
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

function cone(y0: number, h: number, r: number, rand: () => number, radial = 10, rows = 2): THREE.BufferGeometry {
  const g = welded(new THREE.ConeGeometry(r, h, radial, rows, false).translate(0, y0 + h / 2, 0));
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

/** Trunk of each archetype in unit tree space: fork height (fraction of h) and trunk radius (fraction of r). */
export const TRUNK: Record<TreeForm, { fork: number; trunkR: number }> = {
  round: { fork: 0.36, trunkR: 0.075 }, spreading: { fork: 0.3, trunkR: 0.075 }, oval: { fork: 0.28, trunkR: 0.075 },
  columnar: { fork: 0.12, trunkR: 0.1 }, vase: { fork: 0.36, trunkR: 0.075 }, weeping: { fork: 0.45, trunkR: 0.075 },
  ornamental: { fork: 0.22, trunkR: 0.08 }, conifer: { fork: 0.3, trunkR: 0.06 },
};

function buildArchetype(form: TreeForm, variant: number): Archetype {
  const rand = rng(hashStr(form) * 1000 + variant * 7.77 + 0.5);
  const blobs: Blob[] = [];
  const wood: THREE.BufferGeometry[] = [];
  const crownGeo: THREE.BufferGeometry[] = [];
  const { fork, trunkR } = TRUNK[form];
  const strands: number[] = [];
  /** a wood limb that string lights can follow */
  const lb = (a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, seg?: number) => {
    strands.push(a.x, a.y, a.z, b.x, b.y, b.z, r0, r1);
    return limb(a, b, r0, r1, seg);
  };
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
      blobs.push({ x: 0, y: 0.66, z: 0, rx: 0.68, ry: 0.3 });
      ring(5, 0.5, 0.62, 0.48, 0.24);
      ring(3, 0.28, 0.82, 0.42, 0.18);
      break;
    case 'spreading':
      blobs.push({ x: 0, y: 0.7, z: 0, rx: 0.6, ry: 0.24 });
      ring(7, 0.62, 0.6, 0.42, 0.2, 0.15);
      ring(3, 0.3, 0.8, 0.4, 0.17);
      break;
    case 'oval':
      blobs.push({ x: 0, y: 0.62, z: 0, rx: 0.6, ry: 0.34 });
      ring(4, 0.42, 0.5, 0.5, 0.2);
      ring(4, 0.38, 0.7, 0.46, 0.18);
      blobs.push({ x: 0, y: 0.88, z: 0, rx: 0.38, ry: 0.13 });
      break;
    case 'columnar':
      for (let k = 0; k < 5; k++) ring(2, 0.35, 0.26 + k * 0.15, 0.62, 0.13, 0.08);
      blobs.push({ x: 0, y: 0.92, z: 0, rx: 0.4, ry: 0.08 });
      break;
    case 'vase':
      ring(6, 0.62, 0.74, 0.44, 0.17, 0.1);
      ring(3, 0.25, 0.85, 0.4, 0.14);
      blobs.push({ x: 0, y: 0.68, z: 0, rx: 0.4, ry: 0.14 });
      break;
    case 'weeping':
      blobs.push({ x: 0, y: 0.8, z: 0, rx: 0.62, ry: 0.2 });
      ring(8, 0.72, 0.48, 0.33, 0.3, 0.08);
      ring(4, 0.45, 0.66, 0.4, 0.2);
      break;
    case 'ornamental':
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
      return withFits({ crown: finish(crownGeo, true), wood: finish(wood), conifer: true, strands }, 0.06, 0.3);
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
      wood.push(lb(base, new THREE.Vector3(Math.cos(a) * 0.12, fork + 0.08, Math.sin(a) * 0.12), trunkR * 0.7, trunkR * 0.45));
    }
  } else {
    wood.push(lb(base, forkP, trunkR, trunkR * 0.72, 7));
  }
  const limbEnds: THREE.Vector3[] = [], tips: THREE.Vector3[][] = [];
  for (const b of blobs) {
    const c = new THREE.Vector3(b.x * 0.85, b.y - b.ry * 0.3, b.z * 0.85);
    const bt: THREE.Vector3[] = [];
    limbEnds.push(c);
    tips.push(bt);
    if (form === 'weeping') {
      const mid = new THREE.Vector3(b.x * 0.5, Math.max(b.y + 0.22, 0.75), b.z * 0.5);
      wood.push(lb(forkP, mid, trunkR * 0.45, trunkR * 0.28));
      wood.push(lb(mid, c, trunkR * 0.28, trunkR * 0.12));
    } else {
      wood.push(lb(forkP, c, trunkR * 0.5, trunkR * 0.2));
    }
    for (let k = 0; k < 3; k++) {
      const a = rand() * Math.PI * 2;
      const tip = new THREE.Vector3(b.x + Math.cos(a) * b.rx * 0.9, b.y + (rand() - 0.2) * b.ry * 0.9, b.z + Math.sin(a) * b.rx * 0.9);
      bt.push(tip);
      wood.push(lb(c, tip, trunkR * 0.16, trunkR * 0.05, 4));
    }
  }
  // the leaf-off wood keeps the trunk and limbs (twig strands have r0 = 0.16 trunkR) and grows its own secondaries
  const limbs: number[] = [];
  for (let i = 0; i < strands.length; i += 8) if (strands[i + 6] > trunkR * 0.17) limbs.push(...strands.slice(i, i + 8));
  const bareSrc: BareSource = { blobs, limbEnds, tips, limbs, trunkR, weeping: form === 'weeping', seed: hashStr(form) * 1000 + variant * 3.3 + 0.77 };
  return withFits({ crown: finish(crownGeo, true), wood: finish(wood), conifer: false, strands, bareSrc }, trunkR, fork);
}

/** LOD1 / LOD2 fits: unit box [-1, 1]^3 -> this archetype's crown bounds; unit trunk -> its trunk */
function withFits(a: Omit<Archetype, 'fitCrown' | 'fitTrunk'>, trunkR: number, fork: number): Archetype {
  a.crown.computeBoundingBox();
  const b = a.crown.boundingBox!, c = b.getCenter(new THREE.Vector3()), h = b.getSize(new THREE.Vector3()).multiplyScalar(0.5);
  const fitCrown = new THREE.Matrix4().compose(c, new THREE.Quaternion(), h);
  // the coarse trunk reaches well into the crown (no limbs bridge the gap at LOD1 / LOD2)
  const top = Math.max(fork, b.min.y + 0.3 * (b.max.y - b.min.y));
  const fitTrunk = new THREE.Matrix4().compose(new THREE.Vector3(0, -0.03, 0), new THREE.Quaternion(), new THREE.Vector3(trunkR, top + 0.03, trunkR));
  return { ...a, fitCrown, fitTrunk };
}

/**
 * Coarse shapes shared by every archetype (crowns in the unit crown box, see withFits):
 *   blobs3     LOD1 broadleaf crown: 3 detail-0 blobs (60 tris)
 *   cones2     LOD1 conifer crown: 2 stacked 8-sided cones (32 tris)
 *   ellipsoid  LOD2 tree: ellipsoid crown (48 tris) + a dark 6-sided trunk stub reaching below
 *              the ground for every archetype (12 tris): one draw per far cell
 *   trunk      LOD1 trunk: 6-sided, no limbs or twigs (12 tris)
 */
let coarse: { blobs3: THREE.BufferGeometry; cones2: THREE.BufferGeometry; ellipsoid: THREE.BufferGeometry; trunk: THREE.BufferGeometry } | null = null;
function coarseShapes() {
  if (coarse) return coarse;
  const rand = rng(0.4242);
  const box = { y0: -1, y1: 1 };
  const blobs = [0, 1, 2].map((k) => {
    const a = (k / 3) * Math.PI * 2 + 0.4;
    return blobGeo({ x: Math.cos(a) * 0.38, y: [0.1, -0.08, 0][k], z: Math.sin(a) * 0.38, rx: 0.6, ry: 0.8 }, rand, box, 0);
  });
  const ell = welded(new THREE.SphereGeometry(0.95, 8, 4));
  const p = ell.getAttribute('position');
  const col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = 0.6 + 0.45 * (p.getY(i) * 0.5 + 0.5);
  ell.setAttribute('color', new THREE.BufferAttribute(col, 3));
  // in crown-box units the ground sits 1.3 (columnar) .. 3.6 (vase) below the box centre
  const stub = new THREE.CylinderGeometry(0.05, 0.075, 3.9, 6, 1, true).translate(0, -4.2 + 3.9 / 2, 0).deleteAttribute('uv');
  stub.setAttribute('color', new THREE.BufferAttribute(new Float32Array(stub.getAttribute('position').count * 3).fill(0.22), 3));
  ell.computeVertexNormals(); // smooth crown; merged below without recomputing
  coarse = {
    blobs3: finish(blobs, true),
    cones2: finish([cone(-1, 1.3, 1, rand, 8, 1), cone(-0.2, 1.2, 0.6, rand, 8, 1)], true),
    ellipsoid: mergeGeometries([ell.toNonIndexed(), stub.toNonIndexed()], false)!,
    trunk: finish([new THREE.CylinderGeometry(0.72, 1, 1, 6, 1, true).translate(0, 0.5, 0).deleteAttribute('uv')]),
  };
  coarse.ellipsoid.computeBoundingSphere();
  return coarse;
}

const VARIANTS: Record<TreeForm, number> = { round: 3, oval: 3, vase: 2, spreading: 2, columnar: 2, weeping: 1, ornamental: 2, conifer: 2 };

// ---------------------------------------------------------------------------- quality + LOD
export interface TreeQuality {
  /** camera distance (m, to the 64 m cell's bounds) where LOD1 / LOD2 take over */
  lod1: number;
  lod2: number;
  /** LOD2 draws impostor cards (true) or the 3D ellipsoid crowns (false) */
  impostor: boolean;
  /** impostors: metres past lod2 over which the cards dither in while LOD1 still draws (0 = hard switch) */
  fade: number;
}
/** read as TREE_QUALITY[q] ?? TREE_QUALITY.high */
export const TREE_QUALITY: Record<string, TreeQuality> = {
  low: { lod1: 35, lod2: 80, impostor: true, fade: 12 },
  medium: { lod1: 50, lod2: 120, impostor: true, fade: 15 },
  high: { lod1: 70, lod2: 200, impostor: true, fade: 20 },
  ultra: { lod1: 90, lod2: 300, impostor: false, fade: 0 },
};
const treeQuality = (q: string) => TREE_QUALITY[q] ?? TREE_QUALITY.high;

const CHUNK = 64;
/** crowns that are this leafy everywhere in a bucket draw (and cast) without the discard path */
const FULL_LEAF = 0.95;
/** deciduous trees below this leaf density draw their bare wood + twig haze (LOD0 / LOD1) instead of the leafy wood */
export const BARE_LEAF = 0.6;
/** ... and keep a (thinned) crown only above this */
const NO_CROWN = 0.02;

const _cam = new THREE.Vector3();

/**
 * THREE.LOD for one 64 m grid cell: the level is picked by the camera's distance to the cell's
 * tree bounds (not its centre), so trees next to the camera are never coarse.
 */
export class ChunkLOD extends THREE.LOD {
  /** world-space bounds of the cell's trees */
  readonly bounds = new THREE.Box3();
  /** impostor fade band (m): LOD1 stays up this far past the LOD2 switch while the cards dither in */
  fade = 0;
  /** low preset (src/landscape/treeLow.ts): solid crowns that stand in for LOD0 + LOD1 */
  solid: THREE.Object3D | null = null;

  override update(camera: THREE.Camera) {
    const levels = this.levels;
    if (levels.length <= 1) return;
    _cam.setFromMatrixPosition(camera.matrixWorld);
    const distance = this.bounds.distanceToPoint(_cam) / ((camera as THREE.PerspectiveCamera).zoom || 1);
    levels[0].object.visible = true;
    let i = 1;
    for (; i < levels.length; i++) {
      let d = levels[i].distance;
      if (levels[i].object.visible) d -= d * levels[i].hysteresis;
      if (distance >= d) {
        levels[i - 1].object.visible = false;
        levels[i].object.visible = true;
      } else break;
    }
    (this as unknown as { _currentLevel: number })._currentLevel = i - 1;
    for (; i < levels.length; i++) levels[i].object.visible = false;
    // impostor fade band: the cards dither in by distance, so LOD1 has to stay under them a little longer
    if (this.fade > 0 && levels.length > 2 && levels[2].object.visible && distance < levels[2].distance + this.fade) {
      levels[1].object.visible = true;
    }
    const s = this.solid;
    if (s) {
      s.visible = levels[0].object.visible || levels[1].object.visible;
      levels[0].object.visible = levels[1].object.visible = false;
    }
  }
}

// ---------------------------------------------------------------------------- build
export interface TreeBuildOptions {
  doy: number;
  /** true if the tree stands by a street (picks street-tree species) */
  nearRoad: (x: number, y: number) => boolean;
  /** quality preset for the LOD distances (default high) */
  quality?: string;
}

export interface TreeSet {
  /** 'trees': one ChunkLOD per 64 m cell (+ 'trees:lights' when any tree carries string lights) */
  group: THREE.Group;
  lods: ChunkLOD[];
  /** trees placed */
  count: number;
  /** some deciduous tree is leaf-off (src/landscape.ts then loads src/landscape/bareTrees.ts) */
  anyBare: boolean;
  /** string lights: bulbs and lit trees (zeros when no tree has `lights`) */
  lights: { bulbs: number; trees: number };
  setQuality(q: string): void;
  /** for src/landscape/treeLow.ts (lazy): per-cell trees, archetypes, materials, ground */
  inner: TreeInner;
  /** the low / medium tree module once loaded (its setQuality follows this one's) */
  low?: { setQuality(q: string): void };
}
export type TreeItem = { t: Tree; sp: string; leaf: number; colour: THREE.Color; bark: THREE.Color; arch: string; m: THREE.Matrix4 };
export interface TreeInner {
  cells: Map<string, TreeItem[]>;
  arch(key: string): Archetype;
  /** a leaf-off deciduous tree: bare wood + twig haze instead of the leafy wood (and no crown when fully bare) */
  isBare(it: TreeItem): boolean;
  /** true when a bare tree still draws a thinned crown */
  hasCrown(it: TreeItem): boolean;
  mats: Record<'thinCrown' | 'fullCrown' | 'thinDepth' | 'fullDepth' | 'wood', THREE.Material>;
  ground: Ground;
  doy: number;
}

/** a geometry sharing `src`'s attributes / index plus its own per-instance aLeaf */
function withLeaf(src: THREE.BufferGeometry, leaf: Float32Array | THREE.InstancedBufferAttribute) {
  const g = new THREE.BufferGeometry();
  g.setIndex(src.index);
  for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a);
  g.setAttribute('aLeaf', leaf instanceof Float32Array ? new THREE.InstancedBufferAttribute(leaf, 1) : leaf);
  g.boundingSphere = src.boundingSphere?.clone() ?? null;
  return g;
}

/** the two looks of a LOD2 InstancedMesh (cell level or far-block aggregate), made on first use */
interface Lod2Looks {
  ell: { geo: THREE.BufferGeometry; mat: THREE.Material; depth?: THREE.Material };
  imp: { geo: THREE.BufferGeometry };
}

export function buildTrees(trees: Tree[], ground: Ground, opts: TreeBuildOptions): TreeSet {
  const g = new THREE.Group();
  g.name = 'trees';
  const strands = new StringLights();
  const litTrees: { t: Tree; form: TreeForm; key: string; m: THREE.Matrix4; r: number; h: number; lit: TreeLights }[] = [];
  type Item = TreeItem;
  const cells = new Map<string, Item[]>();
  const c = new THREE.Color();
  const q = new THREE.Quaternion(), pos = new THREE.Vector3(), scl = new THREE.Vector3();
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
    // world matrix (made relative to the cell centre below)
    const z = ground(t.x, t.y);
    const r = Math.max(t.r, 1.2) * (form === 'conifer' ? 1 : t.kind === 'ornamental' ? 1.0 : 1.12); // leaf-off lidar under-reports crowns
    const h = Math.max(t.h, 2.5);
    q.setFromAxisAngle(UP, hashStr(t.id) * Math.PI * 2);
    const j = 0.92 + hashStr(t.id + 'j') * 0.16;
    const m = new THREE.Matrix4().compose(pos.set(t.x, z - 0.05, -t.y), q, scl.set(r * j, h, r * (2 - j)));
    const cell = `${Math.floor(t.x / CHUNK)},${Math.floor(t.y / CHUNK)}`;
    (cells.get(cell) ?? cells.set(cell, []).get(cell)!).push({ t, sp: spName, leaf, colour, bark, arch: `${form}:${variant}`, m });
    const lit = (t as Tree & { lights?: TreeLights | null }).lights;
    if (lit) litTrees.push({ t, form, key: `${form}:${variant}`, m, r, h, lit });
  }

  // no twig iso-lines in the tree crowns (bare trees draw branches + haze); the ultra LOD2 ellipsoids keep them
  const thinCrown = foliageMaterial({ thinning: true, leafScale: 3.0, twigs: false });
  const thinFar = foliageMaterial({ thinning: true, leafScale: 3.0 });
  const thinDepth = foliageDepthMaterial({ thinning: true, leafScale: 3.0 });
  const fullCrown = foliageMaterial({ thinning: false, leafScale: 3.0 });
  const fullDepth = foliageDepthMaterial({ thinning: false, leafScale: 3.0 });
  const woodMat = finalizeMaterial(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, flatShading: true }), 'trunk');
  const archetypes = new Map<string, Archetype>();
  const archOf = (key: string) => {
    let a = archetypes.get(key);
    if (!a) {
      const [form, variant] = key.split(':') as [TreeForm, string];
      archetypes.set(key, (a = buildArchetype(form, Number(variant))));
    }
    return a;
  };
  for (const it of litTrees) strands.addTree(it.t, it.form, archOf(it.key), it.m, it.r, it.h, it.lit);
  const lights = strands.build();
  if (lights) g.add(lights);
  const shapes = coarseShapes();
  const quality = treeQuality(opts.quality ?? 'high');
  const lods: ChunkLOD[] = [];
  /** every cell's LOD2 InstancedMesh (ellipsoid or impostor look) */
  const lod2: THREE.InstancedMesh[] = [];
  const rel = new THREE.Matrix4(), inv = new THREE.Matrix4(), fit = new THREE.Matrix4();
  let count = 0;
  const isBare = (it: Item) => it.leaf < BARE_LEAF && !!archOf(it.arch).bareSrc;
  const hasCrown = (it: Item) => !isBare(it) || it.leaf > NO_CROWN;

  /**
   * Give a LOD2 mesh the impostor (true) or the ellipsoid look. Both share the instance matrices, colours
   * and aLeaf; `aggregate` meshes (farTrees.ts far blocks) never cast either way. Returns true on a change.
   */
  const setLod2Look = (im: THREE.InstancedMesh, impostor: boolean, aggregate: boolean): boolean => {
    let looks = im.userData.lod2Looks as Lod2Looks | undefined;
    if (!looks) {
      const geo = im.geometry;
      let leaf = geo.getAttribute('aLeaf') as THREE.InstancedBufferAttribute | undefined;
      const thin = !!leaf && (leaf.array as Float32Array).some((v) => v < FULL_LEAF);
      leaf ??= new THREE.InstancedBufferAttribute(new Float32Array(im.count).fill(1), 1);
      looks = isImpostorGeometry(geo)
        ? { ell: { geo: thin ? withLeaf(shapes.ellipsoid, leaf) : shapes.ellipsoid, mat: thin ? thinFar : fullCrown, depth: thin ? thinDepth : fullDepth }, imp: { geo } }
        : { ell: { geo, mat: im.material as THREE.Material, depth: im.customDepthMaterial }, imp: { geo: impostorGeometry(leaf) } };
      im.userData.lod2Looks = looks;
    }
    const want = impostor ? looks.imp.geo : looks.ell.geo;
    if (im.geometry === want) return false;
    im.geometry = want;
    im.material = impostor ? impostorMaterial() : looks.ell.mat;
    if (!impostor && looks.ell.depth) im.customDepthMaterial = looks.ell.depth;
    im.castShadow = !impostor && !aggregate;
    im.computeBoundingSphere();
    return true;
  };

  for (const cell of [...cells.keys()].sort()) {
    const items = cells.get(cell)!;
    const [cx, cy] = cell.split(',').map(Number);
    const ex = (cx + 0.5) * CHUNK, ey = (cy + 0.5) * CHUNK;
    const lod = new ChunkLOD();
    lod.name = `trees:cell:${cell}`;
    lod.position.set(ex, ground(ex, ey), -ey);
    lod.updateMatrix();
    inv.copy(lod.matrix).invert();
    const levels = [new THREE.Group(), new THREE.Group(), new THREE.Group()];
    levels.forEach((l, i) => (l.name = `trees:lod${i}`));

    /** one InstancedMesh of `list` in `level` (matrices relative to the cell centre, tight bounds) */
    const add = (level: number, kind: 'crown' | 'wood', tag: string, geo: THREE.BufferGeometry, list: Item[]) => {
      const crown = kind === 'crown';
      // LOD0 crowns keep the leaf-gap discard; coarser crowns drop it when the bucket is in full leaf
      const thin = crown && (level === 0 || list.some((it) => it.leaf < FULL_LEAF));
      const gg = thin ? withLeaf(geo, Float32Array.from(list, (it) => it.leaf)) : geo;
      const im = new THREE.InstancedMesh(gg, crown ? (thin ? thinCrown : fullCrown) : woodMat, list.length);
      list.forEach((it, k) => {
        rel.multiplyMatrices(inv, it.m);
        im.setMatrixAt(k, rel);
        im.setColorAt(k, crown ? it.colour : it.bark);
      });
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      im.computeBoundingSphere();
      im.name = `trees:${kind}:${tag}:${cell}:l${level}`;
      im.userData.lodLevel = level;
      // tree id and rendered species per instance (feedback picking)
      im.userData.treeIds = list.map((it) => it.t.id);
      im.userData.treeSpecies = list.map((it) => it.sp);
      im.receiveShadow = true;
      if (crown) {
        im.castShadow = true;
        im.customDepthMaterial = thin ? thinDepth : fullDepth;
      } else if (level === 0) {
        im.castShadow = true;
        im.customDepthMaterial = fullDepth; // plain instanced depth (no leaf mask)
        im.userData.shadowCascade = 'near';
      } else im.castShadow = false;
      im.matrixAutoUpdate = false;
      levels[level].add(im);
      return im;
    };

    const byArch = new Map<string, Item[]>();
    for (const it of items) (byArch.get(it.arch) ?? byArch.set(it.arch, []).get(it.arch)!).push(it);
    const broad: Item[] = [], conif: Item[] = [];
    for (const key of [...byArch.keys()].sort()) {
      const list = byArch.get(key)!, a = archOf(key);
      if (!list.some(isBare)) {
        add(0, 'crown', key, a.crown, list);
        add(0, 'wood', key, a.wood, list);
      } else {
        // leaf-off trees: crown only while leaves hang on, no leafy wood (src/landscape/bareTrees.ts adds theirs)
        const crowned = list.filter(hasCrown), leafy = list.filter((it) => !isBare(it));
        if (crowned.length) add(0, 'crown', key, a.crown, crowned);
        if (leafy.length) add(0, 'wood', key, a.wood, leafy);
      }
      (a.conifer ? conif : broad).push(...list);
    }
    // LOD1 / LOD2: shared coarse shapes, each instance fitted to its archetype's crown / trunk
    const fitted = (list: Item[], which: 'fitCrown' | 'fitTrunk') =>
      list.map((it) => ({ ...it, m: fit.multiplyMatrices(it.m, archOf(it.arch)[which]).clone() }));
    const coarseMesh = (level: number, kind: 'crown' | 'wood', tag: string, geo: THREE.BufferGeometry, list: Item[], which: 'fitCrown' | 'fitTrunk') =>
      list.length ? add(level, kind, tag, geo, fitted(list, which)) : null;
    const anyBare = items.some(isBare);
    coarseMesh(1, 'crown', 'blobs', shapes.blobs3, anyBare ? broad.filter(hasCrown) : broad, 'fitCrown');
    coarseMesh(1, 'crown', 'cones', shapes.cones2, conif, 'fitCrown');
    coarseMesh(1, 'wood', 'trunk', shapes.trunk, anyBare ? items.filter((it) => !isBare(it)) : items, 'fitTrunk');
    const far = coarseMesh(2, 'crown', 'ellipsoid', shapes.ellipsoid, items, 'fitCrown');
    if (far) {
      lod2.push(far);
      setLod2Look(far, quality.impostor, false);
    }

    for (const l of levels) l.matrixAutoUpdate = false;
    lod.addLevel(levels[0], 0, 0.05);
    lod.addLevel(levels[1], quality.lod1, 0.05);
    lod.addLevel(levels[2], quality.lod2, 0.05);
    lod.fade = quality.impostor ? quality.fade : 0;
    lod.matrixAutoUpdate = false;
    // bounds: trunk base .. crown top, crown radius around each tree
    for (const it of items) {
      const r = Math.max(it.t.r, 1.2) * 1.15, base = it.m.elements[13];
      lod.bounds.expandByPoint(pos.set(it.t.x - r, base, -it.t.y - r));
      lod.bounds.expandByPoint(pos.set(it.t.x + r, base + Math.max(it.t.h, 2.5), -it.t.y + r));
    }
    lods.push(lod);
    g.add(lod);
    count += items.length;
  }
  // a hidden one-card mesh in the impostor look: the loader's warm-up compiles hidden meshes too, so the
  // impostor program exists even when the starting preset (ultra) draws ellipsoids and a later switch shows cards
  if (lod2.length) {
    const warm = new THREE.InstancedMesh(impostorGeometry(new THREE.InstancedBufferAttribute(new Float32Array([1]), 1)), impostorMaterial(), 1);
    warm.setColorAt(0, new THREE.Color(1, 1, 1));
    warm.name = 'trees:impostor-warm';
    warm.visible = false;
    warm.castShadow = false;
    warm.matrixAutoUpdate = false;
    g.add(warm);
  }
  g.matrixAutoUpdate = false;
  impostorUniforms.uImpFade.value.set(quality.lod2, quality.impostor ? quality.fade : 0);
  const set: TreeSet = {
    group: g,
    lods,
    count,
    anyBare: [...cells.values()].some((list) => list.some(isBare)),
    lights: { bulbs: strands.count, trees: strands.trees },
    inner: { cells, arch: archOf, isBare, hasCrown, mats: { thinCrown, fullCrown, thinDepth, fullDepth, wood: woodMat }, ground, doy: opts.doy },
    setQuality(qq: string) {
      const tq = treeQuality(qq);
      impostorUniforms.uImpFade.value.set(tq.lod2, tq.impostor ? tq.fade : 0);
      for (const lod of lods) {
        lod.levels[1].distance = tq.lod1;
        lod.levels[2].distance = tq.lod2;
        lod.fade = tq.impostor ? tq.fade : 0;
      }
      let changed = false;
      for (const im of lod2) changed = setLod2Look(im, tq.impostor, false) || changed;
      // far-block aggregates (src/landscape/farTrees.ts) copied a LOD2 look when they were built
      g.traverse((o) => {
        const im = o as THREE.InstancedMesh;
        if (im.isInstancedMesh && im.name.startsWith('trees:far:')) changed = setLod2Look(im, tq.impostor, true) || changed;
      });
      if (changed) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'trees' } }));
      set.low?.setQuality(qq);
    },
  };
  return set;
}

// ---------------------------------------------------------------------------- string lights
/**
 * String lights on a tree: trees.json `lights` (set per tree by a landscape spec's trees.edit / trees.add, see
 * pipeline/build_landscape.py):
 *   style  'wrap'   strands spiralling up the trunk, along the main limbs and out to the branch tips (default)
 *          'canopy' bulbs draped over the crown (conifers: one strand spiralling round the cone)
 *   colour bulb colour (default warm white #ffd9a0); density: bulbs per metre multiplier (0.3..3, default 1)
 */
export interface TreeLights { style?: 'wrap' | 'canopy'; colour?: string; density?: number }

const BULB_SIZE = 0.07;        // m, glow sprite diameter at the bulb
const BULB_GAIN = 7;           // emissive strength (linear HDR; the bloom pass picks it up)
const POOL_MAX = 4;            // pooled point lights (LampRegistry, C4): one per 64 m cell of lit trees, at most this many

const LIGHT_VERT = /* glsl */ `
uniform float uNight;
uniform float uPx;
attribute vec3 aCol;
attribute float aSeed;
varying vec3 vCol;
#include <fog_pars_vertex>
void main() {
  vec4 mvPosition = modelViewMatrix * vec4( position, 1.0 );
  float on = smoothstep( 0.04, 0.3, uNight );
  float px = ${BULB_SIZE.toFixed(3)} * uPx / max( - mvPosition.z, 0.1 );
  float s = max( px, 1.6 );
  // a sub-pixel bulb's energy spreads over the minimum sprite; the floor keeps strands across a lawn sparkling,
  // and goes away from 150 to 300 m, so from the air a lit tree shows its true brightness, not a white starburst
  float lo = 0.18 * ( 1.0 - smoothstep( 150.0, 300.0, - mvPosition.z ) );
  float fade = clamp( ( px * px ) / ( 1.6 * 1.6 ), lo, 1.0 );
  vCol = aCol * on * fade * ( 0.7 + 0.6 * aSeed );
  gl_Position = projectionMatrix * mvPosition;
  gl_PointSize = on > 0.0 ? s : 0.0;
  if ( on <= 0.0 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );
  #include <fog_vertex>
}`;

const LIGHT_FRAG = /* glsl */ `
varying vec3 vCol;
#include <fog_pars_fragment>
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float d2 = dot( p, p );
  if ( d2 > 1.0 ) discard;
  vec3 c = vCol * exp( - d2 * 3.5 ) * ${BULB_GAIN.toFixed(1)};
#if defined( USE_FOG ) && defined( FOG_EXP2 )
  c *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
#endif
  gl_FragColor = vec4( c, 1.0 );
}`;

const _wAxis = new THREE.Vector3(), _wU = new THREE.Vector3(), _wV = new THREE.Vector3(), _wP = new THREE.Vector3(), _wX = new THREE.Vector3(1, 0, 0);

/**
 * A string-light strand wound round the segment a -> b by hand (world space; radius r0 -> r1 m): bulbs about every
 * `spacing` m, about `pitch` m climbed per turn. The pitch wanders turn to turn, the strand sits a little off the
 * bark here and there, the bulb spacing varies, and on a limb (`sag` m) it droops below the wood between wraps.
 * Shared by the full trees and the low preset's (src/landscape/treeLow.ts).
 */
export function windStrand(a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, pitch: number, spacing: number,
  phase: number, add: (p: THREE.Vector3) => void, rand: () => number, sag = 0) {
  const axis = _wAxis.subVectors(b, a);
  const len = axis.length();
  if (len < 0.05) return;
  axis.divideScalar(len);
  const u = _wU.crossVectors(axis, Math.abs(axis.y) < 0.9 ? UP : _wX).normalize();
  const v = _wV.crossVectors(axis, u);
  let s = 0, ang = phase, turnPitch = pitch * (0.65 + rand() * 0.7), lastTurn = phase;
  while (s <= len) {
    const rad = (r0 + (r1 - r0) * (s / len)) * (1 + (rand() - 0.35) * 0.3);
    const p = _wP.copy(a).addScaledVector(axis, s).addScaledVector(u, Math.cos(ang) * rad).addScaledVector(v, Math.sin(ang) * rad);
    if (sag > 0) p.y -= sag * Math.max(0, -Math.sin(ang)) * (0.5 + rand());
    add(p);
    // each new turn gets its own pitch: wound by hand, not on a lathe
    if (ang - lastTurn > Math.PI * 2) { lastTurn = ang; turnPitch = pitch * (0.65 + rand() * 0.7); }
    const step = spacing * (0.8 + rand() * 0.4);
    const perTurn = Math.hypot(2 * Math.PI * Math.max(rad, 0.01), turnPitch);
    ang += (step / perTurn) * Math.PI * 2;
    s += (step / perTurn) * turnPitch;
  }
}

/** one bulb's colour (pushed to `out`): mini bulbs aren't matched, a spread of brightness, a few dim duds, a warm/cool drift */
export function bulbColour(colour: THREE.Color, rand: () => number, out: number[]) {
  const k = rand() < 0.06 ? 0.25 + rand() * 0.25 : 0.6 + rand() * 0.55;
  const warm = 0.94 + rand() * 0.1;
  out.push(colour.r * k, colour.g * k * warm, colour.b * k * (0.85 + rand() * 0.25) * warm);
}

/**
 * Collects bulbs for every lit tree, in world space, and builds ONE THREE.Points ('trees:lights'): a few
 * thousand vertices, one draw call, never a shadow caster (C2), additive, fading in with uNight (by day the
 * vertex shader emits nothing). Lit trees form one small cluster (a single site), so one tight-bounds object
 * beats a draw per 64 m cell: a deliberate C3 exception whose bounds cover only the lit trees. A few pooled
 * lamp lights come from userData.lightPoints (one per 64 m cell of lit trees), so the lawn gets a warm wash.
 */
class StringLights {
  count = 0;
  trees = 0;
  private readonly pos: number[] = [];
  private readonly col: number[] = [];
  private readonly seed: number[] = [];
  private readonly pools = new Map<string, { x: number; y: number; z: number; n: number }>();
  private readonly tmp = new THREE.Vector3();

  addTree(t: Tree, form: TreeForm, arch: Archetype, m: THREE.Matrix4, r: number, h: number, lit: TreeLights) {
    const rand = rng(hashStr(t.id + 'lights') + 0.123);
    const colour = new THREE.Color(lit.colour && /^#[0-9a-f]{6}$/i.test(lit.colour) ? lit.colour : '#ffd9a0');
    const density = THREE.MathUtils.clamp(lit.density ?? 1, 0.3, 3);
    const style = lit.style ?? 'wrap';
    const n0 = this.count;
    const tr = TRUNK[form];
    const unit = (x: number, y: number, z: number, out: THREE.Vector3) => out.set(x, y, z).applyMatrix4(m);
    const add = (p: THREE.Vector3) => {
      this.pos.push(p.x, p.y, p.z);
      bulbColour(colour, rand, this.col);
      this.seed.push(rand());
      this.count++;
    };
    if (form === 'conifer' || (style === 'canopy' && form === 'columnar')) {
      // one strand spiralling round the cone / column, bottom to top
      const turns = Math.max(3, Math.round(h / 1.1));
      const steps = Math.round((turns * Math.PI * r) / (0.22 / density));
      const top = form === 'conifer' ? 0.96 : 0.92;
      for (let i = 0; i <= steps; i++) {
        const f = i / steps, ang = f * turns * Math.PI * 2;
        const rad = form === 'conifer' ? 1.04 * (1 - f * 0.92) : 0.62;
        add(unit(Math.cos(ang) * rad, 0.1 + f * (top - 0.1), Math.sin(ang) * rad, this.tmp));
      }
    } else if (style === 'canopy') {
      // draped over the crown: a shell just around the crown's ellipsoid, none underneath
      const cy = 0.62, ry = 0.36, c = ry * h;
      const area = 4 * Math.PI * Math.pow((r * r * r * r + 2 * r * r * c * c) / 3, 0.5);
      const n = Math.round(THREE.MathUtils.clamp(area * 1.4, 80, 900) * density);
      for (let i = 0; i < n; i++) {
        const u = rand() * 2 - 1, th = rand() * Math.PI * 2, w = Math.sqrt(1 - u * u);
        if (u < -0.55) continue;
        add(unit(Math.cos(th) * w * 0.98, cy + u * ry * 1.02, Math.sin(th) * w * 0.98, this.tmp));
      }
    } else {
      // wrap: follow the archetype's own wood (trunk, main limbs, some twigs) with a strand wound round each piece
      // by hand: an uneven, fairly open spiral up the trunk, looser along the limbs, only some twigs and those not
      // to their tips. Radii are in unit space, so scale them by the crown radius like the trunk geometry
      const sg = arch.strands;
      const lo = new THREE.Vector3(), hi = new THREE.Vector3();
      for (let i = 0; i < sg.length; i += 8) {
        const trunk = i === 0 || sg[i + 6] >= tr.trunkR * 0.6;
        const twig = sg[i + 6] < tr.trunkR * 0.2;
        // a ladder doesn't reach every twig: most get a strand, some not run out to the tip
        if (twig && rand() > 0.7) continue;
        if (!trunk && !twig && rand() > 0.85) continue;
        const reach = trunk ? 1 : twig ? 0.6 + rand() * 0.4 : 0.8 + rand() * 0.2;
        unit(sg[i], Math.max(sg[i + 1], 0.35 / h), sg[i + 2], lo);
        unit(sg[i] + (sg[i + 3] - sg[i]) * reach, sg[i + 1] + (sg[i + 4] - sg[i + 1]) * reach, sg[i + 2] + (sg[i + 5] - sg[i + 2]) * reach, hi);
        const rr0 = Math.max(sg[i + 6] * r * 1.2, 0.04), rr1 = Math.max(sg[i + 7] * r * 1.2, 0.025);
        // pitch (m climbed per turn) and bulb spacing along the strand (m): open on the trunk, looser on limbs
        const pitch = (trunk ? 0.26 + rand() * 0.16 : twig ? 0.4 + rand() * 0.3 : 0.32 + rand() * 0.2) / density;
        const spacing = (trunk ? 0.15 : twig ? 0.2 : 0.17) / density;
        this.helix(lo, hi, rr0, rr1, pitch, spacing, rand() * 6.28, add, rand, trunk ? 0 : 0.04);
      }
    }
    if (this.count > n0) {
      this.trees++;
      const p = new THREE.Vector3().setFromMatrixPosition(m);
      const key = `${Math.floor(t.x / CHUNK)},${Math.floor(t.y / CHUNK)}`;
      const pool = this.pools.get(key) ?? { x: 0, y: 0, z: 0, n: 0 };
      pool.x += p.x; pool.y += p.y; pool.z += p.z; pool.n++;
      this.pools.set(key, pool);
    }
  }

  /** a hand-wound strand round a -> b (windStrand) */
  private helix(a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, pitch: number, spacing: number, phase: number,
    add: (p: THREE.Vector3) => void, rand: () => number, sag = 0) {
    windStrand(a, b, r0, r1, pitch, spacing, phase, add, rand, sag);
  }

  build(): THREE.Points | null {
    if (!this.count) return null;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    geo.setAttribute('aCol', new THREE.Float32BufferAttribute(this.col, 3));
    geo.setAttribute('aSeed', new THREE.Float32BufferAttribute(this.seed, 1));
    geo.computeBoundingSphere();
    geo.computeBoundingBox();
    const uniforms: Record<string, THREE.IUniform> = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uPx: { value: 500 } }]);
    uniforms.uNight = envUniforms.uNight; // shared: fades with the atmosphere's night factor
    const mat = new THREE.ShaderMaterial({
      name: 'cm-string-lights', uniforms, vertexShader: LIGHT_VERT, fragmentShader: LIGHT_FRAG, fog: true,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const pts = new THREE.Points(geo, mat);
    pts.name = 'trees:lights';
    pts.castShadow = false;
    pts.receiveShadow = false;
    pts.raycast = () => {}; // never picked or collided
    pts.matrixAutoUpdate = false;
    const size = new THREE.Vector2();
    pts.onBeforeRender = (renderer, _scene, camera) => {
      const rt = renderer.getRenderTarget();
      uniforms.uPx.value = (rt ? rt.height : renderer.getDrawingBufferSize(size).y) * camera.projectionMatrix.elements[5] * 0.5;
    };
    pts.userData.lightPoints = [...this.pools.values()].sort((p, q) => q.n - p.n).slice(0, POOL_MAX)
      .map((p) => new THREE.Vector3(p.x / p.n, p.y / p.n + 2.6, p.z / p.n));
    pts.userData.stringLights = { bulbs: this.count, trees: this.trees };
    return pts;
  }
}
