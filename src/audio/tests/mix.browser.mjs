// The whole sound engine rendered offline in headless Chrome: levels, clipping, voices, CPU per frame.
//
//   node src/audio/tests/mix.browser.mjs [--port 5173] [--only forbes,crowd] [--wav <dir>] [--log]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds the exclusive render lock (scripts/render-lock.mjs; --held: the caller has it). No 3D: the
// scenes are made up in mix.page.js. --wav <dir> writes each scene as a file, for a person to listen to.
// --log: the race car's speed, tyre slip, flaps, knocks and running loops, five times a second.
// Prints a table and exits 1 when a scene clips, is out of its loudness range, takes too many voices or too much CPU.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2), opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : d; };
const held = args.includes('--held'), port = opt('port', '5173'), only = opt('only', ''), dir = opt('wav', ''), owner = `sound-mix:${process.pid}`;
/** RMS range (dBFS) at the default volume */
const RANGE = { quiet_noon: [-62, -34], flight: [-52, -28], pile_up: [-32, -10] }, ANY = [-55, -16];
if (!held) await acquire(owner, { exclusive: true });
let browser, bad = 0;
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  page.on('pageerror', (e) => { bad++; console.log('page error', String(e)); });
  const open = new Set(), lost = [];
  page.on('request', (r) => open.add(r.url())); page.on('requestfinished', (r) => open.delete(r.url())); page.on('requestfailed', (r) => { open.delete(r.url()); lost.push(r.url()); });
  page.on('console', (m) => { if (m.type() === 'error') console.log('console:', m.text()); });
  await page.goto(`http://localhost:${port}/src/audio/tests/mix.html`);
  await page.waitForFunction(() => window.scenes, null, { timeout: 100000, polling: 250 }).catch(async (e) => { console.log('FAIL: the page did not start; still waiting for:', [...open].join(' ') || 'nothing', '\nfailed:', lost.join(' ')); throw e; });
  if (dir) { fs.mkdirSync(dir, { recursive: true }); await page.evaluate(() => { window.wantWav = true; }); }
  if (args.includes('--log')) await page.evaluate(() => { window.wantLog = true; });
  for (const name of await page.evaluate(() => window.scenes)) {
    if (only && !only.split(',').includes(name)) continue;
    const r = await page.evaluate((n) => window.renderScene(n), name), [lo, hi] = RANGE[name] ?? ANY;
    if (dir) fs.writeFileSync(path.join(dir, `${name}.wav`), Buffer.from(r.wav, 'base64'));
    const ok = !r.clipped && !r.bad && r.rmsDb >= lo && r.rmsDb <= hi && r.voices <= 24 && r.updateMs < 0.3;
    if (!ok) bad++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${name.padEnd(14)} peak ${String(r.peakDb).padStart(6)} dB  rms ${String(r.rmsDb).padStart(6)}  first ${String(r.firstDb).padStart(6)}  last ${String(r.lastDb).padStart(6)}  voices ${String(r.voices).padStart(2)}  update ${r.updateMs} ms (worst ${r.worstMs})  render ${r.renderX}x  steps ${r.stats.steps}  refused ${r.stats.refused}  ${r.stats.failed.join(' ')}`);
    for (const [i, l] of r.log.entries()) if (i % 6 === 0 || l[5] > 1 || l[6] > 1) console.log('    ', l.join('  '));
  }
  // every sound by itself, as it will be played: from its recording or made
  const clips = await page.evaluate(() => window.renderClips());
  for (const c of clips) {
    if (dir && c.wav) fs.writeFileSync(path.join(dir, `clip-${c.name}-${c.variant}.wav`), Buffer.from(c.wav, 'base64'));
    const ok = c.silent ? ['dove', 'pigeon'].includes(c.name) : c.bad === 0 && c.peak <= 1 && c.lead < (['geese', 'thunder_far'].includes(c.name) ? 1500 : 60) && (!c.loop || c.seam < 1.5);
    if (!ok) bad++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${`${c.name} ${c.variant}`.padEnd(16)} ${c.silent ? 'silent' : `${c.recorded ? 'recorded' : 'made    '} ${c.seconds.toFixed(2).padStart(5)} s  peak ${c.peak.toFixed(2)}  rms ${c.rmsDb} dB  lead ${c.lead} ms${c.loop ? `  seam ${c.seam.toFixed(2)}` : ''}`}`);
  }
} finally { await browser?.close(); if (!held) release(owner); }
process.exit(bad ? 1 : 0);
