// node --test src/audio/tests/raceCar.test.mjs     (Node >= 23)
// What the race car plays: pitch and level by speed and load, one-shots once, other players' cars from their speed alone. (Levels as heard: mix.browser.mjs)
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { test } from 'node:test';
registerHooks({ resolve(s, c, next) { try { return next(s, c); } catch (e) { if (s.startsWith('.')) return next(`${s}.ts`, c); throw e; } } });
const { CarSound, Motor, motorMix, passBy } = await import('../raceCar.ts');
const { env } = await import('../../env.ts');

const mix = (m, v) => ({ ...motorMix(m, v, {}) }), full = { pull: 1, regen: 0, rest: 0 }, off = { pull: 0, regen: 0.35, rest: 0 }, brake = { pull: 0, regen: 1, rest: 0 };
/** an engine that writes down what it is asked for */
function desk(near = () => true) {
  const e = { ear: { x: 0, y: 0, z: 0 }, gain: 1, pan: 0, cutoff: 18000, pitch: 1, closing: 0, shots: [], loops: new Map(), bank: { warm() {} },
    flat() { e.gain = 1; e.cutoff = 18000; e.pitch = 1; }, place(x, y, z, ref, max) { e.gain = 1; e.cutoff = 9000; e.pitch = 1; return near(Math.hypot(x, y, z), max); },
    play(n, g, p) { e.shots.push(n); return true; }, loop(id, n, g, p) { e.loops.set(`${id} ${n}`, { g: g * e.gain, p: p * e.pitch, cutoff: e.cutoff }); } };
  return e;
}
const body = (more = {}) => ({ pos: { x: 0, y: 0, z: 0 }, v: 15, speed: 15, grounded: true, throttle: 0, braking: false, flap: 0, tyres: { front: 0, rear: 0 }, events: { impact: 0, bump: 0 }, ...more });
const names = (e) => [...e.loops.keys()].map((k) => k.split(' ')[1]).sort();

test('the motor climbs with speed; the inverter is only heard at launch; no tone stays over 2.5 kHz', () => {
  let last = 0;
  for (let v = 0; v <= 38; v++) { const m = mix(full, v); assert.ok(m.pitch > last); last = m.pitch; for (const k in m) assert.ok(Number.isFinite(m[k]) && m[k] >= 0, k); }
  assert.ok(last * 55 * 24 < 2500, 'the highest strong order');
  assert.ok(mix(full, 2).whistle > 0.1 && mix(full, 20).whistle === 0);
});
test('power, coasting and braking tell apart at the same speed', () => {
  const p = mix(full, 20), c = mix(off, 20), b = mix(brake, 20);
  assert.ok(p.drive > 5 * c.drive && p.regen === 0);
  assert.ok(b.regen > 2 * c.regen && c.regen > 0.05);
  assert.ok(p.bright > 1.5 * c.bright);
});
test('a held note settles to under half, and is back when something changes', () => {
  const m = new Motor();
  for (let t = 0; t < 20; t += 0.05) m.own(0.05, 32, 1, false);
  assert.ok(m.rest === 1 && mix(m, 32).drive < 0.5 * mix({ ...m, rest: 0 }, 32).drive);
  for (let t = 0, v = 32; t < 3; t += 0.05) m.own(0.05, (v -= 0.3), 0, true);
  assert.equal(m.rest, 0);
});
test('one start-up a ride, one crash a crash, one move of the flaps', () => {
  const e = desk(), c = new CarSound(e, () => 'road'), b = body();
  for (let i = 0; i < 60; i++) c.event(i / 60, b);
  assert.deepEqual(e.shots, ['car_on']);
  for (let i = 0; i < 30; i++) { b.events.impact = i % 2 ? 9 : 8; c.event(1 + i / 60, b); }
  assert.deepEqual(e.shots, ['car_on', 'car_crash']);
  b.events.impact = 0;
  for (let i = 0; i < 60; i++) { b.flap = Math.min(1, i / 9); c.event(3 + i / 60, b); }
  c.event(5, null); c.event(5.1, null);
  assert.deepEqual(e.shots.slice(2), ['aero', 'car_off']);
});
test('tyres: a howl for the tail, a scrub for the nose, hiss in the wet and on grass; nothing while they hold', () => {
  const ride = (tyres, cls = 'road', wet = 0) => { env.wetness = wet; const e = desk(), c = new CarSound(e, () => cls); c.event(0, body()); c.tick(0.05, body({ tyres })); env.wetness = 0; return names(e).filter((n) => ['squeal', 'scrub', 'skid_wet'].includes(n)); };
  assert.deepEqual(ride({ front: 0, rear: 0 }), []);
  assert.deepEqual(ride({ front: 0, rear: 1 }), ['squeal']);
  assert.deepEqual(ride({ front: 1, rear: 0 }), ['scrub']);
  assert.deepEqual(ride({ front: 0, rear: 1 }, 'lawn'), ['skid_wet']);
  assert.ok(!ride({ front: 1, rear: 1 }, 'road', 1).includes('squeal'));
});
test('other cars: the nearest three, one motor voice each, a second while they brake; out of earshot, none', () => {
  const at = (id, x, speed) => ({ id, state: { position: { x, y: 0, z: 0 }, velocity: { x: 0, y: 0, z: -speed }, speed, heading: 0 } });
  const e = desk((d, max) => d < max), c = new CarSound(e, () => 'road'), l = [at('a', 150, 20), at('b', 5, 20), at('c', 300, 20), at('d', 20, 20), at('e', 40, 20)];
  for (let t = 0; t < 2; t += 0.05) c.rivals(t, l, l.length);
  assert.deepEqual(names(e), ['car_road', 'car_road', 'car_road', 'ev_drive', 'ev_drive', 'ev_drive']);
  e.loops.clear();
  for (let t = 2, v = 20; t < 3; t += 0.05) { l[1].state.speed = v -= 0.5; c.rivals(t, l, l.length); }
  assert.equal(names(e).filter((n) => n === 'ev_regen').length, 1);
  assert.ok(passBy(30) > 1.08 && passBy(-30) < 0.92 && passBy(500) <= 1.2 && passBy(-500) >= 0.84);
});
