import * as THREE from 'three';
import { envUniforms } from '../../env';
import { finalizeMaterial } from '../../render/materials';
import { PART, SHORT } from './models';

/**
 * The vehicles' one opaque material and its glass twin. Everything that moves or lights up on a vehicle is done in the
 * vertex shader from three per-instance vectors, so a frame only uploads 28 numbers a vehicle:
 *   iA  wheel angle, steering angle, lamp bits, doors 0..1
 *   iB  paint, second paint, clothes (packed sRGB), a random 0..1
 *   iC  clip planes ahead / behind (model units along the body), roll and pitch of the body on its springs
 * Vertices: aMo = motion code (1 front wheel, 2 rear wheel, 3 door leaf, 4 steered fork), aPart = part code (models.ts PART),
 * aCol = sqrt(linear colour) and roughness, aPivot = axle centre or the door's slide.
 *
 * The clip planes let a vehicle drive in over the map's edge: what is past the plane is squeezed onto it.
 */
export const LAMP = { DRIVE: 1, TAIL: 2, BRAKE: 4, LEFT: 8, RIGHT: 16, CABIN: 32, FLASH: 64, SIGN: 128 } as const;
/** floats per instance: the matrix and the three vectors */
export const STRIDE = 28;

const PARS = /* glsl */ `
attribute float aMo;
attribute float aPart;
attribute vec4 aCol;
attribute vec4 aPivot;
attribute vec4 iA;
attribute vec4 iB;
attribute vec4 iC;
varying vec3 vNpcCol;
varying vec3 vNpcEmit;
varying float vNpcRough;
bool npcBit( float bits, float b ) { return mod( floor( bits / b ), 2.0 ) > 0.5; }
vec3 npcRgb( float p ) { vec3 c = vec3( floor( p / 65536.0 ), mod( floor( p / 256.0 ), 256.0 ), mod( p, 256.0 ) ) / 255.0; return c * c; }
vec2 npcRot( vec2 v, float a ) { float s = sin( a ), c = cos( a ); return vec2( c * v.x - s * v.y, s * v.x + c * v.y ); }
`;

// runs in <beginnormal_vertex>, before the normal is transformed
const NORMAL = /* glsl */ `
vec3 npcP = floor( position * ${SHORT}.0 + 0.5 ), npcPivot = floor( aPivot.xyz * ${SHORT}.0 + 0.5 );
vec3 npcN = normal;
int npcMo = int( aMo * ${SHORT}.0 + 0.5 );
int npcPart = int( aPart * 127.0 + 0.5 );
if ( npcMo == 1 || npcMo == 2 ) {
  npcP -= npcPivot;
  npcP.yz = npcRot( npcP.yz, - iA.x );
  npcN.yz = npcRot( npcN.yz, - iA.x );
  if ( npcMo == 1 ) { npcP.xz = npcRot( npcP.xz, iA.y ); npcN.xz = npcRot( npcN.xz, iA.y ); }
  npcP += npcPivot;
} else {
  if ( npcMo == 3 ) npcP += vec3( npcPivot.x * min( 1.0, iA.w * 4.0 ), 0.0, npcPivot.z * iA.w );
  if ( npcMo == 4 ) { npcP.xz = npcRot( npcP.xz - npcPivot.xz, iA.y ) + npcPivot.xz; npcN.xz = npcRot( npcN.xz, iA.y ); }
  npcP.y += iC.z * npcP.x + iC.w * npcP.z;
}
npcP.z = clamp( npcP.z, iC.x, iC.y );
vec3 objectNormal = npcN;
vNpcCol = aCol.rgb * aCol.rgb;
vNpcRough = aCol.a;
vNpcEmit = vec3( 0.0 );
float npcL = iA.z;
if ( npcPart == ${PART.PAINT} ) vNpcCol *= npcRgb( iB.x );
else if ( npcPart == ${PART.PAINT2} ) vNpcCol *= npcRgb( iB.y );
else if ( npcPart == ${PART.SHIRT} ) vNpcCol *= npcRgb( iB.z );
else if ( npcPart == ${PART.SKIN} ) vNpcCol *= mix( vec3( 0.62, 0.36, 0.24 ), vec3( 0.11, 0.055, 0.032 ), fract( iB.w * 7.3 ) );
else if ( npcPart == ${PART.HAIR} ) vNpcCol *= mix( vec3( 0.012, 0.009, 0.007 ), vec3( 0.16, 0.085, 0.035 ), pow( fract( iB.w * 13.7 ), 2.0 ) );
else if ( npcPart == ${PART.HEAD} ) vNpcEmit = vec3( 1.0, 0.95, 0.86 ) * ( ( npcBit( npcL, 1.0 ) ? 5.0 : 0.35 ) + ( npcBit( npcL, 64.0 ) ? 9.0 : 0.0 ) );
else if ( npcPart == ${PART.TAIL} ) vNpcEmit = vec3( 1.0, 0.012, 0.006 ) * ( ( npcBit( npcL, 2.0 ) ? 0.4 : 0.0 ) + ( npcBit( npcL, 4.0 ) ? 1.25 : 0.0 ) );
else if ( npcPart == ${PART.STOP} ) vNpcEmit = vec3( 1.0, 0.012, 0.006 ) * ( npcBit( npcL, 4.0 ) ? 1.5 : 0.0 );
else if ( npcPart == ${PART.TURN_L} ) vNpcEmit = vec3( 1.0, 0.36, 0.02 ) * ( npcBit( npcL, 8.0 ) ? 3.6 : 0.0 );
else if ( npcPart == ${PART.TURN_R} ) vNpcEmit = vec3( 1.0, 0.36, 0.02 ) * ( npcBit( npcL, 16.0 ) ? 3.6 : 0.0 );
else if ( npcPart == ${PART.CABIN} ) vNpcEmit = vec3( 0.9, 0.95, 1.0 ) * ( npcBit( npcL, 32.0 ) ? 1.6 : 0.0 );
else if ( npcPart == ${PART.SIGN} ) vNpcEmit = vec3( 1.0, 0.5, 0.1 ) * ( npcBit( npcL, 128.0 ) ? 0.7 : 0.25 );
// the lit cabin of a bus at night: its lining and seats catch the ceiling lamps
if ( npcBit( npcL, 32.0 ) && abs( npcP.x ) < 4300.0 && npcP.y > 3300.0 && ( npcPart == ${PART.PLAIN} || npcPart == ${PART.SHIRT} || npcPart == ${PART.SKIN} ) && npcMo == 0 )
  vNpcEmit += vNpcCol * 0.55;
`;

