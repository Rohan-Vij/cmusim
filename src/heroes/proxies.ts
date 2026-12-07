import * as THREE from 'three';
import { attrView, copyPositions } from '../physics/colliders';
import { GLASS_ID_ATTRIBUTE, nodeRole, SHADOW_PROXY_LAYER } from './conventions';
import { computeFar, FAR_MAX_TRIS, type FarInput, type FarOutput } from './far';
export { computeFar } from './far';
import { classFor, resolveMaterial, shellClass, type MergeClass, type Resolved } from './materialLibrary';

/**
 * Geometry side of a hero building:
 *  - LOD0: the glb's meshes merged by library class (dequantized once, node transforms baked), so a
 *    hero draws in ~6 meshes. SIGN_ nodes stay separate meshes. Each merged mesh keeps a per-triangle
 *    source table in userData.sources ({node, material, start, count} in triangles).
 *  - shadow proxy: the SHADOW_ node if the glb has one, else every triangle merged into one mesh. It is
 *    on layer 3 only (seen by the sun's shadow camera, never by the main camera), castShadow = true.
 *  - LOD1 shell: the VISUAL geometry in one draw with the shared vertex-coloured facade material (glb
 *    colours and roughness / metalness per vertex, so a far hero keeps its facade colours and dark glass).
 *    Above SHELL_BUDGET triangles its thin parts are dropped (dropThin). Never the SHADOW_ node: that
 *    has no material, so a shell made from it renders as a white box.
 *  - LOD2 far level (farLevel: far.ts computeFar in farWorker.ts): the shadow proxy's massing coloured
 *    from the shell, one draw of a few hundred to a few thousand triangles; built after load by HeroManager.
 *  - collision: the COLLIDER_ node if present; else the full-detail merge (the shell when it is one).
 *  - warm stand-ins (warmGroup): one invisible one-triangle mesh per LOD0 material, so the loader compiles
 *    LOD0's programs before LOD0 ever streams in.
 * All positions are relative to the hero origin (the LOD's position). HeroManager imports this module
 * lazily (its own chunk).
 */

export interface SourceRange { node: string; material: string; start: number; count: number }

interface Item {
  mesh: THREE.Mesh;
  material: THREE.Material;
  /** index (or vertex, when non-indexed) range */
  start: number;
  count: number;
  matrix: THREE.Matrix4;
}

/** Visual (and proxy / collider) items of a loaded glb scene, with origin-relative transforms. */
export function collectItems(scene: THREE.Object3D, origin: THREE.Vector3) {
  scene.updateMatrixWorld(true);
  const toLocal = new THREE.Matrix4().makeTranslation(-origin.x, -origin.y, -origin.z);
  const visual: Item[] = [], shadow: Item[] = [], collider: Item[] = [];
  const signs: THREE.Mesh[] = [];
  scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || !mesh.geometry.getAttribute('position')) return;
    const role = nodeRole(mesh, scene);
    if (role === 'sign') { signs.push(mesh); return; }
    const matrix = new THREE.Matrix4().multiplyMatrices(toLocal, mesh.matrixWorld);
    const g = mesh.geometry;
    const total = g.index ? g.index.count : g.getAttribute('position').count;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    const ranges = Array.isArray(mesh.material) && g.groups.length
      ? g.groups.map((gr) => ({ start: gr.start, count: Math.min(gr.count, total - gr.start), material: mats[gr.materialIndex ?? 0] }))
      : [{ start: 0, count: total, material: mats[0] }];
    const list = role === 'shadow' ? shadow : role === 'collider' ? collider : visual;
    for (const r of ranges) if (r.material && r.count > 0) list.push({ mesh, material: r.material, start: r.start, count: r.count, matrix });
  });
  return { visual, shadow, collider, signs, toLocal };
}

const _n = new THREE.Matrix3();

/** Per-vertex surface of a source material in a merged mesh (colour, roughness, metalness). */
export interface Look { colour: THREE.Color; roughness: number; metalness: number }
const asIs = (r: Resolved): Look => r;

/**
 * The night-lighting role of a source material's vertices in the LOD1 shell (`cmGlass`, read by CM_ARCH_LIGHT):
 * 0 wall, 1 punched window, 2 open glazing, 3 atrium / vault, 4 glazing with no lit room behind it (spandrels,
 * rails, fins). The same split archLighting makes on LOD0 (glazing role by name, `_GLASSID` for open vs punched).
 */
