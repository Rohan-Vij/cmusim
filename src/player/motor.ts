import * as THREE from 'three';
import { CharacterWorld, type CapsuleShape, type Contacts, type GroundHit } from '../physics/capsule';
import type { Collider } from '../physics/colliders';
import { TrunkSet, type TrunkTree } from '../physics/trunks';
import { KeyboardInput } from './input';
import type { ModeContext, ModeInput, ModeRayHit } from './modes';
import type { PlayerState } from './state';

/**
 * The walking and flying physics of the player (src/player.ts), in its own chunk (loaded right after boot; the
 * controller stands on the terrain until it arrives). Every move is swept against the collision world
 * (src/physics/capsule.ts) in substeps no longer than half the body radius, so nothing tunnels at any speed.
 */

export const EYE = 1.65;           // eye above the feet (m)
export const CROUCH_EYE = 1.05;
export const RADIUS = 0.3;         // body radius
export const HEIGHT = 1.8;         // body height
const CROUCH_HEIGHT = 1.25;
const STEP = 0.36;          // climbable step (curbs, stair risers up to 0.35 m)
const SNAP = 0.36;          // stick to the ground going down stairs and ramps (while grounded)
const WALK = 2.6;           // m/s: a brisk pace (faster than a real 1.5 m/s walk, so the 1:1 campus doesn't drag)
export const RUN = 8;       // Shift
const CROUCH_SPEED = 0.9;   // C / Ctrl
const ACCEL = 20;           // m/s² on the ground, speeding up
const DECEL = 26;           // m/s² on the ground, slowing down and turning
const AIR_ACCEL = 2.5;
const FLY = 45;
const FLY_ACCEL = 80;
/** leaving flight: horizontal speed above RUN eases away with this time constant (s), gone in about 0.3 s */
const FLY_EXIT_TAU = 0.08;
const FLY_EXIT_EASE = 0.35;
const GRAVITY = 9.81;
const JUMP = 4.2;           // ≈ 0.9 m
const COYOTE = 0.12;        // s after walking off a ledge during which a jump still works
const JUMP_BUFFER = 0.15;   // s a jump press is remembered before landing
const MAX_STEP_MOVE = RADIUS * 0.5;
const MAX_SUBSTEPS = 96;

const WALK_SHAPE: CapsuleShape = { radius: RADIUS, bottom: STEP, height: HEIGHT, vertical: false };
const CROUCH_SHAPE: CapsuleShape = { radius: RADIUS, bottom: STEP, height: CROUCH_HEIGHT, vertical: false };
const FLY_SHAPE: CapsuleShape = { radius: RADIUS, bottom: 0.05, height: HEIGHT, vertical: true };

/** What one update did (the controller's camera reacts to it; the walk audit reads it). */
export interface StepInfo {
  substeps: number;
  wall: boolean;
  ceiling: boolean;
  trunk: boolean;
  /** total step-up this update (m) */
  stepUp: number;
  /** signed sum of the ground snaps (step-ups positive), for the camera's step smoothing */
  rise: number;
  landed: boolean;
  /** fall speed at landing (m/s), 0 without a landing */
  impact: number;
}

export class Motor {
  readonly world: CharacterWorld;
  /** keyboard and mouse (in this chunk: nothing moves before it has loaded anyway) */
  readonly keyboard = new KeyboardInput();
  crouching = false;
  private sinceGround = 0;
  private jumpBuffer = 0;
  private readonly prev = new THREE.Vector3();
  private readonly contacts: Contacts = { wall: false, ceiling: false, trunk: false, push: new THREE.Vector3() };
  private readonly hit: GroundHit = { y: 0, normal: new THREE.Vector3(), mesh: false, steep: false };
  private readonly best: GroundHit = { y: 0, normal: new THREE.Vector3(), mesh: false, steep: false };

