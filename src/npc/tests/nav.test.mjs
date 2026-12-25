// node --test src/npc/tests/nav.test.mjs
// The navigation data the build ships, and the queries, routes, heights, signals and densities on top of it.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { registerHooks } from 'node:module';
// the app's imports have no extension; Node wants one
registerHooks({ resolve: (s, c, next) => next(/^\.\.?\/[^.]*$/.test(s) ? `${s}.ts` : s, c) });
const { WalkGraph, Router, Surface, NO_WAY, parseNav } = await import('../nav.ts');
const { SignalClock, YELLOW, ALL_RED } = await import('../signals.ts');
const { npcParam, trafficShare } = await import('../density.ts');

const text = fs.readFileSync(new URL('../../../public/data/npc_nav.json', import.meta.url), 'utf8');
const nav = JSON.parse(text);
const g = new WalkGraph(nav);
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

test('ids are indices and every reference exists', () => {
  nav.lanes.forEach((l, i) => assert.equal(l.id, i));
  nav.junctions.forEach((j, i) => { assert.equal(j.id, i); for (const p of [...j.phases, j.stop ?? [], j.yield ?? []]) for (const l of p) assert.equal(nav.lanes[l].junction, i); });
  nav.turns.forEach((t, i) => {
    assert.equal(t.id, i);
    assert.ok(dist(t.path[0], nav.lanes[t.from].path.at(-1)) < 0.05 && dist(t.path.at(-1), nav.lanes[t.to].path[0]) < 0.05, `turn ${i} meets its lanes`);
    for (const u of [...t.conflicts, ...(t.yieldTo ?? [])]) assert.ok(nav.turns[u] && u !== i);
    for (const e of t.crosswalks) assert.equal(nav.edges[e].kind, 'crosswalk');
  });
  nav.edges.forEach((e) => { assert.ok(dist(e.path[0], nav.nodes[e.a]) < 0.05 && dist(e.path.at(-1), nav.nodes[e.b]) < 0.05); });
  for (const s of nav.spots) assert.ok(dist(s.at, nav.nodes[s.node]) < 28);
});

test('parsing line by line gives the same data', async () => {
  let pauses = 0;
  assert.deepEqual(await parseNav(text, async () => { pauses++; }), nav);
  assert.ok(pauses > 20, 'in pieces');
});

test('every lane leads on and is led into', () => {
  const out = new Set(nav.turns.map((t) => t.from)), into = new Set(nav.turns.map((t) => t.to));
  for (const l of nav.lanes) { assert.ok(l.edgeOut || out.has(l.id), l.road); assert.ok(l.edgeIn || into.has(l.id), l.road); }
});

test('nearest node, nearest edge and spots agree with a full search', () => {
  let s = 7;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const out = new Uint32Array(4000);
  for (let k = 0; k < 200; k++) {
    const p = [-900 + rnd() * 1650, -800 + rnd() * 1100];
    let best = -1, bd = 40;
    nav.nodes.forEach((q, i) => { const d = dist(p, q); if (d < bd) { bd = d; best = i; } });
    const n = g.nearestNode(p[0], p[1], 40);
    if (best < 0) assert.equal(n, -1); else assert.ok(Math.abs(dist(nav.nodes[n], p) - bd) < 1e-3);
    assert.equal(g.spotsNear(p[0], p[1], 60, out), nav.spots.filter((q) => dist(q.at, p) <= 60).length);
    assert.equal(g.spotsNear(p[0], p[1], 60, out, 'door'), nav.spots.filter((q) => q.kind === 'door' && dist(q.at, p) <= 60).length);
    const e = g.nearestEdge(p[0], p[1], 24), at = { x: 0, y: 0, dx: 0, dy: 0 };
    if (e >= 0) { g.along(e, g.hitS, false, at); assert.ok(dist([at.x, at.y], p) <= 24.01); }
  }
});

test('routes reach their goal, get shorter at every node, and stay within the budget', () => {
  const r = new Router(g, 4), door = nav.spots.find((s) => s.kind === 'door').node;
  let calls = 0;
  while (!r.field(door)) { r.update(300); assert.ok(++calls < 100); }
  assert.ok(calls > 5, 'spread over frames');
  const next = r.field(door);
  let reached = 0;
  for (let n = 0; n < nav.nodes.length; n++) {
    let at = n, steps = 0;
    while (at !== door && next[at] !== NO_WAY) {
      const to = g.headOf(next[at]);
      assert.ok(r.cost(door, to) < r.cost(door, at));
      at = to;
      assert.ok(++steps < 2000);
    }
    if (at === door) reached++;
  }
  assert.ok(reached > nav.nodes.length * 0.9, `${reached} of ${nav.nodes.length}`);
  for (let k = 0; k < 12; k++) { let i = 0; while (!r.field(k * 9)) { r.update(5000); assert.ok(++i < 50); } }   // more goals than fields
  assert.equal(r.field(door), null, 'the oldest field was reused');
});

test('heights: steps, ramps and one path under another', () => {
  const s = new Surface(() => 0, [{ bottom: [[0, 0], [2, 0]], top: [[0, 3], [2, 3]], risers: 6, zBottom: 0, zTop: 0.9 }],
    [{ bottom: [[10, 0], [12, 0]], top: [[10, 10], [12, 10]], zBottom: 0, zTop: 1 }],
    [{ kind: 'foot', width: 4, path: [[30, 0, 5], [30, 20, 5]] }]);
  assert.equal(s.height(5, 5), 0);
  assert.ok(Math.abs(s.height(1, 0.1) - 0.15) < 1e-6 && Math.abs(s.height(1, 2.9) - 0.9) < 1e-6);
  assert.ok(Math.abs(s.height(11, 5) - 0.5) < 1e-6);
  assert.equal(s.height(30, 10), 5);
  assert.equal(s.height(30, 10, 0.2), 0);
  assert.equal(s.height(33, 10), 0);
});

test('signals: every lane gets green, conflicting phases never together, all red between them', () => {
  const c = new SignalClock(nav);
  for (const j of nav.junctions) {
    const k = c.junctions[j.id];
    if (!k) continue;
    const greens = new Set();
    for (let t = 0; t < k.cycle; t += 0.25) {
      const lit = j.phases.map((p) => p.filter((l) => c.lane(l, t) !== 'red'));
      const on = [...new Set(lit.flat())];
      for (const l of on) if (c.lane(l, t) === 'green') greens.add(l);
      assert.ok(!on.length || j.phases.some((p) => on.every((l) => p.includes(l))), `junction ${j.id}`);
      for (const w of j.walk.flat()) if (c.walk(w, t)) assert.ok(c.walkLeft(w, t) > 0);
    }
    assert.equal(greens.size, new Set(j.phases.flat()).size);
    for (const w of new Set(j.walk.flat())) { let ok = false; for (let t = 0; t < k.cycle; t += 0.25) ok ||= c.walk(w, t); assert.ok(ok, `crosswalk ${w} can be crossed`); }
  }
  assert.ok(YELLOW > 2 && ALL_RED >= 1);
});

test('density', () => {
  assert.equal(npcParam('off'), null);
  assert.equal(npcParam(null), 1);
  assert.equal(npcParam('9'), 2);
  assert.ok(trafficShare(8.5, 3) > trafficShare(3, 3) * 5);
  assert.ok(trafficShare(8.5, 0) < trafficShare(8.5, 3));
  assert.ok(trafficShare(12, 3, 1) < trafficShare(12, 3));
  for (let h = 0; h <= 24; h += 0.1) assert.ok(trafficShare(h, 2) > 0 && trafficShare(h, 2) <= 1);
});
