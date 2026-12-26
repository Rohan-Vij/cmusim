import { layerAt, LAYER_GLSL, LAYERS, LIT_MAX, REACH, TOP } from './bounceGrid';
import { DEPTH, LIFT } from './bounceLight';

/**
 * CM_BOUNCE: the baked bounced light (docs/BOUNCE_LIGHT.md) in the finalized materials, after the IBL scaling. It
 * replaces the open-country ambient of a pixel by what the grid says is seen there: less sky where walls and roofs cover it,
 * and the light those throw back. The same arithmetic as relight() in bounceLight.ts, which the tests check.
 * Compiled at medium and up; a uniform branch until the grid is in (and with ?bounce=off). Two texture units: uBncVis
 * (RGBA8 3D, slice 0 = the base map) and uBncLit (RGBA8 3D, coarse), in the fragment shader of walls and paving only
 * (medium: uBncVis alone).
 */
const f = (v: number) => v.toFixed(4);

/**
 * Crowns, plants, trunks and glass (CM_KIND 3, 4, 5) keep the open-country light: crowns stand clear of walls and have shade of
 * their own, and their many vertices cost more than all the rest together; glass is nearly all reflection.
 */
const USED = 'CM_DETAIL >= 1 && CM_KIND != 3 && CM_KIND != 4 && CM_KIND != 5';

/** the grid lookups at uv, height h over the base map: what the sky leaves (VIS) and what comes back (LIT) */
const LAYER = (h: string) => `float bL = min( ${LAYER_GLSL.replace(/\bh\b/g, h)}, ${f(LAYERS - 1)} );`;
const VIS = (uv: string) => `textureLod( uBncVis, vec3( ${uv}, ( bL + 1.5 ) * ${f(1 / (LAYERS + 1))} ), 0.0 )`;
const LIT = (uv: string) => `textureLod( uBncLit, vec3( ${uv}, ( bL + 0.5 ) * ${f(1 / LAYERS)} ), 0.0 )`;
const BASE = (uv: string) => `uBncK.z + textureLod( uBncVis, vec3( ${uv}, ${f(0.5 / (LAYERS + 1))} ), 0.0 ).r * uBncK.w`;
const FADE = (h: string) => `( 1.0 - smoothstep( ${f(TOP[0])}, ${f(TOP[1])}, ${h} ) )`;

/** walls go back to the open light between these distances from the camera (m): most of a view's wall pixels lie beyond, and those read nothing */
const FAR = { medium: [22, 38], high: [55, 85] };
/** the ground likewise, much farther out: its shade between buildings shows from the air */
const FAR_GROUND = { medium: [110, 170], high: [150, 230] };
/** paving and other things of the grounds: with the terrain they lie on, on medium with the walls */
const FAR_HARD = { medium: FAR.medium, high: FAR_GROUND.high };
const near = (r: typeof FAR, d = 'distance( vCmW, cameraPosition )') => `( 1.0 - smoothstep( CM_DETAIL == 1 ? ${f(r.medium[0])} : ${f(r.high[0])}, CM_DETAIL == 1 ? ${f(r.medium[1])} : ${f(r.high[1])}, ${d} ) )`;
/**
 * The second read, of what comes back, is most of the cost per pixel. Between these distances (m) walls and paving go over to the campus
 * mean (uBncMean), and medium has nothing but that: a wall's own shade stays, only the light in it is no longer its neighbours'.
 * Less comes back in deep shade: over the baked grid this share of the mean, a line up to a quarter of the sky seen sideways.
 */
