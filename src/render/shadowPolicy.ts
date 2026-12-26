import * as THREE from 'three';
import type { SunLight } from 'three/examples/jsm/lights/SunLight.js';

/**
 * Per-object shadow policy for the cascaded sun light (contract C2).
 *
 *   userData.shadowCascade = 'near'   cast into cascade 0 only (small props, plants: their shadows
 *                                     vanish into the far cascade's coarse texels anyway)
 *   userData.shadowMaxDist = <m>      cast only while the object's world bounding sphere is within
 *                                     <m> of the camera; ≤ 0 = never cast (castShadow untouched)
 *   layer SHADOW_PROXY_LAYER (3)      seen only by the sun's shadow camera: cheap stand-in casters for
 *                                     detailed meshes (put the proxy on layer 3 only, the detailed mesh
 *                                     on layer 0 with castShadow = false)
 *
 * three r187's WebGLShadowMap culls each cascade with object.intersectsFrustum(shadow.getFrustum(i)),
 * so the policy patches intersectsFrustum on the meshes that opt in; frustumCulled stays true and the
 * main pass is untouched (its frustum is never one of the shadow frusta). The patched test allocates
 * nothing. sun.castShadow is never flipped (that would recompile every program).
 *
 * Caster set (QualitySettings.shadowCasters): 'major' drops the C2 small casters — every patched mesh
 * (shadowCascade 'near' or shadowMaxDist: plants, hedges, rails, chain-link, low walls, stairs, poles)
 * except tree meshes (`trees:*`) and dynamic ones (characters) — so only buildings, hero proxies,
 * bridges, trees, terrain and large site structures cast. Same patch, no castShadow flips, so nothing
 * recompiles and the depth programs warmed for 'all' cover it.
 *
 * Static and dynamic casters (ShadowCascades caches the static ones and redraws the dynamic ones every frame):
 *
 *   userData.dynamic = true         (C5, inherited by children) moves: drawn every frame. Costs a draw per cascade it is
 *                                   in and the blocks of the map its bounding sphere covers, so keep the bounds tight; an
 *                                   InstancedMesh with up to 512 instances is bounded per instance (its matrices x the
 *                                   geometry's bounding sphere)
 *   userData.shadowDynamic = true   the same for the shadow only (deforms in place, e.g. a waving flag)
 *   userData.shadowSpheres          {data: ArrayLike<number>, count}: world-space bounds x, y, z, r per instance, for a
 *                                   dynamic caster whose own vertex shader places its instances
 *
 * A static caster with an intersectsFrustum of its own picks its instances per cascade: it is asked once per tile build,
 * with one Frustum object per cascade (near first), may refill itself then, and must keep that set until asked again.
 *
 * Anything else is static: it is drawn into the cached tiles once. A change of visibility, castShadow, instance count or
 * instanceMatrix.version is noticed within WATCH frames and redraws the tile; a static caster whose matrixWorld moves
 * becomes dynamic. Changes nothing of that shows (geometry edited in place) need 'cmusim:scene-changed'.
 *
 * Scans: on construction and on window 'cmusim:scene-changed' the whole scene; when only scene.children.length
 * changed (a compare every frame), just the top-level objects that came or went.
 */
export const SHADOW_PROXY_LAYER = 3;
/** shadow tiles side by side in the atlas: one per cascade and the one being built (src/render/shadowCascades.ts) */
export const SHADOW_SLOTS = 3;

type Cullable = THREE.Mesh & { boundingSphere?: THREE.Sphere | null; computeBoundingSphere?: () => void };

const _c = new THREE.Vector3();
const _sphere = new THREE.Sphere();
/** the layers the sun's shadow camera sees */
const CAST_LAYERS = 1 | (1 << SHADOW_PROXY_LAYER);

/** A shadow caster and what the cached tiles need to know of it. */
export class Caster {
  readonly near: boolean;
  /** world bounding sphere, for the state it was computed in (0: not yet) */
  x = 0;
  y = 0;
  z = 0;
  r = 0;
  known = 0;
  private readonly at = new Float64Array(5).fill(NaN);
  /** refilled in place with instances from elsewhere: its last bounds say nothing */
  readonly loose: boolean;

  constructor(readonly o: THREE.Mesh, readonly minor: boolean, readonly own: boolean) {
    this.near = o.userData.shadowCascade === 'near';
    this.loose = (o as THREE.InstancedMesh).isInstancedMesh && (o as THREE.InstancedMesh).instanceMatrix.usage === THREE.DynamicDrawUsage;
  }

