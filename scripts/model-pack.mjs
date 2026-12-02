// Pack a raw Blender glTF export into the runtime hero-building glb (generic for every hero; replaces the old
// `gltf-transform optimize ...` line). Proxy and sign nodes survive as separate nodes.
//
//   node scripts/model-pack.mjs <in.raw.glb> <out.glb> [--report] [--report-file <json>]
//        [--max-meshes 8] [--glass-id] [--name <BASE>]
//
//   e.g. node scripts/model-pack.mjs public/models/<slug>.raw.glb public/models/<slug>.glb --report
//
// Steps: dedup → flatten → bake node transforms of visual nodes → join visual primitives by material →
// [bake _GLASSID] → regroup into ≤ --max-meshes meshes → weld → meshopt (reorder, quantize,
// EXT_meshopt_compression) → prune.
// Visual nodes are everything except SHADOW_* / COLLIDER_* / SIGN_* (ARCHITECTURE.md, "glb conventions"),
// which are kept unjoined with their own transforms (proxies come out of Blender in world space).
// Materials are never merged, so the material count (= main-pass draw calls) is unchanged.
//
// --glass-id   bakes the vertex attribute _GLASSID (float, three.js name `_glassid`) on every glazing
//              primitive (material name matches glass|glazing|vault|atrium|window, as glazingRole() in
//              src/heroes/conventions.ts): 1 = open glazing (curtain wall, lobby, atrium: lit as a whole at
//              night), 0 = punched window (one room, lit at random). Same rule as the runtime fallback in
//              src/render/archLighting.ts (coplanar triangles joined across gaps < 0.6 m; a region of
//              >= 20 m² or >= 5 m tall is open), so the runtime can skip its own classification.
// --report     prints the JSON report on stdout (logs go to stderr); --report-file also writes it.
// Exit code 2 when a budget fails (visual meshes, triangles, proxy sizes).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { clearNodeTransform, dedup, flatten, join, meshopt, prune, unweldPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

export const BUDGETS = { visualMeshes: 8, tris: 60000, shadowTris: 3000, colliderTris: 16000 };
export const PROXY_PREFIXES = ['SHADOW_', 'COLLIDER_', 'SIGN_'];

const isGlass = (name) => { const r = glazingRole(name); return r !== null && r !== 'spandrel'; }; // transparent glazing (own mesh group)
const roleOf = (node) => {
  const n = (node.getName() || '').toUpperCase();
  if (n.startsWith('SHADOW_')) return 'shadow';
  if (n.startsWith('COLLIDER_')) return 'collider';
  if (n.startsWith('SIGN_')) return 'sign';
  return 'visual';
};

function primTris(prim) {
  if (prim.getMode() !== 4) return 0; // TRIANGLES only
  const idx = prim.getIndices();
  return Math.floor((idx ? idx.getCount() : prim.getAttribute('POSITION').getCount()) / 3);
}

/** Per-role statistics of a document (meshes, primitives, triangles, materials, node names). */
export function stats(doc) {
  const out = { visual: { nodes: 0, meshes: new Set(), primitives: 0, tris: 0, materials: new Set() }, proxies: {}, signs: [] };
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    const role = roleOf(node);
    const prims = mesh.listPrimitives();
    const tris = prims.reduce((n, p) => n + primTris(p), 0);
    if (role === 'visual') {
      out.visual.nodes++;
      out.visual.meshes.add(mesh);
      out.visual.primitives += prims.length;
      out.visual.tris += tris;
      for (const p of prims) out.visual.materials.add(p.getMaterial()?.getName() ?? '(none)');
    } else if (role === 'sign') {
      out.signs.push({ name: node.getName(), tris, text: node.getExtras()?.text ?? null });
    } else {
      out.proxies[node.getName()] = { role, tris, primitives: prims.length };
    }
  }
  return out;
}

const GLAZING = /glass|glazing|vault|atrium|window/i;
const glazingRole = (name) => {
  const n = (name || '').toLowerCase();
  if (!GLAZING.test(n)) return null;
  if (/vault|atrium/.test(n)) return 'atrium';
  if (/spandrel/.test(n)) return 'spandrel';
  if (/rail|fin|balustrade/.test(n)) return 'rail';
  return 'open';
};
const MULLION_GAP = 0.6, OPEN_AREA = 20, OPEN_HEIGHT = 5;

