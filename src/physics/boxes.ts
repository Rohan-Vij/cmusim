/**
 * Moving obstacles as upright oriented boxes (three.js world: x, z on the ground, y up), for things that move every
 * frame and so can't live in the static BVH world (src/physics/colliders.ts): the freight train's cars
 * (src/train/line.ts sets one box per car each frame). src/physics/capsule.ts CharacterWorld pushes the body out of
 * their sides (resolve), stands it on their tops (ground) and hits them with rays (raycast: the web-swing and zip,
 * the third-person camera); the motor carries a body standing on one along with it (toLocal / toWorld by the box's
 * stable id).
 *
 * A box: centre (cx, cz), unit long axis (ax, az), half length hl, half width hw, bottom y0, top y1. Up to a few dozen
 * boxes: everything is a linear scan. Each box also carries its velocity (vx, vz) and turn rate (om, rad/s about +y,
 * as the angle atan2(az, ax) grows), measured from the same id's pose in the previous frame (clear(now) stamps the
 * frames), so a body leaving a box keeps the box's motion (velocityAt; the motor adds it on a jump or a step off) and
 * one landing on it drops it.
 */
const F = 12; // floats per box: id, cx, cz, ax, az, hl, hw, y0, y1, vx, vz, om
/** frames further apart than this (s: a stall, a hidden tab) measure no velocity */
const MAX_DT = 0.5;

/** what MovingBoxes.sweep met */
export interface BoxHit { t: number; nx: number; nz: number; depth: number; id: number }

export class MovingBoxes {
  private d = new Float64Array(F * 16);
  /** last frame's boxes (for the velocities) */
  private p = new Float64Array(F * 16);
  private pn = 0;
  private time = -1;
  private dt = 0;
  /** boxes this frame */
  n = 0;

  /** Drop every box (before adding this frame's); `now` (s) stamps the frame, for the box velocities. */
  clear(now = (typeof performance !== 'undefined' ? performance.now() : Date.now()) / 1000) {
    if (this.p.length < this.d.length) this.p = new Float64Array(this.d.length);
    this.p.set(this.d.subarray(0, this.n * F));
    this.pn = this.n;
    this.dt = this.time < 0 ? 0 : now - this.time;
    this.time = now;
    this.n = 0;
  }

  /** Add a box; `id` is stable across frames for the same object (a rider stays on it by its id). */
  add(id: number, cx: number, cz: number, ax: number, az: number, hl: number, hw: number, y0: number, y1: number) {
    if ((this.n + 1) * F > this.d.length) { const d = new Float64Array(this.d.length * 2); d.set(this.d); this.d = d; }
    const o = this.n++ * F, d = this.d;
    const l = Math.hypot(ax, az) || 1;
    d[o] = id; d[o + 1] = cx; d[o + 2] = cz; d[o + 3] = ax / l; d[o + 4] = az / l; d[o + 5] = hl; d[o + 6] = hw; d[o + 7] = y0; d[o + 8] = y1;
    d[o + 9] = d[o + 10] = d[o + 11] = 0;
    const dt = this.dt;
    if (dt <= 1e-4 || dt > MAX_DT) return;
    const p = this.p;
    for (let q = 0; q < this.pn * F; q += F) {
      if (p[q] !== id) continue;
      d[o + 9] = (cx - p[q + 1]) / dt;
      d[o + 10] = (cz - p[q + 2]) / dt;
      // turn: the signed angle from last frame's axis to this one's
      const cr = p[q + 3] * d[o + 4] - p[q + 4] * d[o + 3], dot = p[q + 3] * d[o + 3] + p[q + 4] * d[o + 4];
      d[o + 11] = Math.atan2(cr, dot) / dt;
      break;
    }
  }

  /** Add every box of another set as it is this frame, velocities included. */
  addAll(o: MovingBoxes) {
    while ((this.n + o.n) * F > this.d.length) { const d = new Float64Array(this.d.length * 2); d.set(this.d); this.d = d; }
    this.d.set(o.d.subarray(0, o.n * F), this.n * F);
    this.n += o.n;
  }

