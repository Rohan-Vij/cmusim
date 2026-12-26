// node --test src/npc/people/tests/sim.test.mjs     (Node >= 23; NPC_NAV=<file> also runs the real map, as does public/data/npc_nav.json)
// Long headless runs of the people simulation, watched every step (tests/world.mjs): nobody in walls or through each other, nobody on
// a red light, nobody stuck or popping in view; the activity mix by hour, season and weather; reactions; determinism; CPU.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ACT, demand, ENV, miniCampus, MODE, PeopleSim, realCampus, run, summary, WalkGraph } from './world.mjs';
import { ACTIVITIES } from '../../types.ts';

const worlds = [miniCampus(), realCampus()].filter(Boolean);
const WINTER = { month: 12, day: 25, weekday: 5, tempC: -3, sun: 20 };
const share = (saw, ...names) => { let s = 0, t = 0; for (let k = 0; k < 16; k++) { t += saw.acts[k]; if (names.some((n) => ACT[n] === k)) s += saw.acts[k]; } return s / Math.max(1, t); };

function rules(r, what) {
  const s = summary(r), say = `${what}: ${JSON.stringify(s)} ${JSON.stringify(r.saw.popList.slice(0, 6))} ${JSON.stringify(r.saw.worstWall.slice(0, 4))}`;
  assert.ok(s.wall <= r.saw.agentSteps * 5e-5, `in walls: ${say}`);
  assert.ok(s.through <= r.saw.agentSteps * 5e-6, `through walls: ${say}`);
  assert.ok(r.saw.overlaps < 12 + 0.002 * r.saw.pairs, `overlapping: ${say}`);
  assert.ok(s.deep <= 3 + r.saw.pairs * 0.0005, `through each other: ${say}`);
  assert.equal(s.red, 0, `on red: ${say}`);
  assert.equal(s.stuckN, 0, `stuck: ${say}`);
  assert.equal(s.popIn, 0, `appeared in view: ${say}`);
  assert.equal(s.popOut, 0, `vanished in view: ${say}`);
  assert.equal(s.jump, 0, `teleported: ${say}`);
  assert.ok(s.spin < 5, `spinning: ${say}`);
  assert.ok(s.slidePct < 1.5, `feet slide: ${say}`);
  assert.ok(s.flick < r.saw.steps * 0.004 + 5, `clips flicker: ${say}`);
  return s;
}

test('activity codes match the contract', () => {
  assert.deepEqual(Object.keys(ACT), [...ACTIVITIES]);
  Object.values(ACT).forEach((v, i) => assert.equal(v, i));
});

test('demand: people follow the hour, the calendar and the weather', () => {
  const o = (e) => demand.outdoors(ENV(e));
  assert.ok(o({ hour: 12.2 }) > 4 * o({ hour: 3 }));
  assert.ok(o({ hour: 11.92 }) > 1.3 * o({ hour: 11.6 }), 'class change');
  assert.ok(o({ hour: 12, rain: 0.7, wet: 1 }) < 0.75 * o({ hour: 12 }));
  assert.ok(o({ hour: 12, weekday: 0 }) < o({ hour: 12 }));
  assert.ok(o({ hour: 12, ...WINTER }) > 0.15, 'a winter break noon is not empty');
  assert.equal(demand.sunbathing(ENV({ ...WINTER, tempC: 21 })), 0);
  assert.equal(demand.sunbathing(ENV({ month: 9, tempC: 24 })), 1);
  const w = new Float32Array(9);
  demand.wants(ENV({ rain: 0.5, wet: 1 }), w);
  assert.equal(w[demand.WANT.lawn], 0);
  assert.equal(w[demand.WANT.cafe], 0);
});

