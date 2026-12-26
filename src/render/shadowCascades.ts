import * as THREE from 'three';
import type { SunLight } from 'three/examples/jsm/lights/SunLight.js';
import { SHADOW_SLOTS as SLOTS, type Caster, type ShadowPolicy } from './shadowPolicy';

// The cached sun shadow of low / medium / high / ultra (src/render/pipeline.ts). Its own chunk: the pipeline imports it at
// startup and runs three's own whole-atlas render until it arrives (warmup() waits for it).

/** what this module writes in three r187's SunLightShadow (examples/jsm/lights/SunLightShadow.js) */
interface SunShadowInternals {
  _viewports: THREE.Vector4[];
  _cascadeData: THREE.Vector4[];
  _matrices: THREE.Matrix4[];
  _cameras: THREE.OrthographicCamera[];
  _frustums: THREE.Frustum[];
  _frameExtents: THREE.Vector2;
}
type SunShadow = SunLight['shadow'] & SunShadowInternals;
type ShadowMapRender = (lights: unknown[], scene: unknown, camera: THREE.Camera) => void;
type ShadowMap = THREE.WebGLRenderer['shadowMap'] & { render: ShadowMapRender };

export const CASCADES = 2;
/** a tile is split in GRID x GRID blocks to track what the moving casters drew over */
const GRID = 32;
const MAX_RECTS = GRID * GRID;
/** share of a tile's radius that is slack: how far the camera moves before the tile stops covering the full reach */
const SLACK = 0.11;
/** casters are drawn from this far towards the sun of the covered ball (m) */
const CEILING = 600;
/** depth bias along the light: this much (m) plus a share of the tile's texel */
const BIAS = 0.125;
const BIAS_TEXEL = 0.24;
/**
 * The receiver's samples lie on a disc several texels wide. On a tile with coarse texels (the far one, and both from the
 * air) level ground and flat roofs rise past the plain bias within that disc and shade themselves in a pattern of dots.
 * From these texel sizes on (m) the bias grows to what a level surface needs across the disc, at the sun's height.
 */
const BIAS_DISC = [0.15, 0.3];
/** the outermost sample of the disc, in shadow radii (src/render/shadowReceiver.ts) */
const DISC = 0.95;
/** a low sun would ask for ever more: at most the bias of this cotangent */
const DISC_COT = 1.5;
/**
 * Reach of the two cascades by height over the ground, as factors of the preset's. From up there nothing is left within
 * the near cascade's street-level reach, so it takes the ground below and the far one the rest of the campus. The height
 * steps are in near reaches: up at CLIMB[k], down again at DESCEND[k].
 */
const LEVELS = [[1, 1], [3.2, 1.8], [5.4, 2.5]];
const CLIMB = [1.3, 3.2];
const DESCEND = [1.1, 2.8];
/** share of a cascade's reach that fades into the next one (or out) */
const FADE = [0.12, 0.1];
/** sun turn (rad) that makes a tile want a redraw, and the one that is redrawn at once (a time jump) */
const SUN_STEP = 0.04 * THREE.MathUtils.DEG2RAD;
const SUN_JUMP = 1 * THREE.MathUtils.DEG2RAD;
/** a tile build is spread over at most / at least this many frames */
const BUILD_MAX = 14;
const BUILD_MIN = 2;
/** frames between redraws whose only reason is a changed static caster (a tree LOD switch) */
const DIRTY_WAIT = [20, 45];
/** the static casters are checked for changes in this many frames */
const WATCH = 24;

const _o = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _up = new THREE.Vector3();
const _p = new THREE.Vector3();
const _s = new THREE.Sphere();
const _m = new THREE.Matrix4();

/** One light-space square of a cascade: its camera, what it covers, and the maps holding it. */
interface Tile {
  valid: boolean;
  /** index into the static maps and the atlas columns */
  slot: number;
  cam: THREE.OrthographicCamera;
  /** cam's frustum: three's shadow pass tests every caster against one again */
  frustum: THREE.Frustum;
  /** world to atlas uv + depth */
  matrix: THREE.Matrix4;
  /** world to light rotation, light-space centre, half-size and lowest covered z */
  rot: THREE.Matrix4;
  cx: number;
  cy: number;
  half: number;
  floor: number;
  /** the distance round the camera it was drawn for, and the LEVELS row that gave it */
  reach: number;
  level: number;
  sun: THREE.Vector3;
  /** a static caster in reach changed after this tile was drawn */
  dirty: boolean;
  frame: number;
}

