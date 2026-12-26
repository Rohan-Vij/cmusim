// Do the vehicles fit where the traffic drives? Moves the real footprint of a car, a box truck, a bus and an articulated
// bus along every lane and turn of the road network and casts rays along the sides of the body, at bumper, window and roof
// height, against the running app's collision world (buildings, heroes, walls, trunks). Bridges pass overhead: the rays stay
// between the road and the roof.
//   npm run build && node scripts/npc-fit.mjs [--dist dist] [--out file.json] [--write]
//   node scripts/npc-fit.mjs --from file.json --write        (the table from an earlier run)
// --write: src/npc/cars/clearance.ts, the size limits the traffic keeps to.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';
import { TYPES } from '../src/npc/cars/tests/drive.mjs';
import { groundAt } from '../src/npc/cars/tests/ground.mjs';
const { buildNetwork } = await import('../src/npc/cars/tracks.ts');
const { heights } = await import('../src/npc/cars/heights.ts');
const { Traffic } = await import('../src/npc/cars/sim.ts');
const { footprint } = await import('../src/npc/cars/pose.ts');

const opt = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; };
const nav = JSON.parse(fs.readFileSync('public/data/npc_nav.json', 'utf8'));
// --check: with the table in force, each vehicle only where it is let: nothing may be left. Else without any table
const check = process.argv.includes('--check');
const net = check ? buildNetwork(nav) : buildNetwork(nav, { count: [0, 0], lanes: {}, turns: {}, from: {}, shift: {} });
for (const _ of heights(net.tracks, groundAt));
const sim = new Traffic({ nav, net, types: TYPES, signals: null, seed: 1 });

/** cutting this deep (m) counts as driving through; less is a brush with a kerbside pole or hedge */
const DEEP = 0.3;
function write(hits) {
  const size = { sedan: 1, boxtruck: 2, bus: 3, articbus: 4 }, lanes = {}, turns = {}, from = {};
  // bridges pass over or under; a tree standing in the road is the tree data's fault, and only long vehicles in a bend avoid it
  const solid = hits.filter(([, lane, type, , , , , what, , deep]) => deep > DEEP && !/^bridges/.test(what) && !(what === 'trunk' && (lane || size[type] < 3)));
  // around what stands at the kerb (trees in the roadway too), where a step aside of 1.2 m does it
  const shift = {}, sedan = TYPES.find((t) => t.id === 'sedan').length;
  const near = Map.groupBy(hits.filter((h) => h[1] && h[2] === 'sedan' && !/^bridges/.test(h[7])), (h) => h[0]);
  const clusters = (list) => { const out = []; for (const h of [...list].sort((a, b) => a[3] - b[3])) { const c = out.at(-1); if (c && h[3] - c.at(-1)[3] < 12) c.push(h); else out.push([h]); } return out; };
  const around = new Map(); // lane -> stretches dealt with
  for (const [id, list] of near) {
    const t = net.lanes.find((q) => q.id === id);
    for (const c of clusters(list)) {
      const by = c.reduce((m, h) => (Math.abs(h[10]) > Math.abs(m) ? h[10] : m), 0), s0 = c[0][3] - sedan, s1 = c.at(-1)[3];
      if (!c.every((h) => h[10] && Math.sign(h[10]) === Math.sign(by)) || Math.abs(by) > 1.2 || Math.abs(by) < Math.max(...c.map((h) => h[9])) || s0 < 16 || s1 > t.len - 16) continue;
      (shift[id] ??= []).push([Math.round(s0), Math.round(s1), by]);
      (around.get(id) ?? around.set(id, []).get(id)).push([s0 - 8, s1 + 12]);
    }
  }
  const handled = (h) => h[2] === 'sedan' && h[1] && around.get(h[0])?.some(([a, b]) => h[3] > a && h[3] < b);
  const cars = Map.groupBy(solid.filter((h) => h[1] && h[2] === 'sedan' && !handled(h)), (h) => h[0]);
  for (const [id, list] of cars) { // a building over the way in from the map's edge: start behind it
    const l = nav.lanes[id], t = net.lanes.find((q) => q.id === id), c = clusters(list), end = c[0].at(-1)[3];
    if (l.edgeIn && t.len - end > 25) from[id] = Math.ceil(end + 1);
  }
  for (const h of solid) {
    const [id, lane, type, at] = h;
    if (handled(h) || (lane && from[id] && at < from[id] + 20)) continue;
    const out = lane ? lanes : turns;
    out[id] = Math.min(out[id] ?? 4, size[type] - 1);
  }
  const text = fs.readFileSync('src/npc/cars/clearance.ts', 'utf8');
  fs.writeFileSync('src/npc/cars/clearance.ts', text.replace(/CLEARANCE: Clearance = .*;/, `CLEARANCE: Clearance = ${JSON.stringify({ count: [nav.lanes.length, nav.turns.length], lanes, turns, from, shift }).replace(/"/g, '').replace(/([:,])/g, '$1 ')};`));
  console.log(`clearance.ts: ${Object.keys(lanes).length} lanes and ${Object.keys(turns).length} turns limited, ${Object.keys(from).length} lanes start later, ${Object.keys(shift).length} led around something`);
}
if (opt('from')) { write(JSON.parse(fs.readFileSync(opt('from'), 'utf8'))); process.exit(0); }

