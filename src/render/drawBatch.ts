import * as THREE from 'three';

/**
 * One draw for many static meshes that share a material: their triangles sit once in a world-space buffer, and every
 * pass draws the ranges of the meshes that are visible in it with one WEBGL_multi_draw call. The meshes themselves stay
 * in the scene graph with their geometry (picking, colliders, layer switches, draw distances and the shadow policy all
 * go through them); src/render/sceneCull.ts only substitutes the draw. What a mesh contributes is exactly its own
 * triangles with its own material, so nothing looks different.
 *
 * The first range of a pass is a normal three draw of a view mesh (three binds the program, uniforms, state and vertex
 * array); the remaining ranges follow inside the same renderBufferDirect call (`installMultiDraw`), so whatever draws,
 * skips or draws twice with another material (src/render/compileGate.ts) does it to all ranges.
 * A batch merges its buffers in small steps (`warm`, a share per frame, driven by sceneCull.ts) and drops the CPU copy
 * once uploaded. What is seen before its batch is ready draws as separate meshes until then (`singles`, `settle`).
 * Big groups are split by place and LOD level, so what stays out of sight costs no memory, as with separate meshes.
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
  if (twin && (m.geometry.drawRange.start || m.geometry.drawRange.count !== Infinity)) return null; // (a changing part of it)
  if (twin) return ['baked', twin.uuid, m.receiveShadow ? 1 : 0, m.layers.mask, m.renderOrder].join('|');
  if (o.userData.collider === 'proxy' || o.parent?.name.startsWith('warm:')) return null; // never drawn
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
/**
 * Attributes that drop their CPU copy once uploaded (terrain normals, src/main.ts releaseAttributes): the batches take
 * that over, so a single draw of a member during the warm-up can't take away what the merge still has to read.
 */
const kept = new Map<THREE.BufferAttribute, { drop: () => void; users: number }>();
const noop = () => { /* taken over */ };

interface View { mesh: THREE.Mesh; starts: Int32Array; counts: Int32Array; keys: Uint32Array; n: number }
/** vertices handled between two looks at the clock */
const STEP = 8192;
const ID_BITS = 14, ID_MASK = (1 << ID_BITS) - 1, DIST_MAX = 2 ** (32 - ID_BITS) - 1;

export class DrawBatch {
  /** first index (or vertex) and count of each member */
  private readonly start: number[] = [];
  private readonly count: number[] = [];
  private geometry = new THREE.BufferGeometry();
  /** the merged buffers while `job` fills them */
  private readonly merged = new THREE.BufferGeometry();
  private readonly names: string[];
  private job: Generator<void, boolean> | null = null;
  /** merged, but nothing has drawn (so uploaded) it yet */
  private fresh = false;
  private box: THREE.Box3 | null = null;
  private far = 0;
  /** what each member number stands for: the members, then the aliases */
  private readonly objects: THREE.Object3D[];
  /** members that drew on their own before the merge */
  private readonly alone = new Set<BatchMesh>();
  private readonly views: View[] = [];
  /** GPU bytes, once merged */
  bytes = 0;
  readonly material: THREE.Material;
  /** draw the members one by one (comparison) */
  off = false;
  /** members gave up CPU copies of their vertices (terrain normals): only the batch can still draw them */
  sole = false;
  private built = false;
  private indexBytes: 2 | 4 = 4;

  readonly members: BatchMesh[];

  constructor(members: BatchMesh[]) {
    this.members = members;
    this.objects = [...members];
    this.names = Object.keys(members[0].geometry.attributes);
    const twin = (members[0] as unknown as THREE.InstancedMesh).isInstancedMesh ? batchTwins.get(members[0].material) : undefined;
    this.material = twin ?? members[0].material;
    if (twin) {
      for (const m of members as unknown as THREE.InstancedMesh[]) this.range((m.geometry.index ?? m.geometry.attributes.position).count * m.count);
    } else for (const m of members) {
      const g = m.geometry, total = g.index ? g.index.count : g.attributes.position.count, s = Math.min(g.drawRange.start, total);
      this.range(Math.min(g.drawRange.count, total - s));
    }
    for (const a of new Set(members.flatMap((m) => Object.values(m.geometry.attributes) as THREE.BufferAttribute[]))) {
      const k = kept.get(a);
      if (k) k.users++;
      else if (Object.hasOwn(a, 'onUploadCallback')) { kept.set(a, { drop: a.onUploadCallback, users: 1 }); a.onUploadCallback = noop; }
    }
    // stand-ins until the buffers are merged: three picks the program by the attributes
    for (const [k, a] of Object.entries(members[0].geometry.attributes)) this.geometry.setAttribute(k, new THREE.BufferAttribute(new Float32Array(a.itemSize), a.itemSize));
    if (twin || members[0].geometry.index) this.geometry.setIndex(new THREE.BufferAttribute(new Uint32Array(3), 1));
  }

