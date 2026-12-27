// The racing club's booth in the real app, headless:
//
//   node src/booth/tests/booth.browser.mjs --port <p> [--shots <dir>]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot. WebSockets to anywhere but the dev server
// are cut, and the join page itself is never loaded: requests to it get an empty page.
// Desktop and a phone (Playwright's emulation): the prompt near the table and not away from it, E / JOIN, focus and Tab, the game's
// keys while the panel is open, the link's address and new tab, B, Esc, the pointer going back, and walls that hold.
// The pointer lock is the touch controls' virtual one in both (?touch), since a headless page may be refused the real one.
import fs from 'node:fs';
import { chromium, devices } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';
import { BOOTH, CAR, JOIN_URL, TABLE, toBooth, toLocal } from '../place.ts';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5173'), shots = opt('shots', null);
if (shots) fs.mkdirSync(shots, { recursive: true });
const report = { ok: true, checks: {}, failures: [] };
const check = (name, ok, info) => { report.checks[name] = info === undefined ? !!ok : { ok: !!ok, info }; if (!ok) { report.ok = false; report.failures.push(name); } };

const front = toLocal(0.2, TABLE.z - TABLE.d / 2 - 0.9), away = toLocal(0, -9), owner = `booth:${process.pid}`;

async function run(browser, label, device) {
  const ctx = await browser.newContext(device);
  await ctx.routeWebSocket(/.*/, (ws) => { if (new URL(ws.url()).host === `localhost:${port}`) ws.connectToServer(); else ws.close(); });
  let asked = [];
  await ctx.route(/carnegiemellonracing\.org/, (r) => { asked.push(r.request().url()); return r.fulfill({ contentType: 'text/html', body: '<title>join</title>' }); });
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(`http://localhost:${port}/?touch&npc=off&idle=0&quality=low&weather=clear&time=14:00&date=2026-10-07&x=${front[0]}&y=${front[1]}&heading=${BOOTH.heading + 180}`, { timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready && window.cmusim.play, null, { timeout: 900000 });
  const go = (x, y, h) => page.evaluate(async ([x, y, h]) => { cmusim.teleport(x, y, h); await cmusim.ready(12); }, [x, y, h]);
  const state = () => page.evaluate(() => {
    const h = document.getElementById('cmr-booth-hint'), p = document.getElementById('cmr-booth'), use = document.querySelector('#touch [data-b=use]');
    return { hint: !h.hidden, open: !p.hidden, locked: cmusim.player.controls.isLocked, paused: !document.getElementById('overlay').hidden,
      join: !use.hidden && use.querySelector('.t-l').textContent, buggies: cmusim.buggies.buggies.length, focus: document.activeElement?.className ?? '',
      wide: document.scrollingElement.scrollWidth <= innerWidth };
  });
  const n = (s) => `${label}: ${s}`;
  await page.evaluate(() => cmusim.player.controls.lock());
  await go(away[0], away[1], BOOTH.heading + 180);
  let s = await state();
  check(n('no prompt from across the walk'), !s.hint && s.join !== 'JOIN', s);
  await go(front[0], front[1], BOOTH.heading + 180);
  s = await state();
  check(n('the prompt and the JOIN button near the table'), s.hint && s.join === 'JOIN' && !s.open, s);
  const over = await page.evaluate(() => {
    const h = document.getElementById('cmr-booth-hint').getBoundingClientRect();
    return [...document.querySelectorAll('#touch button, #minimap')].filter((b) => { const r = b.getBoundingClientRect(); return r.width && r.left < h.right && r.right > h.left && r.top < h.bottom && r.bottom > h.top; }).map((b) => b.dataset.b ?? b.id);
  });
  check(n('no button or map lies over the prompt'), !over.length, over);
  if (shots) await page.screenshot({ path: `${shots}/${label}-prompt.png`, timeout: 600000 });

  if (label === 'phone') await page.touchscreen.tap(...await page.evaluate(() => { const r = document.querySelector('#touch [data-b=use]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }));
  else await page.keyboard.press('KeyE');
  await page.waitForFunction(() => !document.getElementById('cmr-booth').hidden, null, { timeout: 60000 });
  s = await state();
  check(n('the panel opens, the pointer is free, no pause screen'), s.open && !s.locked && !s.paused && !s.hint, s);
  check(n('focus is in the panel'), /cb-panel/.test(s.focus), s.focus);
  check(n('nothing opened by itself'), ctx.pages().length === 1 && !asked.length, asked);
  const fit = await page.evaluate(() => { const r = document.querySelector('.cb-panel').getBoundingClientRect(), a = document.querySelector('.cb-join'); return { inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, link: a.getBoundingClientRect().height, href: a.href, target: a.target, rel: a.rel, radius: getComputedStyle(document.querySelector('.cb-panel')).borderRadius, spill: a.scrollWidth > a.clientWidth }; });
  check(n('it fits the screen, square corners, a link to press'), fit.inside && !fit.spill && fit.link >= 44 && /^0(px)?$/.test(fit.radius) && s.wide, fit);
  check(n('the link'), fit.href === JOIN_URL && fit.target === '_blank' && fit.rel === 'noopener noreferrer');
  if (shots) await page.screenshot({ path: `${shots}/${label}-panel.png`, timeout: 600000 });

  if (label === 'desktop') {
    const before = await page.evaluate(() => cmusim.player.feet.toArray());
    for (const k of ['KeyF', 'KeyI', 'KeyR', 'KeyM']) await page.keyboard.press(k);
    await page.keyboard.down('KeyW'); await page.evaluate(() => cmusim.ready(10)); await page.keyboard.up('KeyW');
    const after = await page.evaluate(() => ({ at: cmusim.player.feet.toArray(), fly: cmusim.player.fly, others: [...document.querySelectorAll('#wardrobe, #mm-full, #race-lobby')].filter((e) => !e.hidden && e.getClientRects().length).map((e) => e.id) }));
    check(n('the game gets no keys meanwhile'), !after.fly && !after.others.length && Math.hypot(after.at[0] - before[0], after.at[2] - before[2]) < 0.02, after);
    const seen = [];
    for (let i = 0; i < 4; i++) { await page.keyboard.press('Tab'); seen.push(await page.evaluate(() => document.activeElement.textContent.trim().slice(0, 12))); }
    check(n('Tab goes round inside'), new Set(seen).size === 3 && seen[3] === seen[0], seen);
  }
  // the link, pressed: one new tab, with no way back to this one
  const [tab] = await Promise.all([ctx.waitForEvent('page', { timeout: 60000 }), label === 'phone' ? page.locator('.cb-join').tap() : page.locator('.cb-join').click()]);
  await tab.waitForLoadState();
  check(n('the link opens the join page in a new tab'), tab.url() === JOIN_URL && asked.length === 1 && (await tab.evaluate(() => window.opener === null && document.referrer === '')), { url: tab.url(), asked });
  await tab.close();

  await page.keyboard.press('Escape');
  await page.evaluate(() => cmusim.ready(6));
  s = await state();
  check(n('Esc closes it and the game has the pointer again'), !s.open && s.locked && !s.paused && s.hint, s);
  if (label === 'phone') { await ctx.close(); check(n('no page errors'), !errors.length, errors); return; }

  await page.keyboard.press('KeyE'); await page.keyboard.press('KeyE');
  s = await state();
  check(n('E closes it too'), !s.open && s.locked, s);
  await page.keyboard.press('KeyE');
  await page.locator('[data-act=drive]').click();
  await page.evaluate(() => cmusim.ready(8));
  s = await state();
  check(n('"Drive the car" closes it and spawns the car'), !s.open && s.locked && s.buggies === 1, s);
  check(n('the car is within reach from where you stand'), await page.evaluate(() => !!cmusim.buggies.nearest()));
  // beside the car E is the car's, whatever the booth says
  const mine = await page.evaluate(async () => {
    const b = cmusim.buggies.buggies[0].visual.root.position;
    cmusim.teleport(b.x + 1.3, -b.z, 0); await cmusim.ready(8);
    return { reach: !!cmusim.buggies.nearest(), prompt: cmusim.play.booth.near() };
  });
  check(n('beside a car the prompt steps back'), mine.reach && !mine.prompt, mine);
  await page.keyboard.press('KeyE');
  await page.evaluate(() => cmusim.ready(6));
  check(n('and E gets in'), await page.evaluate(() => !!cmusim.buggies.driving && document.getElementById('cmr-booth').hidden));
  await page.evaluate(() => { cmusim.buggies.exit(); for (const b of [...cmusim.buggies.buggies]) cmusim.buggies.remove(b); });

  // walking straight at the table, the sign and the car on show from the walk
  const hits = await page.evaluate(async (runs) => {
    const p = cmusim.player, out = [];
    p.requireLock = false;
    for (const [x, y, h] of runs) {
      cmusim.teleport(x, y, h); await cmusim.ready(2);
      document.body.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', bubbles: true }));
      for (let i = 0; i < 90; i++) { cmusim.camera.rotation.set(0, (-h * Math.PI) / 180, 0, 'YXZ'); p.update(1 / 30); }
      document.body.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW', bubbles: true }));
      out.push([p.feet.x, -p.feet.z, p.feet.y]);
    }
    return out;
  }, [[...front, BOOTH.heading + 180], [...toLocal(2, -3), BOOTH.heading + 180], [...toLocal(-3.7, -4.5), BOOTH.heading + 180], [...toLocal(-1.25, -5), BOOTH.heading + 180]]);
  const ends = hits.map(([x, y]) => toBooth(x, y)), z = ends.map((e) => e[1]);
  check(n('the table and the sign stop you'), z[0] < TABLE.z - TABLE.d / 2 && z[1] < -1.3 && z[3] < TABLE.z, ends);
  // the car stands at an angle, so you slide along it: outside its outline by nearly your own radius, and not on top
  const t = (CAR.turn * Math.PI) / 180, [cx, cz] = [ends[2][0] - CAR.x, ends[2][1] - CAR.z];
  const across = Math.abs(cx * Math.cos(t) + cz * Math.sin(t)), along = Math.abs(cz * Math.cos(t) - cx * Math.sin(t));
  const outside = Math.max(across - CAR.w / 2, along - CAR.l / 2), up = hits[2][2] - hits[0][2];
  check(n('so does the car on show'), outside > 0.2 && Math.abs(up) < 0.25, { end: ends[2], across, along, outside, up });
  const programs = await page.evaluate(async () => { await cmusim.ready(30); return [cmusim.programsAtReady, cmusim.renderer.info.programs.length]; });
  report.programs = programs;
  check(n('no page errors'), !errors.length, errors);
  await ctx.close();
}

await acquire(owner);
let browser;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await run(browser, 'desktop', { viewport: { width: 1100, height: 650 } });
  await run(browser, 'phone', devices['iPhone 13']);
} catch (e) { check('finished', false, String(e)); } finally {
  await browser?.close().catch(() => {});
  release(owner);
}
console.log(JSON.stringify(report, null, 1));
process.exit(report.ok ? 0 : 1);
