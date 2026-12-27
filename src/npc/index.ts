import type * as THREE from 'three';
import { DoubleSide, Frustum, Matrix4, Ray, Sphere, Vector3 } from 'three';
import { nyWallClock } from '../atmosphere/astro';
import type { loadAll } from '../data';
import { env } from '../env';
import { BOOTH_OBSTACLES } from '../booth/place';
import { MovingBoxes } from '../physics/boxes';
import type { Player } from '../player';
import type { RenderPipeline } from '../render/pipeline';
import type { Terrain } from '../terrain';
import { RaceClosure, type RaceLike } from './closure';
import { CARS, npcParam, PEOPLE, traffic } from './density';
import { makeLamps } from './lamps';
import { parseNav, Surface, type DeckData } from './nav';
import { SignalClock } from './signals';
import { playing, spent, turn } from './slice';
import type { AddBox, Body, MakePart, NpcContext, NpcPart } from './types';

/**
 * People and traffic (docs/NPC.md): fetched by src/main.ts while the shaders compile, so that they are there soon after the
 * loading screen goes. Loads the navigation data, builds the
 * context the parts share, compiles each part's programs in the background and only then shows it. A part that is not in
 * the build is simply left out. `cmusim.npc` is the handle returned here.
 */
type Data = Awaited<ReturnType<typeof loadAll>>;
interface App {
  scene: THREE.Scene; camera: THREE.PerspectiveCamera; renderer: THREE.WebGLRenderer; terrain: Terrain; player: Player; pipeline: RenderPipeline;
  buggies?: { buggies: readonly { visual: { root: THREE.Object3D } }[]; driving?: { visual: { root: THREE.Object3D } } | null };
  race?: RaceLike | null;
  players?: { list(): readonly { state: { position: THREE.Vector3; velocity?: THREE.Vector3; mode: string } }[] } | null;
}
type Parts = Record<string, () => Promise<Record<string, MakePart | undefined>>>;
const modules = import.meta.glob(['./cars/index.ts', './people/index.ts']) as Parts;
const PARTS = [['cars', './cars/index.ts', 'makeCars'], ['people', './people/index.ts', 'makePeople']] as const;
/** the vehicles' box ids start here (the train's cars are 0, 1, ...) */
const BOX_ID = 1000;
/** updates a part runs for before it is shown */
const SETTLE = 40;

const ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
const isFloor = (id: string) => id.startsWith('model:') || id === 'landscape';

export interface NpcHandle {
  update(dt: number): void;
  readonly parts: Partial<Record<'cars' | 'people', NpcPart>>;
  readonly ctx: NpcContext;
  /** ?npc=: scales both densities, 0..2 */
  density: number;
  /** ms per frame (smoothed) and every part's own numbers */
  stats(): Record<string, unknown>;
  dispose(): void;
}

/**
 * `start` resolves after the first frames: until then only data is prepared, nothing is drawn, compiled for the scene or
 * added to it (the shader warm-up runs meanwhile, and must neither wait for the NPCs nor find half of them).
 */
