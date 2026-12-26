// What a passer-by sees: people and vehicles together on the real map and ground, a player strolling among them, and a
// count of everything that looks wrong within sight. Not a test: it prints numbers to compare before and after a change.
//   node src/npc/tests/audit.mjs [place|all] [minutes=5] [hour=12.3] [seed=3] [--list]
import { SignalClock, TYPES } from '../cars/tests/drive.mjs';
const { run, realCampus, MODE, ACT } = await import('../people/tests/world.mjs');
const { Traffic } = await import('../cars/sim.ts');
const { Places } = await import('../cars/places.ts');
const { heights } = await import('../cars/heights.ts');
const { groundAt } = await import('../cars/tests/ground.mjs');

const PLACES = { cut: [-64, -60], craig: [-269, -59], morewood: [212, -37], fifth: [-297, 215], mall: [150, -200] };
const args = process.argv.slice(2).filter((a) => !a.startsWith('--')), list = process.argv.includes('--list');
const which = args[0] ?? 'all', minutes = +(args[1] ?? 5), hour = +(args[2] ?? 12.3), seed = +(args[3] ?? 3);
/** what the app's renderer has clips for (SUPPORTED_ACTIVITIES in ../people/render.ts) */
const CLIPS = ['walk', 'jog', 'stand', 'talk', 'phone', 'sit', 'eat', 'wave', 'umbrella'];
const SEE = 40, SEE_CAR = 60, dt = 1 / 60;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const NAMES = Object.keys(ACT), MODES = Object.keys(MODE);

