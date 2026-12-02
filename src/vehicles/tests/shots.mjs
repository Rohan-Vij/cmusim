// Headless street-level screenshots of every buggy variant next to a person (1.76 m crowd figure) for scale,
// a lineup, and the chase / driver's-eye cameras while driving. One app session, render-locked like scripts/shot.mjs.
//
//   node src/vehicles/tests/shots.mjs <out dir> [--port 5194] [--size 960x540]
//
// SwiftShader: for visual sanity only, never fps.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const out = path.resolve(args.find((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--'))) ?? 'buggy-shots');
const port = opt('port', '5194');
const [w, h] = opt('size', '960x540').split('x').map(Number);
fs.mkdirSync(out, { recursive: true });

// a flat stretch of Forbes Avenue in front of the Tepper building (local east, north)
const SPOT = { x: -2, y: -50 };
// reuse an outer lock (RENDER_LOCK_OWNER=<label>, as scripts/shot.mjs does) or take a slot, waiting up to 2 h
const owner = process.env.RENDER_LOCK_OWNER || `buggy-shots:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);
if (!outer) await acquire(owner, { timeout: 7200 });
let browser;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(`http://localhost:${port}/?x=${SPOT.x}&y=${SPOT.y - 8}&heading=0&time=11:30&date=2026-04-17&weather=clear&quality=low`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
  await page.evaluate(async () => {
    const c = window.cmusim;
    const m = await import('/src/vehicles/index.ts');
    const { personLod0 } = await import('/src/characters/geometry.ts');
    const { buggyMaterials } = await import('/src/vehicles/model.ts');
    const streets = await (await fetch('/data/streets.json')).json();
    await c.player.collider?.ready;
    const sys = m.createBuggySystem({ scene: c.scene, camera: c.camera, terrain: c.terrain, collider: () => c.player.collider, streets, player: c.player });
    await sys.preload();
    // legacy hookup, as src/main.ts will do it: buggies update after the player
    const upd = c.player.update.bind(c.player);
    c.player.update = (dt) => { upd(dt); sys.update(dt); };
    // THREE.Mesh from an existing mesh (the page's own three instance)
    const Mesh = c.terrain.tiles[0].levels[0].object.constructor;
    const fig = new Mesh(personLod0(), buggyMaterials().paint);
    fig.name = 'scale-figure';
    fig.castShadow = true;
    c.scene.add(fig);
    window.__shots = { sys, fig };
  });
  const errs0 = errors.length;
  const snap = async (name, frames = 8) => {
    await page.evaluate((n) => window.cmusim.ready(n), frames);
    const file = path.join(out, `${name}.png`);
    await page.screenshot({ path: file, timeout: 600000 });
    console.log(`saved ${file}`);
  };
  // camera helper: stand at (ex, ey) (local), look at local (tx, ty, ground + th)
  const lookFrom = (ex, ey, tx, ty, th = 0.3) => page.evaluate(([ex, ey, tx, ty, th]) => {
    const c = window.cmusim;
    const heading = (Math.atan2(tx - ex, ty - ey) * 180) / Math.PI;
    c.teleport(ex, ey, heading);
    c.player.update(0);
    const eye = c.terrain.heightAt(ex, ey) + 1.65, tz = c.terrain.heightAt(tx, ty) + th;
    c.look((Math.atan2(tz - eye, Math.hypot(tx - ex, ty - ey)) * 180) / Math.PI);
  }, [ex, ey, tx, ty, th]);

  const variants = await page.evaluate(() => window.__shots.sys.models && ['comet', 'kestrel', 'viper', 'nova', 'frost']);
  for (const v of variants) {
    await page.evaluate(([v, x, y]) => {
      const { sys, fig } = window.__shots;
      for (const b of [...sys.buggies]) sys.remove(b);
      // nose toward the west (compass 270 → three yaw +90°), the person beside it on the camera side, near the cockpit
      sys.spawnBuggy({ x, z: -y }, Math.PI / 2, v);
      const c = window.cmusim;
      // the person stands just beyond the buggy (north side), by the cockpit, so nothing hides the shell
      fig.position.set(x - 0.6, c.terrain.heightAt(x - 0.6, y + 0.9), -(y + 0.9));
      fig.rotation.y = 0.5;
    }, [v, SPOT.x, SPOT.y]);
    await lookFrom(SPOT.x - 2.6, SPOT.y - 3.0, SPOT.x - 0.4, SPOT.y + 0.2, 0.5);
    await snap(`buggy_${v}`);
  }
  // lineup: all five in echelon, the person at the end
  await page.evaluate(([x, y]) => {
    const { sys, fig } = window.__shots;
    for (const b of [...sys.buggies]) sys.remove(b);
    ['comet', 'kestrel', 'viper', 'nova', 'frost'].forEach((v, i) => sys.spawnBuggy({ x: x - 4.2 + i * 2.1, z: -(y + i * 0.15) }, Math.PI / 2 - 0.5, v));
    const c = window.cmusim;
    fig.position.set(x + 6.4, c.terrain.heightAt(x + 6.4, y - 0.6), -(y - 0.6));
    fig.rotation.y = -0.6;
  }, [SPOT.x, SPOT.y]);
  await lookFrom(SPOT.x + 0.5, SPOT.y - 6.5, SPOT.x + 1, SPOT.y, 0.3);
  await snap('buggy_lineup');
  // driving: chase cam, then the driver's eye
  await page.evaluate(([x, y]) => {
    const { sys, fig } = window.__shots;
    for (const b of [...sys.buggies]) sys.remove(b);
    fig.visible = false;
    const c = window.cmusim;
    const b = sys.spawnBuggy({ x, z: -y }, Math.PI / 2, 'comet');
    c.teleport(x + 1.2, y - 1, 270);
    sys.enter(b);
    sys.update(1 / 60);
  }, [SPOT.x, SPOT.y]);
  await snap('buggy_drive_chase', 10);
  await page.evaluate(() => { const { sys } = window.__shots; sys.setView('driver'); });
  await snap('buggy_drive_driver', 10);
  const info = await page.evaluate(() => ({ programs: window.cmusim.renderer.info.programs?.length, buggies: window.__shots.sys.buggies.length }));
  console.log(JSON.stringify(info));
  if (errors.length > errs0 || errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
} finally {
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
