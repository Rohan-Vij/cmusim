// First person in flight: the own body never fills the view (it leans up to 63 degrees at speed).
//   node --test src/avatar/tests/firstPerson.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { ClipPlayer } from '../clips.ts';
import { aroundEye } from '../procedural.ts';

const buf = fs.readFileSync(new URL('../../../public/models/characters/student.glb', import.meta.url));
await MeshoptDecoder.ready;
const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '');

/** share of the body's vertices inside the view of a camera at the eye, looking `pitch` degrees up, the body leaning `lean` */
function inView(lean, pitch, bank = 0, fix = true) {
  const model = new THREE.Group();
  model.add(gltf.scene);
  model.rotation.set(lean, Math.PI, bank, 'YXZ'); // heading 0: the view looks along -z, the body faces it
  if (fix) aroundEye(model, lean);
  const player = new ClipPlayer(gltf.scene, gltf.animations, new Set());
  for (const c of player.clips.values()) c.weight = c.name === 'fall' ? 1 : 0;
  const cam = new THREE.PerspectiveCamera(70, 16 / 9, 0.05, 100);
  cam.position.y = 1.65;
  cam.rotation.x = THREE.MathUtils.degToRad(pitch);
  cam.updateMatrixWorld(true);
  const f = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
  let head = null, n = 0, seen = 0, worst = 0;
  gltf.scene.traverse((o) => { if (o.isBone && /^head$/i.test(o.name)) head = o; });
  assert.ok(head, 'head bone');
  const v = new THREE.Vector3();
  for (let t = 0; t < 1; t += 0.25) {
    player.get('fall').time = t * player.get('fall').duration;
    player.update(0);
    head.scale.setScalar(0.0001);
    model.updateMatrixWorld(true);
    n = seen = 0;
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      const c = o.geometry.attributes.position.count;
      for (let i = 0; i < c; i += 3) { o.getVertexPosition(i, v).applyMatrix4(o.matrixWorld); n++; if (f.containsPoint(v)) seen++; }
    });
    worst = Math.max(worst, seen / n);
  }
  model.remove(gltf.scene);
  return worst;
}

test('flying fast, looking ahead, up or down: the body stays out of the view', () => {
  const rows = [];
  for (const pitch of [30, 0, -20, -40, -60, -85]) rows.push({ pitch, before: inView(1.1, pitch, 0, false), now: inView(1.1, pitch), banked: inView(1.1, pitch, 0.3), slow: inView(0.35, pitch) });
  if (process.env.SHOW) console.table(rows);
  for (const r of rows) if (r.pitch >= -40) assert.ok(r.now < 0.02 && r.banked < 0.02, JSON.stringify(r));
  assert.ok(rows.find((r) => r.pitch === 0).before > 0.1, 'the test sees the body when it leans about the feet');
});

test('no lean: the body stands where it stood', () => {
  const m = new THREE.Group();
  m.position.y = -0.1;
  aroundEye(m, 0);
  assert.deepEqual(m.position.toArray(), [0, -0.1, 0]);
});
