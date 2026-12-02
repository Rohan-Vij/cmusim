/**
 * The spray can. P equips it; hold the left mouse button to spray at the fence under the crosshair (within
 * arm's reach plus the spray's throw, REACH). Samples the hit at SAMPLE_HZ into a stroke (points in atlas
 * texels, quarter-texel fixed point), shows the stroke being drawn at once (FenceSync.preview), and sends it
 * as one op every FLUSH_S or when it moves to another island (post / rail bay). Keeps under the server's
 * rate limits with its own copy of the limiter, so a normal painter is never rejected. A ring shows the
 * nozzle footprint on the fence and a little coloured mist flies from the can.
 */
import * as THREE from 'three';
import {
  ATLAS_H, ATLAS_W, LIMITS, PT_SCALE, SAMPLE_HZ, StrokeLimiter, TEXELS_PER_M, islandAt,
  type Layout, type StrokeOp,
} from './core';
import type { FenceSync } from './sync';
import { NOZZLES, PALETTE } from './ui';

export const REACH = 2.6;
const FLUSH_S = 0.2;
const MIST = 64;
/** third person: when the crosshair ray passes over the Fence, the can also tries the view tilted down this much (rad) */
const AIM_DROP = 0.35;
/** the Fence's own collision body (src/fence/index.ts adds it to the player's ColliderSet): never "in the way" */
const FENCE_BODY = 'fence';

interface ColliderLike {
  raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number, filter?: (id: string) => boolean): { distance: number } | null;
}
const notFence = (id: string) => id !== FENCE_BODY;

export interface SprayHit { point: THREE.Vector3; normal: THREE.Vector3; x: number; y: number; island: number; distance: number }

export class SprayTool {
  equipped = false;
  spraying = false;
  color = PALETTE[0].c;
  custom = 0x19b3c8;
  size = 1;
  onChange: (() => void) | null = null;
  /** last aim result (null: not on the fence / out of reach) */
  hit: SprayHit | null = null;

  private stroke: StrokeOp | null = null;
  private strokeAge = 0;
  private acc = 0;
  private n = 0;
  private readonly limiter = new StrokeLimiter(performance.now());
  private readonly raycaster = new THREE.Raycaster();
  private readonly ray = new THREE.Ray();
  private readonly cursor: THREE.Mesh;
  private readonly mist: THREE.Points;
  private readonly mistVel: Float32Array;
  private readonly mistLife: Float32Array;
  private mistNext = 0;
  private readonly tmp = new THREE.Vector3();
  private readonly tmp2 = new THREE.Vector3();
  private readonly nm = new THREE.Matrix3();
  private readonly q = new THREE.Quaternion();

