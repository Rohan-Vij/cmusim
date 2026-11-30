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
  /** human-readable state for the HUD, e.g. "Live: Light rain, 7°C" */
  label: string;
  /** air temperature °C, if known */
  temperatureC: number | null;
}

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
};

export function syncEnvUniforms(elapsed: number) {
  envUniforms.uTime.value = elapsed;
  envUniforms.uWetness.value = env.wetness;
  envUniforms.uSnow.value = env.snowCover;
  envUniforms.uNight.value = env.night;
  envUniforms.uLightning.value = env.lightning;
}
