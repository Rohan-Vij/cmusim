import * as THREE from 'three';
import { finalizeMaterial } from '../render/materials';
import { GLSL_NOISE } from './util';

/**
 * Far vegetation: tree impostors, and the "flying" switch that drops near-ground plants and grass.
 *
 * Tree impostors (src/landscape/trees.ts swaps them in for the LOD2 ellipsoid at low / medium / high):
 * each tree is two camera-facing cards in one instanced draw per 64 m cell (the far 256 m blocks of
 * src/landscape/farTrees.ts aggregate them like any LOD2 mesh, so far blocks draw them too):
 *   crown  a square card in front of the crown, sized to cover its bounding sphere. The fragment shader
 *          ray-casts the crown ellipsoid (the unit-box sphere of radius 0.95 the LOD2 mesh uses, mapped
 *          by the instance matrix), discards misses and writes the hit's depth and normal, so the card
 *          lights, fogs, occludes and intersects like the LOD2 ellipsoid it replaces (2 tris, not 48).
 *   trunk  a vertical card along the LOD2 trunk stub (box y -4.2 .. -0.3, into the ground like the stub).
 * Colours: the instance colour (the same per-tree seasonal crown colour as the 3D crowns), the LOD2 vertex
 * shading (darker underneath) and the trunk at 0.22 of it, as on the stub. Per-instance `aLeaf` (0 bare
 * .. 1 full) thins the crown with the 3D crowns' leaf-mask threshold; where there are no leaves a
 * screen-dithered twig haze is left, denser through the middle of the crown.
 * Fade-in: within uImpFade (start, band) metres of the switch distance the card is dithered in by distance
 * while the cell still draws its LOD1 crowns too (ChunkLOD keeps LOD1 up through the band), so the switch
 * has no hard edge. Impostors never cast shadows (the shadow atlas only sees the 3D levels).
 * One program (main pass only; there is no depth variant because impostors never cast).
 */

/** box-space crown radius (the LOD2 ellipsoid: SphereGeometry(0.95) in the unit crown box) */
const CROWN_R = 0.95;
/** LOD2 trunk stub in crown-box units: bottom / top y and radius (fraction of the box's x half-size) */
const TRUNK_Y0 = -4.2;
const TRUNK_Y1 = -0.3;
const TRUNK_R = 0.065;

export const impostorUniforms = {
  /** (start distance m, band m): the card dithers in from start to start + band (band 0 = no fade) */
  uImpFade: { value: new THREE.Vector2(0, 0) },
  /** twig haze colour (the 3D crowns' bare-twig colour) */
  uImpTwig: { value: new THREE.Color('#776a5e') },
  /** 1 at low (src/landscape/treeLow.ts): crowns solid (no noise), bare (aLeaf < .35) ones a twig haze, like its solid trees */
  uImpSolid: { value: 0 },
};

let sharedMaterial: THREE.MeshStandardMaterial | null = null;
let sharedGeometry: THREE.BufferGeometry | null = null;

/**
 * The impostor card geometry: 8 vertices (crown card + trunk card), 4 triangles. `aImp` = (corner x,
 * corner y, part); positions only give the bounds (crown box + trunk stub) for culling and the far blocks.
 */
function baseGeometry() {
  if (sharedGeometry) return sharedGeometry;
  const g = new THREE.BufferGeometry();
  const imp = [-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1];
  // bounds only: crown box corners (alternating z so the box spans it) and the stub
  const pos = [-1, -1, -1, 1, -1, 1, 1, 1, -1, -1, 1, 1,
    -TRUNK_R, TRUNK_Y0, 0, TRUNK_R, TRUNK_Y0, 0, TRUNK_R, TRUNK_Y1, 0, -TRUNK_R, TRUNK_Y1, 0];
  const nrm = new Float32Array(24);
  for (let i = 0; i < 8; i++) nrm[i * 3 + 2] = 1;
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  g.setAttribute('aImp', new THREE.Float32BufferAttribute(imp, 3));
  g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  sharedGeometry = g;
  return g;
}

