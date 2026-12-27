/**
 * GLSL snippets injected into the built-in MeshStandard/MeshPhysical shaders by
 * finalizeMaterial (see materials.ts). Everything is prefixed `cm` to avoid clashes
 * with three.js chunk symbols.
 *
 * Injection points (fragment):
 *   after <common>                 → CM_FRAG_PARS (uniforms, varyings, noise helpers)
 *   after <normal_fragment_maps>   → CM_SURFACE_BEGIN + per-kind block + CM_WEATHER
 *                                    (edits diffuseColor / roughnessFactor / normal, sets cmEmit, cmF0)
 *   after <emissivemap_fragment>   → adds cmEmit to totalEmissiveRadiance
 *   after <lights_physical_fragment> → specular F0 override (glass / windows)
 *   after <lights_fragment_maps>   → split IBL scaling (diffuse vs specular)
 *
 * Detail tiers: `CM_DETAIL` (the preset's `shading`: 0 low, 1 medium, 2 high/ultra; set by materials.ts
 * setShadingDetail) compiles noise taps and the derivative bump in or out. At every tier value noise is a tap of a
 * baked texture (cmTexN*; the full-tier ground has its own, groundNoise.ts) except in rare branches (snow, puddles),
 * facades shade the wall or the roof behind a branch (CM_FACADE), and at 0 rough surfaces take
 * their specular IBL from the irradiance tap (CM_ENV_MAPS).
 * Weather terms (wet, puddles, snow) are uniform branches, never defines, so weather never recompiles; so are the
 * pooled street-lamp lights (gatedLampLights): by day they cost one comparison.
 */

import { GLSL_GRASS_TONE } from '../landscape/lawn';
import { ARCH_BOX, ARCH_CELL, ARCH_CELLS, ARCH_GRID, ARCH_MAX } from './archGrid';

export const CM_KIND_IDS = { ground: 0, facade: 1, hard: 2, foliage: 3, trunk: 4, glass: 5, emissive: 6 } as const;

/** lattice cells per period of the shared 2D noise texture (materials.ts noiseTexture()) */
export const CM_NOISE_CELLS = 32;
/** its texels per lattice cell (materials.ts NOISE_SIZE / CM_NOISE_CELLS) */
const NOISE_TPC = '8.0';

export const CM_VERT_PARS = /* glsl */ `
varying vec3 vCmW;
varying float vCmH;
#ifdef CM_ARCH_OPEN
  attribute float archOpen; // 1 = curtain wall / open glazed space, 0 = punched window (archLighting.ts)
  varying float vArchOpen;
#endif
#if defined( CM_ARCH ) && defined( CM_ARCH_SHELL )
  attribute float cmGlass; // LOD1 shell: 0 wall, 1 punched window, 2 open glass, 3 atrium, 4 unlit glass (heroes/proxies.ts)
  varying float vCmGlass;
#endif
#ifdef CM_ARCH
  attribute float archRow;           // this hero's row of uArchTex (archLighting.ts)
  uniform highp sampler2D uArchTex;
  flat varying vec4 vArchA;          // texel 0 of the row: fixture count, ground, floor height, use + lit share
  flat varying highp float vArchRow;
#endif
uniform float uTime;
uniform vec2 uWind;
#if CM_KIND == 3
// The crown's rigid lean (xz, m) at height above metres over the crown base, for a tree at o (world xz):
// a gusting push downwind plus a slower sway, both heavier with wind. Shared by the 3D crowns (CM_PROJECT_VERTEX)
// and the impostor cards (src/landscape/impostors.ts), which lean their crown as one, so the LOD switch can't pop.
vec2 cmCrownLean( vec2 o, float above ) {
  vec2 w = vec2( uWind.x, - uWind.y ); // env wind is (east, north) → three (x, z)
  float ws = length( w );
  vec2 dir = ws > 0.01 ? w / ws : vec2( 1.0, 0.0 );
  float ph = dot( o, vec2( 0.131, 0.173 ) );
  float str = min( ws / 10.0, 1.5 );
  float gust = 0.55 + 0.45 * sin( uTime * 0.45 + ph * 0.3 ) * sin( uTime * 0.23 + ph );
  float osc = sin( uTime * ( 1.1 + 0.35 * str ) + ph ) * 0.7 + sin( uTime * 2.7 + ph * 1.7 ) * 0.3;
  float amp = ( 0.005 + 0.024 * str ) * above;
  return dir * amp * ( 0.5 * gust * str + 0.5 * osc ) + vec2( - dir.y, dir.x ) * amp * 0.25 * sin( uTime * 1.9 + ph * 2.3 );
}
#endif
#ifdef CM_PROC_FACADE
  attribute float bid;    // building index + 4096 x its use (lightHours.ts Use)
  attribute float wallH;
  flat varying highp float vCmBidU; // flat: interpolation jitter would scramble the per-building hashes
  varying float vCmWallH;
  varying vec2 vCmFacade;
#endif
#if CM_KIND == 1 && ( defined( CM_HERO_RM ) || defined( CM_PROC_FACADE ) )
  #define CM_MASONRY
  uniform sampler2D uCmHeights; // terrain heights (src/terrain.ts heightTex, R32F)
  uniform vec4 uCmHGrid;        // terrain grid: x0, y0 (local m), cell (m; 0 = no terrain yet)
  varying float vCmGround;      // metres above the terrain (wall-base grime)
#endif
`;

/** Replaces <project_vertex>: world position (+ foliage wind sway) then view/projection. */
export const CM_PROJECT_VERTEX = /* glsl */ `
vec4 cmW = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
  cmW = batchingMatrix * cmW;
#endif
#ifdef USE_INSTANCING
  cmW = instanceMatrix * cmW;
#endif
cmW = modelMatrix * cmW;
vCmH = 0.0;
#if CM_KIND == 3
{
  vec4 cmO = vec4( 0.0, 0.0, 0.0, 1.0 );
  float cmSy = 1.0;
  #ifdef USE_INSTANCING
    cmO = instanceMatrix * cmO;
    cmSy = length( instanceMatrix[ 1 ].xyz );
  #endif
  cmO = modelMatrix * cmO;
  float cmRel = cmW.y - cmO.y;
  vCmH = cmRel / max( cmSy, 0.01 );
#ifndef CM_NO_SWAY
  // metres above the bottom of the crown: the higher, the more it sways
  float cmAbove = max( cmRel + cmSy * 0.9, 0.0 );
  float cmStr = min( length( uWind ) / 10.0, 1.5 );
  // how far out in the crown (0 at the core, 1 at the tips): the outer branches and the top move most
  #ifdef USE_INSTANCING
    vec3 cmSc = vec3( length( instanceMatrix[ 0 ].xyz ), cmSy, length( instanceMatrix[ 2 ].xyz ) );
  #else
    vec3 cmSc = vec3( 1.0 );
  #endif
  float cmTip = clamp( length( ( cmW.xyz - cmO.xyz ) / max( cmSc, vec3( 0.01 ) ) ) / 0.9, 0.0, 1.0 );
  cmTip *= cmTip;
  cmW.xz += cmCrownLean( cmO.xz, cmAbove ) * ( 0.75 + 0.5 * cmTip );
  // branches: a slower wave travelling through the crown with the wind (spatial phase), outer branches only
  float cmBr = sin( uTime * ( 1.7 + 0.5 * cmStr ) + dot( cmW.xz, vec2( 0.55, 0.42 ) ) + cmW.y * 0.3 );
  vec2 cmWd = length( uWind ) > 0.01 ? normalize( vec2( uWind.x, - uWind.y ) ) : vec2( 1.0, 0.0 );
  cmW.xz += cmWd * ( 0.02 + 0.06 * cmStr ) * cmTip * cmBr;
  cmW.y += ( 0.01 + 0.03 * cmStr ) * cmTip * sin( uTime * 2.3 + dot( cmW.xz, vec2( 0.7, 0.9 ) ) );
  // leaf flutter (per vertex, tiny)
  cmW.xyz += vec3( 1.0, 0.4, 1.0 ) * ( 0.015 + 0.04 * cmStr ) * sin( uTime * 7.0 + dot( cmW.xyz, vec3( 1.7, 2.3, 1.1 ) ) ) * step( 0.0, cmRel + cmSy * 0.5 );
#endif
}
#endif
vCmW = cmW.xyz;
#ifdef CM_MASONRY
{
  // terrain height under the vertex, on the heightfield's own triangles (terrain.ts heightAt)
  vec2 cmF = ( vec2( cmW.x, - cmW.z ) - uCmHGrid.xy ) / max( uCmHGrid.z, 1e-3 );
  cmF = clamp( cmF, vec2( 0.0 ), vec2( textureSize( uCmHeights, 0 ) - 1 ) - 0.001 );
  ivec2 cmI = ivec2( floor( cmF ) );
  vec2 cmT = cmF - vec2( cmI );
  float cmA = texelFetch( uCmHeights, cmI, 0 ).r, cmB = texelFetch( uCmHeights, cmI + ivec2( 1, 0 ), 0 ).r;
  float cmC = texelFetch( uCmHeights, cmI + ivec2( 0, 1 ), 0 ).r, cmE = texelFetch( uCmHeights, cmI + ivec2( 1, 1 ), 0 ).r;
  float cmG = cmT.x >= cmT.y ? cmA + ( cmB - cmA ) * cmT.x + ( cmE - cmB ) * cmT.y : cmA + ( cmE - cmC ) * cmT.x + ( cmC - cmA ) * cmT.y;
  vCmGround = uCmHGrid.z > 0.0 ? cmW.y - cmG : 1e3;
}
#endif
#ifdef CM_ARCH_OPEN
  vArchOpen = archOpen;
#endif
#if defined( CM_ARCH ) && defined( CM_ARCH_SHELL )
  vCmGlass = cmGlass;
#endif
#ifdef CM_ARCH
  vArchRow = floor( archRow + 0.5 );
  vArchA = texelFetch( uArchTex, ivec2( 0, int( vArchRow ) ), 0 );
#endif
vec4 mvPosition = viewMatrix * cmW;
gl_Position = projectionMatrix * mvPosition;
#ifdef CM_PROC_FACADE
  vCmBidU = floor( bid + 0.5 );
  vCmWallH = wallH;
  vCmFacade = uv;
#endif
`;

