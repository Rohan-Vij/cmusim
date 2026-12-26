import type { NpcContext } from '../types';
import type { Track } from './tracks';

/** road heights under every track: a bridge is followed from where the road leads onto it, not jumped up to from below */
export function* heights(tracks: Track[], ground: NpcContext['ground']): Generator<void, void> {
  const run = (t: Track, out: Float32Array, back: boolean, first: number | undefined) => {
    let near = first, jump = 0;
    for (let k = 0; k < t.n; k++) {
      const i = back ? t.n - 1 - k : k, z = ground(t.x[i], t.y[i], near);
      if (k) jump = Math.max(jump, Math.abs(z - near!));
      out[i] = near = z;
    }
    return jump;
  };
  let n = 0;
  for (const lanes of [true, false]) for (const t of tracks) {
    if (t.isLane !== lanes) continue;
    let z = new Float32Array(t.n);
    const from = lanes ? undefined : t.from!.z![t.from!.n - 1], a = run(t, z, false, from);
    if (a > 0.6) {
      const y = new Float32Array(t.n);
      if (run(t, y, true, lanes ? undefined : t.to!.z![0]) < a) z = y;
    }
    // evened out over a wheelbase, and no steeper than a road can be
    const s = new Float32Array(t.n), c = new Float32Array(t.n);
    for (let i = 0; i < t.n; i++) {
      let sum = 0, w = 0;
      for (let e = -2; e <= 2; e++) { const q = Math.max(0, Math.min(t.n - 1, i + e)), k = 3 - Math.abs(e); sum += z[q] * k; w += k; }
      s[i] = sum / w;
      const p = Math.max(0, i - 1), q = Math.min(t.n - 1, i + 1), dx = t.x[q] - t.x[p], dy = t.y[q] - t.y[p], l = Math.hypot(dx, dy) || 1, rx = dy / l, ry = -dx / l;
      const d = ground(t.x[i] + rx * 0.8, t.y[i] + ry * 0.8, z[i]) - ground(t.x[i] - rx * 0.8, t.y[i] - ry * 0.8, z[i]);
      c[i] = Math.abs(d) > 0.4 ? 0 : Math.max(-0.1, Math.min(0.1, d / 1.6));
    }
    for (let pass = 0; pass < 3; pass++) for (let i = 1; i < t.n - 1; i++) c[i] = (c[i - 1] + 2 * c[i] + c[i + 1]) / 4;
    t.z = s; t.cross = c;
    if (++n % 6 === 0) yield;
  }
  // a turn begins and ends at the height (and the camber) of the lanes it joins: no bump where they meet
  for (const t of tracks) {
    if (t.isLane) continue;
    const a = t.from!, b = t.to!, e = t.n - 1;
    for (const [q, p0, p1] of [[t.z!, a.z!, b.z!], [t.cross!, a.cross!, b.cross!]]) {
      const d0 = p0[a.n - 1] - q[0], d1 = p1[0] - q[e];
      if (Math.abs(d0) > 0.4 || Math.abs(d1) > 0.4) continue; // (one of them is on a bridge)
      for (let i = 0; i <= e; i++) q[i] += d0 + ((d1 - d0) * i) / e;
    }
  }
}
