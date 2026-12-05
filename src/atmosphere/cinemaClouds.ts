import * as THREE from 'three';

/**
 * The cinema tier's sky (video only; part of the cinema chunk, src/render/cinema.ts, never loaded by the game's presets).
 * patchSky() rewrites the live sky dome of src/atmosphere/sky.ts (setSkyCinema):
 *
 * - Volumetric clouds instead of the heightfield march. The footprint still comes from the 2D cloud-noise R channel
 *   (so the ground's cloud shadows, src/atmosphere/cloudShadow.ts, still fall under the clouds), but a cloud is a hull:
 *   a flat base and a dome over the distance in from the footprint's edge (coverage over its slope): a circular
 *   profile capped at ~40° near the edge, so big footprints make domed towers and small ones low mounds, never the
 *   flat-topped slabs or spires that a height taken straight from the coverage value makes; its surface displaced by a tiling 3D Perlin-Worley texture (billows)
 *   and its soft margin eroded by a fine 3D Worley texture (wisps at the base, cauliflower above). The march runs from
 *   the camera's real position (clouds parallax while the camera flies), lights each sample with a light march toward
 *   the sun / moon, multiple-scattering octaves (Wrenninge) of a two-lobe phase (silver linings toward the light, dark
 *   bases), a powder term and height-graded ambient, and integrates with Beer-Lambert per step.
 * - Jitter: interleaved gradient noise plus a golden-ratio step per sub-frame (uCineSeed), so the sub-frames that
 *   src/render/cinema.ts averages sample different depths and the grain cancels instead of showing.
 * - Cirrus: domain-warped, streaked over three octaves with a soft threshold (no speckle).
 *
 * The 3D textures are built once on the CPU (deterministic: the same bytes every run), mipmapped and repeat-wrapped.
 */

const SHAPE_N = 128, ERODE_N = 32;
/** world size (m) of one tile of each 3D texture */
const SHAPE_TILE = 2400, ERODE_TILE = 380;

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** per-axis lattice cell and fraction of each voxel centre, p cells across n voxels */
function axis(n: number, p: number) {
  const c = new Int32Array(n), f = new Float32Array(n);
  for (let i = 0; i < n; i++) { const v = ((i + 0.5) / n) * p; c[i] = Math.floor(v); f[i] = v - c[i]; }
  return { c, f };
}

/** tileable 3D gradient noise, p lattice cells across the n³ volume, about [-1, 1] */
function perlin3(n: number, p: number, seed: number): Float32Array {
  const r = rng(seed), g = new Float32Array(p * p * p * 3);
  for (let i = 0; i < p * p * p; i++) {
    const z = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - z * z);
    g[i * 3] = s * Math.cos(a); g[i * 3 + 1] = s * Math.sin(a); g[i * 3 + 2] = z;
  }
  const { c, f } = axis(n, p);
  const fade = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
  const dot = (ix: number, iy: number, iz: number, dx: number, dy: number, dz: number) => {
    const k = ((iz * p + iy) * p + ix) * 3;
    return g[k] * dx + g[k + 1] * dy + g[k + 2] * dz;
  };
  const out = new Float32Array(n * n * n);
  let o = 0;
  for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const x0 = c[x], y0 = c[y], z0 = c[z], tx = f[x], ty = f[y], tz = f[z];
    const x1 = (x0 + 1) % p, y1 = (y0 + 1) % p, z1 = (z0 + 1) % p;
    const u = fade(tx), v = fade(ty), w = fade(tz);
    const a0 = dot(x0, y0, z0, tx, ty, tz), a1 = dot(x1, y0, z0, tx - 1, ty, tz);
    const b0 = dot(x0, y1, z0, tx, ty - 1, tz), b1 = dot(x1, y1, z0, tx - 1, ty - 1, tz);
    const c0 = dot(x0, y0, z1, tx, ty, tz - 1), c1 = dot(x1, y0, z1, tx - 1, ty, tz - 1);
    const d0 = dot(x0, y1, z1, tx, ty - 1, tz - 1), d1 = dot(x1, y1, z1, tx - 1, ty - 1, tz - 1);
    const lo = (a0 + (a1 - a0) * u) + ((b0 + (b1 - b0) * u) - (a0 + (a1 - a0) * u)) * v;
    const hi = (c0 + (c1 - c0) * u) + ((d0 + (d1 - d0) * u) - (c0 + (c1 - c0) * u)) * v;
    out[o++] = lo + (hi - lo) * w;
  }
  return out;
}

