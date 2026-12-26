import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import type { SceneColour } from './deviceFit';
import { GradeShader } from './grade';

/**
 * Building blocks of the lean post chain (src/render/leanChain.ts), all RawShaderMaterials, so one program serves the
 * canvas and off-screen targets alike: half-size ambient occlusion, bloom from quarter size, and the display transform.
 */

export type Uniforms = Record<string, THREE.IUniform>;

const VERT = /* glsl */ `precision highp float;
in vec3 position;
void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;

export const HEAD = /* glsl */ `precision highp float;
precision highp sampler2D;
`;


export const pass = (name: string, fragmentShader: string, uniforms: Uniforms) => new THREE.RawShaderMaterial({
  name, uniforms, vertexShader: VERT, fragmentShader, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, blending: THREE.NoBlending,
});
export const vec2 = () => ({ value: new THREE.Vector2() });
export const target = (name: string, o: THREE.RenderTargetOptions) => {
  const t = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false, generateMipmaps: false, ...o });
  t.texture.name = name;
  return t;
};
/** R11F_G11F_B10F: half the size of RGBA16F, no alpha, no negatives; useSceneColour() puts in what the device can draw to */
export const HDR: { type: THREE.TextureDataType; format: THREE.PixelFormat } = { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat };
/** Before the first chain is built (src/render/pipeline.ts). */
export function useSceneColour(c: SceneColour) {
  HDR.type = c === 'r11g11b10' ? THREE.UnsignedInt101111Type : c === 'rgba16f' ? THREE.HalfFloatType : THREE.UnsignedByteType;
  HDR.format = c === 'r11g11b10' ? THREE.RGBFormat : THREE.RGBAFormat;
}

/** draws full-screen passes; the caller has autoClear off (every pass covers its target) */
export class Quad {
  private readonly q = new FullScreenQuad();
  draw(r: THREE.WebGLRenderer, m: THREE.Material, to: THREE.WebGLRenderTarget | null) {
    r.setRenderTarget(to);
    this.q.material = m;
    this.q.render(r);
  }
}

/** a NaN or an infinity turns black instead of reaching bloom or the screen */
export const SANE = /* glsl */ `
vec3 sane( vec3 c ) { return all( lessThan( abs( c ), vec3( 1e30 ) ) ) ? c : vec3( 0.0 ); }`;

/** three's ACESFilmicToneMapping (c already holds the exposure) and the sRGB transfer; then the display grade */
export const DISPLAY = /* glsl */ `
uniform float uOutput, uGrade, uContrast, uSaturation, uVignette, uLift, uTime;
uniform vec3 uShadowTint, uHighlightTint;
vec3 toneMap( vec3 c ) {
  c *= 1.0 / 0.6;
  c = mat3( 0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777 ) * c;
  c = ( c * ( c + 0.0245786 ) - 0.000090537 ) / ( c * ( 0.983729 * c + 0.4329510 ) + 0.238081 );
  c = mat3( 1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602 ) * c;
  c = clamp( c, 0.0, 1.0 );
  return mix( pow( c, vec3( 0.41666 ) ) * 1.055 - 0.055, c * 12.92, vec3( lessThanEqual( c, vec3( 0.0031308 ) ) ) );
}
float h12( vec2 p ) { vec3 p3 = fract( vec3( p.xyx ) * 0.1031 ); p3 += dot( p3, p3.yzx + 33.33 ); return fract( ( p3.x + p3.y ) * p3.z ); }
vec3 display( vec3 c, vec2 uv, float exposure ) {
  c = uOutput > 0.5 ? toneMap( c * exposure ) : clamp( c, 0.0, 1.0 );
  if ( uGrade > 0.5 ) {
    // the display grade (src/render/grade.ts)
    c = mix( c, c * c * ( 3.0 - 2.0 * c ), uContrast );
    float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
    c = mix( vec3( l ), c, uSaturation );
    c += uShadowTint * ( 1.0 - smoothstep( 0.0, 0.45, l ) ) + uHighlightTint * smoothstep( 0.45, 1.0, l );
    c = c * ( 1.0 - uLift ) + uLift;
    vec2 v = uv - 0.5;
    c *= 1.0 - uVignette * smoothstep( 0.2, 0.85, dot( v, v ) * 2.0 );
    c += ( h12( gl_FragCoord.xy + fract( uTime ) * 61.0 ) - 0.5 ) / 255.0;
  }
  return c;
}`;
/** the uniforms of DISPLAY: the grade's own (src/render/grade.ts) and the two switches */
export const displayUniforms = (): Uniforms => {
  const g = THREE.UniformsUtils.clone(GradeShader.uniforms) as Uniforms;
  delete g.tDiffuse;
  return { ...g, uOutput: { value: 1 }, uGrade: { value: 1 } };
};

// ---------------------------------------------------------------- ambient occlusion

/** linear view depth (m) of half the texels; the sky is 1e5 */
const DEPTH_FRAG = /* glsl */ `${HEAD}
uniform sampler2D tDepth;
uniform vec2 uNF;
out float o;
void main() {
  float d = texelFetch( tDepth, ivec2( gl_FragCoord.xy ) * 2, 0 ).x;
  o = d >= 1.0 ? 1e5 : uNF.x * uNF.y / ( uNF.y - d * ( uNF.y - uNF.x ) );
}`;

const AO_FRAG = /* glsl */ `${HEAD}
uniform sampler2D tZ;
uniform vec2 uSize;
/** view-space ray = ndc * xy + zw */
uniform vec4 uRay;
out vec2 o;
const float PI = 3.14159265;
const float RADIUS = 2.5, THICKNESS = 2.0;
float zAt( ivec2 p ) { return texelFetch( tZ, clamp( p, ivec2( 0 ), ivec2( uSize ) - 1 ), 0 ).x; }
vec3 posAt( vec2 p, float z ) { return vec3( ( ( p + 0.5 ) / uSize * 2.0 - 1.0 ) * uRay.xy + uRay.zw, -1.0 ) * z; }
void main() {
  ivec2 ip = ivec2( gl_FragCoord.xy );
  vec2 p = vec2( ip );
  float z = zAt( ip );
  // px per metre at this depth
  float ppm = 0.5 * uSize.y / ( uRay.y * z );
  float fade = smoothstep( 0.6, 1.4, RADIUS * ppm );
  if ( fade <= 0.0 ) { o = vec2( 1.0, min( z, 6e4 ) ); return; }
  vec3 P = posAt( p, z );
  float zl = zAt( ip - ivec2( 1, 0 ) ), zr = zAt( ip + ivec2( 1, 0 ) ), zb = zAt( ip - ivec2( 0, 1 ) ), zt = zAt( ip + ivec2( 0, 1 ) );
  // reciprocal depth is linear across a plane: pick the side that continues this surface
  float iz = 1.0 / z;
  float zl2 = zAt( ip - ivec2( 2, 0 ) ), zr2 = zAt( ip + ivec2( 2, 0 ) ), zb2 = zAt( ip - ivec2( 0, 2 ) ), zt2 = zAt( ip + ivec2( 0, 2 ) );
  vec3 dx = abs( 2.0 / zl - 1.0 / zl2 - iz ) < abs( 2.0 / zr - 1.0 / zr2 - iz ) ? P - posAt( p - vec2( 1, 0 ), zl ) : posAt( p + vec2( 1, 0 ), zr ) - P;
  vec3 dy = abs( 2.0 / zb - 1.0 / zb2 - iz ) < abs( 2.0 / zt - 1.0 / zt2 - iz ) ? P - posAt( p - vec2( 0, 1 ), zb ) : posAt( p + vec2( 0, 1 ), zt ) - P;
  vec3 N = normalize( cross( dx, dy ) );
  vec3 V = normalize( -P );
  // 4 x 4 pattern: 16 rotations, and a step offset that decorrelates from them
  ivec2 q = ip & 3;
  float k = float( ( ( q.x ^ q.y ) << 2 | q.y ) & 15 ), j = float( ( q.x * 5 + q.y * 10 + ( q.x ^ q.y ) * 3 ) & 15 );
  float ang0 = ( k + 0.5 ) / 16.0 * PI * 0.5, off = ( j + 0.5 ) / 16.0;
  // (the cap is only for what fills the screen: at 72 px walls a few metres away lost most of their shade)
  float reach = min( RADIUS, 300.0 / ppm );
  float ao = 0.0;
  for ( int i = 0; i < 2; i++ ) {
    float a = ang0 + float( i ) * PI * 0.5;
    vec3 dir = vec3( cos( a ), sin( a ), 0.0 );
    vec3 sb = normalize( cross( dir, V ) );
    vec3 st = cross( sb, V );
    vec3 ns = normalize( N - sb * dot( N, sb ) );
    vec3 tn = cross( ns, sb );
    vec2 ch = vec2( dot( V, tn ), dot( V, -tn ) );
    for ( int s = 0; s < 3; s++ ) {
      float t = pow( ( float( s ) + 0.55 + 0.45 * off ) / 3.0, 1.6 ) * reach;
      float w = 2.0 / float( s + 2 );
      vec3 A = P + dir * t, B = P - dir * t;
      vec2 pa = ( ( A.xy / -A.z - uRay.zw ) / uRay.xy * 0.5 + 0.5 ) * uSize;
      vec2 pb = ( ( B.xy / -B.z - uRay.zw ) / uRay.xy * 0.5 + 0.5 ) * uSize;
      ivec2 ia = ivec2( pa ), ib = ivec2( pb );
      vec3 da = posAt( vec2( ia ), zAt( ia ) ) - P, db = posAt( vec2( ib ), zAt( ib ) ) - P;
      if ( abs( da.z ) < THICKNESS && ia != ip ) ch.x += max( 0.0, ( dot( V, normalize( da ) ) - ch.x ) * w );
      if ( abs( db.z ) < THICKNESS && ib != ip ) ch.y += max( 0.0, ( dot( V, normalize( db ) ) - ch.y ) * w );
    }
    ch = clamp( ch, -1.0, 1.0 );
    vec2 sh = sqrt( 1.0 - ch * ch );
    float nxb = 0.5 * ( acos( ch.y ) - acos( ch.x ) + sh.x * ch.x - sh.y * ch.y );
    float nyb = 0.5 * ( 2.0 - ch.x * ch.x - ch.y * ch.y );
    ao += dot( ns, st ) * nxb + dot( ns, V ) * nyb;
  }
  ao = pow( clamp( ao * 0.5, 0.0, 1.0 ), 1.1 );
  if ( !( ao >= 0.0 ) ) ao = 1.0;
  o = vec2( mix( 1.0, ao, fade ), min( z, 6e4 ) );
}`;

const AO_BLUR_FRAG = /* glsl */ `${HEAD}
uniform sampler2D tAO;
uniform vec2 uSize;
out vec2 o;
void main() {
  ivec2 ip = ivec2( gl_FragCoord.xy ), hi = ivec2( uSize ) - 1;
  float z = texelFetch( tAO, ip, 0 ).y, k = 12.0 / z, s = 0.0, w = 0.0;
  for ( int y = -2; y < 2; y++ ) for ( int x = -2; x < 2; x++ ) {
    vec2 t = texelFetch( tAO, clamp( ip + ivec2( x, y ), ivec2( 0 ), hi ), 0 ).xy;
    float a = max( 0.02, 1.0 - abs( t.y - z ) * k );
    s += t.x * a; w += a;
  }
  o = vec2( s / w, z );
}`;

/** AO at a scene pixel `sp` (scene px, as drawn), upsampled from the half-size map by depth */
export const AO_AT = /* glsl */ `
uniform sampler2D tAO;
uniform vec2 uAOSize, uNF;
uniform float uAO;
float aoAt( vec2 sp, float d ) {
  if ( uAO <= 0.0 || d >= 1.0 ) return 1.0;
  float z = uNF.x * uNF.y / ( uNF.y - d * ( uNF.y - uNF.x ) ), k = 12.0 / z;
  // the blurred texel p is centred on scene px 2p - 0.5
  vec2 h = ( sp + 0.5 ) * 0.5, hb = floor( h ), hf = h - hb;
  ivec2 ih = ivec2( hb ), ha = ivec2( uAOSize ) - 1;
  vec2 a = texelFetch( tAO, clamp( ih, ivec2( 0 ), ha ), 0 ).xy, b = texelFetch( tAO, clamp( ih + ivec2( 1, 0 ), ivec2( 0 ), ha ), 0 ).xy;
  vec2 e = texelFetch( tAO, clamp( ih + ivec2( 0, 1 ), ivec2( 0 ), ha ), 0 ).xy, g = texelFetch( tAO, clamp( ih + 1, ivec2( 0 ), ha ), 0 ).xy;
  vec4 w = vec4( ( 1.0 - hf.x ) * ( 1.0 - hf.y ), hf.x * ( 1.0 - hf.y ), ( 1.0 - hf.x ) * hf.y, hf.x * hf.y );
  w *= max( vec4( 0.004 ), 1.0 - abs( vec4( a.y, b.y, e.y, g.y ) - z ) * k );
  return mix( 1.0, dot( w, vec4( a.x, b.x, e.x, g.x ) ) / dot( w, vec4( 1.0 ) ), uAO );
}`;

/**
 * Half-size GTAO: linear depth → 2 slices × 3 steps of the integral ultra's GTAOPass uses (same radius, thickness and
 * curve) on a 4 × 4 rotation pattern → a depth-aware 4 × 4 box, which removes the pattern exactly.
 */
export class HalfAO {
  /** AO_AT's uniforms */
  readonly uniforms: Uniforms;
  readonly targets: THREE.WebGLRenderTarget[];
  private readonly depth: THREE.RawShaderMaterial;
  private readonly ao: THREE.RawShaderMaterial;
  private readonly blur: THREE.RawShaderMaterial;

  constructor(depth: THREE.Texture) {
    const near = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter } as const, nf = vec2(), size = vec2();
    const z = target('cm.ao.z', { ...near, type: THREE.FloatType, format: THREE.RedFormat });
    const [a, b] = [0, 1].map((i) => target(`cm.ao${i}`, { ...near, type: THREE.HalfFloatType, format: THREE.RGFormat }));
    this.targets = [z, a, b];
    this.depth = pass('cmAODepth', DEPTH_FRAG, { tDepth: { value: depth }, uNF: nf });
    this.ao = pass('cmAO', AO_FRAG, { tZ: { value: z.texture }, uSize: size, uRay: { value: new THREE.Vector4() } });
    this.blur = pass('cmAOBlur', AO_BLUR_FRAG, { tAO: { value: a.texture }, uSize: size });
    this.uniforms = { tAO: { value: b.texture }, uAOSize: size, uNF: nf, uAO: { value: 0 } };
  }

  setSize(w: number, h: number) { for (const t of this.targets) t.setSize(Math.ceil(w / 2), Math.ceil(h / 2)); }

  /** AO of the scene drawn at rw × rh with the projection offset by `jx`, `jy` scene px; `amount` 0..1 of its strength, 0: AO_AT answers 1 */
  render(r: THREE.WebGLRenderer, q: Quad, cam: THREE.PerspectiveCamera, rw: number, rh: number, amount: number, jx = 0, jy = 0) {
    this.uniforms.uAO.value = 0.8 * amount;
    (this.uniforms.uNF.value as THREE.Vector2).set(cam.near, cam.far);
    if (amount <= 0) return;
    const aw = Math.ceil(rw / 2), ah = Math.ceil(rh / 2), P = cam.projectionMatrix.elements;
    for (const t of this.targets) t.viewport.set(0, 0, aw, ah);
    (this.uniforms.uAOSize.value as THREE.Vector2).set(aw, ah);
    // AO texel p is scene texel 2p: scale and offset of its view ray
    const sx = (2 * aw) / rw, sy = (2 * ah) / rh;
    const ox = sx - 1 + (2 * jx - 1) / rw, oy = sy - 1 + (2 * jy - 1) / rh;
    (this.ao.uniforms.uRay.value as THREE.Vector4).set(sx / P[0], sy / P[5], (ox + P[8]) / P[0], (oy + P[9]) / P[5]);
    q.draw(r, this.depth, this.targets[0]);
    q.draw(r, this.ao, this.targets[1]);
    q.draw(r, this.blur, this.targets[2]);
  }
}

// ---------------------------------------------------------------- bloom

/** the pipeline's soft-knee high pass, four bilinear taps over the 4 × 4 px of a quarter-size texel */
const brightFrag = (decode: string) => /* glsl */ `${HEAD}
uniform sampler2D tSrc, tDepth;
/** uIn: the drawn part of tDepth (px); uUv: the drawn part of tSrc */
uniform vec2 uSize, uIn, uUv;
uniform float uThreshold;
out vec4 o;
${decode}
vec3 bright( vec2 uv ) {
  vec3 c = decode( textureLod( tSrc, uv * uUv, 0.0 ).rgb );
  float v = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), k = max( v - uThreshold, 0.0 ) / max( v, 1e-4 );
  return c * k * min( 1.0, 6.0 / max( v * k, 1e-4 ) );
}
void main() {
  vec2 uv = gl_FragCoord.xy / uSize, e = 0.25 / uSize;
  vec3 c = 0.25 * ( bright( uv + e ) + bright( uv - e ) + bright( uv + vec2( e.x, -e.y ) ) + bright( uv + vec2( -e.x, e.y ) ) );
  // the HDR sky is damped so a bright sky never washes over the city
  if ( texelFetch( tDepth, ivec2( uv * uIn ), 0 ).x >= 0.99999 ) c *= 0.1;
  o = vec4( c, 1.0 );
}`;

const blurFrag = (radius: number) => {
  const sigma = radius / 3, co: number[] = [];
  for (let i = 0; i < radius; i++) co.push((0.39894 * Math.exp((-0.5 * i * i) / (sigma * sigma))) / sigma);
  let taps = `vec3 s = textureLod( tSrc, uv, 0.0 ).rgb * ${co[0].toFixed(6)};`;
  for (let i = 1; i < radius; i += 2) {
    const a = co[i], b = i + 1 < radius ? co[i + 1] : 0, w = a + b, off = (i * a + (i + 1) * b) / w;
    taps += `\n  s += ( textureLod( tSrc, uv + uStep * ${off.toFixed(5)}, 0.0 ).rgb + textureLod( tSrc, uv - uStep * ${off.toFixed(5)}, 0.0 ).rgb ) * ${w.toFixed(6)};`;
  }
  return /* glsl */ `${HEAD}
