import * as THREE from 'three';
import type { GroundFeature, Meta, Tree } from './data';
import { GroundMap, groundMaterial } from './groundcover';
import { gridHeight } from './heightGrid';
import { onQuality } from './landscape/util';
import { renderUniforms } from './render/materials';
import { cutHole, type GroundHole } from './terrainHole';

/**
 * Terrain tiles: TILE_CELLS x TILE_CELLS grid cells each (128 m at 1 m cells), so the tile count grows with the map
 * instead of the tiles growing. Every tile is a TerrainLOD with three meshes (every 1st / 2nd / 4th grid node),
 * chosen by the camera's distance to the tile's bounds. Coarse levels hang a skirt below their edges that hides the
 * cracks where they meet a finer neighbour. heightAt() always answers from the full-resolution grid.
 */
const TILE_CELLS = 128;
const LOD_STEPS = [1, 2, 4];
/** skirt depth (m) per LOD step: deeper than the worst height error of a coarse edge on campus */
const SKIRT: Record<number, number> = { 2: 3, 4: 6 };
/** camera distance (m, to the tile's bounds) where the 2 m / 4 m levels take over, per quality preset */
export const TERRAIN_LOD: Record<string, [number, number]> = {
  low: [110, 300],
  medium: [150, 380],
  high: [200, 480],
  ultra: [280, 640],
};

/** drawn after every other opaque object (the default order, 0) and before the sky dome (1e6): three sorts opaque
 *  objects by material before depth, so without this the ground is shaded behind buildings, trees and walls */
const TERRAIN_ORDER = 100;

const _camPos = new THREE.Vector3();

/** THREE.LOD measured to the tile's world bounds (0 inside them), like the landscape's ChunkLOD / TileLOD. */
export class TerrainLOD extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  override update(camera: THREE.Camera) {
    const levels = this.levels;
    if (levels.length <= 1) return;
    _camPos.setFromMatrixPosition(camera.matrixWorld);
    const distance = this.bounds.distanceToPoint(_camPos);
    levels[0].object.visible = true;
    let i = 1;
    for (; i < levels.length; i++) {
      let d = levels[i].distance;
      if (levels[i].object.visible) d -= d * levels[i].hysteresis;
      if (distance >= d) {
        levels[i - 1].object.visible = false;
        levels[i].object.visible = true;
      } else break;
    }
    (this as unknown as { _currentLevel: number })._currentLevel = i - 1;
    for (; i < levels.length; i++) levels[i].object.visible = false;
  }
}

/**
 * Vertex normals of the whole heightfield mesh in three.js coords (X east, Y up, Z south), [ny][nx][3].
 * Closed form of what BufferGeometry.computeVertexNormals gives for this mesh: every triangle has the same projected
 * area, so the area-weighted sum of face normals at a vertex is (-sum gx, count, sum gy) over the up-to-6 triangles
 * (a-b-e / a-e-c split) touching it. One O(n) pass; matches computeVertexNormals to float precision. (Plain central
 * differences differ from it by up to ~27 degrees at retaining walls and DEM patches, which shows in the lighting.)
 */
