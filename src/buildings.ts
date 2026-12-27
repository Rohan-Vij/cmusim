import * as THREE from 'three';
import type { Building, HeightSource, Part, XY, XYZ } from './data';
import { onQuality } from './landscape/util';
import { useOf } from './render/lightHours';
import { facadeMaterial } from './render/materials';

export const SOURCE_COLOURS: Record<HeightSource | 'model', string> = {
  override: '#9b59d0',
  osm_height: '#3fae5a',
  osm_levels: '#2bb3a8',
  lidar: '#f08c2e',
  default: '#e0413a',
  model: '#f4f4f4',
};
export const SOURCE_LABELS: Record<HeightSource | 'model', string> = {
  override: 'Override file',
  osm_height: 'OSM height tag',
  osm_levels: 'OSM building:levels',
  lidar: 'USGS lidar 2024',
  default: 'Default (no data)',
  model: 'Hand-built Blender model',
};


/** World cell size (contract C3): procedural buildings are merged per 64 m cell. */
export const BUILDING_CELL = 64;
/** Far blocks: 4 x 4 cells (256 m). A block entirely beyond BUILDING_FAR draws as one mesh instead of its cells. */
export const BUILDING_BLOCK = 4;
/** camera distance (m, to the block's bounds) beyond which a block draws as one mesh, per quality preset */
export const BUILDING_FAR: Record<string, number> = { low: 160, medium: 220, high: 300, ultra: 420 };
/**
 * Layer of the whole-campus `mesh`: no camera renders it (main pass = layer 0, sun = 0 + 3, warm-up = 29), so it only
 * serves collision and picking. Its descendants on layer 0 are what is drawn.
 */
const COLLISION_ONLY_LAYER = 30;

/** the `bid` attribute = building index + BID_USE x the building's use (render/lightHours.ts), as the facade shader reads it */
export const BID_USE = 4096;

const _cam = new THREE.Vector3();

/**
 * A 256 m block of building cells: the 64 m cell meshes near the camera, one block mesh (same vertex buffers, full
 * draw range) when the whole block is farther than `far`. A THREE.LOD subclass only so the renderer calls update()
 * during its scene walk, before the shadow passes; it has no LOD levels of its own.
 */
export class BuildingBlock extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  far = BUILDING_FAR.high;
  private showingFar = false;
  constructor(readonly cells: THREE.Mesh[], readonly whole: THREE.Mesh) {
    super();
    for (const c of cells) { this.add(c); this.bounds.union(c.geometry.boundingBox!); }
    whole.visible = false;
    this.add(whole);
  }
  override update(camera: THREE.Camera) {
    _cam.setFromMatrixPosition(camera.matrixWorld);
    const d = this.bounds.distanceToPoint(_cam);
    const far = this.showingFar ? d >= this.far * 0.95 : d >= this.far;
    if (far === this.showingFar) return;
    this.showingFar = far;
    this.whole.visible = far;
    for (const c of this.cells) c.visible = !far;
  }
}

/**
 * Procedural buildings (those without a hand-built model), merged per 64 m world cell (C3).
 *
 * All buildings are written into one set of vertex arrays, ordered by 256 m block and then by 64 m cell. `mesh`
 * ('buildings') views the whole arrays: it is the collision source 'procedural' and the target of buildingAt(), but
 * sits on a layer no camera draws. Under it, one BuildingBlock per 256 m block holds the drawn meshes: per-cell
 * meshes `buildings:<i>,<j>` (draw ranges of the block's buffers, tight bounds, frustum-culled, shadow-casting)
 * and `buildings:block:<i>,<j>`, the whole block in one draw for when it is far away (the only exception to C3's
 * one-cell-per-mesh rule: a far impostor, like a hero's LOD1). The GPU buffers are shared, so nothing is uploaded
 * twice. A building belongs to the cell of its footprint centre, so it is never split.
 */
export class BuildingMeshes {
  readonly mesh: THREE.Mesh;
  /** the drawn per-cell meshes */
  readonly cells: THREE.Mesh[] = [];
  /** 256 m blocks (children of `mesh`) */
  readonly blocks: BuildingBlock[] = [];
  /** building index per vertex -> buildings[] (for picking) */
  readonly buildings: Building[];
  private readonly normalColours: Float32Array;
  private readonly debugColours: Float32Array;
  private readonly colours: Float32Array;
  private readonly colourAttrs: THREE.BufferAttribute[] = [];

