// Per-subsystem CPU trace of a deterministic flight (headless; render-locked like probe.mjs).
//
//   node scripts/fly-trace.mjs [--port 5173] [--quality low] [--seg aerial-orbit] [--frames 300] [--pre 60]
//                              [--settle 25] [--fly] [--draw] [--noprofile] [--out trace.json]
//                              [--walk "x,y x,y ..."]   (a custom eye-level walk instead of --seg; local x east / y north)
//                              [--query "place=hunt"]  (extra URL parameters, e.g. a start pose far from the heroes)
//
// Stops the app's render loop and steps it by hand: `--pre` frames along the bench segment before `--seg` (as the
// bench runs them), `--settle` frames at the segment's start pose, then `--frames` frames along it (u = i / frames, so
// the camera path is a pure function of the frame index). Every frame calls the same subsystems in the same order as
// src/main.ts and times each one, plus the work inside the render (LOD updates, the sky bake, the shadow atlas), the
// shadow tiles redrawn, the scene rescans and the WebGL uploads / compiles it caused. Draw calls are no-ops unless
// --draw (SwiftShader then has almost nothing to rasterize, so a frame's time is its CPU work; uploads and compiles
// still happen) and the GPU queue is drained outside the timed part. Long tasks between frames (hero streaming,
// worker replies, GC) are listed too, and a V8 CPU profile splits the time inside / between frames by function.
// Prints the per-subsystem p50 / p95 / max, the frames whose CPU time ran long and what ran long in them.
import fs from 'node:fs';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', process.env.PORT ?? '5173');
const cfg = {
  quality: opt('quality', 'low'), seg: opt('seg', 'aerial-orbit'), frames: Number(opt('frames', '300')),
  pre: Number(opt('pre', '60')), settle: Number(opt('settle', '25')), fly: args.includes('--fly'), dt: 1 / 50,
  draw: args.includes('--draw'),
  walk: opt('walk', '') ? opt('walk', '').trim().split(/\s+/).map((p) => p.split(',').map(Number)) : null,
};
const profile = !args.includes('--noprofile');
const owner = process.env.RENDER_LOCK_OWNER || `fly-trace:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);

/* eslint-disable no-undef */
async function trace(c) {
  const api = window.cmusim, THREE = api.THREE ?? null;
  const { renderer, scene, camera, pipeline, atmosphere, landscape: land, player, places } = api;
  const gl = renderer.getContext();
  renderer.setAnimationLoop(null);
  const defs = places.bench.segments;
  if (c.walk) defs.push({ name: 'walk', kind: 'walk', path: c.walk, yaw: { base: 0, amp: 20, freq: 2 }, pitch: 0 });
  const si = c.walk ? defs.length - 1 : defs.findIndex((d) => d.name === c.seg);
  const ground = (x, y) => api.terrain.heightAt(x, y);
  const pose = (d, u) => {
    if (d.kind === 'orbit') {
      const g = ground(d.centre[0], d.centre[1]), a = Math.PI * 2 * d.startTurn + u * Math.PI * 2;
      camera.position.set(d.centre[0] + Math.cos(a) * d.radius, g + d.height, -(d.centre[1] + Math.sin(a) * d.radius));
      camera.lookAt(d.centre[0], g, -d.centre[1]);
      return;
    }
    const pts = d.path, lens = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
    let s = Math.min(Math.max(u, 0), 1) * lens.reduce((a, b) => a + b, 0), k = 0;
    while (k < lens.length - 1 && s > lens[k]) { s -= lens[k]; k++; }
    const t = lens[k] ? Math.min(s / lens[k], 1) : 0, A = pts[k], B = pts[k + 1];
    const x = A[0] + (B[0] - A[0]) * t, y = A[1] + (B[1] - A[1]) * t;
    const yaw = (d.yaw.base + d.yaw.amp * Math.sin(u * Math.PI * d.yaw.freq)) * Math.PI / 180;
    const a = Math.atan2(B[1] - A[1], B[0] - A[0]) + yaw, h = ground(x, y) + 1.65;
    camera.position.set(x, h, -y);
    camera.lookAt(x + Math.cos(a) * 20, h + Math.tan(d.pitch * Math.PI / 180) * 20, -(y + Math.sin(a) * 20));
  };

  // --- instrumentation: timed wrappers accumulate into the current frame
  let cur = null;
  const add = (k, ms) => { if (cur) cur.t[k] = (cur.t[k] ?? 0) + ms; };
  const cnt = (k, n = 1) => { if (cur) cur.n[k] = (cur.n[k] ?? 0) + n; };
  const wrap = (obj, m, label) => {
    const f = obj[m];
    if (typeof f !== 'function' || f.__traced) return;
    const counted = /scanLamps|shadowMap|policy/.test(label);
    const w = function (...a) {
      const t0 = performance.now();
      try { const r = f.apply(this, a); if (counted && r !== false) cnt(`calls:${label}`); return r; } finally { add(label, performance.now() - t0); }
    };
    w.__traced = true;
    obj[m] = w;
  };
  const protos = new Map();
  scene.traverse((o) => {
    if (!o.isLOD) return;
    const p = Object.getPrototypeOf(o);
    if (!protos.has(p)) protos.set(p, p.constructor.name);
  });
  for (const [p, name] of protos) if (Object.prototype.hasOwnProperty.call(p, 'update')) wrap(p, 'update', `lod:${name}`);
  wrap(renderer.shadowMap, 'render', 'shadowMap');
  scene.traverse((o) => {
    if (o.name === 'SkyDome' && o.onBeforeRender) wrap(o, 'onBeforeRender', 'skyBake');
  });
  for (const k of ['update', 'scanLamps', 'updateShadows', 'updateLampLights']) wrap(pipeline, k, `pipeline.${k}`);
  if (pipeline.policy) wrap(pipeline.policy, 'check', 'pipeline.policy.check');
  if (pipeline.sky) wrap(pipeline.sky, 'update', 'pipeline.envmap');
  wrap(pipeline, 'render', 'render');
  wrap(atmosphere, 'update', 'atmosphere');
  wrap(land, 'update', 'landscape');
  if (land.grass) wrap(land.grass, 'update', 'landscape.grass');
  if (land.plants) wrap(land.plants, 'update', 'landscape.plants');
  const roots = scene.children.filter((o) => typeof o.userData?.cmUpdate === 'function');
  for (const r of roots) wrap(r.userData, 'cmUpdate', 'heroes');
  // WebGL work the frame caused: uploads (bytes), compiles, sync reads
  const glBytes = (a) => (a && typeof a === 'object' && 'byteLength' in a ? a.byteLength : typeof a === 'number' ? a : 0);
  for (const m of ['bufferData', 'bufferSubData']) {
    const f = gl[m].bind(gl);
    gl[m] = (...a) => { cnt(`gl.${m}`); cnt('gl.uploadKB', glBytes(a[1]) / 1024); const t0 = performance.now(); try { return f(...a); } finally { add('gl.upload', performance.now() - t0); } };
  }
  for (const m of ['texImage2D', 'texSubImage2D', 'texImage3D', 'texSubImage3D', 'compressedTexImage2D']) {
    const f = gl[m].bind(gl);
    gl[m] = (...a) => { cnt(`gl.${m}`); const t0 = performance.now(); try { return f(...a); } finally { add('gl.tex', performance.now() - t0); } };
  }
  for (const m of ['compileShader', 'linkProgram', 'getProgramParameter', 'getShaderParameter', 'readPixels', 'getError', 'clientWaitSync']) {
    const f = gl[m].bind(gl);
    gl[m] = (...a) => { cnt(`gl.${m}`); const t0 = performance.now(); try { return f(...a); } finally { add('gl.sync', performance.now() - t0); } };
  }
  // without --draw the draw calls are no-ops: SwiftShader then has (almost) nothing to rasterize, so a frame's time is
  // the JS / WebGL-call CPU work alone (uploads and compiles still happen)
  if (!c.draw) {
    for (const m of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements', 'clear', 'blitFramebuffer']) {
      gl[m] = () => { cnt(`gl.${m}`); };
    }
  }
  const heap = () => performance.memory?.usedJSHeapSize ?? 0;

  const frames = [];
  // long tasks (> 50 ms) between the traced frames: async work such as hero stream-in, worker replies, GC
  const longTasks = [];
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) longTasks.push([e.startTime, e.duration]); }).observe({ type: 'longtask', buffered: false }); } catch { /* unsupported */ }
  // hero streaming work, as HeroManager measures it ('cm:hero-*' performance measures)
  const heroWork = [];
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (recording && e.name.startsWith('cm:hero-')) heroWork.push([e.name, e.duration]); }).observe({ type: 'measure' }); } catch { /* unsupported */ }
  let changes = 0, recording = false;
  const changedBy = {};
  addEventListener('cmusim:scene-changed', (e) => {
    changes++;
    const k = e.detail?.source ?? '?';
    if (recording) changedBy[k] = (changedBy[k] ?? 0) + 1;
    if (cur) cnt(`changed:${k}`);
  });
  const raf = () => new Promise((r) => requestAnimationFrame(() => r()));
  player.fly = c.fly;
  let lastCasc = [...(pipeline.stats?.cascadeRenders ?? [0, 0])];
  const step = async (phase, d, u) => {
    await raf();
    const tf = performance.now();
    gl.finish(); // drain SwiftShader outside the timed part
    pose(d, u);
    camera.updateMatrixWorld();
    player.feet?.copy?.(camera.position);
    cur = { phase, u: Math.round(u * 1000) / 1000, t: {}, n: {} };
    const h0 = heap();
    const t0 = performance.now();
    atmosphere.update(c.dt, camera.position);
    land.update(camera);
    for (const r of roots) r.userData.cmUpdate(camera);
    pipeline.update(c.dt, player.feet ?? camera.position);
    pipeline.render();
    cur.total = performance.now() - t0;
    const cr = pipeline.stats?.cascadeRenders ?? [0, 0];
    const d0 = cr[0] - lastCasc[0], d1 = cr[1] - lastCasc[1];
    lastCasc = [...cr];
    if (d0) cnt('tiles:near', d0);
    if (d1) cnt('tiles:far', d1);
    if (d0 && d1) cnt('tiles:both');
    cur.win = [tf, t0 + cur.total];
    cur.heapKB = Math.round((heap() - h0) / 1024);
    cur.programs = renderer.info.programs?.length ?? 0;
    cur.calls = renderer.info.render.calls;
    frames.push(cur);
    cur = null;
  };
  const progAtReady = renderer.info.programs?.length ?? 0;
  const pre = defs[Math.max(0, si - 1)];
  for (let i = 0; i < c.pre; i++) await step('pre', c.walk ? defs[si] : pre, c.walk ? 0 : i / c.pre);
  if (window.flyProfileStart) await window.flyProfileStart();
  const progAtSettle = renderer.info.programs?.length ?? 0;
  recording = true;
  for (let i = 0; i < c.settle; i++) await step('settle', defs[si], 0);
  for (let i = 0; i <= c.frames; i++) await step('record', defs[si], i / c.frames);
  const cloud = atmosphere.sky?.cloudStats?.() ?? null;
  await new Promise((r) => setTimeout(r, 100));
  const progNames = (renderer.info.programs ?? []).map((p) => `${p.name}`);
  const recStart = frames.find((f) => f.phase !== 'pre').win[0], end = frames[frames.length - 1].win[1];
  const between = longTasks.filter(([s0, d]) => s0 >= recStart && s0 <= end && !frames.some((f) => s0 < f.win[1] && s0 + d > f.win[0]));
  return { frames, between, heroWork, changes, changedBy, progNames, progAtSettle, progAtReady, cascadeRenders: pipeline.stats?.cascadeRenders ?? null, cloud, protos: [...protos.values()] };
}
/* eslint-enable no-undef */

const pct = (a, p) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(p * s.length))] : 0; };
const f1 = (v) => (v ?? 0).toFixed(2);

await acquire(owner);
let browser, code = 0;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info', '--js-flags=--expose-gc'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const q = `quality=${cfg.quality}&weather=clear&time=14:00&date=2026-07-15&nohud${opt('query') ? `&${opt('query')}` : ''}`;
  await page.goto(`http://localhost:${port}/?${q}`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await page.evaluate(() => window.cmusim.ready(3));
  let cdp = null;
  if (profile) {
    cdp = await page.context().newCDPSession(page);
    await cdp.send('Profiler.enable');
    await cdp.send('Profiler.setSamplingInterval', { interval: 250 });
    // the page starts the profile when the settle phase begins (the pre segment is not profiled)
    await page.exposeFunction('flyProfileStart', () => cdp.send('Profiler.start').then(() => true));
  }
  const res = await page.evaluate(trace, cfg);
  if (cdp) {
    const { profile: prof } = await cdp.send('Profiler.stop');
    const byId = new Map(prof.nodes.map((n) => [n.id, n]));
    const parent = new Map();
    for (const n of prof.nodes) for (const ch of n.children ?? []) parent.set(ch, n.id);
    const name = (n) => `${n.callFrame.functionName || '(anon)'} ${n.callFrame.url.replace(/^.*\/(src|node_modules)\//, '$1/').replace(/\?.*$/, '')}:${n.callFrame.lineNumber + 1}`;
    const agg = { frame: { self: new Map(), incl: new Map(), ms: 0 }, between: { self: new Map(), incl: new Map(), ms: 0 } };
    const dts = prof.timeDeltas;
    for (let i = 0; i < prof.samples.length; i++) {
      const dt = (dts[i + 1] ?? dts[i]) / 1000;
      let id = prof.samples[i];
      const leaf = byId.get(id);
      if (leaf.callFrame.functionName === '(idle)') continue;
      const stack = [];
      while (id != null) { stack.push(byId.get(id)); id = parent.get(id); }
      const inFrame = stack.some((n) => n.callFrame.functionName === 'step');
      const a = inFrame ? agg.frame : agg.between;
      a.ms += dt;
      const ln = name(leaf);
      a.self.set(ln, (a.self.get(ln) ?? 0) + dt);
      const seen = new Set();
      for (const n of stack) { const k = name(n); if (seen.has(k)) continue; seen.add(k); a.incl.set(k, (a.incl.get(k) ?? 0) + dt); }
    }
    const top = (m, n) => [...m].sort((x, y) => y[1] - x[1]).slice(0, n).map(([k, v]) => `    ${v.toFixed(0).padStart(6)} ms  ${k}`).join('\n');
    res.profileText = ['frame', 'between'].map((k) => `CPU profile, ${k === 'frame' ? 'inside traced frames' : 'between frames (async work: streaming, workers, GC)'}: ${agg[k].ms.toFixed(0)} ms busy\n  self:\n${top(agg[k].self, 18)}\n  inclusive:\n${top(agg[k].incl, 30)}`).join('\n');
  }
  if (opt('out')) fs.writeFileSync(opt('out'), JSON.stringify({ cfg, ...res, profileText: undefined }, null, 1));
  const rec = res.frames.filter((f) => f.phase !== 'pre');
  const keys = [...new Set(rec.flatMap((f) => Object.keys(f.t)))].sort();
  console.log(`${cfg.walk ? 'walk' : cfg.seg} @ ${cfg.quality}: ${rec.length} frames (settle ${cfg.settle} + record ${cfg.frames + 1}), fly=${cfg.fly}`);
  console.log('subsystem                         p50     p95     max   (ms)   frames>2ms');
  const row = (k, vals) => console.log(`${k.padEnd(30)} ${f1(pct(vals, 0.5)).padStart(7)} ${f1(pct(vals, 0.95)).padStart(7)} ${f1(Math.max(...vals)).padStart(7)}   ${String(vals.filter((v) => v > 2).length).padStart(8)}`);
  row('TOTAL (cpu, excl. gpu drain)', rec.map((f) => f.total));
  for (const k of keys) row(k, rec.map((f) => f.t[k] ?? 0));
  const nkeys = [...new Set(rec.flatMap((f) => Object.keys(f.n)))].sort();
  console.log('counts per frame (sum / frames with any):');
  for (const k of nkeys) {
    const v = rec.map((f) => f.n[k] ?? 0);
    console.log(`  ${k.padEnd(28)} sum ${Math.round(v.reduce((a, b) => a + b, 0))}  in ${v.filter((x) => x > 0).length} frames  max ${Math.round(Math.max(...v))}`);
  }
  const heapv = rec.map((f) => f.heapKB);
  console.log(`heap delta per frame KB: p50 ${pct(heapv, 0.5)} p95 ${pct(heapv, 0.95)} max ${Math.max(...heapv)}; programs ${rec[0].programs} -> ${rec[rec.length - 1].programs}`);
  const thr = Math.max(8, pct(rec.map((f) => f.total), 0.5) * 2);
  const spikes = rec.filter((f) => f.total > thr);
  console.log(`spike frames (> ${thr.toFixed(1)} ms): ${spikes.length}`);
  for (const f of spikes.slice(0, 40)) {
    const top = Object.entries(f.t).filter(([k]) => !k.startsWith('gl.') || k === 'gl.sync' || k === 'gl.upload').sort((a, b) => b[1] - a[1]).slice(0, 5).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(', ');
    const n = Object.entries(f.n).map(([k, v]) => `${k}=${Math.round(v)}`).join(' ');
    console.log(`  ${f.phase} u=${f.u} total ${f.total.toFixed(1)}: ${top} | ${n}`);
  }
  console.log(`long tasks between traced frames (settle+record): ${res.between.length}, durations ms: ${res.between.map(([, d]) => Math.round(d)).join(' ')}`);
  const hw = {};
  for (const [k, d] of res.heroWork) { const a = (hw[k] ??= { n: 0, max: 0, sum: 0 }); a.n++; a.sum += d; a.max = Math.max(a.max, d); }
  console.log(`hero streaming work (settle+record): ${Object.entries(hw).map(([k, a]) => `${k} n=${a.n} max ${a.max.toFixed(1)} ms sum ${a.sum.toFixed(0)} ms`).join('; ') || 'none'}`);
  console.log(`scene-changed events (settle+record): ${JSON.stringify(res.changedBy)}`);
  console.log(`cascade renders: ${JSON.stringify(res.cascadeRenders)}  cloud: ${JSON.stringify(res.cloud)}`);
  console.log(`programs at ready ${res.progAtReady}, after the pre segment ${res.progAtSettle}, at the end ${res.progNames.length}; compiled after ready: ${res.progNames.slice(res.progAtReady).join(', ') || 'none'}`);
  console.log(`programs compiled after the pre segment: ${res.progNames.slice(res.progAtSettle).join(', ') || 'none'}`);
  if (res.profileText) console.log(res.profileText);
  if (errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
} catch (e) {
  console.log(`fly-trace failed: ${e.stack ?? e.message}`);
  code = 1;
} finally {
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
process.exit(code);