export function gridNormals(hts: Float32Array, nx: number, ny: number, cell: number): Float32Array {
  const out = new Float32Array(nx * ny * 3);
  const inv = 1 / cell;
  const put = (k: number, sx: number, sy: number, n: number) => {
    const x = -sx * inv, z = sy * inv;
    const l = 1 / Math.sqrt(x * x + n * n + z * z);
    out[k * 3] = x * l; out[k * 3 + 1] = n * l; out[k * 3 + 2] = z * l;
  };
  // border vertices: sum whichever of the 6 triangles exist
  const border = (i: number, j: number) => {
    const k = j * nx + i, hk = hts[k];
    let sx = 0, sy = 0, n = 0;
    const iE = i < nx - 1, iW = i > 0, jN = j < ny - 1, jS = j > 0;
    if (iE && jN) { // cell (i, j): a-b-e and a-e-c
      sx += (hts[k + 1] - hk) + (hts[k + nx + 1] - hts[k + nx]);
      sy += (hts[k + nx + 1] - hts[k + 1]) + (hts[k + nx] - hk);
      n += 2;
    }
    if (iW && jN) { sx += hk - hts[k - 1]; sy += hts[k + nx] - hk; n += 1; } // cell (i-1, j): a-b-e
    if (iW && jS) { // cell (i-1, j-1): a-b-e and a-e-c
      sx += (hts[k - nx] - hts[k - nx - 1]) + (hk - hts[k - 1]);
      sy += (hk - hts[k - nx]) + (hts[k - 1] - hts[k - nx - 1]);
      n += 2;
    }
    if (iE && jS) { sx += hts[k + 1] - hk; sy += hk - hts[k - nx]; n += 1; } // cell (i, j-1): a-e-c
    put(k, sx, sy, n);
  };
  for (let i = 0; i < nx; i++) { border(i, 0); border(i, ny - 1); }
  for (let j = 1; j < ny - 1; j++) {
    border(0, j);
    border(nx - 1, j);
    // interior: 2(E - W) + (NE - N) + (S - SW) along x, 2(N - S) + (NE - E) + (W - SW) along y, 6 triangles
    for (let k = j * nx + 1, end = j * nx + nx - 1, o = k * 3; k < end; k++, o += 3) {
      const hE = hts[k + 1], hW = hts[k - 1], hN = hts[k + nx], hS = hts[k - nx];
      const hNE = hts[k + nx + 1], hSW = hts[k - nx - 1];
      const x = -(2 * (hE - hW) + (hNE - hN) + (hS - hSW)) * inv;
      const z = (2 * (hN - hS) + (hNE - hE) + (hW - hSW)) * inv;
      const l = 1 / Math.sqrt(x * x + 36 + z * z);
      out[o] = x * l; out[o + 1] = 6 * l; out[o + 2] = z * l;
    }
  }
  return out;
}

/** drop a buffer's CPU copy once it is on the GPU (normals are never read back on the CPU) */
function releaseAfterUpload(attr: THREE.BufferAttribute) {
  attr.onUpload(() => { (attr as unknown as { array: ArrayLike<number> | null }).array = null; });
}

/** Grid indices i0, i0 + step, ... up to and always including i1 (the shared tile edge). */
function stepIndices(i0: number, i1: number, step: number): number[] {
  const out: number[] = [];
  for (let i = i0; i < i1; i += step) out.push(i);
  out.push(i1);
  return out;
}

/**
 * One terrain tile over grid nodes [i0..i1] x [j0..j1] at every `step`-th node, in three.js coords
 * (X = east, Y = up, Z = -north). Coarse levels (step > 1) get a skirt: a copy of the edge ring lowered by
 * SKIRT[step] metres and stitched to the edge, so a finer neighbour never shows a crack.
 */
