import * as THREE from 'three';
import type { TreeForm } from '../data';
import { bareGeometry } from './bareTrees';
import { loadCanopy, type CanopyShells } from './canopy';
import { impostorUniforms } from './impostors';
import { bareSegments, bareStrokes, finish, hullRadius, solidCrown, solidMesh, solidTrunk, type Hull } from './solidTrees';
import { TreeShadows, type CasterKind } from './treeShadows';
import { bulbColour, TRUNK, windStrand, type ChunkLOD, type TreeItem, type TreeSet } from './trees';

/**
 * Cheap trees for the low preset (and near-only tree shadows at low + medium), its own chunk: src/landscape.ts
 * imports it after buildTrees() and src/main.ts awaits `land.ready` before the warm-up.
 *
 * low     every 64 m cell's LOD0 + LOD1 is replaced by solid crowns (ChunkLOD.solid): one opaque, low-poly hull per
 *         crown form (~140 tris, the silhouette of that form's LOD0 crown: per height band and sector the furthest
 *         leaf blob, smoothed) with its trunk, coloured per instance (the seasonal crown colour; aBark for the
 *         trunk) and shaded by a baked vertex AO. No alpha test, no discard: early-Z works. Leaf-off trees
 *         (aLeaf < 0.35) draw as a few solid branch strokes (trunk, main limbs, one twig in three of the form's
 *         LOD0 wood); thinning crowns shrink a little. One InstancedMesh per kind per cell, culled per cell.
 *         Dense woods away from paths draw as canopy shells (src/landscape/canopy.ts, public/data/canopy.json);
 *         the trees under them are dropped from the solid crowns and moved out of the impostors and far blocks.
 *         Impostors switch to their solid look (impostorUniforms.uImpSolid).
 * medium  trees look as at high.
 * both    only trees within NEAR_CAST m of the camera cast real shadows (TreeShadows: shadow-only proxies on
 *         layer 3 refilled as the camera moves); every other tree's mesh stops casting and gets a soft ground
 *         blob offset along the sun (one instanced draw). high / ultra: unchanged.
 * Every program exists at load (warm stand-ins, and the warm-up sees every caster with its original flag).
 */
const NEAR_CAST = 60;
/** m the casters reach further, by mode: the solid crowns are cheap, medium's real ones are not */
const REST = { low: 60, near: 24, full: 0 };
/** leaf density below which a deciduous tree draws as bare branch strokes at low */
const BARE = 0.35;

type Mode = 'low' | 'near' | 'full';
const modeOf = (q: string): Mode => (q === 'low' ? 'low' : q === 'medium' ? 'near' : 'full');

