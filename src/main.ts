import { DEV_TOOLS } from './app/buildMode'; // first: production drops the developer URL flags before anything reads them
import './app/staleChunks'; // a tab opened before a deploy reloads once when the old build's chunks are gone
import * as THREE from 'three';
import { installContextLoss, type Pose } from './app/contextLoss';
import { installIdle } from './app/idle';
import { installSound } from './app/sound';
import { loadPlaces, resolveStart } from './app/places';
import { Atmosphere } from './atmosphere';
import { BuildingMeshes } from './buildings';
import * as dataModule from './data';
import type { DebugView } from './debug';
import { buildLandscape } from './landscape';
import { openCloseUp } from './landscape/closeup';
import { setVegetationFlight } from './landscape/impostors';
import { heroManager, loadModels } from './models';
import { prefetchPack, releasePack } from './heroes/pack';
import { groundMaterial } from './groundcover';
import { getShadingDetail } from './render/materials';
import { RENDERER_OPTIONS } from './render/quality';
import { env, syncEnvUniforms } from './env';
import { applyBenchDefaults, LoadTimer, Perf } from './perf';
import { buildCollider, Player } from './player';
import { doorLights, lampSolids } from './render/doorLights';
import { lightHeroBuilding } from './render/archLighting';
import { FramePacer } from './render/framePacer';
import { RenderPipeline } from './render/pipeline';
import { graphics } from './render/qualityControl';
import { Terrain } from './terrain';
import { bakeContactShadows, ContactBodies } from './landscape/contact';
import { roadPatches, roadStains, type Stalls } from './landscape/wear';
import { parkedCars } from './parking/data';
import { installBirds } from './landscape/birds';
import { fmt, LoadingScreen, seasonLabel } from './ui/loading';
import { panels } from './ui/panels';

/**
 * Boot shell. Order matters for load time:
 *   1. module top level: every data request starts (prefetchAll() when src/data.ts has it, else loadAll()),
 *      plus places.json; index.html also preloads the JSON files
 *   2. renderer + pipeline (performance mark 'cm:renderer')
 *   3. data arrives → the hero models start downloading at once, while terrain / landscape build
 *   4. static matrices are frozen, then the warm-up compiles every program for the real render targets
 *      (pipeline.warmup() if the pipeline has one; else compileAsync into a HalfFloat target + one full render)
 *      behind the loading screen, so the first visible frame compiles nothing
 * Other systems hook in duck-typed: model roots may carry userData.cmUpdate(camera) (per-frame streaming), and
 * userData.dynamic marks subtrees that move (they keep their per-frame matrix updates).
 */
type Data = Awaited<ReturnType<typeof dataModule.loadAll>>;

applyBenchDefaults(); // ?bench pins weather/time/date in the URL before anything reads it
const dataPromise = startData();
dataPromise.catch(() => { /* reported where it is awaited */ });
prefetchPack(); // the hero buildings' far files, alongside the data
const placesPromise = loadPlaces();
// sign text (atlas + batching) is its own chunk, fetched alongside the data; buildLandscape needs it
const signTextPromise = import('./render/text')
  .then(async (m) => { await m.groundFontsReady(); return m; }) // the shipped ground-text fonts (src/render/groundText.ts)
  .catch((e) => { console.warn('sign text failed to load', e); return undefined; });
// bridge decks (their joins, abutments and paint) are their own chunk, fetched alongside the data too
const bridgesModule = import('./bridges');
// the railway in Junction Hollow and the Schenley Tunnel's portal (src/railway.ts): own chunk, its data fetched by it
const railwayModule = import('./railway');
const railwayData = railwayModule.then((m) => m.loadRailway()).catch((e) => { console.warn('railway failed to load', e); return null; });
// the start pose (?place= / ?x= … over places.json's spawn): also decides which heroes load LOD0 eagerly
const startPromise = placesPromise.then((places) => resolveStart(places, new URLSearchParams(location.search)));
// the player's character, camera rig and multiplayer (own chunks), and the optional name prompt on the loader
const socialModule = import('./app/social');
// web swing, buggies, the Fence and race mode (own chunks, wired in src/app/play.ts)
const playModule = import('./app/play');
const nameEntryPromise = import('./ui/nameEntry').then((m) => m.installNameEntry());

function startData(): Promise<Data> {
  const ns = dataModule as unknown as { prefetchAll?: () => unknown; loadAll: () => Promise<Data> };
  if (typeof ns.prefetchAll === 'function') {
    const pre = ns.prefetchAll();
    if (pre && typeof (pre as PromiseLike<unknown>).then === 'function') {
      // prefetchAll may resolve to the data itself, or just warm the requests that loadAll() then reads
      return Promise.resolve(pre as PromiseLike<unknown>).then((r) => (r && typeof r === 'object' && 'meta' in r ? (r as Data) : ns.loadAll()));
    }
  }
  return ns.loadAll();
}

