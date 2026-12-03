import * as THREE from 'three';
import { envUniforms } from '../env';
import { finalizeMaterial, NOISE3_CELLS, noise3Texture, trackShadingDetail } from '../render/materials';
import { GLSL_NOISE } from './util';

/**
 * Stylized foliage shading shared by tree crowns, shrubs, hedges and plants:
 *  - leaf-clump breakup from world-space 3D noise (darker gaps, lighter clumps)
 *  - optional per-instance leaf density `aLeaf` (0 = bare .. 1 = full): fragments outside the leaf
 *    mask either become a lacy twig network (bare-winter / thinning-autumn crowns) or are discarded
 *  - gentle wind sway from envUniforms (uWind, uTime), scaled by object-space height
 * The matching depth material keeps shadows consistent with the thinned crowns.
 *
 * Detail tiers (CM_DETAIL, the preset's `shading`; see render/materials.ts setShadingDetail):
 *   2  full: procedural 3D noise. 2-tap leaf mask, twig iso-lines, clump noise, clump bump
 *   1  texture taps of the shared 3D noise (render/materials.ts noise3Texture()): the two-octave mask in
 *      one tap, clump noise, twig iso-lines only on thinned (bare / autumn) crowns, clump bump
 *   0  one texture tap for the (one-octave) mask, no clump noise, no bump; bare crowns show a twig haze
 *      from the mask itself
 * Only `thinning: true` materials contain a `discard` (it disables early-Z for the whole program); the full
 * crowns never do, and their shadow pass runs no fragment code at all.
 */
export interface FoliageOptions {
  /** use the per-instance `aLeaf` attribute (instanced crowns) */
  thinning?: boolean;
  /** leaf clump frequency (1/m) */
  leafScale?: number;
  /** sway amplitude (m per unit object height) */
  sway?: number;
  side?: THREE.Side;
  twig?: string;
  /** thinning: bare / thin gaps show the twig network (default) or are simply discarded (tree crowns, whose bare
   *  trees draw real branches: src/landscape/bareTrees.ts). A uniform, so both share one program */
  twigs?: boolean;
  /** strength of clump shading 0..1 */
  clump?: number;
}

const VERT_DECL = /* glsl */ `
uniform float uLsTime; uniform vec2 uLsWind; uniform float uSway;
varying vec3 vLeafP; varying vec3 vLeafC;
#ifdef LS_THIN
attribute float aLeaf; varying float vLeaf;
#endif
`;
const VERT_BODY = /* glsl */ `
#ifdef USE_INSTANCING
  vec4 lsW = modelMatrix * instanceMatrix * vec4(transformed, 1.0);
#else
  vec4 lsW = modelMatrix * vec4(transformed, 1.0);
#endif
  vLeafP = lsW.xyz;
#ifdef USE_INSTANCING
  vLeafC = (modelMatrix * instanceMatrix * vec4(0.0, 0.55, 0.0, 1.0)).xyz;
#else
  vLeafC = lsW.xyz + vec3(0.0, 1e-3, 0.0);
#endif
#ifdef LS_THIN
  vLeaf = aLeaf;
#endif
  {
    float hgt = max(position.y, 0.0);
    float ph = uLsTime * 1.6 + lsW.x * 0.21 + lsW.z * 0.17;
    float ws = 0.35 + length(uLsWind) * 0.25;
    transformed.x += (uLsWind.x * 0.02 + sin(ph) * 0.03 * ws) * uSway * hgt;
    transformed.z += (-uLsWind.y * 0.02 + cos(ph * 1.13) * 0.03 * ws) * uSway * hgt;
  }
`;
const FRAG_DECL = /* glsl */ `
uniform float uLeafScale; uniform float uClump; uniform vec3 uTwig; uniform float uTwigOn;
varying vec3 vLeafP; varying vec3 vLeafC;
#ifdef LS_THIN
varying float vLeaf;
#endif
#ifndef CM_DETAIL
  #define CM_DETAIL 2
#endif
${GLSL_NOISE}
#if CM_DETAIL >= 2
float lsLeafMask(vec3 p) { return lsNoise3(p * uLeafScale) * 0.62 + lsNoise3(p * uLeafScale * 2.7 + 7.0) * 0.38; }
#else
uniform highp sampler3D uLsNoise3;
#define lsTexN3(x) textureLod(uLsNoise3, (x) * ${(1 / NOISE3_CELLS).toFixed(8)}, 0.0).r
#if CM_DETAIL == 1
float lsLeafMask(vec3 p) { return textureLod(uLsNoise3, p * uLeafScale * ${(1 / NOISE3_CELLS).toFixed(8)}, 0.0).g; }
#else
float lsLeafMask(vec3 p) { return textureLod(uLsNoise3, p * uLeafScale * ${(1 / NOISE3_CELLS).toFixed(8)}, 0.0).r; }
#endif
#endif
`;

