import * as THREE from 'three';
import { setGroundHoles } from './groundcover';
import { landscapeMaterial } from './render/materials';
import { freeze, GeoBuilder, hashN, lodByTile, measureStep, TiledBuilder } from './landscape/util';
import type { Terrain } from './terrain';

/**
 * The railway in Junction Hollow (public/data/railway.json, built by pipeline/build_railway.py from
 * data/railway.json): the P&W Subdivision's track from the Schenley Tunnel's south portal, west of the Tepper Quad,
 * through the cut, under the Forbes Avenue bridge and across Boundary Street, to the double track under the
 * Schenley Bridge. Own chunk; main.ts adds `group` (named 'railway') and `colliders` like the bridges.
 *
 *   ballast   crest, tie band and shoulders draped to the terrain, per 64 m tile ('railway:ballast:i,j', draw
 *             class 'far'); none in a level crossing (the road) or where a branch shares its parent's ties
 *   track     ties every TIE_EVERY m, two rails (head, web, foot) at standard gauge, timber panels flush with the
 *             rail heads in a level crossing, a turnout's long ties where a branch runs beside its parent; per tile
 *             ('railway:track:i,j', 'detail'). Nothing here is 0.8 m tall: none of it casts a shadow (C2).
 *   portal    the tunnel's stone headwall (coursed ashlar, a projecting ring of voussoirs, coping). The terrain
 *             over the first metres of the bore is raised by data/terrain_patches.json; the one-cell step inside
 *             the opening is cut out of the ground (setGroundHoles).
 *   bore      the lined vault (walls on the jambs, a semicircular crown, a floor under the ballast) swept along the
 *             track from the face to its end at the map edge (`depth` m), on the headwall's axis through the wall
 *             and onto the track's curve within BORE_BLEND m; per 64 m tile ('railway:bore:i,j', 'far', no
 *             shadows), closed by a black cap at the map edge. Its colours, and the track's inside it, fade from
 *             daylight at the face to a faint BORE_FLOOR (bore()), so the lining still reads from inside.
 *   walkable  the collider proxy is the headwall round the opening and the vault's walls and crown (no floor);
 *             boreVolume() tells the terrain (Terrain.underground) where it is: inside the bore heightAt(x, y, z)
 *             answers the bed instead of the hill above, so the player walks, flies, swings and the camera moves
 *             in it (src/player/motor.ts, src/physics/capsule.ts, src/avatar/camera.ts pass their height).
 * Local frame in: x east, y north, z up; three.js out: (x, z, -y). One shared vertex-coloured material.
 */
export interface RailTrack {
  id: string; name: string;
  /** stations [x, y, z (tie top)] every 2 m */
  pts: [number, number, number][];
  /** m along the track to the portal face (stations before it are in the bore) */
  tunnel?: number;
  zones: { kind: 'crossing' | 'shared'; s: [number, number]; id?: string }[];
  /** where another track's centre is within reach: [s, lateral offset (+ = left)] */
  branch?: [number, number][];
}
export interface RailPortal {
  id: string; name: string; track: string; s: number;
  x: number; y: number; z: number; dir: [number, number];
  width: number; jamb: number; ring: number; crown: number; top: number;
  wallHalf: number; coping: number; thick: number; depth: number; material: string;
}
export interface RailwayData {
  gauge: number; railH: number;
  tracks: RailTrack[];
  portal?: RailPortal;
  crossings: { id: string; name: string; track: string; s: [number, number]; surface: string }[];
}

export async function loadRailway(): Promise<RailwayData | null> {
  try {
    const r = await fetch(`${import.meta.env.BASE_URL}data/railway.json`);
    return r.ok ? ((await r.json()) as RailwayData) : null;
  } catch {
    return null;
  }
}

/**
 * The track bed cut into the terrain grid, in place, before the terrain is built (src/main.ts): every grid node within
 * CREST_HALF + one cell diagonal of an open track's centre line is lowered to at most BED_UNDER under its ballast
 * crest, so no terrain triangle that reaches under the crest pokes through it (the 1 m DEM's bumps at the bed's
 * edges, a cut's toe). The track's heights (pipeline/build_railway.py) come from the uncut terrain along the centre
 * line, which is already under the crest, so they don't move. Not in the bore (the terrain there is the hill; only
 * nodes in front of the portal's face are cut) nor in or near a level crossing (the road). Only lowers; the coarse
 * terrain levels (2 m / 4 m, 110 m+ away) are not guaranteed. Returns the number of nodes lowered.
 */