  private range(count: number) {
    const n = this.start.length;
    this.start.push(n ? this.start[n - 1] + this.count[n - 1] : 0);
    this.count.push(count);
  }

  /**
   * Merge the members' vertices until performance.now() reaches `until`; true when that is done (or can't be: a member has
   * lost its CPU copy already, then they draw one by one).
   */
  warm(until = Infinity): boolean {
    if (this.built) return true;
    this.job ??= this.work();
    do { if (this.job.next().done) return true; } while (performance.now() < until);
    return false;
  }

  /** still to be merged, or to be uploaded */
  get waiting() { return !this.off && (!this.built || this.fresh); }
  get ready() { return this.built && !this.off; }

  /** A draw of nothing for the camera pass: three uploads the merged buffers with it. Null when they are up already. */
  touch(): THREE.Mesh | null {
    if (!this.fresh || this.off) return null;
    this.fresh = false;
    const v = this.view(0);
    v.n = 0;
    v.mesh.geometry.setDrawRange(0, 0);
    return v.mesh;
  }

  /** metres from which its members can show at all: a near level of a LOD only draws up to where the next one takes over */
  get reach(): number {
    if (this.far) return this.far;
    for (const m of this.members) {
      let d = Infinity;
      for (let c: THREE.Object3D = m, q = m.parent; q; c = q, q = q.parent) {
        const { isLOD, levels } = q as THREE.LOD;
        if (isLOD) d = Math.min(d, levels[levels.findIndex((l) => l.object === c) + 1]?.distance ?? Infinity);
      }
      this.far = Math.max(this.far, d);
    }
    return this.far;
  }

  /** metres from p to the box around the members */
  distance(p: THREE.Vector3): number {
    if (!this.box) {
      this.box = new THREE.Box3();
      const one = new THREE.Box3(), sph = new THREE.Sphere();
      for (const m of this.members) this.box.union(sph.copy(sphereOf(m)).applyMatrix4(m.matrixWorld).getBoundingBox(one));
    }
    return this.box.distanceToPoint(p);
  }

  /** member i as a mesh of its own, while the merge is still to do */
  single(i: number): THREE.Object3D {
    const o = this.objects[i] as BatchMesh, row = o.userData.archRow as number | undefined, g = o.geometry;
    this.alone.add(o);
    if (row !== undefined && !g.attributes.archRow) g.setAttribute('archRow', new THREE.BufferAttribute(new Uint16Array(g.attributes.position.count).fill(row), 1));
    return o;
  }

  /** The members visible in this pass, one by one, onto `out`. */
  singles(pass: number, out: THREE.Object3D[]) {
    const v = this.views[pass];
    for (let k = 0; k < v.n; k++) out.push(this.single(v.keys[k] & ID_MASK));
    v.n = 0;
  }

  /** Merged now: the buffers of members that drew on their own go. Between frames. */
  settle(): boolean {
    if (!this.built) return false;
    for (const m of this.alone) {
      m.geometry.dispose(); // (frees the buffers of the attributes it has now)
      if (!this.names.includes('archRow')) m.geometry.deleteAttribute('archRow');
    }
    this.alone.clear();
    return true;
  }

