import * as THREE from 'three';
import type { SunLight } from 'three/examples/jsm/lights/SunLight.js';
import { setArchRow } from './archLighting';
import { depthTwin, drawsDepthFirst } from './depthFirst';
import { buildBatches, installMultiDraw, type DrawBatch } from './drawBatch';

/**
 * Flat, pre-culled scene walks. The campus holds 20,000 static objects, and three walks every one of them four times a
 * frame: once composing matrices (an auto-updating Scene forces a multiply on every descendant, frozen or not), once for
 * the camera (projectObject) and once per shadow cascade. That was 20 ms of a 28 ms frame, most of it cache misses. This
 * keeps, per static root (the roots frozen by src/main.ts, contract C5), its drawables with world bounding spheres in
 * packed arrays, and
 *   - replaces the scene's matrix update by one that only visits what can move (dynamic subtrees);
 *   - for the length of a render, swaps scene.children for the drawables that touch the frustum of the walk about to
 *     happen (the camera, then each shadow cascade; hooked on scene.onBeforeRender and the sun shadow's getFrustum).
 * three then runs its own tests on that short list (layers, visible, frustum, the C2 shadow policy), so what is drawn is
 * exactly what the full walk would draw.
 *
 * Cells of a root's units (CELL metres) are tested first: one outside a frustum costs one test, and nothing in one that is
 * wholly inside is tested again. Units: a drawable, or a LOD with everything under it. A unit outside a frustum is skipped without touching one of its
 * objects; a LOD gets its update(camera) the first time a frame finds its unit in any frustum, before its children are
 * looked at (an off-screen LOD keeps its old level until then). Hidden ancestors hide their drawables as usual.
 *
 * Kept whole and walked by three as before: anything userData.dynamic, anything that still auto-updates its matrix, and
 * groups with a renderOrder. A child added to or removed from a static root re-lists that root (Object3D's childadded /
 * childremoved events). Static meshes that share a material draw as one multi-draw (src/render/drawBatch.ts): their
 * visible ranges are collected here, after the same tests. Bounds, castShadow and frustumCulled are re-read after
 * 'cmusim:quality' / 'cmusim:warmup', over a few frames after 'cmusim:scene-changed', and a few a frame otherwise.
 */

const CASTERS = 1, UNCULLED = 2, LOD = 4;
const CELL = 128;
/** drawables per frame whose bounds and flags are re-read outside the events above, and after 'cmusim:scene-changed' */
const RECHECK = 48, RECHECK_CHANGED = 240;
/** frames in which every off-screen LOD is updated once; a camera step of JUMP metres updates them all */
const LEVEL_FRAMES = 8, JUMP = 20;
/** ms a frame for merging draw batches; frames between looks for more when none was left; how far ahead of a flight (frames) */
const MERGE_MS = 2, WARM_IDLE = 30, AHEAD = 60;
/** smaller ones hide too little to be worth a second draw */
const DEPTH_SIZE = 0.3;
/** m: bigger objects are tested by their box too in a glance(). Their balls reach round a camera that stands beside them */
const BOXED = 12;
/** a near LOD level is merged when the camera comes this close (metres) to where it takes over */
const LEVEL_MARGIN = 150;

interface Root {
  root: THREE.Object3D;
  /** the graph under it changed: list it again */
  dirty: boolean;
  /** units in depth-first order: node, bounds (x, y, z, r), flags, index after its last descendant, its own leaves */
  nodes: THREE.Object3D[];
  parent: THREE.Object3D[];
  bounds: Float32Array;
  uflags: Uint8Array;
  next: Int32Array;
  /** the unit it lies in, or -1 */
  up: Int32Array;
  first: Int32Array;
  /** the units that are LODs */
  lods: number[];
  /** frame of the last LOD update */
  stamp: Float64Array;
  /** outermost units grouped by place: bounds and flags like a unit's, and the units of each */
  cells: Int32Array[];
  cellBounds: Float32Array;
  cellFlags: Uint8Array;
  cellOf: Int32Array;
  leaves: THREE.Object3D[];
  spheres: Float32Array;
  flags: Uint8Array;
  unitOf: Int32Array;
  /** per leaf: 2 * frame + (visible) of its last visibility test, shared by the walks of a frame */
  seen: Float64Array;
  /** per leaf: its draw batch and its member number there */
  batch: (DrawBatch | null)[];
  member: Int32Array;
  /** subtrees left to three */
  atoms: THREE.Object3D[];
  /** drawables that have children: walked as leaves, their children list emptied during the render */
  parents: THREE.Object3D[];
}

