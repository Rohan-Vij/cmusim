import * as THREE from 'three';
import type { Building } from '../data';
import { instanceMaterial, isLibraryMaterial } from '../heroes/materialLibrary';
import { heroManager } from '../models';
import { copyPositions } from '../physics/colliders';
import type { Terrain } from '../terrain';

/**
 * Architectural night lighting for a hand-built hero building (any glTF model, not just Tepper):
 *  - glass materials: lit interiors floor by floor; materials named *Vault* / *Atrium* glow fully
 *  - facade materials: warm uplight wash from fixtures placed every SPACING m around the footprint,
 *    plus recessed downlights in soffits / canopy undersides
 *  - a few fixtures are registered as real point-light candidates for the render pipeline's
 *    nearest-lamp pool (Object3D with userData.lightPoints), so the pavement around the building lights up
 * Everything fades in with env.night (uNight) — no cost by day beyond one branch.
 * Per-building options come from data/overrides.json → building.lighting, or from hero-kit's
 * data/heroes/<slug>.json → building.hero.lighting (optional; the latter wins):
 *   { floorHeight?: m, spacing?: m, warm?: "#ffc58a", intensity?: n, off?: bool }
 * Hero roots managed by HeroManager get the lighting through a mesh hook, so LOD0 levels that stream
 * in later are lit too; shared library materials are replaced by per-hero instances (same program).
 * Glass classification uses the baked `archOpen` (from the glb's _GLASSID) when present; otherwise it
 * runs on the indexed geometry (vertices are split only where open and punched glass meet).
 */
export const ARCH_MAX = 48;
const SPACING = 12;
const OUTSET = 0.7;          // fixture distance outside the wall line (m)
const POOL_EVERY = 3;        // every n-th fixture also feeds the real point-light pool
/** glazing with no lit room behind it: opaque spandrel panels, glass guard rails, structural fins */
const UNLIT_GLASS = /spandrel|rail|fin|balustrade/i;

interface LightingOptions { floorHeight?: number; spacing?: number; warm?: string; intensity?: number; off?: boolean }

export function lightHeroBuilding(root: THREE.Object3D, building: Building, terrain: Terrain): THREE.Object3D | null {
  const b = building as Building & { lighting?: LightingOptions; hero?: { lighting?: LightingOptions } };
  const opt: LightingOptions = { ...(b.lighting ?? {}), ...(b.hero?.lighting ?? {}) };
  if (opt.off) return null;

  // footprint ring: the largest part outline (local x east / y north)
  const ring = building.parts.reduce<[number, number][] | null>((best, p) => {
    const a = Math.abs(area(p.outer));
    return !best || a > Math.abs(area(best)) ? p.outer : best;
  }, null);
  if (!ring) return null;
  const ccw = area(ring) > 0 ? ring : [...ring].reverse();

  // fixtures every SPACING m along the outline, just outside the wall, at ground level
  const spacing = opt.spacing ?? SPACING;
  const fixtures: THREE.Vector4[] = [];
  let carry = spacing / 2;
  for (let i = 0; i < ccw.length && fixtures.length < ARCH_MAX; i++) {
    const [x0, y0] = ccw[i], [x1, y1] = ccw[(i + 1) % ccw.length];
    const len = Math.hypot(x1 - x0, y1 - y0);
    if (len < 1e-3) continue;
    const ux = (x1 - x0) / len, uy = (y1 - y0) / len;
    const ox = uy * OUTSET, oy = -ux * OUTSET; // outward normal of a CCW ring
    for (let s = carry; s < len && fixtures.length < ARCH_MAX; s += spacing) {
      const x = x0 + ux * s + ox, y = y0 + uy * s + oy;
      fixtures.push(new THREE.Vector4(x, terrain.heightAt(x, y) + 0.05, -y, opt.intensity ?? 1));
    }
    carry = (carry - len) % spacing;
    if (carry < 0) carry += spacing;
  }
  let ground = Infinity;
  for (const [x, y] of ccw) ground = Math.min(ground, terrain.heightAt(x, y));

  const uniforms = {
    uArchLights: { value: Array.from({ length: ARCH_MAX }, (_, i) => fixtures[i] ?? new THREE.Vector4()) },
    uArchCount: { value: fixtures.length },
    uArchGround: { value: ground },
    uArchFloorH: { value: opt.floorHeight ?? 4.5 },
    uArchWarm: { value: new THREE.Color(opt.warm ?? '#ffc58a') },
  };

  // one lit material per (source material, open-glass flag); library materials get per-hero instances
  const lit = new Map<string, THREE.Material>();
  const litMaterial = (mat: THREE.Material, openGlass: boolean): THREE.Material => {
    const kind = mat.userData.cmKind;
    if (kind !== 'glass' && kind !== 'facade') return mat;
    if (kind === 'glass' && UNLIT_GLASS.test(mat.name)) return mat;
    const key = `${mat.uuid}|${openGlass}`;
    let m = lit.get(key);
    if (!m) {
      m = isLibraryMaterial(mat) ? instanceMaterial(mat) : mat;
      m.userData.uniforms = { ...(m.userData.uniforms ?? {}), ...uniforms };
      m.defines = { ...(m.defines ?? {}), CM_ARCH: '', CM_ARCH_MAX: ARCH_MAX };
      if (kind === 'glass' && /vault|atrium/i.test(m.name)) m.defines.CM_ARCH_ATRIUM = '';
      if (openGlass) m.defines.CM_ARCH_OPEN = '';
      m.needsUpdate = true;
      lit.set(key, m);
    }
    return m;
  };
  const apply = (mesh: THREE.Mesh) => {
    if (Array.isArray(mesh.material)) { mesh.material = mesh.material.map((m) => litMaterial(m, false)); return; }
    const mat = mesh.material;
    const openGlass = mat.userData.cmKind === 'glass' && !UNLIT_GLASS.test(mat.name);
    if (openGlass) classifyGlass(mesh);
    mesh.material = litMaterial(mat, openGlass);
  };
  if (!heroManager().addMeshHook(root, apply)) {
    root.traverse((o) => { if ((o as THREE.Mesh).isMesh) apply(o as THREE.Mesh); });
  }

  // real point lights near the player come from the pipeline's lamp pool
  const anchor = new THREE.Object3D();
  anchor.name = `archLights:${building.id}`;
  anchor.userData.lightPoints = fixtures
    .filter((_, i) => i % POOL_EVERY === 0)
    .map((f) => new THREE.Vector3(f.x, f.y + 0.6, f.z));
  return anchor;
}

