import * as THREE from 'three';

/**
 * The vehicle meshes of public/models/npc/vehicles.bin (blender/npc_vehicles/build_vehicles.py): 'NPCV', header length,
 * JSON { scale, models: { id: { lod0, glass, lod1 } } } with [vertex offset, vertices, index offset, indices] each, then
 * the arrays. Positions and pivots are integers (`scale` units per metre: the instance matrix carries 1 / scale); the
 * arrays become attributes as they are, nothing is decoded. They are normalized, and the shader multiplies by the full
 * range: for plain integers Direct3D needs another vertex shader than the one ANGLE compiled ahead, built inside the
 * first draw (79 ms).
 */
export interface VehicleModel { lod0: THREE.BufferGeometry; glass: THREE.BufferGeometry | null; lod1: THREE.BufferGeometry | null }
export interface VehicleModels { scale: number; byId: Map<string, VehicleModel>; bytes: number }

/** full range of the position and pivot attributes */
export const SHORT = 32767;

/** what a vertex is, as the build script numbers them */
export const PART = { PLAIN: 0, PAINT: 1, HEAD: 2, TAIL: 3, TURN_L: 4, TURN_R: 5, REVERSE: 6, CABIN: 7, GLASS: 8, PAINT2: 9, SHIRT: 10, SKIN: 11, HAIR: 12, SIGN: 13, STOP: 14, CHROME: 15 } as const;

export async function loadVehicles(url = `${import.meta.env.BASE_URL}models/npc/vehicles.bin`): Promise<VehicleModels> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const buf = await r.arrayBuffer();
  const dv = new DataView(buf);
  if (dv.getUint32(0, false) !== 0x4e504356) throw new Error('vehicles.bin: not a vehicle pack');
  const n = dv.getUint32(4, true), at = 8 + n;
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))) as { scale: number; models: Record<string, Record<'lod0' | 'glass' | 'lod1', [number, number, number, number] | null>> };
  const geo = (r: [number, number, number, number] | null) => {
    if (!r) return null;
    const [v, nv, i, ni] = r, o = at + v;
    const g = new THREE.BufferGeometry();
    const p = new THREE.InterleavedBuffer(new Int16Array(buf, o, nv * 4), 4), n8 = new THREE.InterleavedBuffer(new Int8Array(buf, o + nv * 8, nv * 4), 4);
    g.setAttribute('position', new THREE.InterleavedBufferAttribute(p, 3, 0, true));
    g.setAttribute('aMo', new THREE.InterleavedBufferAttribute(p, 1, 3, true));
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(n8, 3, 0, true));
    g.setAttribute('aPart', new THREE.InterleavedBufferAttribute(n8, 1, 3, true));
    g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(buf, o + nv * 12, nv * 4), 4, true));
    g.setAttribute('aPivot', new THREE.BufferAttribute(new Int16Array(buf, o + nv * 16, nv * 4), 4, true));
    g.setIndex(new THREE.BufferAttribute(new Uint16Array(buf, at + i, ni), 1));
    // never used for culling (the view culls per vehicle), but three asks for it
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    return g;
  };
  const byId = new Map<string, VehicleModel>();
  for (const [id, m] of Object.entries(head.models)) byId.set(id, { lod0: geo(m.lod0)!, glass: geo(m.glass), lod1: geo(m.lod1) });
  return { scale: head.scale, byId, bytes: buf.byteLength };
}