const GLASS_WALL = 0, GLASS_PUNCHED = 1, GLASS_OPEN = 2, GLASS_ATRIUM = 3, GLASS_UNLIT = 4;
function glassCode(r: Resolved): number {
  if (r.kind !== 'glass') return GLASS_WALL;
  return r.role === 'atrium' ? GLASS_ATRIUM : r.role === 'spandrel' || r.role === 'rail' ? GLASS_UNLIT : GLASS_PUNCHED;
}

/**
 * Merge items into one indexed geometry. `cls` decides the extra attributes: vertex colour (+alpha),
 * per-vertex roughness/metalness (cmRM), uv; null = positions only (collision). `look` may restyle a
 * source material for this merge (the LOD1 shell tints its glazing); `glass` adds the shell's `cmGlass`.
 */
export function bake(items: Item[], cls: MergeClass | null, look: (r: Resolved) => Look = asIs, glass = false): { geometry: THREE.BufferGeometry; sources: SourceRange[] } {
  // vertex windows per item (whole geometry, or the vertices a group references)
  const win = items.map((it) => {
    const g = it.mesh.geometry, idx = g.index;
    if (!idx) return { v0: it.start, v1: it.start + it.count };
    const total = g.getAttribute('position').count;
    if (it.start === 0 && it.count === idx.count) return { v0: 0, v1: total };
    let v0 = Infinity, v1 = -Infinity;
    const a = idx.array;
    for (let i = it.start, e = it.start + it.count; i < e; i++) { const v = a[i]; if (v < v0) v0 = v; if (v > v1) v1 = v; }
    return { v0, v1: v1 + 1 };
  });
  let verts = 0, indices = 0;
  items.forEach((it, i) => {
    verts += win[i].v1 - win[i].v0;
    indices += it.mesh.geometry.index ? it.count : it.count - (it.count % 3);
  });
  const position = new Float32Array(verts * 3);
  const normal = cls ? new Float32Array(verts * 3) : null;
  const colour = cls?.vertexColour ? new Float32Array(verts * (cls.alpha ? 4 : 3)) : null;
  const rm = cls?.vertexRM ? new Float32Array(verts * 2) : null;
  const uv = cls?.uv ? new Float32Array(verts * 2) : null;
  const glassIds = cls && items.length > 0 && items.every((it) => it.mesh.geometry.getAttribute(GLASS_ID_ATTRIBUTE));
  const open = glassIds ? new Float32Array(verts) : null;
  const role = cls && glass ? new Float32Array(verts) : null;
  const index = verts > 65535 ? new Uint32Array(indices) : new Uint16Array(indices);
  const sources: SourceRange[] = [];
  let needNormals = false;
  let vo = 0, io = 0;
  items.forEach((it, i) => {
    const g = it.mesh.geometry;
    const { v0, v1 } = win[i];
    const n = v1 - v0;
    const pos = g.getAttribute('position') as THREE.BufferAttribute;
    // positions: copy the window (copyPositions walks the whole attribute, so offset the view)
    copyWindow(pos, v0, n, it.matrix, position, vo * 3);
    if (normal) {
      const nrm = g.getAttribute('normal') as THREE.BufferAttribute | undefined;
      if (nrm) {
        _n.getNormalMatrix(it.matrix);
        const { array: a, stride, offset, scale, signed } = attrView(nrm);
        const e = _n.elements;
        for (let k = 0, s = offset + v0 * stride, o = vo * 3; k < n; k++, s += stride, o += 3) {
          let x = a[s] * scale, y = a[s + 1] * scale, z = a[s + 2] * scale;
          if (signed) { if (x < -1) x = -1; if (y < -1) y = -1; if (z < -1) z = -1; }
          const X = e[0] * x + e[3] * y + e[6] * z, Y = e[1] * x + e[4] * y + e[7] * z, Z = e[2] * x + e[5] * y + e[8] * z;
          const l = Math.hypot(X, Y, Z) || 1;
          normal[o] = X / l; normal[o + 1] = Y / l; normal[o + 2] = Z / l;
        }
      } else needNormals = true;
    }
    const r = cls ? resolveMaterial(it.material) : null;
    const l = r ? look(r) : null;
    if (colour && r && l) {
      const c = l.colour, w = cls!.alpha ? 4 : 3;
      for (let k = 0, o = vo * w; k < n; k++, o += w) {
        colour[o] = c.r; colour[o + 1] = c.g; colour[o + 2] = c.b;
        if (w === 4) colour[o + 3] = r.material.transparent ? r.opacity : 1;
      }
    }
    if (rm && l) {
      for (let k = 0, o = vo * 2; k < n; k++, o += 2) { rm[o] = l.roughness; rm[o + 1] = l.metalness; }
    }
    if (uv) {
      const u = g.getAttribute('uv') as THREE.BufferAttribute | undefined;
      if (u) {
        const { array: a, stride, offset, scale } = attrView(u);
        for (let k = 0, s = offset + v0 * stride, o = vo * 2; k < n; k++, s += stride, o += 2) { uv[o] = a[s] * scale; uv[o + 1] = a[s + 1] * scale; }
      }
    }
    if (open) {
      const gid = g.getAttribute(GLASS_ID_ATTRIBUTE) as THREE.BufferAttribute;
      const { array: a, stride, offset, scale } = attrView(gid);
      for (let k = 0, s = offset + v0 * stride; k < n; k++, s += stride) open[vo + k] = a[s] * scale >= 0.5 ? 1 : 0;
    }
    if (role && r) {
      const code = glassCode(r);
      const gid = code === GLASS_PUNCHED ? g.getAttribute(GLASS_ID_ATTRIBUTE) as THREE.BufferAttribute | undefined : undefined;
      if (gid) {
        const { array: a, stride, offset, scale } = attrView(gid);
        for (let k = 0, s = offset + v0 * stride; k < n; k++, s += stride) role[vo + k] = a[s] * scale >= 0.5 ? GLASS_OPEN : GLASS_PUNCHED;
      } else role.fill(code, vo, vo + n);
    }
    const triStart = io / 3;
    if (g.index) {
      const a = g.index.array;
      for (let k = it.start, e = it.start + it.count; k < e; k++) index[io++] = a[k] - v0 + vo;
    } else {
      for (let k = 0, e = it.count - (it.count % 3); k < e; k++) index[io++] = vo + k;
    }
    sources.push({ node: it.mesh.name, material: it.material.name, start: triStart, count: io / 3 - triStart });
    vo += n;
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  if (normal) geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  if (colour) geometry.setAttribute('color', new THREE.BufferAttribute(colour, cls!.alpha ? 4 : 3));
  if (rm) geometry.setAttribute('cmRM', new THREE.BufferAttribute(rm, 2));
  if (uv) geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  if (open) geometry.setAttribute('archOpen', new THREE.BufferAttribute(open, 1));
  if (role) geometry.setAttribute('cmGlass', new THREE.BufferAttribute(role, 1));
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  if (needNormals) geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return { geometry, sources };
}

/** copyPositions for a vertex window [v0, v0 + n) of an attribute. */
function copyWindow(attr: THREE.BufferAttribute, v0: number, n: number, m: THREE.Matrix4, out: Float32Array, o: number) {
  if (v0 === 0 && n === attr.count) { copyPositions(attr, m, out, o); return; }
  const { array: a, stride, offset, scale, signed } = attrView(attr);
  const e = m.elements;
  for (let k = 0, s = offset + v0 * stride; k < n; k++, s += stride) {
    let x = a[s] * scale, y = a[s + 1] * scale, z = a[s + 2] * scale;
    if (signed) { if (x < -1) x = -1; if (y < -1) y = -1; if (z < -1) z = -1; }
    out[o++] = e[0] * x + e[4] * y + e[8] * z + e[12];
    out[o++] = e[1] * x + e[5] * y + e[9] * z + e[13];
    out[o++] = e[2] * x + e[6] * y + e[10] * z + e[14];
  }
}

function freeze(o: THREE.Object3D) {
  o.updateMatrix();
  o.matrixAutoUpdate = false;
}

export interface SignInfo { name: string; position: [number, number, number]; text?: string }
export interface Lod0 { group: THREE.Group; signs: SignInfo[] }

/** LOD0: merged class meshes + sign meshes, under one group. */
export function buildLod0(scene: THREE.Object3D, origin: THREE.Vector3, id: string): Lod0 {
  const steps = lod0Steps(scene, origin, id);
  for (;;) { const r = steps.next(); if (r.done) return r.value; }
}

/** buildLod0 in steps: it yields after each merged class (HeroManager runs one step per idle slot). */
export function* lod0Steps(scene: THREE.Object3D, origin: THREE.Vector3, id: string): Generator<void, Lod0> {
  const { visual, signs, toLocal } = collectItems(scene, origin);
  const buckets = new Map<string, { cls: MergeClass; items: Item[] }>();
  for (const it of visual) {
    const cls = classFor(it.material);
    (buckets.get(cls.key) ?? buckets.set(cls.key, { cls, items: [] }).get(cls.key)!).items.push(it);
  }
  const group = new THREE.Group();
  group.name = `lod0:${id}`;
  for (const { cls, items } of buckets.values()) {
    const { geometry, sources } = bake(items, cls);
    const mesh = new THREE.Mesh(geometry, cls.material);
    mesh.name = `${id}:${cls.material.name}`;
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.userData.sources = sources;
    mesh.userData.collider = false; // the hero's collision comes from its proxy (always resident)
    freeze(mesh);
    group.add(mesh);
    yield;
  }
  const signList: SignInfo[] = [];
  for (const s of signs) {
    const mesh = new THREE.Mesh(s.geometry, signMaterial(s));
    mesh.name = s.name;
    // glTF extras {"text": ...} of the SIGN_ node (or of its parent node, for multi-primitive meshes)
    const text = typeof s.userData.text === 'string' ? s.userData.text : typeof s.parent?.userData.text === 'string' ? s.parent.userData.text : undefined;
    if (text !== undefined) mesh.userData.text = text;
    s.userData.cmKeep = true; // its geometry lives on in this mesh
    new THREE.Matrix4().multiplyMatrices(toLocal, s.matrixWorld).decompose(mesh.position, mesh.quaternion, mesh.scale);
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.userData.collider = false;
    freeze(mesh);
    group.add(mesh);
    const p = new THREE.Vector3().setFromMatrixPosition(s.matrixWorld);
    signList.push({ name: s.name, position: [+p.x.toFixed(2), +p.y.toFixed(2), +p.z.toFixed(2)], ...(text !== undefined ? { text } : {}) });
  }
  freeze(group);
  return { group, signs: signList };
}

const signMaterial = (s: THREE.Mesh) => (Array.isArray(s.material) ? s.material.map((m) => resolveMaterial(m).material) : resolveMaterial(s.material).material);

/**
 * Invisible stand-ins for a hero's LOD0: one degenerate triangle per merged class and per sign, with the
 * material, attribute layout (colour with or without alpha, cmRM, uv) and flags LOD0 will have. They stay
 * in the hero's root, hidden: renderer.compile / compileAsync walk invisible objects too, so the loader's
 * warm-up (and every preset precompile) builds each program a later stream-in needs, including the per-hero
 * night-lighting instances that the mesh hooks swap in. Never drawn, never collide.
 */
export function warmGroup(scene: THREE.Object3D, origin: THREE.Vector3, id: string): THREE.Group {
  const { visual, signs } = collectItems(scene, origin);
  const group = new THREE.Group();
  group.name = `warm:${id}`;
  group.visible = false;
  const add = (name: string, material: THREE.Material | THREE.Material[], layout: [string, number][]) => {
    const g = new THREE.BufferGeometry();
    for (const [a, size] of layout) g.setAttribute(a, new THREE.BufferAttribute(new Float32Array(3 * size), size));
    const m = new THREE.Mesh(g, material);
    m.name = `warm:${name}`;
    m.castShadow = false;
    m.receiveShadow = true;
    m.userData.collider = false;
    freeze(m);
    group.add(m);
  };
  const seen = new Set<string>();
  for (const it of visual) {
    const c = classFor(it.material);
    if (seen.has(c.key)) continue;
    seen.add(c.key);
    const layout: [string, number][] = [['position', 3], ['normal', 3]];
    if (c.vertexColour) layout.push(['color', c.alpha ? 4 : 3]);
    if (c.vertexRM) layout.push(['cmRM', 2]);
    if (c.uv) layout.push(['uv', 2]);
    add(c.material.name, c.material, layout);
  }
  for (const s of signs) add(s.name, signMaterial(s), Object.entries(s.geometry.attributes).map(([a, v]) => [a, v.itemSize]));
  freeze(group);
  return group;
}

/**
 * LOD1 shell budget (triangles). Above it, thin parts (mullions, frames, louvre blades, rails) are dropped from
 * the shell, coarser and coarser (SHELL_THIN, metres of middle extent), until it fits or the steps run out.
 * The shell only shows beyond heroLod1 (120-300 m by preset), where a 0.3 m bar is about two pixels.
 */
export const SHELL_BUDGET = 16000;
const SHELL_THIN = [0.3, 0.6];
/** glazing more transparent than this (glass rails) stays out of the shell, which is opaque */
const SHELL_MIN_OPACITY = 0.6;
/** the dark blue-grey that see-through glazing reads as from far away (LOD0's glass is dark and reflective) */
const SHELL_GLASS = new THREE.Color(0.07, 0.1, 0.14);
const SHELL_GLASS_MAX = 0.16;
const shellLooks = new WeakMap<Resolved, Look>();

/**
 * The LOD1 shell's surface for a source material. The shell draws with the facade program, which has no
 * glass response (stronger F0, near-mirror roughness), so open and atrium glazing is tinted towards dark
 * blue-grey (luminance at most SHELL_GLASS_MAX) and kept glossy: it reads as glass, never as a white panel.
 * Spandrels (opaque panels) and everything else keep the glb's colour.
 */
function shellLook(r: Resolved): Look {
  if (r.kind !== 'glass' || r.role === 'spandrel') return r;
  let l = shellLooks.get(r);
  if (!l) {
    const c = r.colour.clone();
    const lum = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;
    if (lum > SHELL_GLASS_MAX) c.multiplyScalar(SHELL_GLASS_MAX / lum);
    c.lerp(SHELL_GLASS, 0.5);
    l = { colour: c, roughness: 0.12, metalness: 0.1 };
    shellLooks.set(r, l);
  }
  return l;
}

/** Shadow proxy (layer 3), LOD1 shell (layer 0) and, when needed, a separate collision mesh. */
export function buildProxies(scene: THREE.Object3D, origin: THREE.Vector3, id: string) {
  const { visual, shadow, collider } = collectItems(scene, origin);
  const shell = shellClass();
  const fromNode = shadow.length > 0;

  // LOD1 shell: the visual geometry with its real colours, thinned when large
  const shellItems = visual.filter((it) => {
    const r = resolveMaterial(it.material);
    return !(r.material.transparent && r.opacity < SHELL_MIN_OPACITY);
  });
  const full = bake(shellItems.length ? shellItems : visual, shell, shellLook, true);
  const glazing = (shellItems.length ? shellItems : visual).map((it) => resolveMaterial(it.material).kind === 'glass');
  let { geometry, sources } = full;
  for (const thin of SHELL_THIN) {
    if (geometry.index!.count / 3 <= SHELL_BUDGET) break;
    ({ geometry, sources } = dropThin(full.geometry, full.sources, glazing, thin));
  }
  const fullTriangles = full.geometry.index!.count / 3;
  /** the shell is exactly the full visual merge (pre-kit heroes then use it for shadow and collision too) */
  const shellIsFull = geometry === full.geometry && shellItems.length === visual.length;

  const shellMesh = new THREE.Mesh(geometry, shell.material);
  shellMesh.name = `shell:${id}`;
  shellMesh.castShadow = false;
  shellMesh.receiveShadow = true;
  shellMesh.userData.sources = sources;
  freeze(shellMesh);

  // shadow: the SHADOW_ node; else every visual triangle (positions only, unless the shell already is that)
  const fullPositions = !fromNode && !shellIsFull ? bake(visual, null).geometry : null;
  const shadowGeometry = fromNode ? bake(shadow, null).geometry : fullPositions ?? geometry;
  const shadowMesh = new THREE.Mesh(shadowGeometry, shell.material);
  shadowMesh.name = `shadow:${id}`;
  shadowMesh.layers.set(SHADOW_PROXY_LAYER);
  shadowMesh.castShadow = true;
  shadowMesh.receiveShadow = false;
  shadowMesh.userData.collider = false;
  freeze(shadowMesh);

  // collision: COLLIDER_ node, else the full-detail geometry (the shell itself when it is the full merge)
  let colliderMesh: THREE.Mesh | null = null;
  if (collider.length || !shellIsFull) {
    const cg = collider.length ? bake(collider, null).geometry : fullPositions ?? bake(visual, null).geometry;
    colliderMesh = new THREE.Mesh(cg, shell.material);
    colliderMesh.name = `collider:${id}`;
    colliderMesh.visible = false;
    colliderMesh.userData.collider = 'proxy';
    freeze(colliderMesh);
    shellMesh.userData.collider = false;
  } else {
    shellMesh.userData.collider = 'proxy';
  }
  return {
    shell: shellMesh, shadow: shadowMesh, collider: colliderMesh,
    triangles: geometry.index!.count / 3, fullTriangles,
  };
}

/**
 * Drop thin details from a merged shell: per source range (one glb material), triangles are grouped into
 * connected parts (vertices welded by position to 1 cm, so a flat-shaded box is one part); a part whose
 * middle principal extent (2 sigma of its vertices) is under `thin` metres is a stick or a speck
 * (mullions, frames, louvre blades, rails) and is dropped unless its range is glazing (`keep[i]`), so walls,
 * roofs and glass stay whole. Returns a compacted copy, or the input when nothing is dropped.
 */
export function dropThin(geometry: THREE.BufferGeometry, sources: SourceRange[], keep: boolean[], thin: number) {
  const pos = geometry.getAttribute('position').array as Float32Array;
  const index = geometry.index!.array;
  const triKeep = new Uint8Array(index.length / 3).fill(1);
  const parent = new Int32Array(pos.length / 3);
  const weld = new Map<number, number>();
  const find = (v: number) => { while (parent[v] !== v) { parent[v] = parent[parent[v]]; v = parent[v]; } return v; };
  let dropped = 0;
  sources.forEach((s, i) => {
    if (keep[i] || s.count === 0) return;
    const t0 = s.start, t1 = s.start + s.count;
    // vertex window of this range
    let v0 = Infinity, v1 = -1;
    for (let k = t0 * 3; k < t1 * 3; k++) { const v = index[k]; if (v < v0) v0 = v; if (v > v1) v1 = v; }
    weld.clear();
    for (let v = v0; v <= v1; v++) {
      // 1 cm cells, ±327 m around the hero origin: 16 bits per axis, exact in a double
      const key = cell(pos[v * 3]) + cell(pos[v * 3 + 1]) * 65536 + cell(pos[v * 3 + 2]) * 4294967296;
      const w = weld.get(key);
      parent[v] = w ?? v;
      if (w === undefined) weld.set(key, v);
    }
    for (let k = t0 * 3; k < t1 * 3; k += 3) {
      const a = find(index[k]), b = find(index[k + 1]), c = find(index[k + 2]);
      if (b !== a) parent[b] = a;
      if (c !== a && find(c) !== a) parent[find(c)] = a;
    }
    // per part: vertex count, mean, second moments
    const acc = new Map<number, Float64Array>();
    for (let v = v0; v <= v1; v++) {
      const r = find(v);
      let m = acc.get(r);
      if (!m) acc.set(r, (m = new Float64Array(10)));
      const x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2];
      m[0]++; m[1] += x; m[2] += y; m[3] += z;
      m[4] += x * x; m[5] += y * y; m[6] += z * z; m[7] += x * y; m[8] += x * z; m[9] += y * z;
    }
    const thinPart = new Map<number, boolean>();
    for (const [r, m] of acc) thinPart.set(r, middleExtent(m) < thin);
    for (let k = t0 * 3, t = t0; k < t1 * 3; k += 3, t++) {
      if (thinPart.get(find(index[k]))) { triKeep[t] = 0; dropped++; }
    }
  });
  if (!dropped) return { geometry, sources };
  return compact(geometry, sources, triKeep);
}

/** 2 sigma along the middle principal axis of a point set given as [n, Σx, Σy, Σz, Σxx, Σyy, Σzz, Σxy, Σxz, Σyz]. */
function middleExtent(m: Float64Array): number {
  const n = m[0];
  const mx = m[1] / n, my = m[2] / n, mz = m[3] / n;
  const a = m[4] / n - mx * mx, d = m[5] / n - my * my, f = m[6] / n - mz * mz;
  const b = m[7] / n - mx * my, c = m[8] / n - mx * mz, e = m[9] / n - my * mz;
  // eigenvalues of [[a b c] [b d e] [c e f]] (symmetric): trigonometric solution
  const p1 = b * b + c * c + e * e;
  const tr = (a + d + f) / 3;
  let l1: number, l2: number, l3: number;
  if (p1 < 1e-12) {
    [l3, l2, l1] = [a, d, f].sort((x, y) => x - y);
  } else {
    const p2 = (a - tr) ** 2 + (d - tr) ** 2 + (f - tr) ** 2 + 2 * p1;
    const p = Math.sqrt(p2 / 6);
    const A = (a - tr) / p, D = (d - tr) / p, F = (f - tr) / p, B = b / p, C = c / p, E = e / p;
    const r = Math.max(-1, Math.min(1, (A * (D * F - E * E) - B * (B * F - E * C) + C * (B * E - D * C)) / 2));
    const phi = Math.acos(r) / 3;
    l1 = tr + 2 * p * Math.cos(phi);
    l3 = tr + 2 * p * Math.cos(phi + (2 * Math.PI) / 3);
    l2 = 3 * tr - l1 - l3;
  }
  void l1; void l3;
  return 2 * Math.sqrt(Math.max(l2, 0));
}

/** Copy of an indexed geometry with only the kept triangles (and the vertices they use); sources re-ranged. */
function compact(geometry: THREE.BufferGeometry, sources: SourceRange[], triKeep: Uint8Array) {
  const index = geometry.index!.array;
  const nv = geometry.getAttribute('position').count;
  const remap = new Int32Array(nv).fill(-1);
  let verts = 0, tris = 0;
  for (let t = 0; t < triKeep.length; t++) {
    if (!triKeep[t]) continue;
    tris++;
    for (let k = t * 3; k < t * 3 + 3; k++) if (remap[index[k]] < 0) remap[index[k]] = verts++;
  }
  const out = new THREE.BufferGeometry();
  for (const [name, attr] of Object.entries(geometry.attributes) as [string, THREE.BufferAttribute][]) {
    const w = attr.itemSize, src = attr.array as Float32Array;
    const dst = new Float32Array(verts * w);
    for (let v = 0; v < nv; v++) {
      const r = remap[v];
      if (r >= 0) for (let k = 0; k < w; k++) dst[r * w + k] = src[v * w + k];
    }
    out.setAttribute(name, new THREE.BufferAttribute(dst, w));
  }
  const idx = verts > 65535 ? new Uint32Array(tris * 3) : new Uint16Array(tris * 3);
  const ranges: SourceRange[] = [];
  let o = 0;
  for (const s of sources) {
    const start = o / 3;
    for (let t = s.start; t < s.start + s.count; t++) {
      if (!triKeep[t]) continue;
      idx[o++] = remap[index[t * 3]]; idx[o++] = remap[index[t * 3 + 1]]; idx[o++] = remap[index[t * 3 + 2]];
    }
    if (o / 3 > start) ranges.push({ ...s, start, count: o / 3 - start });
  }
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  out.computeBoundingBox();
  out.computeBoundingSphere();
  return { geometry: out, sources: ranges };
}

const cell = (v: number) => Math.min(65535, Math.max(0, Math.round(v * 100) + 32768));

/**
 * LOD2 far level: what far.ts needs (copies of the shell's and the shadow proxy's buffers, so they can be
 * transferred to a worker), or null when the hero has no shadow proxy worth it (over FAR_MAX_TRIS or over a
 * quarter of the shell): that hero keeps its shell at every distance.
 */
export function farInput(shell: THREE.Mesh, shadow: THREE.Mesh): FarInput | null {
  const hg = shell.geometry, sg = shadow.geometry;
  const sPos = sg.getAttribute('position') as THREE.BufferAttribute;
  const tris = sg.index ? sg.index.count / 3 : Math.floor(sPos.count / 3);
  const shellTris = hg.index ? hg.index.count / 3 : hg.getAttribute('position').count / 3;
  if (!tris || tris > FAR_MAX_TRIS || tris * 4 > shellTris || !hg.index) return null;
  const f32 = (a: THREE.BufferAttribute) => Float32Array.from(a.array as ArrayLike<number>);
  const ix = (a: THREE.BufferAttribute) => (a.array as Uint16Array | Uint32Array).slice();
  return {
    position: f32(hg.getAttribute('position') as THREE.BufferAttribute),
    index: ix(hg.index),
    attrs: Object.keys(hg.attributes).filter((n) => n !== 'position' && n !== 'normal')
      .map((name) => { const a = hg.getAttribute(name) as THREE.BufferAttribute; return { name, itemSize: a.itemSize, array: f32(a) }; }),
    shadowPosition: f32(sPos),
    shadowIndex: sg.index ? ix(sg.index) : null,
    budget: Math.min(FAR_MAX_TRIS, Math.floor(shellTris / 4)),
  };
}

/** The far level's mesh from far.ts's output, drawn with the shell's material (same program). */
export function farMesh(out: FarOutput, shell: THREE.Mesh, id: string): THREE.Mesh {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(out.position, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(out.normal, 3));
  for (const a of out.attrs) geometry.setAttribute(a.name, new THREE.BufferAttribute(a.array, a.itemSize));
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  const mesh = new THREE.Mesh(geometry, shell.material);
  mesh.name = `far:${id}`;
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  mesh.userData.collider = false;
  freeze(mesh);
  return mesh;
}

let farWorker: Worker | null = null;
let farSeq = 0;
/**
 * A hero root's LOD2 far level (hidden; HeroLOD.update shows it), computed in src/heroes/farWorker.ts (on this
 * thread when Workers fail), or null when it has none. One job at a time; farDone() ends the worker.
 */
export async function farLevel(root: THREE.LOD, id: string): Promise<THREE.Mesh | null> {
  const lv = root.levels;
  const shell = lv[1]?.object as THREE.Mesh | undefined;
  const shadow = root.children.find((o) => o.name.startsWith('shadow:')) as THREE.Mesh | undefined;
  if (!shell?.isMesh || !shadow || lv.length > 2) return null;
  const t = performance.now();
  const input = farInput(shell, shadow);
  performance.measure?.('cm:hero-far-input', { start: t });
  if (!input) return null;
  const out = await farCompute(input);
  if (!out) return null;
  const far = farMesh(out, shell, id);
  far.visible = false;
  return far;
}

/**
 * Build the far levels of `queue` (drained; heroes added meanwhile are taken too): one per idle slot after the
 * first frame, each added as level 2 at `far()` m; then one 'cmusim:scene-changed' and the worker ends.
 */
export async function farLevels(queue: { root: THREE.LOD; building: { id: string }; farTris: number }[], far: () => number) {
  let added = 0;
  try {
    await new Promise<void>((r) => requestAnimationFrame(() => r()));
    for (let hero = queue.shift(); hero; hero = queue.shift()) {
      await new Promise<void>((r) => (typeof requestIdleCallback == 'function' ? requestIdleCallback(() => r(), { timeout: 250 }) : setTimeout(r, 0)));
      const mesh = await farLevel(hero.root, hero.building.id);
      if (!mesh) continue;
      hero.root.addLevel(mesh, far());
      mesh.updateMatrixWorld(true);
      hero.farTris = mesh.geometry.getAttribute('position').count / 3;
      added++;
    }
  } catch (e) {
    console.warn('hero far levels failed', e);
  } finally {
    farWorker?.terminate();
    farWorker = null;
    if (added) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'heroes', id: 'far' } }));
  }
}

