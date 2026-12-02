import type * as THREE from 'three';

/**
 * Local copies of the Phase D1 player contracts (src/player/state.ts and src/player/modes.ts, owned by the
 * "walking" package). They are structurally identical, so the swing mode plugs into the real controller as is.
 * INTEGRATOR: once src/player/state.ts and src/player/modes.ts are on main, replace this file's body with
 *   export type { PlayerState, PlayerStateSource } from '../../player/state';
 *   export type { ModeInput, ModeContext, MovementMode, RayHit } from '../../player/modes';
 * (RayHit is the return type of ModeContext.raycast; define it there or keep the local alias below.)
 */

export interface PlayerState {
  /** feet, three.js world (X east, Y up, Z = -north) */
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  /** radians, yaw (three.js camera rotation.y convention: 0 looks along -Z, positive turns left) */
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  speed: number;
}

export interface PlayerStateSource {
  getState(): PlayerState;
}

export interface ModeInput {
  forward: number;
  right: number;
  up: number;
  jump: boolean;
  sprint: boolean;
  fire: boolean;
  altFire: boolean;
  interact: boolean;
  /** camera yaw / pitch in radians (same convention as PlayerState.heading) */
  yaw: number;
  pitch: number;
}

export interface RayHit {
  point: THREE.Vector3;
  /** world-space surface normal */
  normal: THREE.Vector3;
  distance: number;
  object?: THREE.Object3D;
}

export interface ModeContext {
  state: PlayerState;
  input: ModeInput;
  /** first hit against the colliders (buildings, heroes, landscape, bridges) along a unit `dir` within `max` m */
  raycast(origin: THREE.Vector3, dir: THREE.Vector3, max: number): RayHit | null;
  /** moves the player capsule (feet positions) from `from` towards `to`; returns the resolved end position */
  collideCapsule(from: THREE.Vector3, to: THREE.Vector3, radius: number): THREE.Vector3;
  /** terrain height at three.js world (x, z) */
  heightAt(x: number, z: number): number;
  camera: THREE.Camera;
  scene: THREE.Scene;
}

export interface MovementMode {
  id: string;
  enter(ctx: ModeContext): void;
  exit(ctx: ModeContext): void;
  /** writes ctx.state */
  update(dt: number, ctx: ModeContext): void;
}
