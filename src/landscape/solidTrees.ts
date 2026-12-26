import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { TreeForm } from '../data';
import { finalizeMaterial } from '../render/materials';
import { TRUNK } from './trees';

/**
 * Solid low-poly trees for the low preset (src/landscape/treeLow.ts) and the material the canopy shells share
 * (src/landscape/canopy.ts). Geometry is in unit tree space like src/landscape/trees.ts archetypes: crown radius 1
 * across, tree height 1, base at 0; attributes position, normal, color (baked AO), aTrunk (1 = wood).
 */
/** 0..1 hash of an integer pair */
export const h2 = (a: number, b: number) => {
  const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return s - Math.floor(s);
};

export function withAttrs(g: THREE.BufferGeometry, trunk: number, shade: (y: number, i: number) => number) {
  const p = g.getAttribute('position');
  const col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = shade(p.getY(i), i);
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aTrunk', new THREE.BufferAttribute(new Float32Array(p.count).fill(trunk), 1));
  if (g.getAttribute('uv')) g.deleteAttribute('uv');
  return g;
}

/** a solid crown's rings: ring k at y0 + (k + .5) dy, vertex s at angle (s + .5 + (k % 2) / 2) / S turns, radius ring[k S + s] */
export interface Hull { y0: number; y1: number; dy: number; K: number; S: number; ring: Float32Array }

/** the hull's radius at unit height y and angle a (radians), interpolated between rings and sectors */
export function hullRadius(h: Hull, y: number, a: number) {
  const fk = THREE.MathUtils.clamp((y - h.y0) / h.dy - 0.5, 0, h.K - 1);
  const k0 = Math.floor(fk), k1 = Math.min(k0 + 1, h.K - 1), tk = fk - k0;
  const at = (k: number) => {
    const u = (((a / (Math.PI * 2)) % 1) + 1) % 1 * h.S - 0.5 - (k % 2) * 0.5;
    const s0 = Math.floor(u), t = u - s0;
    const i0 = ((s0 % h.S) + h.S) % h.S, i1 = (i0 + 1) % h.S;
    return h.ring[k * h.S + i0] * (1 - t) + h.ring[k * h.S + i1] * t;
  };
  return at(k0) * (1 - tk) + at(k1) * tk;
}

/** opaque crown hull of an archetype's leaf blobs: rings of S sectors from the crown's bottom to its top */
export function solidCrown(crown: THREE.BufferGeometry, conifer: boolean, seed: number): THREE.BufferGeometry {
  const S = 10, K = conifer ? 7 : 6;
  const p = crown.getAttribute('position');
  crown.computeBoundingBox();
  const y0 = crown.boundingBox!.min.y, y1 = crown.boundingBox!.max.y, dy = (y1 - y0) / K;
  const rad = new Float32Array(K * S);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = Math.min(K - 1, Math.max(0, Math.floor((y - y0) / dy)));
    const s = Math.floor(((Math.atan2(z, x) / (Math.PI * 2) + 1) % 1) * S) % S;
    rad[k * S + s] = Math.max(rad[k * S + s], Math.hypot(x, z));
  }
  // smooth round each ring (fills sectors no blob reached) and lightly between rings
  const sm = new Float32Array(K * S);
  for (let k = 0; k < K; k++) for (let s = 0; s < S; s++) {
    const a = rad[k * S + ((s + S - 1) % S)], b = rad[k * S + s], c = rad[k * S + ((s + 1) % S)];
    sm[k * S + s] = Math.max(b * 0.6 + (a + c) * 0.2, (a + c) * 0.42);
  }
  const pos: number[] = [], idx: number[] = [];
  const ring = new Float32Array(K * S);
  pos.push(0, y0 + dy * 0.15, 0);
  for (let k = 0; k < K; k++) {
    const y = y0 + (k + 0.5) * dy;
    for (let s = 0; s < S; s++) {
      const up = k > 0 ? sm[(k - 1) * S + s] : sm[k * S + s], dn = k < K - 1 ? sm[(k + 1) * S + s] : sm[k * S + s];
      const r = (sm[k * S + s] * 0.7 + (up + dn) * 0.15) * (0.97 + 0.08 * h2(seed + k, s)) * 1.04;
      const a = ((s + 0.5 + (k % 2) * 0.5) / S) * Math.PI * 2;
      ring[k * S + s] = r;
      pos.push(Math.cos(a) * r, y + (h2(s, seed + k * 3) - 0.5) * dy * 0.3, Math.sin(a) * r);
    }
  }
  // a half ring just under the top so the crown closes in a dome, not a flat lid
  for (let s = 0; s < S; s++) {
    const r = ring[(K - 1) * S + s] * 0.55, a = ((s + 0.5 + (K % 2) * 0.5) / S) * Math.PI * 2;
    pos.push(Math.cos(a) * r, y1 - dy * 0.12, Math.sin(a) * r);
  }
  pos.push(0, y1 + dy * 0.1, 0);
  const top = 1 + (K + 1) * S;
  for (let s = 0; s < S; s++) idx.push(0, 1 + ((s + 1) % S), 1 + s);
  for (let k = 0; k < K; k++) for (let s = 0; s < S; s++) {
    const a = 1 + k * S + s, b = 1 + k * S + ((s + 1) % S), c = 1 + (k + 1) * S + s, d = 1 + (k + 1) * S + ((s + 1) % S);
    if (k % 2 === 0) idx.push(a, b, c, b, d, c);
    else idx.push(a, d, c, a, b, d);
  }
  for (let s = 0; s < S; s++) idx.push(top, 1 + K * S + s, 1 + K * S + ((s + 1) % S));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  // the rings run clockwise seen from outside: turn every triangle to face out
  g.setIndex(idx.reverse());
  g.computeVertexNormals();
  // baked light: darker underneath and inside, a little per-vertex variation instead of a noise texture
  g.userData.hull = { y0, y1, dy, K, S, ring } satisfies Hull;
  return withAttrs(g, 0, (y, i) => (0.8 + 0.5 * THREE.MathUtils.smoothstep((y - y0) / (y1 - y0), 0, 1)) * (0.92 + 0.16 * h2(i, seed)));
}

