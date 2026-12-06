import * as THREE from 'three';
import { MeshBVH, type ExtendedTriangle, type ShapecastIntersection } from 'three-mesh-bvh';

/**
 * ColliderSet: one MeshBVH per collision source ('procedural', 'landscape', 'bridges', 'railway', 'model:<osm>'),
 * queried in turn with AABB rejection. Adding or removing a hero rebuilds only that hero's body.
 *
 * Bodies are built from indexed geometry with bulk typed-array copies (quantized attributes are
 * dequantized in the copy loop; no de-indexing, no per-vertex getX), and off the main thread when
 * Workers are available (src/physics/bvhWorker.ts). A body that is still being built is skipped by
 * queries, so the player stands on the terrain alone until it is ready.
 *
 * Mesh flags:  userData.collider === false    never collides (glass you can walk through, foliage, LOD shells)
 *              userData.collider === 'proxy'  collision proxy: replaces the other meshes of its source
 */

/** A typed-array view of a (possibly interleaved, possibly normalized) attribute, for tight copy loops. */
export interface AttrView {
  array: ArrayLike<number>;
  stride: number;
  offset: number;
  /** multiply raw values by this (1 for float data) */
  scale: number;
  /** normalized signed integers clamp at -1 */
  signed: boolean;
  count: number;
}

