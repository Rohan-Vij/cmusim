// Auto at work: the real QualityControl (src/render/qualityControl.ts) on a pretend page and pipeline, Node >= 22.18:
//   node --test src/render/tests/qualityControl.test.mjs
// 1. a raise is stored as failed until the new preset has run for AUTO.trialS: a crash can't repeat at every visit
// 2. while a raise waits for the player to stand still, the picker isn't "applying" and the step-down works
// 3. a manual choice wins over a raise under way
// 4. a slow switch is announced, a quick one isn't, and a second choice replaces the first
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { mock, test } from 'node:test';

registerHooks({ resolve: (s, c, next) => next(/^\.\.?\//.test(s) && !/\.\w+$/.test(s) ? `${s}.ts` : s, c) });
mock.timers.enable({ apis: ['Date'], now: 1e12 });

let now = 1000, raf = [];
const events = new EventTarget(), store = () => { const m = new Map(); return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), clear: () => m.clear() }; };
const el = () => ({ append() {}, replaceChildren() {}, setAttribute() {}, addEventListener() {}, hidden: false });
Object.assign(globalThis, {
  localStorage: store(), sessionStorage: store(), location: { search: '' }, innerWidth: 1920, innerHeight: 1080, devicePixelRatio: 1,
  requestAnimationFrame: (f) => raf.push(f), addEventListener: events.addEventListener.bind(events), dispatchEvent: events.dispatchEvent.bind(events),
  document: { addEventListener() {}, hidden: false, querySelector: () => null, getElementById: () => null, createElement: el, body: el() }, window: globalThis,
});
performance.now = () => now;
const { QualityControl } = await import('../qualityControl.ts');
const { AUTO, LS_MEASURED, STEP_DOWN } = await import('../qualityAuto.ts');

const GPU = 'ANGLE (Intel, Intel(R) UHD Graphics 620, D3D11)'; // detected: low, whatever the table says about better ones
const stored = () => JSON.parse(localStorage.getItem(LS_MEASURED));
/** programs take 2 s */
const compile = async () => { for (const t = now; now - t < 2000;) await new Promise((res) => requestAnimationFrame(res)); };
function page(probe = { cpuMs: 1, totalMs: 3 }) {
  sessionStorage.clear();
  const p = {
    gpu: GPU, quality: 'low', cinema: false, compiling: false, calls: [], token: 0,
    probeFrame: () => probe,
    async setQuality(q, moment) { const t = ++p.token; p.calls.push(q); await compile(); await moment?.(); if (t === p.token) p.quality = q; },
  };
  const g = new QualityControl();
  g.attach(p, new URLSearchParams('autostep=on'));
  let x = 0;
  /** play for `s` seconds at `fps` */
  const play = async (s, fps, moving) => {
    for (let t = 0; t < s; t += 1 / fps) {
      now += 1000 / fps;
      if (moving) x += 0.1;
      g.frame(now, x, 0, 0, 0);
      const list = raf; raf = [];
      for (const f of list) f(now);
      for (let i = 0; i < 4; i++) await null;
    }
  };
  return { g, p, play };
}
/** stand still until Auto has measured and starts a raise, then walk on */
async function raising(o) {
  while (!o.p.calls.length) await o.play(0.1, 60, false);
  await o.play(1, 60, true);
}

test('a raise is stored as failed until it has proved itself', async () => {
  localStorage.clear();
  const o = page();
  await raising(o);
  assert.deepEqual(o.p.calls, ['medium']);
  assert.equal(o.p.quality, 'low', 'waits for a still moment');
  assert.equal(stored().preset, 'low');
  assert.equal(stored().ceiling, 'low', 'a tab that dies now does not try again next time');
  const after = page(); // the next visit
  await after.play(60, 60, false);
  assert.deepEqual(after.p.calls, []);
});

test('a raise that runs is stored as good; leaving the page early is not a failure', async () => {
  localStorage.clear();
  const o = page();
  await raising(o);
  await o.play(AUTO.stillS + 1, 60, false);
  assert.equal(o.p.quality, 'medium');
  assert.equal(o.g.state.auto, 'medium');
  assert.equal(stored().preset, 'low', 'not yet');
  dispatchEvent(new Event('pagehide'));
  assert.deepEqual([stored().preset, stored().ceiling], ['low', 'ultra']);

  localStorage.clear();
  const q = page();
  await raising(q);
  await q.play(AUTO.stillS + 1, 60, false);
  await q.play(AUTO.trialS + 1, 60, true);
  assert.deepEqual([stored().preset, stored().ceiling], ['medium', 'ultra']);
});

test('while a raise waits, nothing is "applying" and a slow stretch still steps down', async () => {
  localStorage.clear();
  const o = page();
  while (!o.p.calls.length) await o.play(0.1, 60, false);
  await o.play(AUTO.stillS + 3, 60, false); // on medium
  assert.equal(o.p.quality, 'medium');
  while (o.p.calls.length < 2) await o.play(0.1, 60, false); // the raise to high begins
  await o.play(1, 60, true);
  assert.equal(o.g.state.applying, null);
  await o.play(STEP_DOWN.graceS + STEP_DOWN.holdS + 3, 12, true); // it never stands still, and it is slow
  assert.equal(o.p.quality, 'low');
  assert.equal(stored().ceiling, 'low');
  await o.play(10, 60, false); // the raise doesn't come through afterwards
  assert.equal(o.p.quality, 'low');
});

test('a manual choice wins over a raise under way', async () => {
  localStorage.clear();
  const o = page();
  await raising(o);
  o.g.choose('low');
  await o.play(20, 60, false);
  assert.equal(o.p.quality, 'low');
  assert.equal(o.g.state.choice, 'low');
  assert.equal(o.g.state.applying, null);
  assert.equal(stored().ceiling, 'ultra', 'no failure');
});

const sleep = (ms) => new Promise((res) => setTimeout(res, ms));

test('a slow switch says "preparing" after a moment; a second choice replaces it and Auto stays out', async () => {
  localStorage.clear();
  const o = page(), seen = [];
  o.g.subscribe(() => { const s = o.g.state.preparing; if (s !== seen.at(-1)) seen.push(s); });
  o.g.choose('high');
  await o.play(0.3, 60, true);
  assert.equal(o.g.state.applying, 'high');
  assert.equal(o.g.state.preparing, null, 'not yet');
  await sleep(750);
  assert.equal(o.g.state.preparing, 'high');
  o.g.choose('medium');
  await o.play(0.3, 60, true);
  assert.equal(o.g.state.preparing, 'medium', 'taken over without a gap');
  await o.play(30, 12, false); // still, and slow: neither a probe nor a step-down
  assert.deepEqual(o.p.calls, ['high', 'medium'], 'Auto stays out');
  assert.equal(o.p.quality, 'medium', 'the first choice never comes through');
  assert.equal(o.g.state.applying, null);
  assert.deepEqual(seen.filter((x, i) => i || x), ['high', 'medium', null]);
});

test('a quick switch says nothing', async () => {
  localStorage.clear();
  const o = page(), seen = new Set();
  o.g.subscribe(() => seen.add(o.g.state.preparing));
  o.g.choose('medium');
  await o.play(3, 60, true);
  assert.equal(o.p.quality, 'medium');
  await sleep(750);
  assert.deepEqual([...seen], [null]);
  assert.equal(o.g.state.preparing, null);
});
