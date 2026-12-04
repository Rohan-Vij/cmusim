// The touch controls (src/ui/touch) in the real app under Playwright's phone and tablet emulation, headless:
//
//   node src/ui/tests/touch.browser.mjs [--port 5173] [--only iphone,pixel,ipad,desktop] [--shots <dir>]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot per device (scripts/render-lock.mjs).
// Touches are real ones (CDP Input.dispatchTouchEvent / page.touchscreen), several fingers at once where it matters.
// 1. iPhone 13, portrait: the touch chunk loads, the preset is 'low' with no ?quality, the loader says "tap to enter"
//    and a tap enters (no pointer lock); the keyboard strip is gone and the controls sit inside the screen without
//    overlapping; the thumbstick walks the player forward (and runs past its ring); a drag on the right turns the
//    camera, also while the other thumb holds the stick; JUMP jumps; the menu's BUGGY spawns a buggy, GET IN appears
//    beside it and gets in, the stick steers and PUSH / BRAKE push and brake, GET OUT gets out; the menu's RACE opens
//    the lobby with thumb-sized buttons, a tap on Solo time trial starts the run, STRIDE / HAND-OFF / BRAKE show clear of
//    the beat meter and the hand-off prompt, a STRIDE tap lands on the beat meter's clock, HAND-OFF in the zone hands
//    off, and LOBBY -> Leave -> Close gets back to walking.
// 2. Pixel 7, portrait then landscape: the name field on the loader takes typing from the soft keyboard and Enter
//    enters the world with the page unscrolled; the layout holds in both orientations.
// 3. iPad Pro 11, portrait then landscape: a tap enters; the layout holds; the menu fits on screen.
// 4. Desktop (no touch): no touch chunk, no controls, the keyboard strip as before.
// --shots <dir> saves a screenshot of each screen checked (for a person to look at; nothing compares them).
// Prints a JSON report; exit 1 when a check fails.
import fs from 'node:fs';
import path from 'node:path';
import { chromium, devices } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5173');
const only = new Set((opt('only', 'iphone,pixel,ipad,desktop')).split(','));
const shots = opt('shots', null);
if (shots) fs.mkdirSync(shots, { recursive: true });
const URL_BASE = `http://localhost:${port}/?weather=clear&time=15:30&date=2026-10-17`;

const report = { ok: true, checks: {}, failures: [] };
const check = (name, ok, info) => {
  report.checks[name] = { ok: !!ok, ...(info && typeof info === 'object' ? info : { info }) };
  if (!ok) { report.ok = false; report.failures.push(name); }
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();
/** progress on stderr (the report is stdout) */
const log = (m) => process.stderr.write(`[touch ${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s] ${m}
`);
/** a step that must finish within ms (a stalled page fails the check instead of hanging the run) */
const within = (p, ms, what) => Promise.race([p, sleep(ms).then(() => { throw new Error(`timed out after ${ms / 1000} s: ${what}`); })]);

/** contexts still open: closed after each device, also when it failed half way (a live page keeps eating CPU) */
const contexts = new Set();

async function open(browser, device, query = '') {
  log(`open ${device.userAgent?.match(/\((\w+)/)?.[1] ?? 'desktop'} ${device.viewport.width}x${device.viewport.height}${query}`);
  const context = await browser.newContext({ ...device });
  contexts.add(context);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript(() => { try { localStorage.setItem('cmusim:name', 'Scotty'); localStorage.removeItem('cmusim:race:best'); } catch { /* */ } });
  await page.goto(`${URL_BASE}${query}`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 1500000, polling: 1000 });
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'the first frames');
  log('loaded');
  const cdp = await context.newCDPSession(page);
  return { context, page, errors, cdp };
}

async function shot(page, name) {
  log(`shot ${name}`);
  if (!shots) return;
  await within(page.evaluate(() => window.cmusim.ready(1)), 240000, `a frame for ${name}`);
  await within(page.screenshot({ path: path.join(shots, `${name}.png`), timeout: 60000 }), 70000, `screenshot ${name}`);
}