/** tileable inverted 3D Worley (1 - F1², 1 at the feature points), p cells across the n³ volume */
function worley3(n: number, p: number, seed: number): Float32Array {
  const r = rng(seed), pts = new Float32Array(p * p * p * 3);
  for (let i = 0; i < pts.length; i++) pts[i] = r();
  const { c, f } = axis(n, p);
  const wrap = (i: number) => (i + p) % p;
  const out = new Float32Array(n * n * n);
  let o = 0;
  for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const cx = c[x], cy = c[y], cz = c[z], fx = f[x], fy = f[y], fz = f[z];
    let best = 9;
    for (let dz = -1; dz <= 1; dz++) {
      const kz = wrap(cz + dz) * p;
      for (let dy = -1; dy <= 1; dy++) {
        const ky = (kz + wrap(cy + dy)) * p;
        for (let dx = -1; dx <= 1; dx++) {
          const k = (ky + wrap(cx + dx)) * 3;
          const ex = dx + pts[k] - fx, ey = dy + pts[k + 1] - fy, ez = dz + pts[k + 2] - fz;
          const d = ex * ex + ey * ey + ez * ez;
          if (d < best) best = d;
        }
      }
    }
    // 1 - F1² rather than 1 - F1: a rounded cap at each feature point instead of a cone (the cones read as spikes
    // on the cloud tops); the creases between cells stay, as cauliflower clefts
    out[o++] = 1 - Math.min(1, best);
  }
  return out;
}

function normalise(a: Float32Array) {
  let lo = Infinity, hi = -Infinity;
  for (const v of a) { if (v < lo) lo = v; if (v > hi) hi = v; }
  const k = 1 / Math.max(hi - lo, 1e-6);
  for (let i = 0; i < a.length; i++) a[i] = (a[i] - lo) * k;
  return a;
}

const byte = (v: number) => Math.max(0, Math.min(255, Math.round(v * 255)));

function texture3(data: Uint8Array, n: number, name: string): THREE.Data3DTexture {
  const t = new THREE.Data3DTexture(data, n, n, n);
  t.name = name;
  t.format = THREE.RGBAFormat;
  t.type = THREE.UnsignedByteType;
  t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.unpackAlignment = 1;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  return t;
}

/**
 * The two 3D textures (about 1.5 s on the CPU, once):
 *   shape 128³: R Perlin fbm (4, 8, 16 cells) dilated by a Worley fbm (5, 10, 20), G B A Worley at 5, 10, 20 cells
 *   erode 32³: R G B Worley at 3, 6, 12 cells
 */
