import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { LampHead, LandObject } from '../data';
import { CM_LAMP_DECL, LENS, lensVertex } from '../render/lampChunk';
import type { LampKind } from '../render/lampField';
import { finalizeMaterial, landscapeMaterial } from '../render/materials';
import { batchTwins } from '../render/drawBatch';
import { foliageDepthMaterial, foliageMaterial } from './foliage';
import { freeze, measureStep, onQuality, paint, rng, tile, TILE, tileLOD, type DrawClass, flatNormals, type Ground } from './util';

// campus banners (./banners.ts): their own chunk, requested as this module loads (long before the data is in)
let banners: typeof import('./banners') | null = null;
const bannersReady = import('./banners').then((m) => (banners = m));
// flag cloth on flagpoles (./flags.ts): its own chunk too, requested the same way
let flags: typeof import('./flags') | null = null;
const flagsReady = import('./flags').then((m) => (flags = m));

/**
 * Low-poly street furniture and site objects, instanced per (type, params).
 * Object-local three.js coords: origin at ground, y up, the object's FRONT faces -Z, which the
 * spec `heading` (compass degrees) turns toward: a bench faces where its sitter looks, a sign its
 * readable face, a traffic signal / light pole / goal its arm or field side, stands their field.
 * Each object is split by material kind (hard / emissive / glass / foliage) so lamp heads glow,
 * shelters are glazed and planters are leafy.
 */
export type PartKind = 'hard' | 'emissive' | 'glass' | 'foliage';
const KINDS: PartKind[] = ['hard', 'emissive', 'glass', 'foliage'];

const METAL = '#2c2f33', GALV = '#9a9ea2', WOOD = '#8b6647', CONC = '#bcb7ad', RED = '#c41230', ALU = '#b7bbbf';
const GLOW = LENS.warm, LEAF = '#4a7432';
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);
const ONE = V(1, 1, 1);
const WHITE = new THREE.Color(1, 1, 1);

/** unit cylinders (height 1, no index) by radii, segments and caps: a site has thousands of rails and posts */
const barShapes = new Map<string, Float32Array>();
const _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), _d = new THREE.Vector3();

/** A cylinder from `a` to `b` (radius `r` there, `rTop` at `b`): CylinderGeometry's triangles, positions only. */
function barGeometry(a: THREE.Vector3, b: THREE.Vector3, len: number, rTop: number, r: number, seg: number, open: boolean): THREE.BufferGeometry {
  const key = `${rTop}|${r}|${seg}|${open}`;
  let unit = barShapes.get(key);
  if (!unit) barShapes.set(key, (unit = new THREE.CylinderGeometry(rTop, r, 1, seg, 1, open).toNonIndexed().getAttribute('position').array as Float32Array));
  const e = _m.makeRotationFromQuaternion(_q.setFromUnitVectors(UP, _d.subVectors(b, a).normalize())).elements;
  const f = Math.fround, lo = f(f(-len / 2) + len / 2), hi = f(f(len / 2) + len / 2);
  const out = new Float32Array(unit.length);
  for (let i = 0; i < out.length; i += 3) {
    const x = unit[i], y = unit[i + 1] > 0 ? hi : lo, z = unit[i + 2];
    out[i] = f(e[0] * x + e[4] * y + e[8] * z) + a.x;
    out[i + 1] = f(e[1] * x + e[5] * y + e[9] * z) + a.y;
    out[i + 2] = f(e[2] * x + e[6] * y + e[10] * z) + a.z;
  }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(out, 3));
}

export class Kit {
  readonly parts: Record<PartKind, THREE.BufferGeometry[]> = { hard: [], emissive: [], glass: [], foliage: [] };
  add(geo: THREE.BufferGeometry, colour: string, kind: PartKind = 'hard', m?: THREE.Matrix4) {
    const g = paint(geo, colour);
    if (m) g.applyMatrix4(m);
    this.parts[kind].push(g);
    return this;
  }
  /** box centred at (x, y, z) */
  box(w: number, h: number, d: number, c: string, x = 0, y = 0, z = 0, kind: PartKind = 'hard', ry = 0, rx = 0, rz = 0) {
    const g = new THREE.BoxGeometry(w, h, d);
    if (rx || ry || rz) g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')));
    return this.add(g.translate(x, y, z), c, kind);
  }
  /** vertical cylinder with its base at y */
  cyl(rTop: number, rBot: number, h: number, c: string, x = 0, y = 0, z = 0, seg = 8, kind: PartKind = 'hard') {
    return this.add(new THREE.CylinderGeometry(rTop, rBot, h, seg).translate(x, y + h / 2, z), c, kind);
  }
  /** round bar between two points */
  bar(a: THREE.Vector3, b: THREE.Vector3, r: number, c: string, seg = 6, kind: PartKind = 'hard', r2 = r) {
    const len = a.distanceTo(b);
    if (len < 1e-4) return this;
    return this.add(barGeometry(a, b, len, r2, r, seg, false), c, kind);
  }
  /** continuous round rail through `pts`: inner joints are open tubes, only the two ends are capped */
  rail(pts: THREE.Vector3[], r: number, c: string, seg = 6, kind: PartKind = 'hard') {
    const n = pts.length - 1;
    for (let i = 0; i < n; i++) {
      const a = pts[i], b = pts[i + 1], len = a.distanceTo(b);
      if (len < 1e-4) continue;
      this.add(barGeometry(a, b, len, r, r, seg, i > 0 && i < n - 1), c, kind);
    }
    return this;
  }
  sphere(r: number, c: string, x = 0, y = 0, z = 0, kind: PartKind = 'hard', sx = 1, sy = 1, sz = 1) {
    return this.add(new THREE.SphereGeometry(r, 10, 6).scale(sx, sy, sz).translate(x, y, z), c, kind);
  }
  blob(r: number, c: string, x: number, y: number, z: number, seed: number, sy = 0.8) {
    const g = new THREE.IcosahedronGeometry(r, 1);
    const p = g.getAttribute('position');
    const rand = rng(seed);
    for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) * (0.85 + rand() * 0.3), p.getY(i) * sy, p.getZ(i) * (0.85 + rand() * 0.3));
    return this.add(g.translate(x, y, z), c, 'foliage');
  }
  build(): Partial<Record<PartKind, THREE.BufferGeometry>> {
    const out: Partial<Record<PartKind, THREE.BufferGeometry>> = {};
    for (const k of KINDS) {
      if (!this.parts[k].length) continue;
      const list = this.parts[k].map((g) => {
        const n = g.index ? g.toNonIndexed() : g;
        for (const a of Object.keys(n.attributes)) if (a !== 'position' && a !== 'color') n.deleteAttribute(a);
        return n;
      });
      const g = mergeGeometries(list, false)!;
      flatNormals(g);
      g.computeBoundingSphere();
      out[k] = g;
    }
    return out;
  }
}

/**
 * A Kit for world-space parts (rails, posts, fences): every part goes to the 64 m tile holding the
 * centre of its bounds, and `meshes()` returns one merged mesh per tile with tight bounds.
 */
export class TiledKit extends Kit {
  readonly kits = new Map<string, { i: number; j: number; kit: Kit }>();
  override add(geo: THREE.BufferGeometry, colour: string, kind: PartKind = 'hard', m?: THREE.Matrix4) {
    if (m) geo.applyMatrix4(m);
    geo.computeBoundingBox();
    const b = geo.boundingBox!;
    const [i, j] = tile((b.min.x + b.max.x) / 2, -(b.min.z + b.max.z) / 2);
    const k = `${i},${j}`;
    let t = this.kits.get(k);
    if (!t) this.kits.set(k, (t = { i, j, kit: new Kit() }));
    t.kit.add(geo, colour, kind);
    return this;
  }
  /** one mesh per tile for one part kind, named `${name}:${i},${j}` */
  meshes(name: string, mat: THREE.Material, shadows = true, kind: PartKind = 'hard'): THREE.Mesh[] {
    const out: THREE.Mesh[] = [];
    for (const [k, t] of this.kits) {
      const g = t.kit.build()[kind];
      if (!g) continue;
      const m = new THREE.Mesh(g, mat);
      m.castShadow = shadows;
      m.receiveShadow = true;
      m.name = `${name}:${k}`;
      m.userData.tile = [t.i, t.j];
      out.push(freeze(m, false));
    }
    return out;
  }
}

type Builder = (k: Kit, o: LandObject) => void;


/** post-top lantern: collar, glazed body narrowing downwards between four ribs, eave, two-step cap and finial */
function lantern(k: Kit, y: number, pole = METAL) {
  k.cyl(0.055, 0.1, 0.07, pole, 0, y - 0.02, 0, 6);
  k.cyl(0.135, 0.1, 0.06, pole, 0, y + 0.05, 0, 8);
  k.cyl(0.17, 0.12, 0.43, GLOW, 0, y + 0.11, 0, 8, 'emissive');
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
    k.bar(V(Math.cos(a) * 0.13, y + 0.1, Math.sin(a) * 0.13), V(Math.cos(a) * 0.185, y + 0.55, Math.sin(a) * 0.185), 0.011, pole, 4);
  }
  k.cyl(0.235, 0.235, 0.025, pole, 0, y + 0.54, 0, 8);
  k.cyl(0.1, 0.225, 0.13, pole, 0, y + 0.565, 0, 8);
  k.cyl(0.035, 0.085, 0.07, pole, 0, y + 0.695, 0, 6);
  k.sphere(0.035, pole, 0, y + 0.79, 0);
}

/** cast post foot: plinth, bell and two rings, up to 0.62 m */
function postFoot(k: Kit, c: string, r = 0.15) {
  k.cyl(r * 1.15, r * 1.2, 0.09, c, 0, 0, 0, 8);
  k.cyl(r * 0.72, r, 0.4, c, 0, 0.09, 0, 8);
  k.cyl(r * 0.82, r * 0.82, 0.035, c, 0, 0.49, 0, 8);
  k.cyl(r * 0.5, r * 0.7, 0.09, c, 0, 0.525, 0, 8);
}

/** post-top cylinder: a slim white glass between collar and flat cap (the paths around Morewood) */
function cylinderHead(k: Kit, y: number, c: string) {
  k.cyl(0.1, 0.07, 0.08, c, 0, y - 0.03, 0, 8);
  k.cyl(0.095, 0.095, 0.52, GLOW, 0, y + 0.05, 0, 10, 'emissive');
  k.cyl(0.11, 0.11, 0.09, c, 0, y + 0.57, 0, 10);
}

/** crook arm over a post top at `h`, with a bell-shaped lamp hanging from its end 1.6 m out (-Z): Forbes Ave along campus */
function bellHead(k: Kit, h: number, c: string) {
  const z = -BELL.out;
  k.cyl(0.095, 0.095, 0.08, c, 0, h - 0.04, 0, 8);
  k.cyl(0.012, 0.07, 0.24, c, 0, h + 0.04, 0, 6); // post finial
  k.rail([V(0, h - 0.75, -0.07), V(0, h - 0.1, -0.2), V(0, h + 0.5, -0.55), V(0, h + 0.9, -1.0), V(0, h + 1.08, z)], 0.04, c, 6);
  k.cyl(0.01, 0.05, 0.3, c, 0, h + 1.1, z, 6);
  k.cyl(0.09, 0.12, 0.2, c, 0, h + 0.9, z, 8);
  k.cyl(0.12, 0.17, 0.32, c, 0, h + 0.58, z, 10);
  k.cyl(0.17, 0.3, 0.16, c, 0, h + 0.42, z, 10);
  k.cyl(0.2, 0.09, 0.14, LENS.led, 0, h + 0.28, z, 10, 'emissive');
}
/** the bell's lens: metres out from the post and above its top */
const BELL = { out: 1.6, up: 0.33 };

