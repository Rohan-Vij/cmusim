// Avatar motion on the packed student.glb: the clips every user needs, planted feet that don't skate at the speeds
// the player moves, and the procedural layers (landing crouch, slopes) keeping the feet where they belong.
//   node --test src/avatar/tests/motion.test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { ClipPlayer } from '../clips.ts';
import { MotionLayer } from '../procedural.ts';

const GLB = new URL('../../../public/models/characters/student.glb', import.meta.url);
const NETWORK = ['idle', 'walk', 'run', 'jump', 'fall', 'swing', 'drive', 'spray'];
const OWN = ['idle_shift', 'idle_look', 'turn'];

async function load() {
  const buf = fs.readFileSync(GLB);
  await MeshoptDecoder.ready;
  return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '');
}
const gltf = await load();

/** a fresh avatar rig: the scene under a model group, a clip player, the motion layer */
function rig() {
  const scene = gltf.scene.clone(true);
  const motion = new MotionLayer(scene);
  const model = new THREE.Group();
  model.add(scene);
  const player = new ClipPlayer(scene, gltf.animations, new Set(['jump', 'idle_shift', 'idle_look']));
  const bone = (n) => { let b = null; scene.traverse((o) => { if (o.name === n) b = o; }); return b; };
  return { scene, model, motion, player, bone };
}

function solo(player, name, time) {
  for (const c of player.clips.values()) c.weight = c.name === name ? 1 : 0;
  const c = player.get(name);
  c.time = 0;
  c.timeScale = 1;
  c.advance(time);
  player.update(0);
}

test('every clip: the network names and the avatar\'s own, each keying every bone', () => {
  const bones = new Set();
  gltf.scene.traverse((o) => { if (o.isBone) bones.add(o.name); });
  assert.equal(bones.size, 19);
  const names = gltf.animations.map((a) => a.name);
  for (const n of [...NETWORK, ...OWN]) assert.ok(names.includes(n), `clip ${n}`);
  for (const a of gltf.animations) {
    const keyed = new Set(a.tracks.filter((t) => t.name.endsWith('.quaternion')).map((t) => t.name.split('.')[0]));
    for (const b of bones) assert.ok(keyed.has(b), `${a.name} keys ${b}`);
  }
});

/** the planted foot's ground speed (m/s) at the authored speed: the ball joint while it's lowest */
function slip(name, speed) {
  const { model, player, bone } = rig();
  const clip = player.get(name);
  const n = 120, dt = clip.duration / n;
  let worst = 0;
  for (const s of ['L', 'R']) {
    const toe = bone(`toe_${s}`);
    const pts = [];
    for (let i = 0; i <= n; i++) {
      solo(player, name, i * dt);
      model.position.set(0, 0, speed * i * dt); // the character walks along +z
      model.updateMatrixWorld(true);
      pts.push(toe.getWorldPosition(new THREE.Vector3()));
    }
    const low = Math.min(...pts.map((p) => p.y));
    for (let i = 1; i <= n; i++) {
      if (pts[i].y > low + 0.006 || pts[i - 1].y > low + 0.006) continue;
      worst = Math.max(worst, Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z) / dt);
    }
  }
  return worst;
}

test('walk (2.6 m/s) and run (6 m/s authored): the planted foot stays put', () => {
  // the ball joint sits 3 cm over the sole, so it swings a little as the foot rolls over it (the authoring script's
  // own check on the sole's contact points reads under 0.01 m/s); a skating cycle reads metres per second
  const w = slip('walk', 2.6), r = slip('run', 6);
  assert.ok(w < 0.35, `walk slip ${w.toFixed(3)} m/s`);
  assert.ok(r < 0.45, `run slip ${r.toFixed(3)} m/s`);
  // the same clip at the old authored speeds would skate
  assert.ok(slip('walk', 1.5) > 0.8, 'walk played at 1.5 m/s skates (the clip really is authored at 2.6)');
});

