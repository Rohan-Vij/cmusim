import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import manifest from 'virtual:hero-pack';
import { classFor, resolveMaterial, shellClass } from './materialLibrary';
import { FAR, streakMaterial, stripGeometry } from '../render/streaks';
import { PACK_MAGIC, type MaterialRole, type PackGeometry, type PackHeader, type PackHero, type PackManifest, type PackMaterial, type PackMesh, type Stream } from './packFormat';
import type { Lod0, SignInfo } from './proxies';

/**
 * Runtime half of the hero pack (format: ./packFormat.ts, baked by ./bake.ts at build time): fetches the far files,
 * decodes them in meshopt's workers and hands HeroManager the same objects src/heroes/proxies.ts builds from a glb.
 * Without a pack (the dev server) packedHero() resolves to null and the manager reads the glb.
 */

const pack = manifest as PackManifest | null;

export interface PackedHero {
  box: THREE.Box3;
  origin: THREE.Vector3;
  triangles: number;
  fullTriangles: number;
  shell: THREE.Mesh;
  shadow: THREE.Mesh;
  collider: THREE.Mesh | null;
  warm: THREE.Group;
}

type Decoder = typeof MeshoptDecoder & {
  useWorkers?(count: number): void;
  decodeGltfBufferAsync(count: number, size: number, source: Uint8Array, mode: string, filter?: string): Promise<Uint8Array>;
};
const decoder = MeshoptDecoder as Decoder;
let started: Promise<void> | null = null;
const ready = () => (started ??= decoder.ready.then(() => {
  // (a page that forbids blob workers decodes on this thread instead)
  try { decoder.useWorkers?.(Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 2))); } catch { /* no workers */ }
}));

interface PackFile { header: PackHeader; body: Uint8Array; materials: THREE.Material[] }

async function open(file: string): Promise<PackFile> {
  const [r] = await Promise.all([fetch(`${import.meta.env.BASE_URL}${file}`), ready()]);
  if (!r.ok) throw new Error(`${file}: HTTP ${r.status}`);
  const buf = await r.arrayBuffer(), v = new DataView(buf);
  if (v.getUint32(0, true) !== PACK_MAGIC) throw new Error(`${file}: not a hero pack`);
  const n = v.getUint32(4, true);
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))) as PackHeader;
  return { header, body: new Uint8Array(buf, 8 + n), materials: header.materials.map(glbMaterial) };
}

/** the glb material a pack entry stands for, as GLTFLoader would have made it */
function glbMaterial(m: PackMaterial): THREE.Material {
  const s = new THREE.MeshStandardMaterial({
    name: m.name, roughness: m.roughness, metalness: m.metalness, emissiveIntensity: m.emissiveIntensity, opacity: m.opacity,
    transparent: m.transparent, alphaTest: m.alphaTest, side: m.side as THREE.Side, depthWrite: m.depthWrite,
  });
  s.color.fromArray(m.color);
  s.emissive.fromArray(m.emissive);
  return s;
}

const materialFor = (src: THREE.Material, role: MaterialRole) =>
  (role === 'shell' ? shellClass().material : role === 'streaks' ? streakMaterial() : role === 'class' ? classFor(src).material : resolveMaterial(src).material);

const decode = (f: PackFile, [at, bytes, count, stride, codec, filter]: Stream) =>
  decoder.decodeGltfBufferAsync(count, stride, f.body.subarray(at, at + bytes), codec ? 'TRIANGLES' : 'ATTRIBUTES', filter);

async function geometry(f: PackFile, g: PackGeometry): Promise<THREE.BufferGeometry> {
  const [index, ...attrs] = await Promise.all([decode(f, g.index), ...g.attrs.map((a) => decode(f, a.s))]);
  const out = new THREE.BufferGeometry();
  g.attrs.forEach((a, i) => {
    const b = attrs[i].buffer as ArrayBuffer, o = attrs[i].byteOffset, n = a.s[2] * a.size;
    out.setAttribute(a.name, a.type === 'f32' ? new THREE.BufferAttribute(new Float32Array(b, o, n), a.size)
      : a.type === 'i8n' ? new THREE.BufferAttribute(new Int8Array(b, o, n), a.size, true)
      : a.type === 'u16n' ? new THREE.BufferAttribute(new Uint16Array(b, o, n), a.size, true)
      : new THREE.Float16BufferAttribute(new Uint16Array(b, o, n), a.size));
  });
  const [, , count, stride] = g.index;
  out.setIndex(new THREE.BufferAttribute(stride === 4 ? new Uint32Array(index.buffer, index.byteOffset, count) : new Uint16Array(index.buffer, index.byteOffset, count), 1));
  out.boundingBox = new THREE.Box3().setFromArray(g.box);
  out.boundingSphere = new THREE.Sphere(new THREE.Vector3().fromArray(g.sphere), g.sphere[3]);
  return out;
}

