// Race phases and callouts (src/race/phases.ts), Node >= 22.18, no dependencies:
//   node --test src/race/tests/phases.test.mjs
// 1. the phase list comes from the course definition, in race order, with the Chute's turn-in before its apex
// 2. a bot time trial over the course profile at 1/60 s: every phase begins exactly once, within a step of its
//    boundary (+ the hysteresis), in order
// 3. jitter: progress oscillating around each boundary (checkpoint noise, rolling back) never fires a phase twice
// 4. a detour far off the line fires nothing until the racer is back; then the missed phases follow in order
// 5. the guide's chevrons stay inside the kerb-free corridor (COURSE_KERB_FREE) on the whole course
// 6. the street race's guide: flat, few on a straight, a sign over each turn that points the way it goes
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Course, COURSE_KERB_FREE } from '../core.ts';
import { PhaseTracker, racePhases, chuteTurnIn, FINAL_PUSH, PHASE_HYSTERESIS, PHASE_NEAR } from '../phases.ts';
import { BuggySim, BotDriver, PUSHER } from '../physics.ts';

const course = new Course(JSON.parse(readFileSync(new URL('../../../data/race/course.json', import.meta.url), 'utf8')));
const phases = racePhases(course);

function profileGround() {
  let hint = -1;
  return (x, y) => {
    const p = course.project(x, y, hint, 40);
    hint = p.s;
    return course.sample(p.s).z;
  };
}

test('phase list: from the course data, in race order', () => {
  assert.deepEqual(phases.map((p) => p.id), ['hill1', 'hill2', 'freeroll', 'chuteflag', 'chute', 'rollout', 'hill3', 'hill4', 'hill5', 'final']);
  assert.deepEqual(phases.map((p) => p.title), ['START', 'HILL 2', 'FREE ROLL', 'CHUTE AHEAD', 'THE CHUTE', 'ROLLOUT', 'HILL 3', 'HILL 4', 'HILL 5', 'FINAL PUSH']);
  const sec = (id) => course.data.sections.find((s) => s.id === id);
  for (const id of ['hill2', 'freeroll', 'hill3', 'hill4', 'hill5']) assert.equal(phases.find((p) => p.id === id).at, sec(id).from, id);
  assert.equal(phases.find((p) => p.id === 'chuteflag').at, course.data.chute.flag);
  assert.equal(phases.find((p) => p.id === 'rollout').at, course.data.chute.window0);
  const fin = phases.find((p) => p.id === 'final');
  assert.equal(fin.at, course.finish - FINAL_PUSH);
  assert.ok(fin.at > course.data.sections.find((s) => s.id === 'hill5').from, 'the final push is the end of Hill 5');
  const turnIn = chuteTurnIn(course);
  assert.ok(turnIn > course.data.chute.flag && turnIn < course.data.chute.apex, `turn-in ${turnIn}`);
  assert.ok(course.data.chute.apex - turnIn < 30, `turn-in ${turnIn} is near the apex ${course.data.chute.apex}`);
  // the Chute is a right turn (negative curvature) at the apex
  assert.ok(course.curvature(course.data.chute.apex) < -0.02);
  for (let i = 1; i < phases.length; i++) assert.ok(phases[i].at > phases[i - 1].at);
});

test('bot time trial: each phase begins once, at its boundary, in order', () => {
  const dt = 1 / 60;
  const b = new BuggySim(profileGround());
  const slot = course.gridSlot(0);
  b.place(slot.x, slot.y, slot.heading);
  const bot = new BotDriver(course, 0);
  const tr = new PhaseTracker(phases);
  const fired = [];
  let t = 0, s = slot.s, maxStep = 0;
  tr.go();
  fired.push({ id: tr.current.id, s });
  while (t < 400 && s < course.finish + 2) {
    const inp = bot.drive(b);
    if (bot.s < course.start + 1) inp.push = Math.max(inp.push, PUSHER.force);
    b.step(dt, inp);
    t += dt;
    const pr = course.project(b.x, b.y, s);
    maxStep = Math.max(maxStep, pr.s - s);
    s = pr.s;
    for (const ph of tr.update(s, pr.d - course.sample(s).w / 2)) fired.push({ id: ph.id, s });
  }
  assert.ok(s >= course.finish, `reached the finish (s ${s.toFixed(1)} after ${t.toFixed(1)} s)`);
  assert.deepEqual(fired.map((f) => f.id), phases.map((p) => p.id), 'every phase once, in order');
  for (const f of fired.slice(1)) {
    const at = phases.find((p) => p.id === f.id).at;
    assert.ok(f.s >= at + PHASE_HYSTERESIS && f.s <= at + PHASE_HYSTERESIS + maxStep + 1e-6, `${f.id} at ${f.s.toFixed(2)} (boundary ${at})`);
  }
});

test('jitter around every boundary fires each phase once', () => {
  const tr = new PhaseTracker(phases);
  tr.go();
  const fired = [];
  for (const ph of phases.slice(1)) {
    // creep up to the boundary, then wobble ±3 m around it (and over the hysteresis) a few dozen times
    for (let k = 0; k < 40; k++) {
      const s = ph.at + Math.sin(k * 1.7) * 3 + (k > 20 ? PHASE_HYSTERESIS : 0);
      for (const f of tr.update(s, 0)) fired.push(f.id);
    }
    // and roll back 15 m and forward again
    for (const s of [ph.at - 15, ph.at + 5]) for (const f of tr.update(s, 0)) fired.push(f.id);
  }
  assert.deepEqual(fired, phases.slice(1).map((p) => p.id));
});

