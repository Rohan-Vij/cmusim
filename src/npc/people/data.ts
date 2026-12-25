import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/**
 * The crowd's art (public/models/characters/npc_people.bin: blender/npc_people/build_people.py, pack_people.mjs): one pool
 * of vertices and triangles cut into named parts, and every clip as rows of bone rotations. Decoded once into textures the
 * shaders read (src/npc/people/shaders.ts) and the triangle list the renderer assembles people from.
 */
export interface ClipInfo { name: string; row: number; frames: number; seconds: number; loop: boolean; kind: 'gait' | 'stand' | 'sit' | 'ground' | 'lie' | 'over' | 'chair' | 'dog'; /** overlay bones: 1 left arm, 2 right arm, 4 neck and head, 8 trunk */ mask: number; /** gaits: metres per cycle */ stride: number; /** gaits: [side (0 left, 1 right), from, to, ...], the phases a sole is on the ground */ contacts?: number[] }
export interface Skeleton { names: string[]; parent: number[]; head: [number, number, number][] }
export interface PeopleMeta {
  range: number; verts: number; indices: number; rows: number; cols: number; sizes: [number, number, number];
  bones: Skeleton; dog: Skeleton;
  /** part → level → [first index, index count] */
  parts: Record<string, Record<string, [number, number]>>;
  clips: ClipInfo[];
  seat: number; chair: number; wheel: number; disc: { at: number; release: number };
}
export interface PeopleData {
  meta: PeopleMeta;
  clips: Map<string, ClipInfo>;
  index: Uint32Array;
  /** two RGBA32UI texels per vertex */
  vertexTex: THREE.DataTexture;
  /** RGBA16I: a clip frame per row */
  clipTex: THREE.DataTexture;
}

export const PEOPLE_URL = `${import.meta.env?.BASE_URL ?? '/'}models/characters/npc_people.bin`;
export const VERTEX_TEX_W = 1024;

/** Split the file into its header and decoded sections. */
export async function decodePeople(file: ArrayBuffer): Promise<{ meta: PeopleMeta; verts: Uint8Array; index: Uint32Array; rows: Uint8Array }> {
  const dv = new DataView(file);
  if (dv.getUint32(0, true) !== 0x5043504e || dv.getUint32(4, true) !== 1) throw new Error('people: not a crowd file');
  const jl = dv.getUint32(8, true);
  const meta = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 12, jl))) as PeopleMeta;
  await MeshoptDecoder.ready;
  let o = 12 + jl;
  const next = (n: number) => { const s = new Uint8Array(file, o, n); o += n; return s; };
  const stride = meta.cols * 8;
  const verts = new Uint8Array(Math.ceil(meta.verts * 2 / VERTEX_TEX_W) * VERTEX_TEX_W * 16);
  MeshoptDecoder.decodeVertexBuffer(verts.subarray(0, meta.verts * 32), meta.verts, 32, next(meta.sizes[0]));
  const index = new Uint32Array(meta.indices);
  MeshoptDecoder.decodeIndexBuffer(new Uint8Array(index.buffer), meta.indices, 4, next(meta.sizes[1]));
  const rows = new Uint8Array(meta.rows * stride);
  MeshoptDecoder.decodeVertexBuffer(rows, meta.rows, stride, next(meta.sizes[2]));
  return { meta, verts, index, rows };
}

let loading: Promise<PeopleData> | null = null;
/** Fetch and decode once. */
export function loadPeople(url = PEOPLE_URL): Promise<PeopleData> {
  return (loading ??= (async () => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`people: ${r.status} ${url}`);
    const { meta, verts, index, rows } = await decodePeople(await r.arrayBuffer());
    const vertexTex = new THREE.DataTexture(new Uint32Array(verts.buffer), VERTEX_TEX_W, verts.byteLength / 16 / VERTEX_TEX_W, THREE.RGBAIntegerFormat, THREE.UnsignedIntType);
    vertexTex.internalFormat = 'RGBA32UI';
    const clipTex = new THREE.DataTexture(new Int16Array(rows.buffer), meta.cols, meta.rows, THREE.RGBAIntegerFormat, THREE.ShortType);
    clipTex.internalFormat = 'RGBA16I';
    for (const t of [vertexTex, clipTex]) { t.unpackAlignment = 1; t.needsUpdate = true; }
    vertexTex.name = 'npc-people-verts';
    clipTex.name = 'npc-people-clips';
    return { meta, clips: new Map(meta.clips.map((c) => [c.name, c])), index, vertexTex, clipTex };
  })());
}
