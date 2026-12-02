import * as THREE from 'three';
import type { Collider } from '../../../physics/colliders';
import { SwingFx } from '../fx';
import { colliderContext } from '../harness';
import { SWING } from '../tuning';
import { along, fmt, Sim, standOn, yawOf } from './scenarios';
import type { World } from './worlds';

/**
 * In-app swing checks against the real colliders (hero collision proxies, procedural buildings, landscape,
 * bridges) and staged third-person screenshots, before the Phase D1 controller exists. Loaded by
 * test/shots.mjs through the dev server: `await import('/src/movement/swing/test/inapp.ts')`.
 */
interface App {
  player: { collider: (Collider & { ready?: Promise<void> }) | null; update: (dt: number) => void };
  terrain: { heightAt(x: number, y: number): number };
  camera: THREE.PerspectiveCamera;
  scene: THREE.Scene;
}

export function appWorld(app: App): World {
  const ctx = colliderContext({ collider: app.player.collider, heightAt: (x, z) => app.terrain.heightAt(x, -z), camera: app.camera, scene: app.scene });
  return { name: 'app', ctx, inside: () => false, ground: (x, y) => app.terrain.heightAt(x, y), solidDistance: () => Infinity };
}

export interface RunSummary { ok: boolean; quadTouch: number[] | null; webs: number; attaches: number; clips: string[]; end: number[]; landed: boolean; maxSpeed: number; minAir: number; t: number; path: number[][]; events: string[] }

const SCENARIOS: Record<string, { x: number; y: number; hd: number; speed: number; up: number; alt: number; seconds: number }> = {
  // running jump off Tepper's east roofline, ENE across the Tepper Quad toward the Morewood E-Tower
  tepper: { x: 47, y: 28, hd: 75, speed: 7, up: 4, alt: 0, seconds: 10 },
  // 12 m up at the east end of the Mall, swinging west between Doherty/Wean and Baker/Porter
  mall: { x: 132, y: -332, hd: 272, speed: 10, up: 0, alt: 12, seconds: 10 },
};

let quadTouch: number[] | null = null;

function simulate(app: App, name: string, until = Infinity, fx?: SwingFx): Sim {
  quadTouch = null;
  const sc = SCENARIOS[name];
  const world = appWorld(app);
  const sim = new Sim(world, { fx });
  const start = standOn(world, sc.x, sc.y);
  start.y += sc.alt;
  sim.place(start, along(sc.hd, sc.speed, sc.up), yawOf(sc.hd));
  sim.run(Math.min(sc.seconds, until), (s) => {
    if (s.landedAt) return true;
    s.input.fire = true;
    s.input.forward = name === 'tepper' ? 1 : 0;
    s.input.yaw = yawOf(sc.hd);
    const x = s.pos.x, y = -s.pos.z;
    if (name === 'tepper' && !quadTouch && s.ctx.state.grounded && x > 56 && x < 150 && y > -40 && y < 75) quadTouch = [x, y].map(Math.round);
  });
  return sim;
}

/** Runs a scenario against the app's colliders and reports clipping, webs and the path (local x, north, elev). */
export async function run(app: App, name = 'tepper'): Promise<RunSummary> {
  await app.player.collider?.ready;
  const sim = simulate(app, name);
  const end = sim.landedAt ?? sim.pos;
  return {
    ok: sim.clips.length === 0 && sim.count('attach') > 0 && !quadTouch && (name !== 'tepper' || end.x > 140),
    quadTouch,
    webs: sim.count('web'), attaches: sim.count('attach'), clips: sim.clips.slice(0, 5),
    end: [end.x, -end.z, end.y].map((v) => Math.round(v * 10) / 10), landed: Boolean(sim.landedAt),
    maxSpeed: Math.round(sim.maxSpeed * 10) / 10, minAir: Math.round(sim.minAir * 10) / 10, t: Math.round(sim.t * 100) / 100,
    path: sim.path.filter((_, i) => i % 15 === 0).map((p) => [p.x, -p.z, p.y].map((v) => Math.round(v))),
    events: sim.events.map((e) => `${e.t.toFixed(2)} ${e.type} ${fmt(e.at)}`),
  };
}

let staged: { fx: SwingFx; figure: THREE.Group } | null = null;

