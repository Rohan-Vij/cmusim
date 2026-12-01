import * as THREE from 'three';
import { SOURCE_COLOURS, SOURCE_LABELS, type BuildingMeshes } from './buildings';
import type { Building } from './data';
import type { ColliderHit, ColliderSet } from './physics/colliders';

type PickSet = Pick<ColliderSet, 'raycastFirst' | 'sourceAt' | 'bodyAt'>;

const PICK_INTERVAL = 200; // ms: 5 Hz
const FAR = 400;

/**
 * Height-source debug view: recolours buildings, shows a legend and a tooltip for the building under the crosshair.
 * Picking goes through the ColliderSet (per-source BVHs: procedural faces map to buildings via buildingAt,
 * hero bodies are 'model:<osm>'), at most 5 times a second and only when the camera moved.
 */
export class DebugView {
  on = false;
  private readonly legend = document.getElementById('legend')!;
  private readonly tip = document.getElementById('tooltip')!;
  private readonly raycaster = new THREE.Raycaster();
  private readonly centre = new THREE.Vector2(0, 0);
  private readonly ray = new THREE.Ray();
  private colliders: PickSet | null = null;
  private material: THREE.MeshStandardMaterial | null = null;
  private readonly original = new WeakMap<THREE.Mesh, THREE.Material | THREE.Material[]>();
  private lastPick = -Infinity;
  private readonly lastPos = new THREE.Vector3(NaN, NaN, NaN);
  private readonly lastQuat = new THREE.Quaternion();
  private readonly pos = new THREE.Vector3();
  private readonly quat = new THREE.Quaternion();
  private readonly scl = new THREE.Vector3();
  private dirty = true;

  constructor(
    private procedural: BuildingMeshes,
    private models: { building: Building; root: THREE.Object3D }[],
  ) {
    const counts: Record<string, number> = {};
    for (const b of procedural.buildings) {
      if (b.model) { counts.model = (counts.model ?? 0) + 1; continue; }
      for (const p of b.parts) counts[p.heightSource] = (counts[p.heightSource] ?? 0) + 1;
    }
    this.legend.innerHTML = '<h3>Height source</h3>' + (Object.keys(SOURCE_COLOURS) as (keyof typeof SOURCE_COLOURS)[])
      .map((k) => `<div><i style="background:${SOURCE_COLOURS[k]}"></i>${SOURCE_LABELS[k]} <span style="opacity:.6">(${counts[k] ?? 0})</span></div>`)
      .join('');
    this.raycaster.far = FAR;
    // streamed-in hero levels arrive with their own materials
    addEventListener('cmusim:scene-changed', () => {
      this.dirty = true;
      if (this.on) this.applyMaterials();
    });
  }

  /** Pick through this collider set (default: the player's, when it is a ColliderSet). */
  setColliders(set: PickSet | null) {
    this.colliders = set;
    this.dirty = true;
  }

  toggle(force?: boolean) {
    this.on = force ?? !this.on;
    this.legend.hidden = !this.on;
    this.tip.hidden = !this.on;
    this.procedural.setDebug(this.on);
    this.applyMaterials();
    this.dirty = true;
  }

  private applyMaterials() {
    if (this.on) this.material ??= new THREE.MeshStandardMaterial({ color: SOURCE_COLOURS.model, roughness: 0.9 });
    for (const m of this.models) {
      m.root.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        if (this.on) {
          if (mesh.material === this.material) return;
          this.original.set(mesh, mesh.material);
          mesh.material = this.material!;
        } else {
          const orig = this.original.get(mesh);
          if (orig) mesh.material = orig;
        }
      });
    }
  }

  /** Per frame: re-pick at most 5 times a second, and only when the camera moved. */
  update(camera: THREE.Camera) {
    if (!this.on) return;
    const now = performance.now();
    if (now - this.lastPick < PICK_INTERVAL) return;
    camera.matrixWorld.decompose(this.pos, this.quat, this.scl);
    if (!this.dirty && this.pos.equals(this.lastPos) && this.quat.equals(this.lastQuat)) return;
    this.lastPick = now;
    this.lastPos.copy(this.pos);
    this.lastQuat.copy(this.quat);
    this.dirty = false;
    this.pick(camera);
  }

  private pickSet(): PickSet | null {
    if (this.colliders) return this.colliders;
    const c = (window as unknown as { cmusim?: { player?: { collider?: unknown } } }).cmusim?.player?.collider as PickSet | undefined;
    return c && typeof c.sourceAt === 'function' ? c : null;
  }

  /** Pick the building under the crosshair now and write the tooltip (unthrottled). */
  pick(camera: THREE.Camera) {
    let b: Building | undefined, distance = 0, found = false;
    const set = this.pickSet();
    if (set) {
      this.ray.origin.setFromMatrixPosition(camera.matrixWorld);
      camera.getWorldDirection(this.ray.direction);
      const proc = set.raycastFirst(this.ray, THREE.FrontSide, 0, FAR, (id) => id === 'procedural');
      const model = set.raycastFirst(this.ray, THREE.DoubleSide, 0, proc ? proc.distance : FAR, (id) => id.startsWith('model:'));
      const hit: ColliderHit | null = model ?? proc;
      if (hit) {
        found = true;
        distance = hit.distance;
        const id = set.bodyAt(hit);
        if (id === 'procedural') {
          const src = set.sourceAt(hit);
          if (src && src.mesh === this.procedural.mesh) b = this.procedural.buildingAt(Math.floor(src.vertex / 3));
        } else if (id) {
          const osm = id.slice('model:'.length);
          b = this.models.find((m) => m.building.id === osm)?.building;
        }
      }
    } else {
      // no ColliderSet (yet): raycast the meshes
      this.raycaster.setFromCamera(this.centre, camera);
      const targets: THREE.Object3D[] = [this.procedural.mesh, ...this.models.map((m) => m.root)];
      const hit = this.raycaster.intersectObjects(targets, true)[0];
      if (hit) {
        found = true;
        distance = hit.distance;
        if (hit.object === this.procedural.mesh && hit.faceIndex != null) b = this.procedural.buildingAt(hit.faceIndex);
        else b = this.models.find((m) => isAncestor(m.root, hit.object))?.building;
      }
    }
    if (!found) { this.tip.textContent = 'aim at a building'; return; }
    if (!b) return;
    const lines = [`${b.name || '(unnamed)'}  ${b.id}`, `type ${b.type}  ·  ${distance.toFixed(0)} m away`];
    if (b.model) lines.push(`hand-built model: ${b.model}`);
    for (const p of b.parts.slice(0, 6)) {
      const lid = p.lidarHeight != null ? `  lidar ${p.lidarHeight.toFixed(1)} m` : '';
      const delta = p.delta != null ? `  Δ ${p.delta >= 0 ? '+' : ''}${p.delta.toFixed(1)}` : '';
      lines.push(`· ${p.id.replace(/^.*\//, '')}  ${p.height.toFixed(1)} m  [${p.heightSource}]  roof ${p.roofShape} (${p.roofSource})${lid}${delta}`);
    }
    if (b.parts.length > 6) lines.push(`  … ${b.parts.length - 6} more parts`);
    for (const f of b.flags.slice(0, 3)) lines.push(`⚠ ${f}`);
    this.tip.textContent = lines.join('\n');
  }
}

function isAncestor(root: THREE.Object3D, o: THREE.Object3D | null): boolean {
  for (; o; o = o.parent) if (o === root) return true;
  return false;
}
