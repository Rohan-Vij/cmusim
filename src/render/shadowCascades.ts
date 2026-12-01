import * as THREE from 'three';
import type { SunLight } from 'three/examples/jsm/lights/SunLight.js';

// Cascade tiles that survive across frames for the shadow cadence of src/render/pipeline.ts (low / medium).
// Its own chunk: the pipeline imports it dynamically at startup and runs today's whole-atlas cadence until it
// arrives (warmup() waits for it).

/** three r187 SunLightShadow internals the cascade fit writes (examples/jsm/lights/SunLightShadow.js) */
interface SunShadowInternals {
  _viewports: THREE.Vector4[];
  _cascadeSplits: number[];
  _cascadeData: THREE.Vector4[];
  _cameras: THREE.OrthographicCamera[];
  _matrices: THREE.Matrix4[];
  _frustums: THREE.Frustum[];
  _updateMatrix(camera: THREE.OrthographicCamera, matrix: THREE.Matrix4, frustum: THREE.Frustum, viewport: THREE.Vector4): void;
}
type ViewCamera = THREE.Camera & { near: number; far: number; isPerspectiveCamera?: boolean; reversedDepth?: boolean };

export const CASCADES = 2;
/** both cascades (ShadowCascades.mask) */
export const ALL_CASCADES = (1 << CASCADES) - 1;
/** must match _cascadeFade in three's SunLightShadow */
const CASCADE_FADE = 0.1;

const _orient = new THREE.Matrix4();
const _toLight = new THREE.Matrix4();
const _viewToLight = new THREE.Matrix4();
const _dir = new THREE.Vector3();
const _up = new THREE.Vector3();
const _ctr = new THREE.Vector3();
const _p = new THREE.Vector3();
const _near = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
const _far = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
const _corners = Array.from({ length: 8 }, () => new THREE.Vector3());

/** Light-space state a cascade tile was rendered with (what a stale tile still covers). */
interface TileState {
  valid: boolean;
  /** world to light space rotation of the fit */
  toLight: THREE.Matrix4;
  /** snapped centre (light x, y) and half-size of the ortho square */
  cx: number;
  cy: number;
  r: number;
  /** light-space z of the far plane (receivers must be in front of it) and of the highest view corner */
  floorZ: number;
  topZ: number;
}

/**
 * The SunLight's cascade fit, re-implemented from three r187 SunLightShadow.updateMatrices (same
 * splits, bounding-sphere fit, texel snapping and caster ceiling) with two additions that let the
 * pipeline keep a cascade tile across frames:
 *
 *   pad    the ortho square (and the far plane) grow by `pad` x the fitted radius, so the view can move
 *          that far before the tile stops covering it; texel snapping keeps a stale tile world-locked
 *          (a re-render draws the same texels), so staleness never swims.
 *   mask   only the cascades in `mask` are re-fitted; the others keep camera, matrix and frustum, i.e.
 *          stay consistent with the tile already in the atlas. beginPartial() scissors the atlas clear
 *          to the re-rendered tiles and hides every caster from the other tiles' passes (the shadow
 *          camera's layers are emptied for that face); endPartial() restores.
 *
 * covers(i, view) tells whether cascade i's tile, as last rendered, still contains every point the shader
 * samples it for: the view slice, inset by the PCF / normal-bias margin, in front of its far plane and
 * under its caster ceiling. With pad 0 and a full mask this is three's fit exactly; `bypass` (the
 * per-frame cadence of high / ultra) runs three's own updateMatrices instead and keeps no tiles.
 */
export class ShadowCascades {
  pad = 0;
  /** use three's own fit (every render redraws the whole atlas) */
  bypass = false;
  /** cascades the next atlas render re-fits and redraws (bit i = cascade i) */
  mask = ALL_CASCADES;
  /** tile renders per cascade since construction */
  readonly renders = [0, 0];
  private readonly sh: SunLight['shadow'] & SunShadowInternals;
  private readonly tiles: TileState[] = [];
  private partial = false;
  private layerMask = 0;
  /** (begin, end, fade start) view depths for covers(), so a check never writes the live uniforms */
  private readonly probe = [new THREE.Vector4(), new THREE.Vector4()];
  private readonly probeSplits = [0, 0, 0];

  constructor(sun: SunLight) {
    const sh = (this.sh = sun.shadow as SunLight['shadow'] & SunShadowInternals);
    for (let i = 0; i < CASCADES; i++) {
      this.tiles.push({ valid: false, toLight: new THREE.Matrix4(), cx: 0, cy: 0, r: 0, floorZ: 0, topZ: 0 });
    }
    const fit3 = sh.updateMatrices.bind(sh);
    sh.updateMatrices = (light: THREE.Light, viewCamera?: THREE.Camera) => {
      if (!viewCamera) return;
      if (!this.bypass) return this.fit(light, viewCamera as ViewCamera);
      fit3(light, viewCamera);
      this.invalidate();
      this.renders[0]++;
      this.renders[1]++;
    };
    // per-face hook: WebGLShadowMap calls getCamera(face) once per cascade, before culling into it
    const get = sh.getCamera.bind(sh);
    sh.getCamera = (i = 0) => {
      if (this.partial) sh.camera.layers.mask = (this.mask >> i) & 1 ? this.layerMask : 0;
      return get(i);
    };
  }

