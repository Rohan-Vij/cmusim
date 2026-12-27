import { initialRaceState, raceKey, type Course, type RaceState } from './core';
import type { SharedStateClient } from './contracts';

const STORE = 'cmusim:race:offline';

/**
 * Offline stand-in for the multiplayer SharedStateClient, holding only one race's key ('race', or `name`). It runs the same
 * validate / apply as the server (src/race/core.ts), so a solo time trial follows the server's rules and timing,
 * with this browser's clock as the server clock. The leaderboard persists in localStorage (per browser).
 */
export class LocalRaceStore implements SharedStateClient {
  readonly id = 'local';
  readonly connected = false;
  private state: RaceState;
  private readonly key: ReturnType<typeof raceKey>;
  private readonly subs = new Set<(value: unknown, op?: unknown) => void>();
  private readonly clock: () => number;

  private readonly name: string;
  private readonly saved: string;

  constructor(course: Course, clock: () => number = Date.now, name = 'race', saved = STORE) {
    this.name = name;
    this.saved = saved;
    this.clock = clock;
    this.key = raceKey(course, clock);
    this.state = initialRaceState();
    try {
      const old = JSON.parse(localStorage.getItem(saved) ?? 'null') as { leaderboard?: RaceState['leaderboard']; seq?: number } | null;
      if (old?.leaderboard) this.state.leaderboard = old.leaderboard.slice(0, 50);
      if (old?.seq) this.state.seq = old.seq;
    } catch { /* private mode / blocked storage: start empty */ }
  }

  get<T = unknown>(key: string): T | undefined {
    return key === this.name ? (this.state as unknown as T) : undefined;
  }

  subscribe(key: string, cb: (value: unknown, op?: unknown) => void): () => void {
    if (key !== this.name) return () => {};
    this.subs.add(cb);
    return () => this.subs.delete(cb);
  }

  send(key: string, op: unknown): void {
    if (key !== this.name) return;
    const o = typeof op === 'object' && op ? { ...(op as object) } : op;
    if (!this.key.validate(o, { id: this.id }, this.state)) return;
    this.state = this.key.apply(this.state, o);
    try {
      localStorage.setItem(this.saved, JSON.stringify({ leaderboard: this.state.leaderboard, seq: this.state.seq }));
    } catch { /* ignore */ }
    for (const cb of this.subs) cb(this.state, o);
  }

  /** time-driven transitions (countdown -> running) without an op: the controller calls this each frame */
  tick(): void {
    const before = JSON.stringify(this.state.races.map((r) => r.status));
    const st = this.state;
    for (const r of st.races) if (r.status === 'countdown' && r.goAt != null && this.clock() >= r.goAt) r.status = 'running';
    if (JSON.stringify(st.races.map((r) => r.status)) !== before) for (const cb of this.subs) cb(st);
  }
}
