/**
 * Sky dome: physically based single-scattering sky (per vertex) + per-pixel sun disc, moon
 * with true phase lighting, rotating star field, high cirrus and a ray-marched-lite cloud
 * layer (cumulus ↔ stratus) lit by the sun/moon with silver linings and dark undersides.
 * The dome renders at the far plane, ignores scene fog and does its own horizon haze that
 * converges on env.fogColor so geometry fogs seamlessly into the sky.
 *
 * Cost tiers: the cloud march length and the number of light taps toward the sun / moon are
 * compile-time (#define CM_SKY_STEPS / CM_SKY_LIGHT_TAPS), set per quality preset from the
 * window 'cmusim:quality' event (low 8/1, medium 12/2, high and ultra 20/3) or setSkySteps().
 */
import * as THREE from 'three';
import { defaultQuality } from '../render/quality';
import { SCATTER_GLSL, MIE_G } from './scatter';

export const SKY_SCALE = 30;
/** world size of one tile of the cloud-noise texture (metres) */
export const CLOUD_TILE = 6000;

const vertex = /* glsl */ `
${SCATTER_GLSL}
uniform vec3 uSunDir;
varying vec3 vDir;
varying vec3 vRlh;
varying vec3 vMie;
varying vec3 vTrans;
void main() {
  vDir = position;
  vec3 d = normalize(vec3(position.x, max(position.y, 0.0) + 0.002, position.z));
  scatterIntegrals(d, uSunDir, vRlh, vMie, vTrans);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  gl_Position.z = gl_Position.w * 0.99999; // pin to the far plane
}`;

