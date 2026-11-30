import * as THREE from 'three';
import type { GroundFeature, Meta } from './data';

// Stylized flat ground-cover colours.
const GROUND_COLOURS: Record<string, string> = {
  base: '#8fae6b',
  grass: '#86b061',
  forest: '#5f8a4a',
  scrub: '#7a9a55',
  sand: '#d8c9a0',
  water: '#6f9fc4',
  paved_area: '#cfc8bb',
  parking: '#8f8f8c',
  pitch: '#5e9e56',
  road: '#5f6166',
  sidewalk: '#cbc5ba',
  path: '#d4cbbb',
  steps: '#b8afa1',
  // hand-authored landscape surfaces (data/landscape/*.json)
  lawn: '#7fb35a',
  planting: '#5d7f3e',
  mulch: '#6e4f37',
  pavers_light: '#d9d0c0',
  pavers_dark: '#9d958b',
  brick_pavers: '#a8604a',
  concrete: '#cfcbc3',
  asphalt: '#585a5f',
  gravel: '#c9bea6',
  stone: '#b3aa98',
  crosswalk: '#e9e7e1',
  sports: '#4f9a52',
  wood_deck: '#9a7350',
};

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

    const tex = paintGround(ground, x0, y0, w, d);
    const mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95, metalness: 0 });
    this.mesh = new THREE.Mesh(geo, mat);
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

function paintGround(features: GroundFeature[], x0: number, y0: number, w: number, d: number) {
  const size = 4096;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = GROUND_COLOURS.base;
  ctx.fillRect(0, 0, size, size);
  const sx = size / w, sy = size / d;
  for (const f of features) {
    ctx.fillStyle = GROUND_COLOURS[f.cls] ?? '#999';
    ctx.beginPath();
    for (const ring of f.rings) {
      ring.forEach(([x, y], k) => {
        const px = (x - x0) * sx;
        const py = (y0 + d - y) * sy; // canvas row 0 = north edge (texture flipY maps it to v = 1)
        if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.closePath();
    }
    ctx.fill('evenodd');
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}