/** Open (1) / punched (0) per triangle for a list of world-space non-indexed position arrays (glTF Y-up). */
function classifyGlass(positions) {
  const tris = [];
  for (const [pi, pos] of positions.entries()) {
    for (let t = 0; t < pos.length / 9; t++) {
      const o = t * 9;
      const ax = pos[o], ay = pos[o + 1], az = pos[o + 2];
      const e1 = [pos[o + 3] - ax, pos[o + 4] - ay, pos[o + 5] - az], e2 = [pos[o + 6] - ax, pos[o + 7] - ay, pos[o + 8] - az];
      let nx = e1[1] * e2[2] - e1[2] * e2[1], ny = e1[2] * e2[0] - e1[0] * e2[2], nz = e1[0] * e2[1] - e1[1] * e2[0];
      const len = Math.hypot(nx, ny, nz) || 1;
      const area = len / 2;
      nx /= len; ny /= len; nz /= len;
      const d = nx * ax + ny * ay + nz * az;
      const key = `${Math.round(nx * 20)},${Math.round(ny * 20)},${Math.round(nz * 20)},${Math.round(d / 0.4)}`;
      const flat = Math.abs(ny) > 0.9;
      const ux = flat ? 1 : -nz, uz = flat ? 0 : nx, ul = Math.hypot(ux, uz) || 1;
      const us = [], vs = [];
      for (let k = 0; k < 3; k++) {
        const x = pos[o + k * 3], y = pos[o + k * 3 + 1], z = pos[o + k * 3 + 2];
        us.push((x * ux + z * uz) / ul);
        vs.push(flat ? z : y);
      }
      tris.push({ pi, t, key, area, u0: Math.min(...us), u1: Math.max(...us), v0: Math.min(...vs), v1: Math.max(...vs) });
    }
  }
  const parent = tris.map((_, i) => i);
  const find = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
  const buckets = new Map();
  tris.forEach((tr, i) => (buckets.get(tr.key) ?? buckets.set(tr.key, []).get(tr.key)).push(i));
  for (const ids of buckets.values()) {
    ids.sort((i, j) => tris[i].u0 - tris[j].u0);
    for (let x = 0; x < ids.length; x++) {
      const A = tris[ids[x]];
      for (let y = x + 1; y < ids.length; y++) {
        const B = tris[ids[y]];
        if (B.u0 > A.u1 + MULLION_GAP) break;
        if (B.v0 <= A.v1 + MULLION_GAP && A.v0 <= B.v1 + MULLION_GAP) parent[find(ids[x])] = find(ids[y]);
      }
    }
  }
  const agg = new Map();
  tris.forEach((tr, i) => {
    const r = find(i), g = agg.get(r) ?? { area: 0, v0: Infinity, v1: -Infinity };
    g.area += tr.area; g.v0 = Math.min(g.v0, tr.v0); g.v1 = Math.max(g.v1, tr.v1);
    agg.set(r, g);
  });
  const out = positions.map((pos) => new Uint8Array(pos.length / 9));
  tris.forEach((tr, i) => { const g = agg.get(find(i)); out[tr.pi][tr.t] = g.area >= OPEN_AREA || g.v1 - g.v0 >= OPEN_HEIGHT ? 1 : 0; });
  return out;
}

