// Walk audit: headless, deterministic clipping and passage test of the player controller against the real
// collision world (heroes, procedural buildings, landscape, bridges, trees). Prints a table; exit code 1 when
// any run penetrates (tunnel, visual, under, trunk; see walk-audit.page.js) or a passage fails.
//
//   node scripts/walk-audit.mjs [--port 5173] [--only hero,procedural,landscape,bridges,trees,passage]
//        [--hero purnell,cic] [--angles 16] [--offsets 0,40] [--modes walk,run,fly,flyfast,flyroof] [--json out.json]
//        [--map "x,y,w,h;x,y,w,h"]  print clearance maps (1 m cells) around points; audits too only with --only
//
// Without --port it starts its own Vite dev server on a free port for this checkout and stops it at the end.
// The in-page half is scripts/walk-audit.page.js (imported through the dev server, so it runs on the app's own
// modules). Every run steps player.update(1/30) in a loop; nothing depends on frame timing. Holds a
// render-lock slot (scripts/render-lock.mjs) while the headless browser is open.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const list = (name) => opt(name)?.split(',').map((s) => s.trim()).filter(Boolean);
const num = (name) => (opt(name) != null ? Number(opt(name)) : undefined);

/** Covered passages that must be walkable end to end at eye height (local east / north). */
const PASSAGES = [
  // the two-storey arcade along Purnell's Cut front (4.8 m deep behind 1.3 m piers, slab at 17.45, soffit 26.0)
  { name: 'purnell-arcade S-N', from: [178.1, -195.06], to: [198.92, -118.54] },
  { name: 'purnell-arcade N-S', from: [198.92, -118.54], to: [178.1, -195.06] },
  // the Gates west undercroft: 3 m deep under the cantilever soffit (10.6), along (57.8,-144.3) -> (52.8,-163.3) ->
  // (44.9,-184.0), walked 1.5 m inside the recess line
  { name: 'gates-undercroft N', from: [59.25, -144.68], to: [54.25, -163.68] },
  { name: 'gates-undercroft S', from: [54.2, -163.83], to: [46.3, -184.53] },
  // the lawn under the Randy Pausch bridge between Gates and Purnell
  { name: 'pausch-bridge underpass', from: [125, -190], to: [125, -208] },
]

const audit = {
  only: list('only'), hero: list('hero'), angles: num('angles'), modes: list('modes'),
  offsets: list('offsets')?.map(Number), procedural: num('procedural'), lines: num('lines'), trees: num('trees'),
  objects: num('objects'), passages: PASSAGES, maxFailures: num('max-failures') ?? 80,
};
const maps = opt('map')?.split(';').map((m) => m.split(',').map(Number));

let server = null;
let port = opt('port');
if (!port) {
  const { createServer } = await import('vite');
  server = await createServer({ root: ROOT, logLevel: 'error', server: { port: 5199, strictPort: false, hmr: false, watch: null } });
  await server.listen();
  port = String(server.config.server.port ?? 5199);
  const addr = server.httpServer?.address();
  if (addr && typeof addr === 'object') port = String(addr.port);
}

