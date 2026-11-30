import * as THREE from 'three';

/**
 * Material factory — the single place materials are created, so shading can evolve
 * (wetness, snow, wind sway, night lights, PBR detail) without touching geometry code.
 * Geometry modules (buildings.ts, terrain.ts, landscape.ts, models.ts) call these.
 * Shared env uniforms for shaders: import { envUniforms } from '../env'.
 */

export const FACADE = { floorH: 3.6, bayW: 3.0 };

/** Procedural-building facade: vertex colours + window grid on walls (uv.x >= 0), roofs get uv = -1. */
export function facadeMaterial(): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0.0 });
  const uniforms = { uWindows: { value: 1 } };
  mat.userData.uniforms = uniforms;
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWindows = uniforms.uWindows;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vFacade;')
      .replace('#include <uv_vertex>', '#include <uv_vertex>\nvFacade = uv;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec2 vFacade;\nuniform float uWindows;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        if (uWindows > 0.5 && vFacade.x >= 0.0 && vFacade.y > 1.2) {
          vec2 cell = vec2(fract(vFacade.x / ${FACADE.bayW.toFixed(1)}), fract((vFacade.y - 0.9) / ${FACADE.floorH.toFixed(1)}));
          float win = step(0.18, cell.x) * step(cell.x, 0.82) * step(0.28, cell.y) * step(cell.y, 0.82);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.20, 0.27, 0.33), win * 0.85);
        }`);
  };
  return mat;
}

/** Terrain: ground-cover texture (see src/groundcover.ts) on the heightfield. */
export function terrainMaterial(map: THREE.Texture): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ map, roughness: 0.95, metalness: 0 });
}

export type LandscapeKind = 'line' | 'step' | 'object';

/** Landscape geometry (walls/hedges/fences, stairs, street furniture): vertex-coloured. */
export function landscapeMaterial(kind: LandscapeKind): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ vertexColors: true, roughness: kind === 'object' ? 0.75 : 0.9, flatShading: true });
}

/** Trees: trunks and foliage (foliage gets per-instance colours). */
export function treeMaterials() {
  return {
    trunk: new THREE.MeshStandardMaterial({ color: '#5b4636', roughness: 1, flatShading: true }),
    leaf: new THREE.MeshStandardMaterial({ roughness: 0.9, flatShading: true }),
  };
}

/** Hook for hand-built glTF models: upgrade their imported materials in place. */
export function upgradeModelMaterial(_mat: THREE.Material): void {
  // baseline: keep glTF materials as exported
}
