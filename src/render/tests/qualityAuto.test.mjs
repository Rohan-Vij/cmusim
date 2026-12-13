// Graphics quality choice and Auto's step-down (src/render/qualityAuto.ts), Node >= 22.18, no dependencies:
//   node --test src/render/tests/qualityAuto.test.mjs
// 1. precedence: ?quality= > the saved choice > Auto (detected, capped by the session's step-down); junk is ignored
// 2. labels: 'Auto (low)' for Auto, the preset's name otherwise
// 3. step-down: nothing during the grace; a sustained slow frame rate steps one level after holdS; at most one step
//    per cooldownS; never below low; never up
// 4. a short dip, lone stalls (compiles), a long gap (hidden tab), a blocked stretch (a panel, a switch compiling) and
//    hold() don't step; a machine where every frame is long (0.5 fps) or slow play with stalls still steps
// 5. the one-time hint: a steady fast frame rate on low, once
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { autoLevel, choiceLabel, resolveStartQuality, STEP_DOWN, StepDown, stepBelow } from '../qualityAuto.ts';

const start = (url, saved, stepped, detected = 'high') => resolveStartQuality({ url, saved, stepped, detected });

test('precedence: the URL wins over the saved choice and Auto', () => {
  assert.deepEqual(start('medium', 'low', 'low'), { quality: 'medium', choice: 'medium', source: 'url', auto: 'low' });
  assert.deepEqual(start('ultra', 'auto', null), { quality: 'ultra', choice: 'ultra', source: 'url', auto: 'high' });
  assert.equal(start('cinema', 'low', null).quality, 'ultra', 'cinema runs ultra content');
  assert.equal(start('cinema', 'low', null).source, 'url');
});

test('precedence: the saved choice wins over Auto, and ignores the session step-down', () => {
  assert.deepEqual(start(null, 'ultra', 'low'), { quality: 'ultra', choice: 'ultra', source: 'saved', auto: 'low' });
  assert.deepEqual(start(null, 'low', null, 'high'), { quality: 'low', choice: 'low', source: 'saved', auto: 'high' });
  assert.deepEqual(start(null, 'auto', null, 'low'), { quality: 'low', choice: 'auto', source: 'saved', auto: 'low' });
});

test('precedence: Auto is the detected preset, capped by the session step-down (never raised by it)', () => {
  assert.deepEqual(start(null, null, null, 'high'), { quality: 'high', choice: 'auto', source: 'auto', auto: 'high' });
  assert.equal(start(null, null, 'medium', 'high').quality, 'medium');
  assert.equal(start(null, 'auto', 'medium', 'high').quality, 'medium');
  assert.equal(start(null, null, 'ultra', 'low').quality, 'low', 'a stepped level never raises Auto');
  assert.equal(autoLevel('high', 'low'), 'low');
  assert.equal(autoLevel('low', 'high'), 'low');
  assert.equal(autoLevel('high', null), 'high');
});

test('precedence: junk in the URL or storage is ignored', () => {
  assert.equal(start('potato', 'medium', null).quality, 'medium');
  assert.equal(start('', 'nonsense', 'garbage', 'low').quality, 'low');
  assert.equal(start('HIGH', null, null, 'low').quality, 'low', 'case matters, as for ?quality= in the pipeline');
  assert.equal(start(null, 'cinema', null, 'high').choice, 'auto', 'cinema is never a saved choice');
});

test('labels', () => {
  assert.equal(choiceLabel('auto', 'low'), 'Auto (low)');
  assert.equal(choiceLabel('auto', 'high'), 'Auto (high)');
  assert.equal(choiceLabel('medium', 'low'), 'Medium');
  assert.equal(choiceLabel('ultra', 'high'), 'Ultra');
  assert.deepEqual(['ultra', 'high', 'medium', 'low'].map(stepBelow), ['high', 'medium', 'low', null]);
});

