/**
 * The Phase D shared interfaces this package codes against: src/player/state.ts, src/player/modes.ts (D1 walking)
 * and src/net/types.ts (D1 multiplayer).
 */
export type { PlayerState, PlayerStateSource } from '../player/state';
export type { ModeInput, ModeContext, MovementMode } from '../player/modes';
export type { RemotePlayer, PlayersSource } from '../net/types';
import type { MovementMode } from '../player/modes';

/** what the player controller exposes to plug modes in (src/player.ts) */
export interface ModeHost {
  registerMode(mode: MovementMode): void;
  setMode(id: string | null): void;
}