/** twig network: iso-lines of two noise fields, ~1 px wide near the camera, a fine haze far away */
const TWIG_LINES = /* glsl */ `
      // squash space along the direction from the crown centre so the iso-lines run radially, like twigs
      vec3 lsR = vLeafP - vLeafC; vec3 lsD = lsR / max(length(lsR), 1e-3);
      vec3 lsQ = vLeafP - lsD * dot(lsR, lsD) * 0.8;
      float lsNa = lsNoise3(lsQ * 3.2), lsNb = lsNoise3(lsQ * 7.5 + 3.1);
      lsT = abs(lsNa - 0.5) < min(fwidth(lsNa) * 0.8 + 0.002, 0.03) || abs(lsNb - 0.5) < min(fwidth(lsNb) * 0.7 + 0.002, 0.03);
`;

/** Leaf mask + (thinning) discard / twigs for the colour pass. */
function thinBlock(thinning: boolean) {
  if (!thinning) return 'float lsM = lsLeafMask(vLeafP);';
  return /* glsl */ `
    float lsM = lsLeafMask(vLeafP);
    float lsThr = mix(-0.1, 0.86, vLeaf);
    #if CM_DETAIL >= 2
      bool lsT = false;
      ${TWIG_LINES}
      if (lsM > lsThr) {
        // gaps in a leafy crown are see-through; thin / bare crowns show a lacy twig network
        if (vLeaf > 0.6 || !lsT || uTwigOn < 0.5) discard;
        diffuseColor.rgb = uTwig; lsM = 0.5;
      }
    #elif CM_DETAIL == 1
      // twigs only where a crown is actually thinned (aLeaf is per instance, so the branch is coherent);
      // line widths from the position footprint, so no derivatives are taken inside the branch
      float lsPw = length(fwidth(vLeafP));
      bool lsT = false;
      if (vLeaf <= 0.6) {
        vec3 lsR = vLeafP - vLeafC; vec3 lsD = lsR / max(length(lsR), 1e-3);
        vec3 lsQ = vLeafP - lsD * dot(lsR, lsD) * 0.8;
        float lsNa = lsTexN3(lsQ * 3.2), lsNb = lsTexN3(lsQ * 7.5 + 3.1);
        lsT = abs(lsNa - 0.5) < min(lsPw * 3.2 * 0.8 + 0.002, 0.03) || abs(lsNb - 0.5) < min(lsPw * 7.5 * 0.7 + 0.002, 0.03);
      }
      if (lsM > lsThr) {
        if (vLeaf > 0.6 || !lsT || uTwigOn < 0.5) discard;
        diffuseColor.rgb = uTwig; lsM = 0.5;
      }
    #else
      // low: no extra noise; a thin band of the leaf mask itself stands in for the twigs
      float lsW = min(fwidth(lsM) * 0.8 + 0.002, 0.03);
      if (lsM > lsThr) {
        if (vLeaf > 0.6 || abs(lsM - 0.5 * (lsThr + 1.0)) > lsW || uTwigOn < 0.5) discard;
        diffuseColor.rgb = uTwig; lsM = 0.5;
      }
    #endif
  `;
}

