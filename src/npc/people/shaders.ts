import type { PeopleMeta } from './data';

/**
 * The crowd's GLSL.
 *
 * POSE: a pass over a small float target, one row per person. Columns 0 .. 2 BONES - 1 hold every bone's rotation (even)
 * and the place of its rest-pose origin (odd) in the person's own space: the fragment walks the bone's chain, mixing the playing clip with
 * the one before it, an overlay for the arms and head, and the person's proportions, posture and gaze. Three more
 * columns carry what the drawing needs besides: ROOT (position, heading), FADE (level of detail, flags), FACE (blink,
 * speech, gaze).
 *
 * VERTEX: draws have no vertex attributes. gl_VertexID is the index itself: the vertex in its low 16 bits, the person
 * (the row) above them and, in the fading draw, whether it is a thing being put away or taken out: so one draw holds many people with different parts.
 *
 * PAINT: colours per slot, and what is drawn on the surface rather than modelled: faces, cloth, hair, patterns. It
 * works from the rest-pose position, so it sticks to the body and is the same at every level of detail.
 */
export const BONES = 23;
export const POSE_W = BONES * 2 + 3;
/** state texels per person (render.ts writes them) */
export const STATE_W = 8;
/** look texels per person (look.ts writes them) */
export const LOOK_W = 28;
const VERTEX_TEX_W = 1024; // src/npc/people/data.ts

/** uniforms of the pose pass that hold the skeleton */
export function poseBones(m: PeopleMeta) {
  const { head, parent } = m.bones;
  return {
    uParent: { value: parent }, uHead: { value: head.flat() },
    uOff: { value: head.flatMap((h, i) => (parent[i] < 0 ? h : h.map((x, k) => x - head[parent[i]][k]))) },
  };
}

const QUAT = /* glsl */ `
vec4 qmul( vec4 a, vec4 b ) { return vec4( a.w * b.xyz + b.w * a.xyz + cross( a.xyz, b.xyz ), a.w * b.w - dot( a.xyz, b.xyz ) ); }
vec3 qrot( vec4 q, vec3 v ) { return v + 2.0 * cross( q.xyz, cross( q.xyz, v ) + q.w * v ); }
vec4 qaxis( vec3 a, float t ) { return vec4( a * sin( t * 0.5 ), cos( t * 0.5 ) ); }
vec4 qmix( vec4 a, vec4 b, float t ) { return normalize( mix( a, dot( a, b ) < 0.0 ? - b : b, t ) ); }
`;

export const POSE_VERT = /* glsl */ `
void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }
`;

