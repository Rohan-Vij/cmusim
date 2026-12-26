import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import zlib from 'node:zlib';
import { buildTree, tracer } from '../../../scripts/bounce-trace.mjs';
import { baseAt, composeLit, emptyData, joinFile, layerAt, layerHeight, LAYERS, litAt, lookup, packBody, splitFile, SUN_NODES, sunMix, sunWeights, unpackBody, visAt } from '../bounceGrid.ts';
import { bounceLight, openVis, relight } from '../bounceLight.ts';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const header = (over = {}) => ({ key: 't', x0: -12, z0: -9, nx: 8, nz: 6, cell: 3, lx: 4, lz: 3, layers: LAYERS, base: [-10, 0.25], q: [6.375, 5, 8.5], sun: { mean: SUN_NODES.map(() => 40), basis: [SUN_NODES.map(() => 1), SUN_NODES.map((_, i) => (i % 2 ? 1 : -1))], step: 8 }, ...over });
const NOON = { sunColor: [1, 0.95, 0.88], sunIntensity: 2.7, skyColor: [0.78, 0.88, 1], ambientIntensity: 1.3, groundColor: [0.153, 0.127, 0.08], snowCover: 0, wetness: 0 };

test('the file gives back what was packed, to its quantisation', () => {
  const d = emptyData(header());
  let a = 1;
  const rnd = () => (a = (a * 48271) % 2147483647) / 2147483647;
  for (const k of ['base', 'vis', 'sky', 'red', 'blue']) for (let i = 0; i < d[k].length; i++) d[k][i] = Math.floor(rnd() * 256);
  for (let i = 0; i < d.sun.length; i++) d.sun[i] = Math.floor(rnd() * 255) - 127;
  const { h, deflated } = splitFile(joinFile(d.h, zlib.deflateRawSync(packBody(d))));
  const e = unpackBody(h, new Uint8Array(zlib.inflateRawSync(deflated)));
  assert.deepEqual(e.base, d.base);
  assert.deepEqual(e.sun, d.sun);
  for (const [k, q] of [['vis', 6.375], ['sky', 5], ['red', 8.5], ['blue', 8.5]]) for (let i = 0; i < d[k].length; i++) assert.ok(Math.abs(e[k][i] - d[k][i]) <= q / 2 + 0.51, `${k} ${d[k][i]} → ${e[k][i]}`);
});

test('"no lean" and "half the sky" survive the quantisation, so open country stays neutral', () => {
  const d = emptyData(header());
  for (let i = 0; i < d.vis.length; i += 4) d.vis.set([255, 128, 128, 128], i);
  assert.deepEqual(unpackBody(d.h, packBody(d)).vis, d.vis);
  for (const n of [[0, 1, 0], [1, 0, 0], [0, 0, -1], [0, -1, 0], [0.6, 0.8, 0], [0, -0.6, 0.8]]) assert.ok(Math.abs(visAt(d, lookup(d, 0, -9, 0, ...n), ...n) - openVis(n[1])) < 0.004);
});

test('layers and heights are each other\'s inverse', () => {
  for (let k = 0; k < LAYERS; k++) assert.ok(Math.abs(layerAt(layerHeight(k)) - k) < 1e-9);
  assert.equal(layerAt(-3), 0);
});

test('the sun is always between four nodes, and on one when it stands there', () => {
  const idx = [0, 0, 0, 0], w = [0, 0, 0, 0];
  SUN_NODES.forEach((s, i) => { sunWeights(...s, idx, w); assert.ok(idx.reduce((n, k, j) => n + (k === i ? w[j] : 0), 0) > 0.999, `node ${i}`); });
  for (let a = 0; a < 360; a += 7) for (const y of [0.02, 0.3, 0.7, 0.99]) {
    const r = Math.sqrt(1 - y * y);
    sunWeights(r * Math.sin(a), y, r * Math.cos(a), idx, w);
    assert.ok(Math.abs(w[0] + w[1] + w[2] + w[3] - 1) < 1e-9 && w.every((v) => v >= -1e-9) && idx.every((k) => k >= 0 && k < SUN_NODES.length));
  }
});

