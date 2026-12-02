// End-to-end check of the Phase D2 play layer in the real app (src/app/play.ts): web swing, buggies, the Fence and
// race mode on the walking controller, the avatar and multiplayer. Headless (SwiftShader): logic and counts only,
// stepped deterministically (player.update + social.update + play.update at 1/60 s), never fps.
//
//   node scripts/play-check.mjs --port 5199 [--out <dir>] [--server-port 8798] [--no-mp]
//
// Needs a Vite dev server on --port (it doesn't start one). With multiplayer (default) it starts the server
// (node server/index.ts, memory only) on --server-port and stops it at the end. Holds one render-lock slot.
// Prints a JSON report; exit 1 when a check fails. With --out it writes screenshots: play-swing.png,
// play-buggy-schenley.png, play-fence.png, play-race-start.png (and play-mp-*.png from the second client).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', '5199');
const out = opt('out', null);
const serverPort = opt('server-port', '8798');
const mp = !args.includes('--no-mp');
if (out) fs.mkdirSync(out, { recursive: true });

const owner = `play-check:${process.pid}`;
const report = { ok: true, checks: {}, failures: [] };
const check = (name, ok, info) => {
  report.checks[name] = { ok: !!ok, ...(info && typeof info === 'object' ? info : { info }) };
  if (!ok) { report.ok = false; report.failures.push(name); }
};

let server = null, lateServer = null;
async function startServer(onPort = serverPort) {
  const srv = spawn(process.execPath, ['index.ts', '--port', onPort, '--data', 'none', '--quiet'], { cwd: path.join(ROOT, 'server') });
  await new Promise((res, rej) => {
    const t = setTimeout(() => rej(new Error('server did not start')), 30000);
    srv.stdout.on('data', (d) => { if (String(d).includes('listening')) { clearTimeout(t); res(); } });
    srv.on('exit', (c) => rej(new Error(`server exited ${c}`)));
  });
  return srv;
}

async function openPage(browser, name, extra = '', onPort = serverPort) {
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript((n) => { try { localStorage.setItem('cmusim:name', n); localStorage.setItem('cmusim:view', 'third'); } catch { /* */ } }, name);
  // the program list at the moment the app publishes its api (right after the loader's warm-up, before the first
  // frame), so a program compiled in the first frames shows up by name in __newProgs
  await page.addInitScript(() => {
    let api;
    Object.defineProperty(window, 'cmusim', {
      configurable: true,
      get: () => api,
      set: (v) => { api = v; try { window.__progs0 = v.renderer.info.programs.map((p) => `${p.name || ''}#${p.cacheKey}`); } catch { /* */ } },
    });
  });
  // the target machine's preset, and fixed light for comparable screenshots: a clear October afternoon
  const q = `view=third&quality=low&weather=clear&time=15:30&date=2026-10-17${mp ? `&server=ws://localhost:${onPort}` : ''}${extra}`;
  await page.goto(`http://localhost:${port}/?${q}`, { waitUntil: 'load', timeout: 300000 });
  const logs = [];
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 200)); });
  try {
    await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 1500000 });
  } catch (e) {
    const boot = await page.evaluate(() => document.getElementById('boot')?.innerText.split(String.fromCharCode(10)).slice(-6).join(' / ')).catch(() => '?');
    const first = e.message.split(String.fromCharCode(10))[0];
    throw new Error(`${name}: app never became ready (${first}); last boot lines: ${boot}; console: ${logs.slice(-5).join(' | ')}`);
  }
  await page.evaluate(() => window.cmusim.ready(3));
  await page.evaluate(() => { document.getElementById('overlay').hidden = true; });
  // in-page helpers: step the app like the render loop does, deterministically
  await page.evaluate(() => {
    const c = window.cmusim;
    c.__step = (n, fn) => {
      for (let i = 0; i < n; i++) {
        c.player.update(1 / 60);
        c.__social?.(1 / 60);
        c.play.update(1 / 60);
        if (fn && fn(i) === false) return i;
      }
      return n;
    };
    // social.update isn't on the api: drive the avatar + rig + net the same way through its parts
    c.__social = (dt) => { c.avatar.update(dt, !c.player.modeOwnsCamera); c.net?.update(dt); };
    c.__ground = (x, y) => c.terrain.heightAt(x, y);
    // programs compiled since load, by material name and shader key (what compiled late, when it did)
    const key = (p) => `${p.name || ''}#${p.cacheKey}`;
    const base = new Set(window.__progs0 ?? c.renderer.info.programs.map(key));
    c.__newProgs = () => c.renderer.info.programs.map(key).filter((k) => !base.has(k)).map((k) => k.slice(0, 40) + '…' + k.slice(-90));
  });
  return { page, errors };
}

