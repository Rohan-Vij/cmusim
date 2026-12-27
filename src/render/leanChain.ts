import * as THREE from 'three';
import type { FXAAPass } from 'three/examples/jsm/postprocessing/FXAAPass.js';
import type { SMAAPass } from 'three/examples/jsm/postprocessing/SMAAPass.js';
import { AO_AT, DISPLAY, displayUniforms, HalfAO, HDR, HEAD, pass, Quad, QuarterBloom, SANE, target, type Uniforms, vec2 } from './postPasses';

/**
 * The post chain of low, medium and high (QualitySettings.lean). The look of the classic EffectComposer chain
 * (GTAO → bloom → OutputPass → grade → SMAA / FXAA) in far fewer full-screen passes and smaller formats:
 *
 *   scene (R11F_G11F_B10F + depth) → half-size AO → bloom from quarter size
 *         → one full-screen pass: AO, bloom, ACES, sRGB, grade, dither → RGBA8
 *         → SMAA (weights only where there is an edge) or FXAA → canvas
 */
const COMPOSE_FRAG = /* glsl */ `${HEAD}
uniform sampler2D tColor, tDepth, tBloom;
uniform vec2 uOut;
uniform float uBloom, uExposure;
out vec4 o;
${SANE}
${AO_AT}
${DISPLAY}
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy );
  vec2 uv = gl_FragCoord.xy / uOut;
  vec3 c = sane( texelFetch( tColor, p, 0 ).rgb );
  if ( uAO > 0.0 ) c *= aoAt( gl_FragCoord.xy, texelFetch( tDepth, p, 0 ).x );
  if ( uBloom > 0.0 ) c += textureLod( tBloom, uv, 0.0 ).rgb * uBloom;
  o = vec4( display( c, uv, uExposure ), 1.0 );
}`;

type AAPass = SMAAPass | FXAAPass;
/** what the pipeline needs of three's AA passes to draw them straight to a target */
type AAInternals = { _edgesRT?: THREE.WebGLRenderTarget; _weightsRT?: THREE.WebGLRenderTarget; _materialBlend?: THREE.ShaderMaterial; material?: THREE.ShaderMaterial };

/** what maskSmaa() needs of it besides */
interface SMAAInternals {
  _edgesRT: THREE.WebGLRenderTarget; _weightsRT: THREE.WebGLRenderTarget;
  _materialEdges: THREE.ShaderMaterial; _materialWeights: THREE.ShaderMaterial; _materialBlend: THREE.ShaderMaterial;
  _uniformsEdges: { tDiffuse: THREE.IUniform }; _uniformsBlend: { tColor: THREE.IUniform };
  _fsQuad: { material: THREE.Material; render(r: THREE.WebGLRenderer): void };
}
const clearWas = new THREE.Color();

/**
 * SMAA's second pass (the blending weights) is the dear one, and only the pixels on an edge need it, about one in ten.
 * The edge pass, which discards the others, marks them in a depth buffer that both passes share; the weights are drawn
 * behind that mark, so the depth test drops all pixels without one before their shader runs. Same result.
 */
function maskSmaa(aa: SMAAPass) {
  const a = aa as unknown as SMAAInternals, depth = new THREE.DepthTexture(1, 1);
  for (const t of [a._edgesRT, a._weightsRT]) { t.depthBuffer = true; t.depthTexture = depth; }
  Object.assign(a._materialEdges, { depthTest: true, depthWrite: true, depthFunc: THREE.AlwaysDepth });
  Object.assign(a._materialWeights, { depthTest: true, depthWrite: false, depthFunc: THREE.GreaterDepth, polygonOffset: true, polygonOffsetFactor: 0, polygonOffsetUnits: 4096 });
  aa.render = (r, writeBuffer, readBuffer) => {
    const draw = (m: THREE.Material, to: THREE.WebGLRenderTarget | null) => { a._fsQuad.material = m; r.setRenderTarget(to); a._fsQuad.render(r); };
    const alpha = r.getClearAlpha();
    r.getClearColor(clearWas);
    r.setClearColor(0x000000, 0); // no edge, no weight
    r.setRenderTarget(a._edgesRT);
    r.clear(true, true, false);
    a._uniformsEdges.tDiffuse.value = readBuffer.texture;
    draw(a._materialEdges, a._edgesRT);
    r.setRenderTarget(a._weightsRT);
    r.clear(true, false, false);
    draw(a._materialWeights, a._weightsRT);
    r.setClearColor(clearWas, alpha);
    a._uniformsBlend.tColor.value = readBuffer.texture;
    draw(a._materialBlend, aa.renderToScreen ? null : writeBuffer);
  };
}

