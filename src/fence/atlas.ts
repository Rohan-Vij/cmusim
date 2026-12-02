/**
 * FenceAtlas: the paint atlas on the GPU (the AtlasBackend of FenceSync).
 *
 * `confirmed` (2048 × 1024 RGBA8, mipmapped) holds the server-ordered paint. Strokes are expanded into dabs
 * (src/fence/core.ts) and drawn as one instanced quad draw per stroke into the render target, with a
 * shader that evaluates exactly core.dabAlpha() per texel (same integer hash, same falloff) and "over"
 * blending with the atlas alpha kept at 1. `display` = confirmed + the local player's pending strokes,
 * composed lazily in update(); the fence material samples whichever is current.
 *
 * Texel rows match the CPU buffer rows (no flips): base coats are uploaded as a DataTexture, snapshots as an
 * ImageBitmap decoded without colour conversion, both copied with texelFetch.
 */
import * as THREE from 'three';
import {
  ATLAS_H, ATLAS_W, HARD, baseImage, expandStroke,
  type BaseCoat, type Dab, type FenceSnapshot, type Layout, type StrokeOp,
} from './core';
import type { AtlasBackend } from './sync';

const SPLAT_VS = /* glsl */ `
precision highp float;
uniform vec2 uSize;
in vec2 corner;
in vec4 aA;    // x, y, r (radius | drip width), a (flow | opacity)
in vec4 aB;    // dx, dy, len, kind
in vec4 aClip; // x0, y0, x1, y1
in vec4 aCol;  // rgb 0..1, seed
flat out vec4 fA;
flat out vec4 fB;
flat out vec4 fClip;
flat out vec4 fCol;
void main() {
  vec2 lo, hi;
  if ( aB.w < 0.5 ) { lo = aA.xy - aA.z; hi = aA.xy + aA.z; }
  else {
    vec2 e = aA.xy + aB.xy * aB.z;
    float m = aA.z * 1.45 + 1.0;
    lo = min( aA.xy, e ) - m; hi = max( aA.xy, e ) + m;
  }
  lo = floor( max( lo, aClip.xy ) );
  hi = ceil( min( hi, aClip.zw ) );
  hi = max( hi, lo );
  vec2 p = mix( lo, hi, corner );
  fA = aA; fB = aB; fClip = aClip; fCol = aCol;
  gl_Position = vec4( p / uSize * 2.0 - 1.0, 0.0, 1.0 );
}
`;

const SPLAT_FS = /* glsl */ `
precision highp float;
precision highp int;
flat in vec4 fA;
flat in vec4 fB;
flat in vec4 fClip;
flat in vec4 fCol;
out vec4 outColor;
float hash01( uvec2 p, uint s ) {
  uint h = ( p.x * 0x27d4eb2du ) ^ ( p.y * 0x165667b1u ) ^ ( s * 0x9e3779b9u );
  h ^= h >> 15u; h *= 0x85ebca6bu;
  h ^= h >> 13u; h *= 0xc2b2ae35u;
  h ^= h >> 16u;
  return float( h & 0xffffu ) / 65535.0;
}
void main() {
  vec2 f = gl_FragCoord.xy;
  if ( f.x < fClip.x || f.x >= fClip.z || f.y < fClip.y || f.y >= fClip.w ) discard;
  float a;
  if ( fB.w < 0.5 ) {
    float d = length( f - fA.xy ) / fA.z;
    if ( d >= 1.0 ) discard;
    float k = 1.0 - smoothstep( ${HARD.toFixed(4)}, 1.0, d );
    a = fA.w * clamp( k * 1.6 - hash01( uvec2( floor( f ) ), uint( fCol.w ) ) * 0.6, 0.0, 1.0 );
  } else {
    vec2 v = fB.xy * fB.z;
    vec2 e = fA.xy + v;
    float t = clamp( dot( f - fA.xy, v ) / max( 1e-6, dot( v, v ) ), 0.0, 1.0 );
    float dist = length( f - ( fA.xy + v * t ) );
    float w = fA.z * ( 1.0 - 0.35 * t );
    float bead = length( f - e );
    a = fA.w * max( clamp( w + 0.5 - dist, 0.0, 1.0 ), clamp( fA.z * 1.45 + 0.5 - bead, 0.0, 1.0 ) );
  }
  if ( a <= 0.0 ) discard;
  outColor = vec4( fCol.rgb, a );
}
`;

const BLIT_VS = /* glsl */ `
precision highp float;
in vec3 position;
void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }
`;
const BLIT_FS = /* glsl */ `
precision highp float;
uniform sampler2D uTex;
out vec4 outColor;
void main() { outColor = vec4( texelFetch( uTex, ivec2( gl_FragCoord.xy ), 0 ).rgb, 1.0 ); }
`;

