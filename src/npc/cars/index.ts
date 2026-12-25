import * as THREE from 'three';
import type { AddBox, Body, MakePart, NpcContext, NpcPart } from '../types';
import { loadVehicles } from './models';
import { Traffic, type VehicleType } from './sim';
import { networkSteps, type Track } from './tracks';
import vehicles from './vehicles.json';
import { TrafficView } from './view';

/**
 * The traffic part (docs/NPC.md): the simulation (sim.ts) on the road network (tracks.ts), drawn by view.ts, and what the
 * others ask of it: circles to keep clear of (`near`) and boxes to stand on (`boxes`).
 */

/** vehicles per kilometre of lane at density 1 */
const PER_KM = 6;
const CAPACITY = 460;
/** a bus is recognised by the people (people/sim.ts BUS_R = 1.15 m) by its circles' radius, a truck must stay under it */
const BUS_R = 1.275, TRUCK_R = 1.1;

const idle = () => new Promise<void>((r) => { if ('requestIdleCallback' in window) requestIdleCallback(() => r(), { timeout: 100 }); else setTimeout(r, 4); });

/** the generator run a few ms at a time */
async function sliced<T>(g: Generator<void, T>): Promise<T> {
  for (;;) {
    const t0 = performance.now();
    do { const r = g.next(); if (r.done) return r.value; } while (performance.now() - t0 < 4);
    await idle();
  }
}

/** road heights under every track: a bridge is followed from where the road leads onto it, not jumped up to from below */
function* heights(tracks: Track[], ground: NpcContext['ground']): Generator<void, void> {
  const run = (t: Track, out: Float32Array, back: boolean, first: number | undefined) => {
    let near = first, jump = 0;
    for (let k = 0; k < t.n; k++) {
      const i = back ? t.n - 1 - k : k, z = ground(t.x[i], t.y[i], near);
      if (k) jump = Math.max(jump, Math.abs(z - near!));
      out[i] = near = z;
    }
    return jump;
  };
  let n = 0;
  for (const lanes of [true, false]) for (const t of tracks) {
    if (t.isLane !== lanes) continue;
    let z = new Float32Array(t.n);
    const from = lanes ? undefined : t.from!.z![t.from!.n - 1], a = run(t, z, false, from);
    if (a > 0.6) {
      const y = new Float32Array(t.n);
      if (run(t, y, true, lanes ? undefined : t.to!.z![0]) < a) z = y;
    }
    // evened out over a wheelbase, and no steeper than a road can be
    const s = new Float32Array(t.n), c = new Float32Array(t.n);
    for (let i = 0; i < t.n; i++) {
      let sum = 0, w = 0;
      for (let e = -2; e <= 2; e++) { const q = Math.max(0, Math.min(t.n - 1, i + e)), k = 3 - Math.abs(e); sum += z[q] * k; w += k; }
      s[i] = sum / w;
      const p = Math.max(0, i - 1), q = Math.min(t.n - 1, i + 1), dx = t.x[q] - t.x[p], dy = t.y[q] - t.y[p], l = Math.hypot(dx, dy) || 1, rx = dy / l, ry = -dx / l;
      const d = ground(t.x[i] + rx * 0.8, t.y[i] + ry * 0.8, z[i]) - ground(t.x[i] - rx * 0.8, t.y[i] - ry * 0.8, z[i]);
      c[i] = Math.abs(d) > 0.4 ? 0 : Math.max(-0.1, Math.min(0.1, d / 1.6));
    }
    for (let pass = 0; pass < 3; pass++) for (let i = 1; i < t.n - 1; i++) c[i] = (c[i - 1] + 2 * c[i] + c[i + 1]) / 4;
    t.z = s; t.cross = c;
    if (++n % 6 === 0) yield;
  }
}