type Bounded = THREE.Mesh & { boundingSphere?: THREE.Sphere | null; computeBoundingSphere?: () => void };

const NONE: THREE.Object3D[] = [];
const _m = new THREE.Matrix4();
const _frustum = new THREE.Frustum();
const P = new Float64Array(24);

const drawable = (o: THREE.Object3D) => (o as THREE.Mesh).isMesh || (o as THREE.Line).isLine || (o as THREE.Points).isPoints;
/** sphere k of `a` against the planes P: 0 outside, 1 touching, 2 wholly inside */
function test(a: Float32Array, k: number): 0 | 1 | 2 {
  const x = a[k], y = a[k + 1], z = a[k + 2], q = a[k + 3];
  let all: 1 | 2 = 2;
  for (let p = 0; p < 24; p += 4) {
    const d = P[p] * x + P[p + 1] * y + P[p + 2] * z + P[p + 3];
    if (d < -q) return 0;
    if (d < q) all = 1;
  }
  return all;
}
/** visible, up to (not including) `top` */
function shown(o: THREE.Object3D, top: THREE.Object3D): boolean {
  for (let p: THREE.Object3D | null = o; p && p !== top; p = p.parent) if (!p.visible) return false;
  return true;
}

/** can come into view at this quality: hidden by nothing but the level of a LOD */
function reachable(o: THREE.Object3D): boolean {
  for (let p: THREE.Object3D | null = o; p; p = p.parent) if (!p.visible && !(p.parent as THREE.LOD | null)?.isLOD) return false;
  return true;
}

export class SceneCull {
  private on = true;
  /** three walks the whole graph for the length of a render (the depth warm-up, which skips `mergedOnly` meshes) */
  bypass = false;
  /** false (?cull=0): three walks the whole graph, every mesh draws on its own (attribution, comparison) */
  get enabled() { return this.on; }
  set enabled(on: boolean) {
    // merged meshes have given up arrays they would need to draw alone: a frame would throw
    if (!on && this.batches.length) { console.warn('SceneCull: the static meshes are merged; load with ?cull=0 to do without'); return; }
    this.on = on;
  }
  /** the frames being rendered are only recorded (src/render/compileGate.ts), nothing is drawn */
  dry = false;
  /** merge draw batches ahead of time */
  warming = true;
  private warmed: DrawBatch | null = null;
  private idle = 0;
  /** what is left of this frame's MERGE_MS */
  private budget = 0;
  /** where the camera will be soon */
  private readonly ahead = new THREE.Vector3();
  /** batches whose members drew on their own */
  private readonly loose = new Set<DrawBatch>();
  /** false: every mesh draws on its own again */
  batching = true;
  /** near meshes draw depth first (depthFirst.ts) once their radius is this share of their distance; Infinity = none */
  depthSize = DEPTH_SIZE;
  /** can this material draw now? One still compiling is left out of the frame, and its depth alone would be a hole */
  drawable: (m: THREE.Material) => boolean = () => true;
  /** drawables in the static roots, what each walk of the last frame kept [camera, cascade 0, cascade 1], draw batches */
  readonly stats = { leaves: 0, units: 0, kept: [0, 0, 0], batches: 0, batched: 0, waiting: 0, singles: 0, glance: 0 };
  /** GPU memory of the batches merged so far, MB */
  get batchMB() { return this.batches.reduce((n, b) => n + b.bytes, 0) / 2 ** 20; }
  private readonly roots: Root[] = [];
  private readonly byRoot = new Map<THREE.Object3D, Root>();
  private readonly watched = new WeakSet<THREE.Object3D>();
  private readonly eye = new THREE.Vector3();
  private readonly lastEye = new THREE.Vector3(Infinity, 0, 0);
  private readonly list: THREE.Object3D[] = [];
  private readonly batches: DrawBatch[] = [];
  private readonly batchOf = new Map<THREE.Object3D, [DrawBatch, number]>();
  private full: THREE.Object3D[] | null = null;
  private readonly saved: THREE.Object3D[][] = [];
  private frame = 0;
  private stale = true;
  /** drawables still to re-read at the faster pace */
  private hurry = 0;
  private cursor = 0;
  private cursorLeaf = 0;
  private camera!: THREE.Camera;
  /** inside glance(): what is smaller than this (radius over distance) stays out; 0 otherwise */
  private small = 0;

