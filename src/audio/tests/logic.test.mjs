// node --test src/audio/tests/logic.test.mjs     (Node >= 23)
// The decisions of the sound engine: steps by surface and in time with the gait, distance, Doppler, seasons, voices, loops.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { test } from 'node:test';
registerHooks({ resolve(s, c, next) { try { return next(s, c); } catch (e) { if (s.startsWith('.')) return next(`${s}.ts`, c); throw e; } } });
const L = await import('../logic.ts');
const { parseSound, DEFAULT_VOLUME } = await import('../settings.ts');
const { SOUNDS } = await import('../sounds.ts');
const { cadence, FOOTFALL_PHASE } = await import('../../race/rhythm.ts');

test('every ground class of the map has the step it should', () => {
  const src = readFileSync(new URL('../../groundcover.ts', import.meta.url), 'utf8');
  const body = src.slice(src.indexOf('GROUND_CLASSES'), src.indexOf('interface Slot'));
  const classes = [...body.matchAll(/^ {2}(\w+): \{ colour/gm)].map((m) => m[1]);
  assert.ok(classes.length > 35, `${classes.length} classes`);
  const concrete = classes.filter((c) => L.stepSound(c, 0) === 'step_concrete').sort();
  assert.deepEqual(concrete, ['concrete', 'granite', 'path', 'paved_area', 'sidewalk', 'steps', 'tactile'], 'only paving falls back to concrete');
  for (const c of classes) assert.ok(L.stepSound(c, 0) in SOUNDS);
  assert.equal(L.stepSound('lawn', 0), 'step_grass');
  assert.equal(L.stepSound('wood_deck', 0), 'step_wood');
  assert.equal(L.stepSound('gravel', 0), 'step_gravel');
  assert.equal(L.stepSound('brick_pavers', 0), 'step_brick');
  assert.equal(L.stepSound('road', 0), 'step_asphalt');
  for (const c of classes) assert.equal(L.stepSound(c, 0.8), 'step_snow');
  assert.equal(L.splash('step_concrete', 0), 0);
  assert.ok(L.splash('step_concrete', 1) > L.splash('step_grass', 1));
  assert.equal(L.splash('step_snow', 1), 0);
});

test('two steps a cycle, once each, at any frame rate, forwards and backwards', () => {
  assert.equal(L.LANDS.run, FOOTFALL_PHASE, 'the same footfall as the race beat');
  assert.equal(typeof cadence(5), 'number');
  for (const fps of [24, 30, 60, 144, 240]) for (const dir of [1, -1]) for (const at of [0, 0.25, 0.47]) {
    let p = 0.13, n = 0;
    const cycles = 40, step = (dir * 1.6) / fps; // 1.6 cycles a second
    for (let i = 0; i < Math.round((cycles / 1.6) * fps); i++) { let q = p + step; q -= Math.floor(q); if (L.landed(p, q, at)) n++; p = q; }
    assert.ok(Math.abs(n - 2 * cycles) <= 1, `${fps} fps, ${dir}, ${at}: ${n}`);
  }
  assert.equal(L.landed(0.3, 0.3, 0.3), false);
});

test('variations never repeat and are all used', () => {
  let last = -1; const seen = new Set();
  for (let i = 0; i < 500; i++) { const k = L.vary(5, last, Math.random()); assert.ok(k >= 0 && k < 5 && k !== last); seen.add(k); last = k; }
  assert.equal(seen.size, 5);
  assert.equal(L.vary(1, 0, 0.9), 0);
});

test('distance fades evenly to nothing; Doppler is light and never runs away', () => {
  let g = 1;
  for (let d = 0; d <= 100; d++) { const h = L.falloff(d, 5, 90); assert.ok(h <= g && g - h < 0.25); g = h; }
  assert.equal(L.falloff(90, 5, 90), 0);
  assert.ok(L.doppler(15) > 1.02 && L.doppler(-15) < 0.98);
  for (const v of [-400, -135, 135, 400]) assert.ok(L.doppler(v) >= 0.92 && L.doppler(v) <= 1.09);
});

test('flying: silent at a run, bounded at full speed, and it settles', () => {
  assert.equal(L.airLevel(8), 0);
  assert.ok(L.airLevel(45) > L.airLevel(20) && L.airLevel(135) <= 1);
  let t = 0;
  for (let s = 0; s < 40; s++) t = L.tire(t, 0.5, 1);
  assert.ok(L.restedGain(t) < 0.41, 'down to 40 % after half a minute');
  for (let s = 0; s < 25; s++) t = L.tire(t, 0, 1);
  assert.equal(L.restedGain(t), 1);
});

test('birds and insects keep their season and hours', () => {
  const o = (x) => ({ doy: 135, sun: 35, morning: true, tempC: 18, rain: 0, snow: 0, wind: 2, ...x });
  const robin = L.BIRDS.find((b) => b.sound === 'robin'), crow = L.BIRDS.find((b) => b.sound === 'crow');
  assert.ok(L.callRate(robin, o({ sun: 5 })) > L.callRate(robin, o({ sun: 60 })), 'a dawn chorus');
  assert.equal(L.callRate(robin, o({ sun: -10 })), 0);
  assert.ok(L.callRate(robin, o({ doy: 10 })) < 0.5 && L.callRate(crow, o({ doy: 10 })) > 1);
  assert.ok(L.callRate(robin, o({ rain: 0.8 })) < 0.25 * L.callRate(robin, o({})));
  assert.ok(L.cricketLevel(o({ doy: 230, sun: -20, tempC: 22 })) > 0.9);
  for (const x of [{ doy: 230, sun: 30, tempC: 22 }, { doy: 20, sun: -20, tempC: 22 }, { doy: 230, sun: -20, tempC: 5 }]) assert.equal(L.cricketLevel(o(x)), 0);
  assert.ok(L.cicadaLevel(o({ doy: 215, sun: 55, tempC: 30 })) > 0.9);
  assert.equal(L.cicadaLevel(o({ doy: 350, sun: 25, tempC: 30 })), 0);
  assert.equal(L.leafLevel(10), 0); assert.equal(L.leafLevel(200), 1);
});

test('a murmur needs people', () => {
  assert.equal(L.crowdLevel(0), 0); assert.equal(L.crowdLevel(2), 0);
  let last = 0;
  for (let n = 3; n < 60; n += 3) { const g = L.crowdLevel(n); assert.ok(g >= last && g <= 1); last = g; }
});

test('thunder follows its flash by the distance', () => {
  // src/atmosphere/lightning.ts: direction (sin, base / dist, cos) normalized
  for (const [dist, base] of [[1800, 900], [3000, 700], [5000, 1500]]) { const y = base / dist, up = y / Math.hypot(1, y); assert.ok(Math.abs(L.strikeDistance(up, base) - dist) < 1); }
});

test('voices: a cap, loops kept, the quietest gives way', () => {
  const p = new L.Pool();
  for (let i = 0; i < 40; i++) p.claim(i, 0.1 + i * 0.01, 0, Infinity);
  assert.equal(p.count(), L.MAX_LOOPS);
  assert.ok(p.find(39) >= 0 && p.find(0) < 0, 'the loud ones stay');
  for (let i = 0; i < 40; i++) p.claim(-1, 0.5, 0, 1);
  assert.equal(p.count(), L.VOICES);
  assert.equal(p.claim(-1, 0.001, 0.5, 2), -1, 'too quiet to push anything out');
  assert.ok(p.claim(-1, 0.001, 1.5, 2) >= 0, 'one-shots end');
});

test('finished samples: loops without a seam, one-shots without a lead-in, even levels', () => {
  const sr = 16000, n = sr * 3, x = new Float32Array(n);
  let v = 0;
  for (let i = 800; i < n - 800; i++) { v = 0.99 * v + 0.1 * (Math.random() - 0.5); x[i] = v; }
  const y = L.finish(x, sr, true);
  let step = 0, rms = 0;
  for (let i = 1; i < y.length; i++) { step = Math.max(step, Math.abs(y[i] - y[i - 1])); rms += y[i] * y[i]; }
  assert.ok(Math.abs(y[0] - y[y.length - 1]) <= step * 1.2, 'the end meets the start');
  assert.ok(Math.abs(Math.sqrt(rms / y.length) - 0.1) < 0.01);
  const shot = new Float32Array(8000);
  for (let i = 1500; i < 8000; i++) shot[i] = 0.2 * Math.exp(-(i - 1500) / 900) * Math.sin(i * 0.3);
  const z = L.finish(shot, sr, false);
  assert.ok(z.slice(0, 60).some((a) => Math.abs(a) > 0.1), 'starts at once');
  assert.ok(Math.abs(Math.max(...z.map(Math.abs)) - 0.5) < 0.01);
  assert.ok(L.finish(new Float32Array(100), sr, true).every((a) => a === 0), 'silence stays silence');
});

test('saved settings survive junk', () => {
  assert.deepEqual(parseSound(null), { volume: DEFAULT_VOLUME, muted: false });
  assert.deepEqual(parseSound('{"v":0.3,"m":true}'), { volume: 0.3, muted: true });
  for (const s of ['', 'x', 'null', '{"v":7}', '{"v":"1"}', '[]']) assert.equal(parseSound(s).volume, DEFAULT_VOLUME);
});
