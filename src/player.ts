import * as THREE from 'three';
import { PointerLockControls } from 'three/examples/jsm/controls/PointerLockControls.js';
import { ColliderSet, groupBySource, type Collider } from './physics/colliders';
import type { TrunkTree } from './physics/trunks';
import type { ModeContext, ModeInput, ModeTrigger, MovementMode } from './player/modes';
import type { Motor, StepInfo } from './player/motor';
import type { PlayerState, PlayerStateSource } from './player/state';
import type { Terrain } from './terrain';

/**
 * First-person controller: walk and fly built in, other movement modes plug in (src/player/modes.ts).
 * The physics (src/player/motor.ts: swept capsule, steps, slopes, ceilings, jumping) is its own chunk, loaded
 * at construction; until it arrives the player stands on the terrain. The camera follows the eye with
 * smoothing for step-ups, a landing dip and a light head bob; the physics itself is never smoothed.
 */

const EYE = 1.65;

/**
 * Builds the collision world from world-space meshes: one BVH per source (procedural buildings,
 * landscape, bridges, each hero model) in a ColliderSet. Meshes with userData.collider === false are
 * skipped; userData.collider === 'proxy' replaces the other meshes of its source.
 * Bodies build in a worker when available (the player stands on the terrain until they are ready);
 * pass { sync: true } to build them here, now.
 */
export function buildCollider(meshes: THREE.Mesh[], opts: { sync?: boolean; set?: ColliderSet } = {}): ColliderSet {
  const t0 = performance.now();
  const set = opts.set ?? new ColliderSet();
  for (const [id, list] of groupBySource(meshes)) void set.add(id, list, { sync: opts.sync });
  performance.measure?.('cm:collider', { start: t0, end: performance.now() });
  return set;
}

export type { StepInfo };
const MODE_IDS = new Set<string>(['walk', 'fly', 'swing', 'drive']);

export class Player implements PlayerStateSource {
  readonly controls: PointerLockControls;
  /** the shared state (src/player/state.ts); `feet` is its position, three.js world */
  readonly state: PlayerState = {
    position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: false, mode: 'walk', speed: 0,
  };
  readonly feet = this.state.position;
  /** the camera follows the eye (set false while another system, e.g. a third-person rig, places it) */
  driveCamera = true;
  /** head bob while walking (?nobob turns it off) */
  bob = typeof location === 'undefined' || !new URLSearchParams(location.search).has('nobob');
  /** what the last update did */
  readonly last: StepInfo = { substeps: 0, wall: false, ceiling: false, trunk: false, stepUp: 0, rise: 0, landed: false, impact: 0 };
  /**
   * The keyboard and mouse drive the player only while the pointer is locked: the paused overlay, the full map and
   * the feedback box all release the lock, and keys held behind them must not walk the player. Tests that send
   * synthetic key events without a lock (the walk audit) set this false.
   */
  requireLock = true;
  /** the physics, once its chunk has loaded (null before) */
  motor: Motor | null = null;
  /** resolves when the physics chunk is in */
  readonly ready: Promise<Motor>;

  private collision: Collider | null = null;
  private trees: TrunkTree[] | null = null;
  private readonly input: ModeInput = { forward: 0, right: 0, up: 0, jump: false, sprint: false, fire: false, altFire: false, interact: false, yaw: 0, pitch: 0 };
  private scripted: Partial<ModeInput> | null = null;
  private jumpHeld = false;
  private readonly modes = new Map<string, MovementMode>();
  private active: MovementMode | null = null;
  private readonly triggers: ModeTrigger[] = [];
  /** the context handed to movement modes (built with the physics chunk) */
  private ctx: ModeContext | null = null;

  private readonly dir = new THREE.Vector3();

