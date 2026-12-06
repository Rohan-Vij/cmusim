// The simpler pushed controls (src/race/assist.ts, handoff.ts gradeBeatHandoff, rhythm.ts beatOffset, physics.ts
// driverPush), in Node:
//
//   node --test src/race/tests/assist.test.mjs
//
// 1. a tap is graded at once against the nearest beat (beatOffset)
// 2. the hand-off is a stride: an on-beat tap on a beat that lands in the zone's green hands off (perfect / good);
//    off-beat taps and beats outside the green are only strides
// 3. the steering help: hands off the wheel, pushed up Hill 1 and Hill 2 and through the turns at the top of Tech St,
//    the buggy stays on the road with the help and leaves it without; the racer can still steer over it
// 4. the racer's shove: as strong as reverse, gone at 15 mph
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Course } from '../core.ts';
import { BuggySim, BUGGY, DRIVER_PUSH, driverPush, PUSHER, pusherForce } from '../physics.ts';
import { BEAT_STEPS, beatOffset, cadence, perfectFor, windowFor } from '../rhythm.ts';
import { gradeBeatHandoff, HANDOFF_GREEN, handoffZones } from '../handoff.ts';
import { assistSteer, SteerAssist } from '../assist.ts';

const data = JSON.parse(readFileSync(new URL('../../../data/race/course.json', import.meta.url), 'utf8'));
const course = new Course(data);

test('beatOffset: signed time to the nearest beat', () => {
  const v = 5, rate = cadence(v);
  assert.equal(beatOffset(3 * BEAT_STEPS, v), 0);
  assert.ok(Math.abs(beatOffset(3 * BEAT_STEPS + 0.3, v) - 0.3 / rate) < 1e-9, 'just after a beat: +');
  assert.ok(Math.abs(beatOffset(3 * BEAT_STEPS - 0.3, v) + 0.3 / rate) < 1e-9, 'just before a beat: -');
  // halfway between two beats: the earlier one (ties go back)
  assert.ok(beatOffset(3 * BEAT_STEPS + BEAT_STEPS / 2, v) > 0);
});

test('the hand-off is a stride: an on-beat tap on a green beat hands off, graded by its timing', () => {
  const z = handoffZones(course)[0];
  const iv = 1, P = perfectFor(iv), W = windowFor(iv);
  const at = (u) => z.a + u * z.length;
  const mid = (HANDOFF_GREEN[0] + HANDOFF_GREEN[1]) / 2;
  assert.equal(gradeBeatHandoff(z, at(mid), 0.01, P, W), 'perfect');
  assert.equal(gradeBeatHandoff(z, at(mid), -(P + W) / 2, P, W), 'good');
  assert.equal(gradeBeatHandoff(z, at(mid), W * 1.5, P, W), null, 'off the beat: only a stride');
  assert.equal(gradeBeatHandoff(z, at(HANDOFF_GREEN[0] - 0.05), 0, P, W), null, 'a beat before the green');
  assert.equal(gradeBeatHandoff(z, at(HANDOFF_GREEN[1] + 0.05), 0, P, W), null, 'a beat after the green');
  assert.equal(gradeBeatHandoff(z, at(HANDOFF_GREEN[0] + 0.01), 0, P, W), 'perfect', 'the green\'s first line');
});

/** the course profile as the ground (as in rhythm.test.mjs) */
function profileGround(c) {
  let hint = -1;
  return (x, y) => { const p = c.project(x, y, hint, 40); hint = p.s; return c.sample(p.s).z; };
}

/**
 * The stand-in buggy pushed (default effort) from the grid to the free roll with the racer's hands off the wheel
 * (`player` steering, default none), with or without the help. Returns the worst distance beyond the road's edge (m).
 */
function pushedRun({ help, player = () => 0, lane = 1 }) {
  const b = new BuggySim(profileGround(course));
  const slot = course.gridSlot(lane);
  b.place(slot.x, slot.y, slot.heading);
  const a = new SteerAssist();
  const end = course.data.sections.find((s) => s.id === 'freeroll').from;
  const dt = 1 / 60;
  let s = course.start - 2, worst = -Infinity, t = 0, lat0 = null;
  while (t < 90 && s < end) {
    const p = course.project(b.x, b.y, s);
    s = p.s;
    lat0 ??= p.lat;
    const w = course.sample(s).w;
    if (s > course.start + 5) worst = Math.max(worst, p.d - w / 2);
    const fx = Math.sin(b.heading), fy = Math.cos(b.heading);
    const k = help ? a.update(dt, course, true, b.x, b.y, fx, fy, b.v, s, p.lat) : 0;
    const steer = assistSteer(player(s, t), k, BUGGY.wheelbase, BUGGY.maxSteer);
    const push = s < course.start + 1 ? PUSHER.force : pusherForce(course, s, b.v);
    b.step(dt, { steer, brake: 0, push });
    t += dt;
  }
  return { worst, s, t, lat0, hold: a.hold };
}

test('steering help: hands off, pushed to the free roll, the buggy stays on the road with it and leaves it without', () => {
  const withHelp = pushedRun({ help: true });
  const without = pushedRun({ help: false });
  assert.ok(withHelp.s >= course.data.sections.find((x) => x.id === 'freeroll').from, `reached the free roll (s ${withHelp.s.toFixed(0)})`);
  assert.ok(withHelp.worst < -0.3, `with the help: on the road all the way (worst ${withHelp.worst.toFixed(2)} m past the edge)`);
  assert.ok(without.worst > 1, `without: off the road (${without.worst.toFixed(2)} m past the edge)`);
});

test('steering help: the racer steers over it, and the line they steer to is held', () => {
  // a gentle move to the right up Tech St, then hands off again: the help doesn't fight it back to the old line
  const run = pushedRun({ help: true, player: (s) => (s > 60 && s < 75 ? 0.25 : 0) });
  const plain = pushedRun({ help: true });
  assert.ok(run.worst < -0.3, `still on the road (${run.worst.toFixed(2)})`);
  assert.ok(run.hold < plain.hold - 0.5, `holds the new line, further right (${run.hold.toFixed(2)} vs ${plain.hold.toFixed(2)} m)`);
  // the help alone, with the racer's full lock: the racer's
  assert.equal(assistSteer(1, 0.2, BUGGY.wheelbase, BUGGY.maxSteer), 1);
  assert.equal(assistSteer(-1, 0.2, BUGGY.wheelbase, BUGGY.maxSteer), -1);
  assert.equal(assistSteer(0.3, 0, BUGGY.wheelbase, BUGGY.maxSteer), 0.3);
  // eases off: no help once off (the free roll)
  const a = new SteerAssist();
  a.weight = 1; a.hold = 0;
  let k = 1;
  for (let i = 0; i < 120; i++) k = a.update(1 / 60, course, false, 0, 0, 0, 1, 5, 300, 0);
  assert.equal(k, 0, 'off after two seconds');
});

test('the racer\'s shove: the reverse\'s force, gone at 15 mph', () => {
  assert.equal(driverPush(0, true), DRIVER_PUSH.acc * BUGGY.mass);
  assert.equal(driverPush(3, false), 0);
  assert.equal(driverPush(DRIVER_PUSH.max, true), 0);
  assert.equal(driverPush(DRIVER_PUSH.max + 2, true), 0);
  assert.ok(driverPush(DRIVER_PUSH.max - 0.2, true) > 0 && driverPush(DRIVER_PUSH.max - 0.2, true) < DRIVER_PUSH.acc * BUGGY.mass, 'fading over the last mph');
  assert.ok(Math.abs(DRIVER_PUSH.max * 2.23694 - 15) < 1e-3);
});