  constructor(renderer: THREE.WebGLRenderer, private readonly scene: THREE.Scene, sun: SunLight) {
    installMultiDraw(renderer);
    const proto = THREE.Object3D.prototype.updateMatrixWorld;
    scene.updateMatrix();
    scene.matrixAutoUpdate = false; // (an auto-updating scene re-multiplies every descendant every frame)
    scene.updateMatrixWorld = (force?: boolean) => {
      if (force || scene.matrixWorldNeedsUpdate) { proto.call(scene, force); return; }
      const ch = this.full ?? scene.children;
      for (let i = 0; i < ch.length; i++) {
        const r = this.byRoot.get(ch[i]);
        if (!r) { ch[i].updateMatrixWorld(); continue; }
        if (r.dirty) { proto.call(r.root); this.collect(r); continue; }
        for (let k = 0; k < r.atoms.length; k++) r.atoms[k].updateMatrixWorld();
      }
    };
    scene.onBeforeRender = (_r, _s, camera) => this.begin(camera);
    scene.onAfterRender = () => this.end();
    // quality and warm-up change much at once: measure everything in that frame. A late add or remove re-lists its own
    // root; the rest is re-read over the next few frames, so streaming never costs a whole measure in one frame.
    const stale = () => { this.stale = true; };
    for (const e of ['cmusim:quality', 'cmusim:warmup']) addEventListener(e, stale);
    addEventListener('cmusim:scene-changed', () => { this.hurry = this.stats.leaves; });
    // a system that repaints its own vertices (the height-source debug view) asks for plain draws meanwhile
    addEventListener('cmusim:batching', (e) => { this.batching = (e as CustomEvent<boolean>).detail; });
    const sh = sun.shadow, get = sh.getFrustum.bind(sh);
    sh.getFrustum = (i = 0) => {
      const f = get(i);
      if (this.full) this.select(f, true, 1 + i);
      return f;
    };
  }

  /** Take over static roots (children of the scene whose matrices are frozen). */
  add(roots: THREE.Object3D[]) {
    for (const root of roots) {
      if (this.byRoot.has(root) || root.parent !== this.scene) continue;
      const f = new Float32Array(0), i = new Int32Array(0), u = new Uint8Array(0);
      const r: Root = { root, dirty: true, nodes: [], parent: [], bounds: f, uflags: u, next: i, up: i, first: i, stamp: new Float64Array(0), cells: [], cellBounds: f, cellFlags: u, cellOf: i, leaves: [], lods: [], spheres: f, flags: u, unitOf: i, seen: new Float64Array(0), batch: [], member: i, atoms: [], parents: [] };
      this.roots.push(r);
      this.byRoot.set(root, r);
    }
  }

  /**
   * Merge the draws of the static meshes under all roots (once, before the warm-up; needs final world matrices).
   * Meshes with userData.noBatch keep their own draw.
   */
  batchAll() {
    const t0 = performance.now(), leaves: THREE.Object3D[] = [];
    for (const r of this.roots) {
      if (r.dirty) this.collect(r);
      for (const o of r.leaves) leaves.push(o);
      r.dirty = true; // the next walk assigns the batches
    }
    for (const b of this.enabled ? buildBatches(leaves) : []) {
      this.batches.push(b);
      // (instanced members have no compiled program of their own to fall back on: those few, small batches merge now)
      if ((b.members[0] as unknown as THREE.InstancedMesh).isInstancedMesh) b.warm();
      b.members.forEach((m, i) => this.batchOf.set(m, [b, i]));
      this.stats.batches++;
      this.stats.batched += b.members.length;
    }
    // a far stand-in that is just its cells drawn whole (buildings.ts blocks): the cells' ranges in one piece
    for (const o of leaves) {
      const cells = o.userData.batchOf as THREE.Object3D[] | undefined;
      const a = cells && this.batchOf.get(cells[0]), z = cells && this.batchOf.get(cells[cells.length - 1]);
      if (a && z && a[0] === z[0] && z[1] - a[1] === cells.length - 1) this.batchOf.set(o, [a[0], a[0].alias(o, a[1], z[1])]);
    }
    for (const o of leaves) if (!this.batchOf.has(o)) setArchRow(o as THREE.Mesh);
    const hold = new THREE.Group();
    hold.name = 'draw-batches';
    hold.visible = false;
    hold.updateMatrix();
    hold.matrixAutoUpdate = false;
    for (const b of this.batches) hold.add(b.stand);
    this.scene.add(hold);
    performance.measure('cm:draw-batches', { start: t0 });
  }

