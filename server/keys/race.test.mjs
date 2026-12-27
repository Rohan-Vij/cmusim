// Tests for the race key and the race physics (Node >= 22.18, no dependencies):
//   node server/keys/race.test.mjs
// 1. rules: lobby, countdown, server timing, finish order, leaderboard, anti-cheat (skipped checkpoint,
//    impossible split, off-course crossing, false start), op validation and server stamping
// 2. a deterministic bot time trial over the course profile (stand-in buggy, pushers on the hills)
// 3. two clients racing through an in-memory server (JSON over a simulated network with latency): both end
//    with the same results; the persisted state reloads with its leaderboard
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { register, registerStreet, loadCourse } from './race.mjs';
import { Course, applyRaceOp, initialRaceState, standings, validateRaceOp, RACE, fmtTime } from '../../src/race/core.ts';
import { BuggySim, BotDriver, runBot, PUSHER } from '../../src/race/physics.ts';

const course = loadCourse();
const gates = course.gates;
let passed = 0;
const test = (name, fn) => {
  try { fn(); passed++; console.log(`ok  ${name}`); } catch (e) { console.log(`FAIL ${name}\n  ${e.stack}`); process.exitCode = 1; }
};

/** a tiny registry like the D1 server's: validate stamps, apply reduces, every op is broadcast */
function memoryServer(clock) {
  const keys = new Map();
  const states = new Map();
  const clients = new Set();
  const registry = { registerKey(k, def) { keys.set(k, def); states.set(k, structuredClone(def.initial)); } };
  const server = {
    registry, states,
    connect(id, latencyMs = 0) {
      const subs = new Map();
      const local = new Map();
      const queue = [];
      const client = {
        id, connected: true,
        get: (k) => local.get(k),
        subscribe(k, cb) { if (!subs.has(k)) subs.set(k, new Set()); subs.get(k).add(cb); return () => subs.get(k).delete(cb); },
        send(k, op) { queue.push({ at: clock() + latencyMs, fn: () => server.receive(client, k, JSON.parse(JSON.stringify(op))) }); },
        deliver(k, state, op) { queue.push({ at: clock() + latencyMs, fn: () => { local.set(k, state); for (const cb of subs.get(k) ?? []) cb(state, op); } }); },
        pump() { for (let i = 0; i < queue.length;) { if (queue[i].at <= clock()) queue.splice(i, 1)[0].fn(); else i++; } },
      };
      clients.add(client);
      for (const [k, st] of states) local.set(k, structuredClone(st));
      return client;
    },
    receive(client, k, op) {
      const def = keys.get(k);
      if (!def || !def.validate(op, { id: client.id })) return;
      states.set(k, def.apply(states.get(k), op));
      const snap = JSON.stringify(states.get(k));
      for (const c of clients) c.deliver(k, JSON.parse(snap), op);
    },
  };
  return server;
}

// ---------------------------------------------------------------------------------------------- 1. rules
let T = 1_000_000;
const clock = () => T;
const stamp = (op, id) => { assert.ok(validateRaceOp(op, { id }, T), `valid ${JSON.stringify(op)}`); return op; };
const apply = (st, op, id) => applyRaceOp(st, stamp(op, id), gates);
const gateOp = (race, i, dl = 0) => ({ t: 'cp', race, i, x: gates[i].x - gates[i].ty * dl, y: gates[i].y + gates[i].tx * dl });
/** time at which a racer averaging v m/s reaches gate i after the go */
const atGate = (i, v) => (gates[i].s - gates[0].s) / v * 1000;

test('course: start, finish, gates in order', () => {
  assert.ok(course.length > 1250 && course.length < 1450, `length ${course.length}`);
  for (let i = 1; i < gates.length; i++) assert.ok(gates[i].s > gates[i - 1].s, `gate ${gates[i].id} after ${gates[i - 1].id}`);
  assert.equal(gates[0].id, 'start');
  assert.equal(gates[gates.length - 1].id, 'finish');
});

