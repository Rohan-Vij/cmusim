import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { XY } from '../data';

// Everything in src/landscape is built in three.js coords: X = east, Y = up, Z = -north.
// Local (pipeline) coords: x = east, y = north, z = up.

export type Ground = (x: number, y: number) => number;

/** Deterministic hash of a string -> [0, 1). */
export function hashStr(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return ((h >>> 0) % 100000) / 100000;
}

/** Deterministic hash of numbers -> [0, 1). */
export function hashN(a: number, b = 0, c = 0): number {
  let h = Math.imul((a * 73856093) ^ (b * 19349663) ^ (c * 83492791), 2654435761);
  h ^= h >>> 15; h = Math.imul(h, 2246822519); h ^= h >>> 13;
  return (h >>> 0) / 4294967296;
}

/** Small seeded PRNG (mulberry32). */
export function rng(seed: number) {
  let a = (seed * 4294967296) >>> 0 || 1;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const lerp2 = (a: XY, b: XY, t: number): XY => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
export const dist2 = (a: XY, b: XY) => Math.hypot(b[0] - a[0], b[1] - a[1]);

export function ringArea(p: XY[]) {
  let s = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length];
    s += x0 * y1 - x1 * y0;
  }
  return s / 2;
}

/** Even-odd point-in-polygon over all rings (outer + holes). */
export function inRings(rings: XY[][], x: number, y: number): boolean {
  let inside = false;
  for (const r of rings) {
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [xi, yi] = r[i], [xj, yj] = r[j];
      if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
    }
  }
  return inside;
}

export function bbox(rings: XY[][]) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const r of rings) for (const [x, y] of r) {
    if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y;
  }
  return { x0, y0, x1, y1 };
}

/** Resample a polyline so no segment is longer than `step` (for draping on terrain). */
export function densify(path: XY[], step: number): XY[] {
  const out: XY[] = [];
  for (let i = 0; i < path.length - 1; i++) {
    const a = path[i], b = path[i + 1];
    const n = Math.max(1, Math.ceil(dist2(a, b) / step));
    for (let k = 0; k < n; k++) out.push(lerp2(a, b, k / n));
  }
  out.push(path[path.length - 1]);
  return out;
}

/** Cumulative length along a polyline. */
export function cumLen(path: XY[]) {
  const s = [0];
  for (let i = 1; i < path.length; i++) s.push(s[i - 1] + dist2(path[i - 1], path[i]));
  return s;
}

/** Point + unit tangent at distance d along a polyline. */
export function along(path: XY[], cum: number[], d: number): { p: XY; t: XY } {
  let i = 1;
  while (i < path.length - 1 && cum[i] < d) i++;
  const a = path[i - 1], b = path[i];
  const L = cum[i] - cum[i - 1] || 1e-6;
  const f = Math.min(Math.max((d - cum[i - 1]) / L, 0), 1);
  return { p: lerp2(a, b, f), t: [(b[0] - a[0]) / L, (b[1] - a[1]) / L] };
}

/** Sub-polyline between distances d0..d1. */
export function slice(path: XY[], cum: number[], d0: number, d1: number): XY[] {
  const out: XY[] = [along(path, cum, d0).p];
  for (let i = 1; i < path.length - 1; i++) if (cum[i] > d0 && cum[i] < d1) out.push(path[i]);
  out.push(along(path, cum, d1).p);
  return out;
}

