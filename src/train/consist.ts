/**
 * Train pose math: where every vehicle of a consist sits on a track centre line.
 *
 * Pure and dependency-free (type-only imports), so Node runs it directly (src/train/tests/consist.test.mjs) and a
 * server or worker could too. Keep it to erasable TypeScript.
 *
 * Frame: the local frame (x east, y north, z up, metres). The track is a polyline of [x, y, z] points along the
 * centre line at TOP-OF-RAIL height; distance s runs from its first point (0) to its last (line.length) and the
 * line continues straight past both ends. The train runs toward +s: the head (front coupler face of vehicle 0) is
 * at `headS`, the rest trail toward smaller s. To run the other way, reverse the points.
 *
 * The model (all vehicles are bogie vehicles with two trucks):
 * - a vehicle's two truck pivots lie ON the line, exactly its truck-centre distance apart (a 3D chord);
 * - its body (origin at rail height, midway between the pivots, as in the glbs) takes the chord's heading and
 *   pitch; the ends overhang the chord on curves, as real cars do;
 * - each coupler turns about its pivot (the draft-gear pin, `reach` inside the pulling face) and coupled
 *   couplers meet: the distance between the two pivots of a coupled pair is always reachA + reachB, so the
 *   coupled length is constant on any curve or grade (the free couplers at the ends point straight ahead);
 * - each truck sits on the line at its pivot and is aimed along the chord between its outer axles, so it turns
 *   under the body on curves; its wheels spin by the distance rolled over their radius.
 */

export type Vec3 = [number, number, number];

/** What the pose math needs from a vehicle type (a subset of src/train/rollingStock.json `types[]`). */
export interface VehicleGeometry {
  /** length over coupler pulling faces (m) */
  length: number;
  /** distance between the truck pivots (m) */
  truckCentres: number;
  /** wheel diameter (m) */
  wheelDiameter: number;
  /** axle offsets from the truck pivot (m), + toward the vehicle's nearer end */
  axles: number[];
}

export interface ConsistVehicle {
  spec: VehicleGeometry;
  /** the vehicle faces backward (its F end toward the rear of the train) */
  reversed?: boolean;
}

export interface TruckPose {
  /** pivot position on the line (local frame) */
  position: Vec3;
  /** compass heading (rad, 0 = north, clockwise) of the truck's +Y axis in the glb, i.e. toward the vehicle end
   * it is under: the leading truck (train order) looks toward +s, the trailing one toward -s */
  heading: number;
  /** nose-up pitch (rad) of that axis */
  pitch: number;
  /** distance along the line of the pivot */
  s: number;
}

export interface CouplerPose {
  /** coupler pivot (draft-gear pin), local frame, at coupler height above the rail */
  pivot: Vec3;
  /** compass heading / nose-up pitch (rad) of the shank, pivot toward the pulling face */
  heading: number;
  pitch: number;
}

export interface VehiclePose {
  index: number;
  /** body origin: midway between the truck pivots, at rail height */
  position: Vec3;
  /** compass heading (rad) of the vehicle's front (+Y in Blender, -Z in three.js): +s, or -s when reversed */
  heading: number;
  /** nose-up pitch (rad) of the vehicle's front */
  pitch: number;
  /** the trucks in TRAIN order: [leading (toward +s), trailing] */
  trucks: [TruckPose, TruckPose];
  /** the couplers in TRAIN order: [leading, trailing] */
  couplers: [CouplerPose, CouplerPose];
  /** wheel rotation (rad) rolled so far: (distance along the line) / wheel radius, positive when the vehicle rolls
   * toward its own front. A wheel node turns by -spin about its local X axis (three.js, nose toward -Z). */
  spin: number;
}

export interface PoseOptions {
  /** coupler pivot to pulling face (m); default 0.65 */
  couplerReach?: number;
  /** coupler centre height over the rail (m); default 0.876 (34.5 in) */
  couplerHeight?: number;
}

// ------------------------------------------------------------------------------------------------ track line

/** A polyline with arc-length parameterisation, extended straight past both ends. */
export class TrackLine {
  readonly points: Vec3[];
  /** cumulative distance at each point */
  readonly cum: number[];
  readonly length: number;