  constructor(buildings: Building[], skip: (b: Building) => boolean) {
    this.buildings = buildings;
    // bucket by cell of the footprint bounds centre
    const byCell = new Map<string, number[]>();
    buildings.forEach((b, bi) => {
      if (skip(b) || !b.parts.length) return;
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of b.parts) for (const [x, y] of p.outer) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
      const ci = Math.floor((x0 + x1) / 2 / BUILDING_CELL), cj = Math.floor((y0 + y1) / 2 / BUILDING_CELL);
      const key = `${ci},${cj}`;
      (byCell.get(key) ?? byCell.set(key, []).get(key)!).push(bi);
    });
    const blockOf = (key: string) => key.split(',').map((v) => Math.floor(Number(v) / BUILDING_BLOCK)).join(',');
    // block-major order, so every block's vertices are one contiguous range
    const order = [...byCell].map(([key, list]) => ({ key, block: blockOf(key), list }))
      .sort((a, b) => (a.block === b.block ? (a.key < b.key ? -1 : 1) : a.block < b.block ? -1 : 1));
    const pos: number[] = [], col: number[] = [], dbg: number[] = [], uv: number[] = [], bid: number[] = [], wallH: number[] = [];
    const ranges: { key: string; block: string; start: number; count: number }[] = [];
    const c = new THREE.Color(), d = new THREE.Color();
    for (const { key, block, list } of order) {
      const start = pos.length / 3;
      for (const bi of list) {
        const use = useOf(buildings[bi].type, buildings[bi].name) * BID_USE;
        for (const p of buildings[bi].parts) {
          d.set(SOURCE_COLOURS[p.heightSource] ?? '#888');
          const emit = (v: XYZ, colour: THREE.Color, u: number, w: number, top = 0) => {
            // local (x east, y north, z up) -> three (x, z, -y)
            pos.push(v[0], v[2], -v[1]);
            col.push(colour.r, colour.g, colour.b);
            dbg.push(d.r, d.g, d.b);
            uv.push(u, w);
            bid.push(bi + use);
            wallH.push(top);
          };
          c.set(p.colour);
          addWalls(p, p.outer, p.wallTop, c, emit);
          p.holes.forEach((h, k) => addWalls(p, h, p.holeTop[k], c, emit));
          c.set(p.roofColour);
          for (const f of p.roofFaces) addFace(f.ring, f.holes, c, emit, true);
          if (p.minHeight > 0.5) {
            c.set(p.colour).multiplyScalar(0.7);
            addFace(p.outer.map(([x, y]) => [x, y, p.bottom] as XYZ),
              p.holes.map((h) => h.map(([x, y]) => [x, y, p.bottom] as XYZ)), c, emit, false);
          }
        }
      }
      if (pos.length / 3 > start) ranges.push({ key, block, start, count: pos.length / 3 - start });
    }
    const P = new Float32Array(pos), UV = new Float32Array(uv), B = new Float32Array(bid), W = new Float32Array(wallH);
    this.normalColours = new Float32Array(col);
    this.debugColours = new Float32Array(dbg);
    this.colours = this.normalColours.slice();
    // flat normals of the non-indexed triangle soup (what computeVertexNormals gives it)
    const N = new Float32Array(P.length);
    const a = new THREE.Vector3(), b = new THREE.Vector3(), e = new THREE.Vector3();
    for (let i = 0; i < P.length; i += 9) {
      a.fromArray(P, i); b.fromArray(P, i + 3); e.fromArray(P, i + 6);
      e.sub(b); a.sub(b); e.cross(a).normalize();
      for (let k = 0; k < 9; k += 3) e.toArray(N, i + k);
    }

    const material = facadeMaterial();
    // whole-campus mesh: collision ('procedural' source) and picking only
    const whole = new THREE.BufferGeometry();
    whole.setAttribute('position', new THREE.BufferAttribute(P, 3));
    whole.setAttribute('bid', new THREE.BufferAttribute(B, 1));
    whole.computeBoundingBox();
    whole.computeBoundingSphere();
    this.mesh = new THREE.Mesh(whole, material);
    this.mesh.name = 'buildings';
    this.mesh.layers.set(COLLISION_ONLY_LAYER);
    this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.frustumCulled = true;

