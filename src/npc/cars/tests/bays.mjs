// How a standing bus is in the way of the traffic, at every stop of the routes.
//   node src/npc/cars/tests/bays.mjs [bus_routes.json]            the share of its body in the through lane, its doors to the kerb
//   node src/npc/cars/tests/bays.mjs --drive [minutes] [cars]     rush hour: who gets past, who waits, how it comes and goes
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
import { drive, SignalClock, TYPES } from './drive.mjs';
import { BUS, kerbAt, nav, routes, service, touches } from './buses.mjs';
const { Traffic } = await import('../sim.ts');
const { pose } = await import('../pose.ts');
const { bayAt } = await import('../busPlan.ts');
const { DOORS } = await import('../places.ts');

const T = TYPES[BUS], P = {}, q4 = [0, 0, 0, 0];

/** the share of a bus's body that is over its lane, and the gaps from its two doors to the kerb */
export function standing(sim, c) {
  pose(sim, c, P);
  const lane = c.front; let n = 0, on = 0;
  for (let a = 0.25; a < T.length; a += 0.5) {
    lane.at(Math.max(0, c.s - a), q4);
    for (let b = -T.width / 2 + 0.05; b < T.width / 2; b += 0.1) {
      const f = T.fo + T.wb / 2 - a, x = P.x + P.hx * f + P.hy * b, y = P.y + P.hy * f - P.hx * b;
      n++; if (Math.abs((x - q4[0]) * q4[3] - (y - q4[1]) * q4[2]) < lane.width / 2) on++;
    }
  }
  const kerb = DOORS.map((d) => { const f = T.fo + T.wb / 2 - d; return kerbAt(P.x + P.hx * f + (P.hy * T.width) / 2, P.y + P.hy * f - (P.hx * T.width) / 2, P.hx, P.hy); });
  lane.at(c.s - T.length / 2, q4);
  return { share: on / n, kerb, angle: (Math.asin(P.hx * q4[3] - P.hy * q4[2]) * 180) / Math.PI };
}

/** every stop as a bus stands at it */
export function table(data = routes) {
  const { net, buses } = service(data), sim = new Traffic({ nav, net, types: TYPES, signals: null, seed: 1 }), out = new Map();
  let bay = null;
  sim.buses = { bay: (c, o) => bayAt(bay, o) };
  for (const plan of buses.plans.values()) for (const { stop: s } of plan.walk()) {
    if (!s || out.has(s.id)) continue;
    bay = { at: s.s, pull: s.pull, ease: s.ease ?? 9, out: s.out ?? 9 };
    const c = { type: T, service: {}, on: [s.lane], on0: [0], odo: s.s, lat: 0, latOdo: -1, route: [], front: s.lane, get s() { return this.odo; } };
    out.set(s.id, { name: s.name, pull: s.pull, places: s.ease2 ? 2 : 1, ...standing(sim, c) });
  }
  return out;
}

/** two buses that come to stop `id` one after the other over the junction before it, on an empty road */
export function pair(id) {
  let buses, stop, plan, from, a, b, both = 0;
  const v = [{ wheels: -3 }, { wheels: -3 }];
  const come = (sim, back) => sim.make(BUS, from.lane, from.lane.len - back, 4, { trip: { route: 0, dir: 0, day: 0, n: 0, at: 0, seed: 7 }, plan, leg: from.leg, next: stop.index, sign: 0, back: 0, waited: 0, bay: null, idle: 0 });
  const r = drive({
    nav, signals: new SignalClock(nav), minutes: 4, cars: 0, seed: 1,
    setup(sim) { buses = service(undefined, sim.net).buses; sim.buses = buses; for (const p of buses.plans.values()) { const s = p.stops.find((q) => q.id === id && q.ease2); if (s) { stop = s; plan = p; from = p.walk().find((w) => w.turn?.to === s.lane); break; } } },
    each(sim, dt, t) {
      if (!a) { a = come(sim, 2); b = come(sim, 18); return; }
      [a, b].forEach((c, k) => {
        if (!c || c.front !== stop.lane) return;
        const w = v[k];
        w.wheels = Math.max(w.wheels, touches(sim, c).kerb[0]);
        if (c.v < 0.02 && c.doors > 0.9 && !w.kerb) Object.assign(w, standing(sim, c));
        if (w.kerb && !c.stopLane) w.outAt ??= t;
      });
      if (b && a.doors > 0.9 && b.doors > 0.9) both += dt;
    },
  });
  return { first: v[0], second: v[1], both, hits: r.hits };
}

