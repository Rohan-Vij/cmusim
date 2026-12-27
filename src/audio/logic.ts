/**
 * The decisions of the sound engine, free of Web Audio, three.js and the DOM (Node tests: src/audio/tests/logic.test.mjs).
 * Nothing here allocates per call unless said.
 */
import type { SoundName } from './sounds';

export const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
export const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// ---------------------------------------------------------------- footsteps
/** the ground class (src/groundcover.ts GROUND_CLASSES) → the step sound; anything else is concrete */
const STEP: Record<string, SoundName> = {
  base: 'step_grass', grass: 'step_grass', forest: 'step_grass', scrub: 'step_grass', pitch: 'step_grass', lawn: 'step_grass',
  groundcover: 'step_grass', meadow: 'step_grass', turf: 'step_grass', sports: 'step_grass', planting: 'step_grass', mulch: 'step_grass',
  flower_bed: 'step_grass', rain_garden: 'step_grass', dirt: 'step_grass',
  sand: 'step_gravel', gravel: 'step_gravel',
  road: 'step_asphalt', parking: 'step_asphalt', asphalt: 'step_asphalt', track: 'step_asphalt', rubber: 'step_asphalt', crosswalk: 'step_asphalt',
  pavers_red: 'step_brick', brick_pavers: 'step_brick', pavers_dark: 'step_brick', pavers_light: 'step_brick', cobble: 'step_brick', setts: 'step_brick', stone: 'step_brick',
  wood_deck: 'step_wood',
  water: 'step_wet',
};
/** the step for a ground class; lying snow covers them all */
export const stepSound = (cls: string, snow: number): SoundName => (snow > 0.3 ? 'step_snow' : STEP[cls] ?? 'step_concrete');
/** how loud the splash over the step is, 0..1: wet hard ground, less on grass, none under snow */
export function splash(step: SoundName, wet: number): number {
  if (step === 'step_snow' || step === 'step_wet') return 0;
  return smooth(0.3, 0.9, wet) * (step === 'step_grass' ? 0.35 : step === 'step_gravel' ? 0.5 : 1);
}
/** ground rough under small hard wheels */
export const roughRoll = (cls: string) => { const s = STEP[cls]; return s === 'step_brick' || s === 'step_gravel' || s === 'step_grass' || s === 'step_wood'; };

/**
 * The phases at which the feet land, measured on public/models/characters/student.glb (the foot bones' height and travel):
 * walk: the heel comes down in front at 0 and 0.5; run: the foot is down and moving back from 0.23 and 0.73
 * (src/race/rhythm.ts FOOTFALL_PHASE); turning on the spot: 0.47 and 0.97.
 */
export const LANDS: Record<string, number> = { walk: 0, run: 0.23, turn: 0.47 };

/** did a cycle going from phase a to b (0..1, less than half a cycle on, either way) pass `at` or `at` + 0.5? */
export function landed(a: number, b: number, at: number): boolean {
  let d = b - a;
  d -= Math.round(d);
  if (d === 0) return false;
  // twice the phase: both feet land at whole numbers
  const p = 2 * (a - at), q = p + 2 * d;
  return d > 0 ? Math.floor(q) > Math.floor(p) : Math.ceil(q) < Math.ceil(p);
}

/** a different variation from the last one */
export function vary(n: number, last: number, r: number): number {
  if (n < 2) return 0;
  const k = Math.floor(r * (last < 0 ? n : n - 1));
  return last >= 0 && k >= last ? k + 1 : k;
}

// ---------------------------------------------------------------- distance and motion
/** loudness 0..1 at d metres: full within `ref`, inverse distance beyond, down to nothing at `max` */
export function falloff(d: number, ref: number, max: number): number {
  if (d >= max) return 0;
  const edge = 1 - d / max;
  return (d <= ref ? 1 : ref / d) * Math.min(1, edge * 3);
}
/** what the air leaves of the treble (lowpass cutoff, Hz) */
export const airCutoff = (d: number) => 600 + 17000 * Math.exp(-d / 90);

/**
 * Doppler pitch for a source closing in at `closing` m/s (+ = nearer): two thirds of the real shift and never more than
 * about a semitone and a half, so a pass is heard and a flight at 135 m/s does not squeal.
 */
export const doppler = (closing: number) => clamp(1 + (0.67 * closing) / 343, 0.92, 1.09);

