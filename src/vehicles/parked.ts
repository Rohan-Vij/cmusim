/** When a car nobody sits in goes away by itself. Pure. */
export const PARKED = {
  /** as many empty ones as may stand about: one more, and the oldest goes */
  most: 3,
  /** s until it goes when you are farther than `far` m from it, and when you are nearer */
  away: 45, near: 180, far: 40,
  /** m: it never goes from under your hand */
  hand: 6,
} as const;

/** `empty`: s since somebody sat in it (or since it was put there); `dist`: m from the player */
export function overdue(empty: number, dist: number): boolean {
  return dist > PARKED.hand && empty > (dist > PARKED.far ? PARKED.away : PARKED.near);
}
