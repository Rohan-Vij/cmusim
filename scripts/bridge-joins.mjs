// Bridge join audit: where every deck in public/data/bridges.json meets the road / path / deck / building at its ends.
//
//   node scripts/bridge-joins.mjs [bridges.json] [--json] [--quiet]
//
// Data only (no browser): the deck surface exactly as src/bridges.ts triangulates it (ribbon quads split r0-r1-l1 /
// r0-l1-l0, the cross-profile rows at ground ends, sidewalk bands), the terrain exactly as src/terrain.ts heightAt() answers it
// (terrain.u16d.bin decoded like src/data.ts). The walker stands on the higher of the two.
// For each ground end, along travel lines across the deck (every metre, clear of the edges and kerbs), from 10 m on
// the deck to 8 m out on the approach, at 2 cm steps:
//   step   largest height jump between neighbouring samples (a continuous grade never makes 3 cm in 2 cm)
//   gap    length where the surface dips more than 5 cm below the level on both sides within a metre (a crack)
//   grade  deck grade at the landing minus the approach grade beyond it
//   uncovered  the painted approach (its paved run, up to 12 m out) against the decks: metres of approach paving
//              with no deck in line with it on the left / right (reported; paving can be wider than a bridge)
//   carriage   road decks: the approach carriageway's centre offset from the deck's centre line, and its width
// Deck-to-deck joints: the step between the two decks. Edge ends (the world edge): the deck must stay level (no dive).
// Building ends: data/bridge_joins.json places them; the in-app check is scripts/bridge-joins.browser.mjs.
// Overlaps: two decks covering the same ground within 5 cm of height (z-fighting).
// Exit 1 when a step over 3 cm, a gap over 5 cm, a diving edge end or an overlap is found.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.join(ROOT, 'public', 'data');
const args = process.argv.slice(2);
const TRACE = (() => { const i = args.indexOf('--trace'); return i >= 0 ? args[i + 1].split(':') : null; })(); // id:start|end:lateral
const STEP_MAX = 0.03, GAP_MAX = 0.05, GAP_WIN = 1.0, DS = 0.02, LANE = 1.0, EDGE_CLEAR = 0.45;

