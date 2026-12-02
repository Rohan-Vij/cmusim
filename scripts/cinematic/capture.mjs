// Frame-by-frame capture of the cinematic (src/cinematic/) to PNG, then (optionally) an ffmpeg encode.
// The page never runs on its own clock here: for each frame the script asks the app to render cut time
// t = i / fps (after hero streaming settles) and returns the composited frame, so the output is identical on
// every run and any frame range can be re-rendered alone (--from / --to, --resume).
//
//   node scripts/cinematic/capture.mjs [options]
//
//   --port 5173          the running app (vite dev, or `vite preview` of a production build)
//   --serve dev|preview  start that server on --port for this run and stop it afterwards
//   --cut main|vertical  which cut of scripts/cinematic/shots.json (default main)
//   --shots <file>       another shot list (default scripts/cinematic/shots.json, sent to the page as is)
//   --scale 1            output size multiplier (cut size × scale)
//   --ssaa <n>           supersampling (render at n × output, downsample; default from shots.json)
//   --quality <q>        low | medium | high | ultra (default from shots.json)
//   --from N --to M      frame range [N, M) (default the whole cut)
//   --shot <id> --seconds S   just S seconds starting at that shot
//   --out <dir>          frame folder (default scripts/cinematic/out/<cut>)
//   --resume             skip frames that already exist
//   --fresh              render every frame (by default a frame already in the frame cache is reused, see below)
//   --cache <dir>        the frame cache (default scripts/cinematic/out/cache)
//   --jpeg <q>           write JPEG (quality 0-100) instead of PNG
//   --stills "id@u,…"    one still per shot at fraction u (0..1) instead of a sequence (u default 0.5)
//   --encode             run scripts/cinematic/encode.mjs on the frames afterwards (--share <MB> also writes a copy under that size)
//   --gpu                the real Chrome (installed Google Chrome) on the real GPU, headed, holding the
//                        exclusive render lock: the only way to render the final video
//   --test               quick headless check: --scale 0.25 --ssaa 1 --quality low --seconds 3 (--shot cut-golden)
//
// Headless runs use SwiftShader and hold one render-lock slot (scripts/render-lock.mjs); --gpu holds the
// exclusive lock and refreshes it while it runs. Math.random is seeded, so precipitation is reproducible too.
//
// Frame cache: every rendered frame is also kept under <cache>/<shot id>-<key>/<k>.<ext>, k = the shot-local frame
// (shot-local time × fps). The key hashes everything a frame depends on: the shot's JSON, the render settings
// (quality, ssaa, scale, size, fps, letterbox, labels, date, season, image type), the entry's trim and length when
// the shot has a fade or a title card (those are timed from the entry), and the content (git tree hashes of src/,
// public/ and index.html plus a hash of their uncommitted changes and untracked files). Any other cut that needs the
// same shot frames at the same settings on the same content reuses them instead of rendering; --fresh renders anyway.
// scripts/cinematic/assemble.mjs builds a cut from frame folders without rendering (an edit list of frame ranges).
import { spawn, spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { acquire, release } from '../render-lock.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const args = process.argv.slice(2);
const flag = (n) => args.includes(`--${n}`);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 && i + 1 < args.length ? args[i + 1] : d; };

const test = flag('test');
const gpu = flag('gpu');
const port = opt('port', process.env.PORT ?? '5173');
const shotsFile = path.resolve(opt('shots', path.join(here, 'shots.json')));
const list = JSON.parse(fs.readFileSync(shotsFile, 'utf8'));
const defaults = list.defaults ?? {};
const cut = opt('cut', 'main');
const scale = Number(opt('scale', test ? '0.25' : '1'));
const ssaa = Number(opt('ssaa', test ? '1' : String(defaults.ssaa ?? 1)));
const quality = opt('quality', test ? 'low' : defaults.quality ?? 'ultra');
const shotId = opt('shot', test ? 'cut-golden' : null);
const seconds = opt('seconds', test ? '3' : null);
const outDir = path.resolve(opt('out', path.join(here, 'out', test ? `${cut}-test` : cut)));
const jpeg = opt('jpeg', null);
const stills = opt('stills', null);
const resume = flag('resume');
const fresh = flag('fresh');
const cacheRoot = path.resolve(opt('cache', path.join(here, 'out', 'cache')));
const serve = opt('serve', null);

