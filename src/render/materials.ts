import * as THREE from 'three';
import { envUniforms } from '../env';
import {
  CM_ARCH_LIGHT, CM_EMIT, CM_ENV_MAPS, CM_FACADE, CM_FOLIAGE, CM_FRAG_PARS, CM_GLASS, CM_GROUND, CM_HARD, CM_IBL_SCALE, CM_KIND_IDS,
  CM_NOISE_CELLS,
  CM_PROJECT_VERTEX, CM_SPECULAR, CM_SURFACE_BEGIN, CM_TRUNK, CM_VERT_PARS, CM_WEATHER, gatedLampLights,
} from './shaderchunks';
import { CM_BOUNCE, CM_BOUNCE_PARS, CM_BOUNCE_VERT, CM_BOUNCE_VERT_PARS } from './bounceChunk';
import { CM_HEAD_DECL, CM_HEADLIGHTS, headUniforms } from './headlights';
import { CM_LAMPS, CM_LAMPS_PARS } from './lampChunk';
import { defaultQuality, isQuality, QUALITY } from './quality';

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
  /** the baked lamp field (render/lampField.ts, read by CM_LAMPS; set by the pipeline) */
  uLampPool: { value: null as THREE.DataArrayTexture | null },
  uLampPoolBox: { value: new THREE.Vector4() },
  /** x: any lamp can be on, y: height (y) of the lowest lamp, z: range up to the highest, w: sports lights 0..1 */
  uLampK: { value: new THREE.Vector4() },
  /** share of lit rooms now against an evening's: teaching, homes, offices and shops, always lit (lightHours.ts) */
  uLitUse: { value: new THREE.Vector4(1, 1, 1, 1) },
  /** shared tiling value-noise texture for the lean shading tiers (built on first upload, see noiseTexture()) */
  uCmNoise: { get value() { return noiseTexture(); } },
  /** terrain heights + grid (x0, y0, cell) for the facades' wall-base grime (set by src/terrain.ts; cell 0 = none yet) */
  uCmHeights: { value: null as THREE.Texture | null },
  uCmHGrid: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** baked bounced light (bounceChunk.ts CM_BOUNCE; set by src/render/bounce.ts, strength 0 until it is in) */
  uBncVis: { value: null as THREE.Data3DTexture | null },
  uBncLit: { value: null as THREE.Data3DTexture | null },
  uBncBox: { value: new THREE.Vector4() },
  uBncK: { value: new THREE.Vector4() },
  uBncMean: { value: new THREE.Vector4() },
  uBncGround: { value: new THREE.Vector3() },
  uBncSky: { value: new THREE.Vector3() },
  uBncSun: { value: new THREE.Vector3() },
};

/*
 * Lean-tier noise (CM_DETAIL < 2): one texture tap stands in for a procedural value-noise call (4 hashes
 * + interpolation in 2D, 8 + 7 in 3D). The textures hold the same kind of noise (hashed lattice, smoothstep
 * interpolation, mean 0.5), baked at texel centres so bilinear filtering reconstructs it, and tile seamlessly.
 */

/** lattice cells per period of the 2D noise texture: noise coordinate x samples the texture at x / NOISE_CELLS */
export const NOISE_CELLS = CM_NOISE_CELLS;
const NOISE_SIZE = 256;
/** texels per lattice cell of the 2D noise texture (picks its mip from a pixel footprint) */
export const NOISE_TEXELS_PER_CELL = NOISE_SIZE / NOISE_CELLS;
/** lattice cells per period of the 3D noise texture (foliage leaf masks) */
export const NOISE3_CELLS = 16;
const NOISE3_SIZE = 64; // 4 texels per lattice cell