/**
 * Lamp heads seen in Street View (Nov 2024), for lamps whose spec has no `head` of its own: `x0, x1, y0, y1` in map metres.
 * Only the stretch that the pictures show; the other lamps keep the plain form of their type.
 */
const SEEN_HEADS: { type: string; head: LampHead; box: readonly [number, number, number, number] }[] = [
  { type: 'light_post_tall', head: 'bell', box: [75, 250, -65, -25] },
  { type: 'lamp', head: 'cylinder', box: [210, 250, 15, 80] },
];
export function headOf(o: LandObject): LampHead | undefined {
  return o.head ?? SEEN_HEADS.find(({ type, box: [x0, x1, y0, y1] }) => o.type === type && o.x >= x0 && o.x <= x1 && o.y >= y0 && o.y <= y1)?.head;
}

/** street-light head on the end of an arm, facing -Z: slim housing thinning to the tip, sensor on top, flat lens below */
function cobraHead(k: Kit, y: number, z: number, c: string, lens: string, s = 1) {
  k.box(0.3 * s, 0.11 * s, 0.36 * s, c, 0, y, z + 0.2 * s);
  k.box(0.36 * s, 0.075 * s, 0.46 * s, c, 0, y - 0.005, z - 0.18 * s);
  k.cyl(0.035 * s, 0.035 * s, 0.05 * s, '#4a4d50', 0, y + 0.05 * s, z + 0.2 * s, 6);
  k.box(0.29 * s, 0.02, 0.4 * s, lens, 0, y - 0.05 * s, z - 0.18 * s, 'emissive');
}

function signalHead(k: Kit, x: number, y: number, z: number, face: 1 | -1 = 1) {
  k.box(0.3, 1.0, 0.28, '#1c1d1f', x, y, z);
  k.box(0.44, 1.14, 0.03, '#1c1d1f', x - face * 0.15, y, z, 'hard', Math.PI / 2); // backplate
  const lens = ['#ff3b2f', '#ffb21f', '#3cff7a'];
  lens.forEach((c, i) => {
    k.add(new THREE.CylinderGeometry(0.1, 0.1, 0.03, 10).rotateZ(Math.PI / 2).translate(x + face * 0.155, y + 0.32 - i * 0.32, z), c, 'emissive');
    k.box(0.12, 0.05, 0.24, '#1c1d1f', x + face * 0.2, y + 0.43 - i * 0.32, z); // visor
  });
}

