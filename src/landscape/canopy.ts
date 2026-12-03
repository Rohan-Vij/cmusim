import * as THREE from 'three';
import { solidMesh } from './solidTrees';
import { leafState, SPECIES, type TreeInner } from './trees';

/**
 * Canopy shells (low preset only; loaded by src/landscape/treeLow.ts): each dense wood of public/data/canopy.json
 * (pipeline/build_canopy.py: lidar canopy top, closed canopy, 25 m from any path, road or building) as ONE lumpy
 * low-poly surface on its vertex grid, instead of the trees listed in its `hide`, which the caller stops drawing.
 *
 * Colour per vertex: a mixed-woods species picked per 12 m patch (bilinear between patches), its seasonal leaf
 * colour and leaf density from the same phenology as the trees (leafState), bare twig grey-brown where the leaves
 * are off, conifer green by the wood's conifer share, times a fake AO from the pipeline (dark down the skirt to the
 * ground, light on the canopy top). The shell is an InstancedMesh of one instance with the solid-tree material, so
 * it adds no program; its instance sits high above the wood so the foliage wind sway (by height above the instance
 * origin) leaves it still, and the colours make up for that kind's height gradient (x 0.62 at the bottom).
 * Never casts (the trees' ground blobs stand in); receives shadows.
 */
export interface CanopyShells { group: THREE.Group; hide: string[]; triangles: number }

interface Wood {
  id: string; x0: number; y0: number; cell: number; nx: number; ny: number; z0: number; zs: number;
  z: string; ao: string; con: string; hide: string[];
}

const PALETTE = ['red_oak', 'red_maple', 'sugar_maple', 'tulip_tree', 'pin_oak', 'white_oak', 'norway_maple', 'sweetgum', 'red_maple', 'red_oak'];
const PATCH = 12;
const BARE = new THREE.Color('#8f8576');
const PINE = new THREE.Color('#2f4f33');

const bytes = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const hash = (a: number, b: number, k: number) => {
  const s = Math.sin(a * 127.1 + b * 311.7 + k * 74.7) * 43758.5453;
  return s - Math.floor(s);
};

export async function loadCanopy(inner: TreeInner): Promise<CanopyShells> {
  const r = await fetch(`${import.meta.env.BASE_URL}data/canopy.json`);
  if (!r.ok) throw new Error(`data/canopy.json: HTTP ${r.status}`);
  const data = (await r.json()) as { woods?: Wood[] };
  const group = new THREE.Group();
  group.name = 'trees:canopy';
  group.matrixAutoUpdate = false;
  const hide: string[] = [];
  let triangles = 0;
  const patches = new Map<string, THREE.Color>();
  const patch = (pi: number, pj: number) => {
    const key = `${pi},${pj}`;
    let c = patches.get(key);
    if (!c) {
      const sp = SPECIES[PALETTE[Math.floor(hash(pi, pj, 1) * PALETTE.length)]];
      c = new THREE.Color();
      const leaf = leafState(sp, inner.doy, hash(pi, pj, 2), c);
      c.lerpColors(BARE, c, THREE.MathUtils.smoothstep(leaf, 0.05, 0.6)).offsetHSL(0, 0, (hash(pi, pj, 3) - 0.5) * 0.05);
      patches.set(key, c);
    }
    return c;
  };
  const tmp = new THREE.Color(), a = new THREE.Color(), b = new THREE.Color();
  for (const w of data.woods ?? []) {
    const n = w.nx * w.ny;
    const zb = bytes(w.z), ao = bytes(w.ao), con = bytes(w.con);
    const zq = new Uint16Array(zb.buffer, zb.byteOffset, n);
    const vid = new Int32Array(n).fill(-1);
    let count = 0, zMax = -Infinity;
    for (let k = 0; k < n; k++) if (zq[k] !== 0xffff) { vid[k] = count++; zMax = Math.max(zMax, w.z0 + zq[k] * w.zs); }
    if (!count) continue;
    const cx = w.x0 + (w.nx - 1) * w.cell / 2, cy = w.y0 + (w.ny - 1) * w.cell / 2, top = zMax + 60;
    const pos = new Float32Array(count * 3), col = new Float32Array(count * 3);
    for (let j = 0; j < w.ny; j++) for (let i = 0; i < w.nx; i++) {
      const k = j * w.nx + i, v = vid[k];
      if (v < 0) continue;
      const x = w.x0 + i * w.cell, y = w.y0 + j * w.cell, z = w.z0 + zq[k] * w.zs;
      pos[v * 3] = x - cx;
      pos[v * 3 + 1] = z - top;
      pos[v * 3 + 2] = -(y - cy);
      // species patches, bilinear
      const fx = x / PATCH, fy = y / PATCH, pi = Math.floor(fx), pj = Math.floor(fy), tx = fx - pi, ty = fy - pj;
      a.copy(patch(pi, pj)).lerp(patch(pi + 1, pj), tx);
      b.copy(patch(pi, pj + 1)).lerp(patch(pi + 1, pj + 1), tx);
      tmp.copy(a).lerp(b, ty).lerp(PINE, con[k] / 255);
      // leaf-off woods read as a flatter, hazier grey-brown (less AO contrast) than a leafy canopy
      const leafy = tmp.g - tmp.r > 0.02;
      const shade = (leafy ? 0.42 + 0.68 * (ao[k] / 255) : 0.72 + 0.3 * (ao[k] / 255)) * (0.94 + 0.12 * hash(i, j, 4)) / 0.62;
      col[v * 3] = tmp.r * shade;
      col[v * 3 + 1] = tmp.g * shade;
      col[v * 3 + 2] = tmp.b * shade;
    }
    const idx: number[] = [];
    for (let j = 0; j < w.ny - 1; j++) for (let i = 0; i < w.nx - 1; i++) {
      const A = vid[j * w.nx + i], B = vid[j * w.nx + i + 1], C = vid[(j + 1) * w.nx + i], D = vid[(j + 1) * w.nx + i + 1];
      const m = (A >= 0 ? 1 : 0) + (B >= 0 ? 1 : 0) + (C >= 0 ? 1 : 0) + (D >= 0 ? 1 : 0);
      // (east, north) a b / c d -> three (x, up, -north): a b c and b d c face up
      if (m === 4) idx.push(A, B, C, B, D, C);
      else if (m === 3) idx.push(...(A < 0 ? [B, D, C] : B < 0 ? [A, D, C] : C < 0 ? [A, B, D] : [A, B, C]));
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('aTrunk', new THREE.BufferAttribute(new Float32Array(count), 1));
    g.setIndex(idx);
    g.computeVertexNormals();
    g.computeBoundingSphere();
    const im = solidMesh(g, 1);
    im.setMatrixAt(0, new THREE.Matrix4().makeTranslation(cx, top, -cy));
    im.computeBoundingSphere();
    im.name = `trees:canopy:${w.id}`;
    im.castShadow = false;
    im.receiveShadow = true;
    group.add(im);
    hide.push(...w.hide);
    triangles += idx.length / 3;
  }
  return { group, hide, triangles };
}