export function poseFrag(m: PeopleMeta): string {
  return /* glsl */ `
precision highp float;
precision highp int;
precision highp isampler2D;
uniform isampler2D tClip;
uniform sampler2D tRoot;
uniform sampler2D tState;
uniform sampler2D tLook;
uniform float uT;
// (uniforms: a constant array looked up by a variable index is slow on D3D11)
uniform int uParent[ ${BONES} ];
uniform vec3 uOff[ ${BONES} ];
uniform vec3 uHead[ ${BONES} ];
${QUAT}
int row;
vec4 S( int i ) { return texelFetch( tState, ivec2( i, row ), 0 ); }
vec4 K( int i ) { return texelFetch( tLook, ivec2( i, row ), 0 ); }
// a track: x first row (+ 0.5: a standing clip), y frames (negative: one shot), z phase at the reference time, w cycles per second
struct Track { int r0; int r1; float f; bool stand; };
Track track( vec4 t, float dt ) {
  Track o;
  float n = abs( t.y ), p = t.z + t.w * dt;
  int base = int( floor( t.x ) );
  if ( t.y > 0.0 ) { float x = fract( p ) * n; float i = min( floor( x ), n - 1.0 ); o.f = x - i; o.r0 = base + int( i ); o.r1 = base + int( mod( i + 1.0, n ) ); }
  else { float x = clamp( p, 0.0, 1.0 ) * ( n - 1.0 ); float i = min( floor( x ), n - 2.0 ); o.f = x - i; o.r0 = base + int( i ); o.r1 = o.r0 + 1; }
  o.stand = fract( t.x ) > 0.25;
  return o;
}
vec4 rotAt( Track t, int bone ) {
  vec4 a = vec4( texelFetch( tClip, ivec2( bone, t.r0 ), 0 ) ), c = vec4( texelFetch( tClip, ivec2( bone, t.r1 ), 0 ) );
  return qmix( a, c, t.f );
}
vec3 posAt( Track t, int k ) {
  return mix( vec3( texelFetch( tClip, ivec2( ${BONES} + k, t.r0 ), 0 ).xyz ), vec3( texelFetch( tClip, ivec2( ${BONES} + k, t.r1 ), 0 ).xyz ), t.f ) * 1e-4;
}
Track A, B, C;
float wB, wC, look0, look1, stepA, stepB;
int mask;
vec4 size, shape, form;
const vec4 REST = vec4( 0.0, 0.0, 0.0, 1.0 );
vec4 local( int n ) {
  vec4 q = rotAt( A, n );
  bool leg = n >= 13 && n <= 20;
  if ( leg && stepA < 1.0 ) q = qmix( REST, q, stepA ); // shorter steps: the legs swing and bend less
  if ( wB > 0.0 ) { vec4 b = rotAt( B, n ); if ( leg && stepB < 1.0 ) b = qmix( REST, b, stepB ); q = qmix( q, b, wB ); }
  if ( wC > 0.0 ) {
    int bit = n >= 5 && n <= 8 ? 1 : n >= 9 && n <= 12 ? 2 : n == 3 || n == 4 ? 4 : n == 1 || n == 2 ? 8 : 0;
    if ( ( mask & bit ) != 0 ) q = qmix( q, rotAt( C, n ), wC );
  }
  // the person: a stoop, arms clear of a broad body, the head turned to what they look at
  if ( n == 2 ) q = qmul( qmul( qaxis( vec3( 0, 1, 0 ), look0 * 0.22 ), qaxis( vec3( 1, 0, 0 ), form.z ) ), q );
  else if ( n == 3 ) q = qmul( qmul( qaxis( vec3( 0, 1, 0 ), look0 * 0.30 ), qaxis( vec3( 1, 0, 0 ), look1 * 0.4 - form.z * 0.3 ) ), q );
  else if ( n == 4 ) q = qmul( qmul( qaxis( vec3( 0, 1, 0 ), look0 * 0.48 ), qaxis( vec3( 1, 0, 0 ), look1 * 0.6 - form.z * 0.6 ) ), q );
  else if ( n == 5 ) q = qmul( qaxis( vec3( 0, 0, 1 ), form.w ), q );
  else if ( n == 9 ) q = qmul( qaxis( vec3( 0, 0, 1 ), - form.w ), q );
  return q;
}
vec3 offset( int n ) {
  vec3 o = uOff[ n ];
  if ( n == 5 || n == 9 ) o.x += ( n == 5 ? 1.0 : - 1.0 ) * ( - 0.013 * shape.x + 0.016 * shape.y );
  else if ( n == 6 || n == 7 || n == 10 || n == 11 ) o.y *= size.z;
  else if ( n == 14 || n == 15 || n == 18 || n == 19 ) o.y *= size.y;
  return o;
}
void main() {
  row = int( gl_FragCoord.y );
  int col = int( gl_FragCoord.x );
  vec4 root = texelFetch( tRoot, ivec2( row & 31, row >> 5 ), 0 );
  if ( col == ${BONES * 2} ) { gl_FragColor = root; return; }
  vec4 s0 = S( 0 ), s4 = S( 4 ), s6 = S( 6 ), s7 = S( 7 );
  int flags = int( s4.w );
  if ( col == ${BONES * 2 + 1} ) { gl_FragColor = vec4( mix( s6.x, s6.y, clamp( ( uT - s6.z ) * s6.w, 0.0, 1.0 ) ), float( flags ), clamp( ( uT - s0.x ) * s0.y, 0.0, 1.0 ), 1.0 ); return; }
  float seed = fract( float( row ) * 0.61803 );
  if ( col == ${BONES * 2 + 2} ) {
    // blinks every 2.5 - 5 s, now and then a double one; the mouth moves while talking
    float per = 2.5 + 2.5 * seed, bt = uT / per + seed * 9.0, k = floor( bt );
    float each = ( bt - k ) * per;
    float blink = max( 1.0 - abs( each - 0.09 ) / 0.09, fract( k * 0.37 ) > 0.75 ? 1.0 - abs( each - 0.36 ) / 0.09 : 0.0 );
    float speech = ( flags & 64 ) != 0 ? clamp( sin( uT * 0.9 + seed * 40.0 ) + 0.5, 0.0, 1.0 ) * ( 0.5 + 0.5 * sin( uT * 17.0 + seed * 9.0 ) ) * ( 0.6 + 0.4 * sin( uT * 7.3 ) ) : 0.0;
    gl_FragColor = vec4( clamp( blink * 1.4, 0.0, 1.0 ), speech, s7.x, s7.y );
    return;
  }
  float dt = uT - s4.x;
  A = track( S( 1 ), dt );
  B = track( S( 2 ), dt );
  C = track( S( 3 ), dt );
  vec4 s5 = S( 5 );
  wB = 1.0 - smoothstep( 0.0, 1.0, ( uT - s4.y ) * s4.z );
  wC = mix( s5.x, s5.y, smoothstep( 0.0, 1.0, ( uT - s5.z ) * s5.w ) );
  mask = flags & 15;
  shape = K( 20 ); size = K( 21 ); form = K( 22 );
  look0 = s7.x; look1 = s7.y;
  // the stride's share taken away (motion.ts strideFor), of the playing clip and, whole hundredths above 1, of the one before
  stepB = 1.0 - floor( s7.z ) * 0.01; stepA = 1.0 - fract( s7.z );
  int bone = col >> 1;
  vec4 q = vec4( 0.0, 0.0, 0.0, 1.0 );
  vec3 p = vec3( 0.0 );
  int top = bone;
  // (one local() in a loop of no fixed length: D3D's compiler unrolls a fixed one, and takes seconds over ten copies)
  for ( int n = bone; n >= 0; n = uParent[ n ] ) {
    vec4 l = local( n );
    p = qrot( l, p ) + offset( n );
    q = qmul( l, q );
    top = n;
  }
  // the root of the chain: the hips (or a prop on its own)
  int which = top >= 21 ? top - 20 : 0;
  vec3 a = posAt( A, which ), c = wB > 0.0 ? posAt( B, which ) : a;
  if ( which == 0 ) { a.yz *= stepA; if ( wB > 0.0 ) c.yz *= stepB; else c = a; }
  // standing people keep their soles on the ground whatever the length of their legs; seated ones keep the seat
  float h = which == 0 ? uOff[ 0 ].y : 0.0, s = size.x;
  if ( which == 0 ) {
    float ya = h + a.y, yc = h + c.y; // seated clips change from one rule to the other on the way down
    a.y = mix( ya / s, 0.085 + ( ya - 0.085 ) * size.y, A.stand ? 1.0 : smoothstep( 0.62, 0.86, ya ) ) - h;
    c.y = mix( yc / s, 0.085 + ( yc - 0.085 ) * size.y, B.stand ? 1.0 : smoothstep( 0.62, 0.86, yc ) ) - h;
    a.y += 0.056 * stepA * ( 1.0 - stepA ); c.y += 0.056 * stepB * ( 1.0 - stepB ); // (straighter legs reach lower)
  } else { if ( ! A.stand ) a.y /= s; if ( ! B.stand ) c.y /= s; }
  p += mix( a, c, wB );
  if ( top == 22 && ( flags & 32 ) != 0 ) { q = qaxis( vec3( 1, 0, 0 ), s7.w ); p = vec3( 0.0, ${m.wheel.toFixed(3)}, - 0.02 ); } // the wheelchair's wheels
  if ( ( col & 1 ) == 0 ) { gl_FragColor = q; return; }
  // the bone's own scale and rest position are taken out here once, not in every vertex
  vec3 h0 = uHead[ bone ];
  if ( bone == 5 || bone == 6 || bone == 9 || bone == 10 ) h0.y *= size.z;
  else if ( bone == 13 || bone == 14 || bone == 17 || bone == 18 ) h0.y *= size.y;
  else if ( bone == 4 ) h0 *= size.w;
  gl_FragColor = vec4( p - qrot( q, h0 ), 1.0 );
}
`;
}