  /**
   * The velocity (three.js world x, z; m/s) of the point (x, z) carried by box `id` into `out`; false (and zeros)
   * when there is no such box this frame.
   */
  velocityAt(id: number, x: number, z: number, out: number[]): boolean {
    const o = this.find(id);
    if (o < 0) { out[0] = out[1] = 0; return false; }
    const d = this.d, om = d[o + 11];
    out[0] = d[o + 9] - om * (z - d[o + 2]);
    out[1] = d[o + 10] + om * (x - d[o + 1]);
    return true;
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

  /**
   * Move an upright cylinder (axis at x, z, radius r, from y `lo` to `hi`) by the unit direction (vx, vz) for `max` m:
   * the first box side it meets. `out` gets the distance until then (0 when it overlaps already), the outward normal,
   * how deep it is in (m) and the box id. Boxes it moves away from don't count. max = 0: only what it overlaps, the
   * deepest one. Swept, so nothing is stepped through at any speed.
   */
  sweep(x: number, z: number, vx: number, vz: number, max: number, lo: number, hi: number, r: number, out: BoxHit): boolean {
    const d = this.d;
    let found = false;
    for (let o = 0; o < this.n * F; o += F) {
      if (hi <= d[o + 7] || lo >= d[o + 8]) continue;
      const ax = d[o + 3], az = d[o + 4], hl = d[o + 5], hw = d[o + 6], dx = x - d[o + 1], dz = z - d[o + 2];
      const far = hl + hw + r + max;
      if (Math.abs(dx) > far || Math.abs(dz) > far) continue;
      const u = dx * ax + dz * az, w = -dx * az + dz * ax, du = vx * ax + vz * az, dw = -vx * az + vz * ax;
      const cu = Math.max(-hl, Math.min(hl, u)), cw = Math.max(-hw, Math.min(hw, w)), gap = Math.hypot(u - cu, w - cw);
      let t = 0, nu = 0, nw = 0, depth = 0;
      if (gap < r) {
        if (gap > 1e-9) { nu = (u - cu) / gap; nw = (w - cw) / gap; depth = r - gap; }
        else if (hw - Math.abs(w) <= hl - Math.abs(u)) { nw = w < 0 ? -1 : 1; depth = hw - Math.abs(w) + r; } // inside: the nearer side
        else { nu = u < 0 ? -1 : 1; depth = hl - Math.abs(u) + r; }
        if (max > 0 && du * nu + dw * nw >= 0) continue;
      } else {
        // the box grown by r, then the round corners
        let t1 = max, ok = max > 0;
        for (const [p, v, h] of [[u, du, hl + r], [w, dw, hw + r]]) {
          if (Math.abs(v) < 1e-9) { if (Math.abs(p) >= h) ok = false; continue; }
          t = Math.max(t, (-Math.sign(v) * h - p) / v); t1 = Math.min(t1, (Math.sign(v) * h - p) / v);
        }
        if (!ok || t >= t1) continue;
        const qu = u + du * t, qw = w + dw * t;
        if (Math.abs(qu) > hl && Math.abs(qw) > hw) {
          const eu = u - Math.sign(qu) * hl, ew = w - Math.sign(qw) * hw, b = eu * du + ew * dw, c = eu * eu + ew * ew - r * r, q = b * b - c;
          if (b >= 0 || q < 0) continue;
          t = -b - Math.sqrt(q);
          if (t > max) continue;
          nu = (eu + du * t) / r; nw = (ew + dw * t) / r;
        } else if (Math.abs(qu) > hl) nu = Math.sign(qu); else nw = Math.sign(qw);
      }
      if (found && (t > out.t || (t === out.t && depth <= out.depth))) continue;
      found = true;
      out.t = t; out.depth = depth; out.id = d[o];
      out.nx = nu * ax - nw * az; out.nz = nu * az + nw * ax;
    }
    return found;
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