export function cloudNoise3D(): { shape: THREE.Data3DTexture; erode: THREE.Data3DTexture } {
  const t0 = performance.now();
  const n = SHAPE_N, vox = n * n * n;
  const p4 = perlin3(n, 4, 21), p8 = perlin3(n, 8, 22), p16 = perlin3(n, 16, 23);
  const perlin = new Float32Array(vox);
  for (let i = 0; i < vox; i++) perlin[i] = p4[i] * 0.55 + p8[i] * 0.3 + p16[i] * 0.15;
  normalise(perlin);
  const w5 = worley3(n, 5, 31), w10 = worley3(n, 10, 32), w20 = worley3(n, 20, 33);
  const pw = new Float32Array(vox);
  for (let i = 0; i < vox; i++) {
    const wf = w5[i] * 0.625 + w10[i] * 0.25 + w20[i] * 0.125;
    pw[i] = wf + perlin[i] * (1 - wf);
  }
  normalise(pw);
  const shape = new Uint8Array(vox * 4);
  for (let i = 0; i < vox; i++) {
    shape[i * 4] = byte(pw[i]); shape[i * 4 + 1] = byte(w5[i]); shape[i * 4 + 2] = byte(w10[i]); shape[i * 4 + 3] = byte(w20[i]);
  }
  const m = ERODE_N, ev = m * m * m;
  const e3 = worley3(m, 3, 41), e6 = worley3(m, 6, 42), e12 = worley3(m, 12, 43);
  const erode = new Uint8Array(ev * 4);
  for (let i = 0; i < ev; i++) {
    erode[i * 4] = byte(e3[i]); erode[i * 4 + 1] = byte(e6[i]); erode[i * 4 + 2] = byte(e12[i]); erode[i * 4 + 3] = 255;
  }
  performance.measure('cm:cinema-cloud-noise', { start: t0 });
  return { shape: texture3(shape, n, 'cm-cinema-cloud-shape'), erode: texture3(erode, m, 'cm-cinema-cloud-erode') };
}

/**
 * Cinema cloud functions, inserted before the dome's main(). Constants: CC_STEPS primary steps through the layer
 * (per sub-frame), CC_LIGHT light steps (18 m growing ×1.85: about 830 m toward the light), CC_SIGMA extinction (1/m)
 * at density 1. ccFoot: x how deep inside the footprint (0..1), y the hull top and z its base (m above the layer base).
 * ccDensity: 0..1, sdTop = (metres inside the hull, hull top).
 */
