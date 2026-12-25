import * as THREE from 'three';
import { ACTIVITIES, type Activity, type PeopleState } from '../types';
import type { Climate } from './look';
import { PeopleRenderer, type PeopleRendererOptions } from './render';

/**
 * Development only (nothing in the app imports it): a PeopleState filled by hand, to judge and time the crowd's
 * rendering without the simulation. The studio page is scripts/npc-people/studio.html; on a dev server the app's console
 * can do `const h = await import('/src/npc/people/harness.ts'); await h.crowd({ x, z })`.
 */
export function emptyState(capacity: number): PeopleState {
  const f = () => new Float32Array(capacity);
  return { count: 0, capacity, x: f(), y: f(), z: f(), heading: f(), speed: f(), since: f(), activity: new Uint8Array(capacity), look: new Uint32Array(capacity), uid: new Uint32Array(capacity) };
}

type Mutable = PeopleState & { count: number };
let uids = 1;
export function put(s: PeopleState, a: Activity, x: number, y: number, z: number, heading: number, look: number, speed = 0): number {
  const i = (s as Mutable).count++;
  s.x[i] = x; s.y[i] = y; s.z[i] = z; s.heading[i] = heading; s.speed[i] = speed; s.since[i] = 100;
  s.activity[i] = ACTIVITIES.indexOf(a); s.look[i] = look >>> 0; s.uid[i] = uids++;
  return i;
}
export function change(s: PeopleState, i: number, a: Activity, speed = 0) { s.activity[i] = ACTIVITIES.indexOf(a); s.speed[i] = speed; s.since[i] = 0; }

/** move everybody who has a speed (circling keeps them near), and the clocks */
export function step(s: PeopleState, dt: number, turn = 0) {
  for (let i = 0; i < s.count; i++) {
    s.since[i] += dt;
    if (s.speed[i] <= 0) continue;
    s.heading[i] += turn * dt;
    s.x[i] += Math.sin(s.heading[i]) * s.speed[i] * dt;
    s.z[i] -= Math.cos(s.heading[i]) * s.speed[i] * dt;
  }
}

/** a deterministic stream of numbers */
export function stream(seed: number) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** The budget's crowd: `n` people around a point, `close` of them within 15 m, doing a campus mix. */
export function scatter(s: PeopleState, n: number, close: number, cx: number, cz: number, ground: (x: number, z: number) => number, seed = 7) {
  const r = stream(seed);
  for (let k = 0; k < n; k++) {
    const d = k < close ? 4 + 11 * Math.sqrt(r()) : 16 + 190 * r() ** 1.3, a = r() * Math.PI * 2;
    const x = cx + Math.sin(a) * d, z = cz + Math.cos(a) * d, u = r();
    const act: Activity = u < 0.58 ? 'walk' : u < 0.62 ? 'jog' : u < 0.70 ? 'stand' : u < 0.80 ? 'talk' : u < 0.85 ? 'phone' : u < 0.93 ? 'sit' : u < 0.97 ? 'umbrella' : 'wave';
    put(s, act, x, ground(x, z), z, r() * Math.PI * 2, (r() * 4294967296) >>> 0, act === 'walk' ? 1.1 + 0.5 * r() : act === 'jog' ? 2.7 + r() : 0);
  }
}

export const create = (o: PeopleRendererOptions) => PeopleRenderer.create(o);

interface App { scene: THREE.Scene; camera: THREE.PerspectiveCamera; renderer: THREE.WebGLRenderer }
/** In the app: a crowd around the camera, updated by its own frame hook. */
export async function crowd(o: { n?: number; close?: number; climate?: Climate; still?: boolean; ground?: (x: number, z: number) => number } = {}) {
  const app = (window as unknown as { cmusim: App }).cmusim, e = app.camera.matrixWorld.elements;
  const s = emptyState(450);
  const opts: PeopleRendererOptions = { state: s, camera: app.camera, renderer: app.renderer };
  if (o.climate) opts.climate = () => o.climate!;
  const r = await PeopleRenderer.create(opts);
  scatter(s, o.n ?? 400, o.close ?? 40, e[12], e[14], o.ground ?? (() => e[13] - 1.65));
  r.group.name = 'npc-harness';
  app.scene.add(r.group);
  let last = performance.now();
  const hook = () => { const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000); last = now; if (!o.still) step(s, dt, 0.25); r.update(dt); };
  return { state: s, renderer: r, hook };
}
