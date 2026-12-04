// Bridge joins in the real app: the deck ends against the surfaces the player stands on (terrain and the whole
// ColliderSet, so hero landings count), then a walker and a buggy across every bridge.
//
//   node scripts/bridge-joins.browser.mjs [--port 5173] [--only way/123,way/456] [--no-drive] [--no-walk]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot (scripts/render-lock.mjs).
// 1. joins: along travel lines across each deck end (as scripts/bridge-joins.mjs, every metre across, 2 cm steps,
//    10 m on the deck to a metre past its end) the walking surface = the highest of the terrain and the first collider
//    top under a ray from just above the deck: the largest jump (fail > 3 cm) and crack length (fail > 5 cm). An end
//    that meets a wall (a hero facade) instead is checked with level rays at knee height: the deck must reach the
//    wall (no slot between them) at every lateral line.
// 2. walk: from 4 m out on each open ground end's approach, the scripted walker (player.setInput, 1/60 s steps)
//    crosses the deck to 4 m short of its far end (or 4 m past it onto the far approach): step-ups over 5 cm in an
//    update, landings faster than 2 m/s (a fall), stops (under 0.3 m/s for 0.5 s) and the height against the deck, on
//    the deck and half a metre either side of it (the approaches' own terrain is logged, not failed).
// 3. drive: on every road deck, a buggy spawned 14 m out on an approach (right-hand lane), pushed and steered along
//    the lane across the deck: frames off the ground, vertical jumps over 8 cm in a frame, impacts and stops.
// Prints a table and a JSON report; exit 1 when a check fails.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5173');
const only = opt('only', null)?.split(',') ?? null;
const decks = JSON.parse(fs.readFileSync(path.join(ROOT, 'public', 'data', 'bridges.json'), 'utf8')).bridges
  .filter((d) => !only || only.includes(d.id));

