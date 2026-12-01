import * as THREE from 'three';
import { attrView, copyPositions } from '../physics/colliders';
import { GLASS_ID_ATTRIBUTE, nodeRole, SHADOW_PROXY_LAYER } from './conventions';
import { classFor, resolveMaterial, shellClass, type MergeClass } from './materialLibrary';

/**
 * Geometry side of a hero building:
 *  - LOD0: the glb's meshes merged by library class (dequantized once, node transforms baked), so a
 *    hero draws in ~6 meshes. SIGN_ nodes stay separate meshes. Each merged mesh keeps a per-triangle
 *    source table in userData.sources ({node, material, start, count} in triangles).
 *  - shadow proxy: the SHADOW_ node if the glb has one, else every triangle merged into one mesh. It is
 *    on layer 3 only (seen by the sun's shadow camera, never by the main camera), castShadow = true.
 *  - LOD1 shell: the same proxy geometry on layer 0 with the shared facade material.
 *  - collision: the COLLIDER_ node if present; else the full-detail merge (the shell when it is one).
 * All positions are relative to the hero origin (the LOD's position).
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

/**
 * Merge items into one indexed geometry. `cls` decides the extra attributes: vertex colour (+alpha),
 * per-vertex roughness/metalness (cmRM), uv; null = positions only (collision).
 */
export function bake(items: Item[], cls: MergeClass | null): { geometry: THREE.BufferGeometry; sources: SourceRange[] } {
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
    if (colour && r) {
      const c = r.colour, w = cls!.alpha ? 4 : 3;
      for (let k = 0, o = vo * w; k < n; k++, o += w) {
        colour[o] = c.r; colour[o + 1] = c.g; colour[o + 2] = c.b;
        if (w === 4) colour[o + 3] = r.material.transparent ? r.opacity : 1;
      }
    }
    if (rm && r) {
      for (let k = 0, o = vo * 2; k < n; k++, o += 2) { rm[o] = r.roughness; rm[o + 1] = r.metalness; }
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

/** LOD0: merged class meshes + sign meshes, under one group. */
export function buildLod0(scene: THREE.Object3D, origin: THREE.Vector3, id: string): { group: THREE.Group; signs: { name: string; position: [number, number, number]; text?: string }[] } {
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
  }
  const signList: { name: string; position: [number, number, number]; text?: string }[] = [];
  for (const s of signs) {
    const mesh = new THREE.Mesh(s.geometry, Array.isArray(s.material) ? s.material.map((m) => resolveMaterial(m).material) : resolveMaterial(s.material).material);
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

/** Shadow proxy (layer 3), LOD1 shell (layer 0) and, when needed, a separate collision mesh. */
export function buildProxies(scene: THREE.Object3D, origin: THREE.Vector3, id: string) {
  const { visual, shadow, collider } = collectItems(scene, origin);
  const shell = shellClass();
  const fromNode = shadow.length > 0;
  const { geometry, sources } = bake(fromNode ? shadow : visual, shell);

  const shellMesh = new THREE.Mesh(geometry, shell.material);
  shellMesh.name = `shell:${id}`;
  shellMesh.castShadow = false;
  shellMesh.receiveShadow = true;
  shellMesh.userData.sources = sources;
  freeze(shellMesh);

  const shadowMesh = new THREE.Mesh(geometry, shell.material);
  shadowMesh.name = `shadow:${id}`;
  shadowMesh.layers.set(SHADOW_PROXY_LAYER);
  shadowMesh.castShadow = true;
  shadowMesh.receiveShadow = false;
  shadowMesh.userData.collider = false;
  freeze(shadowMesh);

  // collision: COLLIDER_ node, else the full-detail geometry (the shell itself when it is the full merge)
  let colliderMesh: THREE.Mesh | null = null;
  if (collider.length || fromNode) {
    const { geometry: cg } = bake(collider.length ? collider : visual, null);
    colliderMesh = new THREE.Mesh(cg, shell.material);
    colliderMesh.name = `collider:${id}`;
    colliderMesh.visible = false;
    colliderMesh.userData.collider = 'proxy';
    freeze(colliderMesh);
    shellMesh.userData.collider = false;
  } else {
    shellMesh.userData.collider = 'proxy';
  }
  return { shell: shellMesh, shadow: shadowMesh, collider: colliderMesh, triangles: geometry.index!.count / 3 };
}