uniform sampler2D tSrc;
uniform vec2 uSize, uStep;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uSize;
  ${taps}
  o = vec4( s, 1.0 );
}`;
};

const BLOOM_MIX_FRAG = /* glsl */ `${HEAD}
uniform sampler2D t0, t1, t2, t3, t4;
uniform vec2 uSize;
uniform float uF[ 5 ];
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uSize;
  o = vec4( textureLod( t0, uv, 0.0 ).rgb * uF[ 0 ] + textureLod( t1, uv, 0.0 ).rgb * uF[ 1 ] + textureLod( t2, uv, 0.0 ).rgb * uF[ 2 ]
    + textureLod( t3, uv, 0.0 ).rgb * uF[ 3 ] + textureLod( t4, uv, 0.0 ).rgb * uF[ 4 ], 1.0 );
}`;

/** the mip weights the pipeline gives UnrealBloomPass (radius 0) */
const BLOOM_FACTORS = [1.0, 0.7, 0.35, 0.12, 0.04];
/** UnrealBloomPass's blur kernels; level 0 runs at quarter instead of half size with half the kernel (same width on screen) */
const BLOOM_KERNELS = [3, 10, 14, 18, 22];

/** UnrealBloomPass's look from quarter size down; `texture` is the finished bloom, added by the final pass × strength */
export class QuarterBloom {
  strength = 0.35;
  threshold = 6;
  readonly targets: THREE.WebGLRenderTarget[] = [];
  private readonly top = target('cm.bloom', HDR);
  private readonly h: THREE.WebGLRenderTarget[] = [];
  private readonly v: THREE.WebGLRenderTarget[] = [];
  private readonly bright: THREE.RawShaderMaterial;
  private readonly blur: THREE.RawShaderMaterial[];
  private readonly mix: THREE.RawShaderMaterial;

  /** `decode`: GLSL `vec3 decode( vec3 c )` from the source's encoding to scene units, with its uniforms */
  constructor(depth: THREE.Texture, decode: string, uniforms: Uniforms = {}) {
    for (let i = 0; i < 5; i++) {
      this.h.push(target(`cm.bloom.h${i}`, HDR));
      this.v.push(target(`cm.bloom.v${i}`, HDR));
    }
    this.targets.push(this.top, ...this.h, ...this.v);
    this.bright = pass('cmBright', brightFrag(decode), { tSrc: { value: null }, tDepth: { value: depth }, uSize: vec2(), uIn: vec2(), uUv: vec2(), uThreshold: { value: 6 }, ...uniforms });
    this.blur = BLOOM_KERNELS.map((k) => pass('cmBloomBlur', blurFrag(k), { tSrc: { value: null }, uSize: vec2(), uStep: vec2() }));
    const [t0, t1, t2, t3, t4] = this.v.map((t) => ({ value: t.texture }));
    this.mix = pass('cmBloomMix', BLOOM_MIX_FRAG, { t0, t1, t2, t3, t4, uSize: vec2(), uF: { value: BLOOM_FACTORS } });
  }

  get texture() { return this.top.texture; }

  setSize(w: number, h: number) {
    let bw = Math.max(1, Math.round(w / 4)), bh = Math.max(1, Math.round(h / 4));
    this.top.setSize(bw, bh);
    for (let i = 0; i < 5; i++) {
      this.h[i].setSize(bw, bh);
      this.v[i].setSize(bw, bh);
      if (i > 0) { bw = Math.max(1, Math.round(bw / 2)); bh = Math.max(1, Math.round(bh / 2)); }
    }
  }

  /** `src` filled up to (uu, vv) of its size; the depth drawn at rw × rh */
  render(r: THREE.WebGLRenderer, q: Quad, src: THREE.Texture, uu: number, vv: number, rw: number, rh: number) {
    const b = this.bright.uniforms, top = this.top;
    b.tSrc.value = src;
    b.uThreshold.value = this.threshold;
    (b.uSize.value as THREE.Vector2).set(top.width, top.height);
    (b.uIn.value as THREE.Vector2).set(rw, rh);
    (b.uUv.value as THREE.Vector2).set(uu, vv);
    q.draw(r, this.bright, top);
    let from = top;
    for (let i = 0; i < 5; i++) {
      const u = this.blur[i].uniforms, h = this.h[i], v = this.v[i];
      (u.uSize.value as THREE.Vector2).set(v.width, v.height);
      u.tSrc.value = from.texture;
      (u.uStep.value as THREE.Vector2).set(1 / v.width, 0);
      q.draw(r, this.blur[i], h);
      u.tSrc.value = h.texture;
      (u.uStep.value as THREE.Vector2).set(0, 1 / v.height);
      q.draw(r, this.blur[i], v);
      from = v;
    }
    (this.mix.uniforms.uSize.value as THREE.Vector2).set(top.width, top.height);
    q.draw(r, this.mix, top);
  }
}