export const makeCars: MakePart = async (ctx: NpcContext): Promise<NpcPart> => {
  const types = vehicles.types as VehicleType[];
  const [models, net] = await Promise.all([loadVehicles(), sliced(networkSteps(ctx.nav))]);
  await sliced(heights(net.tracks, ctx.ground));

  const camera = ctx.camera, frustum = new THREE.Frustum(), pm = new THREE.Matrix4(), ball = new THREE.Sphere(new THREE.Vector3(), 9);
  /** how far something that appears would be noticed (all the way, but for the first filling) */
  let notice = 1e9;
  const visible = (x: number, y: number) => {
    const dx = x - camera.position.x, dy = -y - camera.position.z, d = dx * dx + dy * dy;
    if (d < 70 * 70) return true;
    if (d > notice * notice) return false;
    ball.center.set(x, ctx.ground(x, y) + 1.5, -y);
    return frustum.intersectsSphere(ball);
  };
  const look = () => { camera.updateMatrixWorld(); frustum.setFromProjectionMatrix(pm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); };
  const focus = { x: 0, y: 0 };
  // people, players and buggies on the road; not who flies over it or stands on a roof
  const bodies = (x: number, y: number, r: number, out: Body[], z: number) => {
    let n = ctx.peopleNear(x, y, r, out);
    const list = ctx.players();
    for (let i = 0; i < list.length; i++) {
      const b = list[i], dx = b.x - x, dy = b.y - y;
      if (dx * dx + dy * dy > r * r) continue;
      if (b.z !== undefined && z === z && Math.abs(b.z - z) > 1.05 + 0.12 * r) continue;
      if (b.z !== undefined && b.z - ctx.ground(b.x, b.y, b.z) > 1) continue;
      const o = (out[n++] ??= { x: 0, y: 0, vx: 0, vy: 0, radius: 0, z: 0 });
      o.x = b.x; o.y = b.y; o.vx = b.vx; o.vy = b.vy; o.radius = b.radius; o.z = b.z;
    }
    return n;
  };
  const sim = new Traffic({ nav: ctx.nav, signals: ctx.signals, types, net, seed: (Math.random() * 4294967296) >>> 0, visible, bodies, focus: () => focus });
  const view = new TrafficView(sim, types, models, CAPACITY);
  const perKm = (PER_KM * net.laneLength) / 1000;
  const target = () => Math.min(CAPACITY, Math.round(perKm * (ctx.traffic?.() ?? 1)));
  sim.time = ctx.time();
  sim.target = target();
  look();
  notice = 140;
  sim.fill(false);
  notice = 1e9;

  let poll = 1, ms = 0, simMs = 0;
  const { px, py, pz, hx, hy, jx, jy, kx, ky } = view;

  /** circles along a straight body: its middle, heading, length */
  const circles = (x: number, y: number, r: number, out: Body[], n: number, mx: number, my: number, ax: number, ay: number, len: number, half: number, rad: number, v: number, z: number) => {
    const m = Math.max(1, Math.ceil(len / (half * 2.3))), span = Math.max(0, len / 2 - half);
    for (let k = 0; k < m; k++) {
      const o = m > 1 ? span * ((2 * k) / (m - 1) - 1) : 0, qx = mx + ax * o, qy = my + ay * o, dx = qx - x, dy = qy - y;
      if (dx * dx + dy * dy > r * r) continue;
      const b = (out[n++] ??= { x: 0, y: 0, vx: 0, vy: 0, radius: 0, z: 0 });
      b.x = qx; b.y = qy; b.vx = ax * v; b.vy = ay * v; b.radius = rad; b.z = z;
    }
    return n;
  };

  return {
    group: view.group,
    update(dt) {
      const t0 = performance.now();
      if ((poll -= dt) <= 0) { poll = 1; sim.target = target(); }
      focus.x = camera.position.x; focus.y = -camera.position.z;
      look();
      const now = ctx.time();
      if (dt > 1e-4) {
        if (dt > 0.05) sim.step(dt / 2, now - dt / 2);
        sim.step(dt > 0.05 ? dt / 2 : dt, now);
      }
      const t1 = performance.now();
      view.update(dt, camera, now);
      const t2 = performance.now();
      simMs += (t1 - t0 - simMs) * 0.03;
      ms += (t2 - t0 - ms) * 0.03;
    },
    near(x, y, r, out) {
      let n = 0;
      const cars = sim.cars;
      for (let i = 0; i < cars.length; i++) {
        const c = cars[i], k = c.slot, t = c.type, reach = r + t.length, dx = px[k] - x, dy = py[k] - y;
        if (dx * dx + dy * dy > reach * reach) continue;
        // a bus is a bus (people get on) while its doors are open; passing or queueing it only has to be kept clear of
        const half = t.width / 2, rad = t.kind === 'bus' ? (c.doors > 0.6 ? BUS_R : BUS_R - 0.13) : t.kind === 'bike' ? 0.4 : Math.min(half, TRUCK_R);
        const len = t.joint ?? t.length, o = t.fo + t.wb / 2 - len / 2;
        n = circles(x, y, r, out, n, px[k] + hx[k] * o, py[k] + hy[k] * o, hx[k], hy[k], len, half, rad, c.v, pz[k]);
        if (t.joint) { const h = (t.length - t.joint) / 2; n = circles(x, y, r, out, n, jx[k] - kx[k] * h, jy[k] - ky[k] * h, kx[k], ky[k], h * 2, half, rad, c.v, pz[k]); }
      }
      return n;
    },
    boxes(add: AddBox) {
      const list = ctx.players(), cars = sim.cars;
      if (!list.length) return;
      // the player in this window is the first body; the others bump into boxes in their own
      const p = list[0], camX = p ? p.x : focus.x, camY = p ? p.y : focus.y;
      for (let i = 0; i < cars.length; i++) {
        const c = cars[i], k = c.slot, dx = px[k] - camX, dy = py[k] - camY;
        if (dx * dx + dy * dy > 1600) continue;
        const t = c.type, id = (c.id % 33000) * 3, X = px[k], Z = -py[k], y = pz[k], ax = hx[k], az = -hy[k], hw = t.width / 2, front = t.fo + t.wb / 2;
        const at = (n: number, from: number, to: number, y0: number, y1: number, w = hw) => {
          const o = front - ((from + to) / 2);
          add(id + n, X + ax * o, Z + az * o, ax, az, (to - from) / 2, w, y + y0, y + y1);
        };
        const L = t.length, H = t.height;
        if (t.joint) {
          at(0, 0, t.joint, 0.1, H);
          const h = (L - t.joint) / 2;
          add(id + 1, jx[k] - kx[k] * h, -(jy[k] - ky[k] * h), kx[k], -ky[k], h, hw, y + 0.1, y + H);
        } else if (t.kind === 'bus' || t.id === 'van') at(0, 0.1, L, 0.1, H);
        else if (t.id === 'boxtruck') { at(0, 0.05, 2.1, 0.1, 2.46); at(1, 2.15, L, 0.4, H); }
        else if (t.kind === 'bike') at(0, 0.1, L - 0.1, 0, 1.2, 0.3);
        else {
          at(0, 0.05, L, 0.1, H * 0.655);
          const from = t.id === 'pickup' ? 1.9 : L * 0.42, to = t.id === 'pickup' ? 3.5 : L * (t.id === 'sedan' || t.id === 'compact' ? 0.76 : 0.9);
          at(1, from, to, H * 0.6, H, hw * 0.8);
        }
      }
    },
    stats() {
      let standing = 0, v = 0;
      for (const c of sim.cars) { if (c.v < 0.3) standing++; v += c.v; }
      return { cars: sim.cars.length, target: sim.target, drawn: view.drawn, draws: view.draws(), standing, speed: +(v / Math.max(1, sim.cars.length)).toFixed(2), queued: +sim.queued.toFixed(3), ms: +ms.toFixed(3), simMs: +simMs.toFixed(3) };
    },
    dispose() { view.dispose(); },
    ...({ sim, view } as object),
  };
};
