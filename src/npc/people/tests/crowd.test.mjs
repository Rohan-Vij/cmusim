// node --test src/npc/people/tests/crowd.test.mjs   (about a minute: 10 simulated minutes at three busy places)
// Nobody walks through anybody, within 100 m of the camera (beyond 120 m nobody makes room), and everybody stands on the floor the player stands on.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ACT, ENV, Floors, MODE, realCampus, run } from './world.mjs';

/** the clips there are today (Rocketbox) */
const CLIPS = ['walk', 'jog', 'stand', 'talk', 'phone', 'sit', 'eat', 'wave', 'umbrella'];
const SEATED = new Set([ACT.sit, ACT.sitLaptop, ACT.eat, ACT.sitGround, ACT.lie]), MOVING_IN = new Set([MODE.settle, MODE.rise]);
const places = { 'the quad': [125, -245], 'the Cut': [195, -150], 'the arcade': [178, -190] };

if (realCampus()) for (const [name, center] of Object.entries(places)) test(`10 minutes at ${name}, class change before noon: no two bodies within 0.35 m`, () => {
  const world = realCampus(), bad = [];
  world.center = center;
  let joggers = 0;
  const r = run(world, {
    seconds: 600, activities: CLIPS, env: (t) => ENV({ hour: 11.78 + t / 3600, month: 9, day: 16, weekday: 3, tempC: 21 }),
    onStep(sim, t, k) {
      if (k & 1) return;
      const s = sim.state, cells = new Map(), out = (i) => SEATED.has(s.activity[i]) || MOVING_IN.has(sim.mode[i]);
      for (let i = 0; i < s.count; i++) {
        if (s.activity[i] === ACT.jog) joggers++;
        if (out(i) || Math.hypot(s.x[i] - center[0], s.z[i] + center[1]) > 100) continue;
        const cx = Math.floor(s.x[i]), cy = Math.floor(s.z[i]);
        for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const j of cells.get((cx + a) * 65536 + cy + b) ?? []) {
          const d = Math.hypot(s.x[i] - s.x[j], s.z[i] - s.z[j]);
          if (d < 0.35 && Math.abs(s.y[i] - s.y[j]) < 1.6) bad.push([t.toFixed(1), d.toFixed(2), s.x[i].toFixed(1), (-s.z[i]).toFixed(1), sim.mode[i], sim.mode[j]].join(' '));
        }
        const key = cx * 65536 + cy;
        cells.get(key)?.push(i) ?? cells.set(key, [i]);
      }
    },
  });
  assert.equal(bad.length, 0, `${bad.length} samples, first ${bad.slice(0, 5).join(' | ')}`);
  assert.ok(joggers > 1000, `joggers among them: ${joggers}`);
  assert.equal(r.saw.stuckAgents.size, 0, 'nobody is left standing in a jam');
});

test('floors: the model floor over the ground, none under a canopy, a few rays a frame', () => {
  let casts = 0;
  const slab = (x) => x > 0 && x < 10;                       // a slab 0.4 m up, and a canopy at 3 m
  const ctx = { ground: (x) => x * 0.01, floor: (x, y, top, reach) => { casts++; return slab(x) && 0.4 <= top && 0.4 >= top - reach ? 0.4 : NaN; } };
  const square = (a, b, model) => ({ model, parts: [{ outer: [[a, a], [b, a], [b, b], [a, b]] }] });
  const f = new Floors(ctx, [square(0, 10, 'm.glb'), square(500, 510)]);
  f.tick(0.016);
  const near = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-6, `${what}: ${a}, expected ${b}`);
  near(f.at(5, 5, 0.05, 0), 0.4, 'on the slab');
  near(f.at(5, 5, 0.4, 0.35), 0.4, 'the same from up on it');
  assert.equal(casts, 1, 'remembered');
  assert.equal(f.at(-2, 5, 0, 0.3), -0.02, 'beside the slab the ground');
  assert.equal(f.at(505, 505, 5, 0), 5.05, 'no model: no ray');
  assert.equal(casts, 2);
  for (let k = 0; k < 30; k++) f.at(1 + k * 0.25, 1, 0, 0);
  assert.ok(casts <= f.budget, `${casts} rays in one frame`);
  assert.ok(Math.abs(f.at(8.9, 1, 0.4, 0.31) - 0.399) < 1e-6, 'no ray left: as high over the ground as before');
});
