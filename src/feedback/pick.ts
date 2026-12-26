import * as THREE from 'three';
import type { Building, LandObject, LoadedData, Part, Tree, XY } from '../data';
import { BID_USE } from '../buildings';
import { inRings, ringArea } from '../landscape/util';
import type { Owner, PickIdentity, LandscapeGroup, LandscapePick } from './types';

/**
 * What is under the crosshair, identified as precisely as the data allows. Runs only on demand (a key press):
 * nothing here is per-frame.
 *
 *   procedural buildings  ColliderSet ('procedural' body) → face → building (bid) → part (footprint + height)
 *   hero models           three raycast of the visible LOD → model:<osm> root → per-triangle source table
 *                         (glb node + material) of the merged LOD0 mesh
 *   landscape objects     InstancedMesh `objects:<type>` → userData.ids[instanceId] (src/landscape/objects.ts),
 *                         else the nearest spec object of that type
 *   trees                 InstancedMesh `trees:*` → userData.treeIds / treeSpecies[instanceId] (src/landscape/trees.ts),
 *                         else the nearest tree in trees.json
 *   lines, steps, ramps,  merged 64 m tile meshes: the nearest spec feature of the matching kind to the hit point
 *   streets, plants       (match: 'nearest', matchDistance in m)
 *   bridges               userData.deck on the deck mesh
 *   terrain               ray march against terrain.heightAt(), ground class from the class map
 *   sky                   nothing within FAR
 */

const FAR = 2500;
/** a mesh this close behind the terrain hit still counts (draped decals, steps cut into the lidar surface) */
const DECAL = 0.08;
/** never ray-tested as meshes: handled separately (terrain, procedural) or not content */
const SKIP = new Set(['terrain', 'buildings', 'SkyDome', 'Precipitation', 'LightningBolt', 'grass-ring', 'lampLights', 'feedback']);
const METAL = new Set(['fence', 'picket_fence', 'railing', 'handrail', 'guardrail', 'rope_fence', 'chainlink_fence']);

/** Geometry to draw over the picked thing: world-space triangles. */
export interface Overlay { geometry: THREE.BufferGeometry; matrix: THREE.Matrix4 }

export interface PickResult {
  identity: PickIdentity;
  /** three.js hit point (null: sky) */
  point: THREE.Vector3 | null;
  distance: number;
  /** world bounds of the picked thing (three.js frame) */
  box: THREE.Box3 | null;
  overlays: Overlay[];
}

/** What the picker needs from the app (window.cmusim has all of it). */
export interface PickContext {
  scene: THREE.Scene;
  terrain: { heightAt(x: number, y: number): number; ground?: { classAt(x: number, y: number): string } };
  player?: { collider?: unknown };
  data: LoadedData;
}

interface ColliderLike {
  raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number, filter?: (id: string) => boolean): (THREE.Intersection & { cmBody?: string }) | null;
  sourceAt?(hit: unknown): { id: string; mesh: THREE.Mesh; vertex: number } | null;
}

const _m = new THREE.Matrix4(), _v = new THREE.Vector3(), _w = new THREE.Vector3();
const local = (p: THREE.Vector3): [number, number, number] => [p.x, -p.z, p.y];
const r2 = (v: number) => Math.round(v * 100) / 100;

export class Picker {
  private readonly raycaster = new THREE.Raycaster();
  private readonly centre = new THREE.Vector2(0, 0);
  private treeById: Map<string, Tree> | null = null;
  private buildingIndex: Map<Building, number> | null = null;

  constructor(private readonly ctx: PickContext) {}