const CLOUD_GLSL = /* glsl */ `
uniform sampler3D uCcShape;
uniform sampler3D uCcErode;
uniform float uCineSeed;
#define CC_STEPS 72
#define CC_LIGHT 6
#define CC_SIGMA 0.045
#define CC_MAXDIST 60000.0
float ccIgn(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
vec3 ccFoot(vec2 xz, float lod) {
  vec2 uv = (xz - uCloudOffset) * uCloudB.z;
  vec4 n = textureLod(uNoise, uv, lod);
  float cover = uCloudA.x, strat = uCloudA.y, thick = uCloudB.y;
  float e = n.r - (1.0 - cover) + (n.a - 0.5) * 0.03 * (1.0 - strat);
  float base = strat * thick * (0.02 + 0.14 * n.g);
  float topSt = thick * (0.5 + 0.4 * n.g) * smoothstep(-0.02, 0.06, e);
  if (e < -0.05) return vec3(-1e3, strat * topSt, base);
  // metres inside the footprint's edge: coverage over its slope (central differences over 300 m). The slope is floored
  // near its typical 1 / 900 m: where it flattens (a maximum of the noise) the distance would shoot up into a spire
  float hs = 150.0 * uCloudB.z;
  float gx = textureLod(uNoise, uv + vec2(hs, 0.0), lod).r - textureLod(uNoise, uv - vec2(hs, 0.0), lod).r;
  float gz = textureLod(uNoise, uv + vec2(0.0, hs), lod).r - textureLod(uNoise, uv - vec2(0.0, hs), lod).r;
  float din = e / max(length(vec2(gx, gz)) / 300.0, 1.0 / 1100.0);
  float H = mix(420.0, 0.85 * thick, smoothstep(0.2, 0.85, cover));
  float x = clamp(din / (H * 1.15), 0.0, 1.0);
  // no steeper than ~40 deg from the edge in: a small blob is a low mound (the billows round it), not a spire
  float topCu = min(H * sqrt(1.0 - (1.0 - x) * (1.0 - x)), 0.8 * din);
  return vec3(din, mix(topCu, topSt, strat), base);
}
float ccDensity(vec3 q, float lod, float erode, out vec2 sdTop) {
  float strat = uCloudA.y;
  vec3 f = ccFoot(q.xz, max(lod - 0.3, 0.0));
  // billows scale with the cloud: small puffs get small ones, and the flat base barely moves
  float amp = mix(260.0 * clamp(f.y / 450.0, 0.2, 1.0), 110.0, strat);
  float sTop = f.y - q.y, sBase = (q.y - f.z) * 3.0;
  sdTop = vec2(min(sTop, sBase), f.y);
  if (min(sTop + 0.5 * amp, sBase + 0.15 * amp) < -10.0) return 0.0;
  vec3 s3 = vec3(q.x - uCloudOffset.x, q.y, q.z - uCloudOffset.y);
  vec4 s = textureLod(uCcShape, s3 * ${(1 / SHAPE_TILE).toExponential(6)}, lod);
  float b = s.r * 0.55 + s.g * 0.3 + s.b * 0.15 - 0.5;
  float sd = min(sTop + b * amp, sBase + b * amp * 0.25);
  sdTop.x = sd;
  if (sd <= 0.0) return 0.0;
  float d = smoothstep(0.0, mix(90.0, 160.0, strat), sd);
  if (erode > 0.0 && d < 0.999) {
    vec3 e = textureLod(uCcErode, s3 * ${(1 / ERODE_TILE).toExponential(6)}, max(lod - 0.7, 0.0)).rgb;
    float ef = e.r * 0.625 + e.g * 0.25 + e.b * 0.125;
    ef = mix(1.0 - ef, ef, smoothstep(0.05, 0.35, q.y / max(f.y, 1.0)));
    float k = 0.5 * erode;
    d = clamp((d - ef * k) / (1.0 - ef * k), 0.0, 1.0);
  }
  return d;
}
float ccLightOD(vec3 q, vec3 L, float lod) {
  float od = 0.0, t = 0.0;
  vec2 sdTop;
  for (int i = 0; i < CC_LIGHT; i++) {
    float seg = 18.0 * pow(1.85, float(i));
    t += seg;
    od += ccDensity(q + L * (t - 0.5 * seg), lod + 0.4 * float(i), i < 2 ? 1.0 : 0.0, sdTop) * seg;
  }
  return od * CC_SIGMA;
}
float ccPhase(float mu, float c) { return mix(hg(mu, 0.8 * c), hg(mu, -0.25 * c), 0.35) * 4.0 * PI; }
vec3 ccSun(float od, float mu) {
  float a = 1.0, b = 1.0, c = 1.0, s = 0.0;
  for (int k = 0; k < 4; k++) { s += a * exp(-od * b) * ccPhase(mu, c); a *= 0.55; b *= 0.35; c *= 0.6; }
  return uCloudSun * (0.65 * s);
}
vec4 ccClouds(vec3 dir, float jit, out float dist) {
  dist = 1e6;
  if (uCloudA.x < 0.01 || dir.y <= 0.0) return vec4(0.0);
  float base = uCloudB.x, thick = uCloudB.y, cy = cameraPosition.y;
  float dy = max(dir.y, 0.008);
  float tA = max(base - cy, 0.0) / dy;
  if (tA > CC_MAXDIST) return vec4(0.0);
  float tB = min(max(base + thick - cy, 1.0) / dy, CC_MAXDIST);
  float dt = (tB - tA) / float(CC_STEPS);
  vec3 L = uCloudLightDir;
  vec3 Ls = normalize(vec3(L.x, max(abs(L.y), 0.03), L.z));
  float mu = dot(dir, L);
  vec3 o = vec3(cameraPosition.x, cy - base, cameraPosition.z);
  float T = 1.0, tAcc = 0.0, wAcc = 0.0;
  vec3 C = vec3(0.0);
  vec2 sdTop;
  for (int i = 0; i < CC_STEPS; i++) {
    float t = tA + (float(i) + jit) * dt;
    vec3 q = o + dir * t;
    float fp = t * CM_PIX_ANGLE;
    float lod = log2(max(fp / ${(SHAPE_TILE / SHAPE_N).toFixed(4)}, 1.0));
    float er = 1.0 - smoothstep(0.5, 2.5, log2(max(fp / ${(ERODE_TILE / ERODE_N).toFixed(4)}, 1.0)));
    float d = ccDensity(q, lod, er, sdTop);
    if (d > 0.002) {
      float od = uCloudSun.r + uCloudSun.g + uCloudSun.b > 0.0 ? ccLightOD(q, Ls, lod) : 0.0;
      float hn = clamp(q.y / max(sdTop.y, 1.0), 0.0, 1.0);
      vec3 amb = mix(uCloudAmbLow, uCloudAmb, smoothstep(0.0, 0.9, hn)) * (0.35 + 0.35 * exp(-max(sdTop.x, 0.0) * 0.005));
      float powder = mix(1.0 - 0.6 * exp(-d * 4.0), 1.0, 0.5 + 0.5 * mu);
      vec3 S = ccSun(od, mu) * powder + amb;
      float a = 1.0 - exp(-d * CC_SIGMA * dt);
      C += T * a * S;
      tAcc += T * a * t;
      wAcc += T * a;
      T *= 1.0 - a;
      if (T < 0.004) break;
    }
  }
  if (wAcc < 1e-4) return vec4(0.0);
  dist = tAcc / wAcc;
  return vec4(C, 1.0 - T);
}
`;