  /** The batched meshes' own GPU buffers go (the warm-up drew each one once); a plain draw would upload them again. */
  freeMembers() {
    if (!this.batching) return;
    for (const o of this.batchOf.keys()) (o as THREE.Mesh).geometry.dispose();
  }

  // ---------------------------------------------------------------- listing

  private collect(r: Root) {
    r.dirty = false;
    r.nodes = []; r.parent = []; r.leaves = []; r.atoms = []; r.parents = [];
    const next: number[] = [], up: number[] = [], first: number[] = [], unitOf: number[] = [];
    const touch = () => { r.dirty = true; };
    const open = (node: THREE.Object3D, above: THREE.Object3D, within = -1) => {
      r.nodes.push(node); r.parent.push(above); up.push(within); next.push(0); first.push(r.leaves.length);
      return r.nodes.length - 1;
    };
    const leaf = (o: THREE.Object3D, u: number) => {
      r.leaves.push(o); unitOf.push(u);
      if (o.children.length) r.parents.push(o);
    };
    /** the leaves of the unit `u` itself first (so they are contiguous); LODs below it wait in `later` */
    const walk = (o: THREE.Object3D, u: number, later: THREE.Object3D[]) => {
      if (o !== r.root && (o.userData.dynamic || o.matrixAutoUpdate || (o as THREE.Light).isLight || (o as THREE.Sprite).isSprite ||
        (o as THREE.SkinnedMesh).isSkinnedMesh || ((o as THREE.Group).isGroup && o.renderOrder !== 0))) { r.atoms.push(o); return; }
      if (!this.watched.has(o)) {
        this.watched.add(o);
        o.addEventListener('childadded', touch);
        o.addEventListener('childremoved', touch);
      }
      if (u >= 0) { if (drawable(o)) leaf(o, u); } else if (drawable(o)) {
        const n = open(o, this.scene);
        leaf(o, n);
        next[n] = r.nodes.length;
      }
      for (const c of o.children) if ((c as THREE.LOD).isLOD && !c.userData.dynamic && !c.matrixAutoUpdate) later.push(c); else walk(c, u, later);
    };
    const unit = (lod: THREE.Object3D, above: THREE.Object3D, within = -1) => {
      const u = open(lod, above, within), later: THREE.Object3D[] = [];
      walk(lod, u, later);
      for (const c of later) unit(c, lod, u);
      next[u] = r.nodes.length;
    };
    if ((r.root as THREE.LOD).isLOD) unit(r.root, this.scene);
    else {
      const later: THREE.Object3D[] = [];
      walk(r.root, -1, later);
      for (const c of later) unit(c, this.scene);
    }
    const n = r.nodes.length, m = r.leaves.length;
    first.push(m);
    r.next = Int32Array.from(next);
    r.up = Int32Array.from(up);
    r.first = Int32Array.from(first);
    r.unitOf = Int32Array.from(unitOf);
    r.bounds = new Float32Array(n * 4);
    r.uflags = new Uint8Array(n);
    r.stamp = new Float64Array(n);
    r.lods = r.nodes.flatMap((o, u) => ((o as THREE.LOD).isLOD ? [u] : []));
    r.spheres = new Float32Array(m * 4);
    r.flags = new Uint8Array(m);
    r.seen = new Float64Array(m);
    r.batch = r.leaves.map((o) => this.batchOf.get(o)?.[0] ?? null);
    r.member = Int32Array.from(r.leaves, (o) => this.batchOf.get(o)?.[1] ?? 0);
    this.measure(r);
    this.group(r);
    this.stats.leaves = this.roots.reduce((s, x) => s + x.leaves.length, 0);
    this.stats.units = this.roots.reduce((s, x) => s + x.nodes.length, 0);
  }

  /** put the outermost units into cells by where they are now */
  private group(r: Root) {
    const by = new Map<string, number[]>(), b = r.bounds;
    r.cellOf = new Int32Array(r.nodes.length).fill(-1);
    for (let u = 0; u < r.nodes.length; u = r.next[u]) {
      const k = `${Math.floor(b[u * 4] / CELL)},${Math.floor(b[u * 4 + 2] / CELL)}`;
      (by.get(k) ?? by.set(k, []).get(k)!).push(u);
    }
    r.cells = [...by.values()].map((l) => Int32Array.from(l));
    r.cellBounds = new Float32Array(r.cells.length * 4);
    r.cellFlags = new Uint8Array(r.cells.length);
    r.cells.forEach((l, c) => { for (const u of l) r.cellOf[u] = c; this.fitCell(r, c); });
  }

