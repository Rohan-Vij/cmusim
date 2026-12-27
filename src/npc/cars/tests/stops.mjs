// What somebody at a bus stop sees: the scheduled buses, the traffic and the people together at a few stops, and numbers for
// how a bus comes in, opens, loads and leaves. Not a test: it prints what to compare before and after a change.
//   node src/npc/cars/tests/stops.mjs [stop,stop,...] [minutes=20] [player: none|front|door] [--list]
import { pathToFileURL } from 'node:url';
import { SignalClock, TYPES } from './drive.mjs';
import { BUS, kerbAt, nav, service } from './buses.mjs';
import { groundAt } from './ground.mjs';
const { run, realCampus, MODE } = await import('../../people/tests/world.mjs');
const { Traffic } = await import('../sim.ts');
const { DOORS, Places } = await import('../places.ts');
const { heights } = await import('../heights.ts');
const { BEHIND } = await import('../busPlan.ts');
const { pose } = await import('../pose.ts');

const T = TYPES[BUS], HW = T.width / 2, BOARD = 64, WAITING = 6;
const med = (a) => (a.length ? [...a].sort((x, y) => x - y)[a.length >> 1] : NaN), max = (a) => (a.length ? Math.max(...a) : NaN), f = (v, d = 2) => (Number.isFinite(v) ? v.toFixed(d) : '-');

