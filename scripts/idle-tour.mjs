// Validates the sit-and-watch tour (data/idle_tour.json, played by src/idle/index.ts) against the map data: every
// shot's camera path, sampled at 30 Hz exactly as the app plays it (src/idle/shots.ts bakeShot), must stay
//   - above the terrain (terrain.u16d.bin decoded as src/terrain.ts heightAt() answers it) by CLEAR m,
//   - out of every building part (public/data/buildings.json footprints, procedural and hero alike) by H_PAD m
//     sideways or V_PAD m over its top,
//   - out of every tree crown (public/data/trees.json, the ellipsoids of src/avatar/crowns.ts grown by CROWN_PAD m)
//     and clear of the trunks,
//   - inside the map, looking at a point inside the map.
// No browser: the TypeScript loads through Vite's SSR loader (nothing listens on a port). The app-side check against
// the real colliders (hero collision proxies, walls, bridges, sculptures) is cmusim.idle.validate() (src/idle/index.ts).
//
//   node scripts/idle-tour.mjs [--verbose] [--shot <id>] [--ground x,y]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';
import { loadTerrain } from './bridge-joins.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (n) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : null; };
const readJson = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const CLEAR = 1.2, H_PAD = 2.5, V_PAD = 3, CROWN_PAD = 1.2, TRUNK_PAD = 1.0, EDGE = 60;

const terrain = loadTerrain();
const ground = (x, y) => terrain.at(x, y);
if (opt('ground')) {
  for (const p of opt('ground').split(';')) { const [x, y] = p.split(',').map(Number); console.log(`ground ${x},${y}: ${ground(x, y).toFixed(2)}`); }
  process.exit(0);
}

// ---------------------------------------------------------------- buildings: one record per part, with its bbox
const parts = [];
for (const b of readJson('public/data/buildings.json').buildings) {
  for (const p of b.parts ?? []) {
    if (!p.outer?.length) continue;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const [x, y] of p.outer) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
    parts.push({ name: b.name || b.id, outer: p.outer, holes: p.holes ?? [], top: p.top, bottom: p.bottom ?? -50, x0, y0, x1, y1 });
  }
}
const segDist = (px, py, ax, ay, bx, by) => {
  const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
  const t = l2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
};
/** signed distance to a ring: negative inside */
function ringDist(ring, x, y) {
  let inside = false, d = Infinity;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
    d = Math.min(d, segDist(x, y, xi, yi, xj, yj));
  }
  return inside ? -d : d;
}
function buildingHit(x, y, z) {
  let worst = null;
  for (const p of parts) {
    if (x < p.x0 - H_PAD || x > p.x1 + H_PAD || y < p.y0 - H_PAD || y > p.y1 + H_PAD) continue;
    if (z > p.top + V_PAD || z < p.bottom - 1) continue;
    const d = ringDist(p.outer, x, y);
    if (d > H_PAD) continue;
    // in a courtyard, clear of its walls
    if (d < 0 && p.holes.some((h) => ringDist(h, x, y) < -H_PAD)) continue;
    const over = z - p.top;
    if (!worst || d < worst.d) worst = { name: p.name, d, over };
  }
  return worst;
}

// ---------------------------------------------------------------- trees (src/avatar/crowns.ts proportions)
const trees = (() => { const t = readJson('public/data/trees.json'); return Array.isArray(t) ? t : t.trees; })()
  .filter((t) => Number.isFinite(t.x) && Number.isFinite(t.y) && (t.h ?? 0) > 0);
const CELL = 16, treeCells = new Map();
for (const t of trees) {
  const r = Math.max(t.r ?? 2, 1) + CROWN_PAD + 1;
  for (let i = Math.floor((t.x - r) / CELL); i <= Math.floor((t.x + r) / CELL); i++)
    for (let j = Math.floor((t.y - r) / CELL); j <= Math.floor((t.y + r) / CELL); j++) {
      const k = `${i},${j}`;
      (treeCells.get(k) ?? treeCells.set(k, []).get(k)).push(t);
    }
}
function treeHit(x, y, z) {
  for (const t of treeCells.get(`${Math.floor(x / CELL)},${Math.floor(y / CELL)}`) ?? []) {
    const base = t.z ?? ground(t.x, t.y), h = t.h, r = t.r ?? 2;
    const rh = r * 0.9 + CROWN_PAD, rv = h * 0.3 + CROWN_PAD, cz = base + h * 0.675;
    const dx = (x - t.x) / rh, dy = (y - t.y) / rh, dz = (z - cz) / rv;
    if (dx * dx + dy * dy + dz * dz < 1) return `crown of ${t.id} (${t.species ?? t.kind ?? 'tree'}, ${h.toFixed(0)} m)`;
    if (Math.hypot(x - t.x, y - t.y) < TRUNK_PAD + 0.3 && z < cz) return `trunk of ${t.id}`;
  }
  return null;
}

