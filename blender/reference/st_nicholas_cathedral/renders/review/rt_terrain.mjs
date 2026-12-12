// Read-only: sample the runtime terrain (public/data/terrain.u16d.bin, decoded as src/data.ts) at stair feet / sills.
// node blender/reference/st_nicholas_cathedral/renders/review/rt_terrain.mjs
import fs from 'node:fs';
const meta = JSON.parse(fs.readFileSync('public/data/meta.json', 'utf8')); const t = meta.terrain;
const d = new Uint16Array(fs.readFileSync('public/data/' + t.file).buffer.slice(0)); const H = new Float32Array(t.nx * t.ny);
const sc = t.scale ?? 0.01, off = t.offset ?? t.min;
for (let j = 0; j < t.ny; j++) { let q = 0; for (let i = 0, k = j * t.nx; i < t.nx; i++, k++) { q = (q + d[k]) & 0xffff; H[k] = off + q * sc; } }
const TH = 5 * Math.PI / 180, C = Math.cos(TH), S = Math.sin(TH);
const W = (u, v) => [u * C - v * S, u * S + v * C];
function h(x, y) { const fx = (x - t.x0) / t.cell, fy = (y - t.y0) / t.cell; const i = Math.floor(fx), j = Math.floor(fy), tx = fx - i, ty = fy - j;
  const g = (a, b) => H[b * t.nx + a]; return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty; }
console.log('terrain', t.file, t.nx, t.ny, 'x0', t.x0, 'y0', t.y0, 'patches near?', (t.patches || []).filter(p => /nichol|dithridge|forbes/i.test(p)));
const pts = [
  ['portico foot axis (tread 4.877)', -402.1, -22.65], ['portico foot v-29.65 (tread 4.509)', -402.7, -29.65], ['portico foot v-15.65', -402.7, -15.65],
  ['portico under porch (6.9)', -396.0, -22.65],
  ['glass 419 foot (5.819)', -398.7, -7.4], ['glass 419 tread3 (6.152)', -397.8, -7.4], ['glass 419 landing (6.65)', -395.0, -7.4], ['glass 419 at door (6.65)', -393.0, -7.4],
  ['forbes side door sill 4.47', -390.6, -34.7], ['wing arch door sill 3.95', -366.8, -34.5], ['plank W sill 3.9', -362.6, -34.5], ['plank E sill 3.9', -359.7, -34.5],
  ['rear service sill 5.35', -358.6, -3.8], ['hall N door sill 6.59', -374.0, 34.3], ['hall E door sill 6.35', -358.7, 28.2],
];
for (const [n, u, v] of pts) { const [x, y] = W(u, v); console.log(n.padEnd(40), 'u', u, 'v', v, 'rt', h(x, y).toFixed(3)); }
