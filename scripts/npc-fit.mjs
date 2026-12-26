// Do the vehicles fit where the traffic drives? Moves the real footprint of a car, a box truck, a bus and an articulated
// bus along every lane and turn of the road network and casts rays along the sides of the body, at bumper, window and roof
// height, against the running app's collision world (buildings, heroes, walls, trunks). Bridges pass overhead: the rays stay
// between the road and the roof.
//   npm run build && node scripts/npc-fit.mjs [--dist dist] [--out file.json]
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
const net = buildNetwork(nav);
for (const _ of heights(net.tracks, groundAt));
const sim = new Traffic({ nav, net, types: TYPES, signals: null, seed: 1 });

const tasks = []; // [track, type, x, y, ax, ay, hl, hw, z rear, z front, height] per box
const box = new Float64Array(12);
for (const id of ['sedan', 'boxtruck', 'bus', 'articbus']) {
  const type = TYPES.find((t) => t.id === id);
  for (const t of net.tracks) {
    const from = t.isLane ? null : t.from, to = t.isLane ? null : t.to, on = t.isLane ? [t] : [from, t, to];
    const start = t.isLane ? 0 : from.len, on0 = t.isLane ? [0] : [0, from.len, from.len + t.len];
    const end = start + t.len + (t.isLane ? 0 : Math.min(to.len, type.length + 2));
    const c = { type, on, on0, odo: 0, lat: 0, latOdo: -1, latFrom: 0, latLen: 1, route: [], front: on[on.length - 1], s: 0 };
    for (let odo = start + (t.isLane ? Math.min(type.length, t.len) : 0); odo <= end; odo += t.isLane ? 2 : 0.75) {
      c.odo = odo;
      const n = footprint(sim, c, box, 0);
      for (let q = 0; q < n; q++) {
        const o = q * 6, back = q ? type.joint : 0, len = box[o + 4] * 2;
        tasks.push([t.id, t.isLane ? 1 : 0, id, ...[0, 1, 2, 3, 4, 5].map((k) => +box[o + k].toFixed(3)), +sim.heightAt(c, back + len).toFixed(2), +sim.heightAt(c, back).toFixed(2), type.height, +(odo - start).toFixed(1)]);
      }
    }
  }
}
console.log(`${tasks.length} poses`);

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
      const P = [[-hl, -hw], [hl, -hw], [hl, hw], [-hl, hw]].map(([u, v]) => [x + ax * u - ay * v, y + ay * u + ax * v, u > 0 ? z1 : z0]);
      let hit = null;
      for (const h of H > 2.5 ? [0.7, 1.6, H - 0.15] : [0.7, H - 0.15]) for (const [a, b] of [[0, 1], [1, 2], [2, 3], [3, 0], [0, 2], [1, 3]]) {
        if (hit) break;
        const A = P[a], B = P[b], dx = B[0] - A[0], dy = B[1] - A[1], dz = B[2] - A[2], l = Math.hypot(dx, dy, dz);
        o.set(A[0], A[2] + h, -A[1]); d.set(dx / l, dz / l, -dy / l);
        out.object = undefined;
        if (w.raycast(o, d, l, out)) hit = [out.object?.name || out.object?.parent?.name || 'mesh', h];
        else if (h < 2) { const q = keep[0]?.raycast2D(A[0], A[1], dx, dy, Math.hypot(dx, dy)) ?? -1; if (q >= 0) hit = ['trunk', h]; }
      }
      if (hit) hits.push([id, lane, type, at, Math.round(x), Math.round(y), +z1.toFixed(1), ...hit]);
    }
    [w.trunks, w.boxes, w.heightAt] = keep;
    return hits;
  }, tasks.slice(i, i + 20000)));
  const by = new Map();
  for (const h of hits) { const k = `${h[1] ? 'lane' : 'turn'} ${h[0]}`; const e = by.get(k) ?? by.set(k, {}).get(k); (e[h[2]] ??= []).push(h); }
  for (const [k, e] of by) {
    const id = +k.split(' ')[1], t = net.tracks.find((q) => q.id === id && q.isLane === k.startsWith('lane'));
    console.log(k, t.isLane ? nav.lanes[id].road : `${t.kind} ${t.from.id}>${t.to.id} r ${t.rmin.toFixed(1)}`, Object.entries(e).map(([ty, l]) => `${ty} x${l.length} at ${l[0][4]},${l[0][5]} (${l[0][3]} m, h ${l[0][8]}) ${[...new Set(l.map((q) => q[7]))].slice(0, 3).join('/')}`).join(' | '));
  }
  if (opt('out')) fs.writeFileSync(opt('out'), JSON.stringify(hits));
  console.log(`${by.size} lanes and turns touch something`);
} catch (e) { console.log('failed:', String(e).slice(0, 600)); code = 1; }
await quit(code);