const readyWaiters: { n: number; res: () => void }[] = [];
const params = new URLSearchParams(location.search);
const load = new LoadTimer();
const boot = new LoadingScreen();
const overlay = boot.overlay;
const hud = document.getElementById('hud')!;

/** One-line description of the active preset, read from pipeline.settings (whatever fields it has). */
function describePreset(pipeline: RenderPipeline, renderer: THREE.WebGLRenderer): string {
  const s = ((pipeline as unknown as { settings?: Record<string, unknown> }).settings ?? {}) as Record<string, unknown>;
  const parts = [`quality **${pipeline.quality}**`, `${renderer.getPixelRatio()}x res`];
  const aa = [Number(s.msaa) > 0 ? `${s.msaa}x MSAA` : '', typeof s.aa === 'string' && s.aa !== 'none' ? s.aa.toUpperCase() : ''].filter(Boolean).join(' + ');
  parts.push(aa || 'no AA');
  if (typeof s.shadowMap === 'number') parts.push(`${s.shadowMap}² shadow cascades${typeof s.shadowFar === 'number' ? ` to ${s.shadowFar} m` : ''}`);
  if (typeof s.ao === 'string') parts.push(s.ao === 'off' ? 'no AO' : `GTAO ${s.ao}`);
  if (typeof s.bloom === 'boolean') parts.push(s.bloom ? 'bloom' : 'no bloom');
  if (typeof s.lampLights === 'number' && s.lampLights > 0) parts.push(`${s.lampLights} lamp lights`);
  return parts.join(', ');
}

/**
 * Static matrix freeze (C5): every object under `roots` gets its matrix composed once and
 * matrixAutoUpdate = false, except userData.dynamic subtrees. A root with no dynamic descendant also stops
 * recomputing its own world matrix. Returns the number of objects frozen.
 */
function freezeStatic(scene: THREE.Scene, roots: THREE.Object3D[]): number {
  let frozen = 0;
  for (const root of roots) {
    let dynamic = false;
    const walk = (o: THREE.Object3D) => {
      if (o.userData.dynamic) { dynamic = true; return; }
      o.updateMatrix();
      o.matrixAutoUpdate = false;
      frozen++;
      for (const c of o.children) walk(c);
    };
    walk(root);
    root.updateMatrixWorld(true);
    if (!dynamic) root.matrixWorldAutoUpdate = false;
  }
  scene.updateMatrixWorld(true);
  return frozen;
}

/** three's raycast also reads the normal and uv at a hit, which `releaseAttributes` has let go: a hit without them */
function raycastPositions(this: THREE.Mesh, raycaster: THREE.Raycaster, hits: THREE.Intersection[]) {
  const g = this.geometry, bare = new THREE.BufferGeometry();
  bare.setIndex(g.index).setAttribute('position', g.attributes.position);
  bare.groups = g.groups;
  bare.drawRange = g.drawRange;
  if (!g.boundingSphere) g.computeBoundingSphere();
  bare.boundingSphere = g.boundingSphere;
  bare.boundingBox = g.boundingBox;
  this.geometry = bare;
  try { THREE.Mesh.prototype.raycast.call(this, raycaster, hits); } finally { this.geometry = g; }
}

/**
 * Drop the CPU copy of the static meshes' colours, normals and the like once they are on the GPU: nothing reads them
 * back (colliders and the contact shadows use positions and indices; raycasts are told to). Before the first draw.
 */
function releaseAttributes(roots: THREE.Object3D[]) {
  const done = new Set<THREE.BufferAttribute>();
  for (const root of roots) root.traverse((o) => {
    const m = o as THREE.InstancedMesh;
    if (!m.isMesh || m.isInstancedMesh || m.userData.dynamic) return;
    m.raycast = raycastPositions;
    for (const [name, a] of Object.entries(m.geometry.attributes)) {
      const attr = a as THREE.BufferAttribute;
      if (name === 'position' || !attr.isBufferAttribute || (attr as THREE.InstancedBufferAttribute).isInstancedBufferAttribute || done.has(attr)) continue;
      done.add(attr);
      attr.onUpload(() => { (attr as unknown as { array: null }).array = null; });
    }
  });
}

