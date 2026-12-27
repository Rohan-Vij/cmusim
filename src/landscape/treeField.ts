import * as THREE from 'three';
import { bareSegments, hazeColour, hazeShellGeometry, SEG } from './bareTrees';
import { rearView } from '../render/rearView';
import { impostorGeometry, impostorMaterial, impostorUniforms } from './impostors';
import { crownDepthMaterial, crownMaterial, hazeMaterial, treeUniforms, woodDepthMaterial, woodMaterial } from './treeMaterials';
import type { Archetype, TreeItem, TreeSet } from './trees';

/**
 * Draws every tree of the map in about twenty calls, whatever the view (its own chunk: src/landscape.ts).
 *
 * Near trees (closer than TREE_QUALITY.lod2) are PACKED: each part of a tree (leafy crown, thinned crown, conifer crown,
 * trunk + limbs, finer branches, tertiary twigs, twig haze) is one InstancedMesh whose instances are the trees of that
 * part in range and in view, copied in nearest cell first as the camera moves. Archetypes share one draw because the
 * vertex shader pulls their shape from a texture row (src/landscape/treeMaterials.ts). Levels switch per tree, not per
 * cell, and none of them pops:
 *   - tertiary twigs narrow to nothing before their distance ends
 *   - a crown keeps its real shape all the way and morphs to the impostor's ellipsoid just before lod2
 *   - the impostor cards then dither in over `fade` m while the 3D tree still draws under them
 * Far trees are impostor cards (src/landscape/impostors.ts), one static InstancedMesh per FAR_BLOCK m block; the card
 * shader drops the trees nearer than lod2 itself, so nothing is rebuilt or swapped as the camera moves.
 * Shadow casters are separate meshes on layer 3 (contract C2, seen by the sun only): 20-triangle versions of the crown's
 * own leaf blobs, the trunk and limbs, and, near cascade only, a leaf-off tree's finer branches. Each cascade tile gets
 * exactly the trees inside its frustum, packed when (and only when) three asks whether the caster is in it, so a cached
 * tile costs nothing. Trees cast as far as they are drawn in 3D (lod2 + fade), plus what the camera may
 * move while src/render/shadowCascades.ts keeps a cached tile (C2, self-packing casters).
 * Low draws solid crowns instead (src/landscape/treeLow.ts), packed the same way through addSets().
 */
export interface TreeQuality {
  /** camera distance (m, to the crown's centre) where the impostor cards take over */
  lod2: number;
  /** metres past lod2 over which the cards dither in while the 3D tree still draws */
  fade: number;
  /** distance (m) by which the tertiary twigs of leaf-off trees are gone */
  twigs: number;
  /** distance (m) to which the finer branches inside leafy crowns draw (leaf-off and thinned trees: to lod2) */
  inner: number;
}
/** read as TREE_QUALITY[q] ?? TREE_QUALITY.high. Distances are per tree (the old ones were per 64 m cell,
 * so they reached up to 90 m further than they said) */
export const TREE_QUALITY: Record<string, TreeQuality> = {
  low: { lod2: 110, fade: 15, twigs: 0, inner: 0 },
  medium: { lod2: 125, fade: 20, twigs: 55, inner: 30 },
  high: { lod2: 220, fade: 25, twigs: 85, inner: 50 },
  ultra: { lod2: 320, fade: 30, twigs: 120, inner: 70 },
};
const treeQuality = (q: string) => TREE_QUALITY[q] ?? TREE_QUALITY.high;

const FAR_BLOCK = 512;
/** metres / radians the camera may move before the packed instances are chosen again (the view test is padded for both) */
const MOVE = 1.5;
const TURN = 0.07;
/** a crown this leafy draws (and casts) without the leaf-gap discard */
export const FULL_LEAF = 0.95;

/** segment slots of a tree: trunk, then limbs, then finer branches */
const LIMBS = 14;
const FINE = 66;
/** corners of the prisms: trunk / limb / finer branch / tertiary twig */
const SIDES = { trunk: 8, limb: 5, fine: 4, twig: 3 };
/** finer branches further than this (m) are flat strips turned to the camera (a few pixels wide by then) */
const RIBBON_FROM = 40;

interface Cell { box: THREE.Box3; trees: Int32Array; d: number }
interface Part {
  /** nearer trees (m) are another part's */
  from: number;
  im: THREE.InstancedMesh;
  /** per tree: 1 = this part draws it */
  has: Uint8Array;
  /** draw distance (m); Infinity = the 3D range (lod2 + fade) */
  range: () => number;
  matrix: Float32Array; // 16 per tree
  colour: Float32Array; // 3 per tree
  /** per-tree extra instance attribute (aTree: leaf density, texture row), itemSize values per tree */
  extra: Float32Array;
  extraAttr: THREE.InstancedBufferAttribute;
  n: number;
  /** packed instance -> tree index */
  ids: Int32Array;
  mode: 'full' | 'low';
}

/** a leaf-off tree's finer branches cast this near (m); further away they are thinner than a shadow texel's blur */
const FINE_CAST = 90;
/** share of a cached tile's half-width the camera may move before the tile is redrawn (SLACK in render/shadowCascades.ts):
 * its casters reach further by as much, at most TILE_SLACK_MAX m */
