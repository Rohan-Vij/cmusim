import * as THREE from 'three';

/**
 * The receiver side of the sun shadow: three r187's getSunShadow() replaced in THREE.ShaderChunk, so every lit material
 * (and the cinema terms, which call it) samples the atlas the same way. Imported by the pipeline before anything compiles.
 *
 * - One cascade per pixel: 5 hardware-filtered samples in the near one, 3 in the far one, both only inside the near
 *   cascade's fade band, none past the reach or on surfaces that face away from the sun (the light adds nothing there).
 * - Explicit-LOD comparison fetches. Implicit ones need derivatives, which D3D cannot take inside a branch: it flattened
 *   the cascade and range tests and paid for both cascades on every pixel.
 * - One sine / cosine per pixel turns fixed discs of samples (three computes 5 angles); same pattern.
 * - sunShadowCascade.w = 1 (src/render/shadowCascades.ts): the cascade bounds are distances from the camera, which the
 *   cached tiles cover in every direction; 0 (three's own fit, cinema): view depths.
 */
const GET_SUN_SHADOW = /* glsl */ `
#define CM_TAP( X, Y ) textureLod( shadowMap, vec3( p.xy + ( X ) * r.xy + ( Y ) * r.zw, p.z ), 0.0 )
float cmSunNear( sampler2DShadow shadowMap, vec3 p, vec4 r ) {
  return ( CM_TAP( 0.31623, 0.0 ) + CM_TAP( - 0.40387, 0.36998 ) + CM_TAP( 0.06182, - 0.70439 )
    + CM_TAP( 0.50909, 0.66401 ) + CM_TAP( - 0.93419, - 0.16526 ) ) * 0.2;
}
float cmSunFar( sampler2DShadow shadowMap, vec3 p, vec4 r ) {
  return ( CM_TAP( 0.40825, 0.0 ) + CM_TAP( - 0.52141, 0.47764 ) + CM_TAP( 0.07982, - 0.90940 ) ) / 3.0;
}
#undef CM_TAP
float getSunShadow( sampler2DShadow shadowMap, SunLightShadow sunLightShadow, int shadowIndex ) {
  int o = shadowIndex * SUN_LIGHT_CASCADES;
  vec4 c0 = sunShadowCascade[ o ], c1 = sunShadowCascade[ o + 1 ];
  float d = c0.w > 0.5 ? distance( vSunShadowWorldPosition.xyz, cameraPosition ) : vSunShadowWorldPosition.w;
  float shadow = 1.0;
  if ( d < c1.y ) {
    vec4 p = vec4( vSunShadowWorldPosition.xyz + vSunShadowWorldNormal * sunLightShadow.shadowNormalBias, 1.0 );
    vec3 bias = vec3( 0.0, 0.0, sunLightShadow.shadowBias );
    float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
    // the disc's axes in atlas units (the atlas is not square)
    vec4 r = sunLightShadow.shadowRadius / sunLightShadow.shadowMapSize.xyxy * vec4( cos( phi ), sin( phi ), - sin( phi ), cos( phi ) );
    if ( d > c0.z ) shadow = mix( cmSunFar( shadowMap, ( sunShadowMatrix[ o + 1 ] * p ).xyz + bias, r ), 1.0, smoothstep( c1.z, c1.y, d ) );
    if ( d < c0.y ) shadow = mix( cmSunNear( shadowMap, ( sunShadowMatrix[ o ] * p ).xyz + bias, r ), shadow, smoothstep( c0.z, c0.y, d ) );
    shadow = mix( 1.0, shadow, sunLightShadow.shadowIntensity );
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
const pars = swap(chunks.shadowmap_pars_fragment, 'float getSunShadow(', GET_SUN_SHADOW);
const lights = chunks.lights_fragment_begin.replace(
  /\( directLight\.visible && receiveShadow \) \? getSunShadow\(/,
  '( directLight.visible && receiveShadow && dot( geometryNormal, directLight.direction ) > 0.0 ) ? getSunShadow(',
);
if (!pars.includes('cmSunNear') || !lights.includes('> 0.0 ) ? getSunShadow(')) {
  console.warn('[pipeline] three changed its shadow shader chunks: using them as they are');
} else {
  chunks.shadowmap_pars_fragment = pars;
  chunks.lights_fragment_begin = lights;
}
