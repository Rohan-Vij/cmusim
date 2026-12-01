/**
 * Weather presets, WMO-code mapping and live sync with Open-Meteo.
 * Only the campus coordinates are ever sent; no API key.
 */
import type { WeatherMode } from '../env';

export type { WeatherMode };

/** The continuous parameters a weather state is made of (all blended during transitions). */
export interface WeatherParams {
  /** 0..1 total cloud fraction */
  cover: number;
  /** 0 cumulus (fair weather, high base) .. 1 stratus (flat low deck) */
  stratus: number;
  /** 0..1 high cirrus wisps */
  cirrus: number;
  /** 0..1 cloud optical thickness / darkness */
  dark: number;
  /** 0..1 rain and snow rates (both > 0 = sleet) */
  rain: number;
  snow: number;
  /** metres */
  visibility: number;
  /** mean wind speed m/s used in manual mode */
  wind: number;
  /** 0..1 gustiness */
  gust: number;
  /** strikes per minute */
  lightning: number;
}

export interface WeatherPreset extends WeatherParams {
  name: string;
  /** air temperature used in manual mode (null = keep live/seasonal temperature) */
  temp: number | null;
}

export const MODES: WeatherMode[] = [
  'clear', 'partly_cloudy', 'overcast', 'fog', 'drizzle', 'rain', 'thunderstorm', 'sleet', 'snow', 'blizzard',
];

export const PRESETS: Record<WeatherMode, WeatherPreset> = {
  clear: { name: 'Clear', cover: 0.04, stratus: 0, cirrus: 0.45, dark: 0, rain: 0, snow: 0, visibility: 30000, wind: 2, gust: 0.15, lightning: 0, temp: null },
  partly_cloudy: { name: 'Partly cloudy', cover: 0.45, stratus: 0.05, cirrus: 0.3, dark: 0.08, rain: 0, snow: 0, visibility: 25000, wind: 3.5, gust: 0.25, lightning: 0, temp: null },
  overcast: { name: 'Overcast', cover: 1, stratus: 0.85, cirrus: 0, dark: 0.3, rain: 0, snow: 0, visibility: 12000, wind: 4, gust: 0.25, lightning: 0, temp: null },
  fog: { name: 'Fog', cover: 0.95, stratus: 1, cirrus: 0, dark: 0.15, rain: 0, snow: 0, visibility: 160, wind: 0.6, gust: 0.05, lightning: 0, temp: null },
  drizzle: { name: 'Drizzle', cover: 1, stratus: 1, cirrus: 0, dark: 0.4, rain: 0.22, snow: 0, visibility: 4000, wind: 3, gust: 0.2, lightning: 0, temp: null },
  rain: { name: 'Rain', cover: 1, stratus: 0.9, cirrus: 0, dark: 0.6, rain: 0.65, snow: 0, visibility: 2200, wind: 5, gust: 0.35, lightning: 0, temp: null },
  thunderstorm: { name: 'Thunderstorm', cover: 1, stratus: 0.35, cirrus: 0, dark: 0.92, rain: 1, snow: 0, visibility: 1400, wind: 8, gust: 0.8, lightning: 5, temp: null },
  sleet: { name: 'Sleet', cover: 1, stratus: 1, cirrus: 0, dark: 0.5, rain: 0.45, snow: 0.4, visibility: 2000, wind: 5, gust: 0.35, lightning: 0, temp: 0.5 },
  snow: { name: 'Snow', cover: 1, stratus: 1, cirrus: 0, dark: 0.35, rain: 0, snow: 0.6, visibility: 1200, wind: 2.5, gust: 0.2, lightning: 0, temp: -3 },
  blizzard: { name: 'Blizzard', cover: 1, stratus: 1, cirrus: 0, dark: 0.5, rain: 0, snow: 1, visibility: 220, wind: 13, gust: 0.9, lightning: 0, temp: -8 },
};

export const isMode = (s: string | null | undefined): s is WeatherMode => !!s && (MODES as string[]).includes(s);

export function copyParams(dst: WeatherParams, src: WeatherParams): WeatherParams {
  dst.cover = src.cover; dst.stratus = src.stratus; dst.cirrus = src.cirrus; dst.dark = src.dark;
  dst.rain = src.rain; dst.snow = src.snow; dst.visibility = src.visibility; dst.wind = src.wind;
  dst.gust = src.gust; dst.lightning = src.lightning;
  return dst;
}