    const byBlock = new Map<string, typeof ranges>();
    for (const r of ranges) (byBlock.get(r.block) ?? byBlock.set(r.block, []).get(r.block)!).push(r);
    const box = new THREE.Box3(), v = new THREE.Vector3();
    for (const [blockKey, list] of byBlock) {
      const b0 = list[0].start, b1 = list[list.length - 1].start + list[list.length - 1].count;
      const view = (arr: Float32Array, size: number) => new THREE.BufferAttribute(arr.subarray(b0 * size, b1 * size), size);
      const attrs: Record<string, THREE.BufferAttribute> = {
        position: view(P, 3), normal: view(N, 3), color: view(this.colours, 3), uv: view(UV, 2), bid: view(B, 1),
        // wall height at each vertex (facade shader: parapet band, no windows above the top floor)
        wallH: view(W, 1),
      };
      this.colourAttrs.push(attrs.color);
      const geometry = (first: number, count: number) => {
        const geo = new THREE.BufferGeometry();
        for (const [k, a] of Object.entries(attrs)) geo.setAttribute(k, a);
        geo.setDrawRange(first, count);
        box.makeEmpty();
        for (let i = first; i < first + count; i++) box.expandByPoint(v.fromBufferAttribute(attrs.position, i));
        geo.boundingBox = box.clone();
        geo.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
        return geo;
      };
      const mesh = (geo: THREE.BufferGeometry, name: string) => {
        const m = new THREE.Mesh(geo, material);
        m.name = name;
        m.castShadow = m.receiveShadow = true;
        m.frustumCulled = true;
        m.userData.vertexStart = b0; // buildingAt(faceIndex, mesh): face indices count from the block's first vertex
        return m;
      };
      const cells = list.map((r) => mesh(geometry(r.start - b0, r.count), `buildings:${r.key}`));
      this.cells.push(...cells);
      const whole = mesh(geometry(0, b1 - b0), `buildings:block:${blockKey}`);
      whole.userData.noBatch = true;
      whole.userData.batchOf = cells; // drawn as the cells' ranges in one piece (src/render/sceneCull.ts)
      const block = new BuildingBlock(cells, whole);
      block.name = `buildings:blocks:${blockKey}`;
      this.blocks.push(block);
      this.mesh.add(block);
    }
    onQuality((q) => { for (const b of this.blocks) b.far = BUILDING_FAR[q] ?? BUILDING_FAR.high; });
  }

  setDebug(on: boolean) {
    dispatchEvent(new CustomEvent('cmusim:batching', { detail: !on })); // the merged draws keep their own copy of the colours
    this.colours.set(on ? this.debugColours : this.normalColours);
    for (const a of this.colourAttrs) a.needsUpdate = true;
    (this.mesh.material as THREE.MeshStandardMaterial).userData.uniforms.uWindows.value = on ? 0 : 1;
  }

  /** Building of a triangle of `mesh` (the whole-campus geometry), or of a drawn cell / block mesh when given. */
  buildingAt(faceIndex: number, cell?: THREE.Object3D): Building | undefined {
    const start = (cell?.userData.vertexStart as number | undefined) ?? 0;
    const bid = this.mesh.geometry.getAttribute('bid');
    return this.buildings[bid.getX(start + faceIndex * 3) % BID_USE];
  }
}

type Emit = (v: XYZ, c: THREE.Color, u: number, w: number, top?: number) => void;

function addWalls(p: Part, ring: XY[], tops: number[], c: THREE.Color, emit: Emit) {
  let along = 0;
  const n = ring.length;
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    const [x0, y0] = ring[i], [x1, y1] = ring[j];
    const len = Math.hypot(x1 - x0, y1 - y0);
    if (len < 1e-4) continue;
    const b = p.bottom, t0 = tops[i], t1 = tops[j];
    const h0 = 0, ht0 = t0 - b, ht1 = t1 - b;
    // Ring orientation (CCW outer / CW holes) gives outward-facing triangles.
    const A: XYZ = [x0, y0, b], B: XYZ = [x1, y1, b], C: XYZ = [x1, y1, t1], D: XYZ = [x0, y0, t0];
    emit(A, c, along, h0, ht0); emit(B, c, along + len, h0, ht1); emit(C, c, along + len, ht1, ht1);
    emit(A, c, along, h0, ht0); emit(C, c, along + len, ht1, ht1); emit(D, c, along, ht0, ht0);
    along += len;
  }
}

function addFace(ring: XYZ[], holes: XYZ[][], c: THREE.Color, emit: Emit, up: boolean) {
  if (ring.length < 3) return;
  const contour = ring.map(([x, y]) => new THREE.Vector2(x, y));
  const holeV = holes.map((h) => h.map(([x, y]) => new THREE.Vector2(x, y)));
  const all = ring.concat(...holes);
  const tris = THREE.ShapeUtils.triangulateShape(contour, holeV);
  for (const [a, b, d] of tris) {
    const A = all[a], B = all[b], D = all[d];
    // orientation: upward-facing roofs need CCW seen from above
    const cross = (B[0] - A[0]) * (D[1] - A[1]) - (B[1] - A[1]) * (D[0] - A[0]);
    const ccw = cross > 0;
    const [p, q, r] = ccw === up ? [A, B, D] : [A, D, B];
    emit(p, c, -1, -1); emit(q, c, -1, -1); emit(r, c, -1, -1);
  }
}
