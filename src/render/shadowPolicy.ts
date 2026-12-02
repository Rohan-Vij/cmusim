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
 * Scans: on construction, on window 'cmusim:scene-changed', and whenever scene.children.length
 * changes (check() is a length compare, cheap enough for every frame). A scan also caches whether a
 * caster marked userData.dynamic (or under a dynamic parent) exists — the shadow cadence re-renders
 * the atlas every interval frame only then.
 */
export const SHADOW_PROXY_LAYER = 3;

type Cullable = THREE.Mesh & { boundingSphere?: THREE.Sphere | null; computeBoundingSphere?: () => void };

const _c = new THREE.Vector3();

export class ShadowPolicy {
  /** meshes whose intersectsFrustum is patched */
  patched = 0;
  /** a shadow-casting dynamic object exists */
  hasDynamic = false;
  /** shadow-casting meshes seen by the last scan */
  casters = 0;
  /** bumps on every scan (the pipeline forces an atlas update and re-warms depth programs) */
  version = 0;
  /** 'major': small casters (see header) don't cast; set by the pipeline from the preset */
  majorOnly = false;
  private dirty = true;
  private lastChildren = -1;
  private readonly done = new WeakSet<THREE.Object3D>();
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
    if (!this.dirty && this.scene.children.length === this.lastChildren) return false;
    this.scan();
    return true;
  }

  scan() {
    this.dirty = false;
    this.lastChildren = this.scene.children.length;
    this.version++;
    let dynamic = false, casters = 0;
    const walk = (o: THREE.Object3D, dyn: boolean) => {
      const d = dyn || o.userData.dynamic === true;
      const m = o as THREE.Mesh;
      if ((m.isMesh || (o as THREE.Line).isLine || (o as THREE.Points).isPoints) && o.castShadow) {
        casters++;
        if (d) dynamic = true;
      }
      const ud = o.userData;
      if ((ud.shadowCascade === 'near' || typeof ud.shadowMaxDist === 'number') && !this.done.has(o)) {
        this.patch(o as Cullable, !d && !o.name.startsWith('trees:'));
      }
      const ch = o.children;
      for (let i = 0; i < ch.length; i++) walk(ch[i], d);
    };
    walk(this.scene, false);
    this.hasDynamic = dynamic;
    this.casters = casters;
  }

  /** `minor`: dropped while majorOnly */
  private patch(o: Cullable, minor: boolean) {
    this.done.add(o);
    this.patched++;
    const orig = o.intersectsFrustum;
    const { f0, f1, camera } = this;
    const policy = this;
    o.intersectsFrustum = function (this: Cullable, f: THREE.Frustum) {
      if (f === f0 || f === f1) {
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
