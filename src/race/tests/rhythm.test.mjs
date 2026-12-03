// Stride rhythm and hand-offs (src/race/rhythm.ts, src/race/handoff.ts), Node >= 22.18, no dependencies:
//   node --test src/race/tests/rhythm.test.mjs
// 1. scoring: taps on the beat (perfect / good), off it, mashing (two taps a footfall), and none (missed); mashing is
//    no better than missing; anticipating a footfall a little still counts
// 2. the stride clock: footfalls speed up with the buggy, alternate feet in the run clip's phase
// 3. the default effort is the classic push (bots, remote racers, 'auto' unchanged)
// 4. hand-off zones: course.json `transitions` (gaps between hills pushed through, lane stagger) or HANDOFF_ZONE m
//    centred on the boundaries (t12, t34, t45); grading by thirds; the tracker's holder, effects and a missed hand-off carried to the hill's end
// 5. the stand-in buggy over the course profile: perfect timing beats no input up Hill 1
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Course } from '../core.ts';
import { BuggySim, BotDriver, PUSHER, pushAt, pusherForce, pusherOn } from '../physics.ts';
import { cadence, CADENCE, DEFAULT_EFFORT, FOOTFALL_PHASE, pusherForm, RHYTHM, RhythmMeter, StrideClock, windowFor, isBeat } from '../rhythm.ts';
import { gradeHandoff, HANDOFF, HANDOFF_ZONE, HandoffTracker, handoffZones, zonesForLane } from '../handoff.ts';

const data = JSON.parse(readFileSync(new URL('../../../data/race/course.json', import.meta.url), 'utf8'));
const course = new Course(data);
/** course.json's transition zones (data/race/RESEARCH.md "Transition-zone lines"): Hill 1 -> 2, 3 -> 4, 4 -> 5 */
const T = Object.fromEntries(data.transitions.map((t) => [t.id, t]));
/**
 * the course without `transitions` (the boundary-centred fallback): each hill runs on to the middle of the zone,
 * where the next one starts, so the hills meet
 */
const fallback = new Course({
  ...data,
  transitions: undefined,
  sections: data.sections.map((s) => {
    const mid = (t) => (t.from + t.to) / 2;
    const meet = { hill1: { to: mid(T.t12) }, hill2: { from: mid(T.t12) }, hill3: { to: mid(T.t34) }, hill4: { from: mid(T.t34), to: mid(T.t45) }, hill5: { from: mid(T.t45) } }[s.id];
    return { ...s, ...(meet ?? {}) };
  }),
});
/** the course as built: the researched transition zones and hill boundaries, a gap between the hills */
const research = course;
const I = 0.4; // footfall interval used by the scoring tests (s)

/** n footfalls every I s from t0; tap(k, F) gives the taps (s) for footfall k at time F */
function play(n, tap, m = new RhythmMeter()) {
  const grades = [];
  for (let k = 0; k < n; k++) {
    const F = 1 + k * I;
    // taps before this footfall are already in; taps after it come before the next footfall
    const taps = tap(k, F).sort((a, b) => a - b);
    for (const t of taps.filter((t) => t < F)) m.tap(t);
    const before = m.lastAt;
    m.footfall(F, I);
    if (m.lastAt !== before) grades.push(m.lastGrade);
    for (const t of taps.filter((t) => t >= F)) m.tap(t);
  }
  m.end(1 + n * I);
  grades.push(m.lastGrade);
  return { m, grades };
}