export const CM_FRAG_PARS = /* glsl */ `
#ifndef CM_DETAIL
  #define CM_DETAIL 2
#endif
// micro-relief bump: full detail; medium on hard / facade (foliage.ts bumps its own); never at low
#if CM_DETAIL >= 2 || ( CM_DETAIL == 1 && CM_KIND != 0 && CM_KIND != 3 )
  #define CM_BUMP
#endif
#if CM_DETAIL < 2 || !defined( CM_GROUND_NOISE )
  uniform sampler2D uCmNoise;
  #define cmTexN( x ) texture( uCmNoise, ( x ) * ${(1 / CM_NOISE_CELLS).toFixed(8)} ).r
  #define cmTexN2( x ) texture( uCmNoise, ( x ) * ${(1 / CM_NOISE_CELLS).toFixed(8)} ).g
  #define cmTexNb( x ) texture( uCmNoise, ( x ) * ${(1 / CM_NOISE_CELLS).toFixed(8)} ).b
  #define cmTexNL( x ) textureLod( uCmNoise, ( x ) * ${(1 / CM_NOISE_CELLS).toFixed(8)}, 0.0 ).r
  #define cmTexNG( x, dx, dy ) textureGrad( uCmNoise, ( x ) * ${(1 / CM_NOISE_CELLS).toFixed(8)}, ( dx ) * ${(1 / CM_NOISE_CELLS).toFixed(8)}, ( dy ) * ${(1 / CM_NOISE_CELLS).toFixed(8)} ).r
#endif
varying vec3 vCmW;
varying float vCmH;
uniform float uTime;
uniform float uWetness;
uniform float uSnow;
uniform float uNight;
uniform float uRain;
uniform float uIblDiffuse;
uniform float uIblSpec;
uniform float uDetail;
uniform float uSeason;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
#ifdef CM_ARCH_OPEN
  varying float vArchOpen;
#endif
#if defined( CM_ARCH ) && defined( CM_ARCH_SHELL )
  varying float vCmGlass;
#endif
#if defined( CM_ARCH ) || defined( CM_PROC_FACADE )
  uniform vec4 uLitUse; // share of lit rooms now against an evening's, per building use (lightHours.ts)
#endif
#ifdef CM_ARCH
  // one row per hero, so every hero shares its materials: texel 0 below, 1 = fixture colour (linear), 2.. = uplight
  // fixtures (xyz world, w intensity)
  uniform highp sampler2D uArchTex;
  flat varying vec4 vArchA;
  flat varying highp float vArchRow;
  #define uArchGround vArchA.y               // world y of the lowest ground under the building
  #define uArchFloorH vArchA.z               // floor-to-floor height (m) for lit-interior rhythm
  #define uArchLitShare min( fract( vArchA.w ) * uLitUse[ int( vArchA.w ) ], 1.0 ) // share of punched-window rooms lit now; w = use + the evening's share
#endif
#ifdef CM_PROC_FACADE
  flat varying highp float vCmBidU; // building index + 4096 x its use; flat: see above
  varying float vCmWallH;
  varying vec2 vCmFacade;
  uniform float uWindows;
#endif
#if CM_KIND == 0
  ${GLSL_GRASS_TONE}
#endif

float cmHash11( float p ) { p = fract( p * 0.1031 ); p *= p + 33.33; p *= p + p; return fract( p ); }
float cmHash12( vec2 p ) { vec3 p3 = fract( vec3( p.xyx ) * 0.1031 ); p3 += dot( p3, p3.yzx + 33.33 ); return fract( ( p3.x + p3.y ) * p3.z ); }
float cmHash13( vec3 p3 ) { p3 = fract( p3 * 0.1031 ); p3 += dot( p3, p3.zyx + 31.32 ); return fract( ( p3.x + p3.y ) * p3.z ); }
vec2 cmHash22( vec2 p ) { vec3 p3 = fract( vec3( p.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) ); p3 += dot( p3, p3.yzx + 33.33 ); return fract( ( p3.xx + p3.yz ) * p3.zy ); }
float cmNoise( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  vec2 u = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( cmHash12( i ), cmHash12( i + vec2( 1.0, 0.0 ) ), u.x ),
              mix( cmHash12( i + vec2( 0.0, 1.0 ) ), cmHash12( i + vec2( 1.0, 1.0 ) ), u.x ), u.y );
}
// anti-aliased box: 1 inside [lo, hi], smooth over w
float cmBox( float x, float lo, float hi, float w ) {
  w = max( w, 1e-4 );
  return smoothstep( lo - w, lo + w, x ) - smoothstep( hi - w, hi + w, x );
}
// screen-space bump from a height value (metres), view-space position/normal
vec3 cmBump( vec3 pos, vec3 n, float h ) {
  vec3 sx = dFdx( pos ), sy = dFdy( pos );
  vec3 r1 = cross( sy, n ), r2 = cross( n, sx );
  float det = dot( sx, r1 );
  vec2 dh = vec2( dFdx( h ), dFdy( h ) );
  vec3 grad = sign( det ) * ( dh.x * r1 + dh.y * r2 );
  // degenerate screen derivatives (det = 0: a quad along an edge, a sliver triangle) would normalize a zero vector:
  // NaN, which bloom then smears over the frame. Keep the vertex normal there (NaN / Inf fail both comparisons too).
  vec3 b = abs( det ) * n - grad;
  float l2 = dot( b, b );
  return l2 > 1e-20 && l2 < 1e20 ? b * inversesqrt( l2 ) : n;
}
#if CM_KIND == 1 && ( defined( CM_HERO_RM ) || defined( CM_PROC_FACADE ) )
  #define CM_MASONRY
  varying float vCmGround;
  // noise at x for a pixel of w cells (explicit LOD: these taps sit in branches)
  #define cmWN( x, w ) textureLod( uCmNoise, ( x ) * ${(1 / CM_NOISE_CELLS).toFixed(8)}, log2( max( ( w ) * ${NOISE_TPC}, 1e-3 ) ) ).r
// Running-bond brickwork on a wall: q = wall-plane metres (x along the wall, y up; world or facade space, so it
// stays put as the camera moves), k = metres per pixel along x / y. 200 x 65 mm bricks with 10 mm joints: a tone
// per brick (firing shade, the odd dark header), recessed mortar a little darker than the brick with the bed
// joint's upper half shaded by the brick above. The pattern's mean is the base colour, and it fades into it
// while a course nears 2 px, so far walls keep their colour and never shimmer. Mortar relief (m) goes to bumpH.
vec3 cmBrickwork( vec3 base, vec2 q, vec2 k, inout float bumpH ) {
  const vec2 M = vec2( 0.21, 0.075 );
  vec2 bw = k / M;
  float lod = smoothstep( 0.17, 0.4, max( bw.y, bw.x * 0.5 ) );
  if ( lod > 0.999 ) return base;
  vec2 bp = q / M;
  float row = floor( bp.y );
  bp.x += 0.5 * mod( row, 2.0 );
  vec2 f = fract( bp );
  const vec2 J = vec2( 0.005 ) / M; // half a joint, in cells
  float mortar = 1.0 - cmBox( f.x, J.x, 1.0 - J.x, bw.x ) * cmBox( f.y, J.y, 1.0 - J.y, bw.y );
  float h1 = cmHash12( vec2( floor( bp.x ), row ) + 0.37 );
  float h2 = fract( h1 * 7.31 + 0.13 ), h3 = fract( h1 * 13.7 + 0.71 );
  vec3 tone = base * ( 0.88 + 0.24 * h1 ) * mix( vec3( 0.96, 1.0, 1.05 ), vec3( 1.05, 0.98, 0.91 ), h2 );
  tone *= 1.0 - 0.22 * step( 0.955, h3 );
  vec3 mortarC = base * 0.45 + vec3( 0.14, 0.135, 0.125 );
  vec3 c = mix( tone, mortarC * mix( 0.85, 0.6, step( 0.5, f.y ) ), mortar );
  // keep the mean (bricks + ~17 % mortar) at the base colour
  const float cover = 1.0 - ( 1.0 - 2.0 * J.x ) * ( 1.0 - 2.0 * J.y );
  c *= base / max( mix( base, mortarC * 0.725, cover ), vec3( 1e-3 ) );
  bumpH -= 0.006 * mortar * ( 1.0 - lod );
  return mix( c, base, lod );
}
// Weathering of a masonry wall. hG = metres above the ground, hT = metres below the wall's top (< 0: unknown),
// q / k as above, wall = 1 on vertical faces. A gentle large-scale colour drift, grime splashed up the first
// 0.5-1 m, soft streaks where water runs off the coping / cornice, and a little shade right under the top.
// age 0..1 (heroes/surfaceAge.ts): 0 clean, 0.5 ordinary, towards 1 soot stays where the rain doesn't wash the wall.
// poured = 1 for concrete: water runs further down it and marks it more.
vec3 cmWallWeather( vec3 c, float hG, float hT, vec2 q, vec2 k, float wall, float age, float poured ) {
#if CM_DETAIL >= 3
  float used = min( age * 2.0, 1.0 ), old = smoothstep( 0.55, 1.0, age );
#else
  const float used = 1.0, old = 0.0; // up to high every wall is an ordinary one and all of this folds away (it cost 0.6 ms from the air); cinema has it
  poured = 0.0;
#endif
  float km = max( k.x, k.y );
  float n1 = cmWN( vec2( q.x * 0.11, q.y * 0.17 ) + 3.1, km * 0.14 );
  c *= mix( vec3( 1.0 ), ( 0.94 + 0.12 * n1 ) * mix( vec3( 1.0 ), vec3( 1.025, 1.0, 0.95 ), smoothstep( 0.6, 0.85, n1 ) ), 0.3 + 0.7 * used );
#if CM_DETAIL >= 3
  if ( old > 0.0 ) c = mix( c, vec3( 0.72 * dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) ), 0.45 * old * wall * smoothstep( 0.35, 0.65, n1 ) );
#endif
  if ( hG < 1.0 ) { // (no grime above: most of a wall saves the tap)
    float n2 = cmWN( vec2( q.x * 0.8, 7.7 ), k.x * 0.8 );
    float g = 1.0 - smoothstep( 0.0, 0.5 + 0.5 * n2, hG );
    c *= mix( vec3( 1.0 ), vec3( 0.8, 0.77, 0.72 ), g * g * ( 3.0 - 2.0 * g ) * wall * used * ( 1.0 + 0.25 * old ) );
  }
  float s = 0.24;
#if CM_DETAIL >= 1
  if ( hT >= 0.0 && k.x < 0.087 ) { // sub-pixel streaks have faded to their mean; from the air that saves the tap
    float n3 = cmWN( vec2( q.x * 2.3, q.y * 0.06 + q.x * 0.05 + 1.9 ), k.x * 2.3 ); // the slant keeps the texture's period from repeating the streaks
    s = mix( smoothstep( 0.5, 0.85, n3 ), 0.24, smoothstep( 0.05, 0.2, k.x * 2.3 ) );
  }
#endif
  float top = max( hT, 0.0 );
  c *= 1.0 - wall * step( 0.0, hT ) * ( 0.17 * used * ( 1.0 + 0.4 * old + 0.35 * poured ) * s * exp( - top / mix( 3.0, 8.0, poured ) ) + 0.1 * ( 0.4 + 0.6 * used ) * ( 1.0 - smoothstep( 0.0, 0.7, top ) ) );
  return c;
}
#endif
`;

