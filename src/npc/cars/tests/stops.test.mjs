// node --test src/npc/cars/tests/stops.test.mjs (a minute; stop 31 has most of the routes)
// What somebody at a bus stop sees (stops.mjs has all the numbers)
import test from 'node:test';
import assert from 'node:assert/strict';
import { kerbAt, nav, routes, service } from './buses.mjs';
import { watch } from './stops.mjs';
const { bayAt, easing } = await import('../busPlan.ts');

test('a bus at its stop: at the kerb, soft on the brake, people through the doors only', { timeout: 600000 }, (t) => {
  const r = watch('31', 10), V = r.V.filter((v) => v.opened > 0 && v.shut > 0);
  t.diagnostic(JSON.stringify(r.row));
  assert.ok(V.length >= 3, `${V.length} buses`);
  for (const v of V) {
    assert.ok(v.gap[0] < 0.6 && v.gap[1] < 0.6 && v.gap[0] > 0.1, `${v.bus}: ${v.gap} m from the kerb`);
    assert.ok(v.brake < 1.8 || v.c.forPeople, `${v.bus} brakes with ${v.brake} m/s2`);
    assert.equal(v.left, 0, 'nobody is left behind');
  }
  assert.ok(r.row.off > 0, 'somebody got off');
  assert.equal(r.row['walked through the bus'], 0);
  for (const k of ['bySide', 'offSide']) assert.ok(r.saw[k].every((d) => d < 0.75), `${k}: ${r.saw[k]} m from a door`);
});

test('the way in to the kerb is smooth and has the tail in too', () => {
  const b = { at: 100, pull: 2.4, ease: easing(2.4), out: easing(2.4) };
  for (let o = 40; o < 140; o += 0.1) assert.ok(Math.abs(bayAt(b, o + 0.1) - bayAt(b, o)) < 0.1 * 0.18, `at ${o}`);
  for (const o of [87.8, 94, 100]) assert.equal(bayAt(b, o), 2.4);
  assert.equal(bayAt(b, 60), 0); assert.equal(bayAt(b, 130), 0);
});

test('every stop of the routes has its place at the kerb, for this network', () => {
  const { buses } = service(), P = [0, 0, 0, 0];
  for (const plan of buses.plans.values()) for (const { stop: q } of plan.walk()) {
    if (!q) continue;
    assert.ok(q.id in routes.bays, `${q.id}: run scripts/bus-corners.mjs`);
    q.lane.at(q.s - 3, P);
    const off = q.pull + 1.275, gap = kerbAt(P[0] + P[3] * off, P[1] - P[2] * off, P[2], P[3]);
    assert.ok(gap > 0.05, `${q.id} ${q.name} (${plan.path}): ${gap.toFixed(2)} m, over the kerb: run scripts/bus-corners.mjs`);
  }
  assert.ok(nav.lanes.length);
});
