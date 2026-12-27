/**
 * The 'drive' MovementMode: the player lies prone in a buggy. It maps ModeInput to the buggy's controls,
 * steps the occupied buggy's physics, writes PlayerState (mode 'drive', position = the buggy's road point,
 * heading = its yaw) and owns the camera: a low chase camera that swings around with the mouse and settles
 * back behind, pulled in by walls, or the driver's eye view through the windscreen (`view`).
 *
 * Controls: W = push (only at low speed), S / Space = brake (S then backs up once stopped), A / D = steer (race mode adds
 * its steering help: `assist`), Space on a tipped buggy that has
 * stopped stands it back up. Leaving (E) is handled by the BuggySystem's key listener, or by
 * ModeInput.interact when `interactExits` is on.
 *
 * Pure (three + types): the Node tests drive it with a fake ModeContext.
 */
import * as THREE from 'three';
import type { ModeContext, MovementMode, PlayerState } from './contracts';
import type { BuggyBody, BuggyControls, BuggyWorld } from './physics';

export interface DriveTarget {
  body: BuggyBody;
  /** show the driver (helmet) and anything else that marks the buggy as taken */
  setOccupied(on: boolean): void;
  /** copy the body pose to the model */
  sync?(): void;
}

export type CameraView = 'chase' | 'driver';

const CHASE_BACK = 3.6;
const CHASE_UP = 1.0;
const LOOK_AHEAD = 2.5;
/**
 * Pushed (race mode, `pushView` = 1): pulled back and up over the pusher running bent at the tail, so the pusher and
 * the buggy are both in frame, looking at a point a little nearer and higher. A wall that pulls the camera in closer
 * than PUSH_CLEAR (m behind the buggy's middle, past the pusher) lifts it by the shortfall instead, so it rises over
 * the pusher rather than into them (src/race/pushers.ts also hides a pusher the camera ends up inside).
 */
const PUSH_BACK = 6.0;
const PUSH_UP = 3.0;
/** and a little off to the side: a three-quarter view shows the pusher's arms on the bar, not just their back */
const PUSH_SIDE = 1.0;
const PUSH_LOOK_AHEAD = 1.4;
const PUSH_LOOK_UP = 0.45;
const PUSH_CLEAR = 3.4;
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _e = new THREE.Euler(0, 0, 0, 'YXZ');
const UP = new THREE.Vector3(0, 1, 0);

export class DriveMode implements MovementMode {
  readonly id = 'drive';
  /** the chase / driver's-eye camera is placed here (src/player/modes.ts MovementMode.ownsCamera) */
  readonly ownsCamera = true;
  target: DriveTarget | null = null;
  view: CameraView = 'chase';
  /** 0..1: the pushed chase framing (set every frame by race mode, eased; 0 = the normal chase camera) */
  pushView = 0;
  /** race mode's steering help (1/m, + = right; 0 = none): added to the driver's steering, less as they steer harder */
  assist = 0;
  /** the world the buggy steps in (the BuggySystem sets one with curbs and the other buggies); else built from the context */
  world: BuggyWorld | null = null;
  /** leave on ModeInput.interact (rising edge); the BuggySystem turns this off when its own E key listener runs */
  interactExits = true;
  /** called when the mode asks to be left (interact); the host then calls setMode(null) */
  onRequestExit: (() => void) | null = null;
  readonly controls: BuggyControls = { steer: 0, brake: 0, push: 0, reverse: 0 };
  /** where the player ended up on exit (three.js feet) */
  readonly exitPoint = new THREE.Vector3();

  /** the buggies' view, kept while the race car (always first person when you get in) is driven */
  private buggyView: CameraView | null = null;
  private camYaw = 0;
  private camY = 0;
  private orbit = 0;
  private orbitIdle = 0;
  private lastYaw: number | null = null;
  private wasInteract = false;
  private wasJump = false;
  private camInit = false;

  enter(ctx: ModeContext) {
    const t = this.target;
    if (!t) return;
    t.body.occupied = true;
    t.body.brakeHold = false;
    t.body.wake();
    t.setOccupied(true);
    if (t.body.spec.motor) { this.buggyView ??= this.view; this.view = 'driver'; }
    this.camInit = false;
    this.orbit = 0;
    this.lastYaw = null;
    this.wasInteract = ctx.input.interact;   // the E press that got us in must not get us out
    this.wasJump = ctx.input.jump;
    this.writeState(ctx.state);
  }