export function carveTrackBed(heights: Float32Array, grid: { nx: number; ny: number; cell: number; x0: number; y0: number }, data: RailwayData | null): number {
  if (!data) return 0;
  const { nx, ny, cell, x0, y0 } = grid;
  const reach = CREST_HALF + cell * Math.SQRT2 + 0.05;
  const po = data.portal;
  let n = 0;
  for (const t of data.tracks) {
    const p = t.pts;
    // the road across a level crossing stays: nodes whose place along the track is on it (the approaches are cut)
    const skip = t.zones.filter((z) => z.kind === 'crossing').map((z) => [z.s[0] - 0.5, z.s[1] + 0.5]);
    const facing = po && po.track === t.id ? po : null;
    let s = 0;
    for (let i = 0; i + 1 < p.length; i++) {
      const [ax, ay, az] = p[i], [bx, by, bz] = p[i + 1];
      const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1, l = Math.sqrt(L2);
      const s0 = s, sm = s + l / 2;
      s += l;
      if (t.tunnel !== undefined && sm < t.tunnel) continue;
      if (skip.some(([a, b]) => s0 >= a && s <= b)) continue;
      const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - reach - x0) / cell)), i1 = Math.min(nx - 1, Math.ceil((Math.max(ax, bx) + reach - x0) / cell));
      const j0 = Math.max(0, Math.floor((Math.min(ay, by) - reach - y0) / cell)), j1 = Math.min(ny - 1, Math.ceil((Math.max(ay, by) + reach - y0) / cell));
      for (let j = j0; j <= j1; j++) {
        const y = y0 + j * cell;
        for (let ii = i0; ii <= i1; ii++) {
          const x = x0 + ii * cell;
          const u = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L2));
          if (Math.hypot(x - ax - u * dx, y - ay - u * dy) > reach) continue;
          const sn = s0 + ((x - ax) * dx + (y - ay) * dy) / l;
          if (skip.some(([a, b]) => sn >= a && sn <= b)) continue;
          if (facing && (x - facing.x) * facing.dir[0] + (y - facing.y) * facing.dir[1] > -0.5) continue;
          const cap = az + (bz - az) * u - CREST_DROP - BED_UNDER, k = j * nx + ii;
          if (heights[k] > cap) { heights[k] = cap; n++; }
        }
      }
    }
  }
  return n;
}

const C = (hex: string) => new THREE.Color(hex);
const COL = {
  crest: C('#948c80'), band: C('#71685d'), shoulder: C('#887f73'),
  tie: C('#4b4037'), head: C('#aeaba5'), rust: C('#6a4d3c'), foot: C('#574234'),
  panel: C('#5f554b'),
  stone: C('#8d806d'), voussoir: C('#978a76'), coping: C('#9a8f7f'), lining: C('#4d4842'), floor: C('#433f39'),
  black: C('#000000'),
};
const TIE_EVERY = 0.5;          // m (19.5 in centres)
const TIE_HALF = 1.295, TIE_W = 0.23, TIE_D = 0.1;
const CREST_HALF = 1.6, CREST_DROP = 0.05, BAND_HALF = 1.25;
/** terrain cut to at least this far under the ballast crest across the bed (carveTrackBed) */
const BED_UNDER = 0.08;
const HEAD_W = 0.07, WEB_W = 0.018, FOOT_W = 0.14;
const COURSE = 0.42;            // m, ashlar course height on the headwall
const VOUSSOIRS = 15;

type V3 = [number, number, number];
const P = (x: number, y: number, z: number): V3 => [x, z, -y];
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _n = new THREE.Vector3();

/** quad a b c d facing `out` (three.js direction): the winding is flipped when it would face away */
function quadOut(g: GeoBuilder, a: V3, b: V3, c: V3, d: V3, out: V3, col: THREE.Color, col2?: THREE.Color) {
  _a.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
  _b.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]);
  _n.crossVectors(_a, _b);
  if (_n.x * out[0] + _n.y * out[1] + _n.z * out[2] >= 0) g.quad(a, b, c, d, col, col2);
  else g.quad(d, c, b, a, col2 ?? col, col);
}

const shade = (c: THREE.Color, k: number) => c.clone().multiplyScalar(k);

/** the faint light left deep in the bore (src/train/model.ts TRAIN_CLIP darkens the train to the same) */
export const BORE_FLOOR = 0.07;
/** m past the headwall over which the vault moves from the headwall's straight axis onto the track's curve */
const BORE_BLEND = 8;
/** brightness inside the bore, u m in from the face */
const bore = (u: number) => (u <= 1 ? 1 : Math.max(BORE_FLOOR, Math.exp(-(u - 1) / 3.2) - 0.003));

interface Frame { x: number; y: number; z: number; nx: number; ny: number; tx: number; ty: number }

