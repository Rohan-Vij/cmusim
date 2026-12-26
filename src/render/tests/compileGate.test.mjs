// The compile gate (src/render/compileGate.ts): scene draws wait for their program, shadow draws never do.
import test from 'node:test';
import assert from 'node:assert/strict';
import { rolldown } from 'rolldown';
import { fileURLToPath } from 'node:url';

const dir = fileURLToPath(new URL('..', import.meta.url)), ENTRY = `${dir}__gate.ts`;
const bundle = await rolldown({
  input: ENTRY, logLevel: 'silent', transform: { define: { 'import.meta.env': '{}' } },
  plugins: [{ name: 'entry', resolveId: (id) => (id === ENTRY ? id : null), load: (id) => (id === ENTRY ? "export { CompileGate } from './compileGate'; export * as THREE from 'three';" : null) }],
});
const { output } = await bundle.generate({ format: 'esm', codeSplitting: false });
const { CompileGate, THREE } = await import(`data:text/javascript;base64,${Buffer.from(output[0].code).toString('base64')}`);

function setup() {
  const drawn = [], props = new Map(), scene = new THREE.Scene();
  const program = { ready: false, isReady() { return this.ready; }, getUniforms() {}, program: {}, name: 'p' };
  const renderer = {
    info: { programs: [] }, properties: { get: (m) => props.get(m) ?? {} }, getRenderTarget: () => null,
    getContext: () => ({ getProgramParameter: () => true }),
    renderBufferDirect: (_c, s, _g, m) => drawn.push([s === null ? 'shadow' : 'scene', m]),
  };
  const gate = new CompileGate(renderer, scene, new THREE.Camera()), material = new THREE.Material();
  props.set(material, { programs: new Map([['k', program]]) });
  renderer.info.programs.push(program);
  gate.track();
  const draw = (s) => renderer.renderBufferDirect(null, s, null, material, new THREE.Object3D(), null);
  return { gate, drawn, draw, scene, program };
}

test('a scene draw is left out until its program is ready', () => {
  const { gate, drawn, draw, scene, program } = setup();
  draw(scene);
  assert.equal(drawn.length, 0);
  assert.equal(gate.skipped, 1);
  program.ready = true;
  gate.poll(1);
  draw(scene);
  assert.equal(drawn.length, 1);
});

test('a shadow draw is never left out: the cached cascades would keep the hole', () => {
  const { gate, drawn, draw } = setup();
  draw(null);
  assert.deepEqual(drawn.map((d) => d[0]), ['shadow']);
  assert.equal(gate.skipped, 0);
});
