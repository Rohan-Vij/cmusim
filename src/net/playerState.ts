import type * as THREE from 'three';

/**
 * Local copy of the shared player-state interface. The "walking" package owns the real one in
 * src/player/state.ts; the shapes are identical. Once that file is on the branch, the integrator replaces
 * this file's body with:
 *   export type { PlayerState, PlayerStateSource } from '../player/state';
 */
export interface PlayerState {
  /** feet position, three.js world (metres) */
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  /** radians, yaw */
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  speed: number;
}

export interface PlayerStateSource {
  getState(): PlayerState;
}