class TrackLine {
  readonly S: number[] = [];
  readonly F: Frame[] = [];
  constructor(readonly t: RailTrack) {
    const p = t.pts, n = p.length;
    for (let i = 0; i < n; i++) {
      this.S.push(i ? this.S[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]) : 0);
      const a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const tx = (b[0] - a[0]) / l, ty = (b[1] - a[1]) / l;
      this.F.push({ x: p[i][0], y: p[i][1], z: p[i][2], tx, ty, nx: -ty, ny: tx });
    }
  }
  get length() { return this.S[this.S.length - 1]; }
  /** frame at arc s (interpolated) */
  at(s: number): Frame {
    const S = this.S;
    let lo = 0, hi = S.length - 1;
    if (s <= 0) return this.F[0];
    if (s >= S[hi]) return this.F[hi];
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (S[m] <= s) lo = m; else hi = m; }
    const k = (s - S[lo]) / (S[hi] - S[lo] || 1), A = this.F[lo], B = this.F[hi];
    const tx = A.tx + (B.tx - A.tx) * k, ty = A.ty + (B.ty - A.ty) * k, l = Math.hypot(tx, ty) || 1;
    return { x: A.x + (B.x - A.x) * k, y: A.y + (B.y - A.y) * k, z: A.z + (B.z - A.z) * k, tx: tx / l, ty: ty / l, nx: -ty / l, ny: tx / l };
  }
  inZone(s: number, kind: 'crossing' | 'shared') {
    return this.t.zones.some((z) => z.kind === kind && s >= z.s[0] && s <= z.s[1]);
  }
  /** a branch's lateral offset at s (0 where none runs beside) */
  branchOff(s: number): number {
    const b = this.t.branch;
    if (!b || !b.length || s < b[0][0] - 1 || s > b[b.length - 1][0] + 1) return 0;
    let k = 0;
    while (k + 1 < b.length && b[k + 1][0] < s) k++;
    const A = b[k], B = b[Math.min(k + 1, b.length - 1)];
    return B[0] > A[0] ? A[1] + (B[1] - A[1]) * THREE.MathUtils.clamp((s - A[0]) / (B[0] - A[0]), 0, 1) : A[1];
  }
  /** brightness at s: 1 in the open, fading in the bore */
  light(s: number) {
    return this.t.tunnel !== undefined && s < this.t.tunnel ? bore(this.t.tunnel - s) : 1;
  }
}