  /** the merge, in steps of about STEP vertices */
  private *work(): Generator<void, boolean> {
    const { members } = this;
    for (const m of members) for (const k of this.names) if (!(m.geometry.attributes[k] as THREE.BufferAttribute).array) { this.built = this.off = true; return false; }
    this.bytes = (members[0] as unknown as THREE.InstancedMesh).isInstancedMesh ? yield* this.bake(members as unknown as THREE.InstancedMesh[]) : yield* this.merge(members);
    this.geometry = this.merged;
    this.built = this.fresh = true;
    for (const v of this.views) if (v) this.adopt(v.mesh.geometry);
    // what drops its CPU copy once uploaded (terrain normals) is uploaded now, as part of the batch
    for (const a of new Set(members.flatMap((m) => Object.values(m.geometry.attributes) as THREE.BufferAttribute[]))) {
      const k = kept.get(a);
      if (!k || --k.users > 0) continue;
      kept.delete(a);
      k.drop.call(a);
      if (!a.array) this.sole = true;
    }
    return true;
  }

  private adopt(g: THREE.BufferGeometry) {
    g.setIndex(this.geometry.index);
    for (const [k, a] of Object.entries(this.geometry.attributes)) g.setAttribute(k, a);
  }

  private *merge(members: BatchMesh[]): Generator<void, number> {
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
      verts += win[i][1];
      if (g.index) indices += this.count[i];
    });
    let bytes = 0;
    const nm = new THREE.Matrix3();
    for (const name of this.names) {
      const a0 = first.attributes[name] as THREE.BufferAttribute, w = a0.itemSize;
      const out = new (a0.array.constructor as Float32ArrayConstructor)(verts * w);
      let o = 0, done = 0;
      for (let i = 0; i < members.length; i++) {
        const m = members[i];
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
          const q = nm.getNormalMatrix(m.matrixWorld).elements, one = a0.normalized ? (a0.array.BYTES_PER_ELEMENT === 2 ? 32767 : 127) : 1;
          for (let k = o, end = o + n * w; k < end; k += w) {
            const x = out[k], y = out[k + 1], z = out[k + 2];
            const X = q[0] * x + q[3] * y + q[6] * z, Y = q[1] * x + q[4] * y + q[7] * z, Z = q[2] * x + q[5] * y + q[8] * z;
            const l = one / (Math.hypot(X, Y, Z) || 1);
            out[k] = X * l; out[k + 1] = Y * l; out[k + 2] = Z * l;
          }
        }
        o += n * w;
        if ((done += n) >= STEP) { done = 0; yield; }
      }
      // (hero shells: their night-lighting row rides in the colour's spare component)
      const rows = name === 'color' && !this.names.includes('archRow') && members[0].userData.archRow !== undefined
        ? (vertex: Uint16Array) => { let v = 0; members.forEach((m, i) => { for (const end = v + win[i][1]; v < end; v++) vertex[v * 4 + 3] = m.userData.archRow; }); } : undefined;
      bytes += yield* this.put(name, out, w, a0.normalized, half(a0), rows);
    }
    if (indexed) {
      const idx = new Uint32Array(indices);
      let k = 0, v0 = 0, done = 0;
      for (let i = 0; i < members.length; i++) {
        const m = members[i];
        const src = m.geometry.index!.array, s = m.geometry.drawRange.start;
        for (let j = 0; j < this.count[i]; j++) idx[k++] = src[s + j] + v0;
        v0 += win[i][1];
        if ((done += this.count[i]) >= STEP) { done = 0; yield; }
      }
      bytes += this.putIndex(idx, verts);
    }
    return bytes;
  }

  /**
   * A merged attribute goes to the GPU in a compact format (8-bit normals, 16-bit colours, half-float flags) and its CPU
   * copy is dropped once uploaded: the members keep theirs for picking and collision, and never reach the GPU.
   */
  private *put(name: string, a: Float32Array, w: number, normalized: boolean, halves = false, rows?: (v: Uint16Array) => void): Generator<void, number> {
    let data: THREE.TypedArray = a, size = w, stride = w;
    const float = a.constructor === Float32Array;
    if (float && name === 'normal') {
      const o = new Int8Array((a.length / w) * 4);
      for (let i = 0, k = 0; i < a.length; i += w, k += 4) {
        for (let c = 0; c < 3; c++) o[k + c] = Math.round(a[i + c] * 127);
        if (k % (STEP * 4) === 0) yield;
      }
      data = o; stride = 4; size = 3; normalized = true;
    } else if (float && name === 'color' && w === 3 && (rows || a.every((x) => x >= 0 && x <= 1))) {
      const o = new Uint16Array((a.length / w) * 4);
      for (let i = 0, k = 0; i < a.length; i += w, k += 4) {
        for (let c = 0; c < w; c++) o[k + c] = Math.min(65535, Math.round(a[i + c] * 65535));
        if (k % (STEP * 4) === 0) yield;
      }
      rows?.(o);
      data = o; stride = 4; normalized = true; // (still three components for the shader: a fourth switches vertex alpha on)
    }
    const buf = new THREE.InterleavedBuffer(data, stride);
    if (halves) (buf as unknown as { isFloat16BufferAttribute: boolean }).isFloat16BufferAttribute = true; // (three reads the GL type here)
    buf.onUpload(() => { (buf as unknown as { array: null }).array = null; });
    this.merged.setAttribute(name, new THREE.InterleavedBufferAttribute(buf, size, 0, normalized));
    if (rows) this.merged.setAttribute('archRow', new THREE.InterleavedBufferAttribute(buf, 1, 3, false));
    return data.byteLength;
  }

  private putIndex(wide: Uint32Array, verts: number): number {
    const idx = verts < 65536 ? new Uint16Array(wide) : wide, a = new THREE.BufferAttribute(idx, 1);
    this.indexBytes = idx.BYTES_PER_ELEMENT as 2 | 4;
    a.onUpload(() => { (a as unknown as { array: null }).array = null; });
    this.merged.setIndex(a);
    return idx.byteLength;
  }

  /** Instances of small vertex-coloured parts (position, normal, colour), written out in world space. */
  private *bake(members: THREE.InstancedMesh[]): Generator<void, number> {
    let verts = 0, indices = 0;
    for (const m of members) {
      const w = welded(m.geometry);
      verts += (w.pos.length / 3) * m.count;
      indices += w.index.length * m.count;
    }
    const pos = new Float32Array(verts * 3), nrm = new Float32Array(verts * 3), col = new Float32Array(verts * 3), idx = new Uint32Array(indices);
    const mat = new THREE.Matrix4(), nm = new THREE.Matrix3(), tint = new THREE.Color(1, 1, 1);
    let v = 0, k = 0, done = 0;
    for (const m of members) {
      const w = welded(m.geometry), n = w.pos.length / 3;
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
        if ((done += n) >= STEP) { done = 0; yield; }
      }
    }
    let bytes = yield* this.put('position', pos, 3, false);
    bytes += yield* this.put('normal', nrm, 3, false);
    bytes += yield* this.put('color', col, 3, false);
    return bytes + this.putIndex(idx, verts);
  }

  /** The mesh the renderer compiles for (it stays in a hidden group: three compiles hidden objects too). */
  get stand(): THREE.Mesh { return this.view(0).mesh; }

  /** A further member `o` that draws the ranges of members a..b (consecutive); returns its number. Before the first pass. */
  alias(o: THREE.Object3D, a: number, b: number): number {
    this.objects.push(o);
    this.start.push(this.start[a]);
    this.count.push(this.start[b] + this.count[b] - this.start[a]);
    return this.start.length - 1;
  }

  private view(pass: number): View {
    const had = this.views[pass];
    if (had) return had;
    const m0 = this.members[0], g = new THREE.BufferGeometry();
    this.adopt(g);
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
    const v: View = { mesh, starts: new Int32Array(n), counts: new Int32Array(n), keys: new Uint32Array(n), n: 0 };
    this.views[pass] = v;
    ranges.set(mesh, (renderer) => this.rest(renderer, v));
    return v;
  }

  begin(pass: number) { this.view(pass).n = 0; }

  /** is any member visible in this pass? */
  shows(pass: number): boolean { return this.views[pass].n > 0; }

  /**
   * Member i is visible in this pass; d orders the camera pass's ranges (near first, so early-z works as with separate
   * meshes). Depth-only shadow passes keep buffer order, where more neighbours join into one range.
   */
  push(pass: number, i: number, d: number) {
    const v = this.views[pass];
    if (this.count[i]) v.keys[v.n++] = pass ? i : Math.min(DIST_MAX, Math.floor(Math.max(0, d) * 32)) * 2 ** ID_BITS + i;
  }

  /** The mesh to draw for this pass, or null when no member is visible. `dry`: nothing will really draw, don't merge.
   *  Otherwise what isn't merged yet is now (callers with a budget look at `ready` first). */
  end(pass: number, dry = false): THREE.Mesh | null {
    const v = this.views[pass];
    if (!v.n || (!this.built && !dry && !this.warm()) || (this.off && !dry)) return null;
    if (!dry) this.fresh = false;
    const { keys, starts, counts } = v;
    if (v.n > 1) keys.subarray(0, v.n).sort();
    for (let k = 0; k < v.n; k++) { const i = keys[k] & ID_MASK; starts[k] = this.start[i]; counts[k] = this.count[i]; }
    // neighbours in the buffer that are also neighbours in draw order become one range
    let n = 1;
    for (let k = 1; k < v.n; k++) {
      if (v.starts[n - 1] + v.counts[n - 1] === v.starts[k]) v.counts[n - 1] += v.counts[k];
      else { v.starts[n] = v.starts[k]; v.counts[n] = v.counts[k]; n++; }
    }
    v.n = n;
    v.mesh.geometry.setDrawRange(v.starts[0], v.counts[0]);
    if (this.geometry.index) for (let k = 1; k < n; k++) v.starts[k] *= this.indexBytes; // rest() wants byte offsets
    return v.mesh;
  }

  private rest(renderer: THREE.WebGLRenderer, v: View) {
    const n = v.n - 1;
    if (n < 1 || !this.built) return; // (the depth warm-up draws the stand-ins too, after a dry walk left ranges)
    const gl = renderer.getContext() as WebGL2RenderingContext;
    const ext = renderer.extensions.get('WEBGL_multi_draw') as WEBGL_multi_draw | null;
    const { starts, counts } = v, indexed = !!this.geometry.index, type = this.indexBytes === 2 ? gl.UNSIGNED_SHORT : gl.UNSIGNED_INT;
    let sum = 0;
    for (let k = 1; k <= n; k++) sum += counts[k];
    if (ext && indexed) ext.multiDrawElementsWEBGL(gl.TRIANGLES, counts, 1, type, starts, 1, n);
    else if (ext) ext.multiDrawArraysWEBGL(gl.TRIANGLES, starts, 1, counts, 1, n);
    else for (let k = 1; k <= n; k++) if (indexed) gl.drawElements(gl.TRIANGLES, counts[k], type, starts[k]); else gl.drawArrays(gl.TRIANGLES, starts[k], counts[k]);
    renderer.info.render.triangles += sum / 3;
  }
}

