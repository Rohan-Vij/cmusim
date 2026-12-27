/**
 * Buggy dynamics: a gravity-powered three-wheeler, stepped at a fixed rate by the caller (or substepped here).
 *
 * Longitudinal: gravity along the wheel plane, rolling resistance (Crr), aero drag (½ρ·CdA·v²), the brake, and
 * a push from the pushers only at walking/jogging speed and on gentle grades (there is no engine).
 * Lateral: kinematic steering whose lock fades with speed, a tyre grip limit (μ·g; past it the buggy scrubs
 * and runs wide) and a tipping limit from the wheel geometry and the height of the centre of mass (past it
 * for a moment, the buggy rolls onto its side and slides to a stop).
 * Vertical: the three contact points (terrain heightfield, plus collider tops within a small step) define the
 * body plane; the shell's belly line is checked against the ground between the wheels (bottoming out scrapes
 * speed); over crests faster than gravity can follow the buggy leaves the ground and lands with a jolt.
 * Collisions are swept: the move of every substep (≤ 0.25 m) is raycast from probe points on the leading side
 * of the shell at two heights (walls, buildings, site objects in the ColliderSet), tested against curb lines
 * (src/vehicles/curbs.ts), against tree trunks, the other buggies and the moving boxes (NPC vehicles, the train) as swept
 * circles, then slides along what it hit. A vehicle is never moved by a buggy; one that drives into a buggy shoves it aside.
 *
 * Pure: imports only three (and types), so the Node tests in src/vehicles/tests/ run it directly.
 * Frame: three.js world. yaw is rotation.y (0 = nose toward -z = north); forward = (-sin yaw, 0, -cos yaw).
 */
import * as THREE from 'three';
import type { BoxHit, MovingBoxes } from '../physics/boxes';
import type { CurbQuery } from './curbs';
import type { BuggySpec } from './specs';
import { Tyres, slideGrip, slowness, type Motion } from './tyres.ts';

export interface RayHit { point: THREE.Vector3; normal: THREE.Vector3; distance: number; object?: THREE.Object3D }

/** Tree trunks as vertical cylinders (src/physics/trunks.ts TrunkSet): local frame (east, north = -z), Y span. */
export interface TrunkQuery {
  near(x: number, y: number, reach: number, visit: (cx: number, cy: number, r: number, base: number, top: number) => void): void;
}

export interface BuggyWorld {
  /** terrain height at three.js (x, z) */
  heightAt(x: number, z: number): number;
  /** first hit along a ray (dir normalized) within max, or null; both sides of a triangle count */
  raycast?: ((origin: THREE.Vector3, dir: THREE.Vector3, max: number) => RayHit | null) | null;
  curbs?: CurbQuery | null;
  /** grip under a car at three.js (x, y, z) with today's weather at this speed (m/s), 1 = dry asphalt (the race car's tyres); well above the ground is a bridge deck */
  gripAt?: ((x: number, y: number, z: number, speed: number) => number) | null;
  /** tree trunks (the walker's TrunkSet); a buggy hits them like walls */
  trunks?: TrunkQuery | null;
  /** things that move on their own and that no buggy can move: NPC vehicles, the train (src/physics/boxes.ts) */
  boxes?: MovingBoxes | null;
  /** all buggies (the stepping body skips itself) */
  bodies?: readonly BuggyBody[];
}

export interface BuggyControls {
  /** -1 full left .. 1 full right */
  steer: number;
  /** 0..1 */
  brake: number;
  /** 0..1: pushers (only at low speed) */
  push: number;
  /** 0..1: back up (S held once the buggy has stopped; until then S brakes) */
  reverse?: number;
  /** 0..1: the race car's handbrake, on its rear wheels */
  hand?: number;
}

export const G = 9.81;
const RHO = 1.2;
/** pushers stop helping above this speed (m/s); real pushers hand off at a run */
export const PUSH_MAX = 4;
/** push acceleration at rest on the flat (m/s²) */
export const PUSH_ACC = 1.6;
/** grade (rise/run) above which the push fades out completely */
const PUSH_GRADE = 0.1;
/** free play (not in a race): W is a motor, so a spawned buggy is fun on flat ground and up hills */
const FREE_MAX = 24;        // m/s the motor pushes to (≈ 54 mph)
const FREE_ACC = 7;         // m/s² at rest
const FREE_GRADE = 0.35;    // the motor fades out on grades steeper than this
const STEER_RATE = 0.9;      // rad/s at the wheels
const SUBSTEP_MOVE = 0.25;   // m per substep at most
const MAX_SUBSTEPS = 12;
/** where the race car feels for walls (m up): a kerb or a low edge goes under, its wheels ride up onto what is lower than the first */
const OVER_KERBS = [0.24, 0.4];
const SKIN = 0.03;           // m kept from walls
const RESTITUTION = 0.2;
/** a vehicle's box this high over the road (m) meets the shell */
const BODY_LO = 0.05, BODY_HI = 0.55;
/** the most a moving vehicle sets a buggy going (m/s), and pushes it aside in one step (m) */
const SHOVE_MAX = 3, SHOVE_STEP = 0.4;
const STEP_UP = 0.06;        // collider tops this far above the wheel count as ground (bridge joints, plates)
const AIR_GAP = 0.03;        // above the ground by more than this = airborne (no traction)
const TIP_TIME = 0.5;        // s over the tipping limit before it goes over (a jerk of the wheel or a bump doesn't do it)
const TIP_MARGIN = 1.08;     // the limit, x the wheel-geometry one (spec tipAccel): a forgiving margin before it rolls
const REV_MAX = 3;           // m/s backward (S held once stopped)
const REV_ACC = 2.2;         // m/s² backing up from rest
/**
 * races: the driver's own W shove, as strong as backing up (REV_ACC), for getting rolling and through the slow
 * stretches; it gives out at 15 mph (fading over the last 1 mph so it doesn't chatter on and off at the limit)
 */
