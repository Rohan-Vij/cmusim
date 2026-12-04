/**
 * How full a lot is through the day (pure, no imports: Node tests run it as is).
 *
 * A stall holds its car while  u < occupancy(lot) x dayFactor(kind, hour, weekday)  where u is the stall's own
 * stable threshold from public/data/parked_cars.json. The factor moves slowly and every stall has one threshold,
 * so each stall fills once in the morning and empties once in the evening: no flicker, and every player who shares
 * the sim clock sees the same cars.
 *
 *   commuter  weekday working hours (ramps 6:30-9:00 and 16:00-19:30), a few overnight; weekends ~ a third
 *   visitor   late morning to evening (museums, Phipps, the park), busier at weekends
 *   resident  full overnight, two thirds through the working day
 */
export type LotKind = 'commuter' | 'visitor' | 'resident';

/** piecewise-linear curve over the hour of day: [hour, value] knots, wrapping at 24 */
function curve(knots: [number, number][], h: number): number {
  for (let i = 0; i < knots.length - 1; i++) {
    const [h0, v0] = knots[i], [h1, v1] = knots[i + 1];
    if (h >= h0 && h <= h1) return v0 + ((v1 - v0) * (h - h0)) / (h1 - h0 || 1);
  }
  return knots[knots.length - 1][1];
}

const WEEKDAY: Record<LotKind, [number, number][]> = {
  commuter: [[0, 0.16], [6.5, 0.18], [9, 1], [16, 1], [19.5, 0.4], [22, 0.22], [24, 0.16]],
  visitor: [[0, 0.06], [8, 0.1], [11, 0.8], [15, 1], [19, 0.6], [22, 0.15], [24, 0.06]],
  resident: [[0, 1], [7, 0.97], [9.5, 0.68], [16, 0.66], [19, 0.9], [24, 1]],
};
const WEEKEND: Record<LotKind, [number, number][]> = {
  commuter: [[0, 0.14], [9, 0.16], [11, 0.36], [16, 0.34], [20, 0.18], [24, 0.14]],
  visitor: [[0, 0.06], [8, 0.12], [11, 0.95], [16, 1.1], [20, 0.5], [22, 0.15], [24, 0.06]],
  resident: [[0, 1], [9, 0.95], [12, 0.8], [17, 0.82], [20, 0.92], [24, 1]],
};

/** 0..~1.1: the share of a lot's peak occupancy present at `hour` (0..24, local) on a weekday (Mon-Fri) or not */
export function dayFactor(kind: LotKind, hour: number, weekday: boolean): number {
  const k = (weekday ? WEEKDAY : WEEKEND)[kind] ?? WEEKDAY.commuter;
  return curve(k, ((hour % 24) + 24) % 24);
}

/** a stall with threshold u holds its car (`occupancy`: the lot's peak share of stalls taken) */
export function occupied(u: number, occupancy: number, factor: number): boolean {
  return u < occupancy * factor;
}