  /** Pick at normalized device coords (default: the crosshair). */
  pick(camera: THREE.Camera, ndc: THREE.Vector2 = this.centre): PickResult {
    camera.updateMatrixWorld();
    const rc = this.raycaster;
    rc.setFromCamera(ndc, camera);
    rc.near = 0;
    rc.far = FAR;
    const ray = rc.ray;

    // 1. terrain (ray march) and procedural buildings (BVH) bound the mesh search
    const terrainD = this.marchTerrain(ray, FAR);
    let far = terrainD ?? FAR;
    const coll = this.collider();
    let procHit: ReturnType<ColliderLike['raycastFirst']> = null;
    if (coll) {
      procHit = coll.raycastFirst(ray, THREE.FrontSide, 0, far, (id) => id === 'procedural');
      if (procHit) far = procHit.distance;
    }

    // 2. visible meshes (LOD levels as last rendered), nearest first. Paint, kerbs and steps sit on (or a few cm
    //    into) the lidar surface, so they win over the terrain within DECAL m.
    const margin = procHit ? 0.01 : DECAL;
    rc.far = far + margin;
    const hits: THREE.Intersection[] = [];
    const cands: THREE.Mesh[] = [];
    this.collect(this.ctx.scene, cands);
    if (!coll) {
      const b = this.ctx.scene.getObjectByName('buildings') as THREE.Mesh | undefined;
      if (b?.isMesh && b.visible) cands.push(b);
    }
    for (const m of cands) m.raycast(rc, hits);
    hits.sort((a, b) => a.distance - b.distance);
    const hit = hits.find((h) => h.distance <= far + margin);

    if (hit) return this.identifyMesh(hit, ray);
    if (procHit && coll) return this.identifyProcedural(procHit, coll);
    if (terrainD != null) return this.identifyTerrain(ray.at(terrainD, new THREE.Vector3()), terrainD);
    return this.identifySky(camera);
  }

  private collider(): ColliderLike | null {
    const c = this.ctx.player?.collider as ColliderLike | undefined;
    return c && typeof c.raycastFirst === 'function' && typeof c.sourceAt === 'function' ? c : null;
  }

  private collect(o: THREE.Object3D, out: THREE.Mesh[]) {
    if (!o.visible || SKIP.has(o.name)) return;
    const m = o as THREE.Mesh;
    if (m.isMesh && m.layers.isEnabled(0)) out.push(m); // invisible collision proxies were skipped above
    for (const c of o.children) this.collect(c, out);
  }

  /** first crossing of the ray below the terrain surface (coarse march, then bisection) */
  private marchTerrain(ray: THREE.Ray, far: number): number | null {
    const h = (t: number) => { ray.at(t, _v); return _v.y - this.ctx.terrain.heightAt(_v.x, -_v.z); };
    let t0 = 0, f0 = h(0);
    if (f0 < 0) return 0;
    for (let t = 0.25; t <= far; t += Math.max(0.25, t * 0.02)) {
      const f = h(t);
      if (f < 0) {
        let a = t0, b = t;
        for (let k = 0; k < 24; k++) { const c = (a + b) / 2; if (h(c) < 0) b = c; else a = c; }
        return b;
      }
      t0 = t; f0 = f;
    }
    void f0;
    return null;
  }

  // ------------------------------------------------------------------ identification
  private areaAt(x: number, y: number): string | null {
    for (const a of this.ctx.data.landscape.areas) if (a.boundary?.length > 2 && inRings([a.boundary], x, y)) return a.area;
    return null;
  }

  private base(hit: THREE.Intersection) {
    const mesh = hit.object as THREE.Mesh;
    const mat = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
    const [x, y] = local(hit.point);
    return { mesh: mesh.name || mesh.type, material: mat?.name || mat?.type, instanceId: hit.instanceId, faceIndex: hit.faceIndex ?? undefined, area: this.areaAt(x, y) };
  }