/** the dome's cirrus density, replaced: domain-warped and streaked over three octaves */
const CIRRUS_LIVE = 'float cn = textureLod(uNoise, cuv, clod).g * 0.7 + textureLod(uNoise, cuv * 4.0 + 0.3, clod + 1.0).g * 0.3;';
const CIRRUS_CINEMA = /* glsl */ `
    vec2 cw = textureLod(uNoise, cuv * 0.37 + vec2(0.17, 0.61), clod).ga - 0.5;
    vec2 cu2 = cuv + cw * vec2(0.07, 0.025);
    float cn = textureLod(uNoise, cu2, clod).g * 0.62 + textureLod(uNoise, cu2 * vec2(5.0, 1.6) + 0.3, clod + 1.0).g * 0.24
      + textureLod(uNoise, cu2 * vec2(13.0, 3.1) + 0.7, clod + 2.0).g * 0.14;
    cn = cn * 1.06 - 0.04;`;
const CIRRUS_MASK_LIVE = 'float cirr = smoothstep(0.52, 0.85, cn)';
const CIRRUS_MASK_CINEMA = 'float cirr = smoothstep(0.5, 0.92, cn)';
const LIVE_CALL = 'vec4 cl = cloudLayer(dir, hash13(vec3(gl_FragCoord.xy, 7.0)), cdist);';
const CINEMA_CALL = 'vec4 cl = ccClouds(dir, fract(ccIgn(gl_FragCoord.xy) + uCineSeed * 0.61803399), cdist);';

/** the dome fragment with the cinema clouds and cirrus (unchanged, with a warning, if the anchors moved) */
export function patchSky(src: string): string {
  const main = src.lastIndexOf('void main() {');
  if (main < 0 || !src.includes(LIVE_CALL) || !src.includes(CIRRUS_LIVE) || !src.includes(CIRRUS_MASK_LIVE)) {
    console.warn('[cinema] the sky dome shader changed: cinema clouds not installed');
    return src;
  }
  return (src.slice(0, main) + CLOUD_GLSL + src.slice(main))
    .replace(LIVE_CALL, CINEMA_CALL).replace(CIRRUS_LIVE, CIRRUS_CINEMA).replace(CIRRUS_MASK_LIVE, CIRRUS_MASK_CINEMA);
}

/** the dome's extra uniforms (uCineSeed: the sub-frame index, set by src/render/cinema.ts) */
export function cinemaSkyUniforms(): { uCcShape: THREE.IUniform; uCcErode: THREE.IUniform; uCineSeed: THREE.IUniform<number> } {
  const { shape, erode } = cloudNoise3D();
  return { uCcShape: { value: shape }, uCcErode: { value: erode }, uCineSeed: { value: 0 } };
}
