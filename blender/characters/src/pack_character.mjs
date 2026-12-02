// Pack a raw Blender character export into the runtime glb: dedup, weld, resample the sampled animation
// tracks (drops redundant keys), meshopt (reorder, quantize, EXT_meshopt_compression), prune. Skinning,
// vertex colours and bone names survive (unlike scripts/model-pack.mjs, which flattens for heroes).
//
//   node blender/characters/src/pack_character.mjs <in.raw.glb> <out.glb> [--max-tris 15000]
//
// Prints a JSON report (triangles, joints, animations, bytes). Exit code 2 when over the triangle budget.
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, resample, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const args = process.argv.slice(2);
const [input, output] = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
const maxTris = Number(args.includes('--max-tris') ? args[args.indexOf('--max-tris') + 1] : 15000);
if (!input || !output) {
  console.error('usage: pack_character.mjs <in.raw.glb> <out.glb> [--max-tris 15000]');
  process.exit(1);
}

await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.decoder': MeshoptDecoder,
  'meshopt.encoder': MeshoptEncoder,
});
const doc = await io.read(input);
await doc.transform(dedup(), weld(), resample({ tolerance: 1e-4 }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await io.write(output, doc);

const root = doc.getRoot();
let tris = 0;
const attributes = new Set();
for (const mesh of root.listMeshes()) {
  for (const prim of mesh.listPrimitives()) {
    const idx = prim.getIndices();
    tris += Math.floor((idx ? idx.getCount() : prim.getAttribute('POSITION').getCount()) / 3);
    for (const s of prim.listSemantics()) attributes.add(s);
  }
}
const report = {
  output,
  bytes: fs.statSync(output).size,
  rawBytes: fs.statSync(input).size,
  tris,
  meshes: root.listMeshes().length,
  materials: root.listMaterials().map((m) => m.getName()),
  joints: root.listSkins().reduce((n, s) => n + s.listJoints().length, 0),
  animations: root.listAnimations().map((a) => ({ name: a.getName(), channels: a.listChannels().length })),
  attributes: [...attributes],
  ok: tris <= maxTris,
};
console.log(JSON.stringify(report, null, 1));
process.exit(report.ok ? 0 : 2);