/**
 * Specks. A sunlit ledge, sill or mullion thinner than a pixel shows only where a pixel centre happens to hit it: far
 * facades break up into scattered dots that jump as the camera moves, and SMAA, which looks for lines, leaves them alone.
 * SMAA's last pass takes them out: a far pixel brighter (or darker) than all but one of its eight neighbours is drawn
 * towards their average until it is level with the second one. A line has two such neighbours along itself, so lane lines,
 * wires and edges stay as they are. It runs where SMAA blends anyway (about one pixel in ten).
 */
function despeckle(aa: SMAAPass, depth: THREE.DepthTexture, near: THREE.IUniform, amount: THREE.IUniform) {
  const a = aa as unknown as SMAAInternals, m = a._materialBlend, main = 'return mixed;';
  if (!m.fragmentShader.includes(main)) { console.warn('[pipeline] three changed its SMAA shader: far specks stay'); return; }
  Object.assign(m.uniforms, { tDepth: { value: depth }, uNF: near, uSpeck: amount });
  m.fragmentShader = m.fragmentShader.replace('vec4 SMAANeighborhoodBlendingPS(', /* glsl */ `
    uniform highp sampler2D tDepth;
    uniform vec2 uNF;
    uniform float uSpeck;
    float cmLuma( vec3 c ) { return dot( c, vec3( 0.299, 0.587, 0.114 ) ); }
    float cmViewZ( ivec2 p ) { return uNF.x * uNF.y / ( uNF.y - texelFetch( tDepth, p, 0 ).x * ( uNF.y - uNF.x ) ); }
    vec3 cmDespeckle( vec3 c ) {
      ivec2 p = ivec2( gl_FragCoord.xy );
      // the four neighbours beside it settle nearly every edge pixel: a speck differs from three of them
      vec3 w = texelFetch( tColor, p - ivec2( 1, 0 ), 0 ).rgb, e = texelFetch( tColor, p + ivec2( 1, 0 ), 0 ).rgb;
      vec3 s = texelFetch( tColor, p - ivec2( 0, 1 ), 0 ).rgb, n = texelFetch( tColor, p + ivec2( 0, 1 ), 0 ).rgb;
      vec4 q = vec4( cmLuma( w ), cmLuma( e ), cmLuma( s ), cmLuma( n ) );
      vec2 xa = vec2( min( q.x, q.y ), max( q.x, q.y ) ), ya = vec2( min( q.z, q.w ), max( q.z, q.w ) );
      vec2 hi = vec2( max( xa.y, ya.y ), max( min( xa.y, ya.y ), max( xa.x, ya.x ) ) ); // the two brightest neighbours
      vec2 lo = vec2( min( xa.x, ya.x ), min( max( xa.x, ya.x ), min( xa.y, ya.y ) ) ); // the two darkest
      float l = cmLuma( c );
      if ( l < hi.y + 0.02 && l > lo.y - 0.02 ) return c;
      float far = uSpeck * smoothstep( ${SPECK_FROM[0].toFixed(1)}, ${SPECK_FROM[1].toFixed(1)}, cmViewZ( p ) );
      // (against the sky: a bird, a mast, a wire)
      if ( far <= 0.0 || texelFetch( tDepth, p - ivec2( 1, 0 ), 0 ).x >= 1.0 || texelFetch( tDepth, p + ivec2( 1, 0 ), 0 ).x >= 1.0 ) return c;
      vec3 sum = w + e + s + n;
      for ( int i = 0; i < 4; i ++ ) {
        vec3 d = texelFetch( tColor, p + ivec2( ( i & 1 ) * 2 - 1, ( i >> 1 ) * 2 - 1 ), 0 ).rgb;
        float v = cmLuma( d );
        sum += d;
        hi = v > hi.x ? vec2( v, hi.x ) : vec2( hi.x, max( hi.y, v ) );
        lo = v < lo.x ? vec2( v, lo.x ) : vec2( lo.x, min( lo.y, v ) );
      }
      vec3 mean = sum / 8.0;
      float m = cmLuma( mean );
      float k = l > hi.y ? ( l - hi.y ) / max( l - m, 1e-3 ) : l < lo.y ? ( lo.y - l ) / max( m - l, 1e-3 ) : 0.0;
      return mix( c, mean, far * min( k, 1.0 ) );
    }
    vec4 SMAANeighborhoodBlendingPS(`).replace(main, `if ( uSpeck > 0.0 ) mixed.rgb = cmDespeckle( mixed.rgb );
                ${main}`);
}
/** specks are taken out from here on, fully from there on (m) */
const SPECK_FROM = [35, 80];

