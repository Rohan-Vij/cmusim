import * as THREE from 'three';
import { nyWallClock } from '../atmosphere/astro';
import { env, envUniforms } from '../env';
import { onQuality, TILE, tile } from '../landscape/util';
import { buildCar, type CarMesh, type CarShape } from './models';
import { dayFactor, type LotKind } from './occupancy';

/**
 * Parked cars in the surface lots and on the East Campus Garage roof deck (its own chunk, installed by
 * src/app/play.ts before the warm-up).
 *
 * Data: public/data/parked_cars.json (pipeline/build_parking.py): one record per stall with its car's type,
 * colour, pose (inside its stall's painted lines, which the landscape markings draw) and a stable occupancy
 * threshold u. A roof-deck car carries the deck height under it and the deck's grade; the rest stand on the terrain. A stall shows its car while u < lot occupancy x the lot kind's
 * time-of-day factor (src/parking/occupancy.ts, from the sim clock in New York time), so a stall fills and
 * empties once a day, never flickers, and players sharing the clock see the same cars.
 *
 * Drawing (contracts C3 / C5): per 64 m cell one ParkedCell (a THREE.LOD named `parked:<i>,<j>`) with the near level
 * (every car of the cell merged, ~230 triangles a car, ONE draw) while the camera is within NEAR of the cell's
 * bounds; between NEAR and FAR the cell's cars draw in the far level of its 256 m block (FarBlock
 * `parked:far:<bi>,<bj>`, the C3 far exception: two boxes a car, 20 triangles, ONE draw for all the block's far
 * cells); beyond FAR they are hidden. Both levels are a single-instance InstancedMesh with instanceColor on the
 * landscape objects' shared material (`objectMaterials().hard`), so they draw with the program the site objects
 * already compiled: no new program. The car colours are baked into vertex colours. Present cars are a compacted
 * index range: when the occupancy changes, only that cell's index (and collider) and its block's index are rebuilt.
 *
 * Shadows: the cars never cast. One instanced draw of soft ground blobs for every car (the C3 exception, like
 * the tree blobs: ~600 quads), a contact shadow under the body pushed away from the sun as it gets lower,
 * stronger in sun, still there under overcast and at night; one ShaderMaterial (`cm-car-blob`).
 *
 * Collision: per cell one body `parked:<i>,<j>` in the player's ColliderSet (two boxes a car: the tub from just
 * under the ground to the beltline, the glasshouse to the roof), rebuilt when the cell's cars change. The walker,
 * the third-person camera and the buggies (their probe rays at 0.09 / 0.32 m) all stop at it. A car that is due
 * to arrive while the player stands in its stall waits until they step out.
 */

interface ParkedData {
  types: { id: string; length: number; width: number; height: number }[];
  palette: string[];
  fields: string[];
  lots: { id: string; name: string; kind?: LotKind; occupancy: number; stalls: number }[];
  /** one row per stall (see `fields`); `z`, `zf`, `zr` are null on the ground */
  stalls: (number | null)[][];
}

export interface ParkingDeps {
  scene: THREE.Scene;
  terrain: { heightAt(x: number, y: number): number };
  /** the player controller: `collider` (the ColliderSet) and `feet` (three.js coords) */
  player: { collider?: unknown; feet: THREE.Vector3 };
  url?: string;
}

export interface Parking {
  group: THREE.Group;
  /** per frame (cheap): re-evaluates occupancy every couple of seconds */
  update(dt: number): void;
  /** cars present now / stalls */
  stats(): { stalls: number; present: number; cells: number; farBlocks: number; lots: number; nearTris: Record<string, number>; farTris: number };
  /** force an occupancy pass now (tests, after a clock jump) */
  refresh(): void;
  /** every stall's car (local x east, y north; compass heading of the nose), for tests and tools */
  cars(): { x: number; y: number; heading: number; type: string; length: number; width: number; height: number; lot: string; shown: boolean }[];
  dispose(): void;
}