  /** bring x, y, z, r up to `state`; false when the caster has no usable bounds */
  bound(state: number): boolean {
    const o = this.o as Cullable;
    if (!o.frustumCulled || this.own) return false;
    if (this.known === state) return true;
    this.known = state;
    let s = o.boundingSphere;
    if (s === undefined) {
      if (o.geometry.boundingSphere === null) o.geometry.computeBoundingSphere();
      s = o.geometry.boundingSphere;
    } else if (s === null) {
      o.computeBoundingSphere!();
      s = o.boundingSphere;
    }
    _sphere.copy(s!).applyMatrix4(o.matrixWorld);
    this.x = _sphere.center.x;
    this.y = _sphere.center.y;
    this.z = _sphere.center.z;
    this.r = _sphere.radius;
    return true;
  }

  /** has it been moved since the last call? */
  moved(): boolean {
    const e = this.o.matrixWorld.elements, a = this.at;
    const same = a[0] === e[12] && a[1] === e[13] && a[2] === e[14] && a[3] === e[0] && a[4] === e[2];
    if (same) return false;
    const first = a[0] !== a[0];
    a[0] = e[12]; a[1] = e[13]; a[2] = e[14]; a[3] = e[0]; a[4] = e[2];
    return !first;
  }
}

/** depth material of every plain skinned caster: its own, so three's shared one keeps to a single program per pass */
let skinnedDepth: THREE.MeshDepthMaterial | null = null;

export class ShadowPolicy {
  /** meshes whose intersectsFrustum is patched */
  patched = 0;
  /** casters kept in the cached tiles / drawn every frame, as of the last scan */
  statics: Caster[] = [];
  dynamics: Caster[] = [];
  /** bumps on every scan (the pipeline forces an atlas update and re-warms depth programs) */
  version = 0;
  /** 'major': small casters (see header) don't cast; set by the pipeline from the preset */
  majorOnly = false;
  /** ShadowCascades is drawing a list it has already chosen: the patched tests only cull */
  building = false;
  private dirty = true;
  /** the top-level objects of the last scan, and those that came or went since; null: everything was scanned */
  private tops = new Set<THREE.Object3D>();
  changed: THREE.Object3D[] | null = null;
  /** called with every mesh a scan passes (the pipeline adopts stray materials) */
  visit: ((mesh: THREE.Mesh) => void) | null = null;
  private readonly done = new WeakSet<THREE.Object3D>();
  private readonly known = new WeakMap<THREE.Object3D, Caster>();
  private readonly promoted = new WeakSet<THREE.Object3D>();
  private readonly f0: THREE.Frustum;
  private readonly f1: THREE.Frustum;

  constructor(private readonly scene: THREE.Scene, private readonly camera: THREE.Camera, sun: SunLight) {
    const sh = sun.shadow;
    this.f0 = sh.getFrustum(0);
    this.f1 = sh.getFrustum(1);
    // layer 0 (everything) + the proxy layer; WebGLShadowMap uses shadow.camera.layers as soon as
    // any bit other than 0 is set
    sh.camera.layers.enable(0);
    sh.camera.layers.enable(SHADOW_PROXY_LAYER);
    addEventListener('cmusim:scene-changed', this.onChanged);
    this.scan();
  }

  private readonly onChanged = () => { this.dirty = true; };

  dispose() {
    removeEventListener('cmusim:scene-changed', this.onChanged);
  }

  /** Drop a pending rescan: the pipeline found the scene changes inert (hero LOD0 streaming). */
  markClean() {
    this.dirty = false;
  }

  /** Per frame: rescan if the scene changed. Returns true when it did. */
  check(): boolean {
    const ch = this.scene.children;
    if (!this.dirty && ch.length === this.tops.size) return false;
    if (this.dirty) { this.scan(); return true; }
    const now = new Set(ch), came = ch.filter((o) => !this.tops.has(o)), went = [...this.tops].filter((o) => !now.has(o));
    this.tops = now;
    this.changed = [...came, ...went];
    const before = this.statics.length;
    if (went.length) {
      const here = (c: Caster) => { let o: THREE.Object3D | null = c.o; while (o && o !== this.scene) o = o.parent; return !!o; };
      this.statics = this.statics.filter(here);
      this.dynamics = this.dynamics.filter(here);
    }
    const left = this.statics.length;
    for (const o of came) this.walk(o, false);
    // (what only moves is not in the cached tiles: they stay)
    if (left !== before || this.statics.length !== left) this.version++;
    return true;
  }

  scan() {
    this.dirty = false;
    this.tops = new Set(this.scene.children);
    this.changed = null;
    this.version++;
    this.statics = [];
    this.dynamics = [];
    this.walk(this.scene, false);
  }

