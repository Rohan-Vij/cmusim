import * as THREE from 'three';

/**
 * Street-lamp / fixture registry for the pipeline's pooled point lights (contract C4).
 *
 * Lamps come only from scene metadata:
 *   - userData.lampHeads  on an InstancedMesh: object-space light positions, repeated per instance
 *                         (src/landscape/objects.ts)
 *   - userData.lightPoints on any Object3D: world-space points (src/render/archLighting.ts)
 *
 * The scene is walked only when asked (construction, 'cmusim:scene-changed', a top-level object with lamps
 * that came or went, the first night frame) — never on a timer. The same walk hands every mesh
 * to `visit` (the pipeline adopts stray materials there), so there is exactly one traversal.
 *
 * nearest(): nearest-N by insertion into preallocated arrays (no per-call objects, no sort).
 */
/** lamp pool bake: radius (m), head height above the ground (m), largest texture side (1 m texels) */
const POOL_R = 15, POOL_HEAD = 4.5, POOL_MAX = 2048;

export class LampRegistry {
  /** packed world positions x,y,z */
  positions = new Float32Array(0);
  count = 0;
  /** walks of the scene so far */
  scans = 0;
  /** a scan has happened while it was night (the 'first night frame' rescan is done) */
  nightScanned = false;
  dirty = true;
  private readonly m = new THREE.Matrix4();
  private readonly v = new THREE.Vector3();
  private bestD = new Float64Array(0);
  private bestI = new Int32Array(0);
  /** baked ground light pools (bakePools): texture and its world box (x0, z0, 1 / width, 1 / depth) */
  readonly poolMap = { texture: null as THREE.DataTexture | null, box: new THREE.Vector4() };
  private poolSig = -1;

  constructor(private readonly scene: THREE.Scene, private readonly visit?: (mesh: THREE.Mesh) => void) {
    addEventListener('cmusim:scene-changed', this.onChanged);
  }

  private readonly onChanged = () => { this.dirty = true; };

  dispose() {
    removeEventListener('cmusim:scene-changed', this.onChanged);
  }

  /** Does anything in these objects count as a lamp? */
  within(objects: THREE.Object3D[]): boolean {
    let found = false;
    for (const top of objects) top.traverse((o) => { if (o.userData.lightPoints || o.userData.lampHeads) found = true; });
    return found;
  }

  /** Walk the scene once: collect lamp positions and visit every mesh. */
  scan(night = false) {
    const out: number[] = [];
    const { m, v, visit } = this;
    this.scene.traverse((o) => {
      if (visit && (o as THREE.Mesh).isMesh) visit(o as THREE.Mesh);
      const pts = o.userData.lightPoints as THREE.Vector3[] | undefined;
      if (pts?.length) {
        for (const p of pts) out.push(p.x, p.y, p.z);
        return;
      }
      const heads = o.userData.lampHeads as THREE.Vector3[] | undefined;
      const im = o as THREE.InstancedMesh;
      if (!heads?.length || !im.isInstancedMesh) return;
      im.updateWorldMatrix(true, false);
      for (let i = 0; i < im.count; i++) {
        im.getMatrixAt(i, m);
        m.premultiply(im.matrixWorld);
        for (const h of heads) {
          v.copy(h).applyMatrix4(m);
          out.push(v.x, v.y, v.z);
        }
      }
    });
    this.positions = Float32Array.from(out);
    this.count = out.length / 3;
    this.scans++;
    this.dirty = false;
    if (night) this.nightScanned = true;
  }