export const CM_SURFACE_BEGIN = /* glsl */ `
vec3 cmN = normalize( inverseTransformDirection( normal, viewMatrix ) );
float cmDist = length( vCmW - cameraPosition );
float cmF0 = 0.04;
vec3 cmEmit = vec3( 0.0 );
float cmPorosity = 0.6;   // how much wetness darkens the albedo
float cmWetRough = 0.22;  // roughness when fully wet
float cmPuddle = 0.0;
float cmSnowBias = 0.0;
float cmSnowSlope = 2.4; // how fast snow slides off slopes
vec3 cmSnowTint = vec3( 1.0 );
float cmBumpH = 0.0;
float cmBumpOn = 0.0;
float cmLum0 = dot( diffuseColor.rgb, vec3( 0.2126, 0.7152, 0.0722 ) );
float cmSpecOcc = 1.0;    // reflection occlusion (the env map has no buildings / trees in it)
`;

/** ground (terrain ground-cover texture) */
export const CM_GROUND = /* glsl */ `
{
  vec2 p = vCmW.xz;
  vec3 c = diffuseColor.rgb;
#ifdef CM_BLADE
  // a grass blade (landscape/grass.ts): the lawn's tone is in its vertex colours, and it needs no relief
  float grass = 1.0, asphalt = 0.0;
  vec3 g = c, pv = c;
#else
  float grass = smoothstep( 0.025, 0.09, c.g - max( c.r, c.b ) );
  float asphalt = ( 1.0 - smoothstep( 0.08, 0.2, cmLum0 ) ) * ( 1.0 - grass );
  float nearF = 1.0 - smoothstep( 6.0, 22.0, cmDist );
  float midF = 1.0 - smoothstep( 25.0, 140.0, cmDist );
#if CM_DETAIL >= 2
  #ifdef CM_GROUND_NOISE
  // the terrain: baked noise already read for this pixel (groundNoise.ts, set in groundcover.ts's map block)
  float n1 = gA.a, n2 = gB.g, n3 = gC.r;
  #else
  // paint and lettering on the ground
  float n1 = cmTexN2( p * 0.045 ), n2 = cmTexN( p * 0.7 ), n3 = cmTexNb( p * 3.3 );
  #endif
  float n4 = nearF > 0.0 ? cmHash12( floor( p * 28.0 ) ) : 0.5;
  // grass: large mowing/dry patches, clumps (its blades are the ground cover's, groundcover.ts)
  vec3 g = cmGrassTone( c, n1, n2, midF );
  // paving: stains, grain, aggregate
  vec3 pv = c * ( 0.92 + 0.12 * n1 ) * mix( 1.0, 0.93 + 0.12 * n2, midF );
  pv *= mix( 1.0, 0.93 + 0.12 * n3, midF * uDetail );
  pv *= mix( 1.0, 0.9 + 0.2 * n4, nearF * uDetail * ( 0.5 + asphalt ) );
  #ifndef CM_GROUND_NOISE
  pv *= 1.0 - 0.24 * step( 0.3, cmLum0 ) * mix( 0.34, smoothstep( 0.42, 0.72, n1 * 0.4 + n2 * 0.6 ), midF ); // paint: worn stretches
  #endif
  cmBumpH = ( n3 * 0.012 * ( 1.0 + grass ) + n4 * 0.004 * nearF * ( 1.0 - grass ) ) * midF * uDetail;
  cmBumpOn = 1.0;
#elif CM_DETAIL == 1
  // medium: large patches + mid clumps (texture taps) + near aggregate hash; no fine grain, no bump
  float n1 = cmTexN2( p * 0.045 );
  float n2 = cmTexN( p * 0.7 );
  float n4 = cmHash12( floor( p * 28.0 ) );
  vec3 g = cmGrassTone( c, n1, n2, midF );
  vec3 pv = c * ( 0.92 + 0.12 * n1 ) * mix( 1.0, 0.93 + 0.12 * n2, midF );
  pv *= mix( 1.0, 0.9 + 0.2 * n4, nearF * uDetail * ( 0.5 + asphalt ) );
  #ifndef CM_GROUND_NOISE
  pv *= 1.0 - 0.24 * step( 0.3, cmLum0 ) * mix( 0.34, smoothstep( 0.42, 0.72, n1 * 0.4 + n2 * 0.6 ), midF ); // paint: worn stretches
  #endif
#else
  // low: one texture tap for the large patches
  float n1 = cmTexN2( p * 0.045 );
  vec3 g = c * ( 0.8 + 0.34 * n1 );
  g = mix( g, g * vec3( 1.22, 1.08, 0.62 ), smoothstep( 0.62, 0.9, n1 ) * 0.55 );
  vec3 pv = c * ( 0.92 + 0.12 * n1 );
#endif
#endif
  diffuseColor.rgb = mix( pv, g, grass );
  roughnessFactor = mix( 0.86, 0.97, grass ) - asphalt * 0.06;
  cmPorosity = mix( 0.72, 0.35, grass );
  cmWetRough = mix( 0.1, 0.42, grass );
  // puddles in flat, low-noise spots of hard ground (only once the ground is properly wet)
#ifndef CM_BLADE
  if ( uWetness > 0.45 ) {
    float flatG = smoothstep( 0.97, 0.997, cmN.y );
  #if CM_DETAIL >= 2
    float pn = cmNoise( p * 0.09 ) * 0.65 + cmNoise( p * 0.43 ) * 0.35;
  #else
    float pn = cmTexN( p * 0.09 );
  #endif
    cmPuddle = smoothstep( 0.66, 0.71, pn + uWetness * 0.1 - 0.06 ) * flatG * ( 1.0 - grass ) * smoothstep( 0.45, 1.0, uWetness );
  }
#endif
  cmSnowBias = - 0.75 * asphalt + 0.08 * grass;
  cmSnowTint = mix( vec3( 1.0 ), vec3( 0.62, 0.63, 0.66 ), asphalt ); // ploughed roads: grey slush
}
`;