/** Shared by the scene material and the shadow's depth material. Defines npcVertex(), which gives the world position. */
export function vertexPars(m: PeopleMeta, shadow: boolean): string {
  return /* glsl */ `
precision highp usampler2D;
uniform usampler2D tVerts;
uniform highp sampler2D tPose;
uniform highp sampler2D tLook;
${QUAT}
${shadow ? '' : `
varying vec3 vNpcRest;
varying vec3 vNpcCol;
flat varying vec4 vNpcFace;
flat varying vec3 vNpcId; // row, kind + 32 * slot, dither share (> 0: the pixels under it, < 0: the pixels over it)
`}
vec3 npcNormal;
vec4 npcP( int c, int row ) { return texelFetch( tPose, ivec2( c, row ), 0 ); }
vec3 npcOct( uint a, uint b ) {
  vec2 e = vec2( float( a ), float( b ) ) / 255.0 * 2.0 - 1.0;
  vec3 v = vec3( e, 1.0 - abs( e.x ) - abs( e.y ) );
  if ( v.z < 0.0 ) v.xy = ( 1.0 - abs( v.yx ) ) * vec2( v.x >= 0.0 ? 1.0 : - 1.0, v.y >= 0.0 ? 1.0 : - 1.0 );
  return normalize( v );
}
vec3 npcI8( uint v ) { return vec3( float( int( v << 24 ) >> 24 ), float( int( v << 16 ) >> 24 ), float( int( v << 8 ) >> 24 ) ) * 0.001; }
vec3 npcTurn( float heading, vec3 v ) { // compass heading: 0 looks north (-Z), clockwise; the model faces +Z
  float s = sin( heading ), c = - cos( heading );
  return vec3( c * v.x + s * v.z, v.y, - s * v.x + c * v.z );
}
bool npcVertex( out vec3 world ) {
  int id = gl_VertexID, vi = id & 65535, row = ( id >> 16 ) & 1023, prop = ( id >> 26 ) & 3;
  world = vec3( 0.0 );
  npcNormal = vec3( 0.0, 1.0, 0.0 );
  vec4 root = npcP( ${BONES * 2}, row ), fade = npcP( ${BONES * 2 + 1}, row );
  // people out of the view (or of the shadow map) end here
  vec4 cc = projectionMatrix * viewMatrix * vec4( root.x, root.y + 0.95, root.z, 1.0 );
  float persp = 1.8 * abs( projectionMatrix[ 2 ][ 3 ] );
  if ( abs( cc.x ) > cc.w + persp + 1.8 * abs( projectionMatrix[ 0 ][ 0 ] ) || abs( cc.y ) > cc.w + persp + 1.8 * abs( projectionMatrix[ 1 ][ 1 ] ) ) return false;
  ivec2 at = ivec2( ( vi * 2 ) & ${VERTEX_TEX_W - 1}, ( vi * 2 ) / ${VERTEX_TEX_W} );
  uvec4 a = texelFetch( tVerts, at, 0 );
  ${shadow ? '' : `
  // the two levels of a change share the pixels by a dither: at position l between levels floor(l) and floor(l) + 1
  float l = fade.x, lod = float( ( a.w >> 17 ) & 3u ), part = 0.0;
  if ( lod <= l && l < lod + 1.0 ) part = - ( l - lod ) - 1e-3;
  else if ( lod > l && lod < l + 1.0 ) part = 1.0 - ( lod - l );
  // something put away (1) or taken out (2)
  if ( prop == 1 ) part = - max( fade.z, 0.003 ); else if ( prop == 2 ) part = clamp( fade.z, 0.003, 0.998 );
  if ( part == 0.0 ) return false;
  // whoever is in the middle of a change is in the fading draw: only its shader has a discard, which makes every pixel dear
  bool mid = part < - 2e-3 || ( part > 0.0 && part < 0.999 );
  #ifdef NPC_FADE
  if ( ! mid ) return false;
  #else
  if ( mid ) return false;
  #endif`}
  uvec4 b = texelFetch( tVerts, at + ivec2( 1, 0 ), 0 );
  int slot = int( a.w & 31u ), kind = int( ( a.w >> 13 ) & 15u );
  vec3 p = vec3( float( a.x & 65535u ), float( a.x >> 16 ), float( a.y & 65535u ) ) * ( ${(2 * m.range).toFixed(3)} / 65535.0 ) - vec3( ${m.range.toFixed(3)}, 0.6, ${m.range.toFixed(3)} );
  vec3 n = npcOct( ( a.y >> 16 ) & 255u, a.y >> 24 );
  vec3 rest = p;
  vec4 shape = texelFetch( tLook, ivec2( 20, row ), 0 ), size = texelFetch( tLook, ivec2( 21, row ), 0 );
  bool head = ( ( a.w >> 19 ) & 1u ) == 1u;
  p += npcI8( b.x ) * ( head ? shape.z : shape.x ) + npcI8( b.y ) * ( head ? shape.w : shape.y );
  uvec3 bi = uvec3( a.z & 63u, ( a.z >> 6 ) & 63u, ( a.z >> 12 ) & 63u );
  vec3 w = vec3( float( ( a.z >> 18 ) & 127u ), float( a.z >> 25 ), 0.0 ) / 127.0;
  w.z = max( 0.0, 1.0 - w.x - w.y );
  vec3 pos = vec3( 0.0 ), nn = vec3( 0.0 );
  for ( int i = 0; i < 3; i ++ ) {
    if ( w[ i ] < 0.004 ) continue;
    int bo = int( bi[ i ] );
    vec4 q = npcP( bo * 2, row );
    vec3 v = p;
    if ( bo == 5 || bo == 6 || bo == 9 || bo == 10 ) v.y *= size.z;
    else if ( bo == 13 || bo == 14 || bo == 17 || bo == 18 ) v.y *= size.y;
    else if ( bo == 4 ) v *= size.w;
    pos += w[ i ] * ( qrot( q, v ) + npcP( bo * 2 + 1, row ).xyz );
    nn += w[ i ] * qrot( q, n );
  }
  world = root.xyz + npcTurn( root.w, pos * size.x );
  npcNormal = npcTurn( root.w, normalize( nn ) );
  ${shadow ? '' : `
  float ao = float( ( a.w >> 20 ) & 255u ) / 255.0;
  vec3 base = slot == 0 ? pow( vec3( float( b.z & 255u ), float( ( b.z >> 8 ) & 255u ), float( ( b.z >> 16 ) & 255u ) ) / 255.0, vec3( 2.2 ) )
    : texelFetch( tLook, ivec2( slot, row ), 0 ).rgb * ( float( ( a.w >> 5 ) & 255u ) / 200.0 );
  vNpcCol = base * mix( 0.42, 1.0, ao );
  vNpcRest = rest;
  vNpcId = vec3( float( row ), float( kind + 32 * slot ), part );
  vNpcFace = npcP( ${BONES * 2 + 2}, row );`}
  return true;
}
`;
}

/** replaces <beginnormal_vertex>: everything is computed here, <begin_vertex> takes it over */
export const VERTEX_NORMAL = /* glsl */ `
vec3 npcWorld;
bool npcOn = npcVertex( npcWorld );
vec3 objectNormal = npcNormal;
`;
export const VERTEX_BEGIN = /* glsl */ `vec3 transformed = npcWorld;`;
/** last in main: a vertex of nobody goes to one point outside the clip volume */
export const VERTEX_END = /* glsl */ `if ( ! npcOn ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );`;

export const FRAG_PARS = /* glsl */ `
uniform highp sampler2D tLook;
varying vec3 vNpcRest;
varying vec3 vNpcCol;
flat varying vec4 vNpcFace;
flat varying vec3 vNpcId;
float npcRough = 0.9;
float npcMetal = 0.0;
vec3 npcGlow = vec3( 0.0 );
vec4 npcL( int i ) { return texelFetch( tLook, ivec2( i, int( vNpcId.x + 0.5 ) ), 0 ); }
float npcHash( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
float npcNoise( vec2 p ) {
  vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( npcHash( i ), npcHash( i + vec2( 1, 0 ) ), f.x ), mix( npcHash( i + vec2( 0, 1 ) ), npcHash( i + vec2( 1, 1 ) ), f.x ), f.y );
}
// eyes, brows, lips, stubble, blush on the front of the head; p: the rest position (x to the person's left, y up), w: a pixel (m)
vec3 npcFacePaint( vec3 c, vec3 p, float w ) {
  vec4 f0 = npcL( 23 ), iris = npcL( 24 ), f1 = npcL( 26 );
  vec3 hair = npcL( 2 ).rgb, skin = npcL( 1 ).rgb;
  float front = smoothstep( 0.035, 0.060, p.z );
  if ( front <= 0.0 ) return c;
  float ax = abs( p.x ), sx = p.x < 0.0 ? - 1.0 : 1.0;
  vec2 ch = vec2( ax - 0.045, p.y - 1.632 ) / vec2( 0.017, 0.013 );
  c = mix( c, c * vec3( 1.10, 0.80, 0.78 ), front * 0.55 * f1.x * exp( - dot( ch, ch ) ) );
  c = mix( c, c * vec3( 1.06, 0.84, 0.82 ), front * 0.4 * f1.x * ( 1.0 - smoothstep( 0.006, 0.014, length( vec2( p.x, p.y - 1.619 ) ) ) ) );
  // stubble: chin, jaw and upper lip
  if ( f0.z > 0.0 ) {
    float jaw = smoothstep( 1.612, 1.590, p.y - 0.03 * smoothstep( 0.05, 0.08, ax ) + 0.012 );
    float lip = smoothstep( 0.0090, 0.0060, abs( p.y - 1.6005 ) ) * smoothstep( 0.034, 0.026, ax );
    float mouth = smoothstep( 0.007, 0.0095, length( vec2( ax * 0.38, p.y - 1.5885 ) ) );
    c = mix( c, mix( skin * 0.55, hair, 0.55 ), f0.z * front * max( jaw, lip ) * mouth * ( 0.85 + 0.15 * npcHash( floor( p.xy * 1400.0 ) ) ) );
  }
  // lips; the mouth opens with speech
  float open = vNpcFace.y * 0.0065, smile = f1.y;
  float my = p.y - 1.5885 - smile * 0.0030 * ( ax / 0.02 ) * ( ax / 0.02 ) + 0.0012 * smoothstep( 0.004, 0.0, ax );
  float mw = 0.0225 + 0.003 * smile, e = clamp( 1.0 - ax * ax / ( mw * mw ), 0.0, 1.0 );
  float up = 0.0064 * e * ( 0.84 + 0.16 * smoothstep( 0.0, 0.006, ax ) ), dn = 0.0078 * sqrt( e ) + open;
  float lips = smoothstep( w, - w, my - up ) * smoothstep( w, - w, - my - dn ) * step( 0.001, e );
  c = mix( c, mix( skin * vec3( 0.86, 0.56, 0.54 ), npcL( 25 ).rgb, f0.y ), lips * 0.75 * front );
  float gap = smoothstep( 0.0009 + w * 0.7, 0.0002, my ) * smoothstep( 0.0009 + w * 0.7, 0.0002, - my - open ) * smoothstep( mw, mw - 0.004, ax );
  c = mix( c, vec3( 0.045, 0.014, 0.013 ), gap * 0.8 * front );
  // eyes
  float k = 1.0 / f0.w, ew = w * k;
  vec2 q = vec2( ax - 0.0315, p.y - 1.667 ) * k;
  q.y -= f1.z * q.x; // the slant
  float t = clamp( ( q.x + 0.0150 ) / 0.0300, 0.0, 1.0 ), arch = 4.0 * t * ( 1.0 - t );
  float lidU = 0.0088 * pow( arch + 1e-4, 0.62 ), lidD = - 0.0062 * pow( arch + 1e-4, 0.85 );
  float lid = mix( lidU, lidD + 0.0008, vNpcFace.x );
  float inside = smoothstep( - ew, ew, lid - q.y ) * smoothstep( - ew, ew, q.y - lidD ) * step( 0.02, arch );
  vec2 g = q - vec2( clamp( vNpcFace.z, - 0.8, 0.8 ) * 0.0042 * sx, 0.0008 - clamp( vNpcFace.w, - 0.6, 0.6 ) * 0.004 );
  float r = length( g );
  vec3 eye = vec3( 0.80, 0.78, 0.75 ) * mix( 0.55, 1.0, smoothstep( 0.0, 0.007, lid - q.y ) );
  vec3 ir = iris.rgb * ( 0.7 + 0.6 * smoothstep( 0.0, 0.0058, r ) ) * mix( 1.0, 0.35, smoothstep( 0.0050, 0.0062, r ) );
  eye = mix( eye, ir, smoothstep( 0.0066 + ew, 0.0066 - ew, r ) );
  eye = mix( eye, vec3( 0.006 ), smoothstep( 0.0031 + ew, 0.0031 - ew, r ) );
  eye += vec3( 0.75 ) * smoothstep( 0.0014 + ew, 0.0014 - ew, length( g - vec2( - 0.0022 * sx, 0.0026 ) ) );
  c = mix( c, c * 0.80, front * smoothstep( 0.0105, 0.0, abs( q.y - lidU - 0.004 ) * 2.0 ) * arch * 0.7 );
  c = mix( c, eye, inside * front );
  float lash = smoothstep( 0.0012 + 0.0010 * iris.w + ew, 0.0002, abs( q.y - lid - 0.0006 ) ) * smoothstep( 0.0, 0.12, arch );
  c = mix( c, vec3( 0.018, 0.013, 0.011 ), lash * front * ( 0.75 + 0.25 * iris.w ) );
  c = mix( c, c * 0.55, front * smoothstep( 0.0009 + ew, 0.0001, abs( q.y - lidD ) ) * smoothstep( 0.1, 0.5, arch ) * 0.6 );
  // brows
  float bt = clamp( ( ax - 0.0130 ) / 0.0350, 0.0, 1.0 );
  float by = 1.6855 + 0.0052 * sin( bt * 2.2 ) - 0.0022 * bt + f1.w, bh = f0.x * ( 0.0042 - 0.0026 * bt * bt );
  float brow = smoothstep( bh + w, bh - w, abs( p.y - by ) ) * step( 0.0130, ax ) * step( ax, 0.0480 );
  return mix( c, mix( hair, skin * 0.35, 0.25 ), brow * front * ( 0.78 + 0.22 * npcHash( floor( vec2( ( ax + p.y * 0.8 ) * 900.0, 1.0 ) ) ) ) );
}
void npcPaint( inout vec4 diffuse ) {
  #ifdef NPC_FADE
  { // two levels of detail share the pixels while they change over
    float th = fract( 52.9829189 * fract( dot( floor( gl_FragCoord.xy ), vec2( 0.06711056, 0.00583715 ) ) ) );
    if ( vNpcId.z > 0.0 ? th >= vNpcId.z : th < - vNpcId.z - 1e-3 ) discard;
  }
  #endif
  vec3 c = vNpcCol, p = vNpcRest;
  int id = int( vNpcId.y + 0.5 ), kind = id & 31, slot = id >> 5;
  float w = length( fwidth( p ) ) * 0.6;
  float fine = 1.0 - smoothstep( 0.0015, 0.006, w ); // 1 near, 0 where the weave is under a pixel
  if ( kind == 1 ) { if ( w < 0.03 ) c = npcFacePaint( c, p, w ); npcRough = 0.56; }
  else if ( kind == 2 ) npcRough = 0.6;
  else if ( kind == 3 ) {
    #ifndef NPC_FAR
    if ( w < 0.012 ) { // strands along the fall of the hair
    float a = atan( p.x, p.z - 0.01 );
    float s = npcNoise( vec2( a * 34.0 + p.x * 60.0, p.y * 9.0 ) ) * 0.6 + npcNoise( vec2( a * 90.0 + p.x * 160.0, p.y * 16.0 ) ) * 0.4;
    c *= mix( 1.0, 0.62 + 0.76 * s, 0.55 + 0.45 * fine );
    }
    #endif
    npcRough = 0.52;
  } else if ( kind == 4 ) { npcRough = 0.35; npcMetal = 0.55; }
  else if ( kind == 6 ) npcRough = 0.08;
  else if ( kind == 7 ) { npcRough = 0.25; npcGlow = c * 0.45; c *= 0.25; }
  else if ( kind == 11 ) npcRough = 0.48;
  else if ( kind == 10 ) npcRough = 0.46;
  if ( slot == 3 ) {
    vec4 pat = npcL( 22 );
    int ty = int( pat.x + 0.5 );
    if ( ty > 0 ) {
      vec3 c2 = npcL( 27 ).rgb;
      float s = pat.y, k = 0.0;
      if ( ty == 1 ) k = smoothstep( - w, w, abs( fract( p.y / s ) - 0.5 ) * s - s * 0.27 );      // stripes
      else if ( ty == 2 ) {                                                                       // checks
        vec2 g = abs( fract( vec2( p.y, p.x + p.z ) / s ) - 0.5 ) * s;
        k = 0.42 * smoothstep( - w, w, g.x - s * 0.30 ) + 0.42 * smoothstep( - w, w, g.y - s * 0.30 );
        k += 0.3 * smoothstep( w + 0.0015, 0.0, min( g.x, g.y ) );
      } else k = 0.55 * step( 0.55, npcHash( floor( vec2( p.x + p.z, p.y ) * 420.0 ) ) ) * fine;  // heather
      c = mix( c, c2 * min( 1.2, dot( vNpcCol, vec3( 1.0 ) ) / max( 0.02, dot( npcL( 3 ).rgb, vec3( 1.0 ) ) ) ), clamp( k, 0.0, 1.0 ) );
    }
  }
  #ifndef NPC_FAR
  if ( kind == 8 ) {
    float wear = npcNoise( p.xy * 9.0 ) * 0.5 + 0.5 * smoothstep( 0.0, 0.07, p.z ) * smoothstep( 0.45, 0.62, p.y );
    c = mix( c, c * 1.45 + 0.012, 0.40 * wear );
    c *= 1.0 + 0.16 * fine * ( npcHash( floor( vec2( p.x + p.z + p.y, p.y ) * 700.0 ) ) - 0.5 );
  } else if ( kind == 9 ) c *= 1.0 + fine * 0.12 * sin( atan( p.x, p.z ) * 240.0 ) * ( 0.5 + 0.5 * sin( p.y * 1300.0 ) );
  if ( w < 0.02 && ( kind == 0 || ( kind >= 8 && kind <= 10 ) ) ) {
    // folds: faint broad light and dark, stronger at the elbows of sleeves and the knees and ankles of trousers
    float e = ( p.y - 1.13 ) / 0.07, n = ( p.y - 0.50 ) / 0.07, f = ( p.y - 0.14 ) / 0.05;
    float bend = slot == 5 && kind != 3 ? exp( - n * n ) + 0.5 * exp( - f * f ) : smoothstep( 0.185, 0.205, abs( p.x ) ) * exp( - e * e );
    c *= 1.0 + ( npcNoise( vec2( ( p.x - p.z ) * 15.0, p.y * 26.0 + p.z * 12.0 ) ) - 0.5 ) * ( 0.09 + 0.24 * bend );
  }
  #else
  if ( kind == 8 ) c *= 1.08; // the worn denim's mean
  #endif
  diffuse.rgb = c;
}
`;
export const FRAG_COLOR = /* glsl */ `npcPaint( diffuseColor );`;
export const FRAG_ROUGH = /* glsl */ `float roughnessFactor = npcRough;`;
export const FRAG_METAL = /* glsl */ `float metalnessFactor = npcMetal;`;
export const FRAG_GLOW = /* glsl */ `totalEmissiveRadiance = npcGlow;`;
/** three's five shadow samples (each of them four filtered texels) reduced to one, for people some way off */
export const oneShadowSample = (chunk: string) => chunk.replace(/shadow = \(\s*texture\([\s\S]*?\) \* 0\.2;/, 'shadow = texture( shadowMap, shadowCoord.xyz );');
