/**
 * Sky dome: physically based single-scattering sky (per vertex) + per-pixel sun disc, moon
 * with true phase lighting, rotating star field, high cirrus and a ray-marched-lite cloud
 * layer (cumulus ↔ stratus) lit by the sun/moon with silver linings and dark undersides.
 * The dome renders at the far plane, ignores scene fog and does its own horizon haze that
 * converges on env.fogColor so geometry fogs seamlessly into the sky.
 *
 * Cloud cost tiers (QualitySettings.skyClouds, src/render/quality.ts):
 * - 'live' (ultra): the cloud layer is ray-marched per sky pixel. March length and light taps are
 *   compile-time (#define CM_SKY_STEPS / CM_SKY_LIGHT_TAPS, SKY_TIERS or setSkySteps()).
 * - 'baked' (low, medium, high): the same march (always 40 steps / 3 light taps: finer steps than live, so the
 *   jitter's grain, which a texel magnifies, stays below the live dome's) runs into a half-float
 *   panorama of the upper hemisphere (CloudBake; SKY_TIERS[q].pano: 2048 × 512, at high 3072 × 768, about
 *   1.5 screen pixels a texel at 1080p, finer than the cloud noise it holds), a band of rows per frame, so a full
 *   refresh takes SKY_TIERS[q].frames frames; it only runs while the clouds' inputs change
 *   (weather, light, the noise texture) and after SKY_TIERS[q].drift metres of wind or .age seconds. The dome samples the
 *   two newest panoramas, cross-fading between them and shifting each by the wind drift since it
 *   was baked (exact for the layer's base plane), so clouds keep moving smoothly between bakes.
 *   Sun, moon, stars, cirrus, haze, sunset colours and lightning stay per pixel.
 * - 'cinema' (the video-only tier): the live dome patched by src/atmosphere/cinemaClouds.ts (setSkyCinema, from the
 *   cinema chunk): volumetric clouds and soft cirrus. Until the patch arrives it renders as 'live'.
 * The dome program has two variants, baked (low / medium / high share it) and live, so neither weather nor
 * flying compiles anything. The bake program compiles in the loader's warm-up frame at every preset.
 */
import { dryFrame } from '../render/compileGate';
import * as THREE from 'three';
import { defaultQuality, QUALITY, type QualitySettings } from '../render/quality';
import { SCATTER_GLSL, MIE_G } from './scatter';

export const SKY_SCALE = 30;
/** world size of one tile of the cloud-noise texture (metres) */
export const CLOUD_TILE = 6000;

/** elevation warp v = (el / 90°)^BAKE_EXP: more rows near the horizon, where clouds are compressed */
const BAKE_EXP = 0.7;

/** per-vertex scattering integrals; the dome is pinned to the far plane */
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
  gl_Position.z = gl_Position.w * 0.99999;
}`;

/**
 * Shared by the dome and the bake: constants, hashes, the cloud-layer uniforms.
 * (Shader comments live in TS comments like this one, not in the GLSL strings, which ship verbatim in the main chunk.)
 * uCloudA: x cover, y stratus, z dark, w cirrus. uCloudB: x base (m), y thickness (m), z 1/tile, w pixel angle (rad).
 * uCloudSun: direct light radiance on clouds. uCloudAmb: skylight on cloud tops. uCloudAmbLow: light on cloud
 * bases (ground bounce / city glow).
 */
const COMMON_GLSL = /* glsl */ `
#define PI 3.14159265
#define BAKE_EXP ${BAKE_EXP.toFixed(3)}
uniform sampler2D uNoise;
uniform vec2 uCloudOffset;
uniform vec4 uCloudA;
uniform vec4 uCloudB;
uniform vec3 uCloudSun;
uniform vec3 uCloudLightDir;
uniform vec3 uCloudAmb;
uniform vec3 uCloudAmbLow;

