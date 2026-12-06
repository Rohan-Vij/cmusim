/**
 * Moving obstacles as upright oriented boxes (three.js world: x, z on the ground, y up), for things that move every
 * frame and so can't live in the static BVH world (src/physics/colliders.ts): the freight train's cars
 * (src/train/line.ts sets one box per car each frame). src/physics/capsule.ts CharacterWorld pushes the body out of
 * their sides (resolve), stands it on their tops (ground) and hits them with rays (raycast: the web-swing and zip,
 * the third-person camera); the motor carries a body standing on one along with it (toLocal / toWorld by the box's
 * stable id).
 *
 * A box: centre (cx, cz), unit long axis (ax, az), half length hl, half width hw, bottom y0, top y1. Up to a few dozen
 * boxes: everything is a linear scan.
 */
const F = 9; // floats per box: id, cx, cz, ax, az, hl, hw, y0, y1

export class MovingBoxes {
  private d = new Float64Array(F * 16);
  /** boxes this frame */
  n = 0;

  /** Drop every box (before adding this frame's). */
  clear() { this.n = 0; }

  /** Add a box; `id` is stable across frames for the same object (a rider stays on it by its id). */
  add(id: number, cx: number, cz: number, ax: number, az: number, hl: number, hw: number, y0: number, y1: number) {
    if ((this.n + 1) * F > this.d.length) { const d = new Float64Array(this.d.length * 2); d.set(this.d); this.d = d; }
    const o = this.n++ * F, d = this.d;
    const l = Math.hypot(ax, az) || 1;
    d[o] = id; d[o + 1] = cx; d[o + 2] = cz; d[o + 3] = ax / l; d[o + 4] = az / l; d[o + 5] = hl; d[o + 6] = hw; d[o + 7] = y0; d[o + 8] = y1;
  }

  /**
   * Push a vertical capsule (axis at x, z from y `lo` to `hi`, radius r) out of the boxes it overlaps; `out` gets the
   * new x, z. Returns true when it moved.
   */
  resolve(x: number, z: number, lo: number, hi: number, r: number, out: number[]): boolean {
    const d = this.d;
    let moved = false;
    for (let pass = 0; pass < 2; pass++) {
      let hit = false;
      for (let o = 0; o < this.n * F; o += F) {
        if (hi <= d[o + 7] || lo >= d[o + 8]) continue;
        const cx = d[o + 1], cz = d[o + 2], ax = d[o + 3], az = d[o + 4], hl = d[o + 5], hw = d[o + 6];
        const dx = x - cx, dz = z - cz;
        let u = dx * ax + dz * az, w = -dx * az + dz * ax;
        if (Math.abs(u) >= hl + r || Math.abs(w) >= hw + r) continue;
        const cu = Math.max(-hl, Math.min(hl, u)), cw = Math.max(-hw, Math.min(hw, w));
        if (cu === u && cw === w) {
          // inside: out through the nearer side
          if (hw - Math.abs(w) <= hl - Math.abs(u)) w = (w < 0 ? -1 : 1) * (hw + r); else u = (u < 0 ? -1 : 1) * (hl + r);
        } else {
          const eu = u - cu, ew = w - cw, dist = Math.hypot(eu, ew);
          if (dist >= r) continue;
          u = cu + (eu / dist) * r; w = cw + (ew / dist) * r;
        }
        x = cx + u * ax - w * az;
        z = cz + u * az + w * ax;
        hit = moved = true;
      }
      if (!hit) break;
    }
    out[0] = x; out[1] = z;
    return moved;
  }

  /** The highest box top over (x, z) between `bottom` and `top`: its id and height in `out`, or false. */
  ground(x: number, z: number, top: number, bottom: number, out: { id: number; y: number }): boolean {
    const d = this.d;
    let found = false;
    for (let o = 0; o < this.n * F; o += F) {
      const y1 = d[o + 8];
      if (y1 > top || y1 < bottom || (found && y1 <= out.y)) continue;
      const dx = x - d[o + 1], dz = z - d[o + 2];
      if (Math.abs(dx * d[o + 3] + dz * d[o + 4]) > d[o + 5] || Math.abs(-dx * d[o + 4] + dz * d[o + 3]) > d[o + 6]) continue;
      out.id = d[o]; out.y = y1; found = true;
    }
    return found;
  }

  /**
   * First hit of a ray (origin o, unit direction v) within `max`: the distance, with the outward face normal in
   * `n` [x, y, z], or -1.
   */
  raycast(ox: number, oy: number, oz: number, vx: number, vy: number, vz: number, max: number, n: number[]): number {
    const d = this.d;
    let best = -1;
    for (let o = 0; o < this.n * F; o += F) {
      const cx = d[o + 1], cz = d[o + 2], ax = d[o + 3], az = d[o + 4];
      // in the box's frame: u along, w across, y up
      const pu = (ox - cx) * ax + (oz - cz) * az, pw = -(ox - cx) * az + (oz - cz) * ax;
      const du = vx * ax + vz * az, dw = -vx * az + vz * ax;
      const lo = [-d[o + 5], -d[o + 6], d[o + 7]], hi = [d[o + 5], d[o + 6], d[o + 8]];
      const p = [pu, pw, oy], v = [du, dw, vy];
      let t0 = 0, t1 = max, axis = -1, sign = 0;
      let ok = true;
      for (let k = 0; k < 3 && ok; k++) {
        if (Math.abs(v[k]) < 1e-9) { if (p[k] < lo[k] || p[k] > hi[k]) ok = false; continue; }
        let ta = (lo[k] - p[k]) / v[k], tb = (hi[k] - p[k]) / v[k], s = -1;
        if (ta > tb) { const t = ta; ta = tb; tb = t; s = 1; }
        if (ta > t0) { t0 = ta; axis = k; sign = s; }
        if (tb < t1) t1 = tb;
        if (t0 > t1) ok = false;
      }
      if (!ok || axis < 0 || (best >= 0 && t0 >= best)) continue; // axis < 0: the origin is inside
      best = t0;
      if (axis === 2) { n[0] = 0; n[1] = sign; n[2] = 0; }
      else if (axis === 0) { n[0] = sign * ax; n[1] = 0; n[2] = sign * az; }
      else { n[0] = -sign * az; n[1] = 0; n[2] = sign * ax; }
    }
    return best;
  }

  /** (x, z) in box `id`'s frame into `out` [u, w]; false when there is no such box this frame. */
  toLocal(id: number, x: number, z: number, out: number[]): boolean {
    const o = this.find(id);
    if (o < 0) return false;
    const d = this.d, dx = x - d[o + 1], dz = z - d[o + 2];
    out[0] = dx * d[o + 3] + dz * d[o + 4];
    out[1] = -dx * d[o + 4] + dz * d[o + 3];
    return true;
  }

  /** Box `id`'s frame point (u, w) in the world into `out` [x, z]; false when there is no such box this frame. */
  toWorld(id: number, u: number, w: number, out: number[]): boolean {
    const o = this.find(id);
    if (o < 0) return false;
    const d = this.d;
    out[0] = d[o + 1] + u * d[o + 3] - w * d[o + 4];
    out[1] = d[o + 2] + u * d[o + 4] + w * d[o + 3];
    return true;
  }

  private find(id: number): number {
    for (let o = 0; o < this.n * F; o += F) if (this.d[o] === id) return o;
    return -1;
  }
}
