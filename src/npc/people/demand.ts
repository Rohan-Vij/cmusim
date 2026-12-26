/**
 * Who is outdoors and what they feel like doing, from the clock, the calendar and the weather. Pure functions of
 * numbers (runs in Node); src/npc/people/index.ts fills a `PeopleEnv` from `env`.
 */
export interface PeopleEnv {
  /** New York local time, 0..24 */
  hour: number;
  /** 0 = Sunday */
  weekday: number;
  month: number;
  day: number;
  /** air temperature, or null when unknown (then a seasonal guess) */
  tempC: number | null;
  /** falling now, 0..1 */
  rain: number;
  snow: number;
  /** ground wetness and snow cover, 0..1 */
  wet: number;
  snowCover: number;
  cloud: number;
  /** degrees above the horizon */
  sun: number;
  storm: boolean;
}

export const defaultEnv = (): PeopleEnv => ({ hour: 14, weekday: 3, month: 9, day: 23, tempC: 20, rain: 0, snow: 0, wet: 0, snowCover: 0, cloud: 0.2, sun: 45, storm: false });

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);

function curve(k: readonly number[], h: number): number {
  for (let i = 0; i + 3 < k.length; i += 2) if (h <= k[i + 2]) return k[i + 1] + ((k[i + 3] - k[i + 1]) * (h - k[i])) / (k[i + 2] - k[i]);
  return k[k.length - 1];
}
// hour, share of the busiest hour
const WEEKDAY = [0, 0.2, 1.5, 0.09, 4, 0.04, 6, 0.09, 7.5, 0.34, 8.8, 0.8, 11, 0.9, 12.3, 1, 14, 0.94, 17, 0.9, 19, 0.62, 21.5, 0.42, 24, 0.2];
const WEEKEND = [0, 0.28, 2, 0.14, 4, 0.04, 7, 0.06, 9.5, 0.3, 12, 0.62, 15, 0.7, 18, 0.6, 21, 0.42, 24, 0.28];

export const isWeekend = (e: PeopleEnv) => e.weekday === 0 || e.weekday === 6;

/** 1 in semester, less in the summer and the breaks (never empty: staff, neighbours and visitors stay) */
export function term(e: PeopleEnv): number {
  const d = e.month * 100 + e.day;
  if (d >= 1219 || d <= 111) return 0.5;
  if (d >= 512 && d <= 822) return 0.6;
  if (d >= 301 && d <= 308) return 0.65;
  return 1;
}
export const inSession = (e: PeopleEnv) => term(e) === 1 && !isWeekend(e);

/** seasonal guess for Pittsburgh when no measurement is known */
export function airTemp(e: PeopleEnv): number {
  if (e.tempC !== null) return e.tempC;
  return 11 - 13 * Math.cos(((e.month - 1 + e.day / 31 - 0.6) / 12) * 2 * Math.PI) - 4.5 * Math.cos(((e.hour - 3.5) / 24) * 2 * Math.PI);
}

/** 0..1: how much of a class change is going on (most lectures end at :50 and start on the hour, some at :20 / :30) */
export function classWave(e: PeopleEnv): number {
  if (!inSession(e) || e.hour < 7.7 || e.hour > 17.2) return 0;
  const m = (e.hour % 1) * 60;
  const bump = (from: number, to: number, x: number) => (x < from || x > to ? 0 : Math.min(1, (x - from) / 2, (to - x) / 3));
  return Math.max(bump(49, 63, m < 10 ? m + 60 : m), 0.55 * bump(19, 32, m));
}
/** the last minutes before the hour and just after it: people run */
export function lateness(e: PeopleEnv): number {
  if (!inSession(e) || e.hour < 7.8 || e.hour > 17.2) return 0;
  const m = (e.hour % 1) * 60;
  return m > 57 || m < 3 ? 1 : 0;
}