  constructor(private camera: THREE.PerspectiveCamera, dom: HTMLElement, private terrain: Terrain, private scene?: THREE.Scene) {
    this.controls = new PointerLockControls(camera, dom);
    // drop held keys and buttons on unlock: a key released behind the overlay or the map never sends its keyup here
    this.controls.addEventListener('unlock', () => this.motor?.keyboard.clear());
    this.ready = import('./player/motor').then((m) => {
      const motor = new m.Motor((x, y, z) => terrain.heightAt(x, y, z));
      this.ctx = motor.context(this.state, this.input, camera, () => this.scene);
      motor.setCollider(this.collision);
      if (this.trees) motor.setTrees(this.trees);
      this.motor = motor;
      return motor;
    });
  }

  /** The collision world (a ColliderSet or any MeshBVH-like collider). Setting it also loads the tree trunks. */
  get collider(): Collider | null { return this.collision; }
  set collider(c: Collider | null) {
    this.collision = c;
    this.motor?.setCollider(c);
  }

  /** Tree trunks as obstacles (data.trees). Without a call, public/data/trees.json is read once the collider is set. */
  setTrees(trees: TrunkTree[]) {
    this.trees = trees;
    this.motor?.setTrees(trees);
  }

  get fly() { return this.state.mode === 'fly'; }
  set fly(on: boolean) {
    if (this.active || on === this.fly) return;
    this.state.mode = on ? 'fly' : 'walk';
    this.state.grounded = false;
    if (on) this.motor?.clearFlightExit();
    else {
      // no carried dive or climb; the motor eases the flight speed down to a run and steers until landing
      this.state.velocity.y = 0;
      this.motor?.leftFlight();
    }
  }

  getState(): PlayerState {
    const s = this.state;
    s.heading = this.camera.rotation.y;
    s.pitch = this.camera.rotation.x;
    s.speed = Math.hypot(s.velocity.x, s.velocity.z);
    return s;
  }

  registerMode(mode: MovementMode) { this.modes.set(mode.id, mode); }

  /**
   * Ask `fn` every frame while no mode is active, before walking / flying; it switches modes itself (setMode) and
   * returns true when it did. Returns a remover.
   */
  addModeTrigger(fn: ModeTrigger): () => void {
    this.triggers.push(fn);
    return () => { const i = this.triggers.indexOf(fn); if (i >= 0) this.triggers.splice(i, 1); };
  }

  /** the active registered mode, null while walking / flying */
  get activeMode(): MovementMode | null { return this.active; }

  /** true while the active mode places the camera (MovementMode.ownsCamera) */
  get modeOwnsCamera(): boolean { return !!this.active?.ownsCamera; }

  /** Switch to a registered mode, or back to walk / fly (null). False for an unknown id. */
  setMode(id: string | null): boolean {
    const next = id == null ? null : this.modes.get(id) ?? null;
    if (id != null && !next) return false;
    if (next === this.active) return true;
    const ctx = this.ctx;
    if (!ctx) { void this.ready.then(() => this.setMode(id)); return true; }
    this.readInput();
    this.getState();
    const prev = this.active;
    prev?.exit(ctx);
    this.active = next;
    if (prev?.ownsCamera && !next?.ownsCamera) {
      // the mode aimed the camera (maybe rolled with a buggy): level it on the heading the mode left
      this.camera.up.set(0, 1, 0);
      this.camera.rotation.set(0, this.state.heading, 0, 'YXZ');
      this.motor?.resetCamera();
    }
    if (next) {
      this.motor?.clearFlightExit();
      if (MODE_IDS.has(next.id)) this.state.mode = next.id as PlayerState['mode'];
      next.enter(ctx);
    } else {
      if (this.state.mode !== 'fly') this.state.mode = 'walk';
      this.state.grounded = false;
    }
    return true;
  }

  /** id of the active mode: a registered mode's id, else 'walk' / 'fly' */
  get modeId(): string { return this.active?.id ?? this.state.mode; }

  /** Scripted input (tests, the walk audit, camera paths): replaces the keyboard until set to null. */
  setInput(input: Partial<ModeInput> | null) { this.scripted = input ? { ...input } : null; }

