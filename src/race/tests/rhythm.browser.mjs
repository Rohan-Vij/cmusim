// The racer's pushes in the real app (stride rhythm and hand-offs: src/race/rhythm.ts, src/race/handoff.ts), headless:
//
//   node src/race/tests/rhythm.browser.mjs [--port 5173]
//
// Needs a Vite dev server on --port (it doesn't start one). Holds one render-lock slot (scripts/render-lock.mjs).
// Bot time trials on the stand-in buggy, stepped at 1/60 s on the virtual clock, with the pushes the racer's
// (botTimeTrial({ rhythm: 'play' }): the bot only steers):
// 1. a scripted perfect run (W on every beat; the beat in the Hill 1 -> 2 zone's green is the hand-off) beats a run
//    with no input up Hill 1; PERFECT HAND-OFF is called, the swap happens at that tap, the meter marks the hand-off
//    beat, the beat meter shows, the drawn pusher with the bar runs to the stride clock
// 2. no input: the hand-off is missed: MISSED HAND-OFF, the Hill 1 pusher keeps the bar up Hill 2 (tired) while
//    the Hill 2 pusher drops away, and the pushers still push the buggy over the crest to the free roll
// 3. off-beat taps through the zone: only strides, no hand-off: missed
// 4. 'auto' (?race-auto / setRhythm): the default effort and automatic hand-offs: the run is the same as the bot's
// Prints a JSON report; exit 1 when a check fails.
import { chromium } from 'playwright';
import { acquire, release } from '../../../scripts/render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5173');

const report = { ok: true, checks: {}, failures: [] };
const check = (name, ok, info) => {
  report.checks[name] = { ok: !!ok, ...(info && typeof info === 'object' ? info : { info }) };
  if (!ok) { report.ok = false; report.failures.push(name); }
};

