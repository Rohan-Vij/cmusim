// node --test src/render/tests/lampField.test.mjs
// The baked lamp field (lampField.ts): how bright, how far, stopped by walls, and what a wall or a person reads from it.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { bakeLampField, bakeSteps, fieldOn, KIND_NAMES, LAMP_KINDS, lampAt, lampOn, Solids, STREET } from '../lampField.ts';
import { litUse, sportsHours, Use, useOf, useShare } from '../lightHours.ts';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol * Math.abs(b), `${msg ?? ''} ${a} should be about ${b}`);
const flat = () => 0, UP = [0, 1, 0];
const lantern = { x: 0, y: 4.1, z: 0, kind: 'lantern' };

test('a pool: intensity over height squared at the foot, gone at its reach', () => {
  for (const kind of KIND_NAMES.filter((k) => k !== 'sports' && k !== 'wash')) {
    const k = LAMP_KINDS[kind], f = bakeLampField([{ x: 0, y: k.h, z: 0, kind, fx: 0, fz: 1 }], flat, null);
    near(lampAt(f, [0, 0, 0], UP, 1, 1, true)[0], k.cd / k.h ** 2, k.h < 2 ? 0.7 : k.h < 3 ? 0.35 : 0.15, kind);
    assert.equal(lampAt(f, [k.r + 2, 0, 0], UP, 1, 1, true)[0], 0);
  }
  const f = bakeLampField([lantern], flat, null);
  let last = Infinity;
  for (let x = 0; x < 17; x += 0.5) { const e = lampAt(f, [x, 0, 0], UP, 1, 1, true)[0]; assert.ok(e <= last + 1e-3); last = e; }
});

test('a person near a lamp gets its light on the side that faces it', () => {
  const f = bakeLampField([lantern], flat, null);
  for (const d of [3, 5, 8]) {
    const l = [-d, 4.1 - 1.4, 0], r = Math.hypot(...l), lit = lampAt(f, [d, 1.4, 0], [-1, 0, 0])[0], back = lampAt(f, [d, 1.4, 0], [1, 0, 0])[0];
    const edge = 1 - (d / 16) ** 2;
    near(lit, 26 * (d / r) / r ** 2 * edge * edge * 1.1, 0.35, `at ${d} m`);
    assert.equal(back, 0);
  }
});

test('light stops at a building, on the ground and on its far wall', () => {
  const box = [[4, -6], [12, -6], [12, 6], [4, 6]], s = new Solids(-40, -40, 80, 80, [{ outer: box, top: 10 }]);
  const f = bakeLampField([lantern], flat, s);
  assert.ok(lampAt(f, [3, 0, 0], UP, 1, 1, true)[0] > 0.3, 'in front of the wall');
  assert.ok(lampAt(f, [4, 2, 0], [-1, 0, 0])[0] > 0.3, 'the wall that faces it');
  for (const x of [7, 9, 13.5, 15]) assert.equal(lampAt(f, [x, 0, 0], UP, 1, 1, true)[0], 0, `at ${x}`);
  assert.equal(lampAt(f, [12, 2, 0], [1, 0, 0])[0], 0, 'the far wall');
});

test('lamps come on one after the other, sports lights by their own switch', () => {
  assert.equal(lampOn(0, 0.05), 0);
  assert.ok(lampOn(0, 0.2) === 1 && lampOn(1, 0.2) === 0 && lampOn(1, 0.55) === 1);
  assert.equal(fieldOn(1, 1, 0), 0);
  assert.equal(fieldOn(STREET, 1, 0), 1);
  assert.equal(sportsHours(20), 1);
  assert.equal(sportsHours(23.5) + sportsHours(3), 0);
});

test('lit rooms follow the hour without jumps', () => {
  const v = { set(...a) { return a; } };
  for (const u of Object.values(Use)) {
    for (let h = 0; h < 24; h += 0.05) assert.ok(Math.abs(useShare(u, h) - useShare(u, (h + 0.05) % 24)) < 0.06, `use ${u} at ${h}`);
    near(useShare(u, 21), 1, 0.25);
    assert.ok(Math.max(...litUse(17, 1, v)) <= 2);
  }
  assert.ok(useShare(Use.homes, 3) < 0.3 && useShare(Use.office, 3) < useShare(Use.teaching, 23));
  assert.equal(useOf('dormitory'), Use.homes);
  assert.equal(useOf('university', 'Hamburg Hall'), Use.teaching);
});

