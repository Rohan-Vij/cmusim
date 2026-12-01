import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { LandObject } from '../data';
import { finalizeMaterial, landscapeMaterial } from '../render/materials';
import { foliageMaterial } from './foliage';
import { paint, rng, type Ground } from './util';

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
const GLOW = '#fff1d0', LEAF = '#4a7432';
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);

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
    const g = new THREE.CylinderGeometry(r2, r, len, seg, 1, false).translate(0, len / 2, 0);
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(UP, b.clone().sub(a).normalize())).translate(a.x, a.y, a.z);
    return this.add(g, c, kind);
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
      g.computeVertexNormals();
      g.computeBoundingSphere();
      out[k] = g;
    }
    return out;
  }
}

type Builder = (k: Kit, o: LandObject) => void;


function lantern(k: Kit, y: number, pole = METAL) {
  k.cyl(0.07, 0.1, 0.12, pole, 0, y, 0, 8);
  k.cyl(0.16, 0.12, 0.42, GLOW, 0, y + 0.12, 0, 8, 'emissive');
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
    k.bar(V(Math.cos(a) * 0.15, y + 0.12, Math.sin(a) * 0.15), V(Math.cos(a) * 0.19, y + 0.56, Math.sin(a) * 0.19), 0.012, pole, 4);
  }
  k.cyl(0.04, 0.3, 0.2, pole, 0, y + 0.54, 0, 8);
  k.sphere(0.045, pole, 0, y + 0.8, 0);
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
    k.cyl(0.11, 0.15, 0.55, c, 0, 0, 0, 10);
    k.cyl(0.13, 0.13, 0.05, c, 0, 0.55, 0, 10);
    k.cyl(0.05, 0.065, h - 0.6, c, 0, 0.6, 0, 8);
    lantern(k, h, c);
  },
  lamp_double: (k, o) => {
    const h = o.height ?? 4.2, c = o.colour ?? METAL;
    k.cyl(0.11, 0.15, 0.55, c, 0, 0, 0, 10);
    k.cyl(0.055, 0.07, h - 0.4, c, 0, 0.55, 0, 8);
    k.bar(V(-0.6, h + 0.1, 0), V(0.6, h + 0.1, 0), 0.03, c, 6);
    for (const x of [-0.6, 0.6]) { const sub = new Kit(); lantern(sub, 0, c); for (const kd of KINDS) for (const g of sub.parts[kd]) k.parts[kd].push(g.translate(x, h - 0.45, 0)); }
  },
  light_post_tall: (k, o) => {
    const h = o.height ?? 9, c = o.colour ?? '#5b5f63';
    k.cyl(0.22, 0.25, 0.6, CONC, 0, -0.1, 0, 8);
    k.cyl(0.075, 0.13, h, c, 0, 0.5, 0, 8);
    k.bar(V(0, h + 0.3, 0), V(0, h + 0.75, -0.7), 0.06, c, 6);
    k.bar(V(0, h + 0.75, -0.7), V(0, h + 0.82, -2.2), 0.055, c, 6);
    k.box(0.4, 0.16, 0.8, c, 0, h + 0.8, -2.55);
    k.box(0.32, 0.03, 0.62, GLOW, 0, h + 0.71, -2.55, 'emissive');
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
    k.cyl(0.095, 0.095, 0.14, GLOW, 0, 0.75, 0, 10, 'emissive');
    k.cyl(0.12, 0.11, 0.06, c, 0, 0.89, 0, 10);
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
        k.box(0.48, 0.48, 0.02, GLOW, x, y - 0.06, -0.44, 'emissive', 0, 0.35);
      }
    }
  },
  utility_pole: (k, o) => {
    const h = o.height ?? 11, c = '#6a5440';
    k.cyl(0.12, 0.16, h, c, 0, -0.3, 0, 8);
    k.box(2.4, 0.1, 0.12, c, 0, h - 0.8, 0);
    for (const x of [-1.05, 0, 1.05]) k.cyl(0.04, 0.05, 0.16, '#c9c4bb', x, h - 0.75, 0, 6);
    k.cyl(0.25, 0.25, 0.9, '#7d8487', 0, h - 3.4, 0.3, 10);
    k.bar(V(0, h - 3, 0), V(0, h - 2.6, -1.8), 0.04, GALV, 5);
    k.box(0.3, 0.1, 0.5, '#7d8487', 0, h - 2.62, -2.0);
    k.box(0.24, 0.02, 0.4, GLOW, 0, h - 2.68, -2.0, 'emissive');
  },
  flagpole: (k, o) => {
    const h = o.height ?? 10;
    k.cyl(0.04, 0.09, h, '#d6d6d6', 0, 0, 0, 8);
    k.sphere(0.08, '#d8b23a', 0, h + 0.06, 0);
    k.box(1.5, 0.9, 0.02, o.colour ?? RED, 0.78, h - 0.6, 0);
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
    k.box(0.02, 0.25, 1.4, '#1f6f3a', 0.12, 6.15, -L * 0.25);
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
    k.box(0.06, 3.3, 0.06, GALV, 0, 1.65, 0);
    k.box(0.9, 0.18, 0.02, '#1d6b3a', 0, 3.1, 0);
    k.box(0.02, 0.18, 0.9, '#1d6b3a', 0, 3.32, 0);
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
};

