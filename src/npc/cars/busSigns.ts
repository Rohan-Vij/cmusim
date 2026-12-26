import * as THREE from 'three';
import { env } from '../../env';
import type { Sign } from './buses';
import type { Pose } from './pose';

/**
 * The buses' destination signs: number and destination in front and beside the front door, the number at the back. Real
 * glyphs of the app's VT323 (a dot-matrix-like face), amber on black, one row per sign in a small one-channel texture; every
 * panel in view is an instance of one quad, so all signs together are one draw. The panels glow as bright as the picture
 * is exposed for, so they read by day and by night alike.
 */

/** px of a row: the full sign, then the number alone */
const FULL = 288, NO = 96, ROW = 48;
const FAR = 190;
const STRIDE = 12;
/** panels on the body (m; right, up, ahead of the wheelbase's middle; blender/npc_vehicles bus): centre, half width, half height, the way the text runs, number alone */
const PANELS = [
  { r: 0, u: 2.775, f: 5.815, w: 0.885, h: 0.1475, run: 'left', no: 0 },
  { r: 1.29, u: 2.6, f: 3.05, w: 0.66, h: 0.11, run: 'ahead', no: 0 },
  { r: 0, u: 2.63, f: -6.415, w: 0.25, h: 0.125, run: 'right', no: 1 },
] as const;

/** one row per sign, bottom row first (as textures count) */
function atlas(signs: readonly Sign[]): THREE.DataTexture {
  const w = FULL + NO, h = signs.length * ROW, c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
  g.fillStyle = '#fff'; g.textBaseline = 'middle';
  const text = (s: string, x: number, y: number, room: number, align: CanvasTextAlign) => {
    g.font = '46px "VT323", ui-monospace, Consolas, monospace';
    g.textAlign = align;
    const k = Math.min(1, room / g.measureText(s).width);
    g.save(); g.translate(x, y); g.scale(k, 1); g.fillText(s, 0, 1); g.restore();
  };
  signs.forEach((s, i) => {
    const y = h - (i + 0.5) * ROW;
    g.font = '46px "VT323", ui-monospace, Consolas, monospace';
    const n = g.measureText(s.no).width;
    text(s.no, 8, y, 70, 'left');
    text(s.to.toUpperCase(), 8 + n + 16, y, FULL - n - 32, 'left');
    text(s.no, FULL + NO / 2, y, NO - 14, 'center');
  });
  const px = g.getImageData(0, 0, w, h).data, one = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) one[(h - 1 - y) * w + x] = px[(y * w + x) * 4];
  const t = new THREE.DataTexture(one, w, h, THREE.RedFormat);
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

export class BusSigns {
  readonly mesh: THREE.Mesh;
  private readonly data: Float32Array;
  private readonly buffer: THREE.InstancedInterleavedBuffer;
  private readonly range = { start: 0, count: 0 };
  private readonly max = 40 * PANELS.length;
  private readonly glow = { value: 1 };
  private readonly material: THREE.ShaderMaterial;
  private readonly map: THREE.DataTexture;
  private readonly rows: number;
  private n = 0;

  /** when the font is there */
  static async make(signs: readonly Sign[]): Promise<BusSigns> {
    try { await document.fonts.load('46px "VT323"', '61C'); } catch { /* the fallback face */ }
    return new BusSigns(signs);
  }