  private fitCell(r: Root, c: number) {
    const b = r.bounds, a = r.cellBounds, k = c * 4;
    let x = 0, y = 0, z = 0, q = 0, fl = 0;
    for (const u of r.cells[c]) { x += b[u * 4]; y += b[u * 4 + 1]; z += b[u * 4 + 2]; fl |= r.uflags[u]; }
    const n = r.cells[c].length;
    a[k] = x / n; a[k + 1] = y / n; a[k + 2] = z / n;
    for (const u of r.cells[c]) q = Math.max(q, Math.hypot(b[u * 4] - a[k], b[u * 4 + 1] - a[k + 1], b[u * 4 + 2] - a[k + 2]) + Math.max(0, b[u * 4 + 3]));
    a[k + 3] = q * 1.0001 + 1e-3;
    r.cellFlags[c] = fl;
  }

  /** bounds and flags of every leaf and unit of a root */
  private measure(r: Root) {
    for (let l = 0; l < r.leaves.length; l++) this.leaf(r, l);
    for (let u = r.nodes.length - 1; u >= 0; u--) this.refit(r, u);
  }

  /** bounds and flags of unit u from its own leaves and the units directly below it */
  private refit(r: Root, u: number) {
    const { bounds: b, spheres: s, uflags, first, next, flags } = r, k = u * 4, end = next[u];
    let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity, fl = (r.nodes[u] as THREE.LOD).isLOD ? LOD : 0;
    const box = (a: Float32Array, j: number) => {
      const q = Math.max(0, a[j + 3]);
      x0 = Math.min(x0, a[j] - q); y0 = Math.min(y0, a[j + 1] - q); z0 = Math.min(z0, a[j + 2] - q);
      x1 = Math.max(x1, a[j] + q); y1 = Math.max(y1, a[j + 1] + q); z1 = Math.max(z1, a[j + 2] + q);
    };
    for (let l = first[u]; l < first[u + 1]; l++) { box(s, l * 4); fl |= flags[l]; }
    for (let c = u + 1; c < end; c = next[c]) { box(b, c * 4); fl |= uflags[c] & ~LOD; }
    uflags[u] = fl;
    if (!(x1 >= x0)) { b[k + 3] = 0; if (fl & LOD) uflags[u] |= UNCULLED; return; } // nothing to draw below: visit it for its update()
    const x = (x0 + x1) / 2, y = (y0 + y1) / 2, z = (z0 + z1) / 2;
    let q = 0;
    const reach = (a: Float32Array, j: number) => { q = Math.max(q, Math.hypot(a[j] - x, a[j + 1] - y, a[j + 2] - z) + Math.max(0, a[j + 3])); };
    for (let l = first[u]; l < first[u + 1]; l++) reach(s, l * 4);
    for (let c = u + 1; c < end; c = next[c]) reach(b, c * 4);
    b[k] = x; b[k + 1] = y; b[k + 2] = z;
    b[k + 3] = q * 1.0001 + 1e-3;
  }

  /** world sphere and flags of leaf l; true when they changed */
  private leaf(r: Root, l: number): boolean {
    const o = r.leaves[l] as Bounded, a = r.spheres, k = l * 4;
    const fl = (o.castShadow ? CASTERS : 0) | (o.frustumCulled ? 0 : UNCULLED);
    let s = o.boundingSphere === undefined ? o.geometry.boundingSphere : o.boundingSphere;
    if (!s) {
      if (o.boundingSphere === undefined) { o.geometry.computeBoundingSphere(); s = o.geometry.boundingSphere!; } else { o.computeBoundingSphere!(); s = o.boundingSphere!; }
    }
    const c = s.center, e = o.matrixWorld.elements;
    const x = Math.fround(e[0] * c.x + e[4] * c.y + e[8] * c.z + e[12]);
    const y = Math.fround(e[1] * c.x + e[5] * c.y + e[9] * c.z + e[13]);
    const z = Math.fround(e[2] * c.x + e[6] * c.y + e[10] * c.z + e[14]);
    const q = Math.fround(s.radius * o.matrixWorld.getMaxScaleOnAxis() * 1.0001 + (s.radius < 0 ? 0 : 1e-3));
    if (a[k] === x && a[k + 1] === y && a[k + 2] === z && a[k + 3] === q && r.flags[l] === fl) return false;
    a[k] = x; a[k + 1] = y; a[k + 2] = z; a[k + 3] = q;
    r.flags[l] = fl;
    return true;
  }

