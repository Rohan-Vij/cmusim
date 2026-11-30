import * as THREE from 'three';
import type { GroundFeature, Meta } from './data';
import { paintGround } from './groundcover';
import { terrainMaterial } from './render/materials';

/** Heightfield in the local frame with bilinear sampling. */
export class Terrain {
  readonly mesh: THREE.Mesh;
  private readonly h: Float32Array;
  private readonly t: Meta['terrain'];

  /** `ground` = OSM ground cover then hand-authored landscape surfaces (drawn in order, later on top). */
  constructor(meta: Meta, heights: Float32Array, ground: GroundFeature[]) {
    this.h = heights;
    this.t = meta.terrain;
    const { nx, ny, cell, x0, y0 } = this.t;
    const w = (nx - 1) * cell;
    const d = (ny - 1) * cell;

    // Build the grid directly in three.js coords: X = east, Y = up, Z = -north.
    const pos = new Float32Array(nx * ny * 3);
    const uv = new Float32Array(nx * ny * 2);
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const k = j * nx + i;
        pos[k * 3] = x0 + i * cell;
        pos[k * 3 + 1] = heights[k];
        pos[k * 3 + 2] = -(y0 + j * cell);
        uv[k * 2] = i / (nx - 1);
        uv[k * 2 + 1] = j / (ny - 1);
      }
    }
    const idx = new Uint32Array((nx - 1) * (ny - 1) * 6);
    let n = 0;
    for (let j = 0; j < ny - 1; j++) {
      for (let i = 0; i < nx - 1; i++) {
        const a = j * nx + i, b = a + 1, c = a + nx, e = c + 1;
        // CCW seen from above (+Y) in three coords
        idx[n++] = a; idx[n++] = b; idx[n++] = e;
        idx[n++] = a; idx[n++] = e; idx[n++] = c;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(new THREE.BufferAttribute(idx, 1));
    geo.computeVertexNormals();

    this.mesh = new THREE.Mesh(geo, terrainMaterial(paintGround(ground, { x0, y0, w, d })));
    this.mesh.receiveShadow = true;
    this.mesh.name = 'terrain';
  }

  /** Ground elevation at local (east, north). */
  heightAt(x: number, y: number): number {
    const { nx, ny, cell, x0, y0 } = this.t;
    const fx = Math.min(Math.max((x - x0) / cell, 0), nx - 1.001);
    const fy = Math.min(Math.max((y - y0) / cell, 0), ny - 1.001);
    const i = Math.floor(fx), j = Math.floor(fy);
    const tx = fx - i, ty = fy - j;
    const h = this.h;
    const a = h[j * nx + i] * (1 - tx) + h[j * nx + i + 1] * tx;
    const b = h[(j + 1) * nx + i] * (1 - tx) + h[(j + 1) * nx + i + 1] * tx;
    return a * (1 - ty) + b * ty;
  }

  bounds() {
    const { nx, ny, cell, x0, y0 } = this.t;
    return { minX: x0, minY: y0, maxX: x0 + (nx - 1) * cell, maxY: y0 + (ny - 1) * cell };
  }
}