/** near (detailed) and far (box) draw distances, m from the cell's bounds */
const NEAR: Record<string, number> = { low: 110, medium: 160, high: 220, ultra: 320 };
const FAR: Record<string, number> = { low: 380, medium: 520, high: 700, ultra: 1000 };
const CHECK_S = 2;

interface Car {
  x: number; y: number; heading: number; type: number; colour: number; lot: number; u: number;
  /** three.js world matrix */
  m: THREE.Matrix4;
  ground: number;
  slope: [number, number];
  shown: boolean;
  blob: number;
}

type ColliderLike = { add?: (id: string, meshes: THREE.Mesh[], o?: { sync?: boolean }) => Promise<void>; remove?: (id: string) => void };

const _cam = new THREE.Vector3();
const _v = new THREE.Vector3();

/** A cell's cars: near and far merged meshes behind one distance switch, plus its collider body. */
class ParkedCell extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  near!: THREE.InstancedMesh;
  nearDist = NEAR.high;
  farDist = FAR.high;
  /** per car: [start, count] in the near full index array */
  nearRange!: Uint32Array;
  nearFull!: Uint32Array | Uint16Array;
  /** this cell's cars draw in its block's far mesh */
  farOn = false;
  block!: FarBlock;
  constructor(readonly i: number, readonly j: number, readonly cars: Car[]) {
    super();
    this.name = `parked:${i},${j}`;
  }
  override update(camera: THREE.Camera) {
    _cam.setFromMatrixPosition(camera.matrixWorld);
    const d = this.bounds.distanceToPoint(_cam) / ((camera as THREE.PerspectiveCamera).zoom ?? 1);
    const near = d < this.nearDist, far = !near && d < this.farDist;
    this.near.visible = near;
    if (far !== this.farOn) { this.farOn = far; this.block.dirty = true; }
  }
}

/**
 * The far level of a 256 m block (4 x 4 cells, the C3 far exception): every car of the block as two boxes in one
 * mesh, drawing only the present cars of the cells that are at far distance. Added to the group after the cells, so
 * the renderer updates the cells' levels first and the block rebuilds its index in the same frame, only on a change.
 */
class FarBlock extends THREE.LOD {
  mesh!: THREE.InstancedMesh;
  full!: Uint32Array | Uint16Array;
  range!: Uint32Array;
  readonly cars: Car[] = [];
  readonly cellOf: ParkedCell[] = [];
  dirty = true;
  constructor(readonly bi: number, readonly bj: number) {
    super();
    this.name = `parked:far:${bi},${bj}`;
  }
  override update() {
    if (!this.dirty) return;
    this.dirty = false;
    const tris = compact(this.mesh.geometry, this.full, this.range, this.cars, (c, n) => c.shown && this.cellOf[n].farOn);
    this.mesh.visible = tris > 0;
  }
}

