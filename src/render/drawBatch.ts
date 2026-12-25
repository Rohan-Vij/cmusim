import * as THREE from 'three';

/**
 * One draw for many static meshes that share a material: their triangles sit once in a world-space buffer, and every
 * pass draws the ranges of the meshes that are visible in it with one WEBGL_multi_draw call. The meshes themselves stay
 * in the scene graph with their geometry (picking, colliders, layer switches, draw distances and the shadow policy all
 * go through them); src/render/sceneCull.ts only substitutes the draw. What a mesh contributes is exactly its own
 * triangles with its own material, so nothing looks different.
 *
 * The first range of a pass is a normal three draw of a view mesh (three binds the program, uniforms, state and vertex
 * array); the remaining ranges follow in its onAfterRender / onAfterShadow, while all of that is still bound.
 * Instanced meshes join in when their material has a twin (`batchTwins`, the same look for plain meshes): their instances
 * are baked into the buffer, welded and quantized.
 * Each pass has its own view mesh, because three makes the camera's render list before it draws the shadow cascades.
 */

export type BatchMesh = THREE.Mesh<THREE.BufferGeometry, THREE.Material>;

/** instanced material -> an equal material for the baked, non-instanced draw (three keys programs on instancing) */
export const batchTwins = new WeakMap<THREE.Material, THREE.Material>();

const half = (a: unknown) => !!(a as { isFloat16BufferAttribute?: boolean }).isFloat16BufferAttribute;
const attrKey = (g: THREE.BufferGeometry) => Object.keys(g.attributes).sort()
  .map((k) => { const a = g.attributes[k]; return `${k}:${a.itemSize}:${a.normalized ? 1 : 0}:${a.array?.constructor.name}:${half(a) ? 'h' : ''}`; }).join();

const base = THREE.Object3D.prototype;

/** Meshes with equal keys can share a batch; null = draws on its own. */
export function batchKey(o: THREE.Object3D): string | null {
  const m = o as BatchMesh;
  const twin = (o as THREE.InstancedMesh).isInstancedMesh && !Array.isArray(m.material) && !o.userData.noBatch ? batchTwins.get(m.material) : undefined;
  if (twin) return ['baked', twin.uuid, m.receiveShadow ? 1 : 0, m.layers.mask, m.renderOrder].join('|');
  if (!m.isMesh || (o as THREE.InstancedMesh).isInstancedMesh || (o as THREE.SkinnedMesh).isSkinnedMesh || (o as THREE.BatchedMesh).isBatchedMesh) return null;
  if (Array.isArray(m.material) || o.userData.noBatch || o.children.length) return null;
  const mat = m.material, g = m.geometry;
  // foliage sways by its height above the object origin; transparent meshes are sorted one by one
  if (mat.transparent || mat.userData.cmKind === 'foliage' || !mat.visible) return null;
  if (m.onBeforeRender !== base.onBeforeRender || m.onAfterRender !== base.onAfterRender || m.onBeforeShadow !== base.onBeforeShadow || m.onAfterShadow !== base.onAfterShadow) return null;
  if (m.customDepthMaterial || g.groups.length || Object.keys(g.morphAttributes).length || (g as THREE.InstancedBufferGeometry).isInstancedBufferGeometry) return null;
  for (const a of Object.values(g.attributes)) if (!(a as THREE.BufferAttribute).array || !(a as THREE.BufferAttribute).isBufferAttribute || (a as THREE.InstancedBufferAttribute).isInstancedBufferAttribute) return null;
  if (m.matrixWorld.determinant() <= 0) return null;
  return [mat.uuid, g.index ? 'i' : 'n', m.receiveShadow ? 1 : 0, m.layers.mask, m.renderOrder, attrKey(g)].join('|');
}

