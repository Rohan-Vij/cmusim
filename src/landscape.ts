import * as THREE from 'three';
import type { Landscape, Streets, Tree } from './data';
import { GrassRing } from './landscape/grass';
import { prepareCloseUp } from './landscape/closeup';
import { HedgeLeaves } from './landscape/hedges';
import { buildLines } from './landscape/lines';
import { buildObjects } from './landscape/objects';
import { PlantScatter } from './landscape/plants';
import { currentSeason, type Season } from './landscape/season';
import { buildStreets } from './landscape/streets';
import { buildStructures } from './landscape/structures';
import { buildTrees, type TreeSet } from './landscape/trees';
import { defaultQuality } from './render/quality';
import type { buildGroundText, buildSignText } from './render/text';
import type { Terrain } from './terrain';

/**
 * Landscape + streetscape renderer. Everything is built in three.js coords (X = east, Y = up,
 * Z = -north) on the lidar terrain:
 *   ground surfaces  -> terrain class map + procedural shader (src/groundcover.ts)
 *   grass            -> GPU tuft ring around the camera (landscape/grass.ts)
 *   streets          -> OSM markings, crosswalks, curbs, manholes/drains + spec markings (landscape/streets.ts)
 *   lines            -> walls, fences, railings ... (landscape/lines.ts), hedges (landscape/hedges.ts)
 *   steps / ramps    -> landscape/structures.ts
 *   objects          -> instanced furniture library (landscape/objects.ts)
 *   sign text        -> wording on signs, blades, plaques, lettering (render/text.ts)
 *   ground text      -> painted lettering / numbers on the ground, from font glyphs (render/groundText.ts)
 *   planting scatter -> landscape/plants.ts
 *   trees            -> species/archetype/season instanced trees (landscape/trees.ts)
 * Query flags: ?season=…  ?grass=0  ?plants=0
 * Vegetation (plants, trees, grass ring) follows the quality preset: built for defaultQuality(),
 * then re-tuned on window 'cmusim:quality' {quality} (asked for once with 'cmusim:quality-request').
 */
export interface LandscapeMeshes {
  group: THREE.Group;
  colliders: THREE.Mesh[];
  season: Season;
  plants?: PlantScatter | null;
  grass?: GrassRing | null;
  trees?: TreeSet;
  /** re-tune vegetation for a quality preset (low | medium | high | ultra); no rebuild */
  setQuality?(quality: string): void;
  /** resolves once the low / medium tree module (its own chunk) is in the scene: await it before the warm-up */
  ready?: Promise<unknown>;
  /** per-frame: moves the grass ring and culls far planting chunks (no allocations) */
  update(camera: THREE.Camera): void;
}

const ROADISH = new Set(['road', 'parking', 'sidewalk', 'asphalt', 'crosswalk']);

/** `signText`: the src/render/text.ts module (its own chunk; src/main.ts loads it in parallel with the data). Without it
 * the signs draw blank. */
export async function buildLandscape(land: Landscape, trees: Tree[], terrain: Terrain, streets?: Streets,
  signText?: { buildSignText: typeof buildSignText; buildGroundText?: typeof buildGroundText }): Promise<LandscapeMeshes> {
  const params = new URLSearchParams(location.search);
  const season = currentSeason();
  // duck-typed: defaultQuality(params) today, defaultQuality() returning the active preset later
  const quality = String((defaultQuality as (p?: URLSearchParams) => string)(params) ?? 'high');
  if (quality !== 'low') prepareCloseUp(); // (their means; main.ts opens the drawing after loading)
  const group = new THREE.Group();
  group.name = 'landscape';
  const colliders: THREE.Mesh[] = [];
  const ground = (x: number, y: number) => terrain.heightAt(x, y);

  const lines = buildLines(land.lines, ground);
  for (const m of lines.meshes) group.add(m);
  colliders.push(...lines.colliders);
  const hedgeLeaves = new HedgeLeaves(lines.hedges, ground, quality);
  group.add(hedgeLeaves.mesh);

  const st = buildStructures(land.steps, land.ramps ?? [], ground);
  for (const m of st.meshes) group.add(m);
  colliders.push(...st.colliders);

  const objs = buildObjects([...land.objects, ...lines.bollards], ground);
  group.add(objs.group);
  colliders.push(...objs.colliders);

  // sign wording (render/text.ts): one shared atlas + material, batched per 64 m cell
  if (signText) group.add(signText.buildSignText(land, ground).group);
  // painted ground lettering (render/groundText.ts, same chunk): SDF font glyphs draped on the terrain, per 64 m cell
  if (signText?.buildGroundText && land.groundText?.length) group.add(signText.buildGroundText(land.groundText, ground).group);

  group.add(buildStreets(streets ?? { roads: [], markings: [], crosswalks: [], curbs: [], fixtures: [] },
    { markings: land.markings ?? [], crosswalks: land.crosswalks ?? [] }, ground, (x, y) => terrain.coarseRise(x, y)));

  let t0 = performance.now();
  const plants = params.get('plants') === '0' ? null : new PlantScatter(land.surfaces, ground, season, quality);
  if (plants) group.add(plants.group);
  performance.measure('cm:plants', { start: t0, end: performance.now() });

  const nearRoad = (x: number, y: number) => {
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2;
      if (ROADISH.has(terrain.ground.classAt(x + Math.cos(a) * 4.5, y + Math.sin(a) * 4.5))) return true;
    }
    return false;
  };
  await terrain.ground.ready; // nearRoad reads its class map
  t0 = performance.now();
  const treeSet = buildTrees(trees, ground, { doy: season.doy, nearRoad });
  group.add(treeSet.group);
  // the tree renderer (src/landscape/treeField.ts), then low's solid crowns, canopy shells and ground blobs (treeLow.ts)
  // + the boiler plant's steam plume (src/landscape/plume.ts, data/plumes.json), so the warm-up compiles it too
  const ready = Promise.all([import('./landscape/treeField').then((m) => { m.installTreeField(treeSet, quality); return import('./landscape/treeLow'); }).then((m) => m.installTreeLow(treeSet, quality)),
    import('./landscape/plume').then((m) => m.buildPlumes(group))])
    .catch((e) => console.warn('tree module failed', e));
  performance.measure('cm:trees', { start: t0, end: performance.now() });

  const grass = params.get('grass') === '0' ? null : new GrassRing(terrain, quality);
  if (grass) group.add(grass.group);

  const setQuality = (q: string) => {
    plants?.setQuality(q);
    grass?.setQuality(q);
    hedgeLeaves.setQuality(q);
    treeSet.setQuality(q);
  };
  addEventListener('cmusim:quality', (e) => {
    const q = (e as CustomEvent<{ quality?: string }>).detail?.quality;
    if (q) setQuality(q);
  });
  // the pipeline may have announced its preset before we were listening
  dispatchEvent(new CustomEvent('cmusim:quality-request'));

  const camPos = new THREE.Vector3();
  return {
    group, colliders, season, plants, grass, trees: treeSet, setQuality, ready,
    update(camera) {
      camera.getWorldPosition(camPos);
      grass?.update(camPos);
      hedgeLeaves.update(camPos);
      plants?.update(camPos);
    },
  };
}