  /** Forget every tile (the next render redraws all). */
  invalidate() {
    for (const t of this.tiles) t.valid = false;
  }

  /** world-space texel size of cascade i's last render (Infinity before one) */
  texel(i: number) {
    const t = this.tiles[i];
    return t.valid ? (2 * t.r) / this.sh.mapSize.x : Infinity;
  }

  /**
   * Before the frame's renderer.render(): when only some cascades are re-rendered, scissor the atlas
   * (its clear and draws) to their tiles. A full render, or one that allocates the atlas, is untouched.
   */
  beginPartial() {
    const sh = this.sh;
    const map = sh.map;
    if (this.mask === ALL_CASCADES || this.mask === 0 || !map || !this.tiles.every((t) => t.valid)) {
      this.mask = ALL_CASCADES;
      return;
    }
    this.partial = true;
    this.layerMask = sh.camera.layers.mask;
    // tiles sit side by side (frame extents 2 x 1); with 2 cascades any non-empty mask is contiguous
    let lo = CASCADES, hi = -1;
    for (let i = 0; i < CASCADES; i++) if ((this.mask >> i) & 1) { lo = Math.min(lo, i); hi = Math.max(hi, i); }
    const w = map.width / CASCADES;
    map.scissor.set(lo * w, 0, (hi - lo + 1) * w, map.height);
    map.scissorTest = true;
  }

  /** After the frame's render: undo beginPartial() and reset the mask to a full update. */
  endPartial() {
    if (this.partial) {
      const map = this.sh.map;
      if (map) map.scissorTest = false;
      this.sh.camera.layers.mask = this.layerMask;
      this.partial = false;
    }
    this.mask = ALL_CASCADES;
  }

  /**
   * Does cascade i's tile, as last rendered, still cover the view? `margin` (m) stays clear inside its
   * square (normal bias + filter footprint). `viewCamera.matrixWorld` must be current.
   */
  covers(i: number, viewCamera: THREE.Camera, margin: number): boolean {
    const t = this.tiles[i];
    if (!t.valid) return false;
    const view = viewCamera as ViewCamera;
    const cameraFar = this.viewCorners(view);
    this.splits(view.near, cameraFar, this.probeSplits, this.probe);
    _viewToLight.multiplyMatrices(t.toLight, view.matrixWorld);
    let top = -Infinity;
    for (let j = 0; j < 4; j++) {
      top = Math.max(top, _p.copy(_near[j]).applyMatrix4(_viewToLight).z, _p.copy(_far[j]).applyMatrix4(_viewToLight).z);
    }
    // keep at least half the caster headroom above the view
    if (top > t.topZ + 0.5 * cameraFar) return false;
    this.sliceCorners(i, view.near, cameraFar, this.probe);
    const lim = t.r - margin;
    for (let j = 0; j < 8; j++) {
      const c = _corners[j].applyMatrix4(_viewToLight);
      if (Math.abs(c.x - t.cx) > lim || Math.abs(c.y - t.cy) > lim || c.z < t.floorZ + margin) return false;
    }
    return true;
  }

  /** view-space frustum corners up to the shadow distance into _near / _far; returns that distance */
  private viewCorners(view: ViewCamera): number {
    const cameraNear = view.near;
    const cameraFar = Math.max(cameraNear + 1e-6, Math.min(this.sh.camera.far, view.far));
    const zNear = view.reversedDepth ? 1 : (view.coordinateSystem === THREE.WebGPUCoordinateSystem ? 0 : -1);
    const inv = view.projectionMatrixInverse;
    for (let j = 0; j < 4; j++) {
      const x = j === 0 || j === 1 ? 1 : -1;
      const y = j === 0 || j === 3 ? 1 : -1;
      const n = _near[j].set(x, y, zNear).applyMatrix4(inv);
      if (view.isPerspectiveCamera) _far[j].copy(n).multiplyScalar(cameraFar / cameraNear);
      else _far[j].set(n.x, n.y, -cameraFar);
    }
    return cameraFar;
  }

  /** splits and per-cascade (begin, end, fade start) view depths, as SunLightShadow computes them */
  private splits(cameraNear: number, cameraFar: number, splits: number[], data: THREE.Vector4[]) {
    splits[0] = cameraNear;
    for (let i = 1; i < CASCADES; i++) {
      const amount = i / CASCADES;
      const uniform = cameraNear + (cameraFar - cameraNear) * amount;
      const log = cameraNear > 0 ? cameraNear * Math.pow(cameraFar / cameraNear, amount) : uniform;
      splits[i] = (uniform + log) * 0.5;
    }
    splits[CASCADES] = cameraFar;
    for (let i = 0; i < CASCADES; i++) {
      const cNear = i === 0 ? splits[0] : data[i - 1].z;
      const cFar = splits[i + 1];
      data[i].set(i === 0 ? -1e10 : cNear, cFar, cFar - CASCADE_FADE * (cFar - splits[i]), 0);
    }
  }

