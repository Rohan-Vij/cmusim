import * as THREE from 'three';
import { envUniforms } from '../env';
import { LEAF_REPEAT, leafUniforms } from './closeup';
import { TILE } from './lawn';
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
 *   3  (cinema) procedural 3D noise. 2-tap leaf mask, twig iso-lines, clump noise, clump bump
 *   1, 2  texture taps of the shared 3D noise (render/materials.ts noise3Texture()): the two-octave mask in
 *      one tap (two at 2), clump noise, twig iso-lines only on thinned (bare / autumn) crowns, clump bump. The noise mips with
 *      the pixel footprint, so far crowns settle to their mean colour instead of shimmering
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
  /** the face of a clipped hedge (src/landscape/hedges.ts): attribute aHedge = metres (along, round it). From medium up
   *  baked leaves (closeup.ts) instead of the fine noise; no wind sway: clipped twigs stand still */
  hedge?: boolean;
  /** strength of clump shading 0..1 */
  clump?: number;
  /** pulled tree crowns (src/landscape/treeField.ts): the uniforms their vertex fetch needs (uPull, and uMorph in the
   *  colour pass). Positions, AO and normals come from a texture row per archetype; aTree = (leaf density, row) */
  pull?: Record<string, THREE.IUniform>;
  /** scattered plants (src/landscape/plants.ts): thinned smoothly with distance. uniforms uFar = (start m, end m, share
   *  kept at the end, view distance m) and uFarUp (extra view distance per metre of camera height); instance attribute aRank = the plant's place 0..1 in its bucket's thinning order.
   *  A dropped plant shrinks away; the others grow to keep the bed covered; all are gone at the view distance */
  far?: { uFar: THREE.IUniform<THREE.Vector4>; uFarUp: THREE.IUniform<number> };
}

/** first thing in main(): a pulled crown's vertex, morphed toward the impostor's ellipsoid over uMorph (colour pass) */
const PULL_FETCH = /* glsl */ `
#ifdef LS_PULL
  ivec2 pT = ivec2(gl_VertexID, int(aTree.y) * 2);
  vec4 pP = texelFetch(uPull, pT, 0);
  #ifdef CM_KIND
    vec3 pN = texelFetch(uPull, pT + ivec2(0, 1), 0).xyz;
    int pW = textureSize(uPull, 0).x - 1;
    vec3 pC = texelFetch(uPull, ivec2(pW, pT.y), 0).xyz, pH = texelFetch(uPull, ivec2(pW, pT.y + 1), 0).xyz;
    float pM = smoothstep(uMorph.x, uMorph.y, distance(cameraPosition, (modelMatrix * instanceMatrix * vec4(pC, 1.0)).xyz));
    if (pM > 0.0) {
      vec3 pQ = (pP.xyz - pC) / pH; pQ /= max(length(pQ), 1e-3);
      pP = mix(pP, vec4(pC + pH * pQ * 0.95, 0.825 + 0.21375 * pQ.y), pM);
      pN = mix(normalize(pN), normalize(pQ / pH), pM);
    }
  #endif
#endif
`;

const VERT_DECL = /* glsl */ `
uniform float uLsTime; uniform vec2 uLsWind; uniform float uSway;
varying vec3 vLeafP; varying vec3 vLeafC;
#ifdef LS_PULL
attribute vec2 aTree; uniform highp sampler2D uPull; uniform vec2 uMorph;
#define aLeaf aTree.x
#elif defined( LS_THIN )
attribute float aLeaf;
#endif
#ifdef LS_THIN
varying float vLeaf;
#endif
#ifdef LS_FAR
attribute float aRank; uniform vec4 uFar; uniform float uFarUp;
#endif
#ifdef LS_HEDGE
attribute vec2 aHedge; varying vec2 vHedge;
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
#ifdef LS_HEDGE
  vHedge = aHedge;
#endif
#ifdef LS_FAR
  {
    vec4 fO = modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
    float fD = distance(cameraPosition.xz, fO.xz) - uFarUp * max(cameraPosition.y - fO.y, 0.0);
    float fK = mix(1.0, uFar.z, smoothstep(uFar.x, uFar.y, fD));
    float fS = clamp((fK * 1.12 - aRank) / 0.12, 0.0, 1.0) * (1.0 - smoothstep(uFar.w - 14.0, uFar.w, fD));
    float fG = inversesqrt(fK);
    transformed *= vec3(fG, mix(1.0, fG, 0.35), fG) * fS;
  }
#endif
#ifndef LS_PULL
  {
    float hgt = max(position.y, 0.0);
    float ph = uLsTime * 1.6 + lsW.x * 0.21 + lsW.z * 0.17;
    float ws = 0.35 + length(uLsWind) * 0.25;
    transformed.x += (uLsWind.x * 0.02 + sin(ph) * 0.03 * ws) * uSway * hgt;
    transformed.z += (-uLsWind.y * 0.02 + cos(ph * 1.13) * 0.03 * ws) * uSway * hgt;
  }
#endif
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
#if defined( LS_HEDGE ) && CM_DETAIL >= 1
  #define LS_LEAVES
  uniform sampler2D uHedgeLeaf; varying vec2 vHedge; vec4 lsHl;
#endif
${GLSL_NOISE}
#if CM_DETAIL >= 3
float lsLeafMask(vec3 p) { return lsNoise3(p * uLeafScale) * 0.62 + lsNoise3(p * uLeafScale * 2.7 + 7.0) * 0.38; }
#else
uniform highp sampler3D uLsNoise3;
// mip of the pixel footprint at a noise frequency of 1 (set at the start of the colour pass; 0 in the depth pass)
float lsLod0 = -99.0;
#define lsTexN3(x, s) textureLod(uLsNoise3, (x) * ${(1 / NOISE3_CELLS).toFixed(8)}, max(lsLod0 + log2(s), 0.0)).r
#if CM_DETAIL >= 2
float lsLeafMask(vec3 p) { return lsTexN3(p * uLeafScale, uLeafScale) * 0.62 + lsTexN3(p * uLeafScale * 2.7 + 7.0, uLeafScale * 2.7) * 0.38; }
#elif CM_DETAIL == 1
float lsLeafMask(vec3 p) { return textureLod(uLsNoise3, p * uLeafScale * ${(1 / NOISE3_CELLS).toFixed(8)}, max(lsLod0 + log2(uLeafScale), 0.0)).g; }
#else
float lsLeafMask(vec3 p) { return textureLod(uLsNoise3, p * uLeafScale * ${(1 / NOISE3_CELLS).toFixed(8)}, 0.0).r; }
#endif
#endif
`;