const CASES = [
  ['clear noon through a class change', { hour: 11.75 }, 420, 1],
  ['autumn rush at 17:00', { hour: 17, month: 10, tempC: 12 }, 240, 1],
  ['rain', { hour: 13, rain: 0.6, wet: 1, cloud: 1 }, 240, 1],
  ['Christmas noon', { hour: 12, ...WINTER }, 240, 1],
  ['snowy evening', { hour: 19, ...WINTER, day: 5, snow: 0.6, snowCover: 0.8, sun: -20, cloud: 1 }, 240, 1],
  ['night', { hour: 1.5, sun: -40, tempC: 12 }, 240, 1],
  ['crowded', { hour: 12.2 }, 240, 2],
];
for (const world of worlds) {
  for (const [what, e, seconds, density] of CASES) {
    test(`${world.name}: ${what}`, () => {
      const r = run(world, { seconds, density, cars: world.name === 'mini', env: (t) => ENV({ ...e, hour: (e.hour + t / 3600) % 24 }) });
      const s = rules(r, what);
      if (world.name === 'mini') assert.equal(s.hits, 0, `run over: ${JSON.stringify(r.saw.popList.slice(0, 4))}`);
      assert.ok(r.saw.people > 3, 'nobody there');
      if (e.month === 12) assert.equal(share(r.saw, 'lie', 'sitGround', 'throw'), 0, 'lying in the snow');
      if (e.rain) { assert.ok(share(r.saw, 'umbrella') > 0.3); assert.ok(share(r.saw, 'lie', 'sitGround', 'eat', 'sitLaptop') < 0.02); }
      if (what.startsWith('clear noon')) for (const a of ['walk', 'phone', 'sit', 'sitGround', 'eat', 'talk', 'jog', 'dogwalk', 'stand']) assert.ok(share(r.saw, a) > 0, `nobody does ${a}`);
      if (what === 'night') assert.ok(share(r.saw, 'lie', 'sitGround', 'sitLaptop') < 0.03);
    });
  }

  test(`${world.name}: a player strolls through, a buggy races through`, () => {
    // back and forth along the walk nearest the middle
    const g = world.nav.edges.map((q, i) => [q, i]).filter(([q]) => q.kind !== 'crosswalk' && q.kind !== 'steps' && Math.hypot(q.path[0][0] - q.path.at(-1)[0], q.path[0][1] - q.path.at(-1)[1]) > 38)
      .sort(([a], [b]) => Math.hypot(a.path[0][0] - world.center[0], a.path[0][1] - world.center[1]) - Math.hypot(b.path[0][0] - world.center[0], b.path[0][1] - world.center[1]))[0][0];
    const [ax, ay] = g.path[0], [bx, by] = g.path.at(-1), L = Math.hypot(bx - ax, by - ay);
    for (const [v, radius] of [[1.6, 0.35], [9, 0.8]]) {
      const at = (t) => { const s = (v * t) % (2 * L), f = s < L; const q = f ? s : 2 * L - s; return { x: ax + ((bx - ax) * q) / L, y: ay + ((by - ay) * q) / L, vx: ((bx - ax) / L) * v * (f ? 1 : -1), vy: ((by - ay) / L) * v * (f ? 1 : -1), radius }; };
      let close = 0, steps = 0, waves = 0;
      const r = run(world, {
        seconds: 200, env: ENV({ hour: 12.1 }), cam: (t) => { const p = at(t); return [p.x, p.y, 3]; }, players: (t) => [at(t)],
        onStep(sim, t) { const p = at(t), s = sim.state; steps++; for (let i = 0; i < s.count; i++) { const d = Math.hypot(s.x[i] - p.x, -s.z[i] - p.y); if (d < radius + 0.12) close++; if (s.activity[i] === ACT.wave) waves++; } },
      });
      assert.ok(close / steps < 0.03, `the player at ${v} m/s touches people ${((100 * close) / steps).toFixed(1)} % of the time`);
      if (v > 5) assert.ok(r.sim.count.dodges > 2, 'nobody jumps aside');
      else assert.equal(r.sim.count.dodges, 0, 'people jump away from someone walking');
      assert.equal(r.saw.popIn + r.saw.popOut, 0);
      assert.equal(r.saw.stuckAgents.size, 0);
      void waves;
    }
  });

  /** the best of up to four rounds: another program on the PC slows one down, a real regression all of them */
  const best = (limit, round) => { let ms = Infinity; for (let k = 0; k < 4 && ms >= limit; k++) ms = Math.min(ms, round()); return ms; };

  test(`${world.name}: flying fast seeds only beyond sight`, () => {
    const [cx, cy] = world.center;
    for (const v of [45, 135]) {
      const r = run(world, { seconds: 40, env: ENV({ hour: 12 }), cam: (t) => { const s = (v * t) % 1200, q = s < 600 ? s - 300 : 900 - s; return [cx + q, cy + q * 0.2, 70]; } });
      assert.equal(r.saw.popIn, 0, JSON.stringify(r.saw.popList.slice(0, 5)));
      assert.equal(r.saw.popOut, 0, JSON.stringify(r.saw.popList.slice(0, 5)));
      const ms = Math.min(r.saw.median, r.saw.median < 0.45 ? 9 : best(0.45, () => run(world, { seconds: 20, env: ENV({ hour: 12 }), cam: (t) => { const s = (v * t) % 1200, q = s < 600 ? s - 300 : 900 - s; return [cx + q, cy + q * 0.2, 70]; } }).saw.median));
      assert.ok(ms < 0.45, `${ms} ms a frame`);
    }
  });

  test(`${world.name}: 400 people stay in the CPU budget`, () => {
    let r;
    const ms = best(0.4, () => (r = run(world, { seconds: 60, dt: 1 / 60, density: 3, env: ENV({ hour: 12 }) })).saw.median);
    console.log(`  ${world.name}: ${r.saw.people.toFixed(0)} people, ${r.saw.median.toFixed(3)} ms a frame (mean ${r.saw.ms.toFixed(3)}), worst ${r.saw.worstMs.toFixed(2)} ms`);
    assert.ok(ms < 0.4, `${ms.toFixed(3)} ms`);
  });
}

