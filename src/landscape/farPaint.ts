import * as THREE from 'three';
import type { XY } from '../data';
import { finalizeMaterial } from '../render/materials';
import { onQuality } from './util';

/**
 * Road paint seen from the air. The 64 m paint tiles (streets.ts) stop at PAINT_END; from there on every line of the
 * map is drawn by one mesh and one draw. A painted line is thinner than a pixel from 100-300 m up, so drawn as plain
 * triangles it breaks up into crawling dots. Here a strip is grown by a pixel on every side in the vertex shader, and
 * the fragment shader works out how much of the pixel the paint really covers (a box filter over the line's width, its
 * ends and its dashes). That share is the alpha over the lit road below: lines get fainter with height instead of
 * breaking up, and dashes and zebra bars melt into their mean. Road lines (`floor`) count as at least 0.7 px
 * wide, up to MAX_W m, so a road keeps readable lines from high up.
 *
 * It fades in over the last part of the tiles' range, so the tiles end under paint that is already there. Vertices
 * are lifted over the terrain's coarse levels by `rise` (Terrain.coarseRise), which only shows in the distance.
 */

/** distance (m) at which the near paint has handed over to this mesh, per quality preset */
const PAINT_END: Record<string, number> = { low: 90, medium: 150, high: 240, ultra: 400 };
/** ... and where the hand-over starts, as a share of it */
const FADE_FROM = 0.6;
/** a road line is never widened beyond this (m): at 1-2 km the lines fade with the road */
const MAX_W = 0.6;
/** `floor` of a road's own lines (px); the two lines of a double one get 0.7 of it each */
export const ROAD_PX = 0.7;

/** x, y: hand-over start and end (m); shared with the near paint, which leaves out what lies beyond y */
export const uPaintFade = { value: new THREE.Vector2(144, 240) };
const uPaintRes = { value: new THREE.Vector2(1920, 1080) };

export interface PaintLine {
  /** solid stretches and gaps (m), starting `phase` m into the pattern */
  dash?: [number, number]; phase?: number;
  /** 0..1: least width the line is drawn at, in pixels (0 = its real width only) */
  floor?: number;
}

export class FarPaint {
  private pos: number[] = [];
  private nrm: number[] = [];
  private line: number[] = [];
  private dash: number[] = [];
  private col: number[] = [];
  private idx: number[] = [];

  /**
   * A strip between the polylines `L` and `R` (left and right edge, three.js coords, station by station). `rise` is how
   * far each station has to be lifted over the coarse terrain; without it the strip lies on something that has no
   * levels (a bridge deck), has no near paint, and is drawn from the camera on.
   */
  strip(L: number[][], R: number[][], colour: THREE.Color, o: PaintLine = {}, rise?: number[]) {
    const n = L.length;
    if (n < 2) return;
    const s = [0];
    for (let i = 1; i < n; i++) {
      s.push(s[i - 1] + Math.hypot(L[i][0] + R[i][0] - L[i - 1][0] - R[i - 1][0], L[i][2] + R[i][2] - L[i - 1][2] - R[i - 1][2]) / 2);
    }
    const len = s[n - 1];
    if (len < 0.02) return;
    const [on, off] = o.dash ?? [len, 0], phase = o.phase ?? 0, base = this.pos.length / 3;
    for (let i = 0; i < n; i++) {
      const w = Math.hypot(R[i][0] - L[i][0], R[i][2] - L[i][2]) || 1e-3;
      const rx = (R[i][0] - L[i][0]) / w, rz = (R[i][2] - L[i][2]) / w;
      // up = right x along, with the strip's own slope along and across
      const a = Math.max(i - 1, 0), b = Math.min(i + 1, n - 1);
      const u = [R[i][0] - L[i][0], R[i][1] - L[i][1], R[i][2] - L[i][2]], v = [0, 1, 2].map((k) => L[b][k] + R[b][k] - L[a][k] - R[a][k]);
      let nx = u[1] * v[2] - u[2] * v[1], ny = u[2] * v[0] - u[0] * v[2], nz = u[0] * v[1] - u[1] * v[0];
      const nl = (Math.hypot(nx, ny, nz) || 1) * (ny < 0 ? -1 : 1);
      nx /= nl; ny /= nl; nz /= nl;
      for (const [p, side] of [[L[i], -1], [R[i], 1]] as const) {
        this.pos.push(p[0], p[1], p[2]);
        this.nrm.push(nx, ny, nz);
        this.line.push(rx, rz, (side * w) / 2, s[i]);
        this.dash.push(len, on, on + off, rise ? rise[i] : -1, phase);
        this.col.push(colour.r, colour.g, colour.b, o.floor ?? 0);
      }
      if (i) { const k = base + i * 2; this.idx.push(k - 2, k - 1, k + 1, k - 2, k + 1, k); }
    }
  }