test('scoring: on the beat is perfect (or good a little off), and pushes harder than the default', () => {
  const p = play(20, (k, F) => [F + (k % 2 ? 0.02 : -0.03)]);
  assert.ok(p.grades.every((g) => g === 'perfect'), p.grades.join());
  assert.equal(p.m.perfects, 20);
  assert.equal(p.m.streak, 20);
  assert.ok(p.m.effort > 1.09 && p.m.effort <= RHYTHM.top, `effort ${p.m.effort}`);
  const g = play(20, (k, F) => [F + 0.11]);
  assert.ok(g.grades.every((x) => x === 'good'), g.grades.join());
  assert.ok(Math.abs(g.m.effort - RHYTHM.good) < 0.01 && g.m.effort > DEFAULT_EFFORT, `effort ${g.m.effort}`);
  // the window's edge
  const W = windowFor(I);
  assert.equal(play(1, (k, F) => [F + W - 0.005]).grades[0], 'good');
  assert.equal(play(1, (k, F) => [F - W + 0.005]).grades[0], 'good');
  assert.equal(play(1, (k, F) => [F + W + 0.01]).grades[0], 'off');
  // one tap a stride: +-0.15 s on the beat (+-0.07 perfect) from standing to a sprint, about half the cycle at a sprint
  for (const v of [0, 4, 20]) {
    const iv = StrideClock.beatInterval(v);
    assert.ok(windowFor(iv) >= 0.149 && windowFor(iv) <= 0.3 * iv + 1e-9, `v ${v}: window ${windowFor(iv)} of ${iv}`);
  }
});

test('scoring: off-beat taps and no taps drop the push to the floor', () => {
  const off = play(20, (k, F) => [F + I / 2 - 0.01]);
  assert.ok(off.grades.every((g) => g === 'off'), off.grades.join());
  const miss = play(20, () => []);
  assert.ok(miss.grades.every((g) => g === 'miss'), miss.grades.join());
  for (const r of [off, miss]) {
    assert.ok(Math.abs(r.m.effort - RHYTHM.floor) < 0.01, `effort ${r.m.effort}`);
    assert.ok(RHYTHM.floor >= 0.55 && RHYTHM.floor <= 0.65);
    assert.equal(r.m.streak, 0);
    assert.equal(r.m.missStreak, 20);
  }
  assert.ok(pusherForm(miss.m) <= -1 + 1e-9, 'a run of misses: the pusher loses their stride');
});

test('scoring: mashing (two or more taps a footfall, one of them on the beat) is no better than missing', () => {
  const mash = play(20, (k, F) => [F, F + 0.12]);
  assert.ok(mash.grades.every((g) => g === 'off'), mash.grades.join());
  const fast = play(20, (k, F) => [F - 0.15, F - 0.075, F, F + 0.075, F + 0.15]);
  assert.ok(fast.grades.every((g) => g === 'off'), fast.grades.join());
  const miss = play(20, () => []);
  assert.ok(mash.m.effort <= miss.m.effort + 1e-12 && fast.m.effort <= miss.m.effort + 1e-12, `mash ${mash.m.effort} fast ${fast.m.effort} miss ${miss.m.effort}`);
  // a double tap right on the beat: still off
  assert.equal(play(1, (k, F) => [F - 0.01, F + 0.01]).grades[0], 'off');
});

test('scoring: recovering from misses, streaks, form', () => {
  const m = new RhythmMeter();
  play(6, () => [], m);
  assert.ok(m.effort < 0.7);
  const r = play(12, (k, F) => [F], m);
  assert.ok(r.m.effort > 1.08, `back up to ${r.m.effort}`);
  assert.equal(r.m.best, 12);
  assert.ok(pusherForm(r.m) > 0.9, 'a long streak: the pusher drives hard');
});

test('stride clock: cadence scales with speed; footfalls alternate feet at the run clip footfall phase', () => {
  assert.equal(cadence(0), CADENCE.base);
  assert.ok(cadence(4) > cadence(1) && cadence(8.2) <= CADENCE.max && cadence(20) === CADENCE.max);
  assert.ok(Math.abs(StrideClock.interval(0) - 1 / CADENCE.base) < 1e-9);
  const c = new StrideClock();
  let n = 0, t = 0, last = -1, gaps = [];
  for (let i = 0; i < 600; i++) {
    const ago = c.advance(1 / 60, 0);
    t += 1 / 60;
    if (ago >= 0) {
      if (last >= 0) gaps.push(t - ago - last);
      last = t - ago;
      n++;
      // at a footfall the clip is at a foot's footfall phase
      const ph = (Math.floor(c.step) / 2 + FOOTFALL_PHASE) % 1;
      assert.ok(Math.abs(ph - FOOTFALL_PHASE) < 1e-9 || Math.abs(ph - ((FOOTFALL_PHASE + 0.5) % 1)) < 1e-9);
    }
  }
  assert.equal(n, Math.floor(10 * CADENCE.base));
  assert.ok(gaps.every((g) => Math.abs(g - 1 / CADENCE.base) < 1e-6), 'evenly spaced');
  // faster at speed
  const f = new StrideClock();
  let nf = 0;
  for (let i = 0; i < 600; i++) if (f.advance(1 / 60, 8) >= 0) nf++;
  assert.ok(nf > 1.8 * n, `${nf} footfalls at 8 m/s vs ${n} from standing`);
});

