// Vegetation budget counts: per quality x viewpoint, the whole-frame draw calls / triangles of a "moving" frame
// (shadow atlas re-rendered, as while walking) and of a still frame, plus what the plants, the grass ring and the
// trees cost in it: draws, instances and triangles per pass (main = every non-shadow render, shadow = the sun's
// cascades), counted by onBeforeRender / onBeforeShadow hooks on their meshes. Headless (SwiftShader): counts are
// exact, timings are meaningless and not reported.
//
//   node scripts/foliage-counts.mjs [--port 5173] [--out veg.json] [--places forbes,quad,aerial]
//                                   [--qualities low,medium,high,ultra] [--size 960x540] [--query "<extra params>"]
//
// Same pinned weather as scripts/counts.mjs (clear, 14:00, 2026-07-15: full summer canopy). Holds one render-lock slot.
import fs from 'node:fs';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', process.env.PORT ?? '5173');
const out = opt('out', null);
const places = opt('places', 'forbes,quad,aerial').split(',');
const qualities = opt('qualities', 'low,medium,high,ultra').split(',');
const [w, h] = opt('size', '960x540').split('x').map(Number);
const extra = opt('query', '');
const W = 'weather=clear&time=14:00&date=2026-07-15';
const owner = process.env.RENDER_LOCK_OWNER || `foliage-counts:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);

// runs in the page once: hook every vegetation mesh so each frame's draws are tallied per layer and pass
const install = () => {
  const c = window.cmusim, L = c.landscape;
  const acc = (window.__veg = { on: false, data: {} });
  const groups = { plants: L.plants?.group, grass: L.grass?.group, trees: L.trees?.group };
  const tally = (layer, pass, obj, geo) => {
    if (!acc.on) return;
    const inst = obj.isInstancedMesh ? obj.count : (geo.isInstancedBufferGeometry ? geo.instanceCount : 1);
    const per = Math.min(geo.index ? geo.index.count : geo.getAttribute('position').count, geo.drawRange.count) / 3;
    const d = ((acc.data[layer] ??= {})[pass] ??= { draws: 0, instances: 0, triangles: 0 });
    d.draws++; d.instances += inst; d.triangles += per * inst;
  };
  let meshes = 0;
  for (const [layer, g] of Object.entries(groups)) {
    g?.traverse((o) => {
      if (!o.isMesh) return;
      meshes++;
      const r0 = o.onBeforeRender, s0 = o.onBeforeShadow;
      o.onBeforeRender = function (rr, sc, cam, geo, ...rest) { tally(layer, 'main', this, geo); return r0.call(this, rr, sc, cam, geo, ...rest); };
      o.onBeforeShadow = function (rr, obj, cam, scam, geo, ...rest) { tally(layer, 'shadow', this, geo); return s0.call(this, rr, obj, cam, scam, geo, ...rest); };
    });
  }
  return meshes;
};

const measure = async ({ place }) => {
  const c = window.cmusim, acc = window.__veg;
  const v = c.places.viewpoints[place];
  if (!v) return { error: `unknown place ${place}` };
  const fly = v.alt != null;
  c.teleport(v.x, v.y, v.heading ?? 0, fly, fly ? c.terrain.heightAt(v.x, v.y) + v.alt : undefined);
  c.look(v.pitch ?? 0);
  await c.ready(4);
  const info = c.renderer.info;
  const one = async (shadow) => {
    if (shadow) c.pipeline.requestShadowUpdate();
    acc.data = {}; acc.on = true;
    await c.ready(1);
    acc.on = false;
    return { calls: info.render.calls, triangles: info.render.triangles, veg: acc.data };
  };
  const moving = await one(true);
  const still = await one(false);
  // what the scatter holds (independent of the view): plants placed / drawn per preset, grass instances per ring
  const P = c.landscape.plants;
  let plantInst = 0, plantMeshes = 0;
  P?.group.traverse((o) => { if (o.isInstancedMesh) { plantMeshes++; plantInst += o.count; } });
  let grassInst = 0;
  c.landscape.grass?.group.traverse((o) => { if (o.isMesh) grassInst += o.geometry.instanceCount; });
  return { moving, still, scatter: { plantsPlaced: P?.count ?? 0, plantMeshes, plantInstancesEnabled: plantInst, grassInstances: grassInst } };
};

await acquire(owner);
let browser, code = 0;
const entries = [];
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const q of qualities) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e)));
    const url = `http://localhost:${port}/?quality=${q}&place=${places[0]}&${W}&nohud${extra ? `&${extra.replace(/^[?&]/, '')}` : ''}`;
    await page.goto(url, { waitUntil: 'load', timeout: 300000 });
    await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 900000 });
    await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
    await page.evaluate(() => window.cmusim.ready(10));
    const hooked = await page.evaluate(install);
    for (const place of places) {
      const r = await page.evaluate(measure, { place });
      entries.push({ quality: q, place, hooked, ...r, errors: errors.slice(0, 5) });
      const f = (x) => (x ? `${x.draws}d/${x.instances}i/${(x.triangles / 1e3).toFixed(0)}k` : '-');
      const m = r.moving, V = m.veg;
      console.log(`${q.padEnd(6)} ${place.padEnd(7)} frame ${String(m.calls).padStart(4)}c ${(m.triangles / 1e6).toFixed(2)}M (still ${r.still.calls}c ${(r.still.triangles / 1e6).toFixed(2)}M) | ` +
        ['plants', 'grass', 'trees'].map((k) => `${k} main ${f(V[k]?.main)} shadow ${f(V[k]?.shadow)}`).join(' | '));
    }
    await page.close();
  }
} catch (e) {
  console.log(`foliage-counts failed: ${e.message}`);
  code = 1;
} finally {
  const result = { port, size: `${w}x${h}`, weather: W, extra, generated: new Date().toISOString(), complete: code === 0, entries };
  if (out) { fs.writeFileSync(out, JSON.stringify(result, null, 1)); console.log(`wrote ${out} (${entries.length} entries)`); }
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
process.exit(code);
