// Browser test of the Fence (GPU atlas + sync + the real server key), headless Chromium (SwiftShader):
//
//   node src/fence/test/browser.test.mjs [--port 5391]
//
// Starts its own Vite on the port (stopped at the end), holds a render-lock slot, and runs the mock
// multiplayer registry (server/keys/fence.mock.mjs) with the real FenceStore in this process. Pages talk to it
// through Playwright bindings. Checks:
//   1. two pages painting at once (tool sampling + ready strokes) end with bit-identical GPU atlases;
//   2. the GPU splat shader matches the CPU rasterizer (core.ts) replaying the same strokes (8-bit rounding);
//   3. a late joiner (server snapshot PNG + recent strokes) matches the live pages within rounding;
//   4. a server restart: a new page on the restarted store matches too;
//   5. offline (?offline): painting works locally, no errors.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { register } from '../../../server/keys/fence.mjs';
import { MockRegistry } from '../../../server/keys/fence.mock.mjs';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const args = process.argv.slice(2);
const port = Number(args[args.indexOf('--port') + 1] || 5391) || 5391;
const results = [];
const check = (name, ok, detail) => { results.push({ name, ok, detail }); console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? `  ${JSON.stringify(detail)}` : ''}`); };

async function startVite() {
  const vite = spawn(process.execPath, [path.join(path.dirname(createRequire(import.meta.url).resolve('vite/package.json')), 'bin', 'vite.js'), '--port', String(port), '--strictPort'], { cwd: ROOT, stdio: ['ignore', 'pipe', 'pipe'] });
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

const owner = `fence-browser:${process.pid}`;
let vite = null, browser = null, store = null;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fence-browser-'));
try {
  vite = await startVite();
  console.log(`vite on :${port} (pid ${vite.pid})`);
  await acquire(owner);
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

  let reg = new MockRegistry();
  store = register(reg, { dir, now: () => reg.now, snapOps: 30, log: () => {} });
  const errors = [];

  /** a page connected to the registry as client `id` */
  async function openPage(id, query = '') {
    const page = await browser.newPage({ viewport: { width: 800, height: 450 } });
    page.on('pageerror', (e) => errors.push(`${id}: ${e}`));
    page.on('console', (m) => { if (m.type() === 'error') errors.push(`${id}: ${m.text()}`); });
    let chain = Promise.resolve();
    const deliver = (v, op) => { chain = chain.then(() => page.evaluate(([v, op]) => window.__fenceDeliver?.(v, op), [v ?? null, op ?? null])).catch((e) => errors.push(String(e))); };
    let client = null;
    if (!query.includes('offline')) {
      client = reg.connect(id, deliver);
      await page.exposeBinding('fenceSend', (_src, op) => reg.receive(client, 'fence', op));
    }
    await page.goto(`http://localhost:${port}/src/fence/test/fence.html?author=${id}${query}`, { timeout: 300000 });
    await page.waitForFunction(() => window.fenceReady || window.fenceError, null, { timeout: 300000 });
    const err = await page.evaluate(() => window.fenceError);
    if (err) throw new Error(err);
    if (client) deliver(reg.keys.get('fence').state, null); // the join: full value
    return { page, client, settle: () => chain };
  }
  const state = (p) => p.page.evaluate(() => window.fenceTest.state());
  const waitFor = async (p, fn, what) => {
    for (let i = 0; i < 600; i++) { const s = await state(p); if (fn(s)) return s; await new Promise((r) => setTimeout(r, 100)); }
    throw new Error(`timeout waiting for ${what}: ${JSON.stringify(await state(p))}`);
  };

  const A = await openPage('alice'), B = await openPage('bob');
  await waitFor(A, (s) => s.online, 'alice online');
  await waitFor(B, (s) => s.online, 'bob online');

  // paint: interleaved, partly through the tool (sampling + limiter + flush), partly ready strokes
  const layout = store.layout;
  let seed = 12345;
  const rnd = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  let n = 0;
  const strokeOp = (who) => {
    const isl = layout.islands[Math.floor(rnd() * layout.islands.length)];
    const r = 5 + Math.floor(rnd() * 22);
    let x = isl.x + r + rnd() * (isl.w - 2 * r), y = isl.y + r + rnd() * (isl.h - 2 * r);
    const p = [];
    const len = 3 + Math.floor(rnd() * 14);
    for (let k = 0; k < len; k++) {
      x = Math.min(isl.x + isl.w - 1, Math.max(isl.x + 1, x + (rnd() - 0.4) * 18));
      y = Math.min(isl.y + isl.h - 1, Math.max(isl.y + 1, y + (rnd() - 0.5) * 6));
      p.push(Math.round(x * 4), Math.round(y * 4));
    }
    // linger at the end sometimes: drips
    if (rnd() < 0.4) for (let k = 0; k < 14; k++) p.push(p[p.length - 2], p[p.length - 1]);
    return { t: 's', id: `${who}.x:${++n}`, i: isl.id, c: Math.floor(rnd() * 0xffffff), r, p, ts: 0 };
  };
  const ROUNDS = 40;
  for (let k = 0; k < ROUNDS; k++) {
    reg.now += 400;
    const a = strokeOp('alice'), b = strokeOp('bob');
    if (k % 3 === 0) {
      const pts = [];
      for (let j = 0; j < a.p.length; j += 2) pts.push([a.p[j] / 4, a.p[j + 1] / 4]);
      await A.page.evaluate(([i, pts, c]) => window.fenceTest.spray(i, pts, c, 2), [a.i, pts.slice(0, 20), a.c]);
    } else await A.page.evaluate((op) => window.fenceTest.fence.paint(op), a);
    await B.page.evaluate((op) => window.fenceTest.fence.paint(op), b);
  }
  await store.idle();
  const total = store.state.seq;
  await A.settle(); await B.settle();
  const sa = await waitFor(A, (s) => s.pending === 0 && s.stats.applied >= total, 'alice caught up');
  const sb = await waitFor(B, (s) => s.pending === 0 && s.stats.applied >= total, 'bob caught up');
  check('server accepted every stroke', total === ROUNDS * 2, { total, rejects: Object.fromEntries(store.rejects) });
  const [ha, hb] = [await A.page.evaluate(() => window.fenceTest.hash()), await B.page.evaluate(() => window.fenceTest.hash())];
  check('two painting clients: identical GPU atlases', ha === hb, { ha, hb, alice: sa.stats, bob: sb.stats });
  const cpu = await A.page.evaluate(() => window.fenceTest.cpuDiff());
  check('GPU splats match the CPU rasterizer (≤ 2 levels, < 0.5% of texels)', cpu.max <= 2 && cpu.frac < 0.005, cpu);

  // late joiner: snapshot (server CPU raster as PNG) + recent strokes
  const C = await openPage('carol');
  await waitFor(C, (s) => s.online && s.stats.loads >= 1, 'carol loaded');
  await C.settle();
  await new Promise((r) => setTimeout(r, 500));
  const ref = await A.page.evaluate(() => window.fenceTest.atlasB64());
  const dc = await C.page.evaluate((b) => window.fenceTest.diffWith(b), ref);
  check('late joiner (snapshot + recent strokes) matches within rounding', dc.max <= 2 && dc.frac < 0.005, { ...dc, snapSeq: store.state.snap?.seq, recent: store.state.ops.length });

  // restart: a new store on the same directory, a new page
  await store.close();
  reg = new MockRegistry();
  store = register(reg, { dir, now: () => reg.now, log: () => {} });
  const D = await openPage('dave');
  await waitFor(D, (s) => s.online && s.stats.loads >= 1, 'dave loaded');
  await D.settle();
  await new Promise((r) => setTimeout(r, 500));
  const dd = await D.page.evaluate((b) => window.fenceTest.diffWith(b), ref);
  check('after a server restart a new client sees the same fence', dd.max <= 2 && dd.frac < 0.005, dd);

  // offline
  const O = await openPage('olga', '&offline');
  const before = await O.page.evaluate(() => window.fenceTest.hash());
  await O.page.evaluate((op) => window.fenceTest.fence.paint(op), strokeOp('olga'));
  const so = await state(O);
  const after = await O.page.evaluate(() => window.fenceTest.hash());
  check('offline: paints locally', !so.online && before !== after && so.stats.applied === 1, so);

  check('no page errors', errors.length === 0, errors.slice(0, 5));
} catch (e) {
  check('test ran', false, String(e?.stack ?? e));
} finally {
  await browser?.close().catch(() => {});
  release(owner);
  await store?.close().catch(() => {});
  if (vite) { vite.kill(); console.log(`vite (pid ${vite.pid}) stopped`); }
}
const failed = results.filter((r) => !r.ok);
console.log(`\n${results.length - failed.length}/${results.length} passed`);
process.exit(failed.length ? 1 : 0);