/** starts, counts: the ranges of this frame; ids, keys: the visible members (camera pass: distance above ID_BITS) */
interface View { mesh: THREE.Mesh; starts: Int32Array; counts: Int32Array; keys: Uint32Array; n: number; primed: boolean }
const ID_BITS = 14, ID_MASK = (1 << ID_BITS) - 1, DIST_MAX = 2 ** (32 - ID_BITS) - 1;

export class DrawBatch {
  /** first index (or vertex) and count of each member */
  private readonly start: number[] = [];
  private readonly count: number[] = [];
  private readonly geometry = new THREE.BufferGeometry();
  private readonly views: View[] = [];
  readonly bytes: number;
  readonly material: THREE.Material;
  /** draw the members one by one (comparison) */
  off = false;
  /** members gave up CPU copies of their vertices (terrain normals): only the batch can still draw them */
  sole = false;

  constructor(readonly members: BatchMesh[]) {
    const twin = (members[0] as unknown as THREE.InstancedMesh).isInstancedMesh ? batchTwins.get(members[0].material) : undefined;
    this.material = twin ?? members[0].material;
    if (twin) { this.bytes = this.bake(members as unknown as THREE.InstancedMesh[]); return; }
    const first = members[0].geometry, indexed = !!first.index;
    // vertex window of each member: its whole attribute, or (non-indexed draw ranges of a shared buffer) just its range
    const win = members.map((m) => {
      const g = m.geometry, total = g.attributes.position.count;
      if (indexed) return [0, total];
      const s = Math.min(g.drawRange.start, total);
      return [s, Math.min(g.drawRange.count, total - s)];
    });
    let verts = 0, indices = 0;
    members.forEach((m, i) => {
      const g = m.geometry;
      const n = indexed ? Math.min(g.drawRange.count, g.index!.count - g.drawRange.start) : win[i][1];
      this.start[i] = indexed ? indices : verts;
      this.count[i] = n;
      verts += win[i][1];
      indices += n;
    });
    let bytes = 0;
    const nm = new THREE.Matrix3();
    for (const name of Object.keys(first.attributes)) {
      const a0 = first.attributes[name] as THREE.BufferAttribute, w = a0.itemSize;
      const out = new (a0.array.constructor as Float32ArrayConstructor)(verts * w);
      let o = 0;
      members.forEach((m, i) => {
        const src = (m.geometry.attributes[name] as THREE.BufferAttribute).array as Float32Array, [s, n] = win[i];
        out.set(src.subarray(s * w, (s + n) * w), o);
        const e = m.matrixWorld.elements;
        if (name === 'position') {
          for (let k = o, end = o + n * 3; k < end; k += 3) {
            const x = out[k], y = out[k + 1], z = out[k + 2];
            out[k] = e[0] * x + e[4] * y + e[8] * z + e[12];
            out[k + 1] = e[1] * x + e[5] * y + e[9] * z + e[13];
            out[k + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
          }
        } else if (name === 'normal' && !(e[0] === 1 && e[5] === 1 && e[10] === 1)) {
          const q = nm.getNormalMatrix(m.matrixWorld).elements, one = a0.normalized ? 127 : 1;
          for (let k = o, end = o + n * w; k < end; k += w) {
            const x = out[k], y = out[k + 1], z = out[k + 2];
            const X = q[0] * x + q[3] * y + q[6] * z, Y = q[1] * x + q[4] * y + q[7] * z, Z = q[2] * x + q[5] * y + q[8] * z;
            const l = one / (Math.hypot(X, Y, Z) || 1);
            out[k] = X * l; out[k + 1] = Y * l; out[k + 2] = Z * l;
          }
        }
        o += n * w;
      });
      // (hero shells: their night-lighting row rides in the colour's spare component)
      const rows = name === 'color' && first.attributes.archRow === undefined && members[0].userData.archRow !== undefined
        ? (vertex: Uint16Array) => { let v = 0; members.forEach((m, i) => { for (const end = v + win[i][1]; v < end; v++) vertex[v * 4 + 3] = m.userData.archRow; }); } : undefined;
      bytes += this.put(name, out, w, a0.normalized, half(a0), rows);
    }
    if (indexed) {
      const idx = new Uint32Array(indices);
      let k = 0, v0 = 0;
      members.forEach((m, i) => {
        const src = m.geometry.index!.array, s = m.geometry.drawRange.start;
        for (let j = 0; j < this.count[i]; j++) idx[k++] = src[s + j] + v0;
        v0 += win[i][1];
      });
      bytes += this.putIndex(idx);
    }
    this.bytes = bytes;
  }

  /**
   * A merged attribute goes to the GPU in a compact format (8-bit normals, 16-bit colours, half-float flags) and its CPU
   * copy is dropped once uploaded: the members keep theirs for picking and collision, and never reach the GPU.
   */
  private put(name: string, a: Float32Array, w: number, normalized: boolean, halves = false, rows?: (v: Uint16Array) => void): number {
    let data: THREE.TypedArray = a, size = w, stride = w;
    const float = a.constructor === Float32Array;
    if (float && name === 'normal') {
      const o = new Int8Array((a.length / w) * 4);
      for (let i = 0, k = 0; i < a.length; i += w, k += 4) for (let c = 0; c < 3; c++) o[k + c] = Math.round(a[i + c] * 127);
      data = o; stride = 4; size = 3; normalized = true;
    } else if (float && name === 'color' && w === 3 && (rows || a.every((x) => x >= 0 && x <= 1))) {
      const o = new Uint16Array((a.length / w) * 4);
      for (let i = 0, k = 0; i < a.length; i += w, k += 4) for (let c = 0; c < w; c++) o[k + c] = Math.min(65535, Math.round(a[i + c] * 65535));
      rows?.(o);
      data = o; stride = 4; normalized = true; // (still three components for the shader: a fourth switches vertex alpha on)
    }
    const buf = new THREE.InterleavedBuffer(data, stride);
    if (halves) (buf as unknown as { isFloat16BufferAttribute: boolean }).isFloat16BufferAttribute = true; // (three reads the GL type here)
    buf.onUpload(() => { (buf as unknown as { array: null }).array = null; });
    this.geometry.setAttribute(name, new THREE.InterleavedBufferAttribute(buf, size, 0, normalized));
    if (rows) this.geometry.setAttribute('archRow', new THREE.InterleavedBufferAttribute(buf, 1, 3, false));
    return data.byteLength;
  }

  private putIndex(idx: Uint32Array): number {
    const a = new THREE.BufferAttribute(idx, 1);
    a.onUpload(() => { (a as unknown as { array: null }).array = null; });
    this.geometry.setIndex(a);
    return idx.byteLength;
  }

  /** Instances of small vertex-coloured parts (position, normal, colour), written out in world space. */
  private bake(members: THREE.InstancedMesh[]): number {
    const parts = new Map<THREE.BufferGeometry, Welded>();
    let verts = 0, indices = 0;
    for (const m of members) {
      let w = parts.get(m.geometry);
      if (!w) parts.set(m.geometry, (w = weld(m.geometry)));
      this.start.push(indices);
      this.count.push(w.index.length * m.count);
      verts += (w.pos.length / 3) * m.count;
      indices += w.index.length * m.count;
    }
    const pos = new Float32Array(verts * 3), nrm = new Float32Array(verts * 3), col = new Float32Array(verts * 3), idx = new Uint32Array(indices);
    const mat = new THREE.Matrix4(), nm = new THREE.Matrix3(), tint = new THREE.Color(1, 1, 1);
    let v = 0, k = 0;
    for (const m of members) {
      const w = parts.get(m.geometry)!, n = w.pos.length / 3;
      for (let i = 0; i < m.count; i++) {
        m.getMatrixAt(i, mat);
        mat.premultiply(m.matrixWorld);
        const e = mat.elements, q = nm.getNormalMatrix(mat).elements;
        if (m.instanceColor) m.getColorAt(i, tint);
        for (let j = 0, a = 0; j < n; j++, a += 3) {
          const o = (v + j) * 3;
          const x = w.pos[a], y = w.pos[a + 1], z = w.pos[a + 2], X = w.nrm[a], Y = w.nrm[a + 1], Z = w.nrm[a + 2];
          pos[o] = e[0] * x + e[4] * y + e[8] * z + e[12];
          pos[o + 1] = e[1] * x + e[5] * y + e[9] * z + e[13];
          pos[o + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
          const nx = q[0] * X + q[3] * Y + q[6] * Z, ny = q[1] * X + q[4] * Y + q[7] * Z, nz = q[2] * X + q[5] * Y + q[8] * Z;
          const l = 1 / (Math.hypot(nx, ny, nz) || 1);
          nrm[o] = nx * l; nrm[o + 1] = ny * l; nrm[o + 2] = nz * l;
          col[o] = w.col[a] * tint.r; col[o + 1] = w.col[a + 1] * tint.g; col[o + 2] = w.col[a + 2] * tint.b;
        }
        for (let j = 0; j < w.index.length; j++) idx[k++] = w.index[j] + v;
        v += n;
      }
    }
    return this.put('position', pos, 3, false) + this.put('normal', nrm, 3, false) + this.put('color', col, 3, false) + this.putIndex(idx);
  }

  /** The mesh the renderer compiles for (it stays in a hidden group: three compiles hidden objects too). */
  get stand(): THREE.Mesh { return this.view(0).mesh; }

  /** A further member that draws the ranges of members a..b (consecutive); returns its number. Before the first pass. */
  alias(a: number, b: number): number {
    this.start.push(this.start[a]);
    this.count.push(this.start[b] + this.count[b] - this.start[a]);
    return this.start.length - 1;
  }

  private view(pass: number): View {
    const had = this.views[pass];
    if (had) return had;
    const m0 = this.members[0], g = new THREE.BufferGeometry();
    g.setIndex(this.geometry.index);
    for (const [k, a] of Object.entries(this.geometry.attributes)) g.setAttribute(k, a);
    g.boundingSphere = new THREE.Sphere(); // never tested (frustumCulled = false); three only sorts by its centre
    const mesh = new THREE.Mesh(g, this.material);
    mesh.name = `batch:${m0.name.split(':').slice(0, 2).join(':')}`;
    mesh.matrixAutoUpdate = false;
    mesh.frustumCulled = false;
    mesh.castShadow = true;
    mesh.receiveShadow = m0.receiveShadow;
    mesh.renderOrder = m0.renderOrder;
    mesh.layers.mask = m0.layers.mask;
    const n = this.start.length;
    const v: View = { mesh, starts: new Int32Array(n), counts: new Int32Array(n), keys: new Uint32Array(n), n: 0, primed: false };
    this.views[pass] = v;
    const rest = (renderer: THREE.WebGLRenderer) => this.rest(renderer, v);
    mesh.onAfterRender = rest;
    mesh.onAfterShadow = rest;
    return v;
  }

  begin(pass: number) { this.view(pass).n = 0; }

  /**
   * Member i is visible in this pass; d orders the camera pass's ranges (near first, so early-z works as with separate
   * meshes). Depth-only shadow passes keep buffer order, where more neighbours join into one range.
   */
  push(pass: number, i: number, d: number) {
    const v = this.views[pass];
    if (this.count[i]) v.keys[v.n++] = pass ? i : Math.min(DIST_MAX, Math.floor(Math.max(0, d) * 32)) * 2 ** ID_BITS + i;
  }

  /** The mesh to draw for this pass, or null when no member is visible. */
  end(pass: number): THREE.Mesh | null {
    const v = this.views[pass];
    if (!v.primed) { v.primed = true; if (!v.n) this.push(pass, 0, 0); } // the first pass uploads the buffers (warm-up frame)
    if (!v.n) return null;
    const { keys, starts, counts } = v;
    if (pass === 0 && v.n > 1) keys.subarray(0, v.n).sort();
    for (let k = 0; k < v.n; k++) { const i = keys[k] & ID_MASK; starts[k] = this.start[i]; counts[k] = this.count[i]; }
    // neighbours in the buffer that are also neighbours in draw order become one range
    let n = 1;
    for (let k = 1; k < v.n; k++) {
      if (v.starts[n - 1] + v.counts[n - 1] === v.starts[k]) v.counts[n - 1] += v.counts[k];
      else { v.starts[n] = v.starts[k]; v.counts[n] = v.counts[k]; n++; }
    }
    v.n = n;
    v.mesh.geometry.setDrawRange(v.starts[0], v.counts[0]);
    if (this.geometry.index) for (let k = 1; k < n; k++) v.starts[k] *= 4; // rest() wants byte offsets
    return v.mesh;
  }

  private rest(renderer: THREE.WebGLRenderer, v: View) {
    const n = v.n - 1;
    if (n < 1) return;
    const gl = renderer.getContext() as WebGL2RenderingContext;
    const ext = renderer.extensions.get('WEBGL_multi_draw') as WEBGL_multi_draw | null;
    const { starts, counts } = v, indexed = !!this.geometry.index;
    let sum = 0;
    for (let k = 1; k <= n; k++) sum += counts[k];
    if (ext && indexed) ext.multiDrawElementsWEBGL(gl.TRIANGLES, counts, 1, gl.UNSIGNED_INT, starts, 1, n);
    else if (ext) ext.multiDrawArraysWEBGL(gl.TRIANGLES, starts, 1, counts, 1, n);
    else for (let k = 1; k <= n; k++) if (indexed) gl.drawElements(gl.TRIANGLES, counts[k], gl.UNSIGNED_INT, starts[k]); else gl.drawArrays(gl.TRIANGLES, starts[k], counts[k]);
    renderer.info.render.triangles += sum / 3;
  }
}

interface Welded { pos: number[]; nrm: number[]; col: number[]; index: number[] }
/** a small geometry as an index over its distinct (position, normal, colour) vertices */
function weld(g: THREE.BufferGeometry): Welded {
  const p = g.getAttribute('position'), n = g.getAttribute('normal'), c = g.getAttribute('color');
  const out: Welded = { pos: [], nrm: [], col: [], index: [] }, seen = new Map<string, number>(), at = new Int32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const v = [p.getX(i), p.getY(i), p.getZ(i), n ? n.getX(i) : 0, n ? n.getY(i) : 1, n ? n.getZ(i) : 0, c ? c.getX(i) : 1, c ? c.getY(i) : 1, c ? c.getZ(i) : 1];
    const key = v.map((x) => Math.round(x * 1e4)).join();
    let k = seen.get(key);
    if (k === undefined) {
      seen.set(key, (k = seen.size));
      out.pos.push(v[0], v[1], v[2]); out.nrm.push(v[3], v[4], v[5]); out.col.push(v[6], v[7], v[8]);
    }
    at[i] = k;
  }
  if (g.index) for (let i = 0; i < g.index.count; i++) out.index.push(at[g.index.getX(i)]);
  else for (let i = 0; i < p.count; i++) out.index.push(at[i]);
  return out;
}

/** Group meshes by key; groups under `min` members stay single draws. */
export function buildBatches(leaves: THREE.Object3D[], min = 4): DrawBatch[] {
  const groups = new Map<string, BatchMesh[]>();
  for (const o of leaves) {
    const k = batchKey(o);
    if (k) (groups.get(k) ?? groups.set(k, []).get(k)!).push(o as BatchMesh);
  }
  return [...groups.values()].filter((l) => l.length >= min && l.length < ID_MASK / 2).map((l) => new DrawBatch(l));
}