interface Job {
  tile: Tile;
  cascade: number;
  list: THREE.Object3D[];
  /** next caster; past the end: strips of the finished map copied to the atlas */
  next: number;
  strips: number;
}

const copyVertex = /* glsl */ `
attribute vec4 aRect;
uniform float uSize;
void main() {
  gl_Position = vec4( ( aRect.xy + position.xy * aRect.zw ) / uSize * 2.0 - 1.0, 0.0, 1.0 );
}`;
const copyFragment = /* glsl */ `
uniform highp sampler2D uDepth;
uniform float uLeft;
void main() {
  gl_FragColor = vec4( 1.0 );
  gl_FragDepth = texelFetch( uDepth, ivec2( gl_FragCoord.xy ) - ivec2( int( uLeft ), 0 ), 0 ).x;
}`;

/** Instanced rectangles that copy depth from a static map into the bound atlas column. */
class DepthCopy {
  readonly mesh: THREE.Mesh;
  private readonly rects = new THREE.InstancedBufferAttribute(new Float32Array(MAX_RECTS * 4), 4).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
  private readonly geo = new THREE.InstancedBufferGeometry();
  private readonly mat: THREE.ShaderMaterial;
  count = 0;

  constructor(program: { vertexShader: string; fragmentShader: string }) {
    this.geo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0], 3));
    this.geo.setAttribute('aRect', this.rects);
    this.geo.setIndex([0, 1, 2, 0, 2, 3]);
    this.geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Infinity);
    this.mat = new THREE.ShaderMaterial({
      name: 'cm-shadow-copy', ...program, uniforms: { uDepth: { value: null }, uSize: { value: 1 }, uLeft: { value: 0 } },
      side: THREE.DoubleSide, depthFunc: THREE.AlwaysDepth, colorWrite: false,
    });
    // drawn by three's shadow pass like any caster, with its own material as the depth material
    this.mesh = new THREE.Mesh(this.geo, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
    this.mesh.customDepthMaterial = this.mat;
    this.mesh.castShadow = true;
    this.mesh.frustumCulled = false;
    this.mesh.matrixAutoUpdate = false;
  }

  add(x: number, y: number, w: number, h: number) {
    if (this.count < MAX_RECTS) this.rects.setXYZW(this.count++, x, y, w, h);
  }

  ready(source: THREE.WebGLRenderTarget, size: number, slot: number) {
    const u = this.mat.uniforms;
    u.uDepth.value = source.depthTexture;
    u.uSize.value = size;
    u.uLeft.value = slot * size;
    this.mat.uniformsNeedUpdate = true;
    this.geo.instanceCount = this.count;
    this.rects.clearUpdateRanges();
    this.rects.addUpdateRange(0, this.count * 4);
    this.rects.needsUpdate = true;
    this.count = 0;
  }

  /** the mesh with no rectangles in it; ready() fills it again */
  empty(): THREE.Object3D {
    this.geo.instanceCount = 0;
    return this.mesh;
  }

  dispose() {
    this.geo.dispose();
    this.mat.dispose();
  }
}

/** settings of the cached shadow (from QualitySettings) */
export interface ShadowReach {
  /** map size per cascade (px) */
  size: number;
  /** distance from the camera (m) the near and the far cascade reach */
  near: number;
  far: number;
}

/**
 * Cached sun shadow. Two light-space squares ("tiles") centred near the camera, near (sharp) and far, hold every
 * static caster and are kept until the camera has used up their slack, the sun has turned by SUN_STEP or a static
 * caster changed. A new tile is drawn into a spare map a few casters per frame while the old one stays in use, then
 * swapped in; so standing still costs nothing, and flying costs a slice of a tile per frame, never a whole one.
 *
 *   static maps   SLOTS depth maps: near, far and the one being built
 *   atlas         the map the materials sample, SLOTS columns: a copy of the static maps with the moving casters
 *                 drawn over it. Each frame the blocks they touched last frame are copied back from the static
 *                 map and the casters drawn at their new place, so they cost a few small rectangles, not a copy.
 *
 * Tiles cover every view direction (turning redraws nothing) and are snapped to a world-locked texel grid (a redraw
 * paints the same texels, nothing swims). The receiver picks the cascade by distance from the camera
 * (src/render/shadowReceiver.ts, sunShadowCascade.w = 1); when the camera outruns a build the reach shrinks to what the
 * tile still covers, so a stale tile is never sampled outside its square.
 *
 * High over the ground both reaches grow (LEVELS): the near tile takes the ground below, the far one most of the campus.
 *
 * It replaces renderer.shadowMap.render while active and drives three's original with small stand-in scenes, so depth
 * materials, instancing and skinning work as three does them. `bypass` (cinema) hands everything back to three.
 */
