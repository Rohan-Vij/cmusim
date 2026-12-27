import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { classifyGlass, UNLIT_GLASS } from '../render/archLighting';
import { STRIP_INTS } from '../render/streaks';
import { ledgeStreaks } from './ledges';
import { classFor, resolveMaterial, shellClass } from './materialLibrary';
import { PACK_MAGIC, type MaterialRole, type PackAttr, type PackGeometry, type PackHeader, type PackHero, type PackMaterial, type PackMesh, type Stream } from './packFormat';
import { buildLod0, buildProxies, collectItems, warmGroup } from './proxies';
import { streakStrength, surfaceAge } from './surfaceAge';

/**
 * Build-time half of the hero pack (Node only, run by scripts/vite-hero-pack.mjs): runs the same functions the app would
 * run on a hero's glb (src/heroes/proxies.ts, the glass classification of src/render/archLighting.ts) and writes their
 * meshes out. Normals are stored as 8-bit, translucent colours as 16-bit, roughness / metalness and flags as half
 * floats, positions as floats rounded to under a millimetre.
 */

/** the encoder of the meshoptimizer package (a devDependency: the plugin hands it in) */
export interface Encoder {
  encodeGltfBuffer(source: Uint8Array, count: number, size: number, mode: string): Uint8Array;
  encodeFilterExp(source: Float32Array, count: number, stride: number, bits: number, mode?: string): Uint8Array;
}

class Writer {
  readonly header: PackHeader = { materials: [], geometries: [] };
  private readonly chunks: Uint8Array[] = [];
  private bytes = 0;
  private readonly geo = new Map<THREE.BufferGeometry, number>();
  private readonly mats = new Map<string, number>();

  constructor(private readonly enc: Encoder) {}

  private stream(raw: Uint8Array, count: number, stride: number, codec: 0 | 1, filter: 'NONE' | 'EXPONENTIAL' = 'NONE'): Stream {
    const data = this.enc.encodeGltfBuffer(raw, count, stride, codec ? 'TRIANGLES' : 'ATTRIBUTES');
    const at = this.bytes;
    this.chunks.push(data);
    this.bytes += data.byteLength;
    return [at, data.byteLength, count, stride, codec, filter];
  }

  /** records of `n` integers each */
  ints(a: Int32Array, n: number): Stream { return this.stream(new Uint8Array(a.buffer), a.length / n, n * 4, 0); }

  material(src: THREE.Material): number {
    const s = src as THREE.MeshStandardMaterial;
    if (!s.isMeshStandardMaterial || (s as THREE.MeshPhysicalMaterial).isMeshPhysicalMaterial || s.map || s.normalMap || s.emissiveMap || s.vertexColors) {
      throw new Error(`material ${src.name}: not a plain standard material`);
    }
    const m: PackMaterial = {
      name: s.name, color: s.color.toArray(), roughness: s.roughness, metalness: s.metalness, emissive: s.emissive.toArray(), emissiveIntensity: s.emissiveIntensity,
      opacity: s.opacity, transparent: s.transparent, alphaTest: s.alphaTest, side: s.side, depthWrite: s.depthWrite,
    };
    const k = JSON.stringify(m);
    let i = this.mats.get(k);
    if (i === undefined) { i = this.header.materials.push(m) - 1; this.mats.set(k, i); }
    return i;
  }

  geometry(source: THREE.BufferGeometry): number {
    const hit = this.geo.get(source);
    if (hit !== undefined) return hit;
    // collision and shadow meshes hold positions only: weld the corners their flat-shaded sources split
    const g = Object.keys(source.attributes).length === 1 ? weld(source) : source;
    const attrs = (Object.entries(g.attributes) as [string, THREE.BufferAttribute][]).map(([name, a]) => this.attribute(name, a));
    const n = g.getAttribute('position').count;
    const src = g.index ? g.index.array : Uint32Array.from({ length: n - (n % 3) }, (_, i) => i);
    const wide = n > 65535;
    const idx = wide ? Uint32Array.from(src) : Uint16Array.from(src);
    if (!g.boundingBox) g.computeBoundingBox();
    if (!g.boundingSphere) g.computeBoundingSphere();
    const b = g.boundingBox!, s = g.boundingSphere!;
    const out: PackGeometry = {
      attrs, index: this.stream(new Uint8Array(idx.buffer), idx.length, wide ? 4 : 2, 1),
      box: [...b.min.toArray(), ...b.max.toArray()], sphere: [...s.center.toArray(), s.radius],
    };
    const i = this.header.geometries.push(out) - 1;
    this.geo.set(source, i);
    return i;
  }