const owner = process.env.RENDER_LOCK_OWNER || `cinematic:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fmtT = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;

/** hard link (same volume), else copy */
function link(src, dst) {
  try { fs.rmSync(dst, { force: true }); fs.linkSync(src, dst); } catch { fs.copyFileSync(src, dst); }
}

/** what the page renders from: the committed trees of src/, public/ and index.html, plus uncommitted changes */
function contentHash() {
  const git = (a) => spawnSync('git', a, { cwd: root, encoding: 'utf8', maxBuffer: 1 << 28 }).stdout ?? '';
  const h = crypto.createHash('sha1');
  for (const p of ['src', 'public', 'index.html']) h.update(git(['rev-parse', `HEAD:${p}`]));
  h.update(git(['diff', 'HEAD', '--', 'src', 'public', 'index.html']));
  for (const f of git(['ls-files', '--others', '--exclude-standard', '--', 'src', 'public']).split('\n').filter(Boolean)) {
    const st = fs.statSync(path.join(root, f), { throwIfNoEntry: false });
    h.update(`${f}:${st?.size}:${st?.mtimeMs}\n`);
  }
  return h.digest('hex');
}

/**
 * The frame cache for this capture: lookup(i) gives the cached file for cut frame i (or null), store(i, file) keeps a
 * rendered frame. Frames are keyed per shot (see the header): a frame is only cached when it sits on the shot's own
 * frame grid (shot-local time × fps a whole number).
 */
function frameCache(info, ext, jpegQ) {
  const content = contentHash();
  const cut = list.cuts?.[info.cut] ?? {};
  const render = {
    quality: info.quality, ssaa, scale, fps: info.fps, size: [info.width, info.height], letterbox: cut.letterbox ?? defaults.letterbox ?? false,
    labels: cut.labels !== false, date: defaults.date ?? null, season: defaults.season ?? null, ext, jpeg: jpegQ ?? null,
  };
  const entries = info.shots.map((e) => {
    const shot = list.shots.find((s) => s.id === e.id) ?? {};
    const timedByEntry = !!(shot.card || shot.fade?.in || shot.fade?.out || defaults.fade?.in || defaults.fade?.out);
    const labels = shot.caption ? render.labels : null;
    const key = crypto.createHash('sha1').update(JSON.stringify({
      v: 1, content, render: { ...render, labels }, shot, entry: timedByEntry ? [e.from, e.dur] : null,
    })).digest('hex').slice(0, 16);
    return { ...e, dir: path.join(cacheRoot, `${e.id}-${key}`) };
  });
  const at = (i) => {
    const t = i / info.fps;
    let k = 0;
    while (k < entries.length - 1 && t >= entries[k + 1].start - 1e-9) k++;
    const e = entries[k];
    const f = (e.from + t - e.start) * info.fps;
    const n = Math.round(f);
    return Math.abs(f - n) < 1e-3 ? path.join(e.dir, `${n}.${ext}`) : null;
  };
  return {
    lookup(i) { const p = at(i); return p && fs.existsSync(p) ? p : null; },
    store(i, file) {
      const p = at(i);
      if (!p) return;
      fs.mkdirSync(path.dirname(p), { recursive: true });
      link(file, p);
    },
  };
}

let server = null;
async function startServer() {
  if (!serve) return;
  const cmd = serve === 'preview' ? ['vite', 'preview', '--port', port, '--strictPort'] : ['vite', '--port', port, '--strictPort'];
  console.log(`starting ${cmd.join(' ')} …`);
  server = spawn(process.platform === 'win32' ? 'npx.cmd' : 'npx', cmd, { cwd: root, stdio: ['ignore', 'pipe', 'pipe'], shell: process.platform === 'win32' });
  server.stdout.on('data', () => {});
  server.stderr.on('data', (d) => process.stderr.write(d));
  for (let i = 0; i < 120; i++) {
    try { const r = await fetch(`http://localhost:${port}/`); if (r.ok) return; } catch { /* not yet */ }
    await sleep(500);
  }
  throw new Error(`the server on port ${port} did not come up`);
}
function stopServer() {
  if (!server) return;
  // the shell wrapper on Windows: kill the whole tree, and wait for it (an async taskkill dies with process.exit and
  // leaves the server listening)
  if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(server.pid), '/T', '/F'], { stdio: 'ignore' });
  else server.kill('SIGTERM');
  server = null;
}

