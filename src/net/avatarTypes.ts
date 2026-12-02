import type { AvatarInstance } from '../avatar/types';

export type { AvatarInstance } from '../avatar/types';

/** createAvatar from src/avatar has this shape; the built-in placeholder (fallbackAvatar.ts) too. */
export type AvatarFactory = (opts: { name?: string; costume?: string }) => AvatarInstance;