export function watch(id, minutes = 20, player = 'none', { seed = 3, day = 20815, minute = 1020 } = {}) {
  const { net, buses } = service(), world = realCampus();
  const stop = [...buses.plans.values()].flatMap((p) => p.stops).find((q) => q.id === id);
  if (!stop) throw new Error(`no route stops at ${id}`);
  const P = [0, 0, 0, 0]; stop.lane.at(stop.s, P);
  const at = [P[0] + P[3] * 5, P[1] - P[2] * 5];
  world.ground = groundAt; world.signals = new SignalClock(nav); world.center = at;
  const t0 = 1_800_000_000, dt = 1 / 30;
  // the player: a few metres off on the walk, or in the way of a bus at the stop
  const me = { x: at[0] + P[3] * 6, y: at[1] - P[2] * 6, vx: 0, vy: 0, radius: 0.35, z: undefined };
  let people = null, places = null;
  const far = (c) => (places.x[c.slot] - at[0]) ** 2 + (places.y[c.slot] - at[1]) ** 2 > 120 * 120;
  const sim = new Traffic({ net, nav, signals: world.signals, types: TYPES, seed, far, visible: (x, y) => Math.hypot(x - at[0], y - at[1]) < 90, focus: () => ({ x: at[0], y: at[1] }),
    bodies: (x, y, r, out) => { let n = people ? people.near(x, y, r, out) : 0; if (Math.hypot(me.x - x, me.y - y) < r) out[n++] = { ...me, yields: false }; return n; } });
  for (const _ of heights(net.tracks, groundAt));
  places = new Places(sim, 900);
  sim.buses = buses; sim.target = 200; sim.time = t0; buses.fill(sim, { day, minute }); sim.fill(true);

  const visits = [], open = new Map(), who = new Map(), saw = { through: 0, bySide: [], offSide: [], touch: 0, meet: 0, honks: 0, pops: 0 };
  const local = (c, x, y) => { const k = c.slot, dx = x - places.x[k], dy = y - places.y[k]; return { back: T.fo + T.wb / 2 - (dx * places.hx[k] + dy * places.hy[k]), right: dx * places.hy[k] - dy * places.hx[k] }; };
  const door = (back) => Math.min(...DOORS.map((d) => Math.abs(back - d)));
  let honks = 0;
  run(world, {
    seconds: minutes * 60, dt, t0, density: 1.6, busesOk: true, capacity: 400, cam: () => [at[0], at[1], 2], watch: false, players: () => (player === 'none' ? [] : [me]),
    env: { hour: (minute / 60) % 24, month: 10, day: 14, weekday: 3, tempC: 18, rain: 0, snow: 0, wet: 0, snowCover: 0, cloud: 0.2, sun: 25, storm: false },
    carsNear: (x, y, q, out) => places.near(x, y, q, out),
    onStep(ps, t) {
      people = ps;
      const st = ps.state, wall = { day, minute: minute + t / 60 };
      buses.step(sim, dt, wall); sim.step(dt, t0 + t + dt);
      for (const c of sim.cars) places.place(c, far(c));
      const here = sim.cars.filter((c) => c.service && c.stopLane === stop.lane && (Math.abs(c.stopAt - stop.s) < 0.5 || Math.abs(c.stopAt + BEHIND - stop.s) < 0.5) && stop.s - c.s < 60);
      for (const c of here) if (!open.has(c.id)) { const v = { c, bus: buses.routeOf(c.service).no, t, brake: 0, jerk: 0, a: c.a, stopped: -1, opened: -1, shut: -1, on: 0, off: 0, idle: 0, held: 0, doorway: 0, left: 0, wait: 0, creep: 0, reopen: 0 }; open.set(c.id, v); visits.push(v); }
      for (const v of open.values()) {
        const c = v.c;
        if (v.done) continue;
        if (!sim.cars.includes(c) || c.s > stop.s + 14 || c.front !== stop.lane) { v.done = true; continue; }
        if (v.stopped < 0) { v.brake = Math.max(v.brake, -c.a); v.jerk = Math.max(v.jerk, Math.abs(c.a - v.a) / dt); }
        else if (v.shut > 0 && c.v > 0.05) { v.go ??= t; v.up = Math.max(v.up ?? 0, c.a); }
        v.a = c.a;
        if (v.stopped < 0 && c.v < 0.05 && c.stopAt - c.s < 0.8) {
          v.stopped = t;
          const k = c.slot, hx = places.hx[k], hy = places.hy[k], side = (b) => { const o = T.fo + T.wb / 2 - b; return kerbAt(places.x[k] + hx * o + hy * HW, places.y[k] + hy * o - hx * HW, hx, hy); };
          v.gap = [side(DOORS[0]), side(DOORS[1]), side(10.5)]; v.angle = (Math.atan2(v.gap[1] - v.gap[0], DOORS[1] - DOORS[0]) * 180) / Math.PI; v.short = c.stopAt - c.s;
        }
        if (c.v < 0.05 && v.stopped > 0) v.still = t;
        if (c.doors > 0.6 && v.opened < 0) { v.opened = t; for (let i = 0; i < st.count; i++) if (ps.task[i] === WAITING && Math.hypot(st.x[i] - places.x[c.slot], -st.z[i] - places.y[c.slot]) < 10) v.wait++; }
        if (c.doors > 0.6 && v.shut > 0) { v.reopen++; v.shut = -1; }
        if (c.doors <= 0 && v.opened > 0 && v.shut < 0) { v.shut = t; for (let i = 0; i < st.count; i++) if (ps.task[i] === WAITING && ps.mode[i] === MODE.act && Math.hypot(st.x[i] - places.x[c.slot], -st.z[i] - places.y[c.slot]) < 10) v.left++; }
        let busy = 0;
        for (let i = 0; i < st.count; i++) {
          const q = local(c, st.x[i], -st.z[i]);
          if (Math.abs(q.right - HW) < 0.7 && q.back > -0.5 && q.back < T.length + 0.5) busy++;
        }
        v.doorway = Math.max(v.doorway, busy);
        if (c.doors > 0.6) { if (busy) v.used = t; }
        let tail = 0;
        for (let b = c; ;) { const n = b.front.cars[b.front.cars.indexOf(b) + 1]; if (!n || n.v > 1 || n.leader !== b) break; tail++; b = n; }
        if (v.stopped > 0) v.held = Math.max(v.held, tail);
      }
      if (player !== 'none') {
        const c = here.find((q) => q.v < 0.05 && q.doors > 0.6) ?? here[0];
        if (c && c.doors > 0.6 && !me.set) { // steps into its way while the doors are open, for 25 s
          const k = c.slot, o = T.fo + T.wb / 2 - (player === 'front' ? -1.5 : DOORS[0]), r = player === 'front' ? 0 : HW + 0.5;
          me.set = t; me.was = [me.x, me.y]; me.bus = c; me.x = places.x[k] + places.hx[k] * o + places.hy[k] * r; me.y = places.y[k] + places.hy[k] * o - places.hx[k] * r;
        } else if (me.set && t - me.set > 25) { [me.x, me.y] = me.was; me.set = 0; }
        if (me.set) { const q = local(me.bus, me.x, me.y); if (q.back > -0.2 && q.back < T.length && Math.abs(q.right) < HW + 0.2 && me.bus.v > 0.05) saw.touch += dt; if (me.bus.v > 0.1) saw.driven = (saw.driven ?? 0) + dt; }
        saw.honks = sim.counts.honks - honks;
      }
      // people: where they pass the bus's side, and whether anybody stands inside anybody
      if (process.env.TRACE) for (let i = 0; i < st.count; i++) if (ps.flags[i] & BOARD && Math.round(t / dt) % 6 === 0) for (const c of here) { const q = local(c, st.x[i], -st.z[i]); if (Math.abs(q.back) < 14) console.log(`${t.toFixed(1)} #${st.uid[i]} mode ${ps.mode[i]} wp ${ps.wi[i]}/${ps.wn[i]} back ${q.back.toFixed(2)} out ${(q.right - HW).toFixed(2)} v ${st.speed[i].toFixed(2)} doors ${c.doors.toFixed(1)}`); }
      const near = [];
      for (let i = 0; i < st.count; i++) if (Math.hypot(st.x[i] - at[0], -st.z[i] - at[1]) < 25) near.push(i);
      const now = new Set();
      for (const i of near) {
        const x = st.x[i], y = -st.z[i], u = st.uid[i]; now.add(u);
        const p = who.get(u);
        for (const c of here) {
          if (c.v > 0.05 || c.doors <= 0) continue;
          const q = local(c, x, y), inside = q.back > 0 && q.back < T.length && Math.abs(q.right) < HW;
          const v = open.get(c.id);
          if (!p && inside) { who.set(u, { inside: c, x, y, off: true }); v.off++; continue; }
          if (p && !p.inside && inside) { p.inside = c; if (ps.flags[i] & BOARD) { v.on++; saw.bySide.push(door(q.back)); } else saw.through++; }
          else if (p?.inside === c && !inside && p.off && !p.out) { p.out = true; saw.offSide.push(door(q.back)); if (q.right < 0) saw.through++; }
        }
        if (!who.has(u)) who.set(u, { x, y });
        for (const j of near) if (j > i && Math.hypot(st.x[j] - x, st.z[j] + y) < 0.3 && here.some((c) => c.doors > 0 && Math.abs(local(c, x, y).right) < 3 + HW)) saw.meet += dt;
      }
      // gone from sight outside the bus
      for (const [u, p] of who) if (!now.has(u)) { who.delete(u); if (p.boarding && !p.inside) saw.pops++; }
      for (const i of near) { const p = who.get(st.uid[i]); if (p) p.boarding = !!(ps.flags[i] & BOARD); }
    },
  });
  const V = visits.filter((v) => v.opened > 0 && v.shut > 0), g = V.map((v) => v.gap[0]);
  const free = V.map((v) => v.shut - Math.max(v.opened, v.used ?? 0));
  // one bus that opens its doors behind another that has them open
  let pairs = 0; for (const a of V) for (const b of V) if (a !== b && b.t > a.t && b.t < a.shut) pairs++;
  return { stop: `${id} ${stop.name}`, visits: V.length, V, saw, row: {
    'bus to kerb at the front door, m': `${f(med(g))} (${f(Math.min(...g))}..${f(max(g))})`, 'rear door': f(med(V.map((v) => v.gap[1]))), 'angle, deg': `${f(med(V.map((v) => Math.abs(v.angle))), 1)} / ${f(max(V.map((v) => Math.abs(v.angle))), 1)}`,
    'stops short by, m': f(max(V.map((v) => v.short))), 'braking median / most, m/s2': `${f(med(V.map((v) => v.brake)))} / ${f(max(V.map((v) => v.brake)))}`, 'pulling away, m/s2': f(max(V.map((v) => v.up ?? NaN).filter(Number.isFinite))),
    'doors open after, s': f(med(V.map((v) => v.opened - v.stopped)), 1), 'moves after shut, s': f(med(V.map((v) => (v.go ?? NaN) - v.shut).filter(Number.isFinite)), 1), 'doors open, s': `${f(med(V.map((v) => v.shut - v.opened)), 0)} (${f(Math.min(...V.map((v) => v.shut - v.opened)), 0)}..${f(max(V.map((v) => v.shut - v.opened)), 0)})`,
    'open with nobody at them, s': f(med(free), 0), on: V.reduce((a, v) => a + v.on, 0), off: V.reduce((a, v) => a + v.off, 0), 'waited there / left behind': `${V.reduce((a, v) => a + v.wait, 0)} / ${V.reduce((a, v) => a + v.left, 0)}`,
    'got on away from a door, median / most m': `${f(med(saw.bySide))} / ${f(max(saw.bySide))}`, 'got off away from a door': `${f(med(saw.offSide))} / ${f(max(saw.offSide))}`, 'walked through the bus': saw.through, 'vanished outside': saw.pops, 'most in the doorways at once': max(V.map((v) => v.doorway)), 'inside each other, s': f(saw.meet, 1),
    'cars held behind, most': max(V.map((v) => v.held)), 'came while another stood': pairs, reopened: V.reduce((a, v) => a + v.reopen, 0), ...(player === 'none' ? {} : { 'player touched, s': f(saw.touch, 1), 'moved with the player there, s': f(saw.driven ?? 0, 1), 'honks on the whole map': saw.honks }),
  } };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const a = process.argv.slice(2).filter((q) => !q.startsWith('--'));
  for (const id of (a[0] ?? '4409,2638,4407,1176').split(',')) {
    const t = performance.now(), r = watch(id, +(a[1] ?? 20), a[2]);
    console.log(`\n${r.stop}: ${r.visits} visits (${((performance.now() - t) / 1000).toFixed(0)} s)`);
    for (const [k, v] of Object.entries(r.row)) console.log(`  ${k.padEnd(42)} ${v}`);
    if (process.argv.includes('--list')) for (const v of r.V) console.log(`    ${v.bus} at ${f(v.t, 0)} s: open ${f(v.shut - v.opened, 0)} s, on ${v.on} off ${v.off}, waited ${v.wait}, left ${v.left}, gap ${v.gap.map((q) => f(q)).join(' ')}, brake ${f(v.brake)}, held ${v.held}`);
  }
}
