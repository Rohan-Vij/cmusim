// Eye-level screenshots of named signs in one headless session (render-locked), for checking sign text.
//
//   node scripts/sign-shots.mjs <outDir> [--port 5173] [--size 1280x720] [--only name,name] [--query "<extra>"]
//                                         [--views views.json] [--prefix text-before-]
//
// --views replaces the built-in list with a JSON array of views; a view with `lookY` (world height of the
// sign, m) and `dist` (horizontal metres to it) gets its pitch aimed at the sign from wherever the eye ends up.
// --prefix is prepended to every file name.
//
// Each view teleports the player (eye level unless alt is set), waits for hero streaming to settle and
// a few frames, then saves <outDir>/<name>.png. A `far` view per sign checks the text is gone beyond its
// draw distance. Prints, per view, which sign-text meshes are visible.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const outDir = args.find((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--'))) ?? 'sign-shots';
const port = opt('port', process.env.PORT ?? '5173');
const [w, h] = opt('size', '1280x720').split('x').map(Number);
const only = opt('only', null)?.split(',');
const extra = opt('query', 'time=12:00&weather=clear&nohud');
const viewsFile = opt('views', null);
const prefix = opt('prefix', '');

/** x, y = camera (local east/north); heading/pitch in degrees; alt = metres above eye level ground. */
export const VIEWS = [
  { name: 'tepper-canopy', x: -12.5, y: -50.5, heading: 335, pitch: 16 },
  { name: 'hamburg-portal', x: -4.0, y: -59.5, heading: 180, pitch: 12 },
  { name: 'hamburg-panel', x: -2.2, y: -63.0, heading: 175, pitch: 15 },
  { name: 'hamburg-15m', x: 4.0, y: -53.0, heading: 204, pitch: 7 },
  { name: 'tepper-canopy-15m', x: -10.0, y: -54.0, heading: 333, pitch: 12 },
  { name: 'craig-blades', x: -262.5, y: -56.5, heading: 21, pitch: 15 },
  { name: 'craig-mast-arm', x: -256.0, y: -56.0, heading: 300, pitch: 28 },
  { name: 'forbes-tepper-blade', x: -50.5, y: -52.0, heading: 186, pitch: 14 },
  { name: 'tcs-hall', x: -136.5, y: -53.0, heading: 0, pitch: 18 },
  { name: 'morewood-forbes', x: 201.0, y: -35.0, heading: 45, pitch: 16 },
  // draw distance: the same blade through a narrow lens, inside and beyond the small-sign distance
  { name: 'craig-blade-25m', x: -235.5, y: -52.0, heading: 273, pitch: 4, fov: 8 },
  { name: 'craig-blade-60m', x: -200.0, y: -55.0, heading: 274, pitch: 2, fov: 8 },
];

const LIST = viewsFile ? JSON.parse(fs.readFileSync(viewsFile, 'utf8')) : VIEWS;

const owner = process.env.RENDER_LOCK_OWNER || `sign-shots:${process.pid}`;
await acquire(owner);
let browser;
try {
  fs.mkdirSync(outDir, { recursive: true });
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  const v0 = LIST.find((v) => !only || only.includes(v.name)) ?? LIST[0];
  await page.goto(`http://localhost:${port}/?x=${v0.x}&y=${v0.y}&heading=${v0.heading}&${extra}`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
  const programs0 = await page.evaluate(() => window.cmusim.renderer.info.programs.length);
  for (const v of LIST) {
    if (only && !only.includes(v.name)) continue;
    const info = await page.evaluate(async (v) => {
      const c = window.cmusim;
      // stand on the walkable surface under (x, y): bridge decks and terrain (eye level = feet + eye height)
      const T = await import('/node_modules/three/build/three.module.js');
      const rc = new T.Raycaster(new T.Vector3(v.x, 500, -v.y), new T.Vector3(0, -1, 0));
      const bridges = c.scene.getObjectByName('bridges');
      let hit = null;
      try { hit = bridges ? rc.intersectObject(bridges, true)[0] : null; } catch { /* CPU arrays freed */ }
      const z = Math.max(hit ? hit.point.y : -1e9, c.terrain.heightAt(v.x, v.y)) + (v.alt ?? 0);
      c.teleport(v.x, v.y, v.heading, true, z);
      const eye = c.camera.position;
      c.look(v.lookY != null && v.dist ? (Math.atan2(v.lookY - eye.y, v.dist) * 180) / Math.PI : v.pitch ?? 0);
      c.camera.fov = v.fov ?? 70;
      c.camera.updateProjectionMatrix();
      for (let i = 0; i < 4; i++) { await c.ready(2); await globalThis.cmusimHeroes?.whenIdle?.(); }
      await c.ready(6);
      const cam = c.camera.position;
      const vis = [];
      c.scene.traverse((o) => {
        if (!o.isMesh || !o.userData.signText) return;
        let shown = true;
        for (let p = o; p; p = p.parent) if (!p.visible) { shown = false; break; }
        const b = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld);
        vis.push(`${o.name}${shown ? '' : ' (hidden)'} @${b.distanceToPoint(cam).toFixed(1)}m`);
      });
      return { cam: [cam.x, -cam.z, cam.y].map((n) => +n.toFixed(1)), vis, programs: c.renderer.info.programs.length, quality: c.pipeline.quality };
    }, v);
    const file = path.join(outDir, `${prefix}${v.name}.png`);
    await page.screenshot({ path: file, timeout: 600000 });
    console.log(`${v.name}: ${file} cam ${info.cam.join(',')} quality ${info.quality} programs ${info.programs} | ${info.vis.join('; ')}`);
  }
  const programs1 = await page.evaluate(() => window.cmusim.renderer.info.programs.length);
  console.log(`programs at start ${programs0}, at end ${programs1}`);
  if (errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
} finally {
  await browser?.close().catch(() => {});
  release(owner);
}
