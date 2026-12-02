import * as THREE from 'three';
import type { ExtendedTriangle } from 'three-mesh-bvh';
import type { Collider } from '../../physics/colliders';
import type { ModeContext, ModeInput, PlayerState, RayHit } from './contracts';

/**
 * A stand-alone ModeContext over any `Collider` (a ColliderSet or a bare MeshBVH in world space) and a height
 * function. The swing tests use it (Node, synthetic and campus worlds) and so does the in-app probe before the
 * Phase D1 controller lands; the real controller provides its own context with the same contract.
 */
export function makeState(): PlayerState {
  return { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0 };
}

export function makeInput(): ModeInput {
  return { forward: 0, right: 0, up: 0, jump: false, sprint: false, fire: false, altFire: false, interact: false, yaw: 0, pitch: 0 };
}

const HEIGHT = 1.8;

export interface HarnessOptions {
  collider: Collider | null;
  /** terrain height at three.js world (x, z) */
  heightAt: (x: number, z: number) => number;
  camera?: THREE.Camera;
  scene?: THREE.Scene;
  state?: PlayerState;
  input?: ModeInput;
}

export function colliderContext(o: HarnessOptions): ModeContext {
  const ray = new THREE.Ray();
  const seg = new THREE.Line3();
  const box = new THREE.Box3();
  const triPoint = new THREE.Vector3(), capPoint = new THREE.Vector3(), dir = new THREE.Vector3();
  const cur = new THREE.Vector3(), out = new THREE.Vector3(), step = new THREE.Vector3();
  let radius = 0.3;
  const cast = {
    intersectsBounds: (b: THREE.Box3) => b.intersectsBox(box),
    intersectsTriangle: (tri: ExtendedTriangle) => {
      const dist = tri.closestPointToSegment(seg, triPoint, capPoint);
      if (dist < radius) {
        const depth = radius - dist;
        dir.subVectors(capPoint, triPoint);
        if (dir.lengthSq() < 1e-10) dir.copy(tri.getNormal(dir));
        dir.normalize();
        seg.start.addScaledVector(dir, depth);
        seg.end.addScaledVector(dir, depth);
      }
    },
  };
  /** push the capsule standing on `feet` out of the geometry; returns the new feet (in `feet`) */
  const resolve = (feet: THREE.Vector3) => {
    if (!o.collider) return feet;
    for (let it = 0; it < 3; it++) {
      seg.start.set(feet.x, feet.y + radius + 0.1, feet.z);
      seg.end.set(feet.x, feet.y + HEIGHT - radius, feet.z);
      box.makeEmpty().expandByPoint(seg.start).expandByPoint(seg.end);
      box.min.addScalar(-radius); box.max.addScalar(radius);
      const sx = seg.start.x, sy = seg.start.y, sz = seg.start.z;
      o.collider.shapecast(cast);
      const dx = seg.start.x - sx, dy = seg.start.y - sy, dz = seg.start.z - sz;
      if (dx * dx + dy * dy + dz * dz < 1e-10) break;
      feet.x += dx; feet.y += dy; feet.z += dz;
    }
    return feet;
  };
  return {
    state: o.state ?? makeState(),
    input: o.input ?? makeInput(),
    camera: o.camera ?? new THREE.PerspectiveCamera(),
    scene: o.scene ?? new THREE.Scene(),
    heightAt: o.heightAt,
    raycast(origin, d, max): RayHit | null {
      if (!o.collider) return null;
      ray.origin.copy(origin);
      ray.direction.copy(d);
      const hit = o.collider.raycastFirst(ray, THREE.DoubleSide, 0, max);
      if (!hit || hit.distance > max) return null;
      const normal = hit.face ? hit.face.normal.clone() : new THREE.Vector3(0, 1, 0);
      if (normal.dot(d) > 0) normal.negate();
      return { point: hit.point.clone(), normal, distance: hit.distance, object: hit.object };
    },
    collideCapsule(from, to, r) {
      radius = r;
      cur.copy(from);
      step.subVectors(to, from);
      const n = Math.max(1, Math.ceil(step.length() / (r * 0.5)));
      step.divideScalar(n);
      for (let i = 0; i < n; i++) resolve(cur.add(step));
      return out.copy(cur);
    },
  };
}

/** Builds a MeshBVH-backed Collider from world-space meshes (tests and tools; the app uses ColliderSet). */
export async function bvhCollider(geometry: THREE.BufferGeometry): Promise<Collider> {
  const { MeshBVH } = await import('three-mesh-bvh');
  return new MeshBVH(geometry) as unknown as Collider;
}
