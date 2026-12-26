import * as THREE from 'three';
import { finalizeMaterial, upgradeModelMaterial, type SurfaceKind } from '../render/materials';
import { GLAZING_CLASS_NAME, glazingRole, type GlazingRole } from './conventions';

/**
 * Shared material library for hand-built hero models.
 *
 * Two levels:
 *  - canonical materials: glb materials are keyed by (kind-deciding name traits, colour quantised to
 *    1/64, roughness / metalness to 0.05, map identity, transparency, side). One shared material per
 *    key, upgraded once through upgradeModelMaterial, so N heroes using "the same brick" share it.
 *  - merge classes (what LOD0 actually renders): plain-coloured materials are grouped by
 *    (kind, glazing role, transparent, side); colour, opacity and roughness/metalness move into vertex
 *    attributes (`color`, `cmRM`), so a whole hero draws in ~6 meshes and every hero reuses the same
 *    handful of programs. Textured and emissive materials stay canonical (their own class).
 *
 * Night lighting needs per-hero uniforms, so archLighting asks instanceMaterial() for a per-hero copy:
 * a freshly built material from the same recipe — identical defines and onBeforeCompile, hence the same
 * compiled program (no new programs per hero).
 */

export interface Resolved {
  /** the shared, upgraded canonical material */
  material: THREE.Material;
  key: string;
  kind: SurfaceKind;
  role: GlazingRole;
  colour: THREE.Color;
  opacity: number;
  roughness: number;
  metalness: number;
  /** masonryCode(name): 1 brick, 2 stone, 3 concrete, 0 none */
  masonry: number;
}

export interface MergeClass {
  key: string;
  material: THREE.Material;
  kind: SurfaceKind;
  role: GlazingRole;
  /** geometry carries a `color` attribute (rgb, or rgba when transparent) */
  vertexColour: boolean;
  /** geometry carries a `cmRM` attribute (roughness, metalness, masonry code + age (surfaceAge.ts), metres below the wall's top) */
  vertexRM: boolean;
  alpha: boolean;
  /** geometry keeps uv (the material has maps) */
  uv: boolean;
}

const q = (v: number, step: number) => Math.round(v / step);

/**
 * Masonry class of a glb material by name, for the facade shader's brickwork and weathering (cmRM.z per vertex):
 * 1 brick, 2 stone / terracotta / cast stone (weathering only), 3 concrete / precast / render (the same with longer
 * runs of water), 0 everything else (glass, metal, paint, roofs, wood, signs, glazed or painted brick, pavers).
 */
export function masonryCode(name: string): 0 | 1 | 2 | 3 {
  if (/glass|paint|glaze|paver|metal|steel|alumin|zinc|copper|bronze|iron|roof|sign|door|trim|siding|wood|tile|joint|polish|larvik|sash|frame(?!terra)|mullion/i.test(name)) return 0;
  if (/brick/i.test(name)) return 1;
  if (/stone|lime|sand|granite|terra|cotta|masonry|ashlar|marble|coping/i.test(name)) return 2;
  if (/precast|concrete|stucco|block|plaster|render|aggregate|cast/i.test(name)) return 3;
  return 0;
}
const resolved = new WeakMap<THREE.Material, Resolved>();
const canonical = new Map<string, Resolved>();
const classes = new Map<string, MergeClass>();
/** how to build another material identical to a library material (per-hero instances) */
const recipes = new WeakMap<THREE.Material, () => THREE.Material>();

function canonicalKey(m: THREE.Material): string {
  const s = m as THREE.MeshStandardMaterial;
  const c = s.color ?? new THREE.Color(1, 1, 1);
  const e = s.emissive;
  const glassyName = /glass|window|glazing/i.test(m.name);
  return [
    m.type, glassyName ? 'g' : '', glazingRole(m.name) ?? '', masonryCode(m.name),
    q(c.r, 1 / 64), q(c.g, 1 / 64), q(c.b, 1 / 64),
    q(s.roughness ?? 1, 0.05), q(s.metalness ?? 0, 0.05),
    s.map?.uuid ?? '', s.normalMap?.uuid ?? '', s.emissiveMap?.uuid ?? '',
    e ? e.getHexString() : '', m.transparent ? 't' : '', q(m.opacity, 0.05), m.side, s.vertexColors ? 'vc' : '',
  ].join('|');
}

/** The shared canonical material for a glb material (upgraded once per key). */
export function resolveMaterial(src: THREE.Material): Resolved {
  const hit = resolved.get(src);
  if (hit) return hit;
  const key = canonicalKey(src);
  let r = canonical.get(key);
  if (!r) {
    const pristine = src.clone();
    const mat = src.clone();
    mat.name = src.name;
    upgradeModelMaterial(mat);
    mat.userData.cmShared = true;
    recipes.set(mat, () => { const m = pristine.clone(); m.name = pristine.name; upgradeModelMaterial(m); return m; });
    const s = mat as THREE.MeshStandardMaterial;
    const kind = (mat.userData.cmKind ?? 'facade') as SurfaceKind;
    r = {
      material: mat, key, kind,
      role: kind === 'glass' ? glazingRole(src.name) ?? 'open' : null,
      colour: (s.color ?? new THREE.Color(1, 1, 1)).clone(),
      opacity: mat.opacity,
      roughness: s.roughness ?? 1,
      metalness: s.metalness ?? 0,
      masonry: kind === 'facade' ? masonryCode(src.name) : 0,
    };
    canonical.set(key, r);
  }
  resolved.set(src, r);
  return r;
}