test('the blend for a sun is the mean plus the parts, the same in one piece or many', () => {
  const d = emptyData(header()), n = d.sky.length;
  for (let i = 0; i < n; i++) { d.sun[i] = i % 5; d.sun[n + i] = (i % 3) - 1; d.sky[i] = i % 200; }
  const mix = new Float32Array(3), whole = new Uint8Array(n * 4), parts = new Uint8Array(n * 4);
  sunMix(d.h, ...SUN_NODES[3], mix);
  composeLit(d, mix, whole, 0, n);
  for (let i = 0; i < n; i += 7) composeLit(d, mix, parts, i, Math.min(n, i + 7));
  assert.deepEqual(whole, parts);
  for (let i = 0; i < n; i++) assert.equal(whole[i * 4 + 1], Math.max(0, 40 + 8 * (i % 5) + 8 * ((i % 3) - 1)));
});

test('rays find the nearest triangle and know its back', () => {
  const wall = (x) => [x, 0, 0, x, 0, -10, x, 10, 0, x, 10, 0, x, 0, -10, x, 10, -10];
  const T = tracer(buildTree(new Float32Array([5, 2, 9, 7].flatMap(wall))));
  assert.equal(T(0, 3, -3, 1, 0, 0), 2);
  assert.equal(Math.floor(T.hit / 2), 1);
  const front = T.back;
  assert.equal(T(12, 3, -3, -1, 0, 0), 3);
  assert.notEqual(T.back, front);
  assert.equal(T(0, 3, 3, 1, 0, 0), Infinity);
});

test('open country keeps its light; cover takes sky and gives the colour of what is around', () => {
  const L = bounceLight(NOON), lawn = [0.15, 0.13, 0.33, 0.45, 0.22], brick = [0.12, 0.2, 0.55, 0.27, 0.18];
  const e = (ny) => [0, 1, 2].map((c) => 1.3 * 1.2 * (NOON.skyColor[c] * openVis(ny) + 0.85 * NOON.groundColor[c] * (1 - openVis(ny))));
  const sum = (v) => v[0] + v[1] + v[2];
  assert.ok(Math.abs(sum(relight(e(1), 1, 1, lawn, L)) / sum(e(1)) - 1) < 0.1);
  const deep = relight(e(1), 1, 0.03, [0.03, 0.01, 0.4, 0.35, 0.25], L);
  assert.ok(sum(deep) < 0.55 * sum(e(1)), 'a deep passage is much darker');
  const shade = relight(e(0), 0, 0.2, brick, L), grey = relight(e(0), 0, 0.2, [0.12, 0.2, 1 / 3, 1 / 3, 1 / 3], L);
  assert.ok(shade[0] / shade[2] > 1.25 * grey[0] / grey[2], 'brick warms the wall across from it');
  const snow = bounceLight({ ...NOON, snowCover: 1 });
  assert.ok(sum(relight(e(0), 0, 0.5, snow.tint(lawn), snow)) > 1.2 * sum(relight(e(0), 0, 0.5, lawn, L)), 'snow throws more light back');
  const night = bounceLight({ ...NOON, sunIntensity: 0, ambientIntensity: 0.1 });
  assert.ok(relight([0.1, 0.1, 0.12], 1, 0.5, lawn, night).every((v) => v > 0.03 && v < 0.12));
});

test('the shipped grid covers the campus, fits its budget and is dark in the deep passages', (t) => {
  const f = path.join(ROOT, 'public/data/bounce.bin');
  if (!fs.existsSync(f)) { t.skip('no public/data/bounce.bin'); return; }
  const file = new Uint8Array(fs.readFileSync(f)), { h, deflated } = splitFile(file), d = unpackBody(h, new Uint8Array(zlib.inflateRawSync(deflated)));
  assert.ok(file.length < 3e6, `${file.length} bytes`);
  const { aoi } = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/meta.json'), 'utf8'));
  assert.ok(h.x0 <= aoi.center[0] - aoi.half[0] && h.z0 <= -aoi.center[1] - aoi.half[1] && h.nx * h.cell >= aoi.half[0] * 2 && h.nz * h.cell >= aoi.half[1] * 2);
  const lit = new Uint8Array(h.lx * h.lz * h.layers * 4), mix = new Float32Array(h.sun.basis.length + 1);
  sunMix(h, ...SUN_NODES[10], mix);
  composeLit(d, mix, lit, 0, lit.length / 4);
  let shares = 0;
  for (let i = 0; i < lit.length; i += 4) if (lit[i + 2] + lit[i + 3] > 255) shares++;
  assert.equal(shares, 0, 'colour shares add up to one at most');
  const ground = (x, y) => { const at = lookup(d, x, baseAt(d, x, -y), -y, 0, 1, 0); return [visAt(d, at, 0, 1, 0), litAt(d, lit, at)[1]]; };
  for (const [name, x, y] of [['Tepper Quad lawn', 97, 5], ['the Cut', 222, -122]]) assert.ok(ground(x, y)[0] > 0.85 && ground(x, y)[1] > 0.05, `${name}: ${ground(x, y)}`);
  for (const [name, x, y, most] of [['Purnell arcade', 190, -149, 0.25], ['Gates undercroft', 76, -176, 0.05]]) assert.ok(ground(x, y)[0] < most, `${name}: ${ground(x, y)}`);
});

