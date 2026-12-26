// Test bed for the people simulation: a small hand-made campus, a loader for the real one, a runner that watches
// the rules every step, and a plan-view picture (PNG, no dependencies).
import { registerHooks } from 'node:module';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { deflateSync } from 'node:zlib';

registerHooks({
  resolve(spec, ctx, next) {
    try { return next(spec, ctx); } catch (e) {
      if (spec.startsWith('.') && !/\.[cm]?[jt]s$/.test(spec)) return next(spec + '.ts', ctx);
      throw e;
    }
  },
});
export const { PeopleSim, ACT, MODE } = await import('../sim.ts');
export const { ObstacleMask } = await import('../mask.ts');
export const demand = await import('../demand.ts');
export const { Floors } = await import('../floor.ts');
export const { WalkGraph } = await import('../graph.ts');
const { KIND } = await import('../graph.ts');

export const ENV = (o = {}) => ({ ...demand.defaultEnv(), ...o });

/** 600 x 560 m: a street with sidewalks, one signalled junction, one bare crosswalk, a campus with quads north of it */
export function miniCampus() {
  const nodes = [], edges = [], spots = [], buildings = [], trees = [], objects = [], key = new Map();
  const N = (x, y) => { const k = `${x},${y}`; if (!key.has(k)) { key.set(k, nodes.length); nodes.push([x, y]); } return key.get(k); };
  const E = (a, b, kind, width, mid = [], extra = {}) => (edges.push({ a: N(...a), b: N(...b), path: [a, ...mid, b], width, kind, ...extra }), edges.length - 1);
  // sidewalks along the street (y = +-7) and the side street (x = +-7), split at every 50 m
  const xs = [-300, -250, -200, -150, -100, -50, -7, 7, 50, 100, 150, 200, 250, 300];
  for (const y of [-7, 7]) for (let i = 1; i < xs.length; i++) if (!(xs[i - 1] === -7)) E([xs[i - 1], y], [xs[i], y], 'sidewalk', 2.4);
  const ys = [-150, -100, -50, -7];
  for (const x of [-7, 7]) for (let i = 1; i < ys.length; i++) E([x, ys[i - 1]], [x, ys[i]], 'sidewalk', 2);
  const cw = [E([-7, -7], [-7, 7], 'crosswalk', 3, [], { junction: 1 }), E([7, -7], [7, 7], 'crosswalk', 3, [], { junction: 1 }), E([-7, -7], [7, -7], 'crosswalk', 3, [], { junction: 1 }), E([-7, 7], [7, 7], 'crosswalk', 3, [], { junction: 1 })];
  const bare = E([150, -7], [150, 7], 'crosswalk', 3);
  // campus: a grid of walks 60 m apart, plaza in the middle, one stair, one diagonal
  const gx = [-250, -200, -150, -100, -50, 50, 100, 150, 200, 250], gy = [7, 65, 125, 185, 245];
  for (const x of gx) for (let j = 1; j < gy.length; j++) E([x, gy[j - 1]], [x, gy[j]], x === 100 && j === 2 ? 'steps' : 'path', x % 100 ? 2.4 : 3.6);
  for (const y of gy.slice(1)) for (let i = 1; i < gx.length; i++) E([gx[i - 1], y], [gx[i], y], gx[i] === 50 ? 'plaza' : 'path', gx[i] === 50 ? 9 : 3);
  E([-50, 65], [50, 125], 'path', 2.6, [[-10, 80], [10, 110]]);
  // buildings in the blocks, doors on their south and north walls
  let b = 0;
  for (let i = 1; i < gx.length; i++) for (let j = 1; j < gy.length; j++) {
    const x0 = gx[i - 1] + 8, x1 = gx[i] - 8, y0 = gy[j - 1] + 9, y1 = gy[j] - 9;
    if (x1 - x0 > 60 || (i + j) % 3 === 0) continue; // quads stay open
    const id = `b${b++}`;
    buildings.push({ id, type: 'university', groundMin: 0, parts: [{ outer: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], bottom: 0, minHeight: 0 }] });
    const m = (x0 + x1) / 2, near = (x) => (Math.abs(x - gx[i - 1]) < Math.abs(x - gx[i]) ? gx[i - 1] : gx[i]);
    void near;
    for (const [y, h, ny] of [[y0, Math.PI, gy[j - 1]], [y1, 0, gy[j]]]) {
      // split the walk in front of the door
      const k = edges.findIndex((e) => { const p = e.path; return e.kind !== 'steps' && p.length === 2 && p[0][1] === ny && p[1][1] === ny && Math.min(p[0][0], p[1][0]) < m && Math.max(p[0][0], p[1][0]) > m; });
      if (k < 0) continue;
      const e = edges[k], n = N(m, ny), end = e.b, pe = e.path[1];
      e.b = n; e.path = [e.path[0], [m, ny]];
      edges.push({ a: n, b: end, path: [[m, ny], pe], width: e.width, kind: e.kind });
      spots.push({ kind: 'door', at: [m, y], heading: h, node: n, capacity: 4, ref: id });
    }
  }
  // open quads: lawns, benches facing the walk, trees
  for (let i = 1; i < gx.length; i++) for (let j = 1; j < gy.length; j++) {
    const x = (gx[i - 1] + gx[i]) / 2, y = (gy[j - 1] + gy[j]) / 2;
    if (gx[i] - gx[i - 1] <= 76 && (i + j) % 3 !== 0) continue;
    spots.push({ kind: 'lawn', at: [x, y], heading: 0.4, node: N(gx[i - 1], gy[j]), capacity: 8 });
    spots.push({ kind: 'court', at: [x + 12, y - 9], heading: 0, node: N(gx[i], gy[j - 1]), capacity: 2 });
    for (const [dx, h] of [[4, -Math.PI / 2], [-4, Math.PI / 2]]) {
      const n = h < 0 ? N(gx[i - 1], gy[j]) : N(gx[i], gy[j]), bx = h < 0 ? gx[i - 1] + dx : gx[i] + dx;
      spots.push({ kind: 'bench', at: [bx, gy[j] - 6], heading: h, node: n, z: 0.45, capacity: 2 });
      objects.push({ type: 'bench', x: bx, y: gy[j] - 6, heading: (h * 180) / Math.PI });
    }
    trees.push({ x: x + 3, y: y + 14, r: 4 }, { x: gx[i - 1] + 1.4, y: y, r: 5 }, { x: x - 8, y: y - 15, r: 4 });
  }
  for (let k = 0; k < 4; k++) {
    const x = -20 + k * 12;
    objects.push({ type: 'cafe_set', x, y: 133, heading: 0 });
    for (const q of [0, 1]) spots.push({ kind: 'cafe', at: [x + (q ? 0.75 : -0.75), 133], heading: q ? -Math.PI / 2 : Math.PI / 2, node: N(-50, 125), z: 0.45, capacity: 1 });
  }
  spots.push({ kind: 'busstop', at: [54, 8.4], heading: Math.PI, node: N(50, 7), capacity: 6 });
  spots.push({ kind: 'stand', at: [0, 190], heading: 0, node: N(50, 185), capacity: 3, ref: 'sky' });
  for (const [x, y] of [[-300, -7], [-300, 7], [300, -7], [300, 7], [-7, -150], [7, -150]]) spots.push({ kind: 'edge', at: [x, y], heading: 0, node: N(x, y), capacity: 9 });
  const nav = { lanes: [], turns: [], junctions: [{ id: 1, at: [0, 0], control: 'signal', phases: [], walk: [] }], nodes, edges, spots };
  // 60 s cycle: along the side street 0-22, along the street 30-52
  const signals = {
    lane: () => 'red',
    walk: (e, t) => { const c = ((t % 60) + 60) % 60; return e === cw[0] || e === cw[1] ? c < 14 : e === cw[2] || e === cw[3] ? c >= 30 && c < 44 : true; },
  };
  const ground = (x, y) => (y > 65 ? (Math.abs(x - 100) < 3 && y < 125 ? ((y - 65) / 60) * 5 : y > 125 ? 5 : ((y - 65) / 60) * 5) : 0);
  return { nav, signals, ground, obstacles: { buildings, trees, objects }, bare, crossings: cw, center: [40, 90], name: 'mini' };
}

