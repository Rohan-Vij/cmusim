import type * as THREE from 'three';

/**
 * Tree crowns as ellipsoids for the third-person camera rig (src/avatar/camera.ts `extraCast`): while the player
 * swings (the crowns are swing anchors) the boom pulls in front of a crown instead of filling the screen with
 * leaves. A crown: centred CROWN_MID of the tree height above its ground, CROWN_HALF of the height tall each way,
 * CROWN_R of its crown radius across, which covers the drawn crowns (src/landscape/trees.ts) without the trunk.
 *
 * Records are public/data/trees.json's (local x east, y north, z ground, h height, r crown radius). Pure: type
 * imports only, allocation-free per cast.
 */
export interface CrownTree { x: number; y: number; z?: number; h?: number; r?: number }

const CELL = 16;
const CROWN_MID = 0.675;
const CROWN_HALF = 0.3;
const CROWN_R = 0.9;
/** crowns smaller than this (m tall) don't matter to the camera */
const MIN_H = 4;

const key = (i: number, j: number) => (i + 4096) * 8192 + (j + 4096);

export class CrownVolumes {
  /** per crown: centre x, y, z (three.js), horizontal and vertical semi-axes */
  private readonly data: Float32Array;
  private readonly cells = new Map<number, number[]>();
  private readonly seen: Uint32Array;
  private stamp = 0;
  readonly count: number;

  constructor(trees: CrownTree[]) {
    const keep = trees.filter((t) => t.z != null && (t.h ?? 0) >= MIN_H && (t.r ?? 0) > 0.3 && Number.isFinite(t.x) && Number.isFinite(t.y));
    this.data = new Float32Array(keep.length * 5);
    this.seen = new Uint32Array(keep.length);
    keep.forEach((t, n) => {
      const h = t.h!, o = n * 5;
      const cx = t.x, cy = t.z! + h * CROWN_MID, cz = -t.y, rh = t.r! * CROWN_R, rv = h * CROWN_HALF;
      this.data[o] = cx; this.data[o + 1] = cy; this.data[o + 2] = cz; this.data[o + 3] = rh; this.data[o + 4] = rv;
      for (let i = Math.floor((cx - rh) / CELL); i <= Math.floor((cx + rh) / CELL); i++) {
        for (let j = Math.floor((cz - rh) / CELL); j <= Math.floor((cz + rh) / CELL); j++) {
          const k = key(i, j);
          const list = this.cells.get(k);
          if (list) list.push(n); else this.cells.set(k, [n]);
        }
      }
    });
    this.count = keep.length;
  }

  /** true when the point (three.js world) is inside a crown */
  contains(p: THREE.Vector3): boolean {
    const list = this.cells.get(key(Math.floor(p.x / CELL), Math.floor(p.z / CELL)));
    if (!list) return false;
    const d = this.data;
    for (const n of list) {
      const o = n * 5;
      const x = (p.x - d[o]) / d[o + 3], y = (p.y - d[o + 1]) / d[o + 4], z = (p.z - d[o + 2]) / d[o + 3];
      if (x * x + y * y + z * z < 1) return true;
    }
    return false;
  }

  /**
   * Distance along the unit ray (o, dir) to the first crown it enters within `max`, or null. A crown the ray
   * starts in is ignored (the camera can't be pulled out of it by moving along the ray).
   */
  cast(o: THREE.Vector3, dir: THREE.Vector3, max: number): number | null {
    const d = this.data;
    const stamp = ++this.stamp;
    let best = max;
    let hit = false;
    const ex = o.x + dir.x * max, ez = o.z + dir.z * max;
    const i0 = Math.floor(Math.min(o.x, ex) / CELL), i1 = Math.floor(Math.max(o.x, ex) / CELL);
    const j0 = Math.floor(Math.min(o.z, ez) / CELL), j1 = Math.floor(Math.max(o.z, ez) / CELL);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const list = this.cells.get(key(i, j));
      if (!list) continue;
      for (const n of list) {
        if (this.seen[n] === stamp) continue;
        this.seen[n] = stamp;
        const k = n * 5, rh = d[k + 3], rv = d[k + 4];
        // into the unit sphere's space
        const px = (o.x - d[k]) / rh, py = (o.y - d[k + 1]) / rv, pz = (o.z - d[k + 2]) / rh;
        const dx = dir.x / rh, dy = dir.y / rv, dz = dir.z / rh;
        const c = px * px + py * py + pz * pz - 1;
        if (c <= 0) continue; // starts inside
        const b = px * dx + py * dy + pz * dz;
        if (b >= 0) continue; // pointing away
        const a = dx * dx + dy * dy + dz * dz;
        const disc = b * b - a * c;
        if (disc < 0) continue;
        const t = (-b - Math.sqrt(disc)) / a;
        if (t >= 0 && t < best) { best = t; hit = true; }
      }
    }
    return hit ? best : null;
  }
}
