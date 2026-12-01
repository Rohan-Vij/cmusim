import * as THREE from 'three';

/**
 * Street-lamp / fixture registry for the pipeline's pooled point lights (contract C4).
 *
 * Lamps come only from scene metadata:
 *   - userData.lampHeads  on an InstancedMesh: object-space light positions, repeated per instance
 *                         (src/landscape/objects.ts)
 *   - userData.lightPoints on any Object3D: world-space points (src/render/archLighting.ts)
 *
 * The scene is walked only when asked (construction, 'cmusim:scene-changed', a change in the number
 * of top-level children, the first night frame) — never on a timer. The same walk hands every mesh
 * to `visit` (the pipeline adopts stray materials there), so there is exactly one traversal.
 *
 * nearest(): nearest-N by insertion into preallocated arrays (no per-call objects, no sort).
 */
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

  constructor(private readonly scene: THREE.Scene, private readonly visit?: (mesh: THREE.Mesh) => void) {
    addEventListener('cmusim:scene-changed', this.onChanged);
  }

  private readonly onChanged = () => { this.dirty = true; };

  dispose() {
    removeEventListener('cmusim:scene-changed', this.onChanged);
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
