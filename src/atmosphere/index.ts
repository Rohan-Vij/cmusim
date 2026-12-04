import * as THREE from 'three';
import { env, envUniforms, fahrenheit } from '../env';
import { dirFromAzEl, moonPosition, nyToUtc, nyWallClock, starMatrix, sunPosition, type MoonInfo, type SkyPos } from './astro';
import { Lightning } from './lightning';
import { makeCloudNoiseAsync } from './noise';
import { Precipitation } from './precip';
import { skyRadiance } from './scatter';
import { CLOUD_TILE, SKY_SCALE, SkyDome } from './sky';
import type { WeatherPanel } from './ui';
import {
  approachParams, copyParams, fetchLiveWeather, isMode, MODES, PRESETS,
  type LiveWeather, type WeatherMode, type WeatherParams,
} from './weather';

export { MODES, PRESETS };
export type { WeatherMode };

/**
 * Atmosphere: sky, time of day, weather. Sole writer of `env` (see src/env.ts).
 * Owns: sky dome / clouds, scene.fog, precipitation particles, lightning, weather UI, live weather sync.
 * Does NOT own lights or post-processing (src/render/pipeline.ts reads env for those).
 *
 * URL params: ?time=HH:MM  ?date=YYYY-MM-DD  ?timescale=N  ?weather=<mode>  ?live=0|1
 * With none of them the scene opens at dusk (DEFAULT_DUSK_EL) under a clear sky, clock stopped; ?live=1 follows the
 * real clock and the live Pittsburgh weather instead. The weather panel (T) changes either.
 */
export interface AtmosphereOptions {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  /** WGS84 origin of the local frame (for solar position / weather API) */
  origin: { lat: number; lon: number };
  params: URLSearchParams;
}

const LIVE_REFRESH_MS = 10 * 60 * 1000;
/** the default scene: the sun this far below the horizon (deg) on today's evening, when the window lights are on */
const DEFAULT_DUSK_EL = -4;

/** Today's (New York) evening moment when the sun sinks to `el` degrees; 18:00 if it never does. */
function duskMs(lat: number, lon: number, el: number, now = Date.now()): number {
  const w = nyWallClock(now), pos = { azimuth: 0, elevation: 0 } as SkyPos;
  for (let min = 14 * 60; min <= 22 * 60; min++) {
    const ms = nyToUtc(w.y, w.mo, w.d, Math.floor(min / 60), min % 60);
    if (sunPosition(ms, lat, lon, pos).elevation <= el) return ms;
  }
  return nyToUtc(w.y, w.mo, w.d, 18, 0);
}
const TRANSITION_TAU = 2.0; // s; ~95 % of a weather change happens within 6 s
const PREVAILING_WIND_FROM = 250; // Pittsburgh: WSW
/** sky radiance (luminance) → hemisphere-light intensity */
const AMB_K = 2.0;
/** night ambient floor (airglow + starlight, linear rgb; brighter than nature so a moonless campus stays readable) */
const NIGHT_FLOOR = [0.068, 0.08, 0.108];
/** clear-night share of the orange city glow in the ambient (cloud and haze add to it) */
const NIGHT_GLOW = 0.016;
/** eye adaptation: exposure ∝ sceneLum^-EXPOSURE_ADAPT, × (1 + NIGHT_EYE × night) (dark-adapted eyes), ≤ EXPOSURE_MAX */
const EXPOSURE_ADAPT = 0.21, NIGHT_EYE = 0.32, EXPOSURE_MAX = 2.6;