/** Offset a polyline sideways (positive = right of the direction of travel), mitred. */
export function offsetPath(path: XY[], off: number): XY[] {
  const n = path.length;
  const out: XY[] = [];
  for (let i = 0; i < n; i++) {
    const a = path[Math.max(i - 1, 0)], b = path[i], c = path[Math.min(i + 1, n - 1)];
    let t1x = b[0] - a[0], t1y = b[1] - a[1], t2x = c[0] - b[0], t2y = c[1] - b[1];
    const l1 = Math.hypot(t1x, t1y), l2 = Math.hypot(t2x, t2y);
    if (l1 > 1e-9) { t1x /= l1; t1y /= l1; } else { t1x = t2x / (l2 || 1); t1y = t2y / (l2 || 1); }
    if (l2 > 1e-9) { t2x /= l2; t2y /= l2; } else { t2x = t1x; t2y = t1y; }
    let nx = t1y + t2y, ny = -(t1x + t2x);
    const nl = Math.hypot(nx, ny) || 1;
    nx /= nl; ny /= nl;
    const cos = nx * t1y - ny * t1x; // dot(n, right normal of seg 1)
    const k = off / Math.max(Math.abs(cos), 0.35) * Math.sign(cos || 1);
    out.push([b[0] + nx * k, b[1] + ny * k]);
  }
  return out;
}

// ---------------------------------------------------------------------------- triangle soup builder
/** Non-indexed triangles with per-vertex colours (flat normals). Inputs are three.js coords. */
export class GeoBuilder {
  pos: number[] = [];
  col: number[] = [];
  tri(a: number[], b: number[], c: number[], ca: THREE.Color, cb = ca, cc = ca) {
    this.pos.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
    this.col.push(ca.r, ca.g, ca.b, cb.r, cb.g, cb.b, cc.r, cc.g, cc.b);
  }
  /** quad a,b,c,d counter-clockwise when seen from the outside */
  quad(a: number[], b: number[], c: number[], d: number[], colour: THREE.Color, c2?: THREE.Color) {
    const k = c2 ?? colour;
    this.tri(a, b, c, colour, k, k);
    this.tri(a, c, d, colour, k, k);
  }
  /** Box along segment a->b (local xy) with per-end bottom/top heights. */
  wallSegment(a: XY, b: XY, width: number, b0: number, b1: number, t0: number, t1: number, c: THREE.Color, caps = true, cTop?: THREE.Color) {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len < 1e-3) return;
    const nx = (dy / len) * width / 2, ny = (-dx / len) * width / 2; // right-hand normal
    const P = (p: XY, s: number, z: number) => [p[0] + nx * s, z, -(p[1] + ny * s)];
    const aR0 = P(a, 1, b0), bR0 = P(b, 1, b1), bR1 = P(b, 1, t1), aR1 = P(a, 1, t0);
    const aL0 = P(a, -1, b0), bL0 = P(b, -1, b1), bL1 = P(b, -1, t1), aL1 = P(a, -1, t0);
    this.quad(aR0, bR0, bR1, aR1, c);
    this.quad(bL0, aL0, aL1, bL1, c);
    this.quad(aR1, bR1, bL1, aL1, cTop ?? c);
    if (caps) {
      this.quad(aL0, aR0, aR1, aL1, c);
      this.quad(bR0, bL0, bL1, bR1, c);
    }
  }
  /** Vertical prism over a polygon (local xy) from zb to zt. */
  prism(poly: XY[], zb: number, zt: number, c: THREE.Color, cTop = c) {
    const ccw = ringArea(poly) > 0 ? poly : [...poly].reverse();
    const P = (p: XY, z: number) => [p[0], z, -p[1]];
    for (let i = 0; i < ccw.length; i++) {
      const a = ccw[i], b = ccw[(i + 1) % ccw.length];
      this.quad(P(a, zb), P(b, zb), P(b, zt), P(a, zt), c);
    }
    for (let i = 1; i < ccw.length - 1; i++) this.tri(P(ccw[0], zt), P(ccw[i], zt), P(ccw[i + 1], zt), cTop);
  }
  /** Quad whose four corners have individual heights (local xy, CCW from above). */
  slab(q: XY[], z: number[], c: THREE.Color) {
    const P = (k: number) => [q[k][0], z[k], -q[k][1]];
    if (ringArea(q) > 0) this.quad(P(0), P(1), P(2), P(3), c);
    else this.quad(P(0), P(3), P(2), P(1), c);
  }
  /** Append another geometry (non-indexed, with colour attribute). */
  addGeometry(g: THREE.BufferGeometry, m?: THREE.Matrix4) {
    const gg = g.index ? g.toNonIndexed() : g.clone();
    if (m) gg.applyMatrix4(m);
    const p = gg.getAttribute('position'), c = gg.getAttribute('color');
    for (let i = 0; i < p.count; i++) {
      this.pos.push(p.getX(i), p.getY(i), p.getZ(i));
      if (c) this.col.push(c.getX(i), c.getY(i), c.getZ(i)); else this.col.push(1, 1, 1);
    }
  }
  get empty() { return this.pos.length === 0; }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.computeVertexNormals();
    g.computeBoundingSphere();
    return g;
  }
  mesh(mat: THREE.Material, shadows = true) {
    if (this.empty) return null;
    const mesh = new THREE.Mesh(this.geometry(), mat);
    mesh.castShadow = shadows;
    mesh.receiveShadow = true;
    return mesh;
  }
}

