import * as THREE from 'three';

/**
 * The receiver side of the sun shadow: three r187's getShadow() / getSunShadow() replaced in THREE.ShaderChunk, so every
 * lit material (and the cinema terms, which call getSunShadow) samples the atlas the same way. Imported by the pipeline
 * before anything compiles.
 *
 * - Explicit-LOD comparison fetches. Implicit ones need derivatives, which D3D cannot take inside a branch: it flattened
 *   the cascade and range tests and paid for both cascades on every pixel, in shade, sun or past the far cascade.
 * - One sine / cosine per pixel turns a fixed disc of 5 samples (three computes 5 angles); same pattern.
 * - sunShadowCascade.w = 1 (src/render/shadowCascades.ts): the cascade bounds are distances from the camera, which the
 *   cached tiles cover in every direction; 0 (three's own fit, cinema): view depths.
 * - Surfaces that face away from the sun skip the lookup: the light adds nothing there.
 */
const GET_SHADOW = /* glsl */ `
float getShadow( sampler2DShadow shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
  float shadow = 1.0;
  shadowCoord.xyz /= shadowCoord.w;
  shadowCoord.z += shadowBias;
  if ( shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0 && shadowCoord.z <= 1.0 ) {
    float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
    vec2 rx = shadowRadius / shadowMapSize * cos( phi ), ry = shadowRadius / shadowMapSize * sin( phi );
    ry.x = - ry.x;
    #define CM_TAP( X, Y ) textureLod( shadowMap, vec3( shadowCoord.xy + vec2( X * rx.x + Y * ry.x, X * ry.y + Y * rx.y ), shadowCoord.z ), 0.0 )
    shadow = ( CM_TAP( 0.31623, 0.0 ) + CM_TAP( - 0.40387, 0.36998 ) + CM_TAP( 0.06182, - 0.70439 )
      + CM_TAP( 0.50909, 0.66401 ) + CM_TAP( - 0.93419, - 0.16526 ) ) * 0.2;
    #undef CM_TAP
  }
  return mix( 1.0, shadow, shadowIntensity );
}
`;

const GET_SUN_SHADOW = /* glsl */ `
float getSunShadow( sampler2DShadow shadowMap, SunLightShadow sunLightShadow, int shadowIndex ) {
  int o = shadowIndex * SUN_LIGHT_CASCADES;
  float d = sunShadowCascade[ o ].w > 0.5 ? distance( vSunShadowWorldPosition.xyz, cameraPosition ) : vSunShadowWorldPosition.w;
  float shadow = 1.0;
  if ( d < sunShadowCascade[ o + SUN_LIGHT_CASCADES - 1 ].y ) {
    vec4 p = vec4( vSunShadowWorldPosition.xyz + vSunShadowWorldNormal * sunLightShadow.shadowNormalBias, 1.0 );
    // back to front, so a cascade's fade band blends with the one behind it
    for ( int i = SUN_LIGHT_CASCADES - 1; i >= 0; i -- ) {
      vec4 c = sunShadowCascade[ o + i ];
      if ( d >= c.x && d < c.y ) {
        float s = getShadow( shadowMap, sunLightShadow.shadowMapSize, sunLightShadow.shadowIntensity, sunLightShadow.shadowBias,
          sunLightShadow.shadowRadius, sunShadowMatrix[ o + i ] * p );
        shadow = mix( s, shadow, smoothstep( c.z, c.y, d ) );
      }
    }
  }
  return shadow;
}
`;

/** Replace the function that starts with `head` (up to its closing brace at the same depth) by `glsl`. */
function swap(src: string, head: string, glsl: string): string {
  const a = src.indexOf(head);
  if (a < 0) return src;
  let depth = 0, i = src.indexOf('{', a);
  do {
    if (src[i] === '{') depth++;
    else if (src[i] === '}') depth--;
    i++;
  } while (depth && i < src.length);
  return src.slice(0, a) + glsl + src.slice(i);
}

const chunks = THREE.ShaderChunk as Record<string, string>;
const pcf = 'float getShadow( sampler2DShadow shadowMap, vec2 shadowMapSize';
const pars = swap(swap(chunks.shadowmap_pars_fragment, pcf, GET_SHADOW), 'float getSunShadow(', GET_SUN_SHADOW);
const lights = chunks.lights_fragment_begin.replace(
  /\( directLight\.visible && receiveShadow \) \? getSunShadow\(/,
  '( directLight.visible && receiveShadow && dot( geometryNormal, directLight.direction ) > 0.0 ) ? getSunShadow(',
);
if (!pars.includes('CM_TAP') || !pars.includes('float s = getShadow(') || !lights.includes('> 0.0 ) ? getSunShadow(')) {
  console.warn('[pipeline] three changed its shadow shader chunks: using them as they are');
} else {
  chunks.shadowmap_pars_fragment = pars;
  chunks.lights_fragment_begin = lights;
}