/**
 * Procedural building facade (brick/stone, windows with frames & mullions, lit windows, parapet, roof).
 * A pixel shades the wall or the roof, not both (CM_IF; every screen derivative is taken before) and noise is a
 * filtered texture tap. Below CM_DETAIL 2 the skyline needs no atan, and at low the rooftop units cast no sun shadow.
 */
export const CM_FACADE = /* glsl */ `
#ifdef CM_PROC_FACADE
{
  #define CM_IF( c ) if ( c )
  float cmUse = floor( vCmBidU / 4096.0 ), vCmBid = vCmBidU - cmUse * 4096.0;
  #define cmFN( x, dx, dy ) cmTexNG( x, dx, dy )
  float bA = cmHash11( vCmBid * 0.6180 + 0.13 );
  float bB = cmHash11( vCmBid * 1.3247 + 0.71 );
  float bC = cmHash11( vCmBid * 2.1170 + 0.37 );
  vec3 base = diffuseColor.rgb;
  float sat = max( max( base.r, base.g ), base.b ) - min( min( base.r, base.g ), base.b );
  float isWall = step( 0.0, vCmFacade.x ) * step( 0.5, uWindows );
  float isRoof = ( 1.0 - step( 0.0, vCmFacade.x ) ) * step( 0.5, uWindows );
  vec2 f = max( vCmFacade, 0.0 );
  float wallH = vCmWallH;
  float brick = smoothstep( 0.03, 0.08, sat ) * step( base.b * 1.25, base.r );
  vec2 bs = vec2( 0.9, 0.45 ); // stone / block courses (brick: cmBrickwork)
  vec2 bp = f / bs;
  float row = floor( bp.y );
  bp.x += mod( row, 2.0 ) * 0.5;
  vec2 bw = fwidth( bp );
  float floorH = 3.6;
  float bayW = 2.4 + bA * 1.6;
  vec2 c = vec2( f.x / bayW, ( f.y - 0.9 ) / floorH );
  vec2 cw = fwidth( c );
  float fyw = fwidth( f.y );
  vec2 fdx = dFdx( f ), fdy = dFdy( f );
  vec2 fk = vec2( length( vec2( fdx.x, fdy.x ) ), length( vec2( fdx.y, fdy.y ) ) ); // metres per pixel along / up the wall
  vec2 rp = vCmW.xz;
  vec2 rdx = dFdx( rp ), rdy = dFdy( rp );
  vec2 ug = rp / 8.0;
  vec2 ugw = fwidth( ug );

  vec3 wall = base, wallEmit = vec3( 0.0 ), roof = base;
  float wallRough = 0.0, glass = 0.0, glassOnly = 0.0, win = 0.0, mortarH = 0.0, rn = 0.0;
  CM_IF( isWall > 0.5 ) {
  // ---- masonry: brick for warm saturated colours, larger stone blocks otherwise
  vec3 masonry;
  if ( brick > 0.5 ) {
    // brick: running bond at real brick size (cmBrickwork), coursed from the wall base
    masonry = cmBrickwork( base * ( 0.94 + 0.12 * bA ), f + vec2( vCmBid * 0.731, 0.0 ), fk, mortarH );
  } else {
    // stone / block: larger coursed units
    float lod = smoothstep( 0.18, 0.5, max( bw.x, bw.y ) );
    vec2 bf = fract( bp );
    vec2 mw = vec2( 0.025, 0.05 );
    float mortar = 1.0 - cmBox( bf.x, mw.x, 1.0 - mw.x, bw.x ) * cmBox( bf.y, mw.y, 1.0 - mw.y, bw.y );
    float bv = cmHash12( floor( bp ) + vCmBid * 3.1 ) - 0.5;
    masonry = base * ( 1.0 + bv * 0.1 * ( 1.0 - lod ) );
    masonry = mix( masonry, base * 0.55 + vec3( 0.12, 0.115, 0.105 ), mortar * ( 1.0 - lod ) * 0.75 );
    mortarH = - mortar * 0.004 * ( 1.0 - lod );
  }
  masonry *= 0.94 + 0.12 * cmFN( f * vec2( 0.13, 0.35 ) + vCmBid, fdx * vec2( 0.13, 0.35 ), fdy * vec2( 0.13, 0.35 ) );
  // grime at the base, streaks off the coping, shade under it (cmWallWeather), from the terrain under the wall
  masonry = cmWallWeather( masonry, vCmGround, wallH - f.y, f + vec2( vCmBid * 1.37, 0.0 ), fk, 1.0, 0.4 + 0.35 * bC, 0.0 );

  // ---- windows
  float ribbon = step( bB, 0.22 );
  float ww = mix( 0.4 + bC * 0.32, 0.93, ribbon );
  float sill = mix( 0.25, 0.3, ribbon );
  float head = mix( 0.8, 0.8, ribbon );
  vec2 ci = floor( c );
  vec2 cf = fract( c );
  float parapet = 0.9;
  float winTop = 0.9 + ( ci.y + head ) * floorH;
  float valid = step( 0.0, ci.y ) * step( winTop, wallH - parapet - 0.15 );
  float x0 = 0.5 - ww * 0.5, x1 = 0.5 + ww * 0.5;
  win = cmBox( cf.x, x0, x1, cw.x ) * cmBox( cf.y, sill, head, cw.y ) * valid;
  vec2 wq = vec2( ( cf.x - x0 ) / ( x1 - x0 ), ( cf.y - sill ) / ( head - sill ) );
  vec2 wqw = cw / vec2( x1 - x0, head - sill );
  vec2 frameW = vec2( 0.07 / ( bayW * ( x1 - x0 ) ), 0.07 / ( floorH * ( head - sill ) ) );
  float inner = cmBox( wq.x, frameW.x, 1.0 - frameW.x, wqw.x ) * cmBox( wq.y, frameW.y, 1.0 - frameW.y, wqw.y );
  float panes = mix( bC > 0.55 ? 2.0 : 1.0, max( floor( bayW / 1.3 ), 2.0 ), ribbon );
  float pf = fract( wq.x * panes );
  float mull = 1.0 - cmBox( pf, frameW.x * panes * 0.5, 1.0 - frameW.x * panes * 0.5, wqw.x * panes );
  float transomY = 0.74;
  float transom = 1.0 - smoothstep( frameW.y * 0.45, frameW.y * 0.45 + wqw.y, abs( wq.y - transomY ) );
  transom *= step( 0.35, bA );
  // sub-pixel frames / mullions fade to their coverage instead of aliasing
  float dl = smoothstep( 0.5, 1.2, max( wqw.x / max( frameW.x, 1e-4 ), wqw.y / max( frameW.y, 1e-4 ) ) );
  inner = mix( inner, ( 1.0 - 2.0 * frameW.x ) * ( 1.0 - 2.0 * frameW.y ), dl );
  mull = mix( mull, frameW.x * panes, dl );
  transom = mix( transom, frameW.y * 0.9 * step( 0.35, bA ), dl );
  glass = win * inner * ( 1.0 - mull ) * ( 1.0 - transom );
  float frame = win - glass;
  // far away: fade the pattern into its average so it doesn't shimmer
  float wl = smoothstep( 0.07, 0.22, max( cw.x * bayW / 3.0, cw.y ) );
  float cover = ww * ( head - sill ) * valid;
  glass = mix( glass, cover * 0.8, wl );
  frame = mix( frame, cover * 0.2, wl );

  // per-window variation
  float wh = cmHash13( vec3( vCmBid, ci.x, ci.y ) );
  float wh2 = cmHash13( vec3( ci.x * 1.7, ci.y * 3.1, vCmBid * 0.37 ) );
  float blind = step( wh2, 0.22 ) * step( 1.0 - ( 0.2 + 0.55 * fract( wh2 * 7.0 ) ), wq.y ) * ( 1.0 - wl );
  vec3 frameCol = bC > 0.62 ? vec3( 0.62, 0.6, 0.55 ) : ( bC > 0.3 ? vec3( 0.035, 0.035, 0.037 ) : vec3( 0.16, 0.18, 0.19 ) );
  vec3 glassCol = vec3( 0.018, 0.026, 0.034 ) * ( 0.75 + 0.5 * wh );
  vec3 blindCol = vec3( 0.3, 0.28, 0.24 ) * ( 0.75 + 0.35 * wh2 );
  // stone sill under each window + lintel shadow inside the reveal
  float sillBand = cmBox( cf.y, sill - 0.035, sill - 0.004, cw.y ) * cmBox( cf.x, x0 - 0.02, x1 + 0.02, cw.x ) * valid * ( 1.0 - ribbon ) * ( 1.0 - wl );
  float reveal = smoothstep( 0.82, 1.0, wq.y ) * glass;

  // parapet / coping / plinth
  float fromTop = wallH - f.y;
  float coping = 1.0 - smoothstep( 0.14, 0.14 + fyw * 1.5, fromTop );
  float parapetBand = 1.0 - smoothstep( parapet - 0.02, parapet + fyw, fromTop );
  float plinth = 1.0 - smoothstep( 0.55, 0.55 + fyw * 1.5, f.y );

  // water off each sill runs down the wall under the window: soft streaks fading over ~1.5 m
  float underSill = ( sill - cf.y ) * floorH;
  float drip = cmBox( cf.x, x0 + 0.02, x1 - 0.02, cw.x ) * valid * ( 1.0 - ribbon ) * step( 0.0, underSill ) * exp( - underSill / 1.3 ) * ( 1.0 - wl );
#if CM_DETAIL >= 1
  drip *= 0.35 + 0.65 * smoothstep( 0.35, 0.8, cmFN( vec2( f.x * 5.0, f.y * 0.15 ), fdx * vec2( 5.0, 0.15 ), fdy * vec2( 5.0, 0.15 ) ) );
#else
  drip *= 0.5;
#endif
  masonry *= 1.0 - 0.2 * drip;

  // architectural rhythm readable from afar: floor-slab bands and (some buildings) pilasters
  float slab = cmBox( cf.y, 0.955, 1.02, cw.y ) * step( 0.0, ci.y ) * step( f.y + 0.5, wallH - parapet );
  float pil = step( 0.55, bB ) * ( 1.0 - ribbon ) * cmBox( abs( cf.x - 0.5 ), 0.5 - 0.06 * 3.0 / bayW, 0.6, cw.x ) * step( 0.6, f.y );
  masonry = mix( masonry, masonry * 1.12 + 0.015, slab * mix( 0.5, 0.9, 1.0 - brick ) );
  masonry = mix( masonry, masonry * 0.88, pil * 0.8 );
  wall = masonry;
  wall = mix( wall, wall * 0.9, parapetBand * 0.6 );
  wall = mix( wall, base * 0.45 + vec3( 0.2, 0.195, 0.18 ), coping );
  wall = mix( wall, base * 0.4 + vec3( 0.05 ), plinth );
  wall = mix( wall, vec3( 0.42, 0.4, 0.36 ), sillBand );
  wall = mix( wall, frameCol, frame );
  vec3 gl = mix( glassCol, blindCol, blind );

  glassOnly = glass * ( 1.0 - blind );
  // fake reflected skyline: reflections below a noisy horizon see other buildings / trees
  vec3 rv = reflect( normalize( vCmW - cameraPosition ), cmN );
#if CM_DETAIL >= 2
  float raz = atan( rv.z, rv.x );
  float sky = cmTexNL( vec2( raz * 5.0 + vCmBid * 0.37, 0.5 ) ) * 0.22 + cmTexNL( vec2( raz * 19.0, 1.5 ) ) * 0.06 + 0.04;
#else
  float sky = cmTexNL( rv.xz * 2.2 + vec2( vCmBid * 0.37, 0.5 ) ) * 0.22 + 0.07;
#endif
  float skyVis = smoothstep( sky - 0.02, sky + 0.03, rv.y );
  cmSpecOcc = mix( 1.0, mix( 0.18, 1.0, skyVis ), glassOnly * isWall );
  gl = mix( gl, gl * 0.6 + vec3( 0.01, 0.012, 0.01 ) * ( 1.0 - skyVis ), 1.0 - skyVis );
  wall = mix( wall, gl * ( 1.0 - 0.5 * reveal ), glass );
  wallRough = mix( mix( 0.86, 0.9, brick ), 0.4, frame );
  wallRough = mix( wallRough, 0.05, glassOnly );
  wallRough = mix( wallRough, 0.75, glass * blind );

  // lit windows at night: stable per window, warm with a few cool fluorescent ones
  float litFrac = ( 0.12 + 0.3 * bA ) * uLitUse[ int( cmUse ) ];
  float lit = step( wh, litFrac );
  vec3 warm = mix( vec3( 1.0, 0.52, 0.2 ), vec3( 0.62, 0.78, 1.0 ), step( 0.82, wh2 ) );
  float level = ( 0.55 + 0.45 * fract( wh * 13.7 ) ) * ( 0.75 + 0.35 * wq.y );
  // far away (window shapes faded, wl) each lit window still glows across its cell, so distant facades keep
  // small warm points; only once whole windows are sub-pixel (wl2) does it become the average glow
  float wl2 = smoothstep( 0.35, 0.9, max( cw.x * bayW / 3.0, cw.y ) );
  float litFar = mix( lit * ( 0.55 + 0.45 * fract( wh * 13.7 ) ) * 0.94, litFrac * 0.7, wl2 );
  float litMix = mix( lit * level * mix( 1.0, 0.55, blind ), litFar, wl );
  wallEmit = warm * litMix * glass * uNight * 1.25;
  }

  CM_IF( isRoof > 0.5 ) {
  // roof: gravel / membrane with stains
#if CM_DETAIL >= 1
  rn = cmFN( rp * 0.3, rdx * 0.3, rdy * 0.3 ) * 0.55 + cmFN( rp * 1.7, rdx * 1.7, rdy * 1.7 ) * 0.3 + cmHash12( floor( rp * 14.0 ) ) * 0.15 * ( 1.0 - smoothstep( 15.0, 60.0, cmDist ) );
#else
  rn = cmFN( rp * 0.3, rdx * 0.3, rdy * 0.3 ) * 0.55 + 0.17;
#endif
  roof = base * ( 0.8 + 0.34 * rn ) * ( 0.9 + 0.2 * bC );
  roof = mix( roof, vec3( 0.52, 0.53, 0.53 ) * ( 0.85 + 0.3 * rn ), step( 0.82, bB ) * 0.7 ); // pale membrane roofs
  // rooftop mechanical units on a coarse grid (flat roofs only), with a little sun shadow
  vec2 uid = floor( ug );
  vec2 uf = fract( ug );
  float uh = cmHash12( uid + vCmBid * 1.7 );
  vec2 usz = vec2( 0.08 + 0.14 * fract( uh * 7.3 ), 0.08 + 0.14 * fract( uh * 3.1 ) );
  vec2 uc = 0.5 + ( vec2( fract( uh * 11.0 ), fract( uh * 5.0 ) ) - 0.5 ) * 0.35;
  float uOn = step( uh, 0.16 ) * smoothstep( 0.97, 0.995, cmN.y );
  float unit = uOn * cmBox( uf.x, uc.x - usz.x, uc.x + usz.x, ugw.x ) * cmBox( uf.y, uc.y - usz.y, uc.y + usz.y, ugw.y );
#if CM_DETAIL >= 1
  vec2 so = uc - normalize( uSunDir.xz + 1e-4 ) * 0.07 * clamp( 1.2 - uSunDir.y, 0.2, 1.0 );
  float ush = uOn * cmBox( uf.x, so.x - usz.x, so.x + usz.x, ugw.x ) * cmBox( uf.y, so.y - usz.y, so.y + usz.y, ugw.y ) * ( 1.0 - unit );
  roof *= 1.0 - 0.45 * ush * step( 0.0, uSunDir.y );
#endif
  roof = mix( roof, vec3( 0.6, 0.61, 0.6 ) * ( 0.9 + 0.2 * fract( uh * 17.0 ) ), unit );
  }

  diffuseColor.rgb = mix( diffuseColor.rgb, wall, isWall );
  diffuseColor.rgb = mix( diffuseColor.rgb, roof, isRoof );
  roughnessFactor = mix( roughnessFactor, wallRough, isWall );
  roughnessFactor = mix( roughnessFactor, 0.92, isRoof );
  cmF0 = mix( 0.04, 0.1, glassOnly * isWall );
  cmEmit += wallEmit * isWall;
  cmPorosity = mix( 0.6, 0.0, glass * isWall );
  cmWetRough = mix( 0.25, 0.05, glass * isWall );
  cmSnowBias = 0.12 * isRoof;
  cmBumpH = mortarH * ( 1.0 - win ) * isWall + rn * 0.01 * isRoof;
  cmBumpOn = 1.0;
#undef CM_IF
#undef cmFN
}
#elif defined( CM_HERO_RM )
{
  // hero masonry (heroes/materialLibrary.ts masonryCode, per vertex in cmRM.z: 1 brick, 2 stone / terracotta,
  // 3 concrete, with the building's age as the fraction (heroes/surfaceAge.ts); cmRM.w = metres below the wall's top). Wall-plane coordinates from the face's own plane, in world
  // space, so the coursing is stable as the camera moves. Derivatives first, in uniform control flow.
  vec3 hdx = dFdx( vCmW ), hdy = dFdy( vCmW );
  vec3 hng = cross( hdx, hdy );
  hng *= inversesqrt( max( dot( hng, hng ), 1e-30 ) );
  // Flat faces take the plane from their own normal: the one from derivatives carries rounding noise, and hundreds of
  // metres from the origin that throws the coursing and the streaks about by pixels. Curved ones (their normal changes) keep it.
#if CM_DETAIL >= 3
  vec3 hnd = fwidth( cmN );
  if ( hnd.x + hnd.y + hnd.z < 2e-5 ) hng = cmN;
#endif
  vec2 ht = vec2( - hng.z, hng.x );
  ht *= inversesqrt( max( dot( ht, ht ), 1e-12 ) );
  vec2 hq = vec2( dot( vCmW.xz, ht ), vCmW.y );
  vec2 hk = vec2( length( vec2( dot( hdx.xz, ht ), dot( hdy.xz, ht ) ) ), length( vec2( hdx.y, hdy.y ) ) );
  float hcode = floor( vCmRM.z + 0.5 );
  if ( hcode > 0.5 ) {
    float hwall = 1.0 - smoothstep( 0.45, 0.75, abs( hng.y ) );
    vec3 hc = diffuseColor.rgb;
    float hage = clamp( ( vCmRM.z - hcode ) * 1.25 + 0.5, 0.0, 1.0 );
    if ( hcode < 1.5 && hwall > 0.01 ) hc = mix( hc, cmBrickwork( hc, hq, hk, cmBumpH ), hwall );
#if CM_DETAIL >= 3
    else if ( hcode < 2.5 && hage > 0.55 && hk.x < 0.36 && hk.y < 0.18 ) {
      // old ashlar: the blocks took the soot unevenly (a tone per 0.9 x 0.45 m block, none once a block is a few pixels)
      vec2 sb = hq / vec2( 0.9, 0.45 );
      float sr = floor( sb.y );
      sb.x += 0.5 * mod( sr, 2.0 );
      hc *= 1.0 + ( cmHash12( vec2( floor( sb.x ), sr ) + 3.7 ) - 0.5 ) * 0.09 * hwall * smoothstep( 0.55, 0.8, hage ) * ( 1.0 - smoothstep( 0.15, 0.4, max( hk.x / 0.9, hk.y / 0.45 ) ) );
    }
#endif
    diffuseColor.rgb = cmWallWeather( hc, vCmGround, vCmRM.w, hq, hk, hwall, hage, step( 2.5, hcode ) );
    cmBumpOn = 1.0;
  }
}
#endif
`;

