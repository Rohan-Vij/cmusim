import * as THREE from 'three';
import { SOURCE_COLOURS, SOURCE_LABELS, type BuildingMeshes } from './buildings';
import type { Building } from './data';

/** Height-source debug view: recolours buildings, shows a legend and a tooltip for the building under the crosshair. */
export class DebugView {
  on = false;
  private readonly legend = document.getElementById('legend')!;
  private readonly tip = document.getElementById('tooltip')!;
  private readonly raycaster = new THREE.Raycaster();
  private readonly centre = new THREE.Vector2(0, 0);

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
    this.raycaster.far = 400;
  }

  toggle(force?: boolean) {
    this.on = force ?? !this.on;
    this.legend.hidden = !this.on;
    this.tip.hidden = !this.on;
    this.procedural.setDebug(this.on);
    for (const m of this.models) {
      m.root.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        if (!mesh.userData.origMaterial) mesh.userData.origMaterial = mesh.material;
        mesh.material = this.on
          ? new THREE.MeshStandardMaterial({ color: SOURCE_COLOURS.model, roughness: 0.9 })
          : mesh.userData.origMaterial;
      });
    }
  }

  update(camera: THREE.Camera) {
    if (!this.on) return;
    this.raycaster.setFromCamera(this.centre, camera);
    const targets: THREE.Object3D[] = [this.procedural.mesh, ...this.models.map((m) => m.root)];
    const hit = this.raycaster.intersectObjects(targets, true)[0];
    if (!hit) { this.tip.textContent = 'aim at a building'; return; }
    let b: Building | undefined;
    if (hit.object === this.procedural.mesh && hit.faceIndex != null) b = this.procedural.buildingAt(hit.faceIndex);
    else b = this.models.find((m) => isAncestor(m.root, hit.object))?.building;
    if (!b) return;
    const lines = [`${b.name || '(unnamed)'}  ${b.id}`, `type ${b.type}  ·  ${hit.distance.toFixed(0)} m away`];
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
