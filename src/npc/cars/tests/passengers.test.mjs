// node --test src/npc/cars/tests/passengers.test.mjs
// The traffic and the people simulations together on the shipped map: buses pull in, open their doors, people get on and
// off, the bus leaves without touching anyone; and people cross in front of turning vehicles.
import test from 'node:test';
import assert from 'node:assert/strict';
import { SignalClock, TYPES } from './drive.mjs';
const { run, realCampus } = await import('../../people/tests/world.mjs');
const { Traffic } = await import('../sim.ts');
const { Places } = await import('../places.ts');
const { footprint } = await import('../pose.ts');

const { heights } = await import('../heights.ts');
const { Surface } = await import('../../nav.ts');
import fs from 'node:fs';

const world = realCampus();
// the real ground: terrain, steps, ramps and bridge decks, as src/npc/index.ts puts it together
const data = (f) => new URL(`../../../../public/data/${f}`, import.meta.url), json = (f) => JSON.parse(fs.readFileSync(data(f), 'utf8'));
const T = json('meta.json').terrain, raw = fs.readFileSync(data(T.file)), H = new Float32Array(T.nx * T.ny);
assert.equal(T.encoding, 'u16-delta');
for (let j = 0, k = 0; j < T.ny; j++) for (let i = 0, q = 0; i < T.nx; i++, k++) { q = (q + raw.readUInt16LE(k * 2)) & 0xffff; H[k] = T.offset + q * T.scale; }
/** as Terrain.heightAt (src/terrain.ts, which Node cannot load) */
const terrainAt = (x, y) => {
  const fx = Math.min(Math.max((x - T.x0) / T.cell, 0), T.nx - 1.001), fy = Math.min(Math.max((y - T.y0) / T.cell, 0), T.ny - 1.001);
  const i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j, a = H[j * T.nx + i], b = H[j * T.nx + i + 1], c = H[(j + 1) * T.nx + i], e = H[(j + 1) * T.nx + i + 1];
  return u >= v ? a + (b - a) * u + (e - b) * v : a + (e - c) * u + (c - a) * v;
};
const land = json('landscape.json'), decks = json('bridges.json');
const surface = new Surface(terrainAt, land.steps, land.ramps, decks.bridges);
const groundAt = (x, y, near) => surface.height(x, y, near);
world.ground = groundAt;
world.signals = new SignalClock(world.nav);

const BOARD = 64, MODE = { local: 1 };
/** how near the middle of a person may come to the panels (m): the chest just touches */
const BODY = 0.12;
// a standing vehicle that blocks a crosswalk is squeezed past: there the shoulder may brush it (counted in `brushed`), but
// the middle of a person never gets inside the panels

