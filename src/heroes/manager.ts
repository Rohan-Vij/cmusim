import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Building } from '../data';
import { defaultQuality } from '../render/quality';
import { SHADOW_PROXY_LAYER } from './conventions';
import { buildLod0, buildProxies } from './proxies';

/**
 * HeroManager: hand-built hero buildings as streamable LODs.
 *
 * Per hero, a HeroLOD named model:<osmId> positioned at the hero's base centre:
 *   level 0  LOD0 group (merged by library material, ≤ 6-8 meshes), streamed in within streamIn of the
 *            camera and disposed (geometry only; materials are shared) beyond streamOut
 *   level 1  LOD1 shell (the visual geometry in the glb's colours, thin parts dropped when large; one draw)
 *            beyond heroLod1, and always while LOD0 is absent or streaming in, so a hero is never missing
 *   child    shadow proxy on layer 3 (the sun's shadow camera only), always resident
 *   child    collision proxy (invisible) when the glb has COLLIDER_ / SHADOW_ nodes
 * Distances are measured to the hero's bounding box, not its centre (heroes are 100+ m long).
 *
 * Streaming: at most one fetch in flight; a streamed-in level is compiled (renderer.compileAsync) before
 * it becomes visible, then 'cmusim:scene-changed' is dispatched (also after a dispose).
 * Quality: per-preset distances, from 'cmusim:quality' (C1).
 */

type Q = 'low' | 'medium' | 'high' | 'ultra';
interface Dist { lod1: number; streamIn: number; streamOut: number }
const DIST: Record<Q, Dist> = {
  low: { lod1: 120, streamIn: 300, streamOut: 400 },
  medium: { lod1: 180, streamIn: 350, streamOut: 450 },
  high: { lod1: 250, streamIn: 400, streamOut: 500 },
  ultra: { lod1: 300, streamIn: 450, streamOut: 550 },
};
/** LOD switch hysteresis (fraction of the switch distance) */
const HYST = 0.08;

interface HeroOptions { slug?: string; lighting?: Record<string, unknown> }

/** Hook run on every visual mesh of a hero, now and on every later stream-in (archLighting). */
export type MeshHook = (mesh: THREE.Mesh) => void;

export class HeroLOD extends THREE.LOD {
  /** bounds of the hero in this object's local frame */
  readonly localBox = new THREE.Box3();
  lod1Distance = DIST.high.lod1;
  /** set by HeroManager on its own roots (not on clones) */
  onLodUpdate: ((camera: THREE.Camera) => void) | null = null;
  private readonly _p = new THREE.Vector3();
  private readonly _inv = new THREE.Matrix4();

  get lod0(): THREE.Object3D | undefined { return this.levels[0]?.object; }

  override update(camera: THREE.Camera) {
    this.onLodUpdate?.(camera);
    const lv = this.levels;
    if (lv.length < 2) return;
    this._inv.copy(this.matrixWorld).invert();
    const d = this.localBox.distanceToPoint(this._p.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(this._inv));
    const ready = lv[0].object.children.length > 0;
    const was0 = this.getCurrentLevel() === 0 && lv[0].object.visible;
    const near = ready && d < this.lod1Distance * (was0 ? 1 + HYST : 1 - HYST);
    lv[0].object.visible = near;
    lv[1].object.visible = !near;
    (this as unknown as { _currentLevel: number })._currentLevel = near ? 0 : 1;
  }

  /** clone(): levels AND plain children (shadow / collision proxies), which THREE.LOD.copy drops */
  override copy(source: this, _recursive?: boolean): this {
    THREE.Object3D.prototype.copy.call(this, source, false);
    this.levels.length = 0;
    for (const child of source.children) {
      const level = source.levels.find((l) => l.object === child);
      const c = child.clone();
      if (level) this.addLevel(c, level.distance, level.hysteresis);
      else this.add(c);
    }
    this.localBox.copy(source.localBox);
    this.lod1Distance = source.lod1Distance;
    this.autoUpdate = source.autoUpdate;
    return this;
  }
}