const owner = `bridge-joins:${process.pid}`;
await acquire(owner, { timeout: 7200 });
let browser, report;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(`http://localhost:${port}/?quality=low&weather=clear&time=12:00&view=first&nohud&x=-100&y=-60`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 1500000 });
  await page.evaluate(() => window.cmusim.ready(3));
  report = await page.evaluate(async ({ decks, walk, drive }) => {
    const c = window.cmusim;
    document.getElementById('overlay').hidden = true;
    const { deckColumns, rowAt } = await import('/src/bridges.ts');
    await c.player.collider?.ready;
    const V = c.camera.position.constructor;
    const world = c.buggies.world;
    const T = (x, y) => c.terrain.heightAt(x, y);
    const down = new V(0, -1, 0);
    /** walking surface at local (x, y): terrain, or the first walkable collider face under (zFrom + 1.2); a ray that
     * slips through the shared edge of two triangles is cast again 2 mm aside */
    const surface = (x, y, zFrom) => {
      const z = surface1(x, y, zFrom);
      if (z > zFrom - 0.3) return z;
      return Math.max(z, surface1(x + 0.002, y + 0.001, zFrom), surface1(x - 0.001, y - 0.002, zFrom));
    };
    const surface1 = (x, y, zFrom) => {
      const t = T(x, y);
      let top = Math.max(t, zFrom) + 1.2;
      for (let k = 0; k < 12 && top > t; k++) {
        const hit = world.raycast(new V(x, top, -y), down, top - t + 0.05);
        if (!hit) break;
        if (hit.normal.y > 0.6) return Math.max(t, hit.point.y);
        top = hit.point.y - 0.01; // a canopy, a rail or a slope: look under it
      }
      return t;
    };
    const wallAt = (x, y, z, dx, dy, max) => {
      const hit = world.raycast(new V(x, z, -y), new V(dx, 0, -dy), max);
      return hit && Math.abs(hit.normal.y) < 0.5 ? hit.distance : null;
    };
    const arc = (p) => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return s; };
    const out = { joins: [], walks: [], drives: [], fails: [] };
    const r3 = (v) => Math.round(v * 1000) / 1000;

    for (const d of decks) {
      const p = d.path, n = p.length, S = arc(p), L = S[n - 1], K = d.xk ?? 1;
      // station normals as the ribbon has them, interpolated between stations (a lateral line stays continuous)
      const SN = p.map((_, i) => { const a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)]; const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; });
      const at = (s) => { // point, unit direction (ux, uy: the left normal is (-uy, ux)) and nearest station at arc s
        const q = Math.min(Math.max(s, 0), L);
        let i = 1; while (i < n - 1 && S[i] < q) i++;
        const t = (q - S[i - 1]) / ((S[i] - S[i - 1]) || 1);
        const sx = p[i][0] - p[i - 1][0], sy = p[i][1] - p[i - 1][1], sl = Math.hypot(sx, sy) || 1;
        let nx = SN[i - 1][0] + (SN[i][0] - SN[i - 1][0]) * t, ny = SN[i - 1][1] + (SN[i][1] - SN[i - 1][1]) * t;
        const nl = Math.hypot(nx, ny) || 1; nx /= nl; ny /= nl;
        const over = s - q; // straight on past the ends
        return { x: p[i - 1][0] + sx * t + sx / sl * over, y: p[i - 1][1] + sy * t + sy / sl * over, ux: ny, uy: -nx, i: t < 0.5 ? i - 1 : i };
      };
      const deckTop = (s, o) => { const a = at(s), cols = deckColumns(d, s, L); return rowAt(p[a.i], K, Math.min(1, Math.max(0, (o - cols.lo) / (cols.hi - cols.lo)))); };
      for (const e of [0, 1]) {
        const end = d.ends?.[e] ?? { kind: 'ground', land: 0 };
        if (end.kind === 'edge' || end.kind === 'deck') continue;
        const row = { deck: d.id, name: d.name || d.kind, end: e ? 'end' : 'start', kind: end.kind };
        const sEnd = e ? L : 0, sgn = e ? 1 : -1; // outward along the path = sgn
        const land = end.land ?? 0;
        const cols = deckColumns(d, sEnd, L);
        const lats = [];
        for (let o = cols.lo + 0.45; o <= cols.hi - 0.45 + 1e-6; o += 1) lats.push(o);
        // a wall right past the end: the deck must reach it
        const a = at(sEnd - sgn * 2);
        let wall = 0, wallLines = 0, slot = 0;
        for (const o of lats) {
          const nx = -a.uy, ny = a.ux;
          const z = deckTop(sEnd - sgn * 2, o) + 0.5;
          const dist = wallAt(a.x + nx * o, a.y + ny * o, z, a.ux * sgn, a.uy * sgn, 4);
          if (dist != null) { wallLines++; slot = Math.max(slot, dist - 2); wall++; }
        }
        if (wallLines >= Math.ceil(lats.length / 2)) {
          row.wall = true; row.slot = r3(Math.max(0, slot));
          if (slot > 0.05) out.fails.push(`${d.id} ${row.end}: ${slot.toFixed(2)} m slot between the deck end and the wall`);
          out.joins.push(row);
          continue;
        }
        let step = 0, gap = 0, stepAt = null;
        for (const o of lats) {
          if (d.kerb && Math.abs(Math.abs(o) - d.width / 2) < 0.5) continue;
          const prof = [];
          let zHint = deckTop(sEnd - sgn * land, o);
          const vMin = Math.max(-10, -(L - land - (d.ends?.[1 - e]?.land ?? 0) - 0.5)); // a short deck: to its other end
          for (let v = vMin; v <= land + 1 + 1e-9; v += 0.02) { // up to a metre past the deck's end
            const s = sEnd - sgn * land + sgn * v;
            const q = at(s);
            const x = q.x - q.uy * o, y = q.y + q.ux * o;
            if (s > 0 && s < L) zHint = deckTop(s, o);
            prof.push(surface(x, y, zHint));
          }
          for (let i = 1; i < prof.length; i++) { const j = Math.abs(prof[i] - prof[i - 1]); if (j > step) { step = j; stepAt = [r3(o), r3(vMin + i * 0.02)]; } }
          const w = 50;
          let g = 0;
          for (let i = 0; i < prof.length; i++) {
            let l = -Infinity, r = -Infinity;
            for (let k = Math.max(0, i - w); k < i; k++) l = Math.max(l, prof[k]);
            for (let k = i + 1; k <= Math.min(prof.length - 1, i + w); k++) r = Math.max(r, prof[k]);
            if (prof[i] < Math.min(l, r) - 0.05) g += 0.02;
          }
          gap = Math.max(gap, g);
        }
        row.step = r3(step); row.gap = r3(gap); row.at = stepAt;
        if (step > 0.03) out.fails.push(`${d.id} ${row.end}: step ${step.toFixed(3)} m at ${JSON.stringify(stepAt)}`);
        if (gap > 0.05) out.fails.push(`${d.id} ${row.end}: gap ${gap.toFixed(2)} m`);
        out.joins.push(row);
      }

      // ends a walker or a buggy can come in by (a closed end has a barrier across it)
      const ground = [0, 1].filter((e) => d.ends?.[e]?.kind === 'ground' && !d.ends[e].closed);
      const open = (e) => d.ends?.[e]?.kind === 'ground' && !d.ends[e].closed;
      const step = (fn) => { c.player.update(1 / 60); c.avatar?.update(1 / 60, true); c.play.update(1 / 60); return fn?.(); };
      // ---- walk across from each ground end
      if (walk) for (const e of ground) {
        const sgn = e ? -1 : 1; // walking direction along the path
        const s0 = e ? L + 4 : -4, s1 = open(1 - e) ? (e ? -4 : L + 4) : (e ? 4 : L - 4);
        const o = d.kind === 'road' ? -sgn * d.width / 4 : 0; // the right-hand lane / the middle of a path
        const p0 = at(s0);
        const heading = Math.atan2(sgn * p0.ux, sgn * p0.uy) * 180 / Math.PI;
        c.teleport(p0.x - p0.uy * o, p0.y + p0.ux * o, heading);
        for (let i = 0; i < 20; i++) step();
        const res = { deck: d.id, from: e ? 'end' : 'start', stepUps: 0, maxStepUp: 0, falls: 0, maxFall: 0, stops: 0, below: 0, reached: false };
        let slow = 0, prevY = c.player.feet.y;
        for (let f = 0; f < 60 * 120; f++) {
          const fx = c.player.feet.x, fy = -c.player.feet.z;
          // progress along the path, aim 3 m ahead at the lane offset
          let best = 0, bd = Infinity;
          for (let s = -8; s <= L + 8; s += 0.5) { const q = at(s); const dd = Math.hypot(q.x - fx, q.y - fy); if (dd < bd) { bd = dd; best = s; } }
          if ((sgn > 0 && best >= s1) || (sgn < 0 && best <= s1)) { res.reached = true; break; }
          const tq = at(best + sgn * 3);
          const tx = tq.x - tq.uy * o, ty = tq.y + tq.ux * o;
          const hd = Math.atan2(tx - fx, ty - fy);
          c.player.setInput({ forward: 1, yaw: -hd });
          step();
          const ev = c.player.last;
          // on the deck or within half a metre of its ends (beyond, the approach's own terrain: logged, not failed);
          // a step-up is a rise of over 5 cm in one 1/60 s update (a run up a 50 % grade rises 3-4 cm)
          const onDeck = best > -0.5 && best < L + 0.5;
          if (ev?.stepUp > 0.05) { if (onDeck) { res.stepUps++; res.maxStepUp = Math.max(res.maxStepUp, r3(ev.stepUp)); res.stepAt ??= r3(best); } else res.approachSteps = (res.approachSteps ?? 0) + 1; }
          if (ev?.impact > 2) { if (onDeck) { res.falls++; res.maxFall = Math.max(res.maxFall, r3(ev.impact)); res.fallAt ??= r3(best); } else res.approachFalls = (res.approachFalls ?? 0) + 1; }
          const sp = Math.hypot(c.player.feet.x - fx, -c.player.feet.z - fy) * 60;
          slow = sp < 0.3 ? slow + 1 : 0;
          if (slow === 30) res.stops++;
          if (slow > 180) break;
          // never under the deck while over it
          if (best > 0.5 && best < L - 0.5) {
            const zd = deckTop(best, o);
            if (c.player.feet.y < zd - 0.3) res.below++;
          }
          prevY = c.player.feet.y;
        }
        c.player.setInput(null);
        const ok = res.reached && !res.stepUps && !res.falls && !res.stops && !res.below;
        if (!ok) out.fails.push(`walk ${d.id} from the ${res.from}: ${JSON.stringify(res)}`);
        out.walks.push(res);
        void prevY;
      }
      // ---- drive a buggy across each road deck from each ground end
      if (drive && d.kind === 'road') for (const e of ground) {
        const sgn = e ? -1 : 1;
        const s0 = e ? L + 14 : -14, s1 = open(1 - e) ? (e ? -8 : L + 8) : (e ? 6 : L - 6);
        const o = -sgn * Math.min(d.width / 4, 2.5);
        const p0 = at(s0);
        const x0 = p0.x - p0.uy * o, y0 = p0.y + p0.ux * o;
        c.teleport(x0 + sgn * p0.ux * -2, y0 + sgn * p0.uy * -2, 0);
        for (let i = 0; i < 10; i++) step();
        const yaw = Math.atan2(-sgn * p0.ux, sgn * p0.uy); // three yaw: forward (-sin, -cos) = (dx, -dy)
        const h = c.buggies.spawnBuggy({ x: x0, z: -y0 }, yaw, undefined, { validate: false });
        const res = { deck: d.id, from: e ? 'end' : 'start', spawned: !!h, airborne: 0, jumps: 0, maxJump: 0, impacts: 0, stops: 0, reached: false, vmax: 0 };
        if (!h) { out.fails.push(`drive ${d.id}: no buggy`); out.drives.push(res); continue; }
        c.buggies.enter(h);
        const b = h.body;
        let slow = 0, prevY = b.pos.y;
        for (let f = 0; f < 60 * 90; f++) {
          const fx = b.pos.x, fy = -b.pos.z;
          let best = 0, bd = Infinity;
          for (let s = -16; s <= L + 16; s += 0.5) { const q = at(s); const dd = Math.hypot(q.x - fx, q.y - fy); if (dd < bd) { bd = dd; best = s; } }
          if ((sgn > 0 && best >= s1) || (sgn < 0 && best <= s1)) { res.reached = true; break; }
          const tq = at(best + sgn * 6);
          const tx = tq.x - tq.uy * o, ty = tq.y + tq.ux * o;
          const want = Math.atan2(-(tx - fx), -(-ty - b.pos.z));
          const err = Math.atan2(Math.sin(want - b.yaw), Math.cos(want - b.yaw));
          // the drive mode reads the controller's input (W push, S brake, A / D steer)
          c.player.setInput({ forward: b.v > 7 ? -1 : b.v < 4 ? 1 : 0, right: err > 0.02 ? -1 : err < -0.02 ? 1 : 0 });
          step();
          if (!b.grounded) res.airborne++;
          const dy = Math.abs(b.pos.y - prevY);
          if (dy > 0.08) { res.jumps++; res.maxJump = Math.max(res.maxJump, r3(dy)); }
          if (b.events.impact > 1) res.impacts++;
          res.vmax = Math.max(res.vmax, r3(b.v));
          slow = Math.abs(b.v) < 0.3 ? slow + 1 : 0;
          if (slow === 60 && f > 120) res.stops++;
          if (slow > 240 && f > 120) break;
          prevY = b.pos.y;
        }
        c.player.setInput(null);
        c.buggies.exit();
        c.buggies.remove(h);
        const ok = res.reached && res.airborne < 6 && !res.jumps && !res.impacts && !res.stops;
        if (!ok) out.fails.push(`drive ${d.id} from the ${res.from}: ${JSON.stringify(res)}`);
        out.drives.push(res);
      }
    }
    return out;
  }, { decks, walk: !args.includes('--no-walk'), drive: !args.includes('--no-drive') });
  if (errors.length) report.pageErrors = errors.slice(0, 5);
} finally {
  await browser?.close().catch(() => {});
  release(owner);
}
for (const j of report.joins) {
  console.log(`${j.deck.padEnd(16)} ${String(j.name).slice(0, 22).padEnd(22)} ${j.end.padEnd(5)} ${j.kind.padEnd(8)} ` +
    (j.wall ? `wall, slot ${j.slot} m` : `step ${j.step} m gap ${j.gap} m${j.at ? ` at ${j.at.join('/')}` : ''}`));
}
for (const w of report.walks) console.log(`walk  ${w.deck.padEnd(16)} from ${w.from.padEnd(5)} reached ${w.reached} step-ups ${w.stepUps} (max ${w.maxStepUp}) falls ${w.falls} stops ${w.stops} under-deck ${w.below}`);
for (const r of report.drives) console.log(`drive ${r.deck.padEnd(16)} from ${r.from.padEnd(5)} reached ${r.reached} airborne ${r.airborne} jumps ${r.jumps} (max ${r.maxJump}) impacts ${r.impacts} stops ${r.stops} vmax ${r.vmax}`);
if (report.pageErrors) console.log('page errors:', report.pageErrors);
console.log(report.fails.length ? `FAIL (${report.fails.length}):\n  ${report.fails.join('\n  ')}` : 'bridge joins in the app OK');
process.exit(report.fails.length ? 1 : 0);