  /** camera: eye height (eases into a crouch), step smoothing, landing dip (a damped spring), head bob */
  eyeHeight = EYE;
  private eyeLag = 0;
  private dip = 0;
  private dipVel = 0;
  private bobPhase = 0;
  private bobAmp = 0;
  private treesRequested = false;
  /** standing on a moving box (the train): its id and where on it (u, w in its frame), carried along each frame */
  private ride: { id: number; u: number; w: number } | null = null;
  private readonly rideXZ = [0, 0];
  /** the ridden box's velocity at the feet (world x, z; m/s): a jump or a step off keeps it, a landing drops it */
  private readonly carry = [0, 0];

  /** `heightAt(x, y, z?)`: terrain elevation at local east / north (z: the asking point's height, for the tunnel) */
  constructor(private readonly heightAt: (x: number, y: number, z?: number) => number) {
    this.world = new CharacterWorld((x, z, y) => heightAt(x, -z, y));
  }

  setTrees(trees: TrunkTree[]) { this.world.trunks = new TrunkSet(trees, this.heightAt); }

  /** The collision world; the first one also loads the tree trunks from public/data/trees.json (unless set). */
  setCollider(c: Collider | null) {
    this.world.collider = c;
    if (!c || this.treesRequested || typeof fetch === 'undefined') return;
    this.treesRequested = true;
    fetch(`${import.meta.env.BASE_URL}data/trees.json`).then((r) => r.json()).then((t: TrunkTree[] | { trees?: TrunkTree[] }) => {
      if (!this.world.trunks) this.setTrees(Array.isArray(t) ? t : t.trees ?? []);
    }).catch(() => { /* no trunks: trees stay walk-through */ });
  }

  resetCamera() { this.eyeLag = this.dip = this.dipVel = 0; }

  /**
   * Camera height over the feet for this frame: the eye eases into and out of a crouch and over steps (the
   * feet are exact), dips on hard landings and bobs lightly while walking (`bob`).
   */
  cameraHeight(dt: number, s: PlayerState, bob: boolean, ev: StepInfo): number {
    this.eyeHeight += ((s.mode === 'walk' && this.crouching ? CROUCH_EYE : EYE) - this.eyeHeight) * (1 - Math.exp(-dt * 12));
    this.eyeLag = Math.max(-0.5, Math.min(0.5, this.eyeLag - ev.rise)) * Math.exp(-dt * 14);
    if (Math.abs(this.eyeLag) < 1e-4) this.eyeLag = 0;
    if (ev.impact > 2.5) this.dipVel -= Math.min(2.2, ev.impact * 0.18);
    const k = 140, damp = 2 * Math.sqrt(k) * 0.9;
    this.dipVel += (-k * this.dip - damp * this.dipVel) * dt;
    this.dip += this.dipVel * dt;
    if (this.dip < -0.25) { this.dip = -0.25; this.dipVel = Math.max(this.dipVel, 0); }
    // one bump per step (≈ 0.7 m), fading in with speed on the ground
    const sp = s.speed;
    const walking = bob && s.mode === 'walk' && s.grounded && sp > 0.2;
    this.bobAmp += ((walking ? 0.012 + Math.min(1, sp / RUN) * 0.03 : 0) - this.bobAmp) * (1 - Math.exp(-dt * 6));
    let b = 0;
    if (this.bobAmp > 1e-4) {
      this.bobPhase = (this.bobPhase + (sp * dt) / (sp > 3 ? 1.6 : 1.4) * Math.PI * 2) % (Math.PI * 2);
      b = this.bobAmp * (Math.abs(Math.sin(this.bobPhase)) - 0.5);
    }
    return this.eyeHeight + this.eyeLag + this.dip + b;
  }

  /** A jump press: remembered for JUMP_BUFFER seconds. */
  pressJump() { this.jumpBuffer = JUMP_BUFFER; }

  /** seconds left of the speed ease after leaving flight */
  private flyExitEase = 0;
  /** left flight and not yet landed: ground-strength steering in the air */
  private flyExitAir = false;

