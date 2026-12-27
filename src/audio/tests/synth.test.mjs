// node --test src/audio/tests/synth.test.mjs     (Node >= 23; SPECTRA=1 prints a table)
// The sounds made in code: clean samples, and the spectrum and envelope each kind should have. (How they sound is for ears.)
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { test } from 'node:test';
registerHooks({ resolve(s, c, next) { try { return next(s, c); } catch (e) { if (s.startsWith('.')) return next(`${s}.ts`, c); throw e; } } });
const { synth } = await import('../synth.ts');
const { finish } = await import('../logic.ts');
const { SOUNDS } = await import('../sounds.ts');

/** mean power spectrum: [centroid Hz, share under 300 Hz, share over 2 kHz] */
function spectrum(x, sr) {
  const N = 1024, P = new Float64Array(N / 2);
  for (let o = 0, w = 0; o + N <= x.length && w < 160; o += Math.max(N, Math.floor(x.length / 160)), w++) {
    const re = new Float64Array(N), im = new Float64Array(N);
    for (let i = 0; i < N; i++) { let j = 0; for (let b = 0; b < 10; b++) j |= ((i >> b) & 1) << (9 - b); re[j] = x[o + i] * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N)); }
    for (let s = 2; s <= N; s *= 2) for (let k = 0; k < N; k += s) for (let i = 0; i < s / 2; i++) {
      const a = (-2 * Math.PI * i) / s, c = Math.cos(a), d = Math.sin(a), p = k + i, q = p + s / 2, tr = re[q] * c - im[q] * d, ti = re[q] * d + im[q] * c;
      re[q] = re[p] - tr; im[q] = im[p] - ti; re[p] += tr; im[p] += ti;
    }
    for (let i = 1; i < N / 2; i++) P[i] += re[i] ** 2 + im[i] ** 2;
  }
  let sum = 0, c = 0, low = 0, high = 0;
  for (let i = 1; i < N / 2; i++) { const f = (i * sr) / N; sum += P[i]; c += f * P[i]; if (f < 300) low += P[i]; if (f > 2000) high += P[i]; }
  return [c / sum, low / sum, high / sum];
}

const made = {}, ms = {};
for (const [name, d] of Object.entries(SOUNDS)) {
  const t = performance.now(), raw = synth(name, 0);
  if (raw) made[name] = finish(raw, d.rate, !!d.loop, d.exact);
  ms[name] = performance.now() - t;
}
const spec = Object.fromEntries(Object.entries(made).map(([n, x]) => [n, spectrum(x, SOUNDS[n].rate)]));
if (process.env.SPECTRA) for (const n in made) console.log(n.padEnd(14), `${(made[n].length / SOUNDS[n].rate).toFixed(2)} s`, `centroid ${spec[n][0].toFixed(0)} Hz`, `<300 ${(spec[n][1] * 100).toFixed(0)}%`, `>2k ${(spec[n][2] * 100).toFixed(0)}%`, `${ms[n].toFixed(0)} ms`);

test('everything is there, finite and within bounds; what cannot be made says so', () => {
  for (const [n, d] of Object.entries(SOUNDS)) {
    if (d.real) { assert.equal(synth(n, 0), null, n); continue; }
    const x = made[n];
    assert.ok(x && x.length > 0.1 * d.rate, n);
    let top = 0, dc = 0;
    for (const v of x) { assert.ok(Number.isFinite(v), n); top = Math.max(top, Math.abs(v)); dc += v; }
    assert.ok(top <= 1 && top > 0.05, `${n}: peak ${top}`);
    assert.ok(Math.abs(dc / x.length) < 0.01, `${n}: offset ${dc / x.length}`);
  }
});

test('variations differ, and are the same every time', () => {
  for (const n of ['step_concrete', 'step_gravel', 'robin', 'thunder_far']) {
    assert.notDeepEqual(synth(n, 0), synth(n, 1));
    assert.deepEqual(synth(n, 1), synth(n, 1));
  }
});

test('surfaces tell apart: gravel and wet are bright, wood is low, snow and grass between', () => {
  const c = (n) => spec[n][0];
  assert.ok(c('step_wood') < c('step_concrete') && c('step_concrete') < c('step_gravel'), JSON.stringify(spec));
  assert.ok(c('step_wet') > c('step_concrete'));
  for (const n of ['step_snow', 'step_grass']) assert.ok(c(n) > c('step_wood') && c(n) < c('step_wet') * 1.6, n);
});

test('beds: wind, far thunder and the train are low, rain and leaves high, insects in their band', () => {
  assert.ok(spec.wind[0] < 700 && spec.wind[2] < 0.05);
  assert.ok(spec.thunder_far[1] > 0.8);
  assert.ok(spec.train_roll[1] > 0.4);
  assert.ok(spec.rain[2] > 0.6 && spec.leaves[2] > 0.5);
  assert.ok(spec.rain_heavy[0] < spec.rain[0]);
  assert.ok(spec.cricket[0] > 3800 && spec.cricket[0] < 5400);
  assert.ok(spec.robin[0] > 1900 && spec.robin[0] < 3800 && spec.robin[1] < 0.02);
  assert.ok(spec.air[0] < 1000, 'the rush of a long flight has no hiss');
});
