import { INTERP_DELAY_MS, MAX_EXTRAPOLATE_MS, STATE_LEN, wrapAngle, type StateTuple } from './protocol';

/** One received state, stamped with server time (ms). */
export interface Sample {
  t: number;
  d: StateTuple;
  anim: string;
  /** teleport counter from the server: a change means "snap, don't interpolate across" */
  tp: number;
}

/** Jumps longer than this between consecutive samples are treated as teleports even without the flag. */
const SNAP_DIST = 60;
const CAPACITY = 16;

/**
 * Snapshot buffer for one remote player. Samples arrive at irregular intervals (interest management sends
 * far players less often), so the render delay adapts: max(INTERP_DELAY_MS, ~1.5 x the recent interval),
 * which keeps two samples around the render time for both near (15 Hz) and far (5 Hz) players.
 *
 * sample(serverNow, out) writes the interpolated StateTuple into `out` and returns the anim to show.
 * Positions and velocities interpolate linearly, heading and pitch along the short arc. Past the newest
 * sample it extrapolates with that sample's velocity for at most MAX_EXTRAPOLATE_MS, then holds.
 */
export class SnapshotBuffer {
  private readonly buf: Sample[] = [];
  /** EMA of the interval between samples (ms) */
  interval = 1000 / 15;
  private lastTp = -1;

  get size() { return this.buf.length; }
  get newest(): Sample | undefined { return this.buf[this.buf.length - 1]; }

  /** Render delay for this player (ms). */
  get delay(): number {
    return Math.min(1000, Math.max(INTERP_DELAY_MS, this.interval * 1.5));
  }

  push(s: Sample): void {
    const last = this.buf[this.buf.length - 1];
    if (last) {
      if (s.t <= last.t) return; // duplicate or out of order
      const gap = s.t - last.t;
      // ignore gaps from a player standing still (no samples are sent while unchanged)
      if (gap < 2000) this.interval += (gap - this.interval) * 0.2;
    }
    if (this.lastTp >= 0 && s.tp !== this.lastTp) this.buf.length = 0; // teleported: drop the history
    this.lastTp = s.tp;
    this.buf.push(s);
    if (this.buf.length > CAPACITY) this.buf.shift();
  }

  sample(serverNow: number, out: number[]): string {
    const buf = this.buf;
    const n = buf.length;
    if (n === 0) return 'idle';
    const t = serverNow - this.delay;
    // newest sample at or before t
    let i = n - 1;
    while (i > 0 && buf[i].t > t) i--;
    const a = buf[i];
    if (a.t > t) { copy(a.d, out); return a.anim; } // render time before the oldest sample: hold it
    const b = buf[i + 1];
    if (!b) {
      // past the newest sample: extrapolate along its velocity, briefly
      const dt = Math.min(t - a.t, MAX_EXTRAPOLATE_MS) / 1000;
      copy(a.d, out);
      out[0] += a.d[3] * dt;
      out[1] += a.d[4] * dt;
      out[2] += a.d[5] * dt;
      return a.anim;
    }
    const dx = b.d[0] - a.d[0], dy = b.d[1] - a.d[1], dz = b.d[2] - a.d[2];
    if (dx * dx + dy * dy + dz * dz > SNAP_DIST * SNAP_DIST) { copy(b.d, out); return b.anim; }
    const k = (t - a.t) / (b.t - a.t);
    for (let j = 0; j < 6; j++) out[j] = a.d[j] + (b.d[j] - a.d[j]) * k;
    out[6] = a.d[6] + wrapAngle(b.d[6] - a.d[6]) * k;
    out[7] = a.d[7] + (b.d[7] - a.d[7]) * k;
    // discrete fields switch at the midpoint
    const late = k >= 0.5 ? b : a;
    out[8] = late.d[8];
    out[9] = late.d[9];
    out[10] = a.d[10] + (b.d[10] - a.d[10]) * k;
    return late.anim;
  }
}

function copy(src: StateTuple, out: number[]) {
  for (let j = 0; j < STATE_LEN; j++) out[j] = src[j];
}