export interface Hero {
  building: Building;
  root: HeroLOD;
  url: string;
  /** world-space bounds */
  box: THREE.Box3;
  origin: THREE.Vector3;
  resident: boolean;
  loading: boolean;
  hooks: MeshHook[];
  shellTris: number;
  /** triangles of the shell before thin parts were dropped (the opaque visual merge) */
  shellFullTris: number;
}

const _cam = new THREE.Vector3();

export class HeroManager {
  readonly heroes: Hero[] = [];
  private readonly loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  private quality: Q = 'high';
  private inflight = 0;
  private readonly queue = new Set<Hero>();
  private idle: (() => void)[] = [];
  private renderer: THREE.WebGLRenderer | null = null;
  private scene: THREE.Scene | null = null;
  private lastCamera: THREE.Camera | null = null;
  private lastFrame = -1;
  private readonly lastPos = new THREE.Vector3(NaN, NaN, NaN);
  private proxyLayerLights = new WeakSet<THREE.Object3D>();

  constructor() {
    try {
      const q = (defaultQuality as (p?: URLSearchParams) => string)(new URLSearchParams(location.search));
      this.setQuality(q);
    } catch { /* keep high */ }
    addEventListener('cmusim:quality', (e) => this.setQuality((e as CustomEvent<{ quality?: string }>).detail?.quality));
    dispatchEvent(new CustomEvent('cmusim:quality-request'));
  }

  /** Optional: the renderer/scene used to precompile streamed-in levels (else window.cmusim's). */
  setRenderer(renderer: THREE.WebGLRenderer, scene: THREE.Scene) {
    this.renderer = renderer;
    this.scene = scene;
  }

  setQuality(q: string | undefined) {
    if (!q) return;
    this.quality = (q in DIST ? q : 'high') as Q;
    for (const h of this.heroes) h.root.lod1Distance = this.dist.lod1;
  }

  get dist(): Dist { return DIST[this.quality] ?? DIST.high; }

  heroFor(root: THREE.Object3D): Hero | undefined {
    return this.heroes.find((h) => h.root === root);
  }

