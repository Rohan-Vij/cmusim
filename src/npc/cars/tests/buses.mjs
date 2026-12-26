// What the bus tests and scripts/bus-corners.mjs share: the network with its routes, and how close a bus on a path comes
// to kerbs, poles and trunks.
import fs from 'node:fs';
import path from 'node:path';
import { HERE, TYPES } from './drive.mjs';
const { buildNetwork } = await import('../tracks.ts');
const { BusService } = await import('../buses.ts');
const { Traffic } = await import('../sim.ts');
const { footprint, pose } = await import('../pose.ts');
const { BEHIND, bayAt, CLEAR, easing, NARROW } = await import('../busPlan.ts');
const { DOORS } = await import('../places.ts');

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

// parked cars as points round their sides
const lot = load('parked_cars.json'), parked = new Map();
for (const q of lot.stalls) {
  const { length: L, width: W } = lot.types[q[6]], h = (q[10] * Math.PI) / 180, fx = Math.sin(h), fy = Math.cos(h);
  for (let a = -L / 2; a <= L / 2 + 0.01; a += L / 6) for (const b of [-W / 2, W / 2]) put(parked, q[8] + fx * a + fy * b, q[9] + fy * a - fx * b, 'parked');
}

/** metres from a point to the kerb on its right, looking along (hx, hy); 9: none within 6 m */
export function kerbAt(x, y, hx, hy) {
  let best = 9;
  for (let gx = Math.floor((x - 6) / G); gx <= (x + 6) / G; gx++) for (let gy = Math.floor((y - 6) / G); gy <= (y + 6) / G; gy++) for (const [px, py] of kerbs.get(`${gx},${gy}`) ?? []) {
    const dx = px - x, dy = py - y, right = dx * hy - dy * hx;
    if (Math.abs(dx * hx + dy * hy) < 0.4 && right > -1.5 && right < best) best = right;
  }
  return best;
}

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

/**
 * How close to the kerb a bus comes at every stop: its doors 0.3 m off, its wheels clear of the kerb all the way in and out.
 * Where that takes it clear of its lane (a bus bay), also over how many metres it swings in and out, and how many fit behind each other.
 */
export function bays(data, log = () => {}) {
  const { net, buses } = service({ ...data, bays: undefined }), sim = new Traffic({ nav, net, types: TYPES, signals: null, seed: 1 }), out = {}, T = TYPES[BUS];
  let bay = null;
  sim.buses = { bay: (c, o) => (bay ? bayAt(bay, o) : 0) };
  for (const plan of buses.plans.values()) {
    const way = plan.walk();
    for (const [i, w] of way.entries()) {
      const stop = w.stop;
      if (!stop) continue;
      const lane = stop.lane, before = way.slice(0, i).findLast((q) => q.turn?.to === lane), after = way.slice(i).find((q) => q.lane === lane && q.turn)?.turn;
      const on = [...(after ? [after.to, after] : []), lane, ...(before ? [before.turn, before.lane] : [])], on0 = new Array(on.length), k0 = on.indexOf(lane);
      let o = 0; for (let k = on.length - 1; k >= 0; k--) { on0[k] = o; o += on[k].len; }
      const at = on0[k0] + stop.s;
      const c = { type: T, service: {}, on, on0, odo: 0, lat: 0, latOdo: -1, route: [], front: on[0], get s() { return this.odo - this.on0[0]; } };
      const side = () => { pose(sim, c, P); return DOORS.map((d) => { const f = T.fo + T.wb / 2 - d; return kerbAt(P.x + P.hx * f + P.hy * T.width / 2, P.y + P.hy * f - P.hx * T.width / 2, P.hx, P.hy); }); };
      const run = (pull, ease = easing(pull), out = ease, by = at, from = -Infinity, to = Infinity) => {
        const q = { kerb: -3, pole: -3, car: -3 };
        bay = { at: by, pull, ease, out };
        for (c.odo = Math.max(T.length + 0.1, by - 28 - ease, from); c.odo < Math.min(o - 0.1, by + 14 + out, to); c.odo += 0.5) {
          const d = touches(sim, c);
          q.kerb = Math.max(q.kerb, d.kerb[0]); q.pole = Math.max(q.pole, d.pole[0]);
          q.car = Math.max(q.car, deepest(parked, box[0], box[1], box[2], box[3], box[4], box[5])[0]);
        }
        return q;
      };
      const plain = run(0); c.odo = at; const g = side();
      let pull = Math.min(...g) > 6.8 ? 0.35 : Math.max(-0.6, Math.min(6.5, Math.min(...g) - 0.3));
      const want = pull, bad = (q, p = plain) => q.kerb > Math.max(-0.12, p.kerb) || q.pole > Math.max(-0.2, p.pole) || q.car > Math.max(-0.3, p.car);
      let q, wide = null;
      const second = (out) => { // a bus behind the first: what the corner before costs anyway does not count
        const by = at - BEHIND, line = [26, 24, 22, 20, 18, 16].filter((e) => stop.s - BEHIND - T.length - 0.8 - e > -6);
        bay = null; c.odo = by;
        for (let p = Math.min(6.5, Math.min(...side()) - 0.3); p >= CLEAR; p -= 0.1) for (const e of line) if (!bad(run(p, e, out, by), run(0, e, out, by))) return [+p.toFixed(2), e];
        return [0, 0];
      };
      // a real bay: full depth, the gentlest way in and out that clears its ends
      for (let p = pull; p >= CLEAR && !wide; p -= 0.1) {
        const into = [26, 24, 22, 20, 18, 16].find((e) => at - T.length - 0.8 - e > on0[k0] - 6 && !bad(run(p, e, 20, at, -Infinity, at)));
        const out = into && [26, 24, 22, 20, 18, 16, 14].find((e) => !bad(run(p, into, e, at, at)));
        if (out) wide = [+p.toFixed(2), into, out, ...second(out)];
      }
      if (wide) {
        q = run(...wide.slice(0, 3)); c.odo = at;
        log(`${stop.id} ${stop.name} (${plan.path}): kerb ${g.map((v) => v.toFixed(2)).join(' ')} m off, clear of the lane by ${wide[0]} -> ${side().map((v) => v.toFixed(2)).join(' ')}; in over ${wide[1]} m, out over ${wide[2]}, a second bus ${wide[3] ? `by ${wide[3]} over ${wide[4]} m` : "does not fit"}; wheels ${q.kerb.toFixed(2)}, pole ${q.pole.toFixed(2)}`);
        (out[stop.id] ??= {})[plan.path] = wide;
        continue;
      }
      pull = Math.min(pull, 3.8); q = run(pull);
      while (pull > 0 && bad(q)) { pull = Math.max(0, pull - 0.1); q = run(pull); }
      c.odo = at; const now = side();
      log(`${stop.id} ${stop.name} (${plan.path}): kerb ${g.map((v) => v.toFixed(2)).join(' ')} m off, over by ${pull.toFixed(2)}${pull < want ? ` of ${want.toFixed(2)}` : ''} -> ${now.map((v) => v.toFixed(2)).join(' ')}; wheels ${q.kerb.toFixed(2)} pole ${q.pole.toFixed(2)} parked ${q.car.toFixed(2)}`);
      (out[stop.id] ??= {})[plan.path] = +pull.toFixed(2);
    }
  }
  // the same for nearly every route; the ones that turn off right behind the stop have their own
  const flat = {};
  for (const [id, by] of Object.entries(out)) {
    const far = (v) => (typeof v === 'number' ? v : v[0]);
    flat[id] = Object.values(by).reduce((a, v) => (far(v) > far(a) + 0.01 ? v : a));
    for (const [path, v] of Object.entries(by)) if (far(v) < far(flat[id]) - 0.05 || (typeof v !== 'number' && `${v}` !== `${flat[id]}`)) flat[`${path}:${id}`] = v;
  }
  return flat;
}