function patch(shader: THREE.WebGLProgramParametersWithUniforms, uniforms: Record<string, THREE.IUniform>, depth: boolean, thinning: boolean) {
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\n${VERT_DECL}`)
    .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERT_BODY}`);
  if (depth) {
    // shadows: thinned crowns drop their gaps (no twig iso-lines); full crowns need no fragment work at all
    if (!thinning) return;
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAG_DECL}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        if (lsLeafMask(vLeafP) > mix(-0.1, 0.86, vLeaf)) discard;`);
    return;
  }
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>\n${FRAG_DECL}`)
    .replace('#include <color_fragment>', `#include <color_fragment>
      ${thinBlock(thinning)}
      diffuseColor.rgb *= mix(1.0, 0.62 + 0.75 * (1.0 - lsM), uClump);
      #if CM_DETAIL >= 2
        diffuseColor.rgb *= 1.0 + (lsNoise3(vLeafP * uLeafScale * 6.0) - 0.5) * 0.25 * uClump;
      #elif CM_DETAIL == 1
        diffuseColor.rgb *= 1.0 + (lsTexN3(vLeafP * uLeafScale * 6.0) - 0.5) * 0.25 * uClump;
      #endif`)
    // thin double-sided leaves/blades: keep the authored (upward-ish) normal on back faces
    .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
      #ifdef DOUBLE_SIDED
        normal = normalize(vNormal);
      #endif
      #if CM_DETAIL >= 1
      {
        // bumpy leaf clumps: perturb the normal by the clump mask
        float lsH = lsM * 0.6 / uLeafScale * uClump;
        vec2 dH = vec2(dFdx(lsH), dFdy(lsH));
        vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
        vec3 R1 = cross(sy, normal), R2 = cross(normal, sx);
        float det = dot(sx, R1) * faceDirection;
        normal = normalize(abs(det) * normal - sign(det) * (dH.x * R1 + dH.y * R2));
      }
      #endif`);
}

function makeUniforms(o: FoliageOptions) {
  return {
    uLsTime: envUniforms.uTime,
    uLsWind: envUniforms.uWind,
    // wind sway is applied by finalizeMaterial('foliage') (render pipeline); this is extra, off by default
    uSway: { value: o.sway ?? 0 },
    uLeafScale: { value: o.leafScale ?? 2.2 },
    uClump: { value: o.clump ?? 1 },
    uTwig: { value: new THREE.Color(o.twig ?? '#776a5e') },
    uTwigOn: { value: o.twigs === false ? 0 : 1 },
    // lean tiers only (built on first upload; never at high / ultra, whose programs don't use it)
    uLsNoise3: { get value() { return noise3Texture(); } },
  };
}

export function foliageMaterial(o: FoliageOptions = {}): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0, side: o.side ?? THREE.FrontSide });
  const uniforms = makeUniforms(o);
  const thin = !!o.thinning;
  if (thin) mat.defines = { LS_THIN: '' };
  mat.onBeforeCompile = (s) => patch(s, uniforms, false, thin);
  mat.customProgramCacheKey = () => `cmusim-foliage-${thin ? 1 : 0}`;
  mat.userData.foliageUniforms = uniforms;
  return finalizeMaterial(mat, 'foliage');
}

/** Shadow-pass material matching foliageMaterial(o) (thinned crowns cast thinned shadows, sway matches). */
export function foliageDepthMaterial(o: FoliageOptions = {}): THREE.MeshDepthMaterial {
  const mat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: o.side ?? THREE.FrontSide });
  const uniforms = makeUniforms(o);
  const thin = !!o.thinning;
  if (thin) mat.defines = { LS_THIN: '' };
  mat.onBeforeCompile = (s) => patch(s, uniforms, true, thin);
  mat.customProgramCacheKey = () => `cmusim-foliage-depth-${thin ? 1 : 0}`;
  return trackShadingDetail(mat);
}

/**
 * Shared plain depth material for instanced shadow casters (contract C2): assign it as
 * `mesh.customDepthMaterial` on an InstancedMesh that casts shadows and has no shaped depth material
 * of its own, so three's one default depth material never flips between instanced and non-instanced
 * programs within a shadow pass. (render/materials.ts also makes it the InstancedMesh default.)
 */
export { instancedDepthMaterial } from '../render/materials';
