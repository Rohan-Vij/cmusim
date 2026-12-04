/**
 * The spray can. P equips it; hold the left mouse button to spray at the fence under the crosshair (within
 * arm's reach plus the spray's throw, REACH). Samples the hit at SAMPLE_HZ into a stroke (points in atlas
 * texels, quarter-texel fixed point), shows the stroke being drawn at once (FenceSync.preview), and sends it
 * as one op every FLUSH_S or when it moves to another island (post / rail bay). Keeps under the server's
 * rate limits with its own copy of the limiter, so a normal painter is never rejected. A ring shows the
 * nozzle footprint on the fence.
 *
 * The camera picks the target (the crosshair ray, or `aimNdc`: a point on the screen, where a finger touches the
 * Fence on a touch screen); the spray you see does not start there. The can (src/fence/can.ts) is in the avatar's
 * right hand in third person and at the lower right of the view in first person (`holder`, set by src/app/play.ts),
 * and a coloured mist flies from its nozzle to the hit point. Other players spraying (`remote()`, fed from their
 * avatars' 'spray-<colour>' animation id) get a can in their hand and a mist from it too. One InstancedMesh draws
 * every can and one Points pool every mist: two draw calls while anyone sprays, none otherwise.
 */
import * as THREE from 'three';
import {
  ATLAS_H, ATLAS_W, LIMITS, PT_SCALE, SAMPLE_HZ, StrokeLimiter, TEXELS_PER_M, islandAt,
  type Layout, type StrokeOp,
} from './core';
import { SprayCans, type BoneSource } from './can';
import type { FenceSync } from './sync';
import { NOZZLES, PALETTE } from './ui';

export const REACH = 2.6;
const FLUSH_S = 0.2;
/** mist droplets shared by every painter on screen */
const MIST = 192;
/** a remote painter's mist reaches the Fence within this distance of the nozzle (m), else it fades in the air */
const REMOTE_THROW = 1.4;
/** third person: when the crosshair ray passes over the Fence, the can also tries the view tilted down this much (rad) */
const AIM_DROP = 0.35;
/** the Fence's own collision body (src/fence/index.ts adds it to the player's ColliderSet): never "in the way" */
const FENCE_BODY = 'fence';

interface ColliderLike {
  raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number, filter?: (id: string) => boolean): { distance: number } | null;
}
const notFence = (id: string) => id !== FENCE_BODY;

export interface SprayHit { point: THREE.Vector3; normal: THREE.Vector3; x: number; y: number; island: number; distance: number }

/** Who holds the local can: the avatar to put it in the hand of (third person), or first person (in the view). */
export interface CanHolder { avatar: BoneSource | null; first: boolean }

/** a remote avatar seen spraying this frame (src/app/play.ts, from its animation id) */
interface RemoteSpray { avatar: BoneSource & { object: THREE.Object3D }; color: number }

export class SprayTool {
  equipped = false;
  spraying = false;
  color = PALETTE[0].c;
  custom = 0x19b3c8;
  size = 1;
  onChange: (() => void) | null = null;
  /** last aim result (null: not on the fence / out of reach) */
  hit: SprayHit | null = null;
  /**
   * aim through this point of the screen (normalised device coordinates) instead of the crosshair: a finger on the
   * Fence (src/ui/touch). null = the crosshair.
   */
  aimNdc: THREE.Vector2 | null = null;
  /** who holds the can (src/app/play.ts: the local avatar, first or third person); null = in the view */
  holder: (() => CanHolder | null) | null = null;
  /** where the spray leaves the can this frame (world), and what placed it: the avatar's hand, the view, or none yet */
  readonly nozzle = new THREE.Vector3();
  nozzleFrom: 'hand' | 'view' | null = null;

