import * as THREE from 'three';
import { inGroundWorker } from '../groundWorker';
import { LEAF_M, leafTile, TILE, TURF_M, turfTile } from './lawn';

/**
 * The baked close-up textures of src/landscape/lawn.ts (mown turf, hedge leaves), drawn in the ground worker. Until they
 * are in, a texel of their mean stands in; low never asks for them.
 */
type Name = 'turf' | 'leaf';
export type CloseUpTiles = Record<Name, Uint8Array<ArrayBuffer>>;
export const drawCloseUp = (): CloseUpTiles => ({ turf: turfTile(), leaf: leafTile() });

const texture = (name: string, d: Uint8Array<ArrayBuffer>, size: number) => {
  const t = new THREE.DataTexture(d, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.name = name;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  return t;
};

let wanted = false, open = false, drawing = false;
const tiles: Partial<Record<Name, THREE.DataTexture>> = {};

function draw() {
  if (!wanted || !open || drawing) return;
  drawing = true;
  void inGroundWorker('tiles', null, drawCloseUp).then((r) => {
    for (const n of ['turf', 'leaf'] as const) {
      const old = tiles[n];
      tiles[n] = texture(`cm-${n}`, r[n], TILE);
      old?.dispose();
    }
  });
}

/** Ask for the textures: their means now, the tiles once loading is over. */
export function prepareCloseUp() {
  if (wanted) return;
  wanted = true;
  for (const n of ['turf', 'leaf'] as const) tiles[n] = texture(`cm-${n}`, new Uint8Array(n === 'turf' ? [128, 128, 40, 165] : [140, 128, 175, 255]), 1);
  draw();
}

/** Loading is over (src/main.ts): the tiles may take their 0.4 s of the worker now. The full ground's program is still
 *  compiling then, so nobody sees the lawn without them. */
export function openCloseUp() { open = true; draw(); }
const lazy = (n: Name) => ({ get value() { prepareCloseUp(); return tiles[n]!; } });

export const turfUniforms = { uGTurf: lazy('turf') };
export const leafUniforms = { uHedgeLeaf: lazy('leaf') };

/** the turf tile at local metres p, pixel footprint w (m): an explicit LOD, so it may sit in a branch */
export const GLSL_TURF = /* glsl */ `
uniform sampler2D uGTurf;
vec4 gTurf(vec2 p, float w) { return textureLod(uGTurf, p * ${(1 / TURF_M).toFixed(8)}, log2(max(w * ${(TILE / TURF_M).toFixed(1)}, 1e-3))); }
`;
/** leaf tile coordinates per metre */
export const LEAF_REPEAT = 1 / LEAF_M;