/** cars driving along the mini street that do NOT yield: the walkers have to look */
export function streetCars(clock) {
  const cars = [];
  for (let k = 0; k < 14; k++) cars.push({ x: 0, y: 0, vx: 0, vy: 0, radius: 1.1 });
  return {
    cars,
    step() {
      const t = clock();
      cars.forEach((c, k) => {
        const dir = k & 1 ? 1 : -1, v = 9 + (k % 3), span = 640;
        c.vx = dir * v; c.y = dir > 0 ? -2.5 : 2.5; c.x = ((((k * 137 + dir * v * t) % span) + span) % span) - 320;
      });
    },
    near(x, y, r, out) { let n = 0; for (const c of cars) if (Math.hypot(c.x - x, c.y - y) < r + c.radius) out[n++] = c; return n; },
  };
}

const ROOT = new URL('../../../../', import.meta.url);
/** the real map when its navigation data exists (public/data, or $NPC_NAV) */
export function realCampus() {
  const file = process.env.NPC_NAV ?? new URL('public/data/npc_nav.json', ROOT);
  if (!existsSync(file)) return null;
  const j = (f) => JSON.parse(readFileSync(new URL(`public/data/${f}`, ROOT), 'utf8'));
  const nav = JSON.parse(readFileSync(file, 'utf8')), land = j('landscape.json');
  const signals = {
    lane: () => 'red',
    walk: (e, t) => { const J = nav.junctions.find((q) => q.id === nav.edges[e].junction); if (!J || !J.walk.length) return true; const n = J.walk.length, c = ((t % (n * 30)) + n * 30) % (n * 30), p = Math.floor(c / 30); return J.walk[p].includes(e) && c - p * 30 < 10; },
  };
  return { nav, signals, ground: () => 0, obstacles: { buildings: j('buildings.json').buildings, trees: j('trees.json').trees, objects: land.objects, lines: land.lines, parked: j('parked_cars.json') }, center: [150, -200], name: 'real' };
}

