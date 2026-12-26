// node --test src/landscape/tests/closeup.test.mjs
// What the close-up grass and hedges cost (triangles per preset) and where they show, plus the assembled shaders: every
// name they use is declared, for each shading tier.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { registerHooks, stripTypeScriptTypes } from 'node:module';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
// the app's imports have no extension (Node wants one), and its classes use parameter properties
registerHooks({
  resolve: (s, c, next) => next(/^\.\.?\/[^.]*$/.test(s) ? `${s}.ts` : s, c),
  load: (url, c, next) => (/\/src\/.*\.ts$/.test(url) ? { format: 'module', shortCircuit: true, source: stripTypeScriptTypes(fs.readFileSync(fileURLToPath(url), 'utf8'), { mode: 'transform' }) } : next(url, c)),
});
globalThis.location ??= { search: '' };
globalThis.addEventListener ??= () => {};
const { GrassRing } = await import('../grass.ts');
const { buildHedges, HedgeLeaves, HEDGE_SPRIGS, MAX_SPRIGS, packSprigs, sprigScale, SPRIG_TRIS } = await import('../hedges.ts');
const { groundMaterial, GROUND_CLASSES } = await import('../../groundcover.ts');
const { foliageMaterial } = await import('../foliage.ts');
const { CANOPY_RES, pavedMap, RES } = await import('../../groundRaster.ts');

const flat = { heightAt: () => 0, heightTex: null, grid: () => new THREE.Vector4(0, 0, 1, 10), ground: { uniforms: () => ({}) } };
const land = JSON.parse(fs.readFileSync(new URL('../../../public/data/landscape.json', import.meta.url), 'utf8'));

test('the grass ring draws no more triangles than the single blades did', () => {
  // the ring of 2026-12: blades per tuft x 3 triangles, one tuft per cell
  const before = { medium: 4 * 3, high: 6 * 3, ultra: 6 * 3 };
  const ring = new GrassRing(flat, 'high');
  for (const [q, was] of Object.entries(before)) {
    ring.setQuality(q);
    let cells = 0, tris = 0;
    for (const m of ring.group.children) { cells += m.geometry.instanceCount; tris += m.geometry.instanceCount * m.geometry.drawRange.count / 3; }
    console.log(`# grass ${q}: ${cells} cells, ${tris} triangles in the whole ring`);
    assert.ok(tris <= cells * was && ring.group.children.length === 16);
  }
  ring.setQuality('low');
  assert.equal(ring.group.children.reduce((n, m) => n + m.geometry.instanceCount, 0), 0);
});

test('sports turf and pitches are never lawns, roads never walks', () => {
  for (const c of ['pitch', 'sports', 'turf', 'meadow']) assert.ok(!GROUND_CLASSES[c].lawn, c);
  for (const c of ['road', 'parking', 'grass', 'lawn', 'setts']) assert.ok(!GROUND_CLASSES[c].walk, c);
});

test('wear map: half along a straight walk, more in the corner of two, nothing on open lawn', () => {
  const ids = new Uint8Array(RES * RES * 4), walk = new Uint8Array(256), W = 402;
  walk[1] = 1;
  const paint = (x0, x1, y0, y1) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) ids[(y * RES + x) * 4] = 1; };
  paint(400, W, 400, 800); paint(400, 800, 400, W); // two walks that meet
  const m = pavedMap(new Uint8Array(CANOPY_RES * CANOPY_RES * 2), ids, walk);
  const at = (x, y) => m[(Math.floor(y / 4) * CANOPY_RES + Math.floor(x / 4)) * 2 + 1] / 255;
  assert.ok(Math.abs(at(400, 600) - 0.5) < 0.01);
  assert.ok(Math.abs(at(400, 400) - 0.75) < 0.01);
  assert.equal(at(500, 500), 0);
  assert.equal(m[0], 0);
});

const { faces, meshes } = buildHedges(land.lines.filter((l) => l.type === 'hedge'), () => 0);
test('hedges: clipped boxes of the data\'s size, with leaf coordinates in metres', () => {
  land.lines.filter((l) => l.type === 'hedge').forEach((l, i) => {
    const g = meshes[i].geometry, bb = g.boundingBox ?? (g.computeBoundingBox(), g.boundingBox);
    const top = bb.max.y + meshes[i].position.y;
    assert.ok(Math.abs(top - Math.max(l.height, 0.3)) < 0.1, `${l.id} ${top} ${l.height}`);
    for (const a of ['position', 'normal', 'aHedge']) for (const v of g.getAttribute(a).array) assert.ok(Number.isFinite(v));
  });
});

