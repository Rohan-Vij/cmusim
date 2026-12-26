// Runs the traffic headless and checks every step the way a bystander would: no two bodies overlap, nobody enters a
// junction on red, nobody stands for ever, every number is finite. Shared by sim.test.mjs and by hand:
//   node src/npc/cars/tests/drive.mjs [--nav file.json] [--minutes 60] [--cars 400] [--seed 1] [--verbose]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { registerHooks } from 'node:module';

// the sources import each other without extensions (the bundler's way)
registerHooks({ resolve(s, c, next) { try { return next(s, c); } catch (e) { if (s.startsWith('.') && !/\.\w+$/.test(s)) return next(`${s}.ts`, c); throw e; } } });
const { Traffic } = await import('../sim.ts');
const { SignalClock } = await import('../../signals.ts');
export { SignalClock };
const { footprint } = await import('../pose.ts');
export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const TYPES = JSON.parse(fs.readFileSync(path.join(HERE, '../vehicles.json'), 'utf8')).types;

/** separating-axis test of two oriented boxes [cx, cy, ax, ay, hl, hw] at o1, o2; the overlap depth (m), 0 when apart */
function overlapDepth(a, o1, b, o2) {
  const dx = b[o2] - a[o1], dy = b[o2 + 1] - a[o1 + 1];
  let min = Infinity;
  const ax = [a[o1 + 2], a[o1 + 3], b[o2 + 2], b[o2 + 3]];
  const c = Math.abs(ax[0] * ax[2] + ax[1] * ax[3]), s = Math.abs(ax[0] * ax[3] - ax[1] * ax[2]);
  const t = [Math.abs(dx * ax[0] + dy * ax[1]), Math.abs(-dx * ax[1] + dy * ax[0]), Math.abs(dx * ax[2] + dy * ax[3]), Math.abs(-dx * ax[3] + dy * ax[2])];
  const [l1, w1, l2, w2] = [a[o1 + 4], a[o1 + 5], b[o2 + 4], b[o2 + 5]];
  const r = [l1 + l2 * c + w2 * s, w1 + l2 * s + w2 * c, l2 + l1 * c + w1 * s, w2 + l1 * s + w1 * c];
  for (let k = 0; k < 4; k++) { const d = r[k] - t[k]; if (d <= 0) return 0; min = Math.min(min, d); }
  return min;
}

/** two lanes of different roads never meet outside a junction: one passes over the other */
const bridges = (a, b) => a.front.isLane && b.front.isLane && a.front !== b.front && Math.abs(a.front.x[1] - a.front.x[0] - b.front.x[1] + b.front.x[0]) + Math.abs(a.front.y[1] - a.front.y[0] - b.front.y[1] + b.front.y[0]) > 0.5 && a.on.length === 1 && b.on.length === 1;

