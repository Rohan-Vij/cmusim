/**
 * Headlights that light the world: the race car's low beam, worked out per pixel in the shader every finalized material has
 * (materials.ts), so asphalt, lane paint, walls, trees, people and other cars all show in their own colour. No light objects and
 * no shadow maps: what stands in the way is a row of distances across the beam (src/vehicles/beam.ts measures them). The
 * HEAD_MAX lit cars nearest the camera get one; with none lit, or by day, it is one comparison with a uniform.
 */
import * as THREE from 'three';

export const HEAD_MAX = 3;
/** distances across the beam, from its left edge to its right one (tangent of the angle: -HEAD_WIDE .. HEAD_WIDE) */
export const HEAD_COLS = 16, HEAD_WIDE = 0.85;
/** how far it reaches (m); the lamps are HEAD_APART either side of the middle */
export const HEAD_REACH = 75, HEAD_APART = 0.228;
/** vec4s per car: place and strength; the way it points; 1 / distance to what stops it, per column (0: nothing) */
export const HEAD_VECS = 2 + HEAD_COLS / 4;
export const HEAD_FLOATS = HEAD_VECS * 4;

/** one car's lamps, as the shader has them */
export interface HeadSource {
  data: Float32Array;
  /** counts up while the lamps are lit; a source that stops counting is dark */
  stamp: number;
}

const f = (v: number) => { const s = String(v); return s.includes('.') ? s : `${s}.0`; };

/** shared by everything that reads the beam */
export const headUniforms = {
  uHeadN: { value: 0 },
  uHead: { value: new Float32Array(HEAD_MAX * HEAD_FLOATS) },
};

/**
 * cmHeadAt(): how much light the car whose data starts at `i` throws on something at p that faces it, with the way to the lamps
 * in `l`. A low beam: flat on top with a step up to the right, a hot spot just under the edge, wide spread at the sides,
 * and a little stray light above, which is what shows signs, faces and the backs of cars.
 */
export const CM_HEAD_DECL = /* glsl */ `
uniform int uHeadN;
uniform vec4 uHead[ ${HEAD_MAX * HEAD_VECS} ];
const vec3 CM_HEAD_COLOUR = vec3( 0.93, 0.98, 1.0 );
float cmHeadStop( int i, int j ) { return dot( uHead[ i + 2 + ( j >> 2 ) ], vec4( equal( ivec4( j & 3 ), ivec4( 0, 1, 2, 3 ) ) ) ); }
float cmHeadAt( int i, vec3 p, out vec3 l ) {
  vec4 a = uHead[ i ];
  vec3 b = uHead[ i + 1 ].xyz, d = p - a.xyz;
  l = - normalize( d );
  vec2 r = normalize( vec2( - b.z, b.x ) );
  float z = dot( d, b ), x = dot( d.xz, r ), k = 0.0;
  if ( z > 0.1 && z < ${f(HEAD_REACH)} && abs( x ) < z * ${f(HEAD_WIDE)} + 0.3 ) { // (one block, no early returns: the D3D compiler takes far longer over those)
    float az = x / ( z + 0.35 ), e = dot( d, cross( vec3( r.x, 0.0, r.y ), b ) ) / z;
    // what stands in the way: 1 / distance runs straight along a flat wall
    float c = clamp( az * ${f(0.5 / HEAD_WIDE)} + 0.5, 0.0, 1.0 ) * ${f(HEAD_COLS - 1)};
    int j = min( int( c ), ${HEAD_COLS - 2} );
    float open = 1.0 - smoothstep( 1.0, 1.25, ( z - 0.45 ) * mix( cmHeadStop( i, j ), cmHeadStop( i, j + 1 ), c - float( j ) ) );
    // two lamps, side by side up close and one further on
    vec2 t = ( vec2( x ) + vec2( ${f(HEAD_APART)}, - ${f(HEAD_APART)} ) ) / z, u = t - 0.03;
    float across = 0.25 * dot( exp( - 3.6 * t * t ) + exp( - 45.0 * u * u ), vec2( 1.0 ) ) * ( 1.0 - smoothstep( 0.6, ${f(HEAD_WIDE)}, abs( az ) ) );
    float edge = 0.012 + 0.045 * smoothstep( 0.03, 0.22, az );
    float below = 1.0 - smoothstep( edge - 0.01, edge + 0.012, e );
    float stray = 0.15 * exp( - 5.0 * max( e, 0.0 ) );
    // (little goes down in front of the car, so the road is lit evenly, and a wall up close doesn't burn out)
    float far = ( 1.0 - smoothstep( ${f(HEAD_REACH * 0.5)}, ${f(HEAD_REACH)}, z ) ) / ( 1.0 + z * z * 0.002 );
    k = a.w * across * mix( stray, 1.0, below ) * open * far * z * z / ( z * z + 38.0 );
  }
  return k;
}
`;