const rtOptions = (): THREE.RenderTargetOptions => ({
  type: THREE.UnsignedByteType, format: THREE.RGBAFormat, colorSpace: THREE.NoColorSpace,
  generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
  depthBuffer: false, stencilBuffer: false, anisotropy: 4,
});

export class FenceAtlas implements AtlasBackend {
  readonly confirmed: THREE.WebGLRenderTarget;
  private display: THREE.WebGLRenderTarget | null = null;
  private pending: StrokeOp[] = [];
  private dirty = false;
  private showing: THREE.Texture;
  private readonly cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly splatScene = new THREE.Scene();
  private readonly blitScene = new THREE.Scene();
  private readonly splatMat: THREE.RawShaderMaterial;
  private readonly blitMat: THREE.RawShaderMaterial;
  private splatGeo: THREE.InstancedBufferGeometry;
  private readonly splatMesh: THREE.Mesh;
  private capacity = 0;
  private expanded = new WeakMap<StrokeOp, Dab[]>();
  private baseCache: { key: string; tex: THREE.DataTexture } | null = null;
  /** dabs drawn (tests / HUD) */
  dabs = 0;

  constructor(private renderer: THREE.WebGLRenderer, private layout: Layout, private onTexture: (t: THREE.Texture) => void) {
    this.confirmed = new THREE.WebGLRenderTarget(ATLAS_W, ATLAS_H, rtOptions());
    this.confirmed.texture.name = 'fence-atlas';
    this.showing = this.confirmed.texture;
    this.splatMat = new THREE.RawShaderMaterial({
      name: 'fence-splat', glslVersion: THREE.GLSL3, vertexShader: SPLAT_VS, fragmentShader: SPLAT_FS,
      uniforms: { uSize: { value: new THREE.Vector2(ATLAS_W, ATLAS_H) } },
      depthTest: false, depthWrite: false, blending: THREE.CustomBlending,
      blendEquation: THREE.AddEquation, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    });
    this.blitMat = new THREE.RawShaderMaterial({
      name: 'fence-blit', glslVersion: THREE.GLSL3, vertexShader: BLIT_VS, fragmentShader: BLIT_FS,
      uniforms: { uTex: { value: null } }, depthTest: false, depthWrite: false, blending: THREE.NoBlending,
    });
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    const blit = new THREE.Mesh(tri, this.blitMat);
    blit.frustumCulled = false;
    this.blitScene.add(blit);
    this.splatGeo = this.makeGeo(1024);
    this.splatMesh = new THREE.Mesh(this.splatGeo, this.splatMat);
    this.splatMesh.frustumCulled = false;
    this.splatScene.add(this.splatMesh);
  }

  get texture(): THREE.Texture { return this.showing; }

  /** compile the atlas programs now (call before the loader's warm-up) */
  compile(): void {
    this.splatGeo.instanceCount = 0;
    this.renderer.compile(this.splatScene, this.cam);
    this.renderer.compile(this.blitScene, this.cam);
  }