// ---------------------------------------------------------------- beds
/** wind bed 0..1 from the wind (m/s) and the height over the ground (m) */
export const windLevel = (speed: number, height: number) => clamp(0.06 + 0.055 * speed + 0.004 * clamp(height, 0, 80), 0, 1);
/** rushing air 0..1 from the listener's own speed (m/s): nothing at a run, half at flying speed */
export const airLevel = (v: number) => { const k = clamp((v - 9) / 120, 0, 1); return Math.sqrt(k) * smooth(9, 20, v); };
/**
 * Long flights: the rush settles to 40 % over about half a minute, and comes back after a rest.
 * Returns the next tiredness 0..1; multiply the level by restedGain(t).
 */
export const tire = (t: number, level: number, dt: number) => clamp(t + (level > 0.15 ? dt / 30 : -dt / 20), 0, 1);
export const restedGain = (t: number) => 1 - 0.6 * smooth(0, 1, t);

/** murmur 0..1 from the people near: `n` counts each by how much they talk and how near they are */
export const crowdLevel = (n: number) => (n < 2.5 ? 0 : clamp(Math.pow((n - 2.5) / 28, 0.6), 0, 1));

/** rain 0..1 for the light and the heavy bed */
export const rainLight = (p: number) => (p <= 0.01 ? 0 : 0.25 + 0.75 * smooth(0, 0.6, p));
export const rainHeavy = (p: number) => smooth(0.45, 1, p);

/** seconds from the flash to its thunder; `up` is the height of the strike's unit direction */
export function strikeDistance(up: number, cloudBase: number): number {
  const flat = Math.sqrt(Math.max(1e-4, 1 - up * up));
  return clamp((cloudBase * flat) / Math.max(0.05, up), 500, 7000);
}

// ---------------------------------------------------------------- birds and insects
export interface Outside { /** day of the year 1..366 */ doy: number; /** degrees over the horizon */ sun: number; /** before noon */ morning: boolean; tempC: number | null; rain: number; snow: number; wind: number }
export interface Bird { sound: SoundName; /** calls a minute at its best */ rate: number; /** in season from .. to (day of the year; may wrap) */ from: number; to: number; /** share left out of season */ off: number; gain: number; near: number; far: number }
export const BIRDS: readonly Bird[] = [
  { sound: 'robin', rate: 7, from: 65, to: 215, off: 0.04, gain: 0.5, near: 10, far: 40 },
  { sound: 'cardinal', rate: 4, from: 40, to: 235, off: 0.08, gain: 0.5, near: 12, far: 45 },
  { sound: 'sparrow', rate: 8, from: 60, to: 300, off: 0.45, gain: 0.32, near: 6, far: 25 },
  { sound: 'crow', rate: 1.4, from: 290, to: 75, off: 0.35, gain: 0.5, near: 40, far: 110 },
  { sound: 'jay', rate: 1.2, from: 230, to: 330, off: 0.4, gain: 0.42, near: 18, far: 60 },
  { sound: 'dove', rate: 1.5, from: 70, to: 250, off: 0.05, gain: 0.34, near: 14, far: 40 },
];
const inSeason = (d: number, a: number, b: number) => (a <= b ? d >= a && d <= b : d >= a || d <= b);

/** calls a minute of one kind now: the season, the light (a chorus around sunrise, silence at night), rain and wind */
export function callRate(b: Bird, o: Outside): number {
  const light = smooth(-7, 1, o.sun);
  if (light <= 0) return 0;
  const chorus = o.sun < 16 ? (o.morning ? 1.9 : 1.3) : 1 - 0.45 * smooth(30, 60, o.sun);
  return b.rate * (inSeason(o.doy, b.from, b.to) ? 1 : b.off) * light * chorus * (1 - 0.85 * smooth(0.05, 0.5, o.rain)) * (1 - 0.7 * smooth(0.1, 0.6, o.snow)) * (1 - 0.7 * smooth(7, 14, o.wind));
}
/** field crickets: warm nights from July into October, slower and quieter as it cools */
export function cricketLevel(o: Outside): number {
  const t = o.tempC ?? 18;
  return smooth(180, 205, o.doy) * (1 - smooth(275, 300, o.doy)) * (1 - smooth(-8, 0, o.sun)) * smooth(9, 17, t) * (1 - 0.8 * smooth(0.1, 0.5, o.rain));
}
/** cicadas: hot afternoons from July into September */
export function cicadaLevel(o: Outside): number {
  const t = o.tempC ?? 27;
  return smooth(182, 200, o.doy) * (1 - smooth(245, 268, o.doy)) * smooth(18, 38, o.sun) * smooth(20, 26, t) * (1 - smooth(0.02, 0.2, o.rain));
}
export const leafLevel = (doy: number) => smooth(105, 135, doy) * (1 - smooth(300, 325, doy));

