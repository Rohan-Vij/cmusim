import * as THREE from 'three';
import type { Building, Meta } from '../data';
import type { Terrain } from '../terrain';
import doors from './doorLights.json';
import { Solids, type LampKind } from './lampField';

/** height of an entrance light over the ground, and how far in front of the door it hangs (m) */
const UP = 2.8, OUT = 0.6;

/** A light at every building entrance (doorLights.json, written by scripts/door-lights.mjs), for the lamp field. */
export function doorLights(terrain: Terrain): THREE.Object3D {
  const o = new THREE.Object3D(), points: THREE.Vector3[] = [], dirs: THREE.Vector2[] = [], kinds: LampKind[] = [];
  o.name = 'doorLights';
  for (const [x, y, deg, home] of doors as [number, number, number, number][]) {
    const a = THREE.MathUtils.degToRad(deg), fx = Math.sin(a), fz = -Math.cos(a), px = x + fx * OUT, pz = -y + fz * OUT;
    points.push(new THREE.Vector3(px, terrain.heightAt(px, -pz) + (home ? 2.4 : UP), pz));
    dirs.push(new THREE.Vector2(fx, fz));
    kinds.push(home ? 'porch' : 'door');
  }
  Object.assign(o.userData, { lightPoints: points, lightDirs: dirs, lampKinds: kinds });
  o.matrixAutoUpdate = false;
  return o;
}

/** The buildings that stop lamp light: every part that stands on the ground (a raised one lets light under it). */
export function lampSolids(data: { buildings: Building[]; meta: Meta }): Solids {
  const t = data.meta.terrain;
  const parts = data.buildings.flatMap((b) => b.parts).filter((p) => p.minHeight < 2.5);
  return new Solids(t.x0, -(t.y0 + (t.ny - 1) * t.cell), Math.ceil((t.nx - 1) * t.cell), Math.ceil((t.ny - 1) * t.cell), parts.map((p) => ({ outer: p.outer, top: p.top })));
}
