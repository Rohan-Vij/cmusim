/**
 * Carnegie Mellon Racing's recruiting booth on the Cut (its own chunk; src/app/play.ts installs it): a pop-up canopy, a table, a
 * sign with the club's join address and its QR code, and the race car on show. Near the table E (on touch: the JOIN button)
 * opens a panel with a link to the club's join page.
 *
 * - place.ts:    where it stands (one constant), the address, the reach of the prompt
 * - geometry.ts: everything as one mesh; its shadow and collision stand-ins
 * - art.ts:      all the lettering and the QR code (qr.ts) on one canvas
 * - car.ts:      the race car's model as scenery
 * - panel.ts:    the panel
 *
 * Draws: 1 (booth) + 2 (car) and 1 shadow caster; beyond FAR nothing. One program of its own, compiled by the loader's warm-up.
 */
import * as THREE from 'three';
import { SHADOW_PROXY_LAYER } from '../heroes/conventions';
import { finalizeMaterial } from '../render/materials';
import { panels } from '../ui/panels';
import type { BuggyVisual } from '../vehicles/model';
import { boothArt } from './art';
import { showCar } from './car';
import { boothGeometry, boothShadow, boothSolids, LAMP_Y } from './geometry';
import { BoothPanel } from './panel';
import { BOOTH, boothDistance, CAR, LANE, REACH, TABLE, toLocal } from './place';

/** nothing of the booth, or of the car, is drawn from farther than this (m) */
const FAR = 260, FAR_CAR = 130;
const DEG = Math.PI / 180;

export interface BoothApp {
  scene: THREE.Scene;
  camera: THREE.Camera;
  terrain: { heightAt(x: number, y: number): number };
  player: {
    collider?: unknown;
    readonly feet: THREE.Vector3;
    readonly fly: boolean;
    readonly modeId: string;
    readonly controls: { isLocked: boolean; unlock(): void };
  };
}

export interface BoothOptions {
  /** a new race car to put on show (null: none) */
  car?: BuggyVisual | null;
  /** something else has the player's hands (a car to get into, the spray can): no prompt, and E is not ours */
  busy?: () => boolean;
  /** put a race car ahead of a point, looking along yaw (three.js); null: no room */
  drive?: (pos: { x: number; z: number }, yaw: number) => { body: { pos: { x: number; z: number } } } | null;
}

export interface BoothHandle {
  readonly panel: BoothPanel;
  /** E would open the panel now (touch: the JOIN button shows) */
  near(): boolean;
  update(): void;
  /** soft dark ground under the table and the car, near the camera (ContactBodies, src/landscape/contact.ts) */
  contacts(add: (x: number, y: number, z: number, radius: number, a: number) => void): void;
  dispose(): void;
}

/** The race car's own weather and lamps, less of the weather under the canopy, and a glow after dark. */
function boothMaterial(map: THREE.Texture): THREE.MeshStandardMaterial {
  const mat = finalizeMaterial(new THREE.MeshStandardMaterial({ map, vertexColors: true, roughness: 0.72, metalness: 0, name: 'cmr-booth' }), 'emissive');
  const base = mat.onBeforeCompile, key = mat.customProgramCacheKey.bind(mat);
  mat.onBeforeCompile = (s, r) => {
    base.call(mat, s, r);
    const swap = (src: string, from: string, to: string) => {
      if (!src.includes(from)) console.warn(`cmr-booth: no "${from}" in the shader`);
      return src.replace(from, to);
    };
    s.vertexShader = swap(swap(s.vertexShader, '#include <common>', '#include <common>\nattribute vec2 booth;\nvarying vec2 vBooth;'),
      '#include <begin_vertex>', '#include <begin_vertex>\nvBooth = booth;');
    let f = swap(s.fragmentShader, '#include <common>', '#include <common>\nvarying vec2 vBooth;');
    f = swap(f, 'wetV = uWetness', 'wetV = vBooth.x * uWetness');
    f = swap(f, 'cov = uSnow * 1.35', 'cov = uSnow * 1.35 - 6.0 * ( 1.0 - vBooth.x )');
    s.fragmentShader = swap(f, 'totalEmissiveRadiance += cmEmit;', 'totalEmissiveRadiance += cmEmit + diffuseColor.rgb * vBooth.y;');
  };
  mat.customProgramCacheKey = () => `${key()}|cmr-booth`;
  return mat;
}

/** frozen, and gone beyond `far` */
function distant(name: string, far: number, child: THREE.Object3D): THREE.LOD {
  const lod = new THREE.LOD();
  lod.name = name;
  lod.addLevel(child, 0);
  lod.addLevel(new THREE.Object3D(), far);
  return lod;
}