/** the source with its #if / #ifdef blocks resolved the way the GLSL compiler would */
function preprocess(src, defines) {
  const D = new Map(Object.entries(defines).map(([k, v]) => [k, String(v)])), out = [], stack = [];
  const on = () => stack.every((s) => s.on);
  const value = (e) => {
    const js = e.replace(/\/\/.*$/, '').replace(/defined\s*\(\s*(\w+)\s*\)|defined\s+(\w+)/g, (_, a, b) => (D.has(a ?? b) ? '1' : '0')).replace(/\b[A-Za-z_]\w*\b/g, (n) => { let v = D.get(n); for (let i = 0; i < 5 && D.has(v); i++) v = D.get(v); return /^[\d.]+$/.test(v ?? '') ? v : '0'; });
    return !!Function(`return (${js || 0})`)();
  };
  for (const line of src.split('\n')) {
    const m = line.match(/^\s*#\s*(ifdef|ifndef|if|elif|else|endif|define|undef)\b\s*(.*)$/);
    if (!m) { if (on()) out.push(line); continue; }
    const [, k, rest] = m, name = rest.split(/[\s(]/)[0];
    if (k === 'if' || k === 'ifdef' || k === 'ifndef') { const live = on() && (k === 'if' ? value(rest) : D.has(name) === (k === 'ifdef')); stack.push({ on: live, done: live, live: on() }); }
    else if (k === 'elif' || k === 'else') { const s = stack.pop(); const live = s.live && !s.done && (k === 'else' || value(rest)); stack.push({ on: live, done: s.done || live, live: s.live }); }
    else if (k === 'endif') stack.pop();
    else if (on() && k === 'define') D.set(name, rest.slice(name.length).trim());
    else if (on() && k === 'undef') D.delete(name);
  }
  return out.join('\n');
}

test('ground, procedural facades and heroes stay inside 16 texture units at every level, cinema and the lamp field included', async () => {
  Object.assign(globalThis, { self: globalThis, window: globalThis, addEventListener() {}, dispatchEvent: () => true, location: { search: '' } });
  const { runnerImport } = await import('vite');
  const { module } = await runnerImport(path.join(ROOT, 'src/render/tests/bounceShader.ts'), { root: ROOT, configFile: false, logLevel: 'error' });
  const base = { CM_GROUND_NOISE: '', STANDARD: '', USE_ENVMAP: '', ENVMAP_TYPE_PMREM: '', ENVMAP_TYPE_CUBE: '', USE_SHADOWMAP: '', USE_FOG: '', FOG_EXP2: '', NUM_SUN_LIGHTS: 1, NUM_SUN_LIGHT_SHADOWS: 1, NUM_DIR_LIGHTS: 0, NUM_HEMI_LIGHTS: 1, NUM_POINT_LIGHTS: 8, NUM_SPOT_LIGHTS: 0, NUM_RECT_AREA_LIGHTS: 0 };
  for (const detail of [0, 1, 2, 3]) for (const what of ['ground', 'facade', 'hero']) {
    const { src: raw, defines } = module.fragment(what, detail === 3), src = preprocess(raw, { ...base, ...defines, CM_DETAIL: detail });
    const units = [...src.matchAll(/uniform\s+(?:(?:low|medium|high)p\s+)?\w*sampler\w+\s+([^;]+);/g)].flatMap((m) => m[1].split(',').map((s) => s.trim()));
    assert.ok(units.length <= 16, `${what}, detail ${detail}: ${units.join(', ')}`);
    assert.equal(units.includes('uBncVis'), detail > 0 && what !== 'ground', `${what}, detail ${detail}`); // (the terrain reads them per vertex)
    assert.equal(units.includes('uBncLit'), detail > 1 && what !== 'ground', `${what}, detail ${detail}`); // (medium: the mean)
    assert.equal(/[uv]Bnc/.test(src), detail > 0);
    if (detail === 3) assert.ok(units.includes('uCineProbe'));
    console.log(`${what}, detail ${detail}: ${units.length} texture units (${units.join(', ')})`);
  }
});
