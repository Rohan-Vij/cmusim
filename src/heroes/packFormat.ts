/**
 * The hero pack: what a hero's glb turns into at load (LOD1 shell, shadow and collision proxies, warm stand-ins, merged
 * and glass-classified LOD0), baked when the app is built (src/heroes/bake.ts, scripts/vite-hero-pack.mjs) and read by
 * src/heroes/pack.ts. One file:
 *
 *   u32 magic · u32 header bytes · JSON header (padded to 4) · meshopt streams (offsets relative to the end of the header)
 *
 * Streams are compressed with the glTF meshopt codec, so they decode in its worker pool.
 */
export const PACK_MAGIC = 0x32504843; // 'CHP2'

/** a compressed stream: [byte offset, byte length, element count, stride, codec (0 attributes, 1 triangles), filter] */
export type Stream = [number, number, number, number, 0 | 1, 'NONE' | 'EXPONENTIAL'];

/** attribute component type: f32, i8 / u16 normalized, half float */
export type PackType = 'f32' | 'i8n' | 'u16n' | 'f16';

export interface PackAttr { name: string; size: number; type: PackType; s: Stream }

export interface PackGeometry { attrs: PackAttr[]; index: Stream; box: number[]; sphere: number[] }

/** a glb material, enough to resolve it through the material library again */
export interface PackMaterial {
  name: string; color: number[]; roughness: number; metalness: number; emissive: number[]; emissiveIntensity: number;
  opacity: number; transparent: boolean; alphaTest: number; side: number; depthWrite: boolean;
}

/** how a mesh's material comes from its glb material: its merge class, its canonical self, the shared LOD1 shell class, or the water marks' (any glb material) */
export type MaterialRole = 'class' | 'canonical' | 'shell' | 'streaks';

export interface PackMesh {
  name: string; geo: number; mat: number; role: MaterialRole;
  cast: boolean; receive: boolean; layers: number; visible: boolean;
  /** position, quaternion, scale; absent = identity */
  pose?: number[];
  userData: Record<string, unknown>;
}

export interface PackWarm { name: string; mat: number; role: MaterialRole; layout: [string, number][] }

export interface PackHero {
  id: string;
  model: string;
  /** world bounds [min, max] and origin of the glb */
  box: number[];
  origin: number[];
  triangles: number;
  fullTriangles: number;
  shell: PackMesh;
  shadow: PackMesh;
  collider: PackMesh | null;
  warm: PackWarm[];
}

export interface PackLod0 {
  id: string; meshes: PackMesh[]; signs: unknown[];
  /** water marks under its ledges (records of src/render/streaks.ts stripGeometry) and how dark they are */
  streaks?: { s: Stream; strength: number };
}

export interface PackHeader {
  materials: PackMaterial[];
  geometries: PackGeometry[];
  /** a far file: the resident parts of many heroes */
  heroes?: PackHero[];
  /** a LOD0 file: one hero's near level */
  lod0?: PackLod0;
}

/** what the build tells the app: the far files (in load order) and each hero's LOD0 file, by building id */
export interface PackManifest { far: { file: string; ids: string[] }[]; lod0: Record<string, string> }