export class ShadowCascades {
  bypass = true;
  /** redraw both tiles completely in the next frame */
  sync = true;
  /** clear the atlas in the next frame (no key light, or shadows switched off) */
  clear = false;
  /** the next pass is three's own (depth program warm-up) */
  native = false;
  /** draw nothing, keep what is there (pipeline.toggle('shadowUpdate')) */
  frozen = false;
  /** tile redraws per cascade since construction */
  readonly renders = [0, 0];
  /** frames that drew anything into a shadow map */
  updates = 0;
  private readonly sh: SunShadow;
  private readonly map: ShadowMap;
  private readonly three: ShadowMapRender;
  private reach: ShadowReach = { size: 0, near: 0, far: 0 };
  private statics: THREE.WebGLRenderTarget[] = [];
  private atlas: THREE.WebGLRenderTarget | null = null;
  private tiles: Tile[] = [];
  private spare = this.newTile(2);
  private job: Job | null = null;
  private readonly list: THREE.Object3D[] = [];
  private frame = 0;
  private policyVersion = -1;
  private watched = 0;
  /** state of static caster k when each cascade was last built (ShadowPolicy.state) */
  private seen: Float64Array[] = [];
  private readonly lastCam = new THREE.Vector3(Infinity, 0, 0);
  private readonly vel = new THREE.Vector3();
  private readonly lastSun = new THREE.Vector3();
  private sunRate = 0;
  /** blocks the moving casters touched: [cascade] now and in the frame before */
  private marks = [new Uint8Array(GRID * GRID), new Uint8Array(GRID * GRID)];
  private marked = [new Uint8Array(GRID * GRID), new Uint8Array(GRID * GRID)];
  private anyMarked = [false, false];
  private readonly dyn: THREE.Object3D[] = [];
  /** LEVELS row for the current height, and the typical ground height it is measured from */
  private level = 0;
  private ground = 0;
  /** reach shown per cascade: shrinks at once, grows over about a second */
  private readonly shown = [0, 0];
  private readonly copies: DepthCopy[];
  private readonly noClear = () => {};
  // stand-ins for three's shadow pass
  private readonly pass: { visible: true; layers: { test(): boolean }; children: THREE.Object3D[] } = { visible: true, layers: { test: () => false }, children: [] };
  private readonly layers = new THREE.Layers();
  private readonly view = new THREE.Vector4(0, 0, 1, 1);
  private readonly one = new THREE.Vector2(1, 1);
  private readonly wide = new THREE.Vector2(SLOTS, 1);
  private readonly light;

  constructor(private readonly renderer: THREE.WebGLRenderer, private readonly scene: THREE.Scene, private readonly sun: SunLight,
    private readonly policy: ShadowPolicy) {
    this.sh = sun.shadow as SunShadow;
    this.map = renderer.shadowMap as ShadowMap;
    this.three = this.map.render.bind(this.map);
    this.map.render = (lights, s, camera) => this.render(lights, s, camera);
    this.layers.enableAll();
    const program = { vertexShader: copyVertex, fragmentShader: copyFragment };
    this.copies = [new DepthCopy(program), new DepthCopy(program), new DepthCopy(program)];
    this.tiles = [this.newTile(0), this.newTile(1)];
    const shadow = {
      mapSize: new THREE.Vector2(1, 1), map: null as THREE.WebGLRenderTarget | null, camera: { layers: this.layers, _reversedDepth: false }, extents: this.one,
      cam: this.spare.cam, needsUpdate: false, autoUpdate: true, frustum: this.spare.frustum,
      getFrameExtents: () => shadow.extents, getViewportCount: () => 1, getViewport: () => this.view,
      getCamera: () => shadow.cam, getFrustum: () => shadow.frustum, updateMatrices: () => {},
    };
    this.light = { isPointLight: false, shadow };
  }