export class LeanChain {
  w = 1;
  h = 1;
  /** what the scene pass draws into */
  readonly sceneRT: THREE.WebGLRenderTarget;
  readonly bloom: QuarterBloom | null;
  readonly ao: HalfAO | null;
  /** the grade's uniforms (same names as the classic grade pass) */
  readonly grade: { uniforms: Uniforms };
  /** pass switches (pipeline.toggle) */
  on = { gtao: true, bloom: true, output: true, grade: true, aa: true };
  /** AO's share of its strength (0: its passes don't run) */
  aoAmount = 1;
  /** nothing in the scene can bloom now: its passes don't run */
  bloomIdle = false;
  /** how far specks are taken out (0..1; the pipeline: from the air, by day); 0 costs nothing */
  readonly speck: THREE.IUniform<number> = { value: 0 };
  private readonly ldr = target('cm.ldr', {});
  private readonly quad = new Quad();
  private readonly compose: THREE.RawShaderMaterial;

  constructor(s: { ao: boolean; bloom: boolean }, readonly aa: AAPass | null) {
    const depthTexture = new THREE.DepthTexture(1, 1);
    this.sceneRT = target('cm.scene', { ...HDR, depthBuffer: true, depthTexture });
    this.ao = s.ao ? new HalfAO(depthTexture) : null;
    this.bloom = s.bloom ? new QuarterBloom(depthTexture, `${SANE}\nvec3 decode( vec3 c ) { return sane( c ); }`) : null;
    const g = displayUniforms();
    this.grade = { uniforms: g };
    this.compose = pass('cmCompose', COMPOSE_FRAG, {
      ...g, ...(this.ao?.uniforms ?? { tAO: { value: null }, uAOSize: vec2(), uNF: vec2(), uAO: { value: 0 } }),
      tColor: { value: this.sceneRT.texture }, tDepth: { value: depthTexture }, tBloom: { value: this.bloom?.texture ?? null },
      uOut: vec2(), uBloom: { value: 0 }, uExposure: { value: 1 },
    });
    if (aa) {
      aa.renderToScreen = true;
      aa.clear = true; // SMAA's edge pass discards: without a clear, old edges stay
      const a = aa as unknown as AAInternals;
      // SMAA's edges and weights are 0..1: 8 bits, as its reference implementation has them
      for (const t of [a._edgesRT, a._weightsRT]) if (t) t.texture.type = THREE.UnsignedByteType;
      for (const m of Object.values(aa)) if ((m as THREE.ShaderMaterial)?.isShaderMaterial) (m as THREE.ShaderMaterial).depthTest = (m as THREE.ShaderMaterial).depthWrite = false;
      if (a._weightsRT) {
        maskSmaa(aa as SMAAPass);
        despeckle(aa as SMAAPass, depthTexture, this.compose.uniforms.uNF, this.speck);
      }
    }
  }

