import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { finalizeMaterial } from '../render/materials';
import { FRAG_COLOR, FRAG_GLOW, FRAG_METAL, FRAG_PARS, FRAG_ROUGH } from '../npc/people/shaders';
import type { Costume } from './costume';
import { TARTAN_FRAG_PARS, type ClassicModel, type TartanUniforms } from './avatar';
import { LOOK_W, TARTAN_SLOT, bearing, shapeKey, wearLook, wearParts } from './wearLook';

/**
 * The detailed character: the crowd's clothes, body and face on a player's skeleton (docs/WARDROBE.md). A chunk of its own,
 * with public/models/characters/wardrobe.bin (blender/characters/src/pack_wardrobe.mjs), fetched by src/avatar/avatar.ts when a
 * costume first needs it.
 *
 * One WearBody per avatar: the geometry holds only the parts worn, the body's and face's shape already in the positions, so
 * three's own skinning, shadow and depth programs draw it; colours and face are a 28-texel texture the crowd's paint reads
 * (src/npc/people/shaders.ts FRAG_PARS). The index is [neck | body | head | coarse head | coarse body], so first person (no
 * head, but the neck in the collar) and distance are draw ranges.
 */
export const WEAR_URL = `${import.meta.env?.BASE_URL ?? '/'}models/characters/wardrobe.bin`;
/** beyond this (m) the coarse triangles */
export const COARSE_FROM = 14;

interface Meta { range: number; verts: number; indices: number; sizes: [number, number]; bones: string[]; parts: Record<string, [number, number, number, number]> }
/** a part unpacked: rest positions (m), bones by the student's numbers */
interface Piece {
  n: number;
  pos: Float32Array; normal: Float32Array;
  bone: Uint8Array; weight: Uint8Array;
  /** the two shape deltas (m); head: which pair of the look's numbers scales them */
  a: Float32Array; b: Float32Array; head: Uint8Array; headW: Float32Array;
  /** slot, shade * 200, kind, occlusion * 255 */
  tint: Uint8Array; rgb: Uint8Array;
  /** the tartan's u (m) */
  u: Float32Array | null;
  fine: Uint32Array; coarse: Uint32Array;
}

const I8 = (v: number, shift: number) => ((v << (24 - shift)) >> 24) * 0.001;
const HEAD_JOINT = [0, 1.555, -0.012];

/** Decode the file; gzip'd as shipped, or plain. */
export async function decodeWardrobe(file: ArrayBuffer): Promise<{ meta: Meta; verts: Uint32Array; index: Uint32Array }> {
  if (new DataView(file).getUint16(0, true) === 0x8b1f) {
    file = await new Response(new Blob([file]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  }
  const dv = new DataView(file);
  if (dv.getUint32(0, true) !== 0x42574d43 || dv.getUint32(4, true) !== 1) throw new Error('wardrobe: not a wardrobe file');
  const jl = dv.getUint32(8, true);
  const meta = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 12, jl))) as Meta;
  await MeshoptDecoder.ready;
  const verts = new Uint32Array(meta.verts * 8), index = new Uint32Array(meta.indices);
  MeshoptDecoder.decodeVertexBuffer(new Uint8Array(verts.buffer), meta.verts, 32, new Uint8Array(file, 12 + jl, meta.sizes[0]));
  MeshoptDecoder.decodeIndexBuffer(new Uint8Array(index.buffer), meta.indices, 4, new Uint8Array(file, 12 + jl + meta.sizes[0], meta.sizes[1]));
  return { meta, verts, index };
}

