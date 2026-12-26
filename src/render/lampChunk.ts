import { DUSK, E_MAX, FIELD_NEAR, H_MAX, LOOK, STREET } from './lampField';

const f = (v: number) => { const s = String(+v.toFixed(5)); return /[.e]/.test(s) ? s : `${s}.0`; };

/** the lamp field's uniforms and how much of a texel's light is on (vertex and fragment stage) */
export const CM_LAMP_DECL = /* glsl */ `
uniform highp sampler2DArray uLampPool; // the baked lamp field, two layers (lampField.ts)
uniform vec4 uLampPoolBox;              // world x0, z0, 1 / width, 1 / depth
uniform vec4 uLampK;                    // 1 when any lamp can be on, lowest lamp (y), range up to the highest, sports lights 0..1
float cmLampOn( float a, float night ) {
  float t = ${f(DUSK.first)} + min( a, ${f(STREET)} ) * ${f(DUSK.spread / STREET)};
  return mix( smoothstep( t, t + ${f(DUSK.warm)}, night ), uLampK.w, clamp( ( a - ${f(STREET)} ) * ${f(1 / (1 - STREET))}, 0.0, 1.0 ) );
}
`;

/** ground everywhere; the other surfaces from medium up; never glazing (its own colour is almost black) */
const WHERE = 'CM_KIND == 0 || ( CM_DETAIL >= 1 && CM_KIND != 5 )';
export const CM_LAMPS_PARS = /* glsl */ `
#if ${WHERE}
${CM_LAMP_DECL}
#endif
`;

/**
 * CM_LAMPS: the light of all lamps on this pixel, added to `irradiance` after everything that scales the sky's light (IBL, the
 * bounced light), so it takes the surface's final colour: wet ground darkens it, snow throws it back. The same
 * arithmetic as lampAt() in lampField.ts, which the tests check. One texture unit; one fetch on the ground, two elsewhere;
 * nothing by day. In the wet the ground also mirrors the lamps further off: three taps where the mirrored ray
 * comes up to lamp height, which draws the long streaks towards the viewer.
 */
export const CM_LAMPS = /* glsl */ `
#if ( ${WHERE} ) && defined( RE_IndirectDiffuse )
if ( uLampK.x > 0.0 ) {
#if CM_KIND == 0
  vec4 lA = textureLod( uLampPool, vec3( ( vCmW.xz - uLampPoolBox.xy ) * uLampPoolBox.zw, 0.0 ), 0.0 );
  irradiance += lA.rgb * lA.rgb * ( ${f(E_MAX)} * cmLampOn( lA.a, uNight ) );
  #if CM_DETAIL >= 1 && defined( RE_IndirectSpecular )
  if ( uWetness > 0.2 && material.roughness < 0.6 ) {
    vec3 lR = reflect( normalize( vCmW - cameraPosition ), normalize( inverseTransformDirection( normal, viewMatrix ) ) );
    if ( lR.y > 0.02 ) {
      vec3 lS = vec3( 0.0 );
      vec2 lD = lR.xz / lR.y;
      for ( int i = 0; i < 3; i ++ ) {
        vec2 lP = vCmW.xz + lD * ( i == 0 ? 3.0 : i == 1 ? 5.0 : 9.0 );
        vec4 lT = textureLod( uLampPool, vec3( ( lP - uLampPoolBox.xy ) * uLampPoolBox.zw, 0.0 ), 0.0 );
        lT.rgb *= lT.rgb;
        lS += lT.rgb * dot( lT.rgb, vec3( 0.3333 ) ) * cmLampOn( lT.a, uNight ); // squared again: the heads, not their pools
      }
      radiance += lS * ( 4.0 * ( 1.0 - smoothstep( 0.2, 0.6, material.roughness ) ) );
    }
  }
  #endif
#else
  vec2 lUv = ( vCmW.xz + cmN.xz * ${f(LOOK)} - uLampPoolBox.xy ) * uLampPoolBox.zw;
  vec4 lA = textureLod( uLampPool, vec3( lUv, 0.0 ), 0.0 );
  lA.rgb *= lA.rgb * ( ${f(E_MAX)} * cmLampOn( lA.a, uNight ) );
  float lM = max( lA.r, max( lA.g, lA.b ) );
  if ( lM > 0.0004 ) {
    vec4 lB = textureLod( uLampPool, vec3( lUv, 1.0 ), 0.0 );
    vec2 lH = ( lB.xy - ${f(128 / 255)} ) * 2.008;
    float lh = max( lB.z * ${f(H_MAX)}, 0.3 ), ly = sqrt( max( 1.0 - dot( lH, lH ), 0.02 ) );
    vec2 lO = lH * ( lh / ly );
    vec3 lV = vec3( lO.x + cmN.x * ${f(LOOK)}, uLampK.y + lB.w * uLampK.z - vCmW.y, lO.y + cmN.z * ${f(LOOK)} );
    float l2 = max( dot( lV, lV ), ${f(FIELD_NEAR.d2)} ), li = inversesqrt( l2 );
    float lN = dot( lV, cmN ) * li;
  #if CM_KIND == 3
    lN = lN * 0.4 + 0.2; // light passes round and through leaves, and they shade each other
    const float lTop = ${f(FIELD_NEAR.leaf)};
  #else
    const float lTop = ${f(FIELD_NEAR.max)};
  #endif
    float lUp = mix( 0.3, 0.03, smoothstep( 5.0, 8.0, lh ) ); // a lantern glows all round, a street light is shielded
    float lk = ( dot( lO, lO ) + lh * lh ) / ly * max( lN, 0.0 ) / l2 * mix( lUp, 1.0, smoothstep( - 0.1, 0.25, lV.y * li ) );
  #if CM_KIND == 3
    lA.rgb = mix( lA.rgb, vec3( dot( lA.rgb, vec3( 0.33333 ) ) ), ${f(FIELD_NEAR.pale)} );
  #endif
    irradiance += lA.rgb * min( lk, lTop / lM );
  }
#endif
}
#endif
`;

/**
 * The lens of a lamp (landscape/objects.ts): dark by day, lit when its lamp comes on. Lenses are known by their vertex colours (LENS);
 * everything else on that material (signals, signs, displays) keeps its own light. Vertex stage, after the world position.
 */
export const LENS = { warm: '#fff1d0', led: '#fff4e2', sodium: '#ffcf8a', sports: '#f2f6ff' } as const;
export const lensVertex = (linear: Record<keyof typeof LENS, readonly number[]>) => {
  const is = (k: keyof typeof LENS) => `distance( vColor.rgb, vec3( ${linear[k].map(f).join(', ')} ) ) < 0.03`;
  return /* glsl */ `
vLens = 1.0;
{
  float lensOn = - 1.0;
  if ( ${is('sports')} ) lensOn = uLampK.w;
  else if ( ${is('warm')} || ${is('led')} || ${is('sodium')} )
    lensOn = cmLampOn( min( textureLod( uLampPool, vec3( ( vCmW.xz - uLampPoolBox.xy ) * uLampPoolBox.zw, 0.0 ), 0.0 ).a, ${f(STREET)} ), uNight );
  // full brightness as soon as it is on: undo the emissive kind's slow rise with the night (CM_EMIT)
  if ( lensOn >= 0.0 ) vLens = lensOn * uLampK.x * 3.4 / ( 0.35 + 2.65 * uNight );
}
`;
};
