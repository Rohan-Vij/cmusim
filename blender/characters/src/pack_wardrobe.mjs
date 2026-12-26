// The parts of the crowd's art that a player can wear (src/avatar/wear.ts), as a file of their own:
//
//   node blender/characters/src/pack_wardrobe.mjs [npc_people.bin] [wardrobe.bin]     (default: public/models/characters/)
//
// npc_people.bin (blender/npc_people/pack_people.mjs) also holds three coarser levels, props and every clip; a player needs
// level 0 only, on the student's skeleton, which the crowd shares. Per part: the vertices as they are (32 bytes, see
// build_people.py), their triangles, and a coarser triangle list on the same vertices for a player some way off.
//
// Layout (little endian): 'CMWB', u32 version, u32 JSON bytes, the JSON ({ range, verts, indices, sizes, bones, parts: name ->
// [first index, count, first coarse index, count] }, padded to 4), then two meshopt streams: vertices, triangle indices.
// The whole is gzip'd (hosts do not compress a .bin; the client unpacks it).
import fs from 'node:fs';
import path from 'node:path';
import { gzipSync } from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const DIR = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../../public/models/characters');
const [src = path.join(DIR, 'npc_people.bin'), out = path.join(DIR, 'wardrobe.bin')] = process.argv.slice(2);
/** props, and what only the crowd uses */
const SKIP = new Set(['cup', 'phone', 'umbrella', 'wheelchair']);
const COARSE = 0.32;

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const file = fs.readFileSync(src);
const ab = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength);
const dv = new DataView(ab);
if (dv.getUint32(0, true) !== 0x5043504e || dv.getUint32(4, true) !== 1) throw new Error(`${src}: not a crowd file`);
const jl = dv.getUint32(8, true);
const meta = JSON.parse(Buffer.from(ab, 12, jl).toString('utf8'));
const verts = new Uint8Array(meta.verts * 32), index = new Uint32Array(meta.indices);
MeshoptDecoder.decodeVertexBuffer(verts, meta.verts, 32, new Uint8Array(ab, 12 + jl, meta.sizes[0]));
MeshoptDecoder.decodeIndexBuffer(new Uint8Array(index.buffer), meta.indices, 4, new Uint8Array(ab, 12 + jl + meta.sizes[0], meta.sizes[1]));
const vu = new Uint32Array(verts.buffer);

const outVerts = [], outIndex = [], parts = {}, report = {};
let nv = 0;
for (const [name, levels] of Object.entries(meta.parts)) {
  if (!levels[0] || SKIP.has(name)) continue;
  const [start, count] = levels[0];
  const of = new Map(), local = new Uint32Array(count);
  for (let i = 0; i < count; i++) {
    const v = index[start + i];
    if (!of.has(v)) of.set(v, of.size);
    local[i] = of.get(v);
  }
  const pos = new Float32Array(of.size * 3);
  for (const [v, k] of of) {
    const a = vu[v * 8], b = vu[v * 8 + 1];
    pos.set([a & 65535, a >>> 16, b & 65535].map((x) => (x * 2 * meta.range) / 65535), k * 3);
  }
  const [coarse] = MeshoptSimplifier.simplify(local, pos, 3, Math.floor((count * COARSE) / 3) * 3, 0.03, ['ErrorAbsolute']);
  // triangles in strips again, for the index codec; the vertices keep their numbers
  const [to] = MeshoptEncoder.reorderMesh(coarse, true, true), back = new Uint32Array(of.size);
  to.forEach((n, old) => { if (n !== 0xffffffff) back[n] = old; });
  coarse.forEach((n, i) => { coarse[i] = back[n]; });
  const add = (list) => { const at = outIndex.length; for (const i of list) outIndex.push(i + nv); return [at, list.length]; };
  parts[name] = [...add(local), ...add(coarse)];
  for (const v of of.keys()) outVerts.push(vu.subarray(v * 8, v * 8 + 8));
  nv += of.size;
  report[name] = [count / 3, coarse.length / 3];
}
const vb = new Uint32Array(nv * 8);
outVerts.forEach((v, i) => vb.set(v, i * 8));
// finer than anybody sees and costly to store: positions to 0.4 mm, normals to 6 bits, occlusion to 5
for (let i = 0; i < vb.length; i += 8) {
  const near = (v, step, max) => Math.min(max, Math.round(v / step) * step);
  vb[i] = near(vb[i] & 65535, 8, 65528) | (near(vb[i] >>> 16, 8, 65528) << 16);
  vb[i + 1] = near(vb[i + 1] & 65535, 8, 65528) | (near((vb[i + 1] >>> 16) & 255, 4, 252) << 16) | (near(vb[i + 1] >>> 24, 4, 252) << 24);
  vb[i + 3] = (vb[i + 3] & 0x000fffff & ~(3 << 17)) | (near((vb[i + 3] >>> 20) & 255, 8, 255) << 20);
}
const sections = [
  MeshoptEncoder.encodeVertexBufferLevel(new Uint8Array(vb.buffer), nv, 32, 3, 1),
  MeshoptEncoder.encodeIndexBuffer(new Uint8Array(new Uint32Array(outIndex).buffer), outIndex.length, 4),
];
let json = Buffer.from(JSON.stringify({ range: meta.range, verts: nv, indices: outIndex.length, sizes: sections.map((s) => s.byteLength), bones: meta.bones.names, parts }));
json = Buffer.concat([json, Buffer.alloc((4 - (json.length % 4)) % 4, 0x20)]);
const head = Buffer.alloc(12);
head.write('CMWB', 0, 'latin1');
head.writeUInt32LE(1, 4);
head.writeUInt32LE(json.length, 8);
fs.writeFileSync(out, gzipSync(Buffer.concat([head, json, ...sections]), { level: 9 }));
console.log(JSON.stringify({ out, bytes: fs.statSync(out).size, vertices: nv, triangles: outIndex.length / 3, 'triangles near, far': report }));