export function attrView(attr: THREE.BufferAttribute | THREE.InterleavedBufferAttribute): AttrView {
  const inter = (attr as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute;
  const array = (inter ? (attr as THREE.InterleavedBufferAttribute).data.array : attr.array) as ArrayLike<number>;
  const stride = inter ? (attr as THREE.InterleavedBufferAttribute).data.stride : attr.itemSize;
  const offset = inter ? (attr as THREE.InterleavedBufferAttribute).offset : 0;
  let scale = 1, signed = false;
  if (attr.normalized) {
    if (array instanceof Int8Array) { scale = 1 / 127; signed = true; }
    else if (array instanceof Uint8Array || array instanceof Uint8ClampedArray) scale = 1 / 255;
    else if (array instanceof Int16Array) { scale = 1 / 32767; signed = true; }
    else if (array instanceof Uint16Array) scale = 1 / 65535;
    else if (array instanceof Int32Array) { scale = 1 / 2147483647; signed = true; }
    else if (array instanceof Uint32Array) scale = 1 / 4294967295;
  }
  return { array, stride, offset, scale, signed, count: attr.count };
}

/**
 * Append `m`-transformed positions of `attr` into `out` (xyz floats) starting at float offset `o`.
 * Dequantizes in the loop. Returns the new offset.
 */
export function copyPositions(attr: THREE.BufferAttribute | THREE.InterleavedBufferAttribute, m: THREE.Matrix4, out: Float32Array, o: number, box?: THREE.Box3): number {
  if (!(attr as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute && attr.array instanceof Float32Array && attr.itemSize === 3) {
    return copyFloat32(attr.array, attr.count, m, out, o, box);
  }
  const { array: a, stride, offset, scale, signed, count } = attrView(attr);
  const e = m.elements;
  let minX = Infinity, minY = Infinity, minZ = Infinity, maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
  for (let i = 0, s = offset; i < count; i++, s += stride) {
    let x = a[s] * scale, y = a[s + 1] * scale, z = a[s + 2] * scale;
    if (signed) { if (x < -1) x = -1; if (y < -1) y = -1; if (z < -1) z = -1; }
    const X = e[0] * x + e[4] * y + e[8] * z + e[12];
    const Y = e[1] * x + e[5] * y + e[9] * z + e[13];
    const Z = e[2] * x + e[6] * y + e[10] * z + e[14];
    out[o++] = X; out[o++] = Y; out[o++] = Z;
    if (X < minX) minX = X; if (X > maxX) maxX = X;
    if (Y < minY) minY = Y; if (Y > maxY) maxY = Y;
    if (Z < minZ) minZ = Z; if (Z > maxZ) maxZ = Z;
  }
  if (box && count) {
    box.min.set(Math.min(box.min.x, minX), Math.min(box.min.y, minY), Math.min(box.min.z, minZ));
    box.max.set(Math.max(box.max.x, maxX), Math.max(box.max.y, maxY), Math.max(box.max.z, maxZ));
  }
  return o;
}

/** copyPositions for plain Float32 xyz (the common case), kept monomorphic so it stays fast. */
function copyFloat32(a: Float32Array, count: number, m: THREE.Matrix4, out: Float32Array, o: number, box?: THREE.Box3): number {
  const e = m.elements;
  const e0 = e[0], e1 = e[1], e2 = e[2], e4 = e[4], e5 = e[5], e6 = e[6], e8 = e[8], e9 = e[9], e10 = e[10], e12 = e[12], e13 = e[13], e14 = e[14];
  let minX = Infinity, minY = Infinity, minZ = Infinity, maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
  for (let i = 0, s = 0; i < count; i++, s += 3) {
    const x = a[s], y = a[s + 1], z = a[s + 2];
    const X = e0 * x + e4 * y + e8 * z + e12;
    const Y = e1 * x + e5 * y + e9 * z + e13;
    const Z = e2 * x + e6 * y + e10 * z + e14;
    out[o++] = X; out[o++] = Y; out[o++] = Z;
    if (X < minX) minX = X; if (X > maxX) maxX = X;
    if (Y < minY) minY = Y; if (Y > maxY) maxY = Y;
    if (Z < minZ) minZ = Z; if (Z > maxZ) maxZ = Z;
  }
  if (box && count) {
    box.min.set(Math.min(box.min.x, minX), Math.min(box.min.y, minY), Math.min(box.min.z, minZ));
    box.max.set(Math.max(box.max.x, maxX), Math.max(box.max.y, maxY), Math.max(box.max.z, maxZ));
  }
  return o;
}

function copyIndex16(src: Uint16Array, out: Uint32Array, o: number, base: number) {
  for (let i = 0, c = src.length; i < c; i++) out[o + i] = src[i] + base;
}
function copyIndex32(src: Uint32Array, out: Uint32Array, o: number, base: number) {
  for (let i = 0, c = src.length; i < c; i++) out[o + i] = src[i] + base;
}
function sequentialIndex(out: Uint32Array, o: number, base: number, count: number) {
  for (let i = 0; i < count; i++) out[o + i] = base + i;
}

/** Collision source id of a mesh: its 'model:<osm>' ancestor, the procedural buildings, bridges or landscape. */
export function sourceIdOf(mesh: THREE.Object3D): string {
  for (let o: THREE.Object3D | null = mesh; o; o = o.parent) {
    if (o.name.startsWith('model:')) return o.name;
    if (o.name === 'buildings' && (o as THREE.Mesh).isMesh) return 'procedural';
    if (o.name === 'bridges') return 'bridges';
    if (o.name === 'railway') return 'railway';
    if (o.name.startsWith('stress')) return o.name;
  }
  return 'landscape';
}

/** Group collision meshes by source, honouring userData.collider (false: skip, 'proxy': replaces its source's other meshes). */
export function groupBySource(meshes: THREE.Mesh[]): Map<string, THREE.Mesh[]> {
  const groups = new Map<string, THREE.Mesh[]>();
  const proxied = new Set<string>();
  for (const m of meshes) {
    if (!m || m.userData.collider === false) continue;
    const id = sourceIdOf(m);
    if (m.userData.collider === 'proxy') proxied.add(id);
    (groups.get(id) ?? groups.set(id, []).get(id)!).push(m);
  }
  for (const id of proxied) groups.set(id, groups.get(id)!.filter((m) => m.userData.collider === 'proxy'));
  return groups;
}

interface Range { mesh: THREE.Mesh; vertexStart: number; vertexCount: number }
interface Body {
  id: string;
  bvh: MeshBVH | null;
  box: THREE.Box3;
  tris: number;
  ranges: Range[];
  /** bumps when the body is replaced, so a late worker result for an old version is dropped */
  version: number;
}

export interface ColliderHit extends THREE.Intersection {
  /** the body (source id) the hit belongs to */
  cmBody?: string;
}

export type ShapecastCallbacks = {
  intersectsBounds: (box: THREE.Box3, isLeaf: boolean, score: number | undefined, depth: number, nodeIndex: number) => ShapecastIntersection | boolean;
  intersectsTriangle?: (triangle: ExtendedTriangle, triangleIndex: number, contained: boolean, depth: number) => boolean | void;
};

/** What Player needs from a collider (MeshBVH satisfies it too). */
export interface Collider {
  raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number): THREE.Intersection | null;
  shapecast(callbacks: ShapecastCallbacks): boolean;
}

type BuildFn = (position: Float32Array, index: Uint32Array | Uint16Array) => Promise<MeshBVH>;
let workerBuild: BuildFn | null | undefined;

/** Lazily start the BVH worker pool; null when Workers are unavailable. */
function getWorkerBuild(): BuildFn | null {
  if (workerBuild !== undefined) return workerBuild;
  workerBuild = null;
  if (typeof Worker === 'undefined') return null;
  try {
    const size = Math.max(1, Math.min(2, (navigator.hardwareConcurrency || 2) - 1));
    const pool: Worker[] = [];
    for (let i = 0; i < size; i++) pool.push(new Worker(new URL('./bvhWorker.ts', import.meta.url), { type: 'module' }));
    const jobs = new Map<number, { res: (b: MeshBVH) => void; rej: (e: unknown) => void; geo: THREE.BufferGeometry }>();
    let next = 0;
    const onMessage = (e: MessageEvent) => {
      const { id, position, serialized, error } = e.data;
      const job = jobs.get(id);
      if (!job) return;
      jobs.delete(id);
      if (error) { job.rej(new Error(error)); return; }
      job.geo.setAttribute('position', new THREE.BufferAttribute(position as Float32Array, 3));
      job.res(MeshBVH.deserialize(serialized, job.geo, { setIndex: true }));
    };
    const onError = (e: ErrorEvent) => {
      // a broken worker (e.g. blocked by CSP): fail the outstanding jobs, build the rest synchronously
      workerBuild = null;
      for (const j of jobs.values()) j.rej(e.error ?? new Error(e.message));
      jobs.clear();
    };
    for (const w of pool) { w.onmessage = onMessage; w.onerror = onError; }
    workerBuild = (position, index) => new Promise<MeshBVH>((res, rej) => {
      const id = next++;
      jobs.set(id, { res, rej, geo: new THREE.BufferGeometry() });
      pool[id % pool.length].postMessage({ id, position, index }, [position.buffer, index.buffer]);
    });
  } catch {
    workerBuild = null;
  }
  return workerBuild;
}

export interface AddOptions {
  /** build on the calling thread (default: a worker when available) */
  sync?: boolean;
}

export class ColliderSet implements Collider {
  readonly isColliderSet = true;
  private readonly bodies: Body[] = [];
  private readonly jobs = new Set<Promise<void>>();
  private buildMs = 0;
  private readonly tmp = new THREE.Vector3();

  /** Add (or replace) a source. Resolves when its BVH is ready. */
  add(id: string, meshes: THREE.Mesh[], opts: AddOptions = {}): Promise<void> {
    const prev = this.bodies.find((b) => b.id === id);
    const body: Body = prev ?? { id, bvh: null, box: new THREE.Box3(), tris: 0, ranges: [], version: 0 };
    body.version++;
    body.bvh = null;
    if (!prev) this.bodies.push(body);
    const t0 = performance.now();
    const built = buildArrays(meshes, body);
    if (!built) { this.remove(id); return Promise.resolve(); }
    const version = body.version;
    const build = opts.sync ? null : getWorkerBuild();
    if (!build) {
      body.bvh = new MeshBVH(geometryOf(built.position, built.index));
      this.buildMs += performance.now() - t0;
      return Promise.resolve();
    }
    this.buildMs += performance.now() - t0;
    const current = () => body.version === version && this.bodies.includes(body);
    const job = build(built.position, built.index)
      .then((bvh) => { if (current()) body.bvh = bvh; }, () => {
        // the worker failed after the buffers were transferred to it: copy again and build here
        if (!current()) return;
        const again = buildArrays(meshes, body);
        if (again) body.bvh = new MeshBVH(geometryOf(again.position, again.index));
      })
      .finally(() => this.jobs.delete(job));
    this.jobs.add(job);
    return job;
  }

  remove(id: string) {
    const i = this.bodies.findIndex((b) => b.id === id);
    if (i >= 0) { this.bodies[i].version++; this.bodies.splice(i, 1); }
  }

  has(id: string) { return this.bodies.some((b) => b.id === id); }

  /** Resolves once every pending body is built. */
  get ready(): Promise<void> {
    return this.jobs.size ? Promise.all([...this.jobs]).then(() => this.ready) : Promise.resolve();
  }

  /**
   * Nearest hit over all ready bodies (optionally only those whose id passes `filter`).
   * The hit carries `cmBody` (see bodyAt).
   */
  raycastFirst(ray: THREE.Ray, side: THREE.Side = THREE.FrontSide, near = 0, far = Infinity, filter?: (id: string) => boolean): ColliderHit | null {
    let best: ColliderHit | null = null;
    let bestD = far;
    for (const b of this.bodies) {
      if (!b.bvh || (filter && !filter(b.id))) continue;
      // AABB rejection: no hit possible, or the box starts beyond the best hit so far
      if (!b.box.containsPoint(ray.origin)) {
        const entry = ray.intersectBox(b.box, this.tmp);
        if (!entry || entry.distanceTo(ray.origin) > bestD) continue;
      }
      const hit = b.bvh.raycastFirst(ray, side, near, bestD) as ColliderHit | null;
      if (hit && hit.distance <= bestD) { best = hit; bestD = hit.distance; hit.cmBody = b.id; }
    }
    return best;
  }

  /** MeshBVH-style shapecast over all ready bodies whose box passes intersectsBounds. */
  shapecast(callbacks: ShapecastCallbacks): boolean {
    for (const b of this.bodies) {
      if (!b.bvh) continue;
      if (!callbacks.intersectsBounds(b.box, false, undefined, 0, 0)) continue;
      if (b.bvh.shapecast(callbacks)) return true;
    }
    return false;
  }

  /** Source id of a hit returned by raycastFirst. */
  bodyAt(hit: ColliderHit | null | undefined): string | null {
    return hit?.cmBody ?? null;
  }

  /** The source mesh and its vertex index for a hit (first corner of the hit triangle). */
  sourceAt(hit: ColliderHit | null | undefined): { id: string; mesh: THREE.Mesh; vertex: number } | null {
    if (!hit?.cmBody || !hit.face) return null;
    const b = this.bodies.find((x) => x.id === hit.cmBody);
    if (!b) return null;
    const v = hit.face.a;
    for (const r of b.ranges) if (v >= r.vertexStart && v < r.vertexStart + r.vertexCount) return { id: b.id, mesh: r.mesh, vertex: v - r.vertexStart };
    return null;
  }

  stats() {
    let tris = 0, pending = 0;
    for (const b of this.bodies) { tris += b.tris; if (!b.bvh) pending++; }
    return { bodies: this.bodies.length, ids: this.bodies.map((b) => b.id), tris, pending, buildMs: +this.buildMs.toFixed(1) };
  }
}

function geometryOf(position: Float32Array, index: Uint32Array | Uint16Array): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(position, 3));
  g.setIndex(new THREE.BufferAttribute(index, 1));
  return g;
}