float hash13(vec3 p3) {
  p3 = fract(p3 * 0.1031);
  p3 += dot(p3, p3.zyx + 31.32);
  return fract((p3.x + p3.y) * p3.z);
}
float hg(float mu, float g) { float gg = g * g; return (1.0 - gg) / (4.0 * PI * pow(1.0 + gg - 2.0 * g * mu, 1.5)); }
`;

/**
 * The cloud march (needs CM_PIX_ANGLE: the angular size of one output pixel / texel).
 * - Jitter (a fraction of a step) grows as steps get longer, so short marches dither instead of banding.
 * - cloudColumn(xz): x = base, y = top (0..1 of the layer), z = texture variation. The layer is a heightfield of
 *   columns: flat-bottomed puffy cumulus or a ragged stratus slab; billows and fine detail erode the silhouettes.
 *   cloudInside(): signed "inside" distance at height h (positive inside), in layer units; cloudS() adds
 *   height-varying billows so column sides don't read as extruded curtains.
 * - cloudLayer(): premultiplied colour (rgb) and opacity (a); dist = distance to the cloud base. Near the zenith
 *   the march is capped by the slab's vertical extent; the step length scales with the step count, so the
 *   extinction integral (and the mean colour) holds; the noise LOD follows the pixel footprint on the layer.
 *   1) march the heightfield with a soft occupancy: the transmittance-weighted mean depth is the "surface" we
 *      shade (continuous, so no slicing contours or hit/miss stripes);
 *   2) opacity: what the march accumulated, firmed up by the full path through the column;
 *   3) lighting at that point: light marched along L through the columns toward the sun / moon (skipped when
 *      uCloudSun is exactly 0, i.e. both are down). With 2 taps the far tap carries the weight of the dropped
 *      one; 1 near tap overestimates the path (farther taps sit higher, in thinner cloud), weight tuned on mean
 *      colour. A multiple-scattering tail keeps cores from going black, thin edges glow (silver lining) toward
 *      the light, and the ambient term lets bases see the ground (dark) and tops / sides see the sky.
 */
const MARCH_GLSL = /* glsl */ `
#ifndef CM_SKY_STEPS
  #define CM_SKY_STEPS 20
#endif
#ifndef CM_SKY_LIGHT_TAPS
  #define CM_SKY_LIGHT_TAPS 3
#endif
#if CM_SKY_STEPS >= 20
  #define CM_SKY_JIT 0.5
#elif CM_SKY_STEPS >= 12
  #define CM_SKY_JIT 0.8
#else
  #define CM_SKY_JIT 1.0
#endif

vec3 cloudColumn(vec2 xz, float lod) {
  vec2 uv = (xz - uCloudOffset) * uCloudB.z;
  vec4 n = textureLod(uNoise, uv, lod);
  vec4 d = textureLod(uNoise, uv * 5.0 + vec2(0.31, 0.77), lod + 0.3);
  float cover = uCloudA.x, strat = uCloudA.y;
  float shape = mix(n.r, 0.42 + 0.58 * n.r, strat);
  float e = shape - (1.0 - cover);
  e += (n.b - 0.5) * mix(0.16, 0.05, strat) + (d.a - 0.55) * mix(0.05, 0.03, strat);
  float top = clamp(e * mix(3.0, 2.4, strat), 0.0, 1.0);
  top = mix(top, clamp(0.45 + e * 0.8 + (d.g - 0.5) * 0.3, 0.0, 1.0), strat * smoothstep(0.0, 0.08, e));
  float base = strat * (0.04 + 0.22 * d.g * d.g);
  return vec3(base, top, n.g * 0.6 + d.g * 0.4);
}
float cloudInside(vec3 c, float h) { return min(c.y - h, h - c.x); }
float cloudS(vec2 xz, float h, float lod) {
  float s = cloudInside(cloudColumn(xz, lod), h);
  vec2 uv = (xz - uCloudOffset) * uCloudB.z * 3.0 + h * vec2(0.19, 0.11);
  float b = textureLod(uNoise, uv, lod + 0.5).b;
  return s + (b - 0.5) * mix(0.07, 0.03, uCloudA.y);
}

