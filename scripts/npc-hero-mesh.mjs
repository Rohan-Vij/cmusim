/**
 * Hero geometry for the NPC walking graph (pipeline/build_npc_nav.py runs this): every hero glb's collision proxy and its
 * door- and glass-like parts near the ground, as raw triangles in local metres (x east, y north, z up).
 *   node scripts/npc-hero-mesh.mjs <out.bin> <out.json>
 * out.bin: Float32 xyz per vertex, 9 per triangle; out.json: [{ slug, osm, node, material, kind, start, count }] in floats.
 */
import { readFileSync, writeFileSync, existsSync, openSync, writeSync, closeSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const [out, index] = process.argv.slice(2);
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const { buildings } = JSON.parse(readFileSync('public/data/buildings.json', 'utf8'));
const fd = openSync(out, 'w');
const rows = [];
let at = 0;
for (const b of buildings) {
  if (!b.model || !existsSync(`public/${b.model}`)) continue;
  const doc = await io.read(`public/${b.model}`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || /^SHADOW_/.test(node.getName())) continue;
    const collider = /^COLLIDER_/.test(node.getName());
    const m = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      const material = prim.getMaterial()?.getName() ?? '';
      const kind = collider ? 'collider' : /door|entry/i.test(material) ? 'door' : /glass/i.test(material) && !/rail|spandrel/i.test(material) ? 'glass' : null;
      if (!kind) continue;
      const pos = prim.getAttribute('POSITION');
      const idx = prim.getIndices();
      const n = idx ? idx.getCount() : pos.getCount();
      const a = new Float32Array(n * 3);
      const v = [0, 0, 0];
      for (let i = 0; i < n; i++) {
        pos.getElement(idx ? idx.getScalar(i) : i, v);
        const X = m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12], Y = m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13], Z = m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14];
        a[i * 3] = X; a[i * 3 + 1] = -Z; a[i * 3 + 2] = Y;
      }
      writeSync(fd, Buffer.from(a.buffer));
      rows.push({ slug: b.hero?.slug ?? b.model, osm: b.id, node: node.getName(), material, kind, start: at, count: a.length });
      at += a.length;
    }
  }
}
closeSync(fd);
writeFileSync(index, JSON.stringify(rows));
console.log(`${new Set(rows.map((r) => r.slug)).size} heroes, ${(at / 9) | 0} triangles`);
