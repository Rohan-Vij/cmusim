import test from 'node:test';
import assert from 'node:assert/strict';
import { FramePacer } from '../framePacer.ts';

/** a GPU that finishes frames when told to */
function gpu() {
  const g = {
    SYNC_GPU_COMMANDS_COMPLETE: 1, SYNC_STATUS: 2, SIGNALED: 3, lost: false, live: new Set(), flushes: 0,
    fenceSync() { if (g.lost) return null; const s = { done: false }; g.live.add(s); return s; },
    getSyncParameter: (s) => (s.done ? 3 : 0),
    deleteSync: (s) => { g.live.delete(s); },
    flush: () => { g.flushes++; },
    isContextLost: () => g.lost,
    finish: (n = 1) => { for (const s of g.live) if (!s.done && n-- > 0) s.done = true; },
  };
  return g;
}

test('a slow GPU never has more than the limit waiting, and frames go on as it finishes them', () => {
  const g = gpu(), p = new FramePacer(g, 3);
  let drawn = 0, now = 0;
  for (let i = 0; i < 60; i++, now += 16) {
    if (i % 2) g.finish(); // half the screen's rate
    if (p.ready(now)) { drawn++; p.submitted(now); }
    assert.ok(g.live.size <= 3);
  }
  assert.ok(drawn >= 30 && drawn <= 33, `${drawn}`);
  assert.equal(g.flushes, drawn);
});

test('a GPU that keeps up is never held back, even when its report comes a refresh late', () => {
  const g = gpu(), p = new FramePacer(g, 3);
  for (let i = 0; i < 50; i++) {
    assert.ok(p.ready(i * 8));
    g.finish(i > 1 ? 1 : 0);
    p.submitted(i * 8);
  }
});

test('a fence that never reports, or a lost context, does not stop the picture for good', () => {
  const g = gpu(), p = new FramePacer(g, 2);
  p.submitted(0); p.submitted(1);
  assert.equal(p.ready(100), false);
  assert.equal(p.ready(4000), true);
  p.submitted(4000); p.submitted(4001);
  assert.equal(p.ready(4010), false);
  g.lost = true;
  assert.equal(p.ready(4020), true);
  p.submitted(4020); // no fence to be had: no error
});