test('the default effort is the classic push', () => {
  for (const v of [0, 2, 5, 7, 8, 8.2, 9]) assert.equal(pushAt(v, DEFAULT_EFFORT), Math.max(0, Math.min(PUSHER.force, (PUSHER.speed - v) * 260)));
  assert.equal(pusherForce(course, 60, 3), pushAt(3));
  assert.ok(pushAt(3, RHYTHM.top) > pushAt(3) && pushAt(3, RHYTHM.floor) < 0.65 * pushAt(3));
  assert.ok(pushAt(8, RHYTHM.top) > pushAt(8), 'and the pusher can run a little faster');
});

test('hand-off zones without `transitions`: 45 ft, centred on the hill-to-hill boundaries', () => {
  const z = handoffZones(fallback);
  assert.deepEqual(z.map((x) => `${x.id}:${x.from}>${x.to}`), ['t12:hill1>hill2', 't34:hill3>hill4', 't45:hill4>hill5']);
  const sec = (id) => fallback.data.sections.find((s) => s.id === id);
  assert.equal(HANDOFF_ZONE, 13.72);
  for (const x of z) {
    assert.equal(x.at, sec(x.to).from);
    assert.ok(Math.abs(x.length - HANDOFF_ZONE) < 1e-9 && Math.abs(x.b - x.a - HANDOFF_ZONE) < 1e-9);
    assert.equal(x.end, sec(x.to).to);
    assert.equal(x.lane, 0);
  }
});

test('hand-off zones from course.json `transitions` (data/race/RESEARCH.md), with a gap between the hills', () => {
  const z = handoffZones(research);
  assert.deepEqual(z.map((x) => [x.id, x.from, x.to, x.a, x.b]), [
    ['t12', 'hill1', 'hill2', T.t12.from, T.t12.to], ['t34', 'hill3', 'hill4', T.t34.from, T.t34.to], ['t45', 'hill4', 'hill5', T.t45.from, T.t45.to]]);
  // where the brief puts them: its s values are on a line whose start was at 6.0 (data/race/RESEARCH.md)
  const brief = (v) => v - 6.0 + data.start;
  for (const [id, a, b] of [['t12', 117.2, 130.9], ['t34', 1066.7, 1080.4], ['t45', 1204.5, 1218.2]]) {
    assert.ok(Math.abs(T[id].from - brief(a)) < 0.3 && Math.abs(T[id].to - brief(b)) < 0.3, `${id} ${T[id].from}-${T[id].to} (brief ${brief(a)}-${brief(b)})`);
  }
  for (const x of z) assert.ok(Math.abs(x.length - HANDOFF_ZONE) < 0.11, `${x.id} is 45 ft long`);
  const sec = (id) => data.sections.find((s) => s.id === id);
  assert.equal(sec('hill1').to, T.t12.from);
  assert.equal(sec('hill2').from, T.t12.to);
  assert.equal(z[1].end, sec('hill4').to, 'a tired Hill 3 pusher carries on to the end of Hill 4');
  // staggered lanes: Lane 2 +1.83 m, Lane 3 +3.66 m
  assert.equal(z[0].lane, 1.83);
  const l3 = zonesForLane(z, 2);
  assert.ok(Math.abs(l3[0].a - (T.t12.from + 3.66)) < 1e-9 && Math.abs(l3[0].b - (T.t12.to + 3.66)) < 1e-9 && l3[1].a === T.t34.from);
  const h = new HandoffTracker(z);
  h.setLane(1);
  assert.ok(Math.abs(h.zones[0].a - (T.t12.from + 1.83)) < 1e-9);
  // the pushers push all through each zone, gap included, and not in the free roll
  const into = (t, u) => t.from + u * (t.to - t.from);
  for (const s of [into(T.t12, 0.02), into(T.t12, 0.5), into(T.t12, 0.97), into(T.t34, 0.3), into(T.t45, 0.4)]) assert.ok(pusherOn(research, s, 6), `push at ${s}`);
  const gap = into(T.t12, 0.5);
  assert.equal(research.sectionAt(gap)?.kind ?? null, null, 'the gap is in no section');
  assert.ok(!pusherOn(research, 400, 10));
  // the old pusher keeps the bar in the gap until the press; the swap at the press
  const mid = h.zones[0].at;
  h.update(mid);
  assert.equal(h.holder(mid), 'hill1');
  assert.equal(h.press(mid, 3).grade, 'perfect');
  assert.equal(h.holder(mid + 0.5), 'hill2');
});