const OBJECTS: Record<string, Builder> = {
  bench: (k, o) => {
    const c = o.colour ?? WOOD, L = 1.8;
    for (let i = 0; i < 5; i++) k.box(L, 0.035, 0.075, c, 0, 0.44, -0.2 + i * 0.095);
    for (let i = 0; i < 3; i++) k.box(L, 0.075, 0.03, c, 0, 0.58 + i * 0.11, 0.24 + i * 0.025, 'hard', 0, -0.2);
    for (const x of [-0.78, 0.78]) {
      k.box(0.05, 0.44, 0.05, METAL, x, 0.22, -0.2);
      k.box(0.05, 0.44, 0.05, METAL, x, 0.22, 0.2);
      k.box(0.05, 0.05, 0.5, METAL, x, 0.41, 0);
      k.bar(V(x, 0.42, 0.22), V(x, 0.88, 0.3), 0.025, METAL, 5);
      k.box(0.06, 0.04, 0.48, METAL, x, 0.64, -0.02);
      k.bar(V(x, 0.42, -0.22), V(x, 0.64, -0.24), 0.02, METAL, 5);
    }
  },
  bench_backless: (k, o) => {
    const c = o.colour ?? WOOD, L = 1.8;
    for (let i = 0; i < 4; i++) k.box(L, 0.035, 0.08, c, 0, 0.44, -0.16 + i * 0.105);
    for (const x of [-0.7, 0.7]) { k.box(0.08, 0.42, 0.36, METAL, x, 0.21, 0); }
  },
  table: (k, o) => {
    k.cyl(0.45, 0.45, 0.035, o.colour ?? METAL, 0, 0.72, 0, 20);
    k.cyl(0.035, 0.035, 0.72, METAL, 0, 0, 0, 6);
    k.box(0.6, 0.03, 0.06, METAL, 0, 0.015, 0);
    k.box(0.06, 0.03, 0.6, METAL, 0, 0.015, 0);
  },
  chair: (k, o) => {
    const c = o.colour ?? METAL;
    for (let i = 0; i < 4; i++) k.box(0.42, 0.02, 0.08, c, 0, 0.45, -0.16 + i * 0.105);
    for (let i = 0; i < 2; i++) k.box(0.4, 0.06, 0.02, c, 0, 0.66 + i * 0.13, 0.22, 'hard', 0, -0.12);
    for (const [x, z] of [[-0.19, -0.19], [0.19, -0.19], [-0.19, 0.19], [0.19, 0.19]]) k.box(0.025, 0.45, 0.025, c, x, 0.225, z);
    for (const x of [-0.19, 0.19]) k.bar(V(x, 0.45, 0.2), V(x, 0.88, 0.25), 0.012, c, 4);
  },
  cafe_set: (k, o) => {
    OBJECTS.table(k, o);
    const n = Math.round(o.count ?? 4);
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const sub = new Kit();
      OBJECTS.chair(sub, o);
      const m = new THREE.Matrix4().compose(V(Math.sin(a) * 0.72, 0, Math.cos(a) * 0.72), new THREE.Quaternion().setFromAxisAngle(UP, a), V(1, 1, 1));
      for (const g of sub.parts.hard) k.parts.hard.push(g.applyMatrix4(m));
    }
  },
  picnic_table: (k, o) => {
    const c = o.colour ?? WOOD;
    for (let i = 0; i < 5; i++) k.box(1.8, 0.04, 0.14, c, 0, 0.76, -0.32 + i * 0.16);
    for (const z of [-0.62, 0.62]) for (let i = 0; i < 2; i++) k.box(1.8, 0.04, 0.13, c, 0, 0.45, z + (i - 0.5) * 0.14);
    for (const x of [-0.65, 0.65]) {
      k.bar(V(x, 0, -0.55), V(x, 0.74, 0.05), 0.035, c, 4);
      k.bar(V(x, 0, 0.55), V(x, 0.74, -0.05), 0.035, c, 4);
      k.box(0.06, 0.06, 1.5, c, x, 0.4, 0);
    }
  },
  umbrella: (k, o) => {
    k.cyl(0.025, 0.025, 2.4, METAL, 0, 0, 0, 6);
    k.add(new THREE.ConeGeometry(1.3, 0.42, 8, 1, false).translate(0, 2.36, 0), o.colour ?? RED);
    for (let i = 0; i < 8; i++) { const a = (i / 8) * Math.PI * 2 + Math.PI / 8; k.bar(V(0, 2.0, 0), V(Math.cos(a) * 1.1, 2.2, Math.sin(a) * 1.1), 0.01, METAL, 3); }
    k.cyl(0.25, 0.3, 0.1, '#3d3f42', 0, 0, 0, 10);
  },
  lamp: (k, o) => {
    const h = o.height ?? 3.8, c = o.colour ?? METAL;
    postFoot(k, c);
    k.cyl(0.048, 0.065, h - 0.6, c, 0, 0.6, 0, 8);
    if (o.head === 'cylinder') cylinderHead(k, h, c); else lantern(k, h, c);
  },
  lamp_double: (k, o) => {
    const h = o.height ?? 4.2, c = o.colour ?? METAL;
    postFoot(k, c);
    k.cyl(0.052, 0.07, h - 0.4, c, 0, 0.55, 0, 10);
    k.bar(V(-0.6, h + 0.1, 0), V(0.6, h + 0.1, 0), 0.03, c, 6);
    for (const x of [-0.6, 0.6]) { const sub = new Kit(); lantern(sub, 0, c); for (const kd of KINDS) for (const g of sub.parts[kd]) k.parts[kd].push(g.translate(x, h - 0.45, 0)); }
  },
  light_post_tall: (k, o) => {
    const h = o.height ?? 9, bell = o.head === 'bell', c = o.colour ?? (bell ? METAL : '#5b5f63');
    k.cyl(0.22, 0.25, 0.6, CONC, 0, -0.1, 0, 8);
    k.cyl(0.075, 0.13, h, c, 0, 0.5, 0, 8);
    if (bell) { bellHead(k, h + 0.5, c); return; }
    k.bar(V(0, h + 0.3, 0), V(0, h + 0.75, -0.7), 0.06, c, 6);
    k.bar(V(0, h + 0.75, -0.7), V(0, h + 0.82, -2.2), 0.055, c, 6);
    k.box(0.02, 0.22, 0.12, '#4a4d50', 0.125, 1.0, 0); // hand hole
    cobraHead(k, h + 0.8, -2.55, c, LENS.led, 1.15);
  },
  bollard: (k, o) => {
    const c = o.colour ?? '#34373a';
    k.cyl(0.11, 0.12, 0.82, c, 0, 0, 0, 10);
    k.sphere(0.11, c, 0, 0.82, 0, 'hard', 1, 0.45, 1);
    k.cyl(0.115, 0.115, 0.05, '#c9cbcc', 0, 0.68, 0, 10);
  },
  bollard_light: (k, o) => {
    const c = o.colour ?? '#34373a';
    k.cyl(0.1, 0.11, 0.75, c, 0, 0, 0, 10);
    k.cyl(0.085, 0.085, 0.14, GLOW, 0, 0.75, 0, 10, 'emissive');
    k.cyl(0.085, 0.112, 0.014, c, 0, 0.815, 0, 10); // louvre
    k.cyl(0.1, 0.115, 0.05, c, 0, 0.89, 0, 10);
    k.cyl(0.04, 0.1, 0.025, c, 0, 0.94, 0, 10);
  },
  field_light: (k, o) => {
    const h = o.height ?? 24, c = o.colour ?? '#8d9296';
    k.cyl(0.45, 0.5, 0.7, CONC, 0, -0.2, 0, 10);
    k.cyl(0.17, 0.3, h, c, 0, 0.5, 0, 10);
    for (let r = 0; r < 3; r++) {
      const y = h + 0.3 + r * 0.75;
      k.box(3.4, 0.08, 0.08, c, 0, y + 0.3, 0);
      for (let i = 0; i < 4; i++) {
        const x = -1.2 + i * 0.8;
        k.box(0.55, 0.55, 0.35, '#5a5e62', x, y, -0.25, 'hard', 0, 0.35);
        k.box(0.58, 0.02, 0.3, '#5a5e62', x, y + 0.24, -0.5, 'hard', 0, 0.35); // visor
        k.box(0.48, 0.48, 0.02, LENS.sports, x, y - 0.06, -0.44, 'emissive', 0, 0.35);
      }
    }
  },
  utility_pole: (k, o) => {
    const h = o.height ?? 11, c = '#6a5440';
    k.cyl(0.12, 0.16, h, c, 0, -0.3, 0, 8);
    k.box(2.4, 0.1, 0.12, c, 0, h - 0.8, 0);
    for (const x of [-1.05, 0, 1.05]) k.cyl(0.04, 0.05, 0.16, '#c9c4bb', x, h - 0.75, 0, 6);
    k.cyl(0.25, 0.25, 0.9, '#7d8487', 0, h - 3.4, 0.3, 10);
    if (o.light === false) return; // a bare pole: no cobra-head street light
    k.bar(V(0, h - 3, 0), V(0, h - 2.6, -1.8), 0.04, GALV, 5);
    cobraHead(k, h - 2.62, -2.0, '#7d8487', LENS.sodium);
  },
  /** pole, truck + gilt ball finial and base; the cloth (US flag by default, `flag`) is animated in ./flags.ts */
  flagpole: (k, o) => {
    const h = o.height ?? 10;
    k.cyl(0.04, 0.09, h, '#d6d6d6', 0, 0, 0, 8);
    k.cyl(0.055, 0.055, 0.07, '#c9cbcc', 0, h - 0.02, 0, 8);
    k.sphere(0.08, '#d8b23a', 0, h + 0.13, 0);
    k.cyl(0.35, 0.4, 0.15, CONC, 0, 0, 0, 10);
  },
  emergency_phone: (k, o) => {
    const c = o.colour ?? '#2a2d33';
    k.box(0.32, 2.4, 0.32, c, 0, 1.2, 0);
    k.box(0.26, 0.4, 0.02, '#e8c41a', 0, 1.35, -0.17);
    k.cyl(0.13, 0.13, 0.25, '#3a7bff', 0, 2.4, 0, 10, 'emissive');
    k.sphere(0.13, c, 0, 2.66, 0, 'hard', 1, 0.5, 1);
  },
  fire_hydrant: (k, o) => {
    const c = o.colour ?? '#d6a51c';
    k.cyl(0.15, 0.17, 0.08, c, 0, 0, 0, 10);
    k.cyl(0.12, 0.13, 0.5, c, 0, 0.08, 0, 10);
    k.sphere(0.13, c, 0, 0.6, 0, 'hard', 1, 0.6, 1);
    k.cyl(0.03, 0.04, 0.09, '#3b3e42', 0, 0.66, 0, 5);
    for (const x of [-1, 1]) k.add(new THREE.CylinderGeometry(0.045, 0.045, 0.12, 8).rotateZ(Math.PI / 2).translate(x * 0.16, 0.42, 0), '#3b3e42');
    k.add(new THREE.CylinderGeometry(0.06, 0.06, 0.1, 8).rotateX(Math.PI / 2).translate(0, 0.4, -0.15), '#3b3e42');
  },
  traffic_signal: (k, o) => {
    const L = o.length ?? 7, c = o.colour ?? '#5c6064';
    k.cyl(0.4, 0.4, 0.3, CONC, 0, -0.1, 0, 10);
    k.cyl(0.13, 0.17, 6.8, c, 0, 0.2, 0, 10);
    k.bar(V(0, 6.2, 0), V(0, 6.35, -L), 0.08, c, 6, 'hard', 0.05);
    k.bar(V(0, 5.3, 0), V(0, 6.2, -L * 0.35), 0.035, c, 5);
    signalHead(k, 0, 5.6, -L * 0.55);
    signalHead(k, 0, 5.6, -L * 0.95);
    if (o.blade !== false) k.box(0.02, 0.25, 1.4, '#1f57a4', 0.12, 6.15, -L * 0.25); // street-name blade (text: render/text.ts)
    k.box(0.3, 0.42, 0.25, '#1c1d1f', 0.18, 2.9, 0);
    k.box(0.02, 0.3, 0.2, '#ff8a2a', 0.34, 2.9, 0, 'emissive');
    k.box(0.12, 0.18, 0.1, '#e6c11c', 0.14, 1.1, 0);
  },
  ped_signal: (k, o) => {
    const c = o.colour ?? '#5c6064';
    k.cyl(0.07, 0.09, 3.2, c, 0, 0, 0, 8);
    k.box(0.36, 0.42, 0.26, '#1c1d1f', 0, 2.6, -0.2);
    k.box(0.28, 0.32, 0.02, '#ff8a2a', 0, 2.6, -0.34, 'emissive');
    k.box(0.12, 0.18, 0.1, '#e6c11c', 0, 1.1, -0.1);
  },
  street_sign: (k) => {
    // Pittsburgh street-name blades are blue (the wording is drawn by src/render/text.ts)
    k.box(0.06, 3.3, 0.06, GALV, 0, 1.65, 0);
    k.box(0.9, 0.18, 0.02, '#1f57a4', 0, 3.1, 0);
    k.box(0.02, 0.18, 0.9, '#1f57a4', 0, 3.32, 0);
  },
  stop_sign: (k) => {
    k.box(0.06, 2.4, 0.06, GALV, 0, 1.2, 0);
    k.add(new THREE.CylinderGeometry(0.39, 0.39, 0.015, 8).rotateX(Math.PI / 2).rotateZ(Math.PI / 8).translate(0, 2.1, -0.04), '#f2f2f2');
    k.add(new THREE.CylinderGeometry(0.36, 0.36, 0.02, 8).rotateX(Math.PI / 2).rotateZ(Math.PI / 8).translate(0, 2.1, -0.05), '#c0141c');
  },
  sign: (k, o) => {
    k.box(0.07, 2.2, 0.07, METAL, 0, 1.1, 0);
    k.box(0.9, 0.6, 0.05, o.colour ?? RED, 0, 1.9, -0.05);
  },
  plaque: (k, o) => {
    // bronze plate: on a stone pedestal, or wall-mounted at `height` (centre above the ground)
    if (o.height != null) { k.box(0.62, 0.47, 0.02, '#5a4126', 0, o.height, 0); return; }
    k.box(0.5, 0.7, 0.3, '#a9a49a', 0, 0.35, 0);
    k.box(0.44, 0.32, 0.03, '#5a4126', 0, 0.78, -0.15);
  },
  /** building lettering: the letters are all text (src/render/text.ts), no geometry of its own */
  lettering: () => {},
  /** banner brackets (+ a post where the data has no lamp); fabric: ./banners.ts */
  banner: (k, o) => banners?.bannerKit(k, o, OBJECTS.lamp),
  parking_meter: (k) => {
    k.cyl(0.04, 0.045, 1.05, '#55595d', 0, 0, 0, 6);
    k.box(0.24, 0.42, 0.18, '#4a4e52', 0, 1.25, 0);
    k.box(0.14, 0.1, 0.02, '#9ad1ff', 0, 1.35, -0.1, 'emissive');
    k.sphere(0.12, '#4a4e52', 0, 1.46, 0, 'hard', 1, 0.5, 0.75);
  },
  newspaper_box: (k, o) => {
    const c = o.colour ?? '#2a58a0';
    k.box(0.5, 0.75, 0.45, c, 0, 0.62, 0);
    k.box(0.4, 0.3, 0.02, '#c8d6de', 0, 0.75, -0.23, 'glass');
    for (const x of [-0.2, 0.2]) k.box(0.04, 0.25, 0.4, METAL, x, 0.125, 0);
  },
  mailbox: (k) => {
    const c = '#22458e';
    k.box(0.5, 0.75, 0.5, c, 0, 0.62, 0);
    k.add(new THREE.CylinderGeometry(0.25, 0.25, 0.5, 12, 1, false, 0, Math.PI).rotateZ(Math.PI / 2).rotateY(Math.PI / 2).translate(0, 1.0, 0), c);
    for (const [x, z] of [[-0.22, -0.22], [0.22, -0.22], [-0.22, 0.22], [0.22, 0.22]]) k.box(0.04, 0.25, 0.04, c, x, 0.125, z);
  },
  bus_stop_pole: (k) => {
    k.box(0.07, 3.0, 0.07, GALV, 0, 1.5, 0);
    k.box(0.45, 0.6, 0.02, '#1c4c8c', 0, 2.6, -0.05);
    k.box(0.45, 0.12, 0.022, '#f4f4f4', 0, 2.4, -0.05);
    k.box(0.25, 0.45, 0.06, '#2a2d30', 0, 1.6, -0.06);
  },
  bus_shelter: (k, o) => {
    const [w, d, h] = o.size ?? [3.6, 1.6, 2.5];
    const c = METAL;
    for (const [x, z] of [[-w / 2, -d / 2], [w / 2, -d / 2], [-w / 2, d / 2], [w / 2, d / 2]]) k.box(0.07, h, 0.07, c, x, h / 2, z);
    k.box(w + 0.3, 0.08, d + 0.3, c, 0, h + 0.04, 0);
    k.box(w + 0.32, 0.06, d + 0.32, '#c9ccce', 0, h + 0.1, 0);
    k.box(w, h - 0.3, 0.02, '#cfe0ea', 0, h / 2 + 0.1, d / 2, 'glass');
    k.box(0.02, h - 0.3, d, '#cfe0ea', -w / 2, h / 2 + 0.1, 0, 'glass');
    k.box(0.12, 1.9, d * 0.8, METAL, w / 2, 1.15, 0);
    k.box(0.02, 1.7, d * 0.7, '#f3efe2', w / 2 - 0.07, 1.15, 0, 'emissive');
    k.box(w * 0.6, 0.05, 0.35, ALU, -0.2, 0.46, d / 2 - 0.25);
    for (const x of [-w * 0.25, w * 0.1]) k.box(0.05, 0.45, 0.3, c, x, 0.22, d / 2 - 0.25);
  },
  electrical_box: (k, o) => {
    const [w, d, h] = o.size ?? [0.9, 0.5, 1.3];
    k.box(w + 0.15, 0.1, d + 0.15, CONC, 0, 0.05, 0);
    k.box(w, h, d, o.colour ?? '#6f7b68', 0, 0.1 + h / 2, 0);
    k.box(w + 0.04, 0.04, d + 0.04, o.colour ?? '#6f7b68', 0, 0.12 + h, 0);
  },
  tree_grate: (k) => {
    const c = '#2a2a2a';
    for (const s of [-1, 1]) { k.box(1.2, 0.03, 0.08, c, 0, 0.015, s * 0.56); k.box(0.08, 0.03, 1.2, c, s * 0.56, 0.015, 0); }
    for (let i = 0; i < 6; i++) { const x = -0.45 + i * 0.18; if (Math.abs(x) > 0.15) k.box(0.03, 0.025, 1.04, c, x, 0.012, 0); }
  },
  wheel_stop: (k) => { k.box(1.8, 0.12, 0.16, '#b9b4a8', 0, 0.06, 0); },
  manhole: (k) => { k.cyl(0.33, 0.33, 0.02, '#35363a', 0, 0, 0, 16); },
  drain: (k) => {
    k.box(0.9, 0.02, 0.45, '#3a3b3d', 0, 0.01, 0);
    for (let i = 0; i < 7; i++) k.box(0.04, 0.025, 0.38, '#1c1d1e', -0.36 + i * 0.12, 0.012, 0);
  },
  trash: (k, o) => {
    const c = o.colour ?? '#25282b';
    k.cyl(0.32, 0.32, 0.06, c, 0, 0.02, 0, 16);
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * Math.PI * 2;
      k.box(0.05, 0.86, 0.025, c, Math.cos(a) * 0.3, 0.47, Math.sin(a) * 0.3, 'hard', -a + Math.PI / 2);
    }
    k.cyl(0.31, 0.31, 0.05, c, 0, 0.88, 0, 16);
    k.cyl(0.33, 0.33, 0.04, c, 0, 0.36, 0, 16);
    k.add(new THREE.SphereGeometry(0.33, 16, 6, 0, Math.PI * 2, 0, Math.PI / 2).scale(1, 0.35, 1).translate(0, 0.92, 0), c);
    k.cyl(0.16, 0.16, 0.04, '#0f1011', 0, 1.0, 0, 12);
  },
  recycling: (k, o) => {
    OBJECTS.trash(k, { ...o, colour: o.colour ?? '#25282b' });
    k.cyl(0.335, 0.335, 0.1, '#2860b0', 0, 0.78, 0, 16);
    k.add(new THREE.SphereGeometry(0.335, 16, 6, 0, Math.PI * 2, 0, Math.PI / 2).scale(1, 0.36, 1).translate(0, 0.925, 0), '#2860b0');
  },
  trash_recycling: (k, o) => {
    for (const [x, t] of [[-0.36, 'trash'], [0.36, 'recycling']] as const) {
      const sub = new Kit();
      OBJECTS[t](sub, o);
      for (const kd of KINDS) for (const g of sub.parts[kd]) k.parts[kd].push(g.translate(x, 0, 0));
    }
    k.box(1.4, 0.05, 0.1, '#25282b', 0, 0.55, 0.34);
  },
  bike_rack: (k, o) => {
    const n = Math.round(o.count ?? 3), c = o.colour ?? GALV;
    for (let i = 0; i < n; i++) {
      const x = (i - (n - 1) / 2) * 0.9;
      k.add(new THREE.TorusGeometry(0.3, 0.025, 6, 12, Math.PI).translate(x, 0.55, 0), c);
      k.bar(V(x - 0.3, 0, 0), V(x - 0.3, 0.55, 0), 0.025, c, 6);
      k.bar(V(x + 0.3, 0, 0), V(x + 0.3, 0.55, 0), 0.025, c, 6);
    }
  },
  bike_repair_station: (k) => {
    k.box(0.25, 1.5, 0.2, RED, 0, 0.75, 0);
    k.box(0.6, 0.05, 0.05, METAL, 0, 1.42, -0.12);
    for (let i = 0; i < 5; i++) k.box(0.02, 0.2, 0.01, GALV, -0.08 + i * 0.04, 1.05, -0.11);
    k.cyl(0.05, 0.06, 0.8, METAL, 0.45, 0, 0, 8);
    k.box(0.12, 0.1, 0.12, '#c8cbcd', 0.45, 0.85, 0);
  },
  planter: (k, o) => {
    const [w, d, h] = o.size ?? [1.2, 1.2, 0.6];
    k.box(w, h, d, CONC, 0, h / 2, 0);
    k.box(w + 0.06, 0.06, d + 0.06, '#c9c4ba', 0, h, 0);
    k.box(w - 0.12, 0.02, d - 0.12, '#4a3527', 0, h + 0.02, 0);
    const n = Math.max(1, Math.round((w * d) / 0.6));
    const rand = rng(w * 13 + d * 7);
    for (let i = 0; i < n; i++) k.blob(0.38 + rand() * 0.15, LEAF, (rand() - 0.5) * (w - 0.5), h + 0.3, (rand() - 0.5) * (d - 0.5), rand() * 100);
  },
  planter_round: (k, o) => {
    const [dia, , h0] = o.size ?? [1.0, 1.0, 0.7];
    const h = h0 || 0.7;
    k.cyl(dia / 2, dia / 2 - 0.08, h, CONC, 0, 0, 0, 16);
    k.cyl(dia / 2 + 0.03, dia / 2 + 0.03, 0.05, '#c9c4ba', 0, h - 0.02, 0, 16);
    k.blob(dia * 0.42, LEAF, 0, h + dia * 0.25, 0, dia * 31);
  },
  shrub: (k, o) => { k.blob(0.6, o.colour ?? LEAF, 0, 0.42, 0, 3); k.blob(0.42, o.colour ?? LEAF, 0.3, 0.38, 0.15, 7); },
  boulder: (k) => {
    const g = new THREE.IcosahedronGeometry(0.6, 1);
    const p = g.getAttribute('position');
    const rand = rng(0.37);
    for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) * (0.85 + rand() * 0.3), p.getY(i) * 0.65, p.getZ(i) * (0.8 + rand() * 0.3));
    k.add(g.translate(0, 0.22, 0), '#8c877e');
  },
  sculpture: (k) => {
    k.box(0.8, 0.5, 0.8, CONC, 0, 0.25, 0);
    k.add(new THREE.TorusKnotGeometry(0.4, 0.12, 48, 6).translate(0, 1.2, 0), '#8f8a84');
  },
  fountain: (k, o) => {
    const dia = o.size?.[0] ?? 6, r = dia / 2;
    k.add(new THREE.CylinderGeometry(r, r + 0.05, 0.5, 32, 1, true).translate(0, 0.25, 0), CONC);
    k.add(new THREE.CylinderGeometry(r - 0.3, r - 0.3, 0.45, 32, 1, true).translate(0, 0.25, 0), '#a9a49a');
    k.add(new THREE.RingGeometry(r - 0.3, r + 0.05, 32).rotateX(-Math.PI / 2).translate(0, 0.5, 0), '#cbc6bc');
    k.add(new THREE.CircleGeometry(r - 0.3, 32).rotateX(-Math.PI / 2).translate(0, 0.05, 0), '#3d4a52');
    k.add(new THREE.CircleGeometry(r - 0.3, 32).rotateX(-Math.PI / 2).translate(0, 0.38, 0), '#6f9fb8', 'glass');
    k.cyl(0.3, 0.4, 1.1, CONC, 0, 0, 0, 12);
    k.cyl(Math.min(r * 0.35, 1.0), 0.3, 0.2, CONC, 0, 1.1, 0, 16);
    k.add(new THREE.ConeGeometry(0.12, 1.2, 8).translate(0, 1.9, 0), '#d8ecf5', 'glass');
  },
  drinking_fountain: (k) => {
    k.box(0.3, 0.85, 0.3, '#5a5e62', 0, 0.425, 0);
    k.box(0.45, 0.12, 0.4, '#8e9397', 0, 0.9, -0.05);
  },
  kiosk: (k, o) => {
    const [w, d, h] = o.size ?? [3, 2.2, 2.6];
    k.box(w, h - 0.2, d, '#d9d4c8', 0, (h - 0.2) / 2, 0);
    k.box(w * 0.8, 0.9, 0.02, '#cfe0ea', 0, 1.6, -d / 2 - 0.01, 'glass');
    k.box(w * 0.85, 0.06, 0.3, '#8e8a82', 0, 1.05, -d / 2 - 0.1);
    k.box(w + 0.6, 0.15, d + 0.6, o.colour ?? RED, 0, h, 0);
  },
  tent: (k, o) => {
    const [w, d, h] = o.size ?? [3, 3, 2.6];
    for (const [x, z] of [[-w / 2, -d / 2], [w / 2, -d / 2], [-w / 2, d / 2], [w / 2, d / 2]]) k.box(0.05, h, 0.05, '#c6c6c6', x, h / 2, z);
    k.add(new THREE.ConeGeometry(Math.SQRT1_2, 1, 4, 1, true).rotateY(Math.PI / 4).scale(w, Math.min(w, d) * 0.3, d).translate(0, h + Math.min(w, d) * 0.15, 0), o.colour ?? '#f2f2ee');
    for (const s of [-1, 1]) { k.box(w, 0.25, 0.01, o.colour ?? '#f2f2ee', 0, h - 0.12, s * d / 2); k.box(0.01, 0.25, d, o.colour ?? '#f2f2ee', s * w / 2, h - 0.12, 0); }
  },
  pergola: (k, o) => {
    const [w, d, h] = o.size ?? [6, 3, 2.8];
    const c = o.colour ?? '#7b5c44';
    const nx = Math.max(2, Math.round(w / 2.5) + 1);
    for (let i = 0; i < nx; i++) for (const s of [-1, 1]) k.box(0.18, h, 0.18, c, -w / 2 + (i / (nx - 1)) * w, h / 2, s * d / 2);
    for (const s of [-1, 1]) k.box(w + 0.6, 0.25, 0.1, c, 0, h + 0.1, s * (d / 2));
    for (let x = -w / 2; x <= w / 2 + 1e-3; x += 0.5) k.box(0.06, 0.18, d + 0.7, c, x, h + 0.3, 0);
  },
  canopy: (k, o) => {
    const [w, d, h] = o.size ?? [6, 4, 3];
    const c = o.colour ?? '#6c7175';
    const nx = Math.max(2, Math.round(w / 4) + 1);
    for (let i = 0; i < nx; i++) for (const s of [-1, 1]) k.box(0.15, h, 0.15, c, -w / 2 + 0.3 + (i / (nx - 1)) * (w - 0.6), h / 2, s * (d / 2 - 0.3));
    k.box(w, 0.22, d, c, 0, h + 0.11, 0);
    k.box(w * 0.98, 0.02, d * 0.98, '#e8e8e4', 0, h - 0.01, 0);
  },
  info_board: (k, o) => {
    for (const x of [-0.65, 0.65]) k.box(0.08, 2.2, 0.08, METAL, x, 1.1, 0);
    k.box(1.2, 1.0, 0.06, '#e8e4da', 0, 1.45, 0);
    k.box(1.24, 0.22, 0.08, o.colour ?? RED, 0, 2.06, 0);
  },
  stands: (k, o) => {
    // concrete tiered stands, front (field side) toward -Z
    const [w, d, h] = o.size ?? [20, 8, 4];
    const rows = Math.max(2, Math.round(o.rows ?? d / 0.8));
    const rd = d / rows, rh = h / rows;
    for (let r = 0; r < rows; r++) {
      const z0 = -d / 2 + r * rd;
      k.box(w, (r + 1) * rh, rd, CONC, 0, ((r + 1) * rh) / 2, z0 + rd / 2);
      k.box(w - 0.6, 0.06, 0.32, o.colour ?? ALU, 0, (r + 1) * rh + 0.4, z0 + rd * 0.65);
      for (let x = -w / 2 + 1.5; x < w / 2 - 1; x += 3) k.box(0.06, 0.4, 0.06, GALV, x, (r + 1) * rh + 0.2, z0 + rd * 0.65);
    }
    k.box(w, 1.1, 0.15, CONC, 0, h + 0.55, d / 2 - 0.08);
    k.bar(V(-w / 2, 1.0, -d / 2 + 0.05), V(w / 2, 1.0, -d / 2 + 0.05), 0.03, GALV);
    for (let x = -w / 2; x <= w / 2; x += 2) k.bar(V(x, rh, -d / 2 + 0.05), V(x, 1.0, -d / 2 + 0.05), 0.025, GALV, 4);
    for (const s of [-1, 1]) k.bar(V(s * w / 2, rh + 0.9, -d / 2), V(s * w / 2, h + 0.9, d / 2), 0.03, GALV);
  },
  bleachers: (k, o) => {
    const [w, d, h] = o.size ?? [10, 4, 2];
    const rows = Math.max(2, Math.round(o.rows ?? d / 0.6));
    const rd = d / rows, rh = h / rows;
    for (let r = 0; r < rows; r++) {
      const z = -d / 2 + (r + 0.5) * rd;
      k.box(w, 0.05, 0.28, o.colour ?? ALU, 0, (r + 1) * rh + 0.1, z + rd * 0.15);
      k.box(w, 0.03, 0.25, '#9ea2a6', 0, (r + 0.5) * rh + 0.05, z - rd * 0.25);
    }
    for (let x = -w / 2 + 0.3; x <= w / 2 - 0.29; x += Math.max(1.8, (w - 0.6) / Math.ceil((w - 0.6) / 2.2))) {
      k.bar(V(x, 0, -d / 2), V(x, rh + 0.1, -d / 2), 0.04, GALV, 4);
      k.bar(V(x, 0, d / 2), V(x, h + 0.1, d / 2), 0.045, GALV, 4);
      k.bar(V(x, rh, -d / 2), V(x, h + 0.08, d / 2), 0.04, GALV, 4);
      k.bar(V(x, 0, -d / 2), V(x, h * 0.7, d / 2), 0.03, GALV, 4);
    }
    k.bar(V(-w / 2, h + 1.1, d / 2), V(w / 2, h + 1.1, d / 2), 0.03, GALV);
    k.bar(V(-w / 2, h + 0.55, d / 2), V(w / 2, h + 0.55, d / 2), 0.025, GALV);
    for (const s of [-1, 1]) k.bar(V(s * w / 2, h + 0.1, d / 2), V(s * w / 2, h + 1.1, d / 2), 0.03, GALV);
  },
  goal_post: (k, o) => {
    const c = o.colour ?? '#f2c81a';
    k.cyl(0.12, 0.14, 3.05, c, 0, 0, 1.6, 10);
    k.bar(V(0, 3.05, 1.6), V(0, 3.05, 0), 0.1, c, 8);
    k.bar(V(-2.82, 3.05, 0), V(2.82, 3.05, 0), 0.08, c, 8);
    for (const x of [-2.82, 2.82]) k.bar(V(x, 3.0, 0), V(x, 9.1, 0), 0.06, c, 8);
    k.cyl(0.18, 0.18, 1.8, '#20325a', 0, 0, 1.6, 10);
  },
  soccer_goal: (k, o) => {
    const c = o.colour ?? '#f4f4f4', W = 7.32, H = 2.44, D = 2.0;
    for (const x of [-W / 2, W / 2]) { k.bar(V(x, 0, 0), V(x, H, 0), 0.06, c, 8); k.bar(V(x, 0, 0), V(x, 0, D), 0.03, c, 5); k.bar(V(x, H, 0), V(x, 0, D), 0.03, c, 5); }
    k.bar(V(-W / 2, H, 0), V(W / 2, H, 0), 0.06, c, 8);
    k.bar(V(-W / 2, 0, D), V(W / 2, 0, D), 0.03, c, 5);
    const net = '#eef2f4';
    k.add(new THREE.PlaneGeometry(W, Math.hypot(H, D)).rotateX(-Math.atan2(D, H)).translate(0, H / 2, D / 2), net, 'glass');
    for (const s of [-1, 1]) {
      const g = new THREE.BufferGeometry().setFromPoints([V(s * W / 2, 0, 0), V(s * W / 2, H, 0), V(s * W / 2, 0, D)]);
      k.add(g, net, 'glass');
    }
  },
  scoreboard: (k, o) => {
    const [w, d, h] = o.size ?? [8, 0.6, 3.5];
    const clear = 3;
    for (const x of [-w * 0.32, w * 0.32]) k.cyl(0.16, 0.18, clear + h, '#4a4e52', x, 0, d / 2 + 0.2, 8);
    k.box(w, h, d, '#17191b', 0, clear + h / 2, 0);
    k.box(w, h * 0.2, d + 0.04, o.colour ?? RED, 0, clear + h * 0.9, 0);
    for (const x of [-w * 0.3, w * 0.3]) k.box(w * 0.22, h * 0.32, 0.02, '#ffb02e', x, clear + h * 0.45, -d / 2 - 0.01, 'emissive');
    k.box(w * 0.2, h * 0.22, 0.02, '#ffdf8a', 0, clear + h * 0.4, -d / 2 - 0.01, 'emissive');
  },
  /**
   * memorial figure on a pedestal: `size` = pedestal [w, d, h] (a dressed stone die on a plinth under a cornice, or
   * `pedestal: "rock"`, a rough granite boulder), `height` = the figure (default 1.9 m), `pose` standing (default) or
   * seated (on a bench block), `colour` = the figure (bronze by default). The figure faces heading.
   */
  statue: (k, o) => {
    const [w, d, h] = o.size ?? [1.2, 1.2, 1.6];
    const stone = '#a8a294';
    if (o.pedestal === 'rock') {
      const g = new THREE.IcosahedronGeometry(0.5, 1);
      const p = g.getAttribute('position');
      // jitter by position (the faces' shared corners move together: no cracks), a flat top for the figure
      const j = (x: number, y: number, z: number, k: number) => 0.88 + 0.24 * ((Math.sin(x * 127.1 + y * 311.7 + z * 74.7 + k * 17.3 + w) * 43758.5453) % 1 + 1) % 1;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
        p.setXYZ(i, x * j(x, y, z, 1), Math.min(y * j(x, y, z, 2), 0.3), z * j(x, y, z, 3));
      }
      g.computeBoundingBox();
      const bb = g.boundingBox!;
      k.add(g.translate(0, -bb.min.y, 0).scale(w / (bb.max.x - bb.min.x), h / (bb.max.y - bb.min.y), d / (bb.max.z - bb.min.z)), '#8d877d');
    } else if (h > 0) {
      const ph = Math.min(0.25, h * 0.18), ch = Math.min(0.18, h * 0.12);
      k.box(w, ph, d, stone, 0, ph / 2, 0);
      k.box(w * 0.86, h - ph - ch, d * 0.86, '#b3ad9f', 0, ph + (h - ph - ch) / 2, 0);
      k.box(w * 0.94, ch, d * 0.94, stone, 0, h - ch / 2, 0);
    }
    figure(k, o.height ?? 1.9, o.colour ?? BRONZE, h, o.pose === 'seated');
  },
  /** monumental column or slab: `size` [w, d, h] (default a 1.2 m square, 12 m weathering-steel shaft, tapering 10 %) */
  column: (k, o) => {
    const [w, d, h0] = o.size ?? [1.2, 1.2, 12];
    const h = o.height ?? (h0 || 12);
    const top = 0.9;
    const g = new THREE.CylinderGeometry(Math.SQRT1_2 * top, Math.SQRT1_2, h, 4, 1).rotateY(Math.PI / 4).scale(w, 1, d).translate(0, h / 2, 0);
    k.add(g, o.colour ?? '#7a4a2c');
    k.box(w * 1.02, 0.04, d * 1.02, '#5e3a24', 0, 0.02, 0);
  },
  /** cast post under a glowing globe (Holy Spirit's corner plaza); `height` = globe centre (default 3.6 m) */
  lamp_globe: (k, o) => {
    const h = o.height ?? 3.6, c = o.colour ?? METAL;
    postFoot(k, c, 0.17);
    k.cyl(0.05, 0.07, h - 0.85, c, 0, 0.55, 0, 10);
    k.cyl(0.12, 0.06, 0.12, c, 0, h - 0.42, 0, 10);
    k.sphere(0.3, GLOW, 0, h, 0, 'emissive');
    k.cyl(0.04, 0.04, 0.06, c, 0, h + 0.29, 0, 6);
  },
  /** ornamental post with a scrolled crook arm and a lantern hanging from it; `height` = arm (default 4.2 m) */
  pendant_lantern: (k, o) => {
    const h = o.height ?? 4.2, c = o.colour ?? METAL;
    postFoot(k, c, 0.16);
    k.cyl(0.05, 0.065, h - 0.55, c, 0, 0.6, 0, 10);
    // crook: up from the post top, over a half circle, to the hook 0.64 m out in front
    const pts = [V(0, h - 0.1, 0)];
    for (let i = 0; i <= 8; i++) { const a = Math.PI * (1 - i / 8); pts.push(V(0, h + 0.1 + Math.sin(a) * 0.32, -0.32 - Math.cos(a) * 0.32)); }
    k.rail(pts, 0.03, c, 5);
    k.add(new THREE.TorusGeometry(0.16, 0.012, 4, 10, Math.PI).rotateY(Math.PI / 2).translate(0, h - 0.18, -0.2), c);
    k.bar(V(0, h + 0.1, -0.64), V(0, h - 0.12, -0.64), 0.015, c, 4);
    const sub = new Kit();
    lantern(sub, 0, c);
    for (const kd of KINDS) for (const g of sub.parts[kd]) k.parts[kd].push(g.translate(0, h - 0.97, -0.64));
  },
  /** wooden three-bar (Byzantine) cross on a short concrete footing; `height` default 3 m, `colour` = the timber */
  cross: (k, o) => {
    const h = o.height ?? 3, c = o.colour ?? '#6e4f36', s = h / 3;
    k.box(0.5, 0.12, 0.5, CONC, 0, 0.06, 0);
    k.box(0.16 * s, h, 0.14 * s, c, 0, h / 2, 0);
    k.box(0.7 * s, 0.11 * s, 0.12 * s, c, 0, h - 0.28 * s, 0);
    k.box(1.4 * s, 0.14 * s, 0.13 * s, c, 0, h - 0.68 * s, 0);
    k.box(0.75 * s, 0.11 * s, 0.12 * s, c, 0, h * 0.32, 0, 'hard', 0, 0, -0.35);
  },
  /** front-load dumpster: steel bin, two plastic lids, side pockets; `size` [w, d, h] default [1.9, 1.4, 1.3], `colour` the bin */
  dumpster: (k, o) => {
    const [w, d, h] = o.size ?? [1.9, 1.4, 1.3];
    const c = o.colour ?? '#2f5a3c';
    k.box(w, h * 0.12, d * 0.86, METAL, 0, h * 0.08, 0.04);
    // sloped front: a box sheared by stacking two
    k.box(w, h * 0.72, d * 0.82, c, 0, h * 0.14 + h * 0.36, d * 0.09);
    k.box(w, h * 0.72, d * 0.2, c, 0, h * 0.14 + h * 0.36, -d * 0.36, 'hard', 0, -0.28);
    k.box(w * 1.02, h * 0.1, d * 0.9, c, 0, h * 0.91, 0.02);
    for (const x of [-w / 4, w / 4]) k.box(w / 2 - 0.03, 0.05, d * 0.96, '#1c1d1f', x, h + 0.01, 0.0, 'hard', 0, 0.12);
    for (const s of [-1, 1]) k.box(0.1, 0.16, d * 0.5, c, s * (w / 2 + 0.05), h * 0.6, -0.05);
    for (const [x, z] of [[-w / 2 + 0.15, -d / 2 + 0.25], [w / 2 - 0.15, -d / 2 + 0.25], [-w / 2 + 0.15, d / 2 - 0.15], [w / 2 - 0.15, d / 2 - 0.15]]) k.cyl(0.06, 0.06, 0.1, '#1c1d1f', x, 0, z, 8);
  },
  /** play structure: deck on posts under a roof, slide, ladder, climbing wall and a two-seat swing frame; `size` [w, d, h] */
  playground: (k, o) => {
    const [w, d, h] = o.size ?? [9, 6, 3.2];
    const post = '#3a6ea8', deckC = '#7a6a58', roof = o.colour ?? '#c94a2c', slide = '#e3b52a';
    const dw = Math.min(w * 0.4, 3), dd = Math.min(d * 0.55, 2.6), dh = 1.4, cx = -w / 2 + dw / 2 + 0.3;
    for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) k.box(0.12, h, 0.12, post, cx + x * dw / 2, h / 2, z * dd / 2);
    k.box(dw, 0.08, dd, deckC, cx, dh, 0);
    k.add(new THREE.ConeGeometry(Math.SQRT1_2, 1, 4, 1).rotateY(Math.PI / 4).scale(dw + 0.4, 0.9, dd + 0.4).translate(cx, h + 0.45, 0), roof);
    for (const z of [-dd / 2, dd / 2]) k.bar(V(cx - dw / 2, dh + 0.85, z), V(cx + dw / 2, dh + 0.85, z), 0.03, post, 5);
    // slide off the front (-z) down to the ground
    const sl = Math.hypot(dh, 2.6), sa = Math.atan2(dh, 2.6);
    k.box(0.55, 0.06, sl, slide, cx, dh / 2 + 0.05, -dd / 2 - 1.3, 'hard', 0, -sa);
    for (const s of [-1, 1]) k.box(0.04, 0.22, sl, slide, cx + s * 0.29, dh / 2 + 0.15, -dd / 2 - 1.3, 'hard', 0, -sa);
    // ladder at the back, climbing wall on the side
    for (const s of [-1, 1]) k.bar(V(cx + s * 0.25, 0, dd / 2 + 0.6), V(cx + s * 0.25, dh, dd / 2), 0.03, post, 5);
    for (let i = 1; i <= 4; i++) { const t = i / 5; k.bar(V(cx - 0.25, dh * t, dd / 2 + 0.6 * (1 - t)), V(cx + 0.25, dh * t, dd / 2 + 0.6 * (1 - t)), 0.02, GALV, 4); }
    k.box(0.08, dh, dd * 0.8, '#4c9a52', cx + dw / 2 + 0.05, dh / 2, 0);
    // swing frame: A-frames at each end, top bar, two seats
    const sx0 = cx + dw / 2 + 1.2, sx1 = w / 2 - 0.3, sh = Math.min(h - 0.4, 2.4);
    if (sx1 - sx0 > 1.8) {
      for (const x of [sx0, sx1]) for (const s of [-1, 1]) k.bar(V(x, 0, s * 0.9), V(x, sh, 0), 0.045, post, 6);
      k.bar(V(sx0, sh, 0), V(sx1, sh, 0), 0.05, post, 6);
      for (const f of [1 / 3, 2 / 3]) {
        const x = sx0 + (sx1 - sx0) * f;
        for (const s of [-1, 1]) k.bar(V(x + s * 0.2, sh, 0), V(x + s * 0.2, 0.45, 0), 0.008, GALV, 3);
        k.box(0.5, 0.04, 0.18, '#1c1d1f', x, 0.44, 0);
      }
    }
  },
  /** round (octagonal) pavilion: raised floor, eight posts, rail, conical roof with a finial; `size` [diameter, -, eave h] */
  gazebo: (k, o) => {
    const [dia, , eh] = o.size ?? [6, 6, 2.8];
    const r = dia / 2, h = eh || 2.8, c = o.colour ?? '#ece8de', roof = '#4a4f55';
    k.add(new THREE.CylinderGeometry(r + 0.15, r + 0.2, 0.3, 8).rotateY(Math.PI / 8).translate(0, 0.15, 0), '#b9b2a4');
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2, b = ((i + 1) / 8) * Math.PI * 2;
      const x = Math.cos(a) * r, z = Math.sin(a) * r;
      k.cyl(0.1, 0.12, h, c, x, 0.3, z, 8);
      if (i !== 6) k.bar(V(x, 1.15, z), V(Math.cos(b) * r, 1.15, Math.sin(b) * r), 0.035, c, 5); // the entry (front) stays open
      k.bar(V(x, 0.3 + h, z), V(Math.cos(b) * r, 0.3 + h, Math.sin(b) * r), 0.07, c, 5);
    }
    k.add(new THREE.ConeGeometry(r + 0.5, r * 0.75, 8, 1).rotateY(Math.PI / 8).translate(0, 0.3 + h + r * 0.375, 0), roof);
    k.cyl(0.04, 0.12, 0.6, roof, 0, 0.3 + h + r * 0.75 - 0.05, 0, 8);
    k.sphere(0.09, '#c8a640', 0, 0.3 + h + r * 0.75 + 0.6, 0);
  },
  /** flexible delineator post: a slim tube with reflective bands on a black base; `colour` white (default) or yellow */
  flex_post: (k, o) => {
    const c = o.colour ?? '#f2f2ee', h = o.height ?? 1.0;
    k.cyl(0.12, 0.13, 0.04, '#1c1d1f', 0, 0, 0, 10);
    k.cyl(0.04, 0.045, h, c, 0, 0.04, 0, 8);
    for (const y of [h * 0.68, h * 0.84]) k.cyl(0.042, 0.042, 0.07, '#d9dde0', 0, y, 0, 8, 'emissive');
  },
  /** precast concrete block used as a seat or barrier; `size` [w, d, h] default [1.8, 0.6, 0.45] */
  concrete_block: (k, o) => {
    const [w, d, h] = o.size ?? [1.8, 0.6, 0.45];
    k.box(w, h - 0.03, d, o.colour ?? '#bfbab0', 0, (h - 0.03) / 2, 0);
    k.box(w - 0.04, 0.03, d - 0.04, '#c8c3b9', 0, h - 0.015, 0);
  },
  /** solar parking pay station: pedestal cabinet, angled screen + keypad, solar panel on top */
  pay_station: (k, o) => {
    const c = o.colour ?? '#2c4a7a';
    k.box(0.5, 0.06, 0.42, CONC, 0, 0.03, 0);
    k.box(0.42, 1.45, 0.34, c, 0, 0.785, 0);
    k.box(0.32, 0.22, 0.02, '#9ad1ff', 0, 1.25, -0.175, 'emissive', 0, 0.2);
    k.box(0.22, 0.18, 0.03, '#1c1d1f', 0, 1.0, -0.17);
    k.box(0.16, 0.05, 0.03, '#d6d9dc', 0, 0.82, -0.17);
    k.bar(V(0, 1.5, 0.1), V(0, 1.75, 0.15), 0.03, METAL, 5);
    k.box(0.6, 0.03, 0.45, '#1d2a44', 0, 1.78, 0.12, 'hard', 0, 0.35);
  },
  /** gooseneck light: a pole curving over at the top into a downlight; `height` = the bend (default 5 m) */
  gooseneck_light: (k, o) => {
    const h = o.height ?? 5, c = o.colour ?? METAL, R = 0.7;
    k.cyl(0.13, 0.16, 0.5, c, 0, 0, 0, 10);
    k.cyl(0.055, 0.075, h - 0.5, c, 0, 0.5, 0, 8);
    const pts: THREE.Vector3[] = [];
    for (let i = 0; i <= 10; i++) { const a = (i / 10) * Math.PI; pts.push(V(0, h + Math.sin(a) * R, -(R - Math.cos(a) * R))); }
    k.rail(pts, 0.05, c, 6);
    k.cyl(0.11, 0.22, 0.3, c, 0, h - 0.3, -2 * R, 10);
    k.cyl(0.19, 0.19, 0.02, GLOW, 0, h - 0.32, -2 * R, 10, 'emissive');
  },
};