/** 0..~1.5: people outdoors, relative to an ordinary busy noon */
export function outdoors(e: PeopleEnv): number {
  const base = curve(isWeekend(e) ? WEEKEND : WEEKDAY, ((e.hour % 24) + 24) % 24);
  const t = airTemp(e);
  let wx = 1 - 0.5 * clamp01(e.rain * 1.4) - 0.45 * clamp01(e.snow * 1.2);
  if (e.storm) wx *= 0.45;
  if (t < 3) wx *= 1 - 0.4 * clamp01((3 - t) / 15);
  if (t > 31) wx *= 0.8;
  if (t > 13 && t < 27 && e.rain < 0.02 && e.sun > 5) wx *= 1.12;
  return base * term(e) * wx * (1 + 0.55 * classWave(e));
}

/** never fewer than this, at any hour, in any break or weather (relative to the busy noon) */
export const FEW = 0.11;
/** people out for a preset's and ?npc='s `density`; the night's minimum is the same on every preset */
export const presence = (e: PeopleEnv, density: number) => Math.max(outdoors(e) * density, Math.min(FEW, density * 0.3));
/** 0..1: people keep to the lit places */
export const dark = (e: PeopleEnv) => clamp01((-1 - e.sun) / 7);

/** what someone chooses to do next; weights, not probabilities */
/** when most people go by bus */
export const rush = (h: number) => (h > 7 && h < 9.5) || (h > 15.5 && h < 18.5);
export const WANT = { door: 0, bench: 1, laptop: 2, cafe: 3, lawn: 4, photo: 5, bus: 6, court: 7, edge: 8, stand: 9 } as const;
export const WANTS = 10;
export function wants(e: PeopleEnv, out: Float32Array): void {
  const t = airTemp(e), dry = clamp01(1 - e.rain * 6 - e.snow * 6), seat = dry * clamp01(1.3 - e.wet * 1.6 - e.snowCover * 2);
  const day = clamp01((e.sun + 2) / 8), h = e.hour;
  const mild = clamp01((t - 4) / 9), warm = clamp01((t - 13) / 5);
  out[WANT.door] = 5;
  out[WANT.bench] = 1.4 * seat * mild * (0.35 + 0.65 * day);
  out[WANT.laptop] = 0.8 * seat * warm * day;
  out[WANT.cafe] = 1.6 * seat * clamp01((t - 8) / 7) * (h > 7.5 && h < 20.5 ? 1 : 0) * (h > 11.3 && h < 13.8 ? 1.7 : 1);
  out[WANT.lawn] = 1.5 * seat * warm * day * clamp01(1.4 - e.cloud);
  out[WANT.photo] = 0.7 * dry * day * clamp01((t + 6) / 10);
  out[WANT.bus] = rush(h) ? 2.5 : h > 5.2 || h < 0.8 ? 1 : 0;
  out[WANT.court] = 0.8 * seat * clamp01((t - 9) / 6) * day;
  out[WANT.edge] = 1.7;
  out[WANT.stand] = 0.9 * dry * clamp01((t + 8) / 14) * (0.4 + 0.6 * day);
}

/** sunbathing needs real warmth and sun; never in the cold months */
export const sunbathing = (e: PeopleEnv) => (e.month >= 4 && e.month <= 10 && airTemp(e) >= 19 && e.sun > 15 && e.cloud < 0.6 && e.rain < 0.01 ? 1 : 0);

/** share of the people starting a walk who jog / walk a dog */
export function joggers(e: PeopleEnv): number {
  if (e.storm || e.snow > 0.4) return 0;
  const h = e.hour, peak = Math.max(clamp01(1 - Math.abs(h - 7.5) / 2.2), 0.8 * clamp01(1 - Math.abs(h - 18) / 2.8));
  return (h > 5.3 && h < 22 ? 0.03 + 0.22 * peak : 0) * (1 - 0.7 * clamp01(e.rain * 2)) * clamp01((airTemp(e) + 14) / 14);
}
export function dogs(e: PeopleEnv): number {
  const h = e.hour, peak = Math.max(clamp01(1 - Math.abs(h - 7) / 2), clamp01(1 - Math.abs(h - 18.5) / 3));
  return (h > 5.5 && h < 23 ? 0.025 + 0.12 * peak : 0) * (1 - 0.6 * clamp01(e.rain * 2));
}
/** share of people who put up an umbrella in this rain (wet snow too, rarely) */
export const umbrellas = (e: PeopleEnv) => (e.rain > 0.03 ? Math.min(0.72, 0.35 + e.rain) : e.snow > 0.35 ? 0.12 : 0);