  private identifyMesh(hit: THREE.Intersection, ray: THREE.Ray): PickResult {
    const o = hit.object as THREE.Mesh;
    const name = o.name ?? '';
    for (let p: THREE.Object3D | null = o; p; p = p.parent) {
      if (p.name.startsWith('model:')) return this.identifyHero(hit, p);
      if (p.name === 'bridges') return this.identifyBridge(hit);
    }
    if (name.startsWith('objects:') && (o as THREE.InstancedMesh).isInstancedMesh) return this.identifyObject(hit);
    if (name.startsWith('trees:') && (o as THREE.InstancedMesh).isInstancedMesh) return this.identifyTree(hit);
    if (name.startsWith('lines:')) return this.identifyLine(hit);
    if (name.startsWith('steps:') || name.startsWith('ramps:') || name.startsWith('handrails:')) return this.identifyStructure(hit);
    if (name.startsWith('streets:')) return this.identifyStreet(hit);
    if (name.startsWith('plants')) return this.identifySurface(hit, 'plants');
    if (name === 'buildings') return this.identifyProceduralFace(hit, hit.faceIndex ?? 0);
    void ray;
    const b = this.base(hit);
    return {
      identity: { kind: 'other', owner: 'renderer', label: `${b.mesh}${hit.instanceId != null ? ` #${hit.instanceId}` : ''}`, ...b },
      point: hit.point.clone(), distance: hit.distance, box: boxOf([meshOverlay(o, hit.instanceId)]), overlays: [meshOverlay(o, hit.instanceId)],
    };
  }

  // ---- procedural buildings
  private identifyProcedural(hit: NonNullable<ReturnType<ColliderLike['raycastFirst']>>, coll: ColliderLike): PickResult {
    const src = coll.sourceAt!(hit);
    const mesh = src?.mesh ?? (this.ctx.scene.getObjectByName('buildings') as THREE.Mesh);
    const face = src ? Math.floor(src.vertex / 3) : 0;
    return this.identifyProceduralFace({ ...hit, object: mesh } as THREE.Intersection, face);
  }

  private identifyProceduralFace(hit: THREE.Intersection, face: number): PickResult {
    const mesh = hit.object as THREE.Mesh;
    const bidAttr = mesh.geometry.getAttribute('bid');
    const bi = bidAttr ? bidAttr.getX(face * 3) % BID_USE : -1;
    const b = this.ctx.data.buildings[bi];
    const [x, y, z] = local(hit.point);
    const base = { ...this.base(hit), faceIndex: face };
    if (!b) {
      return { identity: { kind: 'other', owner: 'procedural-pipeline', label: 'procedural building (unknown)', ...base }, point: hit.point.clone(), distance: hit.distance, box: null, overlays: [] };
    }
    const part = partAt(b, x, y, z);
    // overlay: every triangle of this building
    const pos = mesh.geometry.getAttribute('position');
    const tris: number[] = [];
    for (let v = 0, n = bidAttr.count; v < n; v += 3) {
      if (bidAttr.getX(v) % BID_USE !== bi) continue;
      for (let k = 0; k < 3; k++) tris.push(pos.getX(v + k), pos.getY(v + k), pos.getZ(v + k));
    }
    const overlay = { geometry: triGeometry(tris), matrix: mesh.matrixWorld.clone() };
    const box = part ? partBox(part) : boxOf([overlay]);
    return {
      identity: {
        kind: 'building', owner: 'procedural-pipeline', ...base,
        label: `${b.name || '(unnamed building)'} ${b.id}${part ? ` · part ${part.id} · ${part.heightSource} ${part.height.toFixed(1)} m` : ''}`,
        osm: b.id, name: b.name, type: b.type, flags: b.flags ?? [],
        part: part ? {
          id: part.id, kind: part.kind, heightSource: part.heightSource, height: r2(part.height), top: r2(part.top), bottom: r2(part.bottom),
          roofShape: part.roofShape, roofSource: part.roofSource, lidarHeight: part.lidarHeight, delta: part.delta,
        } : null,
      },
      point: hit.point.clone(), distance: hit.distance, box, overlays: [overlay],
    };
  }

  // ---- heroes
  private identifyHero(hit: THREE.Intersection, root: THREE.Object3D): PickResult {
    const osm = root.name.slice('model:'.length);
    const b = this.ctx.data.buildings.find((x) => x.id === osm);
    const mesh = hit.object as THREE.Mesh;
    const hero = (root.userData.hero ?? {}) as { slug?: string | null; url?: string };
    const bh = b as (Building & { hero?: { slug?: string } }) | undefined;
    const sources = mesh.userData.sources as { node: string; material: string; start: number; count: number }[] | undefined;
    const face = hit.faceIndex ?? -1;
    const src = sources?.find((s) => face >= s.start && face < s.start + s.count) ?? null;
    const lod: 0 | 1 = mesh.name.startsWith('shell:') ? 1 : 0;
    // overlay: the triangles of the hit source node (or the whole mesh)
    const g = mesh.geometry, idx = g.index, pos = g.getAttribute('position');
    const tris: number[] = [];
    const [t0, t1] = src ? [src.start, src.start + src.count] : [0, (idx ? idx.count : pos.count) / 3];
    for (let t = t0; t < t1 && tris.length < 9 * 200000; t++) {
      for (let k = 0; k < 3; k++) {
        const v = idx ? idx.getX(t * 3 + k) : t * 3 + k;
        tris.push(pos.getX(v), pos.getY(v), pos.getZ(v));
      }
    }
    const overlay = { geometry: triGeometry(tris), matrix: mesh.matrixWorld.clone() };
    const base = this.base(hit);
    const slug = hero.slug ?? bh?.hero?.slug ?? null;
    return {
      identity: {
        kind: 'hero', owner: 'hero-model', ...base,
        label: `${b?.name || 'hero'} ${osm} (${slug ?? 'hero'}) · ${src ? `${src.node} / ${src.material}` : mesh.name}${lod ? ' · far shell' : ''}`,
        osm, name: b?.name ?? '', slug, glb: hero.url ?? b?.model ?? null, lod,
        node: src?.node ?? null, nodeMaterial: src?.material ?? null,
      },
      point: hit.point.clone(), distance: hit.distance, box: boxOf([overlay]), overlays: [overlay],
    };
  }

  // ---- landscape objects
  private identifyObject(hit: THREE.Intersection): PickResult {
    const inst = hit.object as THREE.InstancedMesh;
    const id = hit.instanceId ?? 0;
    const type = inst.name.split(':')[1] ?? null;
    const ids = inst.userData.ids as string[] | undefined;
    let specId = ids?.[id] ?? null;
    let match: 'exact' | 'nearest' = 'exact';
    let matchDistance: number | undefined;
    if (!specId) {
      match = 'nearest';
      instancePosition(inst, id, _w);
      const [x, y] = local(_w);
      let best: LandObject | null = null, bd = Infinity;
      for (const o of this.ctx.data.landscape.objects) {
        if (type && o.type !== type) continue;
        const d = Math.hypot(o.x - x, o.y - y);
        if (d < bd) { bd = d; best = o; }
      }
      if (best && bd < 3) { specId = best.id; matchDistance = r2(bd); }
    }
    // overlay: every part (hard / emissive / glass / foliage / tinted) of this instance in its tile
    const parts = siblings(inst, (s) => s.userData.objectKey === inst.userData.objectKey);
    const overlays = parts.map((s) => meshOverlay(s, id));
    const area = specId?.includes(':') ? specId.split(':')[0] : null;
    const obj = specId ? this.ctx.data.landscape.objects.find((o) => o.id === specId) : undefined;
    const ident: LandscapePick = {
      kind: 'landscape', owner: 'landscape-spec', ...this.base(hit), group: 'object', source: 'spec',
      specId, type: obj?.type ?? type, match, matchDistance,
      label: `${type ?? 'object'} ${specId ?? '(unknown id)'}`,
    };
    if (area) ident.area = area;
    return { identity: ident, point: hit.point.clone(), distance: hit.distance, box: boxOf(overlays), overlays };
  }

  // ---- trees
  private identifyTree(hit: THREE.Intersection): PickResult {
    const inst = hit.object as THREE.InstancedMesh;
    const k = hit.instanceId ?? 0;
    const ids = inst.userData.treeIds as string[] | undefined;
    const species = inst.userData.treeSpecies as (string | null)[] | undefined;
    this.treeById ??= new Map(this.ctx.data.trees.map((t) => [t.id, t]));
    let tree: Tree | undefined = ids ? this.treeById.get(ids[k]) : undefined;
    let match: 'exact' | 'nearest' = 'exact';
    if (!tree) {
      match = 'nearest';
      instancePosition(inst, k, _w);
      const [x, y] = local(_w);
      let bd = Infinity;
      for (const t of this.ctx.data.trees) { const d = Math.hypot(t.x - x, t.y - y); if (d < bd) { bd = d; tree = t; } }
    }
    const sp = species?.[k] ?? tree?.species ?? null;
    // overlay: crown + wood of this tree at the shown LOD level
    const overlays: Overlay[] = [];
    for (const s of siblings(inst, () => true)) {
      const sids = s.userData.treeIds as string[] | undefined;
      const j = sids && tree ? sids.indexOf(tree.id) : s === inst ? k : -1;
      if (j >= 0) overlays.push(meshOverlay(s, j));
    }
    const area = tree?.id.includes(':') ? tree.id.split(':')[0] : undefined;
    const owner: Owner = tree?.id.includes(':') ? 'landscape-spec' : 'procedural-pipeline';
    return {
      identity: {
        kind: 'tree', owner, ...this.base(hit), ...(area ? { area } : {}),
        label: `tree ${tree?.id ?? '?'} · ${sp ?? 'species ?'}${tree ? ` · ${tree.h.toFixed(1)} m` : ''}`,
        treeId: tree?.id ?? '?', species: sp, treeKind: tree?.kind, h: tree?.h, r: tree?.r, match,
      },
      point: hit.point.clone(), distance: hit.distance, box: boxOf(overlays), overlays,
    };
  }

  // ---- lines (walls, curbs, hedges, fences ...)
  private identifyLine(hit: THREE.Intersection): PickResult {
    const name = hit.object.name;
    const [x, y] = local(hit.point);
    const want = name.startsWith('lines:hedge') ? (t: string) => t === 'hedge'
      : name.startsWith('lines:chainlink') ? (t: string) => t === 'chainlink_fence'
      : name.startsWith('lines:metalwork') ? (t: string) => METAL.has(t)
      : (t: string) => !METAL.has(t) && t !== 'hedge' && t !== 'bollard_row';
    let best = -1, bd = Infinity;
    this.ctx.data.landscape.lines.forEach((l, i) => {
      if (!want(l.type)) return;
      const d = polyDist(l.closed ? [...l.path, l.path[0]] : l.path, x, y);
      if (d < bd) { bd = d; best = i; }
    });
    const l = this.ctx.data.landscape.lines[best];
    return this.landscapeResult(hit, 'line', l ? { specId: l.id, type: l.type, d: bd, bounds: pathBounds(l.path, l.width / 2 + 0.3) } : null);
  }

  // ---- steps, ramps, handrails
  private identifyStructure(hit: THREE.Intersection): PickResult {
    const name = hit.object.name;
    const [x, y] = local(hit.point);
    const L = this.ctx.data.landscape;
    const cands: { id: string; type: 'steps' | 'ramp'; quad: XY[] }[] = [];
    if (!name.startsWith('ramps:')) for (const s of L.steps) cands.push({ id: s.id, type: 'steps', quad: [s.bottom[0], s.bottom[1], s.top[1], s.top[0]] });
    if (!name.startsWith('steps:')) for (const r of L.ramps ?? []) cands.push({ id: r.id, type: 'ramp', quad: [r.bottom[0], r.bottom[1], r.top[1], r.top[0]] });
    let best: (typeof cands)[number] | null = null, bd = Infinity;
    for (const c of cands) {
      const d = inRings([c.quad], x, y) ? 0 : polyDist([...c.quad, c.quad[0]], x, y);
      if (d < bd) { bd = d; best = c; }
    }
    const group: LandscapeGroup = name.startsWith('handrails:') ? 'handrail' : best?.type ?? 'steps';
    return this.landscapeResult(hit, group, best ? { specId: best.id, type: best.type, d: bd, bounds: pathBounds(best.quad, 0.6) } : null);
  }

  // ---- streets: paint, curbs, fixtures (spec features have ids; OSM ones are streets.json indices)
  private identifyStreet(hit: THREE.Intersection): PickResult {
    const name = hit.object.name;
    const [x, y] = local(hit.point);
    const S = this.ctx.data.streets, L = this.ctx.data.landscape;
    type C = { group: LandscapeGroup; source: 'spec' | 'streets'; specId: string | null; type: string; index?: number; d: number; bounds: [number, number, number, number] };
    let best: C | null = null;
    const offer = (c: C) => { if (!best || c.d < best.d) best = c; };
    if (name.startsWith('streets:paint')) {
      const mk = (m: { id?: string; path: XY[]; style: string; colour: string; width: number }, i: number, source: 'spec' | 'streets') =>
        offer({ group: 'marking', source, specId: m.id ?? null, type: `${m.colour} ${m.style}`, index: source === 'streets' ? i : undefined,
          d: Math.max(0, polyDist(m.path, x, y) - m.width / 2), bounds: pathBounds(m.path, m.width / 2 + 0.2) });
      const cw = (c: { id?: string; a: XY; b: XY; width: number; style: string }, i: number, source: 'spec' | 'streets') =>
        offer({ group: 'crosswalk', source, specId: c.id ?? null, type: `crosswalk ${c.style}`, index: source === 'streets' ? i : undefined,
          d: Math.max(0, polyDist([c.a, c.b], x, y) - c.width / 2), bounds: pathBounds([c.a, c.b], c.width / 2 + 0.2) });
      (L.markings ?? []).forEach((m, i) => mk(m, i, 'spec'));
      S.markings.forEach((m, i) => mk(m, i, 'streets'));
      (L.crosswalks ?? []).forEach((c, i) => cw(c, i, 'spec'));
      S.crosswalks.forEach((c, i) => cw(c, i, 'streets'));
    } else if (name.startsWith('streets:curbs')) {
      S.curbs.forEach((c, i) => offer({ group: 'curb', source: 'streets', specId: null, type: 'curb', index: i, d: polyDist(c.path, x, y), bounds: pathBounds(c.path, 0.5) }));
      L.lines.forEach((l) => { if (l.type === 'curb') offer({ group: 'curb', source: 'spec', specId: l.id, type: 'curb', d: polyDist(l.path, x, y), bounds: pathBounds(l.path, 0.5) }); });
    } else {
      S.fixtures.forEach((f, i) => offer({ group: 'fixture', source: 'streets', specId: null, type: f.type, index: i, d: Math.hypot(f.x - x, f.y - y), bounds: [f.x - 0.8, f.y - 0.8, f.x + 0.8, f.y + 0.8] }));
    }
    const b = best as C | null;
    const res = this.landscapeResult(hit, b?.group ?? 'marking', b ? { specId: b.specId, type: b.type, d: b.d, bounds: b.bounds } : null, b?.source ?? 'streets');
    const id = res.identity as LandscapePick;
    if (b?.index != null) id.index = b.index;
    if (b?.source === 'streets') {
      id.owner = 'procedural-pipeline';
      const road = nearestRoad(S.roads, x, y);
      id.label = `${b.type} (streets.json ${b.group} #${b.index})${road ? ` on ${road}` : ''}`;
    }
    return res;
  }

  // ---- plant beds and other surface-bound things
  private identifySurface(hit: THREE.Intersection, group: LandscapeGroup): PickResult {
    const [x, y] = local(hit.point);
    const s = this.surfaceAt(x, y);
    const res = this.landscapeResult(hit, group, s ? { specId: s.id, type: s.type, d: 0, bounds: null } : null);
    // plants: highlight the one instance
    res.overlays = [meshOverlay(hit.object as THREE.Mesh, hit.instanceId)];
    res.box = boxOf(res.overlays);
    return res;
  }

  /** spec steps / ramp whose footprint holds (x, y) (the lidar surface can cover a modelled flight) */
  private structureAt(x: number, y: number): { specId: string; type: 'steps' | 'ramp' } | null {
    const L = this.ctx.data.landscape;
    for (const s of L.steps) if (inRings([[s.bottom[0], s.bottom[1], s.top[1], s.top[0]]], x, y)) return { specId: s.id, type: 'steps' };
    for (const r of L.ramps ?? []) if (inRings([[r.bottom[0], r.bottom[1], r.top[1], r.top[0]]], x, y)) return { specId: r.id, type: 'ramp' };
    return null;
  }

  private surfaceAt(x: number, y: number) {
    let best: { id: string; type: string } | null = null, ba = Infinity;
    for (const s of this.ctx.data.landscape.surfaces) {
      if (!inRings(s.rings, x, y)) continue;
      const a = Math.abs(ringArea(s.rings[0]));
      if (a < ba) { ba = a; best = s; }
    }
    return best;
  }

  /** shared tail for merged landscape meshes: identity + overlay of the hit mesh's triangles near the feature */
  private landscapeResult(hit: THREE.Intersection, group: LandscapeGroup,
    m: { specId: string | null; type: string; d: number; bounds: [number, number, number, number] | null } | null, source: 'spec' | 'streets' = 'spec'): PickResult {
    const base = this.base(hit);
    const area = m?.specId?.includes(':') ? m.specId.split(':')[0] : base.area;
    const ident: LandscapePick = {
      kind: 'landscape', owner: source === 'spec' ? 'landscape-spec' : 'procedural-pipeline', ...base, area,
      group, source, specId: m?.specId ?? null, type: m?.type ?? null, match: 'nearest', matchDistance: m ? r2(m.d) : undefined,
      label: `${group} ${m?.specId ?? '(no spec feature)'}${m?.type ? ` · ${m.type}` : ''}`,
    };
    const overlay = m?.bounds ? trianglesIn(hit.object as THREE.Mesh, m.bounds) : meshOverlay(hit.object as THREE.Mesh, hit.instanceId);
    const overlays = overlay ? [overlay] : [];
    return { identity: ident, point: hit.point.clone(), distance: hit.distance, box: boxOf(overlays), overlays };
  }

  // ---- bridges
  private identifyBridge(hit: THREE.Intersection): PickResult {
    let deck: string | undefined;
    for (let p: THREE.Object3D | null = hit.object; p && !deck; p = p.parent) deck = p.userData.deck as string | undefined;
    const d = deck ? this.ctx.data.bridges.find((b) => b.id === deck) : undefined;
    const ov = meshOverlay(hit.object as THREE.Mesh, hit.instanceId);
    return {
      identity: {
        kind: 'bridge', owner: 'procedural-pipeline', ...this.base(hit), deck: deck ?? '?', name: d?.name ?? '', bridgeKind: d?.kind,
        label: `bridge ${deck ?? '?'}${d?.name ? ` (${d.name})` : ''}${d?.kind ? ` · ${d.kind}` : ''}`,
      },
      point: hit.point.clone(), distance: hit.distance, box: boxOf([ov]), overlays: [ov],
    };
  }

  // ---- terrain and sky
  private identifyTerrain(p: THREE.Vector3, distance: number): PickResult {
    const [x, y, z] = local(p);
    const cls = this.ctx.terrain.ground?.classAt(x, y) ?? 'unknown';
    const s = this.surfaceAt(x, y);
    const area = this.areaAt(x, y);
    const structure = this.structureAt(x, y);
    const box = new THREE.Box3(new THREE.Vector3(p.x - 0.75, p.y - 0.1, p.z - 0.75), new THREE.Vector3(p.x + 0.75, p.y + 0.3, p.z + 0.75));
    return {
      identity: {
        kind: 'terrain', owner: s || structure ? 'landscape-spec' : 'procedural-pipeline', mesh: 'terrain', area,
        label: `terrain · ${cls}${structure ? ` · over ${structure.type} ${structure.specId}` : s ? ` · surface ${s.id}` : ''} · (${x.toFixed(1)}, ${y.toFixed(1)}, ${z.toFixed(2)})`,
        groundClass: cls, surface: s ? { specId: s.id, type: s.type } : null, structure,
      },
      point: p, distance, box, overlays: [],
    };
  }

  private identifySky(camera: THREE.Camera): PickResult {
    const e = new THREE.Euler().setFromQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()), 'YXZ');
    const heading = ((-THREE.MathUtils.radToDeg(e.y) % 360) + 360) % 360;
    const pitch = THREE.MathUtils.radToDeg(e.x);
    const env = (window as unknown as { cmusim?: { env?: { sunElevation?: number; weather?: string; cloudCover?: number } } }).cmusim?.env ?? {};
    return {
      identity: {
        kind: 'sky', owner: 'renderer', mesh: 'SkyDome', label: `sky · heading ${heading.toFixed(0)}° pitch ${pitch.toFixed(0)}°`,
        heading: r2(heading), pitch: r2(pitch), sunElevation: r2(env.sunElevation ?? 0), weather: env.weather ?? '', cloudCover: r2(env.cloudCover ?? 0),
      },
      point: null, distance: Infinity, box: null, overlays: [],
    };
  }

  /** building index lookup (for callers that have a Building and want its bid) */
  indexOf(b: Building): number {
    this.buildingIndex ??= new Map(this.ctx.data.buildings.map((x, i) => [x, i]));
    return this.buildingIndex.get(b) ?? -1;
  }
}

