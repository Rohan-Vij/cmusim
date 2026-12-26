import type { AddBox, Body, BodyBox } from '../types';
import { pose, posePart2, type Pose } from './pose';
import type { Car, Traffic } from './sim';

/**
 * Where every vehicle is, by its slot in the simulation's pool, and what others ask about that: circles to keep clear
 * of (`near`) and boxes to bump into and stand on (`boxes`). No three.js: the headless tests use it as it is.
 *
 * Every circle has the vehicle's true half width. Whether people may get on or off is said apart from that, in
 * `Body.open`: true for a bus that stands with its doors open, false for everything else.
 */

/** the middle of a bus's front and rear door, metres behind the front bumper (blender/npc_vehicles/build_vehicles.py) */
export const DOORS = [1.24, 6.4] as const;

export class Places {
  /** middle of the wheelbase, unit heading, road height; an articulated bus's joint and rear heading */
  readonly x: Float64Array; readonly y: Float64Array; readonly z: Float64Array; readonly hx: Float64Array; readonly hy: Float64Array;
  readonly jx: Float64Array; readonly jy: Float64Array; readonly kx: Float64Array; readonly ky: Float64Array;
  /** the vehicle placed there (its id), to tell a slot's new vehicle */
  readonly id: Int32Array;
  readonly slots: number;
  /** odometer, side step and heading of the last full placement, what it found; frames drawn on from it */
  private readonly odo: Float64Array; private readonly lat: Float64Array; private readonly steer: Float64Array; private readonly rise: Float64Array; private readonly on: Float64Array;
  readonly p1: Pose = { x: 0, y: 0, hx: 0, hy: 1, steer: 0 };
  readonly p2: Pose = { x: 0, y: 0, hx: 0, hy: 1, steer: 0 };
  /** rise per metre ahead of the vehicle placed last */
  slope = 0;
  private readonly sim: Traffic;
  private readonly box1: BodyBox[]; private readonly box2: BodyBox[];

  constructor(sim: Traffic, slots: number) {
    this.sim = sim; this.slots = slots;
    const f = () => new Float64Array(slots);
    this.x = f(); this.y = f(); this.z = f(); this.hx = f(); this.hy = f(); this.jx = f(); this.jy = f(); this.kx = f(); this.ky = f();
    this.odo = f().fill(NaN); this.lat = f(); this.steer = f(); this.rise = f(); this.on = f();
    this.id = new Int32Array(slots).fill(-1);
    const b = () => Array.from({ length: slots }, () => ({ x: 0, y: 0, hx: 0, hy: 1, hl: 0, hw: 0, waited: 0 }));
    this.box1 = b(); this.box2 = b();
  }

  /**
   * p1 (and p2) and the arrays from the vehicle's present place. One that has not moved is where it was; `rough` (far away):
   * straight on from where it was placed last, for up to a metre and a half.
   */
  place(c: Car, rough = false) {
    const { p1, p2 } = this, k = c.slot, moved = c.odo - this.odo[k];
    if (this.id[k] === c.id && c.lat === this.lat[k] && (moved === 0 || (rough && moved > 0 && moved < 1.5))) {
      const hx = this.hx[k], hy = this.hy[k];
      p1.hx = hx; p1.hy = hy; p1.steer = this.steer[k]; this.slope = this.rise[k];
      p1.x = this.x[k] + hx * (moved - this.on[k]); p1.y = this.y[k] + hy * (moved - this.on[k]);
      if (moved !== this.on[k]) {
        this.x[k] = p1.x; this.y[k] = p1.y; this.z[k] += this.slope * (moved - this.on[k]);
        if (c.type.joint) { this.jx[k] += hx * (moved - this.on[k]); this.jy[k] += hy * (moved - this.on[k]); }
        this.on[k] = moved;
      }
      if (c.type.joint) { p2.x = this.jx[k]; p2.y = this.jy[k]; p2.hx = this.kx[k]; p2.hy = this.ky[k]; }
      return;
    }
    this.odo[k] = c.odo; this.lat[k] = c.lat; this.on[k] = 0;
    pose(this.sim, c, p1);
    this.x[k] = p1.x; this.y[k] = p1.y; this.hx[k] = p1.hx; this.hy[k] = p1.hy; this.id[k] = c.id;
    const t = c.type, front = this.sim.heightAt(c, t.fo), rear = this.sim.heightAt(c, t.fo + t.wb);
    this.z[k] = (front + rear) / 2; this.slope = this.rise[k] = (front - rear) / t.wb; this.steer[k] = p1.steer;
    if (c.type.joint) { posePart2(this.sim, c, p1, p2); this.jx[k] = p2.x; this.jy[k] = p2.y; this.kx[k] = p2.hx; this.ky[k] = p2.hy; }
  }

