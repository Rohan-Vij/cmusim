// What the bus tests and scripts/bus-corners.mjs share: the network with its routes, and how close a bus on a path comes
// to kerbs, poles and trunks.
import fs from 'node:fs';
import path from 'node:path';
import { HERE, TYPES } from './drive.mjs';
const { buildNetwork } = await import('../tracks.ts');
const { BusService } = await import('../buses.ts');
const { Traffic } = await import('../sim.ts');
const { footprint, pose } = await import('../pose.ts');

const load = (f) => JSON.parse(fs.readFileSync(path.join(HERE, '../../../../public/data', f), 'utf8'));
export const BUS = TYPES.findIndex((t) => t.id === 'bus');
export const nav = load('npc_nav.json'), routes = load('bus_routes.json');
export function service(data = routes, net = buildNetwork(nav)) {
  const buses = new BusService(data, BUS);
  for (const _ of buses.steps(net, nav));
  return { net, buses };
}

const G = 8, kerbs = new Map(), poles = new Map();
const put = (m, x, y, v) => { const k = `${Math.floor(x / G)},${Math.floor(y / G)}`; (m.get(k) ?? m.set(k, []).get(k)).push([x, y, v]); };
for (const c of load('streets.json').curbs) for (let i = 1; i < c.path.length; i++) {
  const [a, b] = [c.path[i - 1], c.path[i]], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.3));
  for (let k = 0; k < n; k++) put(kerbs, a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n, 'kerb');
}
for (const o of load('landscape.json').objects) if (/signal|light_post|utility|bus_stop_pole|bus_shelter|hydrant|sign$|lamp|bollard$|parking_meter/.test(o.type)) put(poles, o.x, o.y, o.id);
const trees = load('trees.json');
for (const t of trees.trees ?? trees) put(poles, t.x, t.y, t.id);

/** the deepest point of `m` in a box (m; negative: how far off the nearest is) */
function deepest(m, x, y, ax, ay, hl, hw) {
  let best = -3, who = '';
  for (let gx = Math.floor((x - 9) / G); gx <= (x + 9) / G; gx++) for (let gy = Math.floor((y - 9) / G); gy <= (y + 9) / G; gy++) for (const [px, py, v] of m.get(`${gx},${gy}`) ?? []) {
    const dx = px - x, dy = py - y, d = Math.min(hl - Math.abs(dx * ax + dy * ay), hw - Math.abs(dx * ay - dy * ax));
    if (d > best) { best = d; who = `${v} ${px.toFixed(1)},${py.toFixed(1)}`; }
  }
  return [best, who];
}
const box = new Float64Array(12), P = {};
/** a bus as it stands: how far its wheels are over a kerb, and its sides in a pole or trunk (m; negative: apart) */
export function touches(sim, c) {
  footprint(sim, c, box, 0); pose(sim, c, P);
  // the tyres' outer faces, from a little before the front axle to a little behind the rear one
  return { kerb: deepest(kerbs, P.x, P.y, P.hx, P.hy, c.type.wb / 2 + 0.4, 1.2), pole: deepest(poles, box[0], box[1], box[2], box[3], box[4], box[5]) };
}

