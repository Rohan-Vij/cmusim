import * as THREE from 'three';
import { env } from '../env';

/**
 * Seasonal state for vegetation, from the simulated date (env.time) or a `?season=` override:
 *   ?season=spring | blossom | summer | autumn | fall | late_autumn | winter
 *   ?season=<month 1-12>  |  ?season=MM-DD  |  ?season=YYYY-MM-DD
 * Pittsburgh phenology (approximate): leaf-out mid/late April, ornamental blossom early-mid April,
 * peak autumn colour ~Oct 20, most leaves down by mid-November; pin oaks hold brown leaves into winter.
 */
export interface Season {
  /** day of year 1..366 */
  doy: number;
  label: string;
  /** lawn dryness 0 (lush spring) .. 1 (dormant winter straw) */
  dryness: number;
  /** fallen-leaf litter on the ground 0..1 */
  litter: number;
  /** flowering perennials/shrubs in bloom 0..1 */
  bloom: number;
  /** perennials above ground 0 (died back) .. 1 */
  growth: number;
}

const PRESETS: Record<string, number> = {
  blossom: 102, spring: 118, summer: 190, autumn: 293, fall: 293, late_autumn: 318, winter: 20,
};

function doyOf(d: Date) {
  const start = Date.UTC(d.getFullYear(), 0, 1);
  return Math.floor((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - start) / 86400000) + 1;
}

export function seasonDoy(): number {
  const q = new URLSearchParams(location.search).get('season');
  if (q) {
    const k = q.toLowerCase();
    if (k in PRESETS) return PRESETS[k];
    const m = k.match(/^(?:\d{4}-)?(\d{1,2})-(\d{1,2})$/);
    if (m) return doyOf(new Date(2025, Number(m[1]) - 1, Number(m[2])));
    const n = Number(k);
    if (n >= 1 && n <= 12) return doyOf(new Date(2025, n - 1, 15));
  }
  return doyOf(env.time instanceof Date ? env.time : new Date());
}

/** smooth ramp 0..1 between days a and b (wrapping the year is not needed for our ranges) */
export const ramp = (d: number, a: number, b: number) => THREE.MathUtils.smoothstep(d, a, b);

export function seasonAt(doy: number): Season {
  const label = doy < 80 || doy > 340 ? 'winter' : doy < 150 ? 'spring' : doy < 260 ? 'summer' : 'autumn';
  // grass: dormant straw Dec-Mar, greens through April, slight summer heat stress, browns Nov
  // cool-season lawns stay a dull green through a Pittsburgh winter; only partly straw
  const dryness = Math.max(1 - ramp(doy, 75, 125), ramp(doy, 305, 355)) * 0.42 + 0.12 * ramp(doy, 190, 215) * (1 - ramp(doy, 245, 270));
  const litter = ramp(doy, 285, 312) * (1 - ramp(doy, 345, 380)) + (doy < 45 ? 0.35 * (1 - doy / 45) : 0);
  const bloom = ramp(doy, 125, 150) * (1 - ramp(doy, 250, 280));
  const growth = ramp(doy, 95, 140) * (1 - ramp(doy, 295, 325));
  return { doy, label, dryness, litter, bloom, growth };
}

/** Uniforms shared by the ground / grass / foliage shaders. x = dryness, y = litter, z = bloom, w = growth */
export const seasonUniforms = { uLsSeason: { value: new THREE.Vector4() } };

export function currentSeason(): Season {
  const s = seasonAt(seasonDoy());
  seasonUniforms.uLsSeason.value.set(s.dryness, s.litter, s.bloom, s.growth);
  return s;
}
