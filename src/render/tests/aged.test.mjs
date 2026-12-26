// Aged surfaces: the wear terms of walls (shaderchunks.ts), paving (groundcover.ts) and streets (landscape/wear.ts).
// Mostly: they keep the average colour, so nothing changes tone with distance, and new buildings stay clean.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { rolldown } from 'rolldown';
import { glsl, pick } from './glslRun.mjs';

const SRC = fileURLToPath(new URL('../..', import.meta.url)), ENTRY = path.join(SRC, '__aged.ts');
const bundle = await rolldown({
  input: ENTRY, logLevel: 'silent', transform: { define: { 'import.meta.env': '{}' } },
  plugins: [{ name: 'entry', resolveId: (id) => (id === ENTRY ? id : null), load: (id) => (id === ENTRY ? `
    export * from './render/shaderchunks'; export { noiseTexture } from './render/materials'; export { groundMaterial, GroundMap, GROUND_CLASSES } from './groundcover';
    export { GLSL_NOISE } from './landscape/util'; export * from './landscape/wear'; export { rasterGround } from './groundRaster'; export { rasterContact } from './landscape/contactRaster';
    export { masonryCode } from './heroes/materialLibrary'; export * from './heroes/surfaceAge'; export { ledgeStreaks } from './heroes/ledges'; export { stripGeometry, STRIP_INTS } from './render/streaks';
    export * as THREE from 'three';` : null) }],
});
const { output } = await bundle.generate({ format: 'esm', codeSplitting: false });
const A = await import(`data:text/javascript;base64,${Buffer.from(output[0].code).toString('base64')}`);
const { THREE } = A;
const data = (f) => JSON.parse(fs.readFileSync(path.join(SRC, '../public/data', f), 'utf8'));
const lum = (c) => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722;

// ---------------------------------------------------------------- walls
const NC = A.CM_NOISE_CELLS, noise = A.noiseTexture().image.data;
/** channel r of the shared noise at x, for a pixel of w cells: the mip chain's box filter, near enough */
function cmWN(x, w) {
  const S = 256, k = Math.min(S, Math.max(1, w * (S / NC))), n = Math.min(8, Math.ceil(k)), wrap = (v) => ((v % S) + S) % S;
  let s = 0;
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) s += noise[(wrap(Math.floor((x[1] / NC) * S + ((j + 0.5) / n - 0.5) * k)) * S + wrap(Math.floor((x[0] / NC) * S + ((i + 0.5) / n - 0.5) * k))) * 4];
  return s / (n * n * 255);
}
const wallFn = (tier) => glsl(pick(A.CM_FRAG_PARS, 'cmWallWeather'), { defines: { CM_DETAIL: tier }, natives: { cmWN } }).cmWallWeather;
const BUFF = [0.6, 0.48, 0.3];
/** mean luminance of a 60 m long, 15 m high wall with pixels of `px` m */
function wallMean(fn, px, age, poured = 0) {
  let s = 0, n = 0;
  for (let y = 0.1; y < 15; y += 0.37) for (let x = 0; x < 60; x += 0.53) { s += lum(fn(BUFF, y, 15 - y, [x + 100, y], [px, px], 1, age, poured)); n++; }
  return s / n;
}

test('a wall keeps its average tone from arm\'s length to far away, at every age', () => {
  for (const tier of [0, 1, 2, 3]) for (const age of [0, 0.5, 1]) for (const poured of [0, 1]) {
    const f = wallFn(tier), near = wallMean(f, 0.004, age, poured), far = wallMean(f, 0.6, age, poured);
    assert.ok(Math.abs(far / near - 1) < 0.02, `tier ${tier} age ${age} poured ${poured}: ${near} near, ${far} far`);
  }
});