  private constructor(signs: readonly Sign[]) {
    this.rows = signs.length;
    this.map = atlas(signs);
    const b = (this.buffer = new THREE.InstancedInterleavedBuffer(new Float32Array(this.max * STRIDE), STRIDE, 1));
    b.setUsage(THREE.DynamicDrawUsage);
    this.data = b.array as Float32Array;
    const q = new THREE.PlaneGeometry(2, 2), g = new THREE.InstancedBufferGeometry();
    g.setIndex(q.index); g.setAttribute('position', q.getAttribute('position'));
    g.setAttribute('sA', new THREE.InterleavedBufferAttribute(b, 4, 0));
    g.setAttribute('sB', new THREE.InterleavedBufferAttribute(b, 4, 4));
    g.setAttribute('sC', new THREE.InterleavedBufferAttribute(b, 4, 8));
    g.instanceCount = 0;
    this.material = new THREE.ShaderMaterial({
      name: 'npc-bus-signs', fog: true, transparent: true, depthWrite: false,
      uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uMap: { value: this.map }, uGlow: this.glow, uRows: { value: this.rows } },
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4,
      // sA: middle, row (+ 0.5: the number alone); sB, sC: half the panel along the text and up
      vertexShader: /* glsl */ `
attribute vec4 sA;
attribute vec4 sB;
attribute vec4 sC;
uniform float uRows;
varying vec2 vSign;
#include <fog_pars_vertex>
void main() {
  float row = floor( sA.w ), no = step( 0.25, fract( sA.w ) );
  vec2 q = position.xy * 0.5 + 0.5;
  vSign = vec2( mix( q.x * ${(FULL / (FULL + NO)).toFixed(4)}, ${(FULL / (FULL + NO)).toFixed(4)} + q.x * ${(NO / (FULL + NO)).toFixed(4)}, no ), ( row + 0.02 + 0.96 * q.y ) / uRows );
  vec4 mvPosition = viewMatrix * vec4( sA.xyz + sB.xyz * position.x + sC.xyz * position.y, 1.0 );
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`,
      fragmentShader: /* glsl */ `
uniform sampler2D uMap;
uniform float uGlow;
varying vec2 vSign;
#include <fog_pars_fragment>
void main() {
  float a = 1.0;
#if defined( USE_FOG ) && defined( FOG_EXP2 )
  a = exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
#endif
  gl_FragColor = vec4( ( vec3( 1.0, 0.46, 0.06 ) * texture2D( uMap, vSign ).r * 1.5 + 0.012 ) * uGlow * a, a );
}`,
    });
    this.mesh = new THREE.Mesh(g, this.material);
    this.mesh.name = 'npc-bus-signs';
    this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.visible = false;
    this.mesh.renderOrder = 4;
  }

  begin() { this.n = 0; }

  /** the panels of a bus as drawn: pose, road height h and slopes ahead and to the right, roll and pitch, clip planes (m behind the middle) */
  add(sign: number, p: Pose, h: number, gf: number, gr: number, roll: number, pitch: number, ahead: number, behind: number, dist: number, cx: number, cz: number) {
    if (dist > FAR) return;
    const X = p.x, Z = -p.y, fx = p.hx, fz = -p.hy, rx = p.hy, rz = p.hx;
    for (const q of PANELS) {
      if (this.n >= this.max || -q.f < ahead || -q.f > behind) continue;
      const x = X + fx * q.f + rx * q.r, z = Z + fz * q.f + rz * q.r;
      // its face away from the camera
      const nx = q.run === 'left' ? fx : q.run === 'right' ? -fx : rx, nz = q.run === 'left' ? fz : q.run === 'right' ? -fz : rz;
      if ((cx - x) * nx + (cz - z) * nz <= 0) continue;
      const d = this.data, o = this.n++ * STRIDE, up = roll * q.r - pitch * q.f;
      // the text's direction and its rise
      const s = q.run === 'left' ? -1 : 1, ux = q.run === 'ahead' ? fx : rx * s, uz = q.run === 'ahead' ? fz : rz * s, uy = q.run === 'ahead' ? gf - pitch : (gr + roll) * s;
      d[o] = x; d[o + 1] = h + q.u + gf * q.f + gr * q.r + up; d[o + 2] = z; d[o + 3] = sign + 0.5 * q.no;
      d[o + 4] = ux * q.w; d[o + 5] = uy * q.w; d[o + 6] = uz * q.w; d[o + 7] = 0;
      d[o + 8] = 0; d[o + 9] = q.h; d[o + 10] = 0; d[o + 11] = 0;
    }
  }

  end() {
    (this.mesh.geometry as THREE.InstancedBufferGeometry).instanceCount = this.n;
    this.mesh.visible = this.n > 0;
    if (!this.n) return;
    this.glow.value = 1 / Math.max(env.exposure, 0.05);
    const r = this.buffer.updateRanges;
    r.length = 0; this.range.count = this.n * STRIDE; r.push(this.range);
    this.buffer.needsUpdate = true;
  }

  dispose() { this.mesh.geometry.dispose(); this.material.dispose(); this.map.dispose(); }
}
