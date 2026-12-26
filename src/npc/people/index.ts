import * as THREE from 'three';
import { nyWallClock } from '../../atmosphere/astro';
import { env } from '../../env';
import { parkedCars } from '../../parking/data';
import type { Activity, Body, MakePart, NavData, NpcContext, NpcPart, PeopleState } from '../types';
import type { PeopleEnv } from './demand';
import { Floors } from './floor';
import { WalkGraph } from './graph';
import { ObstacleMask, type ObstacleSource, type ParkedCars } from './mask';
import { sliced, turn } from '../slice';
import { PeopleSim } from './sim';

/**
 * The people part of the NPCs: the behaviour simulation (./sim) and its renderer (./render) behind one `NpcPart`.
 * The renderer is looked up through a glob, so this module builds and runs (invisibly) without it.
 */

/** what this module needs from src/npc/people/render.ts */
interface Renderer {
  group: THREE.Object3D;
  ready?: Promise<unknown>;
  first?: readonly THREE.Object3D[];
  whole?: boolean;
  update(dt: number): void;
  contacts?: NpcPart['contacts'];
  walkers?: NpcPart['walkers'];
  stats(): Record<string, number>;
  dispose(): void;
}
type RendererModule = { /** what it has clips for; absent: everything */ SUPPORTED_ACTIVITIES?: readonly Activity[]; PeopleRenderer?: { create(o: { state: PeopleState; camera: THREE.PerspectiveCamera; renderer?: THREE.WebGLRenderer }): Promise<Renderer> } };
const renderers = import.meta.glob<RendererModule>('./render.ts');

/** most people at once: density 1 fills it on a busy noon */
const CAPACITY = 400;

/** what visitors photograph: Walking to the Sky, the Fence, Dippy, the Mary Schenley fountain */
const LANDMARKS = [{ x: 221.7, y: -95.3 }, { x: 174.5, y: -306.8 }, { x: -502, y: -159.1 }, { x: -542, y: -335 }];

/** site objects that light the ground */
const LAMPS = new Set(['lamp', 'lamp_double', 'lamp_globe', 'light_post_tall', 'bollard_light', 'utility_pole']);

type Source = ObstacleSource & { buildings?: readonly { id: string; type?: string; name?: string; model?: string }[] };

/** how many people a building draws: lectures and libraries most, homes least */
function doorWeights(nav: NavData, buildings: Source['buildings']): (ref: string | undefined) => number {
  const w = new Map<string, number>(), doors = new Map<string, number>();
  for (const s of nav.spots) if (s.kind === 'door' && s.ref) doors.set(s.ref, (doors.get(s.ref) ?? 0) + 1);
  for (const b of buildings ?? []) {
    const t = b.type ?? '', cmu = !!b.model;
    let v = t === 'university' || t === 'library' ? (cmu ? 3.2 : 1.6) : t === 'dormitory' ? 1.8 : t === 'house' || t === 'detached' || t === 'semidetached_house' || t === 'garage' ? 0.15
      : t === 'apartments' || t === 'residential' ? 0.7 : t === 'museum' || t === 'retail' || t === 'commercial' || t === 'hotel' ? 1.3 : 0.6;
    if (/coffee|starbucks|cafe|tea|chipotle|subway|sushi|bao|cr[eê]pes|grill/i.test(b.name ?? '')) v = 2.2;
    if (/university center|hunt library|gates|tepper school/i.test(b.name ?? '')) v = 5;
    w.set(b.id, v / Math.sqrt(doors.get(b.id) ?? 1));
  }
  return (ref) => (ref ? w.get(ref) ?? 0.6 : 0.6);
}

function readEnv(out: PeopleEnv, clock: boolean) {
  if (clock) {
    const t = nyWallClock(env.time.getTime());
    out.hour = t.h + t.mi / 60 + t.s / 3600; out.month = t.mo; out.day = t.d;
    out.weekday = new Date(Date.UTC(t.y, t.mo - 1, t.d)).getUTCDay();
  }
  const p = env.precipIntensity, kind = env.precipitation;
  out.tempC = env.temperatureC;
  out.rain = kind === 'rain' ? p : 0;
  out.snow = kind === 'snow' ? p : 0;
  out.wet = env.wetness; out.snowCover = env.snowCover; out.cloud = env.cloudCover; out.sun = env.sunElevation;
  out.storm = env.weather === 'thunderstorm' || env.weather === 'blizzard';
}