  /**
   * Flight just ended (F / LAND): flying runs at 45-135 m/s and plain air control can't steer that, so the speed
   * eases down to a run over about 0.3 s and the body steers like on the ground until it lands. Only after flight:
   * a swing or zip release keeps its momentum.
   */
  leftFlight() { this.flyExitEase = FLY_EXIT_EASE; this.flyExitAir = true; }
  /** a mode (swing, drive) took over, or flight began again: no exit handling */
  clearFlightExit() { this.flyExitEase = 0; this.flyExitAir = false; }

  walk(dt: number, inp: ModeInput, s: PlayerState, ev: StepInfo) {
    const v = s.velocity, feet = s.position, world = this.world;

    // standing on a moving box (a train car): go where that spot on it has gone since the last step. The body's
    // velocity is relative to the box while it rides; the box's own motion is in `carry`
    const rodeBox = this.ride ? this.ride.id : -1;
    if (this.ride) {
      if (s.grounded && world.boxes?.toWorld(this.ride.id, this.ride.u, this.ride.w, this.rideXZ)) {
        feet.x = this.rideXZ[0];
        feet.z = this.rideXZ[1];
        world.boxes.velocityAt(this.ride.id, feet.x, feet.z, this.carry);
      } else this.ride = null;
    }
    let rideBox = -1;

    // crouch (C / Ctrl): stand up again only where there is headroom
    if (inp.up < 0) this.crouching = true;
    else if (this.crouching && world.headroom(feet, CROUCH_HEIGHT - RADIUS, HEIGHT - RADIUS, RADIUS)) this.crouching = false;
    const shape = this.crouching ? CROUCH_SHAPE : WALK_SHAPE;

    // wish velocity on the ground plane, from the camera yaw
    const sn = Math.sin(inp.yaw), cs = Math.cos(inp.yaw);
    let wx = -sn * inp.forward + cs * inp.right;
    let wz = -cs * inp.forward - sn * inp.right;
    const wl = Math.hypot(wx, wz);
    if (wl > 1) { wx /= wl; wz /= wl; }
    const speed = this.crouching ? CROUCH_SPEED : inp.sprint ? RUN : WALK;
    const tx = wx * speed, tz = wz * speed;
    if (this.flyExitEase > 0) {
      // just out of flight: the excess over a run eases away (keeps the heading, never adds speed)
      const hs = Math.hypot(v.x, v.z);
      if (hs > RUN) {
        this.flyExitEase -= dt;
        const ns = this.flyExitEase > 0 ? RUN + (hs - RUN) * Math.exp(-dt / FLY_EXIT_TAU) : RUN;
        v.x *= ns / hs; v.z *= ns / hs;
      } else this.flyExitEase = 0;
    }
    if (s.grounded || this.flyExitAir) {
      // speed up gently, stop and turn more firmly: no ice, no instant start
      const faster = wl > 0.01 && v.x * tx + v.z * tz >= 0 && tx * tx + tz * tz >= v.x * v.x + v.z * v.z - 1e-6;
      approach2(v, tx, tz, (faster ? ACCEL : DECEL) * dt);
    } else if (wl > 0.01) {
      // air control only adds along the wish direction, up to the target speed: it steers and can brake (pull back),
      // but never drags a faster body (a running jump, a jump off the train) down to walking speed
      airAccelerate(v, wx, wz, speed, AIR_ACCEL * dt);
    }

    // jump: buffered press, coyote time after leaving a ledge
    if (s.grounded) this.sinceGround = 0; else this.sinceGround += dt;
    if (this.jumpBuffer > 0) this.jumpBuffer -= dt;
    if (this.jumpBuffer > 0 && this.sinceGround <= COYOTE && !this.crouching && v.y <= 0.5) {
      v.y = JUMP;
      s.grounded = false;
      this.sinceGround = COYOTE + 1;
      this.jumpBuffer = 0;
    }
    if (!s.grounded) v.y -= GRAVITY * dt;
    else v.y = Math.min(v.y, 0);

    const dist = Math.max(Math.hypot(v.x, v.z), Math.abs(v.y)) * dt;
    const n = Math.min(MAX_SUBSTEPS, Math.max(1, Math.ceil(dist / MAX_STEP_MOVE)));
    const h = dt / n;
    const fallSpeed = -v.y;
    let grounded = s.grounded;
    for (let i = 0; i < n; i++) {
      const prev = this.prev.copy(feet);
      feet.x += v.x * h;
      feet.z += v.z * h;
      feet.y += v.y * h;
      const c = this.contacts;
      c.wall = c.ceiling = c.trunk = false; c.push.set(0, 0, 0);
      world.resolve(feet, prev, shape, c);
      const resolvedY = feet.y;
      if (c.wall) ev.wall = true;
      if (c.trunk) ev.trunk = true;
      if (c.ceiling) { ev.ceiling = true; if (v.y > 0) v.y = 0; }
      // slide along walls: drop the velocity going into them
      const px = c.push.x, pz = c.push.z, pl = Math.hypot(px, pz);
      if (pl > 1e-6) {
        const d = (v.x * px + v.z * pz) / pl;
        if (d < 0) { v.x -= (px / pl) * d; v.z -= (pz / pl) * d; }
      }

      // ground: from a step above the higher of the two positions down through the move (plus snap when grounded)
      const top = Math.max(prev.y, feet.y) + STEP;
      const reach = grounded && v.y <= 0 ? SNAP : 0.02;
      const g = this.probe(feet, top, Math.min(prev.y, feet.y) - reach);
      if (g && !g.steep && feet.y <= g.y + 0.02) {
        const rise = g.y - feet.y;
        feet.y = g.y;
        if (v.y < 0) v.y = 0;
        if (!grounded) {
          ev.landed = true;
          if (fallSpeed > ev.impact) ev.impact = fallSpeed;
        }
        grounded = true;
        rideBox = g.box ?? -1;
        if (Math.abs(rise) > 0.03) {
          ev.rise += rise;
          if (rise > 0) ev.stepUp += rise;
        }
      } else if (g && g.steep && feet.y < g.y) {
        rideBox = -1;
        // too steep to stand on: out along the surface normal, so gravity slides the body down it
        const pen = g.y - feet.y;
        feet.addScaledVector(g.normal, pen * g.normal.y);
        const d = v.dot(g.normal);
        if (d < 0) v.addScaledVector(g.normal, -d);
        grounded = false;
      } else {
        grounded = false;
        rideBox = -1;
      }

      // the terrain is a heightfield: never inside it. A rise taller than a step that the probe could not see
      // (a lidar cliff at a retaining wall) blocks like a wall.
      const t = world.heightAt(feet.x, feet.z, feet.y);
      if (t > Math.max(prev.y, feet.y) + STEP && prev.y >= world.heightAt(prev.x, prev.z, prev.y) - 0.05) {
        feet.x = prev.x; feet.z = prev.z;
        v.x = 0; v.z = 0;
      } else if (feet.y < t) feet.y = t;

      // a ceiling lower than the body: the head doesn't fit (the ground pushed back up what the ceiling pushed
      // down, or there is no room over the body), so this substep is undone
      if (c.ceiling && (feet.y > resolvedY + 0.01 || (grounded && !world.headroom(feet, shape.bottom + RADIUS, shape.height - RADIUS, RADIUS)))) {
        feet.copy(prev);
        v.x = 0; v.z = 0;
        if (v.y > 0) v.y = 0;
      }
      ev.substeps++;
    }
    s.grounded = grounded;
    if (grounded) this.clearFlightExit();
    // on a moving box: remember the spot on it, to be carried with it next step
    if (grounded && rideBox >= 0 && world.boxes?.toLocal(rideBox, feet.x, feet.z, this.rideXZ)) this.ride = { id: rideBox, u: this.rideXZ[0], w: this.rideXZ[1] };
    else this.ride = null;
    // momentum across the box's edge: leaving it (a jump, a step off, it drove away) the body keeps the box's
    // motion; landing on one (or moving to the next car) its velocity becomes relative to the new box
    const nowBox = this.ride ? this.ride.id : -1;
    if (nowBox !== rodeBox) {
      if (rodeBox >= 0) { v.x += this.carry[0]; v.z += this.carry[1]; }
      if (nowBox >= 0 && world.boxes?.velocityAt(nowBox, feet.x, feet.z, this.carry)) { v.x -= this.carry[0]; v.z -= this.carry[1]; }
      else this.carry[0] = this.carry[1] = 0;
    }
  }