  private attribute(name: string, a: THREE.BufferAttribute): PackAttr {
    const n = a.count, k = a.itemSize;
    const get = (v: number, c: number) => (c < k ? a.getComponent(v, c) : 0); // denormalizes
    if (name === 'position') {
      // one exponent per axis: a fixed-point grid of 1 mm (2 mm for heroes over 256 m long), 0.5 mm under 128 m
      const f = new Float32Array(n * 3);
      for (let v = 0; v < n; v++) for (let c = 0; c < 3; c++) f[v * 3 + c] = get(v, c);
      return { name, size: 3, type: 'f32', s: this.stream(this.enc.encodeFilterExp(f, n, 12, 18, 'SharedComponent'), n, 12, 0, 'EXPONENTIAL') };
    }
    if (name === 'normal') {
      // four bytes: GPUs have no three-byte vertex format (the shader reads xyz)
      const o = new Int8Array(n * 4);
      for (let v = 0; v < n; v++) for (let c = 0; c < 3; c++) o[v * 4 + c] = Math.round(Math.max(-1, Math.min(1, get(v, c))) * 127);
      return { name, size: 4, type: 'i8n', s: this.stream(new Uint8Array(o.buffer), n, 4, 0) };
    }
    if (name === 'color' && k === 4) {
      const o = new Uint16Array(n * 4);
      for (let v = 0; v < n; v++) for (let c = 0; c < 4; c++) o[v * 4 + c] = Math.round(Math.max(0, Math.min(1, get(v, c))) * 65535);
      return { name, size: 4, type: 'u16n', s: this.stream(new Uint8Array(o.buffer), n, 8, 0) };
    }
    if (name === 'color' || name === 'uv') { // rgb stays float: a fourth component would switch three's colour-alpha program on
      const f = new Float32Array(n * k);
      for (let v = 0; v < n; v++) for (let c = 0; c < k; c++) f[v * k + c] = get(v, c);
      return { name, size: k, type: 'f32', s: this.stream(new Uint8Array(f.buffer), n, k * 4, 0) };
    }
    // cmRM, archOpen, cmGlass, _glassid: half floats, padded to whole pairs
    const w = k + (k % 2);
    const o = new Uint16Array(n * w);
    for (let v = 0; v < n; v++) for (let c = 0; c < k; c++) o[v * w + c] = THREE.DataUtils.toHalfFloat(Math.max(-65504, Math.min(65504, get(v, c))));
    return { name, size: w, type: 'f16', s: this.stream(new Uint8Array(o.buffer), n, w * 2, 0) };
  }

  finish(): Uint8Array {
    const text = new TextEncoder().encode(JSON.stringify(this.header));
    const pad = (4 - (text.byteLength % 4)) % 4, head = 8 + text.byteLength + pad;
    const out = new Uint8Array(head + this.bytes);
    const view = new DataView(out.buffer);
    view.setUint32(0, PACK_MAGIC, true);
    view.setUint32(4, text.byteLength + pad, true);
    out.set(text, 8);
    out.fill(32, 8 + text.byteLength, head);
    let o = head;
    for (const c of this.chunks) { out.set(c, o); o += c.byteLength; }
    return out;
  }
}

/** which glb material (and through which library step) gives a built mesh its material */
function provenance(material: THREE.Material, sources: THREE.Material[]): { src: THREE.Material; role: MaterialRole } {
  for (const src of sources) if (classFor(src).material === material) return { src, role: 'class' };
  for (const src of sources) if (resolveMaterial(src).material === material) return { src, role: 'canonical' };
  if (shellClass().material === material) return { src: sources[0], role: 'shell' };
  throw new Error(`no glb material gives ${material.name}`);
}

