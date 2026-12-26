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
  /** x, y, z and r, g, b per vertex; the first `n` floats of each are in use */
  private pos = new Float32Array(1152);
  private col = new Float32Array(1152);
  private n = 0;
  /** room for `more` floats; returns where they go */
  private room(more: number): number {
    const at = this.n;
    this.n += more;
    if (this.n > this.pos.length) {
      const size = Math.max(this.n, this.pos.length * 2);
      const pos = new Float32Array(size), col = new Float32Array(size);
      pos.set(this.pos);
      col.set(this.col);
      this.pos = pos;
      this.col = col;
    }
    return at;
  }
  tri(a: number[], b: number[], c: number[], ca: THREE.Color, cb = ca, cc = ca) {
    const o = this.room(9), p = this.pos, q = this.col;
    p[o] = a[0]; p[o + 1] = a[1]; p[o + 2] = a[2];
    p[o + 3] = b[0]; p[o + 4] = b[1]; p[o + 5] = b[2];
    p[o + 6] = c[0]; p[o + 7] = c[1]; p[o + 8] = c[2];
    q[o] = ca.r; q[o + 1] = ca.g; q[o + 2] = ca.b;
    q[o + 3] = cb.r; q[o + 4] = cb.g; q[o + 5] = cb.b;
    q[o + 6] = cc.r; q[o + 7] = cc.g; q[o + 8] = cc.b;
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
    for (let i = 0, o = this.room(p.count * 3); i < p.count; i++, o += 3) {
      this.pos[o] = p.getX(i); this.pos[o + 1] = p.getY(i); this.pos[o + 2] = p.getZ(i);
      this.col[o] = c ? c.getX(i) : 1; this.col[o + 1] = c ? c.getY(i) : 1; this.col[o + 2] = c ? c.getZ(i) : 1;
    }
  }
  get empty() { return this.n === 0; }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(this.pos.slice(0, this.n), 3));
    g.setAttribute('color', new THREE.BufferAttribute(this.col.slice(0, this.n), 3));
    flatNormals(g);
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

/** performance.measure('cm:<step>') from `t0` (performance.now()) to now; never throws. */
export function measureStep(step: string, t0: number) {
  try { performance.measure(`cm:${step}`, { start: t0, end: performance.now() }); } catch { /* old browsers */ }
}

// ---------------------------------------------------------------------------- 64 m tiles
/** Tile edge (m). Grid cells are floor(x / TILE), floor(y / TILE) in local east / north. */
export const TILE = 64;

/** Tile indices [i, j] of a local (east, north) point. */
export function tile(x: number, y: number): [number, number] {
  return [Math.floor(x / TILE), Math.floor(y / TILE)];
}

/** Bake an object's transform and stop three from recomputing it every frame (static scenery). */
export function freeze<T extends THREE.Object3D>(o: T, deep = true): T {
  const f = (n: THREE.Object3D) => {
    n.updateMatrix();
    n.matrixAutoUpdate = false;
  };
  if (deep) o.traverse(f); else f(o);
  return o;
}

/**
 * Triangle soup split into 64 m tiles: every triangle goes to the tile holding its centroid, so
 * each tile's mesh has tight bounds (inputs are three.js coords: tile of (x, -z)). An optional
 * `group` prefix keeps separate features (e.g. bridge decks) in separate meshes.
 */
export class TiledBuilder extends GeoBuilder {
  readonly tiles = new Map<string, { i: number; j: number; gb: GeoBuilder }>();
  group = '';
  override tri(a: number[], b: number[], c: number[], ca: THREE.Color, cb = ca, cc = ca) {
    const [i, j] = tile((a[0] + b[0] + c[0]) / 3, -(a[2] + b[2] + c[2]) / 3);
    const k = `${this.group}${i},${j}`;
    let t = this.tiles.get(k);
    if (!t) this.tiles.set(k, (t = { i, j, gb: new GeoBuilder() }));
    t.gb.tri(a, b, c, ca, cb, cc);
  }
  override get empty() { return this.tiles.size === 0; }
  /** One mesh per tile, named `${name}:${i},${j}` (with the group prefix in front of i,j if set). */
  meshes(name: string, mat: THREE.Material, shadows = true): THREE.Mesh[] {
    const out: THREE.Mesh[] = [];
    for (const [k, t] of this.tiles) {
      const m = t.gb.mesh(mat, shadows);
      if (!m) continue;
      m.name = `${name}:${k}`;
      m.userData.tile = [t.i, t.j];
      out.push(freeze(m, false));
    }
    return out;
  }
}

/**
 * Size-based shadow casting for static hard-scape (contract C2): the tallest point of the mesh above
 * the terrain decides. Under 0.8 m it doesn't cast, under 3 m only into the near cascade.
 */