test('validation rejects malformed ops and stamps sender + server time', () => {
  assert.equal(validateRaceOp(null, { id: 'a' }, T), false);
  assert.equal(validateRaceOp({ t: 'nope' }, { id: 'a' }, T), false);
  assert.equal(validateRaceOp({ t: 'cp', race: 'r1', i: 1.5, x: 0, y: 0 }, { id: 'a' }, T), false);
  assert.equal(validateRaceOp({ t: 'cp', race: 'r1', i: 1, x: NaN, y: 0 }, { id: 'a' }, T), false);
  assert.equal(validateRaceOp({ t: 'join', race: '<script>' }, { id: 'a' }, T), false);
  assert.equal(validateRaceOp({ t: 'create' }, {}, T), false);
  const op = { t: 'create', by: 'mallory', at: 5 };
  assert.ok(validateRaceOp(op, { id: 'alice' }, T));
  assert.equal(op.by, 'alice');
  assert.equal(op.at, T);
});

test('lobby -> countdown -> running -> finished, server-timed, ordered', () => {
  T = 1_000_000;
  let st = initialRaceState();
  st = apply(st, { t: 'create', name: 'Alice <b>' }, 'a');
  const id = st.races[0].id;
  st = apply(st, { t: 'join', race: id, name: 'Bob' }, 'b');
  st = apply(st, { t: 'start', race: id }, 'b'); // not host: ignored
  assert.equal(st.races[0].status, 'lobby');
  assert.equal(st.races[0].racers[0].name, 'Alice b');
  st = apply(st, { t: 'start', race: id }, 'a');
  const go = st.races[0].goAt;
  assert.equal(go, T + RACE.countdownMs);
  T = go + 300;
  st = apply(st, gateOp(id, 0), 'a');
  assert.equal(st.races[0].status, 'running');
  T = go + 500;
  st = apply(st, gateOp(id, 0), 'b');
  // both run every gate; Alice at 12 m/s, Bob at 11 m/s
  const events = [];
  for (let i = 1; i < gates.length; i++) { events.push([go + atGate(i, 12), 'a', i]); events.push([go + atGate(i, 11), 'b', i]); }
  events.sort((p, q) => p[0] - q[0]);
  for (const [t, who, i] of events) { T = t; st = apply(st, gateOp(id, i, 1.5), who); }
  const r = st.races[0];
  assert.equal(r.status, 'finished');
  assert.deepEqual(r.results, ['a', 'b']);
  const a = r.racers.find((x) => x.id === 'a');
  assert.ok(Math.abs(a.finishMs - atGate(gates.length - 1, 12)) < 1e-6, 'finish time = server time - go');
  assert.equal(a.splits[0], 300);
  assert.deepEqual(standings(r).map((x) => x.id), ['a', 'b']);
  assert.equal(st.leaderboard.length, 2);
  assert.ok(st.leaderboard[0].ms < st.leaderboard[1].ms);
});

test('anti-cheat: skipped checkpoint disqualifies', () => {
  T = 2_000_000;
  let st = initialRaceState();
  st = apply(st, { t: 'create', solo: true }, 'c');
  const id = st.races[0].id;
  st = apply(st, { t: 'start', race: id }, 'c');
  const go = st.races[0].goAt;
  T = go + 100; st = apply(st, gateOp(id, 0), 'c');
  T = go + atGate(1, 10); st = apply(st, gateOp(id, 1), 'c');
  T = go + atGate(4, 10); st = apply(st, gateOp(id, 4), 'c'); // skips 2 and 3
  const r = st.races[0].racers[0];
  assert.equal(r.status, 'dsq');
  assert.match(r.reason, /skipped/);
  assert.equal(st.races[0].status, 'finished');
  assert.equal(st.leaderboard.length, 0);
});