const BRONZE = '#5a4632';

/**
 * Standing or seated human figure, `H` tall standing, its base at `y0`, facing -Z: stylized smooth volumes (legs,
 * long coat, arms at the sides, head), no face detail, read as a memorial bronze at street distance.
 */
function figure(k: Kit, H: number, c: string, y0: number, seated: boolean) {
  const s = H / 1.9;
  if (seated) {
    // bench block, thighs forward, shins down, upright torso
    k.box(0.9 * s, 0.45 * s, 0.55 * s, '#9d978a', 0, y0 + 0.225 * s, 0.05 * s);
    for (const x of [-0.12, 0.12]) {
      k.bar(V(x * s, y0 + 0.52 * s, 0.05 * s), V(x * s, y0 + 0.5 * s, -0.4 * s), 0.085 * s, c, 8, 'hard', 0.075 * s);
      k.bar(V(x * s, y0 + 0.5 * s, -0.42 * s), V(x * s, y0 + 0.04 * s, -0.46 * s), 0.07 * s, c, 8, 'hard', 0.06 * s);
      k.box(0.11 * s, 0.07 * s, 0.26 * s, c, x * s, y0 + 0.035 * s, -0.52 * s);
    }
    torso(k, s, c, y0 + 0.45 * s, 0.08 * s, true);
    return;
  }
  for (const x of [-0.1, 0.1]) {
    k.bar(V(x * s, y0, -0.02 * s), V(x * 0.9 * s, y0 + 0.92 * s, 0), 0.07 * s, c, 8, 'hard', 0.09 * s);
    k.box(0.11 * s, 0.08 * s, 0.27 * s, c, x * s, y0 + 0.04 * s, -0.07 * s);
  }
  torso(k, s, c, y0 + 0.86 * s, 0, false);
}