function freeze(o: THREE.Object3D) {
  o.updateMatrix();
  o.matrixAutoUpdate = false;
}

async function mesh(f: PackFile, m: PackMesh, shared: Map<number, Promise<THREE.BufferGeometry>>): Promise<THREE.Mesh> {
  const g = await (shared.get(m.geo) ?? shared.set(m.geo, geometry(f, f.header.geometries[m.geo])).get(m.geo)!);
  const out = new THREE.Mesh(g, materialFor(f.materials[m.mat], m.role));
  out.name = m.name;
  out.castShadow = m.cast;
  out.receiveShadow = m.receive;
  out.layers.mask = m.layers;
  out.visible = m.visible;
  Object.assign(out.userData, m.userData);
  if (m.pose) { out.position.fromArray(m.pose, 0); out.quaternion.fromArray(m.pose, 3); out.scale.fromArray(m.pose, 7); }
  freeze(out);
  return out;
}

/** the invisible one-triangle stand-ins of LOD0's materials (src/heroes/proxies.ts warmGroup) */
function warm(f: PackFile, h: PackHero): THREE.Group {
  const group = new THREE.Group();
  group.name = `warm:${h.id}`;
  group.visible = false;
  for (const w of h.warm) {
    const g = new THREE.BufferGeometry();
    for (const [a, size] of w.layout) g.setAttribute(a, new THREE.BufferAttribute(new Float32Array(3 * size), size));
    const m = new THREE.Mesh(g, materialFor(f.materials[w.mat], w.role));
    m.name = w.name;
    m.receiveShadow = true;
    m.userData.collider = false;
    freeze(m);
    group.add(m);
  }
  freeze(group);
  return group;
}

const farFiles = new Map<string, Promise<PackFile>>();
/** Start downloading the far files (src/main.ts calls it with the data, before anything needs a hero). */
export function prefetchPack() {
  for (const { file } of pack?.far ?? []) if (!farFiles.has(file)) { const p = open(file); p.catch(() => {}); farFiles.set(file, p); }
}

/** A hero's resident parts from the pack, or null when it isn't in one (then the glb is read). */
export async function packedHero(id: string): Promise<PackedHero | null> {
  const entry = pack?.far.find((x) => x.ids.includes(id));
  if (!entry) return null;
  prefetchPack();
  let f: PackFile;
  try { f = await farFiles.get(entry.file)!; } catch (e) { console.warn('hero pack', e); return null; }
  const h = f.header.heroes?.find((x) => x.id === id);
  if (!h) return null;
  const shared = new Map<number, Promise<THREE.BufferGeometry>>();
  const [shell, shadow, collider] = await Promise.all([mesh(f, h.shell, shared), mesh(f, h.shadow, shared), h.collider ? mesh(f, h.collider, shared) : null]);
  return {
    box: new THREE.Box3().setFromArray(h.box), origin: new THREE.Vector3().fromArray(h.origin), triangles: h.triangles, fullTriangles: h.fullTriangles,
    shell, shadow, collider, warm: warm(f, h),
  };
}

/** Drop the downloaded far files once every hero is built (their bytes and the parsed headers). */
export function releasePack() { farFiles.clear(); }

/** A hero's near level from the pack (decoded off the main thread, glass already classified), or null. */
export async function packedLod0(id: string): Promise<Lod0 | null> {
  const file = pack?.lod0[id];
  if (!file) return null;
  let f: PackFile;
  try { f = await open(file); } catch (e) { console.warn('hero pack', e); return null; }
  const l = f.header.lod0!, shared = new Map<number, Promise<THREE.BufferGeometry>>();
  const group = new THREE.Group();
  group.name = `lod0:${id}`;
  for (const m of await Promise.all(l.meshes.map((x) => mesh(f, x, shared)))) group.add(m);
  if (l.streaks) {
    const b = await decode(f, l.streaks.s);
    const m = new THREE.Mesh(stripGeometry(new Int32Array(b.buffer, b.byteOffset, b.byteLength / 4), l.streaks.strength), streakMaterial());
    m.name = `${id}:streaks`;
    m.userData.noBatch = true;
    m.userData.collider = false;
    m.userData.cmFar = FAR; // no draw at all from further off (HeroLOD.update)
    m.raycast = () => {}; // (nothing to point at)
    freeze(m);
    group.add(m);
  }
  freeze(group);
  return { group, signs: l.signs as SignInfo[] };
}