// ---------------------------------------------------------------- voices
export const VOICES = 24, MAX_LOOPS = 15;
/**
 * Who has the voices. A voice plays a loop (known by its key, kept while its owner asks for it) or a one-shot (key -1,
 * until `end`). With all taken, a louder sound takes the quietest one's; loops never take more than MAX_LOOPS.
 */
export class Pool {
  readonly key = new Int32Array(VOICES);
  readonly loud = new Float32Array(VOICES);
  readonly end = new Float64Array(VOICES);
  readonly busy = new Uint8Array(VOICES);
  /** the tick a loop was last asked for */
  readonly seen = new Int32Array(VOICES);

  find(key: number): number {
    for (let i = 0; i < VOICES; i++) if (this.busy[i] && this.key[i] === key) return i;
    return -1;
  }
  /** a voice for a new sound, or -1: everything playing is louder */
  claim(key: number, loud: number, now: number, end: number): number {
    const loop = key >= 0;
    let free = -1, low = -1, lowLoop = -1, loops = 0;
    for (let i = 0; i < VOICES; i++) {
      if (this.busy[i] && this.key[i] < 0 && this.end[i] <= now) this.busy[i] = 0;
      if (!this.busy[i]) { if (free < 0) free = i; continue; }
      if (low < 0 || this.loud[i] < this.loud[low]) low = i;
      if (this.key[i] >= 0) { loops++; if (lowLoop < 0 || this.loud[i] < this.loud[lowLoop]) lowLoop = i; }
    }
    let k = free;
    if (loop && loops >= MAX_LOOPS) k = this.loud[lowLoop] < loud ? lowLoop : -1;
    else if (k < 0) k = this.loud[low] < loud ? low : -1;
    if (k < 0) return -1;
    this.busy[k] = 1; this.key[k] = key; this.loud[k] = loud; this.end[k] = end;
    return k;
  }
  free(i: number) { this.busy[i] = 0; }
  count() { let n = 0; for (let i = 0; i < VOICES; i++) n += this.busy[i]; return n; }
}

// ---------------------------------------------------------------- samples (these allocate: once per sound)
/**
 * Ready a decoded or made sound for playing: a loop's end is laid over its start (equal power), so it repeats without a
 * seam and MP3 padding does not matter; a one-shot loses the silence before it (some decoders keep the encoder's delay)
 * and gets a short fade at the end. `exact`: a loop that already closes on itself, only levelled. Loops are brought to an RMS of 0.1, one-shots to a peak of 0.5.
 */
export function finish(x: Float32Array, rate: number, loop: boolean, exact = false): Float32Array<ArrayBuffer> {
  let out: Float32Array<ArrayBuffer>;
  const n = x.length;
  let top = 0;
  for (let i = 0; i < n; i++) { const a = Math.abs(x[i]); if (a > top) top = a; }
  if (!(top > 1e-5)) return new Float32Array(Math.max(1, Math.min(n, 64)));
  if (loop) {
    // (an encoder's padding: silence at either end)
    let a = 0, b = n;
    if (!exact) while (a < n / 4 && Math.abs(x[a]) < top * 1e-3) a++;
    if (!exact) while (b > (3 * n) / 4 && Math.abs(x[b - 1]) < top * 1e-3) b--;
    const len = b - a, f = exact ? 0 : Math.floor(Math.min(len * 0.25, rate * 0.6));
    out = new Float32Array(len - f);
    for (let i = 0; i < out.length; i++) out[i] = x[a + i];
    for (let i = 0; i < f; i++) { const t = (i / f) * (Math.PI / 2); out[i] = x[a + i] * Math.sin(t) + x[a + len - f + i] * Math.cos(t); }
    let sum = 0;
    for (let i = 0; i < out.length; i++) sum += out[i] * out[i];
    const k = Math.min(0.1 / Math.sqrt(sum / out.length), 0.95 / top);
    for (let i = 0; i < out.length; i++) out[i] *= k;
  } else {
    let a = 0;
    while (a < n - 1 && Math.abs(x[a]) < top * 0.02) a++;
    a = Math.max(0, a - Math.floor(rate * 0.002));
    out = new Float32Array(n - a);
    const f = Math.min(out.length, Math.floor(rate * 0.02)), k = 0.5 / top;
    for (let i = 0; i < out.length; i++) out[i] = x[a + i] * k * Math.min(1, (out.length - 1 - i) / f);
  }
  return out;
}