function torso(k: Kit, s: number, c: string, y: number, z: number, seated: boolean) {
  // coat skirt (standing) or hips (seated), chest, shoulders, arms, neck, head
  if (!seated) k.cyl(0.2 * s, 0.25 * s, 0.32 * s, c, 0, y - 0.2 * s, z, 10);
  k.add(new THREE.CylinderGeometry(0.24 * s, 0.19 * s, 0.6 * s, 10).scale(1, 1, 0.68).translate(0, y + 0.3 * s, z), c);
  k.sphere(0.25 * s, c, 0, y + 0.6 * s, z, 'hard', 1, 0.32, 0.6);
  for (const sx of [-1, 1]) {
    const sh = V(sx * 0.24 * s, y + 0.56 * s, z);
    const el = seated ? V(sx * 0.27 * s, y + 0.3 * s, z - 0.08 * s) : V(sx * 0.29 * s, y + 0.28 * s, z + 0.02 * s);
    const hand = seated ? V(sx * 0.2 * s, y + 0.1 * s, z - 0.32 * s) : V(sx * 0.3 * s, y + 0.0 * s, z - 0.02 * s);
    k.bar(sh, el, 0.06 * s, c, 6, 'hard', 0.065 * s);
    k.bar(el, hand, 0.05 * s, c, 6, 'hard', 0.058 * s);
    k.sphere(0.05 * s, c, hand.x, hand.y - 0.03 * s, hand.z);
  }
  k.cyl(0.055 * s, 0.06 * s, 0.1 * s, c, 0, y + 0.64 * s, z, 8);
  k.sphere(0.11 * s, c, 0, y + 0.82 * s, z - 0.01 * s, 'hard', 0.9, 1.15, 1);
}