  /** Highest support under the body (centre ray + four rays at 0.6 r); walkable surfaces win over steep ones. */
  private probe(feet: THREE.Vector3, top: number, bottom: number): GroundHit | null {
    const best = this.best;
    let found: GroundHit | null = null;
    const r = RADIUS * 0.6;
    for (let k = 0; k < 5; k++) {
      const ox = k === 1 ? r : k === 2 ? -r : 0, oz = k === 3 ? r : k === 4 ? -r : 0;
      const g = this.world.ground(feet.x + ox, feet.z + oz, top, bottom, this.hit);
      if (!g) continue;
      if (!found || (found.steep && !g.steep) || (found.steep === g.steep && g.y > found.y)) {
        best.y = g.y; best.normal.copy(g.normal); best.mesh = g.mesh; best.steep = g.steep; best.box = g.box;
        found = best;
      }
    }
    return found;
  }

  /** `dir`: the camera's forward direction (three.js world) */
  fly(dt: number, inp: ModeInput, s: PlayerState, dir: THREE.Vector3, ev: StepInfo) {
    const v = s.velocity, feet = s.position;
    const sn = Math.sin(inp.yaw), cs = Math.cos(inp.yaw);
    const boost = inp.sprint ? 3 : 1;
    let wx = dir.x * inp.forward + cs * inp.right;
    let wy = dir.y * inp.forward + inp.up;
    let wz = dir.z * inp.forward - sn * inp.right;
    const wl = Math.hypot(wx, wy, wz);
    if (wl > 1) { wx /= wl; wy /= wl; wz /= wl; }
    approach3(v, wx * FLY * boost, wy * FLY * boost, wz * FLY * boost, FLY_ACCEL * boost * dt);
    this.crouching = false;

    const n = Math.min(MAX_SUBSTEPS, Math.max(1, Math.ceil((v.length() * dt) / MAX_STEP_MOVE)));
    const h = dt / n;
    let grounded = false;
    for (let i = 0; i < n; i++) {
      const prev = this.prev.copy(feet);
      feet.addScaledVector(v, h);
      const c = this.contacts;
      c.wall = c.ceiling = c.trunk = false; c.push.set(0, 0, 0);
      this.world.resolve(feet, prev, FLY_SHAPE, c);
      const resolvedY = feet.y;
      if (c.wall) ev.wall = true;
      if (c.ceiling) ev.ceiling = true;
      if (c.trunk) ev.trunk = true;
      const pl = c.push.length();
      if (pl > 1e-6) {
        const d = v.dot(c.push) / pl;
        if (d < 0) v.addScaledVector(c.push, -d / pl);
      }
      // never below the terrain or into a floor under the body
      const g = this.world.ground(feet.x, feet.z, Math.max(prev.y, feet.y) + FLY_SHAPE.bottom + RADIUS, Math.min(prev.y, feet.y) - 0.02, this.hit);
      if (g && feet.y <= g.y) {
        feet.y = g.y;
        if (v.y < 0) v.y = 0;
        grounded = true;
      }
      const t = this.world.heightAt(feet.x, feet.z, feet.y);
      if (t > Math.max(prev.y, feet.y) + STEP && prev.y >= this.world.heightAt(prev.x, prev.z, prev.y) - 0.05) {
        // a terrain rise taller than a step within one substep (a lidar cliff, often under a building's edge)
        // blocks like a wall, as when walking: riding it up carried the body through the slabs built over it
        feet.x = prev.x; feet.z = prev.z;
        v.x = 0; v.z = 0;
        ev.wall = true;
        const tf = this.world.heightAt(feet.x, feet.z, feet.y);
        if (feet.y < tf) feet.y = tf;
      } else if (feet.y < t) { feet.y = t; if (v.y < 0) v.y = 0; grounded = true; }
      // wedged between a ceiling and the ground (a slab lower than the body): undo this substep
      if (c.ceiling && feet.y > resolvedY + 0.01) {
        feet.copy(prev);
        v.set(0, Math.max(0, v.y), 0);
      }
      ev.substeps++;
    }
    s.grounded = grounded;
  }

