import * as THREE from 'three';
import { Atmosphere } from './atmosphere';
import { BuildingMeshes } from './buildings';
import { loadAll } from './data';
import { DebugView } from './debug';
import { buildLandscape } from './landscape';
import { loadModels } from './models';
import { env, syncEnvUniforms } from './env';
import { buildCollider, Player } from './player';
import { RenderPipeline } from './render/pipeline';
import { Terrain } from './terrain';

const readyWaiters: { n: number; res: () => void }[] = [];

const params = new URLSearchParams(location.search);
const status = document.getElementById('status')!;
const overlay = document.getElementById('overlay')!;
const hud = document.getElementById('hud')!;

async function main() {
  const canvas = document.getElementById('scene') as HTMLCanvasElement;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, stencil: false, powerPreference: 'high-performance' }); // AA happens in the post pipeline
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.1, 4000);

  status.textContent = 'Loading map data…';
  const data = await loadAll();
  // Atmosphere writes `env` (src/env.ts); the render pipeline reads it.
  const atmosphere = new Atmosphere({ scene, camera, renderer, origin: data.meta.origin, params });
  const pipeline = new RenderPipeline({ renderer, scene, camera });
  const surfaces = data.landscape.surfaces.map((s) => ({ ...s, cls: s.type }));
  const terrain = new Terrain(data.meta, data.heights, [...data.ground, ...surfaces], data.trees);
  scene.add(terrain.mesh);
  const land = buildLandscape(data.landscape, data.trees, terrain, data.streets);
  scene.add(land.group);

  status.textContent = 'Loading hand-built models…';
  const models = await loadModels(data.buildings);
  for (const m of models) scene.add(m.root);
  const modelIds = new Set(models.map((m) => m.building.id));
  const procedural = new BuildingMeshes(data.buildings, (b) => modelIds.has(b.id));
  scene.add(procedural.mesh);

  const player = new Player(camera, document.body, terrain);
  const modelMeshes: THREE.Mesh[] = [];
  for (const m of models) m.root.traverse((o) => { if ((o as THREE.Mesh).isMesh) modelMeshes.push(o as THREE.Mesh); });
  player.collider = buildCollider([procedural.mesh, ...modelMeshes, ...land.colliders]);
  // Spawn point / fixed viewpoint: ?x=&y=&heading=&pitch=&alt=(m above ground, implies fly)
  const sx = Number(params.get('x') ?? 0), sy = Number(params.get('y') ?? 0);
  player.spawn(sx, sy, Number(params.get('heading') ?? 20));
  player.fly = params.has('fly') || params.has('alt');
  if (params.has('alt')) player.feet.y += Number(params.get('alt'));
  if (params.has('pitch')) camera.rotation.x = THREE.MathUtils.degToRad(Number(params.get('pitch')));
  if (params.has('nohud')) for (const id of ['hud', 'crosshair', 'wx-toggle']) document.getElementById(id)!.hidden = true;

  const debug = new DebugView(procedural, models);
  if (params.has('debug')) debug.toggle(true);

  status.textContent = 'Click to start';
  overlay.addEventListener('click', () => player.controls.lock());
  player.controls.addEventListener('lock', () => (overlay.hidden = true));
  player.controls.addEventListener('unlock', () => (overlay.hidden = false));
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
  (window as unknown as Record<string, unknown>).cmusim = {
    player, camera, debug, scene, env, atmosphere, pipeline, landscape: land,
    /** resolves after `frames` rendered frames — for screenshot scripts */
    ready: (frames = 3) => new Promise<void>((res) => { readyWaiters.push({ n: frames, res }); }),
    teleport: (x: number, y: number, heading = 0, fly = false, z?: number) => {
      player.spawn(x, y, heading);
      player.fly = fly;
      if (z != null) player.feet.y = z;
    },
    look: (pitchDeg: number) => camera.rotation.set(THREE.MathUtils.degToRad(pitchDeg), camera.rotation.y, 0, 'YXZ'),
  };

  const clock = new THREE.Clock();
  renderer.setAnimationLoop(() => {
    const dt = clock.getDelta();
    player.update(dt);
    atmosphere.update(dt, camera.position);
    syncEnvUniforms(clock.elapsedTime);
    land.update(camera);
    pipeline.update(dt, player.feet);
    debug.update(camera);
    const [x, y, z] = player.local();
    hud.textContent = `E ${x.toFixed(1)}  N ${y.toFixed(1)}  elev ${(z + data.meta.elevOffset).toFixed(1)} m NAVD88` +
      `${player.fly ? '  [fly]' : ''}  ·  ${env.label}`;
    pipeline.render();
    for (let i = readyWaiters.length - 1; i >= 0; i--) {
      if (--readyWaiters[i].n <= 0) { readyWaiters[i].res(); readyWaiters.splice(i, 1); }
    }
  });
}

main().catch((e) => {
  console.error(e);
  status.textContent = `Error: ${e.message}`;
});
