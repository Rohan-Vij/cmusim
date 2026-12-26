// node --test src/npc/cars/tests/buses.test.mjs   (about a minute)
// The scheduled buses on the shipped road network and data: every route finds its way, corners stay off the kerbs, the
// timetable is the same for everybody, an hour of rush hour runs without a jam or a scrape, and a race empties the roads.
import test from 'node:test';
import assert from 'node:assert/strict';
import { drive, SignalClock, TYPES } from './drive.mjs';
import { BUS, nav, routes, service, touches } from './buses.mjs';
const { BusClock, headway, Timetable, trips, weekdayOf } = await import('../timetable.ts');
const { RaceClosure } = await import('../../closure.ts');
const { Traffic } = await import('../sim.ts');
const { shorten, tags } = await import('../../../ui/busMap.ts');

const MONDAY = 20815, SATURDAY = 20813, SUNDAY = 20814;
/** stops at the very edge of the map (2571, 7653), or on a lane buses don't fit (1171: a canopy hangs over it) */
const UNSERVED = ['2571', '1171', '7653'];
/** beside a lane that only turns off, until the network lets buses go straight on from it */
const PASSED = ['18173'];

test('every route leads from edge to edge on its own streets, past its stops', () => {
  const { buses } = service(), road = new Map(nav.lanes.map((l) => [l.id, l.road]));
  assert.equal(routes.routes.length, 17);
  for (const [path, plan] of buses.plans) {
    const p = routes.paths[path];
    assert.ok(plan.ok, `${path} has no way`);
    assert.deepEqual(plan.missed.filter((id) => !UNSERVED.includes(id)), [], path);
    const way = plan.walk(), end = way.at(-1), at = [0, 0, 0, 0];
    for (const w of way) assert.equal(road.get(w.lane.id), p.streets[w.leg], path);
    end.lane.at(end.lane.len, at);
    assert.ok(Math.hypot(at[0] - p.to[0], at[1] - p.to[1]) < 40, `${path} ends at ${at}`);
    const served = way.map((w) => w.stop?.id);
    assert.deepEqual(plan.stops.map((q) => q.id).filter((id) => !served.includes(id) && !PASSED.includes(id)), [], path);
    for (const w of way) if (w.turn) assert.ok(w.turn.scrape < 0.45, `${path}: turn ${w.lane.id} > ${w.turn.to.id} takes ${w.turn.scrape} m of kerb`);
  }
});

test('the timetable: same for everybody, headways as published, few at night, none where none run', () => {
  assert.deepEqual([MONDAY, SATURDAY, SUNDAY].map(weekdayOf), [1, 6, 0]);
  const a = new Timetable(routes).day(MONDAY), b = new Timetable(routes).day(MONDAY);
  assert.deepEqual(a, b);
  const perHour = (day, h) => new Timetable(routes).day(day).filter((t) => t.at >= h * 60 && t.at < h * 60 + 60).length;
  assert.ok(perHour(MONDAY, 17) > 90 && perHour(MONDAY, 17) > 1.5 * perHour(MONDAY, 22) && perHour(MONDAY, 3) < 5 && perHour(SUNDAY, 17) < 60);
  const p3 = routes.routes.findIndex((r) => r.no === 'P3'), a61 = routes.routes.findIndex((r) => r.no === '61A');
  assert.equal(trips(routes, p3, 0, SATURDAY).length, 0);
  assert.equal(headway(routes, routes.routes[a61], 1, 12 * 60), 20);
  const l = trips(routes, a61, 0, MONDAY).filter((t) => t.at > 600 && t.at < 840);
  for (let i = 1; i < l.length; i++) assert.ok(Math.abs(l[i].at - l[i - 1].at - 20) <= 2.01);
  // what is due in two steps is what is due in one, over midnight too
  const t = new Timetable(routes), out = [], ages = [], n = (day, minute, back) => { t.due({ day, minute }, back, out, ages); return out.map((q) => `${q.route}.${q.dir}.${q.day}.${q.n}`); };
  assert.deepEqual([...n(MONDAY, 5, 5), ...n(MONDAY, 10, 5)].sort(), n(MONDAY, 10, 10).sort());
});