export function installBooth(app: BoothApp, opts: BoothOptions = {}): BoothHandle {
  const t0 = performance.now();
  const { scene, terrain, player } = app;
  const y0 = terrain.heightAt(BOOTH.x, BOOTH.y);

  const map = boothArt(), mat = boothMaterial(map);
  const mesh = new THREE.Mesh(boothGeometry(), mat);
  mesh.name = 'cmr-booth:all';
  mesh.receiveShadow = true;
  const booth = distant('cmr-booth', FAR, new THREE.Group().add(mesh));
  booth.position.set(BOOTH.x, y0, -BOOTH.y);
  booth.rotation.y = -BOOTH.heading * DEG;
  // the lamp under the canopy: into the baked lamp field, no light of its own
  booth.userData.lightPoints = [new THREE.Vector3(BOOTH.x, y0 + LAMP_Y, -BOOTH.y)];
  booth.userData.lampKind = 'porch';
  const roots: THREE.LOD[] = [booth];

  let carUp: number | null = null;
  if (opts.car) {
    const car = distant('cmr-booth:car', FAR_CAR, showCar(opts.car)), [x, y] = toLocal(CAR.x, CAR.z), h = (BOOTH.heading + CAR.turn) * DEG;
    // on its four wheels: level with the lawn along and across it
    const at = (f: number, r: number) => terrain.heightAt(x + Math.sin(h) * f + Math.cos(h) * r, y + Math.cos(h) * f - Math.sin(h) * r);
    const f = 0.78, r = 0.6, fl = at(f, -r), fr = at(f, r), bl = at(-f, -r), br = at(-f, r), mid = (fl + fr + bl + br) / 4;
    car.position.set(x, mid, -y);
    car.rotation.set(Math.atan2((fl + fr - bl - br) / 2, 2 * f), -h, Math.atan2((fr + br - fl - bl) / 2, 2 * r), 'YXZ');
    carUp = mid - y0;
    roots.push(car);
  }

  // one plain caster for all of it, on the layer only the sun's shadow camera sees
  const caster = new THREE.Mesh(boothShadow(carUp), new THREE.MeshBasicMaterial());
  caster.name = 'cmr-booth:shadow';
  caster.layers.set(SHADOW_PROXY_LAYER);
  caster.castShadow = true;
  booth.levels[0].object.add(caster);
  const solids = new THREE.Mesh(boothSolids(carUp));
  solids.name = 'cmr-booth:solids';
  solids.visible = false; // never drawn; a body of its own in the player's ColliderSet
  booth.add(solids);
  for (const root of roots) {
    root.traverse((o) => { o.userData.collider = false; o.userData.noBatch = true; });
    scene.add(root);
    root.updateMatrixWorld(true);
    root.traverse((o) => { o.updateMatrix(); o.matrixAutoUpdate = false; });
  }
  solids.userData.collider = true;
  const col = (player as { collider?: { add?: (id: string, m: THREE.Mesh[], o?: { sync?: boolean }) => Promise<void> } }).collider;
  void col?.add?.('cmr-booth', [solids], { sync: true });

  const table = toLocal(TABLE.x, TABLE.z), showing = toLocal(CAR.x, CAR.z);

  // ---- the prompt and the panel
  // on the walk (the lawn takes no cars), and the player turns to it
  const drive = () => {
    for (const side of [1, -1]) {
      const [x, y] = toLocal(LANE.x * side, LANE.z), car = opts.drive?.({ x, z: -y }, (90 * side - BOOTH.heading) * DEG);
      if (!car) continue;
      app.camera.rotation.set(-0.15, Math.atan2(player.feet.x - car.body.pos.x, player.feet.z - car.body.pos.z), 0, 'YXZ');
      return;
    }
  };
  const panel = new BoothPanel({ controls: player.controls, drive });
  const hint = document.createElement('div');
  hint.id = 'cmr-booth-hint';
  hint.className = 'ui-panel ui-toast';
  hint.innerHTML = '<kbd>E</kbd> join Carnegie Mellon Racing';
  hint.hidden = true;
  document.body.appendChild(hint);
  const near = () => player.controls.isLocked && !panels.any() && player.modeId === 'walk' && !player.fly &&
    boothDistance(player.feet.x, -player.feet.z) < REACH && Math.abs(player.feet.y - y0) < 1.5 && !opts.busy?.();
  // ahead of the vehicles' own E (window, bubble), which would say there is nothing to drive
  const onKey = (e: KeyboardEvent) => {
    if (e.code !== 'KeyE' || e.repeat || e.ctrlKey || e.metaKey || e.altKey || !near()) return;
    e.stopImmediatePropagation();
    panel.open();
    hint.hidden = true;
  };
  addEventListener('keydown', onKey, true);

  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'booth', id: 'cmr-booth' } }));
  performance.measure?.('cm:booth', { start: t0, end: performance.now() });
  return {
    panel, near,
    update() {
      const show = near();
      if (hint.hidden === show) hint.hidden = !show;
    },
    contacts(add) {
      add(table[0], y0, -table[1], 1.05, 0.5);
      if (carUp !== null) add(showing[0], y0 + carUp, -showing[1], 1.5, 0.6);
    },
    dispose() {
      removeEventListener('keydown', onKey, true);
      hint.remove();
      panel.dispose();
      for (const r of roots) r.removeFromParent();
      mesh.geometry.dispose(); caster.geometry.dispose(); solids.geometry.dispose();
      mat.dispose(); map.dispose();
    },
  };
}