/** the best line round every turn of the routes */
export function corners(data, log = () => {}) {
  const net = buildNetwork(nav), sim = new Traffic({ nav, net, types: TYPES, signals: null, seed: 1 }), out = [];
  const road = new Map(nav.lanes.map((l) => [l.id, l.road])), pairs = new Set();
  for (const p of Object.values(data.paths)) p.streets.forEach((s, i) => { pairs.add(`${s}>${s}`); if (i) pairs.add(`${p.streets[i - 1]}>${s}`); });
  for (const t of net.turns) {
    if (t.kind === 'u' || t.from.takes < 3 || t.to.takes < 3 || t.to.width < 2.8 || !pairs.has(`${road.get(t.from.id)}>${road.get(t.to.id)}`)) continue;
    const from = t.from, to = t.to;
    const c = { type: TYPES[BUS], service: {}, on: [to, t, from], on0: [from.len + t.len, from.len, 0], odo: 0, lat: 0, latOdo: -1, route: [], front: to, get s() { return this.odo - this.on0[0]; } };
    // room to go wide in the lanes before and after: only within them
    const spare = (l) => Math.max(0, (l.width - 2.55) / 2 - 0.1);
    // cars waiting at the stop lines of the lanes beside it
    const cars = [], at0 = [0, 0, 0, 0];
    for (const l of [from.left, from.right]) if (l) for (let s = l.len - 0.5; s > l.len - 9; s -= 0.5) for (const e of [-0.95, 0, 0.95]) { l.at(s, at0); cars.push([at0[0] + at0[3] * e, at0[1] - at0[2] * e]); }
    const run = (by, lead, tail, peak, limit) => {
      t.swing = { by, lead, tail, peak };
      let kerb = -3, pole = -3, wide = 0, what = '';
      for (let odo = from.len - lead; odo < from.len + t.len + Math.min(to.len, 12.5 + tail); odo += 0.6) {
        c.odo = odo;
        const u = odo - from.len, off = Math.abs(sim.wide(c, odo));
        if (u < 0) wide = Math.max(wide, off - spare(from)); else if (u > t.len) wide = Math.max(wide, off - spare(to));
        const q = touches(sim, c);
        if (q.kerb[0] > kerb) { kerb = q.kerb[0]; what = q.kerb[1]; }
        for (const [x, y] of cars) { const dx = x - box[0], dy = y - box[1]; pole = Math.max(pole, Math.min(box[4] - Math.abs(dx * box[2] + dy * box[3]), box[5] - Math.abs(dx * box[3] - dy * box[2])) - 0.15); }
        if (q.pole[0] > pole) { pole = q.pole[0]; if (pole > -0.3) what = q.pole[1]; }
        if (score(kerb, pole, wide, by) > limit) break;
      }
      return { by, lead, tail, peak, kerb, pole, wide, what, score: score(kerb, pole, wide, by) };
    };
    const plain = run(0, 0, 0, 0.5, Infinity);
    let best = plain;
    if (plain.kerb > -0.05 || plain.pole > -0.35) {
      for (const lead of [0, 4, 9]) for (const tail of [0, 4, 9]) for (const peak of [0.15, 0.25, 0.4, 0.5, 0.6, 0.75]) for (let by = -4.4; by <= 4.41; by += 0.4) {
        if (t.kind === 'straight' && Math.abs(by) > 1.3) continue; // (a tree in the road is the tree data's fault)
        const q = run(by, lead, tail, peak, best.score);
        if (q.score < best.score) best = q;
      }
      for (const db of [-0.2, 0.2]) { const q = run(best.by + db, best.lead, best.tail, best.peak, best.score); if (q.score < best.score) best = q; }
    }
    t.swing = null;
    const bad = t.kind === 'straight' ? 0 : Math.max(best.kerb, best.pole > -0.12 ? best.pole + 0.3 : 0, 0);
    if (!best.by && !bad && t.takes >= 3) continue;
    log(`${from.id}>${to.id} ${road.get(from.id)} > ${road.get(to.id)} ${t.kind} r ${t.rmin.toFixed(1)} takes ${t.takes}: plain kerb ${plain.kerb.toFixed(2)} pole ${plain.pole.toFixed(2)} | by ${best.by.toFixed(1)} lead ${best.lead} tail ${best.tail} peak ${best.peak} -> kerb ${best.kerb.toFixed(2)} pole ${best.pole.toFixed(2)} ${bad ? best.what : ''}`);
    const at = (i) => [+t.x[i].toFixed(1), +t.y[i].toFixed(1)];
    out.push({ a: at(0), b: at(t.n - 1), swing: [+best.by.toFixed(1), best.lead, best.tail, best.peak], ...(bad > 0.02 ? { scrape: +bad.toFixed(2) } : {}), ...(t.takes < 3 && bad < 0.15 ? { only: true } : {}) });
  }
  return out;
}
const score = (kerb, pole, wide, by) => Math.max(0, kerb + 0.05) * 3 + Math.max(0, pole + 0.35) * 5 + Math.max(0, wide) * 4 + Math.abs(by) * 0.04;