  /**
   * Bake the ground light pools of every lamp into `map` (R8, 1 m texels over the lamps' bounds, sqrt-encoded
   * so the faint tails don't band): the irradiance of a point light HEAD m above the ground, normalised to 1
   * straight under it, summed and clamped. The ground shader adds it at night with one texture lookup
   * (CM_GROUND), so streets read with no real-time lights (low has none) and beyond the pooled ones.
   * Rebuilt only when the lamp set changes. Returns true when the map changed.
   */
  bakePools(): boolean {
    const p = this.positions, n = this.count;
    let sum = n;
    for (let i = 0; i < p.length; i++) sum = (sum * 31 + Math.round(p[i] * 4)) % 2147483647;
    if (sum === this.poolSig && this.poolMap.texture) return false;
    this.poolSig = sum;
    if (!n) { this.poolMap.box.set(0, 0, 0, 0); return true; }
    let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
    for (let i = 0; i < n; i++) {
      x0 = Math.min(x0, p[i * 3]); x1 = Math.max(x1, p[i * 3]);
      z0 = Math.min(z0, p[i * 3 + 2]); z1 = Math.max(z1, p[i * 3 + 2]);
    }
    x0 -= POOL_R + 2; z0 -= POOL_R + 2; x1 += POOL_R + 2; z1 += POOL_R + 2;
    const w = Math.min(POOL_MAX, Math.ceil(x1 - x0)), h = Math.min(POOL_MAX, Math.ceil(z1 - z0));
    const sx = w / (x1 - x0), sz = h / (z1 - z0);
    const acc = new Float32Array(w * h);
    const r = Math.ceil(POOL_R * Math.max(sx, sz)), h2 = POOL_HEAD * POOL_HEAD;
    for (let i = 0; i < n; i++) {
      const cx = (p[i * 3] - x0) * sx, cz = (p[i * 3 + 2] - z0) * sz;
      const ix = Math.floor(cx), iz = Math.floor(cz);
      for (let v = Math.max(0, iz - r); v <= Math.min(h - 1, iz + r); v++) {
        for (let u = Math.max(0, ix - r); u <= Math.min(w - 1, ix + r); u++) {
          const dx = (u + 0.5 - cx) / sx, dz = (v + 0.5 - cz) / sz, d2 = dx * dx + dz * dz;
          if (d2 >= POOL_R * POOL_R) continue;
          const e = (h2 / (d2 + h2)) ** 1.5;                       // cos / d² of a light HEAD m up, 1 below it
          const edge = 1 - d2 / (POOL_R * POOL_R);                 // smooth cut at POOL_R
          acc[v * w + u] += e * edge * edge;
        }
      }
    }
    const data = new Uint8Array(w * h);
    for (let i = 0; i < data.length; i++) data[i] = Math.round(Math.sqrt(Math.min(acc[i], 1)) * 255);
    this.poolMap.texture?.dispose();
    const t = new THREE.DataTexture(data, w, h, THREE.RedFormat, THREE.UnsignedByteType);
    t.magFilter = t.minFilter = THREE.LinearFilter;
    t.generateMipmaps = false;
    t.needsUpdate = true;
    this.poolMap.texture = t;
    // uv = (world x - x0, world z - z0) * (1 / extent)
    this.poolMap.box.set(x0, z0, 1 / (x1 - x0), 1 / (z1 - z0));
    return true;
  }

  /**
   * Indices of the `n` lamps nearest to (x, y, z), closest first, written into `idx`; squared
   * distances into `d2`. Returns how many were found (≤ n).
   */
  nearest(x: number, y: number, z: number, n: number, idx: Int32Array, d2: Float64Array): number {
    if (this.bestD.length < n) { this.bestD = new Float64Array(n); this.bestI = new Int32Array(n); }
    const bd = this.bestD, bi = this.bestI, p = this.positions;
    let found = 0;
    for (let i = 0, c = this.count; i < c; i++) {
      const dx = p[i * 3] - x, dy = p[i * 3 + 1] - y, dz = p[i * 3 + 2] - z;
      const d = dx * dx + dy * dy + dz * dz;
      if (found === n && d >= bd[n - 1]) continue;
      let j = found < n ? found++ : n - 1;
      while (j > 0 && bd[j - 1] > d) { bd[j] = bd[j - 1]; bi[j] = bi[j - 1]; j--; }
      bd[j] = d; bi[j] = i;
    }
    for (let k = 0; k < found; k++) { idx[k] = bi[k]; d2[k] = bd[k]; }
    return found;
  }
}