function mergeCell(cars: Car[], shapes: CarShape[], pick: (s: CarShape) => CarMesh, palette: THREE.Color[], origin: THREE.Vector3) {
  let nv = 0, ni = 0;
  for (const c of cars) { const g = pick(shapes[c.type]); nv += g.pos.length / 3; ni += g.index.length; }
  const pos = new Float32Array(nv * 3), col = new Float32Array(nv * 3);
  const full = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
  const range = new Uint32Array(cars.length * 2);
  const local = new THREE.Matrix4(), toLocal = new THREE.Matrix4().makeTranslation(-origin.x, -origin.y, -origin.z);
  let v = 0, k = 0;
  cars.forEach((c, n) => {
    const g = pick(shapes[c.type]);
    local.copy(c.m).premultiply(toLocal);
    const e = local.elements, paint = palette[c.colour] ?? palette[0];
    const base = v;
    for (let a = 0; a < g.pos.length; a += 3, v++) {
      const x = g.pos[a], y = g.pos[a + 1], z = g.pos[a + 2];
      pos[v * 3] = e[0] * x + e[4] * y + e[8] * z + e[12];
      pos[v * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13];
      pos[v * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
      if (g.paint[a / 3]) { col[v * 3] = paint.r; col[v * 3 + 1] = paint.g; col[v * 3 + 2] = paint.b; }
      else { col[v * 3] = g.col[a]; col[v * 3 + 1] = g.col[a + 1]; col[v * 3 + 2] = g.col[a + 2]; }
    }
    range[n * 2] = k;
    range[n * 2 + 1] = g.index.length;
    for (let t = 0; t < g.index.length; t++) full[k++] = g.index[t] + base;
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setIndex(new THREE.BufferAttribute(full.slice(), 1));
  // the shading is flat (screen-space derivatives), but the site objects' meshes carry normals and the program
  // variant keys on the attribute being there: normals in 3 bytes a vertex keep the cars on the objects' program
  geo.computeVertexNormals();
  const n = geo.getAttribute('normal') as THREE.BufferAttribute;
  const n8 = new Int8Array(n.count * 3);
  for (let i = 0; i < n8.length; i++) n8[i] = Math.round((n.array as Float32Array)[i] * 127);
  geo.setAttribute('normal', new THREE.BufferAttribute(n8, 3, true));
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  return { geo, full, range };
}

/** Write the kept cars' index ranges to the front of the geometry's index; returns the triangle count. */
function compact(geo: THREE.BufferGeometry, full: Uint32Array | Uint16Array, range: Uint32Array, cars: Car[],
  keep: (c: Car, n: number) => boolean = (c) => c.shown) {
  const idx = geo.index!;
  const out = idx.array as Uint32Array | Uint16Array;
  let k = 0;
  cars.forEach((c, n) => {
    if (!keep(c, n)) return;
    const s = range[n * 2], len = range[n * 2 + 1];
    out.set(full.subarray(s, s + len), k);
    k += len;
  });
  geo.setDrawRange(0, k);
  idx.clearUpdateRanges();
  idx.addUpdateRange(0, Math.max(k, 1));
  idx.needsUpdate = true;
  return k / 3;
}

const BLOB_VERT = /* glsl */ `
uniform vec3 uSunDir;
uniform float uSunK;
uniform float uBlobK;
uniform vec2 uFade;
attribute vec2 corner;
attribute vec4 aP;
attribute vec4 aS;
attribute vec2 aG;
varying vec2 vUv;
varying float vA;
#include <fog_pars_vertex>
void main() {
  vec2 fwd = vec2( sin( aP.w ), - cos( aP.w ) );
  vec2 rgt = vec2( cos( aP.w ), sin( aP.w ) );
  float sl = length( uSunDir.xz );
  float cotE = min( sl / max( uSunDir.y, 0.05 ), 2.5 );
  vec2 away = sl > 1e-3 ? - uSunDir.xz / sl : vec2( 0.0 );
  vec2 off = away * aS.z * 0.45 * cotE * uSunK;
  vec2 c = aP.xz + off * 0.5;
  float hl = aS.x + 0.55 + abs( dot( off, fwd ) ) * 0.5;
  float hw = aS.y + 0.45 + abs( dot( off, rgt ) ) * 0.5;
  vec2 p = c + fwd * corner.x * hl + rgt * corner.y * hw;
  float y = aP.y + dot( aG, p - aP.xz ) + 0.14;
  vec4 mvPosition = modelViewMatrix * vec4( p.x, y, p.y, 1.0 );
  vA = aS.w * uBlobK * ( 1.0 - smoothstep( uFade.x, uFade.y, distance( cameraPosition, aP.xyz ) ) );
  vUv = corner;
  gl_Position = vA > 0.002 ? projectionMatrix * mvPosition : vec4( 2.0, 2.0, 2.0, 1.0 );
  #include <fog_vertex>
}`;
const BLOB_FRAG = /* glsl */ `
varying vec2 vUv;
varying float vA;
#include <fog_pars_fragment>
void main() {
  vec2 q = abs( vUv );
  float d = pow( pow( q.x, 4.0 ) + pow( q.y, 4.0 ), 0.25 );
  float a = vA * ( 1.0 - smoothstep( 0.72, 1.0, d ) );
#if defined( USE_FOG ) && defined( FOG_EXP2 )
  a *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
#endif
  gl_FragColor = vec4( 0.0, 0.0, 0.0, a );
}`;

function buildBlobs(cars: Car[], shapes: CarShape[]) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('corner', new THREE.Float32BufferAttribute([-1, -1, 1, -1, 1, 1, -1, 1], 2));
  g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(12), 3));
  g.setIndex([0, 2, 1, 0, 3, 2]); // wound counter-clockwise seen from above (fwd x rgt points down)
  const p = new Float32Array(cars.length * 4), s = new Float32Array(cars.length * 4), gr = new Float32Array(cars.length * 2);
  cars.forEach((c, i) => {
    const sp = shapes[c.type].spec;
    c.blob = i;
    p.set([c.x, c.ground, -c.y, THREE.MathUtils.degToRad(c.heading)], i * 4);
    s.set([sp.length / 2, sp.width / 2, sp.height, 0], i * 4);
    gr.set([c.slope[0], -c.slope[1]], i * 2);
  });
  const on = new THREE.InstancedBufferAttribute(s, 4);
  g.setAttribute('aP', new THREE.InstancedBufferAttribute(p, 4));
  g.setAttribute('aS', on);
  g.setAttribute('aG', new THREE.InstancedBufferAttribute(gr, 2));
  g.instanceCount = cars.length;
  const uniforms: Record<string, THREE.IUniform> = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
    uSunK: { value: 0 }, uBlobK: { value: 0.4 }, uFade: { value: new THREE.Vector2(NEAR.high, FAR.high) },
  }]);
  uniforms.uSunDir = envUniforms.uSunDir;
  const mat = new THREE.ShaderMaterial({
    name: 'cm-car-blob', uniforms, vertexShader: BLOB_VERT, fragmentShader: BLOB_FRAG, fog: true,
    transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4,
  });
  const mesh = new THREE.Mesh(g, mat);
  mesh.name = 'parked:blobs';
  mesh.frustumCulled = false; // ~600 quads for the whole map: one draw
  mesh.castShadow = mesh.receiveShadow = false;
  mesh.raycast = () => {};
  mesh.matrixAutoUpdate = false;
  return { mesh, on, uniforms };
}

