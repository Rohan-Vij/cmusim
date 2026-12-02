/**
 * Local copies of the Phase D shared interfaces this package codes against, because their owners (D1
 * "walking": src/player/state.ts and src/player/modes.ts; D1 "multiplayer": src/net/types.ts) land in
 * parallel. They are structural types, so the real ones are assignable both ways.
 * INTEGRATOR: once those files are on main, replace the bodies below with
 *   export type { PlayerState, PlayerStateSource } from '../player/state';
 *   export type { ModeInput, ModeContext, MovementMode } from '../player/modes';
 *   export type { RemotePlayer, PlayersSource } from '../net/types';
 */
import type * as THREE from 'three';

export interface PlayerState {
  /** feet, three.js world */
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  /** radians, yaw (three.js rotation.y; 0 looks toward -z) */
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  speed: number;
}
export interface PlayerStateSource { getState(): PlayerState }

export interface ModeInput {
  forward: number; right: number; up: number;
  jump: boolean; sprint: boolean; fire: boolean; altFire: boolean; interact: boolean;
  yaw: number; pitch: number;
}

export interface ModeContext {
  state: PlayerState;
  input: ModeInput;
  raycast(origin: THREE.Vector3, dir: THREE.Vector3, max: number): { point: THREE.Vector3; normal: THREE.Vector3; distance: number; object?: THREE.Object3D } | null;
  /** resolved end position */
  collideCapsule(from: THREE.Vector3, to: THREE.Vector3, radius: number): THREE.Vector3;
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

/** what the player controller exposes to plug modes in (D1 "walking") */
export interface ModeHost {
  registerMode(mode: MovementMode): void;
  setMode(id: string | null): void;
}

export interface RemotePlayer { id: string; name: string; state: PlayerState; anim: string; costume?: string }
export interface PlayersSource { list(): RemotePlayer[]; onChange(cb: () => void): () => void }