/** an open n-sided prism from a to b (radius r0 -> r1) */
export function stroke(a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, n: number) {
  const len = a.distanceTo(b);
  const g = new THREE.CylinderGeometry(r1, r0, len, n, 1, true).translate(0, len / 2, 0);
  g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()));
  return g.translate(a.x, a.y, a.z);
}

export function solidTrunk(form: TreeForm, top: number) {
  const r = TRUNK[form].trunkR;
  return withAttrs(stroke(new THREE.Vector3(0, -0.03, 0), new THREE.Vector3(0, top, 0), r, r * 0.7, 5), 1, (y) => 0.95 + 0.3 * y);
}

/** leaf-off: the form's trunk, main limbs and one twig in three as solid strokes */
export function bareStrokes(form: TreeForm, strands: number[]) {
  const parts = bareSegments(form, strands).map(([a, b, r0, r1]) => withAttrs(stroke(a, b, r0, r1, 4), 1, (y) => 0.9 + 0.35 * y));
  if (!parts.length) parts.push(solidTrunk(form, 0.9));
  return finish(parts);
}

/** the strokes of a leaf-off tree: trunk, main limbs and one twig in three, [a, b, r0, r1] in unit tree space */
export function bareSegments(form: TreeForm, strands: number[]): [THREE.Vector3, THREE.Vector3, number, number][] {
  const tr = TRUNK[form].trunkR;
  const out: [THREE.Vector3, THREE.Vector3, number, number][] = [];
  let twig = 0;
  for (let i = 0; i < strands.length; i += 8) {
    const r0 = strands[i + 6], r1 = strands[i + 7];
    const thin = r0 < tr * 0.3;
    if (thin && twig++ % 3) continue;
    const k = thin ? 1.8 : 1.15; // a little heavier than life: they have to read without the twig haze
    out.push([new THREE.Vector3().fromArray(strands, i), new THREE.Vector3().fromArray(strands, i + 3), r0 * k, Math.max(r1 * k, tr * 0.08)]);
  }
  return out;
}

export function finish(parts: THREE.BufferGeometry[]) {
  // indexed, so the crown hull keeps smooth normals (each part is closed on its own: no seams to weld)
  const list = parts.map((g) => (g.index ? g : g.setIndex([...Array(g.getAttribute('position').count).keys()])));
  for (const g of list) if (g.getAttribute('normal')) g.deleteAttribute('normal');
  const m = mergeGeometries(list, false)!;
  m.computeVertexNormals();
  m.computeBoundingSphere();
  return m;
}

let solidMat: THREE.MeshStandardMaterial | null = null;
/**
 * The one solid-tree program: vertex colours (baked AO) x the instance colour, except where aTrunk = 1, which takes
 * the per-instance bark colour aBark instead. Foliage surface kind (wind sway, weather, back light).
 */
export function solidMaterial() {
  if (solidMat) return solidMat;
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, metalness: 0 });
  mat.name = 'cm-tree-solid';
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aTrunk;attribute vec3 aBark;')
      .replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb=mix(vColor.rgb,color.rgb*aBark,aTrunk);');
  };
  mat.customProgramCacheKey = () => 'cmusim-tree-solid';
  return (solidMat = finalizeMaterial(mat, 'foliage'));
}

/** a solid-material InstancedMesh with colour + aBark per instance (every one has both: one program) */
export function solidMesh(geo: THREE.BufferGeometry, n: number) {
  const g = new THREE.BufferGeometry();
  g.setIndex(geo.index);
  for (const [k, a] of Object.entries(geo.attributes)) g.setAttribute(k, a);
  g.setAttribute('aBark', new THREE.InstancedBufferAttribute(new Float32Array(Math.max(n, 1) * 3), 3));
  g.boundingSphere = geo.boundingSphere?.clone() ?? null;
  const im = new THREE.InstancedMesh(g, solidMaterial(), Math.max(n, 1));
  im.setColorAt(0, new THREE.Color(1, 1, 1));
  im.matrixAutoUpdate = false;
  return im;
}