/** landscape walls/steps/street furniture (vertex coloured); lamp heads glow at night */
export const CM_HARD = /* glsl */ `
{
  vec3 p = vCmW;
  float leafy = smoothstep( 0.02, 0.07, diffuseColor.g - max( diffuseColor.r, diffuseColor.b ) );
  // on upright concrete and stone the coarse noise is drawn out downwards: the marks of running water
  float run = abs( cmN.y ) < 0.5 && leafy < 0.5 ? 0.05 : 0.6;
#if CM_DETAIL >= 1
  float n = cmTexN( p.xz * 0.8 + p.y * run ) * 0.6 + cmTexNb( p.xz * 3.1 + p.y * 2.3 ) * 0.4;
#else
  float n = cmTexN( p.xz * 0.8 + p.y * run );
#endif
  diffuseColor.rgb *= mix( 0.9 + 0.2 * n, 0.72 + 0.5 * n, leafy );
  cmPorosity = mix( 0.55, 0.4, leafy );
  cmWetRough = mix( 0.2, 0.45, leafy );
  cmBumpH = n * mix( 0.004, 0.03, leafy ) * uDetail;
  cmBumpOn = 1.0;
  #ifdef USE_COLOR
    float lampA = 1.0 - smoothstep( 0.004, 0.02, distance( vColor.rgb, CM_LAMP_A ) );
    float lampB = 1.0 - smoothstep( 0.004, 0.02, distance( vColor.rgb, CM_LAMP_B ) );
    float lamp = max( lampA, lampB );
    cmEmit += vec3( 1.0, 0.7, 0.4 ) * lamp * uNight * 9.0;
    cmBumpH *= 1.0 - lamp;
  #endif
}
`;

