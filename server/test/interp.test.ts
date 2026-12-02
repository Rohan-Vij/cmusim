// Deterministic checks of the client's snapshot interpolation (src/net/interp.ts) and protocol helpers.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { SnapshotBuffer } from '../../src/net/interp.ts';
import { sanitizeName, validState, type StateTuple } from '../../src/net/protocol.ts';

const st = (x: number, opts: { vx?: number; h?: number; y?: number } = {}): StateTuple =>
  [x, opts.y ?? 0, 0, opts.vx ?? 0, 0, 0, opts.h ?? 0, 0, 0, 1, Math.abs(opts.vx ?? 0)];

test('interpolates between samples at serverNow - delay', () => {
  const b = new SnapshotBuffer();
  for (let i = 0; i <= 10; i++) b.push({ t: i * 66, d: st(i * 0.066 * 4, { vx: 4 }), anim: 'run', tp: 0 }); // 4 m/s
  assert.ok(b.delay >= 100 && b.delay < 120, `delay ${b.delay}`);
  const out: number[] = [];
  const now = 600 + b.delay; // render time 600 ms: between samples 9 (594) and 10 (660)
  assert.equal(b.sample(now, out), 'run');
  assert.ok(Math.abs(out[0] - 2.4) < 0.01, `x at 600 ms = ${out[0]}`);
});

test('extrapolates at most MAX_EXTRAPOLATE_MS past the newest sample, then holds', () => {
  const b = new SnapshotBuffer();
  b.push({ t: 0, d: st(0, { vx: 10 }), anim: 'run', tp: 0 });
  b.push({ t: 66, d: st(0.66, { vx: 10 }), anim: 'run', tp: 0 });
  const out: number[] = [];
  b.sample(66 + b.delay + 100, out);
  assert.ok(Math.abs(out[0] - 1.66) < 0.01, `100 ms past: ${out[0]}`);
  b.sample(66 + b.delay + 5000, out);
  assert.ok(Math.abs(out[0] - (0.66 + 2.5)) < 0.01, `capped at 250 ms: ${out[0]}`);
});

test('snaps across a teleport instead of sliding', () => {
  const b = new SnapshotBuffer();
  b.push({ t: 0, d: st(0), anim: 'idle', tp: 0 });
  b.push({ t: 66, d: st(1), anim: 'idle', tp: 0 });
  b.push({ t: 132, d: st(500), anim: 'idle', tp: 1 }); // teleport counter changed: history dropped
  const out: number[] = [];
  b.sample(140, out); // render time well before the teleport sample: hold it, never in between
  assert.equal(out[0], 500);
  // a long jump without the flag also snaps
  const c = new SnapshotBuffer();
  c.push({ t: 0, d: st(0), anim: 'idle', tp: 0 });
  c.push({ t: 66, d: st(200), anim: 'idle', tp: 0 });
  c.sample(33 + c.delay, out);
  assert.equal(out[0], 200);
});

test('heading interpolates along the short arc', () => {
  const b = new SnapshotBuffer();
  b.push({ t: 0, d: st(0, { h: 3.0 }), anim: 'idle', tp: 0 });
  b.push({ t: 100, d: st(0, { h: -3.0 }), anim: 'idle', tp: 0 });
  const out: number[] = [];
  b.sample(50 + b.delay, out);
  // halfway from 3.0 to -3.0 the short way is through PI, not through 0
  assert.ok(Math.abs(Math.abs(out[6]) - (3.0 + (2 * Math.PI - 6) / 2)) < 0.01, `heading ${out[6]}`);
});

test('adaptive delay covers sparse (far) senders', () => {
  const b = new SnapshotBuffer();
  for (let i = 0; i < 12; i++) b.push({ t: i * 200, d: st(i), anim: 'walk', tp: 0 }); // 5 Hz
  assert.ok(b.delay >= 280, `delay ${b.delay} for 200 ms spacing`);
});

test('name sanitizing and state validation', () => {
  assert.equal(sanitizeName('  Alice\u0000 <b>Smith</b>  '), 'Alice bSmith/b');
  assert.equal(sanitizeName('x'.repeat(50)).length, 20);
  assert.equal(sanitizeName('\u202Eevil'), 'evil');
  assert.equal(sanitizeName(42), '');
  assert.equal(validState(st(1)), true);
  assert.equal(validState([...st(1), 0]), false);
  assert.equal(validState(st(1e7)), false);
  assert.equal(validState(st(1).map((v, i) => (i === 8 ? 9 : v))), false);
});