const owner = process.env.RENDER_LOCK_OWNER || `walk-audit:${process.pid}`;
await acquire(owner, { timeout: 7200 });
let browser, code = 0;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 480, height: 270 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const start = maps ? `x=${maps[0][0]}&y=${maps[0][1]}&` : '';
  await page.goto(`http://localhost:${port}/?${start}quality=low&plants=0&grass=0&nohud&weather=clear`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await page.evaluate(() => window.cmusim.ready(2));
  // stop the render loop's own player updates from moving the body between our steps
  await page.evaluate(() => { const r = window.cmusim.renderer; r.setAnimationLoop(null); });
  for (const map of maps ?? []) {
    const rows = await page.evaluate(`import('/scripts/walk-audit.page.js').then((m) => m.clearanceMap(window.cmusim, ${JSON.stringify({ x: map[0], y: map[1], w: map[2] ?? 40, h: map[3] ?? 40 })}))`);
    console.log(`clearance map around (${map[0]}, ${map[1]}), ${map[2] ?? 40} × ${map[3] ?? 40} m, north up, 1 m cells: '.' open sky, digit = clearance over the floor (m), '#' < 1.85 m`);
    for (const r of rows) console.log('  ' + r);
  }
  if (!maps || audit.only) {
    const res = await page.evaluate(`import('/scripts/walk-audit.page.js').then((m) => m.run(window.cmusim, ${JSON.stringify(audit)}))`);
    print(res);
    if (opt('json')) fs.writeFileSync(opt('json'), JSON.stringify(res, null, 1));
    if (res.totals.failed > 0 || res.passages.some((p) => !p.ok)) code = 1;
  }
  if (errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
} catch (e) {
  console.log(`walk-audit failed: ${e.stack ?? e.message}`);
  code = 2;
} finally {
  await browser?.close().catch(() => {});
  release(owner);
  await server?.close();
}
process.exit(code);

function print(res) {
  const pad = (s, n) => String(s).padEnd(n);
  const lpad = (s, n) => String(s).padStart(n);
  console.log(`walk audit | controller: ${res.controller} | ${res.steps} stepped updates in ${(res.ms / 1000).toFixed(1)} s | ${res.skippedStarts ?? 0} starts skipped (inside geometry) | update ${res.updateMsAvg} ms avg, ${res.updateMsMax} ms max`);
  const cols = ['runs', 'tunnel', 'visual', 'under', 'trunk', 'failed', 'enclosed', 'blocked'];
  const label = { enclosed: 'inside*', blocked: 'blocked*' };
  console.log(pad('category', 16) + pad('target', 30) + cols.map((c) => lpad(label[c] ?? c, 9)).join('') + lpad('eyeNear', 9));
  // collapse to one line per (category, target)
  for (const r of res.table) {
    console.log(pad(r.cat, 16) + pad(r.target.slice(0, 29), 30) + cols.map((c) => lpad(r[c], 9)).join('') + lpad(r.eyeNear ?? '-', 9));
  }
  console.log(pad('TOTAL', 46) + cols.map((c) => lpad(res.totals[c] ?? 0, 9)).join(''));
  console.log('failed = runs with a tunnel, visual, under or trunk penetration. * information only: inside = ended in a footprint, boxed in ' +
    '(arcades and recesses count too); blocked = a stair or ramp run that did not get to the far end.');
  const near = res.table.filter((r) => r.eyeNear != null && r.eyeNear < 0.1);
  if (near.length) {
    console.log('\neye within 0.1 m of a surface (near-plane clipping):');
    for (const r of near) console.log(`  ${r.cat} ${r.target}: ${r.eyeNear} m at ${JSON.stringify(r.eyeNearAt)} (${JSON.stringify(r.eyeNearRun)})`);
  }
  if (res.failures.length) {
    console.log(`\nfirst ${res.failures.length} failing runs:`);
    for (const f of res.failures) console.log('  ' + JSON.stringify(f));
  }
  if (res.passages.length) {
    console.log('\npassages:');
    for (const p of res.passages) {
      console.log(`  ${p.ok ? 'ok  ' : 'FAIL'} ${pad(p.name, 40)} ${pad(p.mode, 5)} ${p.length} m | progress ${p.progress} m, off line ≤ ${p.lateral} m | feet ≤ ${p.maxFeetAboveTerrain} m over terrain | ` +
        `headroom over eye ≥ ${p.minHeadroomOverEye ?? 'open'} m | eye ≥ ${p.eyeNear ?? '-'} m from surfaces${p.tunnel ? ` | TUNNEL ${p.tunnel}` : ''}`);
      if (!p.ok) console.log('       trace [E, N, feet, over terrain]: ' + JSON.stringify(p.trace));
    }
  }
}