test('the clock: in step with a live scene, running on when the time of day stands still', () => {
  const c = new BusClock(), m = (w) => w.day * 1440 + w.minute;
  for (let i = 0; i < 100; i++) assert.ok(Math.abs(m(c.at(1000 + i / 60, i)) - (1000 + i / 60)) < 1e-6);
  for (let i = 100; i < 400; i++) c.at(1002, i);
  assert.ok(m(c.wall) > 1005 && m(c.wall) < 1008);
  assert.ok(Math.abs(m(c.at(5000, 401)) - 5000) < 1e-6, 'a new time of day');
});

/** an hour's traffic with the buses */
function run(minutes, cars, minute, each) {
  let buses, over = 0, where = '';
  const seen = new Map(), signals = new SignalClock(nav);
  const r = drive({
    nav, signals, minutes, cars, seed: 1,
    setup(sim) { buses = service(undefined, sim.net).buses; sim.buses = buses; buses.fill(sim, { day: MONDAY, minute }); },
    each(sim, dt, t) {
      buses.step(sim, dt, { day: MONDAY, minute: minute + t / 60 });
      each?.(sim, t);
      if (Math.round(t / dt) % 30) return;
      for (const c of sim.cars) if (c.service) {
        const id = `${c.service.trip.route}.${c.service.trip.dir}.${c.service.trip.n}`;
        if (!seen.has(id)) seen.set(id, { stops: new Set(), plan: c.service.plan, from: t, to: t });
        const q = seen.get(id);
        q.to = t;
        if (c.doors > 0.9 && c.stopLane) q.stops.add(c.service.next);
        const k = c.v > 0.3 ? touches(sim, c).kerb[0] : 0;
        if (k > over) { over = k; where = `${c.front.isLane ? 'lane' : 'turn'} ${c.front.id}`; }
      }
    },
  });
  return { ...r, buses, seen, over, where };
}

test('a bus that finds itself in the wrong lane gets over and goes its way, however late', () => {
  const { net, buses } = service(), signals = new SignalClock(nav), stuck = [];
  let n = 0;
  for (const [path, plan] of buses.plans) {
    const trip = new Timetable(routes).day(MONDAY).find((t) => buses.service(t)?.plan === plan), tried = new Set();
    let done = 0;
    for (const w of plan.walk()) for (const lane of [null, w.lane.left, w.lane.left?.left, w.lane.right, w.lane.right?.right]) {
      if (!lane && w.stop) done = w.stop.index + 1;
      if (!trip || !lane || lane.takes < 3 || lane.width < 2.8 || tried.has(lane) || !plan.over(lane, w.leg)) continue;
      tried.add(lane);
      for (const s of [14, lane.len * 0.55, lane.len - 12]) {
        if (s < 13 || s > lane.len - 11) continue;
        const sim = new Traffic({ nav, net, types: TYPES, signals, seed: 1 }), me = buses.service(trip);
        sim.buses = buses; me.leg = w.leg; me.next = done;
        const c = sim.make(BUS, lane, s, 0, me);
        n++;
        const strayed = buses.counts.strayed;
        let t = 0;
        for (; t < 200 && (c.on.includes(lane) || c.ghost === lane); t += 1 / 15) sim.step(1 / 15, t);
        // past the junction, on a street of its way
        for (const end = t + 200; t < end && sim.cars.includes(c) && !(c.front.isLane && c.front.junction !== lane.junction && c.on.length === 1); t += 1 / 15) sim.step(1 / 15, t);
        if (sim.cars.includes(c) && (c.still > 100 || c.on.includes(lane))) stuck.push(`${path}: lane ${lane.id} from ${s.toFixed(0)} of ${lane.len.toFixed(0)} m, stands on ${c.front.isLane ? 'lane' : 'turn'} ${c.front.id} at ${c.s.toFixed(0)}`);
        // giving its route up is for the last few metres only
        if (buses.counts.strayed > strayed && s < lane.len - 13) stuck.push(`${path}: gave up on lane ${lane.id} from ${s.toFixed(0)} of ${lane.len.toFixed(0)} m`);
        for (const l of net.lanes) l.cars.length = 0;
        for (const u of net.turns) u.cars.length = u.holders.length = 0;
      }
    }
  }
  assert.ok(n > 20, `${n} tries`);
  assert.deepEqual(stuck, []);
});