  /** The meshes that copy between the maps, set to draw nothing: a shadow pass over them readies their program. */
  warmMeshes(): THREE.Object3D[] {
    return this.copies.map((c) => c.empty());
  }

  private newTile(slot: number): Tile {
    const cam = new THREE.OrthographicCamera();
    cam.matrixAutoUpdate = false;
    return {
      valid: false, slot, cam, frustum: new THREE.Frustum(), matrix: new THREE.Matrix4(), rot: new THREE.Matrix4(), cx: 0, cy: 0, half: 1, floor: 0, reach: 0, level: 0,
      sun: new THREE.Vector3(), dirty: false, frame: -Infinity,
    };
  }

  /** Apply a preset. bypass: three's own per-frame atlas (cinema). */
  configure(reach: ShadowReach, bypass: boolean) {
    const r = this.reach;
    if (bypass !== this.bypass || (!bypass && reach.size !== r.size)) {
      this.free();
      this.sh.map?.dispose();
      (this.sh as unknown as { map: THREE.WebGLRenderTarget | null }).map = null;
      this.sh._frameExtents.set(bypass ? CASCADES : SLOTS, 1);
    }
    this.bypass = bypass;
    this.reach = { ...reach };
    this.invalidate();
  }

  /** Forget every tile: the next frame redraws both at once. */
  invalidate() {
    for (const t of this.tiles) t.valid = false;
    this.job = null;
    this.sync = true;
  }

  /** The scene changed: redraw both tiles, spread over the next frames. */
  touch() {
    for (const t of this.tiles) { t.dirty = true; t.frame = -Infinity; }
  }

  private free() {
    for (const t of this.statics) t.dispose();
    this.statics = [];
    this.atlas = null; // === sun.shadow.map, disposed by the caller
  }

  private allocate() {
    const n = this.reach.size;
    const target = (w: number, compare: boolean) => {
      const depthTexture = new THREE.DepthTexture(w, n, THREE.UnsignedIntType);
      depthTexture.minFilter = depthTexture.magFilter = compare ? THREE.LinearFilter : THREE.NearestFilter;
      if (compare) depthTexture.compareFunction = THREE.LessEqualCompare;
      // the colour attachment is never written: one byte per texel is the least a framebuffer takes
      return new THREE.WebGLRenderTarget(w, n, { format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthTexture });
    };
    for (let i = 0; i < SLOTS; i++) this.statics.push(target(n, false));
    this.atlas = target(n * SLOTS, true);
    this.atlas.texture.name = 'cm.shadow.atlas';
    this.sh.map?.dispose(); // the program warm-up may have let three allocate its own
    (this.sh as unknown as { map: THREE.WebGLRenderTarget | null }).map = this.atlas;
  }

  // ---------------------------------------------------------------- the pass

  private render(lights: unknown[], scene: unknown, camera: THREE.Camera) {
    const map = this.map;
    if (!map.needsUpdate || !lights.length) return;
    if (this.bypass || this.native || scene !== this.scene) {
      this.three(lights, scene, camera);
    } else {
      map.needsUpdate = false;
      if (!this.atlas) this.allocate();
      const info = this.renderer.info.render, calls = info.calls;
      if (this.clear) {
        this.clear = false;
        this.invalidate();
        this.draw(this.atlas!, 0, SLOTS, this.spare, this.spare.frustum, [], true);
        for (const d of this.sh._cascadeData) d.set(0, 0, 0, 1);
      } else {
        this.step(camera);
      }
      if (info.calls !== calls) this.updates++;
    }
    // depth materials mask colour writes: the scene target's clear, which comes next, needs them
    const b = this.renderer.state.buffers;
    b.color.setMask(true);
    b.depth.setMask(true);
  }