test('new buildings stay clean, old ones are darker but not black', () => {
  const f = wallFn(3), of = (age) => wallMean(f, 0.01, age) / lum(BUFF);
  assert.ok(of(0) > 0.975, `new ${of(0)}`);
  assert.ok(of(0.5) < of(0) && of(1) < of(0.5));
  assert.ok(of(1) > 0.8, `old ${of(1)}`);
  // the splash band: strong on an ordinary wall, gone on a new one
  const foot = (age) => lum(f(BUFF, 0.05, 14, [30, 0], [0.01, 0.01], 1, age, 0)) / lum(f(BUFF, 3, 11, [30, 0], [0.01, 0.01], 1, age, 0));
  assert.ok(foot(0) > 0.97 && foot(0.5) < 0.9);
});

test('age and masonry code survive the trip through one half float', () => {
  for (const code of [1, 2, 3]) for (let age = 0; age <= 1; age += 0.05) {
    const z = THREE.DataUtils.fromHalfFloat(THREE.DataUtils.toHalfFloat(A.packMasonry(code, age))), back = Math.floor(z + 0.5);
    assert.equal(back, code);
    assert.ok(Math.abs((z - back) * 1.25 + 0.5 - age) < 0.005);
  }
  assert.equal(A.packMasonry(0, 1), 0);
  assert.deepEqual(['MAT_BuffBrick', 'MAT_Sandstone', 'MAT_CastStone', 'MAT_Concrete', 'MAT_Precast', 'MAT_Glass', 'MAT_FrameTerracotta'].map(A.masonryCode), [1, 2, 2, 3, 3, 0, 2]);
});

test('the age table names heroes, and the new campus buildings are at 0', () => {
  const ids = new Map(data('buildings.json').buildings.filter((b) => b.hero).map((b) => [b.hero.slug, b.id]));
  for (const s of ['tepper', 'tcs_hall', 'scott_hall']) { assert.equal(A.surfaceAge(ids.get(s)), 0, s); assert.equal(A.streakStrength(A.surfaceAge(ids.get(s))), 0); }
  for (const s of ['hamerschlag_hall', 'baker_hall', 'porter_hall', 'carnegie_natural_history', 'carnegie_music_hall']) assert.ok(A.surfaceAge(ids.get(s)) > 0.8, s);
  for (const id of fs.readFileSync(path.join(SRC, 'heroes/surfaceAge.ts'), 'utf8').matchAll(/'((?:way|relation|node)\/\d+)'/g)) assert.ok([...ids.values()].includes(id[1]), id[1]);
});

// ---------------------------------------------------------------- water marks under ledges
const block = (w, h, d, x, y, z, name) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ name })); m.position.set(x, y, z); m.updateMatrixWorld(true); return m; };
const items = (...meshes) => meshes.map((mesh) => ({ mesh, material: mesh.material, start: 0, count: mesh.geometry.index.count, matrix: mesh.matrixWorld }));

test('a sill on a brick wall gets one strip on the wall under it; other things get none', () => {
  const wall = block(10, 6, 0.4, 0, 3, 0, 'MAT_Brick'), sill = block(1.6, 0.12, 0.3, 1, 3, 0.2, 'MAT_CastStone');
  const s = A.ledgeStreaks(items(wall, sill));
  assert.equal(s.length, A.STRIP_INTS);
  const g = A.stripGeometry(s, 0.3), b = g.boundingBox;
  assert.ok(Math.abs(b.max.y - 2.94) < 0.002 && b.min.y < 1.9);
  assert.ok(Math.abs(b.min.x - 0.2) < 0.01 && Math.abs(b.max.x - 1.8) < 0.01);
  assert.ok(b.min.z > 0.2 && b.max.z < 0.21, `just off the wall's face: ${b.min.z}`);
  // a coping wider than its wall: the strips end at the wall's corners
  const cap = A.stripGeometry(A.ledgeStreaks(items(block(3.3, 2, 0.4, 0, 1, 0, 'MAT_Concrete'), block(3.7, 0.2, 0.8, 0, 2.1, 0, 'MAT_Concrete'))), 0.3).boundingBox;
  assert.ok(cap.max.x <= 1.651 && cap.min.x >= -1.651 && cap.max.x > 1);
  // a window right under it, a glass wall, a deep canopy
  const glass = block(1.6, 2.94, 0.1, 1, 1.47, 0.2, 'MAT_Frame_Metal');
  assert.equal(A.ledgeStreaks(items(wall, sill, glass)), null);
  assert.equal(A.ledgeStreaks(items(block(10, 6, 0.4, 0, 3, 0, 'MAT_MetalPanel'), sill)), null);
  assert.equal(A.ledgeStreaks(items(wall, block(4, 0.2, 3, 0, 3, 1.5, 'MAT_Concrete'))), null);
});