export function loadTerrain(dir = DATA) {
  const t = JSON.parse(fs.readFileSync(path.join(dir, 'meta.json'), 'utf8')).terrain;
  const buf = fs.readFileSync(path.join(dir, t.file));
  let h;
  if (t.encoding === 'u16-delta') {
    const d = new Uint16Array(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
    h = new Float32Array(t.nx * t.ny);
    for (let j = 0; j < t.ny; j++) {
      let q = 0;
      for (let i = 0, k = j * t.nx; i < t.nx; i++, k++) { q = (q + d[k]) & 0xffff; h[k] = t.offset + q * t.scale; }
    }
  } else h = new Float32Array(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
  const { nx, ny, cell, x0, y0 } = t;
  const at = (x, y) => {
    const fx = Math.min(Math.max((x - x0) / cell, 0), nx - 1.001), fy = Math.min(Math.max((y - y0) / cell, 0), ny - 1.001);
    const i = Math.floor(fx), j = Math.floor(fy), tx = fx - i, ty = fy - j;
    const a = h[j * nx + i], b = h[j * nx + i + 1], c = h[(j + 1) * nx + i], e = h[(j + 1) * nx + i + 1];
    return tx >= ty ? a + (b - a) * tx + (e - b) * ty : a + (e - c) * tx + (c - a) * ty;
  };
  return { at, bounds: { x0, y0, x1: x0 + (nx - 1) * cell, y1: y0 + (ny - 1) * cell } };
}

/** Arc lengths of a path. */
const arc = (p) => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return s; };

/**
 * Lateral vertices of a deck top at arc s: fractions (0 = right edge, 1 = left edge) of the evenly spaced cross-profile
 * columns (xk) plus the carriageway edges when the deck has sidewalk bands. Must match src/bridges.ts deckColumns().
 */
export function deckColumns(d, s, L) {
  const hw = d.width / 2, K = d.xk ?? 1;
  const walk = (k) => (d.walks ? d.walks[k][0] + (d.walks[k][1] - d.walks[k][0]) * (L ? s / L : 0) : 0);
  const lo = -hw - walk(1), hi = hw + walk(0);
  const f = new Set();
  for (let k = 0; k <= K; k++) f.add(k / K);
  if (d.walks) for (const o of [-hw, hw]) if (o > lo + 1e-3 && o < hi - 1e-3) f.add((o - lo) / (hi - lo));
  return { lo, hi, cols: [...f].sort((a, b) => a - b) };
}

/** height of a station's top at column fraction t (a row interpolated, else the centreline z) */
export function rowAt(st, K, t) {
  const row = st[3];
  if (!Array.isArray(row)) return st[2];
  const x = t * K, k = Math.min(Math.floor(x), K - 1);
  return row[k] + (row[k + 1] - row[k]) * (x - k);
}

/** The deck's walkable top as triangles (local x, y, z), the same split as src/bridges.ts ribbon(). */
export function deckTriangles(d) {
  const p = d.path, n = p.length, S = arc(p), L = S[n - 1] || 1, K = d.xk ?? 1;
  const cols = [];
  for (let i = 0; i < n; i++) {
    const a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)];
    let dx = b[0] - a[0], dy = b[1] - a[1]; const l = Math.hypot(dx, dy) || 1; dx /= l; dy /= l;
    const nx = -dy, ny = dx;
    const { lo, hi, cols: fs } = deckColumns(d, S[i], L);
    cols.push(fs.map((t) => { const o = lo + (hi - lo) * t; return [p[i][0] + nx * o, p[i][1] + ny * o, rowAt(p[i], K, t)]; }));
  }
  const tris = [];
  for (let i = 0; i < n - 1; i++) {
    const A = cols[i], B = cols[i + 1];
    for (let k = 0; k + 1 < Math.min(A.length, B.length); k++) {
      const r0 = A[k], r1 = B[k], l1 = B[k + 1], l0 = A[k + 1];
      tris.push([r0, r1, l1], [r0, l1, l0]);
    }
  }
  return tris;
}

const CELL = 4;
/** triangles bucketed by CELL m cells of their bounding boxes */
function indexTris(tris) {
  const cells = new Map();
  for (const t of tris) {
    const xs = t.map((v) => v[0]), ys = t.map((v) => v[1]);
    for (let i = Math.floor(Math.min(...xs) / CELL); i <= Math.floor(Math.max(...xs) / CELL); i++) {
      for (let j = Math.floor(Math.min(...ys) / CELL); j <= Math.floor(Math.max(...ys) / CELL); j++) {
        const k = i * 100003 + j;
        if (!cells.has(k)) cells.set(k, []);
        cells.get(k).push(t);
      }
    }
  }
  tris.cells = cells;
  return tris;
}

/** z of the highest triangle over (x, y), or -Infinity */
function topAt(tris, x, y) {
  let best = -Infinity;
  const list = tris.cells ? tris.cells.get(Math.floor(x / CELL) * 100003 + Math.floor(y / CELL)) ?? [] : tris;
  for (const [a, b, c] of list) {
    const minx = Math.min(a[0], b[0], c[0]), maxx = Math.max(a[0], b[0], c[0]);
    if (x < minx - 1e-9 || x > maxx + 1e-9) continue;
    const miny = Math.min(a[1], b[1], c[1]), maxy = Math.max(a[1], b[1], c[1]);
    if (y < miny - 1e-9 || y > maxy + 1e-9) continue;
    const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
    if (Math.abs(d) < 1e-12) continue;
    const w1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d;
    const w2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d;
    const w3 = 1 - w1 - w2;
    if (w1 < -1e-9 || w2 < -1e-9 || w3 < -1e-9) continue;
    const z = w1 * a[2] + w2 * b[2] + w3 * c[2];
    if (z > best) best = z;
  }
  return best;
}