// ---------------------------------------------------------------------------- helpers
/** The part whose footprint holds (x, y) and whose height range holds z; else the nearest footprint. */
function partAt(b: Building, x: number, y: number, z: number): Part | null {
  let best: Part | null = null, score = Infinity;
  for (const p of b.parts) {
    const inside = inRings([p.outer, ...p.holes], x, y);
    const dz = z < p.bottom - 0.3 ? p.bottom - z : z > p.top + 0.3 ? z - p.top : 0;
    const dxy = inside ? 0 : polyDist([...p.outer, p.outer[0]], x, y);
    // walls are hit on the footprint edge: allow 0.3 m; prefer the smaller part when several qualify
    const s = (dxy > 0.3 ? dxy : 0) * 10 + dz * 10 + (p.area ?? 0) * 1e-6;
    if (s < score) { score = s; best = p; }
  }
  return best;
}

function partBox(p: Part): THREE.Box3 {
  const b = new THREE.Box3();
  for (const [x, y] of p.outer) {
    b.expandByPoint(_v.set(x, p.bottom, -y));
    b.expandByPoint(_v.set(x, p.top, -y));
  }
  return b;
}

/** distance from (x, y) to a polyline */
export function polyDist(path: XY[], x: number, y: number): number {
  let best = Infinity;
  for (let i = 0; i < path.length - 1; i++) {
    const [ax, ay] = path[i], [bx, by] = path[i + 1];
    const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy;
    const t = L > 0 ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L)) : 0;
    best = Math.min(best, Math.hypot(ax + dx * t - x, ay + dy * t - y));
  }
  if (path.length === 1) best = Math.hypot(path[0][0] - x, path[0][1] - y);
  return best;
}