function tileGeometry(heights: Float32Array, normals: Float32Array, t: Meta['terrain'],
  i0: number, i1: number, j0: number, j1: number, step: number): THREE.BufferGeometry {
  const { nx, cell, x0, y0 } = t;
  const is = stepIndices(i0, i1, step), js = stepIndices(j0, j1, step);
  const tw = is.length, th = js.length;
  const skirt = SKIRT[step] ?? 0;
  const ring = skirt ? 2 * (tw - 1) + 2 * (th - 1) : 0;
  const nv = tw * th + ring;
  const pos = new Float32Array(nv * 3), nrm = new Int16Array(nv * 4); // (the ground shader works from the position: no uv)
  const put = (v: number, gi: number, gj: number, drop: number) => {
    const k = gj * nx + gi;
    pos[v * 3] = x0 + gi * cell;
    pos[v * 3 + 1] = heights[k] - drop;
    pos[v * 3 + 2] = -(y0 + gj * cell);
    for (let a = 0; a < 3; a++) nrm[v * 4 + a] = Math.round(normals[k * 3 + a] * 32767);
  };
  for (let j = 0, v = 0; j < th; j++) for (let i = 0; i < tw; i++, v++) put(v, is[i], js[j], 0);
  const quads = (tw - 1) * (th - 1);
  const idx = nv > 65535 ? new Uint32Array(quads * 6 + ring * 12) : new Uint16Array(quads * 6 + ring * 12);
  let n = 0;
  for (let j = 0; j < th - 1; j++) {
    for (let i = 0; i < tw - 1; i++) {
      const a = j * tw + i, b = a + 1, c = a + tw, e = c + 1;
      // CCW seen from above (+Y) in three coords; the same a-b-e / a-e-c split as heightAt()
      idx[n++] = a; idx[n++] = b; idx[n++] = e;
      idx[n++] = a; idx[n++] = e; idx[n++] = c;
    }
  }
  if (skirt) {
    // the edge ring: south edge west -> east, east edge south -> north, north edge east -> west, west edge north -> south
    const edge: number[] = [];
    for (let i = 0; i < tw - 1; i++) edge.push(i);
    for (let j = 0; j < th - 1; j++) edge.push(j * tw + tw - 1);
    for (let i = tw - 1; i > 0; i--) edge.push((th - 1) * tw + i);
    for (let j = th - 1; j > 0; j--) edge.push(j * tw);
    const base = tw * th;
    edge.forEach((v, k) => put(base + k, is[v % tw], js[Math.floor(v / tw)], skirt));
    for (let k = 0; k < ring; k++) {
      const a = edge[k], b = edge[(k + 1) % ring], a2 = base + k, b2 = base + ((k + 1) % ring);
      // a vertical strip under the edge, both windings (the ground material is front-sided)
      idx[n++] = a; idx[n++] = a2; idx[n++] = b2; idx[n++] = a; idx[n++] = b2; idx[n++] = b;
      idx[n++] = a; idx[n++] = b2; idx[n++] = a2; idx[n++] = a; idx[n++] = b; idx[n++] = b2;
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const nAttr = new THREE.BufferAttribute(nrm, 4, true);
  releaseAfterUpload(nAttr);
  geo.setAttribute('normal', nAttr);
  geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  return geo;
}

/** Heightfield in the local frame. heightAt() interpolates on the same triangles the mesh uses. */
export class Terrain {
  /** Group 'terrain' of 128 m TerrainLOD tiles (1 / 2 / 4 m levels) sharing one material (just add it to the scene). */
  readonly tiles: TerrainLOD[];
  readonly mesh: THREE.Object3D;
  /** ground-cover class map (see src/groundcover.ts), also sampled by grass / plant scatter */
  readonly ground: GroundMap;
  /** heights as an R32F texture for vertex shaders (grass ring) */
  readonly heightTex: THREE.DataTexture;
  private readonly h: Float32Array;
  /** tile edges in grid nodes along x and y */
  private readonly cuts: [number[], number[]];
  private readonly t: Meta['terrain'];

  /** `ground` = OSM ground cover then hand-authored landscape surfaces (drawn in order, later on top). */
  constructor(meta: Meta, heights: Float32Array, ground: GroundFeature[], trees: Tree[] = []) {
    this.h = heights;
    this.t = meta.terrain;
    const { nx, ny, cell, x0, y0 } = this.t;
    const w = (nx - 1) * cell;
    const d = (ny - 1) * cell;

    this.ground = new GroundMap(ground, { x0, y0, w, d }, trees);
    const material = groundMaterial({ map: this.ground });
    const group = new THREE.Group();
    group.name = 'terrain';
    group.matrixAutoUpdate = false;

    // Tile edges in cells; neighbouring tiles share their edge row/column of vertices (identical normals, no seams
    // between tiles of the same level).
    const cuts = (n: number) => {
      const k = Math.max(1, Math.ceil((n - 1) / TILE_CELLS));
      return Array.from({ length: k + 1 }, (_, t) => Math.round((t * (n - 1)) / k));
    };
    const cutsX = cuts(nx), cutsY = cuts(ny);
    this.cuts = [cutsX, cutsY];
    const tn = performance.now();
    const allNormals = gridNormals(heights, nx, ny, cell);
    performance.measure('cm:terrain-normals', { start: tn, end: performance.now() });

    const lods: TerrainLOD[] = [];
    for (let ty = 0; ty < cutsY.length - 1; ty++) {
      for (let tx = 0; tx < cutsX.length - 1; tx++) {
        const lod = new TerrainLOD();
        lod.name = `terrain-tile-${tx}-${ty}`;
        lod.matrixAutoUpdate = false;
        LOD_STEPS.forEach((step, level) => {
          const geo = tileGeometry(heights, allNormals, this.t, cutsX[tx], cutsX[tx + 1], cutsY[ty], cutsY[ty + 1], step);
          const mesh = new THREE.Mesh(geo, material);
          mesh.name = level ? `terrain-tile-${tx}-${ty}:lod${level}` : `terrain-tile-${tx}-${ty}`;
          mesh.receiveShadow = true;
          mesh.renderOrder = TERRAIN_ORDER;
          mesh.frustumCulled = true;
          mesh.matrixAutoUpdate = false;
          mesh.updateMatrix();
          if (level === 0) lod.bounds.copy(geo.boundingBox!);
          lod.addLevel(mesh, 0, 0.1);
        });
        lods.push(lod);
        group.add(lod);
      }
    }
    this.tiles = lods;
    onQuality((q) => {
      const [d1, d2] = TERRAIN_LOD[q] ?? TERRAIN_LOD.high;
      for (const lod of lods) { lod.levels[1].distance = d1; lod.levels[2].distance = d2; }
    });
    group.updateMatrix();
    this.mesh = group;

    this.heightTex = new THREE.DataTexture(heights, nx, ny, THREE.RedFormat, THREE.FloatType);
    this.heightTex.magFilter = this.heightTex.minFilter = THREE.NearestFilter;
    this.heightTex.needsUpdate = true;
    // the facades' wall-base grime measures the height above this terrain (shaderchunks.ts CM_MASONRY)
    renderUniforms.uCmHeights.value = this.heightTex;
    renderUniforms.uCmHGrid.value.set(x0, y0, cell, nx);
  }

  /** Ground elevation at local (east, north), on the mesh's triangles (a-b-e / a-e-c split). */
  /**
   * A space dug under the terrain (the railway's tunnel bore, src/railway.ts boreVolume): for a point (x, y) at height
   * z it returns the floor there when the point is inside it, else null. Only heightAt() calls that pass a height
   * consult it (the player, the camera, the swing); everything else sees the terrain's surface.
   */
  underground: ((x: number, y: number, z: number) => number | null) | null = null;

  /** Terrain height at local (x, y); with `z`, a point inside an `underground` space gets that space's floor. */
  heightAt(x: number, y: number, z?: number): number {
    if (z !== undefined && this.underground) {
      const f = this.underground(x, y, z);
      if (f !== null) return f;
    }
    return gridHeight(this.h, this.t, x, y);
  }

  /** How far (m, >= 0) the coarser drawn levels stand above the real ground at (x, y): what lies on it is lifted by it. */
  coarseRise(x: number, y: number): number {
    const { nx, ny, cell, x0, y0 } = this.t, h = this.h;
    const fx = Math.min(Math.max((x - x0) / cell, 0), nx - 1.001), fy = Math.min(Math.max((y - y0) / cell, 0), ny - 1.001);
    const cx = this.cuts[0], cy = this.cuts[1];
    let u = Math.min(Math.floor(fx / (TILE_CELLS + 1)), cx.length - 2), v = Math.min(Math.floor(fy / (TILE_CELLS + 1)), cy.length - 2);
    while (u < cx.length - 2 && fx >= cx[u + 1]) u++; // (no tile is wider than TILE_CELLS: the guess is never too far)
    while (v < cy.length - 2 && fy >= cy[v + 1]) v++;
    let top = -Infinity;
    for (let l = 1; l < LOD_STEPS.length; l++) {
      const step = LOD_STEPS[l];
      const i0 = cx[u] + Math.floor((fx - cx[u]) / step) * step, i1 = Math.min(i0 + step, cx[u + 1]), tx = (fx - i0) / (i1 - i0);
      const j0 = cy[v] + Math.floor((fy - cy[v]) / step) * step, j1 = Math.min(j0 + step, cy[v + 1]), ty = (fy - j0) / (j1 - j0);
      const a = h[j0 * nx + i0], b = h[j0 * nx + i1], c = h[j1 * nx + i0], e = h[j1 * nx + i1];
      top = Math.max(top, tx >= ty ? a + (b - a) * tx + (e - b) * ty : a + (e - c) * tx + (c - a) * ty);
    }
    return Math.max(0, top - gridHeight(h, this.t, x, y));
  }

  /** Leave a box out of the drawn ground (heightAt() is unchanged). Before the first frame. */
  cut(hole: GroundHole) {
    const reach = Math.hypot(Math.max(Math.abs(hole.u0), Math.abs(hole.u1)), hole.half);
    for (const lod of this.tiles) {
      const b = lod.bounds;
      if (hole.x + reach < b.min.x || hole.x - reach > b.max.x || -hole.y + reach < b.min.z || -hole.y - reach > b.max.z) continue;
      for (const l of lod.levels) cutHole((l.object as THREE.Mesh).geometry, hole);
    }
  }

  bounds() {
    const { nx, ny, cell, x0, y0 } = this.t;
    return { minX: x0, minY: y0, maxX: x0 + (nx - 1) * cell, maxY: y0 + (ny - 1) * cell };
  }

  /** Terrain grid description for shaders: (x0, y0, cell, nx) */
  grid() {
    const { nx, cell, x0, y0 } = this.t;
    return new THREE.Vector4(x0, y0, cell, nx);
  }
}