export const CM_FOLIAGE = /* glsl */ `
{
  float grad = smoothstep( - 0.95, 0.95, vCmH );
#if CM_DETAIL >= 1
  float fn = cmTexN( vCmW.xz * 0.9 + vCmW.y * 0.7 );
  float fn2 = cmTexNb( vCmW.xz * 3.7 - vCmW.y * 2.1 );
#else
  float fn = cmTexN( vCmW.xz * 0.9 + vCmW.y * 0.7 );
  float fn2 = 0.5;
#endif
  diffuseColor.rgb *= mix( 0.62, 1.1, grad ) * ( 0.84 + 0.22 * fn + 0.12 * fn2 );
  // seasonal hook: uSeason 0 = summer, 1 = autumn
  vec3 autumn = mix( vec3( 0.55, 0.22, 0.05 ), vec3( 0.65, 0.42, 0.06 ), fn ) * ( 0.6 + 0.6 * grad );
  diffuseColor.rgb = mix( diffuseColor.rgb, autumn, uSeason * smoothstep( 0.2, 0.7, fn + 0.3 * grad ) );
  // light passing through the canopy when looking towards the sun
  vec3 vd = normalize( vCmW - cameraPosition );
  float back = pow( max( dot( vd, uSunDir ), 0.0 ), 5.0 );
  cmEmit += diffuseColor.rgb * uSunColor * back * 0.18 * ( 0.4 + 0.6 * grad );
  roughnessFactor = 0.82;
  cmPorosity = 0.35;
  cmWetRough = 0.42;
  cmSnowBias = 0.2;
  cmSnowSlope = 1.5;
  cmBumpH = fn2 * 0.05 * uDetail;
  cmBumpOn = 1.0;
}
`;