/** Fingers: CDP touch events (each call sends the whole set of touching fingers, as the platform does). */
function fingers(cdp) {
  const down = new Map();
  const send = (type) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: [...down.values()] });
  return {
    async start(id, x, y) { down.set(id, { id, x, y }); await send('touchStart'); },
    async move(id, x, y, steps = 6) {
      const p = down.get(id);
      const x0 = p.x, y0 = p.y;
      for (let i = 1; i <= steps; i++) { p.x = x0 + ((x - x0) * i) / steps; p.y = y0 + ((y - y0) * i) / steps; await send('touchMove'); }
    },
    async end(id) {
      const p = down.get(id);
      down.delete(id);
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [...down.values()] });
      void p;
    },
  };
}

/** centre of an element (client px), or null when it isn't showing */
const centre = (page, sel) => page.evaluate((s) => {
  const el = document.querySelector(s);
  if (!el || el.closest('[hidden]')) return null;
  const r = el.getBoundingClientRect();
  return r.width ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null;
}, sel);

/** the controls' geometry: everything inside the screen, no control over another, none over the given HUD parts */
const layoutCheck = (page, hud = []) => page.evaluate((hudSel) => {
  const W = innerWidth, H = innerHeight;
  const rect = (el) => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, r: r.right, b: r.bottom, w: r.width, h: r.height }; };
  const shown = (el) => el && !el.closest('[hidden]') && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().width > 0;
  const items = [];
  for (const el of document.querySelectorAll('#touch .t-btn, #touch .t-stick, #touch .t-menu-btn')) {
    if (shown(el)) items.push({ id: el.dataset.b ?? el.className.split(' ')[0], round: !el.classList.contains('t-menu-btn'), ...rect(el) });
  }
  for (const s of ['#minimap', '#wx-toggle']) { const el = document.querySelector(s); if (shown(el)) items.push({ id: s, ...rect(el) }); }
  const outside = items.filter((r) => r.x < -0.5 || r.y < -0.5 || r.r > W + 0.5 || r.b > H + 0.5).map((r) => r.id);
  const hit = (a, b) => a.x < b.r - 0.5 && b.x < a.r - 0.5 && a.y < b.b - 0.5 && b.y < a.b - 0.5;
  // the buttons and the stick are round: two of them touch only when their circles do
  const touch = (a, b) => (a.round && b.round
    ? Math.hypot(a.x + a.w / 2 - b.x - b.w / 2, a.y + a.h / 2 - b.y - b.h / 2) < (a.w + b.w) / 2 - 0.5 : hit(a, b));
  const overlaps = [];
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) if (touch(items[i], items[j])) overlaps.push(`${items[i].id}/${items[j].id}`);
  const covered = [];
  for (const s of hudSel) {
    const el = document.querySelector(s);
    if (!shown(el)) continue;
    const r = rect(el);
    for (const it of items) if (hit(it, r)) covered.push(`${s} under ${it.id}`);
  }
  const small = items.filter((r) => r.id !== 't-stick' && !r.id.startsWith('#') && (r.w < 44 || r.h < 44)).map((r) => r.id);
  return { W, H, n: items.length, outside, overlaps, covered, small, ids: items.map((r) => r.id) };
}, hud);

const layoutOk = (l) => l.outside.length === 0 && l.overlaps.length === 0 && l.covered.length === 0 && l.small.length === 0;

/** step the controller and the play layer deterministically (headless frames are slow and uneven) */
const steps = (page, n, dt = 1 / 30) => page.evaluate(([n, dt]) => {
  const c = window.cmusim;
  for (let i = 0; i < n; i++) { c.play.touch?.update(dt); c.player.update(dt); c.play.update(dt); }
}, [n, dt]);

async function tapEnter(page) {
  const status = await page.evaluate(() => document.getElementById('status')?.textContent ?? '');
  const o = await page.evaluate(() => { const r = document.getElementById('overlay').getBoundingClientRect(); return { x: r.width / 2, y: r.height * 0.3 }; });
  await page.touchscreen.tap(o.x, o.y);
  await page.waitForFunction(() => document.getElementById('overlay').hidden, null, { timeout: 15000 }).catch(() => {});
  return page.evaluate((status) => ({
    status,
    overlayHidden: document.getElementById('overlay').hidden,
    locked: window.cmusim.player.controls.isLocked,
    pointerLock: !!document.pointerLockElement,
    controls: !document.getElementById('touch')?.hidden,
    touchClass: document.documentElement.classList.contains('touch'),
    hudStrip: getComputedStyle(document.getElementById('hud')).display,
  }), status);
}