const tasks = []; // [track, type, x, y, ax, ay, hl, hw, z rear, z front, height] per box
const box = new Float64Array(12);
for (const id of ['sedan', 'boxtruck', 'bus', 'articbus']) {
  const type = TYPES.find((t) => t.id === id);
  for (const t of net.tracks) {
    if (check && !(t.isLane ? sim.goes(type, t) : sim.suits(type, t) && sim.goes(type, t.to) && sim.goes(type, t.from))) continue;
    const from = t.isLane ? null : t.from, to = t.isLane ? null : t.to, on = t.isLane ? [t] : [to, t, from]; // front first, as the simulation keeps them
    const start = t.isLane ? 0 : from.len, on0 = t.isLane ? [0] : [from.len + t.len, from.len, 0];
    const end = start + t.len + (t.isLane ? 0 : Math.min(to.len, type.length + 2));
    const c = { type, on, on0, odo: 0, lat: 0, latOdo: -1, latFrom: 0, latLen: 1, route: [], front: on[0], s: 0 };
    for (let odo = start + (t.isLane ? Math.min(type.length, t.len) : 0); odo <= end; odo += t.isLane ? 2 : 0.75) {
      c.odo = odo;
      const n = footprint(sim, c, box, 0);
      // (the middle of the body follows the path: anything else would be measuring some other place)
      if (odo >= type.length && odo - type.length > 0.1 && Math.min(...on.map((r) => { let b = Infinity; for (let i = 0; i < r.n; i++) b = Math.min(b, Math.hypot(r.x[i] - box[0], r.y[i] - box[1])); return b; })) > 3) throw new Error(`${id} left the path of ${t.isLane ? 'lane' : 'turn'} ${t.id} at ${odo - start} m`);
      for (let q = 0; q < n; q++) {
        const o = q * 6, back = q ? type.joint : 0, len = box[o + 4] * 2;
        tasks.push([t.id, t.isLane ? 1 : 0, id, ...[0, 1, 2, 3, 4, 5].map((k) => +box[o + k].toFixed(3)), +sim.heightAt(c, back + len).toFixed(2), +sim.heightAt(c, back).toFixed(2), type.height, +(odo - start).toFixed(1)]);
      }
    }
  }
}
console.log(`${tasks.length} poses`);
if (process.argv.includes('--poses')) process.exit(0);

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.png': 'image/png' };
const root = path.resolve(opt('dist', 'dist'));
const server = http.createServer((q, s) => {
  let p = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname));
  if (!p.startsWith(root)) return s.writeHead(403).end();
  if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html');
  if (!fs.existsSync(p)) return s.writeHead(404).end();
  s.writeHead(200, { 'content-type': MIME[path.extname(p)] ?? 'application/octet-stream' });
  fs.createReadStream(p).pipe(s);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const owner = `npc-fit:${process.pid}`;
