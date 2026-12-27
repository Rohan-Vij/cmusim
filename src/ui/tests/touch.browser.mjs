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
//    off, and LOBBY -> Leave -> Close gets back to walking. The full map, the race lobby, the menu, the weather panel
//    and the feedback box never scroll the page sideways or reach off screen (document.scrollingElement.scrollWidth
//    <= innerWidth, every element inside the screen, no bar scrolling sideways), the map's close button is inside
//    the screen and >= 44 px, and the back gesture closes the map. Then the spray can (sprayCheck), in portrait and
//    in landscape: CAN beside the Fence, the COLOUR tray (on screen, thumb-sized), a colour and a nozzle by touch, a
//    finger on the Fence painting exactly where it touches (read back from the paint atlas) without turning the
//    camera, the reticle on the hit, SPRAY held and dragged, the mist leaving the can in the avatar's hand (first
//    person: the can at the lower right of the view), DONE.
// 2. Pixel 7, portrait then landscape: the name field on the loader takes typing from the soft keyboard and Enter
//    enters the world with the page unscrolled; the layout holds in both orientations.
// 3. iPad Pro 11, portrait then landscape: a tap enters; the layout holds; the menu fits on screen; the full map and
//    the spray can as on the iPhone.
// 4. Desktop (no touch): no touch chunk, no controls, the keyboard strip as before; the left button sprays and the
//    mist leaves the can in the avatar's hand, not the camera.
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

/** step everything the render loop does, the avatar and its camera rig included (the spray can is in its hand) */
const fullSteps = (page, n, dt = 1 / 30) => page.evaluate(([n, dt]) => {
  const c = window.cmusim;
  for (let i = 0; i < n; i++) { c.play.touch?.update(dt); c.player.update(dt); c.avatar.update(dt, !c.player.modeOwnsCamera); c.play.update(dt); }
}, [n, dt]);

/**
 * No sideways scrolling and nothing off screen: the page doesn't scroll sideways (document.scrollingElement), no element
 * under `sel` reaches past the left or right edge, and no bar in it scrolls sideways to hide what doesn't fit.
 * `close`: that element is inside the screen and at least 44 px both ways.
 */
