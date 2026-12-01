import * as THREE from 'three';
import { PointerLockControls } from 'three/examples/jsm/controls/PointerLockControls.js';
import type { ExtendedTriangle } from 'three-mesh-bvh';
import { ColliderSet, groupBySource, type Collider, type ShapecastCallbacks } from './physics/colliders';
import type { Terrain } from './terrain';

const EYE = 1.65;         // eye height above feet (m)
const RADIUS = 0.3;       // capsule radius
const HEIGHT = 1.8;       // capsule height
const WALK = 1.5;         // m/s — real walking pace, it's a 1:1 world
const RUN = 4.5;
const FLY = 25;
const GRAVITY = 9.81;
const JUMP = 4.2;
const STEP = 0.45;        // max step-up onto building geometry

/**
 * Builds the collision world from world-space meshes: one BVH per source (procedural buildings,
 * landscape, bridges, each hero model) in a ColliderSet. Meshes with userData.collider === false are
 * skipped; userData.collider === 'proxy' replaces the other meshes of its source.
 * Bodies build in a worker when available (the player stands on the terrain until they are ready);
 * pass { sync: true } to build them here, now.
 */
export function buildCollider(meshes: THREE.Mesh[], opts: { sync?: boolean; set?: ColliderSet } = {}): ColliderSet {
  const t0 = performance.now();
  const set = opts.set ?? new ColliderSet();
  for (const [id, list] of groupBySource(meshes)) void set.add(id, list, { sync: opts.sync });
  performance.measure?.('cm:collider', { start: t0, end: performance.now() });
  return set;
}

export class Player {
  readonly controls: PointerLockControls;
  readonly feet = new THREE.Vector3();
  private readonly vel = new THREE.Vector3();
  private readonly keys = new Set<string>();
  private onGround = false;
  fly = false;
  /** a ColliderSet (or any MeshBVH-like collider) */
  collider: Collider | null = null;

  private readonly seg = new THREE.Line3();
  private readonly box = new THREE.Box3();
  private readonly v1 = new THREE.Vector3();
  private readonly v2 = new THREE.Vector3();
  private readonly ray = new THREE.Ray();
  private readonly move = new THREE.Vector3();
  private readonly triPoint = new THREE.Vector3();
  private readonly capPoint = new THREE.Vector3();
  /** shapecast callbacks, built once (the per-frame path allocates nothing) */
  private readonly cast: ShapecastCallbacks;

  constructor(private camera: THREE.PerspectiveCamera, dom: HTMLElement, private terrain: Terrain) {
    this.controls = new PointerLockControls(camera, dom);
    addEventListener('keydown', (e) => {
      this.keys.add(e.code);
      if (e.code === 'Space' && this.onGround && !this.fly) {
        this.vel.y = JUMP;
        this.onGround = false;
      }
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.keys.clear());
    const seg = this.seg, triPoint = this.triPoint, capPoint = this.capPoint;
    this.cast = {
      intersectsBounds: (b) => b.intersectsBox(this.box),
      intersectsTriangle: (tri: ExtendedTriangle) => {
        const dist = tri.closestPointToSegment(seg, triPoint, capPoint);
        if (dist < RADIUS) {
          const depth = RADIUS - dist;
          const dir = capPoint.sub(triPoint).normalize();
          dir.y = 0; // walls push sideways only; ground handled separately
          if (dir.lengthSq() < 1e-6) return;
          dir.normalize();
          seg.start.addScaledVector(dir, depth);
          seg.end.addScaledVector(dir, depth);
        }
      },
    };
  }

  /** Spawn at local (east, north), standing on the terrain. */
  spawn(x: number, y: number, headingDeg = 0) {
    this.feet.set(x, this.terrain.heightAt(x, y), -y);
    this.vel.set(0, 0, 0);
    this.camera.rotation.set(0, THREE.MathUtils.degToRad(-headingDeg), 0, 'YXZ');
    this.syncCamera();
  }

  /** Local frame coords of the feet: [east, north, elevation]. */
  local(): [number, number, number] {
    return [this.feet.x, -this.feet.z, this.feet.y];
  }

  update(dt: number) {
    dt = Math.min(dt, 0.05);
    const k = this.keys;
    const fwd = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0);
    const side = (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0);
    const speed = this.fly ? FLY * (k.has('ShiftLeft') ? 3 : 1) : (k.has('ShiftLeft') ? RUN : WALK);

    const dir = this.camera.getWorldDirection(this.v1);
    if (!this.fly) dir.y = 0;
    dir.normalize();
    const right = this.v2.crossVectors(dir, this.camera.up).normalize();
    const move = this.move.set(0, 0, 0).addScaledVector(dir, fwd).addScaledVector(right, side);
    if (move.lengthSq() > 0) move.normalize().multiplyScalar(speed);

    if (this.fly) {
      const up = (k.has('Space') ? 1 : 0) - (k.has('KeyC') || k.has('ControlLeft') ? 1 : 0);
      move.y += up * speed;
      this.feet.addScaledVector(move, dt);
      this.vel.set(0, 0, 0);
      this.syncCamera();
      return;
    }

    this.vel.y -= GRAVITY * dt;
    this.feet.x += move.x * dt;
    this.feet.z += move.z * dt;
    this.feet.y += this.vel.y * dt;

    this.collide();

    // ground: terrain, or the top of building geometry within step height
    let ground = this.terrain.heightAt(this.feet.x, -this.feet.z);
    if (this.collider) {
      this.ray.origin.set(this.feet.x, this.feet.y + STEP, this.feet.z);
      this.ray.direction.set(0, -1, 0);
      const hit = this.collider.raycastFirst(this.ray, THREE.DoubleSide);
      if (hit && hit.point.y > ground && hit.point.y <= this.feet.y + STEP) ground = hit.point.y;
    }
    if (this.feet.y <= ground) {
      this.feet.y = ground;
      this.vel.y = Math.max(this.vel.y, 0);
      this.onGround = true;
    } else {
      this.onGround = this.feet.y - ground < 0.05;
    }
    this.syncCamera();
  }

  private collide() {
    if (!this.collider) return;
    const seg = this.seg;
    seg.start.set(this.feet.x, this.feet.y + RADIUS + STEP * 0.5, this.feet.z);
    seg.end.set(this.feet.x, this.feet.y + HEIGHT - RADIUS, this.feet.z);
    this.box.makeEmpty().expandByPoint(seg.start).expandByPoint(seg.end);
    this.box.min.addScalar(-RADIUS);
    this.box.max.addScalar(RADIUS);
    this.collider.shapecast(this.cast);
    this.feet.x = seg.start.x;
    this.feet.z = seg.start.z;
  }

  private syncCamera() {
    this.camera.position.set(this.feet.x, this.feet.y + EYE, this.feet.z);
  }
}