export const CM_TRUNK = /* glsl */ `
{
  float b = cmTexN( vec2( ( vCmW.x + vCmW.z ) * 9.0, vCmW.y * 0.8 ) );
  diffuseColor.rgb *= ( 0.78 + 0.35 * b ) * 1.6;
  cmPorosity = 0.85;
  cmWetRough = 0.35;
}
`;

export const CM_GLASS = /* glsl */ `
{
  cmF0 = 0.09;
  roughnessFactor = min( roughnessFactor, 0.06 );
  cmPorosity = 0.0;
  cmWetRough = 0.05;
}
`;

/**
 * Architectural night lighting for hand-built hero buildings (src/render/archLighting.ts sets the
 * CM_ARCH define + uniforms on a model's materials). Glass: lit interiors floor by floor (rooms on/off,
 * ceiling light strips, slab edges; open glass lit as a whole; atrium glass fully lit). Facade: warm uplight
 * wash from fixtures at the base, and recessed downlights in soffits / canopy undersides.
 * The LOD1 shell (CM_ARCH_SHELL, one facade-program draw) carries the glazing role per vertex (`cmGlass`) and
 * runs the same glass code on its glass pixels, so the windows a far hero shows are the ones LOD0 shows.
 * The floor detail (ceiling strips, slab edges) fades into its mean once a floor spans only a few pixels:
 * far windows keep their room pattern without shimmering, and LOD0 and the shell agree at the switch.
 */
const CM_ARCH_GLASS = /* glsl */ `
    float fl = floor( archFz ), fy = fract( archFz );
    vec2 room = floor( vCmW.xz / 3.2 );
    float h = cmHash13( vec3( room, fl ) );
    float on = step( 1.0 - uArchLitShare, h );
    vec3 col = mix( vec3( 1.0, 0.76, 0.5 ), vec3( 0.82, 0.9, 1.0 ), step( 0.86, cmHash13( vec3( room + 7.0, fl ) ) ) );
    float ceiling = smoothstep( 0.78, 0.88, fy ) * ( 1.0 - smoothstep( 0.9, 0.96, fy ) );
    float body = 0.5 + 0.5 * smoothstep( 0.1, 0.85, fy );
    float slab = 1.0 - cmBox( fy, 0.0, 0.05, 0.01 );
    float level = on * mix( slab * ( 0.35 * body + 0.5 * ceiling ), 0.3085, archFar ) * ( 0.6 + 0.5 * h );
    if ( archRole > 1.5 && archRole < 2.5 ) {
      // curtain walls front public spaces (lobbies, pavilion, glass base): lit as a whole, evenly warm,
      // with the ceiling line of each floor still reading through the glass
      on = 1.0;
      col = vec3( 1.0, 0.76, 0.5 );
      float depthN = cmNoise( vec2( ( vCmW.x + vCmW.z ) * 0.22, fl * 3.1 ) );           // pools of light along the floor
      float lowShade = 1.0 - 0.35 * ( 1.0 - smoothstep( 0.05, 0.45, fy ) );            // furniture / people low in the room
      level = 0.75 * mix( slab * lowShade * ( 0.2 + 0.16 * depthN + 0.5 * ceiling + 0.12 * smoothstep( 0.4, 0.8, fy ) ), 0.2742 + 0.141 * depthN, archFar );
    }
    if ( archRole > 2.5 ) {
      on = 1.0;
      col = vec3( 1.0, 0.8, 0.56 );
      level = 0.18 + 0.11 * smoothstep( 0.0, 1.0, ( vCmW.y - uArchGround ) / 30.0 );
    }
    cmEmit += col * level * archNight * 0.52;
    diffuseColor.rgb *= 1.0 - 0.35 * archNight * on; // the glow, not the sky reflection, should read at night
`;

const CM_ARCH_FACADE = /* glsl */ `
    int archR = int( vArchRow + 0.5 );
    vec3 archWarm = texelFetch( uArchTex, ivec2( 1, archR ), 0 ).rgb;
    vec3 wash = vec3( 0.0 );
    vec2 nXZ = cmN.xz + vec2( 1e-4 );
    // only the uplights that reach this cell of the hero's box (archGrid.ts), not the whole ring
    vec4 archB = texelFetch( uArchTex, ivec2( ${ARCH_BOX}, archR ), 0 );
    ivec2 archC = clamp( ivec2( floor( ( vCmW.xz - archB.xy ) * archB.zw ) ), ivec2( 0 ), ivec2( ${ARCH_GRID - 1} ) );
    vec4 archIds = texelFetch( uArchTex, ivec2( ${ARCH_CELLS} + archC.y * ${ARCH_GRID} + archC.x, archR ), 0 );
    for ( int i = 0; i < ${ARCH_CELL}; i ++ ) {
      int archV = int( archIds[ i >> 1 ] + 0.5 );
      archV = ( i & 1 ) == 0 ? archV & 63 : archV >> 6;
      if ( archV > ${ARCH_MAX} ) break;
      vec4 L = texelFetch( uArchTex, ivec2( archV + 2, archR ), 0 );
      vec3 d = vCmW - L.xyz;
      if ( d.y < - 0.3 || d.y > 20.0 ) continue;
      float horiz = length( d.xz );
      float spread = 0.6 + d.y * 0.22;                  // cone widens with height
      float cone = exp( - ( horiz * horiz ) / ( spread * spread ) );
      float fall = exp( - d.y / 7.0 ) * smoothstep( - 0.3, 0.5, d.y );
      float facing = clamp( dot( normalize( nXZ ), normalize( - d.xz + vec2( 1e-4 ) ) ), 0.0, 1.0 );
      wash += vec3( cone * fall * ( 0.3 + 0.7 * facing ) * L.w );
    }
    cmEmit += diffuseColor.rgb * archWarm * wash * archNight * 1.3;
    // soffits, canopy and arcade ceilings: recessed downlights on a 1.8 m grid
    float under = smoothstep( - 0.55, - 0.85, cmN.y );
    if ( under > 0.0 ) {
      vec2 g = fract( vCmW.xz / 1.8 ) - 0.5;
      float spot = 1.0 - smoothstep( 0.05, 0.12, length( g ) );
      cmEmit += archWarm * ( spot * 2.5 + 0.08 ) * under * archNight;
    }
`;

export const CM_ARCH_LIGHT = /* glsl */ `
#ifdef CM_ARCH
{
  float archNight = smoothstep( 0.15, 0.6, uNight );
#if CM_KIND == 5 || ( CM_KIND == 1 && defined( CM_ARCH_SHELL ) )
  // floors per pixel, taken in uniform control flow
  float archFz = ( vCmW.y - uArchGround ) / uArchFloorH;
  float archFar = smoothstep( 0.08, 0.3, fwidth( archFz ) );
  #if CM_KIND == 5
    float archRole = 1.0;
    #ifdef CM_ARCH_OPEN
      archRole = vArchOpen > 0.5 ? 2.0 : 1.0;
    #endif
    #ifdef CM_ARCH_ATRIUM
      archRole = 3.0;
    #endif
  #else
    float archRole = floor( vCmGlass + 0.5 );
  #endif
#endif
  if ( archNight > 0.001 ) {
  #if CM_KIND == 5
    {${CM_ARCH_GLASS}}
  #elif CM_KIND == 1 && defined( CM_ARCH_SHELL )
    if ( archRole > 0.5 && archRole < 3.5 ) {${CM_ARCH_GLASS}}
    else if ( archRole < 0.5 ) {${CM_ARCH_FACADE}}
  #elif CM_KIND == 1
    {${CM_ARCH_FACADE}}
  #endif
  }
}
#endif
`;