test('off the course: nothing fires until back near the line, then the missed phases in order', () => {
  const tr = new PhaseTracker(phases);
  tr.go();
  assert.deepEqual(tr.update(300, PHASE_NEAR + 5), [], 'far off the road');
  assert.deepEqual(tr.update(300, 0).map((p) => p.id), ['hill2', 'freeroll']);
  assert.equal(tr.current.id, 'freeroll');
  // before the go nothing fires
  const t2 = new PhaseTracker(phases);
  assert.deepEqual(t2.update(500, 0), []);
  t2.seek(900);
  assert.equal(t2.current.id, 'chute');
});

test('chevrons follow the line inside the kerb-free corridor', async () => {
  const { CHEVRON_HALF_WIDTH } = await import('../guide.ts');
  // the chevrons are centred on the line: their arms reach CHEVRON_HALF_WIDTH to each side
  assert.ok(CHEVRON_HALF_WIDTH < COURSE_KERB_FREE, `${CHEVRON_HALF_WIDTH} m arms inside the ${COURSE_KERB_FREE} m corridor`);
  let minW = Infinity;
  for (let s = course.start; s <= course.finish; s += 1) minW = Math.min(minW, course.sample(s).w);
  assert.ok(CHEVRON_HALF_WIDTH < minW / 2, `inside the narrowest road (${minW} m)`);
});

test('rollout marks: Porter Hall windows, then the stairs', async () => {
  const { rolloutMark } = await import('../phases.ts');
  const { window0, window1, windowPitch } = course.data.chute;
  assert.equal(rolloutMark(course, window0 - 1), null, 'before Window 0');
  assert.equal(rolloutMark(course, window0), 'Window 0');
  assert.equal(rolloutMark(course, window1 + 0.1), 'Window 1');
  // the brief's Window 4 and Window 7 (data/race/RESEARCH.md "Section 5"), on a line whose start was at 6.0
  const brief = (v) => v - 6.0 + course.start;
  assert.equal(rolloutMark(course, brief(1009.0) + 0.3), 'Window 4');
  assert.equal(rolloutMark(course, brief(1019.8) + 0.3), 'Window 7');
  assert.equal(rolloutMark(course, window1 + windowPitch * 10 + 0.1), 'Window 11');
  assert.equal(rolloutMark(course, course.data.marks.porterSpine), 'the stairs');
  assert.equal(rolloutMark(course, course.data.marks.porterSpine + 20), null);
});

test('lanes: three 7 ft lanes, Lane 1 on the right, staggered starts, the grid behind its own lines', () => {
  const L = course.data.lanes;
  assert.equal(L.start.length, 3);
  for (let k = 1; k < 3; k++) assert.ok(Math.abs(L.start[k] - L.start[k - 1] - 1.83) < 0.06, 'staggered 6 ft');
  assert.equal(L.start[0], course.start);
  // the lanes fit the road on Tech St: Lane 1's right edge 6 ft 6 in from the right curb
  const s0 = course.start + 20, w = course.sample(s0).w;
  assert.ok(Math.abs(course.laneLat(0, s0, true) - (-w / 2 + 1.98)) < 0.02);
  assert.ok(course.laneLat(3, s0, true) <= w / 2 + 1e-6, 'Lane 3 inside the road');
  const gates = course.gates;
  assert.equal(gates[0].id, 'start');
  for (let k = 0; k < 6; k++) {
    const g = course.gridSlot(k), lane = k % 3;
    const p = course.project(g.x, g.y);
    assert.ok(g.s < L.start[lane] && g.s > L.start[lane] - 15, `slot ${k} behind its line`);
    assert.ok(Math.abs(p.lat - course.laneLat(lane, g.s)) < 0.05, `slot ${k} in Lane ${lane + 1}`);
    // every grid slot is behind the start gate (it's crossed after the go)
    assert.ok(g.s < gates[0].s, `slot ${k} behind the start gate`);
  }
  assert.ok(course.laneLat(0, course.start) < course.laneLat(2, course.start), 'Lane 1 right of Lane 3');
});

test('street race guide: lies on the road, thins out on straights, points each turn the right way', async () => {
  globalThis.addEventListener ??= () => {};
  globalThis.removeEventListener ??= () => {};
  const { buildGuide, findBends, PAINT_FAR } = await import('../guide.ts');
  const c = new Course(JSON.parse(readFileSync(new URL('../../../data/race/street_course.json', import.meta.url), 'utf8')));
  const turns = findBends(c).filter((b) => Math.abs(b.turn) > 0.6);
  assert.ok(turns.length >= 8 && turns.length <= 14, `${turns.length} turns`);
  const g = buildGuide(c, () => 0, 'paint'), signs = g.group.getObjectByName('race-guide:signs'), chev = g.group.getObjectByName('race-guide:chevrons');
  g.setVisible(true);
  chev.geometry.computeBoundingBox();
  assert.ok(chev.geometry.boundingBox.max.y - chev.geometry.boundingBox.min.y < 1e-6, 'flat');
  for (const b of turns) {
    g.update(b.from - 40, 1, 0);
    assert.ok(signs.count >= 3);
    const near = g.chevrons.length, m = signs.instanceMatrix.array;
    assert.ok(near >= 6 && g.chevrons.every((q) => q.s - (b.from - 40) <= PAINT_FAR && q.fade <= 0.6));
    // the first sign's chevrons point (+Z of each) to the side the road goes; all of it over 3.5 m up
    const p = c.sample(b.from), right = m[8] * p.ty + m[10] * p.tx;
    assert.ok(b.turn < 0 ? right > 0.99 : right < -0.99, `turn at ${b.from}`);
    assert.ok(m[13] - 0.75 > 3.5);
  }
  // Fifth Ave: a straight
  g.update(1450, 3, 0);
  assert.equal(signs.count, 0);
  assert.ok(g.chevrons.length <= 4, `${g.chevrons.length} on a straight`);
  g.dispose();
});
