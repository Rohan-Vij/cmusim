// In-app screenshots and a walk check of the Fence, headless (SwiftShader; visual sanity, never fps):
//
//   node src/fence/test/shots.mjs [--port 5392] [--out <dir>]
//
// Starts its own Vite (stopped at the end), loads the full app at the Fence, installs the fence through its
// lazy chunk exactly as the integrator will (installFence(cmusim)), paints a demo (lettering, tags, drips) as
// ready strokes, then saves eye-level shots by day and night, and walks the player into the fence
// (player.update(1/30) steps) to check the collider. Holds a render-lock slot while the browser runs.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const port = Number(opt('port', '5392'));
const out = path.resolve(opt('out', path.join(os.tmpdir(), 'cmusim-fence-shots')));
fs.mkdirSync(out, { recursive: true });

// eye level on the gravel south of the fence, a little west of the middle, looking NNE along it
const VIEW = 'x=171.2&y=-310.6&heading=24&pitch=-3&nohud&weather=clear&date=2026-10-08';

/** demo painting, run in the page: returns the number of strokes */
const PAINT = async () => {
  const f = window.cmusim.fence;
  const L = f.layout;
  let n = 0;
  const op = (i, c, r, pts) => f.paint({ t: 's', id: `demo:${++n}`, i, c, r, p: pts.flatMap(([x, y]) => [Math.round(x * 4), Math.round(y * 4)]), ts: 0 });
  const rail = (bay, k) => L.islands.find((s) => s.kind === 'rail' && s.index === bay && s.rail === k);
  const post = (i) => L.islands.find((s) => s.kind === 'post' && s.index === i);
  // polyline font on a 4 × 6 grid
  const FONT = {
    C: [[[4, 5], [3, 6], [1, 6], [0, 5], [0, 1], [1, 0], [3, 0], [4, 1]]],
    M: [[[0, 0], [0, 6], [2, 3], [4, 6], [4, 0]]],
    U: [[[0, 6], [0, 1], [1, 0], [3, 0], [4, 1], [4, 6]]],
    S: [[[4, 5], [3, 6], [1, 6], [0, 5], [0, 4], [1, 3], [3, 3], [4, 2], [4, 1], [3, 0], [1, 0], [0, 1]]],
    I: [[[2, 0], [2, 6]], [[1, 6], [3, 6]], [[1, 0], [3, 0]]],
    T: [[[2, 0], [2, 6]], [[0, 6], [4, 6]]],
    A: [[[0, 0], [0, 4], [2, 6], [4, 4], [4, 0]], [[0, 3], [4, 3]]],
    R: [[[0, 0], [0, 6], [3, 6], [4, 5], [4, 4], [3, 3], [0, 3]], [[2, 3], [4, 0]]],
    N: [[[0, 0], [0, 6], [4, 0], [4, 6]]],
    '2': [[[0, 5], [1, 6], [3, 6], [4, 5], [4, 4], [0, 0], [4, 0]]],
    '6': [[[4, 5], [3, 6], [1, 6], [0, 5], [0, 1], [1, 0], [3, 0], [4, 1], [4, 2], [3, 3], [0, 3]]],
    H: [[[0, 0], [0, 6]], [[4, 0], [4, 6]], [[0, 3], [4, 3]]],
    E: [[[4, 6], [0, 6], [0, 0], [4, 0]], [[0, 3], [3, 3]]],
  };
  // densify a polyline (texels) so the spray samples are ~3 texels apart, like a steady hand
  const dense = (pl) => {
    const o = [];
    for (let k = 1; k < pl.length; k++) {
      const [ax, ay] = pl[k - 1], [bx, by] = pl[k], m = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / 3));
      for (let j = k === 1 ? 0 : 1; j <= m; j++) o.push([ax + ((bx - ax) * j) / m, ay + ((by - ay) * j) / m]);
    }
    return o;
  };
  /** text on the front (south) face of a rail bay: x0 texels from the island's left, u = grid unit */
  const text = (isl, s, x0, u, c, r) => {
    const yb = isl.y + isl.h * 0.115, ox = isl.x + x0;
    let x = ox;
    for (const ch of s) {
      if (ch === ' ') { x += u * 3.5; continue; }
      for (const pl of FONT[ch]) {
        const pts = dense(pl.map(([gx, gy]) => [x + gx * u, yb + gy * u]));
        for (let k = 0; k < pts.length; k += 60) op(isl.id, c, r, pts.slice(k, k + 62));
      }
      x += u * 6;
    }
  };
  const WHITE = 0xf4f3ef, RED = 0xc41230, GOLD = 0xf3c43a, BLACK = 0x161618;
  // big lettering over the middle bays, like a club's overnight paint job
  text(rail(1, 1), 'CMU', 40, 9, WHITE, 6);
  text(rail(2, 1), 'SIM', 50, 9, WHITE, 6);
  text(rail(1, 0), 'TARTANS', 20, 6.5, GOLD, 5);
  text(rail(2, 0), '26', 120, 9, RED, 6);
  // a red band sprayed round the middle posts (front half), lingering at the end: drips
  for (const i of [1, 2, 3, 4]) {
    const p = post(i);
    const y = p.y + p.h * 0.62;
    const pts = [];
    for (let k = 0; k <= 40; k++) pts.push([p.x + p.w * (0.26 + 0.48 * (k / 40)), y + Math.sin(k / 6) * 3]);
    for (let k = 0; k < 16; k++) pts.push(pts[pts.length - 1]);
    op(p.id, RED, 14, pts);
  }
  // tags and splatters on the west bay and the east end
  let s = 99;
  const rnd = () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296);
  const cols = [RED, GOLD, BLACK, 0x7a3fb0, 0xf07c1e, 0x19b3c8, WHITE];
  for (const [bay, k] of [[0, 0], [0, 1], [4, 1], [5, 0], [5, 1], [3, 0]]) {
    const isl = rail(bay, k);
    for (let j = 0; j < 5; j++) {
      const x = isl.x + 30 + rnd() * (isl.w - 60), y = isl.y + isl.h * (0.15 + rnd() * 0.2);
      const pts = [];
      let px = x, py = y;
      for (let q = 0; q < 18; q++) { px += (rnd() - 0.3) * 10; py += (rnd() - 0.5) * 5; pts.push([px, Math.max(isl.y + 2, Math.min(isl.y + isl.h - 2, py))]); }
      if (rnd() < 0.6) for (let q = 0; q < 14; q++) pts.push(pts[pts.length - 1]);
      op(isl.id, cols[Math.floor(rnd() * cols.length)], 5 + Math.floor(rnd() * 14), pts);
    }
  }
  f.atlas.update();
  return n;
};

