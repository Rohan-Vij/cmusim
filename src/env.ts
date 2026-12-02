import * as THREE from 'three';

/**
 * Shared environment state — the contract between modules.
 *
 *   WRITER: src/atmosphere/*   (sky, time of day, weather modes, live weather sync)
 *   READERS: src/render/*      (lights, post-processing, material shaders)
 *            src/landscape.ts, src/buildings.ts (via shader uniforms)
 *
 * Atmosphere updates `env` once per frame *before* the render pipeline runs.
 * Shaders should read the `envUniforms` objects (shared by reference, so a value
 * written once is seen by every material that registered the uniform).
 * All directions are in three.js world space (X east, Y up, Z south).
 *
 * Units / calibration (all colours linear):
 *   - sunIntensity ≈ 2.7 at a clear high sun, ~0.1 under overcast, 0 after sunset; sunColor is
 *     normalised (max channel 1) and reddens with air mass.
 *   - skyColor is normalised; ambientIntensity carries the level (≈1.3 clear noon, ≈0.6 rain,
 *     ≈0.1 moonless night — deliberately readable). Lightning adds to ambientIntensity/fogColor.
 *   - fogColor matches the sky dome's horizon in the current view direction; the sky dome does
 *     its own haze and is NOT affected by scene.fog.
 *   - exposure is a gentle eye-adaptation suggestion (0.82 bright day … ~2 at night).
 *   - wetness/snowCover evolve over sim time (rain wets in minutes, drying takes ~20–40 min).
 * Optional cloud shadows for materials: see CLOUD_SHADOW_GLSL in src/atmosphere/cloudShadow.ts.
 */
export type Precipitation = 'none' | 'rain' | 'snow';

export interface EnvState {
  /** simulated local time (may differ from wall clock) */
  time: Date;
  /** unit vector pointing *toward* the sun */
  sunDir: THREE.Vector3;
  sunColor: THREE.Color;
  /** directional light intensity for the sun (0 at night) */
  sunIntensity: number;
  /** unit vector toward the moon */
  moonDir: THREE.Vector3;
  moonIntensity: number;
  /** hemisphere ambient */
  skyColor: THREE.Color;
  groundColor: THREE.Color;
  ambientIntensity: number;
  /** exponential-squared fog */
  fogColor: THREE.Color;
  fogDensity: number;
  /** 0 clear .. 1 overcast */
  cloudCover: number;
  precipitation: Precipitation;
  /** 0..1 */
  precipIntensity: number;
  /** surface wetness 0..1 (rises during rain, dries over time) */
  wetness: number;
  /** snow accumulation on up-facing surfaces 0..1 */
  snowCover: number;
  /** wind velocity in m/s on the ground plane (x = east, y = north) */
  wind: THREE.Vector2;
  /** 0..1 flash brightness this frame (thunderstorms) */
  lightning: number;
  /** 0 = full day, 1 = full night (drives lamps, window lights) */
  night: number;
  /** suggested tone-mapping exposure */
  exposure: number;
  /** human-readable state for the HUD, e.g. "Live: Light rain, 45°F" */
  label: string;
  /** air temperature °C, if known */
  temperatureC: number | null;

  // ---- additions (atmosphere v2) ----
  /** weather mode currently shown (target of any transition in progress) */
  weather: WeatherMode;
  /** sun elevation above the horizon in degrees (negative below; -6 civil, -12 nautical twilight) */
  sunElevation: number;
  /** colour of moonlight (cool, slightly blue); pair with moonIntensity for a moon directional light */
  moonColor: THREE.Color;
  /** lunar phase 0 = new, 0.25 first quarter, 0.5 full, 0.75 last quarter */
  moonPhase: number;
  /** illuminated fraction of the lunar disc 0..1 */
  moonIllumination: number;
  /** meteorological visibility in metres (fog/haze); fogDensity is derived from it */
  visibility: number;
  /** unit vector toward the most recent lightning strike (valid while lightning > 0) */
  lightningDir: THREE.Vector3;
  /** 0..1 how dark/thick the cloud deck is (rain clouds ≈ 0.5, storm ≈ 0.9) */
  cloudDarkness: number;
  /** true while synced to live weather from Open-Meteo */
  live: boolean;
}

/** Weather modes understood by the atmosphere (`?weather=<mode>`). */
export type WeatherMode =
  | 'clear' | 'partly_cloudy' | 'overcast' | 'fog' | 'drizzle' | 'rain'
  | 'thunderstorm' | 'sleet' | 'snow' | 'blizzard';

/** °C (the simulation's unit) -> whole °F for display */
export const fahrenheit = (c: number) => Math.round(c * 1.8 + 32);

export const env: EnvState = {
  time: new Date(),
  sunDir: new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(50), THREE.MathUtils.degToRad(215)),
  sunColor: new THREE.Color(0xfff1dc),
  sunIntensity: 2.6,
  moonDir: new THREE.Vector3(0, -1, 0),
  moonIntensity: 0,
  skyColor: new THREE.Color(0xdfeaf5),
  groundColor: new THREE.Color(0x6d6450),
  ambientIntensity: 1.3,
  fogColor: new THREE.Color(0xbfd2e0),
  fogDensity: 0.0012,
  cloudCover: 0.2,
  precipitation: 'none',
  precipIntensity: 0,
  wetness: 0,
  snowCover: 0,
  wind: new THREE.Vector2(1.5, 0.5),
  lightning: 0,
  night: 0,
  exposure: 0.9,
  label: 'Clear',
  temperatureC: null,
  weather: 'clear',
  sunElevation: 40,
  moonColor: new THREE.Color(0x9fb4d8),
  moonPhase: 0.5,
  moonIllumination: 1,
  visibility: 25000,
  lightningDir: new THREE.Vector3(0, 0.2, -1).normalize(),
  cloudDarkness: 0,
  live: true,
};

/** Shared shader uniforms mirroring `env` (synced each frame by syncEnvUniforms). */
export const envUniforms = {
  uTime: { value: 0 },
  uSunDir: { value: env.sunDir },
  uWind: { value: env.wind },
  uWetness: { value: 0 },
  uSnow: { value: 0 },
  uNight: { value: 0 },
  uLightning: { value: 0 },
  // ---- additions (atmosphere v2) ----
  /** 0..1 cloud cover (also see cloudShadowGLSL in src/atmosphere/cloudShadow.ts) */
  uCloudCover: { value: 0 },
  /** precipitation intensity 0..1 (rain or snow) — e.g. for ripple/splash strength */
  uPrecip: { value: 0 },
  /** scene fog colour (linear), handy for custom shaders that do their own fog */
  uFogColor: { value: env.fogColor },
  /** cloud-shadow inputs (written by the atmosphere; use via cloudShadowGLSL) */
  uCloudTex: { value: null as THREE.Texture | null },
  /** world-space XZ offset of the cloud field in metres (wind drift) */
  uCloudOffset: { value: new THREE.Vector2() },
  /** x: 1 / texture tile size (m^-1), y: coverage threshold, z: shadow strength 0..1, w: cloud base height (m) */
  uCloudParams: { value: new THREE.Vector4(1 / 9000, 0.6, 0, 1500) },
};

export function syncEnvUniforms(elapsed: number) {
  envUniforms.uTime.value = elapsed;
  envUniforms.uWetness.value = env.wetness;
  envUniforms.uSnow.value = env.snowCover;
  envUniforms.uNight.value = env.night;
  envUniforms.uLightning.value = env.lightning;
  envUniforms.uCloudCover.value = env.cloudCover;
  envUniforms.uPrecip.value = env.precipIntensity;
}
