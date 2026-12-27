import * as THREE from 'three';
import { NOISE_CELLS, renderUniforms } from './materials';

/**
 * The marks water leaves under a sill or a ledge: strips on the wall below it (found once, when the hero pack is baked:
 * src/heroes/ledges.ts) that darken what is behind them. They multiply the finished wall, so they need no light, shadow,
 * snow or wetness of their own and look right at any hour; one tap of the shared noise makes the runs. Past FAR m the
 * vertex shader drops them, so a far wall pays nothing, and they are off at low.
 */
const NEAR = 40;
export const FAR = 85;

const VERT = /* glsl */ `
attribute vec4 cmStreak;
varying vec3 vRun; // along the wall (m), down 0..1, strength
varying vec2 vEnd; // to either end of the strip (m)
varying float vY;
#include <fog_pars_vertex>
void main() {
  vec4 w = modelMatrix * vec4( position, 1.0 );
  vec4 mvPosition = viewMatrix * w;
  float near = 1.0 - smoothstep( ${NEAR.toFixed(1)}, ${FAR.toFixed(1)}, distance( w.xyz, cameraPosition ) );
  // (x + 0.73 z: no wall direction on campus is square to it)
  vRun = vec3( w.x + 0.73 * w.z, cmStreak.x, cmStreak.y * near );
  vY = w.y;
  vEnd = cmStreak.zw;
  gl_Position = near > 0.0 ? projectionMatrix * mvPosition : vec4( 2.0, 2.0, 2.0, 1.0 );
  #include <fog_vertex>
}`;

const FRAG = /* glsl */ `
uniform sampler2D uCmNoise;
varying vec3 vRun;
varying vec2 vEnd;
varying float vY;
#include <fog_pars_fragment>
void main() {
  float n = texture2D( uCmNoise, vec2( vRun.x * 4.7, vY * 0.11 + vRun.x * 0.07 ) * ${(1 / NOISE_CELLS).toFixed(8)} ).b;
  float down = clamp( vRun.y, 0.0, 1.0 );
  float a = vRun.z * smoothstep( 0.35 + 0.3 * down, 0.8, n ) * ( 1.0 - down ) * ( 1.0 - down * down ) * smoothstep( 0.0, 0.18, min( vEnd.x, vEnd.y ) );
  #ifdef USE_FOG
    #ifdef FOG_EXP2
      a *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
    #else
      a *= 1.0 - smoothstep( fogNear, fogFar, vFogDepth );
    #endif
  #endif
  gl_FragColor = vec4( 1.0 - a * vec3( 0.92, 0.97, 1.0 ), 1.0 );
}`;

/** numbers per strip: its upper corner (x, y, z), the way to the other one (dx, dz) and its height, all in mm */
export const STRIP_INTS = 6;

/** The quads of baked strips: position, and cmStreak = (0 at the ledge .. 1 at the strip's foot, strength, metres to either end). */
export function stripGeometry(strips: Int32Array, strength: number): THREE.BufferGeometry {
  const n = strips.length / STRIP_INTS, P = new Float32Array(n * 12), S = new Float32Array(n * 16), I = new Uint16Array(n * 6);
  for (let i = 0; i < n; i++) {
    const [x, y, z, dx, dz, h] = Array.from(strips.subarray(i * STRIP_INTS, (i + 1) * STRIP_INTS), (v) => v / 1000);
    P.set([x, y, z, x + dx, y, z + dz, x + dx, y - h, z + dz, x, y - h, z], i * 12);
    const l = Math.hypot(dx, dz);
    S.set([0, strength, 0, l, 0, strength, l, 0, 1, strength, l, 0, 1, strength, 0, l], i * 16);
    for (const [k, v] of [0, 3, 2, 0, 2, 1].entries()) I[i * 6 + k] = i * 4 + v;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('cmStreak', new THREE.BufferAttribute(S, 4));
  g.setIndex(new THREE.BufferAttribute(I, 1));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

let material: THREE.ShaderMaterial | null = null;
/** the one material of every hero's strips */
export function streakMaterial(): THREE.ShaderMaterial {
  if (material) return material;
  const m = material = new THREE.ShaderMaterial({
    name: 'cm-streaks', vertexShader: VERT, fragmentShader: FRAG, fog: true,
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uCmNoise: renderUniforms.uCmNoise },
    transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, toneMapped: false,
    blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2,
  });
  if (typeof window !== 'undefined') {
    window.addEventListener('cmusim:quality', (e) => {
      const q = (e as CustomEvent<{ quality?: string }>).detail?.quality;
      if (q) m.visible = q !== 'low';
    });
    window.dispatchEvent(new CustomEvent('cmusim:quality-request'));
  }
  return m;
}
