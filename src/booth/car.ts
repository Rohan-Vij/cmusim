import * as THREE from 'three';
import type { BuggyVisual } from '../vehicles/model';

/**
 * The race car on show beside the booth: the model you drive with nobody in it, copied into one mesh per material (paint, rubber)
 * and standing still (its shadow is geometry.ts boothShadow). It is scenery: src/vehicles never hears of it, so B, E and the other players' cars don't either.
 */
export function showCar(visual: BuggyVisual): THREE.Group {
  visual.setOccupied(false);
  visual.root.updateMatrixWorld(true);
  const sets = new Map<string, { material: THREE.Material; meshes: THREE.Mesh[] }>();
  let paint: THREE.Material | null = null;
  const walk = (o: THREE.Object3D) => {
    if (!o.visible) return;
    const m = o as THREE.Mesh, mat = m.material as THREE.Material | undefined;
    if (m.isMesh && mat && !Array.isArray(m.material) && m.geometry.getAttribute('color') && !mat.transparent) {
      if (mat.name === 'BuggyPaint') paint = mat;
      const key = mat.name === 'BuggyRubber' ? 'rubber' : 'paint'; // (the lamps are off: painted)
      const s = sets.get(key) ?? sets.set(key, { material: mat, meshes: [] }).get(key)!;
      s.meshes.push(m);
    }
    for (const c of o.children) walk(c);
  };
  walk(visual.root);
  const group = new THREE.Group();
  for (const [name, { material, meshes }] of sets) {
    const mesh = new THREE.Mesh(merge(meshes), name === 'paint' && paint ? paint : material);
    mesh.name = `cmr-booth:car-${name}`;
    mesh.receiveShadow = true;
    group.add(mesh);
  }
  visual.dispose();
  return group;
}

/** positions, normals and colours of the meshes in one indexed geometry, in the car's frame */
function merge(meshes: THREE.Mesh[]): THREE.BufferGeometry {
  const pos: number[] = [], nrm: number[] = [], col: number[] = [], idx: number[] = [];
  const v = new THREE.Vector3(), nm = new THREE.Matrix3(), c = new THREE.Color();
  for (const m of meshes) {
    const p = m.geometry.getAttribute('position'), n = m.geometry.getAttribute('normal'), k = m.geometry.getAttribute('color'), base = pos.length / 3;
    nm.getNormalMatrix(m.matrixWorld);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).toArray(pos, pos.length);
      v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize().toArray(nrm, nrm.length);
      c.setRGB(k.getX(i), k.getY(i), k.getZ(i)).toArray(col, col.length);
    }
    const ix = m.geometry.index;
    for (let i = 0; i < (ix ? ix.count : p.count); i++) idx.push(base + (ix ? ix.getX(i) : i));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeBoundingSphere();
  return g;
}
