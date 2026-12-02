import type { PlayerState } from '../player/state';

export type { PlayerState, PlayerStateSource } from '../player/state';

/** A player connected to the same world, as seen by this client (state already interpolated). */
export interface RemotePlayer {
  id: string;
  /** stable shared-state identity (the `by` of race / Fence ops), when the server sent one */
  uid?: string;
  name: string;
  state: PlayerState;
  anim: string;
  costume?: string;
}

/** Live list of remote players. list() is refreshed every frame; onChange fires on join, leave and renames. */
export interface PlayersSource {
  list(): RemotePlayer[];
  /** returns an unsubscribe function */
  onChange(cb: () => void): () => void;
}
