// Race guidance in the real app (callouts, chevrons, next gate, warnings, the course on the maps), headless:
//
//   node src/race/tests/guidance.browser.mjs [--port 5173] [--server-port 8797] [--no-mp]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot (scripts/render-lock.mjs).
// 1. solo: a bot time trial (the stand-in buggy) stepped deterministically at 1/60 s through the race controller:
//    every phase callout fires exactly once, in order, within a step of its boundary; FINISH once at the end; no
//    warning on a clean run; the chevrons sit on the road (ground class or a street carriageway) and on the
//    terrain, 6-120 m ahead and fading; the next gate is lit; the minimap draws the course while racing and the
//    full map keeps only the faint line afterwards.
// 2. warnings in a real buggy: pointed back down Hill 4 it reads WRONG WAY (and the pushers don't push it), 12 m
//    off the road OFF COURSE.
// 3. multiplayer (unless --no-mp; starts server/index.ts on --server-port, memory only, and stops it): two clients
//    race; each gets START after the GO, HILL 2 at the hand-off, and DNF when it leaves.
// Prints a JSON report; exit 1 when a check fails.
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5173');
const serverPort = opt('server-port', '8797');
const mp = !args.includes('--no-mp');

const report = { ok: true, checks: {}, failures: [] };
const check = (name, ok, info) => {
  report.checks[name] = { ok: !!ok, ...(info && typeof info === 'object' ? info : { info }) };
  if (!ok) { report.ok = false; report.failures.push(name); }
};

async function openPage(browser, name, server = null) {
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript((n) => { try { localStorage.setItem('cmusim:name', n); localStorage.removeItem('cmusim:race:best'); } catch { /* */ } }, name);
  // race-auto: the pushers push at the default effort with automatic hand-offs (the stride rhythm and hand-off keys
  // are src/race/tests/rhythm.browser.mjs's)
  const q = `quality=low&weather=clear&time=15:30&date=2026-10-17&race-auto${server ? `&server=ws://localhost:${server}` : ''}`;
  await page.goto(`http://localhost:${port}/?${q}`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 1500000 });
  await page.evaluate(() => window.cmusim.ready(3));
  await page.evaluate(() => {
    document.getElementById('overlay').hidden = true;
    const c = window.cmusim;
    c.__step = (n, fn) => {
      for (let i = 0; i < n; i++) {
        c.player.update(1 / 60);
        c.avatar?.update(1 / 60, !c.player.modeOwnsCamera);
        c.net?.update(1 / 60);
        c.play.update(1 / 60);
        if (fn && fn(i) === false) return i;
      }
      return n;
    };
  });
  return { page, errors };
}

/** in the page: wait (real time, stepping the app) until fn() is truthy */
const waitFor = (page, fn, ms = 20000) => page.evaluate(async ([src, ms]) => {
  const f = new Function(`return (${src})()`);
  const t0 = performance.now();
  while (performance.now() - t0 < ms) {
    window.cmusim.__step(1);
    const v = f();
    if (v) return v;
    await new Promise((r) => setTimeout(r, 30));
  }
  return null;
}, [fn.toString(), ms]);

