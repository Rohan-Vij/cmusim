// Copy COLLIDER_NEWELL_SIMON from one raw export into another, for a change to the visual surfaces that must not
// move the collision surfaces (REVIEW.md, "Coplanar surfaces"). Run between `hero.mjs export` and `hero.mjs pack`:
//   node blender/reference/newell_simon/src/keep_collider.mjs <old.raw.glb> public/models/newell_simon.raw.glb
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';

const [oldFile, file] = process.argv.slice(2), NAME = 'COLLIDER_NEWELL_SIMON';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const from = await io.read(oldFile), to = await io.read(file);
const find = (doc) => doc.getRoot().listNodes().find((n) => n.getName() === NAME);
const a = find(from), b = find(to);
if (a.getWorldMatrix().join() !== b.getWorldMatrix().join()) throw new Error('the two exports use different node matrices');
const [p, ...more] = a.getMesh().listPrimitives(), [q] = b.getMesh().listPrimitives();
if (more.length || p.listSemantics().join() !== q.listSemantics().join()) throw new Error('unexpected collider layout');
for (const s of p.listSemantics()) q.getAttribute(s).setArray(p.getAttribute(s).getArray().slice());
q.getIndices().setArray(p.getIndices().getArray().slice());
await io.write(file, to);
console.log(`${NAME}: ${q.getIndices().getCount() / 3} triangles kept from ${oldFile}`);