test('hand-off grading: middle third perfect, then good, the ends fumbled, outside nothing', () => {
  const [z] = handoffZones(fallback);
  const at = (u) => z.a + u * z.length;
  assert.equal(gradeHandoff(z, at(0.5)), 'perfect');
  assert.equal(gradeHandoff(z, at(0.34)), 'perfect');
  assert.equal(gradeHandoff(z, at(0.66)), 'perfect');
  assert.equal(gradeHandoff(z, at(0.25)), 'good');
  assert.equal(gradeHandoff(z, at(0.8)), 'good');
  assert.equal(gradeHandoff(z, at(0.1)), 'early');
  assert.equal(gradeHandoff(z, at(0.95)), 'late');
  assert.equal(gradeHandoff(z, z.a - 0.1), null);
  assert.equal(gradeHandoff(z, z.b + 0.1), null);
});

test('hand-off tracker: who has the bar, the boost, the fumble and a missed hand-off', () => {
  const zones = handoffZones(fallback);
  const h = new HandoffTracker(zones);
  const [z1, z3, z4] = zones;
  // approaching Hill 2: the usual rule, then the old pusher holds the bar in the zone until the press
  assert.equal(h.holder(z1.a - 5), null);
  assert.equal(h.update(z1.a + 1), null);
  assert.equal(h.holder(z1.a + 1), 'hill1');
  assert.equal(h.press(z1.a - 1, 10), null, 'not before the zone');
  const e = h.press(z1.at, 10);
  assert.deepEqual([e.zone.id, e.grade], ['t12', 'perfect']);
  assert.equal(h.holder(z1.at + 1), 'hill2', 'the swap happens at the press');
  assert.equal(h.press(z1.at + 1, 10.1), null, 'once per zone');
  assert.equal(h.mul(10.5), HANDOFF.boost);
  assert.equal(h.mul(10 + HANDOFF.boostS + 0.01), 1);
  assert.equal(h.update(z1.b + 0.5), null, 'a hand-off made: no miss');
  // Hill 3 -> 4 early: a fumble
  h.update(z3.a + 0.5);
  assert.equal(h.press(z3.a + 0.5, 50).grade, 'early');
  assert.equal(h.mul(50.2), HANDOFF.fumble);
  assert.ok(h.fumbling(50.2));
  assert.equal(h.mul(50 + HANDOFF.fumbleS + 0.01), 1);
  h.update(z3.b + 1);
  // Hill 4 -> 5 missed: the Hill 4 pusher carries on, tired, to the finish; the Hill 5 pusher drops away
  h.update(z4.a + 1);
  const m = h.update(z4.b + 0.2);
  assert.deepEqual([m.zone.id, m.grade], ['t45', 'missed']);
  assert.equal(h.holder(z4.b + 5), 'hill4');
  assert.equal(h.dropped, 'hill5');
  assert.equal(h.mul(60), HANDOFF.tired);
  assert.deepEqual(h.results, ['perfect', 'early', 'missed']);
});