/** Types whose geometry gets a collider (walkable / blocking). */
export const COLLIDE = new Set(['stands', 'bleachers', 'kiosk', 'bus_shelter', 'fountain', 'planter', 'planter_round', 'electrical_box', 'boulder', 'scoreboard']);

export const OBJECT_TYPES = Object.keys(OBJECTS);

/** Paramaterised key: objects that share it share one instanced geometry. */
export function objectKey(o: LandObject) {
  const p = [o.size?.join(','), o.rows, o.count, o.length, o.height, o.colour].map((v) => v ?? '').join('|');
  return `${o.type}|${p}`;
}

export function buildObjectGeometry(o: LandObject) {
  const k = new Kit();
  (OBJECTS[o.type] ?? OBJECTS.sculpture)(k, o);
  return k.build();
}

let mats: Record<PartKind, THREE.Material> | null = null;
export function objectMaterials(): Record<PartKind, THREE.Material> {
  if (mats) return mats;
  const emissive = new THREE.MeshStandardMaterial({ vertexColors: true, emissive: 0xffffff, emissiveIntensity: 0.55, roughness: 0.4 });
  emissive.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb;');
  };
  emissive.customProgramCacheKey = () => 'cmusim-emissive-vc';
  const glass = new THREE.MeshStandardMaterial({ vertexColors: true, transparent: true, opacity: 0.35, roughness: 0.08, metalness: 0.1, depthWrite: false, side: THREE.DoubleSide });
  mats = {
    hard: landscapeMaterial('object'),
    emissive: finalizeMaterial(emissive, 'emissive'),
    glass: finalizeMaterial(glass, 'glass'),
    foliage: foliageMaterial({ leafScale: 6 }),
  };
  return mats;
}

/** Object-space light positions (three coords, before heading rotation) for types that light the ground. */
export function lampHeads(o: LandObject): THREE.Vector3[] | null {
  switch (o.type) {
    case 'lamp': return [V(0, (o.height ?? 3.8) + 0.33, 0)];
    case 'lamp_double': { const y = (o.height ?? 4.2) - 0.12; return [V(-0.6, y, 0), V(0.6, y, 0)]; }
    case 'light_post_tall': return [V(0, (o.height ?? 9) + 0.71, -2.55)];
    case 'bollard_light': return [V(0, 0.82, 0)];
    case 'field_light': return [V(0, (o.height ?? 24) + 1.0, -0.45)];
    case 'utility_pole': return [V(0, (o.height ?? 11) - 2.68, -2.0)];
    default: return null;
  }
}

/** Instanced objects (one InstancedMesh per type+params per material kind) + merged colliders. */
export function buildObjects(objects: LandObject[], ground: Ground): { group: THREE.Group; colliders: THREE.Mesh[] } {
  const group = new THREE.Group();
  group.name = 'objects';
  const colliders: THREE.Mesh[] = [];
  const byKey = new Map<string, LandObject[]>();
  for (const o of objects) (byKey.get(objectKey(o)) ?? byKey.set(objectKey(o), []).get(objectKey(o))!).push(o);
  const M = objectMaterials();
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  for (const [key, items] of byKey) {
    const geos = buildObjectGeometry(items[0]);
    const matrices = items.map((o) => {
      q.setFromAxisAngle(UP, THREE.MathUtils.degToRad(-o.heading));
      p.set(o.x, ground(o.x, o.y), -o.y);
      return m.compose(p, q, one).clone();
    });
    for (const kind of KINDS) {
      const g = geos[kind];
      if (!g) continue;
      const inst = new THREE.InstancedMesh(g, M[kind], items.length);
      matrices.forEach((mm, i) => inst.setMatrixAt(i, mm));
      inst.castShadow = kind !== 'glass' && kind !== 'emissive';
      inst.receiveShadow = kind !== 'emissive';
      // The emissive part carries the plain `objects:<type>` name (render pipeline looks lamps up by it)
      // and, for light sources, `userData.lampHeads` = light positions in object space.
      inst.name = kind === 'emissive' ? `objects:${items[0].type}` : `objects:${items[0].type}:${kind}`;
      inst.userData.objectKey = key;
      if (kind === 'emissive') {
        const heads = lampHeads(items[0]);
        if (heads) inst.userData.lampHeads = heads;
      }
      inst.computeBoundingSphere();
      group.add(inst);
    }
    if (COLLIDE.has(items[0].type) && geos.hard) {
      for (const mm of matrices) {
        const c = new THREE.Mesh(geos.hard, M.hard);
        c.matrixAutoUpdate = false;
        c.matrix.copy(mm);
        c.matrixWorld.copy(mm);
        colliders.push(c);
      }
    }
  }
  return { group, colliders };
}
