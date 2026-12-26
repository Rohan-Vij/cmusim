import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { depthTwin, drawsDepthFirst } from '../depthFirst.ts';

const wall = (over = {}) => {
  const m = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide });
  m.userData.depthFirst = true;
  return Object.assign(new THREE.Mesh(new THREE.BoxGeometry(), m), over);
};

test('only plain meshes with a marked material take part', () => {
  assert.equal(drawsDepthFirst(wall()), true);
  const plain = wall();
  plain.material.userData.depthFirst = false;
  assert.equal(drawsDepthFirst(plain), false);
  assert.equal(drawsDepthFirst(wall({ material: [plain.material] })), false);
  const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(), wall().material, 2);
  assert.equal(drawsDepthFirst(inst), false);
  assert.ok(!drawsDepthFirst(new THREE.Group()));
});

test('the twin follows its mesh: place, layers, side and a replaced geometry', () => {
  const o = wall();
  o.position.set(1, 2, 3);
  o.updateMatrixWorld();
  const t = depthTwin(o);
  assert.equal(t.matrixWorld, o.matrixWorld);
  assert.equal(t.layers, o.layers);
  assert.equal(t.material.side, THREE.DoubleSide);
  assert.equal(t.material.colorWrite, false);
  assert.ok(t.material.polygonOffsetFactor > 0 && t.material.polygonOffsetUnits > 0); // behind the surface, never before it
  assert.ok(t.renderOrder < 0);
  o.geometry = new THREE.SphereGeometry();
  assert.equal(depthTwin(o), t);
  assert.equal(t.geometry, o.geometry);
});
