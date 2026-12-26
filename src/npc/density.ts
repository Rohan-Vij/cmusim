import type { Quality } from '../render/quality';

/** How busy it is, 0..2. Pure functions (tests in ./tests/density.test.mjs); the people's own daily rhythm (class changes,
 * meals, the weather) is in the people part, on top of `PEOPLE`. */
export const PEOPLE: Record<Quality, number> = { low: 0.4, medium: 0.7, high: 1, ultra: 1.3 };
export const CARS: Record<Quality, number> = { low: 0.5, medium: 0.75, high: 1, ultra: 1.2 };

/** ?npc=: null = off, else a factor 0..2 (1 without a number) */
export function npcParam(v: string | null): number | null {
  if (v === 'off') return null;
  const n = v === null || v === '' ? 1 : Number(v);
  return Number.isFinite(n) ? Math.min(Math.max(n, 0), 2) : 1;
}

// hour, share of the busiest hour
const WEEKDAY = [0, 0.12, 2, 0.05, 4.5, 0.05, 6, 0.3, 7.5, 0.85, 8.5, 1, 9.5, 0.75, 11.5, 0.72, 14, 0.75, 16, 0.95, 17.5, 1, 19, 0.65, 21, 0.4, 24, 0.12];
const WEEKEND = [0, 0.2, 2, 0.1, 5, 0.04, 8, 0.25, 11, 0.6, 14, 0.7, 18, 0.65, 21, 0.42, 24, 0.2];

/** share of full traffic at a New York hour (0..24); weekday 0 = Sunday; snow 0..1 = falling or lying */
export function trafficShare(hour: number, weekday: number, snow = 0): number {
  const k = weekday === 0 || weekday === 6 ? WEEKEND : WEEKDAY, h = ((hour % 24) + 24) % 24;
  let v = k[k.length - 1];
  for (let i = 0; i + 3 < k.length; i += 2) if (h <= k[i + 2]) { v = k[i + 1] + ((k[i + 3] - k[i + 1]) * (h - k[i])) / (k[i + 2] - k[i]); break; }
  return v * (1 - 0.35 * Math.min(Math.max(snow, 0), 1));
}

/** never less than this share of full traffic, at any hour, in any break: a car on Forbes or Fifth every little while */
export const FEW_CARS = 0.3;
/** cars out, 0..2, for a preset's and ?npc='s `factor`; the night's minimum is the same on every preset */
export function traffic(factor: number, hour: number, weekday: number, snow = 0): number {
  return Math.max(factor * trafficShare(hour, weekday, snow), Math.min(FEW_CARS, factor * 0.6));
}
