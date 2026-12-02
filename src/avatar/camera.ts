import * as THREE from 'three';

/**
 * Third-person camera rig: over the right shoulder, orbiting with the mouse look the player controller already
 * applies to the camera (PointerLockControls writes camera.quaternion; this rig only moves camera.position), scroll
 * to zoom (MIN_DIST..MAX_DIST), smooth follow, and camera collision against the ColliderSet so the camera never
 * ends up inside a wall: a centre ray plus four rays at the near-plane corners from the shoulder pivot back toward
 * the wanted spot; the camera snaps in at once when blocked and eases back out when clear. Also kept above the
 * terrain.
 *
 * First person ('first') leaves the camera where the controller put it (at the eye): today's behaviour.
 *
 *   const rig = new ThirdPersonCamera({ camera, collider: () => player.collider, groundY: (x, z) => terrain.heightAt(x, -z) });
 *   per frame, AFTER the controller set the eye position:  rig.update(dt, feet)
 *
 * Allocation-free per frame.
 */
export type ViewMode = 'first' | 'third';

/** what the rig needs of a ColliderSet */
export interface RayCollider {
  raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number): { distance: number } | null;
}

export interface CameraRigOptions {
  camera: THREE.Camera;
  /** the collider, or a getter (player.collider is assigned after the player is built) */
  collider?: RayCollider | null | (() => RayCollider | null | undefined);
  /** ground height (three Y) at three (x, z), e.g. (x, z) => terrain.heightAt(x, -z) */
  groundY?: (x: number, z: number) => number;
  /** element whose wheel events zoom (default window) */
  dom?: HTMLElement | Window;
  mode?: ViewMode;
  distance?: number;
}

export const MIN_DIST = 1.5;
export const MAX_DIST = 8;
/** pivot above the feet (m): just under the eyes, so the view clears the head */
const PIVOT_H = 1.58;
/** shoulder offset (m to the right of the pivot) at the nearest zoom; shrinks a little as the camera backs off */
const SHOULDER = 0.55;
const LIFT = 0.12;
/** clearance kept between the camera and what it hits (m) */
const PAD = 0.22;
const CLEARANCE_GROUND = 0.3;

export class ThirdPersonCamera {
  mode: ViewMode;
  /** zoom target set by the wheel (m) */
  distance: number;
  /** current camera distance from the shoulder pivot after collision and easing */
  current: number;
  /** true when collision pulled the camera in close to the head (callers may hide the head) */
  tooClose = false;
  enabled = true;
  private readonly camera: THREE.Camera;
  private readonly colliderOpt: CameraRigOptions['collider'];
  private readonly groundY?: (x: number, z: number) => number;
  private readonly pivot = new THREE.Vector3();
  private hasPivot = false;
  private readonly ray = new THREE.Ray();
  private readonly fwd = new THREE.Vector3();
  private readonly right = new THREE.Vector3();
  private readonly up = new THREE.Vector3();
  private readonly anchor = new THREE.Vector3();
  private readonly tmp = new THREE.Vector3();
  private readonly target = new THREE.Vector3();
  private readonly dom: HTMLElement | Window;
  private readonly listeners: (() => void)[] = [];

  constructor(opts: CameraRigOptions) {
    this.camera = opts.camera;
    this.colliderOpt = opts.collider;
    this.groundY = opts.groundY;
    this.mode = opts.mode ?? 'third';
    this.distance = THREE.MathUtils.clamp(opts.distance ?? 3.2, MIN_DIST, MAX_DIST);
    this.current = this.distance;
    this.dom = opts.dom ?? window;
    const onWheel = (e: Event) => {
      if (this.mode !== 'third' || !this.enabled) return;
      // the full map (#mm-full) and the loader overlay use the wheel themselves
      if ((e.target as Element | null)?.closest?.('#mm-full, #overlay')) return;
      const we = e as WheelEvent;
      const dy = we.deltaMode === 1 ? we.deltaY * 16 : we.deltaY;
      this.zoom(Math.exp(dy * 0.0012));
    };
    this.dom.addEventListener('wheel', onWheel, { passive: true });
    this.listeners.push(() => this.dom.removeEventListener('wheel', onWheel));
  }

  /** multiply the zoom distance (clamped to MIN_DIST..MAX_DIST) */
  zoom(factor: number) {
    this.distance = THREE.MathUtils.clamp(this.distance * factor, MIN_DIST, MAX_DIST);
  }