const shot = async (page, file) => {
  if (!out) return null;
  await page.evaluate(() => window.cmusim.ready(2));
  const p = path.join(out, file);
  await page.screenshot({ path: p });
  return p;
};

await acquire(owner);
let browser;
const shots = [];
try {
  if (mp) server = await startServer();
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const A = await openPage(browser, 'Scotty');
  const a = A.page;

  // ------------------------------------------------------------------ swing (the Mall, 12 m up, moving west)
  const swing = await a.evaluate(() => {
    const c = window.cmusim;
    const x = 132, y = -332;
    c.teleport(x, y, 272, false, c.__ground(x, y) + 12);
    c.player.state.velocity.set(-10, 0, 0);
    c.player.setInput({ fire: true, forward: 1 });
    const fov0 = c.camera.fov;
    let enteredAt = -1, attached = 0, maxFov = fov0, minClear = Infinity, swingClip = 0, frames = 0;
    const travel0 = c.player.feet.clone();
    c.__step(600, (i) => {
      frames = i;
      const m = c.player.modeId;
      if (m === 'swing' && enteredAt < 0) enteredAt = i;
      if (c.swing.mode.phase === 'swing') attached++;
      maxFov = Math.max(maxFov, c.camera.fov);
      const f = c.player.feet;
      minClear = Math.min(minClear, f.y - c.terrain.heightAt(f.x, -f.z));
      if (c.avatar.avatar.anim === 'swing') swingClip++;
    });
    const stats = { ...c.swing.mode.stats };
    const travelled = Math.round(c.player.feet.distanceTo(travel0));
    return { enteredAt, attached, swingClip, fov0, maxFov: Math.round(maxFov * 10) / 10, minClear: Math.round(minClear * 10) / 10, stats, travelled, mode: c.player.modeId, frames };
  });
  check('swing: the fire button enters the swing mode through the controller trigger', swing.enteredAt >= 0 && swing.enteredAt < 60, swing);
  check('swing: webs attach and chain', swing.stats.attaches >= 2, { attaches: swing.stats.attaches, webs: swing.stats.webs });
  check('swing: the avatar plays the swing clip', swing.swingClip > 30, { frames: swing.swingClip });
  check('swing: the camera takes the fov hint', swing.maxFov > swing.fov0 + 2, { fov0: swing.fov0, max: swing.maxFov });
  report.programsAfter = { swing: await a.evaluate(() => window.cmusim.__newProgs()) };
  check('swing: travels and never goes under the terrain', swing.travelled > 60 && swing.minClear > -0.05, { travelled: swing.travelled, minClear: swing.minClear });
  // a mid-swing screenshot: re-enter from the same start and stop at the first attached frame
  if (out) {
    await a.evaluate(() => {
      const c = window.cmusim;
      c.player.setInput(null); c.player.setMode(null);
      const x = 132, y = -332;
      c.teleport(x, y, 272, false, c.__ground(x, y) + 14);
      c.player.state.velocity.set(-10, 0, 0);
      c.player.setInput({ fire: true, forward: 1 });
      let n = 0;
      c.__step(400, () => !(c.swing.mode.phase === 'swing' && ++n > 25));
      c.player.setInput({ fire: true });
    });
    shots.push(await shot(a, 'play-swing.png'));
  }
  const landed = await a.evaluate(() => {
    const c = window.cmusim;
    c.player.setInput({ fire: false });
    const n = c.__step(900, () => c.player.modeId !== 'walk');
    c.player.setInput(null);
    return { frames: n, mode: c.player.modeId, grounded: c.player.state.grounded };
  });
  check('swing: letting go lands and hands back to walking', landed.mode === 'walk', landed);

  // swing camera: never behind a wall from the body (the lead is cast from the body's pivot), rarely inside a crown
  const swingCam = await a.evaluate(() => {
    const c = window.cmusim;
    const Ray = c.avatar.rig.ray.constructor, V3 = c.camera.position.constructor;
    const ray = new Ray(), body = new V3(), to = new V3();
    const runs = [
      { name: 'into Hunt', x: 150, y: -380, h: 180, up: 10, v: 15 },
      { name: 'Mall west', x: 132, y: -332, h: 272, up: 12, v: 12 },
      { name: 'Mall east', x: 60, y: -330, h: 92, up: 12, v: 12 },
      { name: 'the Cut north', x: 40, y: -230, h: 0, up: 12, v: 12 },
      { name: 'the Cut south', x: 40, y: -150, h: 180, up: 12, v: 12 },
    ];
    const out = [];
    for (const r of runs) {
      c.player.setInput(null); c.player.setMode(null);
      c.teleport(r.x, r.y, r.h, false, c.__ground(r.x, r.y) + r.up);
      const a = (r.h * Math.PI) / 180;
      c.player.state.velocity.set(Math.sin(a) * r.v, 0, -Math.cos(a) * r.v);
      c.player.setInput({ fire: true, forward: 1 });
      let frames = 0, behind = 0, crown = 0, swinging = 0;
      for (let i = 0; i < 360; i++) {
        c.__step(1);
        if (c.player.modeId !== 'swing') continue;
        swinging++;
        frames++;
        const f = c.player.feet;
        body.set(f.x, f.y + 1.58, f.z);
        to.copy(c.camera.position).sub(body);
        const d = to.length();
        if (d > 0.05) {
          ray.origin.copy(body); ray.direction.copy(to).divideScalar(d);
          const hit = c.player.collider?.raycastFirst(ray, 2, 0, d);
          if (hit && hit.distance < d - 0.05) behind++;
        }
        if (c.play.crowns.contains(c.camera.position) && !c.play.crowns.contains(body)) crown++;
      }
      out.push({ name: r.name, frames, swinging, behind, crown });
    }
    c.player.setInput(null); c.player.setMode(null);
    const tot = out.reduce((s, r) => ({ frames: s.frames + r.frames, behind: s.behind + r.behind, crown: s.crown + r.crown }), { frames: 0, behind: 0, crown: 0 });
    return { ...tot, runs: out };
  });
  // (the straight body-camera line can clip a corner the boom went round: allow a stray frame)
  check('swing camera: not behind a wall from the body', swingCam.frames > 200 && swingCam.behind <= swingCam.frames * 0.01, swingCam);
  check('swing camera: out of tree crowns (unless the player is in one)', swingCam.crown <= swingCam.frames * 0.01, swingCam);

  // ------------------------------------------------------------------ buggy on Schenley Drive (the freeroll)
  const buggy = await a.evaluate(() => {
    const c = window.cmusim;
    const course = c.race.course;
    const sec = course.data.sections.find((s) => /free/i.test(s.id)) ?? course.data.sections[1];
    const p = course.sample(sec.from + 40);
    const heading = (Math.atan2(p.tx, p.ty) * 180) / Math.PI;
    const z = c.terrain.heightAt(p.x, p.y);
    const h = c.buggies.spawnBuggy({ x: p.x, z: -p.y }, -heading * Math.PI / 180);
    // stand beside it and get in through the same path as E
    const side = { x: p.x + p.ty * 1.2, y: p.y - p.tx * 1.2 };
    c.teleport(side.x, side.y, heading);
    c.__step(3);
    const near = c.buggies.nearest();
    const entered = c.buggies.enterNearest();
    const inMode = c.player.modeId, owns = c.player.modeOwnsCamera;
    c.player.setInput({ forward: 1 });
    c.__step(90);
    c.player.setInput({});
    let maxV = 0;
    c.__step(240, () => { maxV = Math.max(maxV, Math.abs(h.body.v)); });
    const cam = c.camera.position, b = h.body.pos;
    const camDist = Math.hypot(cam.x - b.x, cam.z - b.z);
    const avatarHidden = !c.avatar.avatar.model.visible;
    const st = c.player.getState();
    return {
      at: [Math.round(p.x), Math.round(p.y)], ground: Math.round(z * 10) / 10, near: !!near, entered, inMode, owns,
      maxV: Math.round(maxV * 10) / 10, camDist: Math.round(camDist * 10) / 10, avatarHidden, stateMode: st.mode,
      statePosMatches: st.position.distanceTo(b) < 0.01,
    };
  });
  check('buggy: E path enters the drive mode, which owns the camera', buggy.entered && buggy.inMode === 'drive' && buggy.owns, buggy);
  check('buggy: rolls downhill on Schenley Drive', buggy.maxV > 3, { maxV: buggy.maxV });
  // the buggies' kerbs leave the race line open (the street data closes an island over the Chute apex)
  const kerbs = await a.evaluate(() => {
    const c = window.cmusim, course = c.race.course, curbs = c.buggies.world.curbs;
    const hits = [];
    for (let off = -1.5; off <= 1.5; off += 0.5) {
      let px = null, py = null;
      for (let s = course.start - 20; s <= course.finish + 5; s += 0.25) {
        const p = course.sample(s), x = p.x - p.ty * off, y = p.y + p.tx * off;
        if (px != null && curbs?.cross(px, -py, x, -y)?.up) hits.push(`${off}@${s.toFixed(0)}`);
        px = x; py = y;
      }
    }
    return { hasCurbs: !!curbs, hits: hits.slice(0, 10) };
  });
  check('buggy: no blocking kerb within 1.5 m of the race line', kerbs.hasCurbs && kerbs.hits.length === 0, kerbs);
  // tree trunks stop buggies too (t396 stands in the Forbes Ave roadway near (-2, -54))
  const trunk = await a.evaluate(() => {
    const c = window.cmusim, T = c.player.motor?.world.trunks;
    let tr = null;
    T?.near(-2, -54, 3, (x, y, r) => { if (!tr || Math.hypot(x + 2, y + 54) < Math.hypot(tr.x + 2, tr.y + 54)) tr = { x, y, r }; });
    if (!tr) return { trunk: null };
    const out = [];
    for (const dir of [1, -1]) {
      const h = c.buggies.spawnBuggy({ x: tr.x + 15 * dir, z: -tr.y }, (dir * Math.PI) / 2);
      if (!h) { out.push({ dir, spawned: false }); continue; }
      h.release();
      h.body.brakeHold = false;
      h.body.v = 10;
      let maxImpact = 0, minD = Infinity;
      for (let i = 0; i < 150; i++) {
        c.__step(1);
        maxImpact = Math.max(maxImpact, h.body.events.impact);
        minD = Math.min(minD, Math.hypot(h.body.pos.x - tr.x, h.body.pos.z + tr.y));
      }
      out.push({ dir, maxImpact: Math.round(maxImpact * 100) / 100, minD: Math.round(minD * 100) / 100, v: Math.round(h.body.v * 10) / 10 });
      h.remove();
    }
    return { trunk: tr, runs: out };
  });
  check('buggy: tree trunks stop a buggy (Forbes Ave tree from both sides)', trunk.trunk && trunk.runs.every((r) => r.maxImpact > 2 && r.minD > 0.6), trunk);
  check('buggy: chase camera stays with the buggy, avatar body hidden', buggy.camDist < 6 && buggy.avatarHidden, { camDist: buggy.camDist, avatarHidden: buggy.avatarHidden });
  check('buggy: PlayerState follows the buggy (mode drive)', buggy.stateMode === 'drive' && buggy.statePosMatches);
  report.programsAfter.buggy = await a.evaluate(() => window.cmusim.__newProgs());
  if (out) shots.push(await shot(a, 'play-buggy-schenley.png'));
  const exited = await a.evaluate(() => {
    const c = window.cmusim;
    c.player.setInput({ jump: true }); c.__step(120); c.player.setInput(null);
    c.buggies.exit();
    c.__step(5);
    const r = c.camera.rotation;
    return { mode: c.player.modeId, owns: c.player.modeOwnsCamera, roll: Math.abs(r.z), up: c.camera.up.y, avatarShown: c.avatar.avatar.model.visible };
  });
  check('buggy: getting out returns to walking with a level camera', exited.mode === 'walk' && !exited.owns && exited.roll < 1e-6 && exited.up === 1 && exited.avatarShown, exited);

  // ------------------------------------------------------------------ the Fence: spray it (offline or online)
  // aiming: every aim whose crosshair ray lands on the paint within reach gets the cursor (the Fence's own collision
  // body is not "in the way"), and in third person an ordinary look at the Fence (pitch 0 .. -0.4) reaches it too
  const aimSweep = await a.evaluate(() => {
    const c = window.cmusim;
    const f = c.fence, pl = f.placement;
    const [cx, cy] = pl.center;
    const b = (pl.bearing * Math.PI) / 180;
    const nx = Math.sin(b + Math.PI / 2), ny = Math.cos(b + Math.PI / 2);
    c.teleport(cx + nx * 1.6, cy + ny * 1.6, ((Math.atan2(-nx, -ny) * 180) / Math.PI + 360) % 360);
    c.__step(3);
    f.tool.setEquipped(true);
    const yaw0 = c.camera.rotation.y;
    const V3 = c.camera.position.constructor, rc = new f.tool.raycaster.constructor();
    const eye = c.player.eye(new V3());
    let onPaint = 0, rejected = 0, level = 0, levelHit = 0;
    const blocks = [];
    for (let p = 0; p >= -0.9; p -= 0.05) {
      for (let y = -0.4; y <= 0.4001; y += 0.1) {
        c.camera.rotation.set(p, yaw0 + y, 0, 'YXZ');
        c.__step(1);
        f.update(1 / 60);
        const o = c.camera.getWorldPosition(new V3()), d = c.camera.getWorldDirection(new V3());
        rc.set(o, d);
        const h = rc.intersectObject(f.mesh, false)[0];
        if (h && h.point.distanceTo(c.player.eye(eye)) <= 2.6) {
          onPaint++;
          if (!f.tool.hit) { rejected++; if (blocks.length < 3) blocks.push({ p: +p.toFixed(2), y: +y.toFixed(2) }); }
        }
        if (p > -0.41 && Math.abs(y) < 0.25) { level++; if (f.tool.hit) levelHit++; }
      }
    }
    f.tool.setEquipped(false);
    return { onPaint, rejected, blocks, level, levelHit };
  });
  check('fence: no aim at the paint within reach is refused (own collision body skipped)', aimSweep.onPaint > 20 && aimSweep.rejected === 0, aimSweep);
  check('fence: third person, a level look at the Fence reaches it', aimSweep.levelHit >= aimSweep.level * 0.6, aimSweep);
  const fence = await a.evaluate(async () => {
    const c = window.cmusim;
    const f = c.fence, pl = f.placement;
    const [cx, cy] = pl.center;
    const b = (pl.bearing * Math.PI) / 180;
    // stand 1.4 m off the south face, looking at it (the can reaches 2.6 m from the eye)
    const nx = Math.sin(b + Math.PI / 2), ny = Math.cos(b + Math.PI / 2);
    const sx = cx + nx * 1.4, sy = cy + ny * 1.4;
    const face = ((Math.atan2(-nx, -ny) * 180) / Math.PI + 360) % 360;
    c.teleport(sx, sy, face);
    c.__step(3);
    const applied0 = f.sync.stats.applied, pending0 = f.sync.pendingCount;
    f.tool.setEquipped(true);
    // the swing must not fire while the can is out
    c.player.setInput({ fire: true });
    c.__step(20);
    const swingBlocked = c.player.modeId === 'walk';
    c.player.setInput(null);
    const colours = [0xd62828, 0xf7b801, 0xffffff, 0x2a9d8f, 0x7b2cbf, 0xf77f00];
    f.tool.setSize(3);
    const yaw0 = c.camera.rotation.y;
    for (let k = 0; k < colours.length; k++) {
      f.tool.setColor(colours[k]);
      f.tool.setSpraying(true);
      for (let i = 0; i < 40; i++) {
        c.camera.rotation.set(-0.47 - k * 0.025, yaw0 + 0.35 - (i / 40) * 0.7, 0, 'YXZ'); // third person: the camera is behind and above
        c.__step(1);
        f.update(1 / 30);
      }
      f.tool.setSpraying(false);
      c.__step(8);
    }
    await new Promise((r) => setTimeout(r, 1500)); // server echo
    c.__step(4);
    const res = { swingBlocked, applied: f.sync.stats.applied - applied0, pending: f.sync.pendingCount, pending0, online: f.sync.online, stats: { ...f.sync.stats } };
    return res;
  });
  check('fence: the can blocks the swing button', fence.swingBlocked);
  check('fence: sprayed strokes are applied', fence.applied >= 4, fence);
  if (mp) check('fence: the painter stays online (strokes go to the server, none kept only locally)', fence.online && fence.stats.keptOffline === 0, fence);
  if (out) shots.push(await shot(a, 'play-fence.png'));
  await a.evaluate(() => { window.cmusim.fence.tool.setEquipped(false); });

  // ------------------------------------------------------------------ programs: nothing compiled after the loader
  const progs = await a.evaluate(() => ({ atReady: window.cmusim.programsAtReady, now: window.cmusim.renderer.info.programs.length, late: window.cmusim.__newProgs() }));
  check('programs: swing, buggy, fence compile nothing after load', progs.now === progs.atReady, progs);

  // ------------------------------------------------------------------ multiplayer: a second client sees it all
  let B = null;
  if (mp) {
    B = await openPage(browser, 'Tartan Walker');
    const b = B.page;
    await new Promise((r) => setTimeout(r, 2500));
    const seen = await b.evaluate(() => window.cmusim.players.list().map((p) => p.name));
    check('mp: the second client lists the first', seen.includes('Scotty'), { seen });
    // A swings (held: the render loop keeps it swinging) near where B stands
    await a.evaluate(() => {
      const c = window.cmusim;
      const x = 132, y = -332;
      c.teleport(x, y, 272, false, c.__ground(x, y) + 14);
      c.player.state.velocity.set(-10, 0, 0);
      c.player.setInput({ fire: true, forward: 1 });
      c.__step(400, () => c.swing.mode.phase !== 'swing');
      c.player.setInput({ fire: true });
      c.__social(0.2); // send now
    });
    await b.evaluate(() => { window.cmusim.teleport(150, -322, 272); });
    // A keeps swinging in its own loop (button held); B looks every half second for up to 8 s
    let rs = null;
    for (let t = 0; t < 16; t++) {
      await new Promise((r) => setTimeout(r, 500));
      await a.evaluate(() => { const c = window.cmusim; if (c.player.modeId !== 'swing') { c.__step(120, () => c.swing.mode.phase !== 'swing'); } c.__social(0.2); });
      rs = await b.evaluate(() => {
        const c = window.cmusim;
        c.__step(2);
        const p = c.players.list().find((q) => q.name === 'Scotty');
        const slot = p && c.net.view.slots.get(p.id);
        const webs = c.scene.getObjectByName('swing-fx:remote');
        let ropes = 0;
        webs?.traverse((o) => { if (o.name === 'swing-web' && o.geometry.drawRange.count > 0) ropes++; });
        return { mode: p?.state.mode, anim: p?.anim, clip: slot?.avatar.anim, ropes };
      });
      if (rs.mode === 'swing' && rs.ropes === 1 && rs.clip === 'swing') break;
    }
    check('mp: a remote swinger shows the swing clip and its web', rs.mode === 'swing' && rs.clip === 'swing' && rs.ropes === 1, rs);
    if (out) shots.push(await shot(b, 'play-mp-swing.png'));
    // A drives
    await a.evaluate(() => {
      const c = window.cmusim;
      c.player.setInput(null); c.player.setMode(null);
      c.teleport(150, -330, 272);
      c.__step(3);
      const h = c.buggies.spawnInFront('viper') ?? c.buggies.spawnBuggy({ x: 150, z: 336 }, Math.PI / 2, 'viper');
      c.buggies.enter(h);
      c.__step(3);
      c.__social(0.2);
    });
    let rd = null;
    for (let t = 0; t < 12; t++) {
      await new Promise((r) => setTimeout(r, 500));
      const am = await a.evaluate(() => { const c = window.cmusim; c.__social(0.2); return { mode: c.player.modeId, driving: c.buggies.driving?.variant ?? null }; });
      rd = await b.evaluate(() => {
        const c = window.cmusim;
        c.__step(2);
        const p = c.players.list().find((q) => q.name === 'Scotty');
        const slot = p && c.net.view.slots.get(p.id);
        return { mode: p?.state.mode, anim: p?.anim, remoteBuggies: c.buggies.remote.count, bodyShown: slot?.avatar.model.visible };
      });
      rd.a = am;
      if (rd.mode === 'drive' && rd.remoteBuggies === 1) break;
    }
    check('mp: a remote driver gets a buggy (its variant) and no standing body', rd.mode === 'drive' && rd.remoteBuggies === 1 && rd.bodyShown === false && rd.anim === 'drive-viper', rd);
    await a.evaluate(() => { window.cmusim.buggies.exit(); });
    // the Fence: B sees A's strokes (A painted above while online)
    const fb = await b.evaluate(() => ({ applied: window.cmusim.fence.sync.stats.applied, loads: window.cmusim.fence.sync.stats.loads, online: window.cmusim.fence.sync.online }));
    check('mp: the second client has the Fence paint', fb.online && fb.applied + fb.loads > 0, fb);
    // both clients hold the same confirmed atlas (the painter's strokes all reached the server). A late joiner loads
    // the server's CPU raster (PNG snapshot): equal within rounding, as in src/fence/test/browser.test.mjs
    const ha = await a.evaluate(() => {
      const px = window.cmusim.fence.atlas.read('confirmed');
      let s = '';
      for (let i = 0; i < px.length; i += 0x8000) s += String.fromCharCode(...px.subarray(i, i + 0x8000));
      return { b64: btoa(s), online: window.cmusim.fence.sync.online, stats: { ...window.cmusim.fence.sync.stats } };
    });
    const hb = await b.evaluate((ref) => {
      const px = window.cmusim.fence.atlas.read('confirmed');
      const other = Uint8Array.from(atob(ref), (ch) => ch.charCodeAt(0));
      let max = 0, n = 0;
      for (let i = 0; i < px.length; i++) { const d = Math.abs(px[i] - other[i]); if (d > max) max = d; if (d > 2) n++; }
      return { max, frac: n / px.length, same: other.length === px.length, online: window.cmusim.fence.sync.online, stats: { ...window.cmusim.fence.sync.stats } };
    }, ha.b64);
    check('mp: the painter and the second client hold the same Fence atlas (within rounding)', ha.online && ha.stats.keptOffline === 0 && hb.same && hb.max <= 2 && hb.frac < 0.005, { a: { online: ha.online, stats: ha.stats }, b: hb });
    // race: A creates, B joins, A starts: both go to the grid in real buggies
    await a.evaluate(() => { const c = window.cmusim.race.controller; c.send({ t: 'create', name: 'Scotty' }); });
    await new Promise((r) => setTimeout(r, 1500));
    const joined = await b.evaluate(() => {
      const c = window.cmusim.race.controller;
      const r = c.state?.races.find((x) => x.status === 'lobby' && !x.solo);
      if (r) c.send({ t: 'join', race: r.id, name: 'Tartan Walker' });
      return r?.id ?? null;
    });
    await new Promise((r) => setTimeout(r, 1500));
    await a.evaluate((id) => { window.cmusim.race.controller.send({ t: 'start', race: id }); }, joined);
    // a busy headless page can evaluate before its queued socket messages run: wait (up to 20 s) until each page
    // has seen the start itself, stepping it so the session reacts
    const seenStart = async (pg) => {
      for (let t = 0; t < 40; t++) {
        const s = await pg.evaluate(() => { const c = window.cmusim; c.__step(1); return c.race.controller.myRace()?.status ?? null; });
        if (s && s !== 'lobby') return t * 500;
        await new Promise((r) => setTimeout(r, 500));
      }
      return -1;
    };
    const startSeenMs = await Promise.all([a, b].map(seenStart));
    const grid = await Promise.all([a, b].map((pg) => pg.evaluate(() => {
      const c = window.cmusim;
      c.__step(2);
      const r = c.race.controller.myRace();
      const rc = c.race.controller;
      return { phase: rc.phase, racers: r?.racers.length, status: r?.status, mode: c.player.modeId, driving: !!c.buggies.driving, held: c.buggies.driving?.body.held,
        online: rc.online, skew: rc.skew, toGo: r?.goAt != null ? Math.round(r.goAt - rc.now()) : null,
        me: rc.me, race: r?.id, goAt: r?.goAt, now: Date.now(), races: rc.state?.races.map((x) => `${x.id}:${x.status}:${x.racers.map((y) => y.id + '/' + y.status).join(',')}`) };
    })));
    // each page answers on its own clock (a busy headless page can answer seconds later): held until its own GO
    check('race: two clients on the grid in real buggies, held for the countdown',
      grid.every((g) => g.racers === 2 && g.mode === 'drive' && (g.toGo > 0 ? g.phase === 'grid' && g.held : g.phase === 'racing' && !g.held)), { startSeenMs, a: grid[0], b: grid[1] });
    if (out) shots.push(await shot(a, 'play-race-start.png'));
    // go: wait out the countdown, then the pushers launch the buggy
    await new Promise((r) => setTimeout(r, 5500));
    const go = await a.evaluate(() => {
      const c = window.cmusim, rc = c.race.controller;
      let maxV = 0;
      c.__step(240, () => { maxV = Math.max(maxV, Math.abs(c.buggies.driving?.body.v ?? 0)); });
      return { phase: rc.phase, held: c.buggies.driving?.body.held, maxV: Math.round(maxV * 10) / 10, next: rc.next };
    });
    check('race: after the go the buggy is released and pushed off the line', go.phase === 'racing' && go.held === false && go.maxV > 2, go);
    // E mid-race doesn't drop the player out of the race buggy; the buggy HUD shows the race keys
    const eMid = await a.evaluate(() => {
      const c = window.cmusim;
      dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyE', key: 'e' }));
      dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyE', key: 'e' }));
      c.__step(30);
      const hud = document.getElementById('buggy-hud')?.textContent ?? '', toast = document.getElementById('buggy-toast')?.textContent ?? '';
      return { mode: c.player.modeId, phase: c.race.controller.phase, driving: !!c.buggies.driving, hud: hud.slice(-80), toast };
    });
    check('race: E mid-race keeps the player in the buggy and says how to leave', eMid.mode === 'drive' && eMid.driving && eMid.phase === 'racing' && /R/.test(eMid.toast) && !/E get out/.test(eMid.hud), eMid);
    await Promise.all([a, b].map((pg) => pg.evaluate(() => window.cmusim.race.controller.leave())));
    const left = await a.evaluate(() => ({ mode: window.cmusim.player.modeId, buggies: window.cmusim.buggies.buggies.length, lock: !!window.cmusim.buggies.exitLock }));
    check('race: leaving puts the player back on foot (and E gets out of buggies again)', left.mode === 'walk' && !left.lock, left);
    const progsB = await b.evaluate(() => ({ atReady: window.cmusim.programsAtReady, now: window.cmusim.renderer.info.programs.length, late: window.cmusim.__newProgs() }));
    check('programs: remote webs and remote buggies compile nothing after load', progsB.now === progsB.atReady, progsB);
    await B.page.close();

    // a client opened while its server is down: once the server comes up, races and the Fence go online
    const latePort = String(Number(serverPort) + 1);
    const C = await openPage(browser, 'Doherty', '', latePort);
    const c0 = await C.page.evaluate(() => ({ raceOnline: window.cmusim.race.controller.online, fence: window.cmusim.fence.sync.online }));
    lateServer = await startServer(latePort);
    let late = null;
    for (let t = 0; t < 100; t++) { // up to 50 s: the client's reconnect backoff grew while the page loaded (30 s cap)
      await new Promise((r) => setTimeout(r, 500));
      late = await C.page.evaluate(() => {
        const c = window.cmusim, rc = c.race.controller;
        c.__step(1);
        return { raceOnline: rc.online, hasState: !!rc.state, races: rc.state?.races.length ?? null, fence: c.fence.sync.online };
      });
      if (late.raceOnline && late.hasState && late.fence) break;
    }
    await C.page.evaluate(() => window.cmusim.race.controller.send({ t: 'create', name: 'Doherty' }));
    let lobby = null;
    for (let t = 0; t < 20 && !lobby?.listed; t++) {
      await new Promise((r) => setTimeout(r, 500));
      lobby = await C.page.evaluate(() => { const rc = window.cmusim.race.controller; window.cmusim.__step(1); return { listed: !!rc.myRace(), races: rc.state?.races.length ?? null }; });
    }
    check('race: a client opened before its server starts sees online races once it connects', !c0.raceOnline && late.raceOnline && late.hasState && lobby.listed, { before: c0, after: late, lobby });
    await C.page.evaluate(() => window.cmusim.race.controller.leave());
    report.lateErrors = C.errors;
  } else {
    // offline race: a solo time trial on the grid
    await a.evaluate(() => window.cmusim.race.controller.solo());
    await new Promise((r) => setTimeout(r, 1000));
    const g = await a.evaluate(() => { const c = window.cmusim; c.__step(2); return { phase: c.race.controller.phase, mode: c.player.modeId, held: c.buggies.driving?.body.held }; });
    check('race: solo trial puts the player on the grid in a held buggy', g.phase === 'grid' && g.mode === 'drive' && g.held, g);
    if (out) shots.push(await shot(a, 'play-race-start.png'));
    await a.evaluate(() => window.cmusim.race.controller.leave());
  }
  const errs = [...A.errors, ...(B?.errors ?? [])];
  check('no page errors', errs.length === 0, { errors: errs.slice(0, 5) });
} catch (e) {
  report.ok = false;
  report.failures.push(`exception: ${e.message}`);
} finally {
  await browser?.close().catch(() => {});
  server?.kill();
  lateServer?.kill();
  release(owner);
}
report.screenshots = shots.filter(Boolean);
console.log(JSON.stringify(report, null, 1));
process.exit(report.ok ? 0 : 1);
