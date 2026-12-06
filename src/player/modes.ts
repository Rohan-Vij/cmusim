import type * as THREE from 'three';
import type { PlayerState } from './state';

/**
 * Movement modes: the player controller (src/player.ts) keeps walk and fly built in; other ways of moving
 * (web swing, the buggy, ...) register a MovementMode and the controller hands it the per-frame input and a
 * context with the collision world. `setMode(id)` switches to a registered mode, `setMode(null)` back to
 * walk / fly.
 */

/** One frame of player input, device independent. Axes are -1..1. */
export interface ModeInput {
  /** W / S */
  forward: number;
  /** D / A */
  right: number;
  /** Space up, C / Ctrl down (fly) */
  up: number;
  jump: boolean;
  sprint: boolean;
  /** primary mouse button */
  fire: boolean;
  /** secondary mouse button */
  altFire: boolean;
  /** E */
  interact: boolean;
  /** radians, camera yaw (as PlayerState.heading) */
  yaw: number;
  /** radians, camera pitch */
  pitch: number;
}

export interface ModeRayHit {
  point: THREE.Vector3;
  normal: THREE.Vector3;
  distance: number;
  object?: THREE.Object3D;
}

export interface ModeContext {
  /** the player state; a mode writes position / velocity / grounded / speed here */
  state: PlayerState;
  input: ModeInput;
  /** first hit against the collision world and the terrain (three.js world), or null within `max` metres */
  raycast(origin: THREE.Vector3, dir: THREE.Vector3, max: number): ModeRayHit | null;
  /**
   * Sweep a capsule-ish body (a vertical capsule of the player's height and `radius`, feet at the given
   * points) from `from` to `to`, sliding along what it hits; returns the resolved end (feet). Never tunnels.
   */
  collideCapsule(from: THREE.Vector3, to: THREE.Vector3, radius: number): THREE.Vector3;
  /** terrain height (three.js Y) under three.js world (x, z); with y (the asking point's height), a point in the
   * railway's tunnel gets its floor instead of the hill above (src/terrain.ts underground) */
  heightAt(x: number, z: number, y?: number): number;
  camera: THREE.Camera;
  scene: THREE.Scene;
}

export interface MovementMode {
  id: string;
  /**
   * true when the mode places the camera itself (the buggy's chase / driver's-eye views): the controller then
   * leaves the camera alone, the third-person rig pauses, and on exit the camera is levelled to state.heading
   */
  ownsCamera?: boolean;
  enter(ctx: ModeContext): void;
  exit(ctx: ModeContext): void;
  /** advance by dt seconds; writes ctx.state */
  update(dt: number, ctx: ModeContext): void;
}

/**
 * Asked every frame while no mode is active (walking or flying), before the built-in physics: return true after
 * switching the controller to a mode (e.g. the swing button with an anchor in reach). Registered with
 * `player.addModeTrigger(fn)`.
 */
export type ModeTrigger = (ctx: ModeContext) => boolean;