export function buildMask(src, nav) { const m = new ObstacleMask(); for (const _ of m.build(src, nav)); return m; }

/**
 * Runs `seconds` at `dt` and watches the rules. opts: env (object or (t) => env), t0, players(t) -> bodies, cam(t) -> [x, y, alt], cars, capacity,
 * density, seed, onStep(sim, t), watch (false: only finite numbers are checked here, onStep does the rest). Returns the sim and what it saw.
 */
/** deeper than d inside the mask? It is grown by a body (0.24 m) and has 0.25 m cells: less than half a cell is a brushed
 * shoulder, more than 0.24 m puts the middle of the body in the wall itself */
function within(m, x, y, d) { for (let a = 0; a < 16; a++) if (!m.blocked(x + Math.cos(a * Math.PI / 8) * d, y + Math.sin(a * Math.PI / 8) * d)) return false; return true; }

export function run(world, opts = {}) {
  const dt = opts.dt ?? 1 / 30, t0 = opts.t0 ?? 1000, mask = opts.mask ?? world.mask ?? (world.mask = buildMask(world.obstacles, world.nav));
  let t = 0, bodies = [];
  const clock = () => t0 + t, cars = opts.cars ? streetCars(clock) : null;
  const sim = new PeopleSim({ nav: world.nav, signals: world.signals, ground: opts.ground ?? world.ground, time: clock, players: () => bodies, carsNear: opts.carsNear ?? (cars ? cars.near : undefined), mask, capacity: opts.capacity ?? 400, landmarks: opts.landmarks, lamps: opts.lamps, activities: opts.activities, floors: opts.floors, seed: opts.seed ?? 7 });
  for (const _ of sim.graph.prepare());
  sim.density = opts.density ?? 1;
  const st = sim.state, C = st.capacity, seen = new Map();
  const saw = { steps: 0, agentSteps: 0, inWall: 0, through: 0, worstWall: [], overlaps: 0, deep: 0, pairs: 0, red: 0, redList: [], stuckMax: 0, stuckAgents: new Set(), popIn: 0, popOut: 0, popList: [], jump: 0, spin: 0, slide: 0, flick: 0, hits: 0, acts: new Float64Array(16), ms: 0, worstMs: 0, people: 0, moving: 0, dist: 0 };
  const on = new Map(), times = [];
  const cam0 = [...world.center, 2], n = Math.round(seconds(opts) / dt);
  for (let k = 0; k < n; k++) {
    t = k * dt;
    sim.env = typeof opts.env === 'function' ? opts.env(t) : opts.env ?? ENV();
    bodies = opts.players ? opts.players(t) : [];
    cars?.step();
    const c = opts.cam ? opts.cam(t) : cam0;
    const a = performance.now();
    sim.update(dt, c[0], c[1], c[2]);
    const el = performance.now() - a;
    if (k > 30) { times.push(el); saw.ms += el; if (el > saw.worstMs) saw.worstMs = el; }
    saw.steps++; saw.people += st.count;
    if (opts.watch === false) { // the caller watches: numbers only
      for (let i = 0; i < st.count; i++) if (!Number.isFinite(st.x[i] + st.z[i] + st.y[i] + st.heading[i])) throw new Error(`NaN at step ${k}, agent ${i}`);
      opts.onStep?.(sim, t, k);
      continue;
    }
    // every agent
    for (let i = 0; i < st.count; i++) {
      const x = st.x[i], y = -st.z[i], id = st.uid[i], d = Math.hypot(x - c[0], y - c[1]), near = d < 125;
      if (!Number.isFinite(x + y + st.y[i] + st.heading[i])) throw new Error(`NaN at step ${k}, agent ${i}`);
      const p = seen.get(id);
      const mode = sim.mode[i], off = mode === MODE.local || mode === MODE.turn || mode === MODE.settle || mode === MODE.rise;
      saw.agentSteps++;
      saw.acts[st.activity[i]]++;
      if (!p) {
        seen.set(id, { x, y, h: st.heading[i], a: st.activity[i], k, still: 0, lx: x, ly: y, lt: t, flips: 0, ft: t });
        if (k > 0 && d < sim.show && !nearDoor(world, x, y, 9)) { saw.popIn++; saw.popList.push([t, x, y, d, mode]); }
      } else {
        const v = Math.hypot(x - p.x, y - p.y) / dt, dh = Math.abs(wrap(st.heading[i] - p.h)) / dt;
        const seating = mode !== p.m && (mode === MODE.settle || p.m === MODE.rise);
        p.m = mode;
        if (near) {
          if (v > 5 && !seating) { saw.jump++; if (saw.jump < 6) saw.popList.push(['jump', t, v, mode]); }
          if (dh > 6.5 && mode !== MODE.dodge && mode !== MODE.settle && mode !== MODE.rise) saw.spin++;
          // feet: motion must follow the heading
          if (v > 0.4 && mode === MODE.route) { const e = Math.abs(wrap(Math.atan2(x - p.x, y - p.y) - st.heading[i])); if (e > 0.6) saw.slide++; saw.moving++; }
          if (p.a !== st.activity[i]) { if (t - p.ft < 0.25) saw.flick++; p.ft = t; }
          if (mode === MODE.route && st.speed[i] < 0.1 && !sim.waitingNow(i)) { if ((p.still += dt) > saw.stuckMax) saw.stuckMax = p.still; if (p.still > 15) saw.stuckAgents.add(id); } else p.still = 0;
        }
        saw.dist += Math.hypot(x - p.x, y - p.y);
        p.x = x; p.y = y; p.h = st.heading[i]; p.a = st.activity[i]; p.k = k;
      }
      if (near && !off && mask.blocked(x, y) && !sim.sittingNow(i) && !nearDoor(world, x, y, 1.6) && !sim.tightNow(i) && within(mask, x, y, 0.12)) { saw.inWall++; if (within(mask, x, y, 0.26)) saw.through++; if (saw.worstWall.length < 20) saw.worstWall.push([t.toFixed(1), x.toFixed(2), y.toFixed(2), mode, id]); }
      // crossings: stepping off the kerb on red
      const e = sim.crossingNow(i);
      const was = on.get(id) ?? -1;
      if (e >= 0 && was !== e) {
        const J = world.nav.edges[e].junction;
        if (J !== undefined && k > 0 && p && !world.signals.walk(e, t0 + t) && !world.signals.walk(e, t0 + t - 0.6) && !world.signals.walk(e, t0 + t - 1.3)) { saw.red++; saw.redList.push([t, id, e]); }
      }
      on.set(id, e);
      if (e >= 0 && e === world.bare && cars && near) for (const q of cars.cars) if (Math.abs(q.x - x) < 2.3 && Math.abs(q.y - y) < 1.0) { if (!saw.hits++) saw.popList.push(['hit', t.toFixed(1), id, x.toFixed(1), y.toFixed(1), st.speed[i].toFixed(2), q.vx]); }
    }
    // gone since the last step
    if (k % 3 === 0 && k > 2) for (const [id, p] of seen) if (p.k < k - 3) { const d = Math.hypot(p.x - c[0], p.y - c[1]); if (d < sim.show - 15 && !nearDoor(world, p.x, p.y, 6.5) && !opts.busesOk) { saw.popOut++; saw.popList.push(['out', t, p.x, p.y, d]); } seen.delete(id); on.delete(id); }
    // pairs near the camera
    if (k % 3 === 0) for (let i = 0; i < st.count; i++) {
      if (Math.hypot(st.x[i] - c[0], -st.z[i] - c[1]) > 45) continue;
      for (let j = i + 1; j < st.count; j++) {
        const q = Math.hypot(st.x[i] - st.x[j], st.z[i] - st.z[j]);
        if (q > 0.38) { if (q < 2) saw.pairs++; continue; }
        saw.pairs++; saw.overlaps++;
        if (q < 0.22 && !nearDoor(world, st.x[i], -st.z[i], 1.6)) { saw.deep++; if (saw.deep < 8) saw.popList.push(['deep', t.toFixed(1), st.x[i].toFixed(1), (-st.z[i]).toFixed(1), q.toFixed(2), sim.mode[i], sim.mode[j]]); }
      }
    }
    opts.onStep?.(sim, t, k);
  }
  void C; void KIND;
  saw.ms /= Math.max(1, saw.steps - 31); saw.median = times.sort((a, b) => a - b)[times.length >> 1]; saw.people /= saw.steps;
  return { sim, saw };
}
const seconds = (o) => o.seconds ?? 120;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const doorCache = new WeakMap();
function nearDoor(world, x, y, r) {
  let L = doorCache.get(world);
  if (!L) doorCache.set(world, (L = world.nav.spots.filter((s) => s.kind === 'door' || s.kind === 'edge')));
  for (const s of L) if (Math.hypot(s.at[0] - x, s.at[1] - y) < r) return true;
  return false;
}
export function summary(r) {
  const { sim, saw } = r, names = Object.keys(ACT), tot = saw.agentSteps || 1;
  return {
    people: +saw.people.toFixed(0), ms: +saw.ms.toFixed(3), worstMs: +saw.worstMs.toFixed(2), wall: saw.inWall, through: saw.through, overlapPct: +((100 * saw.overlaps) / Math.max(1, saw.pairs)).toFixed(2), deep: saw.deep, red: saw.red, stuckMax: +saw.stuckMax.toFixed(1), stuckN: saw.stuckAgents.size,
    popIn: saw.popIn, popOut: saw.popOut, jump: saw.jump, spin: saw.spin, slidePct: +((100 * saw.slide) / Math.max(1, saw.moving)).toFixed(2), flick: saw.flick, hits: saw.hits,
    acts: Object.fromEntries(names.map((n) => [n, +((100 * saw.acts[ACT[n]]) / tot).toFixed(1)]).filter((q) => q[1] > 0)), stats: sim.stats(),
  };
}

