import * as THREE from 'three';
import { landscapeMaterial } from './render/materials';
import { freeze, GeoBuilder, measureStep, TiledBuilder } from './landscape/util';
import type { Terrain } from './terrain';
import type { BridgeLights } from './bridgeLights';

/**
 * Bridge decks (public/data/bridges.json, built by pipeline/build_bridges.py): a deck ribbon that
 * follows the lidar-measured deck profile, parapets/railings on outer edges, simple piers down to the
 * valley floor, and paint on road decks (the terrain's ground paint skips bridges).
 * Local frame in: x east, y north, z up. three.js out: (x, z, -y).
 * One mesh per deck (`bridges:<k>`, tight bounds, also its collider); a deck longer than 120 m is
 * further split into 64 m tiles (`bridges:<k>:<i>,<j>`).
 * A deck with `lights` (data/bridge_lights.json: the Pausch Bridge's LED screen) loads src/bridgeLights.ts (own
 * chunk), which adds the screen to its deck mesh and the light mesh to the group; `ready` settles when done.
 */
export interface BridgeDeck {
  id: string; name: string; kind: 'road' | 'cycleway' | 'footway' | 'steps'; highway: string;
  width: number; lanes?: string | null;
  path: [number, number, number][];
  parapet: [boolean, boolean];
  clearance: number;
  lights?: BridgeLights;
}

const COL = {
  road: new THREE.Color('#55575c'), cycleway: new THREE.Color('#6d4a44'), footway: new THREE.Color('#c9c3b8'),
  steps: new THREE.Color('#bdb6aa'), side: new THREE.Color('#a29d94'), under: new THREE.Color('#6f6b66'),
  parapet: new THREE.Color('#bfb9ae'), rail: new THREE.Color('#3c3f43'), pier: new THREE.Color('#8f8a82'),
  yellow: new THREE.Color('#e3b52a'), white: new THREE.Color('#ecebe6'),
};
export const DECK_T = 1.1;   // deck structural depth
const PARAPET_H = 1.05, PARAPET_W = 0.35;
const RAIL_H = 1.1;
export const PIER_EVERY = 24; // m along the deck

