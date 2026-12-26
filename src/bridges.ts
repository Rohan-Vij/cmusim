import * as THREE from 'three';
import { FarPaint, ROAD_PX } from './landscape/farPaint';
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
 * Deck ends (`ends`): at a ground end the pipeline has already run the deck out to where it meets the road and a
 * little under it (`land` m from the end), with cross-profile rows at the landing so it lies flush with the ground
 * across its width. Parapets, kerbs and paint stop at the landing; between the landing and the abutment (`abut` m
 * from the end) the deck's sides go down into the ground as wing walls and a face closes the space under it. Every
 * deck end is capped. scripts/bridge-joins.mjs audits the joins against the same geometry (deckColumns(), rowAt()).
 * A deck with `lights` (data/bridge_lights.json: the Pausch Bridge's LED screen) loads src/bridgeLights.ts (own
 * chunk), which adds the screen to its deck mesh and the light mesh to the group; `ready` settles when done.
 */
export interface BridgeEnd {
  kind: 'ground' | 'deck' | 'building' | 'edge';
  /** m from this end back to where the deck's centre line meets the ground / landing (beyond, it is under it) */
  land: number;
  /** the same for the [left, right] edges, where the parapets stop (each cross-profile column lands on its own) */
  edges?: [number, number];
  /** m from this end to the abutment, where the open span starts */
  abut: number;
  /** m the end moved past the OSM node (+ extended, - trimmed) */
  osm: number;
  /** a ground end whose approach never comes up to the deck (stairs the sim does not model): a barrier closes it */
  closed?: boolean;
}
/** a station: local x, y, centreline z, and optionally xk + 1 heights across (right edge to left edge) */
export type BridgeStation = [number, number, number] | [number, number, number, number[]];
export interface BridgeDeck {
  id: string; name: string; kind: 'road' | 'cycleway' | 'footway' | 'steps'; highway: string;
  width: number; lanes?: string | null;
  path: BridgeStation[];
  /** cross-profile segments of the stations that carry a row */
  xk?: number;
  parapet: [boolean, boolean];
  /** road decks: sidewalk band widths beyond `width` on the [left, right], each [at the start, at the end] */
  walks?: [[number, number], [number, number]];
  /** road decks: a kerb strip on the [left, right] edge */
  kerb?: [boolean, boolean];
  /** road decks: lateral offset (m, + = left) of the carriageway's centre, when the deck is wider than it */
  centre?: number;
  /** road decks: lane lines carried over from the approaches, lateral offset (m, + = left) at the start / end */
  paint?: { off: [number, number]; style: 'solid' | 'double' | 'dashed'; colour: 'white' | 'yellow'; width?: number; dash?: [number, number] }[];
  ends?: [BridgeEnd, BridgeEnd];
  clearance: number;
  lights?: BridgeLights;
}

const COL = {
  road: new THREE.Color('#55575c'), cycleway: new THREE.Color('#6d4a44'), footway: new THREE.Color('#c9c3b8'),
  steps: new THREE.Color('#bdb6aa'), side: new THREE.Color('#a29d94'), under: new THREE.Color('#6f6b66'),
  parapet: new THREE.Color('#bfb9ae'), rail: new THREE.Color('#3c3f43'), pier: new THREE.Color('#8f8a82'),
  kerb: new THREE.Color('#b4afa6'), abut: new THREE.Color('#9a958c'),
  yellow: new THREE.Color('#e3b52a'), white: new THREE.Color('#ecebe6'),
};
export const DECK_T = 1.1;   // deck structural depth
const PARAPET_H = 1.05, PARAPET_W = 0.35;
const RAIL_H = 1.1;
const KERB_H = 0.15, KERB_W = 0.3;
export const PIER_EVERY = 24; // m along the deck

/**
 * Lateral vertices of a deck top at arc s (of L): the right / left edge offsets and the column fractions (0 = right
 * edge, 1 = left edge): the xk + 1 evenly spaced cross-profile columns, plus the carriageway edges when the deck has
 * sidewalk bands. scripts/bridge-joins.mjs has the same function.
 */