/** Types whose geometry gets a collider (walkable / blocking). */
export const COLLIDE = new Set(['stands', 'bleachers', 'kiosk', 'bus_shelter', 'fountain', 'planter', 'planter_round', 'electrical_box', 'boulder', 'scoreboard',
  'statue', 'column', 'dumpster', 'concrete_block', 'pay_station']);

export const OBJECT_TYPES = Object.keys(OBJECTS);

// ---------------------------------------------------------------------------- canonical keys
/** Builder defaults, filled in so an explicit default and a missing value share one key. */
const PARAM_DEFAULTS: Record<string, Partial<LandObject>> = {
  lamp: { height: 3.8 }, lamp_double: { height: 4.2 }, light_post_tall: { height: 9 }, field_light: { height: 24 },
  utility_pole: { height: 11 }, flagpole: { height: 10 }, traffic_signal: { length: 7 }, cafe_set: { count: 4 },
  statue: { height: 1.9 }, lamp_globe: { height: 3.6 }, pendant_lantern: { height: 4.2 }, cross: { height: 3 }, flex_post: { height: 1 },
  gooseneck_light: { height: 5 },
};
/**
 * Size parameters snapped to a few buckets; the instance matrix scales the bucket's geometry back to
 * the exact value along one axis (poles in height, signal mast arms in length), within a few %.
 */
