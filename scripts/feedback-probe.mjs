// End-to-end check of the feedback tool (src/feedback/) against a running dev server:
// pins a lamp post, a hero facade and a tree with the real key flow (G, type, Enter), then reads the JSONL the
// dev server wrote and checks each line's identity. Holds a render-lock slot like probe.mjs.
//
//   node scripts/feedback-probe.mjs [--port 5173] [--cleanup] [--timeout 900]
//   --cleanup   append `delete` lines for the probe's tags afterwards (they then drop out of the folded list)
//
// Exit code 0 when all three tags are on disk with the expected identities. The app installs the tool itself
// once src/main.ts calls installFeedback(api); before that wiring exists the probe installs it.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';
import { foldLines, readLines } from './vite-feedback.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const port = opt('port', process.env.PORT ?? '5173');
const cleanup = args.includes('--cleanup');
const owner = process.env.RENDER_LOCK_OWNER || `feedback-probe:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);
const log = (...a) => console.log('[feedback-probe]', ...a);

/** In-page helpers: aim the camera at a local-frame point from a compass bearing and identify. */
const PAGE_HELPERS = `
window.__fb = {
  async aim(target, heading, dist, eyeAbove) {
    const c = window.cmusim, t = c.terrain;
    const h = heading * Math.PI / 180;
    const x = target[0] - Math.sin(h) * dist, y = target[1] - Math.cos(h) * dist;
    const eye = Math.max(t.heightAt(x, y) + 1.2, eyeAbove != null ? eyeAbove : target[2]);
    const pitch = Math.atan2(target[2] - eye, dist) * 180 / Math.PI;
    c.teleport(x, y, heading, true, eye - 1.65);
    c.look(pitch);
    c.player.update(0);
    c.camera.updateMatrixWorld();
    await c.ready(2);
    if (globalThis.cmusimHeroes) { globalThis.cmusimHeroes.update(c.camera); await globalThis.cmusimHeroes.whenIdle(); await c.ready(2); }
    c.look(pitch);
    const r = await c.feedback.identify();
    return { pose: { x, y, heading, pitch, eye }, identity: r.identity, distance: r.distance };
  },
};`;

await acquire(owner);
let browser, code = 0;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(`http://localhost:${port}/?quality=low&weather=clear&time=12:00&date=2026-06-15&nohud`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: Number(opt('timeout', '900')) * 1000 });
  await page.evaluate(() => window.cmusim.ready(3));
  const installed = await page.evaluate(async () => {
    if (window.cmusim.feedback) return 'app';
    const m = await import('/src/feedback/index.ts');
    m.installFeedback(window.cmusim);
    return 'probe';
  });
  log(`tool installed by ${installed}`);
  await page.evaluate(PAGE_HELPERS);
  const file = await page.evaluate(async () => { const r = await fetch('/__cmusim/feedback'); return (await r.json()).file; });
  log(`server file: ${file}`);

  // ---- targets, chosen from the world data
  const targets = await page.evaluate(async () => {
    const c = window.cmusim, d = await c.feedback.world(), t = c.terrain;
    const sx = c.start?.x ?? -6, sy = c.start?.y ?? -59;
    const near = (o) => Math.hypot(o.x - sx, o.y - sy);
    const lamps = d.landscape.objects.filter((o) => ['light_post_tall', 'lamp', 'lamp_double'].includes(o.type)).sort((a, b) => near(a) - near(b)).slice(0, 6)
      .map((o) => ({ id: o.id, type: o.type, p: [o.x, o.y, t.heightAt(o.x, o.y) + 2.0] }));
    const heroes = [];
    for (const b of d.buildings.filter((b) => b.model)) {
      const root = c.scene.getObjectByName(`model:${b.id}`);
      if (!root) continue;
      root.updateMatrixWorld(true);
      const box = root.localBox.clone().applyMatrix4(root.matrixWorld);
      heroes.push({ id: b.id, name: b.name, min: [box.min.x, -box.max.z, box.min.y], max: [box.max.x, -box.min.z, box.max.y] });
    }
    heroes.sort((a, b) => Math.hypot((a.min[0] + a.max[0]) / 2 - sx, (a.min[1] + a.max[1]) / 2 - sy) - Math.hypot((b.min[0] + b.max[0]) / 2 - sx, (b.min[1] + b.max[1]) / 2 - sy));
    const trees = d.trees.filter((tr) => tr.h > 9 && tr.r > 2).sort((a, b) => near(a) - near(b)).slice(0, 8)
      .map((tr) => ({ id: tr.id, r: tr.r, h: tr.h, p: [tr.x, tr.y, t.heightAt(tr.x, tr.y) + tr.h * 0.55] }));
    return { lamps, heroes, trees };
  });
  log(`candidates: ${targets.lamps.length} lamps, ${targets.heroes.length} heroes, ${targets.trees.length} trees`);

  const HEADINGS = [0, 90, 180, 270, 45, 135, 225, 315];
  async function find(kind, cands, attempts) {
    for (const cand of cands) {
      for (const a of attempts(cand)) {
        const r = await page.evaluate(([p, h, d, e]) => window.__fb.aim(p, h, d, e), a.args);
        if (a.ok(r.identity)) return { cand, aim: r };
      }
    }
    throw new Error(`no clear view of any ${kind}`);
  }

  const lamp = await find('lamp post', targets.lamps, (L) => HEADINGS.map((h) => ({
    args: [L.p, h, 3.5, null], ok: (id) => id.kind === 'landscape' && id.group === 'object' && id.specId === L.id,
  })));
  log(`lamp: ${lamp.cand.id} from heading ${lamp.aim.pose.heading}`);

  const hero = await find('hero facade', targets.heroes, (H) => {
    const cx = (H.min[0] + H.max[0]) / 2, cy = (H.min[1] + H.max[1]) / 2, z = H.min[2] + 5;
    // aim at the middle of each side of the footprint box, from 18 m out
    const faces = [[cx, H.min[1], 0], [H.max[0], cy, 270], [cx, H.max[1], 180], [H.min[0], cy, 90]];
    const out = [];
    for (const [fx, fy, h] of faces) for (const off of [0, -8, 8]) {
      const hr = h * Math.PI / 180, px = fx + Math.cos(hr) * off, py = fy - Math.sin(hr) * off;
      out.push({ args: [[px, py, z], h, 18, null], ok: (id) => id.kind === 'hero' && id.osm === H.id && id.lod === 0 && !!id.node });
    }
    return out;
  });
  log(`hero: ${hero.cand.id} ${hero.cand.name} → ${hero.aim.identity.node} / ${hero.aim.identity.nodeMaterial}`);

  const tree = await find('tree', targets.trees, (T) => HEADINGS.slice(0, 4).map((h) => ({
    args: [T.p, h, T.r + 5, null], ok: (id) => id.kind === 'tree' && id.treeId === T.id,
  })));
  log(`tree: ${tree.cand.id} (${tree.aim.identity.species})`);

  // ---- the real key flow for each: G, type, Enter
  const made = [];
  const plan = [
    { what: 'lamp', hit: lamp, comment: `[probe] lamp post ${lamp.cand.id}: head looks too dim at night` },
    { what: 'hero', hit: hero, comment: `[probe] facade of ${hero.cand.name || hero.cand.id}: window rhythm off near the entrance` },
    { what: 'tree', hit: tree, comment: `[probe] tree ${tree.cand.id}: crown too round for the species` },
  ];
  for (const p of plan) {
    const before = await page.evaluate(() => window.cmusim.feedback.tags.length);
    // re-aim exactly as found
    const a = p.hit.aim.pose;
    await page.evaluate(async (pose) => {
      const c = window.cmusim;
      c.teleport(pose.x, pose.y, pose.heading, true, pose.eye - 1.65);
      c.look(pose.pitch);
      c.player.update(0);
      await c.ready(2);
      if (globalThis.cmusimHeroes) { globalThis.cmusimHeroes.update(c.camera); await globalThis.cmusimHeroes.whenIdle(); await c.ready(1); }
      c.look(pose.pitch);
    }, a);
    await page.keyboard.press('KeyG');
    await page.waitForSelector('.fb-box:not([hidden]) textarea', { timeout: 120000 });
    await page.waitForFunction(() => document.activeElement?.tagName === 'TEXTAREA', null, { timeout: 10000 });
    await page.keyboard.type(p.comment);
    await page.keyboard.press('Enter');
    await page.waitForFunction((n) => window.cmusim.feedback.tags.length > n && window.cmusim.feedback.tags.at(-1).synced === true, before, { timeout: 120000 });
    const tag = await page.evaluate(() => window.cmusim.feedback.tags.at(-1));
    made.push({ ...p, tag });
    log(`${p.what}: saved ${tag.id} · ${tag.pick.label}`);
  }

  // ---- idle: after saving, nothing of the tool is drawn or updated per frame
  const idle = await page.evaluate(() => {
    const c = window.cmusim, g = c.scene.getObjectByName('feedback');
    let drawn = 0;
    g?.traverseVisible((o) => { if (o.isMesh || o.isLine) drawn++; });
    return { group: !!g, drawn, worldAutoUpdate: g ? g.matrixWorldAutoUpdate : false, children: g?.children.length ?? 0, boxOpen: c.feedback.box.open, listOpen: c.feedback.list.open };
  });

  // ---- what is on disk
  const onDisk = foldLines(readLines(file));
  const checks = [];
  const expect = (name, ok, detail) => { checks.push({ name, ok: !!ok, detail }); };
  for (const m of made) {
    const t = onDisk.find((x) => x.id === m.tag.id);
    expect(`${m.what}: line on disk`, t, m.tag.id);
    if (!t) continue;
    expect(`${m.what}: comment`, t.comment === m.comment, t.comment);
    if (m.what === 'lamp') expect('lamp: identity', t.pick.kind === 'landscape' && t.pick.group === 'object' && t.pick.specId === m.hit.cand.id && t.pick.match === 'exact' && t.pick.area === m.hit.cand.id.split(':')[0],
      `${t.pick.kind}/${t.pick.group} ${t.pick.specId} (${t.pick.type}, ${t.pick.match}, area ${t.pick.area})`);
    if (m.what === 'hero') expect('hero: identity', t.pick.kind === 'hero' && t.pick.osm === m.hit.cand.id && t.pick.lod === 0 && t.pick.node && t.pick.glb,
      `${t.pick.osm} ${t.pick.slug} node ${t.pick.node} material ${t.pick.nodeMaterial} glb ${t.pick.glb}`);
    if (m.what === 'tree') expect('tree: identity', t.pick.kind === 'tree' && t.pick.treeId === m.hit.cand.id && t.pick.match === 'exact' && t.pick.species,
      `${t.pick.treeId} ${t.pick.species} (${t.pick.match})`);
    const thumb = t.thumbnail && path.join(path.dirname(file), t.thumbnail);
    expect(`${m.what}: thumbnail file`, thumb && fs.existsSync(thumb) && fs.statSync(thumb).size > 1000, thumb ? `${t.thumbnail} ${fs.existsSync(thumb) ? fs.statSync(thumb).size : 0} B` : 'none');
    const u = new URL(t.url);
    expect(`${m.what}: reproduce url`, ['x', 'y', 'heading', 'pitch', 'alt', 'time', 'weather'].every((k) => u.searchParams.has(k)), t.url);
    expect(`${m.what}: positions + camera + quality`, t.position?.local?.length === 3 && t.position?.three?.length === 3 && t.camera?.local && t.quality, `${t.position?.local} q=${t.quality}`);
  }
  expect('idle: nothing drawn, no per-frame matrix work', idle.drawn === 0 && !idle.worldAutoUpdate && !idle.boxOpen && !idle.listOpen, JSON.stringify(idle));
  for (const c of checks) log(`${c.ok ? 'PASS' : 'FAIL'}  ${c.name}  ${c.detail ?? ''}`);
  if (checks.some((c) => !c.ok)) code = 1;
  if (errors.length) log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));

  if (cleanup) {
    for (const m of made) await page.evaluate((id) => window.cmusim.feedback.store.remove(id), m.tag.id);
    log(`cleanup: appended delete lines for ${made.length} probe tags`);
  }
  console.log(JSON.stringify({ file, ok: code === 0, tags: made.map((m) => ({ id: m.tag.id, pick: m.tag.pick, url: m.tag.url })) }, null, 1));
} catch (e) {
  log(`failed: ${e.stack ?? e.message}`);
  code = 1;
} finally {
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
process.exit(code);
