import * as THREE from 'three';
import { Atmosphere } from './atmosphere';
import { buildBridges } from './bridges';
import { BuildingMeshes } from './buildings';
import { loadAll } from './data';
import { DebugView } from './debug';
import { buildLandscape } from './landscape';
import { loadModels } from './models';
import { env, syncEnvUniforms } from './env';
import { applyBenchDefaults, LoadTimer, Perf } from './perf';
import { buildCollider, Player } from './player';
import { lightHeroBuilding } from './render/archLighting';
import { RenderPipeline } from './render/pipeline';
import { Terrain } from './terrain';
import { fmt, LoadingScreen, seasonLabel } from './ui/loading';

const readyWaiters: { n: number; res: () => void }[] = [];

applyBenchDefaults(); // ?bench pins weather/time/date in the URL before anything reads it
const params = new URLSearchParams(location.search);
const load = new LoadTimer();
const boot = new LoadingScreen();
const overlay = boot.overlay;
const hud = document.getElementById('hud')!;

async function main() {
  const canvas = document.getElementById('scene') as HTMLCanvasElement;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, stencil: false, powerPreference: 'high-performance' }); // AA happens in the post pipeline
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.1, 4000);

  boot.log('cmusim', 'boot | Carnegie Mellon University | Pittsburgh, PA');
  await boot.flush();
  const data = await loadAll();
  load.lap('data');
  const t = data.meta.terrain;
  boot.log('lidar', `${data.meta.lidar} | USGS 3DEP 2024, QL1`);
  boot.log('terrain', `${t.nx} × ${t.ny} @ ${t.cell} m | origin ${(data.meta.elevOffset).toFixed(1)} m NAVD88`);
  await boot.flush();
  // Atmosphere writes `env` (src/env.ts); the render pipeline reads it.
  const atmosphere = new Atmosphere({ scene, camera, renderer, origin: data.meta.origin, params });
  const pipeline = new RenderPipeline({ renderer, scene, camera });
  const surfaces = data.landscape.surfaces.map((s) => ({ ...s, cls: s.type }));
  const terrain = new Terrain(data.meta, data.heights, [...data.ground, ...surfaces], data.trees);
  scene.add(terrain.mesh);
  load.lap('terrain');
  const s = data.streets;
  boot.log('streets', `**${fmt(s.roads.length)}** roads, ${fmt(s.markings.length)} markings, ${fmt(s.crosswalks.length)} crosswalks, ${fmt(s.curbs.length)} curbs`);
  await boot.flush();
  const land = buildLandscape(data.landscape, data.trees, terrain, data.streets);
  scene.add(land.group);
  load.lap('landscape');
  const bridges = buildBridges(data.bridges, terrain);
  scene.add(bridges.group);
  load.lap('bridges');
  if (data.bridges.length) boot.log('bridges', `${data.bridges.length} decks | ${data.bridges.filter((b) => b.name).map((b) => b.name).filter((n, i, a) => a.indexOf(n) === i).join(', ')}`);
  const species = new Set(data.trees.map((tr) => tr.species).filter(Boolean)).size;
  boot.log('trees', `**${fmt(data.trees.length)}** placed | ${species ? `${species} species named | ` : ''}season: ${seasonLabel(env.time)}`);
  boot.log('land', `${data.landscape.areas.length} landscaped areas | ${fmt(data.landscape.objects.length)} site objects`);
  await boot.flush();

  const models = await loadModels(data.buildings);
  for (const m of models) scene.add(m.root);
  load.lap('models');
  const modelIds = new Set(models.map((m) => m.building.id));
  const procedural = new BuildingMeshes(data.buildings, (b) => modelIds.has(b.id));
  scene.add(procedural.mesh);
  const parts = data.buildings.reduce((n, b) => n + b.parts.length, 0);
  boot.log('osm', `**${fmt(data.buildings.length)}** buildings, ${fmt(parts)} parts | heights from OSM and lidar`);
  for (const m of models) {
    const fixtures = lightHeroBuilding(m.root, m.building, terrain);
    if (fixtures) scene.add(fixtures);
    let tris = 0;
    m.root.traverse((o) => {
      const g = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh).geometry : null;
      if (g) tris += (g.index ? g.index.count : g.getAttribute('position').count) / 3;
    });
    const name = (m.building.name || m.building.id).replace(/ School of Business$/, '');
    boot.log('model', `${name} | hand-built | **${fmt(Math.round(tris))}** tris`);
  }
  load.lap('buildings');
  const perf = new Perf({ renderer, scene, camera, pipeline, params, ground: (x, y) => terrain.heightAt(x, y), load, layerGroups: [land.group] });
  const stress = perf.addStress(models, data.streets, data.meta.halfSize);
  if (stress) {
    boot.log('stress', `${stress.buildings ? `**${stress.buildings}** × ${stress.source} (${fmt(stress.sourceTriangles)} tris)` : 'no buildings'} | ` +
      `**${fmt(stress.crowd)}** placeholder people${params.get('crowddraw') === 'mesh' ? ' (one mesh each)' : ' (instanced)'}`);
    load.lap('stress');
  }
  await boot.flush();

  const player = new Player(camera, document.body, terrain);
  const modelMeshes: THREE.Mesh[] = [];
  for (const m of models) m.root.traverse((o) => { if ((o as THREE.Mesh).isMesh) modelMeshes.push(o as THREE.Mesh); });
  player.collider = buildCollider([procedural.mesh, ...modelMeshes, ...land.colliders, ...bridges.colliders]);
  load.lap('collider');
  boot.log('physics', 'collision mesh built | terrain following on');
  // Spawn point / fixed viewpoint: ?x=&y=&heading=&pitch=&alt=(m above ground, implies fly)
  // Default spawn: south sidewalk of Forbes Ave, facing the Tepper Building's Forbes front and the
  // Coulter Welcome Center pavilion (x −17…0, y −37…−23) across the street.
  const SPAWN = { x: -6, y: -59, heading: 8, pitch: 7 };
  const sx = Number(params.get('x') ?? SPAWN.x), sy = Number(params.get('y') ?? SPAWN.y);
  player.spawn(sx, sy, Number(params.get('heading') ?? SPAWN.heading));
  player.fly = params.has('fly') || params.has('alt');
  if (params.has('alt')) player.feet.y += Number(params.get('alt'));
  const pitch = params.get('pitch') ?? (params.has('x') ? null : String(SPAWN.pitch));
  if (pitch != null) camera.rotation.x = THREE.MathUtils.degToRad(Number(pitch));
  if (params.has('nohud')) for (const id of ['hud', 'crosshair', 'wx-toggle']) document.getElementById(id)!.hidden = true;

  const debug = new DebugView(procedural, models);
  if (params.has('debug')) debug.toggle(true);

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
  // compile shaders now so the first walking frames don't stutter
  await boot.flush();
  await renderer.compileAsync(scene, camera).catch(() => {});
  load.lap('compile');
  boot.log('render', `GTAO, bloom, cascaded shadows | quality ${pipeline.quality} | **${renderer.info.programs?.length ?? 0}** shaders`);

  load.done();
  const bench = perf.createBench();
  boot.ready();
  if (bench) boot.log('bench', `${bench.seconds.toFixed(0)} s camera path | ${params.get('weather')} ${params.get('time')} | results in window.cmusim.benchResult`);
  overlay.addEventListener('click', () => player.controls.lock());
  player.controls.addEventListener('lock', () => (overlay.hidden = true));
  player.controls.addEventListener('unlock', () => { overlay.hidden = false; boot.paused(); });
  addEventListener('keydown', (e) => {
    if (e.code === 'KeyB') debug.toggle();
    if (e.code === 'KeyF') player.fly = !player.fly;
  });
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    pipeline.resize(innerWidth, innerHeight);
  });

  // Expose a tiny API for automated screenshots / testing.
  const api: Record<string, unknown> = {
    player, camera, debug, scene, env, atmosphere, pipeline, landscape: land, renderer, terrain,
    perf: perf.api(), bench, benchResult: null, benchResults: null, stress: perf.stress,
    layers: () => perf.layers(),
    setLayer: (name: string, visible = false) => perf.setLayer(name, visible),
    /** resolves after `frames` rendered frames — for screenshot scripts */
    ready: (frames = 3) => new Promise<void>((res) => { readyWaiters.push({ n: frames, res }); }),
    teleport: (x: number, y: number, heading = 0, fly = false, z?: number) => {
      player.spawn(x, y, heading);
      player.fly = fly;
      if (z != null) player.feet.y = z;
    },
    look: (pitchDeg: number) => camera.rotation.set(THREE.MathUtils.degToRad(pitchDeg), camera.rotation.y, 0, 'YXZ'),
  };
  (window as unknown as Record<string, unknown>).cmusim = api;
  if (bench) {
    overlay.hidden = true;
    void perf.runBench(api, () => { overlay.hidden = false; });
  }

  const clock = new THREE.Clock();
  renderer.setAnimationLoop(() => {
    perf.frameStart();
    const dt = clock.getDelta();
    if (!perf.drive(dt)) player.update(dt);
    perf.update(dt);
    atmosphere.update(dt, camera.position);
    syncEnvUniforms(clock.elapsedTime);
    land.update(camera);
    pipeline.update(dt, player.feet);
    debug.update(camera);
    const [x, y, z] = player.local();
    hud.textContent = `E ${x.toFixed(1)}  N ${y.toFixed(1)}  elev ${(z + data.meta.elevOffset).toFixed(1)} m NAVD88` +
      `${player.fly ? '  [fly]' : ''}  |  ${env.label.replace(/\s*·\s*/g, ' | ')}`;
    perf.gpuBegin();
    pipeline.render();
    perf.gpuEnd();
    for (let i = readyWaiters.length - 1; i >= 0; i--) {
      if (--readyWaiters[i].n <= 0) { readyWaiters[i].res(); readyWaiters.splice(i, 1); }
    }
    perf.frameEnd();
  });
}

main().catch((e) => {
  console.error(e);
  boot.error(e.message);
});