/** Run `seconds` of frames at `fps` from t, feeding the monitor; returns the events (with times) and the end time. */
function run(m, t, seconds, fps, current, opts = {}) {
  const dt = 1 / fps, events = [];
  let q = current;
  for (let s = 0; s < seconds; s += dt) {
    t += dt;
    const ev = m.sample(t, dt, q, opts.blocked?.(t) ?? false);
    if (ev) {
      events.push({ ev, t, to: ev === 'step' ? m.target : null });
      if (ev === 'step' && opts.follow) q = m.target;
    }
  }
  return { events, t, q };
}

test('step-down: nothing during the grace after load', () => {
  const m = new StepDown(0);
  const r = run(m, 0, STEP_DOWN.graceS - 0.5, 10, 'high');
  assert.deepEqual(r.events, []);
});

test('step-down: a sustained slow frame rate steps one level after the grace + holdS', () => {
  const m = new StepDown(0);
  const r = run(m, 0, 30, 15, 'high');
  assert.equal(r.events.length, 1, JSON.stringify(r.events));
  const [e] = r.events;
  assert.equal(e.ev, 'step');
  assert.equal(e.to, 'medium');
  // the smoothing settles inside the grace, so the step lands holdS after it ends (within a frame or two)
  assert.ok(e.t >= STEP_DOWN.graceS + STEP_DOWN.holdS - 0.01 && e.t < STEP_DOWN.graceS + STEP_DOWN.holdS + 0.3, `t=${e.t}`);
});

test('step-down: at most one step per cooldown, down to low and never below; never up', () => {
  const m = new StepDown(0);
  const r = run(m, 0, 200, 10, 'ultra', { follow: true });
  const steps = r.events.filter((e) => e.ev === 'step');
  assert.deepEqual(steps.map((e) => e.to), ['high', 'medium', 'low']);
  for (let i = 1; i < steps.length; i++) {
    assert.ok(steps[i].t - steps[i - 1].t >= STEP_DOWN.cooldownS - 1e-9, `steps ${steps[i - 1].t} → ${steps[i].t}`);
  }
  assert.equal(r.q, 'low');
  // fast again on low: no step up (only, at most, the hint)
  const fast = run(m, r.t, 120, 60, 'low');
  assert.ok(fast.events.every((e) => e.ev !== 'step'));
});

test('step-down: at the threshold or above, nothing', () => {
  const m = new StepDown(0);
  assert.deepEqual(run(m, 0, 120, 25, 'high').events, []);
  assert.deepEqual(run(m, 120, 120, 60, 'high').events, []);
});

test('step-down: short dips below the threshold reset the count', () => {
  const m = new StepDown(0);
  let t = run(m, 0, STEP_DOWN.graceS + 1, 60, 'high').t;
  for (let i = 0; i < 10; i++) {
    const slow = run(m, t, STEP_DOWN.holdS - 1.5, 15, 'high'); // 3.5 s slow …
    assert.deepEqual(slow.events, []);
    t = run(m, slow.t, 3, 60, 'high').t; // … then 3 s smooth
  }
});

test('step-down: compile stalls (long frames) are skipped, not counted as slowness', () => {
  const m = new StepDown(0);
  let t = run(m, 0, STEP_DOWN.graceS + 1, 60, 'high').t;
  // smooth play with a 4 s stall and then a burst of 1.2-3 s frames (heroes streaming in): no step
  t += 4;
  assert.equal(m.sample(t, 4, 'high', false), null);
  t = run(m, t, 0.5, 60, 'high').t;
  for (let i = 0; i < 10; i++) {
    t += 1.2 + (i % 3) * 0.9;
    assert.equal(m.sample(t, 1.2 + (i % 3) * 0.9, 'high', false), null);
    t = run(m, t, 0.5, 60, 'high').t;
  }
  assert.deepEqual(run(m, t, 30, 60, 'high').events, []);
  assert.ok(m.stalls >= 11);
  assert.ok(m.fps > 50, `the smoothing never saw the stalls: ${m.fps}`);
});

