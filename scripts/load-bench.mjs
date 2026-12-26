// Real-GPU loading benchmark: a fresh headless Chromium (cold HTTP and shader caches, like a first visit) on the hardware
// GPU, holding the exclusive render lock. For every quality and run it prints the time to `cmusim.ready`, the boot laps,
// the cm:* measures and what happens afterwards (programs compiled late, hitches, heroes streaming in).
//
//   node scripts/load-bench.mjs [--dist <dir>[,<dir>…]] [--quality low,medium,high] [--runs 1] [--size 1920x1080]
//        [--after 15] [--walk] [--warm] [--profile [--top 45] [--from ms --to ms]] [--mem] [--query ...] [--shot dir]
//
//   --after   seconds watched after ready (real animation frames, the loading overlay hidden)
//   --walk    …while flying slowly across campus (6 m/s … nothing else moves the camera)
//   --eval    JS run in the page at ready, before the --after watch
//   --warm    load twice in one browser and report the second (HTTP + shader disk caches warm)
//   --profile CDP CPU profile of the main thread: self and inclusive time per function (use an unminified build:
//             npx vite build --minify false --outDir <dir>)
//   --profile-after  let the profile run on through --after (--dump file: the raw .cpuprofile)
//   --programs  compile every program alone and list what each costs (--dump file: with the sources)
//   --mem     JS heap, array buffers, textures / render targets / geometry bytes 5 s after ready
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const has = (n) => args.includes(`--${n}`);
const [W, H] = opt('size', '1920x1080').split('x').map(Number);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2' };
const serve = async (dir) => {
  const root = path.resolve(dir);
  const s = http.createServer((q, r) => {
    let p = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname));
    if (!p.startsWith(root)) return r.writeHead(403).end();
    if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html');
    if (!fs.existsSync(p)) return r.writeHead(404).end();
    r.writeHead(200, { 'content-type': MIME[path.extname(p)] ?? 'application/octet-stream', 'cache-control': /assets/.test(p) ? 'max-age=31536000' : 'max-age=60' });
    fs.createReadStream(p).pipe(r);
  });
  await new Promise((r) => s.listen(0, '127.0.0.1', r));
  return s;
};
const owner = `load-bench:${process.pid}`;
let browser = null;
const servers = [];
const cleanup = async () => { await browser?.close().catch(() => {}); browser = null; release(owner); for (const s of servers) s.close(); };
process.on('exit', () => release(owner)); // whatever ends this process, the GPU lock goes
for (const sig of ['SIGINT', 'SIGTERM', 'SIGBREAK']) process.on(sig, () => void cleanup().then(() => process.exit(1)));