/** integer hash to [0, 1) (deterministic: the same texture every load) */
function ihash(x: number, y: number, z: number, seed: number) {
  let h = Math.imul(x, 0x27d4eb2d) ^ Math.imul(y, 0x165667b1) ^ Math.imul(z, 0x1b873593) ^ Math.imul(seed, 0x9e3779b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/**
 * Periodic value noise (`cells` lattice cells per period, smoothstep interpolation) sampled at the texel
 * centres of a `size`^dim grid (dim 2 or 3, x fastest). Separable: interpolate along x, then y, then z.
 */
function valueNoise(size: number, cells: number, seed: number, dim: 2 | 3): Float32Array {
  const k = cells / size, i0 = new Int32Array(size), t = new Float32Array(size);
  for (let i = 0; i < size; i++) { const f = (i + 0.5) * k; i0[i] = Math.floor(f); const u = f - i0[i]; t[i] = u * u * (3 - 2 * u); }
  const zc = dim === 3 ? cells : 1;
  // lattice values, then one axis at a time: [z][y][x] lattice → texels
  let src = new Float32Array(zc * cells * cells);
  for (let j = 0; j < src.length; j++) src[j] = ihash(j % cells, Math.floor(j / cells) % cells, Math.floor(j / (cells * cells)), seed);
  let nx = cells, ny = cells, nz = zc;
  for (let axis = 0; axis < dim; axis++) {
    const dst = new Float32Array(src.length / cells * size);
    const ox = axis === 0 ? size : nx, oy = axis === 1 ? size : ny;
    const st = axis === 0 ? 1 : axis === 1 ? nx : nx * ny; // source stride along the axis
    let o = 0;
    for (let z = 0; z < (axis === 2 ? size : nz); z++) for (let y = 0; y < oy; y++) for (let x = 0; x < ox; x++) {
      const i = axis === 0 ? x : axis === 1 ? y : z;
      const base = (axis === 2 ? 0 : z * ny * nx) + (axis === 1 ? 0 : y * nx) + (axis === 0 ? 0 : x);
      const va = src[base + (i0[i] % cells) * st], vb = src[base + ((i0[i] + 1) % cells) * st];
      dst[o++] = va + (vb - va) * t[i];
    }
    src = dst;
    if (axis === 0) nx = size; else if (axis === 1) ny = size; else nz = size;
  }
  return src;
}

const toByte = (v: number) => Math.max(0, Math.min(255, Math.round(v * 255)));

let noise2: THREE.DataTexture | null = null;
/**
 * Shared 2D noise (RGBA8, 256², mipmapped, repeat), NOISE_CELLS lattice cells per period:
 *   r  value noise n(x)                      (stands in for cmNoise / lsNoise)
 *   g  0.62 n(x) + 0.38 n(2x)                (two octaves in one tap)
 *   b  an independent n(x)
 *   a  0.5 n(x) + 0.3 n(2x) + 0.2 n(4x)      (lsFbm in one tap)
 * Sample noise coordinate x as texture(uCmNoise, x / NOISE_CELLS).
 */
export function noiseTexture(): THREE.DataTexture {
  if (noise2) return noise2;
  const S = NOISE_SIZE, C = NOISE_CELLS;
  const r = valueNoise(S, C, 1, 2), b = valueNoise(S, C, 4, 2);
  const g1 = valueNoise(S, C, 2, 2), g2 = valueNoise(S, C * 2, 3, 2);
  const a1 = valueNoise(S, C, 5, 2), a2 = valueNoise(S, C * 2, 6, 2), a4 = valueNoise(S, C * 4, 7, 2);
  const data = new Uint8Array(S * S * 4);
  for (let i = 0; i < S * S; i++) {
    data[i * 4] = toByte(r[i]);
    data[i * 4 + 1] = toByte(0.62 * g1[i] + 0.38 * g2[i]);
    data[i * 4 + 2] = toByte(b[i]);
    data[i * 4 + 3] = toByte(0.5 * a1[i] + 0.3 * a2[i] + 0.2 * a4[i]);
  }
  const t = new THREE.DataTexture(data, S, S, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.name = 'cm-noise';
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  return (noise2 = t);
}

let noise3: THREE.Data3DTexture | null = null;
/**
 * Shared 3D noise for foliage (RG8, 64³, repeat, mipmapped; the shaders pick the mip themselves),
 * NOISE3_CELLS lattice cells per period:
 *   r  value noise n(x)                      (stands in for lsNoise3)
 *   g  0.62 n(x) + 0.38 n(2x)                (the two-octave leaf mask in one tap)
 */
export function noise3Texture(): THREE.Data3DTexture {
  if (noise3) return noise3;
  const S = NOISE3_SIZE, C = NOISE3_CELLS;
  const r = valueNoise(S, C, 11, 3), g1 = valueNoise(S, C, 12, 3), g2 = valueNoise(S, C * 2, 13, 3);
  const data = new Uint8Array(S * S * S * 2);
  for (let i = 0; i < S * S * S; i++) {
    data[i * 2] = toByte(r[i]);
    data[i * 2 + 1] = toByte(0.62 * g1[i] + 0.38 * g2[i]);
  }
  const t = new THREE.Data3DTexture(data, S, S, S);
  t.name = 'cm-noise3';
  t.format = THREE.RGFormat;
  t.type = THREE.UnsignedByteType;
  t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapNearestFilter; // the mip changes far below what a leaf clump shows
  t.generateMipmaps = true;
  t.unpackAlignment = 1;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  return (noise3 = t);
}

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

/**
 * Shader detail tier, compiled in as `#define CM_DETAIL n` on every finalized material and on the
 * registered foliage / ground / depth materials (see shaderchunks.ts, groundcover.ts, foliage.ts).
 * It is the preset's `shading` field (src/render/quality.ts):
 *   0 (low)    : lean. Noise is a texture tap (uCmNoise, noise3Texture()) instead of procedural hashes,
 *                no fine-grain or bump terms, facades shade the wall or the roof (not both), one env
 *                tap for rough surfaces
 *   1 (medium) : reduced. Texture-tap noise, a few fine terms, bump only on hard surfaces and facades
 *   2 (high / ultra): full shading (noise from baked textures too; the ground's in groundNoise.ts)
 *   3 (cinema) : full, plus cmCinema.surface (weathering; set by the cinema chunk, src/render/cinema.ts)
 * Weather never changes it (wet / puddle / snow are uniform branches), only quality does.
 */
export type ShadingDetail = 0 | 1 | 2 | 3;

/**
 * GLSL the cinema chunk adds (each behind #if CM_DETAIL >= 3; part of every program key once set): pars after
 * CM_FRAG_PARS, surface after the kind block, ibl after the IBL scaling; uniforms join every finalized material's.
 */
export const cmCinema = { pars: '', surface: '', ibl: '', uniforms: (_m: THREE.Material): Record<string, THREE.IUniform> => ({}) };

/** Install the cinema GLSL (src/render/cinema.ts) and recompile the tier-3 materials compiled without it. */
export function setCinemaSurface(glsl: Omit<typeof cmCinema, 'uniforms'>, uniforms: typeof cmCinema.uniforms) {
  Object.assign(cmCinema, glsl, { uniforms });
  for (const m of finalizedMaterials) if (m.defines?.CM_DETAIL === 3) m.needsUpdate = true;
}
export const detailForQuality = (q: string): ShadingDetail => (isQuality(q) ? QUALITY[q].shading : 2);

let shadingDetail: ShadingDetail = 2;
try {
  shadingDetail = detailForQuality(defaultQuality(new URLSearchParams(location.search)));
} catch { /* no DOM (tests) */ }
/** Materials outside finalizeMaterial that still follow CM_DETAIL (foliage depth materials). */
const detailMaterials = new Set<THREE.Material>();

/** Keep a finalized material at one tier on every preset: for what is too small on the screen to show the others. */
export function fixShadingDetail<T extends THREE.Material>(mat: T, d: ShadingDetail): T {
  mat.defines = { ...(mat.defines ?? {}), CM_DETAIL: d };
  mat.userData.cmFixedDetail = true;
  mat.needsUpdate = true;
  return mat;
}

/** Does the preset's shading tier choose this material's program? */
export const followsDetail = (m: THREE.Material) => !!m.defines && 'CM_DETAIL' in m.defines && !m.userData.cmFixedDetail;

export function getShadingDetail(): ShadingDetail { return shadingDetail; }

/** Register a material (e.g. a custom depth material) whose shader reads CM_DETAIL. */
export function trackShadingDetail<T extends THREE.Material>(mat: T): T {
  mat.defines = { ...(mat.defines ?? {}), CM_DETAIL: shadingDetail };
  detailMaterials.add(mat);
  return mat;
}

/**
 * Switch the compiled shader detail tier on every finalized + registered material.
 * Recompiles each program once (a quality switch); a no-op when the tier is unchanged.
 */
export function setShadingDetail(d: ShadingDetail): ShadingDetail {
  const v = (d <= 0 ? 0 : d >= 3 ? 3 : d >= 2 ? 2 : 1) as ShadingDetail;
  if (v === shadingDetail) return v;
  shadingDetail = v;
  for (const set of [finalizedMaterials, detailMaterials]) {
    for (const m of set) {
      if (!followsDetail(m)) continue;
      m.defines!.CM_DETAIL = v;
      m.needsUpdate = true;
    }
  }
  return v;
}

if (typeof window !== 'undefined') {
  // contract C1: the render pipeline announces the active preset (on construction, setQuality, request)
  window.addEventListener('cmusim:quality', (e: Event) => {
    const d = (e as CustomEvent<{ quality?: string; settings?: { shading?: number } }>).detail;
    const q = d?.quality ?? (e as unknown as { quality?: string }).quality;
    const tier = d?.settings?.shading; // the preset's field, so pipeline.override({ shading }) works too
    if (tier === 0 || tier === 1 || tier === 2 || tier === 3) setShadingDetail(tier);
    else if (q) setShadingDetail(detailForQuality(q));
  });
}

const instancedDepth: (THREE.MeshDepthMaterial | undefined)[] = [];
/**
 * Shared plain depth material for instanced shadow casters (contract C2; also exported by
 * landscape/foliage.ts). Use it as `instancedMesh.customDepthMaterial` when the caster needs no
 * shaped (thinned / swaying) depth material of its own. Pass `withColours = true` for meshes that
 * have per-instance colours (instanceColor is part of the program, so they get their own instance).
 */
export function instancedDepthMaterial(withColours = false): THREE.MeshDepthMaterial {
  const i = withColours ? 1 : 0;
  return (instancedDepth[i] ??= new THREE.MeshDepthMaterial({ name: withColours ? 'cm-instanced-depth-colour' : 'cm-instanced-depth' }));
}

/*
 * Default for contract C2: a shadow-casting InstancedMesh without its own customDepthMaterial casts
 * with instancedDepthMaterial(). Otherwise three's single built-in depth material alternates between
 * instanced and non-instanced casters inside every shadow pass, and each switch re-derives its program
 * (parameters + cache key) — 8 times a frame at high. Meshes whose material changes the depth pass
 * (alpha test, displacement, clipping) keep three's per-material handling.
 */
type DepthHost = THREE.InstancedMesh & { _cmDepth?: THREE.Material };
const plainDepth = (m: THREE.Material | THREE.Material[]) => !Array.isArray(m) && !!m && !(m.alphaTest > 0) && !m.alphaToCoverage &&
  !(m as THREE.MeshStandardMaterial).displacementMap && !(m.clippingPlanes && m.clippingPlanes.length);
if (!Object.getOwnPropertyDescriptor(THREE.InstancedMesh.prototype, 'customDepthMaterial')) {
  Object.defineProperty(THREE.InstancedMesh.prototype, 'customDepthMaterial', {
    configurable: true,
    get(this: DepthHost) {
      if (this._cmDepth !== undefined) return this._cmDepth;
      if (this.morphTexture || !plainDepth(this.material)) return undefined;
      return instancedDepthMaterial(this.instanceColor !== null);
    },
    set(this: DepthHost, v: THREE.Material | undefined) { this._cmDepth = v; },
  });
}

let flat: THREE.MeshBasicMaterial | null = null;
/** Shared unlit flat-grey material, for A/B probes (scene.overrideMaterial = flatMaterial()). */
export function flatMaterial(): THREE.MeshBasicMaterial {
  return (flat ??= new THREE.MeshBasicMaterial({ color: 0x8c8c8c, name: 'cm-flat' }));
}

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

  mat.defines = { ...(mat.defines ?? {}), CM_KIND: CM_KIND_IDS[kind], CM_DETAIL: shadingDetail };
  if (kind === 'emissive') mat.defines.CM_BOUNCE_VERTEX = ''; // (bounceChunk.ts)
  if (kind === 'hard') {
    mat.defines.CM_LAMP_A = lampDefine(LAMP_GLOW_COLOURS[0]);
    mat.defines.CM_LAMP_B = lampDefine(LAMP_GLOW_COLOURS[1]);
  }

  const prev = mat.onBeforeCompile;
  mat.userData.cmPlain = prev === THREE.Material.prototype.onBeforeCompile && !('CM_PROC_FACADE' in mat.defines); // (compileGate.ts plain())
  const prevKey = mat.customProgramCacheKey.bind(mat);
  const prevSrc = prev === THREE.Material.prototype.onBeforeCompile ? '' : prev.toString();
  mat.onBeforeCompile = (shader, renderer) => {
    if (prevSrc) prev.call(mat, shader, renderer);
    Object.assign(shader.uniforms, envUniforms, renderUniforms, headUniforms, cmCinema.uniforms(mat), mat.userData.uniforms ?? {});
    let vs = shader.vertexShader;
    vs = inject(vs, '#include <common>', CM_VERT_PARS + CM_BOUNCE_VERT_PARS);
    vs = inject(vs, '#include <project_vertex>', CM_PROJECT_VERTEX + CM_BOUNCE_VERT, 'replace');
    shader.vertexShader = vs;

    let fs = shader.fragmentShader;
    fs = inject(fs, '#include <common>', CM_FRAG_PARS + CM_BOUNCE_PARS + CM_LAMPS_PARS + CM_HEAD_DECL + cmCinema.pars);
    fs = inject(fs, '#include <normal_fragment_maps>', CM_SURFACE_BEGIN + KIND_BLOCK[kind] + cmCinema.surface + CM_ARCH_LIGHT + CM_WEATHER);
    fs = inject(fs, '#include <emissivemap_fragment>', CM_EMIT);
    fs = inject(fs, '#include <lights_physical_fragment>', CM_SPECULAR);
    fs = inject(fs, '#include <lights_fragment_begin>', gatedLampLights(THREE.ShaderChunk.lights_fragment_begin), 'replace');
    fs = inject(fs, '#include <lights_fragment_maps>', CM_ENV_MAPS + CM_IBL_SCALE + CM_BOUNCE + CM_LAMPS + CM_HEADLIGHTS + cmCinema.ibl, 'replace');
    shader.fragmentShader = fs;
  };
  // the key never changes after finalizing (CM_DETAIL is a define, so three keys it itself): build it once
  let key: string | undefined;
  mat.customProgramCacheKey = () => (key ??= `${prevKey()}|cm:${kind}|${prevSrc.length}`) + (cmCinema.surface ? '|cine' : '');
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