  private stroke: StrokeOp | null = null;
  private strokeAge = 0;
  private acc = 0;
  private n = 0;
  private readonly limiter = new StrokeLimiter(performance.now());
  private readonly raycaster = new THREE.Raycaster();
  private readonly ray = new THREE.Ray();
  private readonly cursor: THREE.Mesh;
  readonly cans = new SprayCans();
  private readonly mist: THREE.Points;
  private readonly mistVel: Float32Array;
  private readonly mistLife: Float32Array;
  private mistNext = 0;
  private readonly remotes: RemoteSpray[] = [];
  private readonly tmp = new THREE.Vector3();
  private readonly tmp2 = new THREE.Vector3();
  private readonly axis2 = new THREE.Vector3();
  private readonly col = new THREE.Color();
  private readonly nm = new THREE.Matrix3();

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
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(MIST * 3), 3).setUsage(THREE.DynamicDrawUsage));
    // droplets of a few cm: still a few pixels from the third-person camera metres behind the can
    this.mist = new THREE.Points(g, new THREE.PointsMaterial({
      size: 0.026, vertexColors: true, transparent: true, opacity: 0.7, depthWrite: false, toneMapped: false,
    }));
    this.mist.name = 'fence-mist';
    this.mist.frustumCulled = false;
    this.mist.visible = false;
    this.mist.userData.dynamic = true;
    this.mist.userData.collider = false;
    this.mistVel = new Float32Array(MIST * 3);
    this.mistLife = new Float32Array(MIST);
    scene.add(this.cursor, this.mist, this.cans.mesh);
  }

  /** objects whose programs the loader should warm */
  get helpers(): THREE.Object3D[] { return [this.cursor, this.mist, this.cans.mesh]; }

  get radiusTexels(): number {
    return Math.min(LIMITS.maxR, Math.max(LIMITS.minR, Math.round(NOZZLES[this.size].m * TEXELS_PER_M)));
  }

  /** the nozzle footprint's radius on the Fence (m) */
  get radiusM(): number { return this.radiusTexels / TEXELS_PER_M; }

  /** What a ray through this screen point (NDC) would paint, without aiming there (touch: is the finger on the Fence?). */
  probe(ndc: THREE.Vector2): SprayHit | null {
    this.raycaster.setFromCamera(ndc, this.camera);
    return this.aimRay(this.aimO.copy(this.raycaster.ray.origin), this.aimD.copy(this.raycaster.ray.direction));
  }

  /** Another player is spraying this frame (their avatar plays 'spray'): a can in their hand and a mist from it. */
  remote(avatar: BoneSource & { object: THREE.Object3D }, color: number): void {
    if (this.remotes.length < 8) this.remotes.push({ avatar, color });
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
    if (this.aimNdc) return this.probe(this.aimNdc);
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
    this.cans.begin();
    this.nozzleFrom = null;
    if (!this.equipped) { this.hit = null; this.sprayRemotes(); this.cans.end(); this.updateMist(dt); return; }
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

    // the can: in the hand (third person) or the view (first person); the mist leaves its nozzle for the hit
    const h = this.holder?.() ?? null;
    if (h?.avatar && !h.first && this.cans.inHand(h.avatar, this.color, this.nozzle)) this.nozzleFrom = 'hand';
    else { this.cans.inView(this.camera, hit?.point ?? null, this.color, this.nozzle); this.nozzleFrom = 'view'; }
    if (this.spraying && hit) this.emit(this.nozzle, hit.point, this.color, this.radiusM);
    this.sprayRemotes();
    this.cans.end();
    this.updateMist(dt);
  }

  /** the remote painters reported since the last frame: their cans, and a mist to the Fence in front of the nozzle */
  private sprayRemotes(): void {
    const cam = this.camera.getWorldPosition(this.tmp);
    for (const r of this.remotes) {
      const o = r.avatar.object;
      if (!o.visible || !o.parent || o.position.distanceTo(cam) > 60) continue; // the far figure has no hands
      if (!this.cans.inHand(r.avatar, r.color, this.tmp2, this.axis2)) continue;
      // their aim isn't sent (their paint arrives as strokes): the spray points along the facing, tilted with the can
      const yaw = r.avatar.yaw ?? 0;
      const d = this.aimD.set(Math.sin(yaw), 0, Math.cos(yaw)).addScaledVector(this.axis2, 0.35).normalize();
      this.raycaster.set(this.tmp2, d);
      this.raycaster.far = REMOTE_THROW;
      const h = this.raycaster.intersectObject(this.fence, false)[0];
      this.raycaster.far = this.reachFrom ? REACH + 12 : REACH;
      this.emit(this.tmp2, h ? h.point : this.aimO.copy(this.tmp2).addScaledVector(d, 0.5), r.color, NOZZLES[1].m);
    }
    this.remotes.length = 0;
  }

  /** four droplets from `from` toward `to`, spreading to the nozzle footprint */
  private emit(from: THREE.Vector3, to: THREE.Vector3, color: number, spread: number): void {
    const P = (this.mist.geometry.getAttribute('position') as THREE.BufferAttribute).array as Float32Array;
    const C = (this.mist.geometry.getAttribute('color') as THREE.BufferAttribute).array as Float32Array;
    const c = this.col.setHex(color);
    for (let k = 0; k < 4; k++) {
      const i = this.mistNext++ % MIST;
      const s = 0.6 + Math.random() * 0.4;
      P[i * 3] = from.x; P[i * 3 + 1] = from.y; P[i * 3 + 2] = from.z;
      C[i * 3] = c.r; C[i * 3 + 1] = c.g; C[i * 3 + 2] = c.b;
      this.mistVel[i * 3] = (to.x - from.x) * 4 * s + (Math.random() - 0.5) * spread * 4;
      this.mistVel[i * 3 + 1] = (to.y - from.y) * 4 * s + (Math.random() - 0.5) * spread * 4;
      this.mistVel[i * 3 + 2] = (to.z - from.z) * 4 * s + (Math.random() - 0.5) * spread * 4;
      this.mistLife[i] = 0.25;
    }
    this.emitted = true;
  }
  private emitted = false;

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

  private updateMist(dt: number): void {
    const pos = (this.mist.geometry.getAttribute('position') as THREE.BufferAttribute);
    const P = pos.array as Float32Array;
    const emit = this.emitted;
    this.emitted = false;
    if (emit) (this.mist.geometry.getAttribute('color') as THREE.BufferAttribute).needsUpdate = true;
    let alive = false;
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
    this.scene.remove(this.cursor, this.mist, this.cans.mesh);
    this.cans.dispose();
    this.cursor.geometry.dispose(); (this.cursor.material as THREE.Material).dispose();
    this.mist.geometry.dispose(); (this.mist.material as THREE.Material).dispose();
  }
}