test('same seed and clock, same people', () => {
  const w = worlds[0], hash = () => { const { sim } = run(w, { seconds: 45, cars: true, env: ENV({ hour: 12 }) }); const s = sim.state; let h = s.count; for (let i = 0; i < s.count; i++) h = (Math.imul(h, 31) + Math.round(s.x[i] * 1000) + Math.round(s.z[i] * 1000) * 7 + s.activity[i]) | 0; return h; };
  assert.equal(hash(), hash());
});

test('a bus: people get on and off, and only then', () => {
  // it stands with its front door where the line at the stop begins
  const w = worlds[0], [sx] = w.nav.spots.find((s) => s.kind === 'busstop').at, bx = sx + 4.9;
  const box = { x: bx, y: 4.6, hx: -1, hy: 0, hw: 1.27, hl: 6.1, waited: 0, doors: [4.9, -0.3], free: [0, 0] };
  const bus = [-5, -2.5, 0, 2.5, 5].map((dx) => ({ x: bx + dx, y: 4.6, vx: 0, vy: 0, radius: 1.3, open: true, box }));
  let here = false, before = -1;
  const near = (x, y, r, out) => { let n = 0; if (here) for (const b of bus) if (Math.hypot(b.x - x, b.y - y) < r) out[n++] = b; return n; };
  const r = run(w, { seconds: 420, density: 2, env: ENV({ hour: 17.3 }), carsNear: near, busesOk: true, onStep(sim, t) { here = t > 120 && (t % 90 > 30 && t % 90 < 55); if (t < 120) before = sim.count.boarded; } });
  assert.equal(before, 0); // (four times a bus, three at most get off each)
  assert.ok(r.sim.count.boarded > 0, 'nobody boarded');
  assert.ok(r.sim.count.alighted > 0 && r.sim.count.alighted <= 12, `${r.sim.count.alighted} got off`);
});

test('sitting: exactly on the seat, facing its way', () => {
  const w = worlds[0], seats = w.nav.spots.filter((s) => s.kind === 'bench' || s.kind === 'cafe');
  let n = 0;
  run(w, { seconds: 150, density: 2, env: ENV({ hour: 12.3 }), onStep(sim) {
    const s = sim.state;
    for (let i = 0; i < s.count; i++) {
      if (sim.mode[i] !== MODE.act || ![ACT.sit, ACT.sitLaptop, ACT.eat].includes(s.activity[i])) continue;
      n++;
      const x = s.x[i], y = -s.z[i], q = seats.find((p) => Math.abs((x - p.at[0]) * Math.sin(p.heading) + (y - p.at[1]) * Math.cos(p.heading)) < 0.02 && Math.hypot(x - p.at[0], y - p.at[1]) < 0.35);
      assert.ok(q, `sitting in the air at ${x}, ${y}`);
      assert.ok(Math.abs(Math.sin((s.heading[i] - q.heading) / 2)) < 0.02, 'facing the wrong way');
      assert.ok(Math.abs(s.seat[i] - q.z) < 1e-3);
    }
  } });
  assert.ok(n > 1000);
});

test('bridges: people start on the deck, and on the ground beneath it', () => {
  const nav = { nodes: [[0, 0], [80, 0], [40, -40], [40, 40]], spots: [], lanes: [], turns: [], junctions: [], edges: [
    { a: 0, b: 1, path: [[0, 0], [80, 0]], width: 4, kind: 'path', z: [6, 6] },
    { a: 2, b: 3, path: [[40, -40], [40, 40]], width: 4, kind: 'path' }] };
  const ground = (x, y, near = Infinity) => (Math.abs(y) < 3 && x > -1 && x < 81 && near + 0.7 >= 6 ? 6 : 0);
  const g = new WalkGraph(nav, null);
  assert.equal(g.deck(0, 40), 6); assert.equal(g.deck(1, 10), 6); assert.ok(Number.isNaN(g.deck(2, 40)));
  const sim = new PeopleSim({ nav, signals: { walk: () => true, green: () => true, left: () => 0, amber: () => false }, ground, time: () => 0, mask: null });
  const y = (x, yy, level) => sim.state.y[sim.add(x, yy, 0, level)];
  assert.equal(y(40, 0, g.deck(0, 40)), 6);
  assert.equal(y(40, 1, g.deck(2, 41)), 0);
});