test('anti-cheat: impossible split and off-course crossing disqualify', () => {
  T = 3_000_000;
  let st = initialRaceState();
  st = apply(st, { t: 'create', solo: true }, 'd');
  let id = st.races[0].id;
  st = apply(st, { t: 'start', race: id }, 'd');
  let go = st.races[0].goAt;
  T = go + 100; st = apply(st, gateOp(id, 0), 'd');
  T = go + atGate(1, RACE.maxSpeed * 1.5); st = apply(st, gateOp(id, 1), 'd');
  assert.match(st.races[0].racers[0].reason, /impossible/);
  T += 1000;
  st = apply(st, { t: 'create', solo: true }, 'e');
  id = st.races.find((r) => r.host === 'e').id;
  st = apply(st, { t: 'start', race: id }, 'e');
  go = st.races.find((r) => r.id === id).goAt;
  T = go + 100; st = apply(st, { t: 'cp', race: id, i: 0, x: gates[0].x + 80, y: gates[0].y }, 'e');
  assert.match(st.races.find((r) => r.id === id).racers[0].reason, /off course/);
});

test('false start costs 5 s; duplicate crossings are ignored', () => {
  T = 4_000_000;
  let st = initialRaceState();
  st = apply(st, { t: 'create', solo: true }, 'f');
  const id = st.races[0].id;
  st = apply(st, { t: 'start', race: id }, 'f');
  const go = st.races[0].goAt;
  T = go - 400; st = apply(st, gateOp(id, 0), 'f');
  st = apply(st, gateOp(id, 0), 'f');
  const r = st.races[0].racers[0];
  assert.equal(r.penaltyMs, RACE.falseStartPenaltyMs);
  assert.equal(r.next, 1);
  for (let i = 1; i < gates.length; i++) { T = go + atGate(i, 10); st = apply(st, gateOp(id, i), 'f'); }
  assert.equal(r.finishMs, atGate(gates.length - 1, 10) + RACE.falseStartPenaltyMs);
});

test('leaderboard keeps each name once (best time) and the top N', () => {
  let st = initialRaceState();
  const run = (who, name, v) => {
    T += 100_000;
    st = apply(st, { t: 'create', solo: true, name }, who);
    const id = st.races[st.races.length - 1].id;
    st = apply(st, { t: 'start', race: id }, who);
    const go = st.races.find((r) => r.id === id).goAt;
    for (let i = 0; i < gates.length; i++) { T = go + (i ? atGate(i, v) : 50); st = apply(st, gateOp(id, i), who); }
  };
  run('g', 'Gina', 10); run('g', 'Gina', 11); run('g', 'Gina', 9);
  assert.equal(st.leaderboard.filter((e) => e.name === 'Gina').length, 1);
  assert.ok(Math.abs(st.leaderboard[0].ms - atGate(gates.length - 1, 11)) < 1e-6);
  for (let k = 0; k < 30; k++) run(`p${k}`, `P${k}`, 8 + k * 0.1);
  assert.equal(st.leaderboard.length, RACE.leaderboardSize);
  assert.ok(st.leaderboard.every((e, i, a) => !i || a[i - 1].ms <= e.ms));
});

test('leaving: lobby hands the host on; leaving a running race is a DNF', () => {
  T = 9_000_000;
  let st = initialRaceState();
  st = apply(st, { t: 'create' }, 'h');
  const id = st.races[0].id;
  st = apply(st, { t: 'join', race: id }, 'i');
  st = apply(st, { t: 'leave', race: id }, 'h');
  assert.equal(st.races[0].host, 'i');
  st = apply(st, { t: 'join', race: id }, 'j');
  st = apply(st, { t: 'start', race: id }, 'i');
  T += 6000;
  st = apply(st, { t: 'leave', race: id }, 'j');
  assert.equal(st.races[0].racers.find((r) => r.id === 'j').status, 'dnf');
});

