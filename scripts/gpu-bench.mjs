// Real-GPU benchmark, without touching the user's Chrome: a headless Chromium on the hardware GPU (ANGLE D3D11),
// holding the exclusive render lock (scripts/render-lock.mjs --gpu). Aim for about a minute per run.
//
//   node scripts/gpu-bench.mjs [--port 5190 | --dist <dir>] [--quality high] [--size 1920x1080] [--places forbes,quad,...]
//        [--fly] [--ab [bloom,shadows,trees,...]] [--query "weather=rain&time=22:00"] [--frames 30] [--json out.json]
//        [--eval "<js>"] [--deadline 150]
//
// Frames are SERIALIZED: the app's own animation callback runs once, then a 1 px readPixels waits for the GPU. So
//   cpu    JS + GL submission of the frame with an empty queue (what caps the frame rate on a fast GPU)
//   gpu    EXT_disjoint_timer_query time of the frame (what caps it on a slow one)
//   total  both plus the round trip; the app overlaps the two, so real fps lies near 1000 / max(cpu, gpu)
// All are medians. Compare two builds with the same flags, back to back (the laptop throttles as it warms up).
//
//   --dist   serves a built directory itself (default ./dist) on a free port; --port uses a running server instead
//   --places viewpoints of public/data/places.json
//   --fly    also a scripted flight across campus at 60 m, 6 m per frame (a streaming stress): median, p95 and
//            worst cpu + gpu. The pose depends on the frame number only, so every run draws the same frames.
//   --ab     per place, what each pipeline switch and content layer costs (interleaved on / off); name some to limit it
//   --eval   JS run once in the page after load (window.cmusim is the app API), e.g. an override to test
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const has = (n) => args.includes(`--${n}`);
const qualities = opt('quality', 'high').split(',');
const [W, H] = opt('size', '1920x1080').split('x').map(Number);
const places = opt('places', 'forbes,quad,mall,walking-to-the-sky,aerial,campus-aerial').split(',').filter(Boolean);
const frames = Number(opt('frames', '30'));
const extra = opt('query', 'weather=clear&time=14:00&date=2026-07-15');
const evalJs = opt('eval', null);
const owner = `gpu-bench:${process.pid}`;
process.on('exit', () => release(owner)); // synchronous: the lock is freed however this process ends (short of a hard kill)

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2' };
let server = null, port = opt('port', null);
if (!port) {
  const root = path.resolve(opt('dist', 'dist'));
  server = http.createServer((q, s) => {
    let p = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname));
    if (!p.startsWith(root)) { s.writeHead(403).end(); return; }
    if (p.endsWith(path.sep) || (fs.existsSync(p) && fs.statSync(p).isDirectory())) p = path.join(p, 'index.html');
    if (!fs.existsSync(p)) { s.writeHead(404).end(); return; }
    s.writeHead(200, { 'content-type': MIME[path.extname(p)] ?? 'application/octet-stream' });
    fs.createReadStream(p).pipe(s);
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  port = server.address().port;
}

const results = { gpu: null, size: `${W}x${H}`, query: extra, runs: [] };
const f = (v, d = 1) => (v == null || !Number.isFinite(v) ? '-' : v.toFixed(d));
const abList = has('ab') ? (args[args.indexOf('--ab') + 1] ?? '--').replace(/^--.*/, '').split(',').filter(Boolean) : null;
const deadline = Number(opt('deadline', '150')) * 1000;
let browser = null, timer = null, cleaning = null;
/** once; every caller awaits the same promise */
const cleanup = () => (cleaning ??= (async () => {
  clearTimeout(timer);
  await Promise.race([browser?.close().catch(() => {}), new Promise((r) => setTimeout(r, 5000))]);
  release(owner);
  server?.close();
  if (opt('json', null)) fs.writeFileSync(opt('json'), JSON.stringify(results, null, 1));
})());
for (const sig of ['SIGINT', 'SIGTERM', 'SIGBREAK']) process.on(sig, () => void cleanup().then(() => process.exit(1)));
await acquire(owner, { exclusive: true, timeout: 7200 });
timer = setTimeout(() => { console.log('deadline reached: partial results'); void cleanup().then(() => process.exit(2)); }, deadline);