/** twig network: iso-lines of two noise fields, ~1 px wide near the camera, a fine haze far away */
/** texels of the 3D noise per lattice cell */
const LS_TEXELS = 4;
const TWIG_LINES = /* glsl */ `
      // squash space along the direction from the crown centre so the iso-lines run radially, like twigs
      vec3 lsR = vLeafP - vLeafC; vec3 lsD = lsR / max(length(lsR), 1e-3);
      vec3 lsQ = vLeafP - lsD * dot(lsR, lsD) * 0.8;
      float lsNa = lsNoise3(lsQ * 3.2), lsNb = lsNoise3(lsQ * 7.5 + 3.1);
      lsT = abs(lsNa - 0.5) < min(fwidth(lsNa) * 0.8 + 0.002, 0.03) || abs(lsNb - 0.5) < min(fwidth(lsNb) * 0.7 + 0.002, 0.03);
`;

/** Leaf mask + (thinning) discard / twigs for the colour pass. */
function thinBlock(thinning: boolean) {
  const lod = /* glsl */ `
    #if CM_DETAIL < 3
      float lsPw = length(fwidth(vLeafP));
      // fwidth sums both axes (half of it is the footprint); one mip finer still keeps the leaf grain crisp
      lsLod0 = log2(max(lsPw * ${(LS_TEXELS / 4).toFixed(1)}, 1e-4));
    #endif`;
  if (!thinning) return `${lod}
    #ifdef LS_LEAVES
      #if CM_DETAIL >= 3
        lsHl = texture2D(uHedgeLeaf, vHedge * ${LEAF_REPEAT.toFixed(4)});
        float lsM = lsNoise3(vLeafP * 2.6);
      #else
        // its mip from the footprint, one probe: the anisotropic tap cost 2 ms on an integrated GPU with a hedge in the face
        lsHl = textureLod(uHedgeLeaf, vHedge * ${LEAF_REPEAT.toFixed(4)}, log2(max(lsPw * ${(TILE * LEAF_REPEAT * 0.4).toFixed(1)}, 1e-3)));
        float lsM = lsTexN3(vLeafP * 2.6, 2.6);
      #endif
    #else
      float lsM = lsLeafMask(vLeafP);
    #endif`;
  return /* glsl */ `
    ${lod}
    #if CM_DETAIL < 3
      // a thinned crown's gaps are its shape: its mask never blurs to the mean
      if (vLeaf < 0.9) lsLod0 = -99.0;
    #endif
    float lsM = lsLeafMask(vLeafP);
    float lsThr = mix(-0.1, 0.86, vLeaf);
    #if CM_DETAIL >= 3
      bool lsT = false;
      ${TWIG_LINES}
      if (lsM > lsThr) {
        // gaps in a leafy crown are see-through; thin / bare crowns show a lacy twig network
        if (vLeaf > 0.6 || !lsT || uTwigOn < 0.5) discard;
        diffuseColor.rgb = uTwig; lsM = 0.5;
      }
    #elif CM_DETAIL >= 1
      // twigs only where a crown is actually thinned (aLeaf is per instance, so the branch is coherent);
      // line widths from the position footprint, so no derivatives are taken inside the branch
      if (lsM > lsThr) {
        bool lsT = false;
        if (vLeaf <= 0.6 && uTwigOn > 0.5) {
          vec3 lsR = vLeafP - vLeafC; vec3 lsD = lsR / max(length(lsR), 1e-3);
          vec3 lsQ = vLeafP - lsD * dot(lsR, lsD) * 0.8;
          float lsNa = lsTexN3(lsQ * 3.2, 3.2), lsNb = lsTexN3(lsQ * 7.5 + 3.1, 7.5);
          lsT = abs(lsNa - 0.5) < min(lsPw * 3.2 * 0.8 + 0.002, 0.03) || abs(lsNb - 0.5) < min(lsPw * 7.5 * 0.7 + 0.002, 0.03);
        }
        if (!lsT) discard;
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

function patch(shader: THREE.WebGLProgramParametersWithUniforms, uniforms: Record<string, THREE.IUniform>, depth: boolean, thinning: boolean, pull: boolean) {
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\n${VERT_DECL}`)
    .replace('#include <begin_vertex>', `${pull ? 'vec3 transformed = pP.xyz;' : '#include <begin_vertex>'}\n${VERT_BODY}`);
  if (pull) {
    shader.vertexShader = shader.vertexShader
      .replace('#include <uv_vertex>', `${PULL_FETCH}\n#include <uv_vertex>`)
      .replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb *= pP.w;')
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = pN;')
      // the impostor's height gradient runs over the crown box, not the tree
      .replace('#include <project_vertex>', '#include <project_vertex>\n#ifdef CM_KIND\nvCmH = mix(vCmH, (pP.y - pC.y) / pH.y, pM);\n#endif');
  }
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
      #ifdef LS_LEAVES
        // each leaf its own light and hue, young ones yellower; dark between them (0.55 = the tile's mean light)
        diffuseColor.rgb *= lsHl.r * 1.8 * mix(vec3(0.9, 0.96, 1.0), vec3(1.16, 1.06, 0.86), lsHl.g);
      #elif CM_DETAIL >= 3
        diffuseColor.rgb *= 1.0 + (lsNoise3(vLeafP * uLeafScale * 6.0) - 0.5) * 0.25 * uClump;
      #elif CM_DETAIL >= 1
        diffuseColor.rgb *= 1.0 + (lsTexN3(vLeafP * uLeafScale * 6.0, uLeafScale * 6.0) - 0.5) * 0.25 * uClump;
      #endif`)
    // thin double-sided leaves/blades: keep the authored (upward-ish) normal on back faces
    .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
      #ifdef DOUBLE_SIDED
        normal = normalize(vNormal);
      #endif
      #if CM_DETAIL >= 1
      {
        // bumpy leaf clumps: perturb the normal by the clump mask
        #ifdef LS_LEAVES
          float lsH = lsM * 0.05 + lsHl.b * 0.014;
        #else
          float lsH = lsM * 0.6 / uLeafScale * uClump;
        #endif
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
    // built on first upload
    uLsNoise3: { get value() { return noise3Texture(); } },
    ...(o.hedge ? leafUniforms : {}),
    ...o.pull,
    ...o.far,
  };
}