  /** three's shadow pass over `list` into columns `slot`.. of `target` with `tile`'s camera */
  private draw(target: THREE.WebGLRenderTarget, slot: number, extent: number, tile: Tile, frustum: THREE.Frustum, list: THREE.Object3D[], clear: boolean) {
    const s = this.light.shadow, r = this.renderer, n = this.reach.size;
    s.mapSize.set(n, n);
    s.extents = extent === 1 ? this.one : this.wide;
    s.map = target;
    s.cam = tile.cam;
    s.frustum = frustum;
    s.needsUpdate = true;
    this.view.set(slot, 0, 1, 1);
    this.pass.children = list;
    const own = r.clear;
    if (!clear) r.clear = this.noClear;
    this.map.needsUpdate = true;
    this.policy.building = true;
    try {
      this.three([this.light], this.pass, this.camera!);
    } finally {
      r.clear = own;
      this.map.needsUpdate = false;
      this.policy.building = false;
    }
  }

  /** stands merged draws in for some of the static casters about to be drawn (they passed every test); used at once */
  pack: ((casters: THREE.Object3D[]) => THREE.Object3D[]) | null = null;
  private camera: THREE.Camera | null = null;

  private step(camera: THREE.Camera) {
    this.camera = camera;
    this.frame++;
    const cam = _o.setFromMatrixPosition(camera.matrixWorld);
    const sun = _dir.copy(this.sun.position).normalize();
    // motion per frame, for the lead and the pace of the builds
    if (cam.distanceToSquared(this.lastCam) < 400) this.vel.lerp(_p.subVectors(cam, this.lastCam), 0.3);
    else this.vel.set(0, 0, 0);
    this.lastCam.copy(cam);
    this.sunRate = this.lastSun.lengthSq() ? this.sunRate * 0.7 + 0.3 * this.lastSun.angleTo(sun) : 0;
    this.lastSun.copy(sun);

    if (this.policyVersion !== this.policy.version) {
      this.policyVersion = this.policy.version;
      this.seen = this.tiles.map(() => new Float64Array(this.policy.statics.length));
      this.job = null; // its caster list may hold removed objects
      this.touch();
      // most casters are tree cells, whose origins lie on the terrain: the median origin is the usual ground height
      const y = this.policy.statics.map((c) => c.o.matrixWorld.elements[13]).filter((v) => v !== 0).sort((a, b) => a - b);
      this.ground = y.length ? y[y.length >> 1] : 0;
    }
    const high = (cam.y - this.ground) / this.reach.near;
    if (this.level < CLIMB.length && high > CLIMB[this.level]) this.level++;
    else if (this.level && high < DESCEND[this.level - 1]) this.level--;
    let jump = false;
    if (!this.frozen) {
      this.watch();
      jump = this.sync;
      for (let i = 0; i < CASCADES && !jump; i++) {
        const t = this.tiles[i];
        jump = !t.valid || t.sun.angleTo(sun) > SUN_JUMP || this.covered(t, cam) < 0.3 * t.reach;
      }
      if (jump) {
        this.job = null;
        this.sync = false;
        for (let i = 0; i < CASCADES; i++) { this.begin(i, cam, sun, false); this.advance(Infinity); }
      } else {
        this.job ??= this.pick(cam, sun);
        if (this.job) this.advance(this.pace(this.job, cam));
      }
      this.moving(cam);
    }
    // what the receiver may sample: each cascade up to the distance its tile covers around the camera now
    const d = this.sh._cascadeData;
    let begin = -1;
    for (let i = 0; i < CASCADES; i++) {
      const t = this.tiles[i], most = Math.max(0, Math.min(t.reach, this.covered(t, cam)));
      const end = (this.shown[i] = Math.min(most, jump ? most : this.shown[i] + 0.06 * (most - this.shown[i]) + 0.5));
      const fade = end * (1 - FADE[i]);
      d[i].set(begin, end, fade, 1);
      begin = fade;
    }
  }

  private radius(i: number) { return (i === 0 ? this.reach.near : this.reach.far) * LEVELS[this.level][i]; }

  /** radius (m) around the camera that tile t holds, less the filter and normal-offset margin */
  private covered(t: Tile, cam: THREE.Vector3): number {
    if (!t.valid) return 0;
    const l = _p.copy(cam).applyMatrix4(t.rot);
    const margin = this.sh.normalBias + (this.sh.radius + 2) * (2 * t.half) / this.reach.size;
    return Math.min(t.half - Math.max(Math.abs(l.x - t.cx), Math.abs(l.y - t.cy)), l.z - t.floor) - margin;
  }