export async function installNpcs(app: App, { params, data, start }: { params: URLSearchParams; data: Data; start: Promise<void> }): Promise<NpcHandle> {
  const { scene, camera, terrain, player, pipeline } = app;
  void start.then(playing);
  const res = await fetch(`${import.meta.env.BASE_URL}data/npc_nav.json`);
  if (!res.ok) throw new Error(`npc_nav.json: ${res.status}`);
  const nav = await parseNav(await res.text(), async () => { if (spent()) await turn(); });
  await turn();
  const signals = new SignalClock(nav);
  const flat = (x: number, y: number) => terrain.heightAt(x, y);
  const surface = new Surface(flat, data.landscape.steps, data.landscape.ramps, data.bridges as unknown as DeckData[]);
  await turn();

  // the players and buggies, refreshed once a frame
  const pool: Body[] = [], bodies: Body[] = [];
  const last = new WeakMap<object, { x: number; y: number }>();
  let dtNow = 0;
  const body = (p: THREE.Vector3, radius: number, key: object | null, vx = 0, vy = 0) => {
    const i = bodies.length, b = (pool[i] ??= { x: 0, y: 0, vx: 0, vy: 0, radius: 0, z: 0 });
    b.x = p.x; b.y = -p.z; b.z = p.y; b.radius = radius; b.vx = vx; b.vy = vy;
    if (key) {   // no velocity known: from the last frame's place
      let l = last.get(key);
      if (!l) last.set(key, (l = { x: b.x, y: b.y }));
      if (dtNow > 1e-3) {
        const ux = (b.x - l.x) / dtNow, uy = (b.y - l.y) / dtNow;
        if (ux * ux + uy * uy < 1600) { b.vx = ux; b.vy = uy; }
      }
      l.x = b.x; l.y = b.y;
    }
    bodies.push(b);
  };
  const collect = () => {
    bodies.length = 0;
    // who plays in this window first: the vehicles' boxes are those around them (src/npc/cars/index.ts)
    const mine = app.buggies?.driving;
    if (mine) body(mine.visual.root.position, 1.2, mine);
    if (player.modeId !== 'drive') body(player.feet, 0.35, null, player.state.velocity.x, -player.state.velocity.z);
    const others = app.players?.list();
    if (others) for (const o of others) if (o.state.mode !== 'drive') body(o.state.position, 0.35, o);
    for (const b of app.buggies?.buggies ?? []) if (b !== mine) body(b.visual.root.position, 1.2, b);
  };

  const factor = npcParam(params.get('npc')) ?? 0;
  let hour = 12, weekday = 3, snow = 0, quality = pipeline.quality, clockT = 0;
  const readClock = () => {
    quality = pipeline.quality;
    const t = nyWallClock(env.time.getTime());
    hour = t.h + t.mi / 60; weekday = new Date(Date.UTC(t.y, t.mo - 1, t.d)).getUTCDay();
    snow = Math.max(env.snowCover, env.precipitation === 'snow' ? env.precipIntensity : 0);
  };
  readClock(); // (the first filling asks before the first update)
  const parts: NpcHandle['parts'] = {};
  const near = (k: 'cars' | 'people') => (x: number, y: number, r: number, out: Body[]) => parts[k]?.near(x, y, r, out) ?? 0;
  // a race this player is in closes the roads (./closure)
  const view = new Frustum(), proj = new Matrix4(), ball = new Sphere(new Vector3(), 9);
  const closure = new RaceClosure(nav, () => app.race, near('cars'), (x, y) => {
    const d = Math.hypot(x - camera.position.x, y + camera.position.z);
    if (d < 70 || d > 700) return d < 70;
    ball.center.set(x, flat(x, y) + 1.5, -y);
    return view.setFromProjectionMatrix(proj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)).intersectsSphere(ball);
  });
  const handle: NpcHandle = { update, parts, ctx: null as unknown as NpcContext, density: factor, stats, dispose };
  const ctx: NpcContext & { obstacles: unknown } = {
    scene, camera, renderer: app.renderer, nav, signals,
    ground: (x, y, z) => surface.height(x, y, z),
    floor: (x, y, top, reach) => {
      const c = player.motor?.world?.collider as { raycastFirst(r: THREE.Ray, side: THREE.Side, near: number, far: number, only?: (id: string) => boolean): THREE.Intersection | null } | null;
      if (!c) return NaN;
      ray.origin.set(x, top, -y);
      const hit = c.raycastFirst(ray, DoubleSide, 0, reach, isFloor);
      return hit && Math.abs(hit.face?.normal.y ?? 1) > 0.6 ? hit.point.y : NaN;
    },
    players: () => bodies,
    carsNear: (x, y, r, out) => closure.near(x, y, r, out), peopleNear: near('people'),
    time: () => Date.now() / 1000,
    density: () => PEOPLE[quality] * handle.density,
    traffic: () => (closure.empty ? 0 : traffic(CARS[quality] * handle.density, hour, weekday, snow)),
    // what people walk around (src/npc/people/mask.ts)
    obstacles: { buildings: data.buildings, trees: data.trees, objects: [...data.landscape.objects, ...BOOTH_OBSTACLES], lines: data.landscape.lines },
  };
  (handle as { ctx: NpcContext }).ctx = ctx;

  // vehicles as moving boxes for the player, beside the train's own (src/train/line.ts)
  const boxes = new MovingBoxes();
  let train: MovingBoxes | null = null;
  const addBox: AddBox = (id, x, z, ax, az, hl, hw, y0, y1) => boxes.add(BOX_ID + id, x, z, ax, az, hl, hw, y0, y1);

  const lamps = makeLamps(data.landscape.objects, nav, signals, flat, scene);
  void start.then(() => { if (!gone) scene.add(lamps.group); });
  let ms = 0, worst = 0, gone = false, ticks = 0;
  const pending: { at: number; go: () => void }[] = [];
  /** resolves n updates from now */
  const updates = (n: number) => new Promise<void>((go) => { pending.push({ at: ticks + n, go }); });
  /** the time the vehicles have moved for (s): stamps their boxes, so that a rider leaves with exactly their speed */
  let clock = 0;

  function update(dt: number) {
    if (gone) return;
    const t0 = performance.now();
    ticks++;
    while (pending.length && pending[0].at <= ticks) pending.shift()!.go();
    dtNow = dt;
    if ((clockT -= dt) <= 0) {
      clockT = 2;
      readClock();
    }
    collect();
    closure.update(dt);
    if (parts.cars) parts.cars.group.visible = !closure.empty;
    const step = Math.min(dt, 0.1);
    clock += step;
    parts.cars?.update(step);
    parts.people?.update(step);
    const world = player.motor?.world;
    if (world && parts.cars?.boxes) {
      if (world.boxes !== boxes) { train = world.boxes; world.boxes = boxes; }
      boxes.clear(clock);
      if (train) boxes.addAll(train);
      if (!closure.empty) parts.cars.boxes(addBox);
    }
    lamps.update(dt, ctx.time());
    const d = performance.now() - t0;
    ms += (d - ms) * 0.03;
    worst = Math.max(worst * 0.995, d);
  }
  function stats() {
    return { ms: +ms.toFixed(3), worstMs: +worst.toFixed(2), density: ctx.density!(), traffic: +ctx.traffic!().toFixed(2), signalHeads: lamps.heads, pedHeads: lamps.peds,
      cars: parts.cars?.stats() ?? null, people: parts.people?.stats() ?? null };
  }
  function dispose() {
    gone = true;
    const world = player.motor?.world;
    if (world?.boxes === boxes) world.boxes = train;
    for (const p of [parts.cars, parts.people]) { p?.group.removeFromParent(); p?.dispose(); }
    lamps.dispose();
  }

  /** once the scene's own programs are with the driver: the parts' come right behind them */
  const issued = Promise.race([start, new Promise<void>((go) => {
    const on = (e: Event) => { if ((e as CustomEvent).detail?.phase === 'end') { removeEventListener('cmusim:warmup', on); go(); } };
    addEventListener('cmusim:warmup', on);
    void start.then(() => removeEventListener('cmusim:warmup', on));
  })]);
  /** everybody finds a place and a look before they are seen */
  const settle = async (part: NpcPart) => {
    await player.ready; // the floors of the building models come from its collision world
    camera.updateMatrixWorld();
    for (let k = 0; k < SETTLE && !gone; k++) { if (spent()) await turn(); part.update(1 / 30); }
  };
  /** a mesh a frame: the first draw uploads its buffers, and the driver finishes its pipeline then */
  const reveal = async (list: readonly THREE.Object3D[], masks: Map<THREE.Object3D, number>) => {
    for (const o of list) {
      o.layers.mask = masks.get(o)!;
      if (o.visible) await updates(1);
    }
  };
  const compile = (list: readonly THREE.Object3D[]) =>
    pipeline.compileLate({ traverse: (f: (o: THREE.Object3D) => void) => list.forEach(f), traverseVisible: () => { /* no lights in it */ } } as unknown as THREE.Object3D);

  // both parts side by side, shown one after the other; what matters most is compiled first, for both
  const making = PARTS.map(([, path, make]) => modules[path]?.().then((m) => m[make]?.(ctx)));
  let before: Promise<unknown> = Promise.resolve();
  PARTS.forEach(([name], i) => {
    const turnOf = before;
    before = (async () => {
      const part = await making[i];
      if (!part) return;
      const { group } = part, first = part.first ?? group.children, rest = group.children.filter((o) => !first.includes(o));
      group.userData.dynamic = true;
      const main = issued.then(() => compile(first)), others = Promise.allSettled(making).then(() => issued).then(() => compile(rest));
      await Promise.all([main, part.ready, settle(part), start, turnOf]);
      if (gone) { part.dispose(); return; }
      parts[name] = part;
      await updates(2);
      const masks = new Map(group.children.map((o) => [o, o.layers.mask]));
      for (const o of group.children) o.layers.mask = 0;
      scene.add(group);
      await reveal(first, masks);
      performance.mark(`cm:npc:${name}`);
      void others.then(() => reveal(rest, masks)).then(() => part.whole?.()).catch((e) => console.warn(`${name}: not all of it compiled`, e));
    })().catch((e) => console.warn(`${name} failed to load`, e));
  });
  return handle;
}
