// A person stays who they are: walk up to people from 200 m to 2 m and back, through a change of the weather, and compare
// clothes, hair, height, colours, things carried, what they do and how they move, frame by frame, at every level of detail.
//   node --test src/npc/people/tests/identity.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';
import { ENV, realCampus, run } from './world.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const vite = await createServer({ root, logLevel: 'error', configFile: false, cacheDir: path.join(os.tmpdir(), 'cmusim-identity-test-vite'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] } });
after(() => vite.close());
const THREE = await import('three');
const file = fs.readFileSync(path.join(root, 'public/models/characters/npc_people.bin'));
globalThis.fetch = async () => new Response(file);
globalThis.window ??= globalThis;
window.addEventListener ??= () => {};
window.dispatchEvent ??= () => true;
const { PeopleRenderer } = await vite.ssrLoadModule('/src/npc/people/render.ts');
const { person, SLOT, turned } = await vite.ssrLoadModule('/src/npc/people/look.ts');
const { KIND, kindOf, seedOf } = await vite.ssrLoadModule('/src/npc/people/seed.ts');
const { ACTIVITIES } = await vite.ssrLoadModule('/src/npc/types.ts');
const gpu = () => ({
  extensions: { has: () => true, get: () => null }, capabilities: { getMaxAnisotropy: () => 1, isWebGL2: true }, domElement: { width: 1920, height: 1080 },
  autoClear: true, info: { autoReset: true }, shadowMap: { autoUpdate: true, needsUpdate: false },
  getRenderTarget: () => null, setRenderTarget() {}, compileAsync: async () => {}, initTexture() {}, render() {},
});

const THINGS = new Set(['backpack', 'tote', 'cup', 'phone', 'umbrella', 'pack']);
/** a person's description, worked out once for each Person the renderer holds */
const memo = new WeakMap();
const colours = (who) => { if (!who) return ''; let c = memo.get(who); if (c === undefined) memo.set(who, (c = [...who.look].filter((_, k) => k >> 2 !== SLOT.prop).join())); return c; };
const WAVE = ACTIVITIES.indexOf('wave');
const worn = (list) => list.filter((x) => !THINGS.has(x)).join(' ');
const CLIMATES = [{ temp: -5, rain: false, snow: true, sunny: false }, { temp: 1, rain: false, snow: false, sunny: true }, { temp: 10, rain: true, snow: false, sunny: false }, { temp: 28, rain: false, snow: false, sunny: true }];

test('whatever somebody does: the same body, clothes and colours, near and far', () => {
  for (let n = 1; n < 400; n++) {
    const seed = Math.imul(n, 0x9e3779b1) >>> 0;
    for (const c of CLIMATES) {
      const a = person(seed, 0, c);
      for (let k = 1; k < ACTIVITIES.length; k++) {
        const b = person(seed, k, c), what = `${seed} ${ACTIVITIES[k]}`;
        assert.equal(worn(b.parts), worn(a.parts), what);
        assert.equal(worn(b.far), worn(a.far), what);
        assert.equal(b.wheelchair, a.wheelchair, what);
        for (let i = 0; i < a.look.length; i++) if (i >> 2 !== SLOT.prop) assert.equal(b.look[i], a.look[i], `${what}: number ${i}`);
      }
      // the far figure's sleeves and shins are the shade of the near one's top and trousers (or skin)
      const at = (s) => [...a.look.subarray(s * 4, s * 4 + 3)].join();
      assert.ok([at(SLOT.top), at(SLOT.skin)].includes(at(SLOT.sleeve)) && [at(SLOT.bottom), at(SLOT.skin)].includes(at(SLOT.shin)));
    }
  }
});

test('the seed says who runs, for life', () => {
  for (let i = 0; i < 2000; i++) for (const k of Object.values(KIND)) assert.equal(kindOf(seedOf((Math.random() * 2 ** 32) >>> 0, k)), k);
  assert.ok(!turned({ temp: 5.9, rain: false, snow: false }, { temp: 6.1, rain: false, snow: false }) && turned({ temp: 5, rain: false }, { temp: 5, rain: true }));
});

