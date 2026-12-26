// node --test src/npc/cars/tests/bays.test.mjs   (about a minute)
// The bus bays at Morewood Avenue (stops 4407 and 7117): the whole bus stands in them, the traffic drives past, and it comes
// out again through a gap.
import test from 'node:test';
import assert from 'node:assert/strict';
import { pair, table, visits } from './bays.mjs';

const BAYS = ['4407', '7117'];

test('in a bay a bus stands beside its lane, along the kerb, with its doors at it', () => {
  const at = table();
  for (const id of BAYS) {
    const s = at.get(id);
    assert.equal(s.share, 0, `${id}: ${(s.share * 100).toFixed(0)} % of the bus is in the lane`);
    for (const k of s.kerb) assert.ok(k > 0.15 && k < 0.6, `${id}: a door ${k.toFixed(2)} m from the kerb`);
    assert.ok(Math.abs(s.angle) < 1.5, `${id}: ${s.angle.toFixed(1)} degrees askew`);
    assert.equal(s.places, 2, `${id}: two buses fit`);
  }
});

test('two buses one behind the other: both beside the lane, the second waits for the first', () => {
  for (const id of BAYS) {
    const { first, second, both, hits } = pair(id);
    assert.ok(both > 1.5, `${id}: they stood together for ${both.toFixed(1)} s`);
    for (const v of [first, second]) { assert.equal(v.share, 0, id); assert.ok(v.kerb[0] < 1.1 && v.wheels < 0, `${id}: ${v.kerb} m, wheels ${v.wheels}`); }
    assert.ok(first.outAt < second.outAt, `${id}: out at ${first.outAt} and ${second.outAt}`);
    assert.equal(hits, 0, id);
  }
});

test('rush hour at the bays: cars get past, buses signal, find a gap and touch nobody', () => {
  const { r, all } = visits(BAYS, 30, 330);
  assert.equal(r.hits, 0, r.log.join('\n'));
  assert.equal(r.nan, 0);
  for (const id of BAYS) {
    const v = all.filter((q) => q.id === id), past = v.reduce((a, q) => a + q.passed.size, 0);
    assert.ok(v.length >= 4, `${id}: ${v.length} buses`);
    assert.ok(past >= 3, `${id}: ${past} cars drove past ${v.length} standing buses`);
  }
  for (const v of all) {
    const who = `bus ${v.bus} at ${v.id}`;
    assert.equal(v.share, 0, `${who}: ${v.share} in the lane`);
    assert.ok(v.wheels < 0, `${who}: a wheel ${v.wheels.toFixed(2)} m over the kerb`);
    if (!v.outAt) continue;
    assert.ok(v.outAt - v.shutAt < 90, `${who}: waited ${(v.outAt - v.shutAt).toFixed(0)} s to get out`);
    assert.equal(v.signal, -1, `${who}: no signal before it pulls out`);
    assert.equal(v.outSignal, -1, `${who}: no signal while it pulls out`);
    assert.ok(v.brake < 3, `${who}: somebody braked with ${v.brake.toFixed(1)} m/s2`);
  }
});