export function buildBridges(decks: BridgeDeck[], terrain: Terrain) {
  const group = new THREE.Group();
  group.name = 'bridges';
  const t0 = performance.now();
  const mat = landscapeMaterial('line');
  const colliders: THREE.Mesh[] = [];
  let gb: GeoBuilder = new GeoBuilder();
  const P = (x: number, y: number, z: number) => [x, z, -y];
  const quad = (a: number[], b: number[], c: number[], d: number[], k: THREE.Color) => gb.quad(a, b, c, d, k);

  /** Ribbon of width w offset by `off` from the centreline, from z+zb to z+zt at every station. */
  const ribbon = (path: BridgeDeck['path'], offA: number, offB: number, zb: number, zt: number, top: THREE.Color, side: THREE.Color) => {
    const off0 = Math.min(offA, offB), off1 = Math.max(offA, offB); // right edge, left edge
    const n = path.length;
    const L: number[][] = [], R: number[][] = [];
    for (let i = 0; i < n; i++) {
      const a = path[Math.max(i - 1, 0)], b = path[Math.min(i + 1, n - 1)];
      let dx = b[0] - a[0], dy = b[1] - a[1];
      const len = Math.hypot(dx, dy) || 1; dx /= len; dy /= len;
      const nx = -dy, ny = dx; // left normal
      const [x, y, z] = path[i];
      L.push([x + nx * off1, y + ny * off1, z]); R.push([x + nx * off0, y + ny * off0, z]);
    }
    for (let i = 0; i < n - 1; i++) {
      const l0 = L[i], l1 = L[i + 1], r0 = R[i], r1 = R[i + 1];
      // top (CCW from above: r0 -> r1 -> l1 -> l0 with left = +normal)
      quad(P(r0[0], r0[1], r0[2] + zt), P(r1[0], r1[1], r1[2] + zt), P(l1[0], l1[1], l1[2] + zt), P(l0[0], l0[1], l0[2] + zt), top);
      // bottom
      quad(P(l0[0], l0[1], l0[2] + zb), P(l1[0], l1[1], l1[2] + zb), P(r1[0], r1[1], r1[2] + zb), P(r0[0], r0[1], r0[2] + zb), COL.under);
      // sides
      quad(P(r0[0], r0[1], r0[2] + zb), P(r1[0], r1[1], r1[2] + zb), P(r1[0], r1[1], r1[2] + zt), P(r0[0], r0[1], r0[2] + zt), side);
      quad(P(l1[0], l1[1], l1[2] + zb), P(l0[0], l0[1], l0[2] + zb), P(l0[0], l0[1], l0[2] + zt), P(l1[0], l1[1], l1[2] + zt), side);
    }
  };

  decks.forEach((d, deck) => {
    let ext = 0;
    for (const p of d.path) ext = Math.max(ext, Math.hypot(p[0] - d.path[0][0], p[1] - d.path[0][1]));
    gb = ext > 120 ? new TiledBuilder() : new GeoBuilder();
    const hw = d.width / 2;
    const top = COL[d.kind] ?? COL.road;
    ribbon(d.path, -hw, hw, -DECK_T, 0, top, COL.side);
    // edges: concrete parapet on road decks, metal railing on foot/cycle decks
    d.parapet.forEach((on, k) => {
      if (!on) return;
      const s = k === 0 ? 1 : -1; // 0 = left, 1 = right
      if (d.kind === 'road') ribbon(d.path, s * (hw - PARAPET_W), s * hw, 0, PARAPET_H, COL.parapet, COL.parapet);
      else {
        ribbon(d.path, s * (hw - 0.06), s * hw, RAIL_H - 0.08, RAIL_H, COL.rail, COL.rail);       // top rail
        ribbon(d.path, s * (hw - 0.05), s * hw, 0, 0.12, COL.rail, COL.rail);                     // kick plate
        const n = d.path.length;
        for (let i = 0; i < n; i++) {                                                             // 8 cm posts every station (2 m)
          const [x, y, z] = d.path[i];
          const a = d.path[Math.max(i - 1, 0)], b = d.path[Math.min(i + 1, n - 1)];
          const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
          const cx = x - uy * s * (hw - 0.04), cy = y + ux * s * (hw - 0.04);
          gb.wallSegment([cx - ux * 0.04, cy - uy * 0.04], [cx + ux * 0.04, cy + uy * 0.04], 0.08, z, z, z + RAIL_H, z + RAIL_H, COL.rail);
        }
      }
    });
    // paint on road decks: double yellow centre line (Forbes is two-way)
    if (d.kind === 'road') {
      ribbon(d.path, -0.18, -0.08, 0.005, 0.012, COL.yellow, COL.yellow);
      ribbon(d.path, 0.08, 0.18, 0.005, 0.012, COL.yellow, COL.yellow);
    }
    if (d.kind === 'cycleway') ribbon(d.path, -0.1, 0.0, 0.005, 0.012, COL.white, COL.white);
    // piers where the deck is high above the valley floor
    const n = d.path.length;
    let along = 0;
    for (let i = 1; i < n - 1; i++) {
      along += Math.hypot(d.path[i][0] - d.path[i - 1][0], d.path[i][1] - d.path[i - 1][1]);
      if (along < PIER_EVERY) continue;
      along = 0;
      const [x, y, z] = d.path[i];
      const g = terrain.heightAt(x, y);
      if (z - DECK_T - g < 3) continue;
      // 1.8 m along the deck, 2 * min(0.6 hw, 2.5) m across (src/bridgeLights.ts washes the same piers)
      const a = d.path[i - 1], b = d.path[i + 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ux = (b[0] - a[0]) / len * 0.9, uy = (b[1] - a[1]) / len * 0.9;
      gb.wallSegment([x - ux, y - uy], [x + ux, y + uy], 2 * Math.min(hw * 0.6, 2.5), g - 0.5, g - 0.5, z - DECK_T, z - DECK_T, COL.pier);
    }
    const meshes: THREE.Mesh[] = [];
    if (gb instanceof TiledBuilder) meshes.push(...gb.meshes(`bridges:${deck}`, mat));
    else {
      const one = gb.mesh(mat);
      if (one) { one.name = `bridges:${deck}`; meshes.push(one); }
    }
    for (const m of meshes) {
      m.userData.deck = d.id;
      group.add(m);
      colliders.push(m);
    }
  });
  freeze(group);
  measureStep('bridges', t0);
  const lit = decks.filter((d) => d.lights);
  const ready = lit.length ? import('./bridgeLights').then((m) => m.addBridgeLights(group, lit, terrain)) : null;
  return { group, colliders, ready };
}