/**
 * Mark each glass triangle as part of an "open" glazed space (curtain wall, lobby, atrium, pavilion:
 * lit as a whole at night) or a punched window (an individual room: lit at random).
 * Triangles are grouped by plane, then joined when their in-plane boxes are within MULLION_GAP of each
 * other — mullions are thinner than that, brick piers and spandrels between punched windows are wider.
 * A connected glass region of OPEN_AREA m² or more, or taller than OPEN_HEIGHT, counts as open.
 * Writes a per-vertex `archOpen` attribute. Works on indexed geometry: a vertex shared by an open and a
 * punched triangle is split in two; nothing else is de-indexed.
 */
const MULLION_GAP = 0.6, OPEN_AREA = 20, OPEN_HEIGHT = 5;
function classifyGlass(mesh: THREE.Mesh) {
  const geo = mesh.geometry;
  if (geo.getAttribute('archOpen')) return;
  const pos = geo.getAttribute('position') as THREE.BufferAttribute;
  const idx = geo.index;
  const n = idx ? idx.count / 3 : Math.floor(pos.count / 3);
  const ia = idx ? (idx.array as ArrayLike<number>) : null;
  const corner = (t: number, k: number) => (ia ? ia[t * 3 + k] : t * 3 + k);
  mesh.updateWorldMatrix(true, false);
  const world = new Float32Array(pos.count * 3);
  copyPositions(pos, mesh.matrixWorld, world, 0);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), nrm = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  type Tri = { key: string; u0: number; u1: number; v0: number; v1: number; area: number };
  const tris: Tri[] = [];
  for (let t = 0; t < n; t++) {
    a.fromArray(world, corner(t, 0) * 3);
    b.fromArray(world, corner(t, 1) * 3);
    c.fromArray(world, corner(t, 2) * 3);
    e1.subVectors(b, a); e2.subVectors(c, a); nrm.crossVectors(e1, e2);
    const ar = nrm.length() / 2;
    nrm.normalize();
    // plane key: quantized normal + offset; in-plane axes: horizontal (u) and vertical-ish (v)
    const d = nrm.dot(a);
    const key = `${Math.round(nrm.x * 20)},${Math.round(nrm.y * 20)},${Math.round(nrm.z * 20)},${Math.round(d / 0.4)}`;
    const ux = Math.abs(nrm.y) > 0.9 ? 1 : -nrm.z, uz = Math.abs(nrm.y) > 0.9 ? 0 : nrm.x; // horizontal axis in the plane
    const ul = Math.hypot(ux, uz) || 1;
    const pu = (p: THREE.Vector3) => (p.x * ux + p.z * uz) / ul;
    const pv = (p: THREE.Vector3) => (Math.abs(nrm.y) > 0.9 ? p.z : p.y);
    tris.push({ key, u0: Math.min(pu(a), pu(b), pu(c)), u1: Math.max(pu(a), pu(b), pu(c)),
      v0: Math.min(pv(a), pv(b), pv(c)), v1: Math.max(pv(a), pv(b), pv(c)), area: ar });
  }
  // union-find per plane bucket
  const parent = tris.map((_, i) => i);
  const find = (i: number): number => (parent[i] === i ? i : (parent[i] = find(parent[i])));
  const buckets = new Map<string, number[]>();
  tris.forEach((t, i) => (buckets.get(t.key) ?? buckets.set(t.key, []).get(t.key)!).push(i));
  for (const ids of buckets.values()) {
    ids.sort((i, j) => tris[i].u0 - tris[j].u0);
    for (let x = 0; x < ids.length; x++) {
      const A = tris[ids[x]];
      for (let y = x + 1; y < ids.length; y++) {
        const B = tris[ids[y]];
        if (B.u0 > A.u1 + MULLION_GAP) break; // sorted by u0: nothing further can touch A
        if (B.v0 <= A.v1 + MULLION_GAP && A.v0 <= B.v1 + MULLION_GAP) parent[find(ids[x])] = find(ids[y]);
      }
    }
  }
  const agg = new Map<number, { area: number; v0: number; v1: number }>();
  tris.forEach((t, i) => {
    const r = find(i);
    const g = agg.get(r) ?? { area: 0, v0: Infinity, v1: -Infinity };
    g.area += t.area; g.v0 = Math.min(g.v0, t.v0); g.v1 = Math.max(g.v1, t.v1);
    agg.set(r, g);
  });
  const triOpen = tris.map((_, i) => {
    const g = agg.get(find(i))!;
    return g.area >= OPEN_AREA || g.v1 - g.v0 >= OPEN_HEIGHT ? 1 : 0;
  });

  // per-vertex flag; split the vertices whose triangles disagree
  const flag = new Int8Array(pos.count).fill(-1);
  const extra: number[] = [];               // source vertex of each appended vertex
  const dupOf = new Map<number, number>();  // source vertex -> its copy carrying the other flag
  const newIndex = ia ? Array.from(ia) : null;
  for (let t = 0; t < n; t++) {
    const f = triOpen[t];
    for (let k = 0; k < 3; k++) {
      const v = corner(t, k);
      if (flag[v] === -1 || flag[v] === f) { flag[v] = f; continue; }
      if (!newIndex) continue; // non-indexed: every triangle owns its vertices
      let d = dupOf.get(v);
      if (d === undefined) { d = pos.count + extra.length; extra.push(v); dupOf.set(v, d); }
      newIndex[t * 3 + k] = d;
    }
  }
  const total = pos.count + extra.length;
  const open = new Float32Array(total);
  for (let v = 0; v < pos.count; v++) open[v] = flag[v] > 0 ? 1 : 0;
  for (let i = 0; i < extra.length; i++) open[pos.count + i] = flag[extra[i]] > 0 ? 0 : 1;
  if (extra.length && newIndex) {
    for (const name of Object.keys(geo.attributes)) {
      const attr = geo.getAttribute(name) as THREE.BufferAttribute;
      if ((attr as unknown as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute) {
        // rare (interleaved glTF data, not a merged hero mesh): de-index this one mesh instead
        mesh.geometry = geo.toNonIndexed();
        classifyGlass(mesh);
        return;
      }
      const src = attr.array as Float32Array;
      const out = new (src.constructor as Float32ArrayConstructor)(total * attr.itemSize);
      out.set(src);
      for (let i = 0; i < extra.length; i++) out.set(src.subarray(extra[i] * attr.itemSize, (extra[i] + 1) * attr.itemSize), (pos.count + i) * attr.itemSize);
      geo.setAttribute(name, new THREE.BufferAttribute(out, attr.itemSize, attr.normalized));
    }
    geo.setIndex(total > 65535 ? new THREE.Uint32BufferAttribute(newIndex, 1) : new THREE.Uint16BufferAttribute(newIndex, 1));
  }
  geo.setAttribute('archOpen', new THREE.BufferAttribute(open, 1));
}

function area(p: [number, number][]) {
  let s = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length];
    s += x0 * y1 - x1 * y0;
  }
  return s / 2;
}
