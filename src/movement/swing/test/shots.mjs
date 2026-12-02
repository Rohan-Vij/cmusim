// In-app swing check + headless screenshots mid-swing, in one SwiftShader session (holds a render-lock slot).
// Needs a dev server of this checkout: npx vite --port <p> --strictPort
//
//   node src/movement/swing/test/shots.mjs --port 5197 [--out <dir>] [--size 960x540]
// Prints the scenario runs against the app's real colliders (JSON) and writes swing-*.png to --out.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../../../..');
const { acquire, release } = await import(pathToFileURL(path.join(root, 'scripts/render-lock.mjs')).href);
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const port = opt('port', '5197');
const out = path.resolve(opt('out', path.join(root, 'shots')));
const [w, h] = opt('size', '960x540').split('x').map(Number);
fs.mkdirSync(out, { recursive: true });

const owner = `swing-shots:${process.pid}`;
await acquire(owner);
let browser, code = 0;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  // start near the Tepper Quad so Tepper / the E-Tower load their detailed levels
  await page.goto(`http://localhost:${port}/?x=95&y=30&heading=75&nohud&time=16:30&weather=clear`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
  await page.evaluate(() => window.cmusim.ready(3));
  const mod = '/src/movement/swing/test/inapp.ts';
  for (const name of ['tepper', 'mall']) {
    const r = await page.evaluate(([m, n]) => import(m).then((x) => x.run(window.cmusim, n)), [mod, name]);
    console.log(`run ${name}: ${JSON.stringify({ ...r, path: undefined })}`);
    console.log(`  path (local x, north, elev every 0.25 s): ${JSON.stringify(r.path)}`);
    if (!r.ok) code = 1;
  }
  const shots = [
    ['tepper', 1.9, { side: 2, back: 7, up: 2.2, puff: false }, 'swing-tepper-dive'],
    ['tepper', 3.6, { side: -2.5, back: 7, up: 1.5, puff: true }, 'swing-tepper-quad'],
    ['tepper', 4.6, { side: 3, back: 8, up: 3 }, 'swing-tepper-etower'],
    ['mall', 2.2, { side: -2, back: 7, up: 1.8 }, 'swing-mall'],
  ];
  for (const [name, t, o, file] of shots) {
    const s = await page.evaluate(([m, n, tt, oo]) => import(m).then((x) => x.stage(window.cmusim, n, tt, oo)), [mod, name, t, o]);
    await page.evaluate(() => window.cmusim.ready(12));
    const f = path.join(out, `${file}.png`);
    await page.screenshot({ path: f, timeout: 600000 });
    console.log(`shot ${f}: ${JSON.stringify(s)}`);
  }
  if (errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
} catch (e) {
  console.log(`failed: ${e.message}`);
  code = 1;
} finally {
  await browser?.close().catch(() => {});
  release(owner);
}
process.exit(code);