test('street race: its own key, limits and leaderboard, beside the buggy race', () => {
  const street = new Course(JSON.parse(fs.readFileSync(new URL('../../data/race/street_course.json', import.meta.url), 'utf8'))), g = street.gates;
  assert.ok(street.length > 3500 && street.length < 4500, `length ${street.length}`);
  for (let i = 1; i < g.length; i++) assert.ok(g[i].s > g[i - 1].s);
  const srv = memoryServer(clock);
  register(srv.registry, { clock }); registerStreet(srv.registry, { clock });
  const c = srv.connect('driver'), tick = () => { for (let i = 0; i < 4; i++) c.pump(); }, send = (op) => { c.send('street-race', op); tick(); };
  const race = () => srv.states.get('street-race').races.at(-1);
  const lap = (v) => {
    send({ t: 'create', name: 'Driver', solo: true }); send({ t: 'start', race: race().id });
    const go = race().goAt, id = race().id;
    for (const q of g) { T = go + 100 + ((q.s - g[0].s) / v) * 1000; send({ t: 'cp', race: id, i: q.i, x: q.x, y: q.y }); }
    return srv.states.get('street-race').races.find((r) => r.id === id).racers[0];
  };
  // faster than a buggy may go, as the car is
  const ok = lap(31);
  assert.equal(ok.status, 'finished', ok.reason);
  assert.ok(Math.abs(ok.finishMs - (street.length / 31) * 1000) < 300);
  assert.equal(srv.states.get('street-race').leaderboard.length, 1);
  assert.equal(srv.states.get('race').leaderboard.length, 0);
  T += 60000;
  assert.notEqual(lap(60).status, 'finished');
});

// ---------------------------------------------------------------------------------------------- 2. bot
/** ground from the course profile: the height of the nearest centre-line point (flat across the road) */
function profileGround() {
  let hint = -1;
  return (x, y) => {
    const p = course.project(x, y, hint, 40);
    hint = p.s;
    return course.sample(p.s).z;
  };
}

test('deterministic bot time trial completes the course', () => {
  const run1 = runBot(course, profileGround(), { dt: 1 / 60 });
  const run2 = runBot(course, profileGround(), { dt: 1 / 60 });
  assert.ok(run1.finished, `bot finished (${JSON.stringify(run1).slice(0, 300)})`);
  assert.deepEqual(run1.splits, run2.splits, 'same splits on a re-run');
  assert.ok(run1.timeS > 100 && run1.timeS < 200, `time ${run1.timeS.toFixed(2)} s`);
  assert.ok(run1.maxOffset < 4.5, `stays on the road (max ${run1.maxOffset.toFixed(2)} m off the centre line)`);
  const fin = run1.splits.map((x) => `${x.id} ${x.t.toFixed(1)}`).join(', ');
  console.log(`     bot: ${fmtTime(run1.timeS * 1000)} (top speed ${(run1.maxSpeed * 2.23694).toFixed(1)} mph, max off-line ${run1.maxOffset.toFixed(2)} m)\n     ${fin}`);
});

test('physics: a held buggy stays put; a released one rolls downhill and stops on the flat', () => {
  const slope = (x, y) => (y < 50 ? -0.05 * y : -2.5);
  const b = new BuggySim(slope);
  b.place(0, 0, 0);
  b.held = true;
  for (let i = 0; i < 60; i++) b.step(1 / 60, { steer: 0, brake: 0, push: 0 });
  assert.equal(b.y, 0);
  b.held = false;
  for (let i = 0; i < 60 * 240; i++) b.step(1 / 60, { steer: 0, brake: 0, push: 0 });
  assert.ok(b.y > 50, 'rolled down the slope');
  assert.ok(b.v < 0.05, `stopped on the flat (v ${b.v.toFixed(3)})`);
  const c = new BuggySim(() => 0);
  c.place(0, 0, 0);
  // pushers on a hill: the buggy settles at the pushers' sprint speed
  const hill = new BuggySim((x, y) => 0.06 * y);
  hill.place(0, 0, 0);
  for (let i = 0; i < 60 * 20; i++) hill.step(1 / 60, { steer: 0, brake: 0, push: Math.max(0, Math.min(PUSHER.force, (PUSHER.speed - hill.v) * 260)) });
  assert.ok(Math.abs(hill.v - PUSHER.speed) < 1, `pushed up a 6 % grade at ${hill.v.toFixed(2)} m/s`);
  // brakes stop a buggy on the flat without reversing it
  c.v = 15;
  for (let i = 0; i < 60 * 6; i++) c.step(1 / 60, { steer: 0, brake: 1, push: 0 });
  assert.equal(c.v, 0);
});

