// node --test --test-concurrency=3 src/npc/cars/tests/passengers*.test.mjs   (or npm run test:npc)
// Buses at their stops, and a crowd.
import test from 'node:test';
import assert from 'node:assert/strict';
import { D, together } from './passengers.mjs';

test('a bus: doors open, people get on and off, it leaves without touching anyone', { timeout: 600000 }, (t) => {
  const r = together({ at: process.env.AT ? process.env.AT.split(',').map(Number) : [-297, -84], seconds: 900, cars: 170, buses: 5 });
  D(t, r);
  assert.ok(r.compared > 1000 && r.closest < 1.5, 'people and vehicles did come near each other');
  assert.ok(r.stops >= 2, `${r.stops} buses came and went`);
  assert.ok(r.boardedOpen > 0, 'somebody got on');
  assert.equal(r.boardedShut, 0, 'nobody through closed doors');
  assert.ok(r.alighted > 0, 'somebody got off');
  assert.deepEqual(r.struck, [], 'nobody touched by a moving vehicle');
  assert.deepEqual(r.walkedInto, [], 'nobody walks through a standing one');
});

test('the same with the everyday share of buses', { timeout: 900000 }, (t) => {
  const r = together({ at: [-297, -84], seconds: 2700, cars: 200, buses: 1, seed: 11 });
  D(t, r);
  assert.ok(r.compared > 1000 && r.closest < 1.5, 'people and vehicles did come near each other');
  assert.ok(r.stops >= 1 && r.boardedOpen > 0 && r.alighted > 0);
  assert.equal(r.boardedShut, 0);
  assert.deepEqual(r.struck, [], 'nobody touched by a moving vehicle');
  assert.deepEqual(r.walkedInto, [], 'nobody walks through a standing one');
});

// a crowd: whoever waits, one side always goes in the end (a street without lights: nobody waits for a red one)
test('a crowd at four times the density: nobody inside a vehicle, no standoff lasts', { timeout: 900000 }, (t) => {
  const r = together({ at: [336, -367], seconds: 1500, cars: 230, buses: 2, seed: 21, density: 4 });
  D(t, r);
  assert.ok(r.compared > 1000 && r.onWalk > 60, 'people and vehicles did meet');
  assert.deepEqual(r.struck, [], 'nobody touched by a moving vehicle');
  assert.deepEqual(r.walkedInto, [], 'nobody walks through a standing one');
  assert.ok(r.standoff < 20, `a vehicle stood ${r.standoff.toFixed(0)} s for people`);
  assert.ok(r.carWait < 20, `somebody waited ${r.carWait.toFixed(0)} s for vehicles`);
});