// the renderer has clips for some activities only (its SUPPORTED_ACTIVITIES)
const MISSING = ['sitGround', 'lie', 'photo', 'throw', 'catch', 'dogwalk'];
const SETS = [
  ['no clips on the ground', ACTIVITIES.filter((a) => !MISSING.includes(a))],
  ['nor a laptop', ACTIVITIES.filter((a) => !MISSING.includes(a) && a !== 'sitLaptop')],
];
const LANDMARKS = { mini: [{ x: 0, y: 197 }], real: [{ x: 221.7, y: -95.3 }, { x: 174.5, y: -306.8 }] };
/** every state of every step, from the first */
const watch = (set, extra) => ({ activities: set, onStep(sim, t, k) {
  const s = sim.state;
  for (let i = 0; i < s.count; i++) if (!set.includes(ACTIVITIES[s.activity[i]])) assert.fail(`${ACTIVITIES[s.activity[i]]} at ${t.toFixed(2)} s`);
  extra?.(sim, t, k);
} });
for (const world of worlds) {
  for (const [name, set] of SETS) for (const [what, e, seconds, density] of [...CASES, ['warm evening', { hour: 18.5, tempC: 23, sun: 15 }, 200, 1], ['morning', { hour: 7.4, tempC: 14, sun: 12 }, 200, 1]]) {
    if (name === 'nor a laptop' && !/noon through|rain/.test(what)) continue;
    test(`${world.name}, ${name}: ${what}`, () => {
      let lawn = 0, alone = 0, steps = 0;
      const r = run(world, {
        seconds, density, cars: world.name === 'mini', landmarks: LANDMARKS[world.name], env: (t) => ENV({ ...e, hour: (e.hour + t / 3600) % 24 }),
        ...watch(set, (sim, t, k) => {
          if (k % 30) return;
          const on = new Map();
          for (let i = 0; i < sim.n; i++) { const p = sim.spot[i]; if (p >= 0 && sim.mode[i] === MODE.act && sim.spots[p].kind === 'lawn') on.set(p, (on.get(p) ?? 0) + 1); }
          steps++; for (const n of on.values()) { lawn += n; if (n < 2) alone++; }
        }),
      });
      rules(r, what);
      assert.equal(r.sim.ball.n, 0, 'frisbee without the clips');
      if (what.startsWith('clear noon')) {
        for (const a of ['walk', 'phone', 'sit', 'eat', 'talk', 'jog', 'stand']) assert.ok(share(r.saw, a) > 0, `nobody does ${a}`);
        assert.ok(lawn / steps > 4, `the lawns are empty: ${(lawn / steps).toFixed(1)} people`);
        assert.ok(alone / steps < 0.2 * (lawn / steps), `alone on a lawn: ${(alone / steps).toFixed(1)} of ${(lawn / steps).toFixed(1)}`);
        console.log(`  ${world.name}, ${name}: ${(lawn / steps).toFixed(1)} on lawns (${(alone / steps).toFixed(1)} alone);`, JSON.stringify(summary(r).acts));
      }
    });
  }
  test(`${world.name}, no clips on the ground: reactions to a player, flying`, () => {
    const set = SETS[0][1], [cx, cy] = world.center;
    run(world, { seconds: 90, env: ENV({ hour: 12.1 }), ...watch(set), cam: (t) => [cx + 1.6 * t, cy, 3], players: (t) => [{ x: cx + 1.6 * t, y: cy, vx: 1.6, vy: 0, radius: 0.35 }] });
    const r = run(world, { seconds: 40, env: ENV({ hour: 12 }), ...watch(set), cam: (t) => { const s = (90 * t) % 1200; return [cx + (s < 600 ? s - 300 : 900 - s), cy, 70]; } });
    assert.equal(r.saw.popIn, 0);
  });
}
test('any set of clips will do: every missing one alone, all but one, and walking and standing only', () => {
  const base = ['walk', 'stand'], sets = [base, ...ACTIVITIES.filter((a) => !base.includes(a)).flatMap((a) => [ACTIVITIES.filter((b) => b !== a), [...base, a]])];
  for (const set of sets) for (const e of [{ hour: 12.2 }, { hour: 8.95, rain: 0.5, wet: 1 }]) {
    const r = run(worlds[0], { seconds: 40, env: ENV(e), landmarks: LANDMARKS.mini, ...watch(set) });
    assert.ok(r.saw.people > 50, `${set}: ${r.saw.people} people`);
    assert.equal(r.saw.stuckAgents.size, 0);
  }
});
