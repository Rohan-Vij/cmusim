// Tests for the cinematic camera system (src/cinematic/path.ts, shots.ts, timeline.ts, sun.ts) and a
// validation of scripts/cinematic/shots.json against the real map data. No browser, no GPU: the TypeScript
// modules load through Vite's SSR loader (no server is started, nothing listens on a port).
//
//   node scripts/cinematic/test.mjs
//
// Deterministic by construction: every check samples the timeline at t = frame / fps.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const readJson = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));

// own cache dir: never touch node_modules/.vite, which the main checkout and every worktree share (junction)
const vite = await createServer({ root, logLevel: 'error', configFile: false, cacheDir: path.join(os.tmpdir(), 'cmusim-cinematic-test-vite'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] } });
let failed = 0, passed = 0;
const test = async (name, fn) => {
  try { await fn(); passed++; console.log(`  ok  ${name}`); } catch (e) { failed++; console.log(`  FAIL ${name}\n       ${e.message.split('\n').join('\n       ')}`); }
};

try {
  const P = await vite.ssrLoadModule('/src/cinematic/path.ts');
  const S = await vite.ssrLoadModule('/src/cinematic/shots.ts');
  const T = await vite.ssrLoadModule('/src/cinematic/timeline.ts');
  const SUN = await vite.ssrLoadModule('/src/cinematic/sun.ts');

  // ---------------------------------------------------------------- a resolver over the real data files
  const meta = readJson('public/data/meta.json');
  const places = readJson('public/data/places.json');
  const buildings = readJson('public/data/buildings.json');
  const bl = Array.isArray(buildings) ? buildings : buildings.buildings;
  const tt = meta.terrain;
  // a smooth fake terrain (tests need determinism and continuity, not the real heights)
  const ground = (x, y) => 10 + 4 * Math.sin(x / 70) + 3 * Math.cos(y / 55);
  const LAT = meta.origin.lat, LON = meta.origin.lon;
  const resolver = {
    ground,
    place: (n) => places.viewpoints[n.toLowerCase()] ?? null,
    object: (name) => {
      const id = name.replace(/^model:/, '');
      const b = bl.find((x) => x.id === id);
      if (!b) return null;
      const ring = b.parts?.[0]?.outer ?? b.parts?.[0]?.footprint ?? [];
      if (!ring.length) return [0, 20, 0];
      const cx = ring.reduce((s, p) => s + p[0], 0) / ring.length, cy = ring.reduce((s, p) => s + p[1], 0) / ring.length;
      return [cx, ground(cx, cy) + 10, -cy];
    },
    sun: (date) => SUN.sunTimes(date, LAT, LON),
    nyTime: SUN.nyTime,
    bounds: { x0: tt.x0, y0: tt.y0, x1: tt.x0 + (tt.nx - 1) * tt.cell, y1: tt.y0 + (tt.ny - 1) * tt.cell },
  };

  console.log('path math');
  await test('easings hit 0 and 1 and stay in range', () => {
    for (const name of Object.keys(P.EASES)) {
      assert.equal(P.ease(name, 0), 0, name);
      assert.ok(Math.abs(P.ease(name, 1) - 1) < 1e-12, name);
      for (let i = 0; i <= 20; i++) { const v = P.ease(name, i / 20); assert.ok(v >= -1e-9 && v <= 1 + 1e-9, `${name}(${i / 20}) = ${v}`); }
    }
  });
  const keys = [
    { t: 0, pos: [0, 10, 0], look: [100, 0, 0], fov: 40, roll: 0 },
    { t: 2, pos: [20, 12, -5], look: [100, 0, -20], fov: 50, roll: 5 },
    { t: 5, pos: [30, 20, -40], look: [90, 5, -60], fov: 45, roll: 0 },
    { t: 6, pos: [31, 20, -41], look: [90, 5, -60], fov: 45, roll: 0 },
  ];
  for (const interp of ['catmull', 'bezier', 'linear']) {
    await test(`${interp}: passes through every key at its time`, () => {
      const p = P.buildPath(keys, interp, 'keys', 6);
      for (const k of keys) {
        const s = P.samplePath(p, k.t);
        for (let i = 0; i < 3; i++) assert.ok(Math.abs(s.pos[i] - k.pos[i]) < 1e-9, `pos at t=${k.t}`);
        assert.ok(Math.abs(s.fov - k.fov) < 1e-9);
      }
    });
    await test(`${interp}: continuous (no jump > 3x the mean step between 60 fps samples)`, () => {
      const p = P.buildPath(keys, interp, 'keys', 6);
      let prev = P.samplePath(p, 0).pos, max = 0, sum = 0, n = 0;
      for (let f = 1; f <= 360; f++) {
        const q = P.samplePath(p, f / 60).pos;
        const d = Math.hypot(q[0] - prev[0], q[1] - prev[1], q[2] - prev[2]);
        max = Math.max(max, d); sum += d; n++;
        prev = q;
      }
      assert.ok(max < 3 * (sum / n) + 1e-6, `max step ${max.toFixed(3)} vs mean ${(sum / n).toFixed(3)}`);
    });
  }
  await test('bezier handles override the automatic tangents', () => {
    const k2 = keys.slice(0, 2).map((k) => ({ ...k }));
    k2[0].outH = [0, 30, 0];
    const a = P.samplePath(P.buildPath(keys.slice(0, 2), 'bezier', 'keys', 2), 1).pos;
    const b = P.samplePath(P.buildPath(k2, 'bezier', 'keys', 2), 1).pos;
    assert.ok(b[1] - a[1] > 5, `handle lifts the midpoint (${a[1].toFixed(2)} → ${b[1].toFixed(2)})`);
  });
  await test('constant timing: even speed along the curve (within 3 %)', () => {
    const p = P.buildPath(keys, 'catmull', 'constant', 6);
    const speeds = [];
    let prev = P.samplePath(p, 0).pos;
    for (let f = 1; f <= 120; f++) {
      const q = P.samplePath(p, (f / 120) * 6).pos;
      speeds.push(Math.hypot(q[0] - prev[0], q[1] - prev[1], q[2] - prev[2]));
      prev = q;
    }
    const mean = speeds.reduce((a, b) => a + b) / speeds.length;
    for (const s of speeds) assert.ok(Math.abs(s - mean) / mean < 0.03, `step ${s.toFixed(4)} vs mean ${mean.toFixed(4)}`);
    assert.ok(Math.abs(mean * 120 - p.length) / p.length < 0.01, 'covers the whole length');
  });
  await test('a locked-off camera (one key) never moves', () => {
    const p = P.buildPath([keys[0]], 'catmull', 'keys', 4);
    for (const t of [0, 1, 3.99]) assert.deepEqual(P.samplePath(p, t).pos, keys[0].pos);
  });
  await test('shake is a pure function of t and small', () => {
    assert.deepEqual(P.shake(3.21, 0.05, 1.3, 2), P.shake(3.21, 0.05, 1.3, 2));
    for (let t = 0; t < 10; t += 0.37) for (const v of P.shake(t, 0.05)) assert.ok(Math.abs(v) <= 0.05 + 1e-12);
  });

  console.log('sun');
  await test('sunrise / sunset over campus on 2026-10-17 (EDT): about 07:31 and 18:36, sun at the horizon', async () => {
    const { sunrise, sunset } = SUN.sunTimes('2026-10-17', LAT, LON);
    const fmt = (ms) => new Date(ms).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour12: false });
    const mins = (ms) => { const [h, m] = fmt(ms).split(':').map(Number); return h * 60 + m; };
    assert.ok(Math.abs(mins(sunrise) - (7 * 60 + 31)) <= 6, `sunrise ${fmt(sunrise)}`);
    assert.ok(Math.abs(mins(sunset) - (18 * 60 + 36)) <= 6, `sunset ${fmt(sunset)}`);
    const astro = await vite.ssrLoadModule('/src/atmosphere/astro.ts');
    const o = { azimuth: 0, elevation: 0 };
    assert.ok(Math.abs(astro.sunPosition(sunset, LAT, LON, o).elevation + 0.833) < 0.01);
    assert.ok(o.azimuth > 240 && o.azimuth < 270, `sunset azimuth ${o.azimuth.toFixed(1)} (WSW)`);
  });
  await test('time specs: HH:MM:SS, sunrise±N, sunset±N', () => {
    const d = '2026-10-17';
    const { sunset } = SUN.sunTimes(d, LAT, LON);
    assert.equal(S.resolveTime('sunset-30', d, resolver, 'x'), sunset - 30 * 60000);
    assert.equal(S.resolveTime('sunset + 2.5', d, resolver, 'x'), sunset + 150000);
    assert.equal(S.resolveTime('18:30:15', d, resolver, 'x') - S.resolveTime('18:30', d, resolver, 'x'), 15000);
    assert.throws(() => S.resolveTime('dusk', d, resolver, 'x'));
  });

  console.log('shots.json');
  const json = readJson('scripts/cinematic/shots.json');
  let list;
  await test('resolves with no errors and no warnings (every point on the map, every ref known)', () => {
    list = S.resolveShotList(json, resolver);
    assert.deepEqual(list.warnings, []);
    assert.ok(list.shots.length >= 8);
  });
  await test('tells a story: dawn → Hamerschlag → banners → swing → buggies → the Fence → the Cut → Tepper → dusk → title', () => {
    const ids = list.cuts.main.shots.map((s) => (typeof s === 'string' ? s : s.id));
    assert.deepEqual(ids, ['dawn-aerial', 'mall-hamerschlag', 'hunt-banners', 'swing-cut', 'buggies-schenley', 'buggies-chute', 'fence-paint', 'cut-golden', 'tepper-sunset', 'dusk-aerial', 'title']);
    const byId = Object.fromEntries(list.shots.map((s) => [s.id, s]));
    const { sunrise, sunset } = SUN.sunTimes(json.defaults.date, LAT, LON);
    assert.ok(Math.abs(byId['dawn-aerial'].simStart - sunrise) < 15 * 60000, 'dawn shot at sunrise');
    for (const id of ['cut-golden', 'tepper-sunset']) assert.ok(Math.abs(byId[id].simStart - sunset) < 40 * 60000, `${id} near sunset`);
    assert.ok(byId['dusk-aerial'].simStart > sunset, 'dusk after sunset');
    assert.equal(byId.title.kind, 'title');
    assert.equal(byId.title.card.text, 'CMU SIM');
    // every feature is real now (D1 avatar, D2 buggy / Fence / swing): no stand-ins left in the film
    for (const sh of list.shots) assert.equal(sh.placeholder, null, `${sh.id} still waits for a feature`);
    for (const id of ['swing-cut', 'buggies-schenley', 'buggies-chute', 'fence-paint']) assert.ok(Math.abs(byId[id].simStart - sunset) < 60 * 60000, `${id} in the golden hour`);
  });
  await test('launch30: 30 s at most, title first, no labels, quick cuts, the Chute ends at the apex', () => {
    const cut = T.buildCut(list, 'launch30');
    assert.ok(cut.duration <= 30 + 1e-9, `${cut.duration} s`);
    assert.equal(cut.labels, false);
    assert.equal(T.buildCut(list, 'main').labels, true);
    const first = cut.entries[0];
    assert.equal(first.shot.kind, 'title');
    assert.equal(first.shot.card.text, 'CMU SIM');
    assert.ok(first.dur <= 3, `opening title ${first.dur} s`);
    assert.ok(first.shot.card.type * first.shot.card.text.length < 0.5, 'the title types on in a blink');
    const last = cut.entries[cut.entries.length - 1];
    assert.equal(last.shot.kind, 'title');
    assert.ok(last.shot.simStart > SUN.sunTimes(json.defaults.date, LAT, LON).sunset, 'ends on the dusk aerial');
    // feature shots run 1.5-4 s; the building montages are one guitar note each (a few frames), two runs at most,
    // no building twice in a run
    const montage = (e) => /^m[ab]-/.test(e.shot.id);
    for (const e of cut.entries.slice(1, -1)) {
      if (montage(e)) assert.ok(e.dur >= 2 / cut.fps && e.dur <= 0.5, `${e.shot.id}: ${e.dur} s`);
      else assert.ok(e.dur >= 1.5 && e.dur <= 4, `${e.shot.id}: ${e.dur} s`);
    }
    const runs = new Set(cut.entries.filter(montage).map((e) => e.shot.id.slice(0, 2)));
    assert.ok(runs.size >= 1 && runs.size <= 2, `${runs.size} montage runs`);
    for (const r of runs) {
      const ids = cut.entries.filter((e) => e.shot.id.startsWith(`${r}-`)).map((e) => e.shot.id);
      assert.equal(new Set(ids).size, ids.length, `a building twice in ${r}`);
    }
    const ids = cut.entries.map((e) => e.shot.id);
    for (const id of ['swing-cut', 'buggies-schenley', 'buggies-chute', 'fence-spray', 'cut-golden', 'cut-lights']) assert.ok(ids.includes(id), id);
    for (const id of ['mall-hamerschlag', 'hunt-banners', 'tepper-sunset']) assert.ok(!ids.includes(id), id);
    const chute = cut.entries.find((e) => e.shot.id === 'buggies-chute');
    assert.ok(chute.from + chute.dur <= chute.shot.duration + 1e-6, 'the Chute entry stops at the end of the shot (the apex)');
    // cut to 30.0 s of music: exactly 900 frames, every cut on a whole frame
    assert.equal(cut.frames, 900);
    for (const e of cut.entries) assert.ok(Math.abs(e.start * cut.fps - Math.round(e.start * cut.fps)) < 1e-6, `${e.shot.id} starts on a frame`);
    // the closing card waits for card.at: nothing over the aerial before it
    assert.ok(last.shot.card.at > 1 && last.shot.card.at < last.dur - 2);
    // both titles are the word alone; the opener lays it over a daytime aerial, typed in fast
    assert.equal(first.shot.card.background, 'scene');
    assert.ok(first.shot.card.delay + first.shot.card.type * first.shot.card.text.length < 0.8, 'the opener types in fast');
    const { sunrise: rise, sunset: set } = SUN.sunTimes(json.defaults.date, LAT, LON);
    assert.ok(first.shot.simStart > rise + 90 * 60000 && first.shot.simEnd < set - 120 * 60000, 'the opener is in daylight');
    assert.equal(first.shot.card.sub, '');
    assert.equal(last.shot.card.sub, '');
    // the Fence: students spraying it, about 3 s
    const fence = cut.entries.find((e) => e.shot.id === 'fence-spray');
    assert.ok(fence.dur >= 2.5 && fence.dur <= 3.5);
    assert.ok(fence.shot.actors.filter((a) => a.kind === 'sprayer').length >= 1);
  });
  await test('spray aim: two passes a loop, right along the upper rail, back along the lower', async () => {
    const F = await vite.ssrLoadModule('/src/cinematic/fence.ts');
    const a0 = F.sprayAim(0), a25 = F.sprayAim(0.25), a5 = F.sprayAim(0.5), a75 = F.sprayAim(0.75);
    assert.ok(a0.band > 0.99 && Math.abs(a0.x) < 1e-9, 'mid-pass on the upper rail');
    assert.ok(Math.abs(a25.x - 1) < 1e-9 && Math.abs(a25.band) < 1e-9, 'turns at the right end');
    assert.ok(a5.band < -0.99, 'back on the lower rail');
    assert.ok(Math.abs(a75.x + 1) < 1e-9, 'turns at the left end');
    assert.ok(Math.abs(F.sprayAim(1.1).x - F.sprayAim(0.1).x) < 1e-9, 'loops');
  });
  await test('bad shot lists fail with the JSON path', () => {
    const bad = structuredClone(json);
    const ci = bad.shots.findIndex((s) => s.id === 'cut-golden');
    bad.shots[ci].camera.keys[1].look = 'place:nowhere';
    assert.throws(() => S.resolveShotList(bad, resolver), (e) => e.message.includes(`shots[${ci}] (cut-golden).camera.keys[1].look: unknown place "nowhere"`));
    const bad2 = structuredClone(json);
    bad2.cuts.vertical.shots.push('missing');
    const vi = bad2.cuts.vertical.shots.length - 1;
    assert.throws(() => S.resolveShotList(bad2, resolver), (e) => e.message.includes(`cuts.vertical.shots[${vi}]: no shot "missing"`));
    const bad3 = structuredClone(json);
    bad3.shots[0].weather = 'sunny';
    assert.throws(() => S.resolveShotList(bad3, resolver), /weather/);
    const bad4 = structuredClone(json);
    bad4.cuts.launch30.labels = 'no';
    assert.throws(() => S.resolveShotList(bad4, resolver), /cuts\.launch30\.labels/);
    const bad5 = structuredClone(json);
    bad5.shots.find((s) => s.id === 'dusk-title').card.at = 99;
    assert.throws(() => S.resolveShotList(bad5, resolver), /card\.at/);
  });

  console.log('timeline (determinism)');
  for (const cutName of ['main', 'vertical', 'launch30']) {
    await test(`${cutName}: frame count, entry boundaries`, () => {
      const cut = T.buildCut(list, cutName);
      assert.equal(cut.frames, Math.round(cut.duration * cut.fps));
      let at = 0;
      for (const e of cut.entries) { assert.ok(Math.abs(e.start - at) < 1e-9); at += e.dur; }
      for (const [i, e] of cut.entries.entries()) {
        assert.equal(T.locate(cut, e.start).index, i);
        assert.equal(T.locate(cut, e.start + e.dur - 1e-6).index, i);
      }
    });
    await test(`${cutName}: every frame is a pure function of its time (same pose sampled forwards, backwards, alone)`, () => {
      const cut = T.buildCut(list, cutName);
      const sample = (f) => { const t = T.frameTime(cut, f); const l = T.locate(cut, t); return [T.cameraAt(l.entry, l.local, ground), T.simTimeAt(l.entry.shot, l.local), l.entry.shot.actors.map((a) => T.actorPose(a, l.local, ground).pos)]; };
      const fwd = [];
      for (let f = 0; f < cut.frames; f++) fwd.push(JSON.stringify(sample(f)));
      for (let f = cut.frames - 1; f >= 0; f -= 7) assert.equal(JSON.stringify(sample(f)), fwd[f], `frame ${f}`);
      // a fresh resolve of the same JSON gives the same frames
      const list2 = S.resolveShotList(json, resolver);
      const cut2 = T.buildCut(list2, cutName);
      for (let f = 0; f < cut.frames; f += 13) {
        const t = T.frameTime(cut2, f), l = T.locate(cut2, t);
        const s = [T.cameraAt(l.entry, l.local, ground), T.simTimeAt(l.entry.shot, l.local), l.entry.shot.actors.map((a) => T.actorPose(a, l.local, ground).pos)];
        assert.equal(JSON.stringify(s), fwd[f], `frame ${f} after a re-resolve`);
      }
    });
    await test(`${cutName}: within a shot the camera never jumps and stays above the terrain`, () => {
      const cut = T.buildCut(list, cutName);
      let prev = null, prevEntry = null;
      for (let f = 0; f < cut.frames; f++) {
        const l = T.locate(cut, T.frameTime(cut, f));
        const c = T.cameraAt(l.entry, l.local, ground);
        assert.ok(c.pos[1] >= ground(c.pos[0], -c.pos[2]) + l.entry.shot.clearance - 1e-9, `frame ${f} below ground`);
        assert.ok(c.fov >= 5 && c.fov <= 120);
        if (prev && prevEntry === l.entry) {
          const d = Math.hypot(c.pos[0] - prev[0], c.pos[1] - prev[1], c.pos[2] - prev[2]);
          assert.ok(d < 4, `frame ${f} (${l.entry.shot.id}): camera jumped ${d.toFixed(2)} m in one frame`);
        }
        prev = c.pos; prevEntry = l.entry;
      }
    });
  }
  await test('vertical cut: trims and fov scale applied', () => {
    const cut = T.buildCut(list, 'vertical');
    assert.equal(cut.width, 1080);
    assert.equal(cut.height, 1920);
    const mall = cut.entries.find((e) => e.shot.id === 'fence-paint');
    assert.equal(mall.from, 1);
    assert.equal(mall.dur, 5);
    const l = T.locate(cut, mall.start);
    assert.ok(Math.abs(l.local - 1) < 1e-9);
    const main = T.buildCut(list, 'main');
    const lm = T.locate(main, main.entries.find((e) => e.shot.id === 'fence-paint').start + 1);
    const fv = T.cameraAt(mall, 1, ground).fov, fm = T.cameraAt(lm.entry, lm.local, ground).fov;
    assert.ok(Math.abs(fv / fm - 1.45) < 1e-9, `vertical fov ${fv} vs main ${fm}`);
  });
  await test('actors: buggies move at their speed along the course and stay on it', () => {
    const shot = list.shots.find((s) => s.id === 'buggies-chute');
    const a = shot.actors[0];
    const p0 = T.actorPose(a, 1, ground), p1 = T.actorPose(a, 2, ground);
    const d = Math.hypot(p1.pos[0] - p0.pos[0], p1.pos[2] - p0.pos[2]);
    assert.ok(Math.abs(d - a.speed) / a.speed < 0.04, `moved ${d.toFixed(2)} m in 1 s at ${a.speed} m/s`);
    assert.ok(Math.abs(p0.pos[1] - ground(p0.pos[0], -p0.pos[2])) < 1e-9, 'on the terrain');
    const end = T.actorPose(a, shot.duration, ground);
    assert.ok(end.travelled <= a.path.length + 1e-6);
    // north-west down Schenley Drive, then swinging right into the Chute (the shot ends at the apex)
    const before = T.actorPose(a, 0.5, ground).heading, after = T.actorPose(a, shot.duration, ground).heading;
    assert.ok(before > 270 && before < 340, `heading before the Chute ${before.toFixed(0)}`);
    const turn = ((after - before + 540) % 360) - 180;
    assert.ok(turn > 30, `turned ${turn.toFixed(0)} deg right into the Chute`);
  });
  await test('fades: fade-in from black, out to black', () => {
    const cut = T.buildCut(list, 'main');
    assert.equal(T.fadeAt(T.locate(cut, 0)), 1);
    assert.ok(T.fadeAt(T.locate(cut, 0.75)) > 0.4 && T.fadeAt(T.locate(cut, 0.75)) < 0.6);
    assert.equal(T.fadeAt(T.locate(cut, 3)), 0);
    assert.ok(T.fadeAt(T.locate(cut, cut.duration - 1e-6)) > 0.99);
  });
} finally {
  await vite.close();
}
console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