const smooth = (e0: number, e1: number, x: number) => { const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
const gauss = (x: number, c: number, s: number) => Math.exp(-(((x - c) / s) ** 2));

export class WearLibrary {
  private readonly pieces = new Map<string, Piece>();
  /** metres → the student mesh's own (quantized) vertex space, which its bind matrices expect */
  readonly toBind = new THREE.Matrix4();
  private readonly bones: Uint8Array;
  /** the arms' bones */
  readonly arms: ReadonlySet<number>;

  constructor(private readonly data: { meta: Meta; verts: Uint32Array; index: Uint32Array }, private readonly classic: ClassicModel) {
    const { skeleton } = classic;
    this.toBind.multiplyMatrices(classic.rest, classic.restInverse).invert();
    this.arms = new Set(skeleton.bones.flatMap((b, i) => /arm|hand/.test(b.name) ? [i] : []));
    // the crowd has a finger joint per hand; a player's hand is one bone
    this.bones = new Uint8Array(data.meta.bones.map((n) => Math.max(0, skeleton.bones.findIndex((b) => b.name === n.replace('fingers', 'hand')))));
  }

  has(name: string) { return name === 'hijab_in' || name.startsWith('classic_') || name in this.data.meta.parts; }

  piece(name: string): Piece {
    let p = this.pieces.get(name);
    if (!p) this.pieces.set(name, p = name === 'hijab_in' ? tuckIn(this.piece('hijab')) : name.startsWith('classic_') ? this.fromClassic(name.slice(8)) : this.unpack(name));
    return p;
  }

  private readonly fits = new Map<string, Map<Piece, Skin>>();
  /** settle(), kept for the last few sets of clothes: it does not depend on the body's shape, so a slider only moves points */
  settled(names: string[], pieces: Piece[]): Map<Piece, Skin> {
    const key = names.join();
    let f = this.fits.get(key);
    if (!f) f = settle(names.map((name, i) => ({ name, piece: pieces[i] })), this.arms);
    this.keep(key, f);
    return f;
  }
  /** the same, in steps */
  * settling(names: string[], pieces: Piece[]): Generator<void, void> {
    const key = names.join();
    if (!this.fits.has(key)) this.keep(key, yield* settleSteps(names.map((name, i) => ({ name, piece: pieces[i] })), this.arms));
  }
  private keep(key: string, f: Map<Piece, Skin>) {
    this.fits.delete(key); // (to the end: the oldest goes first)
    this.fits.set(key, f);
    if (this.fits.size > 24) this.fits.delete(this.fits.keys().next().value!);
  }

  private alloc(n: number): Omit<Piece, 'fine' | 'coarse' | 'u'> {
    return {
      n, pos: new Float32Array(n * 3), normal: new Float32Array(n * 3), bone: new Uint8Array(n * 4), weight: new Uint8Array(n * 4), a: new Float32Array(n * 3),
      b: new Float32Array(n * 3), head: new Uint8Array(n), headW: new Float32Array(n), tint: new Uint8Array(n * 4), rgb: new Uint8Array(n * 4).fill(255),
    };
  }

  private unpack(name: string): Piece {
    const { meta, verts, index } = this.data;
    const [f0, fn, c0, cn] = meta.parts[name];
    let lo = Infinity, hi = 0;
    for (let i = f0; i < f0 + fn; i++) { lo = Math.min(lo, index[i]); hi = Math.max(hi, index[i]); }
    const n = hi - lo + 1, p = this.alloc(n), k = (2 * meta.range) / 65535;
    const v = new THREE.Vector3();
    const headBone = meta.bones.indexOf('head');
    for (let i = 0; i < n; i++) {
      const o = (lo + i) * 8, w0 = verts[o], w1 = verts[o + 1], w2 = verts[o + 2], w3 = verts[o + 3], w4 = verts[o + 4], w5 = verts[o + 5], w6 = verts[o + 6];
      p.pos.set([(w0 & 65535) * k - meta.range, (w0 >>> 16) * k - 0.6, (w1 & 65535) * k - meta.range], i * 3);
      const ex = ((w1 >>> 16) & 255) / 127.5 - 1, ey = (w1 >>> 24) / 127.5 - 1, ez = 1 - Math.abs(ex) - Math.abs(ey);
      if (ez >= 0) v.set(ex, ey, ez); else v.set((1 - Math.abs(ey)) * (ex >= 0 ? 1 : -1), (1 - Math.abs(ex)) * (ey >= 0 ? 1 : -1), ez);
      v.normalize().toArray(p.normal, i * 3);
      const bones = [w2 & 63, (w2 >>> 6) & 63, (w2 >>> 12) & 63];
      const wa = Math.round(((w2 >>> 18) & 127) * 255 / 127), wb = Math.min(255 - wa, Math.round((w2 >>> 25) * 255 / 127));
      const ws = [wa, wb, 255 - wa - wb];
      for (let j = 0; j < 3; j++) {
        p.bone[i * 4 + j] = ws[j] ? this.bones[bones[j]] : 0;
        p.weight[i * 4 + j] = ws[j];
        if (bones[j] === headBone) p.headW[i] += ws[j] / 255;
      }
      p.tint.set([w3 & 31, (w3 >>> 5) & 255, (w3 >>> 13) & 15, (w3 >>> 20) & 255], i * 4);
      p.head[i] = (w3 >>> 19) & 1;
      p.a.set([I8(w4, 0), I8(w4, 8), I8(w4, 16)], i * 3);
      p.b.set([I8(w5, 0), I8(w5, 8), I8(w5, 16)], i * 3);
      p.rgb.set([w6 & 255, (w6 >>> 8) & 255, (w6 >>> 16) & 255], i * 4);
    }
    const local = (at: number, count: number) => index.slice(at, at + count).map((x) => x - lo);
    let fine = local(f0, fn), coarse = local(c0, cn);
    if (name === 'hijab') turnOut(p, fine, coarse);
    if (name === 'hood') {
      // its collar: seen from outside at the back and the sides, from inside behind the neck; open under the chin
      turnOut(p, fine, coarse);
      fine = openCollar(p, fine); coarse = openCollar(p, coarse);
      const cap = closeHole(p, fine, -0.125);
      fine = join(fine, cap); coarse = join(coarse, cap);
    }
    return { ...p, u: null, fine, coarse };
  }

  /** The head, the kilt and the roomy cap of the student, in the same form. */
  private fromClassic(what: string): Piece {
    const { geometry: g, parts } = this.classic;
    const src = parts.get(what === 'head' ? 'body' : what === 'kilt' ? 'bottom_kilt' : 'hat_cap_big') ?? [];
    const m = this.toBind.clone().invert(), v = new THREE.Vector3();
    const pos = g.getAttribute('position'), nor = g.getAttribute('normal'), si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight');
    const tint = g.getAttribute('cmTint'), col = g.getAttribute('color');
    const y = (i: number) => v.fromBufferAttribute(pos, i).applyMatrix4(m).y;
    const of = new Map<number, number>(), idx: number[] = [];
    for (let t = 0; t < src.length; t += 3) {
      // the student's body part is head, neck, hands and shoes in one
      if (what === 'head' && y(src[t]) < 1.42) continue;
      for (let j = 0; j < 3; j++) {
        const i = src[t + j];
        if (!of.has(i)) of.set(i, of.size);
        idx.push(of.get(i)!);
      }
    }
    const p = this.alloc(of.size), u = new Float32Array(of.size), names = this.classic.skeleton.bones.map((b) => b.name);
    for (const [i, k] of of) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m).toArray(p.pos, k * 3);
      v.fromBufferAttribute(nor, i).normalize().toArray(p.normal, k * 3);
      let left = 255, most = 0;
      for (let j = 0; j < 4; j++) {
        const w = Math.min(left, Math.round(sw.getComponent(i, j) * 255));
        p.bone[k * 4 + j] = w ? si.getComponent(i, j) : 0;
        p.weight[k * 4 + j] = w;
        left -= w;
        if (w > p.weight[k * 4 + most]) most = j;
        if (names[si.getComponent(i, j)] === 'head') p.headW[k] += w / 255;
      }
      p.weight[k * 4 + most] += left;
      const slot = Math.round(tint.getX(i)), tartan = slot === 11;
      if (tartan) u[k] = tint.getY(i);
      p.tint.set([tartan ? TARTAN_SLOT : slot, tartan ? 200 : Math.min(255, Math.round(tint.getY(i) * 200)), slot === 1 ? 2 : slot === 2 ? 3 : 0, 255], k * 4);
      p.rgb.set([0, 1, 2].map((j) => Math.round(255 * Math.min(1, col.getComponent(i, j)) ** (1 / 2.2))), k * 4);
      if (what === 'kilt') this.torsoShape(p, k);
    }
    const fine = new Uint32Array(idx);
    return { ...p, u, fine, coarse: fine };
  }

  /** The body's shape on a skirt: build_people.py shape(), its torso branch (x left, y up, z forward here). */
  private torsoShape(p: Piece | Omit<Piece, 'fine' | 'coarse' | 'u'>, k: number) {
    const x = p.pos[k * 3], z = p.pos[k * 3 + 1], y = -p.pos[k * 3 + 2];
    const sx = -0.065 * gauss(z, 1.42, 0.09) - 0.150 * gauss(z, 1.12, 0.10) + 0.055 * gauss(z, 0.90, 0.10) - 0.02;
    const sy = -0.10 * gauss(z, 1.12, 0.10) - 0.02;
    p.a.set([x * sx, 0, -(y * sy + 0.012 * gauss(z, 0.90, 0.07) * smooth(0.03, 0.09, y))], k * 3);
    const bx = 0.10 + 0.17 * gauss(z, 1.06, 0.15) - 0.06 * smooth(1.32, 1.46, z);
    const belly = 0.060 * gauss(z, 1.07, 0.13) * smooth(0.03, -0.07, y);
    p.b.set([x * bx, 0, -(y * (0.09 + 0.10 * gauss(z, 1.0, 0.2)) - belly)], k * 3);
  }
}