export function buildRailway(data: RailwayData | null, terrain: Terrain) {
  const group = new THREE.Group();
  group.name = 'railway';
  const colliders: THREE.Mesh[] = [];
  const stats = { tris: 0, meshes: 0, ties: 0 };
  if (!data || !data.tracks.length) return { group, colliders, stats };
  const t0 = performance.now();
  const mat = landscapeMaterial('line');
  const ground = (x: number, y: number) => terrain.heightAt(x, y);
  const lines = new Map(data.tracks.map((t) => [t.id, new TrackLine(t)]));
  const half = data.gauge / 2 + HEAD_W / 2;    // rail head centre off the track centre
  const railH = data.railH;

  const ballast = new TiledBuilder();
  const track = new TiledBuilder();

  for (const L of lines.values()) {
    const { t, S, F } = L;
    const tunnel = t.tunnel;
    // ---- ballast: per station a cross profile [toe R, crest R, band R, band L, crest L, toe L]
    const prof = F.map((f, i) => {
      const s = S[i], off = L.branchOff(s);
      const l = CREST_HALF + Math.max(0, off), r = CREST_HALF + Math.max(0, -off);
      const zc = f.z - CREST_DROP;
      const inBore = tunnel !== undefined && s < tunnel + 0.5;
      const toe = (o: number, sgn: number) => {
        if (inBore) return { o: o + sgn * 0.5, z: zc - 0.35 };
        const g0 = ground(f.x + f.nx * o, f.y + f.ny * o);
        const w = THREE.MathUtils.clamp((zc - g0) * 1.5, 0.3, 2.5);
        const oo = o + sgn * w;
        return { o: oo, z: ground(f.x + f.nx * oo, f.y + f.ny * oo) - 0.04 };
      };
      const tr = toe(-r, -1), tl = toe(l, 1);
      return [
        { o: tr.o, z: tr.z, c: COL.shoulder }, { o: -r, z: zc, c: COL.crest }, { o: -BAND_HALF, z: zc, c: COL.band },
        { o: BAND_HALF, z: zc, c: COL.band }, { o: l, z: zc, c: COL.crest }, { o: tl.o, z: tl.z, c: COL.shoulder },
      ];
    });
    for (let i = 0; i + 1 < F.length; i++) {
      const sm = (S[i] + S[i + 1]) / 2;
      if (L.inZone(sm, 'crossing') || L.inZone(sm, 'shared')) continue;
      const A = F[i], B = F[i + 1], pa = prof[i], pb = prof[i + 1];
      const ka = L.light(S[i]) * (0.94 + 0.12 * hashN(i, 3)), kb = L.light(S[i + 1]) * (0.94 + 0.12 * hashN(i + 1, 3));
      for (let k = 0; k + 1 < pa.length; k++) {
        const a = P(A.x + A.nx * pa[k].o, A.y + A.ny * pa[k].o, pa[k].z);
        const b = P(B.x + B.nx * pb[k].o, B.y + B.ny * pb[k].o, pb[k].z);
        const c = P(B.x + B.nx * pb[k + 1].o, B.y + B.ny * pb[k + 1].o, pb[k + 1].z);
        const d = P(A.x + A.nx * pa[k + 1].o, A.y + A.ny * pa[k + 1].o, pa[k + 1].z);
        const col = k === 2 ? COL.band : k === 1 || k === 3 ? COL.crest : COL.shoulder;
        ballast.tri(a, b, c, shade(col, ka), shade(col, kb), shade(col, kb));
        ballast.tri(a, c, d, shade(col, ka), shade(col, kb), shade(col, ka));
      }
    }

    // ---- ties (and a turnout's long ties under a branch)
    for (let s = TIE_EVERY / 2; s < L.length; s += TIE_EVERY) {
      if (L.inZone(s, 'crossing') || L.inZone(s, 'shared')) continue;
      const f = L.at(s), off = L.branchOff(s);
      const lo = -TIE_HALF + Math.min(0, off), hi = TIE_HALF + Math.max(0, off);
      const k = L.light(s) * (0.85 + 0.3 * hashN(Math.round(s * 2), 7));
      const cx = f.x + f.nx * (lo + hi) / 2, cy = f.y + f.ny * (lo + hi) / 2;
      box(track, cx, cy, f.tx, f.ty, (hi - lo) / 2, TIE_W / 2, f.z - TIE_D, f.z, shade(COL.tie, k), false);
      stats.ties++;
    }

    // ---- rails: head, web, foot along the stations, both sides
    const parts: [number, number, number, THREE.Color, boolean][] = [
      // half width, z0, z1 (over the tie top), side colour, top drawn
      [FOOT_W / 2, 0.015, 0.035, COL.foot, true],
      [WEB_W / 2, 0.035, railH - 0.045, COL.rust, false],
      [HEAD_W / 2, railH - 0.045, railH, COL.rust, true],
    ];
    for (const side of [-1, 1]) {
      for (let i = 0; i + 1 < F.length; i++) {
        const A = F[i], B = F[i + 1];
        const ka = L.light(S[i]), kb = L.light(S[i + 1]);
        for (const [hw, z0, z1, col, top] of parts) {
          const o0 = side * half - hw, o1 = side * half + hw;
          const Q = (f: Frame, o: number, z: number) => P(f.x + f.nx * o, f.y + f.ny * o, f.z + z);
          const up: V3 = [0, 1, 0];
          const nA: V3 = [A.nx, 0, -A.ny];
          // outer and inner faces
          quadOut(track, Q(A, o1, z0), Q(B, o1, z0), Q(B, o1, z1), Q(A, o1, z1), nA, shade(col, ka), shade(col, kb));
          quadOut(track, Q(A, o0, z0), Q(B, o0, z0), Q(B, o0, z1), Q(A, o0, z1), [-nA[0], 0, -nA[2]], shade(col, ka), shade(col, kb));
          if (top) {
            const tc = z1 === railH ? COL.head : col;
            quadOut(track, Q(A, o0, z1), Q(B, o0, z1), Q(B, o1, z1), Q(A, o1, z1), up, shade(tc, ka), shade(tc, kb));
          }
        }
      }
    }
  }

  // ---- level crossings: timber panels outside the rails and between them, their tops flush with the heads
  for (const c of data.crossings) {
    const L = lines.get(c.track);
    if (!L) continue;
    const bands: [number, number][] = [[-TIE_HALF - 0.05, -half - HEAD_W / 2 - 0.01], [-half + HEAD_W / 2 + 0.065, half - HEAD_W / 2 - 0.065], [half + HEAD_W / 2 + 0.01, TIE_HALF + 0.05]];
    const step = 2.44;      // panel length (8 ft)
    for (let s = c.s[0]; s < c.s[1] - 0.01; s += step) {
      const e = Math.min(s + step, c.s[1]);
      const k = 0.9 + 0.2 * hashN(Math.round(s), 11);
      for (const [o0, o1] of bands) {
        const segs = Math.max(1, Math.ceil((e - s) / 1.0));
        for (let q = 0; q < segs; q++) {
          const sa = s + ((e - s) * q) / segs, sb = s + ((e - s) * (q + 1)) / segs - (q === segs - 1 ? 0.02 : 0);
          const A = L.at(sa), B = L.at(sb);
          const Q = (f: Frame, o: number, dz: number) => P(f.x + f.nx * o, f.y + f.ny * o, f.z + railH - 0.005 + dz);
          quadOut(track, Q(A, o0, 0), Q(B, o0, 0), Q(B, o1, 0), Q(A, o1, 0), [0, 1, 0], shade(COL.panel, k));
          quadOut(track, Q(A, o1, -0.2), Q(B, o1, -0.2), Q(B, o1, 0), Q(A, o1, 0), [A.nx, 0, -A.ny], shade(COL.panel, k * 0.8));
          quadOut(track, Q(A, o0, -0.2), Q(B, o0, -0.2), Q(B, o0, 0), Q(A, o0, 0), [-A.nx, 0, A.ny], shade(COL.panel, k * 0.8));
        }
      }
    }
  }

  const ballastMeshes = ballast.meshes('railway:ballast', mat, false);
  const trackMeshes = track.meshes('railway:track', mat, false);
  for (const m of [...ballastMeshes, ...trackMeshes]) m.userData.collider = false;
  for (const o of lodByTile('railway:ballast', ballastMeshes, 'far')) group.add(o);
  for (const o of lodByTile('railway:track', trackMeshes, 'detail')) group.add(o);

  // ---- the portal and the bore
  const portalLine = data.portal ? lines.get(data.portal.track) : undefined;
  if (data.portal && portalLine) {
    const portal = buildPortal(data.portal, portalLine);
    group.add(portal.mesh);
    const boreMeshes = portal.bore.meshes('railway:bore', mat, false);
    for (const m of boreMeshes) { m.userData.collider = false; stats.tris += m.geometry.getAttribute('position').count / 3; stats.meshes++; }
    for (const o of lodByTile('railway:bore', boreMeshes, 'far')) group.add(o);
    colliders.push(portal.proxy);
    group.add(portal.proxy);
    terrain.underground = portal.volume;
  }

  for (const m of [...ballastMeshes, ...trackMeshes]) {
    stats.tris += m.geometry.getAttribute('position').count / 3;
    stats.meshes++;
  }
  group.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh && m.name.startsWith('railway:portal') && m.visible) { stats.tris += m.geometry.getAttribute('position').count / 3; stats.meshes++; }
  });
  freeze(group);
  measureStep('railway', t0);
  return { group, colliders, stats };
}