/** largest jump and dip length along a sampled surface */
function profileStats(S) {
  let step = 0, at = 0;
  for (let i = 1; i < S.length; i++) { const j = Math.abs(S[i] - S[i - 1]); if (j > step) { step = j; at = i; } }
  // a crack / hole: the surface more than GAP_MAX below the level on both sides within GAP_WIN (a sag in the road's
  // own grade is not one)
  const w = Math.round(GAP_WIN / DS), n = S.length;
  const winMax = (from, to) => { let m = -Infinity; for (let k = Math.max(0, from); k <= Math.min(n - 1, to); k++) m = Math.max(m, S[k]); return m; };
  let gap = 0, gapAt = null;
  for (let i = 0; i < n; i++) {
    if (i > 0 && i < n - 1 && S[i] >= S[i - 1] - 1e-9 && S[i] >= S[i + 1] - 1e-9) continue; // a local high is no dip
    if (S[i] < Math.min(winMax(i - w, i - 1), winMax(i + 1, i + w)) - GAP_MAX) { gap += DS; gapAt ??= i; }
  }
  return { step, stepAt: at, gap, gapAt };
}

export function audit(decks, terrain) {
  const rows = [], fails = [];
  const tri = decks.map((d) => indexTris(deckTriangles(d)));
  const near = (x, y) => { let z = -Infinity; for (const t of tri) z = Math.max(z, topAt(t, x, y)); return z; };
  decks.forEach((d, di) => {
    const p = d.path, n = p.length, S = arc(p), L = S[n - 1], hw = d.width / 2;
    const ends = d.ends ?? [{ kind: 'ground' }, { kind: 'ground' }];
    for (const e of [0, 1]) {
      const end = ends[e];
      const row = { deck: d.id, name: d.name || d.kind, end: e ? 'end' : 'start', kind: end.kind };
      // outward direction at the end and the landing station
      const q = e ? p[n - 1] : p[0], r = e ? p[n - 2] : p[1];
      let ux = q[0] - r[0], uy = q[1] - r[1]; const ul = Math.hypot(ux, uy) || 1; ux /= ul; uy /= ul;
      const nx = -uy, ny = ux; // left of the outward direction
      const land = end.land ?? 0;
      const sLand = e ? L - land : land;
      // station normals as the ribbon has them (from the neighbours), interpolated between stations: a line at a
      // fixed lateral offset is continuous like the deck's edges
      const SN = p.map((_, i) => { const a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)]; const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; });
      const atS = (s) => { // point on the path at arc s (0..L) and its left-of-outward normal
        let i = 1; while (i < n - 1 && S[i] < s) i++;
        const t = (s - S[i - 1]) / ((S[i] - S[i - 1]) || 1);
        const f = e ? 1 : -1; // outward is the path direction at the end, against it at the start
        let mx = SN[i - 1][0] + (SN[i][0] - SN[i - 1][0]) * t, my = SN[i - 1][1] + (SN[i][1] - SN[i - 1][1]) * t;
        const ml = Math.hypot(mx, my) || 1; mx /= ml; my /= ml;
        return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t, mx * f, my * f];
      };
      // travel line point at signed distance v from the landing (v > 0 outward), lateral o (+ = left of outward)
      const pt = (v, o) => {
        // the line follows the deck (each segment's normal, as the browser audit does), straight on past the end
        const s = e ? sLand + v : sLand - v;
        if (s >= 0 && s <= L) { const [x, y, mx, my] = atS(s); return [x + mx * o, y + my * o]; }
        const over = e ? s - L : -s;
        return [q[0] + ux * over + nx * o, q[1] + uy * over + ny * o];
      };
      const zLand = (() => { const [x, y] = pt(0, 0); return topAt(tri[di], x, y); })();
      if (end.kind === 'edge') {
        // the world edge: the deck must not dive (the last 10 m stay within 0.6 m of level)
        const z0 = e ? p[n - 1][2] : p[0][2];
        const kIn = e ? Math.max(0, n - 6) : Math.min(n - 1, 5);
        const dz = Math.abs(z0 - p[kIn][2]);
        row.dive = +dz.toFixed(2);
        if (dz > 0.6) fails.push(`${d.id} ${row.end}: edge end dives ${dz.toFixed(2)} m`);
        rows.push(row);
        continue;
      }
      if (end.kind === 'deck') {
        // the partner deck sharing this end node: step between the two tops just either side of the joint
        const [x0, y0] = [q[0] - ux * 0.05, q[1] - uy * 0.05], [x1, y1] = [q[0] + ux * 0.05, q[1] + uy * 0.05];
        let worst = 0;
        for (let o = -hw + EDGE_CLEAR; o <= hw - EDGE_CLEAR + 1e-6; o += LANE) {
          const a = topAt(tri[di], x0 + nx * o, y0 + ny * o);
          let b = -Infinity; tri.forEach((t, j) => { if (j !== di) b = Math.max(b, topAt(t, x1 + nx * o, y1 + ny * o)); });
          if (Number.isFinite(a) && Number.isFinite(b)) worst = Math.max(worst, Math.abs(a - b));
          else if (Number.isFinite(a)) worst = Math.max(worst, a - terrain.at(x1 + nx * o, y1 + ny * o));
        }
        row.step = +worst.toFixed(3);
        if (worst > STEP_MAX) fails.push(`${d.id} ${row.end}: deck joint step ${worst.toFixed(3)} m`);
        rows.push(row);
        continue;
      }
      if (end.kind === 'building') { row.z = +(e ? p[n - 1][2] : p[0][2]).toFixed(2); rows.push(row); continue; }
      if (end.closed) { row.closed = true; row.was = end.step0 ?? null; rows.push(row); continue; } // a barrier across it
      // ground: travel lines across the walkable width
      const wl = d.walks ? d.walks[e ? 0 : 1][e] : 0, wr = d.walks ? d.walks[e ? 1 : 0][e] : 0; // left / right of the outward direction
      const lo = -hw - wr + EDGE_CLEAR, hi = hw + wl - EDGE_CLEAR;
      const offs = [];
      for (let o = lo; o <= hi + 1e-6; o += LANE) offs.push(o);
      if (offs[offs.length - 1] < hi - 0.2) offs.push(hi);
      if (!offs.some((o) => Math.abs(o) < 0.2)) offs.push(0); // the centre line (where the walk test walks)
      let step = 0, gap = 0, worstO = 0, stepV = 0, gapV = 0, gapO = 0;
      for (const o of offs) {
        if (d.kerb && Math.abs(Math.abs(o) - hw) < 0.5) continue; // the kerb strip on the carriageway edge
        const prof = [];
        // from 10 m in on the deck (a short deck: up to its other end) out past this one
        const vMin = Math.max(-10, -(L - land - (ends[1 - e].land ?? 0) - 0.5));
        for (let v = vMin; v <= 8 + 1e-9; v += DS) {
          const [x, y] = pt(v, o);
          prof.push(Math.max(terrain.at(x, y), near(x, y)));
        }
        const st = profileStats(prof);
        if (TRACE && TRACE[0] === d.id && TRACE[1] === row.end && Math.abs(+TRACE[2] - o) < 0.06) {
          for (let i = Math.max(0, st.stepAt - 15); i < Math.min(prof.length, st.stepAt + 15); i++) {
            const v = vMin + i * DS, [x, y] = pt(v, o);
            console.log('trace', v.toFixed(2), 'surface', prof[i].toFixed(3), 'terrain', terrain.at(x, y).toFixed(3), 'deck', topAt(tri[di], x, y).toFixed(3));
          }
        }
        if (st.step > step) { step = st.step; worstO = o; stepV = vMin + st.stepAt * DS; }
        if (st.gap > gap) { gap = st.gap; gapV = vMin + st.gapAt * DS; gapO = o; }
      }
      row.step = +step.toFixed(3); row.gap = +gap.toFixed(2); row.at = [+worstO.toFixed(1), +stepV.toFixed(2)]; if (gap) row.gapAt = [+gapO.toFixed(1), +gapV.toFixed(2)];
      // grade: deck over the last 3 m before the landing vs approach over the 3 m after it
      const [ax, ay] = pt(-3, 0), [bx, by] = pt(3, 0);
      const gDeck = (zLand - topAt(tri[di], ax, ay)) / 3, gRoad = (terrain.at(bx, by) - terrain.at(...pt(0, 0))) / 3;
      row.grade = +(gDeck - gRoad).toFixed(3);
      row.moved = end.osm ?? 0;
      row.was = end.step0 ?? null;
      // lateral: the painted approach 3 m past the end (its carriageway and paved run, from the pipeline, + = left of the
      // path) against the decks a metre before the landing: metres of the approach's paving (up to 12 m out) with no
      // deck in line with it, on each side (a walker there meets a parapet end or the edge). Reported, not failed:
      // paving can be wider than any bridge (a plaza, a junction mouth).
      if (end.approach?.paved) {
        let [pr, pl] = end.approach.paved;
        if (!e) [pr, pl] = [-pl, -pr]; // to left-of-outward
        const miss = [0, 0];
        for (let o = Math.max(pr, -12); o <= Math.min(pl, 12); o += 0.25) {
          const [x, y] = pt(-1, o);
          if (!Number.isFinite(near(x, y))) miss[o > 0 ? 0 : 1] += 0.25;
        }
        row.uncovered = miss;
        if (end.approach.road && d.kind === 'road') {
          let [rr, rl] = end.approach.road;
          if (!e) [rr, rl] = [-rl, -rr];
          const yellow = d.paint?.find((q) => q.colour === 'yellow'); // the deck's centre line
          const c = (yellow ? yellow.off[e] : d.centre ?? 0) * (e ? 1 : -1);
          row.carriage = [+(((rr + rl) / 2) - c).toFixed(2), +(rl - rr).toFixed(2)]; // its centre's offset from the deck's centre line paint, its width
        }
      }
      if (step > STEP_MAX) fails.push(`${d.id} ${row.end}: step ${step.toFixed(3)} m at lateral ${worstO.toFixed(1)}`);
      if (gap > GAP_MAX) fails.push(`${d.id} ${row.end}: gap ${gap.toFixed(2)} m`);
      rows.push(row);
    }
  });
  // overlaps: two decks' tops within 5 cm of each other over the same ground (z-fighting)
  const overlaps = [];
  for (let i = 0; i < decks.length; i++) {
    for (let j = i + 1; j < decks.length; j++) {
      let hits = 0;
      for (const [a, b, c] of tri[i]) {
        const x = (a[0] + b[0] + c[0]) / 3, y = (a[1] + b[1] + c[1]) / 3, z = (a[2] + b[2] + c[2]) / 3;
        const zj = topAt(tri[j], x, y);
        if (Number.isFinite(zj) && Math.abs(zj - z) < 0.05) hits++;
      }
      if (hits) { overlaps.push(`${decks[i].id} / ${decks[j].id}: ${hits} triangles`); fails.push(`overlap ${decks[i].id} / ${decks[j].id}`); }
    }
  }
  return { rows, fails, overlaps };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const file = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--trace') ?? path.join(DATA, 'bridges.json');
  const decks = JSON.parse(fs.readFileSync(file, 'utf8')).bridges;
  const res = audit(decks, loadTerrain());
  if (args.includes('--json')) console.log(JSON.stringify(res, null, 1));
  else if (!args.includes('--quiet')) {
    for (const r of res.rows) {
      const f = (k, u = '') => (r[k] == null ? '' : ` ${k} ${Array.isArray(r[k]) ? r[k].join('/') : r[k]}${u}`);
      console.log(`${r.deck.padEnd(16)} ${String(r.name).slice(0, 22).padEnd(22)} ${r.end.padEnd(5)} ${r.kind.padEnd(8)}` +
        f('step', ' m') + f('gap', ' m') + f('grade') + f('dive', ' m') + f('z') + f('moved', ' m') + f('was', ' m') + f('uncovered', ' m') + f('carriage') + f('closed') + f('at') + f('gapAt'));
    }
    if (res.overlaps.length) console.log('overlaps:\n  ' + res.overlaps.join('\n  '));
  }
  console.log(res.fails.length ? `FAIL (${res.fails.length}):\n  ${res.fails.join('\n  ')}` : `bridge joins OK: ${res.rows.length} deck ends`);
  process.exit(res.fails.length ? 1 : 0);
}
