import * as THREE from 'three';

/** Matrix columns at d[o..o+15]: origin, forward (hx, hy) with slopes ahead (gf) and to the right (gr), scale. */
export function basis(d: Float32Array, o: number, x: number, y: number, z: number, hx: number, hy: number, gf: number, gr: number, sx: number, sy: number, sz: number) {
  // forward F, right R (made square to F), up = R x F
  const lf = 1 / Math.sqrt(1 + gf * gf), fx = hx * lf, fy = gf * lf, fz = -hy * lf;
  let rx = hy, ry = gr, rz = hx;
  const k = rx * fx + ry * fy + rz * fz;
  rx -= fx * k; ry -= fy * k; rz -= fz * k;
  const lr = 1 / Math.sqrt(rx * rx + ry * ry + rz * rz);
  rx *= lr; ry *= lr; rz *= lr;
  d[o] = rx * sx; d[o + 1] = ry * sx; d[o + 2] = rz * sx; d[o + 3] = 0;
  d[o + 4] = (ry * fz - rz * fy) * sy; d[o + 5] = (rz * fx - rx * fz) * sy; d[o + 6] = (rx * fy - ry * fx) * sy; d[o + 7] = 0;
  d[o + 8] = -fx * sz; d[o + 9] = -fy * sz; d[o + 10] = -fz * sz; d[o + 11] = 0;
  d[o + 12] = x; d[o + 13] = y; d[o + 14] = z; d[o + 15] = 1;
}

/**
 * Boxes a little larger than each vehicle that is rolling in view, for the temporal resolve's mask of moving things
 * (ARCHITECTURE.md C5, `userData.maskProxy`): not in the scene, so without that mask they cost no draw. The geometry's
 * mat4 attribute `instanceMatrixWas` holds each box's matrix of the frame before (the same one if it was not in view).
 */
export class MaskBoxes {
  readonly mesh: THREE.InstancedMesh;
  private readonly now: THREE.InstancedBufferAttribute;
  private readonly was: THREE.InstancedBufferAttribute;
  private readonly range = { start: 0, count: 0 };
  /** per slot and part: the last matrix and the frame it is from */
  private readonly last: Float32Array;
  private readonly tick: Int32Array;
  private readonly max: number;
  private n = 0;
  constructor(max: number, slots: number) {
    this.max = max;
    const g = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0);
    this.was = new THREE.InstancedBufferAttribute(new Float32Array(max * 16), 16).setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('instanceMatrixWas', this.was);
    this.mesh = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial(), max);
    this.now = this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.name = 'npc-cars-mask'; this.mesh.frustumCulled = false; this.mesh.count = 0; this.mesh.visible = false;
    this.last = new Float32Array(slots * 32);
    this.tick = new Int32Array(slots * 2).fill(-9);
  }
  begin() { this.n = 0; }
  /** another vehicle has this slot now */
  forget(slot: number) { this.tick[slot * 2] = this.tick[slot * 2 + 1] = -9; }
  add(key: number, tick: number, x: number, y: number, z: number, hx: number, hy: number, gf: number, gr: number, w: number, h: number, l: number) {
    if (this.n >= this.max || key >= this.tick.length) return;
    const d = this.now.array as Float32Array, b = this.was.array as Float32Array, L = this.last, o = this.n++ * 16, q = key * 16;
    basis(d, o, x, y + 0.03, z, hx, hy, gf, gr, w + 0.3, h + 0.15, l + 0.3); // (nothing of the road inside)
    const from = this.tick[key] === tick - 1 ? L : d, f = from === L ? q : o;
    for (let i = 0; i < 16; i++) { b[o + i] = from[f + i]; }
    for (let i = 0; i < 16; i++) L[q + i] = d[o + i];
    this.tick[key] = tick;
  }
  end() {
    this.mesh.count = this.n;
    this.mesh.visible = this.n > 0;
    if (!this.n) return;
    this.range.count = this.n * 16;
    for (const a of [this.now, this.was]) { a.updateRanges.length = 0; a.updateRanges.push(this.range); a.needsUpdate = true; }
  }
  dispose() { this.mesh.geometry.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.dispose(); }
}
