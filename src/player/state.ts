import type * as THREE from 'three';

/**
 * The player's pose and motion, as every consumer sees it (avatar, minimap, multiplayer, modes).
 * Written by the controller (src/player.ts) or by the active MovementMode (src/player/modes.ts).
 * All vectors are in the three.js world frame (X east, Y up, Z south), metres.
 */
export interface PlayerState {
  /** feet (bottom of the capsule), three.js world */
  position: THREE.Vector3;
  /** m/s, three.js world */
  velocity: THREE.Vector3;
  /** radians, yaw (three.js camera rotation.y: 0 looks along -Z = north, positive turns left / west) */
  heading: number;
  /** radians, camera pitch (positive looks up) */
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  /** horizontal speed, m/s (|velocity.xz|) */
  speed: number;
  /** crouching on foot (C / Ctrl) */
  crouching?: boolean;
}

export interface PlayerStateSource {
  getState(): PlayerState;
}