  update(dt: number, ctx: ModeContext) {
    const t = this.target;
    if (!t) return;
    const body = t.body;
    const inp = ctx.input;
    const world = this.world ?? contextWorld(ctx);
    this.controls.steer = clamp(inp.right, -1, 1);
    if (this.assist) {
      // the help as a steering angle over the lock available at this speed (physics.ts substep), the driver's own on top
      const sp = body.spec, lock = sp.maxSteer / (1 + (body.v / sp.steerFade) ** 2);
      const help = Math.atan(this.assist * sp.wheelbase) / lock;
      this.controls.steer = clamp(this.controls.steer + help * (1 - Math.min(1, Math.abs(this.controls.steer))), -1, 1);
    }
    this.controls.push = Math.max(0, inp.forward);
    // (the race car: Space is a handbrake on the rear wheels, with a little of the pedal)
    const hand = inp.jump && !!body.spec.tyres;
    this.controls.hand = hand ? 1 : 0;
    this.controls.brake = Math.max(0, -inp.forward, hand ? 0.25 : inp.jump ? 1 : 0);
    // S also backs up once stopped (physics.ts); Space only brakes
    this.controls.reverse = Math.max(0, -inp.forward);
    if (inp.jump && !this.wasJump && body.tipped && Math.abs(body.v) < 0.3) body.rightUp(world);
    this.wasJump = inp.jump;
    body.step(dt, this.controls, world);
    t.sync?.();
    this.writeState(ctx.state);
    this.updateCamera(dt, ctx, world);
    if (this.interactExits && inp.interact && !this.wasInteract) this.onRequestExit?.();
    this.wasInteract = inp.interact;
  }

  exit(ctx: ModeContext) {
    const t = this.target;
    if (!t) return;
    const world = this.world ?? contextWorld(ctx);
    const body = t.body;
    body.occupied = false;
    body.brakeHold = true;
    t.setOccupied(false);
    if (this.buggyView) { this.view = this.buggyView; this.buggyView = null; }
    exitPoint(body, world, this.exitPoint);
    const s = ctx.state;
    s.position.copy(this.exitPoint);
    s.velocity.set(0, 0, 0);
    s.heading = body.yaw;
    s.pitch = 0;
    s.grounded = true;
    s.mode = 'walk';
    s.speed = 0;
    this.target = null;
  }

  writeState(s: PlayerState) {
    const body = this.target?.body;
    if (!body) return;
    s.position.copy(body.pos);
    body.velocity(s.velocity);
    s.heading = body.yaw;
    s.pitch = body.pitch;
    s.grounded = body.grounded;
    s.mode = 'drive';
    s.speed = body.speed;
  }

  private updateCamera(dt: number, ctx: ModeContext, world: BuggyWorld) {
    const body = this.target!.body;
    const cam = ctx.camera;
    // mouse swings the chase camera around; it drifts back behind after a moment
    const yaw = ctx.input.yaw;
    if (this.lastYaw != null && Number.isFinite(yaw)) {
      const d = wrap(yaw - this.lastYaw);
      if (Math.abs(d) > 1e-5) { this.orbit = clamp(this.orbit + d, -Math.PI, Math.PI); this.orbitIdle = 0; }
    }
    this.lastYaw = Number.isFinite(yaw) ? yaw : this.lastYaw;
    this.orbitIdle += dt;
    if (this.orbitIdle > 1.2) this.orbit *= Math.exp(-3 * dt);

    if (this.view === 'driver') {
      const sp = body.spec;
      const sw = sp.windshield;
      // the driver's eye line: just over the front of the windscreen, looking along the nose
      const s = sw[0] + 0.25 * (sw[1] - sw[0]);
      const sec = sp.section(s);
      const fwd = sp.length * (0.5 - s);
      if (sp.eye) _a.set(0, sp.eye.up, -sp.eye.fwd);
      else _a.set(0, sec.zc + sec.up + 0.07, -fwd);
      _a.applyQuaternion(body.quaternion).add(body.pos);
      cam.position.copy(_a);
      _e.set(-(sp.eye?.down ?? 0.05), this.orbit, 0, 'YXZ');
      _q.setFromEuler(_e);
      cam.quaternion.copy(body.quaternion).multiply(_q);
      this.camInit = false;
      this.settleYaw(cam);
      return;
    }
    const target = body.yaw + this.orbit;
    if (!this.camInit) { this.camYaw = target; this.camY = body.pos.y; this.camInit = true; }
    this.camYaw += wrap(target - this.camYaw) * (1 - Math.exp(-6 * dt));
    this.camY += (body.pos.y - this.camY) * (1 - Math.exp(-8 * dt));
    const s = Math.sin(this.camYaw), c = Math.cos(this.camYaw);
    const k = clamp(this.pushView, 0, 1);
    const back0 = body.spec.chase?.back ?? CHASE_BACK, up0 = body.spec.chase?.up ?? CHASE_UP;
    const back = back0 + (PUSH_BACK - back0) * k, up = up0 + (PUSH_UP - up0) * k;
    // pivot over the buggy, camera behind it
    const pivot = _a.set(body.pos.x, this.camY + 0.6, body.pos.z);
    const side = PUSH_SIDE * k;
    // (to the left, where the pusher's arms on the bar show; the next hill's pusher runs up on the far side, the right,
    // and the one letting go drops back on this side, under the raised camera: src/race/pushers.ts)
    const want = _b.set(body.pos.x + s * back + c * side, this.camY + up, body.pos.z + c * back - s * side);
    const dir = _c.subVectors(want, pivot);
    const dist = dir.length();
    dir.divideScalar(dist);
    const hit = world.raycast?.(pivot, dir, dist + 0.3);
    const d = hit ? Math.max(0.6, hit.distance - 0.3) : dist;
    want.copy(pivot).addScaledVector(dir, d);
    // pushed and pulled in by a wall: rise over the pusher rather than into them
    if (k > 0 && d < dist) want.y += k * Math.max(0, PUSH_CLEAR - d * Math.hypot(dir.x, dir.z)) * 0.9;
    want.y = Math.max(want.y, world.heightAt(want.x, want.z) + 0.3);
    cam.position.copy(want);
    const fs = Math.sin(body.yaw), fc = Math.cos(body.yaw);
    const ahead = LOOK_AHEAD + (PUSH_LOOK_AHEAD - LOOK_AHEAD) * k;
    _c.set(body.pos.x - fs * ahead, body.pos.y + 0.35 + (PUSH_LOOK_UP - 0.35) * k, body.pos.z - fc * ahead);
    cam.up.copy(UP);
    cam.lookAt(_c);
    this.settleYaw(cam);
  }