test('the run clip lands the left foot at the race beat (src/race/rhythm.ts FOOTFALL_PHASE 0.23)', () => {
  const { player, bone } = rig();
  const clip = player.get('run');
  const foot = bone('toe_L');
  const ys = [];
  for (let i = 0; i < 100; i++) {
    solo(player, 'run', (i / 100) * clip.duration);
    ys.push(foot.getWorldPosition(new THREE.Vector3()).y);
  }
  const low = Math.min(...ys);
  // the ball of the foot down from 0.23 to past 0.4, in the air around 0.05 and 0.7
  // the ball of the foot comes down onto its stance plateau (within 1.5 cm of its lowest, as rhythm.ts measures it) by
  // 0.24 and stays there past 0.4; in the air just before and mid-swing
  assert.ok(ys[24] < low + 0.015 && ys[40] < low + 0.015, `left foot down at 0.24..0.40 (${ys[24].toFixed(3)}, ${ys[40].toFixed(3)}, low ${low.toFixed(3)})`);
  assert.ok(ys[20] > low + 0.03 && ys[70] > low + 0.1, `left foot in the air at 0.20 and 0.70 (${ys[20].toFixed(3)}, ${ys[70].toFixed(3)})`);
});

const state = (grounded, vy, vx = 0, vz = 0, y = 0) => ({
  p: new THREE.Vector3(0, y, 0), v: new THREE.Vector3(vx, vy, vz), grounded,
});

function feet(bone) {
  return ['L', 'R'].map((s) => bone(`foot_${s}`).getWorldPosition(new THREE.Vector3()));
}

test('landing: the crouch deepens with the fall speed and the feet stay where the clip put them', () => {
  const depth = (vy) => {
    const { model, motion, player, bone } = rig();
    const dt = 1 / 60;
    motion.sense(new THREE.Vector3(), new THREE.Vector3(), true, 0, 0, 0, true, 1, dt);
    for (let i = 0; i < 30; i++) motion.sense(new THREE.Vector3(0, 2, 0), new THREE.Vector3(0, vy, 0), false, 0, 0, 0, true, 1, dt);
    let peak = 0, drift = 0;
    for (let i = 0; i < 40; i++) {
      motion.sense(new THREE.Vector3(), new THREE.Vector3(), true, 0, 0, 0, true, 1, dt);
      solo(player, 'idle', 1);
      model.updateMatrixWorld(true);
      const before = feet(bone);
      motion.apply();
      model.updateMatrixWorld(true);
      const after = feet(bone);
      peak = Math.max(peak, motion.crouch);
      drift = Math.max(drift, before[0].distanceTo(after[0]), before[1].distanceTo(after[1]));
    }
    return { peak, drift };
  };
  const hop = depth(-4.2), drop = depth(-9);
  assert.ok(hop.peak > 0.03 && hop.peak < 0.1, `a hop dips ${hop.peak.toFixed(3)} m`);
  assert.ok(drop.peak > hop.peak * 1.8, `a 4 m drop dips deeper (${drop.peak.toFixed(3)} m)`);
  assert.ok(hop.drift < 0.01 && drop.drift < 0.01, `feet stay planted (${hop.drift.toFixed(4)}, ${drop.drift.toFixed(4)} m)`);
  // and the spring settles back to standing
  const { motion } = rig();
  motion.sense(new THREE.Vector3(), new THREE.Vector3(), true, 0, 0, 0, true, 1, 0.016);
  for (let i = 0; i < 30; i++) motion.sense(new THREE.Vector3(0, 2, 0), new THREE.Vector3(0, -6, 0), false, 0, 0, 0, true, 1, 0.016);
  for (let i = 0; i < 120; i++) motion.sense(new THREE.Vector3(), new THREE.Vector3(), true, 0, 0, 0, true, 1, 0.016);
  assert.ok(motion.crouch < 0.002, `settled (${motion.crouch.toFixed(4)})`);
});

