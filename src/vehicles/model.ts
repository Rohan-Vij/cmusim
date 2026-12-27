/**
 * Buggy models: loads public/models/vehicles/buggy_<id>.glb (built by blender/vehicles/build_buggies.py) once
 * per variant, swaps its materials for three shared ones (paint and rubber share one program, glass is the
 * other), and hands out BuggyVisual instances that share the geometry. Until a glb arrives (or if it fails)
 * a visual shows a procedural stand-in lofted from the same section function, so spawning never waits.
 *
 * glb nodes (see build_buggies.py): BODY, WINDSHIELD, DRIVER (helmet, shown while someone drives) and
 * FLAP_* (the race car's moving wing elements) and WHEEL_* with the origin on the axle: rotation.x spins, rotation.y steers.
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { finalizeMaterial } from '../render/materials';
import type { BuggyBody } from './physics';
import { RaceCarLive } from './raceCarLive';
import { buggySpec, type BuggySpec } from './specs';

let mats: { paint: THREE.MeshStandardMaterial; rubber: THREE.MeshStandardMaterial; glass: THREE.MeshStandardMaterial } | null = null;

/** The shared buggy materials (created on first use). */
export function buggyMaterials() {
  if (mats) return mats;
  const paint = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.3, metalness: 0.05 });
  paint.name = 'BuggyPaint';
  const rubber = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, metalness: 0 });
  rubber.name = 'BuggyRubber';
  const glass = new THREE.MeshStandardMaterial({ color: '#0d141b', roughness: 0.05, metalness: 0, transparent: true, opacity: 0.55, depthWrite: false });
  glass.name = 'BuggyGlass';
  // 'emissive' kind with no emission = plain PBR + weather (no world-space grime that would swim on a moving body)
  mats = { paint: finalizeMaterial(paint, 'emissive'), rubber: finalizeMaterial(rubber, 'emissive'), glass: finalizeMaterial(glass, 'glass') };
  return mats;
}

export class BuggyModels {
  private readonly loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  private readonly templates = new Map<string, THREE.Object3D>();
  private readonly pending = new Map<string, Promise<THREE.Object3D | null>>();

  constructor(readonly baseUrl = `${import.meta.env?.BASE_URL ?? '/'}models/vehicles/`) {}

  /** the loaded template for a variant, or null while loading / after a failure */
  template(id: string): THREE.Object3D | null { return this.templates.get(id) ?? null; }

  load(id: string): Promise<THREE.Object3D | null> {
    let p = this.pending.get(id);
    if (!p) {
      p = this.loader.loadAsync(`${this.baseUrl}buggy_${id}.glb`).then((gltf) => {
        const root = gltf.scene;
        prepareTemplate(root);
        this.templates.set(id, root);
        return root;
      }).catch((e) => {
        console.warn(`[vehicles] buggy_${id}.glb failed to load; using the procedural stand-in`, e);
        return null;
      });
      this.pending.set(id, p);
    }
    return p;
  }

  /** A new visual for a variant; it upgrades itself to the glb when that arrives. */
  create(id: string): BuggyVisual {
    const spec = buggySpec(id);
    const vis = new BuggyVisual(spec);
    const t = this.templates.get(spec.id);
    if (t) vis.setModel(t.clone(true));
    else {
      vis.setModel(fallbackModel(spec));
      void this.load(spec.id).then((tpl) => { if (tpl && !vis.disposed) vis.setModel(tpl.clone(true)); });
    }
    return vis;
  }
}

/** Replace the glb's materials with the shared ones and set shadow flags. */
function prepareTemplate(root: THREE.Object3D) {
  const m = buggyMaterials();
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const name = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material)?.name ?? '';
    mesh.material = /glass/i.test(name) ? m.glass : /rubber/i.test(name) ? m.rubber : m.paint;
    const body = /^(BODY|FLAP_R)/.test(mesh.name) || /^BODY/.test(mesh.parent?.name ?? '');
    mesh.castShadow = body;                       // C2: wheels, helmet and screen are tiny
    mesh.receiveShadow = true;
    mesh.userData.collider = false;
  });
}

/** the race car's wing flaps (glb nodes, hinged at the leading edge): turned back this far when open, and forward as an air brake (rad) */
const FLAPS: Record<string, [open: number, brake: number]> = { FLAP_R1: [0.72, -0.3], FLAP_R2: [0.95, -0.35], FLAP_F1: [0.5, -0.3], FLAP_F2: [0.28, -0.2] };

export class BuggyVisual {
  readonly root = new THREE.Group();
  readonly spec: BuggySpec;
  disposed = false;
  /** the race car's lamps, steering wheel and dash */
  readonly live: RaceCarLive | null;
  private wheels: { node: THREE.Object3D; index: number; steer: boolean; y: number }[] = [];
  private driver: THREE.Object3D | null = null;
  private flaps: { node: THREE.Object3D; open: number; brake: number }[] = [];
  private occupied = false;
  private model: THREE.Object3D | null = null;

  constructor(spec: BuggySpec) {
    this.spec = spec;
    this.root.name = `vehicle:buggy:${spec.id}`;
    this.root.userData.dynamic = true;       // C5
    this.root.userData.collider = false;
    this.live = spec.live ? new RaceCarLive(buggyMaterials().paint) : null;
    if (this.live) this.root.add(this.live.group);
  }

