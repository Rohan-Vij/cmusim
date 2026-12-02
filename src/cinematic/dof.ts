import * as THREE from 'three';
import { FullScreenQuad, Pass } from 'three/examples/jsm/postprocessing/Pass.js';
import { CopyShader } from 'three/examples/jsm/shaders/CopyShader.js';

/**
 * Depth of field for cinematic mode only: a gather blur (Vogel disc, 48 taps) on the linear HDR image, sized
 * by a circle of confusion from the scene depth the pipeline already resolves for GTAO / bloom
 * (PostChain.sceneRT.depthTexture). It is inserted into the active post chain just before the OutputPass, so
 * it blurs before tone mapping (highlights bloom into soft discs) and never touches the normal game's chain:
 * nothing here runs unless ?cinematic loaded this chunk. At low quality there is no depth texture and the
 * pass stays off.
 *
 * The depth texture belongs to the chain's scene target, which is also one of the two ping-pong buffers, so the
 * blur may not draw into the composer's buffers while it samples that depth (a framebuffer feedback loop: the
 * draw fails and the frame goes black). It draws into its own target, then copies the result back over the read
 * buffer (no depth sampled there), and does not swap.
 *
 * coc(px) = maxBlur · clamp(aperture · |1 − focus / z|, 0, 1): 0 at the focus distance, → aperture · maxBlur
 * far behind it, growing quickly in front of it (near blur).
 */
const DofShader = {
  name: 'CinematicDof',
  uniforms: {
    tDiffuse: { value: null as THREE.Texture | null },
    tDepth: { value: null as THREE.Texture | null },
    cameraNear: { value: 0.1 },
    cameraFar: { value: 4000 },
    focus: { value: 30 },
    aperture: { value: 1 },
    maxBlur: { value: 10 },
    resolution: { value: new THREE.Vector2(1, 1) },
  },
  vertexShader: /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: /* glsl */ `
#include <packing>
uniform sampler2D tDiffuse;
uniform sampler2D tDepth;
uniform float cameraNear;
uniform float cameraFar;
uniform float focus;
uniform float aperture;
uniform float maxBlur;
uniform vec2 resolution;
varying vec2 vUv;
float viewDist(vec2 uv) {
  float d = texture2D(tDepth, uv).x;
  return -perspectiveDepthToViewZ(d, cameraNear, cameraFar);
}
float coc(float z) { return maxBlur * clamp(aperture * abs(1.0 - focus / max(z, 0.01)), 0.0, 1.0); }
void main() {
  vec4 c = texture2D(tDiffuse, vUv);
  float zc = viewDist(vUv);
  float cc = coc(zc);
  if (cc < 0.6) { gl_FragColor = c; return; }
  vec3 acc = c.rgb;
  float wsum = 1.0;
  const int N = 48;
  for (int i = 1; i < N; i++) {
    float r = sqrt(float(i) / float(N)) * cc;
    float a = float(i) * 2.39996323;
    vec2 uv = vUv + vec2(cos(a), sin(a)) * r / resolution;
    float zs = viewDist(uv);
    float cs = coc(zs);
    // scatter-as-gather: a sample counts when its own blur reaches this pixel; a sharper thing behind
    // this pixel can't bleed forward over it
    float reach = zs < zc ? cs : min(cs, cc);
    float w = smoothstep(r - 1.0, r + 1.0, reach);
    acc += texture2D(tDiffuse, uv).rgb * w;
    wsum += w;
  }
  gl_FragColor = vec4(acc / wsum, c.a);
}`,
};

interface ChainLike {
  composer: { passes: unknown[]; insertPass(p: unknown, i: number): void; removePass(p: unknown): void };
  sceneRT: THREE.WebGLRenderTarget;
  output: unknown;
  w: number;
  h: number;
  bloom: { strength: number; threshold: number; radius: number } | null;
  grade: { uniforms: Record<string, { value: unknown }> };
}

/** The pipeline's active post chain (a private field, read duck-typed; null if the pipeline has no chain). */
export function activeChain(pipeline: unknown): ChainLike | null {
  const c = (pipeline as { chain?: ChainLike }).chain;
  return c && c.composer && Array.isArray(c.composer.passes) ? c : null;
}

/** the gather blur into a private target, then a plain copy back into the composer's read buffer */
class GatherPass extends Pass {
  readonly uniforms = THREE.UniformsUtils.clone(DofShader.uniforms);
  readonly material = new THREE.ShaderMaterial({ name: DofShader.name, uniforms: this.uniforms, vertexShader: DofShader.vertexShader, fragmentShader: DofShader.fragmentShader, depthTest: false, depthWrite: false });
  private readonly copyMat = new THREE.ShaderMaterial({ name: 'CinematicDofCopy', uniforms: THREE.UniformsUtils.clone(CopyShader.uniforms), vertexShader: CopyShader.vertexShader, fragmentShader: CopyShader.fragmentShader, depthTest: false, depthWrite: false });
  private readonly quad = new FullScreenQuad(this.material);
  private readonly copy = new FullScreenQuad(this.copyMat);
  private target: THREE.WebGLRenderTarget | null = null;

  constructor() {
    super();
    this.needsSwap = false;
  }

  render(renderer: THREE.WebGLRenderer, _write: THREE.WebGLRenderTarget, read: THREE.WebGLRenderTarget) {
    const w = read.width, h = read.height;
    if (!this.target || this.target.width !== w || this.target.height !== h) {
      this.target?.dispose();
      this.target = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false });
    }
    this.uniforms.tDiffuse.value = read.texture;
    renderer.setRenderTarget(this.target);
    this.quad.render(renderer);
    this.copyMat.uniforms.tDiffuse.value = this.target.texture;
    renderer.setRenderTarget(read);
    this.copy.render(renderer);
  }

  dispose() {
    this.target?.dispose();
    this.material.dispose();
    this.copyMat.dispose();
    this.quad.dispose();
    this.copy.dispose();
  }
}

export class DofPass {
  readonly pass = new GatherPass();
  private chain: ChainLike | null = null;

  constructor() {
    this.pass.enabled = false;
  }

  /** keep the pass in the active chain (re-inserted after a quality switch rebuilt it); false = no depth here */
  attach(pipeline: unknown): boolean {
    const c = activeChain(pipeline);
    if (!c) return false;
    if (c !== this.chain) {
      if (this.chain && this.chain.composer.passes.includes(this.pass)) this.chain.composer.removePass(this.pass);
      const at = c.composer.passes.indexOf(c.output);
      c.composer.insertPass(this.pass, at >= 0 ? at : c.composer.passes.length);
      this.chain = c;
    }
    const depth = c.sceneRT.depthTexture;
    this.pass.uniforms.tDepth.value = depth ?? null;
    this.pass.uniforms.resolution.value.set(c.w, c.h);
    return !!depth;
  }

  /** focus distance (m), aperture, max blur in pixels at 1080p (scaled to the chain's short side) */
  set(on: boolean, camera: THREE.PerspectiveCamera, focus: number, aperture: number, maxBlur: number) {
    const u = this.pass.uniforms;
    this.pass.enabled = on && !!u.tDepth.value;
    u.cameraNear.value = camera.near;
    u.cameraFar.value = camera.far;
    u.focus.value = Math.max(0.1, focus);
    u.aperture.value = aperture;
    const res = u.resolution.value as THREE.Vector2;
    u.maxBlur.value = maxBlur * (Math.min(res.x, res.y) / 1080);
  }

  detach() {
    if (this.chain && this.chain.composer.passes.includes(this.pass)) this.chain.composer.removePass(this.pass);
    this.chain = null;
    this.pass.dispose();
  }
}