/** the ranges after the first of a view mesh, drawn with the state its own draw left bound */
const ranges = new WeakMap<THREE.Object3D, (renderer: THREE.WebGLRenderer) => void>();

/** Draw all ranges of a batch wherever three draws its view mesh. */
export function installMultiDraw(renderer: THREE.WebGLRenderer) {
  const direct = renderer.renderBufferDirect;
  renderer.renderBufferDirect = function (camera, scene, geometry, material, object, group) {
    direct.call(renderer, camera, scene, geometry, material, object, group);
    ranges.get(object)?.(renderer);
  };
}

const welds = new WeakMap<THREE.BufferGeometry, Welded>();
function welded(g: THREE.BufferGeometry): Welded {
  let w = welds.get(g);
  if (!w) welds.set(g, (w = weld(g)));
  return w;
}

interface Welded { pos: Float32Array; nrm: Float32Array; col: Float32Array; index: Uint32Array }
/** a small geometry as an index over its distinct (position, normal, colour) vertices */
function weld(g: THREE.BufferGeometry): Welded {
  const p = g.getAttribute('position'), n = g.getAttribute('normal'), c = g.getAttribute('color'), total = p.count;
  // nine numbers per vertex, compared at 1/10000, found through a hash table (first index + 1 per slot)
  const val = new Float32Array(total * 9), q = new Int32Array(total * 9), at = new Uint32Array(total), from = new Uint32Array(total);
  let bits = 4;
  while (1 << bits < total * 2) bits++;
  const table = new Uint32Array(1 << bits), mask = (1 << bits) - 1;
  let size = 0;
  for (let i = 0; i < total; i++) {
    const o = i * 9;
    val[o] = p.getX(i); val[o + 1] = p.getY(i); val[o + 2] = p.getZ(i);
    val[o + 3] = n ? n.getX(i) : 0; val[o + 4] = n ? n.getY(i) : 1; val[o + 5] = n ? n.getZ(i) : 0;
    val[o + 6] = c ? c.getX(i) : 1; val[o + 7] = c ? c.getY(i) : 1; val[o + 8] = c ? c.getZ(i) : 1;
    let h = 0;
    for (let k = 0; k < 9; k++) h = Math.imul(h ^ (q[o + k] = Math.round(val[o + k] * 1e4)), 0x9e3779b1) ^ (h >>> 15);
    let slot = (h ^ (h >>> 13)) & mask;
    for (;; slot = (slot + 1) & mask) {
      const w = table[slot];
      if (!w) { table[slot] = size + 1; from[size] = i; at[i] = size++; break; }
      const b = from[w - 1] * 9;
      let same = true;
      for (let k = 0; same && k < 9; k++) same = q[b + k] === q[o + k];
      if (same) { at[i] = w - 1; break; }
    }
  }
  const out: Welded = { pos: new Float32Array(size * 3), nrm: new Float32Array(size * 3), col: new Float32Array(size * 3), index: new Uint32Array(g.index ? g.index.count : total) };
  for (let i = 0; i < size; i++) for (let k = 0; k < 3; k++) {
    const o = from[i] * 9 + k;
    out.pos[i * 3 + k] = val[o]; out.nrm[i * 3 + k] = val[o + 3]; out.col[i * 3 + k] = val[o + 6];
  }
  for (let i = 0; i < out.index.length; i++) out.index[i] = at[g.index ? g.index.getX(i) : i];
  return out;
}

