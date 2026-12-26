import * as THREE from 'three';
import type { Building } from '../data';
import { instanceMaterial, isLibraryMaterial } from '../heroes/materialLibrary';
import { heroManager } from '../models';
import { copyPositions } from '../physics/colliders';
import type { Terrain } from '../terrain';
import { ARCH_MAX, ARCH_WIDTH, writeArchGrid } from './archGrid';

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
 *   { floorHeight?: m, spacing?: m, warm?: "#ffc58a", intensity?: n, litShare?: 0..1 (rooms lit, default 0.45), off?: bool }
 * Hero roots managed by HeroManager get the lighting through a mesh hook, so LOD0 levels that stream
 * in later are lit too. The lighting data of all heroes sits in one float texture, a row per hero (`archTexture`),
 * and each lit mesh names its row in an `archRow` attribute: so a library material has ONE lit instance that every
 * hero shares, and heroes can draw in one batch (src/render/drawBatch.ts) and without material switches.
 * Glass classification uses the baked `archOpen` (from the glb's _GLASSID) when present; otherwise it
 * runs on the indexed geometry (vertices are split only where open and punched glass meet), and its
 * per-triangle result is kept per hero, so a LOD0 rebuilt after streaming out skips the grouping.
 */
const SPACING = 12;
const OUTSET = 0.7;          // fixture distance outside the wall line (m)
const POOL_EVERY = 3;        // every n-th fixture also feeds the real point-light pool
/** glazing with no lit room behind it: opaque spandrel panels, glass guard rails, structural fins */
export const UNLIT_GLASS = /spandrel|rail|fin|balustrade/i;

/** heroes the data texture has rows for */
const ARCH_ROWS = 256;
let archTex: THREE.DataTexture | null = null;
let archRows = 0;
/** per hero row: (fixture count, ground y, floor height, lit share), warm colour, the fixtures, then their grid (archGrid.ts) */
function archTexture(): THREE.DataTexture {
  if (archTex) return archTex;
  archTex = new THREE.DataTexture(new Float32Array(ARCH_WIDTH * ARCH_ROWS * 4), ARCH_WIDTH, ARCH_ROWS, THREE.RGBAFormat, THREE.FloatType);
  archTex.name = 'cm.arch-lights';
  archTex.needsUpdate = true;
  return archTex;
}
/** one lit material per (source material, open-glass flag), shared by all heroes */
const lit = new Map<string, THREE.Material>();
function litMaterial(mat: THREE.Material, openGlass: boolean): THREE.Material {
  const kind = mat.userData.cmKind;
  if ((kind !== 'glass' && kind !== 'facade') || mat.defines?.CM_ARCH !== undefined) return mat;
  if (kind === 'glass' && UNLIT_GLASS.test(mat.name)) return mat;
  const key = `${mat.uuid}|${openGlass}`;
  let m = lit.get(key);
  if (!m) {
    m = isLibraryMaterial(mat) ? instanceMaterial(mat) : mat;
    m.userData.uniforms = { ...(m.userData.uniforms ?? {}), uArchTex: { value: archTexture() } };
    m.defines = { ...(m.defines ?? {}), CM_ARCH: '' };
    if (kind === 'glass' && /vault|atrium/i.test(m.name)) m.defines.CM_ARCH_ATRIUM = '';
    if (openGlass) m.defines.CM_ARCH_OPEN = '';
    m.needsUpdate = true;
    lit.set(key, m);
  }
  return m;
}

/** Name the hero's row on every vertex of a mesh that draws on its own (userData.archRow, set by the lighting hook). */
export function setArchRow(mesh: THREE.Mesh) {
  const g = mesh.geometry, row = mesh.userData.archRow as number | undefined;
  if (row === undefined || g.getAttribute('archRow')) return;
  g.setAttribute('archRow', new THREE.BufferAttribute(new Uint16Array(g.getAttribute('position').count).fill(row), 1));
}

interface LightingOptions { floorHeight?: number; spacing?: number; warm?: string; intensity?: number; litShare?: number; off?: boolean }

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

  const row = archRows++;
  if (row >= ARCH_ROWS) { console.warn(`hero lighting: more than ${ARCH_ROWS} heroes`); return null; }
  const tex = archTexture(), data = tex.image.data as unknown as Float32Array, at = row * ARCH_WIDTH * 4;
  const warm = new THREE.Color(opt.warm ?? '#ffc58a');
  data.set([fixtures.length, ground, opt.floorHeight ?? 4.5, Math.min(1, Math.max(0, opt.litShare ?? 0.45)), warm.r, warm.g, warm.b, 1], at);
  fixtures.forEach((f, i) => f.toArray(data as unknown as number[], at + (i + 2) * 4));
  writeArchGrid(fixtures.flatMap((f) => [f.x, f.z]), data.subarray(at, at + ARCH_WIDTH * 4));
  tex.needsUpdate = true;

  const glass = new Map<string, Uint8Array>();
  const apply = (mesh: THREE.Mesh) => {
    shade(mesh);
    const arch = (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).some((m) => m.defines?.CM_ARCH !== undefined);
    const g = mesh.geometry; // (after shade(): splitting the glass vertices may have replaced it)
    if (!arch) return;
    mesh.userData.archRow = row;
    if (!g.getAttribute('cmGlass')) setArchRow(mesh); // (the far shells get theirs in their draw batch)
  };
  const shade = (mesh: THREE.Mesh) => {
    if (Array.isArray(mesh.material)) { mesh.material = mesh.material.map((m) => litMaterial(m, false)); return; }
    const mat = mesh.material;
    const openGlass = mat.userData.cmKind === 'glass' && !UNLIT_GLASS.test(mat.name);
    if (openGlass) classifyGlass(mesh, glass);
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
 * punched triangle is split in two; nothing else is de-indexed. `memo` keeps the per-triangle result by
 * mesh name and triangle count (the same merged mesh built again classifies the same way).
 */
const MULLION_GAP = 0.6, OPEN_AREA = 20, OPEN_HEIGHT = 5, GRID = 2;
export function classifyGlass(mesh: THREE.Mesh, memo: Map<string, Uint8Array>) {
  const geo = mesh.geometry;
  if (geo.getAttribute('archOpen')) return;
  const pos = geo.getAttribute('position') as THREE.BufferAttribute;
  const idx = geo.index;
  const n = idx ? idx.count / 3 : Math.floor(pos.count / 3);
  const ia = idx ? (idx.array as ArrayLike<number>) : null;
  const corner = (t: number, k: number) => (ia ? ia[t * 3 + k] : t * 3 + k);
  const key = `${mesh.name}|${n}`;
  const triOpen = memo.get(key) ?? openTriangles(mesh, n, corner);
  memo.set(key, triOpen);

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
        classifyGlass(mesh, memo);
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

/** classifyGlass's grouping: 1 per open-glazing triangle, 0 per punched window. */
function openTriangles(mesh: THREE.Mesh, n: number, corner: (t: number, k: number) => number): Uint8Array {
  const pos = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
  mesh.updateWorldMatrix(true, false);
  const world = new Float32Array(pos.count * 3);
  copyPositions(pos, mesh.matrixWorld, world, 0);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), nrm = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  // per triangle: in-plane box (u horizontal, v vertical-ish) and area; triangles bucketed by plane
  const U0 = new Float64Array(n), U1 = new Float64Array(n), V0 = new Float64Array(n), V1 = new Float64Array(n), AR = new Float64Array(n);
  const buckets = new Map<string, number[]>();
  for (let t = 0; t < n; t++) {
    a.fromArray(world, corner(t, 0) * 3);
    b.fromArray(world, corner(t, 1) * 3);
    c.fromArray(world, corner(t, 2) * 3);
    e1.subVectors(b, a); e2.subVectors(c, a); nrm.crossVectors(e1, e2);
    AR[t] = nrm.length() / 2;
    nrm.normalize();
    // plane key: quantized normal + offset
    const d = nrm.dot(a);
    const key = `${Math.round(nrm.x * 20)},${Math.round(nrm.y * 20)},${Math.round(nrm.z * 20)},${Math.round(d / 0.4)}`;
    (buckets.get(key) ?? buckets.set(key, []).get(key)!).push(t);
    const flat = Math.abs(nrm.y) > 0.9;
    const ux = flat ? 1 : -nrm.z, uz = flat ? 0 : nrm.x; // horizontal axis in the plane
    const ul = Math.hypot(ux, uz) || 1;
    const ua = (a.x * ux + a.z * uz) / ul, ub = (b.x * ux + b.z * uz) / ul, uc = (c.x * ux + c.z * uz) / ul;
    const va = flat ? a.z : a.y, vb = flat ? b.z : b.y, vc = flat ? c.z : c.y;
    U0[t] = Math.min(ua, ub, uc); U1[t] = Math.max(ua, ub, uc);
    V0[t] = Math.min(va, vb, vc); V1[t] = Math.max(va, vb, vc);
  }
  // union-find per plane bucket. Candidate pairs share a cell of a GRID m grid over the in-plane boxes grown by
  // half the gap (two boxes within MULLION_GAP always share one), so a tall curtain wall costs about linear time
  // instead of testing every pane against its whole column; the test itself is the exact box-gap test.
  const parent = Int32Array.from({ length: n }, (_, i) => i);
  const find = (i: number) => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  const G = MULLION_GAP, h = G / 2 + 1e-3, cell = (x: number) => Math.floor(x / GRID);
  for (const ids of buckets.values()) {
    const cells = new Map<number, number[]>();
    for (const i of ids) {
      for (let cu = cell(U0[i] - h), cu1 = cell(U1[i] + h); cu <= cu1; cu++) {
        for (let cv = cell(V0[i] - h), cv1 = cell(V1[i] + h); cv <= cv1; cv++) {
          const k = cu * 65536 + cv, list = cells.get(k);
          if (!list) { cells.set(k, [i]); continue; }
          for (const j of list) {
            if (U0[i] <= U1[j] + G && U0[j] <= U1[i] + G && V0[i] <= V1[j] + G && V0[j] <= V1[i] + G) {
              const ra = find(j), rb = find(i);
              if (ra !== rb) parent[rb] = ra;
            }
          }
          list.push(i);
        }
      }
    }
  }
  // per region: area and height; a triangle is open when its region is large or tall
  const sum = new Float64Array(n), lo = new Float64Array(n).fill(Infinity), hi = new Float64Array(n).fill(-Infinity);
  for (let i = 0; i < n; i++) {
    const r = find(i);
    sum[r] += AR[i]; lo[r] = Math.min(lo[r], V0[i]); hi[r] = Math.max(hi[r], V1[i]);
  }
  return Uint8Array.from({ length: n }, (_, i) => {
    const r = find(i);
    return sum[r] >= OPEN_AREA || hi[r] - lo[r] >= OPEN_HEIGHT ? 1 : 0;
  });
}

function area(p: [number, number][]) {
  let s = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length];
    s += x0 * y1 - x1 * y0;
  }
  return s / 2;
}