// ---------------------------------------------------------------- shots
const vite = await createServer({ root: ROOT, logLevel: 'error', configFile: false, cacheDir: path.join(os.tmpdir(), 'cmusim-idle-tour-vite'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] } });
let code = 0;
try {
  const S = await vite.ssrLoadModule('/src/idle/shots.ts');
  const places = readJson('public/data/places.json');
  const shots = S.resolveTour(readJson('data/idle_tour.json'), {
    ground,
    place: (n) => places.viewpoints?.[n] ?? null,
    bounds: terrain.bounds,
  });
  const only = opt('shot');
  const b = terrain.bounds;
  const outside = (x, y, m) => x < b.x0 + m || x > b.x1 - m || y < b.y0 + m || y > b.y1 - m;
  const table = new Float32Array(20 * S.BAKE_HZ * S.STRIDE);
  let bad = 0, total = 0;
  const kinds = {};
  for (const shot of shots) {
    if (only && shot.id !== only) continue;
    kinds[shot.kind] = (kinds[shot.kind] ?? 0) + 1;
    total += shot.duration;
    const n = S.bakeShot(shot, table);
    const fails = [];
    let minClear = Infinity, minBld = Infinity, maxSpeed = 0, maxTurn = 0, len = 0;
    for (let i = 0; i < n; i++) {
      const o = i * S.STRIDE;
      const x = table[o], z = table[o + 1], y = -table[o + 2];
      const lx = table[o + 3], ly = -table[o + 5];
      const t = (i / S.BAKE_HZ).toFixed(1);
      const g = ground(x, y);
      minClear = Math.min(minClear, z - g);
      if (z - g < CLEAR) fails.push(`t=${t}: ${(z - g).toFixed(2)} m over the terrain at (${x.toFixed(1)}, ${y.toFixed(1)})`);
      const bh = buildingHit(x, y, z);
      if (bh) fails.push(`t=${t}: ${bh.d < 0 ? 'inside' : `${bh.d.toFixed(1)} m from`} ${bh.name} at (${x.toFixed(1)}, ${y.toFixed(1)}, z ${z.toFixed(1)}; ${bh.over.toFixed(1)} m over its top)`);
      const th = treeHit(x, y, z);
      if (th) fails.push(`t=${t}: in the ${th} at (${x.toFixed(1)}, ${y.toFixed(1)}, z ${z.toFixed(1)})`);
      if (outside(x, y, EDGE)) fails.push(`t=${t}: camera within ${EDGE} m of the map edge`);
      if (outside(lx, ly, 0)) fails.push(`t=${t}: looks at a point off the map`);
      for (const p of parts) if (x > p.x0 - 30 && x < p.x1 + 30 && y > p.y0 - 30 && y < p.y1 + 30 && z < p.top + 10) minBld = Math.min(minBld, Math.max(0, ringDist(p.outer, x, y)));
      if (i) {
        const q = o - S.STRIDE;
        const step = Math.hypot(table[o] - table[q], table[o + 1] - table[q + 1], table[o + 2] - table[q + 2]);
        len += step;
        maxSpeed = Math.max(maxSpeed, step * S.BAKE_HZ);
        const a1 = Math.atan2(table[q + 3] - table[q], table[q + 5] - table[q + 2]), a2 = Math.atan2(lx - x, table[o + 5] - table[o + 2]);
        let da = Math.abs(a2 - a1); if (da > Math.PI) da = 2 * Math.PI - da;
        maxTurn = Math.max(maxTurn, (da * 180) / Math.PI * S.BAKE_HZ);
      }
    }
    const ok = !fails.length;
    if (!ok) bad++;
    console.log(`${ok ? '  ok ' : ' FAIL'} ${shot.id.padEnd(26)} ${shot.kind.padEnd(7)} ${shot.duration.toFixed(0).padStart(2)} s  ${len.toFixed(0).padStart(4)} m  ` +
      `top ${maxSpeed.toFixed(1).padStart(4)} m/s ${maxTurn.toFixed(1).padStart(4)} deg/s  terrain +${minClear.toFixed(1)} m  walls ${minBld === Infinity ? '-' : `${minBld.toFixed(1)} m`}`);
    const show = args.includes('--verbose') ? fails : fails.slice(0, 4);
    for (const f of show) console.log(`        ${f}`);
    if (fails.length > show.length) console.log(`        ... ${fails.length - show.length} more`);
  }
  console.log(`${shots.length} shots (${Object.entries(kinds).map(([k, v]) => `${v} ${k}`).join(', ')}), ${(total / 60).toFixed(1)} min a loop; ${bad ? `${bad} FAIL` : 'all clear'}`);
  if (bad) code = 1;
} catch (e) {
  console.log(`idle tour: ${e.message}`);
  code = 1;
} finally {
  await vite.close();
}
process.exit(code);
