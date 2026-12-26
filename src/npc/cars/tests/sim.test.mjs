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
    // two lights missed at the most; at four times the traffic the streets are full, but nothing locks up
    assert.ok(r.maxStill < (cars < 400 ? 90 : 300), `someone stood for ${r.maxStill.toFixed(0)} s: ${r.stillest?.type.id}`);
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

test('a grant lapses when somebody without one is in front (they changed lanes): no lasting jam', () => {
  const g = grid(), sim = drive({ nav: g, signals: { lane: () => 'green', walk: () => false }, minutes: 0.5, cars: 120, seed: 3 }).sim;
  let tried = 0;
  for (let k = 0; k < 30 * 120 && tried < 5; k++) {
    sim.step(1 / 30);
    const lane = sim.net.lanes.find((l) => l.cars.length > 1 && l.cars.every((c) => c.front === l) && l.cars[0].granted && l.cars[1].granted && !l.cars[1].stopLane && l.len - l.cars[0].s > 14);
    if (!lane) continue;
    const [first, second] = lane.cars, turn = second.route[0];
    tried++;
    sim.revoke(first);
    first.spawned = 0; sim.think(second);
    assert.ok(!turn.holders.includes(second) || first.granted, 'the second keeps the place the first needs');
  }
  assert.ok(tried > 0);
});

test('at dead-end streets vehicles come and go only while nobody looks, from the ground or from the air', (t) => {
  const start = drive({ nav, signals: new SignalClock(nav), minutes: 0.01, cars: 0 }).sim, Sim = start.constructor;
  const ends = start.net.lanes.filter((l) => l.innerIn || l.innerOut).map((l) => { const p = [0, 0, 0, 0]; l.at(l.innerIn ? 0 : l.len, p); return [p[0], p[1]]; });
  let watching = false;
  const seen = (x, y) => watching && ends.some((e) => Math.hypot(e[0] - x, e[1] - y) < 90);
  const sim = new Sim({ nav, net: start.net, signals: new SignalClock(nav), types: TYPES, seed: 4, visible: seen });
  sim.target = 300; sim.fill(true); sim.target = 300;
  const where = (c, p = [0, 0, 0, 0]) => { sim.pathPoint(c, 0, p); const f = c.front; return [p[0], p[1], (f.edgeIn && !f.innerIn && c.s < 15) || (f.edgeOut && !f.innerOut && c.s > f.len - 2)]; };
  // (the third: driving on or off at the map's edge, which some dead ends are near)
  let had = new Map(), looked = 0, unlooked = 0;
  const popped = [];
  for (let i = 0; i < 30 * 60 * 20; i++) {
    watching = i % 9000 < 6000;   // looks for over three minutes, looks away for under two
    sim.step(1 / 30);
    const now = new Map(sim.cars.map((c) => [c.id, where(c)]));
    if (i) for (const [a, b] of [[now, had], [had, now]]) for (const [id, p] of a) if (!b.has(id) && !p[2] && ends.some((e) => Math.hypot(e[0] - p[0], e[1] - p[1]) < 84)) {
      if (watching) { looked++; popped.push(`${(i / 30).toFixed(1)} s #${id} ${a === now ? 'appeared' : 'vanished'} at ${p.slice(0, 2).map(Math.round)}`); } else unlooked++;
    }
    had = now;
  }
  t.diagnostic(`${ends.length} dead ends; watched: ${looked}, unwatched: ${unlooked} came or went`);
  assert.ok(ends.length > 0 && unlooked > 0, 'they are used');
  assert.deepEqual(popped, []);
});

test('the clearance table belongs to this navigation', async () => {
  const { CLEARANCE: c } = await import('../clearance.ts');
  // written by scripts/npc-fit.mjs --write; counts that differ mean the table is ignored
  assert.deepEqual(c.count, [nav.lanes.length, nav.turns.length], 'run node scripts/npc-fit.mjs --write');
});

test('straight on through a crossing in mid-block nobody is thrown aside', async () => {
  const { buildNetwork } = await import('../tracks.ts');
  const p = [0, 0, 0, 0], worst = [];
  for (const t of buildNetwork(nav).turns) {
    if (t.kind !== 'straight' || t.len > 8 || t.from.outs.length > 1 || t.to.ins.length > 1) continue;
    const P = [];
    for (let s = -12; s <= t.len + 12; s += 0.5) {
      const [tr, q] = s < 0 ? [t.from, t.from.len + s] : s > t.len ? [t.to, s - t.len] : [t, s];
      if (q < 0 || q > tr.len) continue;
      tr.at(q, p); P.push([p[0], p[1], tr.limit(q)]);
    }
    for (let i = 5; i < P.length - 5; i++) {
      const ux = P[i][0] - P[i - 5][0], uy = P[i][1] - P[i - 5][1], wx = P[i + 5][0] - P[i][0], wy = P[i + 5][1] - P[i][1];
      const a = (Math.abs(Math.atan2(ux * wy - uy * wx, ux * wx + uy * wy)) / 2.5) * P[i][2] ** 2;
      if (a > 3) worst.push(`${t.id}: ${a.toFixed(1)} m/s2`);
    }
  }
  assert.deepEqual(worst, []);
});
