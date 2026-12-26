import * as THREE from 'three';

/**
 * Baked noise for the ground shader's full tier (CM_DETAIL >= 2; src/groundcover.ts, CM_GROUND in shaderchunks.ts).
 * The ground takes some 14 value-noise calls per pixel (four hashes each); here they are channels of three tiling,
 * mipmapped RGBA8 textures, so a pixel pays three taps and sub-pixel noise fades to its mean instead of shimmering.
 * Same hashed lattice and smoothstep interpolation as cmNoise / lsNoise / lsFbm (0.5 / 0.3 / 0.2 octaves), mean 0.5.
 * Every period is a whole number of lattice cells; frequencies below are cells per metre.
 *
 *   A  256 m, 512²    r fbm 0.13 (lawn tone)   g n 0.04 (dry patches)   b fbm 0.025 (grime)    a 0.6 n 0.045 + 0.4 n 0.11
 *   B  128 m, 1024²   r n 0.6 (clover)         g n 0.7 (clumps)         b fbm 0.3 (asphalt)    a n 0.15 (wheel paths)
 *   C  19.4 m, 1024²  r n 3.3 (grain, bump)    g n 7 (tufts)            b n 13 (asphalt)       a fbm 1.5
 *
 * About 11 MB on the GPU with mips and 80 ms to build, once, on the first upload (never at low / medium).
 */
type Octave = readonly [cells: number, weight: number];
interface Spec { size: number; period: number; channels: readonly (readonly Octave[])[] }

const fbm = (c: number): Octave[] => [[c, 0.5], [2 * c, 0.3], [4 * c, 0.2]];
/** cells per period of C's channels, for taps at other scales (GN_* macros below) */
const C_CELLS = { n: 136, f: 29 }, B_CELLS = 77;
const SPECS: Record<'A' | 'B' | 'C', Spec> = {
  A: { size: 512, period: 256, channels: [fbm(33), [[10, 1]], fbm(6), [[12, 0.6], [28, 0.4]]] },
  B: { size: 1024, period: 128, channels: [[[B_CELLS, 1]], [[90, 1]], fbm(38), [[19, 1]]] },
  C: { size: 1024, period: 19.4, channels: [[[64, 1]], [[C_CELLS.n, 1]], [[252, 1]], fbm(C_CELLS.f)] },
};

