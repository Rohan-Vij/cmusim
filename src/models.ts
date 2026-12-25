import * as THREE from 'three';
import type { Building } from './data';
import { HeroManager, type Hero } from './heroes/manager';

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

/**
 * Load every building with a `model`. Each root is a HeroLOD named model:<osmId>; LOD0 is loaded now
 * for heroes within streamIn of `spawn` (the resolved start pose: src/app/places.ts resolveStart) and
 * streams in later for the rest.
 * Roots carry userData.cmUpdate = (camera) => manager.update(camera) (the LODs also drive it themselves).
 */
export async function loadModels(buildings: Building[], spawn: { x: number; y: number }) {
  const mgr = heroManager();
  // sign text is its own chunk (src/render/text.ts); src/main.ts has usually loaded it already
  const text = import('./render/text').catch(() => null); // a failed chunk only costs the wording
  const out: { building: Building; root: THREE.Object3D }[] = [], heroes: Hero[] = [];
  await Promise.all(buildings.filter((b) => b.model).map(async (b) => {
    try {
      const hero = await mgr.add(b, { spawn });
      heroes.push(hero);
      out.push({ building: b, root: hero.root });
    } catch (e) {
      console.warn(`model for ${b.name || b.id} failed to load; using procedural mesh`, e);
      delete b.model;
    }
  }));
  // SIGN_<n> panels get their wording drawn on (now and on every LOD0 stream-in): nearest the start first, because the
  // text atlas can fill up, and never in the order the files happened to arrive
  const at = new THREE.Vector3(spawn.x, 0, -spawn.y), far = (h: Hero) => Math.hypot(h.origin.x - at.x, h.origin.z - at.z);
  const signs = await text;
  for (const h of heroes.sort((a, b) => far(a) - far(b))) signs?.attachHeroSigns(h.root, mgr);
  return out;
}