const FINE = [14, 26];
/** the layer (a fraction) a lookup from the ground falls on */
const GROUND = layerAt(REACH);
/** the arithmetic of relight(): needs bN (world normal) and bV, then bB; gives bOpen, bR, then bAdd */
const TERMS = `
    float bUp = bN.y * bN.y, bTop = bN.y > 0.0 ? bUp : 0.0;
    float bOpen = bTop + 0.5 * ( 1.0 - bUp );
    float bVis = clamp( bTop * bV.x + ( 1.0 - bUp ) * bV.y + dot( bV.zw - ${f(128 / 255)}, bN.xz ), 0.0, 1.0 );
    float bR = ${f(LIFT)} * ( 1.0 + ${f(DEPTH)} * ( min( bVis / max( bOpen, 0.02 ), 1.2 ) - 1.0 ) );`;
const ADD = `
    vec3 bTint = mix( vec3( bB.z, 1.0 - bB.z - bB.w, bB.w ), vec3( 0.3333 ), uBncK.y );
    vec3 bAdd = ( 1.0 - bVis ) * ${f(3 * LIT_MAX)} * bTint * ( bB.x * uBncSky + bB.y * uBncSun );`;
const UNIFORMS = `
  uniform vec4 uBncBox;   // west / north edge (x, z), 1 / width, 1 / depth
  uniform vec4 uBncMean;  // the mean of uBncLit up to 10 m
  uniform vec4 uBncK;     // strength (0 = off), how much paler the colours are, base map: lowest height, range
  uniform vec3 uBncGround, uBncSky, uBncSun;`;

/**
 * CM_BOUNCE_VERTEX (terrain, grass, people and other small moving things): triangles no bigger than the grid's cells, which fill the
 * screen or lie on top of each other on it. All is worked out per vertex; the pixel gets one factor and one colour, and
 * needs no texture unit. The other kinds read the grid per pixel (their walls are single quads), with only the
 * base height from the vertices: it is as smooth as the ground along a wall.
 */
export const CM_BOUNCE_VERT_PARS = /* glsl */ `
#if ${USED}
  uniform highp sampler3D uBncVis;
  #ifdef CM_BOUNCE_VERTEX
  uniform highp sampler3D uBncLit;
  varying vec4 vBnc;      // what is added to the ambient light, what it is multiplied by
  #elif CM_KIND != 0 && ! defined( CM_MASONRY )
  varying float vBncBase; // height of the base map
  #endif${UNIFORMS}
#endif
`;
export const CM_BOUNCE_VERT = /* glsl */ `
#if ${USED}
  #ifdef CM_BOUNCE_VERTEX
  vBnc = vec4( 0.0, 0.0, 0.0, 1.0 );
  // (tufts that don't stand are parked 1 km down, landscape/grass.ts: they fall out here too)
  float bNear = uBncK.x;
  #if CM_KIND == 0
  if ( bNear > 0.0 ) bNear *= ${near(FAR_GROUND)};
  #else
  if ( bNear > 0.0 ) bNear *= ${near(FAR)};
  #endif
  if ( bNear > 0.0 ) {
    #if CM_KIND == 0
    // the ground faces up and is the base map, near enough: one place in the layers, one term of the four
    vec2 bUv = ( vCmW.xz - uBncBox.xy ) * uBncBox.zw;
    float bV = textureLod( uBncVis, vec3( bUv, ${f((GROUND + 1.5) / (LAYERS + 1))} ), 0.0 ).x;
    vec4 bB = textureLod( uBncLit, vec3( bUv, ${f((GROUND + 0.5) / LAYERS)} ), 0.0 );
    vec3 bTint = mix( vec3( bB.z, 1.0 - bB.z - bB.w, bB.w ), vec3( 0.3333 ), uBncK.y );
    vBnc = vec4( ( bNear * ( 1.0 - bV ) * ${f(3 * LIT_MAX)} ) * bTint * ( bB.x * uBncSky + bB.y * uBncSun ),
      1.0 + bNear * ( ${f(LIFT)} * ( 1.0 + ${f(DEPTH)} * ( bV - 1.0 ) ) - 1.0 ) );
    #else
    vec3 bN = inverseTransformDirection( transformedNormal + vec3( 0.0, 1e-5, 0.0 ), viewMatrix ); // (normalized; never of zero length)
    vec3 bP = vCmW + bN * ${f(REACH)};
    vec2 bUv = ( bP.xz - uBncBox.xy ) * uBncBox.zw;
    float bH = bP.y - ( ${BASE('bUv')} );
    float bOn = bNear * ${FADE('bH')};
    ${LAYER('bH')}
    vec4 bV = ${VIS('bUv')}, bB = ${LIT('bUv')};
    ${TERMS}
    ${ADD}
    vBnc = vec4( bOn * ( bAdd - ( 1.0 - bOpen ) * uBncGround * bR ), 1.0 + bOn * ( bR - 1.0 ) );
    #endif
  }
  #elif CM_KIND != 0 && ! defined( CM_MASONRY )
  vBncBase = uBncK.x > 0.0 ? ${BASE('( vCmW.xz - uBncBox.xy ) * uBncBox.zw')} : 0.0;
  #endif
#endif
`;