test('an hour of rush hour: buses serve their stops, nobody jams or scrapes', { timeout: 900000 }, (t) => {
  const r = run(process.env.QUICK ? 15 : 60, 200, 17 * 60), full = [...r.seen.values()].filter((q) => q.from > 2 && q.to < r.sim.time - 1_800_000_000 - 5);
  const due = full.reduce((n, q) => n + q.plan.stops.length, 0), got = full.reduce((n, q) => n + q.stops.size, 0);
  const past = {};
  for (const q of full) for (const o of q.plan.stops) if (!q.stops.has(o.index)) { const k = `${o.id} (${q.plan.path})`; past[k] = (past[k] ?? 0) + 1; }
  t.diagnostic(`driven past: ${JSON.stringify(past)}`);
  t.diagnostic(`${r.seen.size} buses, ${full.length} from edge to edge in ${Math.round(full.reduce((n, q) => n + q.to - q.from, 0) / full.length)} s on average, ${got} of ${due} stops; ${r.hits} scrapes, longest wait ${r.maxStill.toFixed(0)} s, wheels ${r.over.toFixed(2)} m over a kerb at most (${r.where})`);
  assert.equal(r.red + r.nan, 0);
  assert.ok(r.hits <= 2 && r.worst < 0.6, r.log.join('\n'));
  assert.equal(r.buses.counts.late + r.buses.counts.skipped + r.buses.counts.strayed, 0);
  assert.ok(got > due * 0.85, `${got} of ${due} stops`);
  assert.ok(r.maxStill < 150, `someone stood for ${r.maxStill} s`);
  assert.ok(r.over < 0.5, `${r.over} m at ${r.where}`);
  assert.ok(r.samples.at(-1).v > 3);
});

test('a race: no bus comes, those there leave, and they are back afterwards', { timeout: 300000 }, () => {
  const phase = { phase: 'idle' }, course = { project: () => ({ s: 0, d: 99 }), sample: () => ({ w: 8 }) };
  let on = 0, during = Infinity, after = 0, closure = null;
  run(8, 60, 17 * 60, (sim, t) => {
    closure ??= new RaceClosure(nav, () => ({ controller: phase, course }), (x, y, r, out) => { for (let i = 0; i < sim.cars.length; i++) out[i] = { x: 0, y: 0 }; return sim.cars.length; }, () => false);
    sim.o.visible ??= () => false;
    phase.phase = t > 60 && t < 300 ? 'race' : 'idle';
    closure.update(1 / 30);
    sim.target = closure.empty ? 0 : 60;
    const n = sim.cars.filter((c) => c.service).length;
    if (t < 60) on = Math.max(on, n); else if (t > 280 && t < 300) during = Math.min(during, n); else if (t > 300) after = Math.max(after, n);
  });
  assert.ok(on > 5, `${on} buses before`);
  assert.ok(during === 0, `${during} buses left in the race`);
  assert.ok(after > 3, `${after} buses after it`);
});

test('numbers on the map', () => {
  assert.equal(shorten(['61A', '61B', '61C', '61D', '71A', '71C', '28X', 'P3']), '61A-D 71A 71C 28X P3');
  const m = service().buses.map, list = tags(m.routes(), m.line);
  assert.ok(list.length >= 8 && list.length < 60, `${list.length} labels`);
  assert.ok(list.some((t) => t.text.includes('61A-D')) && list.every((t) => Number.isFinite(t.x + t.y)));
});