  mesh(name: string): THREE.Mesh | null {
    if (!this.idx.length) return null;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.pos), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(this.nrm.map((v) => Math.round(v * 127))), 3, true));
    g.setAttribute('fpLine', new THREE.BufferAttribute(new Float32Array(this.line), 4));
    const d = new THREE.InterleavedBuffer(new Float32Array(this.dash), 5);
    g.setAttribute('fpDash', new THREE.InterleavedBufferAttribute(d, 4, 0));
    g.setAttribute('fpPhase', new THREE.InterleavedBufferAttribute(d, 1, 4));
    g.setAttribute('fpColour', new THREE.BufferAttribute(new Uint8Array(this.col.map((v) => Math.round(v * 255))), 4, true));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, farPaintMaterial());
    m.name = name;
    m.receiveShadow = true;
    m.renderOrder = -1; // on the ground: before glass and everything else that blends
    m.userData.noBatch = true;
    m.raycast = () => {}; // the near tiles and the ground answer picks
    m.onBeforeRender = (renderer) => {
      const t = renderer.getRenderTarget();
      if (t) uPaintRes.value.set(t.width, t.height); else renderer.getDrawingBufferSize(uPaintRes.value);
    };
    return m;
  }
}

const VERT_PARS = /* glsl */ `
attribute vec4 fpLine;   // the direction to the right (world x, z), signed half width (m), arc length s (m)
attribute vec4 fpDash;   // length of the line, painted stretch, period (m), rise over the coarse terrain (< 0: none)
attribute float fpPhase; // start within the period (m)
attribute vec4 fpColour; // rgb, least width (px)
uniform vec2 uPaintRes;
varying vec2 vFpQ;       // across, along (m)
varying vec4 vFpDash;    // half width, length, painted stretch, period
varying vec3 vFpCol;
varying vec3 vFpK;       // least width (px), phase, 1 = drawn from the camera on
`;

const VERT_RISE = /* glsl */ `
transformed.y += max( fpDash.w, 0.0 ) * smoothstep( 70.0, 105.0, distance( transformed, cameraPosition ) );
`;

const VERT_GROW = /* glsl */ `
{
  float side = sign( fpLine.z );
  float end = fpLine.w <= 0.0 ? -1.0 : fpLine.w >= fpDash.x - 1e-3 ? 1.0 : 0.0;
  vFpQ = fpLine.zw;
  vFpDash = vec4( abs( fpLine.z ), fpDash.xyz );
  vFpCol = fpColour.rgb;
  vFpK = vec3( fpColour.a, fpPhase, step( fpDash.w, -0.5 ) );
  vec4 c = gl_Position;
  if ( c.w > 0.2 ) {
    // one pixel outwards on the screen, and what that is in metres on the ground (right = r, along = up x r)
    mat4 vp = projectionMatrix * viewMatrix;
    vec4 dr = vp * vec4( fpLine.x, 0.0, fpLine.y, 0.0 ), ds = vp * vec4( fpLine.y, 0.0, - fpLine.x, 0.0 );
    vec2 gr = ( dr.xy * c.w - c.xy * dr.w ) / ( c.w * c.w ) * uPaintRes * 0.5; // px per metre
    vec2 gs = ( ds.xy * c.w - c.xy * ds.w ) / ( c.w * c.w ) * uPaintRes * 0.5;
    float lr = max( length( gr ), 0.02 ), ls = max( length( gs ), 0.02 );
    vFpQ += vec2( side / lr, end / ls );
    gl_Position.xy += ( gr / lr * side + gs / ls * end ) / ( uPaintRes * 0.5 ) * c.w;
  }
}
`;

