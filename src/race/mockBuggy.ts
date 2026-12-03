import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { landscapeMaterial } from '../render/materials';
import type { BuggyHandle } from './contracts';
import { BuggySim, type BuggyInput } from './physics';

/**
 * Stand-in buggy for when the buggy package (src/vehicles, spawnBuggy) isn't loaded: a low red torpedo on three
 * small wheels driven by BuggySim (src/race/physics.ts). The race controller steps it itself (`step`), with the
 * keyboard or the bot as the driver. Shares the landscape's vertex-colour program (no new shader).
 */
export interface MockBuggy extends BuggyHandle {
  readonly sim: BuggySim;
  readonly object: THREE.Object3D;
  step(dt: number, input: BuggyInput): void;
}

let sharedGeo: THREE.BufferGeometry | null = null;
/** the push bar's handle in the model frame (+X forward) */
const PUSH_BAR = { x: -1.16, y: 0.66 };

function buggyGeometry(): THREE.BufferGeometry {
  if (sharedGeo) return sharedGeo;
  const paint = (g: THREE.BufferGeometry, c: string) => {
    const geo = g.index ? g.toNonIndexed() : g;
    geo.deleteAttribute('uv');
    const col = new THREE.Color(c);
    const n = geo.getAttribute('position').count;
    const arr = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) arr.set([col.r, col.g, col.b], i * 3);
    geo.setAttribute('color', new THREE.BufferAttribute(arr, 3));
    return geo;
  };
  // +X forward. Shell: a stretched capsule ~2.7 m long, 0.66 m wide, 0.5 m tall, belly 6 cm off the road
  // an elongated ellipsoid (CapsuleGeometry would pull a three.js class into the main chunk)
  const shell = new THREE.SphereGeometry(1, 14, 8).scale(1.33, 0.25, 0.33).translate(0, 0.31, 0);
  const canopy = new THREE.SphereGeometry(0.2, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2).scale(1.6, 0.8, 1).translate(0.75, 0.48, 0);
  const stripe = new THREE.BoxGeometry(2.4, 0.03, 0.12).translate(-0.1, 0.565, 0);
  // the push bar: a post leaning back off the tail with a cross handle at PUSH_BAR (what the pushers hold)
  const post = new THREE.CylinderGeometry(0.016, 0.016, 0.26, 6).rotateZ(0.3).translate(PUSH_BAR.x + 0.04, PUSH_BAR.y - 0.12, 0);
  const handle = new THREE.CylinderGeometry(0.014, 0.014, 0.22, 6).rotateX(Math.PI / 2).translate(PUSH_BAR.x, PUSH_BAR.y, 0);
  const wheel = (x: number, z: number) => new THREE.CylinderGeometry(0.1, 0.1, 0.05, 10).rotateX(Math.PI / 2).translate(x, 0.1, z);
  sharedGeo = mergeGeometries([
    paint(shell, '#c41230'), paint(canopy, '#1d2430'), paint(stripe, '#f4f2ec'), paint(post, '#1a1b1e'), paint(handle, '#1a1b1e'),
    paint(wheel(0.95, 0.24), '#151515'), paint(wheel(0.95, -0.24), '#151515'), paint(wheel(-1.05, 0), '#151515'),
  ])!;
  return sharedGeo;
}

/** Spawns a stand-in buggy at a three.js world position (on the ground) facing a compass heading. */
export function spawnMockBuggy(heightAt: (x: number, y: number) => number, at: THREE.Vector3, headingDeg: number): MockBuggy {
  const sim = new BuggySim(heightAt);
  sim.place(at.x, -at.z, headingDeg);
  const mesh = new THREE.Mesh(buggyGeometry(), landscapeMaterial('object'));
  mesh.name = 'race:buggy';
  mesh.castShadow = true;
  mesh.userData.dynamic = true;
  mesh.userData.collider = false;
  mesh.rotation.order = 'YXZ';
  let push = 0;
  const pos = new THREE.Vector3();
  const vel = new THREE.Vector3();
  const sync = () => {
    mesh.position.set(sim.x, sim.z, -sim.y);
    mesh.rotation.y = Math.PI / 2 - sim.heading;
    mesh.rotation.z = Math.atan(sim.slope());
  };
  sync();
  return {
    sim,
    object: mesh,
    getState() {
      pos.set(sim.x, sim.z, -sim.y);
      vel.set(Math.sin(sim.heading) * sim.v, 0, -Math.cos(sim.heading) * sim.v);
      return { position: pos, velocity: vel, heading: (sim.heading * 180) / Math.PI, speed: sim.v, mode: 'drive', grounded: true, pitch: 0 };
    },
    hold(on: boolean) { sim.held = on; },
    push(n: number) { push = n; },
    place(p: THREE.Vector3, h: number) { sim.place(p.x, -p.z, h); sync(); },
    pushBar(out: THREE.Vector3) { mesh.updateMatrixWorld(); return mesh.localToWorld(out.set(PUSH_BAR.x, PUSH_BAR.y, 0)); },
    step(dt: number, input: BuggyInput) {
      sim.step(dt, { ...input, push: Math.max(input.push, push) });
      push = 0;
      sync();
    },
    dispose() { mesh.removeFromParent(); },
  };
}
