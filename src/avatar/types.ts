import type * as THREE from 'three';

/**
 * Local copy of the shared player-state interface. The owner is src/player/state.ts (the "walking"
 * package); this copy has the same shape so the avatar compiles before that file lands. After the merge,
 * either keep it (TypeScript is structural, the two are interchangeable) or re-export from '../player/state'.
 *
 * Conventions the avatar relies on:
 *   position  the feet, three.js world (X east, Y up, Z south), metres
 *   heading   yaw in radians as three.js camera rotation.y (Euler 'YXZ'): 0 looks along -Z (north),
 *             +π/2 looks along -X (west)
 */
export interface PlayerState {
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  speed: number;
}

export interface PlayerStateSource {
  getState(): PlayerState;
}