  near(x: number, y: number, r: number, out: Body[]): number {
    let n = 0;
    const cars = this.sim.cars, X = this.x, Y = this.y;
    for (let i = 0; i < cars.length; i++) {
      const c = cars[i], k = c.slot, t = c.type, reach = r + t.length, dx = X[k] - x, dy = Y[k] - y;
      if (dx * dx + dy * dy > reach * reach || this.id[k] !== c.id) continue;
      const half = t.width / 2, rad = t.kind === 'bike' ? 0.4 : half, open = t.kind === 'bus' && c.doors > 0.6 && c.dwell > 1.4;
      const len = t.joint ?? t.length, o = t.fo + t.wb / 2 - len / 2, box = this.box1[k];
      if (t.kind === 'bus') { box.doors ??= [len / 2 - DOORS[0], len / 2 - DOORS[1]]; box.free ??= [0, 0]; } else box.doors = undefined;
      n = row(x, y, r, out, n, X[k] + this.hx[k] * o, Y[k] + this.hy[k] * o, this.hx[k], this.hy[k], len, half, rad, c, this.z[k], open, this.box1[k]);
      if (t.joint) {
        const h = (t.length - t.joint) / 2;
        n = row(x, y, r, out, n, this.jx[k] - this.kx[k] * h, this.jy[k] - this.ky[k] * h, this.kx[k], this.ky[k], h * 2, half, rad, c, this.z[k], open, this.box2[k]);
      }
    }
    return n;
  }

  /** boxes of what is within 40 m of (x, y) */
  boxes(x: number, y: number, add: AddBox) {
    const cars = this.sim.cars;
    for (let i = 0; i < cars.length; i++) {
      const c = cars[i], k = c.slot, dx = this.x[k] - x, dy = this.y[k] - y;
      if (dx * dx + dy * dy > 1600 || this.id[k] !== c.id) continue;
      const t = c.type, id = (c.id % 33000) * 3, L = t.length, H = t.height, hw = t.width / 2;
      if (t.joint) {
        const h = (L - t.joint) / 2;
        this.box(add, c, id, 0, t.joint, 0.1, H, hw);
        add(id + 1, this.jx[k] - this.kx[k] * h, -(this.jy[k] - this.ky[k] * h), this.kx[k], -this.ky[k], h, hw, this.z[k] + 0.1, this.z[k] + H);
      } else if (t.kind === 'bus' || t.id === 'van') this.box(add, c, id, 0.05, L, 0.1, H, hw);
      else if (t.id === 'boxtruck') { this.box(add, c, id, 0.05, 2.1, 0.1, 2.46, hw); this.box(add, c, id + 1, 2.15, L, 0.4, H, hw); }
      else if (t.kind === 'bike') this.box(add, c, id, 0.1, L - 0.1, 0, 1.2, 0.3);
      else {
        const pick = t.id === 'pickup';
        this.box(add, c, id, 0.05, L, 0.1, H * 0.655, hw);
        this.box(add, c, id + 1, pick ? 1.9 : L * 0.42, pick ? 3.5 : L * (t.id === 'sedan' || t.id === 'compact' ? 0.76 : 0.9), H * 0.6, H, hw * 0.8);
      }
    }
  }

  /** from .. to: metres behind the front bumper */
  private box(add: AddBox, c: Car, id: number, from: number, to: number, y0: number, y1: number, hw: number) {
    const k = c.slot, o = c.type.fo + c.type.wb / 2 - (from + to) / 2;
    add(id, this.x[k] + this.hx[k] * o, -(this.y[k] + this.hy[k] * o), this.hx[k], -this.hy[k], (to - from) / 2, hw, this.z[k] + y0, this.z[k] + y1);
  }
}

/** a row of circles along a straight body */
function row(x: number, y: number, r: number, out: Body[], n: number, mx: number, my: number, ax: number, ay: number, len: number, half: number, rad: number, c: Car, z: number, open: boolean, box: BodyBox) {
  const v = c.v;
  box.x = mx; box.y = my; box.hx = ax; box.hy = ay; box.hl = len / 2; box.hw = rad; box.waited = c.forPeople;
  // close enough together that the sides between them are covered too
  const span = Math.max(0, len / 2 - half), m = Math.ceil((2 * span) / (half * 1.2)) + 1;
  for (let k = 0; k < m; k++) {
    const o = m > 1 ? span * ((2 * k) / (m - 1) - 1) : 0, qx = mx + ax * o, qy = my + ay * o, dx = qx - x, dy = qy - y;
    if (dx * dx + dy * dy > r * r) continue;
    const b = (out[n++] ??= { x: 0, y: 0, vx: 0, vy: 0, radius: 0, z: 0, open: false });
    b.x = qx; b.y = qy; b.vx = ax * v; b.vy = ay * v; b.radius = rad; b.z = z; b.open = open; b.box = box;
  }
  return n;
}
