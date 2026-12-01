import type * as THREE from 'three';
import type { Building } from './data';
import { HeroManager } from './heroes/manager';
import { attachHeroSigns } from './render/text';

/**
 * Hand-built hero models (Blender -> glTF). Models are authored in the shared local frame (Blender
 * X = east, Y = north, Z = elevation - elevOffset), and glTF's Y-up conversion maps that exactly onto
 * our three.js frame. Loading, LODs, shadow proxies and distance streaming live in HeroManager
 * (src/heroes/manager.ts); this keeps the original entry point.
 */

let manager: HeroManager | null = null;

/** The app's HeroManager (for probes: heroManager().stats(), .whenIdle(), .update(camera)). */
export function heroManager(): HeroManager {
  if (!manager) {
    manager = new HeroManager();
    // probes reach it here even when their module URL differs from the app's (vite ?t= HMR stamps)
    (globalThis as { cmusimHeroes?: HeroManager }).cmusimHeroes = manager;
  }
  return manager;
}

/** Default spawn (south sidewalk of Forbes Ave), mirrored from main.ts for the eager LOD0 decision. */
const SPAWN = { x: -6, y: -59 };

/**
 * Load every building with a `model`. Each root is a HeroLOD named model:<osmId>; LOD0 is loaded now
 * for heroes within streamIn of the spawn point and streams in later for the rest.
 * Roots carry userData.cmUpdate = (camera) => manager.update(camera) (the LODs also drive it themselves).
 */
export async function loadModels(buildings: Building[]) {
  const mgr = heroManager();
  const params = new URLSearchParams(location.search);
  const spawn = { x: Number(params.get('x') ?? SPAWN.x), y: Number(params.get('y') ?? SPAWN.y) };
  const out: { building: Building; root: THREE.Object3D }[] = [];
  await Promise.all(buildings.filter((b) => b.model).map(async (b) => {
    try {
      const hero = await mgr.add(b, { spawn });
      // SIGN_<n> panels get their wording drawn on (now and on every LOD0 stream-in)
      attachHeroSigns(hero.root, mgr);
      out.push({ building: b, root: hero.root });
    } catch (e) {
      console.warn(`model for ${b.name || b.id} failed to load; using procedural mesh`, e);
      delete b.model;
    }
  }));
  return out;
}