/** exponential approach of every field (visibility blended in log space so fog rolls in smoothly) */
export function approachParams(cur: WeatherParams, tgt: WeatherParams, k: number) {
  cur.cover += (tgt.cover - cur.cover) * k;
  cur.stratus += (tgt.stratus - cur.stratus) * k;
  cur.cirrus += (tgt.cirrus - cur.cirrus) * k;
  cur.dark += (tgt.dark - cur.dark) * k;
  cur.rain += (tgt.rain - cur.rain) * k;
  cur.snow += (tgt.snow - cur.snow) * k;
  cur.visibility = Math.exp(Math.log(cur.visibility) + (Math.log(tgt.visibility) - Math.log(cur.visibility)) * k);
  cur.wind += (tgt.wind - cur.wind) * k;
  cur.gust += (tgt.gust - cur.gust) * k;
  cur.lightning += (tgt.lightning - cur.lightning) * k;
}

// ---------------------------------------------------------------- live sync

export interface LiveWeather {
  /** mapped mode (for UI highlight / label) */
  mode: WeatherMode;
  /** human description of the WMO code */
  description: string;
  code: number;
  params: WeatherParams;
  temperatureC: number;
  /** wind toward-vector, m/s (x east, y north) */
  windX: number;
  windY: number;
  windSpeed: number;
  windFromDeg: number;
  /** precipitation mm in the last 15 min */
  precipMm: number;
  /** estimated initial surface state from the last hours of precipitation / snow depth */
  wetness: number;
  snowCover: number;
  /** API observation time (local, ISO) and wall time we fetched it */
  observed: string;
  fetchedAt: number;
}

const WMO: Record<number, [WeatherMode, string, number]> = {
  // code: [mode, description, intensity 0..1 used when the rate is unknown]
  0: ['clear', 'Clear sky', 0], 1: ['clear', 'Mainly clear', 0], 2: ['partly_cloudy', 'Partly cloudy', 0], 3: ['overcast', 'Overcast', 0],
  45: ['fog', 'Fog', 0], 48: ['fog', 'Rime fog', 0],
  51: ['drizzle', 'Light drizzle', 0.15], 53: ['drizzle', 'Drizzle', 0.25], 55: ['drizzle', 'Dense drizzle', 0.35],
  56: ['drizzle', 'Freezing drizzle', 0.2], 57: ['drizzle', 'Freezing drizzle', 0.35],
  61: ['rain', 'Light rain', 0.35], 63: ['rain', 'Rain', 0.6], 65: ['rain', 'Heavy rain', 0.95],
  66: ['sleet', 'Freezing rain', 0.4], 67: ['sleet', 'Heavy freezing rain', 0.8],
  71: ['snow', 'Light snow', 0.3], 73: ['snow', 'Snow', 0.6], 75: ['snow', 'Heavy snow', 0.95], 77: ['snow', 'Snow grains', 0.2],
  80: ['rain', 'Light showers', 0.35], 81: ['rain', 'Showers', 0.6], 82: ['rain', 'Violent showers', 1],
  85: ['snow', 'Snow showers', 0.45], 86: ['snow', 'Heavy snow showers', 0.9],
  95: ['thunderstorm', 'Thunderstorm', 0.85], 96: ['thunderstorm', 'Thunderstorm, hail', 0.9], 99: ['thunderstorm', 'Severe thunderstorm', 1],
};

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));

