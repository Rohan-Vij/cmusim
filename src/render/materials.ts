import * as THREE from 'three';
import { envUniforms } from '../env';
import {
  CM_ARCH_LIGHT, CM_EMIT, CM_FACADE, CM_FOLIAGE, CM_FRAG_PARS, CM_GLASS, CM_GROUND, CM_HARD, CM_IBL_SCALE, CM_KIND_IDS,
  CM_PROJECT_VERTEX, CM_SPECULAR, CM_SURFACE_BEGIN, CM_TRUNK, CM_VERT_PARS, CM_WEATHER,
} from './shaderchunks';

/**
 * Material factory — the single place materials are created, so shading can evolve
 * (wetness, snow, wind sway, night lights, PBR detail) without touching geometry code.
 * Geometry modules (buildings.ts, terrain.ts, landscape.ts, models.ts) call these.
 * Shared env uniforms for shaders: import { envUniforms } from '../env'.
 */

export const FACADE = { floorH: 3.6, bayW: 3.0 };

/**
 * Surface category, used by finalizeMaterial to decide how a material responds to weather
 * (wetness darkening/reflections, snow on up-facing surfaces, wind sway) and lighting.
 */
export type SurfaceKind = 'ground' | 'facade' | 'hard' | 'foliage' | 'trunk' | 'glass' | 'emissive';

/**
 * Vertex colours (sRGB hex) that glow at night on 'hard' (landscape) materials: the lamp
 * heads of `lamp` and `light_post_tall` street furniture. Use these exact colours for any
 * geometry that should light up after dark.
 */
export const LAMP_GLOW_COLOURS = ['#f3ead2', '#d8d6cf'] as const;

/** Uniforms owned by the render pipeline (updated each frame in RenderPipeline.update). */
export const renderUniforms = {
  /** scale of image-based diffuse light (the env map doubles as the ambient term) */
  uIblDiffuse: { value: 0.3 },
  /** scale of image-based specular reflections */
  uIblSpec: { value: 1 },
  /** sun colour × intensity (linear) */
  uSunColor: { value: new THREE.Color(1, 1, 1) },
  /** rain intensity 0..1 (puddle ripples) */
  uRain: { value: 0 },
  /** 0..1 micro-detail strength (quality preset) */
  uDetail: { value: 1 },
  /** 0 = summer foliage, 1 = autumn (hook for the atmosphere/season logic) */
  uSeason: { value: 0 },
};

const KIND_BLOCK: Record<SurfaceKind, string> = {
  ground: CM_GROUND,
  facade: CM_FACADE,
  hard: CM_HARD,
  foliage: CM_FOLIAGE,
  trunk: CM_TRUNK,
  glass: CM_GLASS,
  emissive: '',
};

const lampDefine = (hex: string) => {
  const c = new THREE.Color(hex); // linear, as vertex colours are stored
  return `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`;
};

/** Every finalized material (for quality switches / debugging). */
export const finalizedMaterials = new Set<THREE.Material>();

function inject(src: string, anchor: string, code: string, mode: 'after' | 'replace' = 'after') {
  if (!src.includes(anchor)) return src;
  return src.replace(anchor, mode === 'after' ? `${anchor}\n${code}` : code);
}

/**
 * EVERY material in the scene must pass through here once after creation (any module may call it).
 * Installs the weather / lighting shader patches for MeshStandard/MeshPhysical materials
 * (wetness, puddles, snow, wind sway, night emission, IBL split, micro-detail).
 * Idempotent; never replaces the material object. A material's own onBeforeCompile that is set
 * BEFORE this call is chained (runs first); don't assign onBeforeCompile after finalizing.
 */