export function foliageMaterial(o: FoliageOptions = {}): THREE.MeshStandardMaterial {
  const pull = !!o.pull;
  const mat = new THREE.MeshStandardMaterial({ vertexColors: !pull, roughness: 0.85, metalness: 0, side: o.side ?? THREE.FrontSide });
  const uniforms = makeUniforms(o);
  const thin = !!o.thinning;
  mat.defines = { ...(thin ? { LS_THIN: '' } : {}), ...(pull ? { LS_PULL: '' } : {}), ...(o.far ? { LS_FAR: '' } : {}), ...(o.hedge ? { LS_HEDGE: '', CM_NO_SWAY: '' } : {}) };
  mat.onBeforeCompile = (s) => patch(s, uniforms, false, thin, pull);
  mat.customProgramCacheKey = () => `cmusim-foliage-${thin ? 1 : 0}${pull ? 'p' : ''}${o.far ? 'f' : ''}${o.hedge ? 'h' : ''}`;
  mat.userData.foliageUniforms = uniforms;
  return finalizeMaterial(mat, 'foliage');
}

/** Shadow-pass material matching foliageMaterial(o) (thinned crowns cast thinned shadows, sway matches). */
export function foliageDepthMaterial(o: FoliageOptions = {}): THREE.MeshDepthMaterial {
  const mat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: o.side ?? THREE.FrontSide });
  const uniforms = makeUniforms(o);
  const thin = !!o.thinning, pull = !!o.pull;
  mat.defines = { ...(thin ? { LS_THIN: '' } : {}), ...(pull ? { LS_PULL: '' } : {}) };
  mat.onBeforeCompile = (s) => patch(s, uniforms, true, thin, pull);
  mat.customProgramCacheKey = () => `cmusim-foliage-depth-${thin ? 1 : 0}${pull ? 'p' : ''}`;
  return trackShadingDetail(mat);
}

/**
 * Shared plain depth material for instanced shadow casters (contract C2): assign it as
 * `mesh.customDepthMaterial` on an InstancedMesh that casts shadows and has no shaped depth material
 * of its own, so three's one default depth material never flips between instanced and non-instanced
 * programs within a shadow pass. (render/materials.ts also makes it the InstancedMesh default.)
 */
export { instancedDepthMaterial } from '../render/materials';