  setMode(mode: ViewMode) {
    if (mode === this.mode) return;
    this.mode = mode;
    this.hasPivot = false;
  }

  toggle(): ViewMode {
    this.setMode(this.mode === 'first' ? 'third' : 'first');
    return this.mode;
  }

  /** forget the smoothing (after a teleport) */
  snap() { this.hasPivot = false; }

  private collider(): RayCollider | null {
    const c = this.colliderOpt;
    return (typeof c === 'function' ? c() : c) ?? null;
  }

  /**
   * Place the camera for this frame. `feet` is the player's feet (three world). Call after the controller moved
   * the camera to the eye (its orientation is the look direction).
   */
  update(dt: number, feet: THREE.Vector3) {
    if (!this.enabled || this.mode !== 'third') { this.tooClose = false; return; }
    const cam = this.camera;
    // smooth follow of the pivot (vertical slower: steps and stairs don't jolt the view); snap on teleports
    const px = feet.x, py = feet.y + PIVOT_H, pz = feet.z;
    const pv = this.pivot;
    if (!this.hasPivot || Math.abs(pv.x - px) + Math.abs(pv.y - py) + Math.abs(pv.z - pz) > 4) {
      pv.set(px, py, pz);
      this.hasPivot = true;
      this.current = this.distance;
    } else {
      const kh = 1 - Math.exp(-dt * 30), kv = 1 - Math.exp(-dt * 14);
      pv.x += (px - pv.x) * kh;
      pv.z += (pz - pv.z) * kh;
      pv.y += (py - pv.y) * kv;
    }

    const q = cam.quaternion;
    const f = this.fwd.set(0, 0, -1).applyQuaternion(q);
    const r = this.right.set(1, 0, 0).applyQuaternion(q);
    const u = this.up.set(0, 1, 0).applyQuaternion(q);
    const col = this.collider();

    // shoulder anchor, itself pulled in if a wall is right beside the player
    const zoomT = (this.distance - MIN_DIST) / (MAX_DIST - MIN_DIST);
    let side = SHOULDER * (1 - 0.35 * zoomT);
    if (col) {
      const hit = this.cast(col, pv, r, side + PAD);
      if (hit !== null) side = Math.max(0, hit - PAD);
    }
    const a = this.anchor.copy(pv).addScaledVector(r, side);
    a.y += LIFT;

    // back from the anchor along -forward: centre ray + 4 near-plane corner rays
    let allowed = this.distance;
    if (col) {
      const back = this.tmp.copy(f).negate();
      const d0 = this.cast(col, a, back, this.distance + PAD);
      if (d0 !== null) allowed = Math.min(allowed, d0 - PAD);
      const persp = cam as THREE.PerspectiveCamera;
      const hh = persp.isPerspectiveCamera ? Math.tan(THREE.MathUtils.degToRad(persp.fov / 2)) * persp.near * 1.6 + 0.04 : 0.1;
      const hw = hh * (persp.isPerspectiveCamera ? persp.aspect : 1);
      for (let i = 0; i < 4; i++) {
        const sx = i & 1 ? hw : -hw, sy = i & 2 ? hh : -hh;
        const o = this.target.copy(a).addScaledVector(r, sx).addScaledVector(u, sy);
        const d = this.cast(col, o, back, this.distance + PAD);
        if (d !== null) allowed = Math.min(allowed, d - PAD * 0.5);
      }
    }
    allowed = Math.max(0.15, allowed);
    if (allowed < this.current) this.current = allowed; // blocked: snap in, never show the inside of a wall
    else this.current += (allowed - this.current) * (1 - Math.exp(-dt * 5));
    this.tooClose = this.current < 0.75;

    const c = this.target.copy(a).addScaledVector(f, -this.current);
    if (this.groundY) {
      const g = this.groundY(c.x, c.z) + CLEARANCE_GROUND;
      if (c.y < g) c.y = g;
    }
    cam.position.copy(c);
    cam.updateMatrixWorld();
  }

  /** distance to the first collider hit from `o` along unit `d` within `max`, or null */
  private cast(col: RayCollider, o: THREE.Vector3, d: THREE.Vector3, max: number): number | null {
    this.ray.origin.copy(o);
    this.ray.direction.copy(d);
    const hit = col.raycastFirst(this.ray, THREE.DoubleSide, 0, max);
    return hit && hit.distance <= max ? hit.distance : null;
  }

  dispose() {
    for (const off of this.listeners) off();
    this.listeners.length = 0;
  }
}
