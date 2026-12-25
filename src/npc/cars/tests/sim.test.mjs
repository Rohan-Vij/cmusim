// node --test src/npc/cars/tests/sim.test.mjs   (about 3 minutes; QUICK=1: ten minutes of traffic instead of an hour)
// An hour of traffic on the shipped road network at four times the everyday density, watched every few steps.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { drive, SignalClock, TYPES } from './drive.mjs';
import { grid, signalsFor } from './fixture.mjs';

const nav = JSON.parse(fs.readFileSync(new URL('../../../../public/data/npc_nav.json', import.meta.url), 'utf8'));
const minutes = process.env.QUICK ? 10 : 60;

for (const [name, cars, seed] of [['everyday density', 200, 1], ['four times the density', 800, 2]]) {
  test(`${minutes} min of traffic at ${name}`, { timeout: 900000 }, (t) => {
    const r = drive({ nav, signals: new SignalClock(nav), minutes, cars, seed });
    const km = r.dist / 1000;
    t.diagnostic(`${km.toFixed(0)} km driven, ${r.sim.counts.served} stops; ${r.hits} scrapes, the deepest ${r.worst.toFixed(2)} m; longest wait ${r.maxStill.toFixed(0)} s; ${r.ms.toFixed(3)} ms per step, worst ${r.worstMs.toFixed(1)} ms`);
    assert.equal(r.nan, 0);
    assert.equal(r.red, 0, 'nobody runs a red light');
    // no crash: what is left are corners of long vehicles brushing a neighbour in a tight bend, less than one in 500 km
    assert.ok(r.worst < 0.6, `overlap ${r.worst.toFixed(2)} m: ${r.worstPair}`);
    assert.ok(r.hits <= Math.max(2, km / 500), r.log.join('\n'));
    // everybody still gets somewhere at the end of it
    const late = r.samples.slice(-3);
    for (const s of late) assert.ok(s.v > (cars > 400 ? 1 : 3.5), `mean speed ${s.v} at ${s.min} min`);
    if (cars < 400) assert.ok(r.maxStill < 420, `someone stood for ${r.maxStill} s`);
    assert.ok(r.ms < 2, `${r.ms} ms per step`);
  });
}

test('the hand-made grid too', { timeout: 300000 }, () => {
  const g = grid(), r = drive({ nav: g, signals: signalsFor(g), minutes: Math.min(minutes, 20), cars: 120, seed: 3 });
  assert.equal(r.red + r.nan, 0);
  assert.ok(r.worst < 0.4, r.log.join('\n'));
});

test('a vehicle stops for someone in the road and drives on when they leave', () => {
  const g = grid();
  let sim;
  const body = { x: 0, y: 0, vx: 0, vy: 0, radius: 0.35 };
  let on = false;
  const signals = { lane: () => 'green', walk: () => false };
  const r = drive({ nav: g, signals, minutes: 0.02, cars: 0, seed: 1 });
  sim = new r.sim.constructor({ nav: g, signals, types: TYPES, seed: 1, focus: () => body, bodies: (x, y, q, out) => (on && Math.hypot(body.x - x, body.y - y) < q + 1 ? (Object.assign(out[0], body), 1) : 0) });
  sim.target = 1; sim.fill(true); sim.target = 0;
  const c = sim.cars[0], p = [0, 0, 0, 0];
  for (let i = 0; i < 30 * 60 && !(c.front.isLane && c.v > 6 && c.front.len - c.s > 45); i++) sim.step(1 / 30);
  c.front.at(c.s + 30, p); body.x = p[0]; body.y = p[1]; on = true;
  const until = c.odo + 30;
  for (let i = 0; i < 30 * 25; i++) sim.step(1 / 30);
  assert.ok(c.v < 0.1 && c.odo < until - 0.8, `stopped ${(until - c.odo).toFixed(1)} m short`);
  assert.ok(sim.counts.honks > 0, 'and flashed its lights');
  on = false;
  for (let i = 0; i < 30 * 6; i++) sim.step(1 / 30);
  assert.ok(c.odo > until || c.v > 2, 'drives on');
});
