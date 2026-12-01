/**
 * Tileable cloud-noise texture, generated once on the CPU (0.3-1.5 s, so normally in a worker: noise.worker.ts):
 *   R  low-frequency fbm + cellular billows, histogram-equalised (so "coverage c" ⇒ fraction c of sky)
 *   G  higher-frequency fbm (detail erosion, stratus mottling, moon maria)
 *   B  inverted Worley F1, 8 cells (cauliflower billows)
 *   A  inverted Worley F1, 24 cells (fine billows)
 * Mipmapped + repeat-wrapped so distant clouds filter instead of aliasing.
 */
import * as THREE from 'three';

const N = 256;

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

/** tileable gradient noise with `p` lattice cells across the texture */
function gradientNoise(p: number, seed: number): Float32Array {
  const r = rng(seed);
  const gx = new Float32Array(p * p), gy = new Float32Array(p * p);
  for (let i = 0; i < p * p; i++) { const a = r() * Math.PI * 2; gx[i] = Math.cos(a); gy[i] = Math.sin(a); }
  const out = new Float32Array(N * N);
  const fade = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = (x / N) * p, fy = (y / N) * p;
    const x0 = Math.floor(fx), y0 = Math.floor(fy);
    const tx = fx - x0, ty = fy - y0;
    const dot = (ix: number, iy: number, dx: number, dy: number) => {
      const k = ((iy % p) * p + (ix % p));
      return gx[k] * dx + gy[k] * dy;
    };
    const n00 = dot(x0, y0, tx, ty), n10 = dot(x0 + 1, y0, tx - 1, ty);
    const n01 = dot(x0, y0 + 1, tx, ty - 1), n11 = dot(x0 + 1, y0 + 1, tx - 1, ty - 1);
    const u = fade(tx), v = fade(ty);
    out[y * N + x] = (n00 + (n10 - n00) * u) + ((n01 + (n11 - n01) * u) - (n00 + (n10 - n00) * u)) * v;
  }
  return out;
}

/** tileable inverted Worley F1 (1 at cell points, 0 far away) */
function worley(p: number, seed: number): Float32Array {
  const r = rng(seed);
  const px = new Float32Array(p * p), py = new Float32Array(p * p);
  for (let i = 0; i < p * p; i++) { px[i] = r(); py[i] = r(); }
  const out = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = (x / N) * p, fy = (y / N) * p;
    const cx = Math.floor(fx), cy = Math.floor(fy);
    let best = 9;
    for (let oy = -1; oy <= 1; oy++) for (let ox = -1; ox <= 1; ox++) {
      const ix = cx + ox, iy = cy + oy;
      const k = (((iy % p) + p) % p) * p + (((ix % p) + p) % p);
      const dx = ix + px[k] - fx, dy = iy + py[k] - fy;
      best = Math.min(best, dx * dx + dy * dy);
    }
    out[y * N + x] = 1 - Math.min(1, Math.sqrt(best));
  }
  return out;
}

function normalise(a: Float32Array) {
  let lo = Infinity, hi = -Infinity;
  for (const v of a) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  for (let i = 0; i < a.length; i++) a[i] = (a[i] - lo) / (hi - lo);
  return a;
}

function equalise(a: Float32Array) {
  const idx = new Uint32Array(a.length);
  for (let i = 0; i < idx.length; i++) idx[i] = i;
  idx.sort((i, j) => a[i] - a[j]);
  const out = new Float32Array(a.length);
  for (let r = 0; r < idx.length; r++) out[idx[r]] = r / (idx.length - 1);
  return out;
}

export const CLOUD_NOISE_SIZE = N;

/** The RGBA8 texel data (N x N x 4). Pure and deterministic: the worker and the sync fallback produce identical bytes. */
export function makeCloudNoiseData(): Uint8Array {
  const fbm = (periods: number[], weights: number[], seed: number) => {
    const acc = new Float32Array(N * N);
    periods.forEach((p, i) => { const n = gradientNoise(p, seed + i * 101); for (let k = 0; k < acc.length; k++) acc[k] += n[k] * weights[i]; });
    return normalise(acc);
  };
  const w8 = worley(8, 7), w24 = worley(24, 11);
  const low = fbm([4, 8, 16, 32], [0.5, 0.27, 0.15, 0.08], 1);
  const shape = new Float32Array(N * N);
  for (let i = 0; i < shape.length; i++) shape[i] = low[i] * 0.68 + w8[i] * 0.32;
  const R = equalise(shape);
  const G = fbm([16, 32, 64], [0.55, 0.3, 0.15], 3);
  const data = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) {
    data[i * 4] = Math.round(R[i] * 255);
    data[i * 4 + 1] = Math.round(G[i] * 255);
    data[i * 4 + 2] = Math.round(w8[i] * 255);
    data[i * 4 + 3] = Math.round(w24[i] * 255);
  }
  return data;
}

function noiseTexture(data: Uint8Array): THREE.DataTexture {
  const tex = new THREE.DataTexture(data, N, N, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 4;
  tex.colorSpace = THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/** Synchronous bake (blocks the main thread; the fallback when module workers are unavailable). */
export function makeCloudNoise(): THREE.DataTexture {
  return noiseTexture(makeCloudNoiseData());
}

let pending: Promise<Uint8Array> | null = null;

/**
 * The texel data, baked in a module worker (started at most once; src/data.ts starts it at module evaluation).
 * Falls back to the synchronous bake if the worker can't be constructed or fails.
 */
export function cloudNoiseData(): Promise<Uint8Array> {
  if (pending) return pending;
  const t0 = performance.now();
  const done = (d: Uint8Array) => { performance.measure('cm:cloud-noise', { start: t0, end: performance.now() }); return d; };
  const sync = () => new Promise<Uint8Array>((res) => setTimeout(() => res(done(makeCloudNoiseData())), 0));
  pending = new Promise<Uint8Array>((resolve) => {
    let w: Worker;
    try {
      w = new Worker(new URL('./noise.worker.ts', import.meta.url), { type: 'module' });
    } catch {
      resolve(sync());
      return;
    }
    const fail = () => { w.terminate(); resolve(sync()); };
    w.onmessage = (e: MessageEvent<Uint8Array>) => {
      w.terminate();
      if (e.data instanceof Uint8Array && e.data.length === N * N * 4) resolve(done(e.data));
      else resolve(sync());
    };
    w.onerror = (e) => { e.preventDefault(); fail(); };
    w.onmessageerror = fail;
  });
  return pending;
}

/**
 * The cloud-noise texture, available immediately: a flat placeholder (same size and format, so swapping the data
 * never reallocates or recompiles anything) whose texels are replaced when the worker's bake arrives.
 */
export function makeCloudNoiseAsync(): { texture: THREE.DataTexture; ready: Promise<void> } {
  const placeholder = new Uint8Array(N * N * 4);
  for (let i = 0; i < placeholder.length; i += 4) { placeholder[i] = 128; placeholder[i + 1] = 128; }
  const texture = noiseTexture(placeholder);
  const ready = cloudNoiseData().then((data) => {
    texture.image.data = data;
    texture.needsUpdate = true;
  });
  return { texture, ready };
}