/** both for `seconds` with the camera at `at`; watches everybody within 60 m of it */
function together({ at, seconds, cars, buses = 1, seed = 3, density = 1.6 }) {
  const t0 = 1_800_000_000, dt = 1 / 30;
  const types = TYPES.map((t) => (t.kind === 'bus' ? { ...t, weight: t.weight * buses } : t));
  let people = null;
  const sim = new Traffic({ nav: world.nav, signals: world.signals, types, seed, visible: () => false, focus: () => ({ x: at[0], y: at[1] }), bodies: (x, y, r, out) => (people ? people.near(x, y, r, out) : 0) });
  for (const _ of heights(sim.net.tracks, groundAt));
  const places = new Places(sim, 900);
  sim.target = cars; sim.fill(true); sim.target = cars;
  const saw = { stops: 0, open: 0, boardedOpen: 0, boardedShut: 0, struck: [], walkedInto: [], turning: 0, waits: 0, onWalk: 0, hold: 0, compared: 0, brushed: 0, closest: 9 };
  const box = new Float64Array(12), was = new Map(), touching = new Set();
  let boarded = 0, alighted = 0;
  world.center = at;
  const r = run(world, {
    seconds, dt, t0, density, busesOk: true, capacity: 400, cam: () => [at[0], at[1], 2], env: { hour: 17.3, month: 10, day: 14, weekday: 3, tempC: 18, rain: 0, snow: 0, wet: 0, snowCover: 0, cloud: 0.2, sun: 25, storm: false },
    carsNear: (x, y, q, out) => places.near(x, y, q, out),
    onStep(ps, t) {
      people = ps;
      sim.step(dt, t0 + t + dt);
      let open = false;
      for (const c of sim.cars) {
        places.place(c);
        const near = Math.hypot(places.x[c.slot] - at[0], places.y[c.slot] - at[1]) < 60;
        if (c.type.kind === 'bus') {
          const d = c.doors > 0.6;
          if (d) open = true;
          if (near && d) { saw.hold = Math.max(saw.hold, c.hold); }
          if (near && d && !was.get(c.id)) saw.open++;
          if (near && !d && was.get(c.id)) saw.stops++;
          was.set(c.id, d);
        }
        if (!near) continue;
        if (c.blocker === 3 && c.v < 0.3) saw.waits += dt;
        if (!c.front.isLane && c.front.kind !== 'straight' && c.v > 1) saw.turning += dt;
        // nobody inside the real body, driving or standing; only passengers in the open doorway of a standing bus
        const n = footprint(sim, c, box, 0), st = ps.state, doorway = c.type.kind === 'bus' && c.v < 0.05 && c.doors > 0;
        for (let i = 0; i < st.count; i++) {
          const x = st.x[i], y = -st.z[i];
          if (doorway && (ps.flags[i] & BOARD || st.since[i] < 12 && ps.mode[i] === MODE.local)) continue;
          if (Math.abs(st.y[i] - places.z[c.slot]) > 2.5) continue; // on the bridge above
          if (Math.abs(x - places.x[c.slot]) + Math.abs(y - places.y[c.slot]) < 12) saw.compared++;
          for (let q = 0; q < n; q++) {
            const o = q * 6, dx = x - box[o], dy = y - box[o + 1];
            const along = Math.abs(dx * box[o + 2] + dy * box[o + 3]), across = Math.abs(dx * box[o + 3] - dy * box[o + 2]), key = `${c.id}:${st.uid[i]}`;
            saw.closest = Math.min(saw.closest, Math.hypot(Math.max(0, along - box[o + 4]), Math.max(0, across - box[o + 5])));
            const drives = c.v > 0.3, inside = along < box[o + 4] && across < box[o + 5];
            if (along < box[o + 4] + BODY && across < box[o + 5] + BODY && !(touching.has(key) && !drives && !inside)) {
              if (!touching.has(key)) saw.brushed++;
              touching.add(key);
              const list = drives ? saw.struck : saw.walkedInto;
              if ((!drives && !inside) || list.length > 20) continue;
              list.push(`${t.toFixed(1)} s: ${c.type.id} v ${c.v.toFixed(1)} on ${c.front.isLane ? 'lane' : c.front.kind} blk ${c.blocker} s ${c.s.toFixed(1)}/${c.front.len.toFixed(1)} wall ${c.wall.toFixed(1)} leader ${c.leader?.type.id ?? '-'} v ${c.leader?.v.toFixed(1)} gap ${c.leaderGap.toFixed(1)} granted ${c.granted}, person mode ${ps.mode[i]} speed ${st.speed[i].toFixed(1)} at ${x.toFixed(1)},${y.toFixed(1)}, along ${(dx * box[o + 2] + dy * box[o + 3]).toFixed(1)}/${box[o + 4].toFixed(1)} across ${(dx * box[o + 3] - dy * box[o + 2]).toFixed(1)}`);
            }
          }
        }
      }
      const st = ps.state;
      for (let i = 0; i < st.count; i++) if (ps.crossingNow(i) >= 0) saw.onWalk += dt;
      if (ps.count.boarded > boarded) { if (open) saw.boardedOpen += ps.count.boarded - boarded; else saw.boardedShut += ps.count.boarded - boarded; }
      boarded = ps.count.boarded; alighted = ps.count.alighted ?? 0;
    },
  });
  return { ...saw, boarded, alighted, people: r.saw.people, count: { ...r.sim.count }, served: sim.counts.served };
}
export { together, world };

const D = (t, r) => t.diagnostic(JSON.stringify({ ...r, struck: r.struck.length, walkedInto: r.walkedInto.length }));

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

for (const [at, seconds] of [[[-340, -88], 4800], [[336, -367], 2400], [[246, -45], 2400]]) test(`people cross in front of turning vehicles at ${at}`, { timeout: 900000 }, (t) => {
  const r = together({ at, seconds, cars: 260, seed: 5 });
  D(t, r);
  assert.ok(r.compared > 1000 && r.closest < 1.5, 'people and vehicles did come near each other');
  assert.ok(r.turning > 40 && r.onWalk > 60, 'both were there');
  assert.deepEqual(r.struck, [], 'nobody touched by a moving vehicle');
  assert.deepEqual(r.walkedInto, [], 'nobody walks through a standing one');
});
