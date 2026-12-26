// node scripts/door-lights.mjs
// Writes src/render/doorLights.json: a light over every building entrance, from the doors the people walk to
// (public/data/npc_nav.json). [x, y (local m), way out (whole degrees from north), 1 = a home's porch]. Run again when the doors change.
import fs from 'node:fs';
const root = new URL('../', import.meta.url), read = (p) => JSON.parse(fs.readFileSync(new URL(p, root), 'utf8'));
const all = read('public/data/buildings.json'), buildings = all.buildings ?? all;
const byId = new Map(buildings.map((b) => [b.id, b]));
const inside = (ring, x, y) => {
  let c = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, ay] = ring[i], [bx, by] = ring[j];
    if ((ay > y) !== (by > y) && x < ax + ((bx - ax) * (y - ay)) / (by - ay)) c = !c;
  }
  return c;
};
const at = (x, y) => buildings.find((b) => b.parts.some((p) => inside(p.outer, x, y)));
let agree = 0, against = 0;
const out = read('public/data/npc_nav.json').spots.filter((s) => s.kind === 'door').map((s) => {
  const [x, y] = s.at, fx = Math.sin(s.heading), fy = Math.cos(s.heading);
  const behind = at(x - fx * 2, y - fy * 2), front = at(x + fx * 2, y + fy * 2);
  if (behind && !front) agree++; else if (front && !behind) against++;
  const home = /house|detached|apartment|dorm|resid|terrace/.test((byId.get(s.ref) ?? behind ?? front)?.type ?? '');
  return [+x.toFixed(1), +y.toFixed(1), Math.round((s.heading * 180) / Math.PI) % 360, home ? 1 : 0];
});
fs.writeFileSync(new URL('src/render/doorLights.json', root), `[\n${out.map((d) => JSON.stringify(d)).join(',\n')}\n]\n`);
console.log(`${out.length} doors, ${out.filter((d) => d[3]).length} of homes; ${agree} face away from their building, ${against} into it`);