// ------------------------------------------------------------------------------------------------- 1. iPhone 13
async function iphone(browser) {
  const { context, page, errors, cdp } = await open(browser, devices['iPhone 13'], '&place=forbes');
  const f = fingers(cdp);
  const boot = await page.evaluate(() => ({
    quality: window.cmusim.pipeline.quality,
    chunk: performance.getEntriesByType('resource').some((e) => /ui\/touch/.test(e.name)),
    coarse: matchMedia('(pointer: coarse)').matches,
    touch: !!window.cmusim.play.touch,
  }));
  check('iphone: touch chunk loaded on a coarse pointer, default preset low (no ?quality)', boot.touch && boot.chunk && boot.coarse && boot.quality === 'low', boot);
  await shot(page, 'iphone-portrait-loader');
  const enter = await tapEnter(page);
  check('iphone: the loader says "tap to enter" and one tap enters (virtual lock, no pointer lock, controls up, key strip hidden)',
    /tap to enter/.test(enter.status) && enter.overlayHidden && enter.locked && !enter.pointerLock && enter.controls && enter.touchClass && enter.hudStrip === 'none', enter);
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const walkLayout = await layoutCheck(page);
  check('iphone: walk layout inside the screen, nothing overlapping, targets >= 44 px', layoutOk(walkLayout), walkLayout);
  await shot(page, 'iphone-portrait-walk');

  // ---- thumbstick: forward walks forward; past the ring runs
  const stick = await centre(page, '#touch .t-stick');
  const before = await page.evaluate(() => { const c = window.cmusim; return { x: c.player.feet.x, z: c.player.feet.z, yaw: c.camera.rotation.y }; });
  await f.start(1, stick.x, stick.y);
  await f.move(1, stick.x, stick.y - 55);
  const walked = await page.evaluate(() => {
    const c = window.cmusim, p = c.player;
    const f0 = p.feet.clone();
    for (let i = 0; i < 45; i++) { c.play.touch.update(1 / 30); p.update(1 / 30); }
    const d = p.feet.clone().sub(f0), yaw = c.camera.rotation.y;
    const fwd = -Math.sin(yaw) * d.x - Math.cos(yaw) * d.z;
    return { dist: Math.hypot(d.x, d.z), fwd, sprint: p.motor.keyboard.stick.sprint, stick: { ...p.motor.keyboard.stick } };
  });
  check('iphone: the thumbstick walks the player forward', walked.dist > 1 && walked.fwd > 0.85 * walked.dist && !walked.sprint, walked);
  await f.move(1, stick.x, stick.y - 120, 4);
  const ran = await page.evaluate(() => {
    const c = window.cmusim, p = c.player;
    c.play.touch.update(1 / 30);
    const f0 = p.feet.clone();
    for (let i = 0; i < 45; i++) { c.play.touch.update(1 / 30); p.update(1 / 30); }
    return { dist: Math.hypot(p.feet.x - f0.x, p.feet.z - f0.z), sprint: p.motor.keyboard.stick.sprint, over: c.play.touch.stick.over };
  });
  check('iphone: the thumb past the ring runs (faster than walking)', ran.sprint && ran.over && ran.dist > walked.dist * 1.3, { walked: walked.dist, ran });

  // ---- look: a drag on the right turns the camera, with the stick still held (two fingers)
  const W = await page.evaluate(() => innerWidth), H = await page.evaluate(() => innerHeight);
  const yaw0 = await page.evaluate(() => window.cmusim.camera.rotation.y);
  await f.start(2, W * 0.72, H * 0.42);
  await f.move(2, W * 0.72 - 120, H * 0.42 + 40, 8);
  const look = await page.evaluate((yaw0) => {
    const c = window.cmusim;
    c.play.touch.update(1 / 30);
    return { dYaw: c.camera.rotation.y - yaw0, pitch: c.camera.rotation.x, stickHeld: c.play.touch.stick.active, fwd: c.player.motor.keyboard.stick.forward };
  }, yaw0);
  const expect = (120 * 2.6) / Math.min(W, H);
  check('iphone: a drag on the right turns the camera (left drag turns left, down drag looks down) while the stick is held',
    Math.abs(look.dYaw - expect) < expect * 0.25 && look.pitch < -0.05 && look.stickHeld && look.fwd > 0.5, { ...look, expect });
  await f.end(2);
  await f.end(1);
  const released = await page.evaluate(() => { window.cmusim.play.touch.update(1 / 30); return { ...window.cmusim.player.motor.keyboard.stick }; });
  check('iphone: lifting the thumbs stops the stick', released.forward === 0 && released.right === 0 && !released.sprint, released);
  await page.evaluate(() => { const c = window.cmusim; c.camera.rotation.set(0, c.camera.rotation.y, 0, 'YXZ'); });

  // ---- jump
  const jumpAt = await centre(page, '#touch [data-b=jump]');
  await steps(page, 20);
  const y0 = await page.evaluate(() => window.cmusim.player.feet.y);
  await f.start(3, jumpAt.x, jumpAt.y);
  const jump = await page.evaluate((y0) => {
    const c = window.cmusim, p = c.player;
    let top = p.feet.y;
    const down = document.querySelector('#touch [data-b=jump]').classList.contains('down');
    for (let i = 0; i < 12; i++) { p.update(1 / 30); top = Math.max(top, p.feet.y); }
    return { rise: top - y0, down };
  }, y0);
  await f.end(3);
  check('iphone: JUMP jumps (and shows pressed while held)', jump.rise > 0.3 && jump.down, jump);
  await steps(page, 40);

  // ---- buggy: menu > BUGGY, walk up with the stick, GET IN, steer + PUSH, BRAKE, GET OUT
  // (back on the Forbes Ave sidewalk facing the road first: the walk and the run above went 15 m off it)
  await page.evaluate(() => { const p = window.cmusim.places.viewpoints.forbes; window.cmusim.teleport(p.x, p.y, p.heading); });
  await steps(page, 10);
  const menuAt = await centre(page, '#touch .t-menu-btn');
  await page.touchscreen.tap(menuAt.x, menuAt.y);
  const menuOpen = await page.evaluate(() => !document.querySelector('#touch .t-menu').hidden);
  await shot(page, 'iphone-portrait-menu');
  const buggyItem = await centre(page, '#touch [data-m=buggy]');
  await page.touchscreen.tap(buggyItem.x, buggyItem.y);
  const spawned = await page.evaluate(() => ({ n: window.cmusim.buggies.buggies.length, menu: !document.querySelector('#touch .t-menu').hidden, placement: window.cmusim.buggies.lastPlacement?.reason ?? null }));
  check('iphone: menu > BUGGY spawns a buggy (and closes the menu)', menuOpen && spawned.n >= 1 && !spawned.menu, spawned);
  await f.start(4, stick.x, stick.y);
  await f.move(4, stick.x, stick.y - 50);
  const reached = await page.evaluate(() => {
    const c = window.cmusim;
    // turn to face the buggy, then walk to it
    const b = c.buggies.buggies[c.buggies.buggies.length - 1].body.pos, p = c.player.feet;
    c.camera.rotation.set(0, Math.atan2(-(b.x - p.x), -(b.z - p.z)), 0, 'YXZ');
    for (let i = 0; i < 300 && !c.buggies.nearest(); i++) { c.play.touch.update(1 / 30); c.player.update(1 / 30); }
    return !!c.buggies.nearest();
  });
  await f.end(4);
  await steps(page, 15);
  await page.waitForFunction(() => !document.querySelector('#touch [data-b=use]').hidden, null, { timeout: 5000 }).catch(() => {});
  const useAt = await centre(page, '#touch [data-b=use]');
  await shot(page, 'iphone-portrait-getin');
  if (useAt) await page.touchscreen.tap(useAt.x, useAt.y);
  await steps(page, 2);
  const inBuggy = await page.evaluate(() => ({ mode: window.cmusim.player.modeId, layout: window.cmusim.play.touch.mode, buttons: window.cmusim.play.touch.visibleButtons() }));
  check('iphone: GET IN shows beside the buggy and gets in; the drive buttons show', reached && !!useAt && inBuggy.mode === 'drive' && inBuggy.layout === 'drive' &&
    ['push', 'brake', 'rev', 'use'].every((b) => inBuggy.buttons.includes(b)), { reached, useAt, ...inBuggy });
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const driveLayout = await layoutCheck(page, ['#buggy-hud']);
  check('iphone: drive layout holds (clear of the buggy readout)', layoutOk(driveLayout), driveLayout);
  await shot(page, 'iphone-portrait-drive');
  const pushAt = await centre(page, '#touch [data-b=push]'), brakeAt = await centre(page, '#touch [data-b=brake]');
  await f.start(5, stick.x, stick.y);
  await f.move(5, stick.x + 60, stick.y - 40);
  await f.start(6, pushAt.x, pushAt.y);
  const drove = await page.evaluate(() => {
    const c = window.cmusim, body = c.buggies.driving.body, mode = c.buggies.mode;
    const yaw0 = body.yaw, p0 = body.pos.clone();
    let push = 0, steer = 0, fwd = 0;
    for (let i = 0; i < 60; i++) { c.play.touch.update(1 / 30); c.player.update(1 / 30); c.play.update(1 / 30); push = Math.max(push, mode.controls.push); steer = Math.max(steer, mode.controls.steer); }
    fwd = c.player.motor.keyboard.stick.forward;
    return { v: body.v, moved: body.pos.distanceTo(p0), dYaw: body.yaw - yaw0, push, steer, stickForward: fwd };
  });
  await f.end(6);
  check('iphone: in the buggy the stick steers (sideways only) and PUSH pushes', drove.push === 1 && drove.steer > 0.5 && drove.stickForward === 0 && Math.abs(drove.v) > 0.3 && Math.abs(drove.dYaw) > 0.02, drove);
  await f.start(7, brakeAt.x, brakeAt.y);
  const braked = await page.evaluate(() => {
    const c = window.cmusim, body = c.buggies.driving.body, mode = c.buggies.mode;
    const v0 = Math.abs(body.v);
    let brake = 0;
    for (let i = 0; i < 45; i++) { c.play.touch.update(1 / 30); c.player.update(1 / 30); c.play.update(1 / 30); brake = Math.max(brake, mode.controls.brake); }
    return { v0, v: Math.abs(body.v), brake };
  });
  await f.end(7);
  await f.end(5);
  check('iphone: BRAKE brakes (at least 1 m/s² off the speed)', braked.brake === 1 && braked.v < braked.v0 - 1.5, braked);
  const outAt = await centre(page, '#touch [data-b=use]');
  await page.touchscreen.tap(outAt.x, outAt.y);
  await steps(page, 2);
  const out = await page.evaluate(() => ({ mode: window.cmusim.player.modeId, layout: window.cmusim.play.touch.mode }));
  check('iphone: GET OUT gets out', out.mode === 'walk' && out.layout === 'walk', out);

  // ---- race: menu > RACE, Solo time trial by touch, STRIDE on the beat meter's clock, HAND-OFF in the zone, leave
  await page.touchscreen.tap(menuAt.x, menuAt.y);
  const raceItem = await centre(page, '#touch [data-m=race]');
  await page.touchscreen.tap(raceItem.x, raceItem.y);
  await page.waitForFunction(() => window.cmusim.race.controller.hud.lobbyOpen, null, { timeout: 5000 }).catch(() => {});
  const lobby = await page.evaluate(() => {
    const btns = [...document.querySelectorAll('#race-lobby button')].map((b) => { const r = b.getBoundingClientRect(); return { t: b.textContent.trim(), h: r.height, w: r.width }; });
    const r = document.getElementById('race-lobby').getBoundingClientRect();
    return { open: window.cmusim.race.controller.hud.lobbyOpen, controlsHidden: document.getElementById('touch').hidden, overlayHidden: document.getElementById('overlay').hidden,
      btns, fits: r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth };
  });
  check('iphone: menu > RACE opens the lobby: on screen, buttons >= 44 px, controls out of the way, no pause screen',
    lobby.open && lobby.controlsHidden && lobby.overlayHidden && lobby.fits && lobby.btns.length > 0 && lobby.btns.every((b) => b.h >= 44 && b.w >= 44), lobby);
  await shot(page, 'iphone-portrait-lobby');
  const solo = await page.evaluate(() => {
    const b = [...document.querySelectorAll('#race-lobby button')].find((x) => x.dataset.act === 'solo');
    const r = b.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  });
  await page.touchscreen.tap(solo.x, solo.y);
  await page.waitForFunction(() => window.cmusim.race.controller.phase === 'racing', null, { timeout: 60000, polling: 250 }).catch(() => {});
  const racing = await page.evaluate(() => {
    const c = window.cmusim, rc = c.race.controller;
    c.play.touch.update(1 / 30);
    return { phase: rc.phase, locked: c.player.controls.isLocked, controls: !document.getElementById('touch').hidden, layout: c.play.touch.mode,
      buttons: c.play.touch.visibleButtons(), beat: !document.getElementById('race-beat').hidden, manual: rc.manualPush };
  });
  check('iphone: a tap on Solo time trial starts the run; the race buttons show and the beat meter is up',
    racing.phase === 'racing' && racing.locked && racing.controls && racing.layout === 'race' && ['stride', 'handoff', 'brake'].every((b) => racing.buttons.includes(b)) && racing.beat && racing.manual, racing);
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const raceLayout = await layoutCheck(page, ['#race-beat', '#race-ho', '#race-hud', '#race-splits']);
  check('iphone: race layout: STRIDE / HAND-OFF / BRAKE clear of the beat meter, the prompt and the race HUD', layoutOk(raceLayout), raceLayout);
  await shot(page, 'iphone-portrait-race');
  const strideAt = await centre(page, '#touch [data-b=stride]');
  const tap0 = await page.evaluate(() => window.cmusim.race.controller.rhythm.lastTap);
  await page.touchscreen.tap(strideAt.x, strideAt.y);
  const tapped = await page.evaluate((tap0) => {
    const rc = window.cmusim.race.controller;
    return { lastTap: rc.rhythm.lastTap, tap0, keyHeld: window.cmusim.player.motor.keyboard.keys.has('KeyW') };
  }, tap0);
  check('iphone: a STRIDE tap reaches the beat meter (the racer\'s tap clock) and lets go of W', tapped.lastTap > tap0 && tapped.lastTap > 0 && !tapped.keyHeld, tapped);
  // steer with the stick in the race
  await f.start(8, stick.x, stick.y);
  await f.move(8, stick.x - 60, stick.y);
  const raceSteer = await page.evaluate(() => { const c = window.cmusim; c.play.touch.update(1 / 30); c.player.update(1 / 30); return { steer: c.buggies.mode.controls.steer }; });
  await f.end(8);
  check('iphone: the stick steers the race buggy', raceSteer.steer < -0.5, raceSteer);
  // HAND-OFF: bring the buggy along the course into the first zone, then tap
  const zone = await page.evaluate(() => {
    const c = window.cmusim, rc = c.race.controller, course = c.race.course;
    const z = rc.handoffs.zones[0];
    const deg = (tx, ty) => { const h = Math.atan2(tx, ty) * 180 / Math.PI; return h < 0 ? h + 360 : h; };
    const target = z.at - 0.3;
    for (let s = rc.s; s < target; s = Math.min(target, s + 6)) {
      const p = course.sample(s);
      rc.buggy.place({ x: p.x, z: -p.y }, deg(p.tx, p.ty));
      c.race.update(1 / 60);
      if (s === target) break;
    }
    const p = course.sample(target);
    rc.buggy.place({ x: p.x, z: -p.y }, deg(p.tx, p.ty));
    rc.buggy.hold(true);
    c.race.update(1 / 60);
    return { id: z.id, at: z.at, a: z.a, b: z.b, s: rc.s, phase: rc.phase };
  });
  await page.waitForFunction(() => document.querySelector('#touch [data-b=handoff]')?.dataset.st === 'now', null, { timeout: 8000 }).catch(() => {});
  const lit = await page.evaluate(() => document.querySelector('#touch [data-b=handoff]').dataset.st);
  await shot(page, 'iphone-portrait-handoff');
  const hoAt = await centre(page, '#touch [data-b=handoff]');
  await page.touchscreen.tap(hoAt.x, hoAt.y);
  const handed = await page.evaluate(() => {
    const rc = window.cmusim.race.controller;
    rc.buggy.hold(false);
    return { log: rc.phaseLog.filter((e) => e.id.startsWith('handoff:')).map((e) => e.id), s: rc.s };
  });
  check('iphone: HAND-OFF lights up in the green and hands off when tapped there',
    zone.s > zone.a && zone.s < zone.b && lit === 'now' && handed.log.some((id) => /^handoff:t12:(perfect|good)$/.test(id)), { zone, lit, handed });
  // leave: menu > LOBBY > Leave > Close
  await page.touchscreen.tap(menuAt.x, menuAt.y);
  const lobbyItem = await centre(page, '#touch [data-m=race]');
  const lobbyLabel = await page.evaluate(() => document.querySelector('#touch [data-m=race] .t-l').textContent);
  await page.touchscreen.tap(lobbyItem.x, lobbyItem.y);
  await page.waitForFunction(() => window.cmusim.race.controller.hud.lobbyOpen, null, { timeout: 5000 }).catch(() => {});
  const leaveAt = await page.evaluate(() => { const b = document.querySelector('#race-lobby [data-act=leave]'); const r = b.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; });
  await page.touchscreen.tap(leaveAt.x, leaveAt.y);
  await sleep(300);
  const closeAt = await page.evaluate(() => { const b = document.querySelector('#race-lobby [data-act=close]'); const r = b.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; });
  await page.touchscreen.tap(closeAt.x, closeAt.y);
  await steps(page, 2);
  const left = await page.evaluate(() => ({ phase: window.cmusim.race.controller.phase, lobby: window.cmusim.race.controller.hud.lobbyOpen, locked: window.cmusim.player.controls.isLocked,
    controls: !document.getElementById('touch').hidden, overlayHidden: document.getElementById('overlay').hidden, mode: window.cmusim.player.modeId }));
  check('iphone: menu > LOBBY, Leave and Close get back to walking with the controls', lobbyLabel === 'LOBBY' && left.phase === 'idle' && !left.lobby && left.locked && left.controls && left.overlayHidden && left.mode === 'walk', { lobbyLabel, ...left });

  // ---- the full map by touch: tap the minimap, pinch, close
  const mm = await centre(page, '#minimap canvas');
  if (mm) await page.touchscreen.tap(mm.x, mm.y);
  await sleep(300);
  const k0 = await page.evaluate(() => window.cmusim.minimap?.view?.k ?? null);
  await f.start(9, W * 0.4, H * 0.5); await f.start(10, W * 0.6, H * 0.5);
  await f.move(10, W * 0.8, H * 0.5, 6);
  await f.end(10); await f.end(9);
  const map = await page.evaluate((k0) => {
    const m = window.cmusim.minimap;
    const btn = document.querySelector('#mm-full [data-act=close]').getBoundingClientRect();
    return { open: m?.isFullOpen, k0, k: m?.view?.k, controlsHidden: document.getElementById('touch').hidden, closeH: btn.height };
  }, k0);
  await shot(page, 'iphone-portrait-map');
  const closeMap = await centre(page, '#mm-full [data-act=close]');
  if (closeMap) await page.touchscreen.tap(closeMap.x, closeMap.y);
  await sleep(200);
  const mapClosed = await page.evaluate(() => ({ open: window.cmusim.minimap?.isFullOpen, locked: window.cmusim.player.controls.isLocked, controls: !document.getElementById('touch').hidden }));
  check('iphone: a tap on the minimap opens the full map, a pinch zooms it, close gives the controls back',
    !!mm && map.open && map.controlsHidden && map.k > map.k0 * 1.3 && map.closeH >= 44 && !mapClosed.open && mapClosed.locked && mapClosed.controls, { map, mapClosed });

  // ---- landscape
  await page.setViewportSize({ width: 844, height: 390 });
  await steps(page, 2);
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const land = await layoutCheck(page);
  check('iphone: landscape walk layout holds', layoutOk(land), land);
  await shot(page, 'iphone-landscape-walk');
  check('iphone: no page errors', errors.length === 0, { errors });
  await context.close();
}

