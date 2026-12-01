import * as THREE from 'three';
import type { GroundFeature, Meta, Tree } from './data';
import { GroundMap, groundMaterial } from './groundcover';

/** Terrain tiles per side: 8 x 8 meshes, each frustum-culled on its own (C3-style tight bounds, Uint16 indices). */
const TILES = 8;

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

/** Heightfield in the local frame. heightAt() interpolates on the same triangles the mesh uses. */
export class Terrain {
  /** Group 'terrain' of 8 x 8 frustum-culled tile meshes sharing one material (just add it to the scene). */
  readonly mesh: THREE.Object3D;
  /** ground-cover class map (see src/groundcover.ts), also sampled by grass / plant scatter */
  readonly ground: GroundMap;
  /** heights as an R32F texture for vertex shaders (grass ring) */
  readonly heightTex: THREE.DataTexture;
  private readonly h: Float32Array;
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

    // Tile edges in cells; neighbouring tiles share their edge row/column of vertices (identical normals, no seams).
    const cutsX = Array.from({ length: TILES + 1 }, (_, t) => Math.round((t * (nx - 1)) / TILES));
    const cutsY = Array.from({ length: TILES + 1 }, (_, t) => Math.round((t * (ny - 1)) / TILES));
    const tn = performance.now();
    const allNormals = gridNormals(heights, nx, ny, cell);
    performance.measure('cm:terrain-normals', { start: tn, end: performance.now() });

    // Build each tile directly in three.js coords: X = east, Y = up, Z = -north.
    for (let ty = 0; ty < TILES; ty++) {
      for (let tx = 0; tx < TILES; tx++) {
        const i0 = cutsX[tx], j0 = cutsY[ty];
        const tw = cutsX[tx + 1] - i0 + 1, th = cutsY[ty + 1] - j0 + 1;
        const pos = new Float32Array(tw * th * 3);
        const nrmArr = new Float32Array(tw * th * 3);
        for (let j = 0; j < th; j++) {
          const from = ((j0 + j) * nx + i0) * 3;
          nrmArr.set(allNormals.subarray(from, from + tw * 3), j * tw * 3);
        }
        const uv = new Float32Array(tw * th * 2);
        for (let j = 0, v = 0; j < th; j++) {
          for (let i = 0; i < tw; i++, v++) {
            const gi = i0 + i, gj = j0 + j;
            pos[v * 3] = x0 + gi * cell;
            pos[v * 3 + 1] = heights[gj * nx + gi];
            pos[v * 3 + 2] = -(y0 + gj * cell);
            uv[v * 2] = gi / (nx - 1);
            uv[v * 2 + 1] = gj / (ny - 1);
          }
        }
        const idx = new Uint16Array((tw - 1) * (th - 1) * 6);
        let n = 0;
        for (let j = 0; j < th - 1; j++) {
          for (let i = 0; i < tw - 1; i++) {
            const a = j * tw + i, b = a + 1, c = a + tw, e = c + 1;
            // CCW seen from above (+Y) in three coords
            idx[n++] = a; idx[n++] = b; idx[n++] = e;
            idx[n++] = a; idx[n++] = e; idx[n++] = c;
          }
        }
        const geo = new THREE.BufferGeometry();
        geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        const nrm = new THREE.BufferAttribute(nrmArr, 3);
        releaseAfterUpload(nrm);
        geo.setAttribute('normal', nrm);
        geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
        geo.setIndex(new THREE.BufferAttribute(idx, 1));
        geo.computeBoundingBox();
        geo.computeBoundingSphere();
        const mesh = new THREE.Mesh(geo, material);
        mesh.name = `terrain-tile-${tx}-${ty}`;
        mesh.receiveShadow = true;
        mesh.frustumCulled = true;
        mesh.matrixAutoUpdate = false;
        mesh.updateMatrix();
        group.add(mesh);
      }
    }
    group.updateMatrix();
    this.mesh = group;

    this.heightTex = new THREE.DataTexture(heights, nx, ny, THREE.RedFormat, THREE.FloatType);
    this.heightTex.magFilter = this.heightTex.minFilter = THREE.NearestFilter;
    this.heightTex.needsUpdate = true;
  }

  /** Ground elevation at local (east, north), on the mesh's triangles (a-b-e / a-e-c split). */
  heightAt(x: number, y: number): number {
    const { nx, ny, cell, x0, y0 } = this.t;
    const fx = Math.min(Math.max((x - x0) / cell, 0), nx - 1.001);
    const fy = Math.min(Math.max((y - y0) / cell, 0), ny - 1.001);
    const i = Math.floor(fx), j = Math.floor(fy);
    const tx = fx - i, ty = fy - j;
    const h = this.h;
    const a = h[j * nx + i], b = h[j * nx + i + 1], c = h[(j + 1) * nx + i], e = h[(j + 1) * nx + i + 1];
    return tx >= ty ? a + (b - a) * tx + (e - b) * ty : a + (e - c) * tx + (c - a) * ty;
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
