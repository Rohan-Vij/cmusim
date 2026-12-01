import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

/**
 * Placeholder pedestrian geometry for the crowd (feet at the origin, facing +X, ~1.75 m tall).
 *
 * Attributes: position, normal, color (vertex colours: trousers / shirt / skin; the per-instance colour
 * tints all of it) and `aLimb`, which tags the vertices the vertex shader swings while walking:
 *   0 body, ±1 legs (pivot at the hip), ±2 arms (pivot at the shoulder); the sign is the side, and an arm
 *   carries the opposite sign of the leg on its side so they swing in counter-phase.
 *
 *   LOD0  ≤ 700 triangles (currently ~300): legs, torso, arms, neck, head
 *   LOD1  ≤ 120 triangles (currently ~60): two leg prisms, a torso prism and a head; legs still swing
 */
export const HIP = 0.86;
export const SHOULDER = 1.42;

const TROUSERS = '#2f3442';
const SHIRT = '#d8d8d8'; // light: the per-instance tint gives each person a different shirt
const SKIN = '#c99a78';

function part(g: THREE.BufferGeometry, y: number, colour: string, limb: number, z = 0, x = 0): THREE.BufferGeometry {
  g = g.index ? g.toNonIndexed() : g;
  g.translate(x, y, z);
  for (const name of Object.keys(g.attributes)) if (name !== 'position' && name !== 'normal') g.deleteAttribute(name);
  const n = g.getAttribute('position').count;
  const c = new THREE.Color(colour);
  const col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b; }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aLimb', new THREE.BufferAttribute(new Float32Array(n).fill(limb), 1));
  return g;
}

function finish(parts: THREE.BufferGeometry[], name: string): THREE.BufferGeometry {
  const g = mergeGeometries(parts, false)!;
  for (const p of parts) p.dispose();
  g.name = name;
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

export function personLod0(): THREE.BufferGeometry {
  const legs = [-0.1, 0.1].map((z, i) => part(new THREE.CylinderGeometry(0.075, 0.062, HIP, 8), HIP / 2, TROUSERS, i ? -1 : 1, z));
  const hips = part(new THREE.CylinderGeometry(0.17, 0.16, 0.16, 10), HIP + 0.02, TROUSERS, 0);
  const torso = part(new THREE.CylinderGeometry(0.2, 0.165, 0.56, 10), HIP + 0.38, SHIRT, 0);
  const arms = [-0.255, 0.255].map((z, i) => part(new THREE.CylinderGeometry(0.055, 0.048, 0.6, 7), SHOULDER - 0.29, SHIRT, i ? 2 : -2, z));
  const hands = [-0.255, 0.255].map((z, i) => part(new THREE.IcosahedronGeometry(0.05, 0), SHOULDER - 0.62, SKIN, i ? 2 : -2, z));
  const neck = part(new THREE.CylinderGeometry(0.05, 0.055, 0.1, 6), 1.52, SKIN, 0);
  const head = part(new THREE.SphereGeometry(0.11, 10, 7), 1.65, SKIN, 0);
  return finish([...legs, hips, torso, ...arms, ...hands, neck, head], 'crowd:lod0');
}

export function personLod1(): THREE.BufferGeometry {
  const legs = [-0.09, 0.09].map((z, i) => part(new THREE.CylinderGeometry(0.075, 0.065, HIP, 4), HIP / 2, TROUSERS, i ? -1 : 1, z));
  const torso = part(new THREE.CylinderGeometry(0.21, 0.17, 0.66, 6), HIP + 0.33, SHIRT, 0);
  const head = part(new THREE.IcosahedronGeometry(0.12, 0), 1.62, SKIN, 0);
  return finish([...legs, torso, head], 'crowd:lod1');
}

export const triangleCount = (g: THREE.BufferGeometry) => (g.index ? g.index.count : g.getAttribute('position').count) / 3;