// ------------------------------------------------------------------------------------------------- 2. Pixel 7
async function pixel(browser) {
  const { context, page, errors } = await open(browser, devices['Pixel 7']);
  const field = await centre(page, '#overlay .av-name input');
  await page.touchscreen.tap(field.x, field.y);
  const focused = await page.evaluate(() => document.activeElement?.matches?.('#overlay .av-name input') ?? false);
  await page.keyboard.press('Control+A');
  await page.keyboard.type('Tartan');
  await shot(page, 'pixel-portrait-name');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.getElementById('overlay').hidden, null, { timeout: 15000 }).catch(() => {});
  await sleep(200);
  const named = await page.evaluate(() => ({ name: localStorage.getItem('cmusim:name'), overlayHidden: document.getElementById('overlay').hidden,
    locked: window.cmusim.player.controls.isLocked, controls: !document.getElementById('touch').hidden, focus: document.activeElement?.tagName, scroll: [scrollX, scrollY],
    keysHeld: [...window.cmusim.player.motor.keyboard.keys] }));
  check('pixel: the name field takes the soft keyboard; Enter enters with the page unscrolled and no stray keys',
    focused && named.name === 'Tartan' && named.overlayHidden && named.locked && named.controls && named.focus !== 'INPUT' && named.scroll[0] === 0 && named.scroll[1] === 0 && named.keysHeld.length === 0, { focused, ...named });
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const portrait = await layoutCheck(page);
  check('pixel: portrait layout holds', layoutOk(portrait), portrait);
  await shot(page, 'pixel-portrait-walk');
  const vp = page.viewportSize();
  await page.setViewportSize({ width: vp.height, height: vp.width });
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const landscape = await layoutCheck(page);
  check('pixel: landscape layout holds', layoutOk(landscape), landscape);
  await shot(page, 'pixel-landscape-walk');
  check('pixel: no page errors', errors.length === 0, { errors });
  await context.close();
}