/** in the page: take over requestAnimationFrame once loading is done, and step frames by hand */
const HOOK = () => {
  const raf = window.requestAnimationFrame.bind(window);
  const q = new Map(); let id = 1e6; let manual = false;
  window.requestAnimationFrame = (cb) => { if (!manual) return raf((t) => (manual ? q.set(++id, cb) : cb(t))); q.set(++id, cb); return id; };
  const caf = window.cancelAnimationFrame.bind(window);
  window.cancelAnimationFrame = (i) => { if (!q.delete(i)) caf(i); };
  const pct = (a, p) => { const s = [...a].filter((v) => v != null).sort((x, y) => x - y); return s.length ? s[Math.round(p * (s.length - 1))] : null; };
  const px = new Uint8Array(4);
  let gl, ext;
  window.__bench = {
    pct,
    async start() {
      manual = true;
      await new Promise((r) => setTimeout(r, 300));
      gl = window.cmusim.renderer.getContext(); ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    },
    async step(timed = true) {
      const cbs = [...q.values()]; q.clear();
      const qu = timed && ext ? gl.createQuery() : null;
      if (qu) gl.beginQuery(ext.TIME_ELAPSED_EXT, qu);
      const t0 = performance.now();
      for (const cb of cbs) cb(t0);
      const t1 = performance.now();
      if (qu) gl.endQuery(ext.TIME_ELAPSED_EXT);
      window.cmusim.renderer.setRenderTarget(null);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      const t2 = performance.now();
      await new Promise((r) => setTimeout(r, 0)); // workers, streaming and query results
      let gpu = null;
      if (qu) {
        for (let i = 0; i < 20 && !gl.getQueryParameter(qu, gl.QUERY_RESULT_AVAILABLE); i++) await new Promise((r) => setTimeout(r, 1));
        if (gl.getQueryParameter(qu, gl.QUERY_RESULT_AVAILABLE) && !gl.getParameter(ext.GPU_DISJOINT_EXT)) gpu = gl.getQueryParameter(qu, gl.QUERY_RESULT) / 1e6;
        gl.deleteQuery(qu);
      }
      const l = window.cmusim.perf.stats.last;
      return { cpu: t1 - t0, total: t2 - t0, gpu, calls: l.calls, tris: l.triangles };
    },
    async rec(n, settle, each) {
      const s = [];
      for (let k = -settle; k < n; k++) { each?.(k); const r = await this.step(k >= 0); if (k >= 0) s.push(r); }
      return s;
    },
    sum(s) {
      const g = (k) => s.map((x) => x[k]);
      return { frames: s.length, cpu: pct(g('cpu'), 0.5), gpu: pct(g('gpu'), 0.5), total: pct(g('total'), 0.5), p95: pct(g('total'), 0.95), worst: Math.max(...g('total')), cpuWorst: Math.max(...g('cpu')),
        calls: pct(g('calls'), 0.5), tris: pct(g('tris'), 0.5) };
    },
  };
};
const row = (n, r) => console.log(n.padEnd(20), [f(1000 / Math.max(r.cpu, r.gpu ?? 0)), f(r.cpu), f(r.gpu), f(r.total), f(r.p95), f(r.worst), f(r.cpuWorst), f(r.calls, 0), f(r.tris / 1000, 0)].map((s) => s.padStart(7)).join(''));
try {
  browser = await chromium.launch({
    channel: opt('channel', undefined), headless: !has('headed'),
    args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--force-device-scale-factor=1'],
  });
  for (const q of qualities) {
    const page = await browser.newPage({ viewport: { width: W, height: H } });
    page.on('pageerror', (e) => console.log('page error:', String(e)));
    page.on('console', (m) => { if (m.type() === 'error' && !/404/.test(m.text())) console.log('console error:', m.text().slice(0, 300)); });
    await page.addInitScript(HOOK);
    await page.goto(`http://127.0.0.1:${port}/?quality=${q}&nohud&notrain&live=0&autostep=off&${extra}`, { waitUntil: 'load', timeout: 120000 });
    await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 120000, polling: 200 });
    if (evalJs) await page.evaluate(evalJs);
    await page.evaluate(() => { document.getElementById('overlay').hidden = true; return window.__bench.start(); });
    results.gpu ??= await page.evaluate(() => window.cmusim.pipeline.gpu);
    const run = { quality: q, loadMs: await page.evaluate(() => window.cmusim.perf.loadMs), programs: await page.evaluate(() => window.cmusim.perf.counts().programs), places: [] };
    results.runs.push(run);
    console.log(`\n${results.gpu.slice(0, 60)} | ${q} | ${W}x${H} | load ${(run.loadMs / 1000).toFixed(1)} s | ${run.programs} programs`);
    console.log('place'.padEnd(20), ['~fps', 'cpu', 'gpu', 'total', 'p95', 'worst', 'cpuMax', 'calls', 'ktris'].map((s) => s.padStart(7)).join(''));
    for (const name of places) {
      const r = await page.evaluate(async ([name, n]) => {
        const c = window.cmusim, B = window.__bench, v = c.places.viewpoints, p = Array.isArray(v) ? v.find((x) => x.name === name) : v[name];
        if (!p) return null;
        c.teleport(p.x, p.y, p.heading ?? 0, p.alt != null);
        if (p.alt != null) c.player.feet.y += p.alt;
        c.look(p.pitch ?? 0);
        const t = performance.now();
        while (performance.now() - t < 1500) { await B.step(false); await new Promise((r) => setTimeout(r, 30)); } // heroes stream in
        // a slow pan keeps the shadow cadence and the culling honest
        window.__y0 = c.camera.rotation.y;
        window.__pan = (k) => { c.camera.rotation.y = window.__y0 + 0.25 * Math.sin(k * 0.2); };
        return B.sum(await B.rec(n, 4, window.__pan));
      }, [name, frames]);
      if (!r) { console.log(`no viewpoint ${name}`); continue; }
      row(name, r);
      const out = { name, ...r };
      run.places.push(out);
      if (abList) {
        out.ab = await page.evaluate(async (want) => {
          const c = window.cmusim, B = window.__bench;
          const sw = c.pipeline.passes();
          let tests = [...Object.keys(sw).filter((k) => sw[k] === true && k !== 'lamps' && k !== 'output').map((k) => [k, (on) => c.pipeline.toggle(k, on)]),
            ...[...new Set(c.layers().filter((l) => l.visible && l.triangles > 0).map((l) => (l.name.startsWith('model:') ? 'model:' : l.name.split(':')[0])))]
              .map((l) => [l, (on) => c.setLayer(l, on)])];
          if (want.length) tests = tests.filter(([n]) => want.some((w) => n.startsWith(w)));
          const res = [];
          for (const [name, set] of tests) {
            const a = [], b = [];
            for (let r = 0; r < 3; r++) { a.push(...await B.rec(3, 1, window.__pan)); set(false); b.push(...await B.rec(3, 2, window.__pan)); set(true); }
            const A = B.sum(a), Z = B.sum(b);
            res.push({ name, gpu: (A.gpu ?? 0) - (Z.gpu ?? 0), cpu: A.cpu - Z.cpu, calls: A.calls - Z.calls, tris: A.tris - Z.tris });
          }
          return res.sort((x, y) => y.gpu + y.cpu - x.gpu - x.cpu);
        }, abList);
        for (const a of out.ab.slice(0, 18)) console.log(`   - ${a.name.padEnd(16)} gpu ${f(a.gpu, 2).padStart(6)}  cpu ${f(a.cpu, 2).padStart(6)}  calls ${f(a.calls, 0).padStart(5)}  ktris ${f(a.tris / 1000, 0).padStart(6)}`);
      }
    }
    if (has('fly')) {
      const r = await page.evaluate(async () => {
        const c = window.cmusim, B = window.__bench;
        c.teleport(-700, -500, 60, true); c.look(-12);
        const path = [[-700, -500], [0, 0], [500, 150], [300, -400]];
        const lens = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i][0], p[1] - path[i][1]));
        const total = lens.reduce((a, b) => a + b, 0), n = Math.floor(total / 6);
        const y = c.terrain.heightAt(0, 0) + 60;
        const s = await B.rec(n, 10, (k) => {
          let d = Math.max(0, k) * 6, i = 0; while (i < lens.length - 1 && d > lens[i]) d -= lens[i++];
          const t = Math.min(1, d / lens[i]), a = path[i], b = path[i + 1];
          c.player.feet.set(a[0] + (b[0] - a[0]) * t, y, -(a[1] + (b[1] - a[1]) * t));
          const want = Math.atan2(-(b[0] - a[0]), b[1] - a[1]), cur = c.camera.rotation.y;
          c.camera.rotation.y = cur + Math.atan2(Math.sin(want - cur), Math.cos(want - cur)) * 0.1;
        });
        return B.sum(s);
      });
      row('flight @60 m', r);
      run.fly = r;
    }
    await page.close();
  }
} finally {
  await cleanup();
}