vec4 cloudLayer(vec3 dir, float jitter, out float dist) {
  dist = 1e6;
  float cover = uCloudA.x;
  if (cover < 0.01 || dir.y < 0.0) return vec4(0.0);
  float base = uCloudB.x, thick = uCloudB.y;
  float dy = max(dir.y, 0.012);
  float t0 = base / dy;
  float len = min(thick / dy, thick * 2.0);
  dist = t0;
  const int STEPS = CM_SKY_STEPS;
  float dt = len / float(STEPS);
  float lod = log2(max(1.0, t0 * CM_PIX_ANGLE / dy * uCloudB.z * 256.0));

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

  float colT = max(col0.y - col0.x, 0.0) * thick;
  float pathT = min(colT / max(dy, 0.2), 3000.0);
  float alpha = clamp((1.0 - T) * (1.0 + 0.6 * (1.0 - exp(-pathT * 0.004))), 0.0, 1.0);
  float thickAcc = pathT * 0.004;

  vec3 L = uCloudLightDir;
  float od = dark * 3.0 * (1.0 - hHit);
  if (max(uCloudSun.r, max(uCloudSun.g, uCloudSun.b)) > 0.0) {
    vec3 p = dir * tHit;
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
    float l2 = max(cloudS(p.xz + lxz * 3.0, hHit + lh * 3.0, lod + 1.75), 0.0);
    float lsum = l1 * 1.0 + l2 * 2.9;
  #else
    float lsum = l1 * 2.0;
  #endif
    od = lsum * mix(5.0, 12.0, dark) + od;
  }
  float beer = exp(-od) + 0.22 * (1.0 - 0.85 * dark) * exp(-od * 0.2);
  float mu = dot(dir, L);
  float phase = mix(hg(mu, 0.5), hg(mu, -0.2), 0.4) * 4.0 * PI;
  float edge = 1.0 - alpha;
  float silver = hg(mu, 0.85) * 4.0 * PI * edge * 0.6;
  float powder = 1.0 - 0.55 * exp(-thickAcc * 4.0);
  vec3 S = uCloudSun * (beer * phase * powder + silver * exp(-od * 0.3));
  float up = clamp((hHit - col0.x) * 2.5 + 0.15, 0.0, 1.0);
  float vary = mix(1.0, 0.7 + 0.6 * col0.z, uCloudA.y);
  vec3 A = mix(uCloudAmbLow, uCloudAmb, up) * vary;
  return vec4((S + A) * alpha, alpha);
}
`;

/**
 * The panorama the bake writes and the dome reads. uBakeA = previous, uBakeB = newest, uBakeDrift = wind drift (m)
 * since A (xy) and B (zw) were baked, uBakeMix 0 = A .. 1 = B. bakeUv(): the panorama uv of the direction whose
 * cloud, at bake time, sat where dir's cloud is now (the base-plane point moves by the drift: exact at the base, a
 * small parallax error over the thickness). bakedClouds(): premultiplied colour, already faded by aerial
 * perspective, and opacity.
 */
const PANO_GLSL = /* glsl */ `
uniform sampler2D uBakeA;
uniform sampler2D uBakeB;
uniform vec4 uBakeDrift;
uniform float uBakeMix;
vec2 bakeUv(vec3 dir, vec2 drift) {
  float k = uCloudB.x / max(dir.y, 0.012);
  vec3 d = normalize(vec3(dir.x * k - drift.x, dir.y * k, dir.z * k - drift.y));
  float u = atan(d.x, -d.z) * (0.5 / PI) + 0.5;
  float v = pow(clamp(asin(clamp(d.y, 0.0, 1.0)) * (2.0 / PI), 0.0, 1.0), BAKE_EXP);
  return vec2(u, v);
}
vec4 bakedClouds(vec3 dir) {
  vec4 b = texture2D(uBakeB, bakeUv(dir, uBakeDrift.zw));
  if (uBakeMix < 0.999) b = mix(texture2D(uBakeA, bakeUv(dir, uBakeDrift.xy)), b, uBakeMix);
  return b;
}
`;

/**
 * The dome. Sky: single scattering with the phase per pixel; night airglow / moonlit blue + light pollution near
 * the horizon; twilight fill. Stars in the celestial frame (they wheel around Polaris; derivatives taken outside
 * the branch; skipped while uStarVis is 0). Moon disc with real phase (terminator from the sun direction). Sun disc
 * with limb darkening, attenuated by the view-ray transmittance. High cirrus (thin, wind-streaked, ~9 km). Main
 * cloud layer, live (CM_SKY_BAKED 0) or from the panorama, faded toward the horizon sky colour with
 * distance (baked: rgb is already faded by its exact distance, the haze share uses the layer's mean depth, and
 * the flash's ambient boost on the deck is added here because the panorama is baked between flashes). Lightning
 * lights the deck from inside. Horizon haze / fog converges on the scene fog colour (below the horizon = fogged
 * ground; far below: hazy distant land, darker than the sky).
 */
const fragment = /* glsl */ `
#ifndef CM_SKY_BAKED
  #define CM_SKY_BAKED 0
#endif
#define CM_PIX_ANGLE uCloudB.w
${COMMON_GLSL}
varying vec3 vDir;
varying vec3 vRlh;
varying vec3 vMie;
varying vec3 vTrans;

uniform vec3 uSunDir;
uniform vec3 uMoonDir;
uniform vec3 uSunColor;
uniform float uSkyScale;
uniform float uSunDisc;
uniform vec3 uFogColor;
uniform float uHaze;
uniform float uHorizonHaze;
uniform float uNight;
uniform float uStarVis;
uniform mat3 uStarMat;
uniform float uTime;
uniform vec3 uNightSky;
uniform vec3 uTwilight;
uniform vec3 uCityGlow;
uniform float uMoonBright;
uniform float uMoonIllum;
uniform float uLightning;
uniform vec3 uLightningDir;