const TILE_SLACK = 0.1;
const TILE_SLACK_MAX = 60;
/** cascade tiles the casters can serve in one frame (the sun has two) */
const TILES = 3;
interface Tile { frustum: THREE.Frustum; slot: number; version: number; used: number; n: number; close: number; ids: Int32Array; planes: Float64Array }

const float4 = (data: Float32Array, w: number, h: number) => {
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.FloatType);
  t.needsUpdate = true;
  return t;
};

/** prisms for segment slots `from`..`to` (attribute aSeg = slot, ring, cos, sin), `sides(slot)` corners each */
function prismGeometry(from: number, to: number, sides: (slot: number) => number) {
  const seg: number[] = [], idx: number[] = [];
  for (let s = from; s < to; s++) {
    const n = sides(s), base = seg.length / 4;
    for (let k = 0; k < 2; k++) for (let j = 0; j < n; j++) {
      const a = (j / n) * Math.PI * 2;
      seg.push(s, k, Math.cos(a), Math.sin(a));
    }
    for (let j = 0; j < n; j++) {
      const a = base + j, b = base + ((j + 1) % n), c = a + n, e = b + n;
      idx.push(a, b, c, b, e, c);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('aSeg', new THREE.Float32BufferAttribute(seg, 4));
  // never read by the shader; three wants a position (its bounds: the unit tree)
  const p = new Float32Array((seg.length / 4) * 3);
  for (let i = 0; i < seg.length / 4; i++) p.set([seg[i * 4 + 2], seg[i * 4 + 1], seg[i * 4 + 3]], i * 3);
  g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  g.setIndex(idx);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 1.25);
  return withNormal(g);
}

/** the segments as flat strips, 2 triangles each (src/landscape/treeMaterials.ts turns them) */
function ribbonGeometry(from: number, to: number) {
  const seg: number[] = [], idx: number[] = [], pos: number[] = [];
  for (let s = from; s < to; s++) {
    const a = seg.length / 4;
    for (let k = 0; k < 2; k++) for (const c of [-1, 1]) { seg.push(s, k, c, 0); pos.push(c, k, 0); }
    idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('aSeg', new THREE.Float32BufferAttribute(seg, 4));
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 1.25);
  return withNormal(g);
}

/**
 * Pulled geometry needs a `normal` attribute although the shaders read theirs from the textures: without one three
 * compiles the material FLAT_SHADED and round crowns turn into cut stone.
 */
function withNormal(g: THREE.BufferGeometry) {
  const n = g.getAttribute('position').count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) a[i * 3 + 1] = 1;
  return g.setAttribute('normal', new THREE.BufferAttribute(a, 3));
}

/** a geometry sharing src's attributes and index */
function share(src: THREE.BufferGeometry, index = src.index) {
  const g = new THREE.BufferGeometry();
  g.setIndex(index);
  for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a);
  g.boundingSphere = src.boundingSphere?.clone() ?? null;
  return g;
}

/** Shapes of the archetypes in use as texture rows (two per archetype: positions + AO, normals; last column: crown box). */
function crownTexture(list: Archetype[]) {
  const verts = Math.max(...list.map((a) => a.crown.getAttribute('position').count));
  const W = verts + 1, data = new Float32Array(W * list.length * 2 * 4);
  let index = list[0].crown.index!;
  const c = new THREE.Vector3(), h = new THREE.Vector3(), q = new THREE.Quaternion();
  list.forEach((a, r) => {
    const p = a.crown.getAttribute('position'), n = a.crown.getAttribute('normal'), col = a.crown.getAttribute('color');
    if (a.crown.index!.count > index.count) index = a.crown.index!;
    a.fitCrown.decompose(c, q, h);
    for (let i = 0; i < verts; i++) {
      const o = (r * 2 * W + i) * 4, o2 = o + W * 4;
      if (i < p.count) {
        data.set([p.getX(i), p.getY(i), p.getZ(i), col.getX(i)], o);
        data.set([n.getX(i), n.getY(i), n.getZ(i)], o2);
      } else { data.set([c.x, c.y, c.z, 1], o); data.set([0, 1, 0], o2); }
    }
    data.set([c.x, c.y, c.z], (r * 2 * W + verts) * 4);
    data.set([h.x, h.y, h.z], ((r * 2 + 1) * W + verts) * 4);
  });
  // the raycaster and three see the first archetype with the full index
  const pos = new Float32Array(verts * 3);
  for (let i = 0; i < verts; i++) pos.set(data.subarray(i * 4, i * 4 + 3), i * 3);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(index);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.6, 0), 1.3);
  return { tex: float4(data, W, list.length * 2), geo: withNormal(g) };
}

/**
 * Casters of the broadleaf crowns: each leaf blob as its 12 original icosahedron corners (20 triangles, not 80), pushed out
 * from the blob's middle by INFLATE so the flat faces average the round blob's radius: the same outline on the ground, and
 * no faceted shadow edge where the crown turns away from the sun.
 */
