import * as THREE from 'three';
import type { ExtendedTriangle } from 'three-mesh-bvh';
import type { Collider, ShapecastCallbacks } from './colliders';
import type { TrunkSet } from './trunks';
import type { MovingBoxes } from './boxes';

/**
 * Character collision against the triangle world (a ColliderSet), the terrain heightfield, tree trunks and moving
 * boxes (src/physics/boxes.ts: the train's cars).
 *
 * The body is a vertical capsule standing on its feet. `bottom` lifts its lower end off the feet: walking uses
 * a lifted capsule (bottom = step height), so anything lower than a step never touches it and is climbed by
 * the ground probe instead (curbs, stair treads); flying uses the full body.
 *
 * Moves are swept: `move()` splits a displacement into substeps no longer than half the radius, and after
 * each substep the capsule is pushed out of every triangle it overlaps (`resolve`). A capsule that starts
 * outside a surface therefore cannot cross it, however fast it moves (no tunnelling through thin walls,
 * glass panes or single-sided roofs). The ground probe casts down from step height above the feet through
 * the whole vertical displacement of the substep, so landing cannot skip a floor either.
 */

export interface CapsuleShape {
  radius: number;
  /** height of the capsule's lowest point above the feet */
  bottom: number;
  /** height of the capsule's top above the feet */
  height: number;
  /** push out along the full contact direction (fly) instead of horizontally only (walk; ceilings push down) */
  vertical: boolean;
}

export interface Contacts {
  /** horizontal blocking contacts (walls) */
  wall: boolean;
  /** a surface above pushed the capsule down */
  ceiling: boolean;
  /** tree trunks touched */
  trunk: boolean;
  /** total push applied (three.js world) */
  push: THREE.Vector3;
}

export interface GroundHit {
  /** surface height (three.js Y) */
  y: number;
  normal: THREE.Vector3;
  /** from the triangle world (else the terrain) */
  mesh: boolean;
  /** steeper than the slope limit */
  steep: boolean;
  /** the moving box (src/physics/boxes.ts) whose top this is, else -1 */
  box?: number;
}

/** walkable if the surface normal's Y is at least this (cos 50°) */
export const WALKABLE_NY = Math.cos(THREE.MathUtils.degToRad(50));
/** terrain is walkable up to 60° (lidar banks are steep; buildings and walls stop you before that) */
export const TERRAIN_WALKABLE_NY = Math.cos(THREE.MathUtils.degToRad(60));

const _seg = new THREE.Line3();
const _box = new THREE.Box3();
const _tri = new THREE.Vector3();
const _cap = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _n = new THREE.Vector3();
const _ray = new THREE.Ray();
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _xy = [0, 0];
const _bg = { id: -1, y: 0 };
const _bn = [0, 0, 0];

export class CharacterWorld {
  collider: Collider | null = null;
  trunks: TrunkSet | null = null;
  /** moving obstacles (the train), set by their owner; null: none */
  boxes: MovingBoxes | null = null;

  /** per-resolve state for the shapecast callbacks (built once, so the per-frame path allocates nothing) */
  private shape: CapsuleShape = { radius: 0.3, bottom: 0, height: 1.8, vertical: false };
  private readonly prevCenter = new THREE.Vector3();
  private contacts: Contacts = { wall: false, ceiling: false, trunk: false, push: new THREE.Vector3() };
  private touched = 0;
  private readonly cast: ShapecastCallbacks;
  /** counters for the walk audit and the perf overlay */
  readonly stats = { substeps: 0, resolves: 0, rays: 0 };