/**
 * The hijab's and the hood's lower half (neck and shoulders) facing outward. Files cut before the crowd's own were mended have
 * it inside out; in one that is right already nothing turns (the flat lids of the mended tubes face neither way).
 */
function turnOut(p: { pos: Float32Array; normal: Float32Array; tint: Uint8Array }, ...lists: Uint32Array[]) {
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), turned = new Set<number>();
  for (const l of lists) for (let i = 0; i < l.length; i += 3) {
    a.fromArray(p.pos, l[i] * 3); b.fromArray(p.pos, l[i + 1] * 3); c.fromArray(p.pos, l[i + 2] * 3);
    const y = (a.y + b.y + c.y) / 3, x = a.x + b.x + c.x, z = a.z + b.z + c.z;
    if (y > 1.6 || b.sub(a).cross(c.sub(a)).normalize().dot(a.set(x, 0, z).normalize()) > -0.2) continue;
    [l[i + 1], l[i + 2]] = [l[i + 2], l[i + 1]];
    for (let j = 0; j < 3; j++) turned.add(l[i + j]);
  }
  for (const v of turned) p.tint[v * 4 + 3] = Math.max(p.tint[v * 4 + 3], 215); // (its shade was taken on the inside)
  for (const v of turned) if (p.normal[v * 3] * p.pos[v * 3] + p.normal[v * 3 + 2] * p.pos[v * 3 + 2] < 0) for (let j = 0; j < 3; j++) p.normal[v * 3 + j] *= -1;
}