// ---------------------------------------------------------------------------------------------- 3. two clients
test('two clients race through the server and see the same results; state persists', () => {
  let now = 50_000_000;
  const srv = memoryServer(() => now);
  register(srv.registry, { course, clock: () => now });
  const ground = profileGround();
  const mk = (id, lane, latency, grip) => {
    const client = srv.connect(id, latency);
    const sim = new BuggySim(ground);
    const slot = course.gridSlot(lane);
    sim.place(slot.x, slot.y, slot.heading);
    sim.held = true;
    return { id, client, sim, bot: new BotDriver(course, 0, grip), next: 0, prev: { x: slot.x, y: slot.y } };
  };
  const A = mk('alice', 0, 40, 7.5), B = mk('bob', 1, 90, 6);
  const pumpAll = () => { A.client.pump(); B.client.pump(); };
  A.client.send('race', { t: 'create', name: 'Alice' });
  now += 100; pumpAll(); now += 100; pumpAll();
  const raceId = A.client.get('race').races[0].id;
  B.client.send('race', { t: 'join', race: raceId, name: 'Bob' });
  now += 200; pumpAll(); now += 200; pumpAll();
  A.client.send('race', { t: 'start', race: raceId });
  const dt = 1 / 60;
  for (let step = 0; step < 60 * 400; step++) {
    now += dt * 1000;
    pumpAll();
    for (const P of [A, B]) {
      const st = P.client.get('race');
      const race = st?.races.find((r) => r.id === raceId);
      if (!race || race.goAt == null) continue;
      // each client releases its buggy when its (latency-delayed) view of the go time has passed
      if (P.sim.held && now >= race.goAt) P.sim.held = false;
      const inp = P.bot.drive(P.sim);
      if (P.bot.s < course.start + 1) inp.push = PUSHER.force;
      P.sim.step(dt, inp);
      while (P.next < gates.length && course.crossed(gates[P.next], P.prev.x, P.prev.y, P.sim.x, P.sim.y)) {
        P.client.send('race', { t: 'cp', race: raceId, i: P.next, x: P.sim.x, y: P.sim.y });
        P.next++;
      }
      P.prev = { x: P.sim.x, y: P.sim.y };
    }
    const sv = srv.states.get('race').races.find((r) => r.id === raceId);
    if (sv.status === 'finished') { now += 500; pumpAll(); now += 500; pumpAll(); break; }
  }
  const ra = A.client.get('race').races.find((r) => r.id === raceId);
  const rb = B.client.get('race').races.find((r) => r.id === raceId);
  assert.equal(ra.status, 'finished');
  assert.deepEqual(ra, rb, 'both clients hold identical race results');
  assert.equal(ra.results.length, 2);
  for (const r of ra.racers) assert.equal(r.status, 'finished', `${r.name} finished (${r.reason ?? ''})`);
  const order = ra.results.map((id) => ra.racers.find((r) => r.id === id));
  assert.ok(order[0].finishMs <= order[1].finishMs, 'finish order follows the server times');
  console.log(`     ${order.map((r) => `${r.name} ${fmtTime(r.finishMs)}`).join(' | ')}`);
  // persistence: a restarted server reloads the saved state (persist: true) and keeps the leaderboard
  const saved = JSON.stringify(srv.states.get('race'));
  const srv2 = memoryServer(() => now);
  const def = register(srv2.registry, { course, clock: () => now });
  assert.equal(def.persist, true);
  srv2.states.set('race', JSON.parse(saved));
  const c = srv2.connect('carol');
  c.send('race', { t: 'create', solo: true, name: 'Carol' });
  now += 1; c.pump();
  assert.equal(srv2.states.get('race').leaderboard.length, 2);
});

console.log(`\n${passed} passed${process.exitCode ? ', some FAILED' : ''}`);