test('sprigs: enough beside a hedge, bounded everywhere, fixed in place, on the faces the camera sees', () => {
  const M = new Float32Array(MAX_SPRIGS * 16), C = new Float32Array(MAX_SPRIGS * 3), R = new Float32Array(MAX_SPRIGS);
  let worst = 0, ms = 0, seen = 0, all = 0;
  for (const f of faces) for (let i = 0; i < f.sections; i += 9) for (const off of [1.2, 4]) {
    const o = (i * f.k + 5) * 3, x = f.pos[o] + f.origin.x + off, z = f.pos[o + 2] + f.origin.z + off;
    const t0 = performance.now();
    const n = packSprigs(faces, x, 1.7, z, HEDGE_SPRIGS.high, M, C, R);
    ms += performance.now() - t0; seen++;
    all += n;
    worst = Math.max(worst, n);
  }
  console.log(`# sprigs: mean ${Math.round(all / seen)}, most ${worst} of ${MAX_SPRIGS} (${worst * SPRIG_TRIS} triangles), ${(ms / seen).toFixed(2)} ms a packing`);
  assert.ok(worst < MAX_SPRIGS, 'the cap never bites');
  // Hunt Library's lawn hedge
  const f = faces[land.lines.filter((l) => l.type === 'hedge').findIndex((l) => l.id === 'the_mall:hunt_lawn_hedge_w')];
  const cx = f.x + 2.5, cz = f.z + 1, n = packSprigs([f], cx, 1.7, cz, 1, M, C, R);
  assert.ok(n > 80, `${n}`);
  const key = (a, i) => `${a[i * 16 + 12].toFixed(4)},${a[i * 16 + 13].toFixed(4)},${a[i * 16 + 14].toFixed(4)}`;
  const first = new Set(Array.from({ length: n }, (_, i) => key(M, i)));
  for (let i = 0; i < n; i++) {
    const m = new THREE.Matrix4().fromArray(M, i * 16), x = new THREE.Vector3(), y = new THREE.Vector3(), z = new THREE.Vector3();
    m.extractBasis(x, y, z);
    assert.ok(Math.abs(x.dot(y)) < 1e-4 && Math.abs(x.dot(z)) < 1e-4 && Math.abs(y.dot(z)) < 1e-4 && m.determinant() > 0);
    assert.ok(M[i * 16 + 13] < 1.15);
  }
  const n2 = packSprigs([f], cx + 0.7, 1.7, cz, 1, M, C, R);
  let same = 0;
  for (let i = 0; i < n2; i++) same += first.has(key(M, i));
  assert.ok(same > n2 * 0.7, `${same} of ${n2} stayed`);
  assert.equal(packSprigs(faces, 0, 1.7, -900, 1, M, C, R), 0);
  assert.ok(sprigScale(0.5, 1) > 0.85 && sprigScale(0.5, 11.9) < 0.01);
});

test('sprig layer: off at low and away from hedges', () => {
  const L = new HedgeLeaves(faces, () => 0, 'high'), f = faces[0];
  const by = new THREE.Vector3(f.origin.x + f.pos[15], 1.7, f.origin.z + f.pos[17] + 1.6);
  L.update(by);
  assert.ok(L.mesh.visible && L.mesh.count > 0);
  L.update(new THREE.Vector3(0, 1.7, -900));
  assert.ok(!L.mesh.visible);
  L.setQuality('low');
  L.update(by);
  assert.ok(!L.mesh.visible);
});

