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

const gateProps = (gate) => gate.renderer.testProps;
function setup() {
  const drawn = [], props = new Map(), scene = new THREE.Scene();
  const program = { ready: false, isReady() { return this.ready; }, getUniforms() {}, program: {}, name: 'p' };
  const renderer = {
    info: { programs: [] }, properties: { get: (m) => props.get(m) ?? {} }, getRenderTarget: () => null,
    testProps: props, getContext: () => ({ getProgramParameter: () => true }),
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

test('a late material draws its plain stand-in, once for double-sided glass, and hands over without a fade', () => {
  const { gate, drawn, scene, program } = setup();
  const glass = new THREE.MeshStandardMaterial({ transparent: true, opacity: 0.35, side: THREE.DoubleSide, color: '#204060' });
  assert.equal(gate.plain(glass), null); // not one of finalizeMaterial()'s: its look may be made in its shader
  glass.userData.cmPlain = true;
  gateProps(gate).set(glass, { programs: new Map([['k', program]]) });
  const by = gate.plain(glass);
  assert.equal(by.opacity, 0.35);
  assert.equal(by.transparent, true);
  const draw = () => gate.renderer.renderBufferDirect(null, scene, null, glass, new THREE.Object3D(), null);
  glass.side = THREE.BackSide; draw(); glass.side = THREE.FrontSide; draw(); glass.side = THREE.DoubleSide;
  assert.deepEqual(drawn.map((d) => d[1]), [by]);
  assert.equal(gate.skipped, 0);
  program.ready = true;
  gate.poll(1, 1 / 60);
  draw();
  assert.deepEqual(drawn.map((d) => d[1]), [by, glass]);
  assert.equal(gate.active, false);
});

test('a program deleted while it compiles does not keep the gate waiting', async () => {
  const { gate, program } = setup();
  gate.poll(1);
  assert.equal(gate.active, true);
  // as three's WebGLProgram.destroy() leaves it; a deleted program's completion status reads null for good
  program.program = undefined;
  program.isReady = () => null;
  gate.poll(1);
  assert.equal(gate.pending, 0);
  assert.equal(gate.active, false);
  await gate.ready();
});

test('nor does one deleted between its link and the read of its uniforms', () => {
  const { gate, program } = setup();
  program.ready = true;
  gate.poll(0);
  assert.equal(gate.pending, 1);
  program.program = undefined;
  program.getUniforms = () => { throw new Error('deleted'); };
  gate.poll(1);
  assert.equal(gate.active, false);
});
