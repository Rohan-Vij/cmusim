// node --test src/parking/tests/lines.test.mjs
// Every parked car sits inside its stall's painted lines: the footprint crosses no painted line (the landscape
// markings streets.ts draws, and the roof-deck dividers a hero bakes in), stays between its stall's dividers and
// behind their far ends, within a small offset (<= 0.25 m sideways, <= 0.4 m along, <= 2.5 deg of yaw), and both
// of its dividers are painted; no two cars overlap.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const read = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const data = read('public/data/parked_cars.json');
const land = read('public/data/landscape.json');
const cfg = read('data/parking.json');
const F = Object.fromEntries(data.fields.map((f, i) => [f, i]));
const LINE_W = 0.1;
const rad = (d) => (d * Math.PI) / 180;

/** painted line strips: [{ a: [x, y], b: [x, y], w }] (markings of the landscape, roof-deck dividers of the garages) */
function paintedLines() {
  const out = [];
  for (const m of land.markings) {
    const w = m.width || 0.12;
    const p = m.path;
    for (let i = 0; i < p.length - 1; i++) out.push({ a: p[i], b: p[i + 1], w: m.style === 'double' || m.style === 'double_dashed' ? w * 3.8 : w });
  }
  for (const lot of cfg.lots) {
    if (!lot.deck) continue;
    const d = read(lot.deck.lines);
    const [ox, oy, th] = d.frame;
    const c = Math.cos(rad(th)), s = Math.sin(rad(th));
    const G = ([u, v]) => [ox + u * c - v * s, oy + u * s + v * c];
    for (const [p0, p1] of d.lines) out.push({ a: G(p0), b: G(p1), w: d.width });
  }
  return out;
}

/** corners of an oriented rectangle: centre, unit axis f (length L along it), width W across */
function box(cx, cy, fx, fy, L, W) {
  const rx = fy, ry = -fx;
  return [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([a, b]) => [cx + fx * (L / 2) * a + rx * (W / 2) * b, cy + fy * (L / 2) * a + ry * (W / 2) * b]);
}

/** separating-axis overlap of two convex polygons (true when they overlap by more than eps) */
function overlap(P, Q, eps = 1e-4) {
  for (const poly of [P, Q]) {
    for (let i = 0; i < poly.length; i++) {
      const [x0, y0] = poly[i], [x1, y1] = poly[(i + 1) % poly.length];
      const nx = y1 - y0, ny = x0 - x1;
      const len = Math.hypot(nx, ny) || 1;
      let pMin = Infinity, pMax = -Infinity, qMin = Infinity, qMax = -Infinity;
      for (const [x, y] of P) { const d = (x * nx + y * ny) / len; pMin = Math.min(pMin, d); pMax = Math.max(pMax, d); }
      for (const [x, y] of Q) { const d = (x * nx + y * ny) / len; qMin = Math.min(qMin, d); qMax = Math.max(qMax, d); }
      if (pMax <= qMin + eps || qMax <= pMin + eps) return false;
    }
  }
  return true;
}

const lines = paintedLines();
const strips = lines.map(({ a, b, w }) => {
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-6;
  return { poly: box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (b[0] - a[0]) / L, (b[1] - a[1]) / L, L, w), a, b, L };
});
// grid index of the strips (8 m cells)
const CELL = 8;
const grid = new Map();
strips.forEach((s, i) => {
  const xs = s.poly.map((p) => p[0]), ys = s.poly.map((p) => p[1]);
  for (let gx = Math.floor(Math.min(...xs) / CELL); gx <= Math.floor(Math.max(...xs) / CELL); gx++) {
    for (let gy = Math.floor(Math.min(...ys) / CELL); gy <= Math.floor(Math.max(...ys) / CELL); gy++) {
      const k = `${gx},${gy}`;
      if (!grid.has(k)) grid.set(k, []);
      grid.get(k).push(i);
    }
  }
});
const near = (x, y, r) => {
  const out = new Set();
  for (let gx = Math.floor((x - r) / CELL); gx <= Math.floor((x + r) / CELL); gx++) {
    for (let gy = Math.floor((y - r) / CELL); gy <= Math.floor((y + r) / CELL); gy++) for (const i of grid.get(`${gx},${gy}`) ?? []) out.add(i);
  }
  return [...out];
};

const cars = data.stalls.map((row) => {
  const t = data.types[row[F.type]];
  const h = rad(row[F.heading]), sh = rad(row[F.sh]);
  const v = [Math.sin(sh), Math.cos(sh)], r = [v[1], -v[0]];
  return {
    row, t, lot: data.lots[row[F.lot]].name,
    x: row[F.x], y: row[F.y], f: [Math.sin(h), Math.cos(h)],
    c: [row[F.sx], row[F.sy]], v, r, w: row[F.sw], d: row[F.sd], k: row[F.sk], seat: row[F.sl], z: row[F.z],
  };
});
const local = (car, [x, y]) => {
  const dx = x - car.c[0], dy = y - car.c[1];
  return [dx * car.r[0] + dy * car.r[1], dx * car.v[0] + dy * car.v[1]];
};