/** Bake _GLASSID on every visual glazing primitive (after join: one primitive per material, world space). */
function bakeGlassIds(doc, log) {
  const buffer = doc.getRoot().listBuffers()[0];
  const byRole = new Map();
  for (const node of doc.getRoot().listNodes()) {
    if (!node.getMesh() || roleOf(node) !== 'visual') continue;
    for (const prim of node.getMesh().listPrimitives()) {
      const role = glazingRole(prim.getMaterial()?.getName());
      if (!role || prim.getMode() !== 4) continue;
      unweldPrimitive(prim);
      const world = node.getWorldMatrix();
      const src = prim.getAttribute('POSITION');
      const pos = new Float32Array(src.getCount() * 3), v = [0, 0, 0];
      for (let i = 0; i < src.getCount(); i++) {
        src.getElement(i, v);
        pos[i * 3] = world[0] * v[0] + world[4] * v[1] + world[8] * v[2] + world[12];
        pos[i * 3 + 1] = world[1] * v[0] + world[5] * v[1] + world[9] * v[2] + world[13];
        pos[i * 3 + 2] = world[2] * v[0] + world[6] * v[1] + world[10] * v[2] + world[14];
      }
      (byRole.get(role) ?? byRole.set(role, []).get(role)).push({ prim, pos });
    }
  }
  const counts = { prims: 0, open: 0, punched: 0 };
  for (const list of byRole.values()) {
    const flags = classifyGlass(list.map((it) => it.pos));
    list.forEach(({ prim }, k) => {
      const f = flags[k], ids = new Float32Array(f.length * 3);
      for (let t = 0; t < f.length; t++) { ids.fill(f[t], t * 3, t * 3 + 3); counts[f[t] ? 'open' : 'punched']++; }
      prim.setAttribute('_GLASSID', doc.createAccessor().setType('SCALAR').setArray(ids).setBuffer(buffer));
      counts.prims++;
    });
  }
  log(`glass ids: ${counts.prims} glazing primitives, ${counts.open} open / ${counts.punched} punched triangles`);
  return counts;
}

/** Visual primitives → at most `max` meshes: one per material while that fits, else the biggest opaque
 *  materials keep their own mesh, all glass shares one, and the remaining opaque materials share one. */
function regroup(doc, base, max) {
  const scene = doc.getRoot().getDefaultScene() ?? doc.getRoot().listScenes()[0];
  const items = [];
  const oldNodes = [];
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || roleOf(node) !== 'visual') continue;
    oldNodes.push(node);
    for (const prim of mesh.listPrimitives()) {
      const mat = prim.getMaterial()?.getName() ?? 'none';
      items.push({ prim, mesh, mat, tris: primTris(prim), glass: isGlass(mat) });
    }
  }
  const byMat = new Map();
  for (const it of items) byMat.set(it.mat, [...(byMat.get(it.mat) ?? []), it]);
  const mats = [...byMat.entries()].map(([mat, list]) => ({ mat, list, tris: list.reduce((n, i) => n + i.tris, 0), glass: list[0].glass }));
  let groups;
  if (mats.length <= max) {
    groups = mats.map((m) => ({ name: m.mat, list: m.list }));
  } else {
    const glass = mats.filter((m) => m.glass);
    const opaque = mats.filter((m) => !m.glass).sort((a, b) => b.tris - a.tris);
    const own = Math.max(0, max - (glass.length ? 1 : 0) - 1);
    groups = opaque.slice(0, own).map((m) => ({ name: m.mat, list: m.list }));
    const rest = opaque.slice(own).flatMap((m) => m.list);
    if (rest.length) groups.push({ name: 'opaque', list: rest });
    if (glass.length) groups.push({ name: 'glass', list: glass.flatMap((m) => m.list) });
  }
  for (const g of groups) {
    const safe = g.name.replace(/[^A-Za-z0-9]+/g, '_').replace(/^_|_$/g, '');
    const mesh = doc.createMesh(`${base}_${safe}`);
    for (const it of g.list) { it.mesh.removePrimitive(it.prim); mesh.addPrimitive(it.prim); }
    scene.addChild(doc.createNode(`${base}_${safe}`).setMesh(mesh));
  }
  for (const node of oldNodes) {
    const mesh = node.getMesh();
    if (mesh && mesh.listPrimitives().length === 0) mesh.dispose();
    if (node.listChildren().length === 0) node.dispose();
  }
  return groups.length;
}

