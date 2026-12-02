import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { finalizeMaterial } from '../render/materials';

/**
 * The far avatar (beyond LOD_NEAR m): a rigid ~150-triangle figure in the costume colours, one draw, shared
 * geometry and material for every avatar, never casting (C2: the skinned mesh casts only near the camera).
 * Facing the +Z axis like the skinned model; feet at the origin.
 */
let geometry: THREE.BufferGeometry | null = null;
let material: THREE.MeshStandardMaterial | null = null;

function part(g: THREE.BufferGeometry, hex: string, x: number, y: number, z: number, sx = 1, sy = 1, sz = 1): THREE.BufferGeometry {
  const ng = g.index ? g.toNonIndexed() : g;
  ng.deleteAttribute('uv');
  ng.scale(sx, sy, sz);
  ng.translate(x, y, z);
  const c = new THREE.Color(hex);
  const n = ng.getAttribute('position').count;
  const col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b; }
  ng.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return ng;
}

export function farGeometry(): THREE.BufferGeometry {
  if (geometry) return geometry;
  const cyl = (rt: number, rb: number, h: number, seg = 6) => new THREE.CylinderGeometry(rt, rb, h, seg, 1);
  const parts = [
    part(cyl(0.165, 0.175, 0.62, 8), '#c41230', 0, 1.17, 0, 1, 1, 0.68),             // hoodie torso
    part(cyl(0.07, 0.06, 0.58), '#c41230', 0.215, 1.13, 0, 1, 1, 1),                    // sleeves
    part(cyl(0.07, 0.06, 0.58), '#c41230', -0.215, 1.13, 0, 1, 1, 1),
    part(new THREE.BoxGeometry(0.06, 0.15, 0.08), '#c8946e', 0.255, 0.78, 0),            // hands
    part(new THREE.BoxGeometry(0.06, 0.15, 0.08), '#c8946e', -0.255, 0.78, 0),
    part(cyl(0.08, 0.06, 0.86), '#3d5e8c', 0.095, 0.5, 0),                               // jeans
    part(cyl(0.08, 0.06, 0.86), '#3d5e8c', -0.095, 0.5, 0),
    part(new THREE.BoxGeometry(0.1, 0.08, 0.25), '#ecebe6', 0.1, 0.04, 0.05),            // sneakers
    part(new THREE.BoxGeometry(0.1, 0.08, 0.25), '#ecebe6', -0.1, 0.04, 0.05),
    part(cyl(0.05, 0.05, 0.12), '#c8946e', 0, 1.52, 0),                                  // neck
    part(new THREE.IcosahedronGeometry(0.11, 0), '#c8946e', 0, 1.66, 0, 0.78, 1.12, 0.92), // head
    part(new THREE.IcosahedronGeometry(0.12, 0), '#3a271b', 0, 1.71, -0.012, 0.75, 0.75, 0.88), // hair
  ];
  geometry = mergeGeometries(parts, false)!;
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  return geometry;
}

export function farMaterial(): THREE.MeshStandardMaterial {
  if (material) return material;
  material = finalizeMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0, flatShading: true }), 'hard');
  return material;
}