test('step-down: slow play with periodic stalls still steps', () => {
  const m = new StepDown(0);
  let t = 0, stepped = null;
  for (let i = 0; i < 20 && !stepped; i++) {
    const r = run(m, t, 3, 8, 'high'); // 3 s at 8 fps …
    if (r.events.length) stepped = r.events[0];
    t = r.t + 2; // … then a 2 s stall
    m.sample(t, 2, 'high', false);
  }
  assert.equal(stepped?.to, 'medium');
});

test('step-down: a machine at 0.5 fps (every frame a long one) steps', () => {
  const m = new StepDown(0);
  const r = run(m, 0, 40, 0.5, 'high');
  assert.equal(r.events[0]?.to, 'medium');
  assert.ok(r.events[0].t <= STEP_DOWN.graceS + STEP_DOWN.holdS + 4, `t=${r.events[0].t}`);
});

test('step-down: a long gap (hidden tab, debugger) restarts the grace', () => {
  const m = new StepDown(0);
  let t = run(m, 0, STEP_DOWN.graceS + STEP_DOWN.holdS - 1, 10, 'high').t; // 1 s short of stepping
  t += STEP_DOWN.gapS + 1;
  assert.equal(m.sample(t, STEP_DOWN.gapS + 1, 'high', false), null);
  assert.ok(m.graceLeft(t) > STEP_DOWN.graceS - 0.01);
  assert.deepEqual(run(m, t, STEP_DOWN.graceS - 0.5, 10, 'high').events, []);
});

test('step-down: blocked frames (a panel open, a switch compiling, a hidden tab) never count, and hold the grace', () => {
  const m = new StepDown(0);
  const r = run(m, 0, 60, 10, 'high', { blocked: () => true });
  assert.deepEqual(r.events, []);
  // unblocked: still slow, but only after a fresh grace + holdS
  const after = run(m, r.t, 30, 10, 'high');
  assert.equal(after.events.length, 1);
  assert.ok(after.events[0].t - r.t >= STEP_DOWN.graceS + STEP_DOWN.holdS - 0.11, `${after.events[0].t - r.t}`);
});

test('step-down: hold() (a quality change finished, a teleport) restarts the grace', () => {
  const m = new StepDown(0);
  let t = run(m, 0, STEP_DOWN.graceS + STEP_DOWN.holdS - 1, 10, 'high').t; // 1 s short of stepping
  m.hold(t);
  const r = run(m, t, STEP_DOWN.graceS + STEP_DOWN.holdS - 0.5, 10, 'high');
  assert.deepEqual(r.events, []);
});

test('step-down: on low, slow frames never step', () => {
  const m = new StepDown(0);
  assert.deepEqual(run(m, 0, 300, 5, 'low').events, []);
});

test('hint: once, on low at a steady 60 for hintS; never on other presets; never twice', () => {
  const m = new StepDown(0);
  const r = run(m, 0, STEP_DOWN.graceS + STEP_DOWN.hintS + 1, 60, 'low');
  assert.deepEqual(r.events.map((e) => e.ev), ['hint']);
  assert.deepEqual(run(m, r.t, 200, 60, 'low').events, []);
  assert.deepEqual(run(new StepDown(0), 0, 200, 60, 'medium').events, []);
  assert.deepEqual(run(new StepDown(0, STEP_DOWN, true), 0, 200, 60, 'low').events, [], 'already hinted (localStorage)');
  // 45 fps on low: no hint
  assert.deepEqual(run(new StepDown(0), 0, 200, 45, 'low').events, []);
});

test('sample() allocates nothing per frame', () => {
  const m = new StepDown(0);
  let t = 0;
  globalThis.gc?.();
  const before = process.memoryUsage().heapUsed;
  for (let i = 0; i < 200000; i++) { t += 1 / 30; m.sample(t, 1 / 30, 'high', false); }
  const grew = process.memoryUsage().heapUsed - before;
  assert.ok(grew < 2e6, `heap grew ${grew} bytes over 200k samples`);
});