function audit(name, at) {
  const world = realCampus();
  world.ground = groundAt; world.signals = new SignalClock(world.nav); world.center = at;
  const t0 = 1_800_000_000;
  let people = null, places = null, sim = null;
  const me = { x: at[0], y: at[1], vx: 0, vy: 0, radius: 0.35, z: groundAt(at[0], at[1]) }, stroll = { code: -1, s: 0, lat: 0.4 };
  const far = (c) => (places.x[c.slot] - me.x) ** 2 + (places.y[c.slot] - me.y) ** 2 > 120 * 120;
  sim = new Traffic({
    nav: world.nav, signals: world.signals, types: TYPES, seed, far, visible: (x, y) => Math.hypot(x - me.x, y - me.y) < 250, focus: () => me,
    bodies: (x, y, r, out) => { let n = people ? people.near(x, y, r, out) : 0; if (Math.hypot(me.x - x, me.y - y) < r) out[n++] = { ...me, yields: false }; return n; },
  });
  for (const _ of heights(sim.net.tracks, groundAt));
  places = new Places(sim, 900);
  sim.target = 148; sim.time = t0; sim.fill(true);

  // ---- people
  const P = new Map(), n = {}, ex = {}, add = (k, v = 1, note) => { n[k] = (n[k] ?? 0) + v; if (note && (ex[k] ??= []).length < 12) ex[k].push(note()); };
  let seconds = 0, walking = 0, carS = 0, driving = 0;
  const kerb = [], stands = [], lateral = [], gaps = [], hover = [], sight = [];
  const C = new Map();
  function person(ps, i, t) {
    const st = ps.state, x = st.x[i], y = -st.z[i], id = st.uid[i], h = st.heading[i], v = st.speed[i], a = st.activity[i], m = ps.mode[i], z = st.y[i];
    let p = P.get(id);
    if (!p) { P.set(id, (p = { x, y, z, h, v, a, m, t, at: t, dh: 0, flips: [], still: 0, wait: 0, shuffle: 0, weave: [], touch: new Map() })); return; }
    if (t - p.t > 2 * dt) { Object.assign(p, { x, y, z, h, v, a, m, t, still: 0, wait: 0, shuffle: 0, weave: [] }); return; }
    p.t = t;
    const note = () => `${t.toFixed(1)}s #${id} ${MODES[m]} ${NAMES[a]} ${x.toFixed(1)},${y.toFixed(1)} v ${v.toFixed(2)}`;
    seconds += dt;
    const dx = x - p.x, dy = y - p.y, u = Math.hypot(dx, dy) / dt, dh = wrap(h - p.h) / dt, seat = m === MODE.settle || m === MODE.rise || p.m === MODE.settle || p.m === MODE.rise, sat = ps.sittingNow(i);
    if (!seat && !sat && m !== MODE.dodge) {
      if (v > 0.12) walking += dt;
      // feet: the clip steps at `v` along the heading; whatever else the body does is a slide
      if (u > 0.2 && u < 12) { const e = Math.abs(wrap(Math.atan2(dx, dy) - h)); if (e > 0.35) add('skate: moves askew of its heading (s)', dt, note); }
      if (v <= 0.12 && u > 0.08) add('skate: moves with its feet still (s)', dt, note);
      if (v > 0.12 && Math.abs(u - v) > 0.25) add('skate: legs at another speed (s)', dt, note);
      if (v > 0.12 && v < 0.5 && process.env.WHY) { const g = ps.gsize[i], l = ps.slotFor(ps.lead[i]); add(`why slow: ${MODES[m]} ${g > 1 ? (l === i ? 'leads' : 'follows') : 'alone'} ${ps.dbg?.[i] ?? ''}`, 1/60); }
      if (v > 0.12 && v < 0.5) { p.shuffle += dt; add('shuffle: walks slower than 0.5 m/s (s)', dt); if (p.shuffle > 1.5 && p.shuffle - dt <= 1.5) add('shuffle: longer than 1.5 s', 1, note); } else p.shuffle = 0;
      if (v <= 0.12 && Math.abs(dh) > 0.5) { add('pivot: turns on still feet (s)', dt); add('pivot: angle turned (deg)', Math.abs(dh) * dt * 57.3); p.piv = (p.piv ?? 0) + Math.abs(dh) * dt; if (p.piv > 0.8 && p.piv - Math.abs(dh) * dt <= 0.8) add('pivot: more than 45 deg', 1, note); } else if (Math.abs(dh) < 0.1) p.piv = 0;
      if (v > 0.8 && Math.abs(dh) > 2.2) { if (!p.whip) add('whip: turns over 125 deg/s at a walk', 1, note); p.whip = true; } else p.whip = false;
      // heading to and fro
      if (v > 0.5 && Math.abs(dh) > 0.35 && Math.sign(dh) !== p.side) { p.side = Math.sign(dh); p.weave.push(t); while (t - p.weave[0] > 3) p.weave.shift(); if (p.weave.length >= 4) { add('weave: 4 changes of side in 3 s', 1, note); p.weave.length = 0; } }
    }
    if (a !== p.a) { p.flips.push(t); while (t - p.flips[0] > 1.2) p.flips.shift(); if (p.flips.length >= 3) { add('flicker: 3 activities in 1.2 s', 1, note); p.flips.length = 0; } }
    // stopping in mid-walk and starting again
    if (m === MODE.route) {
      const w = ps.waitingNow(i);
      if (v < 0.1 && !w) { p.still += dt; if (p.still > 6 && p.still - dt <= 6) add('stands in the way for 6 s with nothing to wait for', 1, note); }
      else { if (p.still > 0.15 && p.still < 3 && v > 0.1) add('stop-start: halts under 3 s', 1, note); if (v > 0.1) p.still = 0; }
      if (w && v < 0.1) p.wait += dt; else if (p.wait > 0 && v > 0.3) { kerb.push(p.wait); if (p.wait < 0.8) add('kerb: hesitates under 0.8 s', 1, note); p.wait = 0; }
      if (ps.crossingNow(i) >= 0) { add('crossing (s)', dt); if (v < 0.25) { add('crossing: stands in the road (s)', dt, note); } }
    } else p.still = p.wait = 0;
    // the ground
    if (!seat && !sat) { const e = z - groundAt(x, y, z + 0.3); hover.push(e); if (e > 0.1) add('feet: over 10 cm above the ground (s)', dt, () => `${note()} ${e.toFixed(2)}`); else if (e < -0.1) add('feet: over 10 cm in the ground (s)', dt, () => `${note()} ${e.toFixed(2)}`); if (Math.abs(z - p.z) > 0.25) add('feet: jolted up or down', 1, note); }
    // others
    let close = 0;
    for (let j = 0; j < st.count; j++) {
      if (j === i) continue;
      const d = Math.hypot(st.x[j] - x, -st.z[j] - y);
      if (d < 2.5) close++;
      if (d > 0.62 || j < i || seat || sat || ps.sittingNow(j)) continue;
      const key = st.uid[j], mate = ps.lead[i] && ps.lead[i] === ps.lead[j];
      if (mate || ps.friend[i] === key || (v < 0.2 && st.speed[j] < 0.2)) continue;
      if (t - (p.touch.get(key) ?? -9) > 2) add(d < 0.45 ? 'brush: strangers' : 'near miss: strangers under 0.62 m', 1, note);
      p.touch.set(key, t);
    }
    if (close >= 5) add('clump: 5 or more within 2.5 m (s)', dt, note);
    const dm = Math.hypot(me.x - x, me.y - y);
    if (dm < 0.65 && !sat) { if (t - (p.touch.get(0) ?? -9) > 2) add('player: brushed', 1, note); p.touch.set(0, t); }
    if (dm < 3 && v < 0.1 && p.v >= 0.1 && m === MODE.route) add('player: somebody stops short near them', 1, note);
    p.x = x; p.y = y; p.z = z; p.h = h; p.v = v; p.a = a; p.m = m;
  }

  // ---- vehicles
  function vehicle(c, t) {
    const k = c.slot, x = places.x[k], y = places.y[k], hx = places.hx[k], hy = places.hy[k], h = Math.atan2(hx, hy), z = places.z[k];
    let q = C.get(c.id);
    if (!q || t - q.t > 2 * dt) { C.set(c.id, { x, y, z, h, v: c.v, a: c.a, t, stops: [], front: c.front, slow: 99, w: 0, dh: 0 }); return; }
    q.t = t; carS += dt;
    const note = () => `${t.toFixed(1)}s ${c.type.id}#${c.id} ${c.front.isLane ? 'lane' : c.front.kind} ${c.front.id} s ${c.s.toFixed(1)}/${c.front.len.toFixed(1)} ${x.toFixed(0)},${y.toFixed(0)} v ${c.v.toFixed(1)} a ${c.a.toFixed(1)} blk ${c.blocker} wall ${c.wall.toFixed(1)} gap ${c.leaderGap.toFixed(1)}`;
    const w = wrap(h - q.h) / dt;
    q.w += (w - q.w) * 0.15;
    if (c.v > 0.5) driving += dt;
    const lat = Math.abs(q.w * c.v);
    if (c.v > 1) { lateral.push(lat); if (lat > 3) add('car: over 3 m/s2 sideways (s)', dt, note); }
    if (c.a < -4) { if (!q.hard) add(c.blocker === 3 ? 'car: brakes over 4 m/s2 for people' : 'car: brakes over 4 m/s2', 1, note); q.hard = true; } else if (c.a > -2) q.hard = false;
    if (Math.abs(c.v - q.v) > 0.35 && !(c.doors > 0)) add('car: speed jumps in one frame', 1, note);
    // stop and go
    if (c.v < 0.2 && q.v >= 0.2) { q.stops.push(t); while (t - q.stops[0] > 8) q.stops.shift(); if (q.stops.length >= 3) { add('car: 3 stops in 8 s', 1, note); q.stops.length = 0; } if (c.leader && c.leaderGap < 12) gaps.push(c.leaderGap); }
    if (c.leader && c.v > 4 && c.leaderGap / c.v < 0.6) add('car: under 0.6 s behind another (s)', dt, note);
    // stop signs and signals
    if (c.front.isLane) { if (c.front.len - c.s < 4) q.slow = Math.min(q.slow, c.v); }
    if (c.front !== q.front) {
      if (!c.front.isLane) {
        if (q.front.sign === 'stop') { add('car: stop signs passed'); if (q.slow > 0.5) add('car: stop sign not stopped at', 1, note); }
        if (c.front.kind !== 'straight') { add('car: turns'); if (!c.signal) add('car: turns without a signal', 1, note); }
      }
      q.front = c.front; q.slow = 99;
    }
    if (Math.abs(z - q.z) / Math.max(0.02, Math.hypot(x - q.x, y - q.y)) > 0.35 && c.v > 1) add('car: jolted up or down', 1, note);
    if (c.v < 0.2 && c.blocker === 3) add('car: stands for people (s)', dt);
    Object.assign(q, { x, y, z, h, v: c.v, a: c.a });
  }

  const seen = new Map();
  const r = run(world, {
    seconds: minutes * 60, dt, t0, density: 1, busesOk: true, capacity: 400, seed: seed + 4, activities: CLIPS, watch: false,
    cam: () => [me.x, me.y, me.z + 1.7], players: () => [me],
    env: { hour, month: 10, day: 14, weekday: 3, tempC: 14, rain: 0, snow: 0, wet: 0, snowCover: 0, cloud: 0.2, sun: hour > 7 && hour < 18.5 ? 30 : -20, storm: false },
    carsNear: (x, y, q, out) => places.near(x, y, q, out),
    onStep(ps, t) {
      people = ps;
      // the player strolls the walks near the start, now and then stands
      const g = ps.graph;
      if (stroll.code < 0) { let b = 1e9; for (let e = 0; e < g.nEdges; e++) { const d = Math.hypot(g.nx[g.ea[e]] - at[0], g.ny[g.ea[e]] - at[1]); if (d < b && g.comp[g.ea[e]] === g.main && g.len[e] > 8) { b = d; stroll.code = e * 2; } } }
      const stand = t % 60 > 45, v = stand ? 0 : 1.5;
      stroll.s += v * dt;
      while (stroll.s > g.len[stroll.code >> 1]) {
        const node = g.end(stroll.code), out = [];
        for (let e = 0; e < g.nEdges; e++) for (const c of [e * 2, e * 2 + 1]) if (g.start(c) === node && c !== (stroll.code ^ 1) && Math.hypot(g.nx[g.end(c)] - at[0], g.ny[g.end(c)] - at[1]) < 90) out.push(c);
        stroll.s -= g.len[stroll.code >> 1];
        stroll.code = out.length ? out[Math.floor(Math.abs(Math.sin(node * 12.9 + t)) * out.length)] : stroll.code ^ 1;
      }
      g.at(stroll.code, stroll.s);
      const nx = g.x + g.ty * 0.4, ny = g.y - g.tx * 0.4;
      me.vx = (nx - me.x) / dt; me.vy = (ny - me.y) / dt;
      if (Math.hypot(me.vx, me.vy) > 4) me.vx = me.vy = 0;
      me.x = nx; me.y = ny; me.z = groundAt(nx, ny, me.z + 0.3);
      sim.step(dt, t0 + t + dt);
      for (const c of sim.cars) { places.place(c, far(c)); if (Math.hypot(places.x[c.slot] - me.x, places.y[c.slot] - me.y) < SEE_CAR) vehicle(c, t); }
      const st = ps.state;
      let near = 0;
      for (let i = 0; i < st.count; i++) if (Math.hypot(st.x[i] - me.x, -st.z[i] - me.y) < SEE) { near++; person(ps, i, t); }
      sight.push(near);
      if (Math.round(t / dt) % 15 === 0) { // vanished or appeared in view of the player
        const now = new Set();
        for (const c of sim.cars) { now.add(c.id); const d = Math.hypot(places.x[c.slot] - me.x, places.y[c.slot] - me.y); if (t > 1 && !seen.has(c.id) && d < 200) add('car: appears within 200 m', 1, () => `${t.toFixed(1)}s #${c.id} ${d.toFixed(0)} m, lane ${c.front.id}`); seen.set(c.id, d); }
        for (const [id, d] of seen) if (!now.has(id)) { if (d < 200) add('car: vanishes within 200 m', 1, () => `${t.toFixed(1)}s #${id} ${d.toFixed(0)} m`); seen.delete(id); }
      }
    },
  });
  const q = (a, f) => { a.sort((x, y) => x - y); return a.length ? a[Math.min(a.length - 1, Math.floor(a.length * f))] : 0; };
  console.log(`\n== ${name}, ${hour} h, ${minutes} min, seed ${seed}: ${(seconds / 3600).toFixed(2)} person-hours in sight (${(100 * walking / seconds).toFixed(0)} % walking), ${(carS / 3600).toFixed(2)} vehicle-hours`);
  console.log(`   in sight at once: median ${q(sight, 0.5)}, least ${q(sight, 0)}, most ${q(sight, 1)}; empty ${(100 * sight.filter((k) => k === 0).length / sight.length).toFixed(0)} % of the time`);
  console.log(`   kerb: ${kerb.length} waits, median ${q(kerb, 0.5).toFixed(1)} s, longest ${q(kerb, 1).toFixed(0)} s; feet off the ground 1 % ${q(hover, 0.01).toFixed(2)}, 99 % ${q(hover, 0.99).toFixed(2)} m`);
  console.log(`   cars: sideways 99 % ${q(lateral, 0.99).toFixed(1)}, most ${q(lateral, 1).toFixed(1)} m/s2; gap when stopped median ${q(gaps, 0.5).toFixed(1)}, least ${q(gaps, 0).toFixed(1)} m; clamps ${sim.counts.clamps}; cpu ${r.saw.ms.toFixed(3)} ms people`);
  for (const k of Object.keys(n).sort()) {
    const car = k.startsWith('car'), per = n[k] / ((car ? carS : seconds) / 3600);
    console.log(`   ${k.padEnd(58)} ${n[k].toFixed(k.includes('(s)') ? 1 : 0).padStart(8)}  ${per.toFixed(1).padStart(8)} per ${car ? 'vehicle' : 'person'}-hour`);
    if (list && ex[k]) for (const e of ex[k].slice(0, 4)) console.log(`        ${e}`);
  }
}
for (const [k, at] of Object.entries(PLACES)) if (which === 'all' || which === k) audit(k, at);