export const RACE_PUSH_MAX = 15 * 0.44704;
export const RACE_PUSH_ACC = REV_ACC;
const RACE_PUSH_FADE = 0.44704;
const SCRAPE_MU = 0.45;      // shell on asphalt
const BELLY_S = [0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95];

const _o = new THREE.Vector3();
const _d = new THREE.Vector3();
const _n = new THREE.Vector3();
const _V = new THREE.Vector3();
const _bh: BoxHit = { t: 0, nx: 0, nz: 0, depth: 0, id: 0 }, _bv = [0, 0];
const _e = new THREE.Euler(0, 0, 0, 'YXZ');

interface Probe { fwd: number; x: number; nf: number; nx: number }

export interface BuggyEvents {
  /** largest wall / buggy impact speed this step (m/s, into the obstacle) */
  impact: number;
  /** landing / bump vertical speed (m/s) */
  bump: number;
  /** belly penetration (m) while scraping */
  scrape: number;
  /** tyres past the grip limit (0..1+) */
  skid: number;
  /** the buggy tipped over this step */
  tipped: boolean;
}

export class BuggyBody {
  readonly spec: BuggySpec;
  /** road point under the middle of the shell (the model origin) */
  readonly pos = new THREE.Vector3();
  yaw = 0;
  /** speed along the heading (m/s, negative rolling backward) */
  v = 0;
  /** sideways slip speed (m/s, + = right), from impacts and skids; tyres kill it quickly */
  vLat = 0;
  vy = 0;
  /** steering angle at the wheels (rad, + = right) */
  steer = 0;
  /** body attitude: pitch (+ nose up) and roll (+ right side down) of the wheel plane, plus lean / tip */
  pitch = 0;
  roll = 0;
  /** visual lean toward the outside of a turn near the tipping limit (rad) */
  lean = 0;
  /** 0 upright; ±1 lying on its left (-1) / right (+1) side */
  tipped = 0;
  tipAngle = 0;
  grounded = true;
  /** the driver is on the brake (the race car's lights); a remote car's is read from how it slows (pose) */
  braking = false;
  /** 0..1: the W pedal of the last step */
  throttle = 0;
  /** active aero (spec.aero): 1 flaps flat for the straight, 0 closed for grip, -1 standing up as an air brake */
  flap = 0;
  /** turning rate (rad/s, + = right) and the state of the tyres: the race car's (spec.tyres) */
  turn = 0;
  readonly tyres = new Tyres();
  private pedal = 0;
  /** grip of the ground under the car (gripUnder) */
  grip = 1;
  private readonly motion: Motion = { v: 0, vLat: 0, w: 0 };
  private slowing = 0;
  /** wheel rotation (rad), one per spec wheel */
  readonly spin: number[];
  /** parking brake: holds the buggy while nobody drives it */
  brakeHold = true;
  /** held in place whoever drives it (race start grid until the go signal): no rolling, no steering */
  held = false;
  /**
   * external push along the heading for the next step only (N): race-mode pushers on the hills. Applies with
   * traction like the driver's own push, without its speed limit; cleared after every step()
   */
  pushForce = 0;
  /** free play: W drives a motor (set by BuggySystem when no race owns the ride); races keep gravity + pushers */
  freePlay = false;
  /** the driver's own W push works (off on a race-owned ride: the race's pushers push, and W times their strides) */
  driverPush = true;
  /** races: W adds the driver's own shove (RACE_PUSH_ACC, under RACE_PUSH_MAX) on top of the pushers (set by BuggySystem) */
  racePush = false;
  occupied = false;
  sleeping = false;
  readonly events: BuggyEvents = { impact: 0, bump: 0, scrape: 0, skid: 0, tipped: false };
  /** world-space attitude for the model */
  readonly quaternion = new THREE.Quaternion();
  /** distance rolled (m), for odometers / tests */
  odometer = 0;

  private tipTimer = 0;
  private groundY = 0;
  /** the wheels' plane (rad), which a sprung body follows, how fast it does (rad/s), and the road's climb as the dampers feel it (m/s) */
  private roadPitch = 0;
  private roadRoll = 0;
  private pitchV = 0;
  private rollV = 0;
  private climb = 0;
  /** each wheel against the body (m, + = pushed up): what the springs take up, for the model */
  readonly travel: number[];
  private readonly probes: Probe[];
  private readonly wheelH: number[];

  constructor(spec: BuggySpec) {
    this.spec = spec;
    this.spin = spec.wheels.map(() => 0);
    this.wheelH = spec.wheels.map(() => 0);
    this.travel = spec.wheels.map(() => 0);
    // probe points around the plan outline (fwd, right) with outward plan normals
    const L = spec.length;
    const probes: Probe[] = [{ fwd: L * 0.5, x: 0, nf: 1, nx: 0 }, { fwd: -L * 0.5, x: 0, nf: -1, nx: 0 }];
    for (const s of [0.04, 0.1, 0.2, 0.32, 0.55, 0.8, 0.95]) {
      const hw = spec.section(s).hw;
      const f = L * (0.5 - s);
      const nf = s < 0.06 ? 1.2 : s < 0.15 ? 0.6 : s < 0.25 ? 0.3 : s > 0.9 ? -0.6 : s > 0.6 ? -0.3 : 0;
      for (const side of [-1, 1]) {
        const k = Math.hypot(nf, 1);
        probes.push({ fwd: f, x: side * hw, nf: nf / k, nx: side / k });
      }
    }
    this.probes = probes;
  }

  get mass() { return this.spec.mass; }

