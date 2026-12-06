/**
 * Train models: loads public/models/train/train_<type>.glb (built by blender/train/build_train.py) once per type,
 * pulls each part's geometry into the vehicle's own frame, and builds a TrainVisual for a consist:
 *
 * - one body mesh per vehicle (BODY with the chosen MARKS_<k> road number merged in: one draw), plus GLASS and
 *   LAMPS on the locomotives, all on three shared materials (paint and wheels share one program, glass, lamps);
 * - the running gear of the whole train as InstancedMeshes: one per truck type, one per wheelset type, one for
 *   all couplers. So a 10-vehicle train is about 10 + 4 + 2 x types + 1 draws, whatever the axle count.
 *
 * Geometry frames (three.js, Y up, nose toward -Z, metres): body parts relative to the vehicle origin (rail
 * height, midway between the truck pivots); a truck relative to its pivot with -Z toward the vehicle end it sits
 * under; a wheelset relative to its axle centre (spins about X); a coupler relative to its pivot with the pulling
 * face along -Z. The glb nodes may carry quantization transforms (meshopt pack), so parts are baked through their
 * world matrices and re-centred on the positions the spec gives (src/train/rollingStock.json).
 *
 * Poses come from src/train/consist.ts (poseConsist); setPoses() writes them into the scene graph without
 * allocating.
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { finalizeMaterial } from '../render/materials';
import type { VehiclePose } from './consist';
import { TRAIN_STOCK, trainType, type TrainTypeSpec } from './specs';

// ------------------------------------------------------------------------------------------------ materials
let mats: { paint: THREE.MeshStandardMaterial; wheel: THREE.MeshStandardMaterial; glass: THREE.MeshStandardMaterial; lamp: THREE.MeshStandardMaterial } | null = null;

/**
 * Where the train is cut off and darkened (src/train/line.ts sets these; zero = no effect), all in three.js ground
 * coordinates (x, -y local):
 * - uTrClip, uTrClipN (px, pz, dx, dz): nothing beyond the point along the direction is drawn (the track's two ends
 *   at the map edge: south down Junction Hollow, north at the end of the tunnel's bore);
 * - uTrBore (px, pz, dx, dz): past the tunnel's portal face (its centre, the direction into the hill) the train
 *   darkens with the distance in, as the bore's lining does (src/railway.ts bore(): daylight over the first metres,
 *   then a faint BORE_FLOOR), so it holds on the bore's curve. No other part of the line is past that plane.
 */
export const TRAIN_CLIP = {
  uTrClip: { value: new THREE.Vector4() },
  uTrClipN: { value: new THREE.Vector4() },
  uTrBore: { value: new THREE.Vector4() },
};
/** src/railway.ts BORE_FLOOR (the railway chunk isn't imported here) */
const BORE_FLOOR = 0.07;
const CLIP_PARS = 'varying vec3 vTrW;\n';
const CLIP_VERT = `
  { vec4 trW = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
    trW = instanceMatrix * trW;
  #endif
    vTrW = (modelMatrix * trW).xyz; }
`;
const CLIP_FRAG = `
  { vec2 q = vTrW.xz;
    if (dot(q - uTrClip.xy, uTrClip.zw) > 0.0 || dot(q - uTrClipN.xy, uTrClipN.zw) > 0.0) discard;
    #ifndef TR_LIT
    float d = dot(q - uTrBore.xy, uTrBore.zw);
    if (d > 1.0) gl_FragColor.rgb *= max(${BORE_FLOOR.toFixed(3)}, exp(-(d - 1.0) / 3.2) - 0.003);
    #endif
  }
`;
/** add the clip / bore darkening (TRAIN_CLIP) to a train material, before finalizeMaterial chains its own */
function clipped<T extends THREE.Material>(mat: T, lit = false): T {
  if (lit) mat.defines = { ...(mat.defines ?? {}), TR_LIT: '' };
  mat.userData.uniforms = { ...(mat.userData.uniforms ?? {}), ...TRAIN_CLIP };
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('void main() {', CLIP_PARS + 'void main() {')
      .replace('#include <fog_vertex>', '#include <fog_vertex>' + CLIP_VERT);
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', CLIP_PARS + 'uniform vec4 uTrClip;\nuniform vec4 uTrClipN;\nuniform vec4 uTrBore;\nvoid main() {')
      .replace('#include <dithering_fragment>', CLIP_FRAG + '#include <dithering_fragment>');
  };
  return mat;
}

