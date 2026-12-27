import test from 'node:test';
import assert from 'node:assert/strict';
import { FramePacer, FRAMES_AHEAD, MAX_BACKLOG } from '../framePacer.ts';

/** a `hz` screen on a GPU that needs `ms` a frame (give or take 30 %); the browser reports a finished frame `late` ms after it */
function screen(hz, ms, late, refreshes = 3000, hitch = 0) {
  let now = 0, free = 0, seed = 7, after = false;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const gl = {
    SYNC_GPU_COMMANDS_COMPLETE: 1, SYNC_STATUS: 2, SIGNALED: 3, live: 0, lost: false,
    fenceSync() { gl.live++; return { at: free + late }; },
    getSyncParameter: (s) => (now >= s.at ? 3 : 0),
    deleteSync() { gl.live--; },
    isContextLost: () => gl.lost,
  };
  const p = new FramePacer(gl), r = { drawn: 0, held: 0, worst: 0, start: 0, idle: 0, gl, p };
  for (let k = 0; k < refreshes; k++) {
    if (hitch && k % 300 > 270) continue; // the page stands still for 30 refreshes, the queue runs empty
    now = (k * 1000) / hz;
    if (!p.ready(now)) { r.held++; r.last = k; after = true; continue; }
    if (after) r.idle += Math.max(0, now - free); // time the GPU lost to a refresh left out
    after = false;
    free = Math.max(free, now) + ms * (0.7 + 0.6 * rnd());
    p.submitted(now);
    r.drawn++;
    if (now > 3000) r.worst = Math.max(r.worst, free - now); // (the first seconds: the speed is being learned)
    else r.start = Math.max(r.start, free - now);
  }
  return r;
}

test('a GPU that keeps up with its screen is never held back, however late its frames are reported', () => {
  for (const hz of [60, 75, 120, 144, 165, 240]) for (const load of [0.2, 0.6, 0.75]) for (const late of [1, 8, 14, 20]) {
    assert.equal(screen(hz, (load * 1000) / hz, late).held, 0, `${hz} Hz, load ${load}, ${late} ms late`);
  }
});

test('nor after a hitch, nor with reports 50 ms late (but for the first 200 ms of all, while its speed is not known yet)', () => {
  for (const hz of [60, 120, 144, 240]) for (const load of [0.2, 0.75]) for (const late of [8, 20, 50]) {
    const r = screen(hz, (load * 1000) / hz, late, 3000, 1);
    assert.ok(!r.held || (r.last * 1000 / hz <= 200 && r.held <= 12), `${hz} Hz, load ${load}, ${late} ms late: ${r.held} held, last at refresh ${r.last}`);
  }
});

test('a slower GPU stays busy without a pause, and its queue stays short', () => {
  for (const hz of [60, 144]) for (const ms of [20, 25, 35, 80, 200]) {
    const r = screen(hz, ms, 8);
    assert.ok(r.held > 0);
    assert.equal(Math.round(r.idle), 0, `${hz} Hz, ${ms} ms a frame: idle ${r.idle} ms`);
    assert.ok(r.worst <= 2 * Math.max(MAX_BACKLOG, FRAMES_AHEAD * ms) + 1.3 * ms + 40, `${hz} Hz, ${ms} ms a frame: ${r.worst} ms behind`);
    assert.ok(r.start <= Math.max(1100, 10 * ms), `${hz} Hz, ${ms} ms a frame: ${r.start} ms behind at the start`);
  }
});

test('a fence that never reports, or a lost context, does not stop the picture for good', () => {
  const { gl, p } = screen(60, 1, Infinity, FRAMES_AHEAD);
  assert.equal(p.ready(500), false);
  gl.lost = true;
  assert.equal(p.ready(510), true);
  const q = screen(60, 1, Infinity, FRAMES_AHEAD);
  assert.equal(q.p.ready(500), false);
  assert.equal(q.p.ready(4000), true);
  assert.equal(q.gl.live, 0);
});