  /** a few leaves a frame, round and round: a change nobody announced shows within seconds */
  private recheck() {
    const count = this.hurry > 0 ? RECHECK_CHANGED : RECHECK;
    this.hurry -= count;
    for (let n = 0; n < count; n++) {
      const r = this.roots[this.cursor % this.roots.length];
      if (this.cursorLeaf >= r.leaves.length) { this.cursor = (this.cursor + 1) % this.roots.length; this.cursorLeaf = 0; continue; }
      const l = this.cursorLeaf++;
      if (!this.leaf(r, l)) continue;
      for (let u = r.unitOf[l]; u >= 0; u = r.up[u]) { this.refit(r, u); if (r.cellOf[u] >= 0) this.fitCell(r, r.cellOf[u]); }
    }
  }

  // ---------------------------------------------------------------- per render

  /**
   * One more look at the scene after this frame's own render (the race car's mirror), from close to its camera. Nothing
   * the next frame builds on moves: LODs keep the level the main camera gave them, no draw batch is merged or uploaded
   * for it (what isn't yet stays out), and what is small in it is left out.
   */
  glance(small: number, render: () => void) {
    this.small = small;
    try { render(); } finally { this.end(); this.small = 0; }
  }

  private begin(camera: THREE.Camera) {
    if (!this.on || this.bypass || this.full || !this.roots.length) return;
    this.full = this.scene.children;
    this.camera = camera;
    if (this.small) {
      for (const r of this.roots) for (const p of r.parents) { this.saved.push(p.children); p.children = NONE; }
      this.look(camera);
      return;
    }
    this.frame++;
    this.budget = this.dry ? 0 : MERGE_MS;
    this.stats.singles = 0;
    for (const b of this.loose) if (b.settle()) this.loose.delete(b);
    for (const r of this.roots) {
      if (r.dirty) this.collect(r);
      else if (this.stale) { this.measure(r); this.group(r); }
      for (const p of r.parents) { this.saved.push(p.children); p.children = NONE; }
    }
    if (!this.stale) this.recheck();
    this.stale = false;
    this.look(camera);
    this.levels(camera);
    if (this.warming && this.batching && !this.dry) this.warm();
  }

  private readonly boxes = new WeakMap<THREE.Object3D, THREE.Box3 | null>();
  /** does the world box of a (frozen) object touch the planes P? */
  private boxIn(o: THREE.Object3D): boolean {
    let b = this.boxes.get(o);
    if (b === undefined) {
      const m = o as THREE.InstancedMesh, g = m.geometry;
      const own = m.isInstancedMesh ? m.boundingBox : g.boundingBox;
      if (!own && !m.isInstancedMesh && (g.attributes.position as THREE.BufferAttribute).array) {
        if (performance.now() > this.boxUntil) return true; // the rest in the next looks
        g.computeBoundingBox();
      }
      const from = own ?? (m.isInstancedMesh ? null : g.boundingBox);
      this.boxes.set(o, b = from ? from.clone().applyMatrix4(o.matrixWorld) : null);
    }
    if (!b) return true;
    const { min, max } = b;
    for (let p = 0; p < 24; p += 4) {
      if (P[p] * (P[p] > 0 ? max.x : min.x) + P[p + 1] * (P[p + 1] > 0 ? max.y : min.y) + P[p + 2] * (P[p + 2] > 0 ? max.z : min.z) + P[p + 3] < 0) return false;
    }
    return true;
  }
  private boxUntil = 0;

  private look(camera: THREE.Camera) {
    this.boxUntil = performance.now() + 0.5;
    this.eye.setFromMatrixPosition(camera.matrixWorld);
    _m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    _frustum.setFromProjectionMatrix(_m, camera.coordinateSystem, (camera as unknown as { reversedDepth?: boolean }).reversedDepth);
    this.select(_frustum, false, 0);
  }

  /** Merge b within what is left of this frame's budget; false when it needs more frames. */
  private merged(b: DrawBatch): boolean {
    if (b.ready) return true;
    if (this.budget <= 0) return false;
    const t = performance.now(), done = b.warm(t + this.budget);
    this.budget -= performance.now() - t;
    return done && b.ready;
  }