/** impostor geometry for an InstancedMesh: shared cards + this mesh's per-instance aLeaf */
export function impostorGeometry(leaf: THREE.InstancedBufferAttribute): THREE.BufferGeometry {
  const src = baseGeometry();
  const g = new THREE.BufferGeometry();
  g.setIndex(src.index);
  for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a);
  g.setAttribute('aLeaf', leaf);
  g.boundingBox = src.boundingBox!.clone();
  g.boundingSphere = src.boundingSphere!.clone();
  return g;
}

export function isImpostorGeometry(g: THREE.BufferGeometry) {
  return !!g.getAttribute('aImp');
}

// Shader text goes into the main chunk verbatim, so it is written compactly; the comments live here.
// Varyings: iW world position of the card vertex; iB / iC the vertex and the camera in crown-box space (the box
// the instance matrix maps to the crown); iN0..2 the inverse-transpose of the box -> world matrix (box normal ->
// world normal); iP = (part 0 crown / 1 trunk, corner x, aLeaf, per-tree noise seed).
const VARY = 'varying vec3 iW,iB,iC,iN0,iN1,iN2;varying vec4 iP;\n';
const R2 = (CROWN_R * CROWN_R).toFixed(4);

// Vertex: crown = a camera-facing card just in front of the crown (plane at D0 = D - R), as big as the cone round
// the crown's bounding sphere at that plane; trunk = a vertical card along the stub, turned to the camera round the
// tree's axis. The card corner goes back into object space so the usual instance / model transforms land on it.
const VERT_BODY = /* glsl */ `{
mat4 M=modelMatrix*instanceMatrix;vec3 C=M[3].xyz,A0=M[0].xyz,A1=M[1].xyz,A2=M[2].xyz,T=C-cameraPosition,w;
float D=max(length(T),1e-3);vec3 d=T/D;
if(aImp.z<.5){
C.xz+=cmCrownLean(M[3].xz,.9*length(A1));T=C-cameraPosition;D=max(length(T),1e-3);d=T/D;
float R=${CROWN_R}*max(length(A0),max(length(A1),length(A2)));
vec3 u=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);u-=d*dot(u,d);
u=dot(u,u)>1e-6?normalize(u):vec3(0,1,0);
float D0=max(D-R,D*.25),h=D0*R/sqrt(max(D*D-R*R,1e-4))*1.03;
w=cameraPosition+d*D0+(cross(d,u)*aImp.x+u*aImp.y)*h;
}else{
vec3 s=cross(T,normalize(A1));float l=length(s);
s=l>1e-3*D?s/l:vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]);
w=C+A1*(aImp.y<0.?${TRUNK_Y0}:${TRUNK_Y1})+s*${TRUNK_R}*.5*(length(A0)+length(A2))*aImp.x;
}
transformed=(inverse(M)*vec4(w,1)).xyz;
mat3 Mi=inverse(mat3(M)),Nt=transpose(Mi);
iW=w;iB=Mi*(w-C);iC=Mi*(cameraPosition-C);iN0=Nt[0];iN1=Nt[1];iN2=Nt[2];
iP=vec4(aImp.z,aImp.x,aLeaf,fract(dot(C.xz,vec2(.1031,.1973)))*37.);
}`;