const INFLATE = 1.17;
function casterTexture(list: Archetype[]) {
  const ico = new THREE.IcosahedronGeometry(1, 0).getAttribute('position'), fine = blobTopology(), V = fine.length / 3;
  const corner: number[] = [], one: number[] = [];
  for (let i = 0; i < ico.count; i++) {
    let b = 0, bd = Infinity;
    for (let k = 0; k < V; k++) { const d = (fine[k * 3] - ico.getX(i)) ** 2 + (fine[k * 3 + 1] - ico.getY(i)) ** 2 + (fine[k * 3 + 2] - ico.getZ(i)) ** 2; if (d < bd) { bd = d; b = k; } }
    if (!corner.includes(b)) corner.push(b);
    one.push(corner.indexOf(b));
  }
  const blobs = list.map((a) => a.crown.getAttribute('position').count / V), B = Math.max(...blobs), C = corner.length, W = B * C;
  const data = new Float32Array(W * list.length * 2 * 4), idx: number[] = [];
  list.forEach((a, r) => {
    const p = a.crown.getAttribute('position');
    for (let b = 0; b < blobs[r]; b++) {
      const m = new THREE.Vector3();
      for (let k = 0; k < V; k++) m.add(_v.fromBufferAttribute(p, b * V + k));
      m.divideScalar(V);
      corner.forEach((k, j) => {
        _v.fromBufferAttribute(p, b * V + k).sub(m).multiplyScalar(INFLATE).add(m);
        data.set([_v.x, _v.y, _v.z], (r * 2 * W + b * C + j) * 4);
      });
    }
  });
  for (let b = 0; b < B; b++) for (const i of one) idx.push(b * C + i);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(W * 3), 3));
  g.setIndex(idx);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.6, 0), 1.4);
  return { tex: float4(data, W, list.length * 2), geo: g };
}
/** corner positions of a leaf blob before displacement, in the welded order of trees.ts blobGeo (first use of each corner) */
function blobTopology() {
  const p = new THREE.IcosahedronGeometry(1, 1).getAttribute('position');
  const seen = new Set<string>(), out: number[] = [];
  for (let i = 0; i < p.count; i++) {
    const k = [p.getX(i), p.getY(i), p.getZ(i)].map((v) => Math.round(v * 1e4)).join();
    if (!seen.has(k)) { seen.add(k); out.push(p.getX(i), p.getY(i), p.getZ(i)); }
  }
  return out;
}

const _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _m = new THREE.Matrix4();
const _planes = new THREE.Frustum();

/** Extends THREE.LOD (without levels) so the renderer calls update(camera) in its scene walk, before the shadow passes. */
export class TreeField extends THREE.LOD {
  private readonly items: TreeItem[] = [];
  private readonly cells: Cell[] = [];
  /** per tree: crown centre (what the impostor cards measure their distance to) and a sphere round the whole tree */
  private readonly centre: Float32Array;
  private readonly sphere: Float32Array;
  /** trees another layer stands in for (low's canopy shells) */
  private readonly hidden: Uint8Array;
  private readonly parts: Part[] = [];
  private readonly casters: THREE.InstancedMesh[] = [];
  private readonly tiles: Tile[] = [];
  private asked = 0;
  private readonly far: THREE.InstancedMesh[] = [];
  private readonly baseMatrix: Float32Array;
  private readonly baseColour: Float32Array;
  private q: TreeQuality;
  mode: 'full' | 'low' = 'full';
  private warming = false;
  private dirty = true;
  private readonly lastPos = new THREE.Vector3(1e9, 0, 0);
  private readonly lastQuat = new THREE.Quaternion();
  private lastProj = 0;
  private readonly order: Cell[] = [];

  constructor(private readonly set: TreeSet, quality: string) {
    super();
    this.name = 'trees:field';
    this.matrixAutoUpdate = false;
    this.q = treeQuality(quality);
    rearView.hooks.push(() => this.asCards());
    const inner = set.inner;
    for (const key of [...inner.cells.keys()].sort()) {
      const list = inner.cells.get(key)!;
      const ids = new Int32Array(list.length);
      list.forEach((it, i) => { ids[i] = this.items.length; this.items.push(it); });
      this.cells.push({ box: new THREE.Box3(), trees: ids, d: 0 });
    }
    const N = this.items.length;
    this.centre = new Float32Array(N * 3);
    this.sphere = new Float32Array(N * 4);
    this.hidden = new Uint8Array(N);
    this.baseMatrix = new Float32Array(N * 16);
    this.baseColour = new Float32Array(N * 3);
    this.items.forEach((it, i) => {
      const a = inner.arch(it.arch), e = it.m.elements;
      this.baseMatrix.set(e, i * 16);
      this.baseColour.set([it.colour.r, it.colour.g, it.colour.b], i * 3);
      _v.setFromMatrixPosition(a.fitCrown).applyMatrix4(it.m);
      this.centre.set([_v.x, _v.y, _v.z], i * 3);
      const r = Math.max(Math.hypot(e[0], e[2]), Math.hypot(e[8], e[10])) * 1.2, h = e[5];
      this.sphere.set([e[12], e[13] + h / 2, e[14], Math.hypot(r, h * 0.55) + 0.6], i * 4);
    });
    for (const c of this.cells) for (const i of c.trees) {
      const [x, y, z, r] = this.sphere.subarray(i * 4, i * 4 + 4);
      c.box.expandByPoint(_v.set(x - r, y - r, z - r)).expandByPoint(_v.set(x + r, y + r, z + r));
    }
    this.buildFull();
    this.buildFar();
    this.setQuality(quality);
    addEventListener('cmusim:warmup', (e) => {
      this.warming = (e as CustomEvent<{ phase?: string }>).detail?.phase === 'begin';
      this.dirty = true;
      if (this.warming) for (const m of [...this.parts.map((p) => p.im), ...this.far, ...this.casters]) m.visible = true;
      else this.applyMode();
    });
  }

