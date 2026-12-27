/**
 * The second, small view of a frame: what the race car's mirror shows (src/vehicles/mirror.ts owns and moves it).
 * Systems that pick what to draw for the camera's view alone ask here too, or leave out what is behind it:
 * the traffic (src/npc/cars) with `sees`, the trees (src/landscape/treeField.ts) with a hook around the extra pass.
 */
import * as THREE from 'three';

/** metres behind the car within which traffic is kept drawn, and not swapped for other cars in plain sight */
const REACH = 200;

const planes = new THREE.Frustum(), _m = new THREE.Matrix4(), _s = new THREE.Sphere();

export const rearView = {
  /** a mirror is on screen */
  on: false,
  /** its picture's pixels per radian over the main view's (a car at 30 m there is as big as one at 30 / scale m here) */
  scale: 0.4,
  camera: new THREE.PerspectiveCamera(13, 4.5, 1.2, 1500),
  /** called right before the extra pass; what it returns, right after */
  hooks: [] as (() => () => void)[],

  /** after the camera has moved */
  aim() {
    const c = this.camera;
    c.updateMatrixWorld();
    planes.setFromProjectionMatrix(_m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse));
  },

  /** is the ball (three.js x, y, z, radius) in the mirror? */
  sees(x: number, y: number, z: number, r: number): boolean {
    if (!this.on) return false;
    const e = this.camera.matrixWorld.elements, dx = x - e[12], dz = z - e[14];
    if (dx * dx + dz * dz > REACH * REACH) return false;
    _s.center.set(x, y, z); _s.radius = r;
    return planes.intersectsSphere(_s);
  },
};