export function deckColumns(d: BridgeDeck, s: number, L: number) {
  const hw = d.width / 2, K = d.xk ?? 1;
  const walk = (k: 0 | 1) => (d.walks ? d.walks[k][0] + (d.walks[k][1] - d.walks[k][0]) * (L ? s / L : 0) : 0);
  const lo = -hw - walk(1), hi = hw + walk(0);
  const f = new Set<number>();
  for (let k = 0; k <= K; k++) f.add(k / K);
  if (d.walks) for (const o of [-hw, hw]) if (o > lo + 1e-3 && o < hi - 1e-3) f.add((o - lo) / (hi - lo));
  return { lo, hi, cols: [...f].sort((a, b) => a - b) };
}

/** height of a station's top at column fraction t: its row interpolated, else the centreline z */
export function rowAt(st: BridgeStation, K: number, t: number) {
  const row = st[3];
  if (!row) return st[2];
  const x = t * K, k = Math.min(Math.floor(x), K - 1);
  return row[k] + (row[k + 1] - row[k]) * (x - k);
}

export function buildBridges(decks: BridgeDeck[], terrain: Terrain) {
  const group = new THREE.Group();
  group.name = 'bridges';
  const t0 = performance.now();
  const mat = landscapeMaterial('line');
  const colliders: THREE.Mesh[] = [];
  let gb: GeoBuilder = new GeoBuilder();
  const lines = new FarPaint(); // every deck's paint: one draw, steady lines from any distance
  const P = (x: number, y: number, z: number) => [x, z, -y];
  const quad = (a: number[], b: number[], c: number[], d: number[], k: THREE.Color) => gb.quad(a, b, c, d, k);

  decks.forEach((d, deck) => {
    const path = d.path, n = path.length, K = d.xk ?? 1, hw = d.width / 2;
    let ext = 0;
    for (const p of path) ext = Math.max(ext, Math.hypot(p[0] - path[0][0], p[1] - path[0][1]));
    gb = ext > 120 ? new TiledBuilder() : new GeoBuilder();
    // stations: arc length and left normal (from the neighbours)
    const S: number[] = [0], NX: number[] = [], NY: number[] = [];
    for (let i = 0; i < n; i++) {
      if (i) S.push(S[i - 1] + Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]));
      const a = path[Math.max(i - 1, 0)], b = path[Math.min(i + 1, n - 1)];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      NX.push(-(b[1] - a[1]) / len); NY.push((b[0] - a[0]) / len);
    }
    const L = S[n - 1];
    const ends = d.ends ?? [{ kind: 'edge', land: 0, abut: 0, osm: 0 }, { kind: 'edge', land: 0, abut: 0, osm: 0 }];
    const s0 = ends[0].land, s1 = L - ends[1].land; // the stretch above the ground: parapets, kerbs, paint
    /** top of station i at lateral offset o (+ = left) */
    const cols = path.map((_, i) => deckColumns(d, S[i], L));
    const topAt = (i: number, o: number) => {
      const c = cols[i];
      return rowAt(path[i], K, THREE.MathUtils.clamp((o - c.lo) / (c.hi - c.lo), 0, 1));
    };
    const at = (i: number, o: number, dz: number) => P(path[i][0] + NX[i] * o, path[i][1] + NY[i] * o, topAt(i, o) + dz);
    const top = d.kind === 'road' ? COL.road : COL[d.kind] ?? COL.road;

    // ---- the deck: top (cross-profile columns), underside, edge faces, end caps
    for (let i = 0; i < n - 1; i++) {
      const A = cols[i], B = cols[i + 1];
      const m = Math.min(A.cols.length, B.cols.length);
      for (let k = 0; k + 1 < m; k++) {
        const oa0 = A.lo + (A.hi - A.lo) * A.cols[k], oa1 = A.lo + (A.hi - A.lo) * A.cols[k + 1];
        const ob0 = B.lo + (B.hi - B.lo) * B.cols[k], ob1 = B.lo + (B.hi - B.lo) * B.cols[k + 1];
        const mid = (oa0 + oa1) / 2;
        const colour = d.kind === 'road' && Math.abs(mid) > hw + 1e-3 ? COL.footway : top; // sidewalk bands
        quad(at(i, oa0, 0), at(i + 1, ob0, 0), at(i + 1, ob1, 0), at(i, oa1, 0), colour);
      }
    }
    const edge = (i: number, side: 0 | 1) => (side === 0 ? cols[i].hi : cols[i].lo);
    /** the bottom of the structure under station i, edge `side`: the deck soffit, or the ground in the abutments */
    const inAbut = (i: number) => (ends[0].kind === 'ground' && S[i] <= ends[0].abut) || (ends[1].kind === 'ground' && L - S[i] <= ends[1].abut);
    const bottom = (i: number, o: number) => {
      const z = topAt(i, o) - DECK_T;
      if (!inAbut(i)) return z;
      return Math.min(z, terrain.heightAt(path[i][0] + NX[i] * o, path[i][1] + NY[i] * o) - 0.3);
    };
    const under = (i: number, o: number) => P(path[i][0] + NX[i] * o, path[i][1] + NY[i] * o, topAt(i, o) - DECK_T);
    for (let i = 0; i < n - 1; i++) {
      const r0 = edge(i, 1), r1 = edge(i + 1, 1), l0 = edge(i, 0), l1 = edge(i + 1, 0);
      quad(under(i, l0), under(i + 1, l1), under(i + 1, r1), under(i, r0), COL.under);
      const sideFace = (o0: number, o1: number, left: boolean) => {
        const a = P(path[i][0] + NX[i] * o0, path[i][1] + NY[i] * o0, bottom(i, o0));
        const b = P(path[i + 1][0] + NX[i + 1] * o1, path[i + 1][1] + NY[i + 1] * o1, bottom(i + 1, o1));
        const c = at(i + 1, o1, 0), e = at(i, o0, 0);
        if (left) quad(b, a, e, c, inAbut(i) && inAbut(i + 1) ? COL.abut : COL.side);
        else quad(a, b, c, e, inAbut(i) && inAbut(i + 1) ? COL.abut : COL.side);
      };
      sideFace(r0, r1, false);
      sideFace(l0, l1, true);
    }
    // end caps (and, at a ground end, the abutment face under the deck where the span starts)
    const cap = (i: number, outward: number, zBottom: (o: number) => number, colour: THREE.Color, both = false) => {
      const c = cols[i];
      for (let k = 0; k + 1 < c.cols.length; k++) {
        const o0 = c.lo + (c.hi - c.lo) * c.cols[k], o1 = c.lo + (c.hi - c.lo) * c.cols[k + 1];
        const x = (o: number) => path[i][0] + NX[i] * o, y = (o: number) => path[i][1] + NY[i] * o;
        const a = P(x(o0), y(o0), zBottom(o0)), b = P(x(o1), y(o1), zBottom(o1)), t1 = at(i, o1, 0), t0 = at(i, o0, 0);
        if (outward > 0 || both) quad(a, b, t1, t0, colour); // faces along the path
        if (outward < 0 || both) quad(b, a, t0, t1, colour);
      }
    };
    cap(0, -1, (o) => bottom(0, o), COL.side);
    cap(n - 1, 1, (o) => bottom(n - 1, o), COL.side);
    ends.forEach((e, k) => {
      if (e.kind !== 'ground') return;
      const target = k === 0 ? e.abut : L - e.abut;
      let i = 0;
      for (let j = 0; j < n; j++) if (Math.abs(S[j] - target) < Math.abs(S[i] - target)) i = j;
      const zb = (o: number) => Math.min(topAt(i, o) - DECK_T, terrain.heightAt(path[i][0] + NX[i] * o, path[i][1] + NY[i] * o) - 0.3);
      const c = cols[i];
      // from the ground up to the soffit: draw it as a cap whose "top" is the soffit
      for (let q = 0; q + 1 < c.cols.length; q++) {
        const o0 = c.lo + (c.hi - c.lo) * c.cols[q], o1 = c.lo + (c.hi - c.lo) * c.cols[q + 1];
        const x = (o: number) => path[i][0] + NX[i] * o, y = (o: number) => path[i][1] + NY[i] * o;
        const a = P(x(o0), y(o0), zb(o0)), b = P(x(o1), y(o1), zb(o1));
        const t1 = P(x(o1), y(o1), topAt(i, o1) - DECK_T), t0 = P(x(o0), y(o0), topAt(i, o0) - DECK_T);
        quad(b, a, t0, t1, COL.abut);
        quad(a, b, t1, t0, COL.abut);
      }
    });

    /** a strip along the deck between lateral offsets oa..ob (+ = left), from dz0 to dz1 above the top, s in [sa, sb] */
    const strip = (oa: number, ob: number, dz0: number, dz1: number, sa: number, sb: number, cTop: THREE.Color, cSide: THREE.Color) => {
      const o0 = Math.min(oa, ob), o1 = Math.max(oa, ob);
      // stations inside [sa, sb], plus the cut points
      const idx: { a: number; b: number; t: number }[] = [];
      const cut = (s: number) => { let i = 1; while (i < n - 1 && S[i] < s) i++; return { a: i - 1, b: i, t: THREE.MathUtils.clamp((s - S[i - 1]) / ((S[i] - S[i - 1]) || 1), 0, 1) }; };
      idx.push(cut(sa));
      for (let i = 0; i < n; i++) if (S[i] > sa + 0.05 && S[i] < sb - 0.05) idx.push({ a: i, b: i, t: 0 });
      idx.push(cut(sb));
      const pt = (q: { a: number; b: number; t: number }, o: number, dz: number) => {
        const { a, b, t } = q;
        const x = path[a][0] + NX[a] * o + (path[b][0] + NX[b] * o - path[a][0] - NX[a] * o) * t;
        const y = path[a][1] + NY[a] * o + (path[b][1] + NY[b] * o - path[a][1] - NY[a] * o) * t;
        return P(x, y, topAt(a, o) + (topAt(b, o) - topAt(a, o)) * t + dz);
      };
      for (let j = 0; j + 1 < idx.length; j++) {
        const A = idx[j], B = idx[j + 1];
        quad(pt(A, o0, dz1), pt(B, o0, dz1), pt(B, o1, dz1), pt(A, o1, dz1), cTop);
        quad(pt(A, o0, dz0), pt(B, o0, dz0), pt(B, o0, dz1), pt(A, o0, dz1), cSide);
        quad(pt(B, o1, dz0), pt(A, o1, dz0), pt(A, o1, dz1), pt(B, o1, dz1), cSide);
      }
      // end faces
      const A = idx[0], B = idx[idx.length - 1];
      quad(pt(A, o1, dz0), pt(A, o0, dz0), pt(A, o0, dz1), pt(A, o1, dz1), cSide);
      quad(pt(B, o0, dz0), pt(B, o1, dz0), pt(B, o1, dz1), pt(B, o0, dz1), cSide);
    };

    // ---- edges: concrete parapet on road decks, metal railing on foot/cycle decks; they stop at the landings
    /** the stretch of edge k (0 left, 1 right) above the ground */
    const edgeSpan = (k: number): [number, number] => [ends[0].edges?.[k] ?? s0, L - (ends[1].edges?.[k] ?? ends[1].land)];
    d.parapet.forEach((on, k) => {
      const [s0, s1] = edgeSpan(k);
      if (!on || s1 - s0 < 0.5) return;
      const s = k === 0 ? 1 : -1; // 0 = left, 1 = right
      const e = (i: number) => (k === 0 ? cols[i].hi : cols[i].lo);
      const eMid = e(Math.floor(n / 2));
      if (d.kind === 'road') strip(eMid - s * PARAPET_W, eMid, 0, PARAPET_H, s0, s1, COL.parapet, COL.parapet);
      else {
        strip(eMid - s * 0.06, eMid, RAIL_H - 0.08, RAIL_H, s0, s1, COL.rail, COL.rail);   // top rail
        strip(eMid - s * 0.05, eMid, 0, 0.12, s0, s1, COL.rail, COL.rail);                 // kick plate
        for (let i = 0; i < n; i++) {                                                       // 8 cm posts every station
          if (S[i] < s0 - 1e-3 || S[i] > s1 + 1e-3) continue;
          const [x, y] = path[i];
          const a = path[Math.max(i - 1, 0)], b = path[Math.min(i + 1, n - 1)];
          const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
          const o = e(i) - s * 0.04, cx = x + NX[i] * o, cy = y + NY[i] * o, z = topAt(i, o);
          gb.wallSegment([cx - ux * 0.04, cy - uy * 0.04], [cx + ux * 0.04, cy + uy * 0.04], 0.08, z, z, z + RAIL_H, z + RAIL_H, COL.rail);
        }
      }
    });
    // a barrier across an end whose approach the sim does not model (a parapet / a railing panel)
    ends.forEach((e, k) => {
      if (!e.closed) return;
      const i = k === 0 ? 0 : n - 1, c = cols[i];
      const t = d.kind === 'road' ? PARAPET_W : 0.06, h = d.kind === 'road' ? PARAPET_H : RAIL_H;
      const a = path[Math.max(i - 1, 0)], b = path[Math.min(i + 1, n - 1)];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
      const inset = (k === 0 ? 1 : -1) * t / 2;
      const pt = (o: number): [number, number] => [path[i][0] + NX[i] * o + ux * inset, path[i][1] + NY[i] * o + uy * inset];
      gb.wallSegment(pt(c.lo), pt(c.hi), t, topAt(i, c.lo), topAt(i, c.hi), topAt(i, c.lo) + h, topAt(i, c.hi) + h, d.kind === 'road' ? COL.parapet : COL.rail);
    });
    // kerb strips on the carriageway edges (they continue the streets' curbs, which stop at the landings)
    d.kerb?.forEach((on, k) => {
      const [s0, s1] = edgeSpan(k);
      if (!on || s1 - s0 < 0.5) return;
      const s = k === 0 ? 1 : -1;
      strip(s * (hw - KERB_W), s * hw, 0, KERB_H, s0, s1, COL.kerb, COL.kerb);
    });
    // paint: the approaches' lane lines carried across a road deck (`paint`, else a double yellow centre line over the
    // carriageway); a white centre line on cycle decks
    if (s1 - s0 > 0.5) {
      /** a line from sa to sb whose offset runs o0 -> o1 over the deck, `w` wide (`dash`: painted and bare metres) */
      const line = (o0: number, o1: number, w: number, sa: number, sb: number, colour: THREE.Color, dash?: [number, number]) => {
        const ss = [sa, ...S.filter((v) => v > sa + 0.05 && v < sb - 0.05), sb];
        const edge = (side: number) => ss.map((s) => {
          let i = 1;
          while (i < n - 1 && S[i] < s) i++;
          const o = o0 + (o1 - o0) * (L ? s / L : 0) + side * w / 2;
          const a = at(i - 1, o, 0.012), b = at(i, o, 0.012), t = THREE.MathUtils.clamp((s - S[i - 1]) / ((S[i] - S[i - 1]) || 1), 0, 1);
          return a.map((v, k) => v + (b[k] - v) * t);
        });
        lines.strip(edge(1), edge(-1), colour, { dash, floor: ROAD_PX * 0.7 });
      };
      const paint = d.paint ?? (d.kind === 'road' ? [{ off: [d.centre ?? 0, d.centre ?? 0], style: 'double', colour: 'yellow', width: 0.1 }] : []);
      for (const p of paint) {
        const colour = p.colour === 'yellow' ? COL.yellow : COL.white, w = p.width ?? 0.12;
        const [o0, o1] = p.off;
        if (p.style === 'double') {
          line(o0 - 0.13, o1 - 0.13, w, s0, s1, colour);
          line(o0 + 0.13, o1 + 0.13, w, s0, s1, colour);
        } else if (p.style === 'dashed') {
line(o0, o1, w, s0, s1, colour, p.dash ?? [3, 9]);
        } else line(o0, o1, w, s0, s1, colour);
      }
      if (d.kind === 'cycleway') line(0, 0, 0.1, s0, s1, COL.white);
    }
    // ---- piers where the deck is high above the valley floor (not in the abutments)
    let along = 0;
    for (let i = 1; i < n - 1; i++) {
      along += S[i] - S[i - 1];
      if (along < PIER_EVERY) continue;
      along = 0;
      if (inAbut(i)) continue;
      const [x, y, z] = path[i];
      const g = terrain.heightAt(x, y);
      if (z - DECK_T - g < 3) continue;
      // 1.8 m along the deck, 2 * min(0.6 hw, 2.5) m across (src/bridgeLights.ts washes the same piers)
      const a = path[i - 1], b = path[i + 1];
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
  const paint = lines.mesh('bridges:paint');
  if (paint) group.add(paint);
  freeze(group);
  measureStep('bridges', t0);
  const lit = decks.filter((d) => d.lights);
  const ready = lit.length ? import('./bridgeLights').then((m) => m.addBridgeLights(group, lit, terrain)) : null;
  return { group, colliders, ready };
}