test('walking up to people and back: nobody turns into somebody else', async () => {
  const world = realCampus(), camera = new THREE.PerspectiveCamera(62, 16 / 9, 0.1, 5000), [cx, cy] = world.center, dt = 1 / 30;
  let climate = { temp: 15, rain: false, snow: false, sunny: true };
  const activities = ['walk', 'jog', 'stand', 'talk', 'phone', 'sit', 'eat', 'wave', 'umbrella'];
  let eye = [cx - 200, cy, 0];
  const sim = run(world, { seconds: 2 * dt, dt, activities, env: ENV({ hour: 12 }), cam: () => [...eye.slice(0, 2), world.ground?.(eye[0], eye[1]) ?? 0] }).sim;
  const s = sim.state, R = await PeopleRenderer.create({ state: s, camera, renderer: gpu(), climate: () => climate });
  for (let k = 0; k < 40; k++) R.update(dt);
  R.group.parent = new THREE.Group(); // it is in the scene now
  const known = new Map(), fail = [], rings = { near: [0, 0, 0], mid: [0, 0, 0] };
  let compared = 0, met = 0, swaps = 0, target = -1, back = false, z = 0, heading = 0, until = 0;
  const index = (uid) => { for (let i = 0; i < s.count; i++) if (s.uid[i] === uid) return i; return -1; };
  const frames = 240 / dt;
  for (let f = 0; f < frames; f++) {
    const time = f * dt;
    // the weather: a degree now and then, clouds, and rain from the middle on
    climate = { temp: 15 + 1.4 * Math.sin(time / 9), rain: time > 120, snow: false, sunny: Math.floor(time / 20) % 2 === 0 };
    // up to somebody at 8 m/s, a moment 2 m from them, 200 m away again, the next one
    let i = target < 0 ? -1 : index(target);
    if (i < 0 || (back && time > until)) {
      let best = 1e9; i = -1;
      for (let j = 0; j < s.count; j++) { const d = Math.abs(Math.hypot(s.x[j] - eye[0], -s.z[j] - eye[1]) - 150); if (d < best && s.uid[j] !== target) { best = d; i = j; } }
      target = i < 0 ? -1 : s.uid[i]; back = false; until = 0;
    }
    if (i >= 0) {
      const dx = s.x[i] - eye[0], dy = -s.z[i] - eye[1], d = Math.hypot(dx, dy);
      if (!back) heading = Math.atan2(dx, dy);
      const v = back ? -14 : d > 2.2 ? Math.min(9, 1 + d) : 0;
      if (!back && d <= 2.4) { if (!until) { until = time + 2; met++; } else if (time > until) { back = true; until = time + 12; } }
      eye[0] += Math.sin(heading) * v * dt; eye[1] += Math.cos(heading) * v * dt;
    }
    z = (world.ground?.(eye[0], eye[1]) ?? 0) + 1.7;
    camera.position.set(eye[0], z, -eye[1]); camera.lookAt(eye[0] + Math.sin(heading), z, -eye[1] - Math.cos(heading)); camera.updateMatrixWorld();
    sim.env = ENV({ hour: 12 });
    sim.update(dt, eye[0], eye[1], z);
    R.update(dt);
    const front = camera.getWorldDirection(new THREE.Vector3());
    for (let j = 0; j < s.count; j++) {
      const uid = s.uid[j], r = R.byUid.get(uid);
      if (r === undefined) continue;
      const w = R.rows[r], d = Math.hypot(s.x[j] - eye[0], -s.z[j] - eye[1]);
      const seen = w.level < 4 && ((s.x[j] - camera.position.x) * front.x + (s.z[j] - camera.position.z) * front.z > 0 || d < 20);
      const now = { look: s.look[j], act: s.activity[j], worn: worn(w.parts), far: worn(w.far), things: [w.parts, w.far].flat().filter((x) => THINGS.has(x)).join(' '), scale: w.who?.scale, colours: colours(w.who), base: w.base?.name, swap: w.swap, level: w.level, seen };
      const was = known.get(uid);
      known.set(uid, now);
      if (!was) continue;
      if (now.look !== was.look) fail.push(`${uid}: another seed`);
      if (now.scale !== was.scale && was.scale !== undefined) fail.push(`${uid}: another height`);
      if (seen && was.seen) {
        compared++;
        if (now.worn !== was.worn || now.far !== was.far || now.colours !== was.colours) fail.push(`${time.toFixed(1)} s, ${d.toFixed(0)} m, ${ACTIVITIES[was.act]} -> ${ACTIVITIES[now.act]}: ${was.worn} -> ${now.worn}${now.colours !== was.colours ? ' (colours)' : ''}`);
        if (now.swap && !was.swap) swaps++;
        if (now.things !== was.things && !now.swap && !was.swap && now.level < 2) fail.push(`${time.toFixed(1)} s, ${d.toFixed(0)} m: "${was.things}" -> "${now.things}" at once`);
        if (w.level < 4 && w.at[w.level] < 0) fail.push(`${uid}: not drawn`);
        const ring = d < 25 ? rings.near : d > 60 && d < 115 ? rings.mid : null;
        if (ring) { ring[0] += dt; if (now.act !== was.act && now.act !== WAVE && was.act !== WAVE) ring[1]++; if (now.base !== was.base && now.act === was.act) ring[2]++; }
      }
    }
    for (const uid of known.keys()) if (f % 60 === 0 && index(uid) < 0) known.delete(uid);
  }
  const rate = (g) => `${(60 * g[1] / g[0]).toFixed(2)} new activities and ${(60 * g[2] / g[0]).toFixed(2)} new clips a person and minute (${(g[0] / 60).toFixed(0)} person-minutes)`;
  console.log(`  went up to ${met} people; ${compared} comparisons, ${swaps} things put away or taken out in view, ${fail.length} wrong`);
  console.log(`  within 25 m: ${rate(rings.near)}; at 60 to 115 m: ${rate(rings.mid)}`);
  assert.deepEqual(fail.slice(0, 8), []);
  assert.ok(met >= 6 && compared > 1e5, `${met} met, ${compared}`);
  assert.ok(rings.near[1] / rings.near[0] < 2 * rings.mid[1] / rings.mid[0] + 0.5 / 60, 'people take up other things when one comes close');
});
