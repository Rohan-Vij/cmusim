// Sound in the real app, headless:
//
//   node src/audio/tests/app.browser.mjs [--port 5173]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot (scripts/render-lock.mjs). Checks: no
// audio code, file, context or worker before the click that enters; running after it; steps while walking and none standing; the
// surface under the player; U mutes and is saved; the slider in the weather panel; quiet on the pause screen; the cost of a frame.
import { chromium } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2), port = args.includes('--port') ? args[args.indexOf('--port') + 1] : '5173', owner = `sound-app:${process.pid}`;
let bad = 0;
const check = (name, ok, info = '') => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${name} ${typeof info === 'string' ? info : JSON.stringify(info)}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
await acquire(owner);
let browser;
const guard = setTimeout(() => { console.log('FAIL: over time'); void browser?.close(); release(owner); process.exit(1); }, 170000);
try {
  browser = await chromium.launch({ headless: true });
  const page = await (await browser.newContext({ viewport: { width: 480, height: 270 } })).newPage(), asked = [], errors = [];
  page.on('request', (r) => { if (/\/src\/audio\/(?!settings)|\/audio\/sounds/.test(r.url())) asked.push(r.url().replace(/.*\/(src|audio)\//, '')); });
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript(() => { const C = window.AudioContext; window.made = 0; window.AudioContext = class extends C { constructor(o) { super(o); window.made++; } }; });
  await page.goto(`http://localhost:${port}/?quality=low&weather=clear&time=15:30&date=2026-10-17&npc=0.5&view=third&notrain`, { timeout: 120000 });
  await page.waitForFunction(() => window.cmusim?.sound, null, { timeout: 150000, polling: 500 });
  await page.evaluate(() => window.cmusim.ready(2));
  check('nothing before entering', asked.length === 0 && await page.evaluate(() => window.made === 0), asked);
  await page.locator('#overlay').click({ position: { x: 240, y: 20 }, force: true });
  await page.waitForFunction(() => window.cmusim.sound.handle?.engine.pool.count() > 0, null, { timeout: 60000, polling: 250 });
  const st = () => page.evaluate(() => ({ state: window.cmusim.sound.ctx.state, ...window.cmusim.sound.handle.stats() }));
  let s = await st();
  check('running after the click', s.state === 'running', s);
  const a = s.steps; await sleep(1500); s = await st();
  check('no steps standing', s.steps - a <= 1, `${s.steps - a}`);
  const at = s.steps;
  const walked = await page.evaluate(async () => { const p = window.cmusim.player, x = p.feet.x, z = p.feet.z; p.setInput({ forward: 1 }); const t = performance.now(); let n = 0; while (performance.now() - t < 8000) { await window.cmusim.ready(1); n++; } p.setInput(null); return { m: Math.hypot(p.feet.x - x, p.feet.z - z), frames: n, cls: window.cmusim.terrain.ground.classAt(p.feet.x, -p.feet.z) }; });
  s = await st();
  // 0.87 m a step at the walk clip's own speed; at a few frames a second (software rendering) some land between two frames
  check('steps while walking', s.steps - at >= 2, { ...walked, steps: s.steps - at, last: s.lastStep });
  check('cost', s.ms < 0.3, `${s.ms} ms a frame (software-rendered page), worst ${s.worstMs}; people ${s.people} cars ${s.cars}; ${s.loops}`);
  await page.keyboard.press('KeyU'); await sleep(1800); await page.evaluate(() => window.cmusim.ready(3)); await sleep(1500);
  check('U mutes, saves and suspends', await page.evaluate(() => JSON.parse(localStorage['cmusim:sound']).m === true && window.cmusim.sound.ctx.state === 'suspended'), await st().then((x) => x.state));
  await page.keyboard.press('KeyU'); await page.evaluate(() => window.cmusim.ready(2)); await sleep(500);
  check('U again brings it back', (await st()).state === 'running');
  await page.keyboard.press('KeyT');
  const ui = await page.evaluate(() => { const i = document.querySelector('[data-k=volume]'), r = i.getBoundingClientRect(), v = i.value; i.value = '35'; i.dispatchEvent(new Event('input', { bubbles: true })); return { v, w: Math.round(r.width), saved: JSON.parse(localStorage['cmusim:sound']).v, mute: document.querySelector('[data-mute]').textContent }; });
  check('slider in the weather panel', ui.v === '60' && ui.w > 60 && ui.saved === 0.35 && ui.mute === 'Mute', ui);
  await page.evaluate(() => { document.querySelector('.wx-credits summary').click(); }); await sleep(1500);
  check('credits', await page.evaluate(() => /made in code/.test(document.querySelector('[data-k=credits]').textContent)));
  await page.evaluate(() => { document.getElementById('overlay').hidden = false; return window.cmusim.ready(8); }); await sleep(1500); await page.evaluate(() => window.cmusim.ready(3)); await sleep(300);
  check('quiet on the pause screen', (await st()).state === 'suspended');
  check('no errors', errors.length === 0, errors);
} catch (e) { bad++; console.log('FAIL', String(e).slice(0, 400)); } finally { clearTimeout(guard); await browser?.close(); release(owner); }
process.exit(bad ? 1 : 0);
