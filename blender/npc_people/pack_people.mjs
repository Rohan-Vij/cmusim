// Pack the raw output of build_people.py into the one file the crowd renderer loads (src/npc/people/data.ts):
//
//   node blender/npc_people/pack_people.mjs <raw dir> public/models/characters/npc_people.bin
//
// Layout (little endian): 'NPCP', u32 version, u32 JSON bytes, the JSON (parts, clips, bones, section sizes; padded to
// 4), then three meshopt streams: vertices (32 bytes each), triangle indices, clip rows. Vertices and triangles are
// reordered per part for the vertex cache.
import fs from 'node:fs';
import path from 'node:path';
import { MeshoptEncoder } from 'meshoptimizer';

const [raw, out] = process.argv.slice(2);
if (!raw || !out) { console.error('usage: pack_people.mjs <raw dir> <out.bin>'); process.exit(1); }
await MeshoptEncoder.ready;
const meta = JSON.parse(fs.readFileSync(path.join(raw, 'meta.json'), 'utf8'));
const buf = (n) => { const b = fs.readFileSync(path.join(raw, n)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); };
const verts = new Uint32Array(buf('verts.bin')), index = new Uint32Array(buf('index.bin'));
const clips = new Uint8Array(buf('clips.bin'));
const outVerts = new Uint32Array(verts.length), outIndex = new Uint32Array(index.length);
for (const lods of Object.values(meta.parts)) {
  for (const [start, count] of Object.values(lods)) {
    if (!count) continue;
    const src = index.subarray(start, start + count);
    let lo = Infinity, hi = 0;
    for (const i of src) { lo = Math.min(lo, i); hi = Math.max(hi, i); }
    const local = src.map((i) => i - lo);
    const [remap] = MeshoptEncoder.reorderMesh(local, true, true); // reorders `local` in place too
    for (let i = 0; i < count; i++) outIndex[start + i] = local[i] + lo;
    for (let v = 0; v <= hi - lo; v++) {
      const to = remap[v];
      if (to !== 0xffffffff) outVerts.set(verts.subarray((v + lo) * 8, (v + lo) * 8 + 8), (to + lo) * 8);
    }
  }
}
const stride = meta.cols * 8;
const sections = [
  MeshoptEncoder.encodeVertexBuffer(new Uint8Array(outVerts.buffer), meta.verts, 32),
  MeshoptEncoder.encodeIndexBuffer(new Uint8Array(outIndex.buffer), outIndex.length, 4),
  MeshoptEncoder.encodeVertexBuffer(clips, clips.byteLength / stride, stride),
];
meta.indices = outIndex.length;
meta.rows = clips.byteLength / stride;
meta.sizes = sections.map((s) => s.byteLength);
let json = Buffer.from(JSON.stringify(meta));
json = Buffer.concat([json, Buffer.alloc((4 - (json.length % 4)) % 4, 0x20)]);
const head = Buffer.alloc(12);
head.write('NPCP', 0, 'latin1');
head.writeUInt32LE(1, 4);
head.writeUInt32LE(json.length, 8);
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, Buffer.concat([head, json, ...sections]));
console.log(JSON.stringify({ out, bytes: fs.statSync(out).size, vertices: meta.verts, triangles: meta.indices / 3, clipRows: meta.rows, sections: meta.sizes, json: json.length }));