/** Collision boxes of a cell's present cars (world three.js coords): tub to the beltline, glasshouse to the roof. */
function colliderMesh(cars: Car[], shapes: CarShape[]): THREE.Mesh | null {
  const shown = cars.filter((c) => c.shown);
  if (!shown.length) return null;
  const pos = new Float32Array(shown.length * 2 * 8 * 3);
  const idx: number[] = [];
  const BOX = [0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5];
  let v = 0;
  for (const c of shown) {
    const sh = shapes[c.type], L = sh.spec.length, W = sh.spec.width;
    const boxes: [number, number, number, number, number, number][] = [
      [-W / 2, W / 2, -0.3, sh.belt, -L / 2, L / 2],
      [-sh.cabin.halfWidth, sh.cabin.halfWidth, sh.belt - 0.05, sh.spec.height, sh.cabin.zFront, sh.cabin.zRear],
    ];
    for (const [x0, x1, y0, y1, z0, z1] of boxes) {
      const base = v;
      for (let n = 0; n < 8; n++) {
        _v.set(n & 1 ? x1 : x0, n & 2 ? y1 : y0, n & 4 ? z1 : z0).applyMatrix4(c.m);
        pos[v * 3] = _v.x; pos[v * 3 + 1] = _v.y; pos[v * 3 + 2] = _v.z;
        v++;
      }
      for (const t of BOX) idx.push(base + t);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  const m = new THREE.Mesh(g);
  m.visible = false;
  m.updateMatrixWorld(true);
  return m;
}

/**
 * The site objects' shared hard material (src/landscape/objects.ts `objectMaterials().hard`: vertex colours, flat
 * shading), taken from an `objects:<type>:hard` mesh already in the scene rather than imported, so this chunk adds
 * no export to the main chunk. Without site objects (never in the app) a look-alike stands in.
 */
function objectMaterial(scene: THREE.Scene): THREE.Material {
  let found: THREE.Material | null = null;
  scene.traverse((o) => {
    if (!found && (o as THREE.InstancedMesh).isInstancedMesh && o.name.startsWith('objects:') && o.name.endsWith(':hard')) {
      found = (o as THREE.InstancedMesh).material as THREE.Material;
    }
  });
  return found ?? new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, flatShading: true });
}