const SNAP: Record<string, { param: 'height' | 'length'; axis: 'y' | 'z'; snap: (v: number) => number }> = {
  utility_pole: { param: 'height', axis: 'y', snap: (v) => Math.round(v) },
  field_light: { param: 'height', axis: 'y', snap: (v) => Math.round(v / 1.5) * 1.5 },
  traffic_signal: { param: 'length', axis: 'z', snap: (v) => +(1.25 ** Math.round(Math.log(v) / Math.log(1.25))).toFixed(3) },
};
/** Bike racks are instanced per hoop (an n-hoop rack is n one-hoop instances 0.9 m apart). */
const HOOP_SPACING = 0.9;

interface Canonical {
  /** colour-free parameters shared by every instance of the key */
  rep: LandObject;
  /** per-instance scale back to the exact parameter */
  scale: THREE.Vector3;
  /** per-instance sub-offsets in object space (bike rack hoops) */
  offsets: THREE.Vector3[];
}

function stripUndefined(o: LandObject): Partial<LandObject> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(o)) if (v !== undefined) out[k] = v;
  return out as Partial<LandObject>;
}

function canonical(o: LandObject): Canonical {
  const rep = { ...PARAM_DEFAULTS[o.type], ...stripUndefined(o), colour: undefined } as LandObject;
  if (o.type === 'flagpole') { delete rep.size; delete rep.flag; } // cloth options (./flags.ts) leave the pole as is
  rep.head = headOf(o);
  const scale = new THREE.Vector3(1, 1, 1);
  let offsets = [new THREE.Vector3()];
  const sn = SNAP[o.type];
  if (sn && rep[sn.param] != null) {
    const v = rep[sn.param]!, q = sn.snap(v);
    rep[sn.param] = q;
    scale[sn.axis] = v / q;
  }
  if (o.type === 'bike_rack') {
    const n = Math.max(1, Math.round(o.count ?? 3));
    rep.count = 1;
    offsets = Array.from({ length: n }, (_, i) => new THREE.Vector3((i - (n - 1) / 2) * HOOP_SPACING, 0, 0));
  }
  return { rep, scale, offsets };
}

// join() writes undefined / null as '' and a nested array (size) as 'w,d,h'
const paramKey = (o: LandObject & { mount?: string; pole?: string }) =>
  `${o.type}|${[o.size, o.rows, o.count, o.length, o.height, o.mount, o.pole, o.blade, o.light, o.pose, o.pedestal, o.head].join('|')}`;

/**
 * Tint analysis of a key's geometry: which vertices take the object's `colour` parameter. Built
 * three times (no colour, white, black); vertices whose colour follows the parameter are "tinted".
 */
interface TintInfo {
  base: Partial<Record<PartKind, THREE.BufferGeometry>>;
  /** per kind: 1 where the vertex takes the colour parameter */
  mask: Partial<Record<PartKind, Uint8Array>>;
  /** colour the tinted vertices get when no colour is given (null: no tinted vertices) */
  defaultTint: THREE.Color | null;
  /** false when the tinted vertices don't share one default colour (colour then stays in the key) */
  tintable: boolean;
}
const tintCache = new Map<string, TintInfo>();
function tintInfo(rep: LandObject): TintInfo {
  const pk = paramKey(rep);
  const hit = tintCache.get(pk);
  if (hit) return hit;
  const base = buildObjectGeometry({ ...rep, colour: undefined });
  const w = buildObjectGeometry({ ...rep, colour: '#ffffff' });
  const k = buildObjectGeometry({ ...rep, colour: '#000000' });
  const mask: TintInfo['mask'] = {};
  let defaultTint: THREE.Color | null = null, tintable = true;
  for (const kind of KINDS) {
    const g = base[kind];
    if (!g) continue;
    const cw = w[kind]?.getAttribute('color'), ck = k[kind]?.getAttribute('color'), cd = g.getAttribute('color');
    if (!cw || !ck || cw.count !== cd.count || ck.count !== cd.count) { tintable = false; continue; }
    const m = new Uint8Array(cd.count);
    let any = false;
    for (let i = 0; i < cd.count; i++) {
      if (Math.abs(cw.getX(i) - ck.getX(i)) + Math.abs(cw.getY(i) - ck.getY(i)) + Math.abs(cw.getZ(i) - ck.getZ(i)) < 1e-6) continue;
      m[i] = 1;
      any = true;
      const c = new THREE.Color(cd.getX(i), cd.getY(i), cd.getZ(i));
      if (!defaultTint) defaultTint = c;
      else if (!defaultTint.equals(c)) tintable = false;
    }
    if (any) mask[kind] = m;
  }
  const info: TintInfo = { base, mask, defaultTint, tintable };
  tintCache.set(pk, info);
  return info;
}

/**
 * Parameterised key: objects that share it share one instanced geometry. Colour is left out when the
 * colour parameter maps to a single tint (carried per instance), defaults are filled in, pole heights
 * and mast-arm lengths are snapped (the instance matrix restores the exact size) and bike racks are
 * keyed per hoop.
 */
export function objectKey(o: LandObject) {
  const { rep } = canonical(o);
  const pk = paramKey(rep);
  if (o.colour == null || OBJECTS[o.type] == null) return pk;
  return tintInfo(rep).tintable ? pk : `${pk}|${o.colour}`;
}

export function buildObjectGeometry(o: LandObject) {
  const k = new Kit();
  (OBJECTS[o.type] ?? OBJECTS.sculpture)(k, o);
  return k.build();
}

let mats: Record<PartKind, THREE.Material> | null = null;
export function objectMaterials(): Record<PartKind, THREE.Material> {
  if (mats) return mats;
  const rgb = (hex: string) => new THREE.Color(hex).toArray();
  const lens = lensVertex({ warm: rgb(LENS.warm), led: rgb(LENS.led), sodium: rgb(LENS.sodium), sports: rgb(LENS.sports) });
  const emissive = () => {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, emissive: 0xffffff, emissiveIntensity: 0.55, roughness: 0.4 });
    m.onBeforeCompile = (s) => {
      // vLens: a lamp's lens is dark until its own lamp comes on (lampChunk.ts); 1 on everything else
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nuniform float uNight;\nvarying float vLens;\n${CM_LAMP_DECL}`)
        .replace('#include <project_vertex>', `#include <project_vertex>\n${lens}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vLens;')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb * vLens;');
    };
    m.customProgramCacheKey = () => 'cmusim-emissive-lens';
    return finalizeMaterial(m, 'emissive');
  };
  const glass = new THREE.MeshStandardMaterial({ vertexColors: true, transparent: true, opacity: 0.35, roughness: 0.08, metalness: 0.1, depthWrite: false, side: THREE.DoubleSide });
  mats = {
    hard: landscapeMaterial('object'),
    emissive: emissive(),
    glass: finalizeMaterial(glass, 'glass'),
    foliage: foliageMaterial({ leafScale: 6 }),
  };
  // the opaque parts draw merged (src/render/drawBatch.ts)
  batchTwins.set(mats.hard, landscapeMaterial('object'));
  batchTwins.set(mats.emissive, emissive());
  return mats;
}

/** what kind of light each type gives (render/lampField.ts) */
export const LAMP_KIND: Record<string, LampKind> = {
  lamp: 'lantern', lamp_double: 'twin', pendant_lantern: 'lantern', lamp_globe: 'globe', light_post_tall: 'cobra', utility_pole: 'sodium',
  gooseneck_light: 'gooseneck', bollard_light: 'bollard', field_light: 'sports',
};
const lampKind = (o: LandObject): LampKind => LAMP_KIND[o.type] ?? ((o as { pole?: string }).pole === 'globe' ? 'globe' : 'lantern');

/** Object-space light positions (three coords, before heading rotation) for types that light the ground. */
export function lampHeads(o: LandObject): THREE.Vector3[] | null {
  switch (o.type) {
    case 'lamp': return [V(0, (o.height ?? 3.8) + 0.33, 0)];
    case 'lamp_double': { const y = (o.height ?? 4.2) - 0.12; return [V(-0.6, y, 0), V(0.6, y, 0)]; }
    case 'light_post_tall': if (headOf(o) === 'bell') return [V(0, (o.height ?? 9) + 0.5 + BELL.up, -BELL.out)];
      return [V(0, (o.height ?? 9) + 0.71, -2.55)];
    case 'bollard_light': return [V(0, 0.82, 0)];
    case 'field_light': return [V(0, (o.height ?? 24) + 1.0, -0.45)];
    case 'utility_pole': return o.light === false ? null : [V(0, (o.height ?? 11) - 2.68, -2.0)];
    case 'lamp_globe': return [V(0, o.height ?? 3.6, 0)];
    case 'pendant_lantern': return [V(0, (o.height ?? 4.2) - 0.64, -0.64)];
    case 'gooseneck_light': return [V(0, (o.height ?? 5) - 0.34, -1.4)];
    case 'banner': return banners?.bannerHeads(o) ?? null;
    default: return null;
  }
}

// ---------------------------------------------------------------------------- shadows + draw distance
/** Large site objects that cast (stands, shelters, kiosks, canopies ...); big planters by size. */
const CAST_LARGE = new Set(['bus_shelter', 'kiosk', 'stands', 'bleachers', 'scoreboard', 'canopy', 'pergola', 'fountain', 'tent', 'statue', 'dumpster',
  'playground', 'gazebo']);
/** Tall thin casters: shadows only near the camera (shadowMaxDist). Lamps and utility poles don't cast. */
const CAST_POLE = new Set(['light_post_tall', 'field_light', 'traffic_signal', 'flagpole', 'column', 'cross']);
const POLE_SHADOW_DIST: Record<string, number> = { low: 40, medium: 40, high: 40, ultra: 80 };

/** Shared shadow-pass materials for instanced casters (explicit instanced customDepthMaterial). */
let depthMats: { hard: THREE.Material; foliage: THREE.Material } | null = null;
function objectDepthMaterials() {
  depthMats ??= { hard: new THREE.MeshDepthMaterial(), foliage: foliageDepthMaterial({ leafScale: 6 }) };
  return depthMats;
}

interface ShadowRule { cast: boolean; cascade?: 'near'; maxDist?: boolean }
function shadowRule(rep: LandObject, height: number): ShadowRule {
  if (CAST_POLE.has(rep.type)) return { cast: true, maxDist: true };
  const [w, d] = rep.size ?? [0, 0];
  const big = CAST_LARGE.has(rep.type) || ((rep.type === 'planter' || rep.type === 'planter_round') && (height >= 2 || w * d >= 4));
  if (!big || height < 0.8) return { cast: false };
  return height < 3 ? { cast: true, cascade: 'near' } : { cast: true };
}
function drawClass(height: number, lamp: boolean, rule: ShadowRule): DrawClass {
  if (lamp || rule.cast || height >= 4) return 'far';
  return height >= 1.2 ? 'medium' : 'small';
}

