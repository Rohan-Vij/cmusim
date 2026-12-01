import * as THREE from 'three';
import { envUniforms } from '../env';
import { finalizeMaterial } from '../render/materials';
import { GLSL_NOISE } from './util';

/**
 * Stylized foliage shading shared by tree crowns, shrubs, hedges and plants:
 *  - leaf-clump breakup from world-space 3D noise (darker gaps, lighter clumps)
 *  - optional per-instance leaf density `aLeaf` (0 = bare .. 1 = full): fragments outside the leaf
 *    mask either become a lacy twig network (bare-winter / thinning-autumn crowns) or are discarded
 *  - gentle wind sway from envUniforms (uWind, uTime), scaled by object-space height
 * The matching depth material keeps shadows consistent with the thinned crowns.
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
uniform float uLeafScale; uniform float uClump; uniform vec3 uTwig;
varying vec3 vLeafP; varying vec3 vLeafC;
#ifdef LS_THIN
varying float vLeaf;
#endif
${GLSL_NOISE}
float lsLeafMask(vec3 p) { return lsNoise3(p * uLeafScale) * 0.62 + lsNoise3(p * uLeafScale * 2.7 + 7.0) * 0.38; }
`;

function patch(shader: THREE.WebGLProgramParametersWithUniforms, uniforms: Record<string, THREE.IUniform>, depth: boolean) {
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\n${VERT_DECL}`)
    .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERT_BODY}`);
  const thin = /* glsl */ `
    float lsM = lsLeafMask(vLeafP);
    #ifdef LS_THIN
      // twig network: iso-lines of two noise fields, ~1 px wide near the camera, a fine haze far away
      // squash space along the direction from the crown centre so the iso-lines run radially, like twigs
      vec3 lsR = vLeafP - vLeafC; vec3 lsD = lsR / max(length(lsR), 1e-3);
      vec3 lsQ = vLeafP - lsD * dot(lsR, lsD) * 0.8;
      float lsNa = lsNoise3(lsQ * 3.2), lsNb = lsNoise3(lsQ * 7.5 + 3.1);
      bool lsT = abs(lsNa - 0.5) < min(fwidth(lsNa) * 0.8 + 0.002, 0.03) || abs(lsNb - 0.5) < min(fwidth(lsNb) * 0.7 + 0.002, 0.03);
      if (lsM > mix(-0.1, 0.86, vLeaf)) {
        // gaps in a leafy crown are see-through; thin / bare crowns show a lacy twig network
        if (vLeaf > 0.6 || !lsT) discard;
        ${depth ? '' : 'diffuseColor.rgb = uTwig; lsM = 0.5;'}
      }
    #endif
  `;
  if (depth) {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAG_DECL}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\n${thin}`);
  } else {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAG_DECL}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        ${thin}
        diffuseColor.rgb *= mix(1.0, 0.62 + 0.75 * (1.0 - lsM), uClump);
        diffuseColor.rgb *= 1.0 + (lsNoise3(vLeafP * uLeafScale * 6.0) - 0.5) * 0.25 * uClump;`)
      // thin double-sided leaves/blades: keep the authored (upward-ish) normal on back faces
      .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
        #ifdef DOUBLE_SIDED
          normal = normalize(vNormal);
        #endif
        {
          // bumpy leaf clumps: perturb the normal by the clump mask
          float lsH = lsM * 0.6 / uLeafScale * uClump;
          vec2 dH = vec2(dFdx(lsH), dFdy(lsH));
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
          vec3 R1 = cross(sy, normal), R2 = cross(normal, sx);
          float det = dot(sx, R1) * faceDirection;
          normal = normalize(abs(det) * normal - sign(det) * (dH.x * R1 + dH.y * R2));
        }`);
  }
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
  };
}

export function foliageMaterial(o: FoliageOptions = {}): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0, side: o.side ?? THREE.FrontSide });
  const uniforms = makeUniforms(o);
  if (o.thinning) mat.defines = { LS_THIN: '' };
  mat.onBeforeCompile = (s) => patch(s, uniforms, false);
  mat.customProgramCacheKey = () => `cmusim-foliage-${o.thinning ? 1 : 0}`;
  mat.userData.foliageUniforms = uniforms;
  return finalizeMaterial(mat, 'foliage');
}

/** Shadow-pass material matching foliageMaterial(o) (thinned crowns cast thinned shadows, sway matches). */
export function foliageDepthMaterial(o: FoliageOptions = {}): THREE.MeshDepthMaterial {
  const mat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: o.side ?? THREE.FrontSide });
  const uniforms = makeUniforms(o);
  if (o.thinning) mat.defines = { LS_THIN: '' };
  mat.onBeforeCompile = (s) => patch(s, uniforms, true);
  mat.customProgramCacheKey = () => `cmusim-foliage-depth-${o.thinning ? 1 : 0}`;
  return mat;
}
