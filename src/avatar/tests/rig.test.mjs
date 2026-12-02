// Third-person rig: a movement mode's lead never carries the pivot (and the camera) through a wall, and extra
// obstacles (tree crowns while swinging) keep the boom out of them.
//   node --test src/avatar/tests/rig.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { ThirdPersonCamera } from '../camera.ts';
import { CrownVolumes } from '../crowns.ts';

/** a wall: the plane z = zWall, both sides */
const wall = (zWall) => ({
  raycastFirst(ray, _side, near = 0, far = Infinity) {
    const dz = ray.direction.z;
    if (Math.abs(dz) < 1e-9) return null;
    const t = (zWall - ray.origin.z) / dz;
    return t >= near && t <= far ? { distance: t } : null;
  },
});

function rig(collider) {
  const camera = new THREE.PerspectiveCamera(70, 16 / 9, 0.1, 1000);
  const r = new ThirdPersonCamera({ camera, collider, dom: new EventTarget(), distance: 3.2 });
  return { camera, r };
}

test('a lead into a wall stops short of it: the camera stays on the body side', () => {
  const { camera, r } = rig(wall(-2));
  // looking along the travel (-z), the player 2 m short of a wall, the swing's lead 3.5 m ahead (through it)
  camera.quaternion.identity();
  const feet = new THREE.Vector3(0, 0, 0);
  for (let i = 0; i < 30; i++) r.update(1 / 60, feet, new THREE.Vector3(0, 0, -3.5));
  assert.ok(camera.position.z > -2, `camera z ${camera.position.z.toFixed(2)} (wall at -2)`);
  // the same lead in the open still leads
  const open = rig(null);
  open.camera.quaternion.identity();
  for (let i = 0; i < 30; i++) open.r.update(1 / 60, feet, new THREE.Vector3(0, 0, -3.5));
  assert.ok(open.camera.position.z < camera.position.z - 0.5, 'no wall: the lead moves the view ahead');
});

test('crowns: the boom pulls in front of a crown behind the player, and the cast ignores a crown it starts in', () => {
  // a 12 m tree (crown radius 4) 4 m behind the player: its crown spans y 4.5..11.7, x/z ±3.6 around the trunk
  const crowns = new CrownVolumes([{ x: 0, y: -4, z: 0, h: 12, r: 4 }]);
  const inside = new THREE.Vector3(0, 8.1, 4);
  assert.ok(crowns.contains(inside));
  assert.equal(crowns.cast(inside, new THREE.Vector3(0, 0, 1), 10), null, 'starts inside: ignored');
  const { camera, r } = rig(null);
  // the player hangs 7 m up just in front of the crown, looking along -z (the boom goes back into it, +z)
  camera.quaternion.identity();
  r.extraCast = (o, d, max) => crowns.cast(o, d, max);
  const feet = new THREE.Vector3(0, 6.5, -0.5);
  for (let i = 0; i < 30; i++) r.update(1 / 60, feet);
  assert.ok(!crowns.contains(camera.position), `camera outside the crown (${camera.position.toArray().map((v) => v.toFixed(2))})`);
  const free = rig(null);
  free.camera.quaternion.identity();
  for (let i = 0; i < 30; i++) free.r.update(1 / 60, feet);
  assert.ok(crowns.contains(free.camera.position), 'without the crowns the boom would end inside it');
});