// ---------------------------------------------------------------- paving
const ground = { vertexShader: '', fragmentShader: '#include <common>\n#include <map_fragment>', uniforms: {} };
A.groundMaterial({ map: { uniforms: () => ({}) } }).onBeforeCompile(ground, {});
const slabFn = (tier) => glsl(['lsHash12', 'lsHash22', 'lsNoise'].map((n) => pick(A.GLSL_NOISE, n)).join('\n') + pick(ground.fragmentShader, 'gUsedSlab'), { defines: { CM_DETAIL: tier } });

test('the wear of concrete slabs keeps their average colour at every distance', () => {
  const f = slabFn(3), base = [0.55, 0.52, 0.47];
  for (const unit of [[1.5, 1.5], [1.5, 1000]]) for (const fp of [0.002, 0.01, 0.03, 0.08, 0.2]) {
    const ss = (a, b) => 1 - f.smoothstep(a, b, fp), jfade = ss(0.015, 0.09), fine = ss(0.004, 0.025);
    let s = 0, n = 0, lo = 9;
    for (let y = 0.03; y < 45; y += 0.47) for (let x = 0.01; x < 90; x += 0.093) {
      const id = [Math.floor(x / unit[0]), Math.floor(y / unit[1])], fx = x / unit[0] - id[0], fy = y / unit[1] - id[1];
      const e = Math.min(Math.min(fx, 1 - fx) * unit[0], Math.min(fy, 1 - fy) * unit[1]);
      const c = f.gUsedSlab(base, base, [x, y], [x, y], unit, id, e, f.fract(f.lsHash12([id[0] + 0.37, id[1] + 0.37]) * 57.31), fp, jfade, fine, { v: 0 });
      assert.ok(c.every((v) => v > 0.15 && v < 0.7));
      s += lum(c); n++; lo = Math.min(lo, lum(c));
    }
    assert.ok(Math.abs(s / n / lum(base) - 1) < 0.015, `unit ${unit} footprint ${fp}: ${s / n / lum(base)}`);
  }
});

test('worn paint fades to its own average', () => {
  const m = A.CM_GROUND.match(/mix\( ([\d.]+), smoothstep\( ([\d.]+), ([\d.]+), n1 \* ([\d.]+) \+ n2 \* ([\d.]+) \), midF \)/).slice(1).map(Number);
  const f = glsl(''), at = (x, y, c) => noise[((Math.floor((y / NC) * 256) % 256) * 256 + (Math.floor((x / NC) * 256) % 256)) * 4 + c] / 255;
  let s = 0, n = 0;
  for (let y = 0; y < 700; y += 2.3) for (let x = 0; x < 700; x += 2.9) { s += f.smoothstep(m[1], m[2], at(x * 0.045, y * 0.045, 1) * m[3] + at(x * 0.7, y * 0.7, 0) * m[4]); n++; }
  assert.ok(Math.abs(s / n - m[0]) < 0.03, `mean ${s / n}, faded to ${m[0]}`);
});

// ---------------------------------------------------------------- roads
const streets = data('streets.json'), meta = data('meta.json').terrain;
const patches = A.roadPatches(streets);

