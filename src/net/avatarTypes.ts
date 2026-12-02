import type * as THREE from 'three';
import type { PlayerState } from './playerState';

/**
 * Local copy of the avatar interface owned by the "avatar" package (src/avatar/index.ts). The shapes are
 * identical, so `createAvatar` from there can be passed to startMultiplayer({ createAvatar }) as is.
 */
export interface AvatarInstance {
  object: THREE.Object3D;
  update(state: PlayerState, anim: string, dt: number): void;
  setName(name: string): void;
  dispose(): void;
}

export type AvatarFactory = (opts: { name?: string; costume?: string }) => AvatarInstance;