export function shadowBySize(m: THREE.Mesh, ground: Ground, minH = 0.8, nearH = 3) {
  const p = m.geometry.getAttribute('position');
  m.updateMatrixWorld(true);
  const e = m.matrixWorld.elements;
  let h = 0;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) + e[12], y = p.getY(i) + e[13], z = p.getZ(i) + e[14];
    h = Math.max(h, y - ground(x, -z));
  }
  m.castShadow = h >= minH;
  if (m.castShadow && h < nearH) m.userData.shadowCascade = 'near';
  else delete m.userData.shadowCascade;
  m.userData.heightAboveGround = Math.round(h * 100) / 100;
  return h;
}

// ---------------------------------------------------------------------------- quality-driven draw distance
/** Hard-scape draw classes: how far a tile's content stays drawn (m from the tile centre), per quality. */
export type DrawClass = 'small' | 'medium' | 'far' | 'lane' | 'paint' | 'detail' | 'always';
const NEVER = 1e9;
export const DRAW_DIST: Record<DrawClass, Record<string, number>> = {
  // metres from the camera to the nearest point of the tile content's bounds
  /** benches, bins, bollards, racks (< 1.2 m) */
  small: { low: 40, medium: 60, high: 90, ultra: 160 },
  /** signs, signals, poles under 4 m */
  medium: { low: 80, medium: 120, high: 180, ultra: NEVER },
  /** tall poles, lamps (they glow at night), shelters */
  far: { low: 200, medium: 320, high: 500, ultra: NEVER },
  /** road paint with its wear: farPaint.ts has taken over at 70 m */
  lane: { low: 75, medium: 75, high: 75, ultra: 75 },
  /** manholes, drains */
  paint: { low: 90, medium: 150, high: 240, ultra: NEVER },
  /** curbs, rails, fences */
  detail: { low: 100, medium: 160, high: 260, ultra: NEVER },
  always: { low: NEVER, medium: NEVER, high: NEVER, ultra: NEVER },
};

type QualityListener = (q: string) => void;
const qualityListeners: QualityListener[] = [];
let activeQuality = (() => {
  try { return new URLSearchParams(location.search).get('quality') ?? 'high'; } catch { return 'high'; }
})();
let qualityHooked = false;

/** Run `fn` now with the active quality preset and again whenever RenderPipeline announces a change ('cmusim:quality'). */
export function onQuality(fn: QualityListener) {
  qualityListeners.push(fn);
  fn(activeQuality);
  if (qualityHooked || typeof window === 'undefined') return;
  qualityHooked = true;
  window.addEventListener('cmusim:quality', (e) => {
    const q = (e as CustomEvent<{ quality?: string }>).detail?.quality;
    if (!q) return;
    activeQuality = q;
    for (const l of qualityListeners) l(q);
  });
  // the pipeline is built before the landscape: ask it to announce the current preset again
  queueMicrotask(() => window.dispatchEvent(new CustomEvent('cmusim:quality-request')));
}

const _cam = new THREE.Vector3();

/**
 * THREE.LOD whose switch distance is measured to the nearest point of its content's world bounds
 * (0 inside them), not to its origin, so content right next to the camera never drops out just
 * because the tile centre is far. Level 0 = content, level 1 = an empty stand-in.
 */
export class TileLOD extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  private boundsReady = false;
  override update(camera: THREE.Camera) {
    const levels = this.levels;
    if (levels.length < 2) return;
    if (!this.boundsReady) {
      this.updateWorldMatrix(true, true);
      this.bounds.setFromObject(levels[0].object);
      this.boundsReady = !this.bounds.isEmpty();
    }
    _cam.setFromMatrixPosition(camera.matrixWorld);
    const near = this.bounds.distanceToPoint(_cam) / ((camera as THREE.PerspectiveCamera).zoom ?? 1) < levels[1].distance;
    levels[0].object.visible = near;
    levels[1].object.visible = !near;
    (this as unknown as { _currentLevel: number })._currentLevel = near ? 0 : 1;
  }
}

/**
 * A tile's content behind a TileLOD at the tile centre: drawn while the camera is within
 * DRAW_DIST[cls][quality] of the content's bounds, hidden beyond (main view and shadows alike).
 * Add children in coordinates relative to `lod.position`.
 */
export function tileLOD(name: string, i: number, j: number, cls: DrawClass, y = 0): { lod: THREE.LOD; content: THREE.Group } {
  const lod = new TileLOD();
  lod.name = name;
  lod.position.set((i + 0.5) * TILE, y, -(j + 0.5) * TILE);
  const content = new THREE.Group();
  content.name = `${name}:near`;
  const far = new THREE.Object3D();
  far.name = `${name}:far`;
  lod.addLevel(content, 0);
  lod.addLevel(far, DRAW_DIST[cls].high);
  lod.userData.drawClass = cls;
  onQuality((q) => { lod.levels[1].distance = (DRAW_DIST[cls][q] ?? DRAW_DIST[cls].high); });
  return { lod, content };
}