  /** Spawn at local (east, north), standing on the terrain. */
  spawn(x: number, y: number, headingDeg = 0) {
    this.feet.set(x, this.terrain.heightAt(x, y), -y);
    this.state.velocity.set(0, 0, 0);
    this.state.grounded = true;
    this.motor?.resetCamera();
    this.camera.rotation.set(0, THREE.MathUtils.degToRad(-headingDeg), 0, 'YXZ');
    this.syncCamera(0);
  }

  /** Local frame coords of the feet: [east, north, elevation]. */
  local(): [number, number, number] {
    return [this.feet.x, -this.feet.z, this.feet.y];
  }

  /** Eye position (three.js world) without the camera smoothing. */
  eye(out = new THREE.Vector3()) {
    return out.set(this.feet.x, this.feet.y + (this.motor?.eyeHeight ?? EYE), this.feet.z);
  }

  private readInput(): ModeInput {
    const inp = this.input, m = this.motor;
    if (this.scripted) {
      const s = this.scripted;
      inp.forward = inp.right = inp.up = 0;
      inp.jump = inp.sprint = inp.fire = inp.altFire = inp.interact = false;
      Object.assign(inp, s);
      if (s.yaw !== undefined || s.pitch !== undefined) {
        this.camera.rotation.set(s.pitch ?? this.camera.rotation.x, s.yaw ?? this.camera.rotation.y, 0, 'YXZ');
      }
      if (s.jump && !this.jumpHeld) m?.pressJump();
      this.jumpHeld = !!s.jump;
    } else if (m && this.requireLock && !this.controls.isLocked) {
      // paused, full map or feedback box open: no movement from keys held behind them
      inp.forward = inp.right = inp.up = 0;
      inp.jump = inp.sprint = inp.fire = inp.altFire = inp.interact = false;
      m.keyboard.jumpPressed = false;
    } else if (m) {
      m.keyboard.read(inp);
      if (m.keyboard.jumpPressed) { m.keyboard.jumpPressed = false; m.pressJump(); }
    }
    inp.yaw = this.camera.rotation.y;
    inp.pitch = this.camera.rotation.x;
    return inp;
  }

  update(dt: number) {
    dt = Math.min(dt, 0.05);
    if (!(dt > 0)) return;
    const inp = this.readInput();
    const ev = this.last;
    ev.substeps = 0; ev.wall = ev.ceiling = ev.trunk = ev.landed = false; ev.stepUp = ev.rise = ev.impact = 0;
    const s = this.state, m = this.motor;
    if (!this.active && this.ctx && m && this.triggers.length) {
      this.getState();
      for (const t of this.triggers) if (t(this.ctx)) break;
    }
    if (this.active && this.ctx) {
      this.active.update(dt, this.ctx);
      // a mode that ended itself inside update() (the swing landing) may have written its id after setMode(null)
      if (!this.active && s.mode !== 'fly') s.mode = 'walk';
    }
    else if (!m) this.fallback();
    else if (s.mode === 'fly') m.fly(dt, inp, s, this.camera.getWorldDirection(this.dir), ev);
    else m.walk(dt, inp, s, ev);
    this.getState();
    this.syncCamera(dt);
  }

  /** Before the physics chunk arrives (a few ms after boot): stand on the terrain. */
  private fallback() {
    const f = this.feet, t = this.terrain.heightAt(f.x, -f.z, f.y);
    if (this.state.mode !== 'fly' || f.y < t) f.y = t;
  }

  private syncCamera(dt: number) {
    if (!this.driveCamera || this.active?.ownsCamera) return;
    this.state.crouching = !!this.motor?.crouching && this.state.mode === 'walk';
    const y = this.motor ? this.motor.cameraHeight(dt, this.state, !this.active && this.bob, this.last) : EYE;
    this.camera.position.set(this.feet.x, this.feet.y + y, this.feet.z);
  }
}