/** the best line round every turn of the routes */
export function corners(data, log = () => {}) {
  const net = buildNetwork(nav), sim = new Traffic({ nav, net, types: TYPES, signals: null, seed: 1 }), out = [];
  const road = new Map(nav.lanes.map((l) => [l.id, l.road])), pairs = new Set();
  for (const p of Object.values(data.paths)) p.streets.forEach((s, i) => { pairs.add(`${s}>${s}`); if (i) pairs.add(`${p.streets[i - 1]}>${s}`); });
  for (const t of net.turns) {
    if (t.kind === 'u' || t.from.takes < 3 || t.to.takes < 3 || t.to.width < NARROW || !pairs.has(`${road.get(t.from.id)}>${road.get(t.to.id)}`)) continue;
    const from = t.from, to = t.to;
    const c = { type: TYPES[BUS], service: {}, on: [to, t, from], on0: [from.len + t.len, from.len, 0], odo: 0, lat: 0, latOdo: -1, route: [], front: to, get s() { return this.odo - this.on0[0]; } };
    // room to go wide in the lanes before and after: only within them
    const spare = (l) => Math.max(0, (l.width - 2.55) / 2 - 0.1);
    // cars waiting at the stop lines of the lanes beside it
    const cars = [], at0 = [0, 0, 0, 0];
    for (const l of [from.left, from.right]) if (l) for (let s = l.len - 0.5; s > l.len - 9; s -= 0.5) for (const e of [-0.95, 0, 0.95]) { l.at(s, at0); cars.push([at0[0] + at0[3] * e, at0[1] - at0[2] * e]); }
    // (before a join straight on there may be a bend: that is looked at with every lead)
    const run = (by, lead, tail, peak, limit) => {
      t.swing = { by, lead, tail, peak };
      let kerb = -3, pole = -3, wide = 0, what = '';
      for (let odo = from.len - (t.kind === 'straight' ? 26 : lead); odo < from.len + t.len + Math.min(to.len, 12.5 + tail); odo += 0.6) {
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
      for (const lead of t.kind === 'straight' ? [0, 4, 9, 26] : [0, 4, 9]) for (const tail of [0, 4, 9]) for (const peak of [0.15, 0.25, 0.4, 0.5, 0.6, 0.75]) for (let by = -4.4; by <= 4.41; by += 0.4) {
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
// (onto the sidewalk is worse than over the lane line)
const score = (kerb, pole, wide, by) => Math.max(0, kerb + 0.05) * 3 + Math.max(0, kerb - 0.1) * 4 + Math.max(0, pole + 0.35) * 5 + Math.max(0, wide) * 4 + Math.abs(by) * 0.04;