  /**
   * `heightAt(x, z, y?)`: terrain height (three.js Y) at three.js world x, z; given the height y of the point asking,
   * a point inside a space dug under the terrain (the railway's tunnel: src/terrain.ts underground) gets its floor.
   */
  constructor(readonly heightAt: (x: number, z: number, y?: number) => number) {
    this.cast = {
      intersectsBounds: (b) => b.intersectsBox(_box),
      intersectsTriangle: (tri: ExtendedTriangle) => {
        const r = this.shape.radius;
        const dist = tri.closestPointToSegment(_seg, _tri, _cap);
        if (dist >= r) return false;
        let depth = r - dist;
        if (dist > 1e-5) {
          _dir.subVectors(_cap, _tri).divideScalar(dist);
        } else {
          // the triangle cuts the capsule's axis: push out along its normal, towards where the body came from
          tri.getNormal(_dir);
          _n.subVectors(this.prevCenter, _tri);
          if (_n.dot(_dir) < 0) _dir.negate();
          depth = r;
          // walking into the edge of a flat surface (an eave at chest height): back off horizontally instead
          if (!this.shape.vertical && Math.abs(_dir.y) >= 0.6) {
            _n.y = 0;
            const l = _n.length();
            if (l > 1e-4) _dir.copy(_n).divideScalar(l);
          }
        }
        if (!this.shape.vertical) {
          if (_dir.y < -0.6) {
            // a surface above (soffit, ceiling, underside of a stair): push down
            this.contacts.ceiling = true;
            _dir.set(0, -1, 0);
          } else {
            // walls and ledges taller than a step push sideways only
            _dir.y = 0;
            let l = _dir.length();
            if (l < 1e-4) {
              // a floor-like surface inside the body above the step (the underside of a ramp or deck met from
              // below): back off horizontally the way the body came, else down
              _dir.subVectors(this.prevCenter, _tri);
              _dir.y = 0;
              l = _dir.length();
              if (l < 1e-4) {
                // moving straight up or down into it: out past its nearest edge (away from its middle)
                _dir.set(_cap.x - (tri.a.x + tri.b.x + tri.c.x) / 3, 0, _cap.z - (tri.a.z + tri.b.z + tri.c.z) / 3);
                l = _dir.length();
              }
              if (l < 1e-4) { _dir.set(0, -1, 0); l = 1; this.contacts.ceiling = true; }
            }
            _dir.divideScalar(l);
            this.contacts.wall = true;
          }
        } else if (_dir.y < -0.6) this.contacts.ceiling = true;
        else if (_dir.y < 0.6) this.contacts.wall = true;
        _seg.start.addScaledVector(_dir, depth);
        _seg.end.addScaledVector(_dir, depth);
        this.touched++;
        return false;
      },
    };
  }

  /**
   * Push the capsule at `feet` out of the triangle world and the trunks (in place). `prev` is where the feet
   * were before this substep (it orients pushes for triangles that cut through the body). Returns contacts.
   */
  resolve(feet: THREE.Vector3, prev: THREE.Vector3, shape: CapsuleShape, contacts: Contacts): Contacts {
    this.stats.resolves++;
    this.shape = shape;
    this.contacts = contacts;
    const r = shape.radius;
    const lo = shape.bottom + r, hi = Math.max(lo, shape.height - r);
    this.prevCenter.set(prev.x, prev.y + (lo + hi) / 2, prev.z);
    const sx = feet.x, sy = feet.y, sz = feet.z;
    if (this.collider) {
      for (let pass = 0; pass < 3; pass++) {
        _seg.start.set(feet.x, feet.y + lo, feet.z);
        _seg.end.set(feet.x, feet.y + hi, feet.z);
        _box.makeEmpty().expandByPoint(_seg.start).expandByPoint(_seg.end);
        _box.min.addScalar(-r - 0.05);
        _box.max.addScalar(r + 0.05);
        this.touched = 0;
        this.collider.shapecast(this.cast);
        feet.set(_seg.start.x, _seg.start.y - lo, _seg.start.z);
        if (!this.touched) break;
      }
    }
    if (this.trunks) {
      if (this.trunks.resolve(feet.x, -feet.z, feet.y + shape.bottom, feet.y + shape.height, r, _xy)) {
        feet.x = _xy[0];
        feet.z = -_xy[1];
        contacts.trunk = true;
        contacts.wall = true;
      }
    }
    if (this.boxes?.n && this.boxes.resolve(feet.x, feet.z, feet.y + shape.bottom, feet.y + shape.height, r, _xy)) {
      feet.x = _xy[0];
      feet.z = _xy[1];
      contacts.wall = true;
    }
    contacts.push.x += feet.x - sx;
    contacts.push.y += feet.y - sy;
    contacts.push.z += feet.z - sz;
    return contacts;
  }

  /**
   * Highest walkable-or-not support under (x, z) between `top` and `bottom` (three.js Y): the terrain or the
   * first triangle a downward ray from `top` meets. Null when nothing is in range.
   */
  ground(x: number, z: number, top: number, bottom: number, out: GroundHit): GroundHit | null {
    const t = this.heightAt(x, z, top);
    let found = false;
    out.box = -1;
    if (t <= top && t >= bottom) {
      out.y = t;
      this.terrainNormal(x, z, out.normal, top);
      out.mesh = false;
      out.steep = out.normal.y < TERRAIN_WALKABLE_NY;
      found = true;
    }
    if (this.collider && top > bottom) {
      this.stats.rays++;
      _ray.origin.set(x, top, z);
      _ray.direction.set(0, -1, 0);
      const hit = this.collider.raycastFirst(_ray, THREE.DoubleSide, 0, top - bottom);
      if (hit && hit.point.y >= bottom && (!found || hit.point.y > out.y)) {
        out.y = hit.point.y;
        if (hit.face) out.normal.copy(hit.face.normal); else out.normal.set(0, 1, 0);
        if (out.normal.y < 0) out.normal.negate(); // DoubleSide: a hit from above is the top of whatever it is
        out.mesh = true;
        out.steep = out.normal.y < WALKABLE_NY;
        found = true;
      }
    }
    if (this.boxes?.n && this.boxes.ground(x, z, top, bottom, _bg) && (!found || _bg.y > out.y)) {
      out.y = _bg.y;
      out.normal.set(0, 1, 0);
      out.mesh = true;
      out.steep = false;
      out.box = _bg.id;
      found = true;
    }
    return found ? out : null;
  }

