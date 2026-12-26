// Graphics quality choice and Auto's step-down (src/render/qualityAuto.ts), Node >= 22.18, no dependencies:
//   node --test src/render/tests/qualityAuto.test.mjs
// 1. precedence: ?quality= > the saved choice > Auto (detected, capped by the session's step-down); junk is ignored
// 2. labels: 'Auto (low)' for Auto, the preset's name otherwise
// 3. step-down: nothing during the grace; a sustained slow frame rate steps one level after holdS; at most one step
//    per cooldownS; never below low; never up
// 4. a short dip, lone stalls (compiles), a long gap (hidden tab), a blocked stretch (a panel, a switch compiling) and
//    hold() don't step; a machine where every frame is long (0.5 fps) or slow play with stalls still steps
// 5. measured Auto: a stored result only for the same build, GPU and window size; up one preset when predicted to hold
//    upFps, down when the running one is under keepFps, never past the ceiling or AUTO.max, never oscillating
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  AUTO, autoLevel, choiceLabel, nextPreset, predictFps, QUALITY_ORDER, rank, readMeasured, resolveStartQuality, STEP_DOWN, StepDown, stepBelow, summarize,
} from '../qualityAuto.ts';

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
  // fast again on low: this machine never steps up (measured Auto does)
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

const DAY = 864e5, HERE = { build: 'index-abc.js', gpu: 'GPU', pixels: 2e6, at: 100 * DAY };
const RECORD = { ...HERE, preset: 'medium', ceiling: 'high' };

test('measured: a stored result counts for the same build, GPU and window size only', () => {
  const read = (over = {}, now = HERE) => readMeasured(JSON.stringify({ ...RECORD, ...over }), now);
  assert.equal(read()?.preset, 'medium');
  assert.equal(read({}, { ...HERE, build: 'index-def.js' }), null, 'a new build measures again');
  assert.equal(read({}, { ...HERE, gpu: 'other' }), null);
  assert.equal(read({}, { ...HERE, pixels: HERE.pixels * AUTO.pixels * 1.1 }), null);
  assert.equal(read({}, { ...HERE, pixels: HERE.pixels * 1.1 })?.preset, 'medium');
  assert.equal(read({ preset: 'high', ceiling: 'medium' })?.preset, 'medium', 'never above its ceiling');
  for (const junk of [null, '', '{', 'null', '7', '"high"', '{}']) assert.equal(readMeasured(junk, HERE), null);
  assert.equal(read({ preset: 'cinema' }), null);
});

test('measured: a preset that failed stays off for retryDays, and what ran well stays the start', () => {
  const read = (days) => readMeasured(JSON.stringify({ ...RECORD, preset: 'medium', ceiling: 'medium' }), { ...HERE, at: HERE.at + days * DAY });
  assert.equal(read(AUTO.retryDays - 1).ceiling, 'medium');
  assert.equal(read(AUTO.retryDays + 1).ceiling, 'ultra');
  assert.equal(read(AUTO.retryDays + 1).preset, 'medium');
});

test('measured: the slower of CPU and GPU sets the pace, the game\'s own time included', () => {
  const p = { preset: 'medium', cpuMs: 4, totalMs: 22 };
  assert.equal(predictFps({ ...p, logicMs: 5 }, 'medium'), predictFps(p, 'medium'), 'GPU-bound: the game runs alongside');
  assert.ok(predictFps({ ...p, logicMs: 40 }, 'medium') < 1000 / 44, 'CPU-bound: a cheaper preset hardly helps');
  assert.ok(predictFps({ ...p, logicMs: 40 }, 'low') < 1000 / 43);
});

test('measured: replaces the detected preset, under the URL, the saved choice and the session step-down', () => {
  const s = (o) => resolveStartQuality({ url: null, saved: null, stepped: null, detected: 'low', measured: 'high', ...o });
  assert.equal(s().quality, 'high');
  assert.equal(s().choice, 'auto');
  assert.equal(s({ stepped: 'medium' }).quality, 'medium');
  assert.equal(s({ saved: 'low' }).quality, 'low');
  assert.equal(s({ url: 'ultra' }).quality, 'ultra');
  assert.equal(s({ measured: null }).quality, 'low');
});