function pathBounds(path: XY[], pad: number): [number, number, number, number] {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of path) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  return [x0 - pad, y0 - pad, x1 + pad, y1 + pad];
}

function nearestRoad(roads: { name: string; path: XY[] }[], x: number, y: number): string | null {
  let best: string | null = null, bd = 25;
  for (const r of roads) { const d = polyDist(r.path, x, y); if (d < bd && r.name) { bd = d; best = r.name; } }
  return best;
}

function instancePosition(inst: THREE.InstancedMesh, k: number, out: THREE.Vector3) {
  inst.getMatrixAt(k, _m);
  return out.setFromMatrixPosition(_m.premultiply(inst.matrixWorld));
}

function siblings(o: THREE.Object3D, keep: (s: THREE.InstancedMesh) => boolean): THREE.InstancedMesh[] {
  const out: THREE.InstancedMesh[] = [];
  for (const s of o.parent?.children ?? [o]) if ((s as THREE.InstancedMesh).isInstancedMesh && keep(s as THREE.InstancedMesh)) out.push(s as THREE.InstancedMesh);
  if (!out.includes(o as THREE.InstancedMesh)) out.push(o as THREE.InstancedMesh);
  return out;
}

/** the mesh (or one instance of it) as an overlay sharing its geometry */
function meshOverlay(mesh: THREE.Mesh, instanceId?: number): Overlay {
  const inst = mesh as THREE.InstancedMesh;
  const matrix = mesh.matrixWorld.clone();
  if (inst.isInstancedMesh && instanceId != null) { inst.getMatrixAt(instanceId, _m); matrix.multiply(_m); }
  return { geometry: mesh.geometry, matrix };
}

