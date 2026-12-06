import type { Course, CourseSample } from './core';

/**
 * A stand-in buggy (gravity-roll point model) and the race's virtual pushers and bot driver.
 *
 * The real buggy (D2 "buggy" package, src/vehicles) brings its own drive mode; the race uses this model only when
 * that package is absent (offline time trial still works) and for deterministic tests (Node and headless). Pure
 * (no three.js, type-only imports), so Node runs it directly.
 *
 * Model: a ~100 kg buggy (shell + prone driver) rolling on the ground under gravity, rolling resistance and
 * aerodynamic drag, kinematic bicycle steering with a lateral-grip limit (scrubs speed instead of sliding), a
 * hand brake, and an external push force (the pushers on the hills). Local frame, heading in compass radians.
 */

export interface BuggyParams {
  mass: number;      // kg, buggy + driver
  crr: number;       // rolling resistance coefficient
  cda: number;       // drag area, m²
  wheelbase: number; // m
  maxSteer: number;  // rad
  grip: number;      // max lateral acceleration, m/s²
  brake: number;     // max braking deceleration, m/s²
}

// Crr of hard narrow buggy wheels on fresh asphalt is low (~0.005); the shell's drag area is tiny
export const BUGGY: BuggyParams = { mass: 100, crr: 0.005, cda: 0.06, wheelbase: 2.1, maxSteer: 0.32, grip: 8.5, brake: 5 };
const G = 9.81, RHO = 1.2;

export interface BuggyInput { steer: number; brake: number; push: number }

export class BuggySim {
  x = 0; y = 0; z = 0;
  /** compass radians (0 = north, π/2 = east) */
  heading = 0;
  /** m/s along the heading */
  v = 0;
  held = false;
  /** distance rolled, m */
  odo = 0;
  /** lateral acceleration demanded beyond grip on the last step (m/s², for tests / skid effects) */
  scrub = 0;
  readonly p: BuggyParams;
  private readonly heightAt: (x: number, y: number) => number;

  constructor(heightAt: (x: number, y: number) => number, p: Partial<BuggyParams> = {}) {
    this.heightAt = heightAt;
    this.p = { ...BUGGY, ...p };
  }

  place(x: number, y: number, headingDeg: number) {
    this.x = x; this.y = y; this.z = this.heightAt(x, y);
    this.heading = (headingDeg * Math.PI) / 180;
    this.v = 0;
  }

  /** ground slope along the heading (rise over run) */
  slope(): number {
    const dx = Math.sin(this.heading) * 0.75, dy = Math.cos(this.heading) * 0.75;
    return (this.heightAt(this.x + dx, this.y + dy) - this.heightAt(this.x - dx, this.y - dy)) / 1.5;
  }

  step(dt: number, inp: BuggyInput) {
    const p = this.p;
    if (this.held) { this.v = 0; this.z = this.heightAt(this.x, this.y); return; }
    const v = this.v;
    const sign = v > 0.05 ? 1 : v < -0.05 ? -1 : 0;
    let a = -G * this.slope() + inp.push / p.mass;
    a -= sign * (p.crr * G + (0.5 * RHO * p.cda * v * v) / p.mass);
    const brake = Math.min(1, Math.max(0, inp.brake)) * p.brake;
    let nv = v + a * dt;
    // brake and rolling friction never reverse the motion
    if (sign !== 0) {
      const dec = brake * dt * sign;
      nv = Math.sign(nv - dec) === sign ? nv - dec : 0;
    } else if (Math.abs(nv) < brake * dt + p.crr * G * dt) nv = 0;
    // steering: kinematic bicycle, lateral acceleration capped by grip (excess scrubs speed)
    const steer = Math.max(-1, Math.min(1, inp.steer)) * p.maxSteer;
    let yaw = (nv * Math.tan(steer)) / p.wheelbase;
    const lat = Math.abs(nv * yaw);
    this.scrub = Math.max(0, lat - p.grip);
    if (lat > p.grip) {
      yaw *= p.grip / lat;
      nv -= Math.sign(nv) * Math.min(Math.abs(nv), (lat - p.grip) * 0.35 * dt);
    }
    this.v = nv;
    this.heading += yaw * dt;
    const d = nv * dt;
    this.x += Math.sin(this.heading) * d;
    this.y += Math.cos(this.heading) * d;
    this.z = this.heightAt(this.x, this.y);
    this.odo += Math.abs(d);
  }
}

