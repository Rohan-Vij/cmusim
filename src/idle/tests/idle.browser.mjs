// Sit and watch (src/app/idle.ts, src/idle) in the real app, headless:
//
//   node src/idle/tests/idle.browser.mjs [--port 5173] [--only desktop,phone] [--shots <dir>]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot per device (scripts/render-lock.mjs).
// 1. Desktop: enter the world; with ?idle=3 the tour starts by itself after 3 s of no input; the HUD, minimap and
//    crosshair fade out, the camera leaves the player, a caption shows the place; the player's feet, heading and
//    view mode never change and nothing reaches the game. Each way out is checked separately (Space, W held with key
//    repeats, a left click, the wheel, moving the mouse): the tour ends, that input does nothing (no jump, no step, no
//    web, no zoom, no turn) and the camera is back exactly where it was. N starts it at once; first person comes back as
//    first person; an open panel (the full map) keeps it from starting; the pause screen's `> idle` line turns the
//    automatic start off (stored) and on. cmusim.idle.tour.validate() finds nothing in the real colliders.
// 2. Phone (iPhone 13 emulation, touch controls): a tap enters; the tour starts by itself; the touch controls fade out
//    and the caption sits inside the screen; a tap only brings the player back (no jump, no turn, the controls back,
//    the virtual lock still held); Menu > WATCH starts it again and a tap ends it.
// --shots <dir> saves a screenshot of each screen checked (for a person to look at; nothing compares them).
// Prints a JSON report; exit 1 when a check fails.
import fs from 'node:fs';
import path from 'node:path';
import { chromium, devices } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5173');
const only = new Set(opt('only', 'desktop,phone').split(','));
const shots = opt('shots', null);
if (shots) fs.mkdirSync(shots, { recursive: true });
const URL_BASE = `http://localhost:${port}/?weather=clear&time=15:30&date=2026-10-17&idle=3`;
// the automatic start is held off (cmusim.idle.auto = false) while a pose is taken and after its own check

