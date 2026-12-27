import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { buildBridges } from '../src/bridges';
import { BuildingMeshes } from '../src/buildings';
import { decodeTerrain, type Building, type GroundFeature, type Landscape, type Meta, type Tree } from '../src/data';
import { GroundMap } from '../src/groundcover';
import { gridHeight } from '../src/heightGrid';
import { buildProxies } from '../src/heroes/proxies';
import { buildLines } from '../src/landscape/lines';
import { carveTrackBed, type RailwayData } from '../src/railway';

/**
 * The world scripts/bounce-bake.mjs traces, built in Node with the app's own code: hero shells, procedural buildings,
 * bridges, walls and hedges, and the ground, as one triangle soup with a colour per triangle (three.js frame, linear).
 */
export interface BounceScene {
  /** 9 per triangle; the ground's come first (`ground` of them) */
  tris: Float32Array;
  /** rgb per triangle: how much light it sends back */
  albedo: Float32Array;
  ground: number;
  heights: Float32Array;
  grid: Meta['terrain'];
  aoi: { center: [number, number]; half: [number, number] };
  /** crowns: x, y (centre), z, radius, half height */
  trees: Float32Array;
}

/** windows, frames and joints the facade shader draws on a procedural wall: what is left of its base colour on average */
const FACADE_MEAN = 0.72;
/** ground triangles span this many terrain cells */
const STEP = 2;

export async function buildScene(root: string, log: (s: string) => void): Promise<BounceScene> {
  const read = <T>(f: string) => JSON.parse(fs.readFileSync(path.join(root, 'public/data', f), 'utf8')) as T;
  const meta = read<Meta>('meta.json'), t = meta.terrain;
  const raw = fs.readFileSync(path.join(root, 'public/data', t.file));
  const heights = decodeTerrain(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer, t);
  carveTrackBed(heights, t, read<RailwayData>('railway.json'));
  const heightAt = (x: number, y: number) => gridHeight(heights, t, x, y);
  const land = read<Landscape>('landscape.json'), trees = read<{ trees: Tree[] }>('trees.json').trees;

  const pos: Float32Array[] = [], col: Float32Array[] = [];
  const v = new THREE.Vector3(), c = new THREE.Color();
  /** a mesh's triangles; `scale` dims its colours */
  const add = (m: THREE.Mesh, scale: number, fallback: string) => {
    if (!m.isMesh || (m as THREE.InstancedMesh).isInstancedMesh) return;
    m.updateWorldMatrix(true, false);
    const g = m.geometry, p = g.getAttribute('position'), k = g.getAttribute('color'), ix = g.index;
    const from = g.drawRange.start, n = Math.min((ix ? ix.count : p.count) - from, g.drawRange.count), T = Math.floor(n / 3);
    const P = new Float32Array(T * 9), C = new Float32Array(T * 3);
    c.set(fallback);
    for (let i = 0; i < T * 3; i++) {
      const a = ix ? ix.getX(from + i) : from + i;
      v.fromBufferAttribute(p, a).applyMatrix4(m.matrixWorld).toArray(P, i * 3);
      const o = Math.floor(i / 3) * 3;
      C[o] += (k ? k.getX(a) : c.r) * scale / 3; C[o + 1] += (k ? k.getY(a) : c.g) * scale / 3; C[o + 2] += (k ? k.getZ(a) : c.b) * scale / 3;
    }
    pos.push(P); col.push(C);
  };

  // ---- the ground, coloured by the class map's average colours
  const { nx, ny, cell, x0, y0 } = t, w = (nx - 1) * cell, d = (ny - 1) * cell;
  const features = [...read<{ features: GroundFeature[] }>('ground.json').features, ...land.surfaces.map((s) => ({ ...s, cls: s.type }))];
  const map = new GroundMap(features, { x0, y0, w, d });
  await map.ready;
  const img = map.colTex.image as { data: Uint8Array; width: number };
  const lin = Float32Array.from({ length: 256 }, (_, i) => c.setRGB(i / 255, 0, 0, THREE.SRGBColorSpace).r);
  const I = Math.floor((nx - 1) / STEP), J = Math.floor((ny - 1) / STEP);
  const gp = new Float32Array(I * J * 18), gc = new Float32Array(I * J * 6);
  for (let j = 0, o = 0, q = 0; j < J; j++) for (let i = 0; i < I; i++) {
    const at = (a: number, b: number) => { const ii = (i + a) * STEP, jj = (j + b) * STEP; gp[o++] = x0 + ii * cell; gp[o++] = heights[jj * nx + ii]; gp[o++] = -(y0 + jj * cell); };
    at(0, 0); at(1, 0); at(1, 1); at(0, 0); at(1, 1); at(0, 1);
    const u = Math.min(img.width - 1, Math.floor((i + 0.5) / I * img.width)), s = Math.min(img.width - 1, Math.floor((j + 0.5) / J * img.width)), e = (s * img.width + u) * 4;
    for (let k = 0; k < 6; k++) gc[q++] = lin[img.data[e + (k % 3)]];
  }
  pos.push(gp); col.push(gc);
  log(`ground ${(gp.length / 9 / 1e6).toFixed(2)} M triangles`);

  // ---- heroes (their far shells: real colours, dark glass)
  const buildings = read<{ buildings: Building[] }>('buildings.json').buildings;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), heroes = new Set<string>(), origin = new THREE.Vector3();
  for (const b of buildings) {
    const f = b.model && path.join(root, 'public', b.model);
    if (!f || !fs.existsSync(f)) continue;
    const glb = fs.readFileSync(f);
    const gltf = await loader.parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength) as ArrayBuffer, '');
    add(buildProxies(gltf.scene, origin, b.id).shell, 1, '#a09a90');
    heroes.add(b.id);
  }
  log(`${heroes.size} heroes`);

  // ---- everything else that shades or reflects
  const procedural = new BuildingMeshes(buildings, (b) => heroes.has(b.id));
  procedural.mesh.traverse((o) => { if (o.name.startsWith('buildings:block:')) add(o as THREE.Mesh, FACADE_MEAN, '#a09a90'); });
  const terrain = { heightAt, underground: null, ground: map } as never;
  const decks = read<{ bridges: object[] }>('bridges.json').bridges.map((b) => ({ ...b, lights: undefined })); // (the LED screen is no matter here)
  buildBridges(decks as never, terrain).group.traverse((o) => add(o as THREE.Mesh, 1, '#9a958c'));
  const walls = land.lines.filter((l) => /wall|hedge/.test(l.type));
  for (const m of buildLines(walls, heightAt).meshes) m.traverse((o) => add(o as THREE.Mesh, 1, '#3f5a2c'));

  const total = pos.reduce((n, p) => n + p.length, 0);
  const tris = new Float32Array(new SharedArrayBuffer(total * 4)), albedo = new Float32Array(new SharedArrayBuffer(total / 3 * 4));
  let o = 0;
  for (let i = 0; i < pos.length; i++) { tris.set(pos[i], o); albedo.set(col[i], o / 3); o += pos[i].length; }
  const crowns = new Float32Array(trees.length * 5);
  trees.forEach((q, i) => { const hh = q.h * 0.36; crowns.set([q.x, heightAt(q.x, q.y) + q.h - hh, -q.y, q.r, hh], i * 5); });
  return { tris, albedo, ground: gp.length / 9, heights, grid: t, aoi: meta.aoi!, trees: crowns };
}
