import { nyToUtc, sunPosition, type SkyPos } from '../atmosphere/astro';

/**
 * Sunrise / sunset over campus for a New York date, from the same solar model the sky uses
 * (src/atmosphere/astro.ts), so "sunset-30" in a shot means 30 minutes before the sky's own sunset.
 * Sunrise / sunset = the sun's centre at -0.833° (refraction + half the disc).
 */
const HORIZON = -0.833;
const pos: SkyPos = { azimuth: 0, elevation: 0 };

function elevation(ms: number, lat: number, lon: number): number {
  return sunPosition(ms, lat, lon, pos).elevation;
}

/** bisect the crossing of HORIZON between a (below/above) and b */
function crossing(a: number, b: number, lat: number, lon: number): number {
  const fa = elevation(a, lat, lon) - HORIZON;
  for (let i = 0; i < 40; i++) {
    const m = (a + b) / 2;
    const fm = elevation(m, lat, lon) - HORIZON;
    if (Math.sign(fm) === Math.sign(fa)) a = m; else b = m;
  }
  return (a + b) / 2;
}

const cache = new Map<string, { sunrise: number; sunset: number }>();

export function sunTimes(date: string, lat: number, lon: number): { sunrise: number; sunset: number } {
  const key = `${date}|${lat}|${lon}`;
  const hit = cache.get(key);
  if (hit) return hit;
  const [y, mo, d] = date.split('-').map(Number);
  const noon = nyToUtc(y, mo, d, 12, 0) + 60 * 60000; // ~solar noon in EDT/EST, well inside the day
  const dawn = nyToUtc(y, mo, d, 2, 0), dusk = nyToUtc(y, mo, d, 23, 0);
  const out = { sunrise: crossing(dawn, noon, lat, lon), sunset: crossing(noon, dusk, lat, lon) };
  cache.set(key, out);
  return out;
}

/** UTC ms of a New York wall-clock time with seconds (nyToUtc takes whole minutes) */
export function nyTime(date: string, h: number, m: number, s: number): number {
  const [y, mo, d] = date.split('-').map(Number);
  return nyToUtc(y, mo, d, h, 0) + (m * 60 + s) * 1000;
}