  constructor(
    private camera: THREE.Camera,
    private scene: THREE.Scene,
    private fence: THREE.Mesh,
    private layout: Layout,
    private sync: FenceSync,
    private author: string,
    private collider: () => ColliderLike | null | undefined,
    /**
     * where reach is measured from (the player's eye): in third person the camera sits metres behind the player, so
     * the aim ray starts at the camera but the can only reaches REACH from the body. Absent: from the camera.
     */
    private reachFrom: (() => THREE.Vector3 | null) | null = null,
  ) {
    this.raycaster.far = reachFrom ? REACH + 12 : REACH;
    const ring = new THREE.RingGeometry(0.82, 1, 40);
    this.cursor = new THREE.Mesh(ring, new THREE.MeshBasicMaterial({
      color: 0xffffff, transparent: true, opacity: 0.75, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, toneMapped: false,
    }));
    this.cursor.name = 'fence-cursor';
    this.cursor.visible = false;
    this.cursor.renderOrder = 10;
    this.cursor.userData.dynamic = true;
    this.cursor.userData.collider = false;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(MIST * 3), 3).setUsage(THREE.DynamicDrawUsage));
    this.mist = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.012, transparent: true, opacity: 0.55, depthWrite: false, toneMapped: false }));
    this.mist.name = 'fence-mist';
    this.mist.frustumCulled = false;
    this.mist.visible = false;
    this.mist.userData.dynamic = true;
    this.mist.userData.collider = false;
    this.mistVel = new Float32Array(MIST * 3);
    this.mistLife = new Float32Array(MIST);
    scene.add(this.cursor, this.mist);
  }

  /** objects whose programs the loader should warm */
  get helpers(): THREE.Object3D[] { return [this.cursor, this.mist]; }

  get radiusTexels(): number {
    return Math.min(LIMITS.maxR, Math.max(LIMITS.minR, Math.round(NOZZLES[this.size].m * TEXELS_PER_M)));
  }

  setEquipped(v: boolean): void {
    if (this.equipped === v) return;
    this.equipped = v;
    if (!v) this.setSpraying(false);
    this.cursor.visible = false;
    this.onChange?.();
  }

  setSpraying(v: boolean): void {
    if (v && !this.equipped) return;
    if (this.spraying === v) return;
    this.spraying = v;
    this.acc = 1 / SAMPLE_HZ; // first sample right away
    if (!v) this.flush();
  }

  setColor(c: number, custom = false): void {
    if (custom) this.custom = c;
    if (this.stroke && this.stroke.c !== c) this.flush();
    this.color = c;
    this.onChange?.();
  }

  setSize(i: number): void {
    const s = Math.min(NOZZLES.length - 1, Math.max(0, i));
    if (s === this.size) return;
    this.flush();
    this.size = s;
    this.onChange?.();
  }

  private readonly aimO = new THREE.Vector3();
  private readonly aimD = new THREE.Vector3();
  private readonly eyeD = new THREE.Vector3();
  private readonly axis = new THREE.Vector3();

  /**
   * Aim from the camera through the crosshair. In third person (reachFrom) the camera sits metres behind and above
   * the player, so at an ordinary pitch its ray passes over the 1.2 m Fence: then the can aims from the eye, first
   * at what the crosshair points at, then along the view tilted down by AIM_DROP. The cursor ring shows the result.
   */
  aim(): SprayHit | null {
    const o = this.camera.getWorldPosition(this.aimO);
    const d = this.camera.getWorldDirection(this.aimD);
    const direct = this.aimRay(o, d);
    if (direct || !this.reachFrom) return direct;
    const eye = this.reachFrom();
    if (!eye) return null;
    // 1. from the eye toward the crosshair's target (what the camera ray hits, else a point 40 m out)
    let far = 40;
    const col = this.collider();
    if (col) {
      this.ray.origin.copy(o); this.ray.direction.copy(d);
      const t = col.raycastFirst(this.ray, THREE.DoubleSide, 0, far);
      if (t) far = t.distance;
    }
    const e = this.eyeD.copy(o).addScaledVector(d, far).sub(eye).normalize();
    const toTarget = this.aimRay(eye, e);
    if (toTarget) return toTarget;
    // 2. from the eye along the view, tilted down
    const right = this.axis.crossVectors(d, this.camera.up).normalize();
    if (right.lengthSq() < 1e-6) return null;
    e.copy(d).applyAxisAngle(right, -AIM_DROP);
    return this.aimRay(eye, e);
  }

  aimRay(origin: THREE.Vector3, dir: THREE.Vector3): SprayHit | null {
    this.raycaster.set(origin, dir);
    const hits = this.raycaster.intersectObject(this.fence, false);
    const h = hits[0];
    if (!h || !h.uv) return null;
    const from = this.reachFrom?.();
    if ((from ? h.point.distanceTo(from) : h.distance) > REACH) return null;
    // something else in the way (a bench, a person-sized obstacle in the collider)?
    const col = this.collider();
    if (col) {
      this.ray.origin.copy(origin); this.ray.direction.copy(dir);
      // (the Fence's own collision body sits 0.1-0.27 m in front of the paint: skip it)
      const block = col.raycastFirst(this.ray, THREE.DoubleSide, 0, h.distance, notFence);
      if (block && block.distance < h.distance - 0.05) return null;
    }
    const x = h.uv.x * ATLAS_W, y = h.uv.y * ATLAS_H;
    const island = islandAt(this.layout, x, y);
    if (island < 0) return null;
    const normal = (h.face?.normal ?? new THREE.Vector3(0, 0, 1)).clone();
    normal.applyMatrix3(this.nm.getNormalMatrix(this.fence.matrixWorld)).normalize();
    return { point: h.point.clone(), normal, x, y, island, distance: h.distance };
  }

  update(dt: number): void {
    this.sync.tick();
    if (!this.equipped) { this.updateMist(dt, false); return; }
    const hit = (this.hit = this.aim());
    if (hit) {
      const r = this.radiusTexels / TEXELS_PER_M;
      this.cursor.visible = true;
      this.cursor.position.copy(hit.point).addScaledVector(hit.normal, 0.004);
      this.cursor.lookAt(this.tmp.copy(hit.point).add(hit.normal));
      this.cursor.scale.setScalar(r);
      (this.cursor.material as THREE.MeshBasicMaterial).color.setHex(this.spraying ? this.color : 0xffffff);
    } else this.cursor.visible = false;

    if (this.spraying && hit) {
      this.acc += dt;
      while (this.acc >= 1 / SAMPLE_HZ) {
        this.acc -= 1 / SAMPLE_HZ;
        this.sample(hit);
      }
      this.strokeAge += dt;
      if (this.stroke && this.strokeAge >= FLUSH_S) this.flush();
    } else if (this.stroke) this.flush();
    this.updateMist(dt, this.spraying);
  }

  /** add one sample at an atlas hit (also used by tests and scripted painting) */
  sample(hit: { x: number; y: number; island: number }): void {
    if (this.stroke && (this.stroke.i !== hit.island || this.stroke.p.length >= LIMITS.maxPoints * 2)) this.flush();
    const isl = this.layout.islands[hit.island];
    const x = Math.round(Math.min(isl.x + isl.w, Math.max(isl.x, hit.x)) * PT_SCALE);
    const y = Math.round(Math.min(isl.y + isl.h, Math.max(isl.y, hit.y)) * PT_SCALE);
    if (!this.stroke) {
      this.stroke = { t: 's', id: `${this.author}:${(++this.n).toString(36)}`, i: hit.island, c: this.color, r: this.radiusTexels, p: [], ts: Date.now() };
      this.strokeAge = 0;
    }
    // the can sputters (drops samples) rather than outrun the server's point budget
    const pending = this.stroke.p.length / 2 + 1;
    if (!this.limiter.canPoints(pending, performance.now())) return;
    this.stroke.p.push(x, y);
    this.sync.preview({ ...this.stroke, p: this.stroke.p.slice() });
  }

  /** send the stroke being drawn */
  flush(): void {
    const s = this.stroke;
    this.stroke = null;
    this.strokeAge = 0;
    if (!s || !s.p.length) { this.sync.preview(null); return; }
    if (!this.limiter.allow(s.p.length / 2, performance.now())) { this.sync.preview(null); return; }
    this.sync.preview(null);
    this.sync.paint(s);
  }

  private updateMist(dt: number, emit: boolean): void {
    const pos = (this.mist.geometry.getAttribute('position') as THREE.BufferAttribute);
    const P = pos.array as Float32Array;
    let alive = false;
    if (emit && this.hit) {
      // from just below and right of the eye, towards the hit
      const cam = this.camera;
      const from = cam.getWorldPosition(this.tmp);
      const right = this.tmp2.set(1, 0, 0).applyQuaternion(cam.getWorldQuaternion(this.q));
      from.addScaledVector(right, 0.18).y -= 0.25;
      const to = this.hit.point;
      for (let k = 0; k < 4; k++) {
        const i = this.mistNext++ % MIST;
        const s = 0.6 + Math.random() * 0.4;
        P[i * 3] = from.x; P[i * 3 + 1] = from.y; P[i * 3 + 2] = from.z;
        const spread = this.radiusTexels / TEXELS_PER_M;
        this.mistVel[i * 3] = (to.x - from.x) * 4 * s + (Math.random() - 0.5) * spread * 4;
        this.mistVel[i * 3 + 1] = (to.y - from.y) * 4 * s + (Math.random() - 0.5) * spread * 4;
        this.mistVel[i * 3 + 2] = (to.z - from.z) * 4 * s + (Math.random() - 0.5) * spread * 4;
        this.mistLife[i] = 0.25;
      }
      (this.mist.material as THREE.PointsMaterial).color.setHex(this.color);
    }
    for (let i = 0; i < MIST; i++) {
      if (this.mistLife[i] <= 0) { P[i * 3 + 1] = -1e5; continue; }
      alive = true;
      this.mistLife[i] -= dt;
      P[i * 3] += this.mistVel[i * 3] * dt; P[i * 3 + 1] += this.mistVel[i * 3 + 1] * dt; P[i * 3 + 2] += this.mistVel[i * 3 + 2] * dt;
    }
    this.mist.visible = alive;
    if (alive || emit) pos.needsUpdate = true;
  }

  dispose(): void {
    this.scene.remove(this.cursor, this.mist);
    this.cursor.geometry.dispose(); (this.cursor.material as THREE.Material).dispose();
    this.mist.geometry.dispose(); (this.mist.material as THREE.Material).dispose();
  }
}