export function finalizeMaterial<T extends THREE.Material>(mat: T, kind: SurfaceKind): T {
  if (mat.userData.cmKind) return mat;
  mat.userData.cmKind = kind;
  finalizedMaterials.add(mat);
  const std = mat as unknown as THREE.MeshStandardMaterial;
  if (!std.isMeshStandardMaterial) return mat;

  if (kind === 'glass') {
    std.roughness = Math.min(std.roughness, 0.08);
    std.metalness = 0;
    if (std.transparent) std.opacity = Math.max(std.opacity, 0.35);
  }

  mat.defines = { ...(mat.defines ?? {}), CM_KIND: CM_KIND_IDS[kind] };
  if (kind === 'hard') {
    mat.defines.CM_LAMP_A = lampDefine(LAMP_GLOW_COLOURS[0]);
    mat.defines.CM_LAMP_B = lampDefine(LAMP_GLOW_COLOURS[1]);
  }

  const prev = mat.onBeforeCompile;
  const prevKey = mat.customProgramCacheKey.bind(mat);
  const prevSrc = prev === THREE.Material.prototype.onBeforeCompile ? '' : prev.toString();
  mat.onBeforeCompile = (shader, renderer) => {
    if (prevSrc) prev.call(mat, shader, renderer);
    Object.assign(shader.uniforms, envUniforms, renderUniforms, mat.userData.uniforms ?? {});
    let vs = shader.vertexShader;
    vs = inject(vs, '#include <common>', CM_VERT_PARS);
    vs = inject(vs, '#include <project_vertex>', CM_PROJECT_VERTEX, 'replace');
    shader.vertexShader = vs;

    let fs = shader.fragmentShader;
    fs = inject(fs, '#include <common>', CM_FRAG_PARS);
    fs = inject(fs, '#include <normal_fragment_maps>', CM_SURFACE_BEGIN + KIND_BLOCK[kind] + CM_ARCH_LIGHT + CM_WEATHER);
    fs = inject(fs, '#include <emissivemap_fragment>', CM_EMIT);
    fs = inject(fs, '#include <lights_physical_fragment>', CM_SPECULAR);
    fs = inject(fs, '#include <lights_fragment_maps>', CM_IBL_SCALE);
    shader.fragmentShader = fs;
  };
  mat.customProgramCacheKey = () => `${prevKey()}|cm:${kind}|${prevSrc.length}`;
  mat.needsUpdate = true;
  return mat;
}

/**
 * Procedural-building facade: vertex colours + shader-drawn masonry, windows (frames, mullions,
 * blinds, lit at night), parapet/coping/plinth and roof detail.
 * Geometry contract (see buildings.ts): uv = (metres along the wall, metres above the wall base),
 * roofs/undersides uv = (-1, -1); attributes `bid` (building index, per-building variation and
 * stable per-window hashes) and `wallH` (wall height at that vertex).
 * userData.uniforms.uWindows = 0 turns all decoration off (height-source debug view).
 */
export function facadeMaterial(): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0.0 });
  mat.userData.uniforms = { uWindows: { value: 1 } };
  mat.defines = { CM_PROC_FACADE: '' };
  return finalizeMaterial(mat, 'facade');
}

/** Terrain: ground-cover texture (see src/groundcover.ts) on the heightfield. */
export function terrainMaterial(map: THREE.Texture): THREE.MeshStandardMaterial {
  return finalizeMaterial(new THREE.MeshStandardMaterial({ map, roughness: 0.95, metalness: 0 }), 'ground');
}

export type LandscapeKind = 'line' | 'step' | 'object';

/** Landscape geometry (walls/hedges/fences, stairs, street furniture): vertex-coloured. */
export function landscapeMaterial(kind: LandscapeKind): THREE.MeshStandardMaterial {
  return finalizeMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: kind === 'object' ? 0.75 : 0.9, flatShading: true }), 'hard');
}

/** Trees: trunks and foliage (foliage gets per-instance colours). */
export function treeMaterials() {
  return {
    trunk: finalizeMaterial(new THREE.MeshStandardMaterial({ color: '#5b4636', roughness: 1, flatShading: true }), 'trunk'),
    leaf: finalizeMaterial(new THREE.MeshStandardMaterial({ roughness: 0.9, flatShading: true }), 'foliage'),
  };
}

/** Self-lit material (signs, lamp globes): glows brighter at night. */
export function emissiveMaterial(colour: THREE.ColorRepresentation, intensity = 1): THREE.MeshStandardMaterial {
  return finalizeMaterial(new THREE.MeshStandardMaterial({ color: colour, emissive: colour, emissiveIntensity: intensity, roughness: 0.5 }), 'emissive');
}

/** Hook for hand-built glTF models: upgrade their imported materials in place. */
export function upgradeModelMaterial(mat: THREE.Material): void {
  const std = mat as THREE.MeshStandardMaterial;
  const glassy = /glass|window|glazing/i.test(mat.name) || (std.transparent && std.opacity < 0.9);
  if (std.isMeshStandardMaterial && glassy) {
    std.color.multiplyScalar(0.5);
  }
  finalizeMaterial(mat, glassy ? 'glass' : std.emissiveMap || (std.emissive && std.emissive.getHex() !== 0) ? 'emissive' : 'facade');
}