const FRAG_PARS = /* glsl */ `
uniform vec2 uPaintFade;
varying vec2 vFpQ;
varying vec4 vFpDash;
varying vec3 vFpCol;
varying vec3 vFpK;
// painted metres of the line in [0, s]
float fpRun( float s ) {
  s = clamp( s, 0.0, vFpDash.y ) + vFpK.y;
  return floor( s / vFpDash.w ) * vFpDash.z + min( mod( s, vFpDash.w ), vFpDash.z );
}
`;

const FRAG_COVER = /* glsl */ `
{
  // the pixel's footprint across and along the line (m), a little wide: steadier in motion
  vec2 px = 1.15 * max( vec2( length( vec2( dFdx( vFpQ.x ), dFdy( vFpQ.x ) ) ), length( vec2( dFdx( vFpQ.y ), dFdy( vFpQ.y ) ) ) ), vec2( 1e-4 ) );
  float hw = max( vFpDash.x, 0.5 * min( vFpK.x * px.x, ${MAX_W.toFixed(2)} ) );
  float across = ( clamp( vFpQ.x + 0.5 * px.x, - hw, hw ) - clamp( vFpQ.x - 0.5 * px.x, - hw, hw ) ) / px.x;
  float run = ( fpRun( vFpQ.y + 0.5 * px.y ) - fpRun( vFpQ.y - 0.5 * px.y ) ) / px.y;
  float a = across * run * max( vFpK.z, smoothstep( uPaintFade.x, uPaintFade.y, length( vCmW - cameraPosition ) ) );
  if ( a < 0.004 ) discard; // (it writes no depth: nothing lost)
  diffuseColor = vec4( vFpCol * 0.94, a ); // 0.94: the near paint's wear, on average
}
`;

let material: THREE.MeshStandardMaterial | null = null;
/** one material for every far-paint mesh: lit, wet, snowed on and lamp-lit like the ground */
function farPaintMaterial(): THREE.MeshStandardMaterial {
  if (material) return material;
  // more depth offset than the near paint: 24-bit depth steps are 0.2 m at 600 m
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.62, metalness: 0, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 });
  mat.onBeforeCompile = (s) => {
    s.uniforms.uPaintFade = uPaintFade;
    s.uniforms.uPaintRes = uPaintRes;
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${VERT_PARS}`)
      .replace('#include <project_vertex>', `${VERT_RISE}\n#include <project_vertex>`)
      .replace('#include <logdepthbuf_vertex>', `${VERT_GROW}\n#include <logdepthbuf_vertex>`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAG_PARS}`)
      .replace('#include <color_fragment>', FRAG_COVER);
  };
  mat.customProgramCacheKey = () => 'cmusim-far-paint';
  return (material = finalizeMaterial(mat, 'ground'));
}

onQuality((q) => {
  const end = PAINT_END[q] ?? PAINT_END.high;
  uPaintFade.value.set(end * FADE_FROM, end * 0.95);
});

/** `path` runs along a road (within its width): its lines keep readable from high up, a car park's or a pitch's fade */
export function roadTest(roads: { width: number; path: XY[] }[]): (p: XY) => boolean {
  const CELL = 32, grid = new Map<string, [XY, XY, number][]>();
  for (const r of roads) {
    const reach = r.width / 2 + 1;
    for (let i = 1; i < r.path.length; i++) {
      const a = r.path[i - 1], b = r.path[i], seg: [XY, XY, number] = [a, b, reach];
      const x0 = Math.floor((Math.min(a[0], b[0]) - reach) / CELL), x1 = Math.floor((Math.max(a[0], b[0]) + reach) / CELL);
      const y0 = Math.floor((Math.min(a[1], b[1]) - reach) / CELL), y1 = Math.floor((Math.max(a[1], b[1]) + reach) / CELL);
      for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
        const k = `${x},${y}`, l = grid.get(k);
        if (l) l.push(seg); else grid.set(k, [seg]);
      }
    }
  }
  return ([x, y]) => (grid.get(`${Math.floor(x / CELL)},${Math.floor(y / CELL)}`) ?? []).some(([a, b, reach]) => {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const t = Math.min(Math.max(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1), 0), 1);
    return Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t) < reach;
  });
}