/**
 * Compile every program the session will need while the loading screen is still up.
 * pipeline.warmup() when the pipeline provides one; otherwise compileAsync with a HalfFloat render target bound
 * (the scene pass renders into one, so tone-mapping / colour-space variants match), then one real
 * update + render with frustum culling off (shadow-depth variants, post passes). ?warm=view keeps culling on.
 */
async function warmUp(renderer: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.Camera, pipeline: RenderPipeline, focus: THREE.Vector3) {
  const p = pipeline as unknown as { warmup?: () => unknown };
  if (typeof p.warmup === 'function') {
    // the current preset only: setQuality() compiles another preset in the background and swaps when ready.
    // pipeline.warmup() dispatches 'cmusim:warmup' begin/end itself (crowd cells show both LODs for it)
    await p.warmup();
    return 'pipeline.warmup';
  }
  dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'begin' } }));
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
  const prev = renderer.getRenderTarget();
  renderer.setRenderTarget(rt);
  try { await renderer.compileAsync(scene, camera); } catch { /* compile errors surface on render */ }
  renderer.setRenderTarget(prev);
  rt.dispose();
  const unculled: THREE.Object3D[] = [];
  if (params.get('warm') !== 'view') scene.traverse((o) => { if (o.frustumCulled) { o.frustumCulled = false; unculled.push(o); } });
  try {
    pipeline.update(0, focus);
    pipeline.render();
  } finally {
    for (const o of unculled) o.frustumCulled = true;
    dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'end' } }));
  }
  return unculled.length ? 'compileAsync(HalfFloat) + unculled render' : 'compileAsync(HalfFloat) + render';
}