/** a device: ms of CPU and GPU a frame costs on low; the probe sees the preset's true cost, `noise` off */
const device = (cpu, gpu, noise = () => 1, cost = AUTO.cost) => (preset) => {
  const c = cpu * cost[preset].cpu * noise(), g = gpu * cost[preset].gpu * noise();
  return { preset, cpuMs: c, totalMs: c + g };
};

test('measured: a fast device climbs one preset per probe to AUTO.max, a slow one stays on low', () => {
  const walk = (dev, q, ceiling = 'ultra', n = 6) => { const out = [q]; for (let i = 0; i < n; i++) out.push(q = nextPreset(dev(q), ceiling)); return out; };
  assert.deepEqual(walk(device(1.5, 1), 'low').slice(0, 4), ['low', 'medium', 'high', 'high']);
  assert.equal(walk(device(1.5, 1), 'low').at(-1), AUTO.max);
  assert.ok(walk(device(5, 25), 'low').every((q) => q === 'low'));
  assert.equal(walk(device(5, 25), 'high').at(-1), 'low', 'and one that starts too high comes down');
  assert.equal(walk(device(1.5, 1), 'low', 'medium').at(-1), 'medium', 'the ceiling holds');
});

test('measured: settles, with 8 % noise, for any device', () => {
  let seed = 1;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let cpu = 1; cpu < 20; cpu += 1.5) for (let gpu = 0.5; gpu < 40; gpu *= 1.25) {
    const dev = device(cpu, gpu, () => 0.92 + 0.16 * rnd());
    for (const from of ['low', 'high']) {
      let q = from, turns = 0, dir = 0;
      for (let i = 0; i < 40; i++) {
        const n = nextPreset(dev(q), 'ultra'), d = Math.sign(rank(n) - rank(q));
        if (d && dir && d !== dir) turns++;
        if (d) dir = d;
        q = n;
      }
      assert.ok(turns <= 1, `cpu ${cpu} gpu ${gpu} from ${from}: ${turns} turns`);
    }
  }
});

test('measured: a wrong cost table cannot make it oscillate once the failed preset is the ceiling', () => {
  const real = { ...AUTO.cost, medium: { cpu: 3, gpu: 8 } }; // medium is far dearer than AUTO.cost says
  const dev = device(4, 4, undefined, real);
  let q = 'low', ceiling = 'ultra', ups = 0;
  for (let i = 0; i < 20; i++) {
    const n = nextPreset(dev(q), ceiling);
    if (rank(n) > rank(q)) ups++;
    if (rank(n) < rank(q)) ceiling = n; // as src/render/qualityControl.ts does
    q = n;
  }
  assert.equal(ups, 1);
  assert.equal(q, 'low');
});

test('measured: the table is ordered, a junk probe changes nothing, and the summary drops the first frame', () => {
  assert.ok(AUTO.upFps > AUTO.keepFps * 1.2);
  for (let i = 1; i < QUALITY_ORDER.length; i++) assert.ok(AUTO.cost[QUALITY_ORDER[i]].gpu > AUTO.cost[QUALITY_ORDER[i - 1]].gpu);
  assert.equal(nextPreset({ preset: 'medium', cpuMs: NaN, totalMs: 0 }, 'ultra'), 'medium');
  assert.ok(predictFps({ preset: 'low', cpuMs: 5, totalMs: 15 }, 'high') < predictFps({ preset: 'low', cpuMs: 5, totalMs: 15 }, 'medium'));
  assert.deepEqual(summarize([[90, 200], [3, 10], [5, 12], [4, 11]].map(([cpuMs, totalMs]) => ({ cpuMs, totalMs }))), { cpuMs: 4, totalMs: 11 });
  assert.deepEqual(summarize([]), { cpuMs: 0, totalMs: 0 });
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
