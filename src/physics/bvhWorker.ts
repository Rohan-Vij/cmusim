import { BufferAttribute, BufferGeometry } from 'three';
import { MeshBVH } from 'three-mesh-bvh';

/**
 * BVH build worker for ColliderSet (src/physics/colliders.ts). Receives world-space positions and an
 * index (transferred), builds the MeshBVH, and transfers back the positions, the reordered index and
 * the serialized node buffers; the main thread wraps them with MeshBVH.deserialize (no rebuild).
 */
const ctx = self as unknown as {
  onmessage: ((e: MessageEvent) => void) | null;
  postMessage(message: unknown, transfer?: Transferable[]): void;
};

ctx.onmessage = (e: MessageEvent<{ id: number; position: Float32Array; index: Uint32Array | Uint16Array }>) => {
  const { id, position, index } = e.data;
  try {
    const geo = new BufferGeometry();
    geo.setAttribute('position', new BufferAttribute(position, 3));
    geo.setIndex(new BufferAttribute(index, 1));
    const bvh = new MeshBVH(geo);
    const serialized = MeshBVH.serialize(bvh, { cloneBuffers: false });
    const transfer: Transferable[] = [position.buffer as ArrayBuffer, ...(serialized.roots as ArrayBuffer[])];
    if (serialized.index && serialized.index.buffer !== position.buffer) transfer.push(serialized.index.buffer as ArrayBuffer);
    ctx.postMessage({ id, position, serialized }, transfer);
  } catch (err) {
    ctx.postMessage({ id, error: String(err) });
  }
};