const smooth = (a: number, b: number, x: number) => { const t = THREE.MathUtils.clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const lum = (r: number, g: number, b: number) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

/** cos(0.05°): the cached sky integrals are recomputed when the sun direction moves further than this */
const SUN_RECOMPUTE_COS = Math.cos(0.05 * Math.PI / 180);

// horizon sample directions for ambient / fog colour (elevation 4°, 6 azimuths)
const HORIZON_DIRS: number[] = [];
for (let i = 0; i < 6; i++) {
  const az = (i / 6) * Math.PI * 2, el = 4 * Math.PI / 180;
  HORIZON_DIRS.push(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
}

export class Atmosphere {
  readonly sky: SkyDome;
  readonly precip: Precipitation;
  readonly lightning: Lightning;
  /** the weather panel (key T): its own chunk, null until it arrives a few ms after boot */
  ui: WeatherPanel | null = null;
  readonly noise: THREE.DataTexture;
  /** resolves once the worker-baked cloud noise has replaced the placeholder texels */
  readonly noiseReady: Promise<void>;
  private readonly camera: THREE.PerspectiveCamera;
  private readonly fog: THREE.FogExp2;
  private readonly lat: number;
  private readonly lon: number;

  // ---- time
  private simMs = Date.now();
  /** follow the wall clock */
  realClock = true;
  /** sim seconds per real second when not following the wall clock */
  timeScale = 1;

  // ---- weather
  mode: WeatherMode = 'clear';
  live = true;
  liveData: LiveWeather | null = null;
  liveStatus: 'idle' | 'loading' | 'ok' | 'error' = 'idle';
  liveError = '';
  private liveTimer = 0;
  private liveAbort: AbortController | null = null;
  private snapNextLive = true;
  private readonly cur: WeatherParams = copyParams({} as WeatherParams, PRESETS.clear);
  private readonly tgt: WeatherParams = copyParams({} as WeatherParams, PRESETS.clear);
  private windFrom = PREVAILING_WIND_FROM;
  private manualTemp: number | null = null;
  private elapsed = 0;

  // ---- scratch (no per-frame allocation)
  private readonly sunPos: SkyPos = { azimuth: 0, elevation: 0 };
  private readonly moonPos: MoonInfo = { azimuth: 0, elevation: 0, illumination: 0, phase: 0 };
  private readonly rad = new Float32Array(3);
  private readonly zen = new THREE.Color();
  private readonly hor = new THREE.Color();
  private readonly amb = new THREE.Color();
  private readonly ovc = new THREE.Color();
  private readonly tmpC = new THREE.Color();
  private readonly particleLight = new THREE.Color();
  private readonly twilight = new THREE.Color();
  private readonly horView = new THREE.Color();
  private readonly viewDir = new THREE.Vector3();
  /** sun direction the cached zenith / horizon sky integrals were computed for (NaN = none yet) */
  private readonly litSunDir = new THREE.Vector3(NaN, NaN, NaN);
  private readonly cityGlow = new THREE.Color(1.0, 0.62, 0.4); // sodium/LED mix over Pittsburgh
  private readonly groundAlbedo = new THREE.Color(0x6d6450);
  private cloudBase = 1500;
  private seasonDay = -1;
  private seasonT = 10;
  private labelTemp = NaN;
  private labelMode = '';
  private labelLive = false;
  private labelStatus = '';
  private labelData: LiveWeather | null = null;
  private skyClock = 0;

  constructor(opts: AtmosphereOptions) {
    const t0 = performance.now();
    this.camera = opts.camera;
    this.lat = opts.origin.lat;
    this.lon = opts.origin.lon;
    const noise = makeCloudNoiseAsync();
    this.noise = noise.texture;
    this.noiseReady = noise.ready;
    envUniforms.uCloudTex.value = this.noise;

    this.sky = new SkyDome(this.noise);
    this.precip = new Precipitation();
    this.lightning = new Lightning();
    opts.scene.add(this.sky.mesh, this.precip.group, this.lightning.mesh);
    this.fog = new THREE.FogExp2(env.fogColor.getHex(), env.fogDensity);
    opts.scene.fog = this.fog;

    // ---- URL params
    const p = opts.params;
    const time = p.get('time'), date = p.get('date'), scale = p.get('timescale');
    if (time || date) {
      const now = nyWallClock(Date.now());
      const [y, mo, d] = date && /^\d{4}-\d{2}-\d{2}$/.test(date) ? date.split('-').map(Number) : [now.y, now.mo, now.d];
      const [h, mi] = time && /^\d{1,2}:\d{2}$/.test(time) ? time.split(':').map(Number) : [now.h, now.mi];
      this.simMs = nyToUtc(y, mo, d, h, mi);
      this.realClock = false;
      this.timeScale = scale != null ? Number(scale) || 0 : 0;
    } else if (scale != null) {
      this.realClock = false;
      this.timeScale = Number(scale) || 0;
    }
    const w = p.get('weather');
    // no time / weather in the URL: dusk, clear, clock stopped (?live=1 for the real clock and weather)
    const dusk = !time && !date && scale == null && !p.has('weather') && !p.has('live');
    if (dusk) {
      this.simMs = duskMs(this.lat, this.lon, DEFAULT_DUSK_EL);
      this.realClock = false;
      this.timeScale = 0;
    }
    this.live = !dusk && p.get('live') !== '0' && !isMode(w);
    if (isMode(w)) this.applyMode(w, true);
    else if (dusk) {
      // clear with no puffs at all (the Clear preset keeps a few small cumulus); the high cirrus catches the dusk
      this.applyMode('clear', true);
      this.tgt.cover = 0;
      this.snap(0, 0);
    }
    env.live = this.live;

    void import('./ui').then((m) => {
      this.ui = new m.WeatherPanel(this);
      if (p.has('nohud')) this.ui.button.hidden = true;
    });
    if (this.live) this.refreshLive();
    this.update(0, new THREE.Vector3());
    performance.measure('cm:atmosphere-ctor', { start: t0, end: performance.now() });
  }

  // ------------------------------------------------------------------ public API

  /** switch to a manual weather mode (disables live sync); transitions over ~6 s */
  setMode(mode: WeatherMode | string, instant = false) {
    if (!isMode(mode)) throw new Error(`unknown weather mode "${mode}" (one of ${MODES.join(', ')})`);
    this.setLive(false);
    this.applyMode(mode, instant);
    if (instant) this.sky.rebakeClouds();
  }

  /** set the New York time of day ('HH:MM'), optionally a date ('YYYY-MM-DD'); freezes the clock if it was live */
  setTime(hhmm: string, date?: string) {
    const [h, mi] = hhmm.split(':').map(Number);
    const w = nyWallClock(this.simMs);
    const [y, mo, d] = date ? date.split('-').map(Number) : [w.y, w.mo, w.d];
    this.simMs = nyToUtc(y, mo, d, h, mi || 0);
    if (this.realClock) { this.realClock = false; this.timeScale = 0; }
    this.ui?.refresh();
  }

  /** minutes after New York midnight → sets time of day (UI slider) */
  setMinuteOfDay(min: number) {
    this.setTime(`${Math.floor(min / 60)}:${Math.floor(min % 60)}`);
  }

  /** sim seconds per real second (0 = paused); leaves real-clock mode */
  setTimeScale(n: number) {
    if (this.realClock) this.simMs = Date.now();
    this.realClock = false;
    this.timeScale = n;
    this.ui?.refresh();
  }

  /** follow the wall clock again */
  setRealTime() {
    this.realClock = true;
    this.timeScale = 1;
    this.simMs = Date.now();
    this.ui?.refresh();
  }

  setLive(on: boolean) {
    if (on === this.live) return;
    this.live = on;
    env.live = on;
    if (on) {
      if (this.liveData) this.applyLive(this.liveData, false);
      this.refreshLive();
    } else {
      this.liveAbort?.abort();
      this.liveStatus = this.liveData ? 'ok' : 'idle';
    }
    this.ui?.refresh();
  }

  /**
   * trigger a lightning strike now; `hold` keeps it at full brightness for N seconds (screenshots),
   * `azimuthDeg` (0 = north, 90 = east) places the bolt, e.g. in front of the camera
   */
  strike(hold = 0, azimuthDeg?: number) {
    this.lightning.strike(this.sky.mesh.position, this.cloudBase, hold, azimuthDeg);
  }

  /** New York wall-clock minutes of the current sim time */
  minuteOfDay(): number {
    const w = nyWallClock(this.simMs);
    return w.h * 60 + w.mi;
  }

  get simTime(): number { return this.simMs; }

  /** force a fetch of live weather now */
  async refreshLive(): Promise<LiveWeather | null> {
    this.liveAbort?.abort();
    const ctrl = new AbortController();
    this.liveAbort = ctrl;
    this.liveStatus = 'loading';
    this.liveTimer = 0;
    this.ui?.refresh();
    try {
      const timeout = setTimeout(() => ctrl.abort(), 12000);
      const data = await fetchLiveWeather(this.lat, this.lon, ctrl.signal);
      clearTimeout(timeout);
      this.liveData = data;
      this.liveStatus = 'ok';
      this.liveError = '';
      console.info('[atmosphere] live weather', {
        code: data.code, description: data.description, mode: data.mode, tempC: data.temperatureC,
        cover: +data.params.cover.toFixed(2), rain: +data.params.rain.toFixed(2), snow: +data.params.snow.toFixed(2),
        visibility: Math.round(data.params.visibility), wind: `${data.windSpeed.toFixed(1)} m/s from ${data.windFromDeg}°`,
        wetness: +data.wetness.toFixed(2), snowCover: +data.snowCover.toFixed(2), observed: data.observed,
      });
      if (this.live) this.applyLive(data, this.snapNextLive);
      this.snapNextLive = false;
    } catch (e) {
      if (ctrl.signal.aborted && this.liveAbort !== ctrl) return null; // superseded
      this.liveStatus = 'error';
      this.liveError = e instanceof Error ? e.message : String(e);
      console.warn('[atmosphere] live weather unavailable, falling back to clear:', this.liveError);
      if (this.live && !this.liveData) { this.mode = 'clear'; copyParams(this.tgt, PRESETS.clear); }
    }
    this.ui?.refresh();
    return this.liveData;
  }

  // ------------------------------------------------------------------ internals

  private applyMode(mode: WeatherMode, instant: boolean) {
    this.mode = mode;
    const pre = PRESETS[mode];
    copyParams(this.tgt, pre);
    this.manualTemp = pre.temp;
    if (instant) this.snap(pre.rain > 0 ? 0.55 + 0.45 * pre.rain : 0, pre.snow > 0 && (pre.temp ?? 5) < 1 ? 0.45 + 0.5 * pre.snow : 0);
    this.ui?.refresh();
  }

  private applyLive(d: LiveWeather, instant: boolean) {
    this.mode = d.mode;
    copyParams(this.tgt, d.params);
    this.windFrom = d.windFromDeg;
    this.manualTemp = null;
    if (instant) this.snap(d.wetness, d.snowCover);
  }

  private snap(wetness: number, snowCover: number) {
    copyParams(this.cur, this.tgt);
    env.wetness = wetness;
    env.snowCover = snowCover;
  }

  /** Called once per frame before rendering. */
  update(dt: number, cameraPos: THREE.Vector3) {
    dt = Math.min(dt, 0.5);
    this.elapsed += dt;

    // ---- time
    if (this.realClock) this.simMs = Date.now();
    else this.simMs += dt * 1000 * this.timeScale;
    env.time.setTime(this.simMs);
    const surfDt = dt * (this.realClock ? 1 : Math.max(1, this.timeScale));

    // ---- live refresh
    if (this.live) {
      this.liveTimer += dt * 1000;
      if (this.liveTimer > LIVE_REFRESH_MS && this.liveStatus !== 'loading') this.refreshLive();
    }

    // ---- weather transition
    approachParams(this.cur, this.tgt, 1 - Math.exp(-dt / TRANSITION_TAU));
    const c = this.cur;
    env.weather = this.mode;
    env.cloudCover = c.cover;
    env.cloudDarkness = c.dark;
    env.visibility = c.visibility;
    env.precipIntensity = Math.max(c.rain, c.snow);
    env.precipitation = env.precipIntensity < 0.02 ? 'none' : c.snow > c.rain ? 'snow' : 'rain';
    const temp = this.live && this.liveData ? this.liveData.temperatureC : this.manualTemp ?? this.liveData?.temperatureC ?? this.seasonalTemp();
    env.temperatureC = temp;

    // ---- wind (gusty, from the live/prevailing direction)
    if (this.live && this.liveData) this.windFrom = this.liveData.windFromDeg;
    const t = this.elapsed;
    const gust = 1 + c.gust * (0.45 * Math.sin(t * 0.63) + 0.3 * Math.sin(t * 1.71 + 1.3) + 0.25 * Math.sin(t * 3.9 + 0.4));
    const speed = c.wind * Math.max(0.15, gust);
    const to = (this.windFrom + 180) * Math.PI / 180;
    env.wind.set(Math.sin(to) * speed, Math.cos(to) * speed);

    // ---- sun & moon
    sunPosition(this.simMs, this.lat, this.lon, this.sunPos);
    moonPosition(this.simMs, this.lat, this.lon, this.moonPos);
    const el = this.sunPos.elevation;
    env.sunElevation = el;
    dirFromAzEl(this.sunPos.azimuth, el, env.sunDir);
    dirFromAzEl(this.moonPos.azimuth, this.moonPos.elevation, env.moonDir);
    env.moonPhase = this.moonPos.phase;
    env.moonIllumination = this.moonPos.illumination;

    this.computeLighting(c, el, surfDt, temp);

    // ---- lightning
    this.lightning.update(dt, c.lightning, cameraPos, this.cloudBase, c.visibility);
    env.lightning = this.lightning.flash;
    env.lightningDir.copy(this.lightning.dir);
    if (env.lightning > 0) {
      const f = env.lightning;
      env.fogColor.r += 0.12 * f; env.fogColor.g += 0.13 * f; env.fogColor.b += 0.17 * f;
      env.ambientIntensity += 1.1 * f;
      env.skyColor.lerp(this.tmpC.setRGB(0.8, 0.85, 1), Math.min(1, f));
    }

    // ---- sky dome uniforms
    this.updateSky(c, dt, cameraPos);

    // ---- fog
    this.fog.color.copy(env.fogColor);
    this.fog.density = env.fogDensity;

    // ---- precipitation (lit by the ambient + lightning)
    this.particleLight.copy(env.skyColor).multiplyScalar(env.ambientIntensity * 0.55)
      .add(this.tmpC.copy(env.sunColor).multiplyScalar(env.sunIntensity * 0.12));
    this.precip.update(dt, cameraPos, c.rain, c.snow, env.wind, this.particleLight, env.night);

    // ---- label (rebuilt only when something it shows changes)
    const tRound = Math.round(temp);
    if (tRound !== this.labelTemp || this.mode !== this.labelMode || this.live !== this.labelLive ||
        this.liveStatus !== this.labelStatus || this.liveData !== this.labelData) {
      this.labelTemp = tRound; this.labelMode = this.mode; this.labelLive = this.live;
      this.labelStatus = this.liveStatus; this.labelData = this.liveData;
      const name = this.live
        ? (this.liveData ? this.liveData.description : this.liveStatus === 'error' ? 'Clear (offline)' : 'Syncing…')
        : PRESETS[this.mode].name;
      env.label = `Weather: ${this.live ? 'Live · ' : ''}${name}, ${fahrenheit(temp)}°F`;
    }

    this.ui?.tick(dt);
  }

  private seasonalTemp(): number {
    // Pittsburgh monthly mean, rough; month cached per sim-day (Intl allocates)
    const day = Math.floor(this.simMs / 86400000);
    if (day !== this.seasonDay) {
      this.seasonDay = day;
      this.seasonT = [-2, 0, 4, 11, 16, 21, 23, 22, 18, 12, 6, 1][nyWallClock(this.simMs).mo - 1];
    }
    return this.seasonT;
  }

  private computeLighting(c: WeatherParams, el: number, surfDt: number, temp: number) {
    const s = env.sunDir;
    // clear-sky radiance at the zenith and around the horizon (same model as the sky shader). These integrals depend
    // only on the sun direction (not the moon, cover or other weather), so they are cached until the sun moves > 0.05°.
    if (!(s.dot(this.litSunDir) >= SUN_RECOMPUTE_COS)) {
      this.litSunDir.copy(s);
      skyRadiance(0, 1, 0, s.x, s.y, s.z, this.rad);
      this.zen.setRGB(this.rad[0] * SKY_SCALE, this.rad[1] * SKY_SCALE, this.rad[2] * SKY_SCALE);
      let hr = 0, hg = 0, hb = 0;
      for (let i = 0; i < HORIZON_DIRS.length; i += 3) {
        skyRadiance(HORIZON_DIRS[i], HORIZON_DIRS[i + 1], HORIZON_DIRS[i + 2], s.x, s.y, s.z, this.rad);
        hr += this.rad[0]; hg += this.rad[1]; hb += this.rad[2];
      }
      const k = SKY_SCALE / (HORIZON_DIRS.length / 3);
      this.hor.setRGB(hr * k, hg * k, hb * k);
    }
    // horizon in the viewing direction: fog matches the sky behind what you're looking at
    this.camera.getWorldDirection(this.viewDir);
    const vl = Math.hypot(this.viewDir.x, this.viewDir.z) || 1;
    const ce = Math.cos(4 * Math.PI / 180);
    skyRadiance(this.viewDir.x / vl * ce, Math.sin(4 * Math.PI / 180), this.viewDir.z / vl * ce, s.x, s.y, s.z, this.rad);
    this.horView.setRGB(this.rad[0] * SKY_SCALE, this.rad[1] * SKY_SCALE, this.rad[2] * SKY_SCALE);

    // ---- direct sun: Kasten–Young air mass + wavelength-dependent extinction
    const elc = Math.max(el, -0.5);
    const am = 1 / (Math.sin(Math.max(el, 0) * Math.PI / 180) + 0.50572 * Math.pow(elc + 6.07995, -1.6364));
    const tr = Math.exp(-0.028 * (am - 1)), tg = Math.exp(-0.075 * (am - 1)), tb = Math.exp(-0.2 * (am - 1));
    const mx = Math.max(tr, tg, tb);
    env.sunColor.setRGB(tr / mx, tg / mx, Math.max(tb / mx, 0.02)).multiply(this.tmpC.setRGB(1, 0.96, 0.9));
    const sunUp = smooth(-1.2, 3, el);
    const clearSun = 2.7 * Math.pow(lum(tr, tg, tb), 0.6) * sunUp;
    const cover = c.cover, dark = c.dark;
    let cloudBlock = 1 - Math.pow(cover, 1.6) * (0.75 + 0.25 * dark);
    cloudBlock *= 1 - 0.8 * c.stratus * cover;
    const fogBlock = THREE.MathUtils.clamp((Math.log10(c.visibility) - 2) / 1.4, 0.12, 1);
    env.sunIntensity = clearSun * Math.max(0, cloudBlock) * fogBlock;

    // ---- night (twilight-smooth, earlier under heavy cloud)
    env.night = 1 - smooth(-9, 2 + 5 * cover * dark, el);

    // ---- moon
    const moonUp = smooth(-1, 8, this.moonPos.elevation);
    env.moonIntensity = 0.42 * this.moonPos.illumination * moonUp * (1 - 0.85 * cover) * env.night;

    // ---- ambient (hemisphere)
    const sinEl = Math.max(0, Math.sin(el * Math.PI / 180));
    // clear-sky skylight
    this.amb.copy(this.zen).multiplyScalar(0.55).add(this.tmpC.copy(this.hor).multiplyScalar(0.45));
    const clearLum = lum(this.amb.r, this.amb.g, this.amb.b);
    // overcast: diffuse light transmitted by the deck (grey, slightly cool)
    const daylight = clearLum + 0.22 * clearSun * sinEl;
    const ovcLum = daylight * (0.75 - 0.55 * dark) * fogBlock ** 0.3;
    this.ovc.setRGB(0.93, 0.97, 1.0).multiplyScalar(ovcLum);
    this.amb.lerp(this.ovc, Math.pow(cover, 1.3));
    // twilight fill (multiple scattering the single-scatter model misses; blue hour)
    const tw = smooth(-11, -3, el) * (1 - smooth(-1, 5, el)) * (1 - 0.8 * cover);
    this.twilight.setRGB(0.010 * tw, 0.022 * tw, 0.06 * tw);
    this.amb.add(this.tmpC.copy(this.twilight).multiplyScalar(0.8));
    // night: airglow/starlight floor + moonlight + city glow (much brighter under cloud / fog)
    const haze = smooth(0.002, 0.008, this.fogDensityFor(c));
    // Pittsburgh's sodium / LED sky glow: a little orange even on a clear night
    const glow = (NIGHT_GLOW + 0.03 * cover + 0.03 * haze) * env.night;
    // (floor is brighter than nature so the campus stays readable on a moonless night)
    this.amb.r += NIGHT_FLOOR[0] * env.night + env.moonIntensity * 0.07 + this.cityGlow.r * glow;
    this.amb.g += NIGHT_FLOOR[1] * env.night + env.moonIntensity * 0.085 + this.cityGlow.g * glow;
    this.amb.b += NIGHT_FLOOR[2] * env.night + env.moonIntensity * 0.11 + this.cityGlow.b * glow;
    const ambLum = lum(this.amb.r, this.amb.g, this.amb.b);
    const ambMax = Math.max(this.amb.r, this.amb.g, this.amb.b, 1e-6);
    env.skyColor.setRGB(this.amb.r / ambMax, this.amb.g / ambMax, this.amb.b / ambMax);
    env.ambientIntensity = AMB_K * ambLum;

    // ---- surfaces: wetness & snow
    const rain = c.rain, snow = c.snow;
    const sunDry = env.sunIntensity / 2.7;
    if (rain > 0.02 || (snow > 0.02 && temp > 0.5)) {
      const cap = Math.min(1, 0.55 + 0.45 * Math.max(rain, snow * 0.6));
      if (env.wetness < cap) env.wetness = Math.min(cap, env.wetness + surfDt * (rain + 0.3 * snow) / 150);
    } else {
      const dryRate = (1 + 2 * sunDry + 0.12 * env.wind.length()) / (35 * 60);
      env.wetness = Math.max(0, env.wetness - surfDt * dryRate);
    }
    if (snow > 0.02 && temp <= 1) env.snowCover = Math.min(1, env.snowCover + surfDt * snow / (12 * 60));
    if (temp > 0.5 && env.snowCover > 0) {
      const melt = (temp * 0.00018 + rain * 0.0015 + sunDry * 0.0004);
      env.snowCover = Math.max(0, env.snowCover - surfDt * melt);
      env.wetness = Math.max(env.wetness, Math.min(1, env.snowCover * 2));
    }

    // ---- ground bounce (hemisphere ground colour)
    this.tmpC.copy(this.groundAlbedo).lerp(this.ovc.setRGB(0.75, 0.78, 0.82), env.snowCover)
      .multiplyScalar((1 - 0.35 * env.wetness * (1 - env.snowCover)) * (0.65 + 0.35 * sunDry));
    env.groundColor.copy(this.tmpC);
    if (env.night > 0) env.groundColor.lerp(this.ovc.setRGB(0.09, 0.075, 0.06).add(this.tmpC.copy(this.cityGlow).multiplyScalar(glow * 4)), env.night * 0.7);

    // ---- fog
    env.fogDensity = this.fogDensityFor(c);
    // colour: clear-sky horizon → overcast grey → night glow
    env.fogColor.copy(this.hor).lerp(this.horView, 0.65).multiplyScalar(0.92).add(this.twilight);
    const fogLum = daylight * (0.75 - 0.55 * dark) * (1 + 0.35 * haze);
    this.ovc.setRGB(0.9, 0.93, 0.96).multiplyScalar(fogLum * (1.05 - 0.3 * (rain + snow * 0.2)) + snow * 0.08 * daylight);
    env.fogColor.lerp(this.ovc, Math.max(Math.pow(cover, 1.5), haze));
    // night: matches the sky's horizon light-pollution band (uCityGlow) so the seam disappears
    const fg = 0.016 + glow * (0.5 + 1.5 * haze);
    env.fogColor.r += (0.004 + this.cityGlow.r * fg) * env.night;
    env.fogColor.g += (0.006 + this.cityGlow.g * fg) * env.night;
    env.fogColor.b += (0.011 + this.cityGlow.b * fg) * env.night;

    // ---- exposure: a gentle eye adaptation toward dim scenes
    const sceneLum = env.ambientIntensity * 0.5 + env.sunIntensity * Math.max(0.15, sinEl) * 0.5;
    env.exposure = THREE.MathUtils.clamp(0.9 * Math.pow(1.6 / Math.max(sceneLum, 0.02), EXPOSURE_ADAPT) * (1 + NIGHT_EYE * env.night), 0.82, EXPOSURE_MAX);
  }

  private fogDensityFor(c: WeatherParams): number {
    const haze = 0.0007 + 0.0005 * c.cover + 0.0011 * c.rain + 0.0016 * c.snow;
    return Math.min(0.016, Math.max(haze, 2.2 / c.visibility));
  }

  private updateSky(c: WeatherParams, dt: number, cam: THREE.Vector3) {
    const u = this.sky.uniforms;
    this.sky.mesh.position.copy(cam);
    this.skyClock += dt;
    u.uTime.value = this.skyClock;
    u.uSunDir.value.copy(env.sunDir);
    u.uMoonDir.value.copy(env.moonDir);
    u.uSunColor.value.copy(env.sunColor);
    const el = env.sunElevation;
    u.uSunDisc.value = 60 * (1 - 0.97 * Math.pow(c.cover, 3) * c.stratus);

    // cloud layer geometry: fair-weather cumulus high, stratus low, storms tall
    this.cloudBase = THREE.MathUtils.lerp(1700, 650, c.stratus) - 150 * c.dark;
    const thick = THREE.MathUtils.lerp(1300, 650, c.stratus) + 1600 * c.dark * (1 - c.stratus);
    u.uCloudA.value.set(c.cover, c.stratus, c.dark, c.cirrus * (1 - c.cover));
    u.uCloudB.value.set(this.cloudBase, thick, 1 / CLOUD_TILE, (this.pixelAngle()));
    // clouds drift with the wind aloft (≈2.5× surface wind); wrap to keep float precision
    const off = u.uCloudOffset.value;
    const aloft = 2.5 + 0.5 * Math.min(env.wind.length(), 6) / 6;
    off.x += env.wind.x * aloft * dt;
    off.y -= env.wind.y * aloft * dt;
    const wrap = CLOUD_TILE * 10;
    off.x = ((off.x % wrap) + wrap) % wrap;
    off.y = ((off.y % wrap) + wrap) % wrap;
    envUniforms.uCloudOffset.value.copy(off);

    // light on the clouds: sun (still lights the deck a few degrees after sunset), else moon
    const useSun = el > -4;
    if (useSun) {
      u.uCloudLightDir.value.copy(env.sunDir);
      const elc = Math.max(el, -0.5);
      const am = 1 / (Math.sin(Math.max(el, 0) * Math.PI / 180) + 0.50572 * Math.pow(elc + 6.07995, -1.6364));
      const strength = 4.6 * smooth(-4, 1.5, el) * Math.pow(Math.exp(-0.075 * (am - 1)), 0.85);
      u.uCloudSun.value.copy(env.sunColor).multiplyScalar(strength);
    } else {
      u.uCloudLightDir.value.copy(env.moonDir);
      u.uCloudSun.value.copy(env.moonColor).multiplyScalar(0.35 * env.moonIllumination * smooth(-2, 8, this.moonPos.elevation));
    }
    // ambient on the cloud tops / bases (sky units)
    const ambSky = this.tmpC.copy(env.skyColor).multiplyScalar(env.ambientIntensity / AMB_K);
    u.uCloudAmb.value.copy(ambSky).multiplyScalar(1.1 * (1 - 0.75 * env.night));
    const low = u.uCloudAmbLow.value.copy(ambSky).multiplyScalar(0.32 * (1 - 0.75 * env.night))
      .add(this.particleLight.copy(env.groundColor).multiplyScalar(0.25 * env.sunIntensity * Math.max(0, env.sunDir.y)));
    low.lerp(this.particleLight.copy(ambSky).multiplyScalar((1.0 - 0.45 * c.dark) * (1 - 0.6 * env.night)), Math.pow(c.cover, 2));
    const glow = (0.01 + 0.04 * c.cover) * env.night;
    low.r += this.cityGlow.r * glow; low.g += this.cityGlow.g * glow; low.b += this.cityGlow.b * glow;

    // night sky
    const moonUp = smooth(-2, 10, this.moonPos.elevation) * env.moonIllumination;
    u.uNightSky.value.setRGB(0.0012 + 0.006 * moonUp, 0.0018 + 0.009 * moonUp, 0.0038 + 0.017 * moonUp).multiplyScalar(env.night);
    u.uCityGlow.value.copy(this.cityGlow).multiplyScalar(0.028 * env.night);
    u.uTwilight.value.copy(this.twilight);
    u.uNight.value = env.night;
    u.uStarVis.value = (1 - smooth(-14, -5, el)) * (1 - 0.7 * smooth(0.002, 0.006, env.fogDensity));
    u.uMoonBright.value = 2.2;
    u.uMoonIllum.value = env.moonIllumination;
    u.uFogColor.value.copy(env.fogColor);
    u.uHaze.value = smooth(0.0022, 0.009, env.fogDensity);
    u.uHorizonHaze.value = 0.1 + 0.25 * c.cover;
    u.uLightning.value = env.lightning;
    u.uLightningDir.value.copy(env.lightningDir);
    starMatrix(this.simMs, this.lat, this.lon, u.uStarMat.value);

    // cloud shadows for materials (broken cloud only)
    const thr = ((1 - c.cover) - 0.42 * c.stratus) / (1 - 0.42 * c.stratus);
    const strength = 0.85 * smooth(0.05, 0.25, c.cover) * (1 - smooth(0.8, 0.98, c.cover)) * (1 - c.stratus);
    envUniforms.uCloudParams.value.set(1 / CLOUD_TILE, thr, strength, this.cloudBase);
  }

  private pixelAngle(): number {
    return (this.camera.fov * Math.PI / 180) / Math.max(240, innerHeight);
  }
}