/**
 * CM_HEADLIGHTS: added to `irradiance` like the street lamps' light (lampChunk.ts), so it takes the surface's final colour.
 * The road is lit at a graze: its own grain shows, softened as it gets finer than a pixel. Paint, signs and plates throw light
 * back the way it came, and only the driver behind the lamps sees that. A wet road mirrors lamps that come the other way.
 */
export const CM_HEADLIGHTS = /* glsl */ `
#if defined( RE_IndirectDiffuse )
for ( int hi = 0; hi < uHeadN; hi ++ ) {
  int hb = hi * ${HEAD_VECS};
  vec3 hl;
  float hk = cmHeadAt( hb, vCmW, hl );
  #if CM_KIND == 0 && defined( RE_IndirectSpecular )
  if ( uWetness > 0.2 && material.roughness < 0.6 ) {
    vec3 hd = uHead[ hb ].xyz - vCmW, hv = normalize( vCmW - cameraPosition );
    vec3 hr = reflect( hv, normalize( mix( cmN, inverseTransformDirection( normal, viewMatrix ), 0.35 ) ) );
    float hz = - dot( hd, uHead[ hb + 1 ].xyz ), ht = length( hd );
    if ( hz > 0.3 && ht < 60.0 && dot( hr, hd ) > 0.0 ) {
      // the mirrored ray passes the lamps this far off to the side; along the road the image is drawn out
      vec3 ho = hd / ht - hr;
      float hs = length( vec2( dot( ho.xz, normalize( vec2( - hd.z, hd.x ) ) ), ho.y * 0.16 ) ) * ht;
      radiance += CM_HEAD_COLOUR * uHead[ hb ].w * 0.16 * ( 1.0 - smoothstep( 0.2, 0.6, material.roughness ) ) * exp( - hs * hs * 6.0 ) * ( 0.06 + 0.94 * smoothstep( 0.8, 1.0, hz / ht ) );
    }
  }
  #endif
  if ( hk > 0.002 ) {
  #if CM_KIND == 3
    float hn = dot( hl, cmN ) * 0.4 + 0.2;
  #else
    vec3 hw = normalize( inverseTransformDirection( normal, viewMatrix ) );
    float hn = max( dot( hl, normalize( mix( cmN, hw, 0.5 / ( 1.0 + cmDist * 0.08 ) ) ) ), 0.0 );
    hn = sqrt( hn ) * ( 1.0 - 0.4 * hn );
  #endif
    float hc = max( dot( hl, normalize( cameraPosition - vCmW ) ), 0.0 );
    float hp = smoothstep( 0.32, 0.6, dot( diffuseColor.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ) );
    irradiance += CM_HEAD_COLOUR * ( hk * hn * ( 1.0 + 0.6 * hp * smoothstep( 0.97, 0.999, hc ) * ( 1.0 - 0.8 * uSnow ) ) );
  }
}
#endif
`;

/** The lit cars; every race car (raceCarLive.ts) adds itself once. */
export class Headlights {
  private readonly all = new Map<HeadSource, number>();
  private readonly best: { s: HeadSource; d: number }[] = [];

  add(s: HeadSource) { this.all.set(s, s.stamp); }
  drop(s: HeadSource) { this.all.delete(s); }

  /** Once a frame, after the cars: hand the nearest lit ones to the shaders. */
  update(eye: THREE.Vector3) {
    const best = this.best, out = headUniforms.uHead.value;
    best.length = 0;
    for (const [s, was] of this.all) {
      if (s.stamp === was) continue;
      this.all.set(s, s.stamp);
      const d = Math.hypot(s.data[0] - eye.x, s.data[1] - eye.y, s.data[2] - eye.z);
      if (d < FADE[1] && s.data[3] > 0.01) best.push({ s, d });
    }
    if (best.length > 1) best.sort((a, b) => a.d - b.d);
    const n = Math.min(HEAD_MAX, best.length), cut = best.length > HEAD_MAX ? best[HEAD_MAX].d : Infinity;
    for (let i = 0; i < n; i++) {
      const { s, d } = best[i], o = i * HEAD_FLOATS;
      out.set(s.data, o);
      // (the last one fades before the next car takes its place)
      out[o + 3] *= Math.min(1, (FADE[1] - d) / (FADE[1] - FADE[0]), (cut - d) / 8);
    }
    headUniforms.uHeadN.value = n;
  }
}
/** their light on things fades out over these distances from the camera (m) */
const FADE = [150, 200];
export const headlights = new Headlights();
