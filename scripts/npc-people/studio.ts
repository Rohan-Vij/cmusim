// Dev only: the crowd's art on a plain floor. Open /scripts/npc-people/studio.html on a vite dev server; window.studio.shot(…)
// is what scripts/npc-people/look.mjs drives.
import * as THREE from 'three';
import { ACTIVITIES, type Activity } from '../../src/npc/types';
import * as H from '../../src/npc/people/harness';
import { PeopleRenderer } from '../../src/npc/people/render';
import type { Climate } from '../../src/npc/people/look';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
document.body.append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color('#aab4bd');
const sun = new THREE.DirectionalLight('#fff2dd', 3.2);
sun.position.set(6, 10, 8); sun.castShadow = true;
sun.shadow.camera.left = sun.shadow.camera.bottom = -12; sun.shadow.camera.right = sun.shadow.camera.top = 12; sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.layers.enable(3); sun.shadow.normalBias = 0.02;
scene.add(sun, sun.target, new THREE.HemisphereLight('#dfeaf6', '#8a7f70', 1.6));
const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#8d8a84', roughness: 1 }));
floor.receiveShadow = true;
scene.add(floor);
const camera = new THREE.PerspectiveCamera(30, innerWidth / innerHeight, 0.05, 1000);
let r: PeopleRenderer | null = null, s = H.emptyState(450), climate: Climate = { temp: 18, rain: false, snow: false, sunny: false };
let gaze: { x: number; y: number; z: number } | null = null;

type Who = { a: Activity; x: number; z: number; h?: number; look: number; v?: number };
const studio = {
  ACTIVITIES, H, THREE, scene, camera, renderer,
  get crowd() { return r; }, get state() { return s; },
  async set(who: Who[], c?: Partial<Climate>, look?: typeof gaze) {
    r?.dispose();
    s = H.emptyState(450);
    climate = { temp: 18, rain: false, snow: false, sunny: false, ...c };
    gaze = look ?? null;
    r = await PeopleRenderer.create({ state: s, camera, renderer, climate: () => climate, player: () => gaze ?? { x: 0, y: 900, z: 0 } });
    for (const w of who) H.put(s, w.a, w.x, 0, w.z, w.h ?? Math.PI, w.look, w.v ?? 0);
    scene.add(r.group);
  },
  view(px: number, py: number, pz: number, tx: number, ty: number, tz: number, fov = 30) {
    camera.position.set(px, py, pz); camera.fov = fov; camera.updateProjectionMatrix(); camera.lookAt(tx, ty, tz); camera.updateMatrixWorld();
  },
  /** run the clock without moving anybody (walkers walk on the spot), or moving */
  run(seconds: number, move = false) {
    for (let t = 0; t < seconds; t += 1 / 60) { if (move) H.step(s, 1 / 60); else for (let i = 0; i < s.count; i++) s.since[i] += 1 / 60; r!.update(1 / 60); }
    renderer.render(scene, camera);
  },
};
(window as unknown as { studio: typeof studio }).studio = studio;