/** The shared train materials (created on first use). Names match the glb's, so the cinema tier reads them. */
export function trainMaterials() {
  if (mats) return mats;
  const paint = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0.12 });
  paint.name = 'TrainPaint';
  const wheel = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.45, metalness: 0.5 });
  wheel.name = 'TrainWheel';
  const glass = new THREE.MeshStandardMaterial({ color: '#0b1218', roughness: 0.05, metalness: 0, transparent: true, opacity: 0.6, depthWrite: false });
  glass.name = 'TrainGlass';
  const lamp = new THREE.MeshStandardMaterial({ color: '#fff4d6', emissive: '#ffe7b0', emissiveIntensity: 2.2, roughness: 0.3 });
  lamp.name = 'TrainLamp';
  // 'emissive' kind with no world-space grime (it would swim on a moving body), like the buggies
  mats = {
    paint: finalizeMaterial(clipped(paint), 'emissive'), wheel: finalizeMaterial(clipped(wheel), 'emissive'),
    // the headlamps are clipped but not darkened in the bore: they light the way in
    glass: finalizeMaterial(clipped(glass), 'glass'), lamp: finalizeMaterial(clipped(lamp, true), 'emissive'),
  };
  return mats;
}

// ------------------------------------------------------------------------------------------------ geometry
/** A non-quantized copy (Float32 attributes) so it can be transformed and merged. */
function toFloat(geo: THREE.BufferGeometry): THREE.BufferGeometry {
  const out = new THREE.BufferGeometry();
  for (const [name, attr] of Object.entries(geo.attributes)) {
    if (!/^(position|normal|color)$/.test(name)) continue;
    const a = attr as THREE.BufferAttribute;
    const n = a.count, k = a.itemSize;
    const arr = new Float32Array(n * k);
    for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) arr[i * k + j] = a.getComponent(i, j);
    out.setAttribute(name, new THREE.BufferAttribute(arr, k));
  }
  // every part shares one attribute layout (the merge needs it): RGB colours, default white
  const col = out.getAttribute('color') as THREE.BufferAttribute | undefined;
  const n = out.getAttribute('position').count;
  const rgb = new Float32Array(n * 3).fill(1);
  if (col) for (let i = 0; i < n; i++) { rgb[i * 3] = col.getX(i); rgb[i * 3 + 1] = col.getY(i); rgb[i * 3 + 2] = col.getZ(i); }
  out.setAttribute('color', new THREE.BufferAttribute(rgb, 3));
  if (geo.index) out.setIndex(Array.from(geo.index.array as ArrayLike<number>));
  return out;
}