  /** view-space corners of cascade i's slice into _corners (after viewCorners and splits) */
  private sliceCorners(i: number, cameraNear: number, cameraFar: number, data: THREE.Vector4[]) {
    const d = data[i];
    const cNear = i === 0 ? cameraNear : d.x;
    const a0 = (cNear - cameraNear) / (cameraFar - cameraNear);
    const a1 = (d.y - cameraNear) / (cameraFar - cameraNear);
    for (let j = 0; j < 4; j++) {
      _corners[j * 2].lerpVectors(_near[j], _far[j], a0);
      _corners[j * 2 + 1].lerpVectors(_near[j], _far[j], a1);
    }
  }

  /** SunLightShadow.updateMatrices with padding and the cascade mask (see the class comment) */
  private fit(light: THREE.Light, view: ViewCamera) {
    const sh = this.sh;
    const insetX = Math.min(0.25, (Math.ceil(sh.radius) + 1) / sh.mapSize.x);
    const insetY = Math.min(0.25, (Math.ceil(sh.radius) + 1) / sh.mapSize.y);
    for (let i = 0; i < CASCADES; i++) sh._viewports[i].set(i + insetX, insetY, 1 - 2 * insetX, 1 - 2 * insetY);
    const resX = sh.mapSize.x * (1 - 2 * insetX);
    const resY = sh.mapSize.y * (1 - 2 * insetY);
    const res = Math.min(resX, resY);

    const camera = sh.camera;
    const cameraNear = view.near;
    const cameraFar = this.viewCorners(view);
    this.splits(cameraNear, cameraFar, sh._cascadeSplits, sh._cascadeData);

    _dir.setFromMatrixPosition(light.matrixWorld).negate().normalize();
    _up.set(0, 1, 0);
    if (Math.abs(_up.dot(_dir)) > 0.99) _up.set(0, 0, 1);
    _orient.lookAt(_ctr.set(0, 0, 0), _dir, _up);
    // world to light space: the transpose of the orientation (a pure rotation)
    _toLight.copy(_orient).transpose();
    _viewToLight.multiplyMatrices(_toLight, view.matrixWorld);

    let top = -Infinity;
    for (let j = 0; j < 4; j++) {
      top = Math.max(top, _p.copy(_near[j]).applyMatrix4(_viewToLight).z, _p.copy(_far[j]).applyMatrix4(_viewToLight).z);
    }
    // raise the ceiling one shadow range towards the light so casters outside the view still cast into it
    const ceiling = top + cameraFar;
    const shadowNear = camera.near;
    const full = this.mask === ALL_CASCADES || !this.tiles.every((t) => t.valid);

    for (let i = 0; i < CASCADES; i++) {
      if (!full && !((this.mask >> i) & 1)) continue; // stale tile: keep its camera, matrix and frustum
      this.sliceCorners(i, cameraNear, cameraFar, sh._cascadeData);
      _ctr.set(0, 0, 0);
      for (let j = 0; j < 8; j++) _ctr.add(_corners[j].applyMatrix4(_viewToLight));
      _ctr.multiplyScalar(1 / 8);
      let r2 = 0, minZ = Infinity;
      for (let j = 0; j < 8; j++) {
        r2 = Math.max(r2, _corners[j].distanceToSquared(_ctr));
        minZ = Math.min(minZ, _corners[j].z);
      }
      let radius = Math.sqrt(r2) * (1 + this.pad);
      if (res > 1) {
        // pad by half a texel so snapping cannot clip a frustum corner, then snap to the texel grid
        radius /= 1 - 1 / res;
        const tx = (2 * radius) / resX, ty = (2 * radius) / resY;
        _ctr.x = Math.round(_ctr.x / tx) * tx;
        _ctr.y = Math.round(_ctr.y / ty) * ty;
      }
      const depthPad = this.pad * radius;
      const t = this.tiles[i];
      t.valid = true;
      t.toLight.copy(_toLight);
      t.cx = _ctr.x;
      t.cy = _ctr.y;
      t.r = radius;
      t.floorZ = minZ - shadowNear - depthPad;
      t.topZ = top;

      // near plane at the caster ceiling
      _ctr.z = ceiling + shadowNear;
      _ctr.applyMatrix4(_orient);
      const cam = sh._cameras[i];
      cam.position.copy(_ctr);
      cam.quaternion.setFromRotationMatrix(_orient);
      cam.left = -radius;
      cam.right = radius;
      cam.top = radius;
      cam.bottom = -radius;
      cam.near = shadowNear;
      cam.far = ceiling - minZ + 2 * shadowNear + depthPad;
      cam.coordinateSystem = camera.coordinateSystem;
      (cam as unknown as { _reversedDepth: boolean })._reversedDepth = (camera as unknown as { reversedDepth: boolean }).reversedDepth;
      cam.updateProjectionMatrix();
      cam.updateMatrixWorld();
      sh._updateMatrix(cam, sh._matrices[i], sh._frustums[i], sh._viewports[i]);
      this.renders[i]++;
    }
  }
}