  constructor(points: Vec3[]) {
    const pts: Vec3[] = [];
    for (const p of points) {
      const q = pts[pts.length - 1];
      if (q && Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) < 1e-6) continue;   // drop repeats
      pts.push([p[0], p[1], p[2]]);
    }
    if (pts.length < 2) throw new Error('TrackLine needs at least two distinct points');
    this.points = pts;
    this.cum = [0];
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i];
      this.cum.push(this.cum[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]));
    }
    this.length = this.cum[this.cum.length - 1];
  }

  /** index i of the segment [i, i + 1] holding s (clamped to the first / last segment) */
  segment(s: number): number {
    const c = this.cum;
    if (s <= 0) return 0;
    if (s >= this.length) return c.length - 2;
    let lo = 0, hi = c.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (c[mid] <= s) lo = mid; else hi = mid;
    }
    return lo;
  }

  /** unit direction of segment i */
  segDir(i: number): Vec3 {
    const a = this.points[i], b = this.points[i + 1];
    const L = this.cum[i + 1] - this.cum[i];
    return [(b[0] - a[0]) / L, (b[1] - a[1]) / L, (b[2] - a[2]) / L];
  }

  /** the point at distance s (straight extension past the ends) */
  pointAt(s: number, out: Vec3 = [0, 0, 0]): Vec3 {
    const i = this.segment(s);
    const d = this.segDir(i);
    const a = this.points[i];
    const u = s - this.cum[i];
    out[0] = a[0] + d[0] * u;
    out[1] = a[1] + d[1] * u;
    out[2] = a[2] + d[2] * u;
    return out;
  }

  /** unit tangent at s (the segment's direction) */
  tangentAt(s: number): Vec3 {
    return this.segDir(this.segment(s));
  }

  /**
   * The distance s' < s whose point lies exactly `d` (3D chord) behind the point at s: the first crossing walking
   * back along the line (exact: per segment it solves the sphere-line quadratic).
   */
  chordBack(s: number, d: number): number {
    return this.chord(s, d, -1);
  }

  /** As chordBack, ahead: s' > s at chord distance d. */
  chordAhead(s: number, d: number): number {
    return this.chord(s, d, 1);
  }

  private chord(s: number, d: number, dir: 1 | -1): number {
    const p = this.pointAt(s);
    const c = this.cum;
    const n = c.length;
    // k = the next vertex in the walking direction (strictly past s); none past the ends (straight extension)
    let k: number;
    if (dir < 0) {
      if (s <= 0) k = -1;
      else if (s > this.length) k = n - 1;
      else { const i = this.segment(s); k = c[i] < s ? i : i - 1; }
    } else {
      if (s >= this.length) k = -1;
      else if (s < 0) k = 0;
      else k = this.segment(s) + 1;
    }
    let s1 = s;
    const a: Vec3 = [0, 0, 0], e: Vec3 = [0, 0, 0];
    for (;;) {
      const finite = k >= 0 && k < n;
      // the segment this piece runs along
      const seg = finite ? (dir < 0 ? Math.min(k, n - 2) : Math.max(k - 1, 0)) : dir < 0 ? 0 : n - 2;
      if (finite) {
        this.pointAt(c[k], e);
        if (Math.hypot(e[0] - p[0], e[1] - p[1], e[2] - p[2]) < d) {
          s1 = c[k];
          k += dir;
          continue;
        }
      }
      // on this piece: |a + u D - p| = d for the u >= 0 where the line leaves the sphere
      this.pointAt(s1, a);
      const t = this.segDir(seg);
      const ax = a[0] - p[0], ay = a[1] - p[1], az = a[2] - p[2];
      const b = (t[0] * ax + t[1] * ay + t[2] * az) * dir;
      const cc = ax * ax + ay * ay + az * az - d * d;
      const u = -b + Math.sqrt(Math.max(0, b * b - cc));
      return s1 + dir * u;
    }
  }
}

// ------------------------------------------------------------------------------------------------ helpers

