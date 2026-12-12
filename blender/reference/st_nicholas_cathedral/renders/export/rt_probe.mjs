// Read-only: sample the runtime terrain (public/data/terrain.u16d.bin, as src/data.ts) at plan (u, v) points.
// node blender/reference/st_nicholas_cathedral/renders/export/rt_probe.mjs u,v [u,v ...]
import fs from 'node:fs';
const meta = JSON.parse(fs.readFileSync('public/data/meta.json', 'utf8')); const t = meta.terrain;
const d = new Uint16Array(fs.readFileSync('public/data/' + t.file).buffer.slice(0)); const H = new Float32Array(t.nx * t.ny);
const sc = t.scale ?? 0.01, off = t.offset ?? t.min;
for (let j = 0; j < t.ny; j++) { let q = 0; for (let i = 0, k = j * t.nx; i < t.nx; i++, k++) { q = (q + d[k]) & 0xffff; H[k] = off + q * sc; } }
const TH = 5 * Math.PI / 180, C = Math.cos(TH), S = Math.sin(TH);
const W = (u, v) => [u * C - v * S, u * S + v * C];
function h(x, y) { const fx = (x - t.x0) / t.cell, fy = (y - t.y0) / t.cell; const i = Math.floor(fx), j = Math.floor(fy), tx = fx - i, ty = fy - j;
  const g = (a, b) => H[b * t.nx + a]; return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty; }
for (const a of process.argv.slice(2)) { const [u, v] = a.split(',').map(Number); console.log(`u ${u} v ${v} rt ${h(...W(u, v)).toFixed(3)}`); }