/** Sub-geometry of non-indexed `g`: the triangles whose first vertex has mask == keep. */
function subGeometry(g: THREE.BufferGeometry, mask: Uint8Array, keep: 0 | 1, white = false): THREE.BufferGeometry | null {
  const p = g.getAttribute('position'), c = g.getAttribute('color'), n = g.getAttribute('normal');
  const idx: number[] = [];
  for (let t = 0; t < p.count; t += 3) if (mask[t] === keep) idx.push(t, t + 1, t + 2);
  if (!idx.length) return null;
  const take = (a: THREE.BufferAttribute | THREE.InterleavedBufferAttribute, size: number, fill?: number) => {
    const arr = new Float32Array(idx.length * size);
    idx.forEach((v, k) => { for (let s = 0; s < size; s++) arr[k * size + s] = fill ?? a.getComponent(v, s); });
    return new THREE.BufferAttribute(arr, size);
  };
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', take(p, 3));
  out.setAttribute('color', take(c, 3, white ? 1 : undefined));
  if (n) out.setAttribute('normal', take(n, 3));
  out.computeBoundingSphere();
  return out;
}

/** `g` with its tinted vertices recoloured to `tint`. */
function bakeTint(g: THREE.BufferGeometry, mask: Uint8Array, tint: THREE.Color): THREE.BufferGeometry {
  const out = g.clone();
  const c = out.getAttribute('color') as THREE.BufferAttribute;
  for (let i = 0; i < c.count; i++) if (mask[i]) c.setXYZ(i, tint.r, tint.g, tint.b);
  return out;
}

/**
 * Instanced objects in 64 m tiles: one InstancedMesh per key x material kind x tile (tight bounds),
 * each tile's content behind a quality-driven draw distance (util.tileLOD), plus one merged
 * position-only collider per tile (`chunk:objects:<i>,<j>`).
 * Colour: a key's tinted vertices take each instance's colour. A chunk whose instances share one
 * colour bakes it into its geometry; otherwise the tinted triangles are a second InstancedMesh on a
 * white base with instanceColor.
 */
export function buildObjects(objects: LandObject[], ground: Ground): { group: THREE.Group; colliders: THREE.Mesh[] } {
  const t0 = performance.now();
  const group = new THREE.Group();
  group.name = 'objects';
  const bannerSpecs = objects.filter((o) => o.type === 'banner');
  if (bannerSpecs.length && !banners) {
    // banner chunk still in flight (not expected: it is requested at startup): add them when it lands
    objects = objects.filter((o) => o.type !== 'banner');
    void bannersReady.then(() => {
      group.add(buildObjects(bannerSpecs, ground).group);
      dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'banners' } }));
    });
  }
  const flagSpecs = objects.filter((o) => o.type === 'flagpole');
  if (flagSpecs.length && !flags) {
    // flag chunk still in flight (not expected: it is requested at startup): add the cloth when it lands
    void flagsReady.then(() => {
      const f = flags!.buildFlags(flagSpecs, ground);
      onQuality((qq) => { for (const c of f.casters) c.userData.shadowMaxDist = POLE_SHADOW_DIST[qq] ?? POLE_SHADOW_DIST.high; });
      group.add(f.group);
      dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'flags' } }));
    });
  }
  const M = objectMaterials();
  const D = objectDepthMaterials();
  const q = new THREE.Quaternion(), p = new THREE.Vector3(), m = new THREE.Matrix4(), off = new THREE.Matrix4(), sc = new THREE.Matrix4();

  // key -> tile chunk -> world matrices (+ tint per matrix)
  interface Chunk { i: number; j: number; mats: THREE.Matrix4[]; tints: THREE.Color[]; ids: string[] }
  const keys = new Map<string, { rep: LandObject; chunks: Map<string, Chunk> }>();
  for (const o of objects) {
    const key = objectKey(o);
    const cn = canonical(o);
    let K = keys.get(key);
    if (!K) keys.set(key, (K = { rep: cn.rep, chunks: new Map() }));
    const [i, j] = tile(o.x, o.y);
    let C = K.chunks.get(`${i},${j}`);
    if (!C) K.chunks.set(`${i},${j}`, (C = { i, j, mats: [], tints: [], ids: [] }));
    const info = tintInfo(cn.rep);
    const tint = o.colour != null && info.tintable ? new THREE.Color(o.colour) : (info.defaultTint ?? new THREE.Color(1, 1, 1));
    q.setFromAxisAngle(UP, THREE.MathUtils.degToRad(-o.heading));
    p.set(o.x, ground(o.x, o.y), -o.y);
    sc.makeScale(cn.scale.x, cn.scale.y, cn.scale.z);
    for (const d of cn.offsets) {
      m.compose(p, q, ONE).multiply(off.makeTranslation(d.x, d.y, d.z)).multiply(sc);
      C.mats.push(m.clone());
      C.tints.push(tint);
      C.ids.push(o.id);
    }
  }

  // tile x draw class -> LOD (instance matrices are relative to the LOD's tile centre)
  const lods = new Map<string, { lod: THREE.LOD; content: THREE.Group }>();
  const lodFor = (i: number, j: number, cls: DrawClass) => {
    const k = `${i},${j}:${cls}`;
    let t = lods.get(k);
    if (!t) {
      t = tileLOD(`tile:objects:${k}`, i, j, cls, ground((i + 0.5) * TILE, (j + 0.5) * TILE));
      lods.set(k, t);
      group.add(t.lod);
    }
    return t;
  };
  const poleCasters: THREE.InstancedMesh[] = [];
  const colliderGeos = new Map<string, { i: number; j: number; geos: THREE.BufferGeometry[] }>();
  const geoCache = new Map<string, THREE.BufferGeometry | null>();
  const local = new THREE.Matrix4();

  for (const [key, K] of keys) {
    const info = tintInfo(K.rep);
    const geos = info.base;
    let height = 0;
    for (const kind of KINDS) {
      const g = geos[kind];
      if (g) { g.computeBoundingBox(); height = Math.max(height, g.boundingBox!.max.y); }
    }
    const heads = lampHeads(K.rep);
    const rule = shadowRule(K.rep, height);
    const cls = drawClass(height, !!heads, rule);
    const type = K.rep.type;
    for (const C of K.chunks.values()) {
      const { lod, content } = lodFor(C.i, C.j, cls);
      const toLocal = new THREE.Matrix4().makeTranslation(-lod.position.x, -lod.position.y, -lod.position.z);
      const uniform = C.tints.every((t) => t.equals(C.tints[0]));
      let headsPlaced = false;
      const add = (g: THREE.BufferGeometry, kind: PartKind, tinted: boolean) => {
        const inst = new THREE.InstancedMesh(g, M[kind], C.mats.length);
        // every object mesh carries instanceColor (white unless tinted), so they all share one
        // program variant and none can first appear after the loader's compile
        C.mats.forEach((mm, n) => {
          inst.setMatrixAt(n, local.copy(mm).premultiply(toLocal));
          inst.setColorAt(n, tinted ? C.tints[n] : WHITE);
        });
        inst.instanceColor!.needsUpdate = true;
        inst.castShadow = rule.cast && (kind === 'hard' || kind === 'foliage');
        inst.receiveShadow = kind !== 'emissive';
        if (inst.castShadow) {
          inst.customDepthMaterial = kind === 'foliage' ? D.foliage : D.hard;
          if (rule.cascade) inst.userData.shadowCascade = rule.cascade;
          if (rule.maxDist) { inst.userData.shadowMaxDist = POLE_SHADOW_DIST.high; poleCasters.push(inst); }
        }
        // The emissive part carries the plain `objects:<type>` name (render pipeline looks lamps up by it)
        // and, for light sources, `userData.lampHeads` = light positions in object space (once per chunk).
        inst.name = kind === 'emissive' ? `objects:${type}` : `objects:${type}:${kind}`;
        inst.userData.objectKey = key;
        inst.userData.tile = [C.i, C.j];
        inst.userData.ids = C.ids; // spec object id per instance (feedback picking)
        if (tinted) inst.userData.tinted = true;
        if (kind === 'emissive' && heads && !headsPlaced) { inst.userData.lampHeads = heads; inst.userData.lampKind = lampKind(K.rep); headsPlaced = true; }
        inst.computeBoundingBox();
        inst.computeBoundingSphere();
        content.add(freeze(inst, false));
      };
      const cached = (ck: string, make: () => THREE.BufferGeometry | null) => {
        if (!geoCache.has(ck)) geoCache.set(ck, make());
        return geoCache.get(ck)!;
      };
      for (const kind of KINDS) {
        const g = geos[kind];
        if (!g) continue;
        const mask = info.mask[kind];
        if (!mask || !info.tintable) { add(g, kind, false); continue; }
        if (uniform) {
          const tint = C.tints[0];
          add(cached(`${key}|${kind}|${tint.getHexString()}`, () => (info.defaultTint?.equals(tint) ? g : bakeTint(g, mask, tint)))!, kind, false);
          continue;
        }
        const fixed = cached(`${key}|${kind}|fixed`, () => subGeometry(g, mask, 0));
        const tinted = cached(`${key}|${kind}|tint`, () => subGeometry(g, mask, 1, true));
        if (fixed) add(fixed, kind, false);
        if (tinted) add(tinted, kind, true);
      }
      if (COLLIDE.has(type) && geos.hard) {
        let cg = colliderGeos.get(`${C.i},${C.j}`);
        if (!cg) colliderGeos.set(`${C.i},${C.j}`, (cg = { i: C.i, j: C.j, geos: [] }));
        const pos = geos.hard.getAttribute('position') as THREE.BufferAttribute;
        for (const mm of C.mats) {
          const g = new THREE.BufferGeometry();
          g.setAttribute('position', pos.clone());
          cg.geos.push(g.applyMatrix4(mm));
        }
      }
    }
  }
  // banner fabric: one instanced draw per cell, lit at night from the nearest lamp head
  if (banners && bannerSpecs.length) {
    const heads: THREE.Vector3[] = [];
    for (const o of objects) for (const h of lampHeads(o) ?? []) {
      heads.push(h.clone().applyAxisAngle(UP, THREE.MathUtils.degToRad(-o.heading)).add(p.set(o.x, ground(o.x, o.y), -o.y)));
    }
    group.add(banners.buildBannerPanels(bannerSpecs, ground, heads));
  }
  // flag cloth: one instanced draw per cell, waving in the live wind; casts within the pole shadow distance
  if (flags && flagSpecs.length) {
    const f = flags.buildFlags(flagSpecs, ground);
    for (const c of f.casters) { c.userData.shadowMaxDist = POLE_SHADOW_DIST.high; poleCasters.push(c); }
    group.add(f.group);
  }
  for (const { lod } of lods.values()) freeze(lod, false);
  for (const { content } of lods.values()) freeze(content, false);
  freeze(group, false);

  // shadow distance of tall thin casters follows the quality preset (read as T[q] ?? T.high)
  onQuality((qq) => { for (const c of poleCasters) c.userData.shadowMaxDist = POLE_SHADOW_DIST[qq] ?? POLE_SHADOW_DIST.high; });

  // one merged, position-only, world-space collider per tile
  const colliders: THREE.Mesh[] = [];
  for (const cg of colliderGeos.values()) {
    const g = mergeGeometries(cg.geos, false);
    if (!g) continue;
    g.computeBoundingSphere();
    const c = new THREE.Mesh(g, M.hard);
    c.name = `chunk:objects:${cg.i},${cg.j}`;
    freeze(c, false);
    c.updateMatrixWorld(true);
    colliders.push(c);
  }
  measureStep('objects', t0);
  return { group, colliders };
}