  private walk(o: THREE.Object3D, dyn: boolean) {
    const ud = o.userData;
    const d = dyn || ud.dynamic === true;
    const m = o as THREE.Mesh;
    if (m.isMesh) this.visit?.(m);
    const opts = ud.shadowCascade === 'near' || typeof ud.shadowMaxDist === 'number';
    const minor = opts && !d && !o.name.startsWith('trees:');
    // meshes that may cast later (tree and crowd levels flip castShadow) are kept too: state() tells
    if (m.isMesh && (o.castShadow || opts || ud.cast0)) {
      let c = this.known.get(o);
      if (!c || c.near !== (ud.shadowCascade === 'near') || c.minor !== minor) this.known.set(o, (c = new Caster(m, minor, c ? c.own : !d && Object.prototype.hasOwnProperty.call(o, 'intersectsFrustum'))));
      (d || ud.shadowDynamic === true || this.promoted.has(o) ? this.dynamics : this.statics).push(c);
      const mat = m.material as THREE.Material;
      if ((m as THREE.SkinnedMesh).isSkinnedMesh && !m.customDepthMaterial && !Array.isArray(mat) && !(mat.alphaTest > 0)) {
        m.customDepthMaterial = skinnedDepth ??= new THREE.MeshDepthMaterial({ name: 'cm-skinned-depth' });
      }
      if (m.customDepthMaterial) m.customDepthMaterial.colorWrite = false;
    }
    if (opts && !this.done.has(o)) this.patch(o as Cullable, minor);
    const ch = o.children;
    for (let i = 0; i < ch.length; i++) this.walk(ch[i], d);
  }

  get hasDynamic() { return this.dynamics.length > 0; }

  /** A static caster turned out to move: draw it every frame from now on. */
  promote(c: Caster) {
    this.promoted.add(c.o);
    this.statics = this.statics.filter((s) => s !== c);
    this.dynamics.push(c);
    this.version++;
  }

  /** 0 while the caster draws nothing, else a number that changes with its instances */
  state(c: Caster): number {
    const o = c.o;
    if (!o.castShadow || !(o.layers.mask & CAST_LAYERS)) return 0;
    for (let p: THREE.Object3D | null = o; p; p = p.parent) if (!p.visible) return 0;
    const im = o as THREE.InstancedMesh;
    if (!im.isInstancedMesh || c.own) return 1;
    return im.count ? 1 + im.count + im.instanceMatrix.version * 65536 : 0;
  }

  /** Does the caster draw into `cascade` for a camera at x, y, z (distance limits eased by `slack` m)? */
  casts(c: Caster, state: number, cascade: number, x: number, y: number, z: number, slack: number): boolean {
    if ((c.near && cascade > 0) || (c.minor && this.majorOnly)) return false;
    const md = c.o.userData.shadowMaxDist;
    if (typeof md !== 'number') return true;
    if (md <= 0) return false;
    if (!c.bound(state)) return true;
    const dx = c.x - x, dy = c.y - y, dz = c.z - z, lim = md + c.r + slack;
    return dx * dx + dy * dy + dz * dz <= lim * lim;
  }

  /** `minor`: dropped while majorOnly */
  private patch(o: Cullable, minor: boolean) {
    this.done.add(o);
    this.patched++;
    const orig = o.intersectsFrustum;
    const { f0, f1, camera } = this;
    const policy = this;
    o.intersectsFrustum = function (this: Cullable, f: THREE.Frustum) {
      if (!policy.building && (f === f0 || f === f1)) {
        if (minor && policy.majorOnly) return false;
        const ud = this.userData;
        if (f === f1 && ud.shadowCascade === 'near') return false;
        const md = ud.shadowMaxDist;
        if (typeof md === 'number') {
          if (md <= 0) return false;
          let s: THREE.Sphere | null | undefined;
          if (this.boundingSphere !== undefined) {
            if (this.boundingSphere === null) this.computeBoundingSphere!();
            s = this.boundingSphere;
          } else {
            const g = this.geometry;
            if (g.boundingSphere === null) g.computeBoundingSphere();
            s = g.boundingSphere;
          }
          if (s) {
            const mw = this.matrixWorld;
            _c.copy(s.center).applyMatrix4(mw);
            const r = s.radius * mw.getMaxScaleOnAxis();
            const e = camera.matrixWorld.elements;
            const dx = _c.x - e[12], dy = _c.y - e[13], dz = _c.z - e[14];
            const lim = md + r;
            if (dx * dx + dy * dy + dz * dz > lim * lim) return false;
          }
        }
      }
      return orig.call(this, f);
    };
  }
}