  /** the tile that needs a redraw most, begun; null when none does */
  private pick(cam: THREE.Vector3, sun: THREE.Vector3): Job | null {
    let best = -1, most = 0.35;
    for (let i = 0; i < CASCADES; i++) {
      const t = this.tiles[i], r = t.reach;
      // 0 with the camera at the tile's centre, 1 when the reach starts to shrink
      let need = 1 - (this.covered(t, cam) - r) / (SLACK * r);
      const turn = t.sun.angleTo(sun) / SUN_STEP;
      if (turn >= 1) need = Math.max(need, 0.5 + 0.1 * turn);
      if (t.dirty && this.frame - t.frame > DIRTY_WAIT[i]) need = Math.max(need, 0.5);
      if (r !== this.radius(i)) need = Math.max(need, 0.6);
      if (need > most) { most = need; best = i; }
    }
    return best < 0 ? null : this.begin(best, cam, sun, true);
  }

  /** casters to draw this frame: the rest of the job over the frames the camera and the sun leave it */
  private pace(job: Job, cam: THREE.Vector3): number {
    const t = this.tiles[job.cascade];
    let frames = BUILD_MAX;
    const speed = this.vel.length();
    if (speed > 1e-3) frames = Math.min(frames, Math.max(0, this.covered(t, cam) - t.reach) / speed);
    if (this.sunRate > 1e-6) frames = Math.min(frames, 0.1 * THREE.MathUtils.DEG2RAD / this.sunRate);
    return Math.ceil(job.list.length / Math.max(BUILD_MIN, frames)) + 1;
  }

