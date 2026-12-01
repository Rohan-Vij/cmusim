import * as THREE from 'three';
import type { Landscape, Streets, Tree } from './data';
import { GrassRing } from './landscape/grass';
import { buildLines } from './landscape/lines';
import { buildObjects } from './landscape/objects';
import { PlantScatter } from './landscape/plants';
import { currentSeason, type Season } from './landscape/season';
import { buildStreets } from './landscape/streets';
import { buildStructures } from './landscape/structures';
import { buildTrees } from './landscape/trees';
import type { Terrain } from './terrain';

/**
 * Landscape + streetscape renderer. Everything is built in three.js coords (X = east, Y = up,
 * Z = -north) on the lidar terrain:
 *   ground surfaces  -> terrain class map + procedural shader (src/groundcover.ts)
 *   grass            -> GPU tuft ring around the camera (landscape/grass.ts)
 *   streets          -> OSM markings, crosswalks, curbs, manholes/drains + spec markings (landscape/streets.ts)
 *   lines            -> walls, hedges, fences, railings ... (landscape/lines.ts)
 *   steps / ramps    -> landscape/structures.ts
 *   objects          -> instanced furniture library (landscape/objects.ts)
 *   planting scatter -> landscape/plants.ts
 *   trees            -> species/archetype/season instanced trees (landscape/trees.ts)
 * Query flags: ?season=…  ?grass=0  ?plants=0
 */
export interface LandscapeMeshes {
  group: THREE.Group;
  colliders: THREE.Mesh[];
  season: Season;
  /** per-frame: moves the grass ring and culls far planting chunks (no allocations) */
  update(camera: THREE.Camera): void;
}

const ROADISH = new Set(['road', 'parking', 'sidewalk', 'asphalt', 'crosswalk']);

export function buildLandscape(land: Landscape, trees: Tree[], terrain: Terrain, streets?: Streets): LandscapeMeshes {
  const params = new URLSearchParams(location.search);
  const season = currentSeason();
  const group = new THREE.Group();
  group.name = 'landscape';
  const colliders: THREE.Mesh[] = [];
  const ground = (x: number, y: number) => terrain.heightAt(x, y);

  const lines = buildLines(land.lines, ground);
  for (const m of lines.meshes) group.add(m);
  colliders.push(...lines.colliders);

  const st = buildStructures(land.steps, land.ramps ?? [], ground);
  for (const m of st.meshes) group.add(m);
  colliders.push(...st.colliders);

  const objs = buildObjects([...land.objects, ...lines.bollards], ground);
  group.add(objs.group);
  colliders.push(...objs.colliders);

  group.add(buildStreets(streets ?? { roads: [], markings: [], crosswalks: [], curbs: [], fixtures: [] },
    { markings: land.markings ?? [], crosswalks: land.crosswalks ?? [] }, ground));

  const plants = params.get('plants') === '0' ? null : new PlantScatter(land.surfaces, ground, season);
  if (plants) group.add(plants.group);

  const nearRoad = (x: number, y: number) => {
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2;
      if (ROADISH.has(terrain.ground.classAt(x + Math.cos(a) * 4.5, y + Math.sin(a) * 4.5))) return true;
    }
    return false;
  };
  group.add(buildTrees(trees, ground, { doy: season.doy, nearRoad }));

  const grass = params.get('grass') === '0' ? null : new GrassRing(terrain);
  if (grass) group.add(grass.mesh);

  const camPos = new THREE.Vector3();
  return {
    group, colliders, season,
    update(camera) {
      camera.getWorldPosition(camPos);
      grass?.update(camPos);
      plants?.update(camPos);
    },
  };
}