let browser = null;
const owner = `race-rhythm:${process.pid}`;
await acquire(owner, { timeout: 7200 });
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript(() => { try { localStorage.setItem('cmusim:name', 'Scotty'); localStorage.removeItem('cmusim:race:best'); } catch { /* */ } });
  await page.goto(`http://localhost:${port}/?quality=low&weather=clear&time=15:30&date=2026-10-17`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 1500000 });
  await page.evaluate(() => window.cmusim.ready(3));
  await page.evaluate(() => window.cmusim.race.controller.crew.load());

  const runs = await page.evaluate(() => {
    const rc = window.cmusim.race.controller;
    const zones = rc.handoffs.zones;
    const z1 = zones[0];
    // runs end just into the free roll; Hill 2 is from the zone's end to the release (course.json sections)
    const sec = (id) => window.cmusim.race.course.data.sections.find((x) => x.id === id);
    const release = sec('hill2').to, until = Math.ceil(sec('freeroll').from) + 8;
    /** a scripted run: `tap` = W on each beat; `offbeat`: in a zone, tap half a beat late instead */
    const run = ({ tap, offbeat = false, until }) => {
      let lastK = 0, seen = 0, half = -1, before = null;
      const out = { titles: [], beatShown: 0, promptApproach: 0, promptIn: 0, swap: null, paced: 0, pacedOk: 0, carry: [], pushOnHill2: [], hoBeat: 0 };
      const res = rc.botTimeTrial({
        rhythm: 'play', until,
        onStep: (c) => {
          const log = c.hud.calloutLog;
          while (seen < log.length) out.titles.push(log[seen++].title);
          if (!document.getElementById('race-beat').hidden) out.beatShown++;
          const sh = c.hud.push.handoffShown;
          if (sh === 1) out.promptApproach++;
          if (sh === 2) out.promptIn++;
          // the meter marks the hand-off beat
          if (c.beatView.handoffStep != null) out.hoBeat++;
          // W on the beat just landed (a frame late at most: well inside 'perfect'), or half a beat late in a zone
          const k = Math.floor(c.stride.step);
          const inZone = !!c.handoffs.inZone(c.s) || (c.s >= z1.a - 2 && c.s <= z1.b);
          if (!before && c.s >= z1.a - 1) before = c.crew.debug.find((p) => p.mode === 'push')?.hill ?? null;
          const was = c.handoffs.results[0];
          if (tap && k !== lastK && k % 3 === 0) { if (offbeat && inZone) half = k + 1.5; else c.strideTap(); } // the beats: every third footfall
          if (half > 0 && c.stride.step >= half) { half = -1; c.strideTap(); }
          lastK = k;
          // the swap: the frame the first zone's result appears
          if (was == null && c.handoffs.results[0] != null && c.handoffs.results[0] !== 'missed' && !out.swap) {
            c.update(0); // (the crew follows on the next update: no time passes)
            const after = c.crew.debug.find((p) => p.mode === 'push' || p.mode === 'attach');
            out.swap = { s: Math.round(c.s * 10) / 10, u: Math.round(((c.s - z1.a) / z1.length) * 100) / 100, before, after: after?.hill ?? null, mode: after?.mode ?? null };
          }
          // the pusher with the bar runs to the stride clock
          const bar = c.crew.debug.find((p) => p.mode === 'push');
          if (bar && c.phase === 'racing') { out.paced++; if (bar.stride != null && Math.abs(bar.stride - c.stride.clipPhase) < 1e-6) out.pacedOk++; }
          // up Hill 2: who pushes, and the push
          if (c.s > z1.b + 2 && c.s < release - 6) {
            out.carry.push(bar?.hill ?? null);
            out.pushOnHill2.push(c.handoffs.mul(c.clock() / 1000));
          }
        },
      });
      const split = (id) => res.localSplits.find((x) => x.id === id)?.ms;
      return {
        hill1: Math.round(split('hill2') - split('start')) / 1000, s: res.s, handoffs: res.handoffs, rhythm: res.rhythm,
        titles: out.titles, beatShown: out.beatShown, promptApproach: out.promptApproach, promptIn: out.promptIn, swap: out.swap,
        paced: out.paced, pacedOk: out.pacedOk, hoBeat: out.hoBeat,
        carry: [...new Set(out.carry)], pushOnHill2: [...new Set(out.pushOnHill2)], freeroll: res.phases.some((p) => p.id === 'freeroll'),
      };
    };
    const perfect = run({ tap: true, until });
    const none = run({ tap: false, until });
    const offbeat = run({ tap: true, offbeat: true, until: Math.ceil(z1.b) + 17 });
    // 'auto': the bot's run, as before
    rc.setRhythm('auto');
    const auto = rc.botTimeTrial({ until });
    rc.setRhythm('play');
    const split = (r, id) => r.localSplits.find((x) => x.id === id)?.ms;
    return { perfect, none, offbeat, auto: { hill1: Math.round(split(auto, 'hill2') - split(auto, 'start')) / 1000, handoffs: auto.handoffs, effort: auto.rhythm.effort } };
  });
  const { perfect, none, offbeat, auto } = runs;
  check('perfect run: every footfall perfect, the hand-off perfect', perfect.rhythm.perfects > 20 && perfect.rhythm.misses === 0 && perfect.rhythm.offs === 0 && perfect.handoffs[0].grade === 'perfect',
    { rhythm: perfect.rhythm, handoffs: perfect.handoffs });
  check('perfect run beats no input up Hill 1', perfect.hill1 > 0 && perfect.hill1 < none.hill1 - 0.5, { perfect: perfect.hill1, none: none.hill1, auto: auto.hill1 });
  check('perfect run: PERFECT HAND-OFF called', perfect.titles.includes('PERFECT HAND-OFF') && !perfect.titles.includes('MISSED HAND-OFF'), { titles: perfect.titles });
  check('perfect run: the swap happens at the green beat's tap', perfect.swap && perfect.swap.before === 'hill1' && perfect.swap.after === 'hill2' && perfect.swap.u >= 0.1 && perfect.swap.u <= 0.9, { swap: perfect.swap });
  check('perfect run: the meter marks the hand-off beat', perfect.hoBeat > 20, { hoBeat: perfect.hoBeat });
  check('perfect run: the beat meter and the hand-off prompt show', perfect.beatShown > 300 && perfect.promptApproach > 60 && perfect.promptIn > 5,
    { beatShown: perfect.beatShown, promptApproach: perfect.promptApproach, promptIn: perfect.promptIn });
  check('the pusher with the bar runs to the stride clock', perfect.paced > 300 && perfect.pacedOk === perfect.paced, { paced: perfect.paced, ok: perfect.pacedOk });
  check('no input: the hand-off is missed and called', none.handoffs[0].grade === 'missed' && none.titles.includes('MISSED HAND-OFF'), { handoffs: none.handoffs, titles: none.titles });
  check('no input: the Hill 1 pusher carries on up Hill 2, tired, to the free roll', JSON.stringify(none.carry) === '["hill1"]' && none.pushOnHill2.every((m) => m > 0 && m < 1) && none.freeroll,
    { carry: none.carry, mul: none.pushOnHill2, freeroll: none.freeroll, s: none.s });
  check('no input: the push falls to the floor', none.rhythm.effort < 0.65 && none.rhythm.misses > 20, { rhythm: none.rhythm });
  check('off-beat taps through the zone: only strides, the hand-off missed', offbeat.handoffs[0].grade === 'missed' && offbeat.titles.includes('MISSED HAND-OFF'), { handoffs: offbeat.handoffs, titles: offbeat.titles });
  check('auto: default effort, no hand-off grades, between the two', auto.effort === 1 && auto.handoffs.every((h) => h.grade === null) && auto.hill1 > perfect.hill1 && auto.hill1 < none.hill1, auto);
  check('no page errors', errors.length === 0, { errors: errors.slice(0, 5) });
} catch (e) {
  report.ok = false;
  report.failures.push(`exception: ${e.message}`);
} finally {
  await browser?.close().catch(() => {});
  release(owner);
}
console.log(JSON.stringify(report, null, 1));
process.exit(report.ok ? 0 : 1);