/** A stand-in for the D1 avatar: hoodie-red torso, jeans, head, the web arm raised along the rope. */
function figure(): THREE.Group {
  const g = new THREE.Group();
  g.name = 'swing-standin';
  const red = new THREE.MeshStandardMaterial({ color: 0xc41230, roughness: 0.8 });
  const blue = new THREE.MeshStandardMaterial({ color: 0x2b4a7a, roughness: 0.9 });
  const skin = new THREE.MeshStandardMaterial({ color: 0xd9a37e, roughness: 0.7 });
  const add = (geo: THREE.BufferGeometry, mat: THREE.Material, y: number, x = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, 0); m.castShadow = true; g.add(m); return m; };
  add(new THREE.CapsuleGeometry(0.2, 0.45, 4, 8), red, 1.2);
  add(new THREE.CapsuleGeometry(0.08, 0.7, 4, 6), blue, 0.45, -0.1);
  add(new THREE.CapsuleGeometry(0.08, 0.7, 4, 6), blue, 0.5, 0.12).rotation.z = 0.35;
  add(new THREE.SphereGeometry(0.13, 12, 8), skin, 1.68);
  add(new THREE.CapsuleGeometry(0.06, 0.55, 4, 6), red, 1.72, 0.16);
  g.userData.dynamic = true;
  return g;
}

/**
 * Re-runs a scenario to time `t`, freezes the player's own controller, puts a stand-in figure and the web there
 * and places the camera third-person behind and above, with the swing's FOV / lead hints applied.
 */
export async function stage(app: App, name = 'tepper', t = 3, opts: { side?: number; back?: number; up?: number; puff?: boolean } = {}) {
  await app.player.collider?.ready;
  app.player.update = () => {};
  if (!staged) {
    const fx = new SwingFx();
    app.scene.add(fx.group);
    const fig = figure();
    app.scene.add(fig);
    staged = { fx, figure: fig };
  }
  const { fx, figure: fig } = staged;
  const sim = simulate(app, name, t, fx);
  const m = sim.mode, p = sim.pos, v = sim.vel;
  const hand = p.clone(); hand.y += SWING.hand;
  // figure: hang from the hand along the rope while swinging, upright otherwise
  fig.position.copy(p);
  const up = m.attached || m.phase === 'zip' ? m.anchor.clone().sub(hand).normalize() : new THREE.Vector3(0, 1, 0);
  const Y = new THREE.Vector3(0, 1, 0);
  fig.quaternion.setFromUnitVectors(Y, up).multiply(new THREE.Quaternion().setFromAxisAngle(Y, Math.atan2(-v.x, -v.z)));
  // camera: behind the travel direction, pulled back with speed
  const dir = new THREE.Vector3(v.x, 0, v.z);
  if (dir.lengthSq() < 0.01) dir.set(-Math.sin(sim.input.yaw), 0, -Math.cos(sim.input.yaw));
  dir.normalize();
  const side = new THREE.Vector3(-dir.z, 0, dir.x);
  const h = m.hints;
  const back = (opts.back ?? 6) * h.distanceScale;
  const cam = app.camera;
  cam.position.copy(p).addScaledVector(dir, -back).addScaledVector(side, opts.side ?? 1.5);
  cam.position.y += opts.up ?? 2.6;
  cam.fov = 70 + h.fovOffset;
  cam.updateProjectionMatrix();
  cam.lookAt(p.clone().add(new THREE.Vector3(0, 1.3, 0)).add(h.lead));
  cam.updateMatrixWorld();
  if (opts.puff && (m.attached || m.phase === 'zip')) { fx.puff(m.anchor); fx.update(hand, m.anchor, 1, 0, cam, 0.07); }
  else if (m.attached || m.phase === 'zip') fx.update(hand, m.anchor, 1, 0.1, cam, 0);
  else if (m.phase === 'firing') fx.update(hand, m.anchor, 0.6, 0.6, cam, 0);
  else fx.update(hand, null, 0, 0, cam, 0);
  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'swing-test' } }));
  return { phase: m.phase, pos: [p.x, -p.z, p.y].map((x) => Math.round(x * 10) / 10), speed: Math.round(v.length() * 10) / 10, fov: Math.round(cam.fov), anchor: m.attached ? [m.anchor.x, -m.anchor.z, m.anchor.y].map(Math.round) : null };
}