export const makePeople: MakePart = async (ctx: NpcContext): Promise<NpcPart> => {
  const src = ctx.obstacles as Source | undefined;
  let mask: ObstacleMask | null = null;
  if (src) {
    // some 150 ms of rasterising, in slices
    mask = new ObstacleMask();
    const parked = await parkedCars<ParkedCars>().catch(() => undefined);
    await sliced(mask.build({ ...src, parked }, ctx.nav));
    mask.disc(LANDMARKS[0].x, LANDMARKS[0].y, 0.6); // the pole of Walking to the Sky has no footprint
    mask.segment(166.5, -304.6, 182.4, -308.9, 0.25); // the Fence (data/fence/placement.json)
    await turn();
  }

  const cam = ctx.camera, near: Body[] = [];
  const players = () => {
    // a flying player is no neighbour to the people under it
    const all = ctx.players(), h = cam.position.y - ctx.ground(cam.position.x, -cam.position.z);
    if (h < 7) return all;
    near.length = 0;
    for (const p of all) if (p.z !== undefined || Math.hypot(p.x - cam.position.x, p.y + cam.position.z) > 12) near.push(p);
    return near;
  };
  const m = mask, graph = new WalkGraph(ctx.nav, m ? (x, y) => m.blocked(x, y) : null);
  await turn();
  await sliced(graph.prepare());
  await turn();
  const art = await renderers['./render.ts']?.();
  const floors = new Floors(ctx, src?.buildings ?? []);
  const sim = new PeopleSim({
    floors,
    activities: art?.SUPPORTED_ACTIVITIES,
    graph,
    nav: ctx.nav, signals: ctx.signals, ground: (x, y, n) => ctx.ground(x, y, n), time: () => ctx.time(), players,
    carsNear: (x, y, r, out) => ctx.carsNear(x, y, r, out), mask, capacity: CAPACITY, lamps: src?.objects?.filter((o) => LAMPS.has(o.type)),
    landmarks: LANDMARKS, seed: 1 + (Math.floor(ctx.time() / 3600) % 9973),
  });
  sim.setDoorWeights(doorWeights(ctx.nav, src?.buildings));
  readEnv(sim.env, true);

  const renderer = (await art?.PeopleRenderer?.create({ state: sim.state, camera: cam, renderer: ctx.renderer })) ?? null;
  if (renderer) renderer.whole = false; // (src/npc/index.ts shows the plain ones first)
  const group = renderer?.group ?? new THREE.Group();
  group.name ||= 'npc-people';
  group.userData.dynamic = true;

  let clockT = 0, ms = 0, peopled = false;
  return {
    group,
    ready: renderer?.ready,
    first: renderer?.first,
    whole() { if (renderer) renderer.whole = true; },
    update(dt) {
      if ((clockT -= dt) <= 0) { clockT = 1; readEnv(sim.env, true); } else readEnv(sim.env, false);
      sim.density = ctx.density?.() ?? 1;
      const t = performance.now();
      sim.update(dt, cam.position.x, -cam.position.z, cam.position.y);
      ms += (performance.now() - t - ms) * 0.05;
      if (peopled) renderer?.update(dt);
      peopled = true; // (the first step fills the neighbourhood: enough for one frame)
    },
    near: (x, y, r, out) => sim.near(x, y, r, out),
    contacts: (add) => renderer?.contacts?.(add),
    walkers: (x, z, r, add) => renderer?.walkers?.(x, z, r, add),
    stats: () => ({ ...renderer?.stats(), ...sim.stats(), floorRays: floors.rays, simMs: +ms.toFixed(3) }),
    dispose() { renderer?.dispose(); group.removeFromParent(); },
    ...({ sim, renderer } as object),
  };
};