export function drive({ nav, signals, minutes = 60, cars = 200, seed = 1, dt = 1 / 30, types = TYPES, bodies, focus, verbose = false, checkEvery = 4, separate = bridges, setup, each }) {
  const sim = new Traffic({ nav, signals, types, seed, bodies, focus });
  sim.target = cars;
  setup?.(sim);
  sim.fill(true);
  const steps = Math.round((minutes * 60) / dt);
  const r = { hits: 0, worst: 0, red: 0, maxStill: 0, nan: 0, exits: 0, dist: 0, ms: 0, worstMs: 0, samples: [], log: [] };
  const box = new Float64Array(24 * 1024);
  const seen = new Set();
  const prev = new Map();
  const start = 1_800_000_000;
  sim.time = start;
  let cpu = 0;
  const watch = (process.env.WATCH ?? '').split(',').map(Number), from = +(process.env.FROM ?? 0);
  for (let k = 0; k < steps; k++) {
    const t0 = performance.now();
    each?.(sim, dt, (k + 1) * dt);
    sim.step(dt, start + (k + 1) * dt);
    const t = performance.now() - t0;
    cpu += t;
    if (k > 300 && t > r.worstMs) r.worstMs = t;
    if (watch[0] && sim.time - start > from && sim.time - start < from + 12 && k % 6 === 0) for (const c of sim.cars) if (watch.includes(c.id))
      console.log((sim.time - start).toFixed(1), c.id, c.type.id, c.front.isLane ? 'lane' : c.front.kind, c.front.id, `s ${c.s.toFixed(1)}/${c.front.len.toFixed(1)} v ${c.v.toFixed(1)} want ${c.want.toFixed(1)} wall ${c.wall.toFixed(1)} g${c.granted} q${c.seq} next ${c.route[0]?.kind}${c.route[0]?.id} light ${signals.lane((c.front.isLane ? c.front : c.front.from).id, sim.time)} lead ${c.leader?.id} ${c.leaderGap.toFixed(1)}`);
    // red lights: the front bumper crosses a line
    for (const c of sim.cars) {
      const f = c.front, p = prev.get(c.id);
      if (p !== undefined && p !== f && !f.isLane && p === f.from) {
        const j = sim.net.junctions.get(f.junction);
        if (j.control === 'signal' && p.len >= 14 && signals.lane(p.id, sim.time) === 'red' && signals.lane(p.id, sim.time - 1) === 'red') {
          r.red++; r.log.push(`red: ${c.type.id} g${c.granted} len ${p.len.toFixed(1)} v ${c.v.toFixed(1)} lane ${p.id} at ${(sim.time - start).toFixed(1)}`);
        }
      }
      if (p !== f) prev.set(c.id, f);
      if (!Number.isFinite(c.odo + c.v + c.a + c.lat)) r.nan++;
      if (c.still > r.maxStill) { r.maxStill = c.still; r.stillest = c; }
      r.dist += c.v * dt;
    }
    if (k % checkEvery) continue;
    // bodies: every vehicle is one or two boxes
    let n = 0;
    const who = [];
    for (const c of sim.cars) { const m = footprint(sim, c, box, n * 6); for (let q = 0; q < m; q++) who.push(c); n += m; }
    const order = [...Array(n).keys()].sort((a, b) => box[a * 6] - box[b * 6]);
    for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) {
      const i = order[a], j = order[b];
      if (box[j * 6] - box[i * 6] > 14) break;
      if (who[i] === who[j] || Math.abs(box[i * 6 + 1] - box[j * 6 + 1]) > 14) continue;
      const d = overlapDepth(box, i * 6, box, j * 6);
      if (d < 0.05 || separate(who[i], who[j])) continue;
      const pair = [who[i], who[j]].map((c) => `${c.type.id}#${c.id} on ${c.front.isLane ? 'lane' : c.front.kind} ${c.front.id} s ${c.s.toFixed(1)}/${c.front.len.toFixed(1)} v ${c.v.toFixed(1)}`).join(' | ');
      if (d > r.worst) { r.worst = d; r.worstPair = `${(sim.time - start).toFixed(1)}: ${pair} at ${box[i * 6].toFixed(0)},${box[i * 6 + 1].toFixed(0)}`; }
      const key = `${Math.min(who[i].id, who[j].id)}:${Math.max(who[i].id, who[j].id)}`;
      if (seen.has(key)) continue;
      seen.add(key); r.hits++;
      const [A, B] = [who[i], who[j]];
      const w = (c) => `${c.type.id}#${c.id} on ${c.front.isLane ? 'lane' : c.front.kind} ${c.front.id} s ${c.s.toFixed(1)}/${c.front.len.toFixed(1)} v ${c.v.toFixed(1)} g${c.granted} q${c.seq}${c.creeping ? ' creep' : ''}${c.ghost ? ' change' : ''}`;
      r.log.push(`hit ${(sim.time - start).toFixed(1)}: ${d.toFixed(2)} m, ${w(A)} | ${w(B)} at ${box[i * 6].toFixed(0)},${box[i * 6 + 1].toFixed(0)}`);
    }
    if (k % 9000 === 0) {
      const v = sim.cars.reduce((a, c) => a + c.v, 0) / Math.max(1, sim.cars.length);
      r.samples.push({ min: Math.round((k * dt) / 60), n: sim.cars.length, v: +v.toFixed(2), q: +sim.queued.toFixed(2), still: sim.cars.filter((c) => c.still > 90).length });
    }
  }
  r.ms = cpu / steps;
  r.exits = sim.counts.left;
  r.sim = sim;
  return r;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const a = process.argv.slice(2), opt = (n, d) => { const i = a.indexOf(`--${n}`); return i >= 0 ? a[i + 1] : d; };
  const { grid, signalsFor } = await import('./fixture.mjs');
  const nav = opt('nav') ? JSON.parse(fs.readFileSync(opt('nav'), 'utf8')) : grid();
  const r = drive({ nav, signals: opt('nav') ? new SignalClock(nav) : signalsFor(nav), minutes: +opt('minutes', 60), cars: +opt('cars', 120), seed: +opt('seed', 1), verbose: a.includes('--verbose') });
  console.log(r.log.filter((l) => l.startsWith('red')).concat(r.log.filter((l) => l.startsWith('hit')).slice(0, +opt('log', 30))).join('\n'));
  console.log(r.samples.map((s) => `${s.min}m n${s.n} v${s.v} still${s.still} q${s.q}`).join(' | '));
  const c = r.stillest;
  if (r.worstPair) console.log('worst', r.worstPair);
  console.log({ hits: r.hits, worst: +r.worst.toFixed(2), red: r.red, nan: r.nan, maxStill: Math.round(r.maxStill), km: Math.round(r.dist / 1000), ms: +r.ms.toFixed(3), worstMs: +r.worstMs.toFixed(1), ...r.sim.counts, lanesKm: +(r.sim.net.laneLength / 1000).toFixed(1) });
  if (a.includes('--stuck')) for (const c of r.sim.cars.filter((c) => c.still > 60)) {
    const u = c.front.isLane ? c.route[0] : c.front, j = r.sim.net.junctions.get(u?.junction);
    console.log(`${c.type.id}#${c.id} ${c.front.isLane ? 'lane' : c.front.kind}${c.front.id} ${c.s.toFixed(1)}/${c.front.len.toFixed(1)} still ${c.still.toFixed(0)} block ${c.blocker} noRoom ${c.noRoom} g${c.granted} q${c.seq} creep ${c.creeping} wall ${c.wall.toFixed(1)} lead ${c.leader ? `${c.leader.id}@${c.leaderGap.toFixed(1)}` : '-'} next ${u?.kind}${u?.id} ${j?.control}${j?.id} arr ${c.arrived > 0 ? (r.sim.time - c.arrived).toFixed(0) : '-'} holders ${u?.conflicts.flatMap((x) => x.other.holders.map((h) => `${h.id}(${x.other.id})`))}`);
  }
  if (c && !c.gone) console.log('stillest', c.type.id, c.front.id, c.front.isLane, c.s, c.front.len, 'blocker', c.blocker, 'room', c.noRoom, 'g', c.granted, 'creep', c.creeping, 'lead', c.leader?.id, c.leaderGap, c.wall, c.still);
}
