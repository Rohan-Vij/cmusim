import test from 'node:test';
import assert from 'node:assert/strict';
import { ENV, realCampus, run } from '../people/tests/world.mjs';
import { SignalClock, TYPES } from '../cars/tests/drive.mjs';
import { groundAt } from '../cars/tests/ground.mjs';

/** Half past two on the night after Christmas: the campus is quiet, not empty (docs/NPC.md). */
const { Traffic } = await import('../cars/sim.ts');
const { traffic, trafficShare, CARS, PEOPLE } = await import('../density.ts');
const { dark, outdoors, presence } = await import('../people/demand.ts');

const world = realCampus();
world.ground = groundAt;
world.signals = new SignalClock(world.nav);
const LAMPS = ['lamp', 'lamp_double', 'lamp_globe', 'light_post_tall', 'bollard_light', 'utility_pole'];
const lamps = world.obstacles.objects.filter((o) => LAMPS.includes(o.type));
const NIGHT = ENV({ hour: 2.4, month: 12, day: 26, weekday: 6, sun: -65, tempC: -2 });

test('the day is as it was, the night has a floor', () => {
  for (const q of ['low', 'medium', 'high']) {
    for (const h of [8, 10, 12.2, 15, 17.5]) {
      assert.equal(traffic(CARS[q], h, 3), CARS[q] * trafficShare(h, 3));
      const e = ENV({ hour: h, sun: 30 });
      assert.equal(presence(e, PEOPLE[q]), outdoors(e) * PEOPLE[q]);
      assert.equal(dark(e), 0);
    }
    assert.ok(presence(NIGHT, PEOPLE[q]) > 0.05 && presence(NIGHT, PEOPLE[q]) < 0.15 && traffic(CARS[q], 2.4, 6) > 0.15);
  }
  assert.equal(presence(NIGHT, 0), 0, '?npc=0');
  assert.equal(traffic(0, 2.4, 6), 0);
});

/** the share of 20 s windows in five minutes with a car within 70 m of (x, y), over twelve starts: fewer are luck */
function carsBy(x, y) {
  const at = [0, 0];
  let windows = 0, passed = 0;
  for (let seed = 1; seed <= 12; seed++) {
    const sim = new Traffic({ nav: world.nav, signals: new SignalClock(world.nav), types: TYPES, seed, visible: (a, b) => Math.hypot(a - x, b - y) < 200, focus: () => ({ x, y }) });
    sim.target = Math.round(6 * sim.net.laneLength / 1000 * traffic(CARS.medium, 2.4, 6));
    sim.fill(true);
    let any = false;
    for (let k = 1; k <= 9000; k++) {
      sim.step(1 / 30, 1.8e9 + k / 30);
      if (k % 15 === 0) any ||= sim.cars.some((c) => { c.front.at(Math.max(0, c.s), at); return Math.hypot(at[0] - x, at[1] - y) < 70; });
      if (k % 600 === 0) { windows++; if (any) passed++; any = false; }
    }
  }
  return passed / windows;
}

for (const [name, x, y, cars] of [['Forbes', -6, -59, true], ['the Cut', 222, -122, false], ['Craig', -268, -40, true], ['Fifth', -28, 239, true]]) {
  test(`${name} at 2:24 on 26 December`, () => {
    const sim = new Traffic({ nav: world.nav, signals: world.signals, types: TYPES, seed: 4, visible: (a, b) => Math.hypot(a - x, b - y) < 200, focus: () => ({ x, y }) });
    sim.target = Math.round(6 * sim.net.laneLength / 1000 * traffic(CARS.medium, 2.4, 6));
    sim.fill(true);
    let people = 0, steps = 0, longest = 0, last = 0;
    world.center = [x, y];
    const r = run(world, {
      seconds: 300, density: PEOPLE.medium, capacity: 400, lamps, cam: () => [x, y, groundAt(x, y) + 1.7], env: NIGHT, watch: false,
      onStep(S, t) {
        sim.step(1 / 30, 1.8e9 + t);
        const k = Math.round(t * 30);
        if (k % 15) return;
        let n = 0;
        for (let i = 0; i < S.state.count; i++) if (Math.hypot(S.state.x[i] - x, -S.state.z[i] - y) < 70) n++;
        people += n; steps++;
        if (n) last = t; else longest = Math.max(longest, t - last);
      },
    });
    const share = cars ? carsBy(x, y) : 0;
    const say = `${(people / steps).toFixed(1)} people within 70 m, nobody for ${longest.toFixed(0)} s at most, cars in ${Math.round(share * 100)}% of the times 20 s, ${r.sim.state.count} people and ${sim.cars.length} cars in all`;
    assert.ok(longest <= 10, say);
    assert.ok(people / steps > 2 && r.sim.state.count < 130, say);
    if (cars) assert.ok(share >= 0.75, say);
    console.log(`${name}: ${say}`);
  });
}