  /** Fit a new tile for cascade i round the camera (ahead of it with `lead`) and collect its static casters. */
  private begin(i: number, cam: THREE.Vector3, sun: THREE.Vector3, lead: boolean): Job {
    const t = this.spare, old = this.tiles[i], n = this.reach.size, r = this.radius(i);
    const half = r * (1 + SLACK) + this.sh.normalBias + (this.sh.radius + 3) * (2 * r * (1 + SLACK)) / n;
    _up.set(0, 1, 0);
    if (Math.abs(sun.y) > 0.99) _up.set(0, 0, 1);
    const orient = _m.lookAt(sun, _p.set(0, 0, 0), _up);
    t.rot.copy(orient).transpose();
    t.sun.copy(sun);
    t.half = half;
    t.reach = r;
    t.level = this.level;
    // centre: where the camera will be when the tile is in use, as far as the slack allows
    const centre = _p.copy(cam);
    if (lead) {
      const ahead = Math.min(BUILD_MAX * 3, (0.7 * SLACK * r) / Math.max(1e-6, this.vel.length()));
      centre.addScaledVector(this.vel, ahead);
    }
    const wx = centre.x, wy = centre.y, wz = centre.z;
    centre.applyMatrix4(t.rot);
    // texel grid: through the same light-space point as before, or (the sun turned) through the old tile's centre
    const texel = (2 * half) / n;
    const anchor = old.valid ? _a.set(old.cx, old.cy, old.floor + half).applyMatrix4(_inv.copy(old.rot).transpose()).applyMatrix4(t.rot) : _a.set(0, 0, 0);
    t.cx = anchor.x + Math.round((centre.x - anchor.x) / texel) * texel;
    t.cy = anchor.y + Math.round((centre.y - anchor.y) / texel) * texel;
    t.floor = centre.z - half;
    const far = 2 * half + CEILING;
    const c = t.cam;
    c.left = c.bottom = -half;
    c.right = c.top = half;
    c.near = 0;
    c.far = far;
    c.updateProjectionMatrix();
    c.matrixWorld.copy(orient);
    c.matrixWorld.setPosition(_a.set(t.cx, t.cy, t.floor + far).applyMatrix4(orient));
    c.matrixWorldInverse.copy(c.matrixWorld).invert();
    // one Frustum object per cascade for the static casters, three's own: a caster may keep a set per cascade by it (C2)
    const frustum = this.sh._frustums[i].copy(t.frustum.setFromProjectionMatrix(_inv.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)));
    // world to atlas: column `slot` of SLOTS, and this cascade's own depth bias on top of the shared one
    const cot = Math.min(DISC_COT, Math.hypot(sun.x, sun.z) / Math.max(1e-3, sun.y));
    const disc = THREE.MathUtils.smoothstep(texel, BIAS_DISC[0], BIAS_DISC[1]) * DISC * this.sh.radius * cot;
    t.matrix.set(0.5 / SLOTS, 0, 0, (t.slot + 0.5) / SLOTS, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5 - (BIAS + (BIAS_TEXEL + disc) * texel) / far - this.sh.bias, 0, 0, 0, 1)
      .multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);

    const list = this.list;
    list.length = 0;
    const statics = this.policy.statics, seen = this.seen[i], e = t.rot.elements;
    for (let k = 0; k < statics.length; k++) {
      const s = statics[k];
      // outside by the bounds known so far: not looked at further (watch() does, a few per frame)
      if (s.known && !s.loose && !this.inside(t, s)) { seen[k] = -1; continue; }
      const state = (seen[k] = this.policy.state(s));
      if (!state || (t.level && (s.near || s.minor)) || !this.policy.casts(s, state, i, wx, wy, wz, SLACK * r)) continue;
      if (s.own) { if (s.o.intersectsFrustum(frustum)) list.push(s.o); continue; }
      if (!s.bound(state) || (this.inside(t, s) && e[2] * s.x + e[6] * s.y + e[10] * s.z + s.r >= t.floor)) list.push(s.o);
    }
    t.dirty = false;
    return (this.job = { tile: t, cascade: i, list, next: 0, strips: 0 });
  }

  /** Draw up to `count` casters of the running build, then copy the finished map into the atlas; swaps when done. */
  private advance(count: number) {
    const job = this.job!, t = job.tile, n = this.reach.size;
    if (job.next < job.list.length || job.next === 0) {
      const end = Math.min(job.list.length, job.next + count);
      const part = job.next === 0 && end === job.list.length ? job.list : job.list.slice(job.next, end);
      this.draw(this.statics[t.slot], 0, 1, t, this.sh._frustums[job.cascade], this.pack ? this.pack(part) : part, job.next === 0);
      job.next = Math.max(1, end);
      if (end < job.list.length || count !== Infinity) return;
    }
    // copy in quarters: a full-tile depth write is a visible slice of an integrated GPU's frame
    const strips = count === Infinity ? 4 : 1, h = n / 4, copy = this.copies[2];
    for (let k = 0; k < strips; k++) copy.add(0, (job.strips + k) * h, n, h);
    copy.ready(this.statics[t.slot], n, t.slot);
    this.draw(this.atlas!, t.slot, SLOTS, t, t.frustum, [copy.mesh], false);
    job.strips += strips;
    if (job.strips < 4) return;

    const i = job.cascade, old = this.tiles[i];
    t.valid = true;
    t.frame = this.frame;
    this.tiles[i] = t;
    this.spare = old;
    old.valid = false;
    this.sh._matrices[i].copy(t.matrix);
    this.marks[i].fill(0);
    this.anyMarked[i] = false;
    this.renders[i]++;
    this.job = null;
  }

  /** A few static casters per frame: one that changed since a tile drew it asks for a redraw, one that moved is dynamic. */
  private watch() {
    const statics = this.policy.statics, n = statics.length;
    const count = Math.min(n, Math.ceil(n / WATCH));
    for (let j = 0; j < count; j++) {
      const k = (this.watched = (this.watched + 1) % n), s = statics[k];
      const state = this.policy.state(s);
      if (state && s.moved()) { this.policy.promote(s); this.touch(); return; }
      for (let i = 0; i < CASCADES; i++) {
        const t = this.tiles[i];
        if (t.dirty || state === this.seen[i][k] || (s.near && (i === 1 || t.level)) || (s.minor && t.level)) continue;
        if (!s.bound(state || s.known) || this.inside(t, s)) t.dirty = true;
        else this.seen[i][k] = state;
      }
    }
  }

  /** does a static caster's bounding sphere touch the tile's square? */
  private inside(t: Tile, s: Caster): boolean {
    const e = t.rot.elements, { x, y, z, r } = s;
    return Math.abs(e[0] * x + e[4] * y + e[8] * z - t.cx) < t.half + r && Math.abs(e[1] * x + e[5] * y + e[9] * z - t.cy) < t.half + r;
  }

  // ---------------------------------------------------------------- moving casters

  /** Undo last frame's moving casters in the atlas and draw this frame's. */
  private moving(cam: THREE.Vector3) {
    const n = this.reach.size;
    for (let i = 0; i < CASCADES; i++) {
      const t = this.tiles[i], list = this.dyn;
      if (!t.valid) continue;
      list.length = 0;
      const prev = this.marks[i], now = this.marked[i];
      const had = this.anyMarked[i];
      this.any = false;
      for (const s of this.policy.dynamics) {
        const state = this.policy.state(s);
        s.known = 0; // its bounds are those of this frame
        if (!state || (t.level && s.near) || !this.policy.casts(s, state, i, cam.x, cam.y, cam.z, 0)) continue;
        if (this.mark(t, s, now)) list.push(s.o);
      }
      if (!had && !this.any) continue;
      if (had) {
        const copy = this.copies[i], b = n / GRID;
        for (let y = 0; y < GRID; y++) {
          for (let x = 0; x < GRID; x++) {
            if (!prev[y * GRID + x]) continue;
            const x0 = x;
            while (x + 1 < GRID && prev[y * GRID + x + 1]) x++;
            copy.add(x0 * b, y * b, (x - x0 + 1) * b, b);
          }
        }
        copy.ready(this.statics[t.slot], n, t.slot);
        list.unshift(copy.mesh);
      }
      this.draw(this.atlas!, t.slot, SLOTS, t, t.frustum, list, false);
      prev.fill(0);
      this.marks[i] = now;
      this.marked[i] = prev;
      this.anyMarked[i] = this.any;
    }
  }

  private any = false;

  /** mark the blocks of tile t that dynamic caster s covers; false when it is outside */
  private mark(t: Tile, s: Caster, out: Uint8Array): boolean {
    const o = s.o as THREE.InstancedMesh, given = o.userData.shadowSpheres as ShadowSpheres | undefined;
    const mw = o.matrixWorld;
    let hit = false;
    if (given) {
      for (let k = 0, a = given.data; k < given.count; k++) hit = this.block(t, a[k * 4], a[k * 4 + 1], a[k * 4 + 2], a[k * 4 + 3], out) || hit;
      return hit;
    }
    const whole = o.boundingSphere !== undefined ? o.boundingSphere : null;
    const geo = o.geometry;
    if (geo.boundingSphere === null) geo.computeBoundingSphere();
    if (o.isInstancedMesh && o.count <= 512) {
      const c = geo.boundingSphere!;
      for (let k = 0; k < o.count; k++) {
        _m.fromArray(o.instanceMatrix.array, k * 16).premultiply(mw);
        _s.copy(c).applyMatrix4(_m);
        hit = this.block(t, _s.center.x, _s.center.y, _s.center.z, _s.radius, out) || hit;
      }
      return hit;
    }
    _s.copy(whole ?? geo.boundingSphere!).applyMatrix4(mw);
    return this.block(t, _s.center.x, _s.center.y, _s.center.z, _s.radius, out);
  }

  private block(t: Tile, x: number, y: number, z: number, r: number, out: Uint8Array): boolean {
    const e = t.rot.elements, k = GRID / (2 * t.half);
    if (e[2] * x + e[6] * y + e[10] * z + r < t.floor) return false;
    r += (4 * t.half) / this.reach.size;
    const lx = e[0] * x + e[4] * y + e[8] * z - t.cx + t.half, ly = e[1] * x + e[5] * y + e[9] * z - t.cy + t.half;
    const x0 = Math.max(0, Math.floor((lx - r) * k)), x1 = Math.min(GRID - 1, Math.floor((lx + r) * k));
    const y0 = Math.max(0, Math.floor((ly - r) * k)), y1 = Math.min(GRID - 1, Math.floor((ly + r) * k));
    if (!(x1 >= x0 && y1 >= y0)) return false;
    for (let j = y0; j <= y1; j++) for (let i = x0; i <= x1; i++) out[j * GRID + i] = 1;
    this.any = true;
    return true;
  }
}

const _a = new THREE.Vector3();
const _inv = new THREE.Matrix4();

/** userData.shadowSpheres of a dynamic caster whose shader places its instances: world-space bounds (C2) */
export interface ShadowSpheres { data: ArrayLike<number>; count: number }