vec3 hash33(vec3 p3) {
  p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yxz + 33.33);
  return fract((p3.xxy + p3.yxx) * p3.zyx);
}
#if CM_SKY_BAKED == 0
${MARCH_GLSL}
#else
${PANO_GLSL}
#endif

void main() {
  vec3 dir = normalize(vDir);
  float dyc = max(dir.y, 0.0);

  float mu = dot(dir, uSunDir);
  float pR = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
  float g = ${MIE_G.toFixed(3)};
  float gg = g * g;
  float pM = 3.0 / (8.0 * PI) * ((1.0 - gg) * (mu * mu + 1.0)) / (pow(1.0 + gg - 2.0 * mu * g, 1.5) * (2.0 + gg));
  vec3 sky = (pR * vRlh + pM * vMie) * uSkyScale;

  sky += uNightSky * (0.55 + 0.45 * dyc) + uCityGlow * exp(-dyc * 7.0);
  vec2 sunH = normalize(uSunDir.xz + vec2(1e-5));
  float toSun = dot(normalize(dir.xz + vec2(1e-5)), sunH) * 0.5 + 0.5;
  sky += uTwilight * (0.55 + 0.45 * dyc) * (0.7 + 0.6 * toSun * (1.0 - dyc));

  vec3 sp = uStarMat * dir * 260.0;
  float pw = max(length(fwidth(sp)), 1e-3);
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

  float sang = acos(clamp(mu, -1.0, 1.0));
  const float SUN_R = 0.0068;
  float sdisc = 1.0 - smoothstep(SUN_R * 0.85, SUN_R * 1.08, sang);
  float limb = 0.6 + 0.4 * sqrt(max(0.0, 1.0 - (sang / SUN_R) * (sang / SUN_R)));
  vec3 sun = uSunColor * vTrans * sdisc * limb * uSunDisc;

  vec3 col = sky + starCol * star * starVis + moonGlow;
  col = mix(col, moon, mdisc * smoothstep(-0.01, 0.01, dir.y)) + sun;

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

  float cfadeK = mix(26000.0, 9000.0, uCloudA.y);
  vec3 hazeCol = mix(sky, uFogColor, 0.6 + 0.4 * uCloudA.x);
  float ca = 0.0;
#if CM_SKY_BAKED == 0
  {
    float cdist;
    vec4 cl = cloudLayer(dir, hash13(vec3(gl_FragCoord.xy, 7.0)), cdist);
    float cfade = exp(-cdist / cfadeK);
    col = col * (1.0 - cl.a) + mix(hazeCol * cl.a, cl.rgb, cfade);
    ca = cl.a;
  }
#else
  if (uCloudA.x >= 0.01 && dir.y > 0.0) {
    vec4 cl = bakedClouds(dir);
    float dy = max(dir.y, 0.012);
    float cfade = exp(-(uCloudB.x / dy + 0.3 * min(uCloudB.y / dy, uCloudB.y * 2.0)) / cfadeK);
    col = col * (1.0 - cl.a) + cl.rgb + hazeCol * (cl.a * (1.0 - cfade));
    col += uLightning * vec3(0.36, 0.38, 0.45) * (cl.a * cfade);
    ca = cl.a;
  }
#endif
  float lmu = max(dot(dir, uLightningDir), 0.0);
  col += uLightning * vec3(0.72, 0.76, 1.0) * (0.06 + 0.45 * pow(lmu, 10.0) + 1.4 * pow(lmu, 80.0)) * (0.15 + ca);

  float band = 1.0 - smoothstep(0.0, uHorizonHaze, dir.y);
  float hz = band * band * band;
  hz = mix(hz, 1.0 - 0.5 * smoothstep(0.0, 1.0, dir.y) * (1.0 - uHaze * 0.6), uHaze);
  hz = max(hz, 1.0 - smoothstep(-0.03, 0.005, dir.y));
  col = mix(col, uFogColor, clamp(hz, 0.0, 1.0));
  col = mix(col, uFogColor * vec3(0.34, 0.4, 0.34), (1.0 - smoothstep(-0.09, -0.004, dir.y)) * (1.0 - uHaze * 0.85));

  gl_FragColor = vec4(max(col, 0.0), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** a band of panorama rows (uRows: its v range) */
const bakeVertex = /* glsl */ `
uniform vec2 uRows;
varying vec2 vUv;
void main() {
  float v = mix(uRows.x, uRows.y, position.y * 0.5 + 0.5);
  vUv = vec2(position.x * 0.5 + 0.5, v);
  gl_Position = vec4(position.x, v * 2.0 - 1.0, 0.0, 1.0);
}`;

/** one panorama texel: its direction, its footprint (the larger of its elevation and azimuth extent), the march */
const bakeFragment = /* glsl */ `
#define CM_SKY_STEPS 40
#define CM_SKY_LIGHT_TAPS 3
float gPix;
#define CM_PIX_ANGLE gPix
${COMMON_GLSL}
${MARCH_GLSL}
uniform vec2 uBakeSize;
varying vec2 vUv;
void main() {
  float el = pow(vUv.y, 1.0 / BAKE_EXP) * (0.5 * PI);
  float az = (vUv.x - 0.5) * (2.0 * PI);
  vec3 dir = vec3(sin(az) * cos(el), sin(el), -cos(az) * cos(el));
  float dEl = 0.5 * PI / BAKE_EXP * pow(max(vUv.y, 1e-4), 1.0 / BAKE_EXP - 1.0) / uBakeSize.y;
  gPix = max(dEl, 2.0 * PI * cos(el) / uBakeSize.x);
  float dist;
  vec4 cl = cloudLayer(dir, hash13(vec3(gl_FragCoord.xy, 7.0)), dist);
  float cfade = exp(-dist / mix(26000.0, 9000.0, uCloudA.y));
  gl_FragColor = vec4(cl.rgb * cfade, cl.a);
}`;

export type SkyQuality = 'low' | 'medium' | 'high' | 'ultra';
export type SkyClouds = QualitySettings['skyClouds'];
/**
 * Per preset: live cloud-march steps / light taps; for baked clouds the panorama size (texels, azimuth × elevation),
 * the frames a full refresh takes, and the wind drift (m) / time (s) after which it refreshes even when nothing else
 * changed (the drift shift is exact at the cloud base only, so a shorter drift keeps the tops truer).
 */
export const SKY_TIERS: Record<SkyQuality, { steps: number; taps: number; frames: number; pano: [number, number]; drift: number; age: number }> = {
  low: { steps: 8, taps: 1, frames: 64, pano: [2048, 512], drift: 300, age: 20 },
  medium: { steps: 12, taps: 2, frames: 48, pano: [2048, 512], drift: 300, age: 20 },
  high: { steps: 20, taps: 3, frames: 48, pano: [3072, 768], drift: 80, age: 8 },
  ultra: { steps: 20, taps: 3, frames: 48, pano: [3072, 768], drift: 80, age: 8 },
};
const skyTier = (q: string) => SKY_TIERS[q as SkyQuality] ?? SKY_TIERS.high;
const cloudsFor = (q: string): SkyClouds => QUALITY[q as SkyQuality]?.skyClouds ?? 'live';

let skySteps = 20, skyTaps = 3, skyFrames = 48;
/** the active preset's panorama size and refresh limits */
let skyBake = SKY_TIERS.high;
let skyClouds: SkyClouds = 'live';
/** dome tessellation: per-vertex scattering is smooth enough at half the segments on low */
let skyLowRes = false;
try {
  const q = defaultQuality(new URLSearchParams(location.search));
  skyBake = skyTier(q);
  ({ steps: skySteps, taps: skyTaps, frames: skyFrames } = skyBake);
  skyClouds = cloudsFor(q);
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

/** the cinema tier's dome: a fragment patch and its extra uniforms (setSkyCinema) */
let cinema: { patch: (fragment: string) => string; uniforms: Record<string, THREE.IUniform> } | null = null;

/** Dome program variant: baked (no march; one program for low, medium and high) or live. */
function domeDefines(): Record<string, number> {
  return skyClouds === 'baked'
    ? { CM_SKY_BAKED: 1 }
    : { CM_SKY_BAKED: 0, CM_SKY_STEPS: skySteps, CM_SKY_LIGHT_TAPS: skyTaps };
}
function applyDefines() {
  const d = domeDefines(), key = JSON.stringify(d);
  const fs = skyClouds === 'cinema' && cinema ? cinema.patch(fragment) : fragment;
  for (const m of domes) {
    if (JSON.stringify(m.defines) === key && m.fragmentShader === fs) continue;
    if (cinema) Object.assign(m.uniforms, cinema.uniforms);
    m.defines = d;
    m.fragmentShader = fs;
    m.needsUpdate = true;
  }
}

/** The cinema chunk's dome (src/atmosphere/cinemaClouds.ts): used while the clouds are 'cinema'. */
export function setSkyCinema(patch: (fragment: string) => string, uniforms: Record<string, THREE.IUniform>) {
  cinema = { patch, uniforms };
  applyDefines();
}

/** Set the live cloud march (steps 1..32, light taps 1..3) on every sky dome; recompiles the sky once if it is live. */
export function setSkySteps(steps: number, taps: number) {
  const s = Math.round(THREE.MathUtils.clamp(steps, 1, 32)), t = Math.round(THREE.MathUtils.clamp(taps, 1, 3));
  if (s === skySteps && t === skyTaps) return { steps: s, taps: t };
  skySteps = s; skyTaps = t;
  applyDefines();
  return { steps: s, taps: t };
}

/** Cloud mode on every sky dome ('baked' | 'live'); a switch to or from 'baked' recompiles the dome once. */
export function setSkyClouds(mode: SkyClouds, frames = skyFrames) {
  skyClouds = mode;
  skyFrames = Math.max(1, Math.round(frames));
  applyDefines();
}

if (typeof window !== 'undefined') {
  window.addEventListener('cmusim:quality', (e: Event) => {
    const d = (e as CustomEvent<{ quality?: string; settings?: Partial<QualitySettings> }>).detail;
    const q = d?.quality ?? (e as unknown as { quality?: string }).quality;
    if (!q) return;
    const t = (skyBake = skyTier(q));
    skySteps = t.steps; skyTaps = t.taps;
    setSkyClouds(d?.settings?.skyClouds ?? cloudsFor(q), t.frames);
    setSkyLowRes(q === 'low');
  });
}

// one bake slice per displayed frame, however many times the scene renders in it
let frameToken = true;
let tokenLoop = false;
function startTokenLoop() {
  if (tokenLoop || typeof requestAnimationFrame !== 'function') return;
  tokenLoop = true;
  const tick = () => { frameToken = true; requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
}

type DomeUniforms = SkyDome['uniforms'];
/** dome uniforms the bake snapshots at the start of each refresh (all it reads besides uNoise) */
const SNAP = ['uCloudOffset', 'uCloudA', 'uCloudB', 'uCloudSun', 'uCloudLightDir', 'uCloudAmb', 'uCloudAmbLow'] as const;
const SIG_LEN = 19;

const wrapDelta = (d: number) => {
  const w = CLOUD_TILE * 10; // the offset wraps here (src/atmosphere/index.ts), a whole number of noise tiles
  return d - Math.round(d / w) * w;
};

/**
 * The baked cloud panorama: three half-float targets (previous, newest, in progress). A refresh
 * snapshots the cloud uniforms, then marches a band of rows per frame into the in-progress target
 * from inside the dome's onBeforeRender (a nested render, as three's Reflector does); when the band
 * reaches the top the targets rotate and the dome cross-fades from the previous to the new one.
 */
class CloudBake {
  readonly targets: THREE.WebGLRenderTarget[] = [];
  /** cloud offset each target was baked at: [previous, newest, in progress] */
  private readonly snapOff = [new THREE.Vector2(), new THREE.Vector2(), new THREE.Vector2()];
  private readonly mat: THREE.ShaderMaterial;
  private readonly scene = new THREE.Scene();
  private readonly cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly sig = new Float32Array(SIG_LEN);
  /** signature at the start of the newest refresh */
  private readonly refSig = new Float32Array(SIG_LEN).fill(NaN);
  private refTime = -1e9;
  /** complete panoramas (0..2) */
  private have = 0;
  /** next row of the refresh in progress (-1 = idle) */
  private row = -1;
  private fade = 1;
  private warm = true;
  /** bake the next refresh whole, in one frame, and show it without a cross-fade (rebake()) */
  private flush = false;
  /** stats: bands rendered, refreshes completed, whether the dome samples the panorama */
  bands = 0;
  refreshes = 0;
  using = false;

  constructor(private readonly dome: DomeUniforms) {
    const uniforms: Record<string, THREE.IUniform> = {
      uRows: { value: new THREE.Vector2(0, 1) },
      uBakeSize: { value: new THREE.Vector2(1, 1) },
      uNoise: dome.uNoise,
    };
    for (const k of SNAP) uniforms[k] = { value: (dome[k].value as { clone(): unknown }).clone() };
    this.mat = new THREE.ShaderMaterial({
      name: 'SkyCloudBake',
      vertexShader: bakeVertex,
      fragmentShader: bakeFragment,
      uniforms,
      depthTest: false,
      depthWrite: false,
      fog: false,
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat);
    quad.frustumCulled = false;
    this.scene.add(quad);
    startTokenLoop();
  }

  /** panorama size of the targets (texels) */
  private w = 0;
  private h = 0;

  /** the three targets at the preset's size (a preset with another size starts over) */
  private ensureTargets() {
    const [w, h] = skyBake.pano;
    if (this.targets.length && this.w === w && this.h === h) return;
    for (const t of this.targets) t.dispose();
    this.targets.length = 0;
    this.w = w; this.h = h;
    this.have = 0;
    this.row = -1;
    (this.mat.uniforms.uBakeSize.value as THREE.Vector2).set(w, h);
    for (let i = 0; i < 3; i++) {
      const rt = new THREE.WebGLRenderTarget(w, h, {
        type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, stencilBuffer: false,
        minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false,
      });
      rt.texture.wrapS = THREE.RepeatWrapping;
      rt.texture.wrapT = THREE.ClampToEdgeWrapping;
      rt.texture.name = 'SkyCloudPanorama';
      this.targets.push(rt);
    }
  }

  private signature(out: Float32Array) {
    const u = this.dome;
    const a = u.uCloudA.value, b = u.uCloudB.value, s = u.uCloudSun.value, l = u.uCloudLightDir.value;
    const m = u.uCloudAmb.value, n = u.uCloudAmbLow.value;
    out[0] = a.x; out[1] = a.y; out[2] = a.z; out[3] = b.x; out[4] = b.y;
    out[5] = s.r; out[6] = s.g; out[7] = s.b; out[8] = l.x; out[9] = l.y; out[10] = l.z;
    out[11] = m.r; out[12] = m.g; out[13] = m.b; out[14] = n.r; out[15] = n.g; out[16] = n.b;
    out[17] = (u.uNoise.value as THREE.Texture).version;
    out[18] = 0;
  }

  /**
   * Inputs moved since the newest refresh started (2 % / small absolute tolerance), or drift / age. A jump
   * (an instant weather or time change: cover, stratus or darkness by > 0.2, or the light direction by > ~9°)
   * sets this.flush, so the new sky is baked whole at once instead of fading in over two refreshes.
   */
  private stale(now: number): boolean {
    const sig = this.sig, ref = this.refSig;
    this.signature(sig);
    let moved = false;
    for (let i = 0; i < SIG_LEN; i++) {
      const r = ref[i], c = sig[i];
      if (!(Math.abs(c - r) <= 0.002 + 0.02 * Math.abs(r))) { moved = true; break; }
    }
    if (moved) {
      const dl = Math.hypot(sig[8] - ref[8], sig[9] - ref[9], sig[10] - ref[10]);
      if (Math.abs(sig[0] - ref[0]) > 0.2 || Math.abs(sig[1] - ref[1]) > 0.2 || Math.abs(sig[2] - ref[2]) > 0.2 || dl > 0.16) {
        this.flush = true;
      }
      return true;
    }
    if (now - this.refTime > skyBake.age * 1000) return true;
    const o = this.dome.uCloudOffset.value, s = this.snapOff[1];
    return Math.hypot(wrapDelta(o.x - s.x), wrapDelta(o.y - s.y)) > skyBake.drift;
  }

  private start(now: number) {
    const u = this.mat.uniforms;
    for (const k of SNAP) (u[k].value as { copy(v: unknown): unknown }).copy(this.dome[k].value);
    this.snapOff[2].copy(this.dome.uCloudOffset.value);
    this.signature(this.refSig);
    this.refTime = now;
    this.row = 0;
  }

  private band(renderer: THREE.WebGLRenderer, r0: number, r1: number) {
    const prev = renderer.getRenderTarget(), face = renderer.getActiveCubeFace(), mip = renderer.getActiveMipmapLevel();
    const autoClear = renderer.autoClear, xr = renderer.xr.enabled;
    (this.mat.uniforms.uRows.value as THREE.Vector2).set(r0 / this.h, r1 / this.h);
    renderer.autoClear = false;
    renderer.xr.enabled = false;
    try {
      renderer.setRenderTarget(this.targets[2]);
      renderer.render(this.scene, this.cam);
    } finally {
      renderer.setRenderTarget(prev, face, mip);
      renderer.autoClear = autoClear;
      renderer.xr.enabled = xr;
    }
    this.bands++;
  }

  private complete() {
    const t = this.targets, o = this.snapOff;
    [t[0], t[1], t[2]] = [t[1], t[2], t[0]];
    [o[0], o[1], o[2]] = [o[1], o[2], o[0]];
    this.have = Math.min(2, this.have + 1);
    this.fade = this.have === 1 ? 1 : 0;
    this.row = -1;
    this.refreshes++;
  }

  /** Called from the dome's onBeforeRender: advance the bake and point the dome at the panoramas. */
  tick(renderer: THREE.WebGLRenderer) {
    const u = this.dome, baking = skyClouds === 'baked';
    if (dryFrame.on) { // the loader listing the programs of a frame: show it the bake's, nothing is drawn
      this.ensureTargets();
      this.band(renderer, 0, 1);
      return;
    }
    const now = performance.now();
    if (this.warm) {
      // the loader's warm-up frame: compile the bake program at every preset
      this.warm = false;
      this.ensureTargets();
      if (!baking) { this.start(now); this.band(renderer, 0, 1); this.row = -1; }
    }
    if (!baking) {
      this.have = 0;
      this.row = -1;
      this.using = false;
      return;
    }
    this.ensureTargets();
    const frame = frameToken;
    frameToken = false;
    if (frame && !this.flush && this.row >= 0 && this.have > 0 && u.uLightning.value <= 0.001) this.stale(now); // a jump mid-refresh
    if (this.flush) this.row = -1;
    if (this.row < 0 && (this.flush || this.have === 0 || (frame && u.uLightning.value <= 0.001 && this.stale(now)))) this.start(now);
    if (this.row >= 0) {
      if (this.flush || this.have === 0) {
        // nothing to show yet (load, the first frame after a switch) or asked for: the whole panorama now
        this.band(renderer, this.row, this.h);
        this.complete();
        if (this.flush) { this.fade = 1; this.flush = false; }
      } else if (frame) {
        const r1 = Math.min(this.h, this.row + Math.ceil(this.h / skyFrames));
        this.band(renderer, this.row, r1);
        this.row = r1;
        if (r1 >= this.h) this.complete();
      }
    }
    // the cross-fade to the newest panorama lasts one refresh, so it ends as the next one lands
    if (frame && this.fade < 1) this.fade = Math.min(1, this.fade + 1 / skyFrames);

    this.using = this.have > 0;
    if (!this.using) return;
    u.uBakeA.value = this.targets[0].texture;
    u.uBakeB.value = this.targets[1].texture;
    u.uBakeMix.value = this.have === 1 ? 1 : this.fade;
    const o = u.uCloudOffset.value, a = this.snapOff[0], b = this.snapOff[1];
    u.uBakeDrift.value.set(wrapDelta(o.x - a.x), wrapDelta(o.y - a.y), wrapDelta(o.x - b.x), wrapDelta(o.y - b.y));
  }

  /** Re-bake the whole panorama on the next baking frame and show it at once (after an instant weather / time jump). */
  rebake() {
    this.flush = true;
  }

  dispose() {
    for (const t of this.targets) t.dispose();
    this.targets.length = 0;
    this.mat.dispose();
  }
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
    uBakeA: { value: THREE.Texture | null }; uBakeB: { value: THREE.Texture | null };
    uBakeDrift: { value: THREE.Vector4 }; uBakeMix: { value: number };
  };
  private readonly bake: CloudBake;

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
      uBakeA: { value: null },
      uBakeB: { value: null },
      uBakeDrift: { value: new THREE.Vector4() },
      uBakeMix: { value: 1 },
    };
    const mat = new THREE.ShaderMaterial({
      name: 'SkyDome',
      vertexShader: vertex,
      fragmentShader: fragment,
      uniforms: this.uniforms,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      defines: domeDefines(),
    });
    domes.add(mat);
    this.bake = new CloudBake(this.uniforms);
    // dense enough that per-vertex scattering interpolates smoothly (phase is per pixel)
    this.mesh = new THREE.Mesh(domeGeometry(skyLowRes), mat);
    domeMeshes.add(this.mesh);
    this.mesh.name = 'SkyDome';
    this.mesh.scale.setScalar(1000);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1e6; // last opaque: early-z skips sky pixels hidden by the city
    this.mesh.matrixAutoUpdate = true;
    // the cloud panorama advances right before the dome draws (once per displayed frame)
    this.mesh.onBeforeRender = (renderer) => this.bake.tick(renderer);
  }

  /** Re-bake the cloud panorama whole on the next frame it is used, with no cross-fade (instant weather / time jumps, probes). */
  rebakeClouds() {
    this.bake.rebake();
  }

  /** Cloud state for probes: mode, whether the dome samples the panorama, bands / refreshes so far. */
  cloudStats() {
    return { mode: skyClouds, using: this.bake.using, bands: this.bake.bands, refreshes: this.bake.refreshes, frames: skyFrames };
  }
}
