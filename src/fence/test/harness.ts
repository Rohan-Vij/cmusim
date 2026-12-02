/**
 * Test bench for the Fence (src/fence/test/fence.html, dev server only; never part of the build): a bare
 * scene with the fence, a shared-state client bridged to the Node test through Playwright bindings, and
 * window.fenceTest for the browser test (src/fence/test/browser.test.mjs).
 *
 *   ?offline     no shared client
 *   window.fenceSend(op)            provided by the test (exposeBinding): forwards an op to the mock registry
 *   window.__fenceDeliver(value, op) called by the test: a registry message for this client
 */
import * as THREE from 'three';
import { installFence } from '../index';
import { ATLAS_H, ATLAS_W, baseImage, hashBytes, rasterStroke, type StrokeOp } from '../core';
import type { SharedStateClient } from '../iface';

type Cb = (value: unknown, op?: unknown) => void;
const w = window as unknown as Record<string, unknown>;

async function main() {
  const params = new URLSearchParams(location.search);
  const canvas = document.getElementById('scene') as HTMLCanvasElement;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
  renderer.setSize(innerWidth, innerHeight);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x9fb6cc);
  const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.05, 200);
  scene.add(new THREE.HemisphereLight(0xdfe8f2, 0x6b5f50, 1.2));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2);
  sun.position.set(-20, 30, -20);
  scene.add(sun);

  let shared: SharedStateClient | null = null;
  if (!params.has('offline')) {
    let value: unknown;
    const subs = new Set<Cb>();
    shared = {
      get: <T,>() => value as T | undefined,
      subscribe: (_k, cb) => { subs.add(cb); return () => subs.delete(cb); },
      send: (_k, op) => { void (w.fenceSend as (op: unknown) => Promise<void>)(op); },
    };
    w.__fenceDeliver = (v: unknown, op: unknown) => {
      if (v != null) value = v;
      for (const cb of subs) cb(v ?? undefined, op ?? undefined);
    };
  }

  const fence = await installFence({ scene, camera, renderer }, { shared, author: params.get('author') ?? 'test', input: false });
  // record what reaches the confirmed atlas, in order, to replay it on the CPU
  const applied: StrokeOp[] = [];
  let resets = 0;
  const atlas = fence.atlas as unknown as { apply(op: StrokeOp): void; reset(b: unknown): void; loadSnapshot(s: unknown, b: unknown): Promise<void> };
  const apply = atlas.apply.bind(atlas), reset = atlas.reset.bind(atlas), load = atlas.loadSnapshot.bind(atlas);
  atlas.apply = (op) => { applied.push(op); apply(op); };
  atlas.reset = (b) => { applied.length = 0; resets++; reset(b); };
  atlas.loadSnapshot = async (s, b) => { applied.length = 0; await load(s, b); };

  // a view of the south face at eye level
  const mid = fence.toWorld(0, 1.0, 0);
  const eye = fence.toWorld(-1.5, 1.6, 4.2);
  camera.position.copy(eye);
  camera.lookAt(mid);

  const render = () => { fence.update(1 / 60); renderer.render(scene, camera); };
  renderer.setAnimationLoop(render);

  w.fenceTest = {
    fence, applied, THREE,
    resets: () => resets,
    state: () => ({ online: fence.sync.online, pending: fence.sync.pendingCount, stats: { ...fence.sync.stats }, applied: applied.length, epoch: fence.sync.epoch }),
    hash: (which: 'confirmed' | 'display' = 'confirmed') => hashBytes(fence.atlas.read(which)),
    /** GPU atlas vs the CPU rasterizer replaying the same strokes (only valid without a snapshot load) */
    cpuDiff: () => {
      const gpu = fence.atlas.read('confirmed');
      const cpu = baseImage(fence.layout, fence.sync.base);
      for (const op of applied) rasterStroke(cpu, op, fence.layout);
      return diff(gpu, cpu);
    },
    /** compare against another atlas (base64 RGBA) */
    diffWith: (b64: string) => diff(fence.atlas.read('confirmed'), Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))),
    atlasB64: () => { const a = fence.atlas.read('confirmed'); let s = ''; for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode(...a.subarray(i, i + 0x8000)); return btoa(s); },
    /** spray with the tool along atlas points on an island (exercises sampling, limits and flushing) */
    spray: (island: number, pts: [number, number][], color: number, size = 1) => {
      const t = fence.tool;
      t.equipped = true;
      t.setColor(color);
      t.setSize(size);
      for (const [x, y] of pts) t.sample({ x, y, island });
      t.flush();
      fence.atlas.update();
    },
  };
  w.fenceReady = true;
}

function diff(a: Uint8Array, b: Uint8Array) {
  let max = 0, n = 0, sum = 0;
  for (let i = 0; i < a.length; i++) {
    if ((i & 3) === 3) continue;
    const d = Math.abs(a[i] - b[i]);
    if (d) { n++; sum += d; if (d > max) max = d; }
  }
  return { max, differing: n, frac: n / (ATLAS_W * ATLAS_H * 3), mean: sum / (ATLAS_W * ATLAS_H * 3) };
}

main().catch((e) => { console.error(e); (window as unknown as Record<string, unknown>).fenceError = String(e?.stack ?? e); });