  /** the car's mirror looks where no 3D tree is packed: there the cards draw them all, from close by on */
  private asCards() {
    const fade = impostorUniforms.uImpFade.value, x = fade.x, y = fade.y, shown = this.parts.filter((p) => p.im.visible);
    fade.set(5, 3);
    for (const p of shown) p.im.visible = false;
    return () => { fade.set(x, y); for (const p of shown) p.im.visible = true; };
  }

  // ------------------------------------------------------------------ parts
  /** one packed mesh; `per` gives a tree's matrix / colour / extra values (null: the part does not draw this tree) */
  addPart(name: string, geo: THREE.BufferGeometry, mat: THREE.Material, extraName: string, extraSize: number, mode: 'full' | 'low', range: () => number,
    per: (it: TreeItem, i: number) => { m?: THREE.Matrix4; c?: THREE.Color; x: number[] } | null, pick: boolean): Part | null {
    const N = this.items.length;
    const has = new Uint8Array(N), extra = new Float32Array(N * extraSize);
    let matrix = this.baseMatrix, colour = this.baseColour, count = 0;
    this.items.forEach((it, i) => {
      const r = per(it, i);
      if (!r) return;
      has[i] = 1;
      count++;
      extra.set(r.x, i * extraSize);
      if (r.m) { if (matrix === this.baseMatrix) matrix = new Float32Array(N * 16); matrix.set(r.m.elements, i * 16); }
      if (r.c) { if (colour === this.baseColour) colour = new Float32Array(N * 3); colour.set([r.c.r, r.c.g, r.c.b], i * 3); }
    });
    if (!count) return null;
    const g = share(geo);
    const extraAttr = new THREE.InstancedBufferAttribute(new Float32Array(count * extraSize), extraSize).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    g.setAttribute(extraName, extraAttr);
    const im = new THREE.InstancedMesh(g, mat, count);
    im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(count * 3), 3).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    im.name = `trees:${name}`;
    im.count = 0;
    im.frustumCulled = false; // its instances are the ones in view
    im.castShadow = false;
    im.receiveShadow = true;
    im.matrixAutoUpdate = false;
    im.onBeforeRender = pixelScale;
    const part: Part = { im, has, range, matrix, colour, extra, extraAttr, n: 0, ids: new Int32Array(count), mode, from: 0 };
    if (pick) {
      // tree id and rendered species per packed instance (feedback picking, on demand)
      Object.defineProperties(im.userData, {
        treeIds: { enumerable: false, get: () => Array.from(part.ids.subarray(0, part.n), (i) => this.items[i].t.id) },
        treeSpecies: { enumerable: false, get: () => Array.from(part.ids.subarray(0, part.n), (i) => this.items[i].sp) },
      });
      im.raycast = (rc, hits) => this.raycastPart(part, rc, hits);
    } else im.raycast = () => {};
    this.parts.push(part);
    this.add(im);
    im.updateMatrixWorld(true);
    return part;
  }

  /** the crown box as an ellipsoid (the drawn shape lives in a texture, out of the raycaster's reach) or the trunk */
  private raycastPart(part: Part, rc: THREE.Raycaster, hits: THREE.Intersection[]) {
    const ray = new THREE.Ray(), ball = new THREE.Sphere(), p = new THREE.Vector3(), seg = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3();
    for (let k = 0; k < part.n; k++) {
      const it = this.items[part.ids[k]];
      _m.multiplyMatrices(it.m, this.set.inner.arch(it.arch).fitCrown).invert();
      ray.copy(rc.ray).applyMatrix4(_m);
      let hit = ray.intersectSphere(ball.set(p.set(0, 0, 0), 0.95), p) ? p.clone().applyMatrix4(_m.invert()) : null;
      if (!hit) {
        const e = it.m.elements, r = Math.max(0.08 * Math.hypot(e[0], e[2]), 0.15);
        if (rc.ray.distanceSqToSegment(a.set(e[12], e[13], e[14]), b.set(e[12], e[13] + e[5] * 0.5, e[14]), seg) < r * r) hit = seg.clone();
      }
      if (!hit) continue;
      const distance = hit.distanceTo(rc.ray.origin);
      if (distance >= rc.near && distance <= rc.far) hits.push({ distance, point: hit, object: part.im, instanceId: k });
    }
  }

  private buildFull() {
    const inner = this.set.inner;
    const keys = [...new Set(this.items.map((it) => it.arch))].sort();
    const broad = keys.filter((k) => !inner.arch(k).conifer), conif = keys.filter((k) => inner.arch(k).conifer);
    const d3 = () => Infinity;

    // ---- crowns: broadleaf (leafy, thinned) and conifers
    const cast: { mesh: THREE.BufferGeometry; depth: THREE.Material; pick: (it: TreeItem) => number; near: boolean; tag: string }[] = [];
    for (const [tag, list] of [['broad', broad], ['conifer', conif]] as const) {
      if (!list.length) continue;
      const { tex, geo } = crownTexture(list.map((k) => inner.arch(k)));
      const row = new Map(list.map((k, i) => [k, i]));
      const mine = (it: TreeItem, thin: boolean) => row.has(it.arch) && inner.hasCrown(it) && it.leaf < FULL_LEAF === thin;
      const solid = tag === 'broad' ? casterTexture(list.map((k) => inner.arch(k))) : { tex, geo };
      for (const thin of [false, true]) {
        if (!this.items.some((it) => mine(it, thin))) continue;
        this.addPart(`crown:${tag}${thin ? ':thin' : ''}`, geo, crownMaterial(tex, thin), 'aTree', 2, 'full', d3,
          (it) => (mine(it, thin) ? { x: [it.leaf, row.get(it.arch)!] } : null), true);
        cast.push({ mesh: solid.geo, depth: crownDepthMaterial(solid.tex, thin), pick: (it) => (mine(it, thin) ? row.get(it.arch)! : -1), near: false, tag: `crown:${tag}${thin ? ':thin' : ''}` });
      }
    }

    // ---- wood: rows of trunk + limbs + finer branches per archetype, leafy and leaf-off; tertiary twigs apart
    const rows = new Map<string, number>();
    const woodRow = (it: TreeItem) => `${inner.isBare(it) ? 'b' : 'l'}|${it.arch}`;
    for (const it of this.items) { const k = woodRow(it); if (!rows.has(k)) rows.set(k, rows.size); }
    const bareRows = new Map<string, number>(), twigLists: number[][] = [];
    const W = (LIMBS + 1 + FINE) * 3, wood = new Float32Array(W * rows.size * 4);
    for (const [key, r] of rows) {
      const [state, arch] = key.split('|');
      const a = inner.arch(arch), tr = a.trunkR;
      const limbs: number[] = [], fine: number[] = [];
      for (let i = 0; i < a.strands.length; i += 8) {
        const s = a.strands.slice(i, i + 8), thinSeg = s[6] <= tr * 0.17;
        if (thinSeg && state === 'b') continue; // a leaf-off tree grows its own finer branches
        const sg = [s[0], s[1], s[2], s[6], s[3], s[4], s[5], s[7], thinSeg ? 1 : 0, 0, thinSeg ? 0.27 : 0, 0];
        (limbs.length < (LIMBS + 1) * SEG && !thinSeg ? limbs : fine).push(...sg);
      }
      if (state === 'b' && a.bareSrc) {
        const b = bareSegments(a.bareSrc);
        fine.push(...b.secondaries);
        bareRows.set(arch, twigLists.length);
        twigLists.push(b.twigs);
      }
      wood.set(limbs, r * W * 4);
      wood.set(fine.slice(0, FINE * SEG), (r * W + (LIMBS + 1) * 3) * 4);
    }
    const woodTex = float4(wood, W, rows.size);
    const sides = (s: number) => (s === 0 ? SIDES.trunk : s <= LIMBS ? SIDES.limb : SIDES.fine);
    const limbGeo = prismGeometry(0, LIMBS + 1, sides), fineGeo = prismGeometry(LIMBS + 1, LIMBS + 1 + FINE, sides);
    const wmat = woodMaterial(woodTex);
    const thinned = (it: TreeItem) => inner.isBare(it) || (it.leaf < FULL_LEAF && !inner.arch(it.arch).conifer);
    const wx = (it: TreeItem) => ({ c: it.bark, x: [1, rows.get(woodRow(it))!] });
    this.addPart('wood:limbs', limbGeo, wmat, 'aTree', 2, 'full', d3, wx, false);
    this.addPart('wood:fine', fineGeo, wmat, 'aTree', 2, 'full', () => RIBBON_FROM - MOVE, (it) => (thinned(it) ? wx(it) : null), false);
    const strips = this.addPart('wood:fine:far', ribbonGeometry(LIMBS + 1, LIMBS + 1 + FINE), woodMaterial(woodTex, true), 'aTree', 2, 'full', d3, (it) => (thinned(it) ? wx(it) : null), false);
    if (strips) strips.from = RIBBON_FROM;
    this.addPart('wood:inner', fineGeo, wmat, 'aTree', 2, 'full', () => this.q.inner, (it) => (!thinned(it) && !inner.arch(it.arch).conifer ? wx(it) : null), false);
    const wdepth = woodDepthMaterial(woodTex);
    cast.push({ mesh: ribbonGeometry(0, LIMBS + 1), depth: wdepth, pick: (it) => (thinned(it) ? rows.get(woodRow(it))! : -1), near: false, tag: 'limbs' });
    // under full leaf only the trunk shows a shadow of its own
    cast.push({ mesh: ribbonGeometry(0, 1), depth: wdepth, pick: (it) => (thinned(it) ? -1 : rows.get(woodRow(it))!), near: false, tag: 'trunk' });
    if (twigLists.length) {
      cast.push({ mesh: ribbonGeometry(LIMBS + 1, LIMBS + 1 + FINE), depth: wdepth, pick: (it) => (inner.isBare(it) ? rows.get(woodRow(it))! : -1), near: true, tag: 'fine' });
      const tw = Math.max(...twigLists.map((l) => l.length / SEG)) * 3, data = new Float32Array(tw * twigLists.length * 4);
      twigLists.forEach((l, r) => data.set(l, r * tw * 4));
      const twigMat = woodMaterial(float4(data, tw, twigLists.length));
      this.addPart('wood:twigs', prismGeometry(0, tw / 3, () => SIDES.twig), twigMat, 'aTree', 2, 'full', () => this.q.twigs,
        (it) => (inner.isBare(it) ? { c: it.bark, x: [1, bareRows.get(it.arch)!] } : null), false);

      // ---- twig haze shells (crown-box space)
      const arches = [...bareRows.keys()];
      const shells = arches.map((k) => { const a = inner.arch(k); return hazeShellGeometry(a.bareSrc!.blobs, a.fitCrown); });
      const hw = shells[0].getAttribute('position').count, hd = new Float32Array(hw * shells.length * 8);
      shells.forEach((g, r) => {
        const p = g.getAttribute('position'), n = g.getAttribute('normal');
        for (let i = 0; i < hw; i++) {
          hd.set([p.getX(i), p.getY(i), p.getZ(i)], (r * 2 * hw + i) * 4);
          hd.set([n.getX(i), n.getY(i), n.getZ(i)], ((r * 2 + 1) * hw + i) * 4);
        }
      });
      const hg = new THREE.BufferGeometry();
      hg.setAttribute('position', shells[0].getAttribute('position'));
      hg.setIndex(shells[0].index);
      withNormal(hg);
      hg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1.8);
      this.addPart('haze', hg, hazeMaterial(float4(hd, hw, shells.length * 2)), 'aTree', 2, 'full', d3,
        (it) => (inner.isBare(it) ? { m: new THREE.Matrix4().multiplyMatrices(it.m, inner.arch(it.arch).fitCrown), c: hazeColour(it.bark), x: [1, bareRows.get(it.arch)!] } : null), true);
    }

    // ---- shadow casters: one mesh per kind and cascade tile, packed on demand (tile())
    // never drawn (only the sun sees layer 3), and not the depth material itself: the shadow pass derives that one's side
    // from this one's, so sharing the object would flip it every pass
    const standIn = new THREE.MeshDepthMaterial(), flat = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
    for (const c of cast) {
      const row = Int16Array.from(this.items, c.pick);
      const total = row.reduce((n, r) => n + (r >= 0 ? 1 : 0), 0);
      if (!total) continue;
      for (let slot = 0; slot < (c.near ? 1 : TILES); slot++) {
        const g = share(c.mesh);
        const tree = new THREE.InstancedBufferAttribute(new Float32Array(total * 2), 2).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
        g.setAttribute('aTree', tree);
        const im = new THREE.InstancedMesh(g, c.depth === wdepth ? flat : standIn, total);
        im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        im.count = 1; // for the warm-up, which draws every caster unculled
        im.name = `trees:cast:${c.tag}:${slot}`;
        im.layers.set(3);
        im.castShadow = true;
        im.receiveShadow = false;
        im.customDepthMaterial = c.depth;
        if (c.near) im.userData.shadowCascade = 'near';
        im.matrixAutoUpdate = false;
        im.raycast = () => {};
        let packed = -1, from: Tile | null = null;
        im.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); // it may hold any tree: render/sceneCull.ts leaves the test to it
        let some = false;
        im.intersectsFrustum = (f) => {
          const t = 'planes' in f ? this.tile(f) : null;
          // a near-only caster is asked about one tile (render/shadowPolicy.ts), whichever slot that got
          if (!t || (!c.near && t.slot !== slot)) return false;
          if (packed !== t.version || from !== t) {
            packed = t.version;
            from = t;
            let n = 0;
            const M = im.instanceMatrix.array, X = tree.array, B = this.baseMatrix;
            for (let k = 0, K = c.near ? t.close : t.n; k < K; k++) {
              const i = t.ids[k];
              if (row[i] < 0) continue;
              for (let e = 0; e < 16; e++) M[n * 16 + e] = B[i * 16 + e];
              X[n * 2] = this.items[i].leaf;
              X[n * 2 + 1] = row[i];
              n++;
            }
            im.count = n || 1; // an empty mesh is not asked again (render/sceneCull.ts); it is not drawn either way
            some = n > 0;
            if (n) { upload(im.instanceMatrix, n); upload(tree, n); }
          }
          return some;
        };
        this.casters.push(im);
        this.add(im);
        im.updateMatrixWorld(true);
      }
    }
  }

  /** the trees inside a cascade tile's frustum (three keeps one Frustum object per tile), found again when it moves */
  private tile(f: THREE.Frustum): Tile {
    let t = this.tiles.find((v) => v.frustum === f);
    if (!t) {
      if (this.tiles.length < TILES) {
        t = { frustum: f, slot: this.tiles.length, version: 0, used: 0, n: 0, close: 0, ids: new Int32Array(this.items.length), planes: new Float64Array(24) };
        this.tiles.push(t);
      } else {
        t = this.tiles.reduce((a, b) => (b.used < a.used ? b : a)); // a new shadow map: take the slot idle the longest
        t.frustum = f;
      }
    }
    t.used = ++this.asked;
    let same = t.version > 0;
    for (let k = 0; k < 6; k++) {
      const p = f.planes[k], P = t.planes, o = k * 4;
      if (P[o] !== p.normal.x || P[o + 1] !== p.normal.y || P[o + 2] !== p.normal.z || P[o + 3] !== p.constant) {
        same = false;
        P[o] = p.normal.x; P[o + 1] = p.normal.y; P[o + 2] = p.normal.z; P[o + 3] = p.constant;
      }
    }
    if (same) return t;
    t.version++;
    t.n = t.close = 0;
    const S = this.sphere, P = t.planes, eye = this.lastPos, half = (P[3] + P[7]) / 2; // planes 0 and 1 face each other
    const reach = (this.q.lod2 + this.q.fade + Math.min(half * TILE_SLACK, TILE_SLACK_MAX)) ** 2;
    for (const c of this.cells) {
      if (c.box.distanceToPoint(eye) ** 2 > reach || !f.intersectsBox(c.box)) continue;
      for (let j = 0; j < c.trees.length; j++) {
        const i = c.trees[j], x = S[i * 4], y = S[i * 4 + 1], z = S[i * 4 + 2], r = -S[i * 4 + 3];
        const d2 = (x - eye.x) ** 2 + (y - eye.y) ** 2 + (z - eye.z) ** 2;
        let inside = d2 < reach;
        for (let k = 0; k < 24 && inside; k += 4) inside = P[k] * x + P[k + 1] * y + P[k + 2] * z + P[k + 3] > r;
        if (!inside) continue;
        // close trees first: only they cast their finer branches
        const at = d2 < FINE_CAST * FINE_CAST ? t.close++ : t.n;
        t.ids[t.n++] = t.ids[at];
        t.ids[at] = i;
      }
    }
    return t;
  }

  private blocks(size: number, want: (it: TreeItem) => boolean) {
    const out = new Map<string, number[]>();
    this.items.forEach((it, i) => {
      if (!want(it)) return;
      const key = `${Math.floor(it.t.x / size)},${Math.floor(it.t.y / size)}`;
      (out.get(key) ?? out.set(key, []).get(key)!).push(i);
    });
    return out;
  }

  private boundsOf(ids: number[]) {
    const b = new THREE.Box3();
    for (const i of ids) {
      const [x, y, z, r] = this.sphere.subarray(i * 4, i * 4 + 4);
      b.expandByPoint(_v.set(x - r, y - r, z - r)).expandByPoint(_v.set(x + r, y + r, z + r));
    }
    return b.getBoundingSphere(new THREE.Sphere());
  }

  private buildFar() {
    const inner = this.set.inner, m = new THREE.Matrix4();
    for (const [key, ids] of this.blocks(FAR_BLOCK, () => true)) {
      const leaf = new THREE.InstancedBufferAttribute(Float32Array.from(ids, (i) => this.items[i].leaf), 1);
      const im = new THREE.InstancedMesh(impostorGeometry(leaf), impostorMaterial(), ids.length);
      ids.forEach((i, k) => {
        im.setMatrixAt(k, m.multiplyMatrices(this.items[i].m, inner.arch(this.items[i].arch).fitCrown));
        im.setColorAt(k, this.items[i].colour);
      });
      im.boundingSphere = this.boundsOf(ids);
      im.name = `trees:far:${key}`;
      im.castShadow = false;
      im.receiveShadow = true;
      im.matrixAutoUpdate = false;
      im.userData.treeIds = ids.map((i) => this.items[i].t.id);
      im.userData.treeSpecies = ids.map((i) => this.items[i].sp);
      im.userData.trees = ids;
      this.far.push(im);
      this.add(im);
      im.updateMatrixWorld(true);
    }
  }

  // ------------------------------------------------------------------ state
  /** trees something else stands in for while `on` (low's canopy shells): out of the packed parts and the impostors */
  hide(ids: Set<string>, on: boolean) {
    const m = new THREE.Matrix4(), away = new THREE.Matrix4().makeTranslation(0, -1e4, 0), inner = this.set.inner;
    this.items.forEach((it, i) => { this.hidden[i] = on && ids.has(it.t.id) ? 1 : 0; });
    for (const im of this.far) {
      (im.userData.trees as number[]).forEach((i, k) => {
        if (!ids.has(this.items[i].t.id)) return;
        im.setMatrixAt(k, on ? away : m.multiplyMatrices(this.items[i].m, inner.arch(this.items[i].arch).fitCrown));
        im.instanceMatrix.needsUpdate = true;
      });
    }
    this.dirty = true;
  }

  setQuality(quality: string) {
    const q = (this.q = treeQuality(quality));
    impostorUniforms.uImpFade.value.set(q.lod2, q.fade);
    treeUniforms.uTwigFar.value.set(q.twigs * 0.6, Math.max(q.twigs, 1));
    treeUniforms.uMorph.value.set(q.lod2 * 0.82, q.lod2);
    this.applyMode();
  }

  setMode(mode: 'full' | 'low') {
    this.mode = mode;
    this.applyMode();
  }

  private applyMode() {
    this.dirty = true;
    for (const t of this.tiles) t.planes.fill(NaN); // the reach may have changed: pack again when next asked
    if (this.warming) return;
    for (const p of this.parts) if (p.mode !== this.mode) { p.im.visible = false; p.im.count = p.n = 0; }
    for (const c of this.casters) c.visible = this.mode === 'full';
  }

  // ------------------------------------------------------------------ per frame
  override update(camera: THREE.Camera) {
    const cam = camera as THREE.PerspectiveCamera;
    if (this.warming || !cam.isPerspectiveCamera) return;
    camera.matrixWorld.decompose(_v, _q, _s);
    const proj = cam.projectionMatrix.elements[0] * 1000 + cam.projectionMatrix.elements[5];
    if (!this.dirty && proj === this.lastProj && _v.distanceToSquared(this.lastPos) < MOVE * MOVE && _q.angleTo(this.lastQuat) < TURN) return;
    this.dirty = false;
    this.lastProj = proj;
    this.lastPos.copy(_v);
    this.lastQuat.copy(_q);
    this.pack(cam, _v.x, _v.y, _v.z);
  }

  private pack(cam: THREE.PerspectiveCamera, x: number, y: number, z: number) {
    const reach = this.q.lod2 + this.q.fade + MOVE;
    const planes = _planes.setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)).planes;
    const { centre, sphere, hidden, parts, order, mode } = this;
    order.length = 0;
    for (const c of this.cells) {
      c.d = c.box.distanceToPoint(this.lastPos);
      if (c.d < reach) order.push(c);
    }
    order.sort(byDistance); // nearest first: near crowns hide far ones before those are shaded
    for (const p of parts) p.n = 0;
    for (const c of order) {
      const trees = c.trees;
      for (let j = 0; j < trees.length; j++) {
        const i = trees[j];
        if (hidden[i]) continue;
        const dx = centre[i * 3] - x, dy = centre[i * 3 + 1] - y, dz = centre[i * 3 + 2] - z;
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz);
        if (d > reach) continue;
        // in view, padded for what the camera may do before the next pack
        const sx = sphere[i * 4], sy = sphere[i * 4 + 1], sz = sphere[i * 4 + 2], r = -(sphere[i * 4 + 3] + MOVE + d * TURN);
        let seen = true;
        for (let k = 0; k < 4 && seen; k++) {
          const p = planes[k];
          seen = p.normal.x * sx + p.normal.y * sy + p.normal.z * sz + p.constant > r;
        }
        if (!seen) continue;
        for (let k = 0; k < parts.length; k++) {
          const p = parts[k];
          if (p.mode === mode && p.has[i] === 1 && d < p.range() + MOVE && d >= p.from) p.ids[p.n++] = i;
        }
      }
    }
    for (const p of parts) {
      if (p.mode !== mode) continue;
      const n = p.n, im = p.im;
      im.count = n;
      im.visible = n > 0;
      if (!n) continue;
      const M = im.instanceMatrix.array, C = im.instanceColor!.array, X = p.extraAttr.array, s = p.extraAttr.itemSize;
      for (let k = 0; k < n; k++) {
        const i = p.ids[k], a = k * 16, b = i * 16;
        for (let e = 0; e < 16; e++) M[a + e] = p.matrix[b + e];
        C[k * 3] = p.colour[i * 3]; C[k * 3 + 1] = p.colour[i * 3 + 1]; C[k * 3 + 2] = p.colour[i * 3 + 2];
        for (let e = 0; e < s; e++) X[k * s + e] = p.extra[i * s + e];
      }
      upload(im.instanceMatrix, n);
      upload(im.instanceColor!, n);
      upload(p.extraAttr, n);
    }
  }
}

const _size = new THREE.Vector2();
/** the pixel scale fine branches narrow by */
function pixelScale(renderer: THREE.WebGLRenderer, _s: THREE.Scene, camera: THREE.Camera) {
  const rt = renderer.getRenderTarget();
  treeUniforms.uBarePx.value = (rt ? rt.height : renderer.getDrawingBufferSize(_size).y) * camera.projectionMatrix.elements[5] * 0.5;
}

const byDistance = (a: Cell, b: Cell) => a.d - b.d;
function upload(a: THREE.InstancedBufferAttribute, n: number) {
  a.clearUpdateRanges();
  a.addUpdateRange(0, n * a.itemSize);
  a.needsUpdate = true;
}

/** Build the field for a TreeSet and put it in its group. */
export function installTreeField(set: TreeSet, quality: string) {
  const f = new TreeField(set, quality);
  set.group.add(f);
  set.field = f;
  return f;
}