/** The hijab worn inside a coat's collar: its drape drawn in to the width of the neck. */
function tuckIn(p: Piece): Piece {
  const pos = p.pos.slice(), Z = -0.02;
  for (let i = 0; i < p.n; i++) {
    const y = pos[i * 3 + 1], x = pos[i * 3], z = pos[i * 3 + 2] - Z, r = Math.hypot(x, z);
    const most = 0.066 + 0.03 * Math.max(0, Math.min(1, (y - 1.47) / 0.07));
    if (y > 1.54 || r <= most) continue;
    pos[i * 3] = (x * most) / r;
    pos[i * 3 + 2] = Z + (z * most) / r;
  }
  return { ...p, pos };
}

/** A hood's collar (all of it below 1.6 m) without its front and its lids, both sides drawn. */
function openCollar(p: { pos: Float32Array }, l: Uint32Array) {
  const out: number[] = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i < l.length; i += 3) {
    a.fromArray(p.pos, l[i] * 3); b.fromArray(p.pos, l[i + 1] * 3); c.fromArray(p.pos, l[i + 2] * 3);
    const z = Math.max(a.z, b.z, c.z), collar = Math.max(a.y, b.y, c.y) < 1.6 && Math.min(a.z, b.z, c.z) > -0.1;
    if (collar && (z > 0.05 || Math.abs(b.sub(a).cross(c.sub(a)).normalize().y) > 0.9)) continue;
    out.push(l[i], l[i + 1], l[i + 2]);
    if (collar) out.push(l[i], l[i + 2], l[i + 1]);
  }
  return new Uint32Array(out);
}

const join = (a: Uint32Array, b: Uint32Array) => { const o = new Uint32Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
/** Triangles over the hole in the back of a piece (the open rim behind z): a fan of its corners, facing back. */
function closeHole(p: { pos: Float32Array }, tris: Uint32Array, z: number): Uint32Array {
  const rim = [...new Set(tris)].filter((v) => p.pos[v * 3 + 2] < z), out: number[] = [];
  const mx = rim.reduce((s, v) => s + p.pos[v * 3], 0) / rim.length, my = rim.reduce((s, v) => s + p.pos[v * 3 + 1], 0) / rim.length;
  const turn = (v: number) => Math.atan2(p.pos[v * 3 + 1] - my, p.pos[v * 3] - mx);
  rim.sort((a, b) => turn(b) - turn(a)); // clockwise seen from the front: outward at the back
  for (let i = 1; i + 1 < rim.length; i++) out.push(rim[0], rim[i], rim[i + 1]);
  return new Uint32Array(out);
}

let loading: Promise<WearLibrary> | null = null;
/** Fetch and unpack once; a failed fetch may be tried again. */
export function loadWardrobe(classic: ClassicModel, url = WEAR_URL): Promise<WearLibrary> {
  return (loading ??= (async () => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`wardrobe: ${r.status} ${url}`);
    return new WearLibrary(await decodeWardrobe(await r.arrayBuffer()), classic);
  })().catch((e) => { loading = null; throw e; }));
}

const VERT_PARS = /* glsl */ `
attribute vec4 wearRest; // rest position (m), the tartan's u
attribute vec4 wearTint; // slot, shade * 200, kind, occlusion * 255
attribute vec3 wearRgb;
uniform highp sampler2D tLook;
uniform vec4 uFace;
varying vec3 vNpcRest;
varying vec3 vNpcCol;
flat varying vec4 vNpcFace;
flat varying vec3 vNpcId;
varying vec3 vCmTartan;
`;
const VERT = /* glsl */ `
{
  int slot = int( wearTint.x + 0.5 );
  vec3 base = slot == 0 ? pow( wearRgb, vec3( 2.2 ) ) : texelFetch( tLook, ivec2( slot, 0 ), 0 ).rgb * ( wearTint.y / 200.0 );
  vNpcCol = base * mix( 0.42, 1.0, wearTint.w / 255.0 );
  vNpcRest = wearRest.xyz;
  vNpcId = vec3( 0.0, wearTint.z + 32.0 * wearTint.x, 0.0 );
  vNpcFace = uFace;
  vCmTartan = slot == ${TARTAN_SLOT} ? vec3( 1.0, wearRest.w, wearRest.y ) : vec3( 0.0 );
}
`;