const sub = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dist = (a: Vec3, b: Vec3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** compass heading (rad) and nose-up pitch of a direction (any length) */
export function headingPitch(v: Vec3): { heading: number; pitch: number } {
  const h = Math.hypot(v[0], v[1]);
  return { heading: Math.atan2(v[0], v[1]), pitch: Math.atan2(v[2], h) };
}

/** The total length of a consist over the end coupler faces, on straight track. */
export function consistLength(vehicles: ConsistVehicle[]): number {
  return vehicles.reduce((n, v) => n + v.spec.length, 0);
}

interface Placed {
  sA: number;           // leading truck pivot (train order)
  sB: number;           // trailing truck pivot
  pA: Vec3;
  pB: Vec3;
  centre: Vec3;
  dir: Vec3;            // unit, trailing -> leading pivot
  lead: Vec3;           // leading coupler pivot
  trail: Vec3;          // trailing coupler pivot
}

function place(line: TrackLine, g: VehicleGeometry, sA: number, reach: number, zc: number): Placed {
  const sB = line.chordBack(sA, g.truckCentres);
  const pA = line.pointAt(sA), pB = line.pointAt(sB);
  const centre: Vec3 = [(pA[0] + pB[0]) / 2, (pA[1] + pB[1]) / 2, (pA[2] + pB[2]) / 2];
  const v = sub(pA, pB);
  const L = Math.hypot(v[0], v[1], v[2]) || 1;
  const dir: Vec3 = [v[0] / L, v[1] / L, v[2] / L];
  const k = g.length / 2 - reach;
  // coupler pivots: on the body axis, raised to coupler height along the body's up (tilted by the pitch)
  const hz = Math.hypot(dir[0], dir[1]) || 1;
  const up: Vec3 = [-dir[0] / hz * dir[2], -dir[1] / hz * dir[2], hz];
  const lead: Vec3 = [centre[0] + dir[0] * k + up[0] * zc, centre[1] + dir[1] * k + up[1] * zc, centre[2] + dir[2] * k + up[2] * zc];
  const trail: Vec3 = [centre[0] - dir[0] * k + up[0] * zc, centre[1] - dir[1] * k + up[1] * zc, centre[2] - dir[2] * k + up[2] * zc];
  return { sA, sB, pA, pB, centre, dir, lead, trail };
}

/**
 * Poses for every vehicle of a consist whose head (the leading vehicle's front coupler face, on straight track)
 * is at distance `headS` along the line. Vehicles are in train order, vehicle 0 leading.
 */
export function poseConsist(line: TrackLine, vehicles: ConsistVehicle[], headS: number, opts: PoseOptions = {}): VehiclePose[] {
  const reach = opts.couplerReach ?? 0.65;
  const zc = opts.couplerHeight ?? 0.876;
  const out: VehiclePose[] = [];
  let prev: Placed | null = null;
  let prevG: VehicleGeometry | null = null;
  for (let i = 0; i < vehicles.length; i++) {
    const g = vehicles[i].spec;
    const over = g.length / 2 - g.truckCentres / 2;    // pulling face to the nearest truck pivot, on straight track
    let pl: Placed;
    if (!prev || !prevG) {
      pl = place(line, g, headS - over, reach, zc);
    } else {
      // solve the leading pivot's s so the coupler pivots of the pair are exactly 2 * reach apart
      const target = 2 * reach;
      const P = prev.trail;
      const f = (s: number) => dist(place(line, g, s, reach, zc).lead, P) - target;
      const s0 = prev.sB - (prevG.length / 2 - prevG.truckCentres / 2) - over;
      // f falls as s grows (the vehicle closes up on the one ahead): bracket and refine (Illinois regula falsi)
      // (on curves the answer is within centimetres of the straight-track guess s0; widen only if needed)
      let lo = s0 - 0.1, hi = s0 + 0.1;
      let flo = f(lo), fhi = f(hi);
      for (let k = 0; flo < 0 && k < 30; k++) { lo -= 0.5 * (k + 1); flo = f(lo); }
      for (let k = 0; fhi > 0 && k < 30; k++) { hi += 0.1 * (k + 1); fhi = f(hi); }
      let s = s0, side = 0;
      for (let k = 0; k < 60; k++) {
        s = (lo * fhi - hi * flo) / (fhi - flo);
        const fs = f(s);
        if (Math.abs(fs) < 1e-10) break;
        if (fs > 0) {
          lo = s; flo = fs;
          if (side === 1) fhi /= 2;
          side = 1;
        } else {
          hi = s; fhi = fs;
          if (side === -1) flo /= 2;
          side = -1;
        }
        if (hi - lo < 1e-10) break;
      }
      pl = place(line, g, s, reach, zc);
    }
    const rev = !!vehicles[i].reversed;
    const body = headingPitch(rev ? [-pl.dir[0], -pl.dir[1], -pl.dir[2]] : pl.dir);
    // trucks: aimed along the chord between the outer axles, +Y toward the vehicle end they are under
    const ext = Math.max(...g.axles.map(Math.abs), 0.5);
    const truck = (s: number, p: Vec3, toward: 1 | -1): TruckPose => {
      const a = line.pointAt(s + ext), b = line.pointAt(s - ext);
      const v = sub(a, b);
      const hp = headingPitch(toward > 0 ? v : [-v[0], -v[1], -v[2]]);
      return { position: p, heading: hp.heading, pitch: hp.pitch, s };
    };
    // couplers: coupled pairs aim at each other's pivot (they meet halfway); free ends point along the body
    const couplerTo = (from: Vec3, to: Vec3): CouplerPose => ({ pivot: from, ...headingPitch(sub(to, from)) });
    const leadC = prev ? couplerTo(pl.lead, prev.trail)
      : { pivot: pl.lead, ...headingPitch(pl.dir) };
    const trailC = { pivot: pl.trail, ...headingPitch([-pl.dir[0], -pl.dir[1], -pl.dir[2]]) };
    if (prev && out.length) {
      // the vehicle ahead's trailing coupler aims back at this one's leading pivot
      out[out.length - 1].couplers[1] = couplerTo(prev.trail, pl.lead);
    }
    const r = g.wheelDiameter / 2;
    const mid = (pl.sA + pl.sB) / 2;
    out.push({
      index: i,
      position: pl.centre,
      heading: body.heading,
      pitch: body.pitch,
      trucks: [truck(pl.sA, pl.pA, 1), truck(pl.sB, pl.pB, -1)],
      couplers: [leadC, trailC],
      spin: (rev ? -mid : mid) / r,
    });
    prev = pl;
    prevG = g;
  }
  return out;
}

/** local (x east, y north, z up) to three.js (X east, Y up, Z south) */
export function toThree(p: Vec3): Vec3 {
  return [p[0], p[2], -p[1]];
}