  /**
   * ModeInput.yaw is the camera's yaw, which this mode just overwrote: remember the yaw it set, so next frame's
   * difference is the mouse alone (otherwise the camera's own turn would feed back into the orbit).
   */
  private settleYaw(cam: THREE.Camera) {
    const r = (cam as THREE.Object3D).rotation;
    if (r && r.order === 'YXZ') this.lastYaw = r.y;
  }
}

/** A BuggyWorld from a ModeContext (heightAt in three.js x, z; the context's raycast). */
export function contextWorld(ctx: ModeContext): BuggyWorld {
  return { heightAt: (x, z) => ctx.heightAt(x, z), raycast: (o, d, m) => ctx.raycast(o, d, m) };
}

/**
 * A clear spot beside the buggy to stand on: the left side, then the right, behind, in front.
 * Each candidate must be reachable from the cockpit without crossing a collider and have nothing at body height.
 */
export function exitPoint(body: BuggyBody, world: BuggyWorld, out: THREE.Vector3): THREE.Vector3 {
  const sp = body.spec;
  const hw = sp.section(0.35).hw;
  const s = Math.sin(body.yaw), c = Math.cos(body.yaw);
  const cands: [number, number][] = [[0.2, -(hw + 0.55)], [0.2, hw + 0.55], [-(sp.length * 0.5 + 0.6), 0], [sp.length * 0.5 + 0.6, 0], [0.2, -(hw + 1.2)], [0.2, hw + 1.2]];
  const from = _a.set(body.pos.x, body.pos.y + 0.5, body.pos.z);
  for (const [f, r] of cands) {
    const x = body.pos.x - s * f + c * r, z = body.pos.z - c * f - s * r;
    const y = world.heightAt(x, z);
    if (!world.raycast) return out.set(x, y, z);
    _b.set(x, y + 0.5, z).sub(from);
    const len = _b.length();
    _b.divideScalar(len);
    if (world.raycast(from, _b, len + 0.35)) continue;
    // nothing standing there (a wall top or furniture between the feet and head height)
    _c.set(x, y + 1.8, z);
    const down = world.raycast(_c, _b.set(0, -1, 0), 1.75);
    if (down && down.point.y > y + 0.45) continue;
    return out.set(x, Math.max(y, down && down.normal.y > 0.6 ? down.point.y : y), z);
  }
  return out.set(body.pos.x, body.pos.y, body.pos.z);
}

function wrap(a: number) { return Math.atan2(Math.sin(a), Math.cos(a)); }
function clamp(x: number, a: number, b: number) { return x < a ? a : x > b ? b : x; }
