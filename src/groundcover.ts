import * as THREE from 'three';
import type { GroundFeature } from './data';

/**
 * Ground-cover texture painted onto the terrain: OSM ground classes first, then
 * hand-authored landscape surfaces (data/landscape/*.json) in order, later on top.
 * Owned by the landscape renderer; terrain.ts just drapes the result.
 */
export const GROUND_COLOURS: Record<string, string> = {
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
  // hand-authored landscape surfaces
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

export interface GroundBounds { x0: number; y0: number; w: number; d: number }

export function paintGround(features: GroundFeature[], b: GroundBounds): THREE.Texture {
  const size = 4096;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = GROUND_COLOURS.base;
  ctx.fillRect(0, 0, size, size);
  const sx = size / b.w, sy = size / b.d;
  for (const f of features) {
    ctx.fillStyle = GROUND_COLOURS[f.cls] ?? '#999';
    ctx.beginPath();
    for (const ring of f.rings) {
      ring.forEach(([x, y], k) => {
        const px = (x - b.x0) * sx;
        const py = (b.y0 + b.d - y) * sy; // canvas row 0 = north edge (texture flipY maps it to v = 1)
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