// ---------------------------------------------------------------------------- shaders
const include = (s) => s.replace(/^[ \t]*#include +<([\w\d./]+)>/gm, (_, k) => include(THREE.ShaderChunk[k]));
/** a small preprocessor: #if / #ifdef over known defines, macros kept as names */
function live(src, defs) {
  const D = { ...defs }, out = [], stack = [];
  const on = () => stack.every((s) => s.on);
  const ev = (e) => {
    const js = e.replace(/\/\/.*/, '').replace(/defined\s*\(\s*(\w+)\s*\)|defined\s+(\w+)/g, (_, a, b) => ((a ?? b) in D ? '1' : '0'))
      .replace(/\b[A-Za-z_]\w*\b/g, (k) => (k in D && /^-?[\d.]+$/.test(D[k]) ? D[k] : '0'));
    return !!Function(`return (${js})`)();
  };
  for (const l of src.replace(/\/\*[\s\S]*?\*\//g, '').split('\n')) {
    const m = l.match(/^\s*#\s*(\w+)\s*(.*)$/);
    if (!m) { if (on()) out.push(l.replace(/\/\/.*/, '')); continue; }
    const [, d, rest] = m;
    if (d === 'ifdef' || d === 'ifndef') { const v = (rest.trim().split(/\s/)[0] in D) === (d === 'ifdef'); stack.push({ on: v, done: v }); }
    else if (d === 'if') { const v = on() && ev(rest); stack.push({ on: v, done: v }); }
    else if (d === 'elif') { const s = stack.pop(), v = !s.done && ev(rest); stack.push({ on: v, done: s.done || v }); }
    else if (d === 'else') { const s = stack.pop(); stack.push({ on: !s.done, done: true }); }
    else if (d === 'endif') { assert.ok(stack.length, 'stray #endif'); stack.pop(); }
    else if (d === 'define' && on()) { const [, k, v] = rest.match(/^(\w+(?:\([^)]*\))?)\s*(.*)$/); D[k.replace(/\(.*/, '')] = v.trim(); out.push(`@${k} ${v.replace(/\/\/.*/, '')}`); }
    else if (d === 'undef' && on()) delete D[rest.trim()];
  }
  assert.equal(stack.length, 0, 'unclosed #if');
  return out.join('\n');
}
const TYPES = 'float|int|bool|vec2|vec3|vec4|ivec2|ivec3|ivec4|bvec4|mat2|mat3|mat4|sampler2D|sampler3D|sampler2DShadow|samplerCube|void';
/** names of ours (gw*, uG*, g[A-Z]*, uLs*, ls*, cm*, v[A-Z]*) used but declared nowhere */
function undeclared(src) {
  const declared = new Set();
  for (const m of src.matchAll(new RegExp(`\\b(?:${TYPES})\\s+(\\w+(?:\\s*\\[[^\\]]*\\])?(?:\\s*=[^;{}]*|\\s*,\\s*\\w+(?:\\s*\\[[^\\]]*\\])?)*)`, 'g')))
    for (const n of m[1].matchAll(/\b([A-Za-z_]\w*)\b/g)) declared.add(n[1]);
  for (const m of src.matchAll(/@(\w+)/g)) declared.add(m[1]);
  const used = new Set([...src.matchAll(/(?<![.\w])((?:gw|uG|uLs|uH|uS|ls|cm|vC|vL|vH|aG|aH|gA|gB|gC|gF|gE|gS|gT|gN|gL|gP|gD|gH|gR|G_)\w*)\b/g)].map((m) => m[1]));
  return [...used].filter((n) => !declared.has(n) && !/^(gl_|gradient)/.test(n));
}
function assemble(mat, detail, extra = {}) {
  const lib = THREE.ShaderLib.standard;
  const s = { uniforms: {}, vertexShader: lib.vertexShader, fragmentShader: lib.fragmentShader };
  mat.onBeforeCompile(s, {});
  const D = { ...mat.defines, CM_DETAIL: String(detail), USE_COLOR: '', STANDARD: '', NUM_DIR_LIGHTS: '1', NUM_SUN_LIGHT_SHADOWS: '0', NUM_SUN_LIGHTS: '0', NUM_POINT_LIGHTS: '0', NUM_SPOT_LIGHTS: '0', NUM_HEMI_LIGHTS: '0', NUM_RECT_AREA_LIGHTS: '0', ...extra };
  for (const k of Object.keys(D)) D[k] = String(D[k]);
  const PRE = 'uniform mat4 modelMatrix, viewMatrix, projectionMatrix; uniform vec3 cameraPosition; attribute vec3 position, normal, color; attribute mat4 instanceMatrix; attribute vec3 instanceColor;\n';
  return { v: PRE + live(include(s.vertexShader), D), f: PRE + live(include(s.fragmentShader), D), uniforms: s.uniforms };
}
const cases = {
  tufts: () => [new GrassRing(flat, 'high').group.children[0].material, {}],
  ground: () => [groundMaterial({ map: { uniforms: () => ({}) } }), {}],
  hedge: () => [foliageMaterial({ leafScale: 7, clump: 0.9, hedge: true }), {}],
  sprig: () => [new HedgeLeaves(faces, () => 0).mesh.material, { USE_INSTANCING: '', USE_INSTANCING_COLOR: '', DOUBLE_SIDED: '' }],
};
for (const [name, make] of Object.entries(cases)) for (const detail of [0, 1, 2, 3]) {
  test(`shader ${name}, tier ${detail}`, () => {
    const [mat, extra] = make();
    const { v, f } = assemble(mat, detail, extra);
    for (const [stage, src] of [['vertex', v], ['fragment', f]]) {
      const code = src.replace(/^@.*$/gm, '');
      for (const [a, b] of ['{}', '()', '[]']) assert.equal(code.split(a).length, code.split(b).length, `${stage}: ${a}${b}`);
      assert.deepEqual(undeclared(src), [], stage);
      assert.ok(!/undefined|NaN|\[object/.test(src), `${stage}: a template hole`);
    }
    assert.ok(!/\bdiscard\b/.test(f.replace(/^.*alphaTest.*$/gm, '')), 'no discard');
    assert.ok(!/flat\s+(varying|out)/.test(v), 'no flat varyings');
    // everything the vertex stage hands over exists on the other side
    const vary = (s) => new Set([...s.matchAll(/varying (?:highp )?\w+ (\w+)/g)].map((m) => m[1]));
    for (const n of vary(f)) assert.ok(vary(v).has(n), `varying ${n}`);
    if (name === 'sprig') assert.equal(mat.customProgramCacheKey(), foliageMaterial({ far: {} }).customProgramCacheKey(), 'shares the plants\' program');
    if (name !== 'sprig') assert.ok(detail ? /uGTurf|uHedgeLeaf|gwNoise/.test(v + f) : !/uGTurf|uHedgeLeaf/.test(f), 'low never reads the close-up tiles');
  });
}
