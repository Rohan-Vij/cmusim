import * as THREE from 'three';
import type { GroundFeature, Meta, Tree } from './data';
import { GroundMap, groundMaterial } from './groundcover';

/** Heightfield in the local frame. heightAt() interpolates on the same triangles the mesh uses. */
export class Terrain {
  readonly mesh: THREE.Mesh;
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

    this.ground = new GroundMap(ground, { x0, y0, w, d }, trees);
    this.mesh = new THREE.Mesh(geo, groundMaterial({ map: this.ground }));
    this.mesh.receiveShadow = true;
    this.mesh.name = 'terrain';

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
