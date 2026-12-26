import * as THREE from 'three';
import { finalizeMaterial, NOISE3_CELLS, noise3Texture, trackShadingDetail } from '../render/materials';
import { foliageDepthMaterial, foliageMaterial } from './foliage';

/**
 * Materials of the pulled trees (src/landscape/treeField.ts): the vertex shaders read each archetype's shape from a
 * small float texture (a row per archetype, picked by the instance attribute `aTree` = (leaf density, row)), so every
 * archetype draws in ONE instanced call.
 *
 *   crown   src/landscape/foliage.ts material with `pull` (positions + AO, normals; morphs to the impostor's ellipsoid
 *           just before the impostor takes over), its depth variant likewise
 *   wood    tapered prisms (attribute aSeg = segment slot, ring 0 / 1, cos, sin of the corner) along the segments of
 *           bareTrees.ts SEG. Trunk and limbs (class 0) take the tree's full scale; finer wood stays round under it,
 *           bends its normals toward the crown's outside so it lights evenly, and narrows away once it would draw thinner
 *           than ~0.4 px, so it fades into the haze instead of aliasing; twigs (class 2) are gone by uTwigFar.y
 *   haze    the twig haze shell of a leaf-off crown: alpha-blended, a cloud of fine twigs. Both its sides draw: the limbs stand
 *           between them, so only half of the haze veils them
 */
export const treeUniforms = {
  /** pixels per world unit at view distance 1 (set per frame by TreeField) */
  uBarePx: { value: 500 },
  /** distance band (m) over which the tertiary twigs narrow to nothing */
  uTwigFar: { value: new THREE.Vector2(50, 70) },
  /** distance band (m) over which a 3D crown morphs to the impostor's ellipsoid */
  uMorph: { value: new THREE.Vector2(1e6, 1e6 + 1) },
  /** haze opacity per shell layer */
  uHazeA: { value: 0.34 },
};

const PULL_DECL = /* glsl */ `
attribute vec2 aTree;
uniform highp sampler2D uPull;
`;

/** `tex`: src/landscape/treeField.ts crown texture; thin: thinned crowns (leaf-gap discard) */
export function crownMaterial(tex: THREE.Texture, thin: boolean) {
  return foliageMaterial({ thinning: thin, leafScale: 3.0, twigs: false, pull: { uPull: { value: tex }, uMorph: treeUniforms.uMorph } });
}
export function crownDepthMaterial(tex: THREE.Texture, thin: boolean) {
  return foliageDepthMaterial({ thinning: thin, leafScale: 3.0, twigs: false, pull: { uPull: { value: tex } } });
}

const WOOD_DECL = /* glsl */ `
${PULL_DECL}
attribute vec4 aSeg;
uniform float uBarePx; uniform vec2 uTwigFar;
`;
// before anything else in main(): the prism corner (wP, unit tree space) and its normal (wN, for three's instancing)
// ribbon: the segment as one flat strip (aSeg.z = -1 / 1) turned to the viewer, or in the shadow pass to the sun, where it has
// exactly the prism's silhouette (for scaled trunks and limbs: turned in tree space)
const woodFetch = (depth: boolean, ribbon: boolean) => /* glsl */ `
ivec2 wT = ivec2(int(aSeg.x) * 3, int(aTree.y));
vec4 wA = texelFetch(uPull, wT, 0), wB = texelFetch(uPull, wT + ivec2(1, 0), 0), wC = texelFetch(uPull, wT + ivec2(2, 0), 0);
mat3 wM = mat3(instanceMatrix);
bool wFine = wC.x > 0.5;
vec3 wD = wB.xyz - wA.xyz;
if (wFine) wD = wM * wD;
wD /= max(length(wD), 1e-6);
${ribbon ? /* glsl */ `
vec3 wL = ${depth ? 'vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])' : 'cameraPosition - (modelMatrix * instanceMatrix * vec4(mix(wA.xyz, wB.xyz, 0.5), 1.0)).xyz'};
if (!wFine) wL = (transpose(wM) * wL) / vec3(dot(wM[0], wM[0]), dot(wM[1], wM[1]), dot(wM[2], wM[2]));
vec3 wU = cross(wD, wL);
wU /= max(length(wU), 1e-5);
vec3 wO = wU * aSeg.z;
vec3 wP = mix(wA.xyz, wB.xyz, aSeg.y), wN = cross(wU, wD);` : /* glsl */ `
vec3 wU = normalize(cross(wD, abs(wD.y) < 0.95 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
vec3 wO = wU * aSeg.z + cross(wD, wU) * aSeg.w;
vec3 wP = mix(wA.xyz, wB.xyz, aSeg.y), wN = wO;`}
float wR = mix(wA.w, wB.w, aSeg.y);
if (wFine) {
  vec3 wS = vec3(dot(wM[0], wM[0]), dot(wM[1], wM[1]), dot(wM[2], wM[2]));
  float bR = wR * 0.5 * (sqrt(wS.x) + sqrt(wS.z));
${depth ? '' : /* glsl */ `
  vec3 wW = (modelMatrix * instanceMatrix * vec4(wP, 1.0)).xyz;
  float wDist = distance(wW, cameraPosition);
  float bPx = bR * uBarePx / max(wDist, 0.1);
  bR *= smoothstep(0.15, 0.55, bPx) * max(bPx, 0.45) / max(bPx, 1e-4);
  if (wC.x > 1.5) bR *= 1.0 - smoothstep(uTwigFar.x, uTwigFar.y, wDist);
  vec3 wOut = normalize(vec3(wP.x, (wP.y - 0.64) * 0.6, wP.z) + 1e-4) + vec3(0.0, 0.45, 0.0);
  wN = transpose(wM) * normalize(mix(wN, normalize(wM * (wOut / sqrt(wS))), wC.x > 1.5 ? 0.6 : 0.35));
`}
  wP += (transpose(wM) * wO) * bR / wS;
} else wP += wO * wR;
`;

export function woodMaterial(tex: THREE.Texture, ribbon = false): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
  mat.name = 'cm-tree-wood';
  mat.userData.uniforms = { uPull: { value: tex }, uBarePx: treeUniforms.uBarePx, uTwigFar: treeUniforms.uTwigFar };
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${WOOD_DECL}`)
      .replace('#include <uv_vertex>', `${woodFetch(false, ribbon)}\n#include <uv_vertex>`)
      .replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb *= mix(vec3(1.0), vec3(1.9, 1.95, 2.15), mix(wC.y, wC.z, aSeg.y));')
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = wN;')
      .replace('#include <begin_vertex>', 'vec3 transformed = wP;');
  };
  mat.customProgramCacheKey = () => `cmusim-tree-wood${ribbon ? '-ribbon' : ''}`;
  return finalizeMaterial(mat, 'trunk');
}

