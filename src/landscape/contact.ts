import * as THREE from 'three';
import type { Building, Landscape, Tree } from '../data';
import type { GroundMap } from '../groundcover';
import { QUALITY, isQuality } from '../render/quality';
import { inGroundWorker } from '../groundWorker';
import type { HeightGrid } from '../heightGrid';
import { rasterContact, type ContactJob } from './contactRaster';
import { onQuality } from './util';
import type { Stain } from './wear';

/**
 * Contact shadows on the ground, on every preset (low included): soft ambient-occlusion darkening where things
 * meet the ground, drawn by the terrain's own ground shader (src/groundcover.ts), so they cost no draw and no
 * program.
 *
 * Static (baked once at load into the ground map's contact texture, `GroundMap.contactTex`, R8, ~0.41 m a texel):
 *   - a band where building walls meet the ground (~1.6 m out): along the footprints of the procedural buildings,
 *     and along the ground edges of each hero's collision proxy (heroWalls),
 *   - a narrower band both sides of landscape walls, retaining / seat walls, planter edges and hedges,
 *   - a soft blob under site furniture (benches, bins, bollards, planters, tables, shelters, boxes, shrubs ...),
 *     its oriented footprint from the type (or the spec's `size`) and heading,
 *   - a small one round each tree trunk,
 *   - oil and tyre marks on the roads and in the parking lots (./wear.ts).
 * A texel holds the darkening (0..1, the strongest of the sources over it); bilinear filtering keeps it soft.
 *
 * Moving bodies (avatars, buggies): the CONTACT_BODIES nearest to the camera get a soft disc through a uniform array
 * (`GroundMap.bodies`, `uGOcc`), refreshed per frame by ContactBodies.update() with no allocation; the ground shader
 * draws them within 60 m of the camera.
 */

/** max moving bodies with a contact disc (G_OCC in src/groundcover.ts) */
export const CONTACT_BODIES = 6;

export interface ContactInput {
  /** OSM buildings drawn procedurally (their footprints are the walls) */
  buildings: Building[];
  /** hero model roots (their collision proxies give the walls) */
  heroes: THREE.Object3D[];
  heights: Float32Array;
  grid: HeightGrid;
  landscape: Landscape;
  trees: Tree[];
  /** oil and tyre marks (./wear.ts), in the same texture */
  stains?: Stain[];
}

/** Bake the static contact shadows into the ground map's contact texture (once, at load, in the ground worker). */
export function bakeContactShadows(ground: GroundMap, input: ContactInput): Promise<void> {
  const t0 = performance.now();
  const walls: ContactJob['walls'] = [];
  for (const root of input.heroes) {
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      const mesh = o as THREE.Mesh, pos = mesh.isMesh && mesh.userData.collider === 'proxy' ? mesh.geometry.getAttribute('position') : null;
      if (pos) walls.push({ pos: pos.array as Float32Array, index: mesh.geometry.index?.array ?? null, m: mesh.matrixWorld.elements });
    });
  }
  // where GTAO runs (medium and up) it already darkens these corners: the baked bands ease off so they don't double
  onQuality((q) => { ground.contactK.value = isQuality(q) && QUALITY[q].ao === 'off' ? 1 : 0.65; });
  const { heights, grid } = input;
  return inGroundWorker('contact', {
    raster: ground.contactRaster(), heights, grid, walls, lines: input.landscape.lines, objects: input.landscape.objects,
    buildings: input.buildings.map(({ parts }) => ({ parts })), trees: input.trees.map(({ x, y, h }) => ({ x, y, h })), stains: input.stains,
  }, rasterContact).then((data) => {
    ground.contactUploaded(data);
    try { performance.measure('cm:contact-shadows', { start: t0, end: performance.now() }); } catch { /* no User Timing L3 */ }
  });
}

/**
 * Per-frame contact discs for moving bodies: the CONTACT_BODIES nearest to the camera (within 60 m) of what the
 * `collect` callback reports (avatars, buggies), each fading out as it rises off the ground. No allocation per
 * frame: `collect` fills a preallocated pool through `add(x, y, z, radius, darkening)` (three.js world, feet); `first`: before anybody nearer.
 */
export class ContactBodies {
  private readonly px = new Float32Array(32);
  private readonly pz = new Float32Array(32);
  private readonly pr = new Float32Array(32);
  private readonly pa = new Float32Array(32);
  private readonly d2 = new Float32Array(32);
  private n = 0;
  private cx = 0;
  private cz = 0;
  constructor(private readonly ground: GroundMap, private readonly groundAt: (x: number, z: number) => number) {}

  readonly add = (x: number, y: number, z: number, radius: number, a: number, first = false) => {
    if (this.n >= this.px.length) return;
    // fade out as the body rises off the ground (a jump, flying, the web swing)
    const lift = Math.max(0, y - this.groundAt(x, z));
    const k = a * Math.max(0, 1 - lift / (radius * 1.5));
    if (k < 0.005) return;
    const i = this.n++;
    this.px[i] = x; this.pz[i] = z; this.pr[i] = radius; this.pa[i] = k;
    this.d2[i] = first ? 0 : (x - this.cx) ** 2 + (z - this.cz) ** 2;
  };

  update(camera: THREE.Camera, collect: (add: ContactBodies['add']) => void) {
    this.n = 0;
    this.cx = camera.position.x;
    this.cz = camera.position.z;
    collect(this.add);
    const occ = this.ground.bodies;
    for (let k = 0; k < occ.length; k++) {
      // the k-th nearest within 60 m (n is tiny); active discs first, so the shader skips the loop when [0] is empty
      let best = -1, bd = 3600;
      for (let i = 0; i < this.n; i++) if (this.d2[i] < bd) { bd = this.d2[i]; best = i; }
      if (best < 0) { occ[k].set(0, 0, 1, 0); continue; }
      this.d2[best] = Infinity;
      occ[k].set(this.px[best], -this.pz[best], this.pr[best], this.pa[best]); // local east / north
    }
  }
}