const _m = new THREE.Matrix4(), _im = new THREE.Matrix4();

/** World-space positions + index of a source's meshes (instanced meshes expand per instance). */
function buildArrays(meshes: THREE.Mesh[], body: Body): { position: Float32Array; index: Uint32Array } | null {
  let verts = 0, idx = 0;
  for (const m of meshes) {
    const g = m.geometry, p = g?.getAttribute('position');
    if (!p) continue;
    const n = (m as THREE.InstancedMesh).isInstancedMesh ? (m as THREE.InstancedMesh).count : 1;
    verts += p.count * n;
    idx += (g.index ? g.index.count : p.count - (p.count % 3)) * n;
  }
  if (!idx) return null;
  const position = new Float32Array(verts * 3);
  const index = new Uint32Array(idx);
  body.box.makeEmpty();
  body.ranges = [];
  let vo = 0, io = 0;
  for (const m of meshes) {
    const g = m.geometry, p = g?.getAttribute('position') as THREE.BufferAttribute | undefined;
    if (!p) continue;
    m.updateWorldMatrix(true, false);
    const inst = (m as THREE.InstancedMesh).isInstancedMesh ? (m as THREE.InstancedMesh) : null;
    const n = inst ? inst.count : 1;
    const start = vo;
    for (let k = 0; k < n; k++) {
      if (inst) { inst.getMatrixAt(k, _im); _m.multiplyMatrices(m.matrixWorld, _im); } else _m.copy(m.matrixWorld);
      const base = vo;
      copyPositions(p, _m, position, base * 3, body.box);
      if (g.index) {
        const src = g.index.array;
        if (src instanceof Uint16Array) copyIndex16(src, index, io, base);
        else if (src instanceof Uint32Array) copyIndex32(src, index, io, base);
        else for (let i = 0, c = g.index.count; i < c; i++) index[io + i] = src[i] + base;
        io += g.index.count;
      } else {
        const c = p.count - (p.count % 3);
        sequentialIndex(index, io, base, c);
        io += c;
      }
      vo += p.count;
    }
    body.ranges.push({ mesh: m, vertexStart: start, vertexCount: vo - start });
  }
  body.tris = idx / 3;
  return { position, index };
}
