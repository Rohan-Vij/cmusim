/**
 * What headlights look like from outside, on each race car (raceCarLive.ts): the glare of the two lamps, strong when you stand
 * in the beam and gone beside or behind it, and in rain, snow and fog the beam itself in the air. Two additive materials
 * shared by all cars, compiled in the loader's warm-up; hidden while the lamps are off, the beam also in clear air.
 */
import * as THREE from 'three';
import { env } from '../env';

/** the lamps in the car's frame (as the lenses of raceCarLive.ts) */
const X = 0.228, Y = 0.385, Z = -1.08;
const COLOUR = 'vec3( 0.86, 0.95, 1.0 )';
const uniforms = { uK: { value: 0 }, uAir: { value: 0 } };

const additive = (name: string, vertexShader: string, fragmentShader: string) => new THREE.ShaderMaterial({
  name, vertexShader, fragmentShader, fog: true, transparent: true, depthWrite: false,
  blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), ...uniforms },
});
const FOG = /* glsl */ `
#ifdef USE_FOG
  c *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
#endif`;

function glareMaterial() {
  return additive('racecar-glare', /* glsl */ `
attribute vec2 aCorner;
varying vec2 vQ;
varying float vG;
uniform float uAir;
#include <fog_pars_vertex>
void main() {
  vec3 c = ( modelMatrix * vec4( position, 1.0 ) ).xyz, to = cameraPosition - c;
  float d = length( to );
  float on = dot( to / d, normalize( mat3( modelMatrix ) * vec3( 0.0, 0.0, - 1.0 ) ) );
  vG = 0.12 * smoothstep( 0.0, 0.5, on ) + 0.88 * smoothstep( 0.75, 1.0, on ) * smoothstep( 0.75, 1.0, on );
  vQ = aCorner;
  // it stays a point of light far off, and clear of the lamp's own rim up close
  float size = ( max( 0.2, d * 0.015 ) + 0.02 * sqrt( d ) ) * ( 0.7 + 0.8 * vG ) * ( 1.0 + 0.7 * uAir );
  vec4 mvPosition = viewMatrix * vec4( c + to / d * min( 0.12, d * 0.3 ), 1.0 );
  mvPosition.xy += aCorner * size;
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, /* glsl */ `
varying vec2 vQ;
varying float vG;
uniform float uK, uAir;
#include <fog_pars_fragment>
void main() {
  float r = length( vQ );
  if ( r > 1.0 || vG < 0.004 ) discard;
  float rim = ( 1.0 - r ) * ( 1.0 - r );
  float core = exp( - r * r * 60.0 ), halo = exp( - r * 5.0 ) * 0.26 * ( 1.0 + uAir );
  vec2 q = abs( vQ );
  float star = ( exp( - q.y * 60.0 - q.x * 5.0 ) + 0.5 * exp( - q.x * 60.0 - q.y * 7.0 ) ) * 0.12;
  vec3 c = ${COLOUR} * ( ( core * 5.0 + halo + star ) * rim * vG * uK );
  ${FOG}
  gl_FragColor = vec4( c, 0.0 );
}`);
}

/** the beam in the air is this long (m), this much wider per metre and this much higher */
const LONG = 22, SPREAD = 0.42, RISE = 0.05;
function airMaterial() {
  return additive('racecar-beam-air', /* glsl */ `
varying vec3 vP;
varying vec3 vEye;
#include <fog_pars_vertex>
void main() {
  vP = position;
  vEye = ( inverse( modelMatrix ) * vec4( cameraPosition, 1.0 ) ).xyz;
  vec4 mvPosition = viewMatrix * modelMatrix * vec4( position, 1.0 );
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, /* glsl */ `
varying vec3 vP;
varying vec3 vEye;
uniform float uK, uAir;
#include <fog_pars_fragment>
void main() {
  // from where the look enters the beam to the road or out of the far end, in a few steps
  vec3 d = normalize( vP - vEye );
  float far = 12.0;
  if ( d.y < - 0.001 ) far = min( far, ( vP.y - 0.02 ) / - d.y );
  float step1 = far / 6.0, sum = 0.0;
  float at = fract( sin( dot( gl_FragCoord.xy, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
  for ( int i = 0; i < 6; i ++ ) {
    vec3 p = vP + d * ( ( float( i ) + at ) * step1 );
    float z = ${Z.toFixed(2)} - p.z;
    if ( z < 0.05 || z > ${LONG.toFixed(1)} ) continue;
    vec2 t = ( vec2( p.x ) + vec2( ${X}, - ${X} ) ) / ( z + 0.12 );
    float e = ( p.y - ${Y} ) / ( z + 0.4 );
    sum += dot( exp( - 26.0 * t * t ), vec2( 0.5 ) ) * ( 1.0 - smoothstep( - 0.02, ${RISE}, e ) ) * ( 1.0 - z * ${(1 / LONG).toFixed(4)} ) / ( 1.0 + z * 0.35 );
  }
  // water and ice throw light on, away from the lamps: brighter for who looks into the beam
  float ahead = 0.45 + 1.0 * pow( max( d.z, 0.0 ), 2.0 );
  vec3 c = ${COLOUR} * ( sum * step1 * ahead * uK * uAir * 0.3 );
  ${FOG}
  gl_FragColor = vec4( c, 0.0 );
}`);
}

function glareGeometry() {
  const g = new THREE.BufferGeometry(), p: number[] = [], c: number[] = [], ix: number[] = [];
  for (const s of [-1, 1]) {
    const o = p.length / 3;
    for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { p.push(s * X, Y, Z); c.push(u, v); }
    ix.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('aCorner', new THREE.Float32BufferAttribute(c, 2));
  g.setIndex(ix);
  return g;
}
/** the closed wedge the beam fills */
function airGeometry() {
  const g = new THREE.BufferGeometry(), p: number[] = [];
  for (const z of [0.05, LONG]) {
    const w = X + 0.06 + SPREAD * z, top = Y + 0.03 + RISE * z;
    p.push(-w, 0.02, Z - z, w, 0.02, Z - z, w, top, Z - z, -w, top, Z - z);
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  // near cap, far cap, left, right, top (the bottom is on the road)
  g.setIndex([0, 1, 2, 0, 2, 3, 5, 4, 7, 5, 7, 6, 4, 0, 3, 4, 3, 7, 1, 5, 6, 1, 6, 2, 3, 2, 6, 3, 6, 7]);
  return g;
}

let kit: { glare: THREE.ShaderMaterial; air: THREE.ShaderMaterial; glareGeo: THREE.BufferGeometry; airGeo: THREE.BufferGeometry } | null = null;

export class LampGlow {
  readonly group = new THREE.Group();
  private readonly glare: THREE.Mesh;
  private readonly air: THREE.Mesh;

  constructor() {
    const k = kit ??= { glare: glareMaterial(), air: airMaterial(), glareGeo: glareGeometry(), airGeo: airGeometry() };
    this.group.name = 'headlight-glow';
    this.glare = new THREE.Mesh(k.glareGeo, k.glare);
    this.air = new THREE.Mesh(k.airGeo, k.air);
    this.glare.name = 'headlight-glare'; this.air.name = 'headlight-beam';
    this.glare.renderOrder = 12; this.air.renderOrder = 11; // (over the rain)
    for (const m of [this.glare, this.air]) { m.frustumCulled = false; m.visible = false; m.raycast = () => {}; this.group.add(m); }
  }

  /** `dark` 0 by day .. 1 at night: daylight drowns both */
  update(lit: boolean, dark: number) {
    this.glare.visible = lit;
    // drops and flakes in the air, and fog: 0 in clear air, 1 in thick fog
    const wet = env.precipitation !== 'none' ? 0.2 * Math.min(1, env.precipIntensity * 1.4) : 0;
    const air = Math.max(wet, Math.min(1, Math.max(0, 1 - Math.log(env.visibility / 120) / Math.log(20))));
    this.air.visible = lit && air > 0.03 && dark > 0.03;
    if (!lit) return;
    uniforms.uK.value = (0.12 + 0.88 * dark) * 2 / Math.max(env.exposure, 0.2);
    uniforms.uAir.value = air;
  }

  warm() { this.glare.visible = this.air.visible = true; }
  /** the materials and shapes are every car's */
  dispose() { this.group.removeFromParent(); }
}
