// node --test src/parking/tests/occupancy.test.mjs
// The time-of-day occupancy curve: peaks, quiet nights, and a stall that fills and empties once a day.
import test from 'node:test';
import assert from 'node:assert/strict';
import { dayFactor, occupied } from '../occupancy.ts';

test('commuter lots fill on weekday working hours and empty at night', () => {
  assert.equal(dayFactor('commuter', 12, true), 1);
  assert.ok(dayFactor('commuter', 3, true) < 0.25);
  assert.ok(dayFactor('commuter', 12, false) < 0.4, 'weekends are quiet');
  assert.ok(dayFactor('commuter', 8, true) > dayFactor('commuter', 7, true), 'the morning ramp rises');
});

test('resident lots are fullest overnight, visitor lots around midday', () => {
  assert.ok(dayFactor('resident', 2, true) > dayFactor('resident', 13, true));
  assert.ok(dayFactor('visitor', 14, true) > dayFactor('visitor', 2, true));
});

test('the factor wraps at midnight and stays in 0..1.1', () => {
  for (const kind of ['commuter', 'visitor', 'resident']) {
    for (const weekday of [true, false]) {
      assert.ok(Math.abs(dayFactor(kind, 0, weekday) - dayFactor(kind, 24, weekday)) < 1e-9);
      for (let h = 0; h <= 24; h += 0.25) {
        const f = dayFactor(kind, h, weekday);
        assert.ok(f >= 0 && f <= 1.1, `${kind} ${h}: ${f}`);
      }
    }
  }
});

test('a stall changes state at most twice through a weekday (no flicker)', () => {
  for (const u of [0.05, 0.3, 0.55, 0.8]) {
    let flips = 0, prev = null;
    for (let m = 0; m <= 24 * 60; m += 5) {
      const on = occupied(u, 0.85, dayFactor('commuter', m / 60, true));
      if (prev !== null && on !== prev) flips++;
      prev = on;
    }
    assert.ok(flips <= 2, `u ${u}: ${flips} changes`);
  }
});