/** rush hour with `cars` others; what happens at the stops `ids` */
export function visits(ids, minutes = 15, cars = 260, minute = 1020) {
  const all = [], open = new Map();
  let buses;
  const r = drive({
    nav, signals: new SignalClock(nav), minutes, cars, seed: 2,
    setup(sim) { buses = service(undefined, sim.net).buses; sim.buses = buses; buses.fill(sim, { day: 20815, minute }); },
    each(sim, dt, t) {
      buses.step(sim, dt, { day: 20815, minute: minute + t / 60 });
      if (Math.round(t / dt) % 3) return;
      for (const c of sim.cars) {
        const s = c.service; let v = open.get(c.id);
        if (!v && s && c.stopLane) {
          const stop = s.plan.stops[s.next];
          if (stop && ids.includes(stop.id) && c.stopAt - c.s < 45) open.set(c.id, (v = { id: stop.id, stop, bus: c.id, second: Math.abs(c.stopAt - stop.s) > 1, share: null, passed: new Set(), queued: 0, shutAt: 0, wait: 0, stoodAt: 0, side: 0, wheels: -3, brake: 0, behind: new Map() })), all.push(v);
        }
        if (!v || !s || v.gone) continue;
        if (c.front !== v.stop.lane) { v.gone = t; continue; }
        v.wheels = Math.max(v.wheels, touches(sim, c).kerb[0]);
        if (c.v < 0.02 && c.doors > 0.9 && !v.share) { Object.assign(v, standing(sim, c)); v.stoodAt = t; }
        if (v.share !== null && c.stopLane) {
          if (c.dwell < 0 && c.doors <= 0) { v.shutAt ||= t; v.signal = c.signal; }
          for (const o of v.stop.lane.cars) if (o !== c) {
            const f = o.sOn(v.stop.lane), was = v.behind.get(o.id);
            if (f < c.s - T.length) v.behind.set(o.id, true); else if (was && f - o.type.length > c.s) v.passed.add(o.id);
          }
          const b = v.stop.lane.cars.filter((o) => o !== c && o.leader === c && o.v < 0.5).length;
          v.queued = Math.max(v.queued, b);
        }
        if (v.share !== null && !c.stopLane && !v.outAt) { v.outAt = t; v.shutAt ||= t; v.signal ??= c.signal; }
        if (v.outAt && t - v.outAt < 1.5) v.outSignal = c.signal;
        if (v.outAt && t - v.outAt < 5) for (const o of v.stop.lane.cars) if (o.leader === c) v.brake = Math.max(v.brake, -o.a);
      }
    },
  });
  return { r, all: all.filter((v) => v.share !== null) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const a = process.argv.slice(2);
  if (a[0] === '--drive') {
    const { r, all } = visits((process.env.STOPS ?? '4407,7117,2638').split(','), +(a[1] ?? 15), +(a[2] ?? 260));
    for (const v of all) console.log(`${v.id} bus ${v.bus}${v.second ? ' (second place)' : ''}: in the lane ${(v.share * 100).toFixed(0)} %, doors ${v.kerb.map?.((k) => k.toFixed(2)) ?? ''} angle ${v.angle.toFixed(1)}, passed by ${v.passed.size}, held ${v.queued}, waited for a gap ${v.outAt ? (v.outAt - v.shutAt).toFixed(1) : '-'} s signal ${v.signal} then ${v.outSignal}, wheels ${v.wheels.toFixed(2)}, then braked for with ${v.brake.toFixed(1)} m/s2`);
    console.log({ hits: r.hits, worst: r.worst, red: r.red, still: Math.round(r.maxStill), log: r.log.slice(0, 6), ms: r.ms.toFixed(3) });
  } else {
    const was = a[0] ? table(JSON.parse(fs.readFileSync(a[0], 'utf8'))) : null;
    for (const [id, s] of table()) { const f = (o) => (o ? `${(o.share * 100).toFixed(0).padStart(3)} % ${o.kerb.map((k) => k.toFixed(2)).join('/')}` : ''); console.log(id.padEnd(6), s.name.padEnd(46), was ? `${f(was.get(id))}  ->  ` : '', f(s), s.pull >= 2.9 ? `clear of the lane, room for ${s.places}` : ''); }
  }
}