/** Map an Open-Meteo `current` block (+ optional `hourly`) onto weather params. Pure; exported for testing. */
export function mapOpenMeteo(json: OpenMeteoResponse, now = Date.now()): LiveWeather {
  const c = json.current;
  const code = Math.round(c.weather_code ?? 0);
  const [baseMode, description, defInt] = WMO[code] ?? (['partly_cloudy', `Code ${code}`, 0] as [WeatherMode, string, number]);
  let mode = baseMode;
  const cover = clamp01((c.cloud_cover ?? 30) / 100);
  const vis = Math.max(50, c.visibility ?? 20000);
  const temp = c.temperature_2m ?? 10;
  // non-precip codes: let the actual cloud-cover / visibility refine the mode
  if (mode === 'clear' || mode === 'partly_cloudy' || mode === 'overcast') {
    mode = vis < 1000 ? 'fog' : cover < 0.25 ? 'clear' : cover < 0.8 ? 'partly_cloudy' : 'overcast';
  }
  const p = { ...PRESETS[mode] } as WeatherParams;
  p.cover = mode === 'fog' ? Math.max(cover, 0.85) : mode === 'clear' || mode === 'partly_cloudy' || mode === 'overcast' ? cover : Math.max(cover, 0.95);
  if (mode === 'partly_cloudy' || mode === 'clear') p.stratus = cover > 0.6 ? (cover - 0.6) * 1.5 : 0;
  // precipitation: 15-min sum in mm -> rate in mm/h; 8 mm/h = heavy
  const precip = Math.max(0, c.precipitation ?? 0);
  const rateIntensity = clamp01(Math.sqrt((precip * 4) / 8));
  const snowCm = Math.max(0, c.snowfall ?? 0);
  const intensity = Math.max(defInt, rateIntensity);
  if (mode === 'snow') { p.snow = intensity; p.rain = 0; }
  else if (mode === 'sleet') { p.rain = intensity * 0.6; p.snow = intensity * 0.5; }
  else if (mode === 'rain' || mode === 'drizzle' || mode === 'thunderstorm') {
    p.rain = mode === 'drizzle' ? Math.min(intensity, 0.35) : intensity;
    if (snowCm > 0 && temp < 2) p.snow = clamp01(snowCm * 4); // mixed
  }
  p.visibility = Math.min(vis, PRESETS[mode].visibility * 1.5);
  const speed = Math.max(0, c.wind_speed_10m ?? 2);
  const from = c.wind_direction_10m ?? 270;
  const toRad = ((from + 180) % 360) * Math.PI / 180; // meteorological "from" -> blowing toward
  p.wind = speed;

  // surface state from the past few hours
  let wet = 0, snowCover = 0;
  const h = json.hourly;
  if (h?.time && h.precipitation) {
    const nowIdx = h.time.findIndex((t) => t >= (c.time ?? '')) ;
    const end = nowIdx < 0 ? h.time.length : nowIdx + 1;
    for (let i = Math.max(0, end - 6); i < end; i++) {
      const age = end - 1 - i; // hours ago
      wet = Math.max(wet, clamp01((h.precipitation[i] ?? 0) / 1.5) * Math.max(0, 1 - age / 3));
    }
    const depth = h.snow_depth?.[Math.max(0, end - 1)] ?? 0;
    snowCover = clamp01(depth / 0.05);
  }
  if (p.rain > 0) wet = Math.max(wet, 0.5 + p.rain * 0.5);
  if (p.snow > 0.3 && temp < 1) snowCover = Math.max(snowCover, 0.3);
  return {
    mode, description, code, params: p, temperatureC: temp,
    windX: Math.sin(toRad) * speed, windY: Math.cos(toRad) * speed, windSpeed: speed, windFromDeg: from,
    precipMm: precip, wetness: wet, snowCover, observed: c.time ?? '', fetchedAt: now,
  };
}

export interface OpenMeteoResponse {
  current: {
    time?: string; temperature_2m?: number; weather_code?: number; cloud_cover?: number; precipitation?: number;
    rain?: number; snowfall?: number; wind_speed_10m?: number; wind_direction_10m?: number; visibility?: number; is_day?: number;
  };
  hourly?: { time?: string[]; precipitation?: number[]; snow_depth?: number[] };
}

export function openMeteoUrl(lat: number, lon: number): string {
  const q = new URLSearchParams({
    latitude: lat.toFixed(4), longitude: lon.toFixed(4),
    current: 'temperature_2m,weather_code,cloud_cover,precipitation,rain,snowfall,wind_speed_10m,wind_direction_10m,visibility,is_day',
    hourly: 'precipitation,snow_depth',
    past_hours: '6', forecast_hours: '1',
    timezone: 'America/New_York', wind_speed_unit: 'ms',
  });
  return `https://api.open-meteo.com/v1/forecast?${q}`;
}

export async function fetchLiveWeather(lat: number, lon: number, signal?: AbortSignal): Promise<LiveWeather> {
  const res = await fetch(openMeteoUrl(lat, lon), { signal, cache: 'no-store' });
  if (!res.ok) throw new Error(`Open-Meteo HTTP ${res.status}`);
  return mapOpenMeteo((await res.json()) as OpenMeteoResponse);
}