const fragment = /* glsl */ `
#define PI 3.14159265
#ifndef CM_SKY_STEPS
  #define CM_SKY_STEPS 20
#endif
#ifndef CM_SKY_LIGHT_TAPS
  #define CM_SKY_LIGHT_TAPS 3
#endif
// jitter (fraction of a step) grows as steps get longer, so short marches dither instead of banding
#if CM_SKY_STEPS >= 20
  #define CM_SKY_JIT 0.5
#elif CM_SKY_STEPS >= 12
  #define CM_SKY_JIT 0.8
#else
  #define CM_SKY_JIT 1.0
#endif
varying vec3 vDir;
varying vec3 vRlh;
varying vec3 vMie;
varying vec3 vTrans;

uniform vec3 uSunDir;
uniform vec3 uMoonDir;
uniform vec3 uSunColor;     // normalised sun colour (env.sunColor)
uniform float uSkyScale;
uniform float uSunDisc;     // sun disc brightness
uniform sampler2D uNoise;
uniform vec2 uCloudOffset;
uniform vec4 uCloudA;       // x cover, y stratus, z dark, w cirrus
uniform vec4 uCloudB;       // x base (m), y thickness (m), z 1/tile, w pixel angle (rad)
uniform vec3 uCloudSun;     // direct light radiance on clouds
uniform vec3 uCloudLightDir;
uniform vec3 uCloudAmb;     // skylight on cloud tops
uniform vec3 uCloudAmbLow;  // light on cloud bases (ground bounce / city glow)
uniform vec3 uFogColor;
uniform float uHaze;        // 0 clear .. 1 dense fog
uniform float uHorizonHaze; // aerial-perspective strength at the horizon
uniform float uNight;
uniform float uStarVis;   // 0..1 star visibility (from sun elevation)
uniform mat3 uStarMat;
uniform float uTime;
uniform vec3 uNightSky;     // zenith radiance at night (moon-lit sky included)
uniform vec3 uTwilight;     // multiple-scattering fill during civil/nautical twilight
uniform vec3 uCityGlow;     // light-pollution radiance at the horizon
uniform float uMoonBright;
uniform float uMoonIllum;
uniform float uLightning;
uniform vec3 uLightningDir;

float hash13(vec3 p3) {
  p3 = fract(p3 * 0.1031);
  p3 += dot(p3, p3.zyx + 31.32);
  return fract((p3.x + p3.y) * p3.z);
}
vec3 hash33(vec3 p3) {
  p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yxz + 33.33);
  return fract((p3.xxy + p3.yxx) * p3.zyx);
}
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
float hg(float mu, float g) { float gg = g * g; return (1.0 - gg) / (4.0 * PI * pow(1.0 + gg - 2.0 * g * mu, 1.5)); }

// Cloud column at xz: x = base, y = top (0..1 of the layer), z = texture variation.
// The layer is a heightfield of columns: flat-bottomed puffy cumulus or a ragged stratus slab.
vec3 cloudColumn(vec2 xz, float lod) {
  vec2 uv = (xz - uCloudOffset) * uCloudB.z;
  vec4 n = textureLod(uNoise, uv, lod);
  vec4 d = textureLod(uNoise, uv * 5.0 + vec2(0.31, 0.77), lod + 0.3);
  float cover = uCloudA.x, strat = uCloudA.y;
  float shape = mix(n.r, 0.42 + 0.58 * n.r, strat);
  float e = shape - (1.0 - cover);
  // billows and fine detail erode the silhouettes
  e += (n.b - 0.5) * mix(0.16, 0.05, strat) + (d.a - 0.55) * mix(0.05, 0.03, strat);
  float top = clamp(e * mix(3.0, 2.4, strat), 0.0, 1.0);
  top = mix(top, clamp(0.45 + e * 0.8 + (d.g - 0.5) * 0.3, 0.0, 1.0), strat * smoothstep(0.0, 0.08, e));
  float base = strat * (0.04 + 0.22 * d.g * d.g);
  return vec3(base, top, n.g * 0.6 + d.g * 0.4);
}
// signed "inside" distance at height h (positive inside the cloud), in layer units
float cloudInside(vec3 c, float h) { return min(c.y - h, h - c.x); }
// same, plus height-varying billows so column sides don't read as extruded curtains
float cloudS(vec2 xz, float h, float lod) {
  float s = cloudInside(cloudColumn(xz, lod), h);
  vec2 uv = (xz - uCloudOffset) * uCloudB.z * 3.0 + h * vec2(0.19, 0.11);
  float b = textureLod(uNoise, uv, lod + 0.5).b;
  return s + (b - 0.5) * mix(0.07, 0.03, uCloudA.y);
}

// returns premultiplied cloud colour (rgb) and opacity (a); dist = distance to cloud base
vec4 cloudLayer(vec3 dir, float jitter, out float dist) {
  dist = 1e6;
  float cover = uCloudA.x;
  if (cover < 0.01 || dir.y < 0.0) return vec4(0.0);
  float base = uCloudB.x, thick = uCloudB.y;
  float dy = max(dir.y, 0.012);
  float t0 = base / dy;
  // near the zenith the slab is short: cap the march by its vertical extent, not a long horizontal one
  float len = min(thick / dy, thick * 2.0);
  dist = t0;
  const int STEPS = CM_SKY_STEPS;
  // step length scales with the step count, so the extinction integral (and the mean colour) holds
  float dt = len / float(STEPS);
  // texture LOD from the pixel footprint on the layer (grazing angles stretch it)
  float lod = log2(max(1.0, t0 * uCloudB.w / dy * uCloudB.z * 256.0));

  // 1) march the heightfield with a soft occupancy; the transmittance-weighted mean depth is
  //    the "surface" we shade (continuous, so no slicing contours or hit/miss stripes)
  float dark = uCloudA.z;
  float kExt = mix(0.010, 0.022, dark);
  float T = 1.0, tAcc = 0.0, wAcc = 0.0;
  for (int i = 0; i < STEPS; i++) {
    float t = t0 + (float(i) + 0.5 + (jitter - 0.5) * CM_SKY_JIT) * dt;
    float h = (dir.y * t - base) / thick;
    float occ = smoothstep(-0.05, 0.12, cloudS(dir.xz * t, h, lod));
    float a = 1.0 - exp(-occ * kExt * dt);
    tAcc += T * a * t;
    wAcc += T * a;
    T *= 1.0 - a;
    if (T < 0.02) break;
  }
  if (wAcc < 0.004) return vec4(0.0);
  float tHit = tAcc / wAcc;
  float hHit = clamp((dir.y * tHit - base) / thick, 0.0, 1.0);
  vec3 col0 = cloudColumn(dir.xz * tHit, lod);
  dist = tHit;

  // 2) opacity: what the march accumulated, firmed up by the full path through the column
  float colT = max(col0.y - col0.x, 0.0) * thick;
  float pathT = min(colT / max(dy, 0.2), 3000.0);
  float alpha = clamp((1.0 - T) * (1.0 + 0.6 * (1.0 - exp(-pathT * 0.004))), 0.0, 1.0);
  float thickAcc = pathT * 0.004;

  // 3) lighting at the entry point: light marched through the columns toward the sun/moon
  vec3 L = uCloudLightDir;
  float od = dark * 3.0 * (1.0 - hHit);
  // uCloudSun is exactly 0 once both the sun and the moon are below the horizon: no light to march
  if (max(uCloudSun.r, max(uCloudSun.g, uCloudSun.b)) > 0.0) {
    vec3 p = dir * tHit;
    // march along L itself (horizontal and vertical steps in proportion)
    vec3 Ls = L.y >= 0.0 ? L : vec3(L.x, -L.y * 0.5, L.z);
    Ls = normalize(vec3(Ls.x, max(Ls.y, 0.12), Ls.z));
    float lstep = thick * 0.22;
    vec2 lxz = Ls.xz * lstep;
    float lh = Ls.y * lstep / thick * (L.y >= 0.0 ? 1.0 : -1.0);
    float l1 = max(cloudS(p.xz + lxz, hHit + lh, lod + 1.0), 0.0);
  #if CM_SKY_LIGHT_TAPS >= 3
    float l2 = max(cloudS(p.xz + lxz * 2.2, hHit + lh * 2.2, lod + 1.5), 0.0);
    float l3 = max(cloudInside(cloudColumn(p.xz + lxz * 4.0, lod + 2.0), hHit + lh * 4.0), 0.0);
    float lsum = l1 * 1.0 + l2 * 1.3 + l3 * 1.6;
  #elif CM_SKY_LIGHT_TAPS == 2
    // the far tap carries the weight of the dropped ones
    float l2 = max(cloudS(p.xz + lxz * 3.0, hHit + lh * 3.0, lod + 1.75), 0.0);
    float lsum = l1 * 1.0 + l2 * 2.9;
  #else
    // one near tap overestimates the path (farther taps sit higher, in thinner cloud): weight tuned on mean colour
    float lsum = l1 * 2.0;
  #endif
    od = lsum * mix(5.0, 12.0, dark) + od;
  }
  float beer = exp(-od) + 0.22 * (1.0 - 0.85 * dark) * exp(-od * 0.2);   // multiple-scattering tail keeps cores from going black
  float mu = dot(dir, L);
  float phase = mix(hg(mu, 0.5), hg(mu, -0.2), 0.4) * 4.0 * PI;
  // thin edges glow (silver lining) when looking toward the light
  float edge = 1.0 - alpha;
  float silver = hg(mu, 0.85) * 4.0 * PI * edge * 0.6;
  float powder = 1.0 - 0.55 * exp(-thickAcc * 4.0);
  vec3 S = uCloudSun * (beer * phase * powder + silver * exp(-od * 0.3));
  // ambient: bases see the ground (dark), tops/sides see the sky
  float up = clamp((hHit - col0.x) * 2.5 + 0.15, 0.0, 1.0);
  float vary = mix(1.0, 0.7 + 0.6 * col0.z, uCloudA.y);
  vec3 A = mix(uCloudAmbLow, uCloudAmb, up) * vary;
  return vec4((S + A) * alpha, alpha);
}

void main() {
  vec3 dir = normalize(vDir);
  float dyc = max(dir.y, 0.0);

  // ---- clear sky (single scattering, phase per pixel)
  float mu = dot(dir, uSunDir);
  float pR = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
  float g = ${MIE_G.toFixed(3)};
  float gg = g * g;
  float pM = 3.0 / (8.0 * PI) * ((1.0 - gg) * (mu * mu + 1.0)) / (pow(1.0 + gg - 2.0 * mu * g, 1.5) * (2.0 + gg));
  vec3 sky = (pR * vRlh + pM * vMie) * uSkyScale;

  // ---- night: airglow / moonlit blue + light pollution near the horizon
  sky += uNightSky * (0.55 + 0.45 * dyc) + uCityGlow * exp(-dyc * 7.0);
  vec2 sunH = normalize(uSunDir.xz + vec2(1e-5));
  float toSun = dot(normalize(dir.xz + vec2(1e-5)), sunH) * 0.5 + 0.5;
  sky += uTwilight * (0.55 + 0.45 * dyc) * (0.7 + 0.6 * toSun * (1.0 - dyc));

  // ---- stars (celestial frame, so they wheel around Polaris); skipped while uStarVis is 0
  vec3 sp = uStarMat * dir * 260.0;
  float pw = max(length(fwidth(sp)), 1e-3); // derivatives outside the branch
  float star = 0.0;
  vec3 starCol = vec3(0.0);
  if (uStarVis > 0.0) {
    vec3 sid = floor(sp);
    float sh = hash13(sid);
    vec3 sctr = 0.2 + 0.6 * hash33(sid);
    float sd = length(fract(sp) - sctr);
    float sb = step(0.968, sh) * pow(hash13(sid + 17.0), 8.0) * 4.0;
    star = sb * exp(-sd * sd / (pw * pw * 0.35)) * (0.75 + 0.25 * sin(uTime * (2.0 + sh * 6.0) + sh * 90.0));
    starCol = mix(vec3(0.75, 0.82, 1.0), vec3(1.0, 0.86, 0.7), hash13(sid + 3.0));
  }
  float starVis = uStarVis * smoothstep(0.02, 0.3, dir.y);

  // ---- moon disc with real phase (terminator from the sun direction)
  const float MOON_R = 0.0085;
  vec3 mr = normalize(cross(uMoonDir, vec3(0.0, 1.0, 0.0)) + vec3(1e-5));
  vec3 mup = cross(mr, uMoonDir);
  vec2 q = vec2(dot(dir, mr), dot(dir, mup)) / MOON_R;
  float mrad = length(q);
  float maa = max(fwidth(mrad), 1e-3);
  float mdisc = (1.0 - smoothstep(1.0 - maa, 1.0 + maa, mrad)) * step(0.0, dot(dir, uMoonDir));
  vec3 mn = q.x * mr + q.y * mup - sqrt(max(0.0, 1.0 - mrad * mrad)) * uMoonDir;
  float mlit = smoothstep(-0.04, 0.12, dot(mn, uSunDir));
  float maria = textureLod(uNoise, q * 0.18 + 0.5, 0.0).g;
  vec3 moon = vec3(1.0, 0.97, 0.92) * (0.62 + 0.5 * smoothstep(0.35, 0.75, maria)) * (mlit + 0.004) * uMoonBright;
  float mang = acos(clamp(dot(dir, uMoonDir), -1.0, 1.0));
  vec3 moonGlow = vec3(0.55, 0.62, 0.8) * uMoonBright * uMoonIllum * 0.006 * exp(-mang * 9.0);

  // ---- sun disc (with limb darkening), attenuated by the view-ray transmittance
  float sang = acos(clamp(mu, -1.0, 1.0));
  const float SUN_R = 0.0068;
  float sdisc = 1.0 - smoothstep(SUN_R * 0.85, SUN_R * 1.08, sang);
  float limb = 0.6 + 0.4 * sqrt(max(0.0, 1.0 - (sang / SUN_R) * (sang / SUN_R)));
  vec3 sun = uSunColor * vTrans * sdisc * limb * uSunDisc;

  vec3 col = sky + starCol * star * starVis + moonGlow;
  col = mix(col, moon, mdisc * smoothstep(-0.01, 0.01, dir.y)) + sun;

  // ---- high cirrus (thin, wind-streaked, ~9 km)
  if (uCloudA.w > 0.001 && dir.y > 0.0) {
    float ct = 9000.0 / max(dir.y, 0.02);
    vec2 cp = (dir.xz * ct - uCloudOffset * 2.0) / 52000.0;
    vec2 cuv = vec2(cp.x + cp.y * 0.35, cp.y * 3.0 - cp.x * 0.2);
    float clod = log2(max(1.0, ct * uCloudB.w / max(dir.y, 0.02) / 52000.0 * 256.0));
    float cn = textureLod(uNoise, cuv, clod).g * 0.7 + textureLod(uNoise, cuv * 4.0 + 0.3, clod + 1.0).g * 0.3;
    float cirr = smoothstep(0.52, 0.85, cn) * uCloudA.w * smoothstep(0.0, 0.12, dir.y);
    vec3 ccol = uCloudSun * (0.35 + 1.6 * hg(dot(dir, uCloudLightDir), 0.7) * 4.0 * PI * 0.15) * 0.6 + uCloudAmb * 0.9;
    col = mix(col, ccol, cirr * 0.55);
  }

  // ---- main cloud layer
  float cdist;
  vec4 cl = cloudLayer(dir, hash13(vec3(gl_FragCoord.xy, 7.0)), cdist);
  // aerial perspective on distant clouds: fade toward the horizon sky colour
  float cfade = exp(-cdist / mix(26000.0, 9000.0, uCloudA.y));
  vec3 hazeCol = mix(sky, uFogColor, 0.6 + 0.4 * uCloudA.x);
  vec3 clc = mix(hazeCol * cl.a, cl.rgb, cfade);
  col = col * (1.0 - cl.a) + clc;
  // lightning lights the cloud deck from inside
  float lmu = max(dot(dir, uLightningDir), 0.0);
  col += uLightning * vec3(0.72, 0.76, 1.0) * (0.06 + 0.45 * pow(lmu, 10.0) + 1.4 * pow(lmu, 80.0)) * (0.15 + cl.a);

  // ---- horizon haze / fog, converging on the scene fog colour
  float band = 1.0 - smoothstep(0.0, uHorizonHaze, dir.y);
  float hz = band * band * band;
  hz = mix(hz, 1.0 - 0.5 * smoothstep(0.0, 1.0, dir.y) * (1.0 - uHaze * 0.6), uHaze);
  hz = max(hz, 1.0 - smoothstep(-0.03, 0.005, dir.y)); // below horizon = fogged ground
  col = mix(col, uFogColor, clamp(hz, 0.0, 1.0));
  // far below the horizon (beyond the modelled terrain): hazy distant land, darker than the sky
  col = mix(col, uFogColor * vec3(0.34, 0.4, 0.34), (1.0 - smoothstep(-0.09, -0.004, dir.y)) * (1.0 - uHaze * 0.85));

  gl_FragColor = vec4(max(col, 0.0), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export type SkyQuality = 'low' | 'medium' | 'high' | 'ultra';
/** cloud-march steps / light taps per quality preset */
export const SKY_TIERS: Record<SkyQuality, { steps: number; taps: number }> = {
  low: { steps: 8, taps: 1 },
  medium: { steps: 12, taps: 2 },
  high: { steps: 20, taps: 3 },
  ultra: { steps: 20, taps: 3 },
};
const skyTier = (q: string) => SKY_TIERS[q as SkyQuality] ?? SKY_TIERS.high;

let skySteps = 20, skyTaps = 3;
/** dome tessellation: per-vertex scattering is smooth enough at half the segments on low */
let skyLowRes = false;
try {
  const q = defaultQuality(new URLSearchParams(location.search));
  ({ steps: skySteps, taps: skyTaps } = skyTier(q));
  skyLowRes = q === 'low';
} catch { /* no DOM */ }
const domes = new Set<THREE.ShaderMaterial>();
const domeMeshes = new Set<THREE.Mesh>();
const domeGeometry = (low: boolean) => (low ? new THREE.SphereGeometry(1, 64, 48) : new THREE.SphereGeometry(1, 128, 96));
function setSkyLowRes(low: boolean) {
  if (low === skyLowRes) return;
  skyLowRes = low;
  for (const m of domeMeshes) { m.geometry.dispose(); m.geometry = domeGeometry(low); }
}

/** Set the cloud march (steps 1..32, light taps 1..3) on every sky dome; recompiles the sky once. */
export function setSkySteps(steps: number, taps: number) {
  const s = Math.round(THREE.MathUtils.clamp(steps, 1, 32)), t = Math.round(THREE.MathUtils.clamp(taps, 1, 3));
  if (s === skySteps && t === skyTaps) return { steps: s, taps: t };
  skySteps = s; skyTaps = t;
  for (const m of domes) {
    m.defines.CM_SKY_STEPS = s;
    m.defines.CM_SKY_LIGHT_TAPS = t;
    m.needsUpdate = true;
  }
  return { steps: s, taps: t };
}

if (typeof window !== 'undefined') {
  window.addEventListener('cmusim:quality', (e: Event) => {
    const q = (e as CustomEvent<{ quality?: string }>).detail?.quality ?? (e as unknown as { quality?: string }).quality;
    if (q) { const t = skyTier(q); setSkySteps(t.steps, t.taps); setSkyLowRes(q === 'low'); }
  });
}

export class SkyDome {
  readonly mesh: THREE.Mesh<THREE.SphereGeometry, THREE.ShaderMaterial>;
  readonly uniforms: {
    uSunDir: { value: THREE.Vector3 }; uMoonDir: { value: THREE.Vector3 }; uSunColor: { value: THREE.Color };
    uSkyScale: { value: number }; uSunDisc: { value: number }; uNoise: { value: THREE.Texture };
    uCloudOffset: { value: THREE.Vector2 }; uCloudA: { value: THREE.Vector4 }; uCloudB: { value: THREE.Vector4 };
    uCloudSun: { value: THREE.Color }; uCloudLightDir: { value: THREE.Vector3 }; uCloudAmb: { value: THREE.Color };
    uCloudAmbLow: { value: THREE.Color }; uFogColor: { value: THREE.Color }; uHaze: { value: number };
    uHorizonHaze: { value: number }; uNight: { value: number }; uStarVis: { value: number }; uStarMat: { value: THREE.Matrix3 };
    uTime: { value: number }; uNightSky: { value: THREE.Color }; uTwilight: { value: THREE.Color }; uCityGlow: { value: THREE.Color };
    uMoonBright: { value: number }; uMoonIllum: { value: number }; uLightning: { value: number };
    uLightningDir: { value: THREE.Vector3 };
  };

  constructor(noise: THREE.Texture) {
    this.uniforms = {
      uSunDir: { value: new THREE.Vector3(0, 1, 0) },
      uMoonDir: { value: new THREE.Vector3(0, -1, 0) },
      uSunColor: { value: new THREE.Color(1, 1, 1) },
      uSkyScale: { value: SKY_SCALE },
      uSunDisc: { value: 1 },
      uNoise: { value: noise },
      uCloudOffset: { value: new THREE.Vector2() },
      uCloudA: { value: new THREE.Vector4(0.3, 0, 0, 0.3) },
      uCloudB: { value: new THREE.Vector4(1500, 1200, 1 / CLOUD_TILE, 0.002) },
      uCloudSun: { value: new THREE.Color(1, 1, 1) },
      uCloudLightDir: { value: new THREE.Vector3(0, 1, 0) },
      uCloudAmb: { value: new THREE.Color(0.3, 0.4, 0.5) },
      uCloudAmbLow: { value: new THREE.Color(0.2, 0.2, 0.2) },
      uFogColor: { value: new THREE.Color(0.7, 0.8, 0.9) },
      uHaze: { value: 0 },
      uHorizonHaze: { value: 0.5 },
      uNight: { value: 0 },
      uStarVis: { value: 0 },
      uStarMat: { value: new THREE.Matrix3() },
      uTime: { value: 0 },
      uNightSky: { value: new THREE.Color(0, 0, 0) },
      uTwilight: { value: new THREE.Color(0, 0, 0) },
      uCityGlow: { value: new THREE.Color(0, 0, 0) },
      uMoonBright: { value: 1 },
      uMoonIllum: { value: 1 },
      uLightning: { value: 0 },
      uLightningDir: { value: new THREE.Vector3(0, 0.3, -1).normalize() },
    };
    const mat = new THREE.ShaderMaterial({
      name: 'SkyDome',
      vertexShader: vertex,
      fragmentShader: fragment,
      uniforms: this.uniforms,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      defines: { CM_SKY_STEPS: skySteps, CM_SKY_LIGHT_TAPS: skyTaps },
    });
    domes.add(mat);
    // dense enough that per-vertex scattering interpolates smoothly (phase is per pixel)
    this.mesh = new THREE.Mesh(domeGeometry(skyLowRes), mat);
    domeMeshes.add(this.mesh);
    this.mesh.name = 'SkyDome';
    this.mesh.scale.setScalar(1000);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1e6; // last opaque: early-z skips sky pixels hidden by the city
    this.mesh.matrixAutoUpdate = true;
  }
}