/** integer hash to [0, 1) (deterministic: the same texture every load) */
function hash(x: number, y: number, seed: number) {
  let h = Math.imul(x, 0x27d4eb2d) ^ Math.imul(y, 0x165667b1) ^ Math.imul(seed, 0x9e3779b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** add one periodic value-noise octave, sampled at the texel centres, to `acc` */
function addOctave(acc: Float32Array, size: number, cells: number, weight: number, seed: number) {
  const i0 = new Int32Array(size), i1 = new Int32Array(size), t = new Float32Array(size);
  for (let i = 0; i < size; i++) {
    const f = ((i + 0.5) * cells) / size, a = Math.floor(f), u = f - a;
    i0[i] = a; i1[i] = (a + 1) % cells; t[i] = u * u * (3 - 2 * u);
  }
  const rows = Array.from({ length: cells }, (_, j) => {
    const lattice = Float32Array.from({ length: cells }, (_v, x) => hash(x, j, seed) * weight);
    const r = new Float32Array(size);
    for (let x = 0; x < size; x++) { const a = lattice[i0[x]]; r[x] = a + (lattice[i1[x]] - a) * t[x]; }
    return r;
  });
  for (let y = 0, o = 0; y < size; y++) {
    const a = rows[i0[y]], b = rows[i1[y]], k = t[y];
    for (let x = 0; x < size; x++, o++) acc[o] += a[x] + (b[x] - a[x]) * k;
  }
}

type Name = 'A' | 'B' | 'C';
function* build(name: Name): Generator<void, THREE.DataTexture> {
  const { size, channels } = SPECS[name];
  const data = new Uint8Array(size * size * 4), acc = new Float32Array(size * size);
  for (const [c, octaves] of channels.entries()) {
    acc.fill(0);
    for (const [k, [cells, w]] of octaves.entries()) { addOctave(acc, size, cells, w, name.charCodeAt(0) * 100 + c * 10 + k); yield; }
    for (let i = 0, o = c; i < acc.length; i++, o += 4) data[o] = acc[i] * 255 + 0.5;
    yield;
  }
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.name = `cm-ground-noise-${name}`;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  return t;
}

const cache: Partial<Record<Name, THREE.DataTexture>> = {}, jobs: Partial<Record<Name, ReturnType<typeof build>>> = {};
/** one step of a texture's build; true when it is there */
function step(n: Name): boolean {
  if (cache[n]) return true;
  const r = (jobs[n] ??= build(n)).next();
  if (r.done) cache[n] = r.value;
  return !!r.done;
}
const lazy = (n: Name) => ({ get value() { while (!step(n)); return cache[n]!; } });

/** Build the textures ahead of their first use, a few ms at a time (about 100 ms in one frame otherwise). */
export async function prepareGroundNoise() {
  for (const n of ['A', 'B', 'C'] as const) {
    for (let until = performance.now() + 4; !step(n);) {
      if (performance.now() < until) continue;
      await new Promise((r) => setTimeout(r, 0));
      until = performance.now() + 4;
    }
  }
}

/** uniforms of GLSL_GROUND_NOISE (getters: built at the latest when a full-tier ground program first uploads them) */
export const groundNoiseUniforms = { uGNoiseA: lazy('A'), uGNoiseB: lazy('B'), uGNoiseC: lazy('C') };

const per = (n: 'A' | 'B' | 'C') => (1 / SPECS[n].period).toFixed(8);
const tpm = (n: 'A' | 'B' | 'C') => (SPECS[n].size / SPECS[n].period).toFixed(4);

/**
 * gNoiseA/B/C(p, w): the textures at local metres p; w = pixel footprint (m), which picks the mip (explicit LOD, so
 * the taps may sit in branches). gTapN / gTapF(x, s): value noise / fbm at noise coordinate x = p * s.
 */
export const GLSL_GROUND_NOISE = /* glsl */ `
uniform sampler2D uGNoiseA;
uniform sampler2D uGNoiseB;
uniform sampler2D uGNoiseC;
float gFw; // pixel footprint (m), set before any tap
vec4 gA, gB, gC;
vec4 gNoiseA(vec2 p) { return textureLod(uGNoiseA, p * ${per('A')}, log2(max(gFw * ${tpm('A')}, 1e-3))); }
vec4 gNoiseB(vec2 p) { return textureLod(uGNoiseB, p * ${per('B')}, log2(max(gFw * ${tpm('B')}, 1e-3))); }
vec4 gNoiseC(vec2 p) { return textureLod(uGNoiseC, p * ${per('C')}, log2(max(gFw * ${tpm('C')}, 1e-3))); }
float gTapN(vec2 x, float s) { return textureLod(uGNoiseC, x * ${(1 / C_CELLS.n).toFixed(8)}, log2(max(gFw * s * ${(SPECS.C.size / C_CELLS.n).toFixed(4)}, 1e-3))).g; }
float gTapF(vec2 x, float s) { return textureLod(uGNoiseC, x * ${(1 / C_CELLS.f).toFixed(8)}, log2(max(gFw * s * ${(SPECS.C.size / C_CELLS.f).toFixed(4)}, 1e-3))).a; }
float gTapB(vec2 x, float s) { return textureLod(uGNoiseB, x * ${(1 / B_CELLS).toFixed(8)}, log2(max(gFw * s * ${(SPECS.B.size / B_CELLS).toFixed(4)}, 1e-3))).r; }
`;