  /** Terrain surface normal at three.js (x, z), from the heightfield's slopes (y: the asking point's height). */
  terrainNormal(x: number, z: number, out: THREE.Vector3, y?: number): THREE.Vector3 {
    const e = 0.5;
    const hx = this.heightAt(x + e, z, y) - this.heightAt(x - e, z, y);
    const hz = this.heightAt(x, z + e, y) - this.heightAt(x, z - e, y);
    return out.set(-hx, 2 * e, -hz).normalize();
  }

  /** Is there room for the capsule's top at `feet` (e.g. to stand up from a crouch)? */
  headroom(feet: THREE.Vector3, from: number, to: number, radius: number): boolean {
    if (!this.collider) return true;
    _ray.origin.set(feet.x, feet.y + from, feet.z);
    _ray.direction.set(0, 1, 0);
    const hit = this.collider.raycastFirst(_ray, THREE.DoubleSide, 0, to - from + radius);
    return !hit;
  }

  /**
   * First hit along a ray against the triangle world, the trunks and the terrain (three.js world), or null.
   * `normal` faces the ray's origin.
   */
  raycast(origin: THREE.Vector3, dir: THREE.Vector3, max: number, out: { point: THREE.Vector3; normal: THREE.Vector3; distance: number; object?: THREE.Object3D }) {
    let best = max;
    let found = false;
    _a.copy(dir).normalize();
    if (this.collider) {
      _ray.origin.copy(origin);
      _ray.direction.copy(_a);
      const hit = this.collider.raycastFirst(_ray, THREE.DoubleSide, 0, max);
      if (hit && hit.distance <= best) {
        best = hit.distance;
        out.point.copy(hit.point);
        if (hit.face) out.normal.copy(hit.face.normal); else out.normal.copy(_a).negate();
        if (out.normal.dot(_a) > 0) out.normal.negate();
        const src = (this.collider as { sourceAt?: (h: unknown) => { mesh: THREE.Mesh } | null }).sourceAt?.(hit);
        out.object = src?.mesh ?? hit.object;
        found = true;
      }
    }
    if (this.trunks) {
      const h2 = Math.hypot(_a.x, _a.z);
      if (h2 > 1e-4) {
        const d2 = this.trunks.raycast2D(origin.x, -origin.z, _a.x, -_a.z, best * h2);
        if (d2 >= 0) {
          const d = d2 / h2;
          const y = origin.y + _a.y * d;
          const ground = this.heightAt(origin.x + _a.x * d, origin.z + _a.z * d);
          if (d < best && y >= ground - 0.2 && y <= ground + 4) {
            best = d;
            out.point.copy(origin).addScaledVector(_a, d);
            out.normal.set(-_a.x, 0, -_a.z).normalize();
            out.object = undefined;
            found = true;
          }
        }
      }
    }
    if (this.boxes?.n) {
      const d = this.boxes.raycast(origin.x, origin.y, origin.z, _a.x, _a.y, _a.z, best, _bn);
      if (d >= 0 && d <= best) {
        best = d;
        out.point.copy(origin).addScaledVector(_a, d);
        out.normal.set(_bn[0], _bn[1], _bn[2]);
        out.object = undefined;
        found = true;
      }
    }
    // terrain: march, then bisect
    const step = 0.75;
    let prevT = 0, prevAbove = origin.y - this.heightAt(origin.x, origin.z, origin.y);
    if (prevAbove >= 0) {
      for (let t = step; t <= best + step; t += step) {
        const tt = Math.min(t, best);
        _b.copy(origin).addScaledVector(_a, tt);
        const above = _b.y - this.heightAt(_b.x, _b.z, _b.y);
        if (above < 0) {
          let lo = prevT, hi = tt;
          for (let k = 0; k < 12; k++) {
            const mid = (lo + hi) / 2;
            _b.copy(origin).addScaledVector(_a, mid);
            if (_b.y - this.heightAt(_b.x, _b.z, _b.y) < 0) hi = mid; else lo = mid;
          }
          if (hi < best || !found) {
            best = hi;
            out.point.copy(origin).addScaledVector(_a, hi);
            out.point.y = this.heightAt(out.point.x, out.point.z, out.point.y);
            this.terrainNormal(out.point.x, out.point.z, out.normal, out.point.y);
            out.object = undefined;
            found = true;
          }
          break;
        }
        prevT = tt; prevAbove = above;
        if (tt >= best) break;
      }
    }
    void prevAbove;
    if (!found) return null;
    out.distance = best;
    return out;
  }
}