test('the data has stalls in every lot, the garage roof deck among them', () => {
  assert.ok(cars.length > 600, `${cars.length} cars`);
  const deck = cars.filter((c) => c.z != null);
  assert.ok(deck.length > 100, `${deck.length} roof-deck stalls`);
  for (const c of deck) assert.ok(c.z > 26.5 && c.z < 28.5, `roof car at ${c.z}`);
});

test("no car's footprint crosses a painted line", () => {
  const bad = [];
  for (const car of cars) {
    const fp = box(car.x, car.y, car.f[0], car.f[1], car.t.length, car.t.width);
    for (const i of near(car.x, car.y, 4)) {
      if (overlap(fp, strips[i].poly)) { bad.push(`${car.lot} car at ${car.x.toFixed(1)}, ${car.y.toFixed(1)} crosses the line ${strips[i].a} - ${strips[i].b}`); break; }
    }
  }
  assert.deepEqual(bad.slice(0, 12), [], `${bad.length} cars cross a line`);
});

test('every car sits inside its stall: between the dividers, behind their far ends, at a believable offset', () => {
  const bad = [];
  for (const car of cars) {
    const fp = box(car.x, car.y, car.f[0], car.f[1], car.t.length, car.t.width);
    const why = [];
    for (const p of fp) {
      const [r, l] = local(car, p);
      if (Math.abs(r) > car.w / 2 - LINE_W / 2 + 1e-3) why.push(`corner ${r.toFixed(2)} m across (half width ${(car.w / 2).toFixed(2)})`);
      if (l > car.d / 2 + car.k * r - LINE_W / 2 + 1e-3) why.push('past the head line');
      if (l < -car.d / 2 - Math.abs(car.k) * car.w / 2 - 1e-3) why.push('out past the dividers at the mouth');
    }
    const [rc, lc] = local(car, [car.x, car.y]);
    if (Math.abs(rc) > 0.25 + 1e-3) why.push(`${rc.toFixed(2)} m sideways`);
    if (Math.abs(lc - car.seat) > 0.4 + 1e-3) why.push(`${(lc - car.seat).toFixed(2)} m along`);
    const yaw = Math.acos(Math.min(1, Math.abs(car.f[0] * car.v[0] + car.f[1] * car.v[1]))) * 180 / Math.PI;
    if (yaw > 2.5 + 1e-3) why.push(`yaw ${yaw.toFixed(2)} deg`);
    if (why.length) bad.push(`${car.lot} ${car.x.toFixed(1)}, ${car.y.toFixed(1)}: ${[...new Set(why)].join(', ')}`);
  }
  assert.deepEqual(bad.slice(0, 12), [], `${bad.length} cars outside their stall`);
});

test('no two parked cars overlap', () => {
  const boxes = cars.map((car) => box(car.x, car.y, car.f[0], car.f[1], car.t.length, car.t.width));
  const bad = [];
  for (let i = 0; i < cars.length; i++) {
    for (let j = 0; j < i; j++) {
      const a = cars[i], b = cars[j];
      if (Math.hypot(a.x - b.x, a.y - b.y) < 6 && (a.z == null) === (b.z == null) && overlap(boxes[i], boxes[j])) {
        bad.push(`${a.lot} cars at ${a.x.toFixed(1)}, ${a.y.toFixed(1)} and ${b.x.toFixed(1)}, ${b.y.toFixed(1)}`);
      }
    }
  }
  assert.deepEqual(bad.slice(0, 12), [], `${bad.length} pairs of cars overlap`);
});

test("both of every stall's dividers are painted", () => {
  const bad = [];
  for (const car of cars) {
    for (const s of [-1, 1]) {
      const rr = (s * car.w) / 2, ll = car.k * rr;
      const mx = car.c[0] + car.r[0] * rr + car.v[0] * ll, my = car.c[1] + car.r[1] * rr + car.v[1] * ll;
      const hit = near(mx, my, 1).some((i) => {
        const { a, b, L } = strips[i];
        const ux = (b[0] - a[0]) / L, uy = (b[1] - a[1]) / L;
        if (Math.abs(ux * car.v[0] + uy * car.v[1]) < 0.995) return false;   // runs along the stall
        const t = (mx - a[0]) * ux + (my - a[1]) * uy;
        const off = Math.abs((mx - a[0]) * uy - (my - a[1]) * ux);
        return t > -0.05 && t < L + 0.05 && off < 0.06;
      });
      if (!hit) { bad.push(`${car.lot} stall at ${car.c[0].toFixed(1)}, ${car.c[1].toFixed(1)}: no painted ${s < 0 ? 'left' : 'right'} divider`); break; }
    }
  }
  assert.deepEqual(bad.slice(0, 12), [], `${bad.length} stalls without lines`);
});