// Fragment, start of main(): crown = the ray from the camera through this fragment against the crown sphere in box
// space (misses discard; the hit's parameter is the same in world space since the map is affine), the LOD2 crown's
// vertex shading, and seasonal thinning: the 3D crowns' leaf-mask threshold on a crown-relative noise, with a twig
// haze where there are no leaves (screen-dithered, denser where the line of sight crosses more crown). Trunk = a
// cylinder normal across the card, 0.22 shading like the LOD2 stub. Then the dithered fade-in by distance past the
// switch (the cell's LOD1 still draws there) and the hit's depth. Leaves iNV (view normal), iS, iT for later chunks.
const FRAG_BEGIN = /* glsl */ `
vec3 iH,iNV;float iS;bool iT=false;
float iD=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
if(iP.x<.5){
vec3 o=iC,r=iB-iC;float a=dot(r,r),b=dot(o,r),c=dot(o,o)-${R2},q=b*b-a*c;
if(q<0.)discard;
float t=(-b-sqrt(q))/a;vec3 h=o+r*t;
iH=cameraPosition+(iW-cameraPosition)*t;
iNV=normalize((viewMatrix*vec4(normalize(mat3(iN0,iN1,iN2)*h),0)).xyz);
iS=.6+.45*(h.y/${CROWN_R}*.5+.5);
if(uImpSolid>.5?iP.z<.35:iP.z<.95&&lsNoise3(h*2.6+iP.w)>mix(-.1,.86,iP.z)){
if(iD>.15+.4*sqrt(max((b*b/a-c)/${R2},0.)))discard;
iT=true;
}
}else{
iH=iW;float u=clamp(iP.y,-1.,1.);iNV=vec3(u,0,sqrt(max(1.-u*u,0.)));iS=.22;
}
if(uImpFade.y>0.&&length(iH-cameraPosition)-uImpFade.x<uImpFade.y*iD)discard;
vec4 iQ=projectionMatrix*viewMatrix*vec4(iH,1);gl_FragDepth=clamp(iQ.z/iQ.w*.5+.5,0.,1.);
`;

/** The shared impostor material (one program). */
export function impostorMaterial(): THREE.MeshStandardMaterial {
  if (sharedMaterial) return sharedMaterial;
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0, side: THREE.DoubleSide });
  mat.name = 'cm-tree-impostor';
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, impostorUniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nattribute vec3 aImp;attribute float aLeaf;${VARY}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERT_BODY}`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform mat4 projectionMatrix;uniform vec2 uImpFade;uniform vec3 uImpTwig;uniform float uImpSolid;${VARY}${GLSL_NOISE}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\n${FRAG_BEGIN}`)
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb=iT?uImpTwig:diffuseColor.rgb*iS;')
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=iNV;');
  };
  mat.customProgramCacheKey = () => 'cmusim-tree-impostor';
  // the crown leans as one in VERT_BODY (cmCrownLean, as the 3D crowns at their centre); no per-vertex sway on the cards
  mat.defines = { CM_NO_SWAY: '' };
  sharedMaterial = finalizeMaterial(mat, 'foliage');
  return sharedMaterial;
}

// ---------------------------------------------------------------------------- flying
/**
 * While flying, the plant scatter and the grass ring are skipped entirely (no draws, no per-frame work)
 * at every preset where FLY_SKIP is true. "Flying" = the camera more than FLY_ALT m above the terrain,
 * or the player in fly mode (setVegetationFlight) and more than FLY_MODE_ALT m up, so toggling fly
 * mode while standing on a lawn does not strip the beds around you.
 */
export const FLY_SKIP: Record<string, boolean> = { low: true, medium: true, high: true, ultra: false };
export const FLY_ALT = 25;
export const FLY_MODE_ALT = 4;
/** metres of hysteresis on both thresholds (no flicker while hovering at the threshold) */
const FLY_HYST = 2;

let flightSource: (() => boolean) | null = null;

/** Wire the player's fly mode (src/main.ts: `setVegetationFlight(() => player.fly)`); null unwires it. */
export function setVegetationFlight(fn: (() => boolean) | null) {
  flightSource = fn;
}

/**
 * True when plants / grass should be skipped for this preset and camera height above the terrain (m).
 * `was`: the previous answer (hysteresis).
 */
export function skipNearVegetation(quality: string, heightAboveGround: number, was = false): boolean {
  if (!(FLY_SKIP[quality] ?? true)) return false;
  const h = was ? FLY_HYST : -FLY_HYST;
  if (heightAboveGround > FLY_ALT - h) return true;
  return heightAboveGround > FLY_MODE_ALT - h && !!flightSource?.();
}