// ---------------------------------------------------------------------------- install
export async function installTreeLow(set: TreeSet, quality: string) {
  const inner = set.inner;
  const solids = new Map<string, THREE.BufferGeometry>();
  /** solid kind of a tree at low: 'c:<form>' crown + trunk, 'b:<form>' bare strokes */
  const formOf = (it: TreeItem) => it.arch.split(':')[0] as TreeForm;
  const kindOf = (it: TreeItem) => {
    const conifer = inner.arch(it.arch).conifer;
    return `${!conifer && it.leaf < BARE ? 'b' : 'c'}:${formOf(it)}`;
  };
  const solidGeo = (kind: string) => {
    let g = solids.get(kind);
    if (!g) {
      const form = kind.slice(2) as TreeForm;
      const a = inner.arch(`${form}:0`);
      if (kind[0] === 'b') g = bareStrokes(form, a.strands);
      else {
        const crown = solidCrown(a.crown, a.conifer, form.length * 7.3);
        crown.computeBoundingBox();
        const top = Math.max(TRUNK[form].fork + 0.05, crown.boundingBox!.min.y + 0.1);
        g = finish([crown, solidTrunk(form, top)]);
        g.userData.hull = crown.userData.hull;
      }
      solids.set(kind, g);
    }
    return g;
  };
  const fit = new THREE.Matrix4(), inv = new THREE.Matrix4(), rel = new THREE.Matrix4();
  /** the instance matrix of a tree at low (thinning crowns a little narrower) */
  const lowMatrix = (it: TreeItem, out: THREE.Matrix4) => {
    out.copy(it.m);
    if (it.leaf < 0.9 && !inner.arch(it.arch).conifer && it.leaf >= BARE) {
      const s = 0.78 + 0.22 * (it.leaf / 0.9);
      out.multiply(fit.makeScale(s, 1, s));
    }
    return out;
  };

  const shadows = new TreeShadows(set);
  set.group.add(shadows);
  // the low kinds' proxies and the medium (real geometry) ones, made on first use
  let lowKinds: CasterKind[] | null = null, nearKinds: CasterKind[] | null = null;

  let canopy: CanopyShells | null = null;
  let lowBuilt: Promise<void> | null = null;
  const hidden = new Set<string>();
  /** LOD2 / far-block instances moved away while a shell stands in for them: [mesh, index, original matrix] */
  const moved: [THREE.InstancedMesh, number, THREE.Matrix4][] = [];
  const buildLow = async () => {
    canopy = await loadCanopy(inner).catch((e) => { console.warn('canopy shells', e); return null; });
    if (canopy) {
      for (const id of canopy.hide) hidden.add(id);
      set.group.add(canopy.group);
      canopy.group.updateMatrixWorld(true);
    }
    const byKind = new Map<string, TreeItem[]>();
    for (const lod of set.lods) {
      const items = inner.cells.get(lod.name.slice('trees:cell:'.length)) ?? [];
      const solid = new THREE.Group();
      solid.name = 'trees:solid';
      solid.visible = false;
      solid.matrixAutoUpdate = false;
      inv.copy(lod.matrix).invert();
      const kinds = new Map<string, TreeItem[]>();
      for (const it of items) {
        if (hidden.has(it.t.id)) continue;
        const k = kindOf(it);
        (kinds.get(k) ?? kinds.set(k, []).get(k)!).push(it);
        (byKind.get(k) ?? byKind.set(k, []).get(k)!).push(it);
      }
      for (const [k, list] of [...kinds].sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
        const im = solidMesh(solidGeo(k), list.length);
        const bark = im.geometry.getAttribute('aBark') as THREE.InstancedBufferAttribute;
        list.forEach((it, i) => {
          im.setMatrixAt(i, rel.multiplyMatrices(inv, lowMatrix(it, fit.clone())));
          im.setColorAt(i, k[0] === 'b' ? it.bark : it.colour);
          bark.setXYZ(i, it.bark.r, it.bark.g, it.bark.b);
        });
        im.instanceColor!.needsUpdate = true;
        im.computeBoundingSphere();
        im.name = `trees:solid:${k}:${lod.name.slice(11)}`;
        im.userData.treeIds = list.map((it) => it.t.id);
        im.userData.treeSpecies = list.map((it) => it.sp);
        im.castShadow = false; // TreeShadows casts for the near ones
        im.receiveShadow = true;
        solid.add(im);
      }
      lod.userData.solid = solid;
      lod.add(solid);
      solid.updateMatrixWorld(true);
    }
    lowKinds = [...byKind].map(([k, items]) => ({ name: k, geo: solidGeo(k), items, matrix: lowMatrix, solid: true }));
    shadows.addKinds(lowKinds);
    if (lights) lowLights = buildLowLights();
  };

  // string lights (the 'trees:lights' Points): at low the bulbs go round the solid crown's surface (or the strokes of a
  // leaf-off tree) instead of the LOD0 limbs inside it; same material, a second geometry swapped in
  const lights = set.group.getObjectByName('trees:lights') as THREE.Points | undefined;
  const fullLights = lights?.geometry;
  let lowLights: THREE.BufferGeometry | null = null;
  const buildLowLights = () => {
    const pos: number[] = [], col: number[] = [], seed: number[] = [];
    const m = new THREE.Matrix4(), p = new THREE.Vector3();
    for (const items of inner.cells.values()) for (const it of items) {
      const lit = it.t.lights;
      if (!lit) continue;
      THREE.MathUtils.seededRandom(Number(it.t.id.replace(/\D/g, '')) || 1); // deterministic per tree
      const rand = () => THREE.MathUtils.seededRandom();
      const colour = new THREE.Color(lit.colour && /^#[0-9a-f]{6}$/i.test(lit.colour) ? lit.colour : '#ffd9a0');
      const density = THREE.MathUtils.clamp(lit.density ?? 1, 0.3, 3);
      lowMatrix(it, m);
      const r = Math.hypot(m.elements[0], m.elements[1], m.elements[2]), h = it.t.h;
      const add = (q: THREE.Vector3) => {
        pos.push(q.x, q.y, q.z);
        bulbColour(colour, rand, col);
        seed.push(rand());
      };
      const A = new THREE.Vector3(), B = new THREE.Vector3();
      /** a hand-wound strand (trees.ts windStrand) round the unit-space segment a -> b, radius rr0 -> rr1 m */
      const helix = (a: THREE.Vector3, b: THREE.Vector3, rr0: number, rr1: number, pitch: number, sp: number, sag = 0) =>
        windStrand(A.copy(a).applyMatrix4(m), B.copy(b).applyMatrix4(m), rr0, rr1, pitch, sp, rand() * 6.28, add, rand, sag);
      const kind = kindOf(it), form = kind.slice(2) as TreeForm;
      if (kind[0] === 'b') {
        // the trunk and main limbs as the low tree draws them: an open, uneven wrap up the trunk, looser along the
        // limbs (drooping between wraps, some left bare, some not run out to the tip)
        const segs = bareSegments(form, inner.arch(`${form}:0`).strands), tr = TRUNK[form].trunkR;
        segs.forEach(([a, b, r0, r1], i) => {
          const trunk = i === 0 || r0 >= tr * 0.6 * 1.15;
          if (!trunk && rand() > 0.85) return;
          const end = trunk ? b : a.clone().lerp(b, 0.75 + rand() * 0.25);
          helix(a, end, r0 * r * 1.35 + 0.03, r1 * r * 1.35 + 0.025, (trunk ? 0.26 + rand() * 0.16 : 0.32 + rand() * 0.2) / density,
            (trunk ? 0.15 : 0.17) / density, trunk ? 0 : 0.04);
        });
        continue;
      }
      const hull = solidGeo(kind).userData.hull as Hull;
      // trunk up to the crown, then two strands spiralling over the crown's surface (not underneath)
      const tR = TRUNK[form].trunkR * r * 1.3 + 0.02;
      helix(new THREE.Vector3(0, Math.max(0.03, 0.35 / h), 0), new THREE.Vector3(0, hull.y0 + hull.dy * 0.5, 0), tR, tR,
        (0.26 + rand() * 0.16) / density, 0.15 / density);
      const ya = hull.y0 + hull.dy * 0.7, yb = hull.y1 - hull.dy * 0.25;
      const turns = Math.max(3, Math.round(((yb - ya) * h) / 0.8));
      const around = 2 * Math.PI * r * 0.7;
      const steps = Math.round((turns * around) / (0.24 / density));
      for (const phase of [0, Math.PI]) for (let i = 0; i <= steps; i++) {
        const f = i / steps, ang = f * turns * Math.PI * 2 + phase, y = ya + f * (yb - ya);
        if (rand() < 0.04) continue; // a gap where the strand tucks into the crown
        const rad = hullRadius(hull, y, ang) * (1.02 + rand() * 0.06) + 0.06 / r;
        add(p.set(Math.cos(ang) * rad, y, Math.sin(ang) * rad).applyMatrix4(m));
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('aCol', new THREE.Float32BufferAttribute(col, 3));
    g.setAttribute('aSeed', new THREE.Float32BufferAttribute(seed, 1));
    g.computeBoundingSphere();
    g.computeBoundingBox();
    return g;
  };
  const buildNear = () => {
    const byArch = new Map<string, TreeItem[]>();
    for (const items of inner.cells.values()) for (const it of items) (byArch.get(it.arch) ?? byArch.set(it.arch, []).get(it.arch)!).push(it);
    nearKinds = [];
    for (const [key, items] of [...byArch].sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
      const a = inner.arch(key);
      const bare = items.filter((it) => inner.isBare(it));
      if (!bare.length) {
        nearKinds.push({ name: `crown:${key}`, geo: a.crown, items, leaf: true });
        nearKinds.push({ name: `wood:${key}`, geo: a.wood, items });
        continue;
      }
      // leaf-off trees cast through their bare wood (and a crown only while some leaves hang on)
      const crowned = items.filter((it) => inner.hasCrown(it)), leafy = items.filter((it) => !inner.isBare(it));
      if (crowned.length) nearKinds.push({ name: `crown:${key}`, geo: a.crown, items: crowned, leaf: true });
      if (leafy.length) nearKinds.push({ name: `wood:${key}`, geo: a.wood, items: leafy });
      nearKinds.push({ name: `bare:${key}`, geo: bareGeometry(inner, key)!.wood, items: bare, bare: true });
    }
    shadows.addKinds(nearKinds);
  };

  /** the cells' own tree meshes (LOD0 / LOD1 crowns and wood): castShadow as built */
  const own: THREE.Mesh[] = [];
  for (const lod of set.lods) for (const l of lod.levels.slice(0, 2)) l.object.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) { own.push(o as THREE.Mesh); o.userData.cast0 = o.castShadow; }
  });
  const lod2: THREE.InstancedMesh[] = [];
  set.group.traverse((o) => {
    const im = o as THREE.InstancedMesh;
    if (im.isInstancedMesh && (im.userData.lodLevel === 2)) lod2.push(im);
  });

  let mode: Mode = 'full';
  let warming = false;
  const apply = () => {
    const low = mode === 'low' && !!lowKinds;
    for (const lod of set.lods as ChunkLOD[]) {
      const s = lod.userData.solid as THREE.Object3D | undefined;
      lod.solid = low && s ? s : null;
      if (s && !low) s.visible = warming;
    }
    for (const m of own) m.castShadow = warming || mode === 'full' ? !!m.userData.cast0 : false;
    if (canopy) canopy.group.visible = low || warming;
    impostorUniforms.uImpSolid.value = low ? 1 : 0;
    if (lights && fullLights) lights.geometry = low && lowLights ? lowLights : fullLights;
    // the trees a shell stands in for: out of the impostors and far blocks
    if (low && !moved.length && hidden.size) {
      for (const im of lod2) {
        const ids = im.userData.treeIds as string[] | undefined;
        ids?.forEach((id, i) => {
          if (!hidden.has(id)) return;
          const m = new THREE.Matrix4();
          im.getMatrixAt(i, m);
          moved.push([im, i, m]);
          im.setMatrixAt(i, fit.makeTranslation(0, -1e4, 0));
          im.instanceMatrix.needsUpdate = true;
        });
      }
    } else if (!low && moved.length) {
      for (const [im, i, m] of moved) { im.setMatrixAt(i, m); im.instanceMatrix.needsUpdate = true; }
      moved.length = 0;
    }
    shadows.setActive(mode === 'full' ? null : low ? lowKinds : mode === 'near' ? nearKinds : null, NEAR_CAST, REST[mode], warming);
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'trees' } }));
  };

  const setQuality = async (q: string) => {
    mode = modeOf(q);
    if (mode === 'low' && !lowKinds) {
      lowBuilt ??= buildLow();
      await lowBuilt;
      if (mode !== 'low') return;
    }
    if (mode === 'near' && !nearKinds) buildNear();
    apply();
  };

  // warm stand-ins: the solid program and its plain instanced depth variant exist whatever the starting preset
  const warm = solidMesh(solidGeo('c:round'), 1);
  warm.name = 'trees:solid-warm';
  warm.visible = false;
  warm.castShadow = true;
  warm.layers.set(3);
  warm.updateMatrixWorld(true);
  set.group.add(warm);
  // the warm-up compiles every caster's depth variant: show every original caster and every proxy for it
  addEventListener('cmusim:warmup', (e) => {
    warming = (e as CustomEvent<{ phase?: string }>).detail?.phase === 'begin';
    apply();
  });

  set.low = { setQuality: (q) => void setQuality(q) };
  await setQuality(quality);
}