  forward(out: THREE.Vector3) { return out.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)); }
  right(out: THREE.Vector3) { return out.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw)); }

  /** world velocity (horizontal from v / vLat, vertical vy) */
  velocity(out: THREE.Vector3) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    return out.set(-s * this.v + c * this.vLat, this.vy, -c * this.v - s * this.vLat);
  }

  /** Put the buggy at rest at (x, z) facing yaw, on the ground. */
  place(x: number, z: number, yaw: number, world: BuggyWorld, near = 0) {
    this.pos.set(x, near, z);
    this.yaw = yaw;
    this.v = this.vLat = this.vy = this.steer = this.lean = this.turn = this.pedal = 0;
    this.tyres.reset();
    this.tipped = 0; this.tipAngle = 0; this.tipTimer = 0;
    this.sleeping = false;
    this.attitude(world);
    this.pos.y = this.groundY;
    this.rest();
    this.grounded = true;
    this.updateQuaternion();
  }

  /** speed over the ground (m/s): in a slide the car doesn't move the way it points */
  get speed() { return this.spec.tyres ? Math.hypot(this.v, this.vLat) : Math.abs(this.v); }

  /** Set the pose directly (remote players): ground attitude from the world, no dynamics. `aside`: its speed sideways (+ = right). */
  pose(x: number, y: number | null, z: number, yaw: number, speed: number, dt: number, world: BuggyWorld, aside = 0) {
    if (dt > 0) {
      // (positions come in steps: smoothed, and on until it is clearly over)
      const a = (Math.abs(speed) - Math.abs(this.v)) / dt;
      this.slowing += (clamp(-a, -20, 20) - this.slowing) * Math.min(1, dt * 7);
      this.braking = this.slowing > (this.braking ? 1 : 3);
    }
    if (dt > 0) this.trim(dt, speed * Math.atan2(Math.sin(yaw - this.yaw), Math.cos(yaw - this.yaw)) / dt, this.slowing < 0.5);
    this.pos.x = x; this.pos.z = z; this.yaw = yaw; this.v = speed;
    if (this.spec.tyres) {
      // another player's car: how far it slides shows in where it goes against where it points
      this.vLat = aside; this.grip = this.gripUnder(world);
      const slip = Math.abs(speed) + Math.abs(aside) > 4 ? clamp((Math.atan2(Math.abs(aside), Math.abs(speed)) - 0.16) / 0.3, 0, 1) : 0;
      this.tyres.rear += (slip - this.tyres.rear) * Math.min(1, dt * 10); this.tyres.front = this.tyres.rear * 0.6;
    }
    this.attitude(world);
    this.pos.y = y ?? this.groundY;
    if (this.spec.ride) {
      const k = dt > 0 ? 1 - Math.exp(-dt * 9) : 1;
      this.pitch += (this.roadPitch - this.pitch) * k; this.roll += (this.roadRoll - this.roll) * k;
      this.wheelTravel(this.spec.ride.travel);
    }
    for (let i = 0; i < this.spin.length; i++) this.spin[i] += (speed * dt) / this.spec.wheelRadius;
    this.updateQuaternion();
  }

  /** Stand a tipped buggy back on its wheels. */
  rightUp(world: BuggyWorld) {
    this.place(this.pos.x, this.pos.z, this.yaw, world);
  }

  /** Move the flaps to what the car is doing: braking, pulling along a straight, or anything else. `lat` = sideways acceleration. */
  private trim(h: number, lat: number, pulling: boolean) {
    if (!this.spec.aero) return;
    const open = this.flap > 0.5; // (a little slack, so they don't flutter)
    const want = this.braking && this.v > 7 ? -1 : pulling && !this.braking && this.v > (open ? 11 : 14) && Math.abs(lat) < (open ? 4 : 2.5) ? 1 : 0;
    this.flap += clamp(want - this.flap, -7 * h, 7 * h);
  }

  /** One step on the race car's tyres (tyres.ts): speeds, turning rate and heading. Returns how far the centre of mass is behind the origin. */
  private slide(h: number, t: NonNullable<BuggySpec['tyres']>, ctl: BuggyControls, cdA: number, load: number, brake: number, backing: boolean) {
    const sp = this.spec, m = this.motion, sinP = Math.sin(this.pitch), down = this.grounded ? 1 : 0;
    // a key is all or nothing, a foot is not
    this.pedal += clamp(this.throttle - this.pedal, -8 * h, 4 * h);
    const max = sp.motor!.max;
    let motor = backing ? -(ctl.reverse ?? 0) * REV_ACC * (1 - Math.min(1, Math.max(0, -this.v) / REV_MAX))
      : this.freePlay && this.driverPush ? this.pedal * sp.motor!.acc * Math.max(0, 1 - Math.max(0, this.v) / max) * clamp(1 - Math.max(0, sinP) / FREE_GRADE, 0, 1) : 0;
    motor += this.pushForce / sp.mass;
    m.v = this.v; m.vLat = this.vLat; m.w = this.turn;
    this.tyres.step(h, m, {
      steer: this.steer, motor: motor * down, brake: brake * sp.brake * down, hand: (ctl.hand ?? 0) * t.hand * down,
      hill: -G * sinP * down, side: G * Math.sin(this.roll) * down, drag: (sp.crr * G + (0.5 * RHO * cdA * this.v * this.v) / sp.mass) * (down || 0.5),
      load: G * Math.cos(this.pitch) * Math.cos(this.roll) * load * down, mu: sp.mu, grip: this.grip,
    }, t, sp.frontFwd, sp.wheelbase, sp.track);
    const lat = (m.vLat - this.vLat) / h + m.w * m.v;
    this.v = m.v; this.vLat = m.vLat; this.turn = m.w;
    this.yaw -= this.turn * h;
    this.events.skid = Math.max(this.events.skid, this.tyres.front, this.tyres.rear);
    this.lean += (clamp(-lat * 0.0022, -0.05, 0.05) - this.lean) * Math.min(1, h * 8);
    return -t.cg;
  }

  /** the ground or deck under (x, z), from about the height `ref` (the headlight beam lies on it) */
  groundAt(world: BuggyWorld, x: number, z: number, ref: number) { return groundAt(world, x, z, ref); }

  wake() { this.sleeping = false; }

  /** Advance dt seconds (substepped so no move is longer than SUBSTEP_MOVE). */
  step(dt: number, ctl: BuggyControls, world: BuggyWorld) {
    const ev = this.events;
    ev.impact = 0; ev.bump = 0; ev.scrape = 0; ev.skid = 0; ev.tipped = false;
    if (dt <= 0) return;
    if (this.held) {
      this.v = this.vLat = this.vy = this.turn = 0;
      this.pushForce = 0;
      this.updateQuaternion();
      return;
    }
    if (this.sleeping) {
      if (this.occupied || !this.brakeHold) this.sleeping = false;
      else return;
    }
    const speed = Math.max(Math.abs(this.v), Math.abs(this.vLat), Math.abs(this.vy));
    const n = Math.min(MAX_SUBSTEPS, Math.max(1, Math.ceil((speed * dt) / SUBSTEP_MOVE)));
    const h = dt / n;
    if (world.boxes?.n) this.shoved(world);
    if (this.spec.tyres) {
      this.grip = this.gripUnder(world);
    }
    for (let i = 0; i < n; i++) this.substep(h, ctl, world);
    this.pushForce = 0;
    this.updateQuaternion();
    if (!this.occupied && this.brakeHold && this.grounded && Math.abs(this.v) < 0.01 && Math.abs(this.vLat) < 0.01 && Math.abs(this.vy) < 0.05 && this.settled()) {
      this.v = this.vLat = this.vy = 0;
      this.sleeping = true;
    }
  }

  private substep(h: number, ctl: BuggyControls, world: BuggyWorld) {
    const sp = this.spec;
    // ---- steering (driver's cable steering: limited lock, less at speed)
    const lock = sp.maxSteer / (1 + (this.v / sp.steerFade) ** 2);
    const slides = sp.tyres && this.occupied && !this.tipped ? sp.tyres : null;
    let steerTarget = this.tipped ? 0 : clamp(ctl.steer, -1, 1) * lock, rate = sp.steerRate ?? STEER_RATE;
    if (slides) {
      // full lock is a little more than the tightest bend the tyres can hold at this speed: held, it washes out. The wheels
      // trail the way the car really moves, as a kart's do in loose hands: that is most of the countersteer in a slide
      const most = Math.min(sp.maxSteer, Math.atan((sp.wheelbase * sp.mu * this.grip * slideGrip(Math.abs(this.v) * this.tyres.best) * G) / Math.max(1, this.v * this.v)) + slides.over);
      const path = this.v > 0 ? Math.atan2(this.vLat + this.turn * (sp.frontFwd - slides.cg), Math.max(3, this.v)) : 0;
      const trail = this.v > 3 ? path * 0.75 * Math.min(1, (this.v - 3) / 4) : 0;
      steerTarget = clamp(ctl.steer, -1, 1) * most + trail;
      // in slow bends the wheels turn no further into the bend than where the front tyres grip best (a driver feels that, a key doesn't)
      const slow = slowness(this.speed, slides), side = Math.sign(ctl.steer);
      if (slow > 0 && side && this.v > 0) {
        const far = this.tyres.best * slides.help.hold + 0.2 * (1 / slow - 1) + 0.2 * Math.max(0, 4 - this.v);
        steerTarget = side * Math.min(side * steerTarget, side * path + far);
      }
      steerTarget = clamp(steerTarget, -sp.maxSteer, sp.maxSteer);
      rate *= 1.6;
    }
    this.steer += clamp(steerTarget - this.steer, -rate * h, rate * h);

    // ---- ground attitude here
    this.attitude(world);
    const sinP = Math.sin(this.pitch), cosP = Math.cos(this.pitch);
    const traction = this.grounded && !this.tipped;

    // ---- longitudinal
    // S brakes to a stop, then backs up while held (free play and races alike; a held buggy stays put)
    const backing = traction && (ctl.reverse ?? 0) > 0 && ctl.push <= 0 && this.v < 0.4;
    // free play: W while rolling backwards also brakes, so it stops and pulls away instead of waiting to stop first
    // (races: the pushers push, and W adds the driver's own shove under 15 mph: racePush)
    const pushBrake = this.freePlay && this.driverPush && ctl.push > 0 && this.v < 0 ? clamp(ctl.push, 0, 1) : 0;
    const brake = backing ? 0 : Math.max(clamp(ctl.brake, 0, 1), pushBrake, this.brakeHold && !this.occupied ? 1 : 0);
    this.braking = this.occupied && (brake > 0.05 || (!!sp.tyres && (ctl.hand ?? 0) > 0));
    this.throttle = this.occupied && !this.braking ? clamp(backing ? ctl.reverse ?? 0 : ctl.push, 0, 1) : 0;
    let cdA = sp.cdA, load = 1; // load: weight on the tyres with the wings' downforce, 1 = the car's own
    if (sp.aero) {
      this.trim(h, this.v * this.v * Math.tan(this.steer) / sp.wheelbase, this.throttle > 0.2);
      const f = this.flap, a = sp.aero;
      cdA += (f > 0 ? a.open - cdA : a.brake - cdA) * Math.abs(f);
      if (this.v > 0) load += 0.5 * RHO * (a.grip + (a.low - a.grip) * Math.max(0, f)) * this.v * this.v / (sp.mass * G);
    }
    let drive = -G * sinP;
    let resist: number;
    if (this.tipped) {
      resist = SCRAPE_MU * G;
      drive *= 0.6;
    } else if (traction) {
      const grade = Math.max(0, sinP);
      const pmax = this.freePlay ? sp.motor?.max ?? FREE_MAX : PUSH_MAX, pacc = this.freePlay ? sp.motor?.acc ?? FREE_ACC : PUSH_ACC, pgrade = this.freePlay ? FREE_GRADE : PUSH_GRADE;
      const pushOk = ctl.push > 0 && this.driverPush && (this.freePlay || this.v > -0.3) && this.v < pmax;
      if (pushOk) drive += clamp(ctl.push, 0, 1) * pacc * (1 - Math.max(0, this.v) / pmax) * clamp(1 - grade / pgrade, 0, 1);
      if (this.pushForce > 0) drive += this.pushForce / sp.mass;
      if (this.racePush && ctl.push > 0 && this.v > -0.3 && this.v < RACE_PUSH_MAX) {
        drive += clamp(ctl.push, 0, 1) * RACE_PUSH_ACC * clamp((RACE_PUSH_MAX - Math.max(0, this.v)) / RACE_PUSH_FADE, 0, 1);
      }
      if (backing) drive -= clamp(ctl.reverse ?? 0, 0, 1) * REV_ACC * (1 - Math.min(1, Math.max(0, -this.v) / REV_MAX));
      resist = sp.crr * G * cosP + (0.5 * RHO * cdA * this.v * this.v) / sp.mass + brake * sp.brake;
    } else {
      drive = 0;
      resist = (0.5 * RHO * sp.cdA * this.v * this.v) / sp.mass;
    }
    const swing = slides ? this.slide(h, slides, ctl, cdA, load, brake, backing) : 0;
    if (!slides) { this.v = resisted(this.v, drive, resist, h); this.turn = 0; this.tyres.reset(); }

    // ---- yaw, grip, tipping
    if (traction && !slides) {
      let k = Math.tan(this.steer) / sp.wheelbase;            // curvature (+ = turning right)
      const gLat = G * Math.sin(this.roll);                   // + = road falls away to the right
      const grip = sp.mu * G * Math.cos(this.roll) * load;
      let aLat = this.v * this.v * k;                          // centripetal, + = toward the right
      const need = aLat - gLat;                                // what the tyres must supply
      if (Math.abs(need) > grip && Math.abs(this.v) > 0.5) {
        const excess = Math.abs(need) - grip;
        this.events.skid = Math.max(this.events.skid, excess / grip);
        aLat = gLat + Math.sign(need) * grip;
        k = aLat / (this.v * this.v);
        // scrubbing tyres bleed speed
        this.v = resisted(this.v, 0, Math.min(excess, grip) * 0.5, h);
      }
      this.yaw -= this.v * k * h;
      const demand = aLat - gLat;
      const ratio = demand / (sp.tipAccel * TIP_MARGIN * load);
      this.lean = Math.abs(ratio) > 0.7 ? -Math.sign(ratio) * Math.min(1, (Math.abs(ratio) - 0.7) / 0.3) * 0.06 : this.lean * 0.9;
      if (Math.abs(ratio) > 1) {
        this.tipTimer += h;
        if (this.tipTimer > TIP_TIME) {
          this.tipped = demand > 0 ? -1 : 1;                   // turning right throws it onto its left side
          this.events.tipped = true;
          // the slide carries on sideways out of the turn
          this.vLat += -this.tipped * -Math.abs(this.v) * 0.25;
        }
      } else this.tipTimer = Math.max(0, this.tipTimer - 3 * h);
    }
    if (this.tipped) {
      this.tipAngle = Math.min(1.35, this.tipAngle + h * 4);
      this.lean = 0;
    }
    // tyres (or the shell) kill sideways slip
    const latDamp = this.tipped ? SCRAPE_MU * G : traction ? sp.mu * G : 0;
    if (!slides) this.vLat = resisted(this.vLat, 0, latDamp, h);

    // ---- move with swept collisions
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    // (it turns about its centre of mass, which is `swing` behind the origin)
    const s0 = Math.sin(this.yaw + this.turn * h), c0 = Math.cos(this.yaw + this.turn * h);
    const dx = (-s * this.v + c * this.vLat) * h - swing * (s - s0);
    const dz = (-c * this.v - s * this.vLat) * h - swing * (c - c0);
    const x0 = this.pos.x, z0 = this.pos.z;
    this.move(dx, dz, world);
    const moved = Math.hypot(this.pos.x - x0, this.pos.z - z0) * Math.sign(this.v || 1);
    this.odometer += Math.abs(moved);
    if (slides) sp.wheels.forEach((w, i) => { if (!(w.steer ? this.tyres.lockedF : this.tyres.lockedR)) this.spin[i] += (this.v * h) / sp.wheelRadius; });
    else if (!this.tipped) for (let i = 0; i < this.spin.length; i++) this.spin[i] += moved / sp.wheelRadius;

    // ---- vertical: follow the wheel plane, bottom out on the belly, fly over sharp crests
    const prevGround = this.groundY;
    const scrape = this.attitude(world);
    let target = this.groundY;
    if (scrape > 0) {
      target += scrape;
      this.events.scrape = Math.max(this.events.scrape, scrape);
      this.v = resisted(this.v, 0, SCRAPE_MU * G * Math.min(1, 0.3 + scrape / 0.03), h);
    }
    if (this.tipped) {
      target += sp.section(0.3).hw * Math.sin(this.tipAngle) * 0.8;
    }
    const groundVy = clamp((this.groundY - prevGround) / h, -6, 6);
    if (sp.ride && !this.tipped) { this.spring(sp.ride, target, groundVy, h); return; }
    this.vy -= G * h;
    this.pos.y += this.vy * h;
    if (this.pos.y <= target) {
      const into = groundVy - this.vy;
      if (into > 1.2) {
        this.events.bump = Math.max(this.events.bump, into);
        this.v *= 1 - Math.min(0.2, (into - 1.2) * 0.04);
      }
      this.pos.y = target;
      this.vy = Math.max(this.vy, Math.min(groundVy, 3));
      this.grounded = true;
    } else {
      this.grounded = this.pos.y - target < AIR_GAP;
    }
  }

  /**
   * The body on its springs over the wheels' plane: short bumps stay in the wheels, hills carry it. The tyres never pull it
   * down (past the droop it flies), and at the end of the travel the road lifts it.
   */
  private spring(r: NonNullable<BuggySpec['ride']>, road: number, roadVy: number, h: number) {
    const w = 2 * Math.PI * r.hz, c = 2 * r.damp * w;
    this.climb += (roadVy - this.climb) * (1 - Math.exp(-h / 0.06));
    const gap = this.pos.y - road;
    this.vy += (gap > r.travel ? -G : Math.max(-G, -(w * w * gap + c * (this.vy - this.climb)))) * h;
    this.pos.y += this.vy * h;
    const least = road - r.travel;
    if (this.pos.y < least) {
      const into = roadVy - this.vy;
      if (into > 1.2) {
        this.events.bump = Math.max(this.events.bump, into);
        this.v *= 1 - Math.min(0.2, (into - 1.2) * 0.04);
      }
      this.pos.y = least;
      this.vy = Math.max(this.vy, Math.min(roadVy, 3));
    }
    this.grounded = this.pos.y - road < r.travel + AIR_GAP;
    this.pitchV += (w * w * (this.roadPitch - this.pitch) - c * this.pitchV) * h;
    this.rollV += (w * w * (this.roadRoll - this.roll) - c * this.rollV) * h;
    this.pitch += this.pitchV * h; this.roll += this.rollV * h;
    this.wheelTravel(r.travel);
  }

  private wheelTravel(most: number) {
    const up = Math.tan(this.pitch), over = Math.tan(this.roll);
    this.spec.wheels.forEach((w, i) => { this.travel[i] = clamp(this.wheelH[i] - (this.pos.y + up * w.fwd - over * w.x), -most, most * 1.6); });
  }

  /** the springs at rest on this ground */
  private rest() {
    this.pitch = this.roadPitch; this.roll = this.roadRoll;
    this.pitchV = this.rollV = this.climb = 0;
    this.travel.fill(0);
  }

  private settled() {
    return !this.spec.ride || (Math.abs(this.pos.y - this.groundY) < 0.004 && Math.abs(this.pitch - this.roadPitch) < 0.003 && Math.abs(this.roll - this.roadRoll) < 0.003);
  }

  /** mean of the ground under the left and the right wheels: two wheels on the grass cost half of what four do */
  private gripUnder(world: BuggyWorld): number {
    if (!world.gripAt) return 1;
    const p = this.pos, x = Math.cos(this.yaw) * 0.6, z = -Math.sin(this.yaw) * 0.6, v = this.speed;
    return (world.gripAt(p.x + x, p.y, p.z + z, v) + world.gripAt(p.x - x, p.y, p.z - z, v)) / 2;
  }

  /**
   * Sample the three wheel contacts and set pitch / roll / groundY (the wheel plane's height at the origin).
   * Returns how far the ground pokes through the belly line (m, 0 when clear).
   */
  private attitude(world: BuggyWorld): number {
    const sp = this.spec;
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    const ws = sp.wheels;
    const ref = this.pos.y;
    for (let i = 0; i < ws.length; i++) {
      const w = ws[i];
      const x = this.pos.x - s * w.fwd + c * w.x;
      const z = this.pos.z - c * w.fwd - s * w.x;
      this.wheelH[i] = groundAt(world, x, z, ref, sp.climbsKerbs ? OVER_KERBS[0] : STEP_UP);
    }
    if (ws.length === 4) {
      // the race car: FL, FR, RL, RR; the plane through the axles' middles, tilted by the mean of both sides
      const [fl, fr, rl, rr] = this.wheelH;
      const front = (fl + fr) * 0.5, rear = (rl + rr) * 0.5;
      const slope = (front - rear) / (ws[0].fwd - ws[2].fwd);
      return this.settle(world, rear - slope * ws[2].fwd, slope, (fl + rl - fr - rr) * 0.5, ws[1].x - ws[0].x);
    }
    // pair and single wheel
    const pair: number[] = [], single: number[] = [];
    ws.forEach((w, i) => (w.x === 0 ? single : pair).push(i));
    const [a, b] = pair[0] != null && ws[pair[0]].x < 0 ? [pair[0], pair[1]] : [pair[1], pair[0]]; // a = left, b = right
    const hPair = (this.wheelH[a] + this.wheelH[b]) * 0.5;
    const hSingle = this.wheelH[single[0]];
    const fPair = ws[a].fwd, fSingle = ws[single[0]].fwd;
    const slope = (hPair - hSingle) / (fPair - fSingle);       // rise per metre forward
    const ground = hSingle + slope * (0 - fSingle);
    return this.settle(world, ground, slope, this.wheelH[a] - this.wheelH[b], ws[b].x - ws[a].x);
  }

  /** Take the wheel plane (height at the origin, rise per metre forward, drop left to right over `across`); returns the belly's penetration. */
  private settle(world: BuggyWorld, ground: number, slope: number, drop: number, across: number): number {
    const sp = this.spec, s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    this.groundY = ground;
    this.roadPitch = Math.atan(slope);
    this.roadRoll = Math.atan2(drop, across);
    if (!sp.ride || this.tipped) { this.pitch = this.roadPitch; this.roll = this.roadRoll; }
    // belly line vs the terrain between the wheels
    let worst = 0;
    const L = sp.length;
    for (const sb of BELLY_S) {
      const f = L * (0.5 - sb);
      const sec = sp.section(sb);
      const belly = ground + slope * f + (sec.zc - sec.down);
      const x = this.pos.x - s * f, z = this.pos.z - c * f;
      const pen = world.heightAt(x, z) - belly;
      if (pen > worst) worst = pen;
    }
    return worst;
  }

  /** Out of a vehicle that has driven into the buggy since the last step: aside, unless a wall is there. */
  private shoved(world: BuggyWorld) {
    const b = world.boxes!, s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    let deep = 0, nx = 0, nz = 0, id = 0, at = 0;
    for (const f of this.spec.circles) {
      if (!b.sweep(this.pos.x - s * f, this.pos.z - c * f, 0, 0, 0, this.pos.y + BODY_LO, this.pos.y + BODY_HI, this.spec.radius, _bh) || _bh.depth <= deep) continue;
      deep = _bh.depth; nx = _bh.nx; nz = _bh.nz; id = _bh.id; at = f;
    }
    if (!deep) return;
    this.boxContact(b, id, nx, nz, at);
    const k = Math.min(deep, SHOVE_STEP);
    this.move(nx * k, nz * k, world);
  }

  /**
   * The speed after touching box `id` with the circle at `f`: what comes in bounces off a little, a vehicle that comes
   * on takes the buggy along at SHOVE_MAX at most. Only sideways and along the road: nothing is thrown into the air.
   */
  private boxContact(b: MovingBoxes, id: number, nx: number, nz: number, f: number) {
    b.velocityAt(id, this.pos.x - Math.sin(this.yaw) * f, this.pos.z - Math.cos(this.yaw) * f, _bv);
    this.velocity(_V);
    const vn = _V.x * nx + _V.z * nz, on = _bv[0] * nx + _bv[1] * nz, rel = vn - on;
    if (rel >= 0) return;
    this.events.impact = Math.max(this.events.impact, -rel);
    const to = Math.max(vn, Math.min(SHOVE_MAX, on - RESTITUTION * rel));
    // scraping along it
    const tx = _V.x - vn * nx, tz = _V.z - vn * nz, k = 1 - 0.3 * Math.min(1, -rel / Math.max(1e-3, Math.hypot(tx, tz)));
    this.setVelocity(tx * k + to * nx, tz * k + to * nz);
  }

  /** Sweep a horizontal move against the colliders, curbs and other buggies; slide along what it hits. */
  private move(dx: number, dz: number, world: BuggyWorld) {
    for (let iter = 0; iter < 3; iter++) {
      const len = Math.hypot(dx, dz);
      if (len < 1e-7) return;
      const ux = dx / len, uz = dz / len;
      let tMin = len, nx = 0, nz = 0, other: BuggyBody | null = null, hit = false, box = -1, boxF = 0;
      const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
      const curbs = world.curbs;
      for (const p of this.probes) {
        // outward normal of the probe in the world
        const wnx = -s * p.nf + c * p.nx, wnz = -c * p.nf - s * p.nx;
        if (wnx * ux + wnz * uz < 0.15) continue;
        const px = this.pos.x - s * p.fwd + c * p.x, pz = this.pos.z - c * p.fwd - s * p.x;
        if (world.raycast) {
          for (const hgt of this.spec.climbsKerbs ? OVER_KERBS : [0.09, 0.32]) {
            _o.set(px, this.pos.y + hgt + p.fwd * Math.tan(this.pitch), pz);
            _d.set(ux, 0, uz);
            const r = world.raycast(_o, _d, len + SKIN);
            if (!r || Math.abs(r.normal.y) > 0.7) continue;
            const t = Math.max(0, r.distance - SKIN);
            if (t < tMin) {
              _n.set(r.normal.x, 0, r.normal.z).normalize();
              if (_n.x * ux + _n.z * uz > 0) _n.negate();
              tMin = t; nx = _n.x; nz = _n.z; other = null; hit = true;
            }
          }
        }
        if (curbs) {
          const ch = curbs.cross(px, pz, px + ux * (len + SKIN), pz + uz * (len + SKIN));
          if (ch) {
            if (ch.up && !this.spec.climbsKerbs) {
              const t = Math.max(0, ch.t * (len + SKIN) - SKIN);
              if (t < tMin) { tMin = t; nx = ch.nx; nz = ch.nz; other = null; hit = true; }
            } else if (p.nf > 0.5) {
              // the nose drops off a kerb, or the race car's rides up one: a jolt
              this.events.bump = Math.max(this.events.bump, 1.5);
            }
          }
        }
      }
      // swept circles against tree trunks (static: like a wall)
      if (world.trunks) {
        const t = this.sweepTrunks(world.trunks, ux, uz, len);
        if (t && t.t < tMin) { tMin = t.t; nx = t.nx; nz = t.nz; other = null; hit = true; }
      }
      // swept circles against vehicles
      if (world.boxes?.n) {
        for (const f of this.spec.circles) {
          if (!world.boxes.sweep(this.pos.x - s * f, this.pos.z - c * f, ux, uz, len + SKIN, this.pos.y + BODY_LO, this.pos.y + BODY_HI, this.spec.radius, _bh)) continue;
          const t = Math.max(0, _bh.t - SKIN);
          if (t < tMin) { tMin = t; nx = _bh.nx; nz = _bh.nz; other = null; hit = true; box = _bh.id; boxF = f; }
        }
      }
      // swept circles against the other buggies
      if (world.bodies) {
        for (const ob of world.bodies) {
          if (ob === this) continue;
          const reach = (this.spec.length + ob.spec.length) * 0.5 + len;
          if (Math.abs(ob.pos.x - this.pos.x) > reach || Math.abs(ob.pos.z - this.pos.z) > reach) continue;
          const t = this.sweepBody(ob, ux, uz, len);
          if (t && t.t < tMin) { tMin = t.t; nx = t.nx; nz = t.nz; other = ob; hit = true; box = -1; }
        }
      }
      this.pos.x += ux * tMin;
      this.pos.z += uz * tMin;
      if (!hit) return;
      // velocity response
      this.velocity(_V);
      const vn = _V.x * nx + _V.z * nz;
      if (box >= 0) this.boxContact(world.boxes!, box, nx, nz, boxF);
      else if (vn < 0) {
        this.events.impact = Math.max(this.events.impact, -vn);
        if (other) {
          other.velocity(_o);
          const rel = vn - (_o.x * nx + _o.z * nz);
          if (rel < 0) {
            const j = (-(1 + RESTITUTION) * rel) / (1 / this.mass + 1 / other.mass);
            _V.x += (j / this.mass) * nx; _V.z += (j / this.mass) * nz;
            _o.x -= (j / other.mass) * nx; _o.z -= (j / other.mass) * nz;
            other.setVelocity(_o.x, _o.z);
            other.events.impact = Math.max(other.events.impact, -rel);
            other.wake();
          }
        } else {
          _V.x -= (1 + RESTITUTION) * vn * nx;
          _V.z -= (1 + RESTITUTION) * vn * nz;
          // scraping along the wall
          const tx = _V.x - (_V.x * nx + _V.z * nz) * nx, tz = _V.z - (_V.x * nx + _V.z * nz) * nz;
          const k = Math.max(0, 1 - 0.3 * Math.min(1, -vn / Math.max(1e-3, Math.hypot(tx, tz))));
          _V.x = tx * k + (_V.x - tx); _V.z = tz * k + (_V.z - tz);
        }
        this.setVelocity(_V.x, _V.z);
      }
      // slide the rest of the move along the obstacle
      const rem = len - tMin;
      const rx = ux * rem, rz = uz * rem;
      const into = rx * nx + rz * nz;
      dx = rx - into * nx; dz = rz - into * nz;
    }
  }

  /** world horizontal velocity → v / vLat */
  setVelocity(vx: number, vz: number) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    this.v = -s * vx - c * vz;
    this.vLat = c * vx - s * vz;
  }

  /** earliest contact of this body's circles moving by (ux, uz)·len against the trunks around it */
  private sweepTrunks(trunks: TrunkQuery, ux: number, uz: number, len: number): { t: number; nx: number; nz: number } | null {
    const s1 = Math.sin(this.yaw), c1 = Math.cos(this.yaw);
    const R0 = this.spec.radius;
    const dx = ux * len, dz = uz * len;
    const a = dx * dx + dz * dz;
    const y = this.pos.y;
    let best: { t: number; nx: number; nz: number } | null = null;
    trunks.near(this.pos.x, -this.pos.z, this.spec.length * 0.5 + R0 + len, (cx, cy, r, base, top) => {
      if (y + 0.6 < base || y > top) return;
      const bx = cx, bz = -cy, R = R0 + r;
      for (const f1 of this.spec.circles) {
        const px = this.pos.x - s1 * f1 - bx, pz = this.pos.z - c1 * f1 - bz;
        const b = 2 * (px * dx + pz * dz);
        if (b >= 0) continue;                   // moving away
        const cc = px * px + pz * pz - R * R;
        let t: number;
        if (cc <= 0) t = 0;
        else {
          const disc = b * b - 4 * a * cc;
          if (disc < 0) continue;
          t = (-b - Math.sqrt(disc)) / (2 * a);
          if (t < 0 || t > 1) continue;
        }
        const dist = Math.max(0, t * len - SKIN);
        if (!best || dist < best.t) {
          const qx = px + dx * t, qz = pz + dz * t, ql = Math.hypot(qx, qz) || 1;
          best = { t: dist, nx: qx / ql, nz: qz / ql };
        }
      }
    });
    return best;
  }

  /** earliest contact of this body's circles moving by (ux, uz)·len against `ob`'s circles */
  private sweepBody(ob: BuggyBody, ux: number, uz: number, len: number): { t: number; nx: number; nz: number } | null {
    const s1 = Math.sin(this.yaw), c1 = Math.cos(this.yaw), s2 = Math.sin(ob.yaw), c2 = Math.cos(ob.yaw);
    const R = this.spec.radius + ob.spec.radius;
    let best: { t: number; nx: number; nz: number } | null = null;
    const dx = ux * len, dz = uz * len;
    const a = dx * dx + dz * dz;
    for (const f1 of this.spec.circles) {
      const ax = this.pos.x - s1 * f1, az = this.pos.z - c1 * f1;
      for (const f2 of ob.spec.circles) {
        const bx = ob.pos.x - s2 * f2, bz = ob.pos.z - c2 * f2;
        const px = ax - bx, pz = az - bz;
        const b = 2 * (px * dx + pz * dz);
        const cc = px * px + pz * pz - R * R;
        if (b >= 0) continue;                   // moving apart
        let t: number;
        if (cc <= 0) t = 0;                     // already touching: no further approach
        else {
          const disc = b * b - 4 * a * cc;
          if (disc < 0) continue;
          t = (-b - Math.sqrt(disc)) / (2 * a);
          if (t < 0 || t > 1) continue;
        }
        const dist = Math.max(0, t * len - SKIN * 0.5);
        if (!best || dist < best.t) {
          const qx = px + dx * t, qz = pz + dz * t, ql = Math.hypot(qx, qz) || 1;
          best = { t: dist, nx: qx / ql, nz: qz / ql };
        }
      }
    }
    return best;
  }

  /** Compose the world attitude (yaw, ground pitch / roll, lean, tip) into `quaternion`. */
  updateQuaternion() {
    const roll = this.roll + this.lean + this.tipped * this.tipAngle;
    // three: pitch about x (+ = nose up for a nose toward -z), roll about z (+ = right side down → rotation -z)
    _e.set(this.pitch, this.yaw, -roll, 'YXZ');
    this.quaternion.setFromEuler(_e);
  }
}

/** Ground under a wheel: terrain, or a collider top within STEP_UP above it (bridges, decks, plates). */
function groundAt(world: BuggyWorld, x: number, z: number, ref: number, step = STEP_UP): number {
  let h = world.heightAt(x, z);
  if (world.raycast) {
    const top = Math.max(h, ref) + step + 0.25;
    _o.set(x, top, z);
    _d.set(0, -1, 0);
    const r = world.raycast(_o, _d, top - h + 0.5);
    if (r && r.normal.y > 0.6 && r.point.y > h && r.point.y <= Math.max(h, ref) + step) h = r.point.y;
  }
  return h;
}

/** v after dt under a driving acceleration and a resisting one that can stop it (but never reverse it). */
export function resisted(v: number, drive: number, resist: number, h: number): number {
  if (Math.abs(v) < 1e-6) {
    if (Math.abs(drive) <= resist) return 0;
    return (drive - Math.sign(drive) * resist) * h;
  }
  const nv = v + (drive - Math.sign(v) * resist) * h;
  if (Math.sign(nv) !== Math.sign(v) && Math.abs(drive) <= resist) return 0;
  return nv;
}

export function clamp(x: number, a: number, b: number) { return x < a ? a : x > b ? b : x; }