let browser = null, server = null;
const owner = `race-guidance:${process.pid}`;
await acquire(owner, { timeout: 7200 });
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const A = await openPage(browser, 'Scotty');
  const a = A.page;

  // ---------------------------------------------------------------- 1. the deterministic solo time trial
  // the minimap bakes its static layer in idle slices after load: wait for it
  await waitFor(a, () => window.cmusim.minimap?.ready, 60000);
  const solo = await a.evaluate(() => {
    const c = window.cmusim, rc = c.race.controller, course = c.race.course, guide = c.race.guide, mm = c.minimap;
    const ground = c.terrain.ground;
    const classAt = (x, y) => {
      const { x0, y0, w, d } = ground.b;
      const i = Math.floor(((x - x0) / w) * ground.res), j = Math.floor(((y - y0) / d) * ground.res);
      if (i < 0 || j < 0 || i >= ground.res || j >= ground.res) return null;
      return ground.slots[ground.ids[(j * ground.res + i) * 4]]?.cls ?? null;
    };
    const roads = c.buggies.opts?.streets?.roads ?? [];
    const inRoad = (x, y) => roads.some((r) => {
      const half = r.width / 2;
      for (let i = 0; i + 1 < r.path.length; i++) {
        const [ax, ay] = r.path[i], [bx, by] = r.path[i + 1];
        const sx = bx - ax, sy = by - ay, l2 = sx * sx + sy * sy;
        if (l2 < 1e-6) continue;
        const t = Math.max(0, Math.min(1, ((x - ax) * sx + (y - ay) * sy) / l2));
        if (Math.hypot(ax + sx * t - x, ay + sy * t - y) <= half) return true;
      }
      return false;
    });
    const PAVED = new Set(['road', 'parking', 'paved_area', 'asphalt', 'concrete', 'plaza', 'crosswalk']);
    const phases = rc.tracker.phases;
    let seen = 0;
    const fired = [], warnings = new Set(), cls = {};
    const turnIn = phases.find((p) => p.id === 'chute').at;
    const chute = (s) => s >= turnIn && s <= course.data.chute.apex + 20;
    const onCorner = [];
    let chevChecks = 0, offRoad = [], maxDz = 0, maxAhead = 0, minAhead = Infinity, fadeOk = true, gateLit = 0, mini = [], shownAt = {};
    const res = rc.botTimeTrial({
      dt: 1 / 60,
      onStep: (ctl, step) => {
        const log = ctl.hud.calloutLog;
        while (seen < log.length) { const e = log[seen++]; fired.push({ title: e.title, sub: e.sub, step, s: Math.round(ctl.s * 10) / 10 }); }
        const shown = ctl.hud.calloutShown;
        if (shown) { const k = shown; (shownAt[k] ??= { first: step, last: step }).last = step; }
        if (ctl.warning) warnings.add(ctl.warning);
        if (step % 20 === 0 && ctl.phase === 'racing') {
          const ch = guide.chevrons;
          for (const v of ch) {
            chevChecks++;
            const ahead = v.s - ctl.s;
            maxAhead = Math.max(maxAhead, ahead); minAhead = Math.min(minAhead, ahead);
            maxDz = Math.max(maxDz, Math.abs(v.z - c.terrain.heightAt(v.x, v.y)));
            // the chevron's centre and both arm tips
            const p = course.sample(v.s), nx = -p.ty, ny = p.tx;
            for (const k of [-1, 0, 1]) {
              const x = v.x + nx * k, y = v.y + ny * k;
              const g = classAt(x, y);
              cls[g] = (cls[g] ?? 0) + 1;
              // (the Chute's 18 m fillet cuts the corner of the Schenley Dr / Frew St junction: the race line, kerb-free)
              if (!PAVED.has(g) && !inRoad(x, y)) (chute(v.s) ? onCorner : offRoad).push({ s: v.s, k, cls: g });
            }
          }
          for (let i = 1; i < ch.length; i++) if (ch[i].s - ctl.s > 70 && ch[i].fade > ch[i - 1].fade + 1e-6) fadeOk = false;
          const gm = guide.group.getObjectByName('race-guide:gate');
          if (gm?.count === 3) gateLit++;
        }
        if (step % 600 === 0 && ctl.phase === 'racing') {
          mm.forceDraw = true;
          mm.update();
          mini.push({ step, course: mm.drawn.course });
        }
      },
    });
    // after the run: the course leaves the minimap, the full map keeps a faint line
    rc.update(1 / 60);
    mm.update();
    mm.openFull?.();
    return {
      status: res.status, time: res.time, finishMs: res.finishMs, steps: res.steps, phaseLog: res.phases,
      fired, shownAt, warnings: [...warnings],
      finishAt: window.cmusim.race.course.finish, rolledTo: res.rolledTo,
      phaseAt: phases.map((p) => ({ id: p.id, title: p.title, at: Math.round(p.at * 10) / 10 })),
      chevrons: { checks: chevChecks, offRoad: offRoad.slice(0, 10), nOff: offRoad.length, cls,
        chuteCorner: { n: onCorner.length, s: [...new Set(onCorner.map((o) => o.s))].sort((a, b) => a - b), cls: [...new Set(onCorner.map((o) => o.cls))] }, maxDz: Math.round(maxDz * 1000) / 1000,
        minAhead: Math.round(minAhead * 10) / 10, maxAhead: Math.round(maxAhead * 10) / 10, fadeOk },
      gateLit, mini,
      after: { guideVisible: guide.visible, calloutShown: rc.hud.calloutShown, mapCourse: mm.drawn.course, phase: rc.phase },
    };
  });
  await a.evaluate(() => window.cmusim.minimap.closeFull?.());
  const titles = solo.fired.map((f) => f.title);
  const want = solo.phaseAt.map((p) => p.title).concat('FINISH');
  check('solo: the trial finishes', solo.status === 'finished', { time: solo.time, steps: solo.steps });
  check('solo: each callout exactly once, in race order', JSON.stringify(titles) === JSON.stringify(want), { titles, want });
  // each phase is called within a step's travel past boundary + hysteresis (1 m); START at the go, FINISH at the line
  const misplaced = [];
  for (const f of solo.fired) {
    const p = solo.phaseAt.find((q) => q.title === f.title);
    if (!p) continue;
    if (p.id === 'hill1') { if (Math.abs(f.s - p.at) > 12) misplaced.push(f); continue; }
    if (!(f.s >= p.at + 1 && f.s <= p.at + 1 + 0.6)) misplaced.push({ ...f, boundary: p.at });
  }
  const fin = solo.fired.find((f) => f.title === 'FINISH');
  check('solo: each callout at its trigger point', misplaced.length === 0 && fin && fin.s >= solo.finishAt - 0.5, { misplaced, finish: fin, fired: solo.fired });
  const durations = Object.fromEntries(Object.entries(solo.shownAt).map(([k, v]) => [k, Math.round(((v.last - v.first + 1) / 60) * 100) / 100]));
  check('solo: each callout stays up about 1.5-2 s (FINISH longer)', Object.entries(durations).every(([k, d]) => k === 'FINISH' || k === 'START' || (d >= 1.5 && d <= 2.0)), { durations });
  check('solo: no warning on a clean run', solo.warnings.length === 0, { warnings: solo.warnings });
  check('solo: chevrons on the road and on the ground, 6-120 m ahead, fading with distance',
    solo.chevrons.checks > 1000 && solo.chevrons.nOff === 0 && solo.chevrons.maxDz < 0.01 && solo.chevrons.minAhead >= 5.9 && solo.chevrons.maxAhead <= 120 && solo.chevrons.maxAhead > 115 && solo.chevrons.fadeOk,
    solo.chevrons);
  check('solo: the next checkpoint is lit while racing', solo.gateLit > 50, { gateLit: solo.gateLit });
  check('solo: the minimap draws the course while racing', solo.mini.length > 3 && solo.mini.every((m) => m.course > 3), { mini: solo.mini });
  check('solo: after the run the guide, the callout and the minimap course are gone', !solo.after.guideVisible && !solo.after.calloutShown && solo.after.mapCourse === 0 && solo.after.phase === 'idle', solo.after);

  // ---------------------------------------------------------------- 2. warnings, in a real buggy
  await a.evaluate(() => window.cmusim.race.controller.solo());
  const racing = await waitFor(a, () => window.cmusim.race.controller.phase === 'racing', 20000);
  const warn = await a.evaluate(() => {
    const c = window.cmusim, rc = c.race.controller;
    const out = {};
    rc.debugPlace(1150, { reverse: true });
    // count the pushes the controller hands the buggy
    let pushed = 0;
    const b = rc.buggy, push = b.push;
    b.push = (n) => { if (n > 0) pushed++; push(n); };
    c.__step(90);
    b.push = push;
    out.reverse = { warning: rc.warning, text: rc.hud.warning, pushed };
    rc.debugPlace(1150);
    c.__step(60);
    out.cleared = rc.warning;
    rc.debugPlace(600, { lat: 12 });
    c.__step(60);
    out.off = { warning: rc.warning, text: rc.hud.warning };
    rc.leave();
    c.__step(2);
    out.afterLeave = { phase: rc.phase, callout: rc.hud.calloutShown, warning: rc.hud.warning };
    return out;
  });
  check('warnings: WRONG WAY pointed back down the course, and no push that way', racing && warn.reverse.warning === 'wrong-way' && /WRONG WAY/.test(warn.reverse.text) && warn.reverse.pushed === 0, warn.reverse);
  check('warnings: it clears once pointed the right way', warn.cleared === null, { cleared: warn.cleared });
  check('warnings: OFF COURSE 12 m off the road, with the side of the line', warn.off.warning === 'off-course' && /OFF COURSE.*right/.test(warn.off.text), warn.off);
  check('warnings: leaving mid-race calls DNF and clears the warning', warn.afterLeave.phase === 'idle' && warn.afterLeave.callout === 'DNF' && warn.afterLeave.warning === null, warn.afterLeave);

  // ---------------------------------------------------------------- 3. multiplayer
  if (mp) {
    server = spawn(process.execPath, ['index.ts', '--port', serverPort, '--data', 'none', '--quiet'], { cwd: path.join(ROOT, 'server') });
    await new Promise((res, rej) => {
      const t = setTimeout(() => rej(new Error('server did not start')), 30000);
      server.stdout.on('data', (d) => { if (String(d).includes('listening')) { clearTimeout(t); res(); } });
      server.on('exit', (code) => rej(new Error(`server exited ${code}`)));
    });
    const [P, Q] = await Promise.all([openPage(browser, 'Scotty', serverPort), openPage(browser, 'Tartan Walker', serverPort)]);
    const p = P.page, q = Q.page;
    for (const pg of [p, q]) await waitFor(pg, () => window.cmusim.race.controller.online && window.cmusim.race.controller.state, 20000);
    await p.evaluate(() => window.cmusim.race.controller.send({ t: 'create', name: 'Scotty' }));
    const rid = await waitFor(q, () => window.cmusim.race.controller.state?.races.find((r) => r.status === 'lobby' && !r.solo)?.id, 10000);
    await q.evaluate((id) => window.cmusim.race.controller.send({ t: 'join', race: id, name: 'Tartan Walker' }), rid);
    await waitFor(p, () => window.cmusim.race.controller.myRace()?.racers.length === 2, 10000);
    await p.evaluate((id) => window.cmusim.race.controller.send({ t: 'start', race: id }), rid);
    const started = await Promise.all([p, q].map((pg) => waitFor(pg, () => {
      const rc = window.cmusim.race.controller;
      return rc.phase === 'racing' && rc.hud.calloutLog.some((e) => e.title === 'START') ? { phase: rc.phase, callout: rc.hud.calloutShown, phaseBox: document.querySelector('#race-hud .rh-sect .rh-v')?.textContent } : null;
    }, 120000)));
    check('mp: both racers get START after the GO, and the phase in the HUD', started.every((s) => s && s.callout === 'START' && s.phaseBox === 'Hill 1'), { started });
    // the Hill 1 -> Hill 2 hand-off, legitimately: once past the start gate and slower than the anti-cheat's top
    // speed, put each buggy just short of the Hill 2 gate and let the pushers take it over
    // (held there until the server's minimum time from the start line to Hill 2 has passed: 111 m at 28 m/s)
    await Promise.all([p, q].map((pg) => waitFor(pg, () => window.cmusim.race.controller.next >= 1, 60000)));
    const hand = await Promise.all([p, q].map((pg) => pg.evaluate(async () => {
      const c = window.cmusim, rc = c.race.controller;
      rc.debugPlace(139);
      rc.buggy.hold(true);
      const t0 = performance.now();
      while (performance.now() - t0 < 6000) await new Promise((r) => setTimeout(r, 100));
      rc.buggy.hold(false);
      const n0 = rc.hud.calloutLog.length;
      c.__step(360, () => !rc.hud.calloutLog.slice(n0).length);
      c.__step(30);
      // the server's answer to the Hill 2 crossing
      const mine = () => rc.myRace()?.racers.find((x) => x.id === rc.me);
      for (let i = 0; i < 100 && mine()?.splits[1] == null && mine()?.status === 'racing'; i++) await new Promise((r) => setTimeout(r, 50));
      const titles = rc.hud.calloutLog.slice(n0).map((e) => e.title);
      return { titles, phase: rc.tracker.current?.id, s: Math.round(rc.s * 10) / 10, status: mine()?.status, reason: mine()?.reason ?? null, split: mine()?.splits[1] ?? null, guide: c.race.guide.visible };
    })));
    check('mp: HILL 2 once at the hand-off, on both clients, still racing', hand.every((f) => JSON.stringify(f.titles) === '["HILL 2"]' && f.phase === 'hill2' && f.status === 'racing' && f.guide), { hand });
    const dnf = await Promise.all([p, q].map((pg) => pg.evaluate(() => {
      const c = window.cmusim, rc = c.race.controller;
      rc.leave();
      c.__step(2);
      return { phase: rc.phase, callout: rc.hud.calloutShown, log: rc.hud.calloutLog.slice(-3).map((e) => `${e.title}: ${e.sub}`) };
    })));
    check('mp: leaving calls DNF', dnf.every((d) => d.phase === 'idle' && d.callout === 'DNF'), { dnf });
    const errs = [...P.errors, ...Q.errors];
    check('mp: no page errors', errs.length === 0, { errors: errs.slice(0, 5) });
  }
  check('no page errors', A.errors.length === 0, { errors: A.errors.slice(0, 5) });
} catch (e) {
  report.ok = false;
  report.failures.push(`exception: ${e.message}`);
} finally {
  await browser?.close().catch(() => {});
  server?.kill();
  release(owner);
}
console.log(JSON.stringify(report, null, 1));
process.exit(report.ok ? 0 : 1);