  private makeGeo(capacity: number): THREE.InstancedBufferGeometry {
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('corner', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const name of ['aA', 'aB', 'aClip', 'aCol']) {
      const attr = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4);
      attr.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute(name, attr);
    }
    g.instanceCount = 0;
    this.capacity = capacity;
    return g;
  }

  private target<T>(rt: THREE.WebGLRenderTarget | null, fn: () => T): T {
    const r = this.renderer;
    const prev = r.getRenderTarget(), auto = r.autoClear;
    r.setRenderTarget(rt);
    r.autoClear = false;
    try { return fn(); } finally { r.setRenderTarget(prev); r.autoClear = auto; }
  }

  private blit(tex: THREE.Texture, to: THREE.WebGLRenderTarget): void {
    this.blitMat.uniforms.uTex.value = tex;
    this.target(to, () => this.renderer.render(this.blitScene, this.cam));
    this.blitMat.uniforms.uTex.value = null;
  }

  private drawDabs(list: Dab[], to: THREE.WebGLRenderTarget): void {
    if (!list.length) return;
    if (list.length > this.capacity) {
      let cap = this.capacity;
      while (cap < list.length) cap *= 2;
      this.splatGeo.dispose();
      this.splatGeo = this.makeGeo(cap);
      this.splatMesh.geometry = this.splatGeo;
    }
    const g = this.splatGeo;
    const A = (g.getAttribute('aA') as THREE.InstancedBufferAttribute), B = (g.getAttribute('aB') as THREE.InstancedBufferAttribute);
    const C = (g.getAttribute('aClip') as THREE.InstancedBufferAttribute), K = (g.getAttribute('aCol') as THREE.InstancedBufferAttribute);
    const a = A.array as Float32Array, b = B.array as Float32Array, c = C.array as Float32Array, k = K.array as Float32Array;
    for (let i = 0; i < list.length; i++) {
      const d = list[i], o = i * 4;
      a[o] = d.x; a[o + 1] = d.y; a[o + 2] = d.r; a[o + 3] = d.a;
      b[o] = d.dx; b[o + 1] = d.dy; b[o + 2] = d.len; b[o + 3] = d.kind;
      c[o] = d.x0; c[o + 1] = d.y0; c[o + 2] = d.x1; c[o + 3] = d.y1;
      k[o] = ((d.col >> 16) & 255) / 255; k[o + 1] = ((d.col >> 8) & 255) / 255; k[o + 2] = (d.col & 255) / 255; k[o + 3] = d.seed;
    }
    for (const attr of [A, B, C, K]) {
      attr.clearUpdateRanges();
      attr.addUpdateRange(0, list.length * 4);
      attr.needsUpdate = true;
    }
    g.instanceCount = list.length;
    this.target(to, () => this.renderer.render(this.splatScene, this.cam));
    this.dabs += list.length;
  }

  private dabsOf(op: StrokeOp): Dab[] {
    let d = this.expanded.get(op);
    if (!d) this.expanded.set(op, (d = expandStroke(op, this.layout)));
    return d;
  }

  private show(t: THREE.Texture): void {
    if (t === this.showing) return;
    this.showing = t;
    this.onTexture(t);
  }

  private baseTexture(base: BaseCoat): THREE.DataTexture {
    const key = `${base.rail}:${base.post}`;
    if (this.baseCache?.key === key) return this.baseCache.tex;
    this.baseCache?.tex.dispose();
    const tex = new THREE.DataTexture(baseImage(this.layout, base), ATLAS_W, ATLAS_H, THREE.RGBAFormat, THREE.UnsignedByteType);
    tex.colorSpace = THREE.NoColorSpace;
    tex.flipY = false;
    tex.generateMipmaps = false;
    tex.minFilter = tex.magFilter = THREE.NearestFilter;
    tex.needsUpdate = true;
    this.baseCache = { key, tex };
    return tex;
  }

  // ------------------------------------------------------------ AtlasBackend
  reset(base: BaseCoat): void {
    this.blit(this.baseTexture(base), this.confirmed);
    this.dirty = this.pending.length > 0;
  }

  /** base URL that a server-relative snapshot path ('/fence/atlas.png?…') resolves against (the server's http address) */
  snapshotBase: string | null = null;

  async loadSnapshot(snap: FenceSnapshot): Promise<void> {
    const src = snap.url ? new URL(snap.url, this.snapshotBase ?? location.href).href : snap.data;
    if (!src) throw new Error('empty snapshot');
    const blob = await (await fetch(src)).blob();
    const bmp = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const tex = new THREE.Texture(bmp as unknown as HTMLImageElement);
    tex.colorSpace = THREE.NoColorSpace;
    tex.flipY = false;
    tex.premultiplyAlpha = false;
    tex.generateMipmaps = false;
    tex.minFilter = tex.magFilter = THREE.NearestFilter;
    tex.needsUpdate = true;
    try { this.blit(tex, this.confirmed); }
    finally { tex.dispose(); bmp.close?.(); }
    this.dirty = this.pending.length > 0;
  }

  apply(op: StrokeOp): void {
    this.drawDabs(this.dabsOf(op), this.confirmed);
    this.expanded.delete(op);
    this.dirty = this.pending.length > 0;
  }

  setPending(ops: StrokeOp[]): void {
    this.pending = ops;
    this.dirty = true;
  }

  /** once per frame: composes the display atlas when the pending overlay changed */
  update(): void {
    if (!this.dirty) return;
    this.dirty = false;
    if (!this.pending.length) { this.show(this.confirmed.texture); return; }
    this.display ??= new THREE.WebGLRenderTarget(ATLAS_W, ATLAS_H, rtOptions());
    this.display.texture.name = 'fence-atlas-display';
    this.blit(this.confirmed.texture, this.display);
    const all: Dab[] = [];
    for (const op of this.pending) for (const d of this.dabsOf(op)) all.push(d);
    this.drawDabs(all, this.display);
    this.show(this.display.texture);
  }

  /** RGBA rows of the confirmed (or shown) atlas, row 0 = atlas y 0 */
  read(which: 'confirmed' | 'display' = 'confirmed'): Uint8Array {
    const rt = which === 'display' && this.showing !== this.confirmed.texture && this.display ? this.display : this.confirmed;
    const out = new Uint8Array(ATLAS_W * ATLAS_H * 4);
    this.renderer.readRenderTargetPixels(rt, 0, 0, ATLAS_W, ATLAS_H, out);
    return out;
  }

  dispose(): void {
    this.confirmed.dispose();
    this.display?.dispose();
    this.splatGeo.dispose();
    this.splatMat.dispose();
    this.blitMat.dispose();
    this.baseCache?.tex.dispose();
  }
}