  /**
   * Turning round or taking off must not merge and upload a whole district in one frame: the batches are merged before
   * they are seen, a share per frame, the nearest to where the camera is going first. One is uploaded per frame, by an
   * empty draw in this camera pass.
   */
  private warm() {
    if (!this.warmed) {
      if (this.idle-- > 0) return;
      let best = Infinity, waiting = 0;
      for (const b of this.batches) {
        if (!b.waiting || !reachable(b.members[0])) continue;
        const d = Math.min(b.distance(this.eye), b.distance(this.ahead));
        if (d > b.reach + LEVEL_MARGIN) continue;
        waiting++;
        if (d < best) { best = d; this.warmed = b; }
      }
      this.stats.waiting = waiting;
      if (!this.warmed) { this.idle = WARM_IDLE; return; }
    }
    if (!this.merged(this.warmed)) { if (!this.warmed.waiting) this.warmed = null; return; }
    const m = this.warmed.touch();
    this.warmed = null;
    if (m) this.list.push(m);
  }

  /** a batch's members of this pass as separate draws, until it is merged */
  private apart(b: DrawBatch, pass: number, out: THREE.Object3D[]) {
    const n = out.length;
    b.singles(pass, out);
    this.stats.singles += out.length - n;
    this.loose.add(b);
  }

  /**
   * Levels of what the camera doesn't see: it may still cast a shadow into view, and the cached shadow tiles
   * (shadowCascades.ts) ask for casters without a walk. A share of them per frame, all of them after a jump.
   */
  private levels(camera: THREE.Camera) {
    const jump = this.eye.distanceToSquared(this.lastEye) > JUMP * JUMP, every = jump ? 1 : LEVEL_FRAMES, frame = this.frame;
    this.ahead.copy(this.eye);
    if (!jump) this.ahead.addScaledVector(this.eye, AHEAD).addScaledVector(this.lastEye, -AHEAD);
    this.lastEye.copy(this.eye);
    for (const r of this.roots) {
      for (let k = frame % every; k < r.lods.length; k += every) {
        const u = r.lods[k], lod = r.nodes[u] as THREE.LOD;
        if (r.stamp[u] === frame || !lod.autoUpdate || !lod.layers.test(camera.layers) || !shown(lod, this.scene)) continue;
        r.stamp[u] = frame;
        lod.update(camera);
      }
    }
  }

  /** The visible objects outside the static roots, in scene order (all lights are among them). */
  traverseMoving(f: (o: THREE.Object3D) => void) {
    for (const c of this.full ?? this.scene.children) if (!this.byRoot.has(c)) c.traverseVisible(f);
  }

  /** Can `o` only be drawn as part of its batch (its own CPU arrays are gone)? */
  mergedOnly(o: THREE.Object3D) { return this.batchOf.get(o)?.[0].sole ?? false; }

  /** Shadow tiles (ShadowCascades.pack): the merged draws in place of the batched ones of these casters. Drawn at once. */
  pack(casters: THREE.Object3D[]): THREE.Object3D[] {
    if (!this.batches.length) return casters;
    const out: THREE.Object3D[] = [];
    for (const b of this.batches) b.begin(1);
    for (const o of casters) {
      const hit = this.batchOf.get(o);
      if (hit && (this.batching || hit[0].sole) && !hit[0].off) hit[0].push(1, hit[1], 0);
      else out.push(o);
    }
    for (const b of this.batches) {
      if (b.shows(1) && !this.merged(b)) { this.apart(b, 1, out); continue; }
      const m = b.end(1);
      if (m) out.push(m);
    }
    return out;
  }

  /** Put the scene graph back (also called by the pipeline when a render throws). */
  end() {
    if (!this.full) return;
    this.scene.children = this.full;
    this.full = null;
    let k = 0;
    for (const r of this.roots) for (const p of r.parents) p.children = this.saved[k++];
    this.saved.length = 0;
    this.list.length = 0;
  }

