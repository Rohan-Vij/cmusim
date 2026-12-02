import type * as THREE from 'three';

/**
 * Local copies of the Phase D interfaces the race package codes against. They are owned elsewhere:
 *   PlayerState / PlayerStateSource  -> src/player/state.ts   (D1 "walking")
 *   ModeInput / ModeContext / MovementMode -> src/player/modes.ts (D1 "walking")
 *   RemotePlayer / PlayersSource     -> src/net/types.ts      (D1 "multiplayer")
 *   SharedStateClient                -> src/net/shared.ts     (D1 "multiplayer")
 *   spawnBuggy / BuggyHandle         -> src/vehicles/**       (D2 "buggy")
 * Integration: replace these with `export type { ... } from '../player/state'` etc. once those modules are on main.
 * Everything the race module calls on them is duck-typed, so either side may land first.
 */

export type PlayerMode = 'walk' | 'fly' | 'swing' | 'drive';

export interface PlayerState {
  /** feet, three.js world frame */
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: PlayerMode;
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
  collideCapsule(from: THREE.Vector3, to: THREE.Vector3, radius: number): THREE.Vector3;
  heightAt(x: number, z: number): number;
  camera: THREE.Camera;
  scene: THREE.Scene;
}

export interface MovementMode {
  id: string;
  enter(ctx: ModeContext): void;
  exit(ctx: ModeContext): void;
  update(dt: number, ctx: ModeContext): void;
}

export interface RemotePlayer { id: string; name: string; state: PlayerState; anim: string; costume?: string }
export interface PlayersSource { list(): RemotePlayer[]; onChange(cb: () => void): () => void }

export interface SharedStateClient {
  get<T = unknown>(key: string): T | undefined;
  subscribe(key: string, cb: (value: unknown, op?: unknown) => void): () => void;
  send(key: string, op: unknown): void;
  /** optional: this client's id as the server knows it (used to find "me" among racers) */
  id?: string;
  /** optional: true while connected to a server */
  connected?: boolean;
}

/**
 * What the race needs from a spawned buggy. The buggy package's handle is used duck-typed: only `object` or
 * `getState()` is required; the rest is optional and the race degrades gracefully without it.
 */
export interface BuggyHandle {
  /** scene object of the buggy (optional) */
  object?: THREE.Object3D;
  /** current pose; position = buggy base (three.js world), heading = compass degrees */
  getState?(): Partial<PlayerState> & { position: THREE.Vector3 };
  /** put the local player in the driver's seat (enters the 'drive' movement mode) */
  enter?(): void;
  exit?(): void;
  /** hold at the start gate until the go signal (brake locked, no rolling) */
  hold?(on: boolean): void;
  /** force along the buggy's heading in newtons for this frame (the race's virtual pushers on the hills) */
  push?(newtons: number): void;
  /** move to a pose (start gate placement) */
  place?(at: THREE.Vector3, heading: number): void;
  dispose?(): void;
}

export type SpawnBuggy = (at: THREE.Vector3, heading: number) => BuggyHandle;
