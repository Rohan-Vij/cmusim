import type { Car, Traffic } from './sim';

/** Where the bodies are: a vehicle's axles both ride on its driven path, so it turns about its rear like a real one. */
export interface Pose {
  /** middle of the wheelbase (local x, y) and the unit heading */
  x: number; y: number; hx: number; hy: number;
  /** front wheel angle (rad, + right) */
  steer: number;
}

const f = new Float64Array(4), r = new Float64Array(4);

/** the (front) section's pose, `on` m further along the way */
export function pose(sim: Traffic, c: Car, out: Pose, on = 0) {
  const t = c.type;
  // a bus has its front axle far behind the bumper: led by the axle its nose would swing out over the next lane
  // (and its tail over the oncoming one)
  const bus = t.kind === 'bus', tail = bus && !t.joint ? 1.3 : 0;
  sim.pathPoint(c, (bus ? 1.2 : t.fo) - on, f);
  sim.pathPoint(c, t.fo + t.wb + tail - on, r);
  const dx = f[0] - r[0], dy = f[1] - r[1], l = Math.sqrt(dx * dx + dy * dy) || 1;
  out.hx = dx / l; out.hy = dy / l;
  out.x = r[0] + out.hx * (t.wb / 2 + tail); out.y = r[1] + out.hy * (t.wb / 2 + tail);
  // the path's direction at the front axle against the body's: what the front wheels show
  const cr = out.hx * f[3] - out.hy * f[2];
  out.steer = Math.max(-0.7, Math.min(0.7, -Math.asin(Math.max(-1, Math.min(1, cr)))));
}

/** an articulated bus's rear section: hung on the joint, its axle on the path; x, y = the joint */
export function posePart2(sim: Traffic, c: Car, p1: Pose, out: Pose, on = 0) {
  const t = c.type;
  const back = t.joint! - t.fo - t.wb / 2;
  const jx = p1.x - p1.hx * back, jy = p1.y - p1.hy * back;
  sim.pathPoint(c, t.axle3! - on, r);
  const dx = jx - r[0], dy = jy - r[1], l = Math.sqrt(dx * dx + dy * dy) || 1;
  out.x = jx; out.y = jy; out.hx = dx / l; out.hy = dy / l; out.steer = 0;
}

const p1: Pose = { x: 0, y: 0, hx: 0, hy: 1, steer: 0 }, p2: Pose = { x: 0, y: 0, hx: 0, hy: 1, steer: 0 };

/** the body boxes on the ground, [cx, cy, ax, ay, half length, half width] each, into `out` at `o`; returns how many */
export function footprint(sim: Traffic, c: Car, out: Float64Array, o: number, on = 0): number {
  const t = c.type;
  pose(sim, c, p1, on);
  const len1 = t.joint ?? t.length;
  const mid = t.fo + t.wb / 2 - len1 / 2; // box centre ahead of the wheelbase's middle
  out[o] = p1.x + p1.hx * mid; out[o + 1] = p1.y + p1.hy * mid; out[o + 2] = p1.hx; out[o + 3] = p1.hy; out[o + 4] = len1 / 2; out[o + 5] = t.width / 2;
  if (!t.joint) return 1;
  posePart2(sim, c, p1, p2, on);
  const half = (t.length - t.joint) / 2;
  out[o + 6] = p2.x - p2.hx * half; out[o + 7] = p2.y - p2.hy * half; out[o + 8] = p2.hx; out[o + 9] = p2.hy; out[o + 10] = half; out[o + 11] = t.width / 2;
  return 2;
}