test('hand-off tracker: a miss carries on into the next zone, and a press there still swaps', () => {
  const zones = handoffZones(fallback);
  const [, z3, z4] = zones;
  const h = new HandoffTracker(zones);
  h.seek(z3.a - 20);
  assert.deepEqual(h.results, [null, null, null], 'a jump skips the zones behind');
  h.update(z3.a + 1);
  assert.equal(h.update(z3.b + 0.1).grade, 'missed');
  assert.equal(h.holder(z3.b + 10), 'hill3');
  assert.equal(h.dropped, 'hill4');
  // the tired Hill 3 pusher reaches the Hill 4 -> 5 zone (the end of Hill 4 is in its middle): still theirs
  h.update(z4.at + 0.5);
  assert.equal(h.holder(z4.at + 0.5), 'hill3');
  assert.equal(h.mul(1), HANDOFF.tired);
  assert.equal(h.press(z4.at + 0.5, 1).grade, 'perfect');
  assert.equal(h.holder(z4.at + 1), 'hill5');
  assert.equal(h.carry, null);
  assert.equal(h.mul(1.2), HANDOFF.boost);
});

/** the course profile as the ground (as in phases.test.mjs) */
function profileGround(course) {
  let hint = -1;
  return (x, y) => {
    const p = course.project(x, y, hint, 40);
    hint = p.s;
    return course.sample(p.s).z;
  };
}

/** Hill 1 with the stand-in buggy: the bot steers, the pushes are timed by `tapper` (null = no input, 'auto' = the default effort) */
function hill1(course, tapper) {
  const b = new BuggySim(profileGround(course));
  const slot = course.gridSlot(0);
  b.place(slot.x, slot.y, slot.heading);
  const bot = new BotDriver(course, 0);
  const clock = new StrideClock(), m = new RhythmMeter();
  const hill2 = course.data.sections.find((s) => s.id === 'hill2').from;
  const dt = 1 / 60;
  let t = 0, tStart = null;
  while (t < 60) {
    const inp = bot.drive(b);
    const s = bot.s;
    const ago = clock.advance(dt, b.v);
    if (ago >= 0 && isBeat(Math.floor(clock.step))) {
      m.footfall(t + dt - ago, StrideClock.beatInterval(b.v));
      if (typeof tapper === 'function') m.tap(t + dt - ago + tapper());
    }
    inp.push = s < course.start + 1 ? PUSHER.force : pusherForce(course, s, b.v, tapper === 'auto' ? DEFAULT_EFFORT : m.effort);
    b.step(dt, inp);
    t += dt;
    if (tStart == null && bot.s >= course.start) tStart = t;
    if (bot.s >= hill2) return { time: t - (tStart ?? 0), effort: m.effort, m };
  }
  return { time: Infinity, effort: m.effort, m };
}

for (const [name, course] of [['boundary zones', fallback], ['researched zones, a gap between the hills', research]]) test(`up Hill 1 (${name}): perfect timing beats the default effort, which beats no input`, () => {
  const perfect = hill1(course, () => 0.01);
  const none = hill1(course, null);
  const auto = hill1(course, 'auto');
  assert.ok(perfect.m.perfects > 6 && perfect.m.misses === 0, `${perfect.m.perfects} perfect`);
  assert.ok(none.m.misses > 6 && none.m.perfects === 0);
  assert.ok(perfect.time < auto.time && auto.time < none.time - 0.75, `Hill 1: perfect ${perfect.time.toFixed(2)} s, default ${auto.time.toFixed(2)} s, no input ${none.time.toFixed(2)} s`);
  console.log(`Hill 1 (${name}): perfect ${perfect.time.toFixed(2)} s, default effort ${auto.time.toFixed(2)} s, no input ${none.time.toFixed(2)} s (effort ${perfect.effort.toFixed(2)} / ${none.effort.toFixed(2)})`);
});
