// Quantize public/data/terrain.bin (Float32 [ny][nx]) into terrain.u16d.bin and point meta.json's terrain block at it.
// Same encoding as pipeline/build_terrain.py (use this when the raw DEM / network isn't available):
//   q = round((h - offset) / scale), scale = 0.01 m, offset = meta.terrain.min
//   each row stored as Uint16 deltas: d[0] = q[0], d[i] = (q[i] - q[i-1]) mod 65536 (little-endian)
// The decoder (src/data.ts) prefix-sums each row with Uint16 wrap-around.
//
//   node scripts/quantize-terrain.mjs [--check]    --check: only verify the existing .u16d.bin against terrain.bin
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const DATA = path.resolve(import.meta.dirname, '..', 'public', 'data');
const SCALE = 0.01;
const metaPath = path.join(DATA, 'meta.json');
const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
const t = meta.terrain;
const src = fs.readFileSync(path.join(DATA, 'terrain.bin'));
const h = new Float32Array(src.buffer, src.byteOffset, src.byteLength / 4);
if (h.length !== t.nx * t.ny) throw new Error(`terrain.bin has ${h.length} samples, meta says ${t.nx}x${t.ny}`);

let min = Infinity;
for (const v of h) min = Math.min(min, v);
const offset = min;

export function encode(heights, nx, ny, offset, scale) {
  const out = new Uint16Array(nx * ny);
  for (let j = 0; j < ny; j++) {
    let prev = 0;
    for (let i = 0; i < nx; i++) {
      const q = Math.floor((heights[j * nx + i] - offset) / scale + 0.5); // = np.floor(x + 0.5) in build_terrain.py
      if (q < 0 || q > 65535) throw new Error(`height ${heights[j * nx + i]} out of the u16 range at ${i},${j}`);
      out[j * nx + i] = (q - prev) & 0xffff;
      prev = q;
    }
  }
  return out;
}

/** must match decodeTerrain() in src/data.ts */
export function decode(d, nx, ny, offset, scale) {
  const out = new Float32Array(nx * ny);
  for (let j = 0; j < ny; j++) {
    let q = 0;
    for (let i = 0, k = j * nx; i < nx; i++, k++) { q = (q + d[k]) & 0xffff; out[k] = offset + q * scale; }
  }
  return out;
}

const FILE = 'terrain.u16d.bin';
const outPath = path.join(DATA, FILE);
let enc;
if (process.argv.includes('--check')) {
  const b = fs.readFileSync(outPath);
  enc = new Uint16Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
} else {
  enc = encode(h, t.nx, t.ny, offset, SCALE);
  fs.writeFileSync(outPath, Buffer.from(enc.buffer));
  // keep every other terrain field; terrain.bin stays on disk for older clients
  // rewrite only the terrain block of meta.json; the other blocks keep the pipeline's formatting
  const terrain = { ...t, file: FILE, encoding: 'u16-delta', scale: SCALE, offset, float32File: 'terrain.bin' };
  const text = fs.readFileSync(metaPath, 'utf8');
  const block = JSON.stringify(terrain, null, 2).replace(/\n/g, '\n  ');
  const next = text.replace(/"terrain": \{[\s\S]*?\n {2}\}/, () => `"terrain": ${block}`);
  if (next === text) throw new Error('meta.json: terrain block not found');
  fs.writeFileSync(metaPath, next);
  meta.terrain = terrain;
}
const dec = decode(enc, t.nx, t.ny, meta.terrain.offset ?? offset, meta.terrain.scale ?? SCALE);
let maxErr = 0;
for (let k = 0; k < h.length; k++) maxErr = Math.max(maxErr, Math.abs(dec[k] - h[k]));
const raw = Buffer.from(enc.buffer, enc.byteOffset, enc.byteLength);
const gz = zlib.gzipSync(raw, { level: 9 }).length;
const gzF32 = zlib.gzipSync(src, { level: 9 }).length;
console.log(JSON.stringify({ file: FILE, bytes: raw.length, gzip9: gz, float32Gzip9: gzF32, maxAbsErr: maxErr, offset, scale: SCALE }));
