import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { BAGS, BOTTOM_STYLES, HAIR_STYLES, SLOT, TOP_STYLES, type Costume } from './costume';

/**
 * The far avatar (beyond LOD_NEAR m): a rigid ~260-triangle figure, one draw, shared geometry for every avatar,
 * never casting (C2: the skinned mesh casts only near the camera). It is drawn with its avatar's own material, so it
 * wears the costume's colours: every part has a colour slot (cmTint.x, src/avatar/costume.ts SLOT) like the skinned
 * mesh, plus the far-only slots for the forearms, shins and hair (skin for short sleeves, bare legs, no hair; the hat
 * colour under a hat). Facing the +Z axis like the skinned model; feet at the origin. A turban (src/avatar/costume.ts
 * turbanOf) swaps the hair for its own silhouette, and a coat, a long skirt, long hair or a backpack add one piece each
 * (farExtras): one cached geometry per combination.
 */
export type FarHead = 'hair' | 'pagh' | 'dumalla';
const geometries = new Map<string, THREE.BufferGeometry>();
export type FarExtra = 'coat' | 'skirt' | 'long' | 'pack';
/** the pieces a costume with something from the crowd's wardrobe adds; a classic one keeps its plain figure */
export function farExtras(c: Costume): FarExtra[] {
  const out: FarExtra[] = [];
  if (['coat', 'labcoat', 'raincoat'].includes(TOP_STYLES[c.top])) out.push('coat');
  if (BOTTOM_STYLES[c.bottom] === 'long-skirt') out.push('skirt');
  if (HAIR_STYLES[c.hair] === 'locs' && !c.hat) out.push('long');
  if (BAGS[c.bag] === 'backpack') out.push('pack');
  return out;
}

function part(g: THREE.BufferGeometry, hex: string, slot: number, x: number, y: number, z: number, sx = 1, sy = 1, sz = 1): THREE.BufferGeometry {
  const ng = g.index ? g.toNonIndexed() : g;
  ng.deleteAttribute('uv');
  ng.scale(sx, sy, sz);
  ng.translate(x, y, z);
  const c = new THREE.Color(hex);
  const n = ng.getAttribute('position').count;
  const col = new Float32Array(n * 3);
  const tint = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    tint[i * 3] = slot; tint[i * 3 + 1] = 1;
  }
  ng.setAttribute('color', new THREE.BufferAttribute(col, 3));
  ng.setAttribute('cmTint', new THREE.BufferAttribute(tint, 3));
  return ng;
}

export function farGeometry(head: FarHead = 'hair', extras: readonly FarExtra[] = []): THREE.BufferGeometry {
  const key = [head, ...extras].join();
  const have = geometries.get(key);
  if (have) return have;
  const cyl = (rt: number, rb: number, h: number, seg = 6, open = false) => new THREE.CylinderGeometry(rt, rb, h, seg, 1, open);
  const box = (x: number, y: number, z: number) => new THREE.BoxGeometry(x, y, z);
  const parts = [
    part(cyl(0.165, 0.175, 0.62, 8), '#c41230', SLOT.top, 0, 1.17, 0, 1, 1, 0.68),            // torso
    part(cyl(0.07, 0.066, 0.26), '#c41230', SLOT.top, 0.215, 1.29, 0),                         // upper sleeves
    part(cyl(0.07, 0.066, 0.26), '#c41230', SLOT.top, -0.215, 1.29, 0),
    part(cyl(0.064, 0.058, 0.32, 6, true), '#c41230', SLOT.farSleeve, 0.222, 1.0, 0),                   // forearms
    part(cyl(0.064, 0.058, 0.32, 6, true), '#c41230', SLOT.farSleeve, -0.222, 1.0, 0),
    part(box(0.06, 0.15, 0.08), '#c8946e', SLOT.skin, 0.255, 0.78, 0),                         // hands
    part(box(0.06, 0.15, 0.08), '#c8946e', SLOT.skin, -0.255, 0.78, 0),
    part(cyl(0.08, 0.07, 0.43, 6, true), '#3d5e8c', SLOT.bottom, 0.095, 0.715, 0),                      // thighs
    part(cyl(0.08, 0.07, 0.43, 6, true), '#3d5e8c', SLOT.bottom, -0.095, 0.715, 0),
    part(cyl(0.07, 0.06, 0.43, 6, true), '#3d5e8c', SLOT.farShin, 0.095, 0.285, 0),                     // shins
    part(cyl(0.07, 0.06, 0.43, 6, true), '#3d5e8c', SLOT.farShin, -0.095, 0.285, 0),
    part(box(0.1, 0.08, 0.25), '#ecebe6', SLOT.shoes, 0.1, 0.04, 0.05),                        // sneakers
    part(box(0.1, 0.08, 0.25), '#ecebe6', SLOT.shoes, -0.1, 0.04, 0.05),
    part(cyl(0.05, 0.05, 0.12), '#c8946e', SLOT.skin, 0, 1.52, 0),                             // neck
    part(new THREE.IcosahedronGeometry(0.11, 0), '#c8946e', SLOT.skin, 0, 1.66, 0, 0.78, 1.12, 0.92), // head
    head === 'pagh'
      // the Patiala Shahi pagh: wider at the top, low at the back (tilted), front reaching over the forehead
      ? part(cyl(0.118, 0.094, 0.16, 8).rotateX(-0.22), '#22314f', SLOT.farHair, 0, 1.742, 0.0, 1, 1, 1.06)
      : head === 'dumalla'
        ? part(new THREE.IcosahedronGeometry(0.12, 0), '#22314f', SLOT.farHair, 0, 1.770, -0.008, 1.02, 1.12, 1.08)
        : part(new THREE.IcosahedronGeometry(0.12, 0), '#3a271b', SLOT.farHair, 0, 1.71, -0.012, 0.75, 0.75, 0.88), // hair
    ...extras.map((e) => e === 'coat' ? part(cyl(0.185, 0.225, 0.38, 8, true), '#c41230', SLOT.top, 0, 0.77, 0, 1, 1, 0.75)
      : e === 'skirt' ? part(cyl(0.18, 0.26, 0.64, 8, true), '#3d5e8c', SLOT.bottom, 0, 0.6, 0, 1, 1, 0.85)
        : e === 'long' ? part(box(0.19, 0.28, 0.07), '#3a271b', SLOT.farHair, 0, 1.56, -0.085)
          : part(box(0.29, 0.44, 0.16), '#22242a', SLOT.farBag, 0, 1.2, -0.19)),
  ];
  const geometry = mergeGeometries(parts, false)!;
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  geometries.set(key, geometry);
  return geometry;
}
