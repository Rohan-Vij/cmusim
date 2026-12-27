import type { Racer } from './core';

/**
 * Pure numbers behind the street race's panels (src/race/streetHud.ts): how far apart the racers are in time, which of them the
 * leaderboard shows, and the next turn.
 */

/** a sample of a racer's way this often (s) */
const EVERY = 0.25;

/** The time between racers: how long ago the one ahead was where the one behind is now. */
export class Gaps {
  private readonly ways = new Map<string, { s: number[]; t: number[] }>();

  clear() { this.ways.clear(); }

  /** racer `id` is `s` metres along the course at `t` (s, one clock for all) */
  note(id: string, s: number, t: number) {
    let w = this.ways.get(id);
    if (!w) this.ways.set(id, (w = { s: [], t: [] }));
    const n = w.s.length;
    // (only the way forward counts: the first time it got there)
    if (n && (s <= w.s[n - 1] || t - w.t[n - 1] < EVERY)) return;
    w.s.push(s); w.t.push(t);
  }

  /** seconds from when `ahead` passed `s` to `t`; null when nobody saw it there */
  behind(ahead: string, s: number, t: number): number | null {
    const w = this.ways.get(ahead);
    if (!w || !w.s.length || s < w.s[0]) return null;
    let a = 0, b = w.s.length - 1;
    if (s >= w.s[b]) return Math.max(0, t - w.t[b]) < 1 ? 0 : null;
    while (b - a > 1) { const m = (a + b) >> 1; if (w.s[m] <= s) a = m; else b = m; }
    return Math.max(0, t - (w.t[a] + ((w.t[b] - w.t[a]) * (s - w.s[a])) / (w.s[b] - w.s[a])));
  }
}

/** The places (0 = first) a leaderboard of at most `max` rows shows: the leader, then the ones around `me`. */
export function boardRows(n: number, me: number, max: number): number[] {
  if (n <= max) return Array.from({ length: n }, (_, i) => i);
  const from = Math.min(n - (max - 1), Math.max(1, me - Math.floor((max - 1) / 2)));
  return [0, ...Array.from({ length: max - 1 }, (_, i) => from + i)];
}

/** What stands behind a racer's name: `gap` = seconds behind the leader. */
export function gapText(r: Pick<Racer, 'status' | 'finishMs'>, place: number, leader: Pick<Racer, 'finishMs'>, gap: number | null): string {
  if (r.status !== 'racing' && r.status !== 'finished') return r.status.toUpperCase();
  if (place === 0) return r.status === 'finished' ? 'finished' : 'leader';
  if (r.finishMs != null && leader.finishMs != null) return `+${((r.finishMs - leader.finishMs) / 1000).toFixed(1)}`;
  return gap == null ? '' : `+${gap.toFixed(1)}`;
}

export interface Turn { /** where it begins and ends (m) */ from: number; to: number; dir: 'left' | 'right'; /** the street it leads into, '' = the same one */ into: string }

/** The course's real turns, each with the street it leads into. `bends`: findBends() of src/race/guide.ts. */
export function turnList(bends: readonly { from: number; to: number; turn: number }[], sections: readonly { name: string; from: number }[], least: number): Turn[] {
  const turns: Turn[] = bends.filter((b) => Math.abs(b.turn) > least).map((b) => ({ from: b.from, to: b.to, dir: b.turn > 0 ? 'left' : 'right', into: '' }));
  // (each street belongs to the one turn nearest to where it begins)
  for (const q of sections.slice(1)) {
    const off = (b: Turn) => Math.max(b.from - q.from, q.from - b.to, 0), near = turns.reduce<Turn | null>((m, b) => (!m || off(b) < off(m) ? b : m), null);
    if (near && off(near) <= 40) near.into = q.name;
  }
  return turns;
}