/** The geometry of a mesh node baked into the root frame, then shifted so `origin` (root frame) becomes 0. */
function bake(node: THREE.Object3D | undefined, origin: THREE.Vector3, turn = false): THREE.BufferGeometry | null {
  const mesh = node as THREE.Mesh | undefined;
  if (!mesh?.isMesh) return null;
  const g = toFloat(mesh.geometry);
  g.applyMatrix4(mesh.matrixWorld);
  g.translate(-origin.x, -origin.y, -origin.z);
  if (turn) g.rotateY(Math.PI);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

/** Per type: the body (one geometry per road-number variant), glass, lamps, truck, wheelset, coupler. */
export interface TrainTypeAssets {
  spec: TrainTypeSpec;
  bodies: THREE.BufferGeometry[];
  glass: THREE.BufferGeometry | null;
  lamps: THREE.BufferGeometry | null;
  truck: THREE.BufferGeometry;
  wheelset: THREE.BufferGeometry;
  coupler: THREE.BufferGeometry;
}

function extract(spec: TrainTypeSpec, root: THREE.Object3D): TrainTypeAssets {
  root.updateMatrixWorld(true);
  const byName = new Map<string, THREE.Object3D>();
  // node names are unique in these glbs. A node with children (TRUCK_F) may hold its mesh in an unnamed child
  // after quantization (the dequantizing scale can't go on a parent), so look one level down for it.
  root.traverse((o) => {
    if (!o.name || byName.has(o.name)) return;
    const own = (o as THREE.Mesh).isMesh ? o : o.children.find((c) => (c as THREE.Mesh).isMesh && !/^AXLE_/.test(c.name));
    if (own) byName.set(o.name, own);
  });
  const zero = new THREE.Vector3();
  const r = spec.wheelDiameter / 2;
  const T2 = spec.truckCentres / 2;
  const body = bake(byName.get('BODY'), zero);
  if (!body) throw new Error(`train_${spec.id}.glb has no BODY`);
  const bodies = spec.numbers.map((_, k) => {
    const marks = bake(byName.get(`MARKS_${k}`), zero);
    return marks ? mergeGeometries([body, marks], false) ?? body : body;
  });
  // blender +Y (front) is three -Z: the front truck pivot is at z = -T/2, its first axle a further axles[0] out
  const truck = bake(byName.get('TRUCK_F'), new THREE.Vector3(0, 0, -T2));
  const wheelset = bake(byName.get('AXLE_F1'), new THREE.Vector3(0, r, -(T2 + spec.axles[0])));
  const coupler = bake(byName.get('COUPLER_F'), new THREE.Vector3(0, TRAIN_STOCK.couplerHeight, -(spec.length / 2 - TRAIN_STOCK.couplerReach)));
  if (!truck || !wheelset || !coupler) throw new Error(`train_${spec.id}.glb is missing TRUCK_F / AXLE_F1 / COUPLER_F`);
  return {
    spec, bodies, truck, wheelset, coupler,
    glass: bake(byName.get('GLASS'), zero), lamps: bake(byName.get('LAMPS'), zero),
  };
}

export class TrainModels {
  private readonly loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  private readonly assets = new Map<string, Promise<TrainTypeAssets>>();

  constructor(readonly baseUrl = `${import.meta.env?.BASE_URL ?? '/'}models/train/`) {}

  /** the parts of a type (loads its glb on first use) */
  load(id: string): Promise<TrainTypeAssets> {
    let p = this.assets.get(id);
    if (!p) {
      const spec = trainType(id);
      p = this.loader.loadAsync(`${this.baseUrl}${spec.glb}`).then((gltf) => extract(spec, gltf.scene));
      this.assets.set(id, p);
    }
    return p;
  }

  async loadAll(ids: Iterable<string>): Promise<Map<string, TrainTypeAssets>> {
    const uniq = [...new Set(ids)];
    const got = await Promise.all(uniq.map((id) => this.load(id)));
    return new Map(uniq.map((id, i) => [id, got[i]]));
  }
}

// ------------------------------------------------------------------------------------------------ visual
export interface VisualVehicle {
  spec: TrainTypeSpec;
  reversed?: boolean;
  /** road-number variant (MARKS_<k>) */
  number?: number;
}

const _m = new THREE.Matrix4();
const _m2 = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _e = new THREE.Euler(0, 0, 0, 'YXZ');
const _p = new THREE.Vector3();
const _one = new THREE.Vector3(1, 1, 1);

/** local (x east, y north, z up) + compass heading / nose-up pitch -> a three.js matrix (nose toward -Z) */
function poseMatrix(out: THREE.Matrix4, p: readonly number[], heading: number, pitch: number): THREE.Matrix4 {
  _p.set(p[0], p[2], -p[1]);
  _e.set(pitch, -heading, 0, 'YXZ');
  _q.setFromEuler(_e);
  return out.compose(_p, _q, _one);
}

export class TrainVisual {
  readonly root = new THREE.Group();
  readonly vehicles: THREE.Group[] = [];
  private readonly trucks = new Map<string, { mesh: THREE.InstancedMesh; wheels: THREE.InstancedMesh; next: number; nextWheel: number }>();
  private readonly couplers: THREE.InstancedMesh;
  private readonly list: VisualVehicle[];

  constructor(list: VisualVehicle[], assets: Map<string, TrainTypeAssets>) {
    this.list = list;
    const m = trainMaterials();
    this.root.name = 'train';
    this.root.userData.dynamic = true;     // C5
    this.root.userData.collider = false;
    const counts = new Map<string, number>();
    for (const [i, v] of list.entries()) {
      const a = assets.get(v.spec.id);
      if (!a) throw new Error(`train assets for '${v.spec.id}' not loaded`);
      counts.set(v.spec.id, (counts.get(v.spec.id) ?? 0) + 1);
      const g = new THREE.Group();
      g.name = `train:${i}:${v.spec.id}`;
      g.rotation.order = 'YXZ';
      const body = new THREE.Mesh(a.bodies[Math.min(v.number ?? 0, a.bodies.length - 1)], m.paint);
      body.name = 'BODY';
      body.castShadow = true;
      body.receiveShadow = true;
      g.add(body);
      if (a.glass) { const gl = new THREE.Mesh(a.glass, m.glass); gl.name = 'GLASS'; g.add(gl); }
      if (a.lamps) { const lm = new THREE.Mesh(a.lamps, m.lamp); lm.name = 'LAMPS'; g.add(lm); }
      this.vehicles.push(g);
      this.root.add(g);
    }
    for (const [id, n] of counts) {
      const a = assets.get(id)!;
      const mesh = new THREE.InstancedMesh(a.truck, m.paint, n * 2);
      mesh.name = `train:trucks:${id}`;
      const wheels = new THREE.InstancedMesh(a.wheelset, m.wheel, n * 2 * a.spec.axles.length);
      wheels.name = `train:wheels:${id}`;
      for (const im of [mesh, wheels]) {
        im.castShadow = false;          // under the body's shadow; C2's 0.8 m rule
        im.receiveShadow = true;
        im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        this.root.add(im);
      }
      this.trucks.set(id, { mesh, wheels, next: 0, nextWheel: 0 });
    }
    const first = assets.get(list[0].spec.id)!;
    this.couplers = new THREE.InstancedMesh(first.coupler, m.paint, list.length * 2);
    this.couplers.name = 'train:couplers';
    this.couplers.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.root.add(this.couplers);
    this.root.traverse((o) => { o.userData.dynamic = true; o.userData.collider = false; });
  }

  /** Write the poses (src/train/consist.ts poseConsist, same vehicle order) into the scene graph. */
  setPoses(poses: VehiclePose[]) {
    for (const t of this.trucks.values()) { t.next = 0; t.nextWheel = 0; }
    let c = 0;
    for (let i = 0; i < poses.length && i < this.vehicles.length; i++) {
      const p = poses[i], v = this.list[i], g = this.vehicles[i];
      g.position.set(p.position[0], p.position[2], -p.position[1]);
      g.rotation.set(p.pitch, -p.heading, 0, 'YXZ');
      const t = this.trucks.get(v.spec.id)!;
      const r = v.spec.wheelDiameter / 2;
      for (let k = 0; k < 2; k++) {
        const tp = p.trucks[k];
        poseMatrix(_m, tp.position, tp.heading, tp.pitch);
        t.mesh.setMatrixAt(t.next++, _m);
        // the wheels turn about the truck's X; the truck looks toward its end, so the trailing one (in the
        // vehicle's own frame) turns the other way
        const ownFront = (k === 0) !== !!v.reversed;
        const ang = ownFront ? -p.spin : p.spin;
        for (const a of v.spec.axles) {
          _m2.makeRotationX(ang).setPosition(0, r, -a);
          t.wheels.setMatrixAt(t.nextWheel++, _m2.premultiply(_m));
        }
      }
      for (const cp of p.couplers) {
        poseMatrix(_m, cp.pivot, cp.heading, cp.pitch);
        this.couplers.setMatrixAt(c++, _m);
      }
    }
    for (const t of this.trucks.values()) {
      t.mesh.count = t.next;
      t.wheels.count = t.nextWheel;
      t.mesh.instanceMatrix.needsUpdate = true;
      t.wheels.instanceMatrix.needsUpdate = true;
      t.mesh.computeBoundingSphere();
      t.wheels.computeBoundingSphere();
    }
    this.couplers.count = c;
    this.couplers.instanceMatrix.needsUpdate = true;
    this.couplers.computeBoundingSphere();
  }

  /** triangles and draw calls this train adds to a frame when all of it is in view (main pass) */
  stats(): { draws: number; triangles: number } {
    let draws = 0, triangles = 0;
    this.root.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const g = mesh.geometry;
      const n = (g.index ? g.index.count : g.getAttribute('position').count) / 3;
      const inst = (mesh as THREE.InstancedMesh).isInstancedMesh ? (mesh as THREE.InstancedMesh).count : 1;
      draws++;
      triangles += n * inst;
    });
    return { draws, triangles };
  }

  dispose() {
    this.root.removeFromParent();
    for (const t of this.trucks.values()) { t.mesh.dispose(); t.wheels.dispose(); }
    this.couplers.dispose();
  }
}