test('patches lie whole on asphalt, are the same on every load and take two or three ground slots', () => {
  assert.deepEqual(A.roadPatches(streets), patches);
  const land = data('landscape.json').surfaces.map((s) => ({ ...s, cls: s.type }));
  const features = [...data('ground.json').features, ...land, ...patches], slots = [], index = new Map(), fs2 = [];
  const slot = (cls, c) => { const k = `${cls}|${c ?? ''}`; if (!index.has(k)) { index.set(k, slots.length); slots.push(cls); } return index.get(k); };
  slot('base');
  for (const f of features) fs2.push({ slot: slot(f.cls, f.colour), ang: 0, rings: f.rings });
  features.forEach((f, i) => { if (f.onto) fs2[i].onto = slots.flatMap((c, k) => (f.onto.includes(c) ? [k] : [])); });
  assert.ok(slots.length < 200, `${slots.length} slots`);
  const bounds = { x0: meta.x0, y0: meta.y0, w: (meta.nx - 1) * meta.cell, d: (meta.ny - 1) * meta.cell }, lut = new Float64Array(1024).fill(100);
  const without = A.rasterGround({ bounds, features: fs2.filter((f) => !f.onto), lut, trees: new Float64Array(0), walk: new Uint8Array(256) }).ids;
  const t0 = performance.now(), r = A.rasterGround({ bounds, features: fs2, lut, trees: new Float64Array(0), walk: new Uint8Array(256) }).ids;
  const ms = performance.now() - t0, asphalt = new Set(slots.flatMap((c, k) => (['road', 'parking', 'asphalt'].includes(c) ? [k] : [])));
  let road = 0, patched = 0;
  for (let o = 0; o < r.length; o += 4) {
    if (asphalt.has(without[o])) road++;
    if (r[o] === without[o]) continue;
    patched++;
    if (!asphalt.has(without[o])) assert.fail(`a patch covers ${slots[without[o]]}`);
  }
  const share = patched / road;
  console.log(`  ${patches.length} patches drawn up, ${(share * 100).toFixed(2)} % of the asphalt, ${slots.length} slots, raster ${ms.toFixed(0)} ms`);
  assert.ok(share > 0.004 && share < 0.04);
});

test('oil and tyre marks: faint on the road, queues stand before their crosswalk, stall drips stay in their stall', () => {
  const parked = data('parked_cars.json'), stains = A.roadStains(streets, parked), n = A.roadStains(streets).length;
  assert.deepEqual(A.roadStains(streets, parked), stains);
  assert.ok(stains.every((s) => s.a > 0 && s.a <= 0.45 && Math.abs(Math.hypot(s.ux, s.uy) - 1) < 1e-6));
  const F = parked.fields.indexOf('sx'), stalls = parked.stalls;
  for (const s of stains.slice(n)) assert.ok(stalls.some((q) => Math.hypot(q[F] - s.x, q[F + 1] - s.y) < 1.6));
  // the queue's marks run away from the crossing ahead of the bar
  let ok = 0, all = 0;
  for (const m of streets.markings.filter((x) => x.style === 'solid' && x.colour === 'white' && x.width >= 0.4)) {
    const cx = (m.path[0][0] + m.path.at(-1)[0]) / 2, cy = (m.path[0][1] + m.path.at(-1)[1]) / 2;
    const c = streets.crosswalks.map((w) => [(w.a[0] + w.b[0]) / 2 - cx, (w.a[1] + w.b[1]) / 2 - cy]).sort((p, q) => Math.hypot(...p) - Math.hypot(...q))[0];
    const q = stains.filter((s) => s.a === 0.34 && Math.hypot(s.x - cx, s.y - cy) < 4).sort((a, b) => Math.hypot(a.x - cx, a.y - cy) - Math.hypot(b.x - cx, b.y - cy))[0];
    if (!q || Math.hypot(...c) > 12) continue;
    const along = c[0] * q.ux + c[1] * q.uy;
    if (Math.abs(along) < 1) continue;
    all++; if (along > 0) ok++;
  }
  console.log(`  ${stains.length} marks; ${ok} of ${all} queues stand behind their crossing`);
  assert.ok(all > 60 && ok / all > 0.9);
  const S = 2048, k = S / 400, data2 = new Uint8Array(S * S), raster = { data: data2, w: S, h: S, x0: -200, y0: -200, sx: k, sy: k };
  A.rasterContact({ raster, heights: new Float32Array(4), grid: { nx: 2, ny: 2, cell: 1, x0: 0, y0: 0 }, buildings: [], walls: [], lines: [], objects: [], trees: [], stains });
  let sum = 0, max = 0; for (const v of data2) { sum += v; if (v > max) max = v; }
  assert.ok(max > 30 && max < 125 && sum > 0);
});