/** oriented box: centre (x, y), along-axis (tx, ty), half extents across (a) and along (b), z0..z1; bottom left off */
function box(g: GeoBuilder, x: number, y: number, tx: number, ty: number, a: number, b: number, z0: number, z1: number, col: THREE.Color, bottom: boolean) {
  const nx = -ty, ny = tx;
  const c = (sa: number, sb: number, z: number) => P(x + nx * a * sa + tx * b * sb, y + ny * a * sa + ty * b * sb, z);
  quadOut(g, c(-1, -1, z1), c(1, -1, z1), c(1, 1, z1), c(-1, 1, z1), [0, 1, 0], col);
  const side = shade(col, 0.8);
  quadOut(g, c(1, -1, z0), c(1, 1, z0), c(1, 1, z1), c(1, -1, z1), [nx, 0, -ny], side);
  quadOut(g, c(-1, -1, z0), c(-1, 1, z0), c(-1, 1, z1), c(-1, -1, z1), [-nx, 0, ny], side);
  quadOut(g, c(-1, 1, z0), c(1, 1, z0), c(1, 1, z1), c(-1, 1, z1), [tx, 0, -ty], side);
  quadOut(g, c(-1, -1, z0), c(1, -1, z0), c(1, -1, z1), c(-1, -1, z1), [-tx, 0, ty], side);
  if (bottom) quadOut(g, c(-1, -1, z0), c(1, -1, z0), c(1, 1, z0), c(-1, 1, z0), [0, -1, 0], col);
}

/** the vault's frame u m in from the face: centre, left normal and tie top (the headwall's axis, then the track's) */
interface BoreFrame { x: number; y: number; nx: number; ny: number; z: number }

/**
 * The portal (headwall + ring + coping), the bore (a lined vault swept along the track from the face to the track's
 * end, `p.depth` m), the collider proxy (headwall round the opening, the vault's walls and crown) and the bore's
 * volume for the terrain (Terrain.underground). Portal frame: u m into the hill along `dir` from the face, v m to the
 * left of `dir`, z local.
 */