  /** Swept capsule move for modes: the resolved end feet position (a new vector). */
  sweep(from: THREE.Vector3, to: THREE.Vector3, radius: number): THREE.Vector3 {
    const shape: CapsuleShape = { radius, bottom: 0.05, height: HEIGHT, vertical: true };
    const out = from.clone();
    const d = new THREE.Vector3().subVectors(to, from);
    const n = Math.min(MAX_SUBSTEPS * 4, Math.max(1, Math.ceil(d.length() / (radius * 0.5))));
    const p = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      p.copy(out);
      out.addScaledVector(d, 1 / n);
      const c = this.contacts;
      c.wall = c.ceiling = c.trunk = false; c.push.set(0, 0, 0);
      this.world.resolve(out, p, shape, c);
      const t = this.world.heightAt(out.x, out.z, out.y);
      if (out.y < t) out.y = t;
    }
    return out;
  }

  /** The context movement modes get (src/player/modes.ts). `scene()` may return undefined (then the camera's root). */
  context(state: PlayerState, input: ModeInput, camera: THREE.Camera, scene: () => THREE.Scene | undefined): ModeContext {
    const heightAt = this.heightAt;
    return {
      state, input, camera,
      raycast: (origin, dir, max) => this.raycast(origin, dir, max),
      collideCapsule: (from, to, radius) => this.sweep(from, to, radius),
      heightAt: (x, z, y) => heightAt(x, -z, y),
      get scene() {
        let o: THREE.Object3D = camera;
        while (o.parent) o = o.parent;
        return scene() ?? ((o as THREE.Scene).isScene ? (o as THREE.Scene) : new THREE.Scene());
      },
    };
  }

  raycast(origin: THREE.Vector3, dir: THREE.Vector3, max: number): ModeRayHit | null {
    return this.world.raycast(origin, dir, max, { point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: 0 });
  }
}