/** A positions-only geometry with equal corners (to 0.1 mm) shared and zero-area triangles dropped. */
function weld(g: THREE.BufferGeometry): THREE.BufferGeometry {
  const pos = g.getAttribute('position'), idx = g.index;
  const at = new Map<string, number>(), out: number[] = [], index: number[] = [];
  const id = (v: number) => {
    const x = pos.getX(v), y = pos.getY(v), z = pos.getZ(v);
    const k = `${Math.round(x * 1e4)},${Math.round(y * 1e4)},${Math.round(z * 1e4)}`;
    let i = at.get(k);
    if (i === undefined) { i = out.length / 3; at.set(k, i); out.push(x, y, z); }
    return i;
  };
  for (let t = 0, n = idx ? idx.count : pos.count; t + 2 < n; t += 3) {
    const a = id(idx ? idx.getX(t) : t), b = id(idx ? idx.getX(t + 1) : t + 1), c = id(idx ? idx.getX(t + 2) : t + 2);
    if (a !== b && b !== c && a !== c) index.push(a, b, c);
  }
  const w = new THREE.BufferGeometry();
  w.setAttribute('position', new THREE.BufferAttribute(new Float32Array(out), 3));
  w.setIndex(index);
  return w;
}

const IDENTITY = new THREE.Matrix4();

function packMesh(w: Writer, m: THREE.Mesh, sources: THREE.Material[]): PackMesh {
  if (Array.isArray(m.material)) throw new Error(`${m.name}: multi-material mesh`);
  const { src, role } = provenance(m.material, sources);
  m.updateMatrix();
  return {
    name: m.name, geo: w.geometry(m.geometry), mat: w.material(src), role,
    cast: m.castShadow, receive: m.receiveShadow, layers: m.layers.mask, visible: m.visible, userData: { ...m.userData },
    ...(m.matrix.equals(IDENTITY) ? {} : { pose: [...m.position.toArray(), ...(m.quaternion.toArray() as number[]), ...m.scale.toArray()] }),
  };
}

export interface BakeInput { id: string; model: string; glb: ArrayBuffer; lit: boolean }

/** Bake one far file (the resident parts of `heroes`) and one LOD0 file per hero. */
export async function bakeHeroes(heroes: BakeInput[], enc: Encoder): Promise<{ far: Uint8Array; lod0: Map<string, Uint8Array> }> {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const far = new Writer(enc);
  far.header.heroes = [];
  const lod0 = new Map<string, Uint8Array>();
  for (const h of heroes) {
    const gltf = await loader.parseAsync(h.glb, '');
    gltf.scene.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(gltf.scene);
    const origin = new THREE.Vector3((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2);
    const sources: THREE.Material[] = [];
    gltf.scene.traverse((o) => {
      const m = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh).material : null;
      for (const x of m ? [m].flat() : []) if (!sources.includes(x)) sources.push(x);
    });

    const px = buildProxies(gltf.scene, origin, h.id);
    const hero: PackHero = {
      id: h.id, model: h.model, box: [...box.min.toArray(), ...box.max.toArray()], origin: origin.toArray(), triangles: px.triangles, fullTriangles: px.fullTriangles,
      shell: packMesh(far, px.shell, sources), shadow: packMesh(far, px.shadow, sources), collider: px.collider ? packMesh(far, px.collider, sources) : null,
      warm: warmGroup(gltf.scene, origin, h.id).children.map((c) => {
        const m = c as THREE.Mesh, { src, role } = provenance(m.material as THREE.Material, sources);
        return { name: m.name, mat: far.material(src), role, layout: Object.entries(m.geometry.attributes).map(([a, v]) => [a, v.itemSize] as [string, number]) };
      }),
    };
    const strength = streakStrength(surfaceAge(h.id)), marks = strength > 0 ? ledgeStreaks(collectItems(gltf.scene, origin).visual) : null;
    if (marks) hero.warm.push({ name: 'warm:streaks', mat: far.material(sources[0]), role: 'streaks', layout: [['position', 3], ['cmStreak', 4]] });
    far.header.heroes.push(hero);

    const near = new Writer(enc);
    const { group, signs } = buildLod0(gltf.scene, origin, h.id);
    group.position.copy(origin);
    group.updateMatrix(); // the group is frozen; the classification below works in world space, like in the app
    group.updateMatrixWorld(true);
    const meshes = (group.children as THREE.Mesh[]).map((m) => {
      const mat = m.material as THREE.Material;
      if (h.lit && !Array.isArray(m.material) && mat.userData.cmKind === 'glass' && !UNLIT_GLASS.test(mat.name)) classifyGlass(m, new Map());
      return packMesh(near, m, sources);
    });
    near.header.lod0 = { id: h.id, meshes, signs, ...(marks ? { streaks: { s: near.ints(marks, STRIP_INTS), strength } } : {}) };
    lod0.set(h.id, near.finish());
  }
  return { far: far.finish(), lod0 };
}