export async function installParking(deps: ParkingDeps): Promise<Parking> {
  const t0 = performance.now();
  const url = deps.url ?? `${import.meta.env.BASE_URL}data/parked_cars.json`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`parked_cars.json: HTTP ${res.status} (cd pipeline && uv run python build_parking.py)`);
  const data = (await res.json()) as ParkedData;
  const F = Object.fromEntries(data.fields.map((f, i) => [f, i])) as Record<string, number>;
  const shapes = data.types.map((t) => buildCar(t));
  const palette = data.palette.map((h) => new THREE.Color(h));
  const terrainAt = (x: number, y: number) => deps.terrain.heightAt(x, y);

  // ---- cars: pose on the terrain (pitch and roll from the four wheel contacts)
  const UP = new THREE.Vector3(0, 1, 0);
  const q = new THREE.Quaternion(), qp = new THREE.Quaternion(), qr = new THREE.Quaternion();
  const X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1);
  const cars: Car[] = data.stalls.map((row) => {
    const r = row as number[];
    const x = r[F.x], y = r[F.y], heading = r[F.heading], type = r[F.type];
    const sh = shapes[type];
    const h = THREE.MathUtils.degToRad(heading);
    const fx = Math.sin(h), fy = Math.cos(h), rx = Math.cos(h), ry = -Math.sin(h);
    // a roof-deck car stands on the deck (its height under the car and its grade along / across the car), the rest
    // on the terrain
    const z = F.z !== undefined ? row[F.z] : null;
    const zf = z == null ? 0 : row[F.zf] ?? 0, zr = z == null ? 0 : row[F.zr] ?? 0;
    const ground = z == null ? terrainAt
      : (px: number, py: number) => z + zf * ((px - x) * fx + (py - y) * fy) + zr * ((px - x) * rx + (py - y) * ry);
    const wb = sh.wheelbase / 2, tr = sh.track / 2;
    const hf = (ground(x + fx * wb + rx * tr, y + fy * wb + ry * tr) + ground(x + fx * wb - rx * tr, y + fy * wb - ry * tr)) / 2;
    const hb = (ground(x - fx * wb + rx * tr, y - fy * wb + ry * tr) + ground(x - fx * wb - rx * tr, y - fy * wb - ry * tr)) / 2;
    const hR = (ground(x + fx * wb + rx * tr, y + fy * wb + ry * tr) + ground(x - fx * wb + rx * tr, y - fy * wb + ry * tr)) / 2;
    const hL = (ground(x + fx * wb - rx * tr, y + fy * wb - ry * tr) + ground(x - fx * wb - rx * tr, y - fy * wb - ry * tr)) / 2;
    const yc = (hf + hb) / 2;
    q.setFromAxisAngle(UP, -h).multiply(qp.setFromAxisAngle(X, Math.atan2(hf - hb, 2 * wb))).multiply(qr.setFromAxisAngle(Z, Math.atan2(hR - hL, 2 * tr)));
    const m = new THREE.Matrix4().compose(new THREE.Vector3(x, yc, -y), q, new THREE.Vector3(1, 1, 1));
    // ground plane slope (d height / d east, d height / d north) for the blob
    const sx = (ground(x + 2, y) - ground(x - 2, y)) / 4, sy = (ground(x, y + 2) - ground(x, y - 2)) / 4;
    return { x, y, heading, type, colour: r[F.colour], lot: r[F.lot], u: r[F.u], m, ground: yc, slope: [sx, sy], shown: false, blob: 0 };
  });

  // ---- cells
  const group = new THREE.Group();
  group.name = 'parked-cars';
  const mat = objectMaterial(deps.scene);
  const byCell = new Map<string, Car[]>();
  for (const c of cars) {
    const [i, j] = tile(c.x, c.y);
    const k = `${i},${j}`;
    let list = byCell.get(k);
    if (!list) byCell.set(k, (list = []));
    list.push(c);
  }
  const cells: ParkedCell[] = [];
  const blocks = new Map<string, FarBlock>();
  const WHITE = new THREE.Color(1, 1, 1);
  const ID = new THREE.Matrix4();
  const mk = (g: THREE.BufferGeometry, name: string) => {
    const im = new THREE.InstancedMesh(g, mat, 1);
    im.setMatrixAt(0, ID);
    im.setColorAt(0, WHITE); // instanceColor, like every object mesh: the same program variant
    im.name = name;
    im.castShadow = false;
    im.receiveShadow = true;
    im.computeBoundingBox();
    im.computeBoundingSphere();
    im.matrixAutoUpdate = false;
    im.userData.noBatch = true; // its index is rewritten as cars come and go (src/render/drawBatch.ts copies once)
    return im;
  };
  const place = (o: THREE.Object3D) => { o.updateMatrix(); o.matrixAutoUpdate = false; o.updateMatrixWorld(true); };
  for (const [k, list] of byCell) {
    const [i, j] = k.split(',').map(Number);
    const cell = new ParkedCell(i, j, list);
    let y = 0;
    for (const c of list) y += c.ground;
    cell.position.set((i + 0.5) * TILE, y / list.length, -(j + 0.5) * TILE);
    const near = mergeCell(list, shapes, (s) => s.near, palette, cell.position);
    cell.near = mk(near.geo, `parked:${k}:near`);
    cell.nearFull = near.full; cell.nearRange = near.range;
    cell.add(cell.near);
    place(cell);
    cell.bounds.copy(near.geo.boundingBox!).translate(cell.position);
    cells.push(cell);
    group.add(cell);
    const bk = `${Math.floor(i / 4)},${Math.floor(j / 4)}`;
    let block = blocks.get(bk);
    if (!block) blocks.set(bk, (block = new FarBlock(Math.floor(i / 4), Math.floor(j / 4))));
    cell.block = block;
    for (const c of list) { block.cars.push(c); block.cellOf.push(cell); }
  }
  // far levels after the cells (see FarBlock)
  for (const block of blocks.values()) {
    let y = 0;
    for (const c of block.cars) y += c.ground;
    block.position.set((block.bi * 4 + 2) * TILE, y / block.cars.length, -(block.bj * 4 + 2) * TILE);
    const far = mergeCell(block.cars, shapes, (s) => s.far, palette, block.position);
    block.mesh = mk(far.geo, `${block.name}:boxes`);
    block.full = far.full; block.range = far.range;
    block.add(block.mesh);
    place(block);
    group.add(block);
  }
  const blobs = buildBlobs(cars, shapes);
  group.add(blobs.mesh);
  group.matrixAutoUpdate = false;
  deps.scene.add(group);

  onQuality((qq) => {
    const n = NEAR[qq] ?? NEAR.high, f = FAR[qq] ?? FAR.high;
    for (const c of cells) { c.nearDist = n; c.farDist = f; }
    blobs.uniforms.uFade.value.set(f * 0.55, f * 0.8);
  });

  // ---- occupancy
  const lots = data.lots;
  const collider = () => deps.player.collider as ColliderLike | undefined;
  const nearTris: Record<string, number> = {};
  shapes.forEach((s) => (nearTris[s.spec.id] = s.near.index.length / 3));
  let present = 0;
  const applyCell = (cell: ParkedCell) => {
    compact(cell.near.geometry, cell.nearFull, cell.nearRange, cell.cars);
    cell.block.dirty = true;
    const col = collider();
    const id = `parked:${cell.i},${cell.j}`;
    const mesh = colliderMesh(cell.cars, shapes);
    if (mesh) void col?.add?.(id, [mesh]);
    else col?.remove?.(id);
  };
  const factors: Record<string, number> = {};
  const evaluate = (force = false) => {
    const ms = env.time.getTime();
    const wc = nyWallClock(ms);
    const hour = wc.h + wc.mi / 60;
    const wd = new Date(Date.UTC(wc.y, wc.mo - 1, wc.d)).getUTCDay();
    const weekday = wd >= 1 && wd <= 5;
    for (const k of ['commuter', 'visitor', 'resident'] as LotKind[]) factors[k] = dayFactor(k, hour, weekday);
    const fx = deps.player.feet.x, fy = -deps.player.feet.z;
    let blobDirty = false;
    present = 0;
    for (const cell of cells) {
      let dirty = force;
      for (const c of cell.cars) {
        const lot = lots[c.lot];
        let want = c.u < lot.occupancy * (factors[lot.kind ?? 'commuter'] ?? 1);
        // a car never arrives on top of the player: it waits until they leave the stall
        if (want && !c.shown && !force && Math.hypot(c.x - fx, c.y - fy) < shapes[c.type].spec.length / 2 + 1) want = false;
        if (want !== c.shown) {
          c.shown = want;
          dirty = true;
          blobs.on.setW(c.blob, want ? 1 : 0);
          blobDirty = true;
        }
        if (c.shown) present++;
      }
      if (dirty) applyCell(cell);
    }
    if (blobDirty) blobs.on.needsUpdate = true;
  };
  evaluate(true);

  // the warm-up shows the blob draw so its program compiles in the loader
  let warming = false;
  const onWarm = (e: Event) => {
    warming = (e as CustomEvent<{ phase?: string }>).detail?.phase === 'begin';
    if (warming) blobs.mesh.visible = true;
  };
  addEventListener('cmusim:warmup', onWarm);
  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'parking' } }));
  try { performance.measure('cm:parking', { start: t0, end: performance.now() }); } catch { /* old browsers */ }

  let since = 0;
  return {
    group,
    update(dt: number) {
      // blob strength follows the sun (none of it at night, a soft contact shadow stays)
      const sunK = THREE.MathUtils.smoothstep(env.sunElevation, 2, 12) * THREE.MathUtils.clamp(env.sunIntensity / 1.5, 0, 1) * (1 - env.night);
      blobs.uniforms.uSunK.value = sunK;
      blobs.uniforms.uBlobK.value = 0.42 + 0.3 * sunK;
      if (!warming) blobs.mesh.visible = present > 0;
      since += dt;
      if (since < CHECK_S) return;
      since = 0;
      evaluate();
    },
    stats: () => ({
      stalls: cars.length, present, cells: cells.length, farBlocks: blocks.size, lots: lots.length, nearTris,
      farTris: shapes[0] ? shapes[0].far.index.length / 3 : 0,
    }),
    refresh: () => evaluate(),
    cars: () => cars.map((c) => {
      const s = shapes[c.type].spec;
      return { x: c.x, y: c.y, heading: c.heading, type: s.id, length: s.length, width: s.width, height: s.height, lot: lots[c.lot].name, shown: c.shown };
    }),
    dispose() {
      removeEventListener('cmusim:warmup', onWarm);
      group.removeFromParent();
      for (const c of cells) {
        c.near.geometry.dispose();
        collider()?.remove?.(`parked:${c.i},${c.j}`);
      }
      for (const b of blocks.values()) b.mesh.geometry.dispose();
      blobs.mesh.geometry.dispose();
      (blobs.mesh.material as THREE.Material).dispose();
      dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'parking' } }));
    },
  };
}