function install(mat: THREE.MeshStandardMaterial) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uNight = envUniforms.uNight;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `${PARS}\n#include <common>`)
      .replace('#include <beginnormal_vertex>', NORMAL)
      .replace('#include <begin_vertex>', 'vec3 transformed = npcP;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', 'varying vec3 vNpcCol;\nvarying vec3 vNpcEmit;\nvarying float vNpcRough;\n#include <common>')
      .replace('#include <color_fragment>', 'diffuseColor.rgb = vNpcCol;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vNpcRough;')
      // the 'emissive' surface kind scales emission with the night afterwards; the lamps already know the hour
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += vNpcEmit / ( 0.35 + 2.65 * uNight );\n#include <emissivemap_fragment>');
  };
  return finalizeMaterial(mat, 'emissive');
}

export function vehicleMaterials() {
  const solid = install(new THREE.MeshStandardMaterial({ name: 'npc-car', roughness: 0.4, metalness: 0 }));
  const glass = install(new THREE.MeshStandardMaterial({ name: 'npc-car-glass', roughness: 0.06, metalness: 0, transparent: true, opacity: 0.5, depthWrite: false }));
  return { solid, glass };
}

/**
 * The soft dark patch under each vehicle, and at night the headlamps' pools on the road, as one instanced draw on
 * the ground (premultiplied: the patch only darkens, the pool only adds).
 *   gA  x, y, z of the middle, heading    gB  half length, half width, rise per metre ahead and to the right
 *   gC  darkness, light (warm white), tail light (red), spare
 */
export function groundMaterial() {
  const uniforms: Record<string, THREE.IUniform> = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {}]);
  return new THREE.ShaderMaterial({
    name: 'npc-car-ground', uniforms, fog: true, transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4,
    vertexShader: /* glsl */ `
attribute vec4 gA;
attribute vec4 gB;
attribute vec4 gC;
varying vec2 vUv2;
varying vec3 vK;
#include <fog_pars_vertex>
void main() {
  vec2 fwd = vec2( sin( gA.w ), - cos( gA.w ) ), rgt = vec2( cos( gA.w ), sin( gA.w ) );
  float u = position.x * gB.x, w = position.z * gB.y;
  vec3 p = vec3( gA.x + fwd.x * u + rgt.x * w, gA.y + gB.z * u + gB.w * w + 0.05, gA.z + fwd.y * u + rgt.y * w );
  vUv2 = position.xz;
  vK = gC.xyz;
  vec4 mvPosition = viewMatrix * vec4( p, 1.0 );
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`,
    fragmentShader: /* glsl */ `
varying vec2 vUv2;
varying vec3 vK;
#include <fog_pars_fragment>
void main() {
  vec2 q = abs( vUv2 );
  float a = 0.0;
  vec3 c = vec3( 0.0 );
  if ( vK.x > 0.0 ) {
    float d = pow( pow( q.x, 4.0 ) + pow( q.y, 4.0 ), 0.25 );
    a = vK.x * ( 1.0 - smoothstep( 0.62, 1.0, d ) );
  } else {
    // a pool reaching ahead (u from -1 at the bumper to 1), two lobes side by side widening with the distance
    float t = vUv2.x * 0.5 + 0.5, wide = 0.3 + 0.7 * t;
    float s = vUv2.y / wide;
    float lobes = exp( - pow( abs( s ) - 0.32, 2.0 ) * 7.0 );
    float k = lobes * smoothstep( 1.0, 0.55, abs( s ) ) * smoothstep( 0.0, 0.16, t ) * pow( 1.0 - t, 1.4 );
    c = vec3( 1.0, 0.9, 0.72 ) * vK.y * k + vec3( 1.0, 0.05, 0.03 ) * vK.z * ( 1.0 - smoothstep( 0.0, 1.0, length( vUv2 ) ) );
  }
#if defined( USE_FOG ) && defined( FOG_EXP2 )
  float f = exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
  a *= f; c *= f;
#endif
  gl_FragColor = vec4( c, a );
}`,
  });
}