const noSideways = (page, sel = 'body', close = null) => page.evaluate(([sel, close]) => {
  const W = innerWidth, H = innerHeight;
  const root = document.querySelector(sel);
  const shown = (el) => !el.closest('[hidden]') && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden';
  const name = (el) => `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : ''}`;
  const out = [], sideways = [];
  if (root && shown(root)) {
    for (const el of [root, ...root.querySelectorAll('*')]) {
      if (!shown(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.width && r.height && (r.right > W + 0.5 || r.left < -0.5)) out.push(`${name(el)} ${r.left.toFixed(0)}..${r.right.toFixed(0)}`);
      const ox = getComputedStyle(el).overflowX;
      if ((ox === 'auto' || ox === 'scroll') && el.scrollWidth > el.clientWidth + 1) sideways.push(`${name(el)} ${el.scrollWidth}/${el.clientWidth}`);
    }
  }
  let btn = null;
  if (close) {
    const el = document.querySelector(close), r = el?.getBoundingClientRect();
    btn = r ? { x: r.x, y: r.y, r: r.right, b: r.bottom, w: r.width, h: r.height, inside: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= W && r.bottom <= H } : null;
  }
  const se = document.scrollingElement;
  const res = { W, H, open: !!root && shown(root), scrollWidth: se.scrollWidth, scrollX, out: out.slice(0, 8), sideways: sideways.slice(0, 8), close: btn };
  res.ok = res.open && se.scrollWidth <= W && scrollX === 0 && !out.length && !sideways.length && (!close || (!!btn && btn.inside && btn.w >= 44 && btn.h >= 44));
  return res;
}, [sel, close]);

/** the full map from a tap on the minimap: fits the screen, close reachable; the back gesture closes it too */
async function mapCheck(page, tag) {
  const mm = await centre(page, '#minimap canvas');
  if (mm) await page.touchscreen.tap(mm.x, mm.y);
  await page.waitForFunction(() => window.cmusim.minimap?.isFullOpen, null, { timeout: 5000 }).catch(() => {});
  const fit = await noSideways(page, '#mm-full', '#mm-full [data-act=close]');
  check(`${tag}: the full map fits the screen: no sideways scroll, the close button inside it (>= 44 px)`, !!mm && fit.ok, fit);
  await shot(page, `${tag.replace(/\W+/g, '-')}-map`);
  // the system back gesture (history back) closes it and gives the controls back
  await page.evaluate(() => history.back());
  await page.waitForFunction(() => !window.cmusim.minimap?.isFullOpen, null, { timeout: 5000 }).catch(() => {});
  await sleep(150);
  const back = await page.evaluate(() => ({ open: window.cmusim.minimap?.isFullOpen, locked: window.cmusim.player.controls.isLocked, controls: !document.getElementById('touch').hidden, url: location.href }));
  check(`${tag}: back closes the full map and gives the controls back`, !back.open && back.locked && back.controls, back);
}

/**
 * The spray can by touch, at the Fence (third person): CAN shows beside it and takes the can out; COLOUR opens the tray
 * (on screen, clear of the buttons, thumb-sized), a nozzle and a colour pick; a finger on the Fence paints exactly there
 * and follows the finger without turning the camera; SPRAY held and dragged aims at half the look speed; the mist leaves
 * the can in the avatar's hand (first person: the can at the lower right of the view); DONE puts the can away.
 */
let sprayRuns = 0;
async function sprayCheck(page, f, tag) {
  log(`${tag}: spray`);
  // a colour of its own each run (the Fence keeps the paint of the runs before): blue, green, purple, orange
  const pick = 4 + (sprayRuns++ % 4), PAINT = [0x2457c5, 0x2f9e4b, 0x7a3fb0, 0xf07c1e][pick - 4];
  const HEX = `#${PAINT.toString(16).padStart(6, "0")}`;
  await page.evaluate(() => {
    const c = window.cmusim, fe = c.fence, pl = fe.placement;
    fe.tool.setEquipped(false);
    c.avatar.setView('third');
    const [cx, cy] = pl.center, b = (pl.bearing * Math.PI) / 180;
    const nx = Math.sin(b + Math.PI / 2), ny = Math.cos(b + Math.PI / 2);
    c.teleport(cx + nx * 1.4, cy + ny * 1.4, ((Math.atan2(-nx, -ny) * 180) / Math.PI + 360) % 360);
  });
  await fullSteps(page, 4);
  await page.evaluate(() => { const c = window.cmusim; c.camera.rotation.set(-0.42, c.camera.rotation.y, 0, 'YXZ'); });
  await fullSteps(page, 8);
  // ---- CAN beside the Fence
  const canAt = await centre(page, '#touch [data-b=can]');
  if (canAt) await page.touchscreen.tap(canAt.x, canAt.y);
  await fullSteps(page, 3);
  const mode = await page.evaluate(() => ({ equipped: window.cmusim.fence.tool.equipped, layout: window.cmusim.play.touch.mode, buttons: window.cmusim.play.touch.visibleButtons(),
    done: document.querySelector('#touch [data-b=can] .t-l')?.textContent }));
  check(`${tag}: CAN shows beside the Fence and takes the can out: SPRAY, COLOUR, JUMP, DONE`, !!canAt && mode.equipped && mode.layout === 'spray' &&
    ['swing', 'paint', 'jump', 'can'].every((b) => mode.buttons.includes(b)) && mode.done === 'DONE', { canAt, ...mode });
  const sprayLayout = await layoutCheck(page);
  check(`${tag}: spray layout inside the screen, nothing overlapping, targets >= 44 px`, layoutOk(sprayLayout), sprayLayout);
  await shot(page, `${tag.replace(/\W+/g, '-')}-spray`);

  // ---- COLOUR: the tray
  const paintAt = await centre(page, '#touch [data-b=paint]');
  await page.touchscreen.tap(paintAt.x, paintAt.y);
  const tray = await page.evaluate(() => {
    const el = document.getElementById('fence-panel');
    const r = el.getBoundingClientRect();
    const box = (e) => { const q = e.getBoundingClientRect(); return { x: q.x, y: q.y, r: q.right, b: q.bottom, w: q.width, h: q.height }; };
    const targets = [...el.querySelectorAll('.sw, .custom, .sz')].map(box);
    const hit = (a, b) => a.x < b.r - 0.5 && b.x < a.r - 0.5 && a.y < b.b - 0.5 && b.y < a.b - 0.5;
    const R = box(el);
    const under = [...document.querySelectorAll('#touch .t-btn, #touch .t-stick, #touch .t-menu-btn, #minimap')]
      .filter((e) => !e.closest('[hidden]') && getComputedStyle(e).display !== 'none' && hit(box(e), R)).map((e) => e.dataset.b ?? e.className ?? e.id);
    return { open: el.classList.contains('open') && r.width > 0, inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
      n: targets.length, small: targets.filter((t) => t.w < 44 || t.h < 44).length, under, rect: R };
  });
  const trayFit = await noSideways(page, '#fence-panel');
  check(`${tag}: COLOUR opens the tray: on screen, clear of the controls, 13 targets >= 44 px, no sideways scroll`,
    tray.open && tray.inside && tray.n === 13 && tray.small === 0 && tray.under.length === 0 && trayFit.ok, { tray, trayFit });
  await shot(page, `${tag.replace(/\W+/g, '-')}-tray`);
  const szAt = await centre(page, '#fence-panel .sz[data-i="2"]');
  await page.touchscreen.tap(szAt.x, szAt.y);
  const swAt = await centre(page, `#fence-panel .sw[data-i="${pick}"]`);
  await page.touchscreen.tap(swAt.x, swAt.y);
  await fullSteps(page, 2);
  const picked = await page.evaluate(() => ({ color: window.cmusim.fence.tool.color, size: window.cmusim.fence.tool.size, open: document.getElementById('fence-panel').classList.contains('open'),
    chip: getComputedStyle(document.querySelector('#touch [data-b=paint]')).getPropertyValue('--paint').trim() }));
  check(`${tag}: a nozzle tap sets the nozzle, a swatch tap the colour and closes the tray; the COLOUR chip shows it`,
    picked.size === 2 && picked.color === PAINT && !picked.open && picked.chip === HEX, picked);

  // ---- a finger on the Fence paints there: find a spot within reach right of the stick's share, then a short stroke
  const spot = await page.evaluate(() => {
    const c = window.cmusim, t = c.fence.tool, W = innerWidth, H = innerHeight;
    const V = c.camera.position.constructor; // probe() reads x and y only
    const ndc = (x, y) => new V((x / W) * 2 - 1, -(y / H) * 2 + 1, 0);
    const hits = [];
    for (let y = H * 0.25; y < H * 0.95; y += 12) for (let x = W * 0.5; x < W * 0.92; x += 12) {
      const h = t.probe(ndc(x, y));
      const h2 = h && t.probe(ndc(x - 36, y));
      if (h && h2 && h.island === h2.island) hits.push({ x, y, a: { x: h.x, y: h.y }, b: { x: h2.x, y: h2.y } });
    }
    return hits.length ? { n: hits.length, ...hits[Math.floor(hits.length / 2)] } : { n: 0 };
  });
  let painted = { skipped: true };
  if (spot.n) {
    const readAt = (pts) => page.evaluate((pts) => {
      const px = window.cmusim.fence.atlas.read('confirmed');
      return pts.map((p) => { const i = (Math.floor(p.y) * 2048 + Math.floor(p.x)) * 4; return [px[i], px[i + 1], px[i + 2]]; });
    }, pts);
    // a control spot a few cm beside the stroke's line, which must stay as it was
    const ctrl = { x: spot.a.x, y: spot.a.y + 48 };
    const before = await readAt([spot.a, spot.b, ctrl]);
    const q0 = await page.evaluate(() => window.cmusim.camera.quaternion.toArray());
    await f.start(30, spot.x, spot.y);
    await fullSteps(page, 10);
    const during = await page.evaluate(() => {
      const c = window.cmusim, t = c.fence.tool, el = document.querySelector('#touch .t-aim');
      const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(el.style.transform);
      const p = t.hit ? t.hit.point.clone().project(c.camera) : null;
      return { spraying: t.spraying, hit: !!t.hit, reticle: m ? { x: +m[1], y: +m[2] } : null, off: el.classList.contains('off'), hidden: el.hidden,
        proj: p ? { x: ((p.x + 1) / 2) * innerWidth, y: ((1 - p.y) / 2) * innerHeight } : null, from: t.nozzleFrom,
        nozzleToCam: t.nozzle.distanceTo(c.camera.position), nozzleToBody: t.nozzle.distanceTo(c.player.feet.clone().setY(c.player.feet.y + 1.1)) };
    });
    for (let k = 1; k <= 4; k++) { await f.move(30, spot.x - 9 * k, spot.y, 1); await fullSteps(page, 4); }
    await fullSteps(page, 8);
    await f.end(30);
    await fullSteps(page, 10);
    const after = await readAt([spot.a, spot.b, ctrl]);
    const q1 = await page.evaluate(() => window.cmusim.camera.quaternion.toArray());
    const toward = (c0, c1) => { const t = [PAINT >> 16, (PAINT >> 8) & 255, PAINT & 255]; const d = (c) => Math.hypot(c[0] - t[0], c[1] - t[1], c[2] - t[2]); return { before: d(c0), after: d(c1) }; };
    const turned = Math.max(...q0.map((v, i) => Math.abs(v - q1[i])));
    painted = { spot: { x: spot.x, y: spot.y, n: spot.n }, during, start: toward(before[0], after[0]), end: toward(before[1], after[1]),
      control: { before: before[2], after: after[2] }, turned, spraying: await page.evaluate(() => window.cmusim.fence.tool.spraying) };
    const landed = (c) => c.after < 60 && c.after < c.before * 0.5;
    const reticleOk = during.reticle && during.proj && Math.hypot(during.reticle.x - during.proj.x, during.reticle.y - during.proj.y) < 6 && !during.off && !during.hidden;
    check(`${tag}: a finger on the Fence sprays exactly there and along its path (its colour where aimed, untouched beside), no camera turn`,
      during.spraying && during.hit && landed(painted.start) && landed(painted.end) && painted.control.before.every((v, i) => v === painted.control.after[i]) &&
      turned < 1e-6 && !painted.spraying, painted);
    check(`${tag}: the reticle sits on the surface where the paint lands`, !!reticleOk, during);
    check(`${tag}: third person, the mist leaves the can in the avatar's hand (not the camera)`,
      during.from === 'hand' && during.nozzleToBody < 1.0 && during.nozzleToCam > 1.2, during);
  }
  check(`${tag}: found the Fence within reach on screen to paint`, spot.n > 0, { spot });

  // ---- SPRAY held: sprays at the reticle; a drag on it aims at half the look speed
  const sprayAt = await centre(page, '#touch [data-b=swing]');
  const yaw0 = await page.evaluate(() => window.cmusim.camera.rotation.y);
  await f.start(31, sprayAt.x, sprayAt.y);
  await fullSteps(page, 3);
  await f.move(31, sprayAt.x - 60, sprayAt.y, 6);
  const held = await page.evaluate((yaw0) => {
    const c = window.cmusim, t = c.fence.tool;
    const mist = t.helpers.find((o) => o.name === 'fence-mist');
    return { spraying: t.spraying, dYaw: c.camera.rotation.y - yaw0, mistShown: mist.visible, W: innerWidth, H: innerHeight };
  }, yaw0);
  await f.end(31);
  await fullSteps(page, 3);
  const expectYaw = (60 * 1.6 * 0.5) / Math.max(320, Math.min(held.W, held.H));
  const released = await page.evaluate(() => window.cmusim.fence.tool.spraying);
  check(`${tag}: SPRAY held sprays; dragging on it aims at half the look speed; letting go stops`,
    held.spraying && Math.abs(held.dYaw - expectYaw) < expectYaw * 0.3 && !released, { ...held, expectYaw, released });

  // ---- first person: the can at the lower right of the view, the mist from it
  const first = await page.evaluate(() => {
    const c = window.cmusim, t = c.fence.tool;
    c.avatar.setView('first');
    c.camera.rotation.set(-0.5, c.camera.rotation.y, 0, 'YXZ');
    for (let i = 0; i < 4; i++) { c.play.touch.update(1 / 30); c.player.update(1 / 30); c.avatar.update(1 / 30, true); c.play.update(1 / 30); }
    c.camera.updateMatrixWorld();
    const local = t.nozzle.clone().applyMatrix4(c.camera.matrixWorldInverse);
    const res = { from: t.nozzleFrom, x: local.x, y: local.y, z: local.z, dist: t.nozzle.distanceTo(c.camera.position) };
    c.avatar.setView('third');
    return res;
  });
  check(`${tag}: first person, the mist leaves the can at the lower right of the view`, first.from === 'view' && first.x > 0.05 && first.y < -0.05 && first.z < -0.2 && first.dist < 0.7, first);

  // ---- DONE
  const doneAt = await centre(page, '#touch [data-b=can]');
  await page.touchscreen.tap(doneAt.x, doneAt.y);
  await fullSteps(page, 3);
  const away = await page.evaluate(() => ({ equipped: window.cmusim.fence.tool.equipped, layout: window.cmusim.play.touch.mode, aim: document.querySelector('#touch .t-aim').hidden }));
  check(`${tag}: DONE puts the can away (walk layout, no reticle)`, !away.equipped && away.layout === 'walk' && away.aim, away);
}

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
  // a brief overshoot past the ring (one frame, in one synchronous step so no real frames run) only walks
  const early = await page.evaluate(({ x, y }) => {
    const c = window.cmusim, t = c.play.touch;
    t.stick.move(x, y - 120); t.update(1 / 30);
    const sprint = c.player.motor.keyboard.stick.sprint, over = t.stick.over;
    t.stick.move(x, y - 55); t.update(1 / 30);
    return { sprint, over };
  }, stick);
  await f.move(1, stick.x, stick.y - 120, 4);
  const ran = await page.evaluate(() => {
    const c = window.cmusim, p = c.player;
    for (let i = 0; i < 20; i++) c.play.touch.update(1 / 30);
    const f0 = p.feet.clone();
    for (let i = 0; i < 45; i++) { c.play.touch.update(1 / 30); p.update(1 / 30); }
    return { dist: Math.hypot(p.feet.x - f0.x, p.feet.z - f0.z), sprint: p.motor.keyboard.stick.sprint, over: c.play.touch.stick.over };
  });
  check('iphone: the thumb held past the ring runs after a moment (faster than walking); a brief overshoot does not',
    early.over && !early.sprint && ran.sprint && ran.over && ran.dist > walked.dist * 1.3, { walked: walked.dist, early, ran });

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
  const expect = (120 * 1.6) / Math.min(W, H);
  check('iphone: a drag on the right turns the camera (left drag turns left, down drag looks down) while the stick is held',
    Math.abs(look.dYaw - expect) < expect * 0.25 && look.pitch < -0.03 && look.stickHeld && look.fwd > 0.5, { ...look, expect });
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
  const pushAt = await centre(page, '#touch [data-b=push]'), brakeAt = await centre(page, '#touch [data-b=rev]'); // the race car's BRAKE is S (Space is its handbrake)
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
  await f.end(5); // (scripted touches only lift all together)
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
  const lobbyFit = await noSideways(page, '#race-lobby', '#race-lobby [data-act=close]');
  check('iphone: the race lobby: no sideways scroll, nothing off screen, its close button inside the screen', lobbyFit.ok, lobbyFit);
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
    racing.phase === 'racing' && racing.locked && racing.controls && racing.layout === 'race' && ['stride', 'handoff', 'brake', 'rev'].every((b) => racing.buttons.includes(b)) && racing.beat && racing.manual, racing);
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const raceLayout = await layoutCheck(page, ['#race-beat', '#race-ho', '#race-hud', '#race-splits']);
  check('iphone: race layout: STRIDE / HAND-OFF / BRAKE / REVERSE clear of the beat meter, the prompt and the race HUD', layoutOk(raceLayout), raceLayout);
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
  const mapFit = await noSideways(page, '#mm-full', '#mm-full [data-act=close]');
  check('iphone: the full map fits the screen: no sideways scroll, nothing off screen, close inside it (>= 44 px)', mapFit.ok, mapFit);
  await shot(page, 'iphone-portrait-map');
  const closeMap = await centre(page, '#mm-full [data-act=close]');
  if (closeMap) await page.touchscreen.tap(closeMap.x, closeMap.y);
  await sleep(200);
  const mapClosed = await page.evaluate(() => ({ open: window.cmusim.minimap?.isFullOpen, locked: window.cmusim.player.controls.isLocked, controls: !document.getElementById('touch').hidden }));
  check('iphone: a tap on the minimap opens the full map, a pinch zooms it, close gives the controls back',
    !!mm && map.open && map.controlsHidden && map.k > map.k0 * 1.3 && map.closeH >= 44 && !mapClosed.open && mapClosed.locked && mapClosed.controls, { map, mapClosed });
  await mapCheck(page, 'iphone portrait');

  // ---- the other overlays: none scrolls the page sideways or reaches off screen
  await page.touchscreen.tap(menuAt.x, menuAt.y);
  const menuFit = await noSideways(page, '#touch .t-menu');
  check('iphone: the controls menu: no sideways scroll, nothing off screen', menuFit.ok, menuFit);
  const wxItem = await centre(page, '#touch [data-m=weather]');
  await page.touchscreen.tap(wxItem.x, wxItem.y);
  await page.waitForFunction(() => !document.getElementById('wx-panel')?.hidden, null, { timeout: 5000 }).catch(() => {});
  const wxFit = await noSideways(page, '#wx-panel');
  check('iphone: the weather panel: no sideways scroll, nothing off screen', wxFit.ok, wxFit);
  const wxToggle = await centre(page, '#wx-toggle');
  await page.touchscreen.tap(wxToggle.x, wxToggle.y);
  await page.waitForFunction(() => document.getElementById('wx-panel')?.hidden && !document.getElementById('touch').hidden, null, { timeout: 5000 }).catch(() => {});
  const tagShown = await page.evaluate(() => !document.querySelector('#touch [data-m=tag]').hidden);
  if (tagShown) {
    await page.touchscreen.tap(menuAt.x, menuAt.y);
    const tagItem = await centre(page, '#touch [data-m=tag]');
    await page.touchscreen.tap(tagItem.x, tagItem.y);
    await page.waitForFunction(() => { const b = document.querySelector('.fb-box'); return b && !b.hidden; }, null, { timeout: 8000 }).catch(() => {});
    const fbFit = await noSideways(page, '.fb-box');
    check('iphone: the feedback box (menu > TAG): no sideways scroll, nothing off screen', fbFit.ok, fbFit);
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => document.querySelector('.fb-box')?.hidden !== false, null, { timeout: 5000 }).catch(() => {});
    await page.evaluate(() => { if (!window.cmusim.player.controls.isLocked) window.cmusim.player.controls.lock(); document.getElementById('overlay').hidden = true; });
  }
  await sprayCheck(page, f, 'iphone portrait');

  // ---- landscape
  await page.setViewportSize({ width: 844, height: 390 });
  await steps(page, 2);
  await within(page.evaluate(() => window.cmusim.ready(2)), 120000, 'frames');
  const land = await layoutCheck(page);
  check('iphone: landscape walk layout holds', layoutOk(land), land);
  await shot(page, 'iphone-landscape-walk');
  await mapCheck(page, 'iphone landscape');
  await sprayCheck(page, f, 'iphone landscape');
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
  const { context, page, errors, cdp } = await open(browser, devices['iPad Pro 11']);
  const f = fingers(cdp);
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
    await mapCheck(page, `ipad ${orient}`);
    await sprayCheck(page, f, `ipad ${orient}`);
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
  // the spray can on desktop: the left button sprays where the crosshair points, the mist leaves the can in the hand
  const spray = await page.evaluate(() => {
    const c = window.cmusim, fe = c.fence, t = fe.tool, pl = fe.placement;
    document.getElementById('overlay').hidden = true;
    c.avatar.setView('third');
    const [cx, cy] = pl.center, b = (pl.bearing * Math.PI) / 180;
    const nx = Math.sin(b + Math.PI / 2), ny = Math.cos(b + Math.PI / 2);
    c.teleport(cx + nx * 1.4, cy + ny * 1.4, ((Math.atan2(-nx, -ny) * 180) / Math.PI + 360) % 360);
    const step = (n) => { for (let i = 0; i < n; i++) { c.player.update(1 / 30); c.avatar.update(1 / 30, true); c.play.update(1 / 30); } };
    step(4);
    c.camera.rotation.set(-0.42, c.camera.rotation.y, 0, 'YXZ');
    document.body.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyP', bubbles: true }));
    document.body.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyP', bubbles: true }));
    step(6);
    const canvas = document.getElementById('scene');
    canvas.dispatchEvent(new MouseEvent('mousedown', { button: 0, buttons: 1, bubbles: true, clientX: innerWidth / 2, clientY: innerHeight / 2 }));
    step(8);
    const mist = t.helpers.find((o) => o.name === 'fence-mist'), cans = t.helpers.find((o) => o.name === 'fence-cans');
    const P = mist.geometry.getAttribute('position').array;
    let near = Infinity;
    for (let i = 0; i < P.length; i += 3) if (P[i + 1] > -1e4) near = Math.min(near, Math.hypot(P[i] - t.nozzle.x, P[i + 1] - t.nozzle.y, P[i + 2] - t.nozzle.z));
    const res = { equipped: t.equipped, spraying: t.spraying, hit: !!t.hit, from: t.nozzleFrom, cans: cans.count, mist: mist.visible, nearestDroplet: near,
      nozzleToCam: t.nozzle.distanceTo(c.camera.position), nozzleToBody: t.nozzle.distanceTo(c.player.feet.clone().setY(c.player.feet.y + 1.1)) };
    canvas.dispatchEvent(new MouseEvent('mouseup', { button: 0, bubbles: true }));
    t.setEquipped(false);
    step(2);
    return res;
  });
  check('desktop: the spray leaves the can in the avatar\'s hand (third person), not the camera',
    spray.equipped && spray.spraying && spray.hit && spray.from === 'hand' && spray.cans === 1 && spray.mist && spray.nearestDroplet < 0.4 &&
    spray.nozzleToBody < 1.0 && spray.nozzleToCam > 1.2, spray);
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
