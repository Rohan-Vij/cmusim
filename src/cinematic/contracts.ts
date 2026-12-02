import type { AvatarInstance } from '../avatar/types';

/** The Phase D1 interfaces the cinematic uses: src/player/state.ts and src/avatar (createAvatar). */
export type { PlayerState } from '../player/state';
export type AvatarHandle = AvatarInstance;

export interface AvatarModule {
  createAvatar(opts: { name?: string; costume?: string }): AvatarHandle | Promise<AvatarHandle>;
}