const report = { ok: true, checks: {}, failures: [] };
const check = (name, ok, info) => {
  report.checks[name] = { ok: !!ok, ...(info && typeof info === 'object' ? info : { info }) };
  if (!ok) { report.ok = false; report.failures.push(name); }
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();
const log = (m) => process.stderr.write(`[idle ${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s] ${m}\n`);
const shot = async (page, name) => { if (shots) await page.screenshot({ path: path.join(shots, `${name}.png`), timeout: 180000 }); };

/** the player's pose and everything the tour must leave alone */
const POSE = () => {
  const c = window.cmusim, p = c.player, cam = c.camera;
  return {
    cam: [cam.position.x, cam.position.y, cam.position.z, cam.rotation.x, cam.rotation.y, cam.rotation.z, cam.fov],
    feet: [p.feet.x, p.feet.y, p.feet.z], heading: p.state.heading, vy: p.state.velocity.y, mode: p.modeId,
    view: c.avatar.view, rig: c.avatar.rig.mode, zoom: c.avatar.rig.distance, locked: p.controls.isLocked, active: !!c.idle.tour?.active, shot: c.idle.tour?.shot ?? null,
  };
};
const near = (a, b, eps) => a.length === b.length && a.every((v, i) => Math.abs(v - b[i]) <= eps);
const frames = (page, n) => page.evaluate((k) => window.cmusim.ready(k), n);
async function waitFor(page, fn, ms, what) {
  const until = Date.now() + ms;
  while (Date.now() < until) { if (await page.evaluate(fn)) return true; await sleep(200); }
  log(`timed out: ${what}`);
  return false;
}

async function open(browser, device, query = '') {
  const ctx = await browser.newContext({ ...device });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(`${URL_BASE}${query}`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await frames(page, 3);
  return { ctx, page, errors };
}

/** a tour by N, then `exit` (an input), then the checks that the input did nothing */
async function exitCheck(page, name, exit, extra = {}) {
  await page.keyboard.press('KeyN');
  const on = await waitFor(page, () => window.cmusim.idle.tour?.active && window.cmusim.idle.tour.shot, 120000, `${name}: tour by N`);
  await frames(page, 4);
  const before = await page.evaluate(() => window.__idleBefore);
  const during = await page.evaluate(POSE);
  await exit();
  await frames(page, 12);
  const after = await page.evaluate(POSE);
  const ok = on && !after.active && near(after.feet, before.feet, 0.01) && Math.abs(after.vy) < 1e-3 && after.mode === 'walk' && Math.abs(after.heading - before.heading) < 1e-6 &&
    near(after.cam, before.cam, extra.camEps ?? 1e-3) && after.view === before.view && Math.abs(after.zoom - before.zoom) < 1e-6 && after.locked === before.locked;
  check(`exit by ${name}`, ok, { on, during: { shot: during.shot, active: during.active, rig: during.rig }, before, after });
  return ok;
}

async function desktop(browser) {
  const owner = `idle-desktop:${process.pid}`;
  await acquire(owner);
  let ctx;
  try {
    log('desktop');
    const o = await open(browser, { viewport: { width: 960, height: 540 } });
    ctx = o.ctx;
    const page = o.page;
    // the setting line on the pause screen
    const line = await page.evaluate(() => {
      const b = document.querySelector('#overlay .av-idle button');
      if (!b) return null;
      const was = b.textContent;
      b.click();
      const off = [b.textContent, localStorage.getItem('cmusim:idle'), window.cmusim.idle.auto];
      b.click();
      return { was, off, on: [b.textContent, localStorage.getItem('cmusim:idle'), window.cmusim.idle.auto] };
    });
    check('pause screen setting toggles and is stored', line && line.off[1] === 'off' && line.off[2] === false && line.on[1] === 'on' && line.on[2] === true, line);
    // enter: a click on the overlay (the pointer lock, where headless grants it; else its stand-in); the automatic
    // start is held off while the pose is taken (headless frames are slow)
    await page.evaluate(() => { window.cmusim.idle.auto = false; });
    await page.mouse.click(480, 300);
    await frames(page, 3);
    const realLock = await page.evaluate(() => window.cmusim.player.controls.isLocked);
    if (!realLock) await page.evaluate(() => { window.cmusim.player.controls.isLocked = true; document.getElementById('overlay').hidden = true; });
    check('in the world', await page.evaluate(() => document.getElementById('overlay').hidden), { realPointerLock: realLock });
    // stand still (the automatic start held off meanwhile: headless frames are slow): the pose the tour must give back
    await frames(page, 20);
    await page.evaluate((f) => { window.__idleBefore = (0, eval)(`(${f})`)(); }, POSE.toString());
    // 1. by itself after ?idle=3
    await page.evaluate(() => { window.cmusim.idle.auto = true; });
    const started = await waitFor(page, () => window.cmusim.idle.tour?.active, 120000, 'auto start');
    await waitFor(page, () => document.querySelector('#idle-tour .it-cap.on'), 120000, 'caption');
    await frames(page, 4);
    const tour = await page.evaluate(() => {
      const c = window.cmusim, cam = c.camera, f = c.player.feet;
      const op = (id) => { const el = document.getElementById(id); return el ? Number(getComputedStyle(el).opacity) : null; };
      return {
        shot: c.idle.tour.shot, away: Math.hypot(cam.position.x - f.x, cam.position.z - f.z),
        hud: op('hud'), minimap: op('minimap'), crosshair: op('crosshair'),
        caption: document.querySelector('#idle-tour .it-cap b')?.textContent, font: getComputedStyle(document.querySelector('#idle-tour .it-cap b')).fontFamily,
        hint: document.querySelector('#idle-tour .it-hint')?.textContent,
      };
    });
    const mid = await page.evaluate(POSE);
    const before = await page.evaluate(() => window.__idleBefore);
    check('starts by itself after ?idle=3', started && !!tour.shot, tour);
    check('the UI fades out, the caption shows in the UI font', tour.hud === 0 && (tour.minimap ?? 0) === 0 && tour.crosshair === 0 && !!tour.caption && /VT323/.test(tour.font), tour);
    check('the camera tours, the player stays', tour.away > 15 && near(mid.feet, before.feet, 0.01) && mid.view === before.view && mid.mode === 'walk',
      { away: tour.away, feet: [mid.feet, before.feet] });
    await shot(page, 'desktop-tour');
    // the auto tour's exit: Space (no jump); from here on N only (the automatic start would come back every 3 s)
    await page.evaluate(() => { window.cmusim.idle.auto = false; });
    await page.keyboard.press('Space');
    await frames(page, 12);
    const a1 = await page.evaluate(POSE);
    check('exit by Space (auto tour): no jump, the same camera and heading', !a1.active && near(a1.feet, before.feet, 0.01) && Math.abs(a1.vy) < 1e-3 && near(a1.cam, before.cam, 1e-3) &&
      Math.abs(a1.heading - before.heading) < 1e-6 && a1.locked === before.locked, { before, after: a1 });
    await shot(page, 'desktop-back');
    // 2. each way out, by N
    await exitCheck(page, 'W held (with key repeats)', async () => {
      await page.keyboard.down('KeyW');
      for (let i = 0; i < 8; i++) { await page.evaluate(() => document.body.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', key: 'w', repeat: true, bubbles: true }))); await sleep(60); } // on body, where the browser sends its repeats
      await frames(page, 6);
      await page.keyboard.up('KeyW');
    });
    await exitCheck(page, 'left click (no web)', async () => { await page.mouse.down(); await frames(page, 4); await page.mouse.up(); });
    await exitCheck(page, 'right click (no zip)', async () => { await page.mouse.down({ button: 'right' }); await frames(page, 2); await page.mouse.up({ button: 'right' }); });
    await exitCheck(page, 'wheel (no zoom)', async () => { for (let i = 0; i < 5; i++) { await page.mouse.wheel(0, 120); await sleep(40); } });
    await exitCheck(page, 'moving the mouse (no turn)', async () => {
      await page.evaluate(() => { for (let i = 0; i < 6; i++) document.dispatchEvent(new MouseEvent('mousemove', { movementX: 6, movementY: 2, bubbles: true })); });
    });
    // 3. first person comes back as first person
    await page.keyboard.press('KeyV');
    await frames(page, 6);
    await page.evaluate((f) => { window.__idleBefore = (0, eval)(`(${f})`)(); }, POSE.toString());
    const fp = await page.evaluate(() => window.cmusim.avatar.view);
    await exitCheck(page, 'a key in first person (E)', async () => { await page.keyboard.press('KeyE'); });
    const info = report.checks['exit by a key in first person (E)'];
    check('first person: third person while away, first person back', fp === 'first' && info.during.rig === 'third' && info.after.view === 'first', { fp, during: info.during.rig, after: info.after.view });
    await page.keyboard.press('KeyV');
    await frames(page, 4);
    // 4. not with a panel open
    await page.keyboard.press('KeyM');
    await frames(page, 4);
    const mapOpen = await page.evaluate(() => !!window.cmusim.minimap?.isFullOpen);
    if (!realLock) await page.evaluate(() => { window.cmusim.player.controls.isLocked = true; });
    await sleep(6000);
    await frames(page, 4);
    const withPanel = await page.evaluate(() => !!window.cmusim.idle.tour?.active);
    check('no tour with the full map open', mapOpen && !withPanel, { mapOpen, withPanel });
    await page.keyboard.press('KeyM');
    await frames(page, 4);
    // 5. the real colliders
    const v = await page.evaluate(() => window.cmusim.idle.tour.validate());
    check('every shot clear of the colliders, terrain and crowns', v.fails.length === 0, { shots: v.shots, samples: v.samples, fails: v.fails.slice(0, 10) });
    if (o.errors.length) check('no page errors', false, { errors: o.errors.slice(0, 5) });
  } finally {
    await ctx?.close().catch(() => {});
    release(owner);
  }
}

async function phone(browser) {
  const owner = `idle-phone:${process.pid}`;
  await acquire(owner);
  let ctx;
  try {
    log('phone');
    const o = await open(browser, devices['iPhone 13']);
    ctx = o.ctx;
    const page = o.page;
    await page.evaluate(() => { window.cmusim.idle.auto = false; });
    await page.touchscreen.tap(195, 420);
    await frames(page, 4);
    const entered = await page.evaluate(() => window.cmusim.player.controls.isLocked && document.getElementById('overlay').hidden);
    check('phone: a tap enters', entered);
    await frames(page, 20);
    await page.evaluate((f) => { window.__idleBefore = (0, eval)(`(${f})`)(); }, POSE.toString());
    await page.evaluate(() => { window.cmusim.idle.auto = true; });
    const started = await waitFor(page, () => window.cmusim.idle.tour?.active, 120000, 'phone auto start');
    await waitFor(page, () => document.querySelector('#idle-tour .it-cap.on'), 120000, 'phone caption');
    await frames(page, 4);
    const ui = await page.evaluate(() => {
      const r = document.querySelector('#idle-tour .it-cap').getBoundingClientRect();
      const t = document.getElementById('touch');
      return { touchOpacity: t ? Number(getComputedStyle(t).opacity) : null, cap: [r.left, r.top, r.right, r.bottom], w: innerWidth, h: innerHeight,
        hint: document.querySelector('#idle-tour .it-hint').textContent };
    });
    check('phone: starts by itself, the controls fade, the caption fits', started && ui.touchOpacity === 0 && ui.cap[0] >= 0 && ui.cap[2] <= ui.w && ui.cap[3] <= ui.h && ui.hint === 'tap to return', ui);
    await shot(page, 'phone-tour');
    const before = await page.evaluate(() => window.__idleBefore);
    // a tap on the right (look side) and one where JUMP sits: only the way back
    await page.evaluate(() => { window.cmusim.idle.auto = false; });
    await page.touchscreen.tap(320, 560);
    await frames(page, 12);
    const after = await page.evaluate(POSE);
    const controls = await page.evaluate(() => ({ hidden: document.getElementById('touch')?.hidden, opacity: Number(getComputedStyle(document.getElementById('touch')).opacity) }));
    check('phone: a tap only brings you back', !after.active && near(after.feet, before.feet, 0.01) && Math.abs(after.vy) < 1e-3 && near(after.cam, before.cam, 1e-3) && after.locked && !controls.hidden && controls.opacity === 1,
      { before, after, controls });
    await shot(page, 'phone-back');
    // Menu > WATCH
    await page.touchscreen.tap(...(await page.evaluate(() => { const r = document.querySelector('.t-menu-btn').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })));
    await frames(page, 3);
    const watch = await page.evaluate(() => { const el = document.querySelector('[data-m=watch]'); if (!el || el.hidden) return null; const r = el.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
    await page.evaluate(() => { window.__keys = []; addEventListener('keydown', (e) => window.__keys.push(e.code), true); });
    if (watch) await page.touchscreen.tap(...watch);
    const byMenu = !!watch && await waitFor(page, () => window.cmusim.idle.tour?.active, 120000, 'menu WATCH');
    const diag = await page.evaluate(() => ({ keys: window.__keys, menu: document.querySelector('.t-menu')?.hidden, locked: window.cmusim.player.controls.isLocked, overlay: document.getElementById('overlay').hidden }));
    await frames(page, 6);
    await page.touchscreen.tap(200, 400);
    await frames(page, 8);
    const after2 = await page.evaluate(POSE);
    check('phone: Menu > WATCH starts it, a tap ends it', byMenu && !after2.active && near(after2.feet, before.feet, 0.01), { watch, byMenu, diag, after: after2 });
    if (o.errors.length) check('phone: no page errors', false, { errors: o.errors.slice(0, 5) });
  } finally {
    await ctx?.close().catch(() => {});
    release(owner);
  }
}

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  if (only.has('desktop')) await desktop(browser).catch((e) => check('desktop run', false, { error: String(e) }));
  if (only.has('phone')) await phone(browser).catch((e) => check('phone run', false, { error: String(e) }));
} finally {
  await browser.close().catch(() => {});
}
console.log(JSON.stringify(report, null, 1));
log(report.ok ? 'all checks passed' : `FAILED: ${report.failures.join(', ')}`);
process.exit(report.ok ? 0 : 1);