function classMaterial(kind: SurfaceKind, role: GlazingRole, transparent: boolean, side: THREE.Side, r: Resolved): THREE.Material {
  const vertexRM = kind !== 'glass';
  const mat = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: vertexRM ? 1 : r.roughness,
    metalness: vertexRM ? 1 : r.metalness,
    transparent,
    depthWrite: !transparent,
    side,
  });
  mat.name = role ? GLAZING_CLASS_NAME[role] : `Hero${kind[0].toUpperCase()}${kind.slice(1)}`;
  if (vertexRM) {
    // per-vertex roughness / metalness (set BEFORE finalizeMaterial, which chains it)
    mat.defines = { CM_HERO_RM: '' };
    if (isShellClass(kind, transparent, side)) {
      // the LOD1 shell's class: its glazing role per vertex (`cmGlass`, proxies.ts) lights its windows at night
      // (CM_ARCH_LIGHT). LOD0 meshes of this class have no such attribute: they read the default, 0 = wall.
      mat.defines.CM_ARCH_SHELL = '';
      (mat as THREE.Material & { defaultAttributeValues?: Record<string, number[]> }).defaultAttributeValues = { cmGlass: [0] };
    }
    mat.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec4 cmRM;\nvarying vec4 vCmRM;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCmRM = cmRM;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec4 vCmRM;')
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nroughnessFactor *= vCmRM.x;\nmetalnessFactor *= vCmRM.y;');
    };
  }
  finalizeMaterial(mat, kind);
  mat.userData.cmShared = true;
  mat.userData.depthFirst = !transparent; // (no discard in this shader; src/render/depthFirst.ts)
  return mat;
}

/** The LOD0 merge class a glb material belongs to (one shared material per class). */
export function classFor(src: THREE.Material): MergeClass {
  const r = resolveMaterial(src);
  const s = r.material as THREE.MeshStandardMaterial;
  const textured = !!(s.map || s.normalMap || s.emissiveMap || s.roughnessMap || s.metalnessMap || s.alphaMap);
  if (!s.isMeshStandardMaterial || textured || r.kind === 'emissive' || s.vertexColors) {
    const key = `canonical:${r.key}`;
    let c = classes.get(key);
    if (!c) {
      c = { key, material: r.material, kind: r.kind, role: r.role, vertexColour: false, vertexRM: false, alpha: false, uv: textured };
      classes.set(key, c);
    }
    return c;
  }
  const transparent = r.material.transparent;
  const key = `${r.kind}|${r.role ?? ''}|${transparent ? 't' : ''}|${r.material.side}`;
  let c = classes.get(key);
  if (!c) {
    const make = () => classMaterial(r.kind, r.role, transparent, r.material.side, r);
    const material = make();
    recipes.set(material, make);
    c = { key, material, kind: r.kind, role: r.role, vertexColour: true, vertexRM: r.kind !== 'glass', alpha: transparent, uv: false };
    classes.set(key, c);
  }
  return c;
}

const isShellClass = (kind: SurfaceKind, transparent: boolean, side: THREE.Side) => kind === 'facade' && !transparent && side === THREE.DoubleSide;

/**
 * Material for LOD1 shells and shadow proxies: double-sided, vertex-coloured facade (shares LOD0's double-sided
 * facade program; CM_ARCH_SHELL: with night lighting, glass pixels of the shell glow like LOD0's glazing).
 */
export function shellClass(): MergeClass {
  const key = 'facade||' + '|' + THREE.DoubleSide;
  let c = classes.get(key);
  if (!c) {
    const r: Resolved = { material: new THREE.MeshStandardMaterial(), key, kind: 'facade', role: null, colour: new THREE.Color(1, 1, 1), opacity: 1, roughness: 1, metalness: 0, masonry: 0 };
    const make = () => classMaterial('facade', null, false, THREE.DoubleSide, r);
    const material = make();
    recipes.set(material, make);
    c = { key, material, kind: 'facade', role: null, vertexColour: true, vertexRM: true, alpha: false, uv: false };
    classes.set(key, c);
  }
  return c;
}

/**
 * A per-hero copy of a library material (same recipe, so the same program); materials that are not
 * from the library are returned as they are.
 */
export function instanceMaterial<T extends THREE.Material>(mat: T): T {
  const make = recipes.get(mat);
  if (!make) return mat;
  const m = make() as T;
  m.userData.cmInstanceOf = mat.uuid;
  return m;
}

export function isLibraryMaterial(mat: THREE.Material) {
  return recipes.has(mat);
}

export function libraryStats() {
  return { canonical: canonical.size, classes: classes.size };
}
