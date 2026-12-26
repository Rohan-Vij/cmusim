// The whole sound engine rendered offline in headless Chrome: levels, clipping, voices, CPU per frame.
//
//   node src/audio/tests/mix.browser.mjs [--port 5173] [--only forbes,crowd] [--wav <dir>]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot (scripts/render-lock.mjs). No 3D: the
// scenes are made up in mix.page.js. --wav <dir> writes each scene as a file, for a person to listen to.
// Prints a table and exits 1 when a scene clips, is out of its loudness range, takes too many voices or too much CPU.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2), opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const port = opt('port', '5173'), only = opt('only', ''), dir = opt('wav', ''), owner = `sound-mix:${process.pid}`;
/** RMS range (dBFS) at the default volume */
const RANGE = { quiet_noon: [-62, -34], flight: [-52, -28], pile_up: [-32, -10] }, ANY = [-55, -16];
await acquire(owner);
let browser, bad = 0;
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  page.on('pageerror', (e) => { bad++; console.log('page error', String(e)); });
  await page.goto(`http://localhost:${port}/src/audio/tests/mix.html`);
  await page.waitForFunction(() => window.scenes, null, { timeout: 60000 });
  if (dir) { fs.mkdirSync(dir, { recursive: true }); await page.evaluate(() => { window.wantWav = true; }); }
  for (const name of await page.evaluate(() => window.scenes)) {
    if (only && !only.split(',').includes(name)) continue;
    const r = await page.evaluate((n) => window.renderScene(n), name), [lo, hi] = RANGE[name] ?? ANY;
    if (dir) fs.writeFileSync(path.join(dir, `${name}.wav`), Buffer.from(r.wav, 'base64'));
    const ok = !r.clipped && !r.bad && r.rmsDb >= lo && r.rmsDb <= hi && r.voices <= 24 && r.updateMs < 0.3;
    if (!ok) bad++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${name.padEnd(14)} peak ${String(r.peakDb).padStart(6)} dB  rms ${String(r.rmsDb).padStart(6)}  first ${String(r.firstDb).padStart(6)}  last ${String(r.lastDb).padStart(6)}  voices ${String(r.voices).padStart(2)}  update ${r.updateMs} ms (worst ${r.worstMs})  render ${r.renderX}x  steps ${r.stats.steps}  refused ${r.stats.refused}  ${r.stats.failed.join(' ')}`);
  }
} finally { await browser?.close(); release(owner); }
process.exit(bad ? 1 : 0);