/**
 * Air control: add up to `max` along the unit wish direction (wx, wz), only while the speed along it is under
 * `target`. Steering and braking work; speed already above the target is never taken away.
 */
function airAccelerate(v: THREE.Vector3, wx: number, wz: number, target: number, max: number) {
  const l = Math.hypot(wx, wz);
  if (l < 1e-9) return;
  const dx = wx / l, dz = wz / l;
  const add = Math.min(max, target * Math.min(1, l) - (v.x * dx + v.z * dz));
  if (add <= 0) return;
  v.x += dx * add;
  v.z += dz * add;
}

/** Move (v.x, v.z) towards (tx, tz) by at most `max`. */
function approach2(v: THREE.Vector3, tx: number, tz: number, max: number) {
  const dx = tx - v.x, dz = tz - v.z, d = Math.hypot(dx, dz);
  if (d <= max || d < 1e-9) { v.x = tx; v.z = tz; return; }
  v.x += (dx / d) * max;
  v.z += (dz / d) * max;
}

function approach3(v: THREE.Vector3, tx: number, ty: number, tz: number, max: number) {
  const dx = tx - v.x, dy = ty - v.y, dz = tz - v.z, d = Math.hypot(dx, dy, dz);
  if (d <= max || d < 1e-9) { v.set(tx, ty, tz); return; }
  v.x += (dx / d) * max;
  v.y += (dy / d) * max;
  v.z += (dz / d) * max;
}
