// Sound in the real app, headless:
//
//   node src/audio/tests/app.browser.mjs [--port 5173] [--phone]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds the exclusive render lock (scripts/render-lock.mjs; --held: the caller has it). Checks: no
// audio code, file, context or worker before the click that enters; running after it; steps while walking and none standing; the
// surface under the player; U mutes and is saved; the slider in the weather panel; quiet on the pause screen; the cost of a frame.
// --phone: an emulated iPhone 13 (Chromium), entered by a tap, with the menu's SOUND item in place of the U key.
import { chromium, devices } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2), held = args.includes('--held'), port = args.includes('--port') ? args[args.indexOf('--port') + 1] : '5173', owner = `sound-app:${process.pid}`, phone = args.includes('--phone');
let bad = 0;
const check = (name, ok, info = '') => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${name} ${typeof info === 'string' ? info : JSON.stringify(info)}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
if (!held) await acquire(owner, { exclusive: true });
let browser;
const guard = setTimeout(() => { console.log('FAIL: over time'); void browser?.close(); if (!held) release(owner); process.exit(1); }, 170000);
try {
  browser = await chromium.launch({ headless: true });
  const page = await (await browser.newContext(phone ? { ...devices['iPhone 13'], deviceScaleFactor: 1 } : { viewport: { width: 480, height: 270 } })).newPage(), asked = [], errors = [];
  page.on('request', (r) => { if (/\/src\/audio\/(?!settings)|\/audio\/sounds/.test(r.url())) asked.push(r.url().replace(/.*\/(src|audio)\//, '')); });
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript(() => { const C = window.AudioContext; window.made = 0; window.AudioContext = class extends C { constructor(o) { super(o); window.made++; } }; });
  await page.goto(`http://localhost:${port}/?quality=low&weather=clear&time=15:30&date=2026-10-17&npc=0.5&view=third&notrain`, { timeout: 120000 });
  await page.waitForFunction(() => window.cmusim?.sound, null, { timeout: 150000, polling: 500 });
  await page.evaluate(() => window.cmusim.ready(2));
  check('nothing before entering', asked.length === 0 && await page.evaluate(() => window.made === 0), asked);
  if (phone) await page.touchscreen.tap(200, 20); else await page.mouse.click(240, 12);
  // (a slow page leaves a minute between two presses: the tour of src/app/idle.ts would start, and the press only end it)
  await page.evaluate(() => { window.cmusim.idle.auto = false; });
  const toggle = async () => { if (!phone) return page.keyboard.press('KeyU'); for (const q of ['.t-menu-btn', '[data-m=sound]']) { const b = await page.locator(q).boundingBox(); await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2); } await page.locator('.t-menu-btn').tap(); };
  await page.waitForFunction(() => window.cmusim.sound.handle?.engine.pool.count() > 0, null, { timeout: 60000, polling: 250 });
  const st = () => page.evaluate(() => ({ state: window.cmusim.sound.ctx.state, ...window.cmusim.sound.handle.stats() }));
  let s = await st();
  check('running after the click', s.state === 'running', s);
  const a = s.steps; await sleep(1500); s = await st();
  check('no steps standing', s.steps - a <= 1, `${s.steps - a}`);
  const at = s.steps;
  const walked = await page.evaluate(async () => { const p = window.cmusim.player, x = p.feet.x, z = p.feet.z; p.setInput({ forward: 1 }); const t = performance.now(); let n = 0; while (performance.now() - t < 5000) { await window.cmusim.ready(1); n++; } p.setInput(null); return { m: Math.hypot(p.feet.x - x, p.feet.z - z), frames: n, cls: window.cmusim.terrain.ground.classAt(p.feet.x, -p.feet.z) }; });
  s = await st();
  // 0.87 m a step at the walk clip's own speed; at a few frames a second (software rendering) some land between two frames
  check('steps while walking', s.steps - at >= 1, { ...walked, steps: s.steps - at, last: s.lastStep });
  // the page is too slow to count steps in, so the real avatar is stepped by hand: 20 s at 60 frames a second
  for (const [gait, v] of [['walk', 1.4], ['walk', 2.6], ['run', 7]]) {
    const r = await page.evaluate(({ v }) => {
      const a = window.cmusim.avatar.avatar, w = window.cmusim.sound.handle.world, p = window.cmusim.player.state, f = { gait: null, phase: 0, vy: 0, ground: true };
      const st = { ...p, mode: 'walk', grounded: true, speed: v, velocity: p.velocity.clone().set(0, 0, -v), heading: 0 };
      for (let i = 0; i < 60; i++) { a.update(st, '', 1 / 60); w.gaitStep(f, a); }
      let hits = 0, turned = 0, last = a.gaitPhase;
      for (let i = 0; i < 1200; i++) { a.update(st, '', 1 / 60); if (w.gaitStep(f, a)) hits++; let d = a.gaitPhase - last; d -= Math.round(d); turned += d; last = a.gaitPhase; }
      return { gait: a.gait, hits, cycles: +turned.toFixed(2), metresAStep: +((v * 20) / hits).toFixed(2) };
    }, { v });
    check(`two steps a gait cycle at ${v} m/s`, r.gait === gait && r.hits > 10 && Math.abs(r.hits - 2 * Math.abs(r.cycles)) <= 1, r);
  }
  check('no tour running', await page.evaluate(() => !window.cmusim.idle.tour?.active));
  check('cost', s.ms < 0.3, `${s.ms} ms a frame (software-rendered page), worst ${s.worstMs}; people ${s.people} cars ${s.cars}; ${s.loops}`);
  await toggle(); await sleep(1800); await page.evaluate(() => window.cmusim.ready(3)); await sleep(1500);
  check('U mutes, saves and suspends', await page.evaluate(() => JSON.parse(localStorage['cmusim:sound'] ?? '{}').m === true && window.cmusim.sound.ctx.state === 'suspended'), await st().then((x) => x.state));
  await toggle(); await page.evaluate(() => window.cmusim.ready(2)); await sleep(500);
  check('U again brings it back', (await st()).state === 'running');
  await page.keyboard.press('KeyT');
  const ui = await page.evaluate(() => { const i = document.querySelector('[data-k=volume]'), r = i.getBoundingClientRect(), v = i.value; i.value = '35'; i.dispatchEvent(new Event('input', { bubbles: true })); return { v, w: Math.round(r.width), saved: JSON.parse(localStorage['cmusim:sound']).v, mute: document.querySelector('[data-mute]').textContent }; });
  check('slider in the weather panel', ui.v === '60' && ui.w > 60 && ui.saved === 0.35 && ui.mute === 'Mute', ui);
  await page.evaluate(() => { document.querySelector('.wx-credits summary').click(); });
  const credits = await page.waitForFunction(() => /made in code/.test(document.querySelector('[data-k=credits]').textContent), null, { timeout: 25000, polling: 300 }).then(() => true, () => false);
  check('credits', credits, credits ? '' : await page.evaluate(() => { const d = document.querySelector('.wx-credits'); return { open: d.open, text: d.textContent }; }));
  const rows = await page.evaluate(() => [...document.querySelectorAll('[data-k=credits] p')].map((p) => ({ text: p.textContent, links: [...p.querySelectorAll('a')].map((l) => l.href), seen: p.getBoundingClientRect().width > 60 })));
  const by = rows.filter((r) => /CC BY/.test(r.text));
  check('CC BY credits with title, author, licence and links', by.length >= 5 && by.every((r) => r.seen && r.links.length === 2 && /^“.+” by .+, CC BY/.test(r.text)), { rows: rows.length, by: by.length, first: by[0] });
  await page.evaluate(() => { document.getElementById('overlay').hidden = false; return window.cmusim.ready(8); }); await sleep(1500); await page.evaluate(() => window.cmusim.ready(3)); await sleep(300);
  check('quiet on the pause screen', (await st()).state === 'suspended');
  check('no errors', errors.length === 0, errors);
} catch (e) { bad++; console.log('FAIL', String(e).slice(0, 400)); } finally { clearTimeout(guard); await browser?.close(); if (!held) release(owner); }
process.exit(bad ? 1 : 0);
