// The people simulation and its renderer together in steady flight, on a stand-in for the GPU: whoever is in reach of
// the camera is drawn, nobody is missing for a while.
//   node --test src/npc/people/tests/flight.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';
import { ENV, realCampus, run } from './world.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const vite = await createServer({ root, logLevel: 'error', configFile: false, cacheDir: path.join(os.tmpdir(), 'cmusim-flight-test-vite'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] } });
after(() => vite.close());
const THREE = await import('three');
const file = fs.readFileSync(path.join(root, 'public/models/characters/npc_people.bin'));
globalThis.fetch = async () => new Response(file);
globalThis.window ??= globalThis;
window.addEventListener ??= () => {};
window.dispatchEvent ??= () => true;
const { PeopleRenderer } = await vite.ssrLoadModule('/src/npc/people/render.ts');
const gpu = () => ({
  extensions: { has: () => true, get: () => null }, capabilities: { getMaxAnisotropy: () => 1, isWebGL2: true }, domElement: { width: 1920, height: 1080 },
  autoClear: true, info: { autoReset: true }, shadowMap: { autoUpdate: true, needsUpdate: false }, renders: 0,
  getRenderTarget: () => null, setRenderTarget() {}, compileAsync: async () => {}, initTexture() {}, render() { this.renders++; },
});

for (const [v, up] of [[60, 70], [60, 25], [135, 70]]) test(`${v} m/s at ${up} m: nobody in reach is missing`, async () => {
  const world = realCampus(), camera = new THREE.PerspectiveCamera(62, 16 / 9, 0.1, 5000), [cx, cy] = world.center, renderer = gpu();
  const at = (t) => { const a = (v * t) / 220; return [cx + 220 * Math.cos(a), cy + 220 * Math.sin(a), up]; };
  let R = null, worst = 0, missed = 0, drawn = 0, frames = 0, cpu = [];
  const since = new Map();
  const dt = 1 / 60;
  // the simulation makes its state when it starts: the renderer joins after its first frame
  const sim = run(world, { seconds: dt * 2, dt, env: ENV({ hour: 12 }), cam: at }).sim;
  R = await PeopleRenderer.create({ state: sim.state, camera, renderer });
  sim.env = ENV({ hour: 12 });
  for (let k = 2; k < 40 / dt; k++) {
    const [x, y, z] = at(k * dt), s = sim.state;
    camera.position.set(x, z, -y); camera.updateMatrixWorld();
    sim.update(dt, x, y, z);
    const a = performance.now(); R.update(dt); cpu.push(performance.now() - a);
    if (k < 60) continue; // (the first second: everybody arrives at once)
    frames++;
    for (let i = 0; i < s.count; i++) {
      const d = Math.hypot(s.x[i] - x, s.y[i] - z, s.z[i] + y), r = R.byUid.get(s.uid[i]), w = r === undefined ? null : R.rows[r];
      if (d > 195 || (w && w.level < 4)) { since.delete(s.uid[i]); if (d <= 195) drawn++; continue; }
      missed++;
      const n = (since.get(s.uid[i]) ?? 0) + 1;
      since.set(s.uid[i], n);
      if (n > worst) worst = n;
    }
  }
  cpu.sort((a, b) => a - b);
  console.log(`  ${v} m/s at ${up} m: ${(drawn / frames).toFixed(0)} drawn, ${missed} person-frames missing, longest ${worst} frames; renderer ${cpu[cpu.length >> 1].toFixed(3)} ms without the GPU driver`);
  assert.ok(drawn / frames > 50, 'there are people to see');
  assert.ok(worst <= 6, `somebody was missing for ${worst} frames`);
  R.dispose?.();
});