  setModel(model: THREE.Object3D) {
    if (this.model) this.root.remove(this.model);
    this.model = model;
    this.root.add(model);
    this.wheels = [];
    this.driver = null;
    this.flaps = [];
    model.traverse((o) => {
      const base = o.name.replace(/[._]\d+$/, '');
      const i = this.spec.wheels.findIndex((w) => w.name === base);
      if (i >= 0 && !this.wheels.some((w) => w.index === i)) this.wheels.push({ node: o, index: i, steer: this.spec.wheels[i].steer, y: o.position.y });
      if (base === 'DRIVER') this.driver = o;
      const f = FLAPS[base];
      if (f) this.flaps.push({ node: o, open: f[0], brake: f[1] });
      o.userData.dynamic = true;
    });
    for (const w of this.wheels) w.node.rotation.order = 'YXZ';
    this.setOccupied(this.occupied);
  }

  setOccupied(on: boolean) {
    this.occupied = on;
    if (this.driver) this.driver.visible = on;
    this.live?.setOccupied(on);
  }

  sync(body: BuggyBody) {
    this.root.position.copy(body.pos);
    this.root.quaternion.copy(body.quaternion);
    for (const w of this.wheels) {
      w.node.rotation.x = -body.spin[w.index];
      if (this.spec.ride) w.node.position.y = w.y + body.travel[w.index];
      w.node.rotation.y = w.steer ? -body.steer : 0;
    }
    for (const f of this.flaps) f.node.rotation.x = body.flap > 0 ? body.flap * f.open : -body.flap * f.brake;
    this.live?.update(body);
  }

  dispose() {
    this.disposed = true;
    this.live?.dispose();
    this.root.removeFromParent();
  }
}

// ------------------------------------------------------------------------------------------------ stand-in
const fallbackGeo = new Map<string, { shell: THREE.BufferGeometry; wheel: THREE.BufferGeometry; helmet: THREE.BufferGeometry }>();

/** A coarse procedural buggy from the spec (shell loft in the base colour with the stripe, three wheels, helmet). */
export function fallbackModel(spec: BuggySpec): THREE.Object3D {
  let g = fallbackGeo.get(spec.id);
  if (!g) {
    g = { shell: shellGeometry(spec), wheel: wheelGeometry(spec), helmet: new THREE.SphereGeometry(0.11, 10, 7) };
    const col = new THREE.Color(spec.livery.helmet);
    const n = g.helmet.getAttribute('position').count;
    const c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) col.toArray(c, i * 3);
    g.helmet.setAttribute('color', new THREE.BufferAttribute(c, 3));
    fallbackGeo.set(spec.id, g);
  }
  const m = buggyMaterials();
  const root = new THREE.Group();
  root.name = `BUGGY_${spec.id.toUpperCase()}`;
  const body = new THREE.Mesh(g.shell, m.paint);
  body.name = 'BODY';
  body.castShadow = true;
  body.receiveShadow = true;
  root.add(body);
  for (const w of spec.wheels) {
    const wheel = new THREE.Mesh(g.wheel, m.rubber);
    wheel.name = w.name;
    wheel.position.set(w.x, spec.wheelRadius, -w.fwd);
    root.add(wheel);
  }
  const sw = spec.windshield;
  const s = sw[0] + 0.62 * (sw[1] - sw[0]);
  const sec = spec.section(s);
  const helmet = new THREE.Mesh(g.helmet, m.paint);
  helmet.name = 'DRIVER';
  helmet.position.set(0, sec.zc + sec.up - 0.1, -spec.length * (0.5 - s));
  root.add(helmet);
  root.traverse((o) => { o.userData.collider = false; });
  return root;
}

function shellGeometry(spec: BuggySpec): THREE.BufferGeometry {
  const R = 28, S = 18;
  const pos: number[] = [], col: number[] = [], idx: number[] = [];
  const base = new THREE.Color(spec.livery.base), stripe = new THREE.Color(spec.livery.stripe), dark = new THREE.Color('#1a1b1e');
  const ring = (s: number, th: number) => {
    const sec = spec.section(s);
    const c = Math.cos(th), sn = Math.sin(th);
    const e = 2 / (sn >= 0 ? 2.6 : 4);
    const x = sec.hw * Math.sign(c) * Math.abs(c) ** e;
    const y = sec.zc + (sn >= 0 ? sec.up : sec.down) * Math.sign(sn) * Math.abs(sn) ** e;
    return [x, y, -spec.length * (0.5 - s)];
  };
  for (let i = 0; i <= R; i++) {
    const s = 0.5 - 0.5 * Math.cos((Math.PI * i) / R);
    for (let j = 0; j < S; j++) {
      const th = (2 * Math.PI * j) / S;
      const p = ring(Math.max(s, 1e-4), th);
      pos.push(...p);
      const top = Math.sin(th) > 0.5 && Math.abs(p[0]) < 0.06;
      (p[1] < spec.clearance + 0.03 ? dark : top ? stripe : base).toArray(col, col.length);
    }
  }
  for (let i = 0; i < R; i++) for (let j = 0; j < S; j++) {
    const a = i * S + j, b = i * S + ((j + 1) % S), c = (i + 1) * S + ((j + 1) % S), d = (i + 1) * S + j;
    idx.push(a, b, d, b, c, d);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  // make the winding face outward whatever the ring orientation
  const n = geo.getAttribute('normal');
  const mid = (Math.floor(R / 2) * S + Math.floor(S / 4)) ;
  if (n.getY(mid) < 0) { idx.reverse(); geo.setIndex(idx); geo.computeVertexNormals(); }
  return geo;
}

function wheelGeometry(spec: BuggySpec): THREE.BufferGeometry {
  const geo = new THREE.CylinderGeometry(spec.wheelRadius, spec.wheelRadius, spec.wheelWidth, 14);
  geo.rotateZ(Math.PI / 2);
  const n = geo.getAttribute('position').count;
  const c = new Float32Array(n * 3).fill(0.012);
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
  return geo;
}