/** triangles of `mesh` whose centroid lies in the local-frame rectangle [x0, y0, x1, y1] */
function trianglesIn(mesh: THREE.Mesh, [x0, y0, x1, y1]: [number, number, number, number]): Overlay | null {
  const g = mesh.geometry, pos = g.getAttribute('position'), idx = g.index;
  const n = (idx ? idx.count : pos.count) / 3;
  const mw = mesh.matrixWorld;
  const tris: number[] = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let t = 0; t < n && tris.length < 9 * 100000; t++) {
    const ia = idx ? idx.getX(t * 3) : t * 3, ib = idx ? idx.getX(t * 3 + 1) : t * 3 + 1, ic = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
    a.fromBufferAttribute(pos, ia).applyMatrix4(mw);
    b.fromBufferAttribute(pos, ib).applyMatrix4(mw);
    c.fromBufferAttribute(pos, ic).applyMatrix4(mw);
    const cx = (a.x + b.x + c.x) / 3, cy = -(a.z + b.z + c.z) / 3;
    if (cx < x0 || cx > x1 || cy < y0 || cy > y1) continue;
    tris.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
  }
  return tris.length ? { geometry: triGeometry(tris), matrix: new THREE.Matrix4() } : null;
}

function triGeometry(tris: number[]): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(tris, 3));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  g.userData.feedbackOwned = true;
  return g;
}

/** world bounds of overlays */
export function boxOf(overlays: (Overlay | null)[]): THREE.Box3 | null {
  const box = new THREE.Box3();
  for (const o of overlays) {
    if (!o) continue;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    box.union(o.geometry.boundingBox!.clone().applyMatrix4(o.matrix));
  }
  return box.isEmpty() ? null : box;
}