// ---------------------------------------------------------------------------- part library helpers
/** Colour a geometry (drops uv, converts to non-indexed). */
export function paint(geo: THREE.BufferGeometry, colour: string | THREE.Color): THREE.BufferGeometry {
  const g = geo.index ? geo.toNonIndexed() : geo;
  if (g.getAttribute('uv')) g.deleteAttribute('uv');
  if (g.getAttribute('normal')) g.deleteAttribute('normal');
  const c = colour instanceof THREE.Color ? colour : new THREE.Color(colour);
  const n = g.getAttribute('position').count;
  const arr = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { arr[i * 3] = c.r; arr[i * 3 + 1] = c.g; arr[i * 3 + 2] = c.b; }
  g.setAttribute('color', new THREE.BufferAttribute(arr, 3));
  return g;
}

export function mergeAll(gs: THREE.BufferGeometry[]): THREE.BufferGeometry | null {
  const list = gs.filter((g) => g && g.getAttribute('position').count > 0);
  if (!list.length) return null;
  const g = mergeGeometries(list, false)!;
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

/** Simple 2D value noise in [0,1] (CPU side, for geometry jitter). */
export function vnoise2(x: number, y: number, seed = 0): number {
  const xi = Math.floor(x), yi = Math.floor(y);
  const fx = x - xi, fy = y - yi;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const a = hashN(xi, yi, seed), b = hashN(xi + 1, yi, seed), c = hashN(xi, yi + 1, seed), d = hashN(xi + 1, yi + 1, seed);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

/** Shared GLSL helpers (hash + value noise), injected into several shaders. */
export const GLSL_NOISE = /* glsl */ `
float lsHash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 lsHash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float lsHash13(vec3 p3) { p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
float lsNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(lsHash12(i), lsHash12(i + vec2(1, 0)), u.x), mix(lsHash12(i + vec2(0, 1)), lsHash12(i + vec2(1, 1)), u.x), u.y);
}
float lsNoise3(vec3 p) {
  vec3 i = floor(p), f = fract(p); vec3 u = f * f * (3.0 - 2.0 * f);
  float a = mix(mix(lsHash13(i), lsHash13(i + vec3(1, 0, 0)), u.x), mix(lsHash13(i + vec3(0, 1, 0)), lsHash13(i + vec3(1, 1, 0)), u.x), u.y);
  float b = mix(mix(lsHash13(i + vec3(0, 0, 1)), lsHash13(i + vec3(1, 0, 1)), u.x), mix(lsHash13(i + vec3(0, 1, 1)), lsHash13(i + vec3(1, 1, 1)), u.x), u.y);
  return mix(a, b, u.z);
}
float lsFbm(vec2 p) { return 0.5 * lsNoise(p) + 0.3 * lsNoise(p * 2.03 + 17.1) + 0.2 * lsNoise(p * 4.01 + 5.3); }
`;