// ------------------------------------------------------------------------------------------------- 3. iPad Pro 11
async function ipad(browser) {
  const { context, page, errors } = await open(browser, devices['iPad Pro 11']);
  const enter = await tapEnter(page);
  check('ipad: one tap enters', enter.overlayHidden && enter.locked && enter.controls, enter);
  for (const orient of ['portrait', 'landscape']) {
    log(`ipad ${orient}`);
    if (orient === 'landscape') { const vp = page.viewportSize(); await page.setViewportSize({ width: vp.height, height: vp.width }); }
    await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
    const l = await layoutCheck(page);
    check(`ipad: ${orient} layout holds`, layoutOk(l), l);
    await shot(page, `ipad-${orient}-walk`);
    const m = await centre(page, '#touch .t-menu-btn');
    log(`ipad ${orient}: menu`);
    await within(page.touchscreen.tap(m.x, m.y), 240000, 'tap the menu');
    const menu = await page.evaluate(() => { const r = document.querySelector('#touch .t-menu').getBoundingClientRect(); return { open: r.width > 0, fits: r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight }; });
    check(`ipad: ${orient} menu opens on screen`, menu.open && menu.fits, menu);
    await shot(page, `ipad-${orient}-menu`);
    await within(page.touchscreen.tap(m.x, m.y), 240000, 'tap the menu shut');
  }
  check('ipad: no page errors', errors.length === 0, { errors });
  await context.close();
}