export const CM_BOUNCE_PARS = /* glsl */ `
#if ${USED}
  #ifdef CM_BOUNCE_VERTEX
  varying vec4 vBnc;
  #else
  uniform highp sampler3D uBncVis;
  #if CM_DETAIL >= 2
  uniform highp sampler3D uBncLit;
  #endif
  #if CM_KIND != 0 && ! defined( CM_MASONRY )
  varying float vBncBase;
  #endif${UNIFORMS}
  #endif
#endif
`;

export const CM_BOUNCE = /* glsl */ `
#if ${USED} && defined( RE_IndirectDiffuse ) && defined( USE_ENVMAP )
#ifdef CM_BOUNCE_VERTEX
{
  iblIrradiance = max( ( irradiance + iblIrradiance ) * vBnc.w + vBnc.rgb - irradiance, vec3( 0.0 ) );
  #if defined( RE_IndirectSpecular )
  radiance *= mix( 1.0, min( vBnc.w, 1.0 ), material.roughness ); // rough sheen dims with the sky; glass keeps its reflections
  #endif
}
#else
float bNear = uBncK.x, bD = distance( vCmW, cameraPosition );
#if CM_KIND == 1
bNear *= ${near(FAR, 'bD')};
#else
bNear *= ${near(FAR_HARD, 'bD')};
#endif
if ( bNear > 0.0 ) {
  vec3 bN = cmN, bP = vCmW + bN * ${f(REACH)}; // look up in front of the surface, never at the probes behind the wall
  vec2 bUv = ( bP.xz - uBncBox.xy ) * uBncBox.zw;
  #if CM_KIND == 0
  float bH = bN.y * ${f(REACH)};
  #elif defined( CM_MASONRY )
  float bH = vCmGround + bN.y * ${f(REACH)}; // the terrain under the wall is the base map, near enough
  #else
  float bH = bP.y - vBncBase;
  #endif
  float bOn = bNear * ${FADE('bH')};
  if ( bOn > 0.0 ) {
    ${LAYER('bH')}
    vec4 bV = ${VIS('bUv')};
    ${TERMS}
    vec4 bB = uBncMean;
    bB.xy *= min( 0.42 + 2.6 * bV.y, 1.07 );
    #if CM_DETAIL >= 2
    float bFine = 1.0 - smoothstep( ${f(FINE[0])}, ${f(FINE[1])}, bD );
    if ( bFine > 0.0 ) bB = mix( bB, ${LIT('bUv')}, bFine );
    #endif
    ${ADD}
    vec3 bWas = irradiance + iblIrradiance, bNow = max( bWas - ( 1.0 - bOpen ) * uBncGround, vec3( 0.0 ) ) * bR + bAdd;
    iblIrradiance = max( iblIrradiance + bOn * ( bNow - bWas ), vec3( 0.0 ) );
  #if defined( RE_IndirectSpecular )
    radiance *= mix( 1.0, min( bR, 1.0 ), bOn * material.roughness );
  #endif
  }
}
#endif
#endif
`;