  /** scene.children = what the next walk may draw: the leaves touching `f` (casters only for a shadow walk) and the rest */
  private select(f: THREE.Frustum, casters: boolean, pass: number) {
    const out = this.list, all = this.full!, merge = this.batching, camera = this.camera, frame = this.frame;
    out.length = 0;
    for (let p = 0; p < 6; p++) {
      const { normal: n, constant } = f.planes[p];
      P[p * 4] = n.x; P[p * 4 + 1] = n.y; P[p * 4 + 2] = n.z; P[p * 4 + 3] = constant;
    }
    for (const b of this.batches) b.begin(pass);
    const ex = this.eye.x, ey = this.eye.y, ez = this.eye.z;
    const small = this.small, small2 = small * small;
    /** too small to see in a glance */
    const tiny = (a: Float32Array, k: number) => {
      const dx = a[k] - ex, dy = a[k + 1] - ey, dz = a[k + 2] - ez;
      return a[k + 3] * a[k + 3] < small2 * (dx * dx + dy * dy + dz * dz);
    };
    const depthFirst = !casters && !small && this.depthSize < Infinity && !this.scene.overrideMaterial, size2 = this.depthSize * this.depthSize;
    for (let c = 0; c < all.length; c++) {
      const r = this.byRoot.get(all[c]);
      if (!r) { out.push(all[c]); continue; }
      if (!r.root.visible) continue;
      const { nodes, parent, bounds, uflags, next, first, stamp, leaves, spheres, flags, batch, seen, member, cells, cellBounds, cellFlags } = r;
      for (let g = 0; g < cells.length; g++) {
        const cf = cellFlags[g];
        if (casters && !(cf & CASTERS)) continue;
        const ct = test(cellBounds, g * 4);
        if (!ct && !(cf & UNCULLED)) continue;
        const list = cells[g];
        for (let t = 0; t < list.length; t++) for (let u = list[t], end = next[u]; u < end;) {
          const uf = uflags[u];
          const ut = casters && !(uf & CASTERS) ? 0 : ct === 2 ? 2 : test(bounds, u * 4) || (uf & UNCULLED ? 1 : 0);
          if (!ut || !shown(nodes[u], parent[u])) { u = next[u]; continue; }
          if (small && !(uf & UNCULLED) && tiny(bounds, u * 4)) { u = next[u]; continue; }
          if ((uf & LOD) && stamp[u] !== frame && !small) {
            stamp[u] = frame;
            const lod = nodes[u] as THREE.LOD;
            if (lod.autoUpdate && lod.layers.test(camera.layers)) lod.update(camera);
          }
          const l1 = first[u + 1], sure = ut === 2 || l1 - first[u] === 1;
          for (let l = first[u]; l < l1; l++) {
            const fl = flags[l], k = l * 4;
            if (casters && !(fl & CASTERS)) continue;
            if (!sure && !(fl & UNCULLED) && !test(spheres, k)) continue;
            const o = leaves[l];
            if (small && !(fl & UNCULLED) && (tiny(spheres, k) || (spheres[k + 3] > BOXED && !this.boxIn(o)))) continue;
            if (seen[l] < frame * 2) seen[l] = frame * 2 + (shown(o, nodes[u]) && (o as THREE.InstancedMesh).count !== 0 ? 1 : 0);
            if (seen[l] === frame * 2) continue;
            const b = batch[l];
            if (!b || !((merge && !b.off) || b.sole)) {
              out.push(o);
              if (depthFirst && drawsDepthFirst(o)) {
                const dx = spheres[k] - ex, dy = spheres[k + 1] - ey, dz = spheres[k + 2] - ez, r2 = spheres[k + 3] * spheres[k + 3];
                if (r2 >= size2 * (dx * dx + dy * dy + dz * dz) && (this.dry || this.drawable(o.material as THREE.Material))) out.push(depthTwin(o));
              }
              continue;
            }
            if (casters && !o.intersectsFrustum(f)) continue; // the shadow policy (C2) patches this test per mesh
            const dx = spheres[k] - ex, dy = spheres[k + 1] - ey, dz = spheres[k + 2] - ez;
            b.push(pass, member[l], pass ? 0 : Math.sqrt(dx * dx + dy * dy + dz * dz) - spheres[k + 3]);
          }
          u++;
        }
      }
      for (const o of r.atoms) if (shown(o, this.scene)) out.push(o);
    }
    for (const b of this.batches) {
      if (small && b.waiting) continue;
      if (!this.dry && b.shows(pass) && !this.merged(b)) { this.apart(b, pass, out); continue; }
      const m = b.end(pass, this.dry);
      if (m) out.push(m);
    }
    if (small) this.stats.glance = out.length; else this.stats.kept[pass] = out.length;
    this.scene.children = out;
  }
}