/** groups with more vertex data than this are split by place (metres) and LOD level */
const SPLIT_BYTES = 6 * 2 ** 20, REGION = 256;

const _c = new THREE.Vector3();
function sphereOf(o: BatchMesh): THREE.Sphere {
  const i = o as unknown as THREE.InstancedMesh, g = o.geometry;
  if (i.isInstancedMesh) { if (!i.boundingSphere) i.computeBoundingSphere(); return i.boundingSphere!; }
  if (!g.boundingSphere) g.computeBoundingSphere();
  return g.boundingSphere!;
}
function regionOf(o: BatchMesh): string {
  let level = 0;
  for (let c: THREE.Object3D = o, p = o.parent; p; c = p, p = p.parent) {
    if ((p as THREE.LOD).isLOD) { level = (p as THREE.LOD).levels.findIndex((l) => l.object === c); break; }
  }
  _c.copy(sphereOf(o).center).applyMatrix4(o.matrixWorld);
  return `${level}|${Math.floor(_c.x / REGION)}|${Math.floor(_c.z / REGION)}`;
}
const weight = (o: BatchMesh) => {
  const i = o as unknown as THREE.InstancedMesh, g = o.geometry;
  return i.isInstancedMesh ? g.attributes.position.count * i.count * 14 : Math.min(g.drawRange.count, g.attributes.position.count) * 36;
};

/** Group meshes by key; groups under `min` members stay single draws. */
export function buildBatches(leaves: THREE.Object3D[], min = 4): DrawBatch[] {
  const by = <T>(list: T[], key: (o: T) => string | null) => {
    const m = new Map<string, T[]>();
    for (const o of list) { const k = key(o); if (k) (m.get(k) ?? m.set(k, []).get(k)!).push(o); }
    return [...m.values()];
  };
  const out: DrawBatch[] = [];
  for (const l of by(leaves as BatchMesh[], batchKey)) {
    if (l.length < min) continue;
    const split = l.length > ID_MASK / 2 || l.reduce((n, o) => n + weight(o), 0) > SPLIT_BYTES;
    for (const part of split ? by(l, regionOf) : [l]) if (part.length > 1 && part.length < ID_MASK / 2) out.push(new DrawBatch(part));
  }
  return out;
}
