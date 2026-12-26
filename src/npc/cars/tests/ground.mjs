// The real ground for the headless tests: terrain, steps, ramps and bridge decks, as src/npc/index.ts puts it together
import assert from 'node:assert/strict';
import fs from 'node:fs';
import './drive.mjs'; // (its import hook)
const { Surface } = await import('../../nav.ts');

const data = (f) => new URL(`../../../../public/data/${f}`, import.meta.url), json = (f) => JSON.parse(fs.readFileSync(data(f), 'utf8'));
const T = json('meta.json').terrain, raw = fs.readFileSync(data(T.file)), H = new Float32Array(T.nx * T.ny);
assert.equal(T.encoding, 'u16-delta');
for (let j = 0, k = 0; j < T.ny; j++) for (let i = 0, q = 0; i < T.nx; i++, k++) { q = (q + raw.readUInt16LE(k * 2)) & 0xffff; H[k] = T.offset + q * T.scale; }
/** as Terrain.heightAt (src/terrain.ts, which Node cannot load) */
const terrainAt = (x, y) => {
  const fx = Math.min(Math.max((x - T.x0) / T.cell, 0), T.nx - 1.001), fy = Math.min(Math.max((y - T.y0) / T.cell, 0), T.ny - 1.001);
  const i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j, a = H[j * T.nx + i], b = H[j * T.nx + i + 1], c = H[(j + 1) * T.nx + i], e = H[(j + 1) * T.nx + i + 1];
  return u >= v ? a + (b - a) * u + (e - b) * v : a + (e - c) * u + (c - a) * v;
};
const land = json('landscape.json'), decks = json('bridges.json');
const surface = new Surface(terrainAt, land.steps, land.ramps, decks.bridges);
export const groundAt = (x, y, near) => surface.height(x, y, near);