function buildPortal(p: RailPortal, line: TrackLine) {
  const g = new GeoBuilder();
  const dx = p.dir[0], dy = p.dir[1], nx = -dy, ny = dx;
  const Q = (u: number, v: number, z: number) => P(p.x + dx * u + nx * v, p.y + dy * u + ny * v, z);
  const outU: V3 = [-dx, 0, dy];   // three.js direction out of the hill (toward -dir)
  const r = p.width / 2, zs = p.z + p.jamb, crown = zs + r;
  const zBase = p.z - 1.6, zCop = p.top - p.coping, W = p.wallHalf;
  const hw = (z: number) => (z <= zs ? r : z >= crown ? 0 : Math.sqrt(Math.max(0, r * r - (z - zs) * (z - zs))));
  const course = (z: number) => shade(COL.stone, 0.9 + 0.2 * hashN(Math.floor((z - zBase) / COURSE), 5));

  // headwall face (u = 0): rows at the course lines and the arch's sample heights, the opening cut out of each
  const zs_: number[] = [];
  for (let z = zBase; z < zCop; z += COURSE) zs_.push(z);
  for (let k = 0; k <= 24; k++) zs_.push(zs + r * Math.sin((k / 24) * (Math.PI / 2)));
  zs_.push(zCop, p.z - 0.35);
  const levels = [...new Set(zs_.filter((z) => z >= zBase && z <= zCop).map((z) => Math.round(z * 1000) / 1000))].sort((a, b) => a - b);
  const face = (b: GeoBuilder, u: number, out: V3, dim: number) => {
    for (let k = 0; k + 1 < levels.length; k++) {
      const za = levels[k], zb = levels[k + 1];
      const col = shade(course((za + zb) / 2), dim);
      const closed = (za + zb) / 2 < p.z - 0.35;      // below the floor the face is closed
      const ha = closed ? 0 : hw(za), hb = closed ? 0 : hw(zb);
      if (ha <= 0 && hb <= 0) {
        quadOut(b, Q(u, -W, za), Q(u, W, za), Q(u, W, zb), Q(u, -W, zb), out, col);
        continue;
      }
      quadOut(b, Q(u, -W, za), Q(u, -ha, za), Q(u, -hb, zb), Q(u, -W, zb), out, col);
      quadOut(b, Q(u, ha, za), Q(u, W, za), Q(u, W, zb), Q(u, hb, zb), out, col);
    }
  };
  face(g, 0, outU, 1);
  // headwall sides and back (mostly in the banks), under the coping
  for (const sv of [-1, 1]) {
    quadOut(g, Q(0, sv * W, zBase), Q(p.thick, sv * W, zBase), Q(p.thick, sv * W, zCop), Q(0, sv * W, zCop), [nx * sv, 0, -ny * sv], shade(COL.stone, 0.85));
  }
  face(g, p.thick, [dx, 0, -dy], 0.7);
  // coping: a slab projecting a little over the face and the sides
  {
    const u0 = -0.14, u1 = p.thick, v0 = -W - 0.14, v1 = W + 0.14, z0 = zCop, z1 = p.top;
    const cc = COL.coping;
    quadOut(g, Q(u0, v0, z1), Q(u1, v0, z1), Q(u1, v1, z1), Q(u0, v1, z1), [0, 1, 0], cc);
    quadOut(g, Q(u0, v0, z0), Q(u0, v1, z0), Q(u0, v1, z1), Q(u0, v0, z1), outU, shade(cc, 0.92));
    quadOut(g, Q(u0, v0, z0), Q(u0, v1, z0), Q(u1, v1, z0), Q(u1, v0, z0), [0, -1, 0], shade(cc, 0.6));
    for (const sv of [-1, 1]) {
      const v = sv > 0 ? v1 : v0;
      quadOut(g, Q(u0, v, z0), Q(u1, v, z0), Q(u1, v, z1), Q(u0, v, z1), [nx * sv, 0, -ny * sv], shade(cc, 0.85));
    }
  }
  // ring of voussoirs, standing 0.1 m proud of the face
  {
    const R0 = r, R1 = r + p.ring, uf = -0.1;
    const A = (R: number, th: number, u: number) => Q(u, R * Math.cos(th), zs + R * Math.sin(th));
    for (let k = 0; k < VOUSSOIRS; k++) {
      const a0 = (k / VOUSSOIRS) * Math.PI, a1 = ((k + 1) / VOUSSOIRS) * Math.PI;
      const col = shade(COL.voussoir, 0.88 + 0.24 * hashN(k, 9));
      // two sub-steps per voussoir keep the curve round
      for (let q = 0; q < 2; q++) {
        const b0 = a0 + ((a1 - a0) * q) / 2, b1 = a0 + ((a1 - a0) * (q + 1)) / 2;
        quadOut(g, A(R0, b0, uf), A(R1, b0, uf), A(R1, b1, uf), A(R0, b1, uf), outU, col);
        const bm = (b0 + b1) / 2;
        const radial: V3 = [nx * Math.cos(bm), Math.sin(bm), -ny * Math.cos(bm)];
        quadOut(g, A(R1, b0, uf), A(R1, b1, uf), A(R1, b1, 0), A(R1, b0, 0), radial, shade(col, 0.8));
        quadOut(g, A(R0, b0, uf), A(R0, b1, uf), A(R0, b1, 0), A(R0, b0, 0), [-radial[0], -radial[1], -radial[2]], shade(col, 0.7));
      }
    }
    for (const th of [0, Math.PI]) quadOut(g, A(R0, th, uf), A(R1, th, uf), A(R1, th, 0), A(R0, th, 0), [0, -1, 0], shade(COL.voussoir, 0.6));
  }

  // ---- the bore's frames, u m in from the face: the headwall's axis through the wall, then onto the track's curve
  const sFace = line.t.tunnel ?? 0, depth = Math.min(p.depth, sFace);
  const frame = (u: number): BoreFrame => {
    const f = line.at(sFace - u);
    // the track runs toward the face (+s is out of the hill): its left normal is the vault's right; the vault's own
    // left normal is taken toward the hill's left, as the headwall's (nx, ny)
    const tx = -f.tx, ty = -f.ty;
    const w = THREE.MathUtils.clamp((u - p.thick) / BORE_BLEND, 0, 1);
    const sx = p.x + dx * u, sy = p.y + dy * u;
    let fx = -ty, fy = tx;
    fx = nx + (fx - nx) * w; fy = ny + (fy - ny) * w;
    const l = Math.hypot(fx, fy) || 1;
    return { x: sx + (f.x - sx) * w, y: sy + (f.y - sy) * w, nx: fx / l, ny: fy / l, z: f.z };
  };
  const us: number[] = [0, 0.5, 1, 2, 3, 4, 5.5, 7, 9, 11, 14, 17, 20, 24];
  for (let u = 28; u < depth - 1; u += 4) us.push(u);
  us.push(depth);
  const F = us.map(frame);
  const at = (f: BoreFrame, v: number, z: number) => P(f.x + f.nx * v, f.y + f.ny * v, z);

  // the vault: walls and crown facing in, a floor under the ballast, per tile; the black cap at the map edge
  const vault = new TiledBuilder();
  {
    const N = 16;
    const prof = (f: BoreFrame): [number, number][] => {
      const zz = f.z + p.jamb, fl = f.z - 0.3;
      const out: [number, number][] = [[r, fl - 0.1], [r, zz]];
      for (let k = 1; k < N; k++) { const th = (k / N) * Math.PI; out.push([r * Math.cos(th), zz + r * Math.sin(th)]); }
      out.push([-r, zz], [-r, fl - 0.1]);
      return out;
    };
    for (let i = 0; i + 1 < us.length; i++) {
      const A = F[i], B = F[i + 1], pa = prof(A), pb = prof(B);
      const ka = bore(us[i]), kb = bore(us[i + 1]);
      for (let k = 0; k + 1 < pa.length; k++) {
        const mv = (pa[k][0] + pa[k + 1][0]) / 2, mz = (pa[k][1] + pa[k + 1][1]) / 2;
        const ivx = -mv, ivz = A.z + p.jamb - mz;            // toward the axis
        const inward: V3 = [A.nx * ivx, ivz, -A.ny * ivx];
        const col = shade(COL.lining, 0.92 + 0.16 * hashN(k, i, 13));
        quadOut(vault, at(A, pa[k][0], pa[k][1]), at(B, pb[k][0], pb[k][1]), at(B, pb[k + 1][0], pb[k + 1][1]), at(A, pa[k + 1][0], pa[k + 1][1]), inward, shade(col, ka), shade(col, kb));
      }
      quadOut(vault, at(A, -r, A.z - 0.3), at(B, -r, B.z - 0.3), at(B, r, B.z - 0.3), at(A, r, A.z - 0.3), [0, 1, 0], shade(COL.floor, ka), shade(COL.floor, kb));
    }
    // the cap: a fan over the profile, facing back down the bore
    const E = F[F.length - 1], E0 = F[F.length - 2], pe = prof(E);
    const back: V3 = [E0.x - E.x, 0, -(E0.y - E.y)];
    const cx = at(E, 0, E.z + p.jamb);
    for (let k = 0; k < pe.length; k++) {
      const k1 = (k + 1) % pe.length;
      const a = at(E, pe[k][0], pe[k][1]), b = at(E, pe[k1][0], pe[k1][1]);
      _a.set(a[0] - cx[0], a[1] - cx[1], a[2] - cx[2]); _b.set(b[0] - cx[0], b[1] - cx[1], b[2] - cx[2]);
      _n.crossVectors(_a, _b);
      if (_n.x * back[0] + _n.z * back[2] >= 0) vault.tri(cx, a, b, COL.black); else vault.tri(cx, b, a, COL.black);
    }
  }

  const mesh = g.mesh(landscapeMaterial('line'), true)!;
  mesh.name = 'railway:portal';
  mesh.userData.collider = false;
  // the opening's share of the terrain's step (data/terrain_patches.json schenley_portal_*) is cut out of the ground
  setGroundHoles([{ x: p.x, y: p.y, dx, dy, u0: 0, u1: p.thick + 1, half: r + 0.05, zTop: crown + 0.3 }]);

  // collider proxy: the headwall round the opening (both faces, sides, top) and the vault's walls, crown and end
  const pg = new GeoBuilder();
  face(pg, 0, outU, 1);
  face(pg, p.thick, [dx, 0, -dy], 1);
  for (const sv of [-1, 1]) quadOut(pg, Q(0, sv * W, p.z - 2), Q(p.thick, sv * W, p.z - 2), Q(p.thick, sv * W, p.top), Q(0, sv * W, p.top), [nx * sv, 0, -ny * sv], COL.black);
  quadOut(pg, Q(0, -W, p.top), Q(p.thick, -W, p.top), Q(p.thick, W, p.top), Q(0, W, p.top), [0, 1, 0], COL.black);
  quadOut(pg, Q(0, -W, zCop), Q(0, W, zCop), Q(0, W, p.top), Q(0, -W, p.top), outU, COL.black);
  {
    const ARC = 8;
    const prof = (f: BoreFrame): [number, number][] => {
      const zz = f.z + p.jamb, out: [number, number][] = [[r, f.z - 1], [r, zz]];
      for (let k = 1; k < ARC; k++) { const th = (k / ARC) * Math.PI; out.push([r * Math.cos(th), zz + r * Math.sin(th)]); }
      out.push([-r, zz], [-r, f.z - 1]);
      return out;
    };
    const cu: number[] = [0, p.thick];
    for (let u = p.thick + 4; u < depth - 1; u += 4) cu.push(u);
    cu.push(depth);
    const CF = cu.map(frame);
    for (let i = 0; i + 1 < cu.length; i++) {
      const A = CF[i], B = CF[i + 1], pa = prof(A), pb = prof(B);
      for (let k = 0; k + 1 < pa.length; k++) pg.quad(at(A, pa[k][0], pa[k][1]), at(B, pb[k][0], pb[k][1]), at(B, pb[k + 1][0], pb[k + 1][1]), at(A, pa[k + 1][0], pa[k + 1][1]), COL.black);
    }
    // the end at the map edge
    const E = CF[CF.length - 1], pe = prof(E);
    for (let k = 1; k + 1 < pe.length; k++) pg.tri(at(E, pe[0][0], pe[0][1]), at(E, pe[k][0], pe[k][1]), at(E, pe[k + 1][0], pe[k + 1][1]), COL.black);
  }
  const proxy = pg.mesh(new THREE.MeshBasicMaterial(), false)!;
  proxy.name = 'railway:portal:collider';
  proxy.visible = false;
  proxy.userData.collider = 'proxy';
  return { mesh: freeze(mesh), proxy: freeze(proxy), bore: vault, volume: boreVolume(p, F) };
}