async function main() {
  const canvas = document.getElementById('scene') as HTMLCanvasElement;
  const renderer = new THREE.WebGLRenderer({ canvas, ...RENDERER_OPTIONS });
  let pose: (() => Pose) | null = null; // where the player is, once they are in
  installContextLoss(canvas, () => pose?.() ?? null);
  // `flat` varyings take a triangle's first vertex: from the last one, WebGL's default, Direct3D needs a geometry shader
  // in every such draw (7 times the GPU time for a crowd). Set once, here: all of ours are equal at the three corners.
  const pv = renderer.getContext().getExtension('WEBGL_provoking_vertex') as { provokingVertexWEBGL(mode: number): void; FIRST_VERTEX_CONVENTION_WEBGL: number } | null;
  pv?.provokingVertexWEBGL(pv.FIRST_VERTEX_CONVENTION_WEBGL);
  performance.mark('cm:renderer');
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.1, 4000);

  boot.log('cmusim', 'boot | Carnegie Mellon University | Pittsburgh, PA');
  await boot.flush();
  const data = await dataPromise;
  load.lap('data');
  // hero models download (and decode) while the terrain and landscape build
  const modelsPromise = startPromise.then((start) => loadModels(data.buildings, start));
  const t = data.meta.terrain;
  boot.log('lidar', `${data.meta.lidar} | USGS 3DEP 2024, QL1`);
  boot.log('terrain', `${t.nx} × ${t.ny} @ ${t.cell} m | origin ${(data.meta.elevOffset).toFixed(1)} m NAVD88`);
  await boot.flush();
  // Atmosphere writes `env` (src/env.ts); the render pipeline reads it.
  const atmosphere = new Atmosphere({ scene, camera, renderer, origin: data.meta.origin, params });
  const pipeline = new RenderPipeline({ renderer, scene, camera });
  graphics.attach(pipeline, params); // the Graphics picker and Auto's step-down (src/render/qualityControl.ts)
  await pipeline.prepare();
  const surfaces = data.landscape.surfaces.map((s) => ({ ...s, cls: s.type }));
  // the railway's bed cut into the heights first, so the terrain mesh, heightAt() and the minimap all agree
  (await railwayModule).carveTrackBed(data.heights, data.meta.terrain, await railwayData);
  const terrain = new Terrain(data.meta, data.heights, [...data.ground, ...surfaces, ...roadPatches(data.streets)], data.trees);
  pipeline.groundAt = (x, z) => terrain.heightAt(x, -z);
  scene.add(terrain.mesh);
  // shaders compile while the rest of the scene is built. The full ground takes the driver longest by far: a lean one
  // draws until it is ready (src/render/compileGate.ts)
  const tile = terrain.mesh.getObjectByProperty('isMesh', true) as THREE.Mesh;
  if (getShadingDetail() > 0 && !pipeline.cinema) pipeline.standIn(tile, groundMaterial({ map: terrain.ground }));
  else pipeline.precompile(terrain.mesh);
  load.lap('terrain');
  const s = data.streets;
  boot.log('streets', `**${fmt(s.roads.length)}** roads, ${fmt(s.markings.length)} markings, ${fmt(s.crosswalks.length)} crosswalks, ${fmt(s.curbs.length)} curbs`);
  await boot.flush();
  const land = await buildLandscape(data.landscape, data.trees, terrain, data.streets, await signTextPromise);
  readyWaiters.push({ n: 3, res: openCloseUp }); // the lawn's and hedges' close-up textures, after the first frames
  scene.add(land.group);
  pipeline.precompile(land.group);
  load.lap('landscape');
  const bridges = (await bridgesModule).buildBridges(data.bridges, terrain);
  scene.add(bridges.group);
  pipeline.precompile(bridges.group);
  load.lap('bridges');
  const railway = (await railwayModule).buildRailway(await railwayData, terrain);
  scene.add(railway.group);
  load.lap('railway');
  if (data.bridges.length) boot.log('bridges', `${data.bridges.length} decks | ${data.bridges.filter((b) => b.name).map((b) => b.name).filter((n, i, a) => a.indexOf(n) === i).join(', ')}`);
  const species = new Set(data.trees.map((tr) => tr.species).filter(Boolean)).size;
  boot.log('trees', `**${fmt(data.trees.length)}** placed | ${species ? `${species} species named | ` : ''}season: ${seasonLabel(env.time)}`);
  boot.log('land', `${data.landscape.areas.length} landscaped areas | ${fmt(data.landscape.objects.length)} site objects`);
  await boot.flush();

  const models = await modelsPromise;
  for (const m of models) scene.add(m.root);
  pipeline.precompile(...models.map((m) => m.root));
  releasePack();
  load.lap('models');
  const modelIds = new Set(models.map((m) => m.building.id));
  // contact shadows: soft darkening where walls, furniture and trunks meet the ground, baked into the ground map
  // (procedural buildings by their footprints, heroes by their collision proxies)
  // and the oil and tyre marks of roads and parking stalls
  void parkedCars<Stalls>().catch(() => null).then((parked) => bakeContactShadows(terrain.ground, {
    buildings: data.buildings.filter((b) => !modelIds.has(b.id)), heroes: models.map((m) => m.root),
    heights: data.heights, grid: data.meta.terrain, landscape: data.landscape, trees: data.trees,
    stains: roadStains(data.streets, parked),
  }));
  const procedural = new BuildingMeshes(data.buildings, (b) => modelIds.has(b.id));
  scene.add(procedural.mesh);
  pipeline.precompile(procedural.mesh);
  const parts = data.buildings.reduce((n, b) => n + b.parts.length, 0);
  boot.log('osm', `**${fmt(data.buildings.length)}** buildings, ${fmt(parts)} parts | heights from OSM and lidar`);
  for (const m of models) {
    const fixtures = lightHeroBuilding(m.root, m.building, terrain);
    if (fixtures) scene.add(fixtures);
    const b = m.building as typeof m.building & { hero?: { short?: string; metrics?: { tris?: number } } };
    // visual triangles only: the manifest's packed count, else LOD0 when resident, else the LOD1 shell
    // (never the shadow / collider proxies, which sit beside the levels)
    let tris = b.hero?.metrics?.tris ?? 0;
    if (!tris) {
      const levels = (m.root as THREE.LOD).levels ?? [];
      const showing = levels[0]?.object.children.length ? levels[0].object : levels[1]?.object ?? m.root;
      showing.traverse((o) => {
        const g = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh).geometry : null;
        if (g) tris += (g.index ? g.index.count : g.getAttribute('position').count) / 3;
      });
    }
    boot.log('model', `${b.hero?.short ?? (b.name || b.id)} | hand-built | **${fmt(Math.round(tris))}** tris`);
  }
  pipeline.setLampSite((x, z) => terrain.heightAt(x, -z), lampSolids(data));
  scene.add(doorLights(terrain));
  load.lap('buildings');
  const places = await placesPromise;
  const perf = new Perf({
    renderer, scene, camera, pipeline, params, ground: (x, y) => terrain.heightAt(x, y), load, layerGroups: [land.group],
    benchSegments: places.bench.segments,
  });
  const stress = await perf.addStress(models, data.streets, data.meta.halfSize);
  if (stress) {
    boot.log('stress', `${stress.buildings ? `**${stress.buildings}** × ${stress.source} (${fmt(stress.sourceTriangles)} tris)` : 'no buildings'} | ` +
      `**${fmt(stress.people)}** people${params.get('crowddraw') === 'mesh' ? ' (one mesh each)' : stress.people ? ' (crowd system: 64 m cells, 2 LODs)' : ''}`);
    load.lap('stress');
  }
  await boot.flush();

  const player = new Player(camera, document.body, terrain, scene);
  setVegetationFlight(() => player.fly);
  const modelMeshes: THREE.Mesh[] = [];
  for (const m of models) m.root.traverse((o) => { if ((o as THREE.Mesh).isMesh) modelMeshes.push(o as THREE.Mesh); });
  await bridges.ready; // the Pausch Bridge's screen joins its deck (and collider) and its lights the group
  player.collider = buildCollider([procedural.mesh, ...modelMeshes, ...land.colliders, ...bridges.colliders, ...railway.colliders]);
  load.lap('collider');
  // a flock crossing now and then, pigeons on the roof edges near the player (they take off when it comes close)
  const birds = installBirds({ scene, buildings: data.buildings, terrain, collider: () => player.collider });
  boot.log('physics', 'collision mesh built | terrain following on');
  // Start pose: ?place=<name> (public/data/places.json viewpoints) or the default spawn — on the Cut beside
  // Walking to the Sky, looking up at the walkers — with ?x=&y=&heading=&pitch=&alt= (m above ground, implies fly) on top.
  const start = await startPromise;
  player.spawn(start.x, start.y, start.heading);
  player.fly = params.has('fly') || start.alt != null;
  if (start.alt != null) player.feet.y += start.alt;
  if (start.pitch != null) camera.rotation.x = THREE.MathUtils.degToRad(start.pitch);
  if (params.has('nohud')) for (const id of ['hud', 'crosshair', 'wx-toggle']) { const el = document.getElementById(id); if (el) el.hidden = true; }

  // the local character + third-person camera (V toggles first person) and multiplayer, before the warm-up
  const social = await (await socialModule).startSocial({
    scene, camera, player, terrain, params, nameEntry: await nameEntryPromise, log: (tag, text) => boot.log(tag, text),
  });

  // web swing, buggies, the Fence, race mode: registered with the controller and compiled in the warm-up below
  const play = await (await playModule).startPlay({
    scene, camera, renderer, terrain, player, social, data: { trees: data.trees, streets: data.streets },
    log: (tag, text) => boot.log(tag, text),
    clearTraffic: (x, y, r) => (api.npc as import('./npc').NpcHandle | null | undefined)?.parts.cars?.clear?.(x, y, r),
  });

  pipeline.over = play.buggies.mirror.draw;
  addEventListener('cmusim:warmup', (e) => { if ((e as CustomEvent).detail?.phase === 'begin') play.buggies.mirror.warm(renderer); });

  // height-source debug view: its own chunk, loaded on ?debug or the first ` press (B spawns a buggy)
  let debug: DebugView | null = null;
  let debugLoading: Promise<DebugView> | null = null;
  const loadDebug = () => (debugLoading ??= import('./debug').then((m) => (debug = new m.DebugView(procedural, models))));
  if (DEV_TOOLS && params.has('debug')) (await loadDebug()).toggle(true);

  // weather: the live Open-Meteo answer may arrive after boot; update the line when it does
  const sep = (label: string) => label.replace(/^Weather:\s*/i, '').replace(/\s*·\s*/g, ' | ');
  const wx = boot.log('weather', env.live ? 'Open-Meteo | live sync for 40.4443 N, 79.9436 W | waiting' : `manual | ${sep(env.label)}`);
  if (env.live) {
    let tries = 0;
    const timer = setInterval(() => {
      const st = (atmosphere as unknown as { liveStatus?: string }).liveStatus;
      if (st === 'ok' || st === 'error' || ++tries > 40) {
        clearInterval(timer);
        wx.update(st === 'ok' ? `Open-Meteo | ${sep(env.label)}` : 'Open-Meteo unavailable | clear sky fallback');
      }
    }, 500);
  }

  await land.ready; // the low / medium tree chunk, so its meshes freeze and compile with the rest
  // static world: compose matrices once (atmosphere, player, perf/stress objects stay dynamic)
  const modelRoots = models.map((m) => m.root);
  const frozen = freezeStatic(scene, [terrain.mesh, procedural.mesh, bridges.group, railway.group, land.group, ...modelRoots]);
  // (a hero's LOD0 goes back to the GPU after a stream-out, so it keeps its arrays: far shells only)
  // (the procedural buildings keep theirs: the debug view draws them one by one, not from the merged buffers)
  releaseAttributes([bridges.group, railway.group, ...models.map((m) => (m.root as THREE.LOD).levels[1].object)]);
  pipeline.cull.add(scene.children.filter((o) => !o.matrixAutoUpdate && !o.userData.dynamic)); // flat, pre-culled walks
  pipeline.cull.batchAll(); // static meshes that share a material become one draw
  load.lap('freeze');

  // people and traffic (own chunk; docs/NPC.md): ?npc=off | <density 0..2>. Their data is made ready while the driver
  // compiles below; they come into the scene after the first frames
  const npcsWanted = params.get('npc') !== 'off' && (params.has('npc') || !(params.has('bench') || params.has('cinematic')));
  const npcLoading = npcsWanted ? import('./npc').then((m) => m.installNpcs({
    scene, camera, renderer, terrain, player, pipeline, buggies: play.buggies, race: play.race, get players() { return social.net?.players ?? null; },
  }, { params, data, start: new Promise<void>((res) => { readyWaiters.push({ n: 3, res }); }) })) : null;
  npcLoading?.catch((e) => console.warn('people and traffic failed to load', e));

  // compile every program now, for the real targets, so the first visible frame doesn't stall
  await boot.flush();
  const warmedBy = await warmUp(renderer, scene, camera, pipeline, player.feet);
  load.lap('compile');
  const programsAtReady = renderer.info.programs?.length ?? 0;
  boot.log('render', `${describePreset(pipeline, renderer)} | **${programsAtReady}** shaders compiled up front`);
  void warmedBy;
  void frozen;

  load.done();
  await player.ready; // the physics chunk: keyboard movement works on the first frame
  const bench = await perf.createBench();
  boot.ready();
  performance.mark('cm:ready');
  if (bench) boot.log('bench', `${bench.seconds.toFixed(0)} s camera path | ${params.get('weather')} ${params.get('time')} | results in window.cmusim.benchResult`);
  overlay.addEventListener('click', () => player.controls.lock());
  player.controls.addEventListener('lock', () => (overlay.hidden = true));
  // a panel that takes the mouse (weather, race lobby, full map, feedback) unlocks on purpose: not a pause
  player.controls.addEventListener('unlock', () => { if (panels.any()) { overlay.hidden = true; return; } overlay.hidden = false; boot.paused(); });
  panels.onAllClosed = () => {
    if (player.controls.isLocked) return;
    player.controls.lock();
    // refused without a user gesture (e.g. a panel closed by Esc): fall back to the pause screen, which re-locks on click
    setTimeout(() => { if (!player.controls.isLocked && !panels.any()) { overlay.hidden = false; boot.paused(); } }, 250);
  };
  addEventListener('keydown', (e) => {
    if (DEV_TOOLS && e.code === 'Backquote') void loadDebug().then((d) => d.toggle());
    // (not during a race run: no flying off the course)
    if (e.code === 'KeyF' && !play.race.busy) player.fly = !player.fly;
  });
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    pipeline.resize(innerWidth, innerHeight);
  });

  pose = () => {
    const s = player.getState(), x = player.feet.x, y = -player.feet.z, deg = THREE.MathUtils.radToDeg;
    return { x, y, heading: -deg(s.heading), pitch: deg(s.pitch), alt: player.fly ? player.feet.y - terrain.heightAt(x, y) : undefined };
  };

  // Expose a tiny API for automated screenshots / testing.
  const api: Record<string, unknown> = {
    player, avatar: social.me, net: social.net, play, swing: play.swing, buggies: play.buggies, fence: play.fence, race: play.race,
    /** systems the cinematic's own loop must still tick (src/cinematic/director.ts), and its real actors */
    frameHooks: [(dt: number) => play.update(dt)], cinematicActors: play.cinematicActors, players: social.net?.players ?? null, camera, scene, env, atmosphere, pipeline, landscape: land, birds, renderer, terrain, places, start,
    perf: perf.api(), bench, benchResult: null, benchResults: null, stress: perf.stress,
    /** the Graphics picker: graphics.choose('auto' | 'low' | …), graphics.state, graphics.debug() */
    graphics,
    /** renderer.info.programs.length when loading finished; firstFrameMs = duration of the first animation frame */
    programsAtReady, firstFrameMs: null as number | null, frozen, warmedBy,
    layers: () => perf.layers(),
    setLayer: (name: string, visible = false) => perf.setLayer(name, visible),
    /** resolves after `frames` rendered frames — for screenshot scripts */
    ready: (frames = 3) => new Promise<void>((res) => { readyWaiters.push({ n: frames, res }); }),
    teleport: (x: number, y: number, heading = 0, fly = false, z?: number) => {
      // out of the buggy / off the web first: a mode would put the player back where it was
      if (play.buggies.driving) play.buggies.exit();
      player.setMode(null);
      player.spawn(x, y, heading);
      player.fly = fly;
      if (z != null) player.feet.y = z;
      social.teleported();
    },
    look: (pitchDeg: number) => camera.rotation.set(THREE.MathUtils.degToRad(pitchDeg), camera.rotation.y, 0, 'YXZ'),
  };
  // cmusim.debug: the DebugView once loaded (null before); cmusim.loadDebug() loads it
  Object.defineProperty(api, 'debug', { get: () => debug, enumerable: true });
  api.loadDebug = loadDebug;
  (window as unknown as Record<string, unknown>).cmusim = api;
  // feedback tagging tool (own chunk, not in production): G / middle-click pins what is under the crosshair, L lists tags
  if (DEV_TOOLS) void import('./feedback').then((m) => m.installFeedback(api));
  // ?cinematic: scripted camera paths and capture (own chunk); it runs its own loop and actors (no local avatar)
  if (params.has('cinematic')) void import('./cinematic').then((m) => m.installCinematic(api)).then(() => social.me.avatar.object.removeFromParent());
  // ?train: a parked freight train on a short debug line (own chunk; src/train/debug.ts, not the real track)
  // the freight train on the real line through the Schenley Tunnel, on a loop (own chunk; src/train/line.ts)
  if (!params.has('cinematic') && !params.has('notrain')) void railwayData.then((d) => d && import('./train/line').then((m) => m.runTrainLine(api as never, d as never)));
  if (params.has('train')) void import('./train/debug').then((m) => m.installTrainDebug(api as never, params));
  // sit and watch: after a minute with no input (or N), a slow camera tour of campus (src/app/idle.ts; the tour is its
  // own chunk, src/idle). The player, avatar and multiplayer carry on standing where they are.
  const idle = installIdle({
    params, camera, player, rig: social.me.rig, terrain, places: places.viewpoints, heroes: heroManager(), crowns: play.crowns,
    eligible: () => overlay.hidden && player.controls.isLocked && !panels.any() && !document.hidden && !bench && !params.has('cinematic') &&
      player.modeId === 'walk' && !play.buggies.driving && !play.race.busy &&
      !(play.fence as { tool?: { equipped?: boolean } } | null)?.tool?.equipped,
    settled: () => player.state.grounded && Math.hypot(player.state.velocity.x, player.state.velocity.z) < 0.3,
  });
  api.idle = idle;
  // sound: made in the click that enters, its engine and recordings fetched after it (src/app/sound.ts)
  const sound = installSound({ app: Object.assign(api, { swing: play.swing }) as never, objects: data.landscape.objects, overlay, social });
  api.sound = sound;
  // corner minimap + full map (M), own chunk; other players come from api.players
  if (!bench) void import('./ui/minimap').then((m) => m.installMinimap(api, { railway: railwayData as never }));
  // the baked bounced light (own chunk and file, after the first frames; it fades in): ?bounce=off leaves it out
  if (params.get('bounce') !== 'off') {
    void new Promise<void>((res) => { readyWaiters.push({ n: 3, res }); }).then(() => import('./render/bounce'))
      .then((m) => { pipeline.bounce = new m.BounceLighting(renderer); }).catch((e) => console.warn('bounced light failed to load', e));
  }
  let npc: import('./npc').NpcHandle | null = null;
  void npcLoading?.then((h) => { npc = h; api.npc = h; }, () => { /* said above */ });
  if (bench) {
    overlay.hidden = true;
    void perf.runBench(api, () => { overlay.hidden = false; });
  }

  // HUD: an always-open controls strip that follows what you're doing (docs/CONTROLS.md). 4 Hz, DOM only on change.
  const k = (key: string, what: string) => `<kbd>${key}</kbd> ${what}`;
  const CONTROLS: Record<string, string[]> = {
    walk: [k('WASD', 'move'), k('Shift', 'run'), k('Space', 'jump'), k('Hold LMB', 'swing'), k('RMB', 'zip'), k('F', 'fly'),
      k('B', 'race car'), k('R', 'races'), k('V', 'camera'), k('M', 'map'), k('T', 'weather'), k('I', 'wardrobe'), k('N', 'watch'), k('U', 'mute')],
    fly: [k('WASD', 'move'), k('Space', 'up'), k('C', 'down'), k('Shift', 'fast'), k('F', 'land'), k('M', 'map'), k('T', 'weather')],
    swing: [k('Hold LMB', 'keep swinging'), k('Release', 'let go'), k('Space', 'boost'), k('RMB', 'zip'), k('WASD', 'steer')],
    drive: [k('A/D', 'steer'), k('W', 'drive'), k('S', 'brake'), k('Space', 'handbrake'), k('C', 'camera'), k('H', 'lights'), k('E', 'get out'), k('R', 'races')],
    street: [k('A/D', 'steer'), k('W', 'drive'), k('S', 'brake'), k('Space', 'handbrake'), k('E', 'back on the road'), k('C', 'camera'), k('H', 'lights'), k('R', 'lobby / leave'), k('M', 'map')],
    race: [k('A/D', 'steer'), k('S / Space', 'brake'), k('W', 'on the footfalls'), k('F', 'hand-off'), k('C', 'camera'), k('R', 'lobby / leave'), k('M', 'map')],
    spray: [k('Hold LMB', 'spray'), k('Wheel', 'nozzle'), k('1-9', 'colour'), k('P', 'put away'), k('WASD', 'move')],
  };
  let hudAt = 0, hudText = '', fpsFrames = 0, fpsSince = 0, fps = 0;
  const updateHud = (now: number) => {
    fpsFrames++;
    if (now < hudAt) return;
    if (fpsSince) fps = (fpsFrames * 1000) / (now - fpsSince);
    fpsSince = now; fpsFrames = 0;
    hudAt = now + 500;
    const mode = (play.fence as { tool?: { equipped?: boolean } } | null)?.tool?.equipped ? 'spray'
      : player.modeId === 'drive' ? (play.buggies.buggyRace ? 'race' : play.race.busy ? 'street' : 'drive')
      : player.modeId === 'swing' ? 'swing' : player.fly ? 'fly' : 'walk';
    const text = `<span class="hud-fps">${fps ? Math.round(fps) : '--'} fps</span><span class="hud-sep">|</span>` +
      (CONTROLS[mode] ?? CONTROLS.walk).join('<span class="hud-sep">|</span>');
    if (text !== hudText) { hudText = text; hud.innerHTML = text; }
  };

  // contact discs under the moving bodies near the camera: the player, other players (not while driving), buggies
  const contact = new ContactBodies(terrain.ground, (x, z) => terrain.heightAt(x, -z));
  const collectBodies = (add: ContactBodies['add']) => {
    const f = player.feet;
    if (player.modeId !== 'drive') add(f.x, f.y, f.z, 0.6, 0.42, true);
    const others = social.net?.players?.list();
    if (others) for (const o of others) if (o.state.mode !== 'drive') add(o.state.position.x, o.state.position.y, o.state.position.z, 0.6, 0.42);
    for (const b of play.buggies.buggies) { const q = b.visual.root.position; add(q.x, q.y, q.z, 1.7, 0.5); }
    play.booth?.contacts(add);
    npc?.parts.people?.contacts?.(add); // after the player's own: the nearest few win
  };

  const heroes = heroManager();
  const clock = new THREE.Clock();
  let firstFrame = true;
  const pacer = new FramePacer(renderer.getContext() as WebGL2RenderingContext);
  renderer.setAnimationLoop(() => {
    const f0 = performance.now();
    if (!pacer.ready(f0)) return; // the GPU is still busy with the last few: nothing advances, the next dt covers it
    perf.frameStart();
    const dt = clock.getDelta();
    const driven = perf.drive(dt);
    idle.frameStart(f0); // sit and watch: the player's own camera back for its update (or the idle check)
    if (!driven) player.update(dt);
    social.update(dt, !driven); // the avatar follows the controller (the rig places the camera in third person); multiplayer
    play.update(dt); // buggies (parked, remote), the spray can, race mode, other players' webs
    idle.frameCamera(dt); // sit and watch: the tour's camera for the streaming and the render below
    perf.update(dt);
    atmosphere.update(dt, camera.position);
    syncEnvUniforms(clock.elapsedTime);
    land.update(camera);
    contact.update(camera, collectBodies);
    birds.update(dt, camera);
    heroes.update(camera); // hero LOD0 streaming (every model root's userData.cmUpdate is this same call)
    npc?.update(dt);
    sound.update(dt);
    pipeline.update(dt, player.feet);
    debug?.update(camera);
    updateHud(f0);
    graphics.frame(f0, camera.position.x, camera.position.y, camera.position.z, camera.quaternion.x + 2 * camera.quaternion.y); // Auto's step-down and probe (+ ?slowframes)
    perf.gpuBegin();
    pipeline.render();
    perf.gpuEnd();
    pacer.submitted(f0);
    for (let i = readyWaiters.length - 1; i >= 0; i--) {
      if (--readyWaiters[i].n <= 0) { readyWaiters[i].res(); readyWaiters.splice(i, 1); }
    }
    perf.frameEnd();
    if (firstFrame) { firstFrame = false; api.firstFrameMs = Math.round(performance.now() - f0); }
  });
}

main().catch((e) => {
  console.error(e);
  boot.error(e.message);
});
