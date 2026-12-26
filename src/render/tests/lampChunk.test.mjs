// node --test src/render/tests/lampChunk.test.mjs
// The shader side of the lamps: three's light loop is really gated, and the lens colours stay apart from each other's meaning.
import assert from 'node:assert/strict';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import fs from 'node:fs';
import os from 'node:os';
import { rolldown } from 'rolldown';
import * as THREE from 'three';

const here = path.dirname(fileURLToPath(import.meta.url));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cm-lamp-'));
test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
async function load(name) {
  const b = await rolldown({ input: path.join(here, `../${name}.ts`), logLevel: 'silent' });
  const file = path.join(dir, `${name}.mjs`);
  await b.write({ file, format: 'esm' });
  await b.close();
  return import(pathToFileURL(file).href);
}
const { gatedLampLights } = await load('shaderchunks');
const { CM_LAMPS, CM_LAMPS_PARS, LENS, lensVertex } = await load('lampChunk');

test("three's point light loop only adds glints, and only on smooth surfaces at night", () => {
  const src = THREE.ShaderChunk.lights_fragment_begin, out = gatedLampLights(src);
  assert.notEqual(out, src, 'the anchors are gone: three changed its chunk');
  const gate = out.indexOf('material.roughness < 0.55'), loop = out.indexOf('getPointLightInfo'), back = out.indexOf('reflectedLight.directDiffuse = cmDiffuse');
  assert.ok(gate > 0 && gate < loop && loop < back);
  assert.ok(back < out.lastIndexOf('directionalLights['), 'the sun keeps its diffuse light');
});

test('the chunks are whole: braces, preprocessor blocks and no unfinished substitution', () => {
  const lens = lensVertex(Object.fromEntries(Object.entries(LENS).map(([k, v]) => [k, new THREE.Color(v).toArray()])));
  for (const s of [CM_LAMPS, CM_LAMPS_PARS, lens]) {
    const count = (re) => (s.match(re) ?? []).length;
    assert.equal(count(/{/g), count(/}/g));
    assert.equal(count(/^\s*#if/gm), count(/^\s*#endif/gm));
    assert.ok(!/undefined|NaN|\$\{/.test(s));
  }
});

test('each lens colour is told from the other emissive colours', () => {
  const c = (h) => new THREE.Color(h), d = (a, b) => Math.hypot(a.r - b.r, a.g - b.g, a.b - b.b);
  for (const l of Object.values(LENS)) for (const other of ['#3a7bff', '#ff8a2a', '#9ad1ff', '#f3efe2', '#ffb02e', '#ffdf8a', '#d9dde0']) assert.ok(d(c(l), c(other)) > 0.05, `${l} and ${other}`);
  for (const l of ['warm', 'led', 'sodium']) assert.ok(d(c(LENS[l]), c(LENS.sports)) > 0.05);
});
