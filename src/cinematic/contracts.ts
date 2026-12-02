import type * as THREE from 'three';

/**
 * Local copies of the Phase D1 interfaces the cinematic uses, so this chunk compiles before D1 lands on main
 * (the integrator can switch these to `import type` from src/player/state.ts and src/avatar/index.ts once they
 * exist; the shapes are the fixed ones from the phase-d brief).
 */
export interface PlayerState {
  /** feet, three.js world */
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  speed: number;
}

export interface AvatarHandle {
  object: THREE.Object3D;
  update(state: PlayerState, anim: string, dt: number): void;
  setName(name: string): void;
  dispose(): void;
}

export interface AvatarModule {
  createAvatar(opts: { name?: string; costume?: string }): AvatarHandle | Promise<AvatarHandle>;
}
