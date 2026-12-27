// Builds data/race/street_course.json: the race car's course through Oakland and campus, in real traffic.
//   node data/race/build_street_course.mjs [--check]
// The line follows the traffic's own lanes and turns (public/data/npc_nav.json), so it always runs the right way down
// one-way streets and in the right-hand lanes of the others. VIA are the streets in order; the lanes between are the
// shortest way, changing lane where a turn needs it.
import fs from 'node:fs';
const root = new URL('../../', import.meta.url), nav = JSON.parse(fs.readFileSync(new URL('public/data/npc_nav.json', root), 'utf8'));
const STEP = 2;
/** [street, a point it passes (x, y)] */
const VIA = [
  ['Forbes Avenue', 440, -88], ['Forbes Avenue', 236, -44], ['Morewood Avenue', 238, 110], ['Fifth Avenue', 180, 262], ['Fifth Avenue', -360, 208], ['Fifth Avenue', -660, 60],
  ['Bigelow Boulevard', -757, -98], ['Schenley Drive', -648, -285], ['Schenley Drive', -480, -307], ['Schenley Drive', -408, -340], ['Schenley Drive', -170, -540],
  ['Schenley Drive', 60, -650], ['Tech Street', 312, -430], ['Margaret Morrison Street', 540, -320], ['Forbes Avenue', 560, -118], ['Forbes Avenue', 440, -88], ['Forbes Avenue', 236, -44],
];
/** the start and finish line: this point's place on the line */
const LINE = [352, -68];
const GATES = [
  ['morewood', 'Morewood', 238, 110], ['fifth', 'Craig St', -290, 218], ['cathedral', 'Cathedral', -757, -98], ['library', 'Library', -525, -291],
  ['bridge', 'Bridge', -300, -412], ['phipps', 'Phipps', -110, -598], ['flagstaff', 'Flagstaff', 70, -648], ['tech', 'Tech St', 312, -430], ['mms', 'Morrison', 540, -320],
];
const { lanes, turns } = nav;
const len = (p) => p.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), 0);
const near = (p, x, y) => {
  let best = { d: Infinity, s: 0 }, s = 0;
  for (let i = 0; i + 1 < p.length; i++) {
    const [ax, ay] = p[i], dx = p[i + 1][0] - ax, dy = p[i + 1][1] - ay, l = Math.hypot(dx, dy) || 1e-9, t = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / l / l));
    const d = Math.hypot(ax + dx * t - x, ay + dy * t - y);
    if (d < best.d) best = { d, s: s + t * l };
    s += l;
  }
  return best;
};
const cut = (p, a, b) => {
  const out = []; let s = 0;
  for (let i = 0; i + 1 < p.length; i++) {
    const l = Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]), at = (u) => [p[i][0] + (p[i + 1][0] - p[i][0]) * u, p[i][1] + (p[i + 1][1] - p[i][1]) * u];
    if (l > 0 && s + l >= a && s <= b) { if (!out.length) out.push(at(Math.max(0, (a - s) / l))); out.push(at(Math.min(1, (b - s) / l))); }
    s += l;
  }
  return out;
};
const byFrom = new Map(), beside = new Map();
for (const t of turns) if (!t.bus && t.kind !== 'u') (byFrom.get(t.from) ?? byFrom.set(t.from, []).get(t.from)).push(t);
for (const a of lanes) beside.set(a.id, lanes.filter((b) => {
  if (b === a || b.bus || b.road !== a.road || b.junction !== a.junction) return false;
  const e = a.path.at(-1), f = b.path.at(-1), g = near(b.path, ...a.path[0]);
  return Math.hypot(e[0] - f[0], e[1] - f[1]) < 5 && g.d < 6;
}));
const lane = (id) => lanes.find((l) => l.id === id);
const candidates = ([road, x, y]) => {
  const all = lanes.filter((l) => l.road === road && !l.bus).map((l) => ({ l, d: near(l.path, x, y).d })), d = Math.min(...all.map((c) => c.d));
  return all.filter((c) => c.d < d + 14).map((c) => c.l.id); // (either way: the shortest route settles which)
};
/** layered search: state = lane + how many VIA are behind */
const cand = VIA.map(candidates), start = cand[0].map((id) => `${id}|1`), dist = new Map(start.map((k) => [k, 0])), prev = new Map(), open = new Set(start);
let end = null;
while (open.size) {
  let k = null; for (const o of open) if (k === null || dist.get(o) < dist.get(k)) k = o;
  open.delete(k);
  const [id, n] = k.split('|').map(Number);
  if (n === VIA.length) { end = k; break; }
  const go = (to, cost, how) => {
    let m = n; const ahead = how.turn ? 0 : near(lane(id).path, VIA[n][1], VIA[n][2]).s;
    if (cand[n]?.includes(to) && (how.turn || ahead >= 0)) m = n + 1;
    const q = `${to}|${m}`, c = dist.get(k) + cost;
    if (c < (dist.get(q) ?? Infinity)) { dist.set(q, c); prev.set(q, { k, ...how }); open.add(q); }
  };
  // (two marks on one lane)
  if (cand[n].includes(id)) { const q = `${id}|${n + 1}`; if (dist.get(k) < (dist.get(q) ?? Infinity)) { dist.set(q, dist.get(k)); prev.set(q, { k, same: true }); open.add(q); } }
  for (const t of byFrom.get(id) ?? []) go(t.to, len(t.path) + len(lane(t.to).path), { turn: t });
  for (const b of beside.get(id)) go(b.id, 25, { change: true });
}
if (!end) throw new Error('no way round');
const chain = [];
for (let k = end; k; ) { const p = prev.get(k); chain.unshift({ id: +k.split('|')[0], ...p }); k = p?.k; }
let line = []; const streets = [], from = [];
const add = (pts) => { for (const p of pts) if (!line.length || Math.hypot(p[0] - line.at(-1)[0], p[1] - line.at(-1)[1]) > 0.3) line.push(p); };
const steps = chain.filter((c) => !c.same);
steps.forEach((c, i) => {
  const l = lane(c.id), L = len(l.path), after = steps[i + 1];
  if (c.turn) add(c.turn.path);
  if (streets.at(-1) !== l.road) { streets.push(l.road); from.push(l.path[0]); }
  const a = c.change ? Math.min(0.75, 0.35 + 18 / L) * L : 0, b = after?.change ? 0.35 * L : L;
  if (b > a) add(cut(l.path, a, b));
});
const resample = (p, step) => { const L = len(p), out = []; for (let s = 0; s <= L; s += step) out.push(cut(p, s, s)[0] ?? p.at(-1)); return out; };
// even spacing, then the corners eased as a car takes them
let pts = resample(line, STEP);
for (let k = 0; k < 14; k++) pts = pts.map((p, i) => (i && i < pts.length - 1 ? [0, 1].map((j) => p[j] * 0.5 + (pts[i - 1][j] + pts[i + 1][j]) * 0.25) : p));
pts = resample(pts, STEP);
const n = pts.length, at = (x, y, a = 0, b = n) => { let q = a; for (let i = a; i < b; i++) if (Math.hypot(pts[i][0] - x, pts[i][1] - y) < Math.hypot(pts[q][0] - x, pts[q][1] - y)) q = i; return q * STEP; };
let last = 0;
/** as the HUD has room for */
const short = (t) => t.replace('Margaret Morrison Street', 'Morrison St').replace('Avenue', 'Ave').replace('Boulevard', 'Blvd').replace('Street', 'St').replace('Drive', 'Dr');
const sections = streets.map((name, i) => { const s = i ? at(...from[i], last / STEP, n) : 0; last = s; return { id: `s${i}`, name: short(name), kind: 'roll', from: s, to: 0 }; });
sections.forEach((q, i) => { q.to = sections[i + 1]?.from ?? n * STEP; });
const s0 = at(...LINE, 0, 200), s1 = at(...LINE, n - 300, n);
const gates = [{ id: 'start', name: 'Start', s: s0 }, ...GATES.map(([id, name, x, y]) => ({ id, name, s: at(x, y, 60, n - 60) })), { id: 'finish', name: 'Finish', s: s1 }];
gates.forEach((g, i) => { if (i && g.s <= gates[i - 1].s) throw new Error(`gate ${g.id} out of order`); });
if (s0 < 24) throw new Error('no room for the grid');
const data = {
  name: 'Oakland Street Race', length: s1 - s0, start: s0, finish: s1, step: STEP,
  // (heights are the terrain's in the app; the rules use none)
  points: pts.map(([x, y]) => [+x.toFixed(2), +y.toFixed(2), 0]), width: pts.map(() => 11), sections, checkpoints: gates, chute: { apex: -1, flag: -1, window0: -1 },
  // the whole street counts at a gate, not only the lane the line runs in; the car tops out near 33 m/s
  limits: { maxSpeed: 42, slack: 14, runTtlMs: 15 * 60000 },
};
const gap = GATES.map(([id, , x, y], i) => `${id} ${Math.hypot(...[0, 1].map((j) => pts[gates[i + 1].s / STEP][j] - [x, y][j])).toFixed(0)} m`);
console.log(streets.join(' > ')); console.log(`${(data.length / 1000).toFixed(2)} km, ${n} points, gates ${gates.map((g) => `${g.name} ${g.s - s0}`).join(', ')}\noff their marks: ${gap.join(', ')}`);
if (!process.argv.includes('--check')) fs.writeFileSync(new URL('data/race/street_course.json', root), JSON.stringify(data) + '\n');