await acquire(owner, { exclusive: gpu, timeout: gpu ? 3600 : 1800 });
// refresh the lock while we hold it (stale after 10 min for a slot, 30 min for the exclusive lock), also when an
// outer process took it as RENDER_LOCK_OWNER (re-acquiring with the same owner only refreshes the record)
const heartbeat = setInterval(() => { acquire(owner, { exclusive: gpu, timeout: 5 }).catch(() => {}); }, 60000);
let browser, code = 0;
try {
  await startServer();
  browser = gpu
    ? await chromium.launch({
      channel: 'chrome', headless: false,
      args: ['--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--force-device-scale-factor=1'],
    })
    : await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const size = list.cuts?.[cut]?.size ?? [1920, 1080];
  const vw = Math.max(320, Math.round(size[0] * scale)), vh = Math.max(240, Math.round(size[1] * scale));
  const page = await browser.newPage({ viewport: { width: Math.min(vw, 1920), height: Math.min(vh, 1080) }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); if (m.text().startsWith('[cinematic]')) console.log(`  page: ${m.text()}`); });
  // seeded Math.random (mulberry32): particle seeds and the like come out the same every run
  await page.addInitScript(() => {
    let a = 0x9e3779b9;
    Math.random = () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  });
  const q = new URLSearchParams({ cinematic: '', capture: '', live: '0', quality, nohud: '' });
  if (defaults.date) q.set('date', defaults.date);
  if (defaults.season) q.set('season', defaults.season);
  q.set('time', '12:00');
  const url = `http://localhost:${port}/?${q.toString().replace(/=(&|$)/g, '$1')}`;
  console.log(`${gpu ? 'Chrome (real GPU)' : 'headless (SwiftShader)'} → ${url}`);
  const t0 = Date.now();
  await page.goto(url, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 900000 });
  console.log(`app ready in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  // src/main.ts loads the chunk for ?cinematic once it is hooked up; in dev, load it from source otherwise
  await page.evaluate(async () => {
    for (let i = 0; i < 40 && !window.cmusim.cinematic; i++) await new Promise((r) => setTimeout(r, 250));
    if (!window.cmusim.cinematic) {
      const m = await import(/* @vite-ignore */ '/src/cinematic/index.ts');
      await m.installCinematic(window.cmusim, { capture: true });
    }
  });
  const info = await page.evaluate((o) => window.cmusim.cinematic.begin(o), { cut, scale, ssaa, quality, json: list });
  console.log(`cut ${info.cut}: ${info.frames} frames @ ${info.fps} fps (${info.duration.toFixed(1)} s), ${info.width}×${info.height} ` +
    `(rendered ${info.renderSize.join('×')}), quality ${info.quality}`);
  for (const w of info.warnings) console.log(`  warning: ${w}`);
  for (const s of info.shots) if (s.placeholder) console.log(`  placeholder in ${s.id}: ${s.placeholder}`);
  fs.mkdirSync(outDir, { recursive: true });
  const ext = jpeg ? 'jpg' : 'png';
  const type = jpeg ? 'image/jpeg' : 'image/png';
  const jq = jpeg ? Number(jpeg) / 100 : undefined;
  // unlink first: a frame may be a hard link into the frame cache, which must never be written through
  const save = (file, dataUrl) => { fs.rmSync(file, { force: true }); fs.writeFileSync(file, Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64')); };

  if (stills) {
    for (const spec of stills.split(',')) {
      const [id, u = '0.5'] = spec.trim().split('@');
      const t1 = Date.now();
      const data = await page.evaluate(([i, uu, ty]) => window.cmusim.cinematic.still(i, uu, ty), [id, Number(u), type]);
      const file = path.join(outDir, `${id}@${u}.${ext}`);
      save(file, data);
      console.log(`  still ${file} (${((Date.now() - t1) / 1000).toFixed(1)} s)`);
    }
  } else {
    let from = Number(opt('from', '0')), to = Number(opt('to', String(info.frames)));
    if (shotId) {
      const s = info.shots.find((x) => x.id === shotId);
      if (!s) throw new Error(`shot "${shotId}" is not in cut ${cut} (${info.shots.map((x) => x.id).join(', ')})`);
      from = Math.round(s.start * info.fps);
      to = Math.round((s.start + s.dur) * info.fps);
    }
    if (seconds) to = Math.min(to, from + Math.round(Number(seconds) * info.fps));
    to = Math.min(to, info.frames);
    const cache = frameCache(info, ext, jpeg);
    fs.writeFileSync(path.join(outDir, 'capture.json'), JSON.stringify({ ...info, from, to, ext, url, gpu, ssaa, scale, at: new Date().toISOString() }, null, 1));
    const t1 = Date.now();
    let done = 0, reused = 0;
    for (let i = from; i < to; i++) {
      const file = path.join(outDir, `frame_${String(i).padStart(5, '0')}.${ext}`);
      if (resume && fs.existsSync(file)) continue;
      const cached = cache.lookup(i);
      if (cached && !fresh) { link(cached, file); reused++; continue; }
      const data = await page.evaluate(([f, ty, qq]) => window.cmusim.cinematic.captureFrame(f, ty, qq), [i, type, jq]);
      save(file, data);
      cache.store(i, file);
      done++;
      const per = (Date.now() - t1) / 1000 / done;
      if (done === 1 || done % 10 === 0 || i === to - 1) console.log(`  frame ${i + 1 - from}/${to - from}  ${per.toFixed(2)} s/frame  ETA ${fmtT(per * (to - i - 1))}`);
    }
    console.log(`${done} frames rendered${reused ? `, ${reused} reused from the frame cache` : ''} → ${outDir} in ${fmtT((Date.now() - t1) / 1000)}`);
  }
  if (errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
} catch (e) {
  console.log(`capture failed: ${e.stack ?? e.message}`);
  code = 1;
} finally {
  await browser?.close().catch(() => {});
  stopServer();
  if (heartbeat) clearInterval(heartbeat);
  if (!outer) release(owner);
}
if (!code && flag('encode') && !stills) {
  const share = opt('share', null);
  const enc = spawn(process.execPath, [path.join(here, 'encode.mjs'), outDir, ...(share ? ['--share', share] : [])], { stdio: 'inherit' });
  code = await new Promise((r) => enc.on('exit', r));
}
process.exit(code);