/**
 * The bore as a volume for the terrain (Terrain.underground): (x, y) within the vault's half width of its centre line
 * (face to map edge) and z under its crown (+ 0.5 m) → the bed's height there (where the player walks, as on the cut
 * bed outside: CREST_DROP + BED_UNDER under the tie top), else null (the terrain answers). Cheap rejects first: the
 * bounding box, then each segment's box.
 */
function boreVolume(p: RailPortal, F: BoreFrame[]) {
  const r = p.width / 2, n = F.length;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const f of F) { x0 = Math.min(x0, f.x); y0 = Math.min(y0, f.y); x1 = Math.max(x1, f.x); y1 = Math.max(y1, f.y); }
  x0 -= r; y0 -= r; x1 += r; y1 += r;
  return (x: number, y: number, z: number): number | null => {
    if (x < x0 || x > x1 || y < y0 || y > y1) return null;
    let best = Infinity, bz = 0;
    for (let i = 0; i + 1 < n; i++) {
      const A = F[i], B = F[i + 1];
      if (x < Math.min(A.x, B.x) - r || x > Math.max(A.x, B.x) + r || y < Math.min(A.y, B.y) - r || y > Math.max(A.y, B.y) + r) continue;
      const ex = B.x - A.x, ey = B.y - A.y, L2 = ex * ex + ey * ey || 1;
      const t = ((x - A.x) * ex + (y - A.y) * ey) / L2;
      if (t < 0 && i === 0) continue;                           // in front of the face: the terrain (the cut floor)
      const tc = Math.max(0, Math.min(1, t)), d = Math.hypot(x - A.x - tc * ex, y - A.y - tc * ey);
      if (d < best) { best = d; bz = A.z + (B.z - A.z) * tc; }
    }
    if (best > r || z > bz + p.jamb + r + 0.5) return null;
    return bz - CREST_DROP - BED_UNDER;
  };
}
