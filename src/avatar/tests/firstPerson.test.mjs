// First person in flight: the own body never fills the view (it leans up to 63 degrees at speed).
//   node --test src/avatar/tests/firstPerson.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { ClipPlayer } from '../clips.ts';
import { aroundEye, hangFromEye } from '../procedural.ts';
import { openRig } from './wearRig.mjs';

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

test('the detailed body: nothing worn on the head is drawn, and it stays out of the view at every height', async () => {
  const r = await openRig();
  try {
    const { costume: C, look, THREE: T } = r;
    const looks = [
      { top: 9, inner: 3, bag: 1, face: 1, hair: 7 }, { top: 10, build: 8, face: 1, beard: 1 }, { hat: 5, top: 6, bottom: 7, face: 1, bag: 2 },
      { top: 11, hat: 6, face: 1 }, { top: 12, inner: 8, face: 1, hair: 9, lanyard: 1 }, { top: 5, face: 1, hair: 4, scarf: 3, headphones: 1 },
      { top: 4, face: 1, hair: 8, glasses: 1 }, { top: 1, face: 1, hat: 1 },
    ];
    const rows = [], v = new T.Vector3(), model = new T.Object3D();
    for (const [i, l] of looks.entries()) for (const height of [0, 8, 16]) {
      const c = C.normalizeCostume({ ...C.DEFAULT_COSTUME, ...l, height }), d = r.dress(c), index = d.geometry.index.array;
      const [skull, ...worn] = look.wearParts(c).head, onHead = new Set(worn);
      for (const [a, n] of [d.ranges.nearBody, d.ranges.farBody]) {
        assert.ok(n > 0);
        for (let k = a; k < a + n; k++) assert.ok(!onHead.has(d.names[d.of[index[k]]]), `${d.names[d.of[index[k]]]} is drawn in first person`);
      }
      // of the head itself only the neck, so that the collar is not hollow
      const [from, count] = d.ranges.nearBody, neck = [...index.slice(from, from + count)].filter((k) => d.names[d.of[k]] === skull);
      assert.ok(neck.length > 30 && neck.length < 1500, `${neck.length / 3} triangles of the neck`);
      const [a, n] = d.ranges.nearBody, used = [...new Set(index.slice(a, a + n))];
      const poses = [0, 0.25, 0.5, 0.75].map((t) => r.pose(d, 'fall', t));
      const share = (lean, pitch, bank = 0) => {
        // as Avatar.update(): turned, scaled (never over 1 in first person), then about the camera's height
        model.position.set(0, 0, 0);
        model.rotation.set(lean, Math.PI, bank, 'YXZ');
        model.scale.setScalar(Math.min(1, C.scaleOf(c)));
        aroundEye(model, lean);
        model.updateMatrixWorld(true);
        const cam = new T.PerspectiveCamera(70, 16 / 9, 0.05, 100);
        cam.position.y = 1.65;
        cam.rotation.x = T.MathUtils.degToRad(pitch);
        cam.updateMatrixWorld(true);
        const f = new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
        return Math.max(...poses.map((P) => used.filter((k) => f.containsPoint(v.fromArray(P, k * 3).applyMatrix4(model.matrixWorld))).length / used.length));
      };
      for (const pitch of [30, 0, -20, -40, -60, -85]) rows.push({ look: i, height, pitch, now: share(1.1, pitch), banked: share(1.1, pitch, 0.3), slow: share(0.35, pitch) });
    }
    if (process.env.SHOW) console.table(rows);
    for (const w of rows) if (w.pitch >= -40) assert.ok(w.now < 0.02 && w.banked < 0.02, JSON.stringify(w));
  } finally { await r.close(); }
});

test('crouching and hard landings: the body stays drawn, below the eye, and out of the view ahead', async () => {
  const r = await openRig();
  try {
    const { costume: C, THREE: T } = r, v = new T.Vector3(), neckBone = r.classic.skeleton.bones.find((b) => b.name === 'neck');
    for (const l of [{ face: 1, top: 9, bag: 1 }, { face: 1, top: 10, build: 8 }, { face: 1, hat: 5, top: 6, bottom: 7 }]) for (const height of [0, 16]) {
      const c = C.normalizeCostume({ ...l, height }), d = r.dress(c), index = d.geometry.index.array, [a, n] = d.ranges.nearBody, used = [...new Set(index.slice(a, a + n))];
      // the eye: src/player/motor.ts (crouched 1.05 m; a landing dips it up to 0.25 m)
      for (const [name, eye, ex, bend] of [['crouched', 1.05, { squat: 1, upright: true }, 1], ['landing', 1.40, { crouch: 0.26 }, 1], ['dip before the bend', 1.40, {}, 0]]) for (const clip of ['idle', 'walk']) for (const t of [0, 0.3, 0.6]) {
        const P = r.pose(d, clip, t, ex), s = Math.min(1, C.scaleOf(c)), model = new T.Object3D();
        model.scale.setScalar(s);
        hangFromEye(model, v.setFromMatrixPosition(neckBone.matrixWorld).multiplyScalar(s).clone(), eye, bend);
        model.updateMatrixWorld(true);
        const cam = new T.PerspectiveCamera(70, 16 / 9, 0.1, 100);
        cam.position.y = eye; cam.rotation.set(T.MathUtils.degToRad(-10), Math.PI, 0, 'YXZ'); // (the body faces +z here)
        cam.updateMatrixWorld(true);
        const f = new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
        let seen = 0, over = 0;
        for (const k of used) { v.fromArray(P, k * 3).applyMatrix4(model.matrixWorld); if (f.containsPoint(v)) seen++; if (v.y > eye - 0.02 && Math.hypot(v.x, v.z) < 0.12) over++; }
        assert.ok(seen / used.length < 0.03 && !over, `${name} ${clip} ${t}, height ${height}, top ${l.top}: ${(100 * seen / used.length).toFixed(1)}% in the view ahead, ${over} points at the eye`);
      }
    }
  } finally { await r.close(); }
});