export async function pack(input, output, { maxMeshes = BUDGETS.visualMeshes, glassId = false, name, log = () => {} } = {}) {
  await MeshoptDecoder.ready;
  await MeshoptEncoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const doc = await io.read(input);
  // gltf-transform logs info to stdout; keep stdout for the JSON report
  const seen = new Set();
  const once = (m) => { if (!seen.has(m)) { seen.add(m); log(m); } };
  doc.setLogger({ debug() {}, info() {}, warn: (m) => once(`warn: ${m} (once per message)`), error: (m) => log(`error: ${m}`) });
  const before = stats(doc);
  const base = (name || path.basename(output).replace(/(\.raw)?\.glb$/i, '')).toUpperCase();

  await doc.transform(dedup(), flatten());
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || roleOf(node) !== 'visual') continue;
    if (mesh.listParents().filter((p) => p.propertyType === 'Node').length > 1) node.setMesh(mesh.clone());
    clearNodeTransform(node);
  }
  await doc.transform(join({ keepMeshes: false, keepNamed: false, filter: (n) => roleOf(n) === 'visual' }));
  const glass = glassId ? bakeGlassIds(doc, log) : null;
  const groups = regroup(doc, base, maxMeshes);
  log(`regrouped visual primitives into ${groups} meshes`);
  await doc.transform(
    weld(),
    meshopt({ encoder: MeshoptEncoder, level: 'high' }),
    prune({ keepAttributes: true, keepExtras: true }),
  );
  fs.mkdirSync(path.dirname(path.resolve(output)), { recursive: true });
  await io.write(output, doc);

  const after = stats(doc);
  const proxyOf = (prefix) => Object.entries(after.proxies).find(([k]) => k.toUpperCase().startsWith(prefix));
  const shadow = proxyOf('SHADOW_'), collider = proxyOf('COLLIDER_');
  const check = (value, max) => ({ value, max, ok: value != null && value <= max });
  const report = {
    input: path.resolve(input), output: path.resolve(output),
    inputKb: +(fs.statSync(input).size / 1024).toFixed(1), kb: +(fs.statSync(output).size / 1024).toFixed(1),
    meshes: after.visual.meshes.size, primitives: after.visual.primitives, tris: after.visual.tris,
    materials: after.visual.materials.size, materialNames: [...after.visual.materials].sort(),
    input_: { nodes: before.visual.nodes, meshes: before.visual.meshes.size, primitives: before.visual.primitives, tris: before.visual.tris, materials: before.visual.materials.size },
    proxies: after.proxies, signs: after.signs, glassId: glass ?? false,
    budgets: {
      meshes: check(after.visual.meshes.size, maxMeshes),
      tris: check(after.visual.tris, BUDGETS.tris),
      materialsUnchanged: { value: after.visual.materials.size, was: before.visual.materials.size, ok: after.visual.materials.size === before.visual.materials.size },
      trisUnchanged: { value: after.visual.tris, was: before.visual.tris, ok: Math.abs(after.visual.tris - before.visual.tris) <= 0.01 * before.visual.tris },
      shadow: shadow ? { name: shadow[0], ...check(shadow[1].tris, BUDGETS.shadowTris) } : { ok: false, missing: true },
      collider: collider ? { name: collider[0], ...check(collider[1].tris, BUDGETS.colliderTris) } : { ok: false, missing: true },
    },
  };
  report.ok = Object.values(report.budgets).every((b) => b.ok);
  return report;
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const args = process.argv.slice(2);
  const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d; };
  const valued = new Set(['--report-file', '--max-meshes', '--name']);
  const pos = args.filter((a, i) => !a.startsWith('--') && !valued.has(args[i - 1]));
  if (pos.length < 2) {
    console.error('usage: node scripts/model-pack.mjs <in.raw.glb> <out.glb> [--report] [--report-file f] [--max-meshes 8] [--glass-id] [--name BASE]');
    process.exit(1);
  }
  const report = await pack(pos[0], pos[1], {
    maxMeshes: Number(opt('max-meshes', BUDGETS.visualMeshes)), glassId: args.includes('--glass-id'), name: opt('name'),
    log: (m) => console.error(`[model-pack] ${m}`),
  });
  if (opt('report-file')) { fs.mkdirSync(path.dirname(path.resolve(opt('report-file'))), { recursive: true }); fs.writeFileSync(opt('report-file'), JSON.stringify(report, null, 1)); }
  if (args.includes('--report')) console.log(JSON.stringify(report, null, 1));
  else console.error(`[model-pack] ${report.output}: ${report.kb} kB | ${report.meshes} meshes, ${report.primitives} primitives, ${report.tris} tris, ${report.materials} materials | proxies ${Object.entries(report.proxies).map(([k, v]) => `${k} ${v.tris}`).join(', ') || 'none'} | ${report.ok ? 'OK' : 'BUDGET FAIL'}`);
  process.exit(report.ok ? 0 : 2);
}