// ---------------------------------------------------------------------------------------------- picture
const CRC = Uint32Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
function chunk(type, data) {
  const b = Buffer.alloc(data.length + 12);
  b.writeUInt32BE(data.length, 0); b.write(type, 4, 'latin1'); data.copy(b, 8);
  let c = 0xffffffff;
  for (let i = 4; i < data.length + 8; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8);
  b.writeUInt32BE((c ^ 0xffffffff) >>> 0, data.length + 8);
  return b;
}
export class Picture {
  constructor(cx, cy, metres, px) { this.W = px; this.k = px / metres; this.x0 = cx - metres / 2; this.y1 = cy + metres / 2; this.d = Buffer.alloc(px * px * 3, 250); }
  dot(x, y, r, c, a = 1) {
    const X = (x - this.x0) * this.k, Y = (this.y1 - y) * this.k;
    for (let j = Math.floor(Y - r); j <= Y + r; j++) for (let i = Math.floor(X - r); i <= X + r; i++) {
      if (i < 0 || j < 0 || i >= this.W || j >= this.W || (i + 0.5 - X) ** 2 + (j + 0.5 - Y) ** 2 > r * r + 0.3) continue;
      const o = (j * this.W + i) * 3;
      for (let q = 0; q < 3; q++) this.d[o + q] = this.d[o + q] * (1 - a) + c[q] * a;
    }
  }
  line(x0, y0, x1, y1, r, c, a = 1) { const n = Math.max(1, Math.ceil((Math.hypot(x1 - x0, y1 - y0) * this.k) / Math.max(0.7, r))); for (let i = 0; i <= n; i++) this.dot(x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, r, c, a); }
  base(world, mask) {
    const { W, k } = this;
    for (const e of world.nav.edges) for (let i = 1; i < e.path.length; i++) this.line(...e.path[i - 1], ...e.path[i], Math.max(0.8, (e.width / 2) * k), e.kind === 'crosswalk' ? [255, 226, 150] : e.kind === 'steps' ? [205, 205, 235] : [226, 228, 230]);
    for (let j = 0; j < W; j++) for (let i = 0; i < W; i++) if (mask.blocked(this.x0 + (i + 0.5) / k, this.y1 - (j + 0.5) / k)) { const o = (j * W + i) * 3; this.d[o] = this.d[o + 1] = this.d[o + 2] = 165; }
    const col = { door: [200, 60, 40], bench: [130, 80, 30], cafe: [220, 120, 0], lawn: [60, 160, 60], busstop: [30, 90, 200], stand: [160, 40, 160], court: [0, 150, 150], edge: [0, 0, 0] };
    for (const s of world.nav.spots) this.dot(s.at[0], s.at[1], 2, col[s.kind]);
    return this;
  }
  save(file) {
    const { W, d } = this, raw = Buffer.alloc(W * (W * 3 + 1)), h = Buffer.alloc(13);
    for (let j = 0; j < W; j++) d.copy(raw, j * (W * 3 + 1) + 1, j * W * 3, (j + 1) * W * 3);
    h.writeUInt32BE(W, 0); h.writeUInt32BE(W, 4); h[8] = 8; h[9] = 2;
    writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', h), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]));
  }
}
/** the last `tail` seconds of everybody's walk, a dot a second, coloured per person */
export function trace(world, opts, file, metres = 160, px = 1100, tail = 40) {
  const mask = opts.mask ?? world.mask ?? (world.mask = buildMask(world.obstacles, world.nav)), c = opts.look ?? world.center, pic = new Picture(c[0], c[1], metres, px).base(world, mask), last = new Map(), from = seconds(opts) - tail;
  const r = run(world, { ...opts, mask, onStep(sim, t, k) {
    if (t < from) return;
    const s = sim.state;
    for (let i = 0; i < s.count; i++) {
      const x = s.x[i], y = -s.z[i], p = last.get(s.uid[i]), q = (s.uid[i] * 47) % 360, f = (n) => { const m = (n + q / 60) % 6; return Math.round(215 * Math.max(0, Math.min(1, Math.abs(m - 3) - 1))); }, col = [f(0), f(4), f(2)];
      if (p) pic.line(p[0], p[1], x, y, 0.8, col);
      if (k % 30 === 0) pic.dot(x, y, 1.7, col);
      last.set(s.uid[i], [x, y]);
    }
  } });
  const s = r.sim.state;
  for (let i = 0; i < s.count; i++) { const x = s.x[i], y = -s.z[i], h = s.heading[i]; pic.dot(x, y, Math.max(3, 0.28 * pic.k), [20, 20, 20]); pic.line(x, y, x + Math.sin(h) * 0.9, y + Math.cos(h) * 0.9, 1.2, [220, 0, 0]); }
  pic.save(file);
  return r;
}
