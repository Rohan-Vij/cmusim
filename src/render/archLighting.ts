import * as THREE from 'three';
import type { Building } from '../data';
import type { Terrain } from '../terrain';

/**
 * Architectural night lighting for a hand-built hero building (any glTF model, not just Tepper):
 *  - glass materials: lit interiors floor by floor; materials named *Vault* / *Atrium* glow fully
 *  - facade materials: warm uplight wash from fixtures placed every SPACING m around the footprint,
 *    plus recessed downlights in soffits / canopy undersides
 *  - a few fixtures are registered as real point-light candidates for the render pipeline's
 *    nearest-lamp pool (Object3D with userData.lightPoints), so the pavement around the building lights up
 * Everything fades in with env.night (uNight) — no cost by day beyond one branch.
 * Per-building options come from data/overrides.json → building.lighting (optional):
 *   { floorHeight?: m, spacing?: m, warm?: "#ffc58a", intensity?: n, off?: bool }
 */
export const ARCH_MAX = 48;
const SPACING = 12;
const OUTSET = 0.7;          // fixture distance outside the wall line (m)
const POOL_EVERY = 3;        // every n-th fixture also feeds the real point-light pool

interface LightingOptions { floorHeight?: number; spacing?: number; warm?: string; intensity?: number; off?: boolean }

export function lightHeroBuilding(root: THREE.Object3D, building: Building, terrain: Terrain): THREE.Object3D | null {
  const opt: LightingOptions = (building as Building & { lighting?: LightingOptions }).lighting ?? {};
  if (opt.off) return null;

  // footprint ring: the largest part outline (local x east / y north)
  const ring = building.parts.reduce<[number, number][] | null>((best, p) => {
    const a = Math.abs(area(p.outer));
    return !best || a > Math.abs(area(best)) ? p.outer : best;
  }, null);
  if (!ring) return null;
  const ccw = area(ring) > 0 ? ring : [...ring].reverse();

  // fixtures every SPACING m along the outline, just outside the wall, at ground level
  const spacing = opt.spacing ?? SPACING;
  const fixtures: THREE.Vector4[] = [];
  let carry = spacing / 2;
  for (let i = 0; i < ccw.length && fixtures.length < ARCH_MAX; i++) {
    const [x0, y0] = ccw[i], [x1, y1] = ccw[(i + 1) % ccw.length];
    const len = Math.hypot(x1 - x0, y1 - y0);
    if (len < 1e-3) continue;
    const ux = (x1 - x0) / len, uy = (y1 - y0) / len;
    const ox = uy * OUTSET, oy = -ux * OUTSET; // outward normal of a CCW ring
    for (let s = carry; s < len && fixtures.length < ARCH_MAX; s += spacing) {
      const x = x0 + ux * s + ox, y = y0 + uy * s + oy;
      fixtures.push(new THREE.Vector4(x, terrain.heightAt(x, y) + 0.05, -y, opt.intensity ?? 1));
    }
    carry = (carry - len) % spacing;
    if (carry < 0) carry += spacing;
  }
  let ground = Infinity;
  for (const [x, y] of ccw) ground = Math.min(ground, terrain.heightAt(x, y));

  const uniforms = {
    uArchLights: { value: Array.from({ length: ARCH_MAX }, (_, i) => fixtures[i] ?? new THREE.Vector4()) },
    uArchCount: { value: fixtures.length },
    uArchGround: { value: ground },
    uArchFloorH: { value: opt.floorHeight ?? 4.5 },
    uArchWarm: { value: new THREE.Color(opt.warm ?? '#ffc58a') },
  };

  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    for (const mat of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
      const kind = mat.userData.cmKind;
      if (kind !== 'glass' && kind !== 'facade') continue;
      mat.userData.uniforms = { ...(mat.userData.uniforms ?? {}), ...uniforms };
      mat.defines = { ...(mat.defines ?? {}), CM_ARCH: '', CM_ARCH_MAX: ARCH_MAX };
      if (kind === 'glass' && /vault|atrium/i.test(mat.name)) mat.defines.CM_ARCH_ATRIUM = '';
      mat.needsUpdate = true;
    }
  });

  // real point lights near the player come from the pipeline's lamp pool
  const anchor = new THREE.Object3D();
  anchor.name = `archLights:${building.id}`;
  anchor.userData.lightPoints = fixtures
    .filter((_, i) => i % POOL_EVERY === 0)
    .map((f) => new THREE.Vector3(f.x, f.y + 0.6, f.z));
  return anchor;
}

function area(p: [number, number][]) {
  let s = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length];
    s += x0 * y1 - x1 * y0;
  }
  return s / 2;
}
