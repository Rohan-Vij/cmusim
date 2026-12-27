import type * as THREE from 'three';
import type { PlayerState } from '../player/state';
import type { SharedStateClient as BaseShared } from '../net/shared';

/**
 * The Phase D interfaces the race package codes against: src/player/state.ts, src/player/modes.ts (D1 walking),
 * src/net/types.ts and src/net/shared.ts (D1 multiplayer). The buggy handle is the adapter src/app/play.ts builds
 * over src/vehicles (spawnBuggy); everything the race calls on it is duck-typed.
 */
export type { PlayerState, PlayerStateSource } from '../player/state';
export type { ModeInput, ModeContext, MovementMode } from '../player/modes';
export type { RemotePlayer, PlayersSource } from '../net/types';
export type PlayerMode = PlayerState['mode'];

export interface SharedStateClient extends BaseShared {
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
  /** world position of the push bar's handle, where the drawn pusher's hands go (src/race/pushers.ts) */
  pushBar?(out: THREE.Vector3): THREE.Vector3;
  /** 0..1, eased by the race: how far the chase camera pulls back and up to frame the pusher behind the buggy */
  pushView?(k: number): void;
  /** the race's steering help for this frame (src/race/assist.ts): curvature (1/m, + = right, 0 = none), added to the driver's own steering */
  assist?(curvature: number): void;
  /** the racer's own W shove works this frame (no pusher on the bar: W is the stride key then) */
  shove?(on: boolean): void;
  /** the race is over: the ride is the driver's own again */
  release?(): void;
  dispose?(): void;
}

export type SpawnBuggy = (at: THREE.Vector3, heading: number) => BuggyHandle;