/** casters are sun-facing ribbons (treeField.ts ribbonGeometry) */
export function woodDepthMaterial(tex: THREE.Texture): THREE.MeshDepthMaterial {
  const mat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  mat.name = 'cm-tree-wood-depth';
  mat.onBeforeCompile = (s) => {
    s.uniforms.uPull = { value: tex };
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${WOOD_DECL}`)
      .replace('#include <uv_vertex>', `${woodFetch(true, true)}\n#include <uv_vertex>`)
      .replace('#include <begin_vertex>', 'vec3 transformed = wP;');
  };
  mat.customProgramCacheKey = () => 'cmusim-tree-wood-depth';
  return trackShadingDetail(mat);
}

const TEX3 = `textureLod(uLsNoise3, (x) * ${(1 / NOISE3_CELLS).toFixed(8)}, 0.0).r`;

/** `tex`: haze shells in crown-box space (rows of positions and normals); the instance matrix maps the box to the crown */
export function hazeMaterial(tex: THREE.Texture): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  mat.name = 'cm-tree-haze';
  mat.forceSinglePass = true; // one draw, not back + front passes: one even tone, the order hardly shows
  mat.userData.uniforms = { uPull: { value: tex }, uHazeA: treeUniforms.uHazeA, uLsNoise3: { get value() { return noise3Texture(); } } };
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${PULL_DECL}\nvarying vec3 vHzN;varying vec3 vHzC;varying vec2 vHzR;`)
      .replace('#include <uv_vertex>', `ivec2 hT=ivec2(gl_VertexID,int(aTree.y)*2);
vec3 hP=texelFetch(uPull,hT,0).xyz,hQ=texelFetch(uPull,hT+ivec2(0,1),0).xyz;
#include <uv_vertex>`)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = hQ;')
      .replace('#include <begin_vertex>', `vec3 transformed = hP;
{mat4 hM=modelMatrix*instanceMatrix;mat3 hA=mat3(hM);vHzN=hA*(hQ/vec3(dot(hA[0],hA[0]),dot(hA[1],hA[1]),dot(hA[2],hA[2])));vHzC=hM[3].xyz;
vHzR=vec2(2./(length(hA[0])+length(hA[2])),fract(dot(vHzC.xz,vec2(.1031,.1973)))*37.);}`);
    // alpha: densest through the middle, fading out well inside the silhouette, broken into radial twig streaks, gone up close
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uHazeA;uniform highp sampler3D uLsNoise3;varying vec3 vHzN;varying vec3 vHzC;varying vec2 vHzR;
#define hzN(x) ${TEX3}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{vec3 hV=cameraPosition-vCmW;float hD=length(hV);hV/=hD;
float ndv=abs(dot(normalize(vHzN),hV));
vec3 hX=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),hY=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);
vec3 hR=vCmW-vHzC;vec2 hP=vec2(dot(hR,hX),dot(hR,hY))*vHzR.x;float rho=length(hP);vec2 hU=hP/max(rho,1e-3);
float sd=vHzR.y;
float f=.6*hzN(vec3(hU*11.,rho*1.5+sd))+.4*hzN(vec3(hU*29.,rho*3.5+sd*1.7));
float aa=clamp(1.-fwidth(f)*2.5,0.,1.)*smoothstep(.06,.3,rho);
float fib=mix(.9,smoothstep(.3,.72,f)*1.9,aa);
diffuseColor.a*=uHazeA*smoothstep(0.,.8,ndv)*fib*smoothstep(1.5,6.,hD);
// light it as a cloud of fine twigs (mostly from above), not as the shell it is drawn on
normal=normalize(normal*.35+(viewMatrix*vec4(0,1,0,0)).xyz*.65);}`);
  };
  mat.customProgramCacheKey = () => 'cmusim-tree-haze';
  return finalizeMaterial(mat, 'trunk');
}