/**
 * Group meshes (already in world coords) into per-tile LODs by their userData.tile; returns the LODs
 * (named `${prefix}:<i>,<j>` so layer prefixes still match), frozen.
 */
export function lodByTile(prefix: string, meshes: THREE.Mesh[], cls: DrawClass): THREE.Object3D[] {
  const tiles = new Map<string, { lod: THREE.LOD; content: THREE.Group }>();
  const out: THREE.Object3D[] = [];
  for (const m of meshes) {
    const [i, j] = (m.userData.tile as [number, number] | undefined) ?? [0, 0];
    const k = `${i},${j}`;
    let t = tiles.get(k);
    if (!t) {
      t = tileLOD(`${prefix}:${k}`, i, j, cls);
      // content sits back at the world origin so the world-space meshes need no offset
      t.content.position.copy(t.lod.position).negate();
      tiles.set(k, t);
      out.push(t.lod);
    }
    t.content.add(m);
  }
  for (const { lod, content } of tiles.values()) {
    // LOD distance is measured to the tile centre at the content's mean height
    let y = 0, n = 0;
    for (const c of content.children) {
      const g = (c as THREE.Mesh).geometry;
      if (!g) continue;
      if (!g.boundingSphere) g.computeBoundingSphere();
      y += g.boundingSphere!.center.y + c.position.y; n++;
    }
    lod.position.y = n ? y / n : 0;
    content.position.copy(lod.position).negate();
  }
  for (const o of out) freeze(o);
  return out;
}

/**
 * Resample a polyline for draping on the terrain: sample it every `step` m, then drop the samples
 * that a straight chord already follows within `tol` m (horizontally and vertically), so flat
 * straight runs collapse to a few long segments while bends and terrain breaks keep their detail.
 * Segments never exceed `maxLen` m. The ends are always kept.
 */
export function drape(path: XY[], ground: Ground, step = 1, tol = 0.015, maxLen = 16): XY[] {
  const p = densify(path, step);
  if (p.length <= 2) return p;
  const z = p.map(([x, y]) => ground(x, y));
  const keep = new Uint8Array(p.length);
  keep[0] = keep[p.length - 1] = 1;
  const stack: [number, number][] = [[0, p.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop()!;
    if (b - a < 2) continue;
    const [ax, ay] = p[a], [bx, by] = p[b];
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1e-9, L = Math.sqrt(L2);
    let worst = -1, wi = -1;
    for (let k = a + 1; k < b; k++) {
      const [x, y] = p[k];
      const t = Math.min(Math.max(((x - ax) * dx + (y - ay) * dy) / L2, 0), 1);
      const h = Math.abs((x - ax) * dy - (y - ay) * dx) / L;
      const v = Math.abs(z[k] - (z[a] + (z[b] - z[a]) * t));
      const e = Math.max(h, v) / tol;
      if (e > worst) { worst = e; wi = k; }
    }
    if (worst > 1 || L > maxLen) {
      const s = worst > 1 ? wi : (a + b) >> 1;
      keep[s] = 1;
      stack.push([a, s], [s, b]);
    }
  }
  const out: XY[] = [];
  for (let k = 0; k < p.length; k++) if (keep[k]) out.push(p[k]);
  return out;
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

/** computeVertexNormals() for triangle soup (no index): the same numbers, straight on the arrays. */
export function flatNormals(g: THREE.BufferGeometry) {
  const p = g.getAttribute('position').array as Float32Array, out = new Float32Array(p.length), f = Math.fround;
  for (let o = 0; o < p.length; o += 9) {
    const bx = p[o + 3], by = p[o + 4], bz = p[o + 5];
    const cx = p[o + 6] - bx, cy = p[o + 7] - by, cz = p[o + 8] - bz, ax = p[o] - bx, ay = p[o + 1] - by, az = p[o + 2] - bz;
    const x = f(cy * az - cz * ay), y = f(cz * ax - cx * az), z = f(cx * ay - cy * ax);
    const k = 1 / (Math.sqrt(x * x + y * y + z * z) || 1);
    for (let v = o; v < o + 9; v += 3) { out[v] = x * k; out[v + 1] = y * k; out[v + 2] = z * k; }
  }
  g.setAttribute('normal', new THREE.BufferAttribute(out, 3));
}

export function mergeAll(gs: THREE.BufferGeometry[]): THREE.BufferGeometry | null {
  const list = gs.filter((g) => g && g.getAttribute('position').count > 0);
  if (!list.length) return null;
  const g = mergeGeometries(list, false)!;
  const p = g.getAttribute('position');
  if (!g.index && p.array instanceof Float32Array && p.itemSize === 3) flatNormals(g); else g.computeVertexNormals();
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