  setSize(w: number, h: number) {
    if (w === this.w && h === this.h) return;
    this.w = w; this.h = h;
    this.sceneRT.setSize(w, h);
    this.ldr.setSize(w, h);
    this.ao?.setSize(w, h);
    this.bloom?.setSize(w, h);
    this.aa?.setSize(w, h);
  }

  targets(): THREE.WebGLRenderTarget[] {
    const a = this.aa as unknown as AAInternals | null;
    return [this.sceneRT, this.ldr, ...(this.ao?.targets ?? []), ...(this.bloom?.targets ?? []), ...[a?._edgesRT, a?._weightsRT].filter((t) => !!t)];
  }

  /** free the GPU targets; the programs stay */
  sleep() { for (const t of this.targets()) t.dispose(); }

  render(r: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.PerspectiveCamera) {
    r.setRenderTarget(this.sceneRT);
    r.render(scene, cam);
    const auto = r.autoClear;
    r.autoClear = false; // every pass covers its target
    try {
      this.post(r, cam, this.aa && this.on.aa ? this.ldr : null);
      if (this.aa && this.on.aa) this.aa.render(r, this.ldr, this.ldr, 0, false);
    } finally {
      r.autoClear = auto;
    }
  }

  private post(r: THREE.WebGLRenderer, cam: THREE.PerspectiveCamera, to: THREE.WebGLRenderTarget | null) {
    const q = this.quad, u = this.compose.uniforms, on = this.on;
    this.ao?.render(r, q, cam, this.w, this.h, on.gtao ? this.aoAmount : 0);
    const bloom = on.bloom && !this.bloomIdle ? this.bloom : null;
    bloom?.render(r, q, this.sceneRT.texture, 1, 1, this.w, this.h);
    (u.uOut.value as THREE.Vector2).set(this.w, this.h);
    (u.uNF.value as THREE.Vector2).set(cam.near, cam.far); // (without AO nobody else sets it)
    u.uBloom.value = bloom?.strength ?? 0;
    u.uExposure.value = r.toneMappingExposure;
    u.uOutput.value = on.output ? 1 : 0;
    u.uGrade.value = on.grade ? 1 : 0;
    q.draw(r, this.compose, to);
  }

  /** compile every pass (the last one as the canvas needs it) without touching the canvas */
  warm(r: THREE.WebGLRenderer, cam: THREE.PerspectiveCamera) {
    const prev = r.getRenderTarget(), auto = r.autoClear, on = this.on, aa = this.aa, amount = this.aoAmount, idle = this.bloomIdle;
    this.aoAmount = 1; this.bloomIdle = false;
    this.on = { gtao: true, bloom: true, output: true, grade: true, aa: true };
    r.autoClear = false;
    try {
      this.post(r, cam, this.ldr);
      if (!aa) return;
      // the off-screen passes run; the one that ends on the canvas is only compiled
      const a = aa as unknown as AAInternals, last = a._materialBlend ?? a.material;
      aa.renderToScreen = false;
      aa.render(r, this.sceneRT, this.ldr, 0, false);
      if (last) {
        const s = new THREE.Scene(), m = new THREE.Mesh(new THREE.PlaneGeometry(), last);
        s.add(m);
        r.setRenderTarget(null);
        r.compile(s, cam);
        m.geometry.dispose();
      }
    } finally {
      if (aa) aa.renderToScreen = true;
      this.on = on;
      this.aoAmount = amount; this.bloomIdle = idle;
      r.autoClear = auto;
      r.setRenderTarget(prev);
    }
  }
}
