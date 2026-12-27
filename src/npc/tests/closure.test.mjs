// node --test src/npc/tests/closure.test.mjs
// A buggy race closes its course to traffic and walkers, and opens it again out of sight (src/npc/closure.ts).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { ENV, realCampus, run } from '../people/tests/world.mjs';
const { RaceClosure, crossings } = await import('../closure.ts');
const { Course } = await import('../../race/core.ts');

const course = new Course(JSON.parse(readFileSync(new URL('../../../data/race/course.json', import.meta.url), 'utf8')));
const race = { controller: { phase: 'idle' }, course };

test('traffic goes with the grid and comes back only when none of it would appear in view', () => {
  const cars = [{ x: 5, y: 0 }, { x: 900, y: 0 }], view = { to: 100 };
  const c = new RaceClosure({ edges: [] }, () => race, (x, y, r, out) => { cars.forEach((q, i) => { out[i] = q; }); return cars.length; }, (x) => x < view.to);
  const out = [];
  c.update(0.016);
  assert.deepEqual([c.closed, c.empty, c.near(0, 0, 20, out)], [false, false, 2]);
  for (const phase of ['grid', 'racing', 'done']) {
    race.controller.phase = phase;
    c.update(0.016);
    assert.deepEqual([c.closed, c.empty, c.near(0, 0, 20, out)], [true, true, 0], phase);
  }
  race.controller.phase = 'idle';
  for (let k = 0; k < 100; k++) c.update(0.016);
  assert.deepEqual([c.closed, c.empty], [false, true], 'one is in view');
  cars[0].x = 400;
  for (let k = 0; k < 20; k++) c.update(0.016);
  assert.equal(c.empty, false);
  assert.equal(new RaceClosure({ edges: [] }, () => null, () => 0, () => true).closed, false);
});

const world = realCampus();
test('nobody steps onto a crosswalk over the course during a race; they cross before and after it', { skip: !world }, () => {
  const over = crossings(world.nav, race);
  assert.ok(over.length >= 8 && over.length < 20, `${over.length} crosswalks`);
  const ids = new Set(world.nav.edges.flatMap((e, i) => {
    const a = e.path[0], b = e.path.at(-1);
    return e.kind === 'crosswalk' && over.some((w) => Math.hypot(w.x - (a[0] + b[0]) / 2, w.y - (a[1] + b[1]) / 2) < 0.01) ? [i] : [];
  }));
  const c = new RaceClosure(world.nav, () => race, () => 0, () => false), on = { before: 0, during: 0, after: 0 };
  const w = over.map((q) => [q, world.nav.edges.filter((e) => Math.hypot(e.path[0][0] - q.x, e.path[0][1] - q.y) < 60).length]).sort((a, b) => b[1] - a[1])[0][0];
  const r = run(world, {
    seconds: 420, density: 2, env: ENV({ hour: 12.1 }), cam: () => [w.x, w.y, 2], carsNear: (x, y, q, out) => c.near(x, y, q, out),
    onStep(sim, t) {
      race.controller.phase = t > 120 && t < 260 ? 'racing' : 'idle';
      c.update(1 / 30);
      const when = t < 120 ? 'before' : t < 140 ? '' : t < 260 ? 'during' : 'after'; // (20 s to finish crossing: the longest is 22 m)
      if (when) for (let i = 0; i < sim.state.count; i++) if (ids.has(sim.crossingNow(i))) on[when]++;
    },
  });
  race.controller.phase = 'idle';
  assert.equal(on.during, 0, JSON.stringify(on));
  assert.ok(on.before > 0 && on.after > 0, JSON.stringify(on));
  assert.equal(r.saw.popIn + r.saw.popOut, 0);
});