/**
 * The pushers: on 'push' sections of the course they run the buggy up to their sprint speed, as a force at the
 * buggy's tail. They hand off at the section end (the Hill 2 pusher lets go and the freeroll begins).
 */
export const PUSHER = { speed: 8.2, force: 420 };

/**
 * The racer's own shove (W): as strong as backing up in the real buggy (src/vehicles/physics.ts REV_ACC, RACE_PUSH_*),
 * gone at 15 mph (fading over the last 1 mph). Used by the stand-in buggy; the real one applies its own copy.
 */
export const DRIVER_PUSH = { acc: 2.2, max: 15 * 0.44704, fade: 0.44704 };

/** the racer's shove (N) at v with W held (`on`), for a buggy of `mass` kg */
export function driverPush(v: number, on: boolean, mass = BUGGY.mass): number {
  if (!on || v <= -0.3 || v >= DRIVER_PUSH.max) return 0;
  return DRIVER_PUSH.acc * mass * Math.min(1, (DRIVER_PUSH.max - Math.max(0, v)) / DRIVER_PUSH.fade);
}

/**
 * The push (N) at s, v. `effort` is how hard the pusher drives (src/race/rhythm.ts: the racer's stride timing; 1 =
 * the default, the bots' and remote racers'): it scales the force and, gently, the speed the pusher can run the
 * buggy up to. `mul` scales the result (a hand-off's boost, fumble or tired pusher: src/race/handoff.ts).
 */
export function pusherForce(course: Course, s: number, v: number, effort = 1, mul = 1, picked = false): number {
  if (!pusherOn(course, s, v, picked)) return 0;
  return pushAt(v, effort) * mul;
}

/** Has the rollout's pusher met the buggy at s, v (past the Chute and slowed under 3 m/s)? Latch it for pusherOn's `picked`. */
export function rolloutPickup(course: Course, s: number, v: number): boolean {
  return s > course.data.chute.apex + 10 && v < 3;
}

/** the push of a pusher with the bar at speed v and `effort` (N); effort 1 is the classic push */
export function pushAt(v: number, effort = 1): number {
  const top = PUSHER.speed * (0.8 + 0.2 * effort);
  return Math.max(0, Math.min(PUSHER.force * effort, (top - v) * 260));
}

/**
 * Is a pusher on the buggy at `s` (m along the course) and speed `v`: a 'push' section or a transition zone, or the rollout (a buggy
 * slowing on Frew St after the Chute is met by the Hill 3 pusher running down to it). pusherForce's rule without the
 * speed cap; the drawn pushers (src/race/pushers.ts) follow the same rule. `picked`: the Hill 3 pusher already has
 * the buggy in the rollout (the caller latches it: rolloutPickup), so they keep pushing once it's back over 3 m/s
 * instead of letting go and grabbing again every few metres.
 */
export function pusherOn(course: Course, s: number, v: number, picked = false): boolean {
  if (s > course.data.chute.apex + 10 && (picked || v < 3)) return true;
  const sec = course.sectionAt(s);
  // (and all through a hand-off transition zone, also where it lies between the two hills' sections)
  return (!!sec && sec.kind === 'push') || course.transitionAt(s) !== null;
}

/**
 * Deterministic driver: pure-pursuit steering on the centre line (offset `lane` m to the left) and a speed plan
 * from the curvature ahead (stays under `grip` m/s² of lateral acceleration, brakes in time for the Chute).
 */
export class BotDriver {
  s = -1;
  /** the rollout's pusher has the buggy (rolloutPickup) */
  picked = false;
  private readonly tmp: CourseSample = { x: 0, y: 0, z: 0, tx: 0, ty: 0, w: 0, s: 0 };

  private readonly course: Course;
  private readonly lane: number;
  private readonly grip: number;