process.on('exit', () => release(owner));
await acquire(owner, { timeout: 3600 });
let browser, code = 0;
const quit = async (c) => { await Promise.race([browser?.close().catch(() => {}), new Promise((r) => setTimeout(r, 4000))]); release(owner); server.close(); process.exit(c); };
setTimeout(() => { console.log('deadline'); void quit(2); }, 280000);
try {
  browser = await chromium.launch({ headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
  page.on('pageerror', (e) => console.log('page error:', String(e).slice(0, 300)));
  await page.goto(`http://127.0.0.1:${server.address().port}/?quality=low&nohud&live=0&npc=off`, { waitUntil: 'load', timeout: 60000 });
  await page.waitForFunction(() => window.cmusim?.player?.motor?.world?.collider?.stats?.().bodies > 0, null, { timeout: 90000, polling: 500 });
  let last = -1, st;
  for (let i = 0; i < 40; i++) { // until the streaming has settled
    await page.waitForTimeout(3000);
    st = await page.evaluate(() => window.cmusim.player.motor.world.collider.stats());
    if (!st.pending && st.tris === last) break;
    last = st.tris;
  }
  console.log(`collision world: ${st.bodies} bodies, ${st.tris} triangles, ${st.pending} pending`);
  const hits = [];
  for (let i = 0; i < tasks.length; i += 20000) hits.push(...await page.evaluate((list) => {
    const w = window.cmusim.player.motor.world, V = window.cmusim.camera.position.constructor, o = new V(), d = new V();
    const out = { point: new V(), normal: new V(), distance: 0, object: undefined }, keep = [w.trunks, w.boxes, w.heightAt], hits = [];
    w.trunks = null; w.boxes = null; w.heightAt = () => -1e6;
    for (const t of list) {
      const [id, lane, type, x, y, ax, ay, hl, hw, z0, z1, H, at] = t;
      /** what a body of half width `half` touches here, or null */
      const cast = (half, side = 0) => {
        const P = [[-hl, -half], [hl, -half], [hl, half], [-hl, half]].map(([u, v]) => [x + ax * u - ay * v + ay * side, y + ay * u + ax * v - ax * side, u > 0 ? z1 : z0]);
        for (const h of H > 2.5 ? [0.7, 1.6, H - 0.15] : [0.7, H - 0.15]) for (const [a, b] of [[0, 1], [1, 2], [2, 3], [3, 0], [0, 2], [1, 3]]) {
          const A = P[a], B = P[b], dx = B[0] - A[0], dy = B[1] - A[1], dz = B[2] - A[2], l = Math.hypot(dx, dy, dz);
          o.set(A[0], A[2] + h, -A[1]); d.set(dx / l, dz / l, -dy / l);
          out.object = undefined;
          if (w.raycast(o, d, l, out)) return [out.object?.name || out.object?.parent?.name || 'mesh', h];
          if (h < 2) { const q = keep[0]?.raycast2D(A[0], A[1], dx, dy, Math.hypot(dx, dy)) ?? -1; if (q >= 0) return ['trunk', h]; }
        }
        return null;
      };
      const hit = cast(hw);
      if (!hit) continue;
      // how much narrower it would have to be to pass (m each side)
      let less = 0.1;
      while (less < hw && cast(Math.max(0.02, hw - less))) less += 0.1;
      // or how far aside (m, + right)
      let aside = 0;
      for (let k = 1; k <= 7 && !aside; k++) for (const e of [k * 0.2, -k * 0.2]) if (!aside && !cast(hw + 0.12, e)) aside = e;
      hits.push([id, lane, type, at, Math.round(x), Math.round(y), +z1.toFixed(1), ...hit, +less.toFixed(1), +aside.toFixed(1)]);
    }
    [w.trunks, w.boxes, w.heightAt] = keep;
    return hits;
  }, tasks.slice(i, i + 20000)));
  const by = new Map();
  for (const h of hits) { const k = `${h[1] ? 'lane' : 'turn'} ${h[0]}`; const e = by.get(k) ?? by.set(k, {}).get(k); (e[h[2]] ??= []).push(h); }
  for (const [k, e] of by) {
    const id = +k.split(' ')[1], t = net.tracks.find((q) => q.id === id && q.isLane === k.startsWith('lane'));
    console.log(k, t.isLane ? nav.lanes[id].road : `${t.kind} ${t.from.id}>${t.to.id} r ${t.rmin.toFixed(1)}`, Object.entries(e).map(([ty, l]) => `${ty} x${l.length} deep ${Math.max(...l.map((q) => q[9]))} at ${l[0][4]},${l[0][5]} (${l[0][3]} m, h ${l[0][8]}) ${[...new Set(l.map((q) => q[7]))].slice(0, 3).join('/')}`).join(' | '));
  }
  if (process.argv.includes('--write')) write(hits);
  if (opt('out')) fs.writeFileSync(opt('out'), JSON.stringify(hits));
  console.log(`${by.size} lanes and turns touch something`);
} catch (e) { console.log('failed:', String(e).slice(0, 600)); code = 1; }
await quit(code);
