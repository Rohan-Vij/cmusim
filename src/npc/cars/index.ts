import * as THREE from 'three';
import { nyOffsetMin } from '../../atmosphere/astro';
import { env } from '../../env';
import { rearView } from '../../render/rearView';
import type { Body, MakePart, NpcContext, NpcPart } from '../types';
import { BusService } from './buses';
import { BusSigns } from './busSigns';
import { heights } from './heights';
import { sliced } from '../slice';
import { loadVehicles } from './models';
import { Places } from './places';
import { type Car, Traffic, type VehicleType } from './sim';
import { type BusData, BusClock } from './timetable';
import { networkSteps } from './tracks';
import vehicles from './vehicles.json';
import { TrafficView } from './view';

/**
 * The traffic part (docs/NPC.md): the simulation (sim.ts) on the road network (tracks.ts), drawn by view.ts, and what the
 * others ask of it: circles to keep clear of (`near`) and boxes to stand on (`boxes`).
 */

/** vehicles per kilometre of lane at density 1 */
const PER_KM = 6;
const CAPACITY = 460;

export const makeCars: MakePart = async (ctx: NpcContext): Promise<NpcPart> => {
  const types = vehicles.types as VehicleType[];
  const routes = fetch(`${import.meta.env.BASE_URL}data/bus_routes.json`).then((r) => (r.ok ? (r.json() as Promise<BusData>) : null)).catch(() => null);
  const [models, net] = await Promise.all([loadVehicles(), sliced(networkSteps(ctx.nav))]);
  const data = await routes;
  // the scheduled buses; without their data buses are traffic like any other
  const buses = data ? await sliced(new BusService(data, types.findIndex((t) => t.id === 'bus')).steps(net, ctx.nav)) : null;
  await sliced(heights(net.tracks, ctx.ground));

  const camera = ctx.camera, frustum = new THREE.Frustum(), pm = new THREE.Matrix4(), ball = new THREE.Sphere(new THREE.Vector3(), 9);
  /** how far something that appears would be noticed: in sight, and anywhere near. (Nobody sees the first filling.) */
  let notice = 1e9, close = 70;
  const visible = (x: number, y: number) => {
    const dx = x - camera.position.x, dy = -y - camera.position.z, d = dx * dx + dy * dy;
    if (d < close * close) return true;
    if (d > notice * notice) return false;
    ball.center.set(x, ctx.ground(x, y) + 1.5, -y);
    return frustum.intersectsSphere(ball) || rearView.sees(x, ball.center.y, -y, ball.radius);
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
      o.x = b.x; o.y = b.y; o.vx = b.vx; o.vy = b.vy; o.radius = b.radius; o.z = b.z; o.yields = false; o.boards = false;
    }
    return n;
  };
  let places: Places;
  /** beyond 120 m of the camera, or seen from well above */
  const far = (c: Car) => {
    const k = c.slot, x = places.x[k] - camera.position.x, y = -places.y[k] - camera.position.z, z = camera.position.y - places.z[k];
    return z > 40 || x * x + y * y + z * z > 120 * 120;
  };
  const sim = new Traffic({ nav: ctx.nav, signals: ctx.signals, types, net, seed: (Math.random() * 4294967296) >>> 0, visible, bodies, focus: () => focus, far });
  places = new Places(sim, CAPACITY + 64);
  const view = new TrafficView(sim, places, types, models, CAPACITY);
  if (buses) { view.signs = await BusSigns.make(buses.signs); view.group.add(view.signs.mesh); }
  // New York's clock in the scene
  const clock = new BusClock();
  let offset = 0, offsetAt = NaN;
  const wall = () => {
    const t = env.time.getTime();
    if (!(Math.abs(t - offsetAt) < 600000)) { offset = nyOffsetMin(t); offsetAt = t; }
    return clock.at(t / 60000 + offset, ctx.time());
  };
  const perKm = (PER_KM * net.laneLength) / 1000;
  const target = () => Math.min(CAPACITY, Math.round(perKm * (ctx.traffic?.() ?? 1)));
  sim.time = ctx.time();
  sim.target = target();
  look();
  notice = 0; close = 18;
  if (buses) { sim.buses = buses; if (sim.target) buses.fill(sim, wall()); }
  sim.fill(false);
  notice = 1e9; close = 70;

  let poll = 1, ms = 0, simMs = 0;

  return {
    group: view.group,
    first: view.group.children.filter((o) => (o as THREE.Mesh).material === view.solid && !(o as THREE.Mesh).castShadow),
    update(dt) {
      const t0 = performance.now();
      if ((poll -= dt) <= 0) { poll = 1; sim.target = target(); }
      focus.x = camera.position.x; focus.y = -camera.position.z;
      look();
      const now = ctx.time();
      if (dt > 1e-4) {
        buses?.step(sim, dt, wall());
        if (dt > 0.05) sim.step(dt / 2, now - dt / 2);
        sim.step(dt > 0.05 ? dt / 2 : dt, now);
      }
      const t1 = performance.now();
      view.update(dt, camera, now);
      buses?.locate(sim, places.x, places.y);
      const t2 = performance.now();
      simMs += (t1 - t0 - simMs) * 0.03;
      ms += (t2 - t0 - ms) * 0.03;
    },
    near: (x, y, r, out) => places.near(x, y, r, out),
    clear: (x, y, r) => sim.removeAll((c) => Math.hypot(places.x[c.slot] - x, places.y[c.slot] - y) < r),
    boxes(add) {
      // the player in this window comes first; the others bump into boxes in their own
      const p = ctx.players()[0];
      places.boxes(p ? p.x : focus.x, p ? p.y : focus.y, add);
    },
    stats() {
      let standing = 0, v = 0;
      for (const c of sim.cars) { if (c.v < 0.3) standing++; v += c.v; }
      return { cars: sim.cars.length, target: sim.target, drawn: view.drawn, draws: view.draws(), standing, speed: +(v / Math.max(1, sim.cars.length)).toFixed(2), queued: +sim.queued.toFixed(3), buses: buses?.map.live().length ?? 0, ms: +ms.toFixed(3), simMs: +simMs.toFixed(3) };
    },
    dispose() { view.dispose(); },
    ...({ sim, view, places, busMap: buses?.map } as object),
  };
};
