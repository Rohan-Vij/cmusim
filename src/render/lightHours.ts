import type { Vector4 } from 'three';

/**
 * Which windows are lit at which hour. A building's use picks its curve; the value multiplies the share of lit rooms the
 * building would have at nine in the evening. Which rooms are lit stays fixed per room (a hash), so as the
 * share moves, single rooms go on and off and no window jumps about.
 */
export const Use = { teaching: 0, homes: 1, office: 2, always: 3 } as const;
export type Use = (typeof Use)[keyof typeof Use];

/** hour, share: teaching and labs run late, homes peak in the evening, offices and shops empty after six */
const CURVES: readonly (readonly [number, number][])[] = [
  [[0, 0.65], [2, 0.4], [5, 0.3], [7, 0.7], [9, 1.15], [17, 1.25], [20, 1], [22, 0.95], [24, 0.65]],
  [[0, 0.55], [1.5, 0.25], [4, 0.1], [6, 0.4], [7.5, 0.8], [9, 0.5], [16, 0.55], [18.5, 1], [22, 1.05], [24, 0.55]],
  [[0, 0.35], [5, 0.25], [7, 0.8], [9, 1.7], [17, 1.7], [19, 1.1], [21, 0.8], [23, 0.4], [24, 0.35]],
  [[0, 1], [24, 1]],
];

export function useShare(use: number, hour: number): number {
  const c = CURVES[use];
  let i = 1;
  while (i < c.length - 1 && c[i][0] < hour) i++;
  const [h0, s0] = c[i - 1], [h1, s1] = c[i];
  return s0 + (s1 - s0) * Math.min(1, Math.max(0, (hour - h0) / (h1 - h0)));
}

/** uLitUse: each use's share now. As it gets dark more rooms switch their light on, instead of all fading up at once */
export function litUse(hour: number, night: number, out: Vector4): Vector4 {
  const t = Math.min(1, Math.max(0, (night - 0.05) / 0.5)), dusk = 0.25 + 0.75 * t * t * (3 - 2 * t);
  return out.set(useShare(0, hour) * dusk, useShare(1, hour) * dusk, useShare(2, hour) * dusk, 1);
}

/** 1 while floodlit pitches are in use: from the afternoon until about eleven */
export const sportsHours = (hour: number) => (hour < 12 ? 0 : Math.min(1, Math.max(0, (23 - hour) * 20)));

/** a building's use from its map type and name */
export function useOf(type: string, name = ''): Use {
  if (/dorm|residen|house|detached|apartment|terrace|fraternity|sorority|hotel/i.test(type)) return Use.homes;
  if (/\b(house|hall apartments|apartments|residence|dormitory|fraternity|sorority)\b/i.test(name) && !/^(university|college|school)$/i.test(type)) return Use.homes;
  if (/office|commercial|retail|shop|supermarket|bank|civic|museum|church|cathedral|chapel|synagogue|industrial|warehouse|garage|parking/i.test(type)) return Use.office;
  if (/hospital|fire_station/i.test(type)) return Use.always;
  return type === 'yes' && !name ? Use.homes : Use.teaching;
}
