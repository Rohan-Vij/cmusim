import * as THREE from 'three';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { BuildingMeshes } from './buildings';
import { loadAll } from './data';
import { DebugView } from './debug';
import { buildLandscape } from './landscape';
import { loadModels } from './models';
import { buildCollider, Player } from './player';
import { Terrain } from './terrain';

const params = new URLSearchParams(location.search);
const status = document.getElementById('status')!;
const overlay = document.getElementById('overlay')!;
const hud = document.getElementById('hud')!;

async function main() {
  const canvas = document.getElementById('scene') as HTMLCanvasElement;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.9;

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0xbfd2e0, 250, 900);
  const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.1, 4000);

  // Sky + sun (afternoon sun from the south-west)
  const sky = new Sky();
  sky.scale.setScalar(1500); // must stay inside the camera far plane (box corners at √3·scale)
  const sunDir = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(50), THREE.MathUtils.degToRad(215));
  const u = sky.material.uniforms;
  u.turbidity.value = 4; u.rayleigh.value = 1.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.8;
  u.sunPosition.value.copy(sunDir);
  scene.add(sky);
  scene.add(new THREE.HemisphereLight(0xdfeaf5, 0x6d6450, 1.3));
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  const sc = sun.shadow.camera;
  sc.left = sc.bottom = -180; sc.right = sc.top = 180; sc.near = 1; sc.far = 900;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.4;
  scene.add(sun, sun.target);

  status.textContent = 'Loading map data…';
  const data = await loadAll();
  const surfaces = data.landscape.surfaces.map((s) => ({ cls: s.type, rings: s.rings }));
  const terrain = new Terrain(data.meta, data.heights, [...data.ground, ...surfaces]);
  scene.add(terrain.mesh);
  const land = buildLandscape(data.landscape, data.trees, terrain);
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
  if (params.has('nohud')) for (const id of ['hud', 'crosshair']) document.getElementById(id)!.hidden = true;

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
    renderer.setSize(innerWidth, innerHeight);
  });

  // Expose a tiny API for automated screenshots / testing.
  (window as unknown as Record<string, unknown>).cmusim = {
    player, camera, debug, scene,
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
    // keep the shadow frustum centred on the player
    sun.target.position.copy(player.feet);
    sun.position.copy(player.feet).addScaledVector(sunDir, 400);
    debug.update(camera);
    const [x, y, z] = player.local();
    hud.textContent = `E ${x.toFixed(1)}  N ${y.toFixed(1)}  elev ${(z + data.meta.elevOffset).toFixed(1)} m NAVD88${player.fly ? '  [fly]' : ''}`;
    renderer.render(scene, camera);
  });
}

main().catch((e) => {
  console.error(e);
  status.textContent = `Error: ${e.message}`;
});
