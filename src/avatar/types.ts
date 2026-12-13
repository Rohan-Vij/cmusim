import type * as THREE from 'three';
import type { PlayerState } from '../player/state';

/**
 * The avatar contract (shared with src/net, which passes `createAvatar` to RemoteAvatars). Dependency-free so the
 * multiplayer server's typecheck can import it without the three.js loaders. PlayerState lives in src/player/state.ts.
 */
export interface AvatarInstance {
  object: THREE.Object3D;
  update(state: PlayerState, anim: string, dt: number): void;
  setName(name: string): void;
  /** wear another costume string in place (optional: without it, a costume change rebuilds the avatar) */
  setCostume?(costume: string): boolean;
  dispose(): void;
}
