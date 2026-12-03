import * as THREE from 'three';
import type { ChunkLOD, TreeSet } from './trees';
import { onQuality } from './util';

/**
 * Far-field tree aggregation, so the tree draw count stays flat as the map grows.
 *
 * The tree renderer draws one LOD2 InstancedMesh (ellipsoid crown + trunk stub) per 64 m cell however far away the
 * cell is: on the whole main campus that is ~200 draws from an aerial view. This groups the cells into 256 m blocks.
 * A block whose bounds are all farther than FAR_DIST[quality] from the camera hides its cells and draws one
 * InstancedMesh holding the same LOD2 instances (same geometry, matrices, colours and leaf state), so the switch is
 * invisible: every cell in the block is already at LOD2 at that distance (FAR_DIST >= the trees' lod2 distance).
 * Nearer blocks show their cells as before. The aggregate never casts shadows (FAR_DIST > shadowFar per preset).
 *
 * This is the only exception to C3's one-cell-per-mesh rule, like a hero's LOD1 shell: a far impostor of cells that
 * keep their own 64 m meshes.
 */
export const FAR_BLOCK = 256;
/** camera distance (m, to the block's tree bounds) beyond which a block draws as one mesh; > shadowFar per preset */
export const FAR_DIST: Record<string, number> = { low: 240, medium: 330, high: 450, ultra: 600 };

const _cam = new THREE.Vector3();

/**
 * One 256 m block: its 64 m cells plus the aggregate, switched by the camera's distance to the block's bounds.
 * A THREE.LOD subclass only so the renderer calls update(camera) during its scene walk (before the children are
 * visited, and before the shadow passes); it has no LOD levels of its own.
 */
export class FarTreeBlock extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  far = FAR_DIST.high;
  private showingFar = false;
  constructor(readonly cells: ChunkLOD[], readonly aggregate: THREE.InstancedMesh) {
    super();
    for (const c of cells) {
      this.add(c);
      this.bounds.union(c.bounds);
    }
    aggregate.visible = false;
    this.add(aggregate);
  }

  override update(camera: THREE.Camera) {
    _cam.setFromMatrixPosition(camera.matrixWorld);
    const d = this.bounds.distanceToPoint(_cam);
    const far = this.showingFar ? d >= this.far * 0.95 : d >= this.far;
    if (far === this.showingFar) return;
    this.showingFar = far;
    this.aggregate.visible = far;
    for (const c of this.cells) c.visible = !far;
  }
}

/**
 * Re-parent a TreeSet's 64 m cells into 256 m FarTreeBlocks under the same 'trees' group and build each block's
 * aggregate from the cells' LOD2 meshes. Call once after buildTrees(); the blocks switch themselves every frame.
 */
export function installFarTrees(set: TreeSet): FarTreeBlock[] {
  const group = set.group;
  const byBlock = new Map<string, ChunkLOD[]>();
  for (const lod of set.lods) {
    const c = lod.bounds.getCenter(new THREE.Vector3());
    const key = `${Math.floor(c.x / FAR_BLOCK)},${Math.floor(-c.z / FAR_BLOCK)}`;
    (byBlock.get(key) ?? byBlock.set(key, []).get(key)!).push(lod);
  }
  const blocks: FarTreeBlock[] = [];
  const m = new THREE.Matrix4(), col = new THREE.Color();
  for (const [key, cells] of [...byBlock].sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
    // the cells' LOD2 instanced meshes (one per cell today; any number works)
    const parts: THREE.InstancedMesh[] = [];
    for (const lod of cells) {
      lod.updateMatrixWorld(true);
      lod.levels[2]?.object.traverse((o) => { if ((o as THREE.InstancedMesh).isInstancedMesh) parts.push(o as THREE.InstancedMesh); });
    }
    if (!parts.length) continue;
    const n = parts.reduce((s, p) => s + p.count, 0);
    const base = parts[0];
    const thin = parts.find((p) => p.geometry.getAttribute('aLeaf'));
    const geo = new THREE.BufferGeometry();
    const src = base.geometry;
    geo.setIndex(src.index);
    for (const [k, a] of Object.entries(src.attributes)) if (k !== 'aLeaf') geo.setAttribute(k, a);
    const leaf = new Float32Array(n);
    const im = new THREE.InstancedMesh(geo, (thin ?? base).material, n);
    let k = 0;
    for (const p of parts) {
      const leafAttr = p.geometry.getAttribute('aLeaf') as THREE.InstancedBufferAttribute | undefined;
      for (let i = 0; i < p.count; i++, k++) {
        p.getMatrixAt(i, m);
        m.premultiply(p.matrixWorld); // cell-relative -> world (the block sits at the origin)
        im.setMatrixAt(k, m);
        if (p.instanceColor) { p.getColorAt(i, col); im.setColorAt(k, col); }
        leaf[k] = leafAttr ? leafAttr.getX(i) : 1;
      }
    }
    if (thin) geo.setAttribute('aLeaf', new THREE.InstancedBufferAttribute(leaf, 1));
    if (im.instanceColor) im.instanceColor.needsUpdate = true;
    im.computeBoundingSphere();
    im.computeBoundingBox();
    im.name = `trees:far:${key}`;
    im.castShadow = false;
    im.receiveShadow = true;
    im.frustumCulled = true;
    im.userData.lodLevel = 2;
    im.userData.treeIds = parts.flatMap((p) => (p.userData.treeIds as string[] | undefined) ?? []);
    im.matrixAutoUpdate = false;
    const block = new FarTreeBlock(cells, im);
    block.name = `trees:block:${key}`;
    block.matrixAutoUpdate = false;
    blocks.push(block);
    group.add(block);
  }
  onQuality((q) => { for (const b of blocks) b.far = FAR_DIST[q] ?? FAR_DIST.high; });
  return blocks;
}
