// node --test src/npc/cars/tests/passengers.test.mjs
// The traffic and the people simulations together on the shipped map: buses pull in, open their doors, people get on and
// off, the bus leaves without touching anyone; and people cross in front of turning vehicles.
import test from 'node:test';
import assert from 'node:assert/strict';
import { SignalClock, TYPES } from './drive.mjs';
const { run, realCampus } = await import('../../people/tests/world.mjs');
const { Traffic } = await import('../sim.ts');
const { Places } = await import('../places.ts');
const { footprint } = await import('../pose.ts');

const world = realCampus();
world.signals = new SignalClock(world.nav);

/** both for `seconds` with the camera at `at`; watches everybody within 60 m of it */
function together({ at, seconds, cars, buses = 1, seed = 3, density = 1.6 }) {
  const t0 = 1_800_000_000, dt = 1 / 30;
  const types = TYPES.map((t) => (t.kind === 'bus' ? { ...t, weight: t.weight * buses } : t));
  let people = null;
  const sim = new Traffic({ nav: world.nav, signals: world.signals, types, seed, visible: () => false, focus: () => ({ x: at[0], y: at[1] }), bodies: (x, y, r, out) => (people ? people.near(x, y, r, out) : 0) });
  const places = new Places(sim, 900);
  sim.target = cars; sim.fill(true); sim.target = cars;
  const saw = { stops: 0, open: 0, boardedOpen: 0, boardedShut: 0, touched: [], turning: 0, waits: 0, onWalk: 0, hold: 0 };
  const box = new Float64Array(12), was = new Map(), touching = new Set();
  let boarded = 0, alighted = 0;
  world.center = at;
  const r = run(world, {
    seconds, dt, t0, density, busesOk: true, capacity: 400, cam: () => [at[0], at[1], 2], env: { hour: 17.3, month: 10, day: 14, weekday: 3, tempC: 18, rain: 0, snow: 0, wet: 0, snowCover: 0, cloud: 0.2, sun: 25, storm: false },
    carsNear: (x, y, q, out) => places.near(x, y, q, out),
    onStep(ps, t) {
      people = ps;
      sim.step(dt, t0 + t + dt);
      let open = false;
      for (const c of sim.cars) {
        places.place(c);
        const near = Math.hypot(places.x[c.slot] - at[0], places.y[c.slot] - at[1]) < 60;
        if (c.type.kind === 'bus') {
          const d = c.doors > 0.6;
          if (d) open = true;
          if (near && d) { saw.hold = Math.max(saw.hold, c.hold); }
          if (near && d && !was.get(c.id)) saw.open++;
          if (near && !d && was.get(c.id)) saw.stops++;
          was.set(c.id, d);
        }
        if (!near) continue;
        if (c.blocker === 3 && c.v < 0.3) saw.waits += dt;
        if (!c.front.isLane && c.front.kind !== 'straight' && c.v > 1) saw.turning += dt;
        if (c.v < 0.4) continue;
        const n = footprint(sim, c, box, 0), st = ps.state;
        for (let i = 0; i < st.count; i++) {
          const x = st.x[i], y = -st.z[i];
          for (let q = 0; q < n; q++) {
            const o = q * 6, dx = x - box[o], dy = y - box[o + 1];
            const along = Math.abs(dx * box[o + 2] + dy * box[o + 3]), across = Math.abs(dx * box[o + 3] - dy * box[o + 2]), key = `${c.id}:${st.uid[i]}`;
            if (along < box[o + 4] + 0.1 && across < box[o + 5] + 0.1 && !touching.has(key)) {
              touching.add(key);
              saw.touched.push(`${t.toFixed(1)} s: ${c.type.id} v ${c.v.toFixed(1)} on ${c.front.isLane ? 'lane' : c.front.kind} blk ${c.blocker}, person mode ${ps.mode[i]} speed ${st.speed[i].toFixed(1)} at ${x.toFixed(1)},${y.toFixed(1)}, along ${(dx * box[o + 2] + dy * box[o + 3]).toFixed(1)}/${box[o + 4].toFixed(1)} across ${(dx * box[o + 3] - dy * box[o + 2]).toFixed(1)}`);
            }
          }
        }
      }
      const st = ps.state;
      for (let i = 0; i < st.count; i++) if (ps.crossingNow(i) >= 0) saw.onWalk += dt;
      if (ps.count.boarded > boarded) { if (open) saw.boardedOpen += ps.count.boarded - boarded; else saw.boardedShut += ps.count.boarded - boarded; }
      boarded = ps.count.boarded; alighted = ps.count.alighted ?? 0;
    },
  });
  return { ...saw, boarded, alighted, people: r.saw.people, count: { ...r.sim.count }, served: sim.counts.served };
}
export { together, world };

const D = (t, r) => t.diagnostic(JSON.stringify({ ...r, touched: r.touched.length }));

test('a bus: doors open, people get on and off, it leaves without touching anyone', { timeout: 600000 }, (t) => {
  const r = together({ at: process.env.AT ? process.env.AT.split(',').map(Number) : [-297, -84], seconds: 900, cars: 170, buses: 5 });
  D(t, r);
  assert.ok(r.stops >= 2, `${r.stops} buses came and went`);
  assert.ok(r.boardedOpen > 0, 'somebody got on');
  assert.equal(r.boardedShut, 0, 'nobody through closed doors');
  assert.ok(r.alighted > 0, 'somebody got off');
  assert.deepEqual(r.touched, []);
});

for (const at of [[-340, -88], [246, -45]]) test(`people cross in front of turning vehicles at ${at}`, { timeout: 600000 }, (t) => {
  const r = together({ at, seconds: 600, cars: 260, seed: 5 });
  D(t, r);
  assert.ok(r.turning > 10 && r.onWalk > 60, 'both were there');
  assert.deepEqual(r.touched, []);
});