  /**
   * Load a hero (its glb), build proxies and shell, and keep LOD0 if `eager` (else it streams in when
   * the camera comes within streamIn).
   */
  async add(building: Building, opts: { eager?: boolean; spawn?: { x: number; y: number }; url?: string } = {}): Promise<Hero> {
    const url = opts.url ?? `${import.meta.env.BASE_URL}${building.model}`;
    const gltf = await this.loader.loadAsync(url);
    const t0 = performance.now();
    gltf.scene.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(gltf.scene);
    const origin = new THREE.Vector3((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2);
    const id = building.id;
    const proxies = buildProxies(gltf.scene, origin, id);
    const root = new HeroLOD();
    root.name = `model:${id}`;
    root.position.copy(origin);
    root.localBox.copy(box).translate(origin.clone().negate());
    root.lod1Distance = this.dist.lod1;
    const lod0 = new THREE.Group();
    lod0.name = `lod0:${id}`;
    lod0.matrixAutoUpdate = false;
    root.addLevel(lod0, 0);
    root.addLevel(proxies.shell, this.dist.lod1);
    root.add(proxies.shadow);
    if (proxies.collider) root.add(proxies.collider);
    const heroOpts = (building as Building & { hero?: HeroOptions }).hero;
    root.userData.hero = { id, slug: heroOpts?.slug ?? null, url };
    root.userData.cmUpdate = (camera: THREE.Camera) => this.update(camera);
    root.updateMatrixWorld(true);

    const hero: Hero = { building, root, url, box, origin, resident: false, loading: false, hooks: [], shellTris: proxies.triangles, shellFullTris: proxies.fullTriangles };
    root.onLodUpdate = (camera) => this.update(camera);
    const spawn = opts.spawn;
    const eager = opts.eager ?? (spawn ? this.distanceXZ(box, spawn.x, -spawn.y) < this.dist.streamIn : true);
    if (eager) this.attachLod0(hero, gltf);
    disposeGltf(gltf);
    this.heroes.push(hero);
    performance.measure?.('cm:hero-build', { start: t0, end: performance.now() });
    return hero;
  }

  /** Run `hook` on the hero's current visual meshes and on every later stream-in. */
  addMeshHook(root: THREE.Object3D, hook: MeshHook): boolean {
    const hero = this.heroFor(root);
    if (!hero) return false;
    hero.hooks.push(hook);
    this.visualMeshes(hero).forEach(hook);
    return true;
  }

  /** LOD0, shell and proxies (the proxies take the shell's material, so they add no program) */
  private visualMeshes(hero: Hero): THREE.Mesh[] {
    const out: THREE.Mesh[] = [];
    hero.root.traverse((o) => { if ((o as THREE.Mesh).isMesh) out.push(o as THREE.Mesh); });
    return out;
  }

  private attachLod0(hero: Hero, gltf: GLTF) {
    const { group, signs } = buildLod0(gltf.scene, hero.origin, hero.building.id);
    const lod0 = hero.root.lod0!;
    for (const m of [...group.children]) {
      lod0.add(m);
      for (const hook of hero.hooks) if ((m as THREE.Mesh).isMesh) hook(m as THREE.Mesh);
    }
    hero.root.userData.signs = signs;
    lod0.updateMatrixWorld(true);
    hero.resident = true;
  }

  private disposeLod0(hero: Hero) {
    const lod0 = hero.root.lod0!;
    for (const m of [...lod0.children]) {
      lod0.remove(m);
      m.traverse((o) => (o as THREE.Mesh).geometry?.dispose());
    }
    hero.resident = false;
  }

  private distanceXZ(box: THREE.Box3, x: number, z: number) {
    const dx = Math.max(box.min.x - x, 0, x - box.max.x), dz = Math.max(box.min.z - z, 0, z - box.max.z);
    return Math.hypot(dx, dz);
  }

  /** Streaming decisions for the camera (cheap; called from each hero LOD's update and from main). */
  update(camera: THREE.Camera) {
    const frame = (this.renderer ?? this.rendererFromApp())?.info.render.frame ?? -1;
    _cam.setFromMatrixPosition(camera.matrixWorld);
    // every hero LOD calls this during the same render: decide once per frame and camera position
    if (camera === this.lastCamera && frame === this.lastFrame && frame >= 0 && _cam.equals(this.lastPos)) return;
    this.lastCamera = camera;
    this.lastFrame = frame;
    this.lastPos.copy(_cam);
    this.enableProxyLayer();
    const d = this.dist;
    for (const h of this.heroes) {
      const dist = h.box.distanceToPoint(_cam);
      if (!h.resident && !h.loading && dist < d.streamIn) this.queue.add(h);
      else if (h.resident && !h.loading && dist > d.streamOut) {
        // after the current render (update may run inside the renderer's scene traversal)
        h.loading = true;
        queueMicrotask(() => {
          h.loading = false;
          if (h.resident) { this.disposeLod0(h); dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'heroes', id: h.building.id } })); }
          this.settle();
        });
      }
      if (this.queue.has(h) && dist > d.streamIn) this.queue.delete(h);
    }
    this.pump();
  }

  private pump() {
    if (this.inflight > 0 || !this.queue.size) { this.settle(); return; }
    // nearest first
    let best: Hero | null = null, bd = Infinity;
    for (const h of this.queue) { const dd = h.box.distanceToPoint(_cam); if (dd < bd) { bd = dd; best = h; } }
    if (!best) return;
    this.queue.delete(best);
    const hero = best;
    hero.loading = true;
    this.inflight++;
    this.loader.loadAsync(hero.url)
      .then(async (gltf) => {
        const { group, signs } = buildLod0(gltf.scene, hero.origin, hero.building.id);
        disposeGltf(gltf);
        for (const m of group.children) for (const hook of hero.hooks) if ((m as THREE.Mesh).isMesh) hook(m as THREE.Mesh);
        // compile before the level can become visible (no first-frame stall)
        const r = this.renderer ?? this.rendererFromApp();
        const scene = this.scene ?? this.sceneOf(hero.root);
        const cam = this.lastCamera;
        if (r && cam) await r.compileAsync(group, cam, scene ?? undefined).catch(() => {});
        const lod0 = hero.root.lod0!;
        for (const m of [...group.children]) lod0.add(m);
        hero.root.userData.signs = signs;
        lod0.updateMatrixWorld(true);
        hero.resident = true;
        dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'heroes', id: hero.building.id } }));
      })
      .catch((e) => console.warn(`hero ${hero.building.id}: stream-in failed`, e))
      .finally(() => {
        hero.loading = false;
        this.inflight--;
        if (this.lastCamera) {
          // the camera may have left while loading
          if (hero.resident && hero.box.distanceToPoint(_cam.setFromMatrixPosition(this.lastCamera.matrixWorld)) > this.dist.streamOut) this.disposeLod0(hero);
        }
        this.pump();
      });
  }

  private settle() {
    if (this.inflight > 0 || this.queue.size || this.heroes.some((h) => h.loading)) return;
    const w = this.idle;
    this.idle = [];
    w.forEach((f) => f());
  }

  /** Resolves when no stream-in or dispose is pending. */
  whenIdle(): Promise<void> {
    return new Promise((res) => {
      this.idle.push(res);
      this.settle();
    });
  }

  stats() {
    let residentLod0 = 0, tris = 0, calls = 0, meshesPerHero = 0, shells = 0, shellTris = 0;
    for (const h of this.heroes) {
      if (h.resident) residentLod0++;
      shellTris += h.shellTris;
      const lv = h.root.levels;
      const showing = lv[0].object.visible && lv[0].object.children.length ? lv[0].object : lv[1].object;
      if (showing === lv[1].object) shells++;
      let meshes = 0;
      showing.traverse((o) => {
        const g = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh).geometry : null;
        if (!g) return;
        meshes++;
        tris += (g.index ? g.index.count : g.getAttribute('position').count) / 3;
      });
      meshesPerHero = Math.max(meshesPerHero, meshes);
      calls += meshes + 1; // + the shadow proxy (once per cascade it falls in)
    }
    return { heroes: this.heroes.length, residentLod0, shells, shellTris, meshesPerHero, tris: Math.round(tris), calls, inflight: this.inflight, quality: this.quality, ...this.dist };
  }

  /** C2: the sun's shadow camera must see layer 3 (shadow proxies). Idempotent; render-core does it too. */
  private enableProxyLayer() {
    const scene = this.scene ?? (this.heroes[0] ? this.sceneOf(this.heroes[0].root) : null);
    if (!scene) return;
    for (const o of scene.children) {
      const l = o as THREE.DirectionalLight;
      if (!l.isLight || !l.shadow?.camera || this.proxyLayerLights.has(l)) continue;
      l.shadow.camera.layers.enable(SHADOW_PROXY_LAYER);
      this.proxyLayerLights.add(l);
    }
  }

  private sceneOf(o: THREE.Object3D): THREE.Scene | null {
    let p: THREE.Object3D | null = o;
    while (p?.parent) p = p.parent;
    return (p as THREE.Scene)?.isScene ? (p as THREE.Scene) : null;
  }

  private rendererFromApp(): THREE.WebGLRenderer | null {
    return ((window as unknown as { cmusim?: { renderer?: THREE.WebGLRenderer } }).cmusim?.renderer) ?? null;
  }
}

function disposeGltf(gltf: GLTF) {
  gltf.scene.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    // geometry was copied into merged buffers; sign meshes reuse theirs, so only drop unreferenced ones
    if (!m.userData.cmKeep) m.geometry.dispose();
    for (const mat of Array.isArray(m.material) ? m.material : [m.material]) if (!mat.userData.cmShared) mat.dispose();
  });
}
