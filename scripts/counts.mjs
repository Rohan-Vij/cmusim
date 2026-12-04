// Render-count regression tool: draw calls, triangles and programs per viewpoint × quality, with per-layer
// deltas, from the headless app (SwiftShader). Counts are exact even headless; never read timings from it.
//
//   node scripts/counts.mjs [--port 5173] [--out counts.json] [--places forbes,quad,aerial]
//                           [--qualities low,medium,high] [--size 960x540] [--query "<extra url params>"] [--fresh]
//                           [--env "weather=clear&time=21:30&date=2026-07-15"]
//
// For each quality it loads the app once with the weather pinned (W, --env: default weather=clear&time=14:00&date=2026-07-15)
// at the first place, then visits every place (public/data/places.json viewpoints); --fresh reloads per entry.
// Per entry: calls / triangles of a whole frame (all passes: shadow cascades, scene, post), programs, and the
// delta of hiding each layer (plants, trees, objects, grass-ring, terrain, model:, SkyDome); per load:
// cmusim.programsAtReady vs renderer.info.programs after 30 more frames (anything compiled after the loader).
// Holds one render-lock slot (scripts/render-lock.mjs) for the whole run.
import fs from 'node:fs';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', process.env.PORT ?? '5173');
const out = opt('out', null);
const places = opt('places', 'forbes,quad,aerial').split(',');
const qualities = opt('qualities', 'low,medium,high').split(',');
const [w, h] = opt('size', '960x540').split('x').map(Number);
const extra = opt('query', '');
const fresh = args.includes('--fresh');
const W = opt('env', 'weather=clear&time=14:00&date=2026-07-15');
const LAYERS = ['plants', 'trees', 'objects', 'grass-ring', 'terrain', 'model:', 'SkyDome'];
const owner = process.env.RENDER_LOCK_OWNER || `counts:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);

// runs in the page: pose the camera at a place, then measure the frame and every layer delta
const measure = async ({ place, layers }) => {
  const c = window.cmusim;
  const v = c.places.viewpoints[place];
  if (!v) return { error: `unknown place ${place}` };
  const fly = v.alt != null;
  c.teleport(v.x, v.y, v.heading ?? 0, fly, fly ? c.terrain.heightAt(v.x, v.y) + v.alt : undefined);
  c.look(v.pitch ?? 0);
  await c.ready(4);
  const info = c.renderer.info;
  const frame = () => ({ calls: info.render.calls, triangles: info.render.triangles });
  const base = frame();
  const deltas = {};
  for (const name of layers) {
    const n = c.setLayer(name, false);
    if (!n) { deltas[name] = null; continue; }
    await c.ready(2);
    const off = frame();
    c.setLayer(name, true);
    deltas[name] = { objects: n, calls: base.calls - off.calls, triangles: base.triangles - off.triangles };
  }
  await c.ready(2);
  return { ...base, programs: info.programs.length, layers: deltas };
};

await acquire(owner);
let browser, code = 0;
const entries = [];
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const open = async (q, place) => {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e)));
    const url = `http://localhost:${port}/?quality=${q}&place=${place}&${W}&nohud${extra ? `&${extra.replace(/^[?&]/, '')}` : ''}`;
    await page.goto(url, { waitUntil: 'load', timeout: 300000 });
    await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 900000 });
    await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
    const programsAtReady = await page.evaluate(() => window.cmusim.programsAtReady ?? null);
    await page.evaluate(() => window.cmusim.ready(30));
    const programsAfter30 = await page.evaluate(() => window.cmusim.renderer.info.programs.length);
    return { page, errors, url, programsAtReady, programsAfter30 };
  };
  for (const q of qualities) {
    let s = null;
    for (const place of places) {
      if (!s || fresh) { if (s) await s.page.close(); s = await open(q, place); }
      const t0 = Date.now();
      const r = await s.page.evaluate(measure, { place, layers: LAYERS });
      const e = {
        place, quality: q, ...r, programsAtReady: s.programsAtReady, programsAfter30: s.programsAfter30,
        lateCompiles: s.programsAtReady == null ? null : s.programsAfter30 - s.programsAtReady,
        seconds: Math.round((Date.now() - t0) / 1000), errors: s.errors.slice(0, 5),
      };
      entries.push(e);
      const l = (k) => (r.layers?.[k] ? `${k} ${r.layers[k].calls}c/${(r.layers[k].triangles / 1e3).toFixed(0)}k` : `${k} -`);
      console.log(`${q.padEnd(6)} ${place.padEnd(7)} calls ${String(r.calls).padStart(5)}  tris ${(r.triangles / 1e6).toFixed(2).padStart(6)}M  programs ${r.programs} ` +
        `(ready ${s.programsAtReady} -> +30f ${s.programsAfter30})  | ${LAYERS.map(l).join('  ')}`);
    }
    await s?.page.close();
  }
} catch (e) {
  console.log(`counts failed: ${e.message} (note: a dev server reloads the page when a source file changes; prefer vite preview)`);
  code = 1;
} finally {
  // partial results are still worth keeping
  const result = { port, size: `${w}x${h}`, weather: W, extra, generated: new Date().toISOString(), complete: code === 0, entries };
  if (out) { fs.writeFileSync(out, JSON.stringify(result, null, 1)); console.log(`wrote ${out} (${entries.length} entries)`); }
  else console.log(JSON.stringify(result, null, 1));
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
process.exit(code);
