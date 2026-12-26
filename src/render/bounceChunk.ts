import { LAYER_GLSL, LAYERS, LIT_MAX, REACH, TOP } from './bounceGrid';
import { DEPTH, LIFT } from './bounceLight';

/**
 * CM_BOUNCE: the baked bounced light (docs/BOUNCE_LIGHT.md) in every finalized material, after the IBL scaling. It
 * replaces the open-country ambient of a pixel by what the grid says is seen there: less sky where walls and roofs cover it,
 * and the light those throw back. The same arithmetic as relight() in bounceLight.ts, which the tests check.
 * Compiled at medium and up; a uniform branch until the grid is in (and with ?bounce=off). Two texture units: uBncVis
 * (RGBA8 3D, slice 0 = the base map) and uBncLit (RGBA8 3D, coarse); three fetches, two on the ground.
 */
const f = (v: number) => v.toFixed(4);

export const CM_BOUNCE_PARS = /* glsl */ `
#if CM_DETAIL >= 1
  uniform highp sampler3D uBncVis;
  uniform highp sampler3D uBncLit;
  uniform vec4 uBncBox;   // west / north edge (x, z), 1 / width, 1 / depth
  uniform vec4 uBncK;     // strength (0 = off), how much paler the colours are, base map: lowest height, range
  uniform vec3 uBncGround, uBncSky, uBncSun;
#endif
`;

export const CM_BOUNCE = /* glsl */ `
#if CM_DETAIL >= 1 && defined( RE_IndirectDiffuse ) && defined( USE_ENVMAP )
if ( uBncK.x > 0.0 ) {
  // look up in front of the surface, never at the probes behind the wall
  vec3 bP = vCmW + cmN * ${f(REACH)};
  vec2 bUv = ( bP.xz - uBncBox.xy ) * uBncBox.zw;
#if CM_KIND == 0
  float h = cmN.y * ${f(REACH)}; // the ground is the base map, near enough
#else
  float h = bP.y - uBncK.z - textureLod( uBncVis, vec3( bUv, ${f(0.5 / (LAYERS + 1))} ), 0.0 ).r * uBncK.w;
#endif
  float bOn = uBncK.x * ( 1.0 - smoothstep( ${f(TOP[0])}, ${f(TOP[1])}, h ) );
  if ( bOn > 0.0 ) {
    float bL = min( ${LAYER_GLSL}, ${f(LAYERS - 1)} );
    vec4 bV = textureLod( uBncVis, vec3( bUv, ( bL + 1.5 ) * ${f(1 / (LAYERS + 1))} ), 0.0 );
    vec4 bB = textureLod( uBncLit, vec3( bUv, ( bL + 0.5 ) * ${f(1 / LAYERS)} ), 0.0 );
    float bUp = cmN.y * cmN.y, bTop = cmN.y > 0.0 ? bUp : 0.0;
    float bOpen = bTop + 0.5 * ( 1.0 - bUp );
    float bVis = clamp( bTop * bV.x + ( 1.0 - bUp ) * bV.y + dot( bV.zw - ${f(128 / 255)}, cmN.xz ), 0.0, 1.0 );
    float bR = ${f(LIFT)} * ( 1.0 + ${f(DEPTH)} * ( min( bVis / max( bOpen, 0.02 ), 1.2 ) - 1.0 ) );
    vec3 bTint = mix( vec3( bB.z, 1.0 - bB.z - bB.w, bB.w ), vec3( 0.3333 ), uBncK.y );
    vec3 bWas = irradiance + iblIrradiance;
    vec3 bNow = max( bWas - ( 1.0 - bOpen ) * uBncGround, vec3( 0.0 ) ) * bR
      + ( 1.0 - bVis ) * ${f(3 * LIT_MAX)} * bTint * ( bB.x * uBncSky + bB.y * uBncSun );
    iblIrradiance = max( iblIrradiance + bOn * ( bNow - bWas ), vec3( 0.0 ) );
  #if defined( RE_IndirectSpecular )
    radiance *= mix( 1.0, min( bR, 1.0 ), bOn * material.roughness ); // rough sheen dims with the sky; glass keeps its reflections
  #endif
  }
}
#endif
`;