// ------------------------------------------------------------------------------------------------- 4. desktop
async function desktop(browser) {
  const { context, page, errors } = await open(browser, { viewport: { width: 1280, height: 720 } }, '&quality=low');
  const d = await page.evaluate(() => ({
    touchClass: document.documentElement.classList.contains('touch'), touchEl: !!document.getElementById('touch'), touch: window.cmusim.play.touch,
    chunk: performance.getEntriesByType('resource').some((e) => /ui\/touch/.test(e.name)), status: document.getElementById('status').textContent,
    hudStrip: getComputedStyle(document.getElementById('hud')).display, plcEnabled: window.cmusim.player.controls.enabled !== false,
  }));
  check('desktop: no touch chunk, no controls, "click to enter", the key strip and mouse look as before',
    !d.touchClass && !d.touchEl && d.touch === null && !d.chunk && /click to enter/.test(d.status) && d.hudStrip !== 'none' && d.plcEnabled, d);
  check('desktop: no page errors', errors.length === 0, { errors });
  await context.close();
}

let browser = null;
const owner = `touch:${process.pid}`;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const [name, fn] of [['iphone', iphone], ['pixel', pixel], ['ipad', ipad], ['desktop', desktop]]) {
    if (!only.has(name)) continue;
    // a slot per device: a whole run outlasts the lock's 10 min staleness limit
    await acquire(owner, { timeout: 7200 });
    try { log(name); await fn(browser); } catch (e) { check(`${name}: ran to the end`, false, { error: String(e?.stack ?? e).slice(0, 800) }); }
    finally {
      for (const c of contexts) await c.close().catch(() => {});
      contexts.clear();
      await release(owner);
    }
  }
} finally {
  await browser?.close().catch(() => {});
}
console.log(JSON.stringify(report, null, 2));
process.exit(report.ok ? 0 : 1);