/** wetness, puddles (with rain ripples), snow; applied after the kind block */
export const CM_WEATHER = /* glsl */ `
{
  // every weather term sits behind a uniform branch: dry, snow-free pixels pay nothing for it
  // ---- wetness
  float wetV = 0.0;
  if ( uWetness > 0.001 ) {
    wetV = uWetness * mix( 0.55, 1.0, smoothstep( 0.2, 0.9, cmN.y ) );
    diffuseColor.rgb *= mix( 1.0, 1.0 - 0.5 * cmPorosity, wetV );
    roughnessFactor = mix( roughnessFactor, min( roughnessFactor, cmWetRough ), wetV * 0.9 );
  }

  // ---- snow on up-facing surfaces, noisy edge
  float snow = 0.0;
  if ( uSnow > 0.001 ) {
  #if CM_DETAIL >= 2
    float sn = cmNoise( vCmW.xz * 0.6 + vCmW.y * 0.3 ) * 0.6 + cmNoise( vCmW.xz * 3.0 - vCmW.y ) * 0.4;
  #elif CM_DETAIL == 1
    float sn = cmTexN( vCmW.xz * 0.6 + vCmW.y * 0.3 ) * 0.6 + cmTexNb( vCmW.xz * 3.0 - vCmW.y ) * 0.4;
  #else
    float sn = cmTexN( vCmW.xz * 0.6 + vCmW.y * 0.3 );
  #endif
    float cov = uSnow * 1.35 + cmSnowBias - ( 1.0 - cmN.y ) * cmSnowSlope + ( sn - 0.5 ) * 0.8;
    snow = smoothstep( 0.3, 0.55, cov );
  }
  cmPuddle *= 1.0 - snow;

  // ---- micro-relief bump (faded out by snow / puddles)
#ifdef CM_BUMP
  if ( snow > 0.0 ) cmBumpH = mix( cmBumpH, ( cmNoise( vCmW.xz * 2.0 ) - 0.5 ) * 0.03, snow );
  cmBumpH *= ( 1.0 - cmPuddle ) * ( 1.0 - 0.75 * wetV ); // water fills the pores: no glossy grain sparkle
  #ifdef CM_GROUND_NOISE
    cmBumpH += gH; // joints, cracks and edges of the ground's patterns (groundcover.ts)
  #endif
  if ( cmBumpOn > 0.5 ) normal = cmBump( - vViewPosition, normal, cmBumpH );
#endif

  // ---- puddles: dark, mirror-like, flat, with rain ripples
  if ( cmPuddle > 0.001 ) {
    vec3 wn = vec3( 0.0, 1.0, 0.0 );
    if ( uRain > 0.01 ) {
      // two layers of expanding rings (small, fading) for raindrop impacts
      for ( int k = 0; k < 2; k ++ ) {
        vec2 rp = vCmW.xz * 3.2 + float( k ) * vec2( 0.37, 0.71 );
        vec2 ri = floor( rp );
        vec2 rf = fract( rp ) - 0.5 - ( cmHash22( ri ) - 0.5 ) * 0.4;
        float t = fract( uTime * 1.3 + cmHash12( ri + float( k ) * 7.0 ) );
        float d = length( rf );
        float ring = exp( - pow( ( d - t * 0.38 ) * 45.0, 2.0 ) ) * ( 1.0 - t ) * ( 1.0 - t );
        wn.xz += rf / max( d, 1e-3 ) * ring * 0.16 * min( uRain * 2.0, 1.0 ) * ( 1.0 - smoothstep( 8.0, 25.0, cmDist ) );
      }
      wn = normalize( wn );
    }
    vec3 upV = normalize( ( viewMatrix * vec4( wn, 0.0 ) ).xyz );
    normal = normalize( mix( normal, upV, cmPuddle ) );
    diffuseColor.rgb *= mix( 1.0, 0.4, cmPuddle );
    roughnessFactor = mix( roughnessFactor, 0.02, cmPuddle );
  }

  if ( snow > 0.0 ) {
  #if CM_DETAIL >= 1
    vec3 snowCol = vec3( 0.82, 0.85, 0.9 ) * cmSnowTint * ( 0.93 + 0.05 * cmNoise( vCmW.xz * 0.35 ) + 0.03 * cmHash12( floor( vCmW.xz * 40.0 ) ) );
  #else
    vec3 snowCol = vec3( 0.82, 0.85, 0.9 ) * cmSnowTint * 0.97;
  #endif
    diffuseColor.rgb = mix( diffuseColor.rgb, snowCol, snow );
    roughnessFactor = mix( roughnessFactor, 0.72, snow );
    metalnessFactor = mix( metalnessFactor, 0.0, snow );
    cmF0 = mix( cmF0, 0.04, snow );
    cmEmit *= 1.0 - 0.9 * snow;
  }
}
`;

export const CM_EMIT = /* glsl */ `
totalEmissiveRadiance += cmEmit;
#if CM_KIND == 6
  totalEmissiveRadiance *= 0.35 + 2.65 * uNight;
#endif
`;

export const CM_SPECULAR = /* glsl */ `
if ( cmF0 != 0.04 ) {
  material.specularColor = vec3( cmF0 );
  material.specularColorBlended = mix( material.specularColor, diffuseColor.rgb, metalnessFactor );
}
`;

/**
 * Replaces <lights_fragment_maps>. Full / medium tiers: three's chunk as is. Low (plain standard materials):
 * one env tap. The irradiance tap is the most-blurred sky along the normal; a rough surface (most of the
 * scene: ground, foliage, masonry) takes its specular IBL from that too, so only smooth ones (glass,
 * windows, puddles) pay for the reflection tap.
 */
export const CM_ENV_MAPS = /* glsl */ `
#if CM_DETAIL >= 1 || !defined( STANDARD ) || !defined( USE_ENVMAP ) || !defined( ENVMAP_TYPE_PMREM ) || defined( USE_LIGHTMAP ) || defined( USE_CLEARCOAT ) || defined( USE_ANISOTROPY ) || defined( USE_RETROREFLECTION )
#include <lights_fragment_maps>
#else
{
  vec3 cmIrr = getIBLIrradiance( geometryNormal );
  #if defined( RE_IndirectDiffuse )
    iblIrradiance += cmIrr;
  #endif
  #if defined( RE_IndirectSpecular )
    if ( material.roughness > 0.7 ) radiance += cmIrr * RECIPROCAL_PI;
    else radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
  #endif
}
#endif
`;

export const CM_IBL_SCALE = /* glsl */ `
#if defined( RE_IndirectDiffuse )
  iblIrradiance *= uIblDiffuse;
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
  {
    // reflections pointing at or below the horizon would see buildings and trees, not open sky
    vec3 cmR = reflect( normalize( vCmW - cameraPosition ), normalize( inverseTransformDirection( normal, viewMatrix ) ) );
    radiance *= uIblSpec * cmSpecOcc * mix( 0.45, 1.0, smoothstep( - 0.05, 0.35, cmR.y ) );
  }
#endif
`;

/**
 * three's <lights_fragment_begin> with the pooled point lights (the nearest lamps) reduced to what the baked lamp field
 * can't give: glints on smooth or wet surfaces. Rough ones, by far most of the screen, skip the loop, and by day
 * everything does; what the lights add in diffuse is dropped, since CM_LAMPS (lampChunk.ts) has it for every lamp, near or
 * far. `chunk` = THREE.ShaderChunk's text.
 */
export function gatedLampLights(chunk: string): string {
  const from = chunk.indexOf('PointLight pointLight;'), endTag = '#pragma unroll_loop_end';
  const to = chunk.indexOf(endTag, from);
  if (from < 0 || to < 0) return chunk; // another three version: the lamps near the camera count twice, nothing breaks
  const end = to + endTag.length;
  const call = 'RE_Direct( directLight,';
  const loop = chunk.slice(from, end).replace(call, `if ( directLight.visible ) ${call}`);
  return `${chunk.slice(0, from)}if ( uNight > 0.01 && material.roughness < 0.55 ) {\nvec3 cmDiffuse = reflectedLight.directDiffuse;\n${loop}\nreflectedLight.directDiffuse = cmDiffuse;\n}${chunk.slice(end)}`;
}