test('slopes: walking uphill the feet follow the slope plane', () => {
  const { model, motion, player, bone } = rig();
  const dt = 1 / 60, v = 2.6, grade = 0.25;
  // facing +z (yaw 0), walking up a 25% grade for a second
  for (let i = 0; i <= 60; i++) {
    const z = v * i * dt;
    motion.sense(new THREE.Vector3(0, grade * z, z), new THREE.Vector3(0, 0, v), true, Math.PI, 0, 0, true, 1, dt);
  }
  assert.ok(Math.abs(motion.grade - grade) < 0.03, `grade ${motion.grade.toFixed(3)}`);
  // double support of the walk: one foot ahead, one behind; each ankle rises by grade * its distance ahead
  solo(player, 'walk', 0.02);
  model.updateMatrixWorld(true);
  const flat = feet(bone);
  motion.apply();
  model.updateMatrixWorld(true);
  const on = feet(bone);
  for (let i = 0; i < 2; i++) {
    const want = flat[i].y + grade * flat[i].z;
    assert.ok(Math.abs(on[i].y - want) < 0.012, `foot ${i}: ${on[i].y.toFixed(3)} vs ${want.toFixed(3)} on the slope`);
  }
  assert.ok(on[0].z * on[1].z < 0, 'one foot ahead, one behind');
});

test('look: the head turns toward the view, not past the shoulder', () => {
  const head = (heading) => {
    const { scene, motion, player, bone } = rig();
    for (let i = 0; i < 90; i++) motion.sense(new THREE.Vector3(), new THREE.Vector3(), true, heading, 0, 0, true, 1, 1 / 60);
    solo(player, 'idle', 0);
    motion.apply();
    scene.updateMatrixWorld(true);
    const q = bone('head').getWorldQuaternion(new THREE.Quaternion());
    const f = new THREE.Vector3(0, 0, 1).applyQuaternion(q);
    // the head bone's +z is not its face; compare against the rest pose instead
    solo(player, 'idle', 0);
    scene.updateMatrixWorld(true);
    const r = new THREE.Vector3(0, 0, 1).applyQuaternion(bone('head').getWorldQuaternion(new THREE.Quaternion()));
    return Math.atan2(f.x, f.z) - Math.atan2(r.x, r.z);
  };
  // the model faces +z at yaw 0: heading -PI looks the same way, -PI/2 to the body's left (+x), 0 straight back
  const left = head(-Math.PI / 2), back = head(0);
  assert.ok(left > 0.6 && left < 1.4, `looks round to the left (${left.toFixed(2)} rad)`);
  assert.ok(Math.abs(back) < 0.05, `no twist looking backwards (${back.toFixed(3)})`);
});

test('crouching: the hips drop and stay down, the feet stay planted, and it stands up again', () => {
  const { model, motion, player, bone } = rig();
  const at = (n) => bone(n).getWorldPosition(new THREE.Vector3());
  const step = (n) => {
    for (let i = 0; i < n; i++) motion.sense(new THREE.Vector3(), new THREE.Vector3(), true, 0, 0, 0, true, 1, 1 / 60);
    solo(player, 'idle', 1);
    model.updateMatrixWorld(true);
    const before = feet(bone);
    motion.apply();
    model.updateMatrixWorld(true);
    const after = feet(bone);
    return { head: at('head').y, drift: Math.max(before[0].distanceTo(after[0]), before[1].distanceTo(after[1])) };
  };
  const up = step(1);
  motion.crouching = true;
  const down = step(60), still = step(120);
  // (the crouched collider is 1.25 m high, src/player/motor.ts; the crown is about 0.24 m over the head's joint)
  assert.ok(down.head < 1.03 && down.head < up.head - 0.45, `head joint at ${down.head.toFixed(2)} m, standing ${up.head.toFixed(2)}`);
  assert.ok(Math.abs(still.head - down.head) < 0.01, 'held');
  assert.ok(down.drift < 0.01, `feet planted (${down.drift.toFixed(4)})`);
  motion.crouching = false;
  assert.ok(Math.abs(step(90).head - up.head) < 0.01, 'up again');
});