const HOOK = () => {
  // three's SHADER_NAME is empty for most materials: the ground program (src/groundcover.ts) is told apart by its source
  const label = (v, f) => (/gPattern/.test(f) ? `GROUND(detail ${/#define CM_DETAIL (\d)/.exec(f)?.[1] ?? '?'})` : /#define SHADER_NAME (\S.*)/.exec(v)?.[1] ?? '(unnamed)');
  const link = WebGL2RenderingContext.prototype.linkProgram;
  window.__links = [];
  // when each program was issued and when the driver finished it (polled with the completion query only: anything else, gl.isProgram included, waits for the GPU process)
  const G = WebGL2RenderingContext.prototype, sources = new WeakMap(), shaders = new WeakMap(), setSource = G.shaderSource, attach = G.attachShader;
  G.shaderSource = function (s, t) { sources.set(s, t); return setSource.call(this, s, t); };
  G.attachShader = function (p, s) { (shaders.get(p) ?? shaders.set(p, []).get(p)).push(s); return attach.call(this, p, s); };
  const open = new Set();
  window.__timeline = [];
  G.linkProgram = function (p) {
    const [v = '', f = ''] = (shaders.get(p) ?? []).map((s) => sources.get(s) ?? '');
    const e = { name: label(v, f), from: performance.now(), to: null };
    window.__links.push(e.from); window.__timeline.push(e); open.add([this, p, e]);
    return link.call(this, p);
  };
  setInterval(() => { for (const o of open) { const [gl, p, e] = o; if (gl.getProgramParameter(p, 0x91B1)) { e.to = performance.now(); open.delete(o); } } }, 40);
  if (window.__serial) { // --programs: compile one at a time, timed
    const P = WebGL2RenderingContext.prototype, src = new WeakMap(), att = new WeakMap(), ss = P.shaderSource, at = P.attachShader, lk = P.linkProgram;
    window.__progs = [];
    P.shaderSource = function (s, t) { src.set(s, t); return ss.call(this, s, t); };
    P.attachShader = function (p, s) { (att.get(p) ?? att.set(p, []).get(p)).push(s); return at.call(this, p, s); };
    P.linkProgram = function (p) {
      const t = performance.now(); lk.call(this, p); this.getProgramParameter(p, this.LINK_STATUS); const ms = performance.now() - t;
      const [v, f] = (att.get(p) ?? []).map((s) => src.get(s) ?? '');
      window.__progs.push({ at: t, ms, name: label(v, f), len: (v?.length ?? 0) + (f?.length ?? 0), v, f });
    };
  }
  const bytes = { tex: 0, buf: 0 };
  const bd = WebGL2RenderingContext.prototype.bufferData;
  WebGL2RenderingContext.prototype.bufferData = function (t, d, ...r) { bytes.buf += typeof d === 'number' ? d : d?.byteLength ?? 0; return bd.call(this, t, d, ...r); };
  window.__bytes = bytes;
  // what happened when, for the long frames of --after: main thread tasks, first draws of a program, streamed levels
  const events = (window.__events = []), used = new WeakSet(), names = new WeakMap(), use = G.useProgram, lk = G.linkProgram;
  G.linkProgram = function (p) { const n = window.__timeline.length, r = lk.call(this, p); names.set(p, window.__timeline[n]?.name); return r; };
  G.useProgram = function (p) { if (p && !used.has(p)) { used.add(p); events.push([performance.now(), 'use', names.get(p)]); } return use.call(this, p); };
  new PerformanceObserver((l) => { for (const e of l.getEntries()) events.push([e.startTime, 'task', Math.round(e.duration)]); }).observe({ type: 'longtask' });
  addEventListener('cmusim:scene-changed', (e) => events.push([performance.now(), 'scene', `${e.detail?.source}:${e.detail?.id ?? ''}`]));
};

function profileReport(p, top, from, to) {
  const byId = new Map(p.nodes.map((n) => [n.id, n]));
  for (const n of p.nodes) for (const c of n.children ?? []) byId.get(c).parent = n;
  const self = new Map(), incl = new Map();
  let t = 0;
  const name = (n) => `${n.callFrame.functionName || '(anon)'} ${n.callFrame.url.split('/').pop()}:${n.callFrame.lineNumber + 1}`;
  for (let i = 0; i < p.samples.length; i++) {
    t += p.timeDeltas[i];
    const ms = t / 1000; if (ms < from || ms > to) continue;
    const n = byId.get(p.samples[i]), d = (p.timeDeltas[i + 1] ?? 0) / 1000;
    self.set(name(n), (self.get(name(n)) ?? 0) + d);
    const seen = new Set();
    for (let q = n; q; q = q.parent) { const k = name(q); if (!seen.has(k)) { seen.add(k); incl.set(k, (incl.get(k) ?? 0) + d); } }
  }
  const show = (m, h) => { console.log(`  ${h}`); for (const [k, v] of [...m].sort((a, b) => b[1] - a[1]).slice(0, top)) console.log(`   ${v.toFixed(0).padStart(7)} ms  ${k}`); };
  show(self, 'self'); show(incl, 'inclusive');
}

await acquire(owner, { exclusive: true, timeout: 7200 });
const killer = setTimeout(() => {
  console.log('deadline');
  setTimeout(() => process.exit(2), 5000); // closing the browser may hang
  void cleanup().then(() => process.exit(2));
}, Number(opt('deadline', '240')) * 1000);
try {
  const dirs = opt('dist', 'dist').split(',');
  for (const d of dirs) servers.push(await serve(d));
  for (const q of opt('quality', 'high').split(',')) for (let run = 0; run < Number(opt('runs', '1')); run++) for (let di = 0; di < dirs.length; di++) {
    browser = await chromium.launch({ headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--force-device-scale-factor=1', '--enable-precise-memory-info'] });
    const ctx = await browser.newContext({ viewport: { width: W, height: H } });
    const url = `http://127.0.0.1:${servers[di].address().port}/?${q === 'auto' ? '' : `quality=${q}&`}nohud&notrain&live=0&autostep=${opt('autostep', 'off')}&${opt('query', 'weather=clear&time=14:00&date=2026-07-15')}`;
    const open = async () => {
      const page = await ctx.newPage();
      page.on('pageerror', (e) => console.log('page error:', String(e)));
      page.on('console', (m) => { if ((m.type() === 'error' && !/404/.test(m.text())) || /\[graphics\]/.test(m.text())) console.log('console:', m.text().slice(0, 700)); });
      if (has('programs')) await page.addInitScript(() => { window.__serial = true; });
      await page.addInitScript(HOOK);
      let cdp = null;
      if (has('profile')) { cdp = await ctx.newCDPSession(page); await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 500 }); await cdp.send('Profiler.start'); }
      await page.goto(url, { waitUntil: 'commit', timeout: 120000 });
      await page.waitForFunction(() => window.cmusim?.firstFrameMs != null, null, { timeout: 120000, polling: 100 });
      if (opt('shot', null)) { await page.evaluate(() => { document.getElementById('overlay').hidden = true; }); await page.waitForTimeout(100); await page.screenshot({ path: path.join(opt('shot'), `load-${path.basename(dirs[di])}-${q}-0.png`) }); }
      return { page, cdp };
    };
    let { page, cdp } = await open();
    if (has('warm')) { await page.waitForTimeout(4000); await page.close(); ({ page, cdp } = await open()); }
    const report = async () => {
      const { profile } = await cdp.send('Profiler.stop');
      if (opt('dump', null)) fs.writeFileSync(opt('dump'), JSON.stringify(profile));
      profileReport(profile, Number(opt('top', '45')), Number(opt('from', '0')), Number(opt('to', '1e9')));
    };
    if (cdp && !has('profile-after')) await report();
    if (opt('eval', null)) await page.evaluate(opt('eval'));
    const r = await page.evaluate(async ([secs, walk]) => {
      const c = window.cmusim, t = performance.now();
      document.getElementById('overlay').hidden = true;
      const res = { gpu: c.pipeline.gpu, load: c.perf.loadMs, laps: c.perf.load, firstFrame: c.firstFrameMs, programs: c.programsAtReady };
      res.linksAtReady = window.__links.length;
      const m = {};
      for (const e of performance.getEntriesByType('measure')) if (e.name.startsWith('cm:')) { const k = e.name.slice(3); (m[k] ??= { n: 0, ms: 0, at: e.startTime }).n++; m[k].ms += e.duration; m[k].end = e.startTime + e.duration; }
      res.measures = m;
      const dts = []; let last = 0, buf = window.__bytes.buf; const at = [], worst = [];
      if (walk) { c.teleport(-60, -60, 40, true); c.player.feet.y += 25; c.look(-12); }
      await new Promise((done) => {
        const f = (n) => {
          if (last) { dts.push(n - last); if (n - last > 120) at.push([Math.round(n - t), Math.round(n - last)]); if (n - last > 700) worst.push({ from: last, to: n, mb: (window.__bytes.buf - buf) / 1e6 }); buf = window.__bytes.buf; if (walk) { const s = (n - last) / 1000 * 9; c.player.feet.x += s; c.player.feet.z -= s * 0.6; c.camera.rotation.y += (n - last) / 1000 * 0.12; } }
          last = n;
          if (n - t < secs * 1000) requestAnimationFrame(f); else done();
        };
        requestAnimationFrame(f);
      });
      const s = [...dts].sort((a, b) => a - b);
      res.after = { frames: s.length, median: s[s.length >> 1], p95: s[Math.floor(s.length * 0.95)], worst: s[s.length - 1], hitches: at };
      await new Promise((ok) => setTimeout(ok, 300)); // the last long tasks are reported late
      const T = window.__timeline;
      res.worst = worst.map((w) => {
        const near = (x) => x >= w.from - 100 && x <= w.to;
        return `${Math.round(w.from - t)}+${Math.round(w.to - w.from)} ms: ${w.mb.toFixed(1)} MB buffers, issued [${T.filter((e) => near(e.from)).map((e) => e.name)}], finished [${T.filter((e) => e.to && near(e.to)).map((e) => `${e.name} ${Math.round(e.to - e.from)}`)}], ` +
          window.__events.filter((e) => near(e[0])).map((e) => `${e[1]} ${e[2]}@${Math.round(e[0] - w.from)}`).join(' ');
      });
      res.timeline = T.map((e) => ({ ...e }));
      res.readyAt = t;
      res.lateLinks = window.__links.length - res.linksAtReady;
      res.q = c.pipeline.quality;
      return res;
    }, [Number(opt('after', '15')), has('walk')]);
    if (cdp && has('profile-after')) await report();
    console.log(`\n=== ${path.basename(path.resolve(dirs[di]))} | ${q}${q === 'auto' ? ` → ${r.q}` : ''} | run ${run + 1} | load ${(r.load / 1000).toFixed(2)} s | first frame ${r.firstFrame} ms | ${r.programs} programs | late links ${r.lateLinks}`);
    console.log('laps', JSON.stringify(r.laps));
    const done = r.timeline.filter((e) => e.to != null), at = (e) => `${e.name} ${(e.to - e.from).toFixed(0)} ms (${e.from.toFixed(0)}-${e.to.toFixed(0)})`;
    const isGround = (e) => e.name.startsWith('GROUND'), rest = done.filter((e) => !isGround(e)), late = r.timeline.filter((e) => !(e.to <= r.readyAt));
    console.log(`programs (issued to ready, in parallel): ${done.filter(isGround).map(at).join(', ') || 'GROUND not finished'} | all others ready at ${Math.max(...rest.map((e) => e.to)).toFixed(0)} | last: ${rest.sort((a, b) => b.to - a.to).slice(0, 4).map(at).join(', ')}`);
    console.log(`ready at ${r.readyAt.toFixed(0)}, still compiling or started after it: ${late.length}${late.length ? `, the last done ${(Math.max(...late.map((e) => e.to ?? Infinity)) - r.readyAt).toFixed(0)} ms later` : ''}`);
    console.log('measures', Object.entries(r.measures).sort((a, b) => a[1].at - b[1].at).map(([k, v]) => `${k}${v.n > 1 ? `×${v.n}` : ''} ${v.ms.toFixed(0)}@${v.at.toFixed(0)}-${v.end.toFixed(0)}`).join(' | '));
    console.log(`after: ${r.after.frames} frames, median ${r.after.median.toFixed(1)}, p95 ${r.after.p95.toFixed(1)}, worst ${r.after.worst.toFixed(0)} ms; >120 ms at [ms after ready, ms]: ${JSON.stringify(r.after.hitches)}`);
    for (const w of r.after.worst > 700 ? r.worst : []) console.log(`  long frame ${w}`);
    if (has('programs')) {
      const pr = await page.evaluate(() => window.__progs);
      if (opt('dump', null)) fs.writeFileSync(opt('dump'), JSON.stringify(pr));
      const by = new Map(); for (const p of pr) { const e = by.get(p.name) ?? by.set(p.name, { n: 0, ms: 0, max: 0, len: 0 }).get(p.name); e.n++; e.ms += p.ms; e.max = Math.max(e.max, p.ms); e.len = p.len; }
      console.log(`programs: ${pr.length}, ${pr.reduce((a, b) => a + b.ms, 0).toFixed(0)} ms one at a time`);
      for (const [k, v] of [...by].sort((a, b) => b[1].ms - a[1].ms).slice(0, 60)) console.log(`  ${k.padEnd(34)} ×${String(v.n).padEnd(3)} ${v.ms.toFixed(0).padStart(6)} ms  max ${v.max.toFixed(0).padStart(5)}  ${(v.len / 1000).toFixed(0)} kB`);
    }
    if (has('mem')) {
      const mem = await page.evaluate(async () => {
        const c = window.cmusim, inf = c.renderer.info.memory, seen = new Set(); let attr = 0; const big = [];
        const roots = {};
        c.scene.traverse((o) => { const g = o.geometry; if (!g || seen.has(g)) return; seen.add(g); let b = 0; for (const a of [...Object.values(g.attributes), g.index]) { const arr = a?.array ?? a?.data?.array; if (arr && !seen.has(arr.buffer)) { seen.add(arr.buffer); b += arr.buffer.byteLength; } } attr += b; let r = o; while (r.parent && r.parent !== c.scene && !/^layer|land/.test(r.name)) r = r.parent; const k = (r.name || o.name || o.type).split(':')[0]; roots[k] = (roots[k] ?? 0) + b; });
        const tex = new Map(); c.scene.traverse((o) => { for (const m of [].concat(o.material ?? [])) for (const [k, v] of [...Object.entries(m), ...Object.entries(m.uniforms ?? {}).map(([k, u]) => [k, u?.value])]) if (v?.isTexture && v.image?.width) tex.set(v.uuid, [`${m.name || m.type}.${k}`, v.image.width, v.image.height, v.image.depth ?? 1, v.image.data?.byteLength ?? 0]); });
        return { heap: performance.memory.usedJSHeapSize / 1e6, inf: { ...inf }, bufferDataMB: window.__bytes.buf / 1e6, sceneGeomMB: attr / 1e6, roots: Object.entries(roots).sort((a, b) => b[1] - a[1]).slice(0, 14).map(([k, v]) => `${k} ${(v / 1e6).toFixed(1)}`), tex: [...tex.values()].sort((a, b) => b[1] * b[2] * b[3] - a[1] * a[2] * a[3]).slice(0, 25).map((x) => x.join(' ')) };
      });
      const cd = await ctx.newCDPSession(page); await cd.send('HeapProfiler.enable'); await cd.send('HeapProfiler.collectGarbage');
      const hu = await cd.send('Runtime.getHeapUsage');
      console.log('heap after GC (MB)', (hu.usedSize / 1e6).toFixed(0), 'backing', ((hu.backingStorageSize ?? 0) / 1e6).toFixed(0), JSON.stringify(mem, null, 1));
    }
    if (opt('shot', null)) await page.screenshot({ path: path.join(opt('shot'), `load-${path.basename(dirs[di])}-${q}-1.png`) });
    await browser.close(); browser = null;
  }
} finally { clearTimeout(killer); await cleanup(); }