async function startVite() {
  const vite = spawn(process.execPath, [path.join(ROOT, 'node_modules', 'vite', 'bin', 'vite.js'), '--port', String(port), '--strictPort'], { cwd: ROOT, stdio: ['ignore', 'pipe', 'pipe'] });
  vite.stdout.on('data', () => {}); vite.stderr.on('data', (d) => process.stderr.write(d));
  let exited = false;
  vite.on('exit', () => { exited = true; });
  for (let i = 0; i < 120 && !exited; i++) {
    // our own server (strictPort: a busy port makes it exit), serving this worktree
    try { const r = await fetch(`http://localhost:${port}/src/fence/test/fence.html`); if (r.ok && (await r.text()).includes('Fence test bench')) return vite; } catch { /* not yet */ }
    await new Promise((r) => setTimeout(r, 500));
  }
  vite.kill();
  throw new Error('vite did not start');
}

const owner = `fence-shots:${process.pid}`;
let vite = null, browser = null, code = 0;
try {
  vite = await startVite();
  console.log(`vite on :${port} (pid ${vite.pid})`);
  await acquire(owner);
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(`http://localhost:${port}/?${VIEW}&time=14:00`, { timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 900000 });
  await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
  const info = await page.evaluate(async () => {
    const t0 = performance.now();
    const programs0 = window.cmusim.renderer.info.programs.length;
    const m = await import('/src/fence/index.ts');
    const f = await m.installFence(window.cmusim, { input: true });
    window.cmusim.fence = f;
    const ms = performance.now() - t0;
    let tris = 0;
    f.mesh.geometry.index && (tris = f.mesh.geometry.index.count / 3);
    return { ms: Math.round(ms), tris, programsAdded: window.cmusim.renderer.info.programs.length - programs0, online: f.sync.online };
  });
  console.log('installed', info);
  const strokes = await page.evaluate(PAINT);
  console.log('demo strokes', strokes);
  const after = await page.evaluate(async () => { const p = window.cmusim.renderer.info.programs.length; await window.cmusim.ready(8); return window.cmusim.renderer.info.programs.length - p; });
  console.log('programs compiled while painting / rendering', after);
  const shot = async (name) => { const p = path.join(out, name); await page.screenshot({ path: p, timeout: 600000 }); console.log('saved', p); return p; };
  await shot('fence-day.png');
  // closer, looking at the lettering square-on
  await page.evaluate(() => { window.cmusim.teleport(173.4, -309.7, 16); window.cmusim.look(-6); });
  await page.evaluate(() => window.cmusim.ready(6));
  await shot('fence-day-close.png');
  // the spray can in hand, aiming at the fence (cursor ring on the rail)
  await page.evaluate(() => {
    const f = window.cmusim.fence;
    f.tool.setEquipped(true);
    f.tool.setColor(0xf3c43a);
    window.cmusim.teleport(174.1, -307.9, 16); window.cmusim.look(-28);
    f.update(1 / 30);
  });
  await page.evaluate(() => window.cmusim.ready(4));
  await shot('fence-spraycan.png');
  await page.evaluate(() => { window.cmusim.fence.tool.setEquipped(false); window.cmusim.fence.update(1 / 30); });
  // night, from the first viewpoint
  await page.evaluate(() => { window.cmusim.atmosphere.setTime('21:15'); window.cmusim.teleport(171.2, -310.6, 24); window.cmusim.look(-3); });
  await page.evaluate(() => window.cmusim.ready(12));
  await shot('fence-night.png');
  // walk into the fence from the south: the collider must stop the player
  const walk = await page.evaluate(async () => {
    const api = window.cmusim, f = api.fence;
    api.atmosphere.setTime('14:00');
    api.teleport(174.0, -309.0, 15);
    await new Promise((r) => setTimeout(r, 1500)); // the BVH of the new body builds synchronously; let it settle
    dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW' }));
    dispatchEvent(new KeyboardEvent('keydown', { code: 'ShiftLeft' }));
    for (let k = 0; k < 150; k++) api.player.update(1 / 30);
    dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW' }));
    dispatchEvent(new KeyboardEvent('keyup', { code: 'ShiftLeft' }));
    const [x, y] = api.player.local();
    // signed distance from the fence's centre line (positive = south side)
    const b = (f.placement.bearing * Math.PI) / 180, [cx, cy] = f.placement.center;
    const side = (x - cx) * Math.cos(b) - (y - cy) * Math.sin(b);
    return { x: +x.toFixed(2), y: +y.toFixed(2), sideDist: +side.toFixed(2) };
  });
  console.log('walk', walk, walk.sideDist > 0.3 ? 'stopped by the fence' : 'WALKED THROUGH');
  if (!(walk.sideDist > 0.3)) code = 1;
  if (errors.length) { console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  ')); }
} catch (e) {
  console.log('shots failed:', e?.stack ?? e);
  code = 1;
} finally {
  await browser?.close().catch(() => {});
  release(owner);
  if (vite) { vite.kill(); console.log(`vite (pid ${vite.pid}) stopped`); }
}
process.exit(code);
