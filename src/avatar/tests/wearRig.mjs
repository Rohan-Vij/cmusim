// Shared by wear.test.mjs and scripts: the detailed character (src/avatar/wear.ts) on the student's rig without a browser. Dresses a
// costume, plays a clip with the avatar's procedural layers, skins it on the CPU, and measures what comes through what.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { MeshBVH } from 'three-mesh-bvh';
import { createServer } from 'vite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const read = (f) => { const b = fs.readFileSync(path.resolve(root, 'public/models/characters', f)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); };

export async function openRig() {
  const vite = await createServer({ root, logLevel: 'error', configFile: false, cacheDir: path.join(os.tmpdir(), 'cmusim-wear-test-vite'), server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] } });
  const load = (p) => vite.ssrLoadModule(p);
  const costume = await load('/src/avatar/costume.ts'), look = await load('/src/avatar/wearLook.ts'), wear = await load('/src/avatar/wear.ts');
  const avatar = await load('/src/avatar/avatar.ts');
  const { ClipPlayer } = await load('/src/avatar/clips.ts'), { MotionLayer } = await load('/src/avatar/procedural.ts');
  await MeshoptDecoder.ready;
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(read('student.glb'), '');
  const classic = avatar.prepareClassic(gltf.scene);
  const lib = new wear.WearLibrary(await wear.decodeWardrobe(read(process.env.WARDROBE ?? 'wardrobe.bin')), classic);
  const scene = gltf.scene, player = new ClipPlayer(scene, gltf.animations, new Set(['jump', 'idle_shift', 'idle_look']));
  for (const b of classic.skeleton.bones) { b.userData.q = b.quaternion.clone(); b.userData.p = b.position.clone(); }
  const motion = new MotionLayer(scene);
  const bones = classic.skeleton.bones;

  /** a costume's surfaces: name → { pos: rest (bind space) , tris, … } in one geometry with a part number per vertex */
  function dress(c) {
    const parts = look.wearParts(c), names = [...parts.body, ...parts.head];
    const { geometry, ranges } = wear.wearGeometry(lib, c);
    const of = new Uint8Array(geometry.getAttribute('position').count);
    let o = 0;
    names.forEach((n, k) => { const m = lib.piece(n).n; of.fill(k, o, o + m); o += m; });
    return { names, geometry, ranges, of, ...look.bearing(c) };
  }

  /** pose: clip at phase (null: rest); crouch: a landing's depth (m) */
  function pose(d, clip, phase, { crouch = 0, squat = 0, upright = false, twist = 0, lookYaw = 0, lookPitch = 0 } = {}) {
    for (const b of bones) { b.quaternion.copy(b.userData.q); b.position.copy(b.userData.p); }
    if (clip) {
      for (const c of player.list) c.weight = c.name === clip ? 1 : 0;
      const c = player.get(clip);
      c.timeScale = 1; c.time = 0; c.advance(c.duration * Math.min(phase, 0.999));
      player.update(0);
      motion.spread = d.spread; motion.left = d.left + (clip === 'run' ? d.run : 0); motion.stoop = d.stoop; motion.crouch = crouch; motion.squat = squat; motion.upright = upright; motion.twist = twist;
      motion.lookYaw = lookYaw; motion.lookPitch = lookPitch;
      motion.apply();
    }
    scene.updateMatrixWorld(true);
    const m = bones.map((b, i) => new THREE.Matrix4().multiplyMatrices(b.matrixWorld, classic.skeleton.boneInverses[i]));
    const g = d.geometry, P = g.getAttribute('position'), I = g.getAttribute('skinIndex'), W = g.getAttribute('skinWeight');
    const out = new Float32Array(P.count * 3), v = new THREE.Vector3(), t = new THREE.Vector3();
    for (let i = 0; i < P.count; i++) {
      v.set(0, 0, 0);
      for (let j = 0; j < 4; j++) { const w = W.getComponent(i, j); if (w) v.addScaledVector(t.fromBufferAttribute(P, i).applyMatrix4(m[I.getComponent(i, j)]), w); }
      v.toArray(out, i * 3);
    }
    return out;
  }

  /** the triangles of the parts `want` as a BVH, and their list */
  function surface(d, posed, want) {
    const [a, n] = d.ranges.near, idx = d.geometry.index.array, list = [];
    for (let i = a; i < a + n; i += 3) if (want(d.names[d.of[idx[i]]])) list.push(idx[i], idx[i + 1], idx[i + 2]);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(posed.slice(), 3));
    g.setIndex(list);
    return { list, bvh: list.length ? new MeshBVH(g) : null };
  }

  const ray = new THREE.Ray(), A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), N = new THREE.Vector3(), M = new THREE.Vector3();
  /**
   * What of `under` comes out of `over`: triangles that the cover lay over at rest (its outside within `reach` along their normal)
   * and that now have it behind them (its outside within `reach` against their normal, nothing in front). m² and the deepest, m.
   */
  function covered(d, restPose, under, over, reach = 0.06) {
    const u = surface(d, restPose, under), o = surface(d, restPose, over), keep = [];
    if (!o.bvh) return { tris: keep };
    for (let i = 0; i < u.list.length; i += 3) {
      A.fromArray(restPose, u.list[i] * 3); B.fromArray(restPose, u.list[i + 1] * 3); C.fromArray(restPose, u.list[i + 2] * 3);
      N.subVectors(B, A).cross(M.subVectors(C, A)).normalize();
      ray.origin.copy(A).add(B).add(C).divideScalar(3).addScaledVector(N, -0.002);
      ray.direction.copy(N);
      const h = o.bvh.raycastFirst(ray, THREE.BackSide, 0, reach);
      if (h) keep.push(u.list[i], u.list[i + 1], u.list[i + 2]);
    }
    return { tris: keep };
  }
  function poke(d, posed, cov, over, reach = 0.05, slack = 0.003) {
    const o = surface(d, posed, over);
    let area = 0, deep = 0;
    const at = new THREE.Vector3();
    if (!o.bvh) return { area, deep, at };
    for (let i = 0; i < cov.tris.length; i += 3) {
      A.fromArray(posed, cov.tris[i] * 3); B.fromArray(posed, cov.tris[i + 1] * 3); C.fromArray(posed, cov.tris[i + 2] * 3);
      N.subVectors(B, A).cross(M.subVectors(C, A));
      const ar = N.length() / 2;
      if (ar < 1e-9) continue;
      N.divideScalar(ar * 2);
      const c = A.add(B).add(C).divideScalar(3);
      ray.origin.copy(c); ray.direction.copy(N);
      if (o.bvh.raycastFirst(ray, THREE.DoubleSide, 0, reach * 3)) continue; // still under something of it
      ray.direction.negate();
      const h = o.bvh.raycastFirst(ray, THREE.FrontSide, 0, reach);
      if (h && h.distance > slack) { area += ar; if (h.distance > deep) { deep = h.distance; at.copy(c); } }
    }
    return { area, deep, at };
  }
  /** how deep (m) the arms go into the rest of the body and what it wears, and the area of them that does */
  function arms(d, posed) {
    const I = d.geometry.getAttribute('skinIndex'), W = d.geometry.getAttribute('skinWeight'), names = bones.map((b) => b.name);
    const armW = (i) => { let w = 0; for (let j = 0; j < 4; j++) if (/arm|hand/.test(names[I.getComponent(i, j)])) w += W.getComponent(i, j); return w; };
    const fore = (i) => { let w = 0; for (let j = 0; j < 4; j++) if (/forearm|hand/.test(names[I.getComponent(i, j)])) w += W.getComponent(i, j); return w > 0.9; };
    const [a, n] = d.ranges.near, idx = d.geometry.index.array, trunk = [], arm = new Set();
    for (let i = a; i < a + n; i += 3) {
      const t = [idx[i], idx[i + 1], idx[i + 2]];
      if (t.every((v) => armW(v) < 0.05) && !/^(head|hair|classic_head|glasses)/.test(d.names[d.of[t[0]]])) trunk.push(...t);
      for (const v of t) if (fore(v)) arm.add(v);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(posed.slice(), 3));
    g.setIndex(trunk);
    const bvh = new MeshBVH(g), hit = {};
    const ix = bvh.geometry.index.array;
    let deep = 0, count = 0, into = '';
    for (const v of arm) {
      A.fromArray(posed, v * 3);
      bvh.closestPointToPoint(A, hit, 0, 0.07);
      if (hit.faceIndex == null || !(hit.distance < 0.07)) continue;
      const f = hit.faceIndex * 3;
      B.fromArray(posed, ix[f] * 3); C.fromArray(posed, ix[f + 1] * 3).sub(B); M.fromArray(posed, ix[f + 2] * 3).sub(B);
      N.crossVectors(C, M).normalize();
      if (M.subVectors(A, hit.point).dot(N) < -0.004) { count++; if (hit.distance > deep) { deep = hit.distance; into = d.names[d.of[ix[f]]]; } }
      hit.faceIndex = null; hit.distance = Infinity;
    }
    return { deep, share: count / arm.size, into };
  }
  return { load, arms, costume, look, wear, lib, classic, clips: player, dress, pose, surface, covered, poke, close: () => vite.close(), THREE };
}