function farCompute(input: FarInput): Promise<FarOutput | null> {
  if (!farWorker && typeof Worker == 'function') {
    try { farWorker = new Worker(new URL('./farWorker.ts', import.meta.url), { type: 'module' }); } catch { farWorker = null; }
  }
  const w = farWorker;
  if (!w) return Promise.resolve(computeFar(input));
  const id = ++farSeq;
  return new Promise((res) => {
    const done = (out: FarOutput | null) => { w.removeEventListener('message', onMsg); w.removeEventListener('error', onErr); res(out); };
    const onMsg = (e: MessageEvent<{ id: number; out?: FarOutput; error?: string }>) => {
      if (e.data.id !== id) return;
      if (e.data.error) console.warn('hero far level:', e.data.error);
      done(e.data.out ?? null);
    };
    // a worker that fails to start: this job and the rest on this thread (the input was not transferred yet)
    const onErr = () => { farWorker = null; w.terminate(); done(computeFar(input)); };
    w.addEventListener('message', onMsg);
    w.addEventListener('error', onErr);
    const transfer = [input.position.buffer, input.index.buffer, input.shadowPosition.buffer, ...input.attrs.map((a) => a.array.buffer)];
    if (input.shadowIndex) transfer.push(input.shadowIndex.buffer);
    w.postMessage({ id, input }, transfer as ArrayBuffer[]);
  });
}