test('the real campus: quick to bake, small, and dark inside the buildings', () => {
  const read = (p) => JSON.parse(fs.readFileSync(new URL(`../../../public/data/${p}`, import.meta.url), 'utf8'));
  const raw = read('buildings.json'), buildings = raw.buildings ?? raw, objects = read('landscape.json').objects;
  const of = { lamp: ['lantern', 4.1, 0], lamp_double: ['lantern', 4.1, 0], light_post_tall: ['cobra', 9.7, 2.55], utility_pole: ['sodium', 8.3, 2], bollard_light: ['bollard', 0.82, 0],
    lamp_globe: ['globe', 3.6, 0], pendant_lantern: ['lantern', 3.6, 0.64], gooseneck_light: ['gooseneck', 4.7, 1.4], field_light: ['sports', 25, 0.45] };
  const lamps = objects.filter((o) => of[o.type] && o.light !== false).map((o) => {
    const [kind, h, out] = of[o.type], a = (o.heading * Math.PI) / 180, fx = Math.sin(a), fz = -Math.cos(a);
    return { x: o.x + fx * out, y: h, z: -o.y + fz * out, kind, fx, fz };
  });
  const parts = buildings.flatMap((b) => b.parts.filter((p) => p.minHeight < 2.5).map((p) => ({ outer: p.outer, top: p.height, name: b.name })));
  let t = performance.now();
  const solids = new Solids(-920, -320, 1680, 1140, parts), t1 = performance.now() - t;
  t = performance.now();
  const f = bakeLampField(lamps, flat, solids), t2 = performance.now() - t;
  console.log(`${lamps.length} lamps: ${f.w} x ${f.h} texels of ${f.cell.toFixed(2)} m, ${(f.data.length / 1e6).toFixed(1)} MB; walls ${t1.toFixed(0)} ms, bake ${t2.toFixed(0)} ms`);
  assert.ok(f.data.length < 12e6);
  // in slices, as after loading: the same field, and no step long enough to be felt (the median run of each step's three)
  const runs = [0, 1, 2].map(() => {
    const ms = [], steps = bakeSteps(lamps, flat, solids);
    for (;;) { t = performance.now(); const s = steps.next(); ms.push(performance.now() - t); if (s.done) { assert.deepEqual(Buffer.compare(s.value.data, f.data), 0); return ms; } }
  });
  const longest = Math.max(...runs[0].map((_, i) => [runs[0][i], runs[1][i], runs[2][i]].sort((a, b) => a - b)[1]));
  console.log(`${runs[0].length} steps, longest ${longest.toFixed(1)} ms`);
  // (against the whole bake, so a busy machine doesn't fail it: 3 % of the 0.2 s it takes is 6 ms)
  assert.ok(longest < 0.03 * runs[0].reduce((a, b) => a + b, 0), `a step of ${longest.toFixed(1)} ms`);
  // at least 6 m inside a footprint, away from any lamp that itself stands in one, there is no light
  let checked = 0, lit = 0;
  for (const name of ['Purnell Center for the Arts', 'Gates Center for Computer Science', 'Hunt Library']) for (const p of parts.filter((q) => q.name === name)) {
    const xs = p.outer.map((q) => q[0]), ys = p.outer.map((q) => q[1]);
    const deep = (x, z) => [[0, 0], [6, 0], [-6, 0], [0, 6], [0, -6]].every(([a, b]) => solids.roof(x + a, z + b) > 0);
    for (let x = Math.min(...xs); x < Math.max(...xs); x += 2) for (let y = Math.min(...ys); y < Math.max(...ys); y += 2) {
      if (!deep(x, -y) || lamps.some((l) => solids.roof(l.x, l.z) > 0 && Math.hypot(l.x - x, l.z + y) < 12)) continue;
      checked++;
      if (lampAt(f, [x, 0, -y], UP, 1, 1, true)[0] > 0.002) lit++;
    }
  }
  assert.ok(checked > 100, `${checked} places`);
  assert.equal(lit, 0, `${lit} of ${checked} places inside are lit`);
});