function wearShader(this: THREE.Material, s: THREE.WebGLProgramParametersWithUniforms) {
  Object.assign(s.uniforms, this.userData.wear);
  s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${VERT_PARS}`).replace('#include <color_vertex>', VERT);
  s.fragmentShader = s.fragmentShader
    .replace('#include <common>', `#include <common>\n${FRAG_PARS}${TARTAN_FRAG_PARS}`)
    .replace('#include <color_fragment>', `${FRAG_COLOR}\nif ( vCmTartan.x > 0.5 ) diffuseColor.rgb = cmTartan( vCmTartan.yz );`)
    .replace('#include <roughnessmap_fragment>', FRAG_ROUGH)
    .replace('#include <metalnessmap_fragment>', FRAG_METAL)
    .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${FRAG_GLOW}`);
}

/** how far (m) over the layer below a layer may lie at rest and still carry it; past its edge the hold fades over HEM */
const COVER = 0.075, HEM = 0.06;
/** what lies under another layer is drawn in by this much (m): big triangles cut corners between the same points. Skirts have the largest. */
const TUCK = 0.012, TUCK_SKIRT = 0.02, TUCK_KILT = 0.03;
/** what lies over the top, how near and how far it presses it in (m) */
const OVER_TOP: readonly [string, number, number][] = [['backpack', 0.05, 0], ['scarf', 0.03, 0], ['hijab', 0.04, 0.012], ['hood', 0.03, 0]];
interface Skin { bone: Uint8Array; weight: Uint8Array; /** how far in (m), per vertex */ tuck?: Float32Array }

const trunks = new WeakMap<Piece, MeshBVH>();
/** a piece without its sleeves: those pass over other things but carry nothing */
function trunkOf(p: Piece, arms: ReadonlySet<number>): MeshBVH {
  let b = trunks.get(p);
  if (!b) {
    const onArm = (i: number) => { let w = 0; for (let k = 0; k < 4; k++) if (arms.has(p.bone[i * 4 + k])) w += p.weight[i * 4 + k]; return w > 100; };
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(p.pos, 3));
    const list: number[] = [];
    for (let i = 0; i < p.fine.length; i += 3) if (!onArm(p.fine[i]) && !onArm(p.fine[i + 1]) && !onArm(p.fine[i + 2])) list.push(p.fine[i], p.fine[i + 1], p.fine[i + 2]);
    g.setIndex(list);
    trunks.set(p, b = new MeshBVH(g));
  }
  return b;
}
/**
 * Skin weights so that nothing comes through in a run, a jump or a swing, which the crowd never makes: where a layer lies
 * over another at rest, the one below takes the weights of the point that covers it, and so moves with it. Top to bottom:
 * the pack and the scarf carry the top, the top carries the trousers; a lanyard is carried instead. Pieces not in the
 * result keep their own weights.
 */
export function settle(all: readonly { name: string; piece: Piece }[], arms: ReadonlySet<number>): Map<Piece, Skin> {
  const steps = settleSteps(all, arms);
  for (;;) { const s = steps.next(); if (s.done) return s.value; }
}
function* settleSteps(all: readonly { name: string; piece: Piece }[], arms: ReadonlySet<number>): Generator<void, Map<Piece, Skin>> {
  const out = new Map<Piece, Skin>();
  const ray = new THREE.Ray(), o = new THREE.Vector3(), n = new THREE.Vector3(), q = new THREE.Vector3(), t = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  const sum = new Float32Array(32);
  const carry = function* (take: Piece, give: Piece, hangs: boolean, reach: number, tuck: number): Generator<void, void> {
    const bvh = trunkOf(give, arms);
    yield;
    const ix = bvh.geometry.index!.array, src: Skin = out.get(give) ?? give, old: Skin = out.get(take) ?? take;
    const bone = old.bone.slice(), weight = old.weight.slice(), inward = tuck ? new Float32Array(take.n) : undefined;
    for (let i = 0; i < take.n; i++) {
      if (i % 256 === 255) yield;
      let own = 0;
      for (let k = 0; k < 4; k++) if (arms.has(take.bone[i * 4 + k])) own += take.weight[i * 4 + k];
      if (own > 100) continue;
      o.fromArray(take.pos, i * 3); n.fromArray(take.normal, i * 3);
      let face = -1, hold = 1;
      if (!hangs) {
        ray.origin.copy(o).addScaledVector(n, -0.002);
        ray.direction.copy(n);
        const h = bvh.raycastFirst(ray, THREE.DoubleSide, 0, reach);
        if (h && h.faceIndex != null && Math.abs(h.face!.normal.dot(n)) > 0.25) { face = h.faceIndex; q.copy(h.point); }
      }
      if (face < 0) {
        const h = bvh.closestPointToPoint(o, undefined, 0, hangs ? reach : HEM);
        if (!h) continue;
        face = h.faceIndex; q.copy(h.point);
        if (!hangs) hold = 1 - h.distance / HEM;
      } else if (inward) inward[i] = tuck;
      const v = [ix[face * 3], ix[face * 3 + 1], ix[face * 3 + 2]];
      v.forEach((x, j) => t[j].fromArray(give.pos, x * 3));
      if (!THREE.Triangle.getBarycoord(q, t[0], t[1], t[2], q)) continue;
      sum.fill(0);
      for (let k = 0; k < 4; k++) {
        for (let j = 0; j < 3; j++) sum[src.bone[v[j] * 4 + k]] += hold * src.weight[v[j] * 4 + k] * Math.max(0, q.getComponent(j));
        sum[old.bone[i * 4 + k]] += (1 - hold) * old.weight[i * 4 + k];
      }
      const best: number[] = [];
      for (let k = 0; k < 4; k++) {
        let b = -1;
        for (let j = 0; j < sum.length; j++) if (sum[j] > 0.5 && !best.includes(j) && (b < 0 || sum[j] > sum[b])) b = j;
        if (b >= 0) best.push(b);
      }
      const total = best.reduce((s, b) => s + sum[b], 0);
      if (!total) continue;
      let left = 255;
      for (let k = 3; k >= 0; k--) {
        const w = k === 0 ? left : best[k] === undefined ? 0 : Math.round((sum[best[k]] / total) * 255);
        bone[i * 4 + k] = w ? best[k] : 0;
        weight[i * 4 + k] = w;
        left -= w;
      }
    }
    out.set(take, { bone, weight, tuck: inward });
  };
  const find = (x: string) => all.find((a) => a.name.startsWith(x))?.piece;
  const top = find('top_')!, bottom = find('bottom_') ?? find('classic_kilt')!;
  for (const [name, reach, tuck] of OVER_TOP) { const p = find(name); if (p && !all.some((a) => a.name === 'hijab_in' && a.piece === p)) yield* carry(top, p, false, reach, tuck); }
  yield* carry(bottom, top, false, COVER, find('classic_kilt') ? TUCK_KILT : all.some((a) => /skirt/.test(a.name)) ? TUCK_SKIRT : TUCK);
  // hair under a hat and the head under a hijab share the head's bone: they only make room
  const hooded = !!find('hood');
  const press = (take: Piece | undefined, give: Piece | undefined, depth: number, neck = 0) => {
    if (!take || !give) return;
    const bvh = trunkOf(give, arms), inward = new Float32Array(take.n);
    for (let i = 0; i < take.n; i++) {
      n.fromArray(take.normal, i * 3);
      ray.origin.fromArray(take.pos, i * 3).addScaledVector(n, -0.02);
      ray.direction.copy(n);
      if (bvh.raycastFirst(ray, THREE.DoubleSide, 0, 0.06)) inward[i] = hooded && take.pos[i * 3 + 2] > -0.02 ? Math.min(depth, 0.004) : depth; // (the hairline shows in a hood)
      if (take.pos[i * 3 + 1] < 1.56) inward[i] = Math.max(inward[i], neck * (1 - take.headW[i]));
    }
    out.set(take, { bone: take.bone, weight: take.weight, tuck: inward });
  };
  yield;
  const hair = find('hair_');
  press(hair, find('hat_') ?? find('classic_cap') ?? find('hood'), hooded || all.some((a) => /hair_(curly|bun|locs)/.test(a.name)) ? 0.016 : 0.005);
  press(all.find((a) => a.name === 'head' || a.name === 'classic_head')?.piece, find('hijab'), 0.006, all.some((a) => a.name === 'hijab_in') ? 0.034 : 0.024);
  const lanyard = find('lanyard');
  if (lanyard) yield* carry(lanyard, top, true, 0.03, 0);
  return out;
}

/** Put pieces together: the attributes and index of one person. */
/**
 * The neck of a head: the shell that stands on the shoulders, without what moves with the head alone. First person looks down
 * into the collar, which is hollow without it. Its top is so near the eye that the camera's near plane may cut it open: so both
 * sides, and where it is an open tube a lid and a floor. (The chin is a shell of its own: with the head shrunk away its scraps
 * would hang on the neck, mouth and all.)
 */
const necks = new WeakMap<Piece, Uint32Array>();
function neckOf(p: Piece): Uint32Array {
  const known = necks.get(p);
  if (known) return known;
  const out: number[] = [], up = (v: number) => p.headW[v] > 0.99, y = (v: number) => p.pos[v * 3 + 1];
  const cell = (x: number) => Math.round(x * 5000) + 16384;
  // (by place: the corners of a seam are several vertices)
  const at = Array.from({ length: p.n }, (_, v) => (cell(p.pos[v * 3]) * 32768 + cell(y(v))) * 32768 + cell(p.pos[v * 3 + 2]));
  // the shell: from the base up, triangle by triangle
  const shell = new Set<number>();
  for (let v = 0; v < p.n; v++) if (y(v) < 1.45) shell.add(at[v]);
  for (let grown = true; grown;) {
    grown = false;
    for (let i = 0; i < p.fine.length; i += 3) {
      const t = [at[p.fine[i]], at[p.fine[i + 1]], at[p.fine[i + 2]]], n = t.filter((k) => shell.has(k)).length;
      if (n && n < 3) { t.forEach((k) => shell.add(k)); grown = true; }
    }
  }
  const edges = new Map<string, number[]>();
  for (let i = 0; i < p.fine.length; i += 3) {
    const t = [p.fine[i], p.fine[i + 1], p.fine[i + 2]];
    if (!shell.has(at[t[0]])) continue;
    if (!t.every(up)) out.push(t[0], t[1], t[2], t[0], t[2], t[1]);
    for (let j = 0; j < 3; j++) {
      const a = t[j], b = t[(j + 1) % 3], key = at[a] < at[b] ? `${at[a]} ${at[b]}` : `${at[b]} ${at[a]}`;
      if (edges.has(key)) edges.set(key, []); else edges.set(key, [a, b]);
    }
  }
  for (const top of [false, true]) {
    const rim = new Map<number, number>();
    for (const e of edges.values()) for (const v of e) if (y(v) > 1.5 === top && !up(v)) rim.set(at[v], v);
    const ring = [...rim.values()], mid = (j: number) => ring.reduce((s, v) => s + p.pos[v * 3 + j], 0) / ring.length, x = mid(0), z = mid(2);
    const turn = (v: number) => Math.atan2(p.pos[v * 3] - x, p.pos[v * 3 + 2] - z);
    ring.sort((a, b) => turn(a) - turn(b)); // counter-clockwise from above
    for (let i = 1; i + 1 < ring.length; i++) out.push(ring[0], ring[i], ring[i + 1]);
  }
  const neck = new Uint32Array(out);
  necks.set(p, neck);
  return neck;
}

export function wearGeometry(lib: WearLibrary, c: Costume): { geometry: THREE.BufferGeometry; ranges: Ranges } {
  const { body, head } = wearParts(c);
  const bodyP = body.map((n) => lib.piece(n)), headP = head.map((n) => lib.piece(n)), all = [...bodyP, ...headP];
  const worn = lib.settled([...body, ...head], all);
  const look = wearLook(c), g = new THREE.BufferGeometry();
  const n = all.reduce((s, p) => s + p.n, 0);
  const pos = new Float32Array(n * 3), normal = new Float32Array(n * 3), rest = new Float32Array(n * 4);
  const bone = new Uint8Array(n * 4), weight = new Uint8Array(n * 4), tint = new Uint8Array(n * 4), rgb = new Uint8Array(n * 4);
  const shape = [look[80], look[81], look[82], look[83]], hs = look[87] - 1;
  const v = new THREE.Vector3(), base = new Map<Piece, number>();
  let o = 0;
  for (const p of all) {
    base.set(p, o);
    const skin: Skin = worn.get(p) ?? p;
    normal.set(p.normal, o * 3); bone.set(skin.bone, o * 4); weight.set(skin.weight, o * 4); tint.set(p.tint, o * 4); rgb.set(p.rgb, o * 4);
    for (let i = 0; i < p.n; i++) {
      const i3 = i * 3, ka = p.head[i] ? shape[2] : shape[0], kb = p.head[i] ? shape[3] : shape[1], hw = p.headW[i] * hs;
      for (let j = 0; j < 3; j++) {
        const q = p.pos[i3 + j] + p.a[i3 + j] * ka + p.b[i3 + j] * kb - (skin.tuck ? skin.tuck[i] * p.normal[i3 + j] : 0);
        v.setComponent(j, q + hw * (q - HEAD_JOINT[j]));
        rest[(o + i) * 4 + j] = p.pos[i3 + j];
      }
      if (p.u) rest[(o + i) * 4 + 3] = p.u[i];
      v.applyMatrix4(lib.toBind).toArray(pos, (o + i) * 3);
    }
    o += p.n;
  }
  const lists: [Piece, Uint32Array][][] = [
    [[headP[0], neckOf(headP[0])]],
    bodyP.map((p) => [p, p.fine]), headP.map((p) => [p, p.fine]), headP.map((p) => [p, p.coarse]), bodyP.map((p) => [p, p.coarse]),
  ];
  const sizes = lists.map((l) => l.reduce((s, [, x]) => s + x.length, 0));
  const index = new Uint16Array(sizes.reduce((s, x) => s + x, 0));
  let at = 0;
  for (const l of lists) for (const [p, x] of l) { const b = base.get(p)!; for (let i = 0; i < x.length; i++) index[at++] = x[i] + b; }
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  g.setAttribute('skinIndex', new THREE.BufferAttribute(bone, 4));
  g.setAttribute('skinWeight', new THREE.BufferAttribute(weight, 4, true));
  g.setAttribute('wearRest', new THREE.BufferAttribute(rest, 4));
  g.setAttribute('wearTint', new THREE.BufferAttribute(tint, 4));
  g.setAttribute('wearRgb', new THREE.BufferAttribute(rgb, 4, true));
  g.setIndex(new THREE.BufferAttribute(index, 1));
  g.name = 'avatar:wear';
  const [k, b0, h0, h1, b1] = sizes;
  return { geometry: g, ranges: { near: [k, b0 + h0], far: [k + b0 + h0, h1 + b1], nearBody: [0, k + b0], farBody: [k + b0 + h0 + h1, b1] } };
}
type Range = [number, number];
export interface Ranges { near: Range; far: Range; nearBody: Range; farBody: Range }

export class WearBody {
  readonly material: THREE.MeshStandardMaterial;
  geometry = new THREE.BufferGeometry();
  /** see bearing() */
  bearing = { spread: 0, left: 0, run: 0, stoop: 0 };
  private ranges: Ranges | null = null;
  private key = '';
  private readonly look = new Float32Array(LOOK_W * 4);
  private readonly tex: THREE.DataTexture;
  private readonly face = new THREE.Vector4();
  private clock = 0;
  private nextBlink = 2;
  private far = false;

  constructor(private readonly lib: WearLibrary, tartan: TartanUniforms, plain: boolean) {
    this.tex = new THREE.DataTexture(this.look, LOOK_W, 1, THREE.RGBAFormat, THREE.FloatType);
    this.tex.internalFormat = 'RGBA32F';
    this.tex.name = 'avatar-look';
    const m = this.material = new THREE.MeshStandardMaterial({ roughness: 0.9, metalness: 0 });
    m.name = plain ? 'AvatarWearPreview' : 'AvatarWear';
    m.userData.wear = { tLook: { value: this.tex }, uFace: { value: this.face }, uTtCol: tartan.uTtCol, uTtEdge: tartan.uTtEdge, uTt: tartan.uTt };
    m.onBeforeCompile = wearShader;
    m.customProgramCacheKey = () => 'avatar-wear';
    if (!plain) finalizeMaterial(m, 'emissive'); // as the crowd's: no surface noise, weather applies
  }

  /** The slow half of set() in small steps: what it leaves is kept by the library, for this person and the next. */
  * prepare(c: Costume): Generator<void, void> {
    const { body, head } = wearParts(c), names = [...body, ...head];
    for (const n of names) { this.lib.piece(n); yield; }
    neckOf(this.lib.piece(head[0]));
    yield;
    yield* this.lib.settling(names, names.map((n) => this.lib.piece(n)));
  }

  /** Dress in a costume. True when the geometry is a new one. */
  set(c: Costume): boolean {
    wearLook(c, this.look);
    this.tex.needsUpdate = true;
    this.bearing = bearing(c);
    const key = shapeKey(c);
    if (key === this.key) return false;
    this.key = key;
    this.geometry.dispose();
    const { geometry, ranges } = wearGeometry(this.lib, c);
    this.geometry = geometry;
    this.ranges = ranges;
    geometry.setDrawRange(...ranges.near); // (until the first update)
    return true;
  }

  /** Per frame: what is drawn (no head in first person; coarse some way off), blinking. */
  update(dt: number, headless: boolean, dist: number) {
    const r = this.ranges;
    if (!r) return;
    this.far = dist > (this.far ? COARSE_FROM - 1 : COARSE_FROM + 1);
    const [a, n] = headless ? (this.far ? r.farBody : r.nearBody) : this.far ? r.far : r.near;
    this.geometry.setDrawRange(a, n);
    this.clock += dt;
    const t = this.clock - this.nextBlink;
    this.face.x = t < 0 ? 0 : Math.max(0, Math.min(1, 1.4 * (1 - Math.abs(t - 0.09) / 0.09)));
    if (t > 0.18) { this.clock = 0; this.nextBlink = 2.5 + 2.5 * Math.random(); }
  }

  dispose() {
    this.geometry.dispose();
    this.material.dispose();
    this.tex.dispose();
  }
}