  constructor(course: Course, lane = 0, grip = 7.5) {
    this.course = course; this.lane = lane; this.grip = grip;
  }

  drive(b: BuggySim): BuggyInput {
    const c = this.course;
    const pr = c.project(b.x, b.y, this.s);
    this.s = pr.s;
    // fade a lane offset back to the centre line over the first 60 m
    const off = this.lane * Math.max(0, 1 - (this.s - c.start) / 60);
    const look = Math.max(5, Math.abs(b.v) * 0.55);
    const t = c.sample(this.s + look, this.tmp);
    const tx = t.x - t.ty * off, ty = t.y + t.tx * off;
    const want = Math.atan2(tx - b.x, ty - b.y);
    let alpha = want - b.heading;
    while (alpha > Math.PI) alpha -= 2 * Math.PI;
    while (alpha < -Math.PI) alpha += 2 * Math.PI;
    const dist = Math.hypot(tx - b.x, ty - b.y) || 1;
    const steerRad = Math.atan2(2 * b.p.wheelbase * Math.sin(alpha), dist);
    const steer = steerRad / b.p.maxSteer;
    // speed plan: the slowest corner within braking range
    let brake = 0;
    for (let d = 4; d <= 70; d += 4) {
      const k = Math.abs(c.curvature(this.s + d));
      const vmax = k > 1e-4 ? Math.sqrt(this.grip / k) : Infinity;
      const vNeed = Math.sqrt(vmax * vmax + 2 * b.p.brake * 0.7 * d);
      if (b.v > vNeed) { brake = Math.max(brake, Math.min(1, (b.v - vNeed) / 2 + 0.4)); }
    }
    // the rollout's pusher keeps the buggy once they have it (as the racer's: session.ts)
    if (!this.picked && rolloutPickup(c, this.s, b.v)) this.picked = true;
    return { steer, brake, push: pusherForce(c, this.s, b.v, 1, 1, this.picked) };
  }
}

/** Result of a stepped run (tests and the headless bot check). */
export interface BotRun {
  finished: boolean;
  timeS: number;
  splits: { id: string; t: number }[];
  maxSpeed: number;
  maxOffset: number;
  steps: number;
}

/**
 * Runs a bot from the start grid to the finish with fixed steps and reports the checkpoint splits.
 * `heightAt` is the ground (the app's terrain, or the course profile in Node tests).
 */
export function runBot(course: Course, heightAt: (x: number, y: number) => number, opts: { dt?: number; maxTime?: number; lane?: number } = {}): BotRun {
  const dt = opts.dt ?? 1 / 60, maxTime = opts.maxTime ?? 600;
  const b = new BuggySim(heightAt);
  const slot = course.gridSlot(opts.lane ?? 0);
  b.place(slot.x, slot.y, slot.heading);
  const bot = new BotDriver(course, 0);
  const splits: { id: string; t: number }[] = [];
  let next = 0, t = 0, steps = 0, maxSpeed = 0, maxOffset = 0;
  while (t < maxTime && next < course.gates.length) {
    const ax = b.x, ay = b.y;
    const inp = bot.drive(b);
    // the start: pushers get the buggy rolling over the line
    if (bot.s < course.start + 1) inp.push = Math.max(inp.push, PUSHER.force);
    b.step(dt, inp);
    t += dt; steps++;
    maxSpeed = Math.max(maxSpeed, b.v);
    if (bot.s > course.start) maxOffset = Math.max(maxOffset, course.project(b.x, b.y, bot.s).d);
    while (next < course.gates.length && course.crossed(course.gates[next], ax, ay, b.x, b.y)) {
      splits.push({ id: course.gates[next].id, t });
      next++;
    }
  }
  const t0 = splits[0]?.t ?? 0;
  return {
    finished: next >= course.gates.length,
    timeS: (splits[splits.length - 1]?.t ?? t) - t0,
    splits: splits.map((x) => ({ id: x.id, t: Math.round((x.t - t0) * 100) / 100 })),
    maxSpeed, maxOffset, steps,
  };
}
