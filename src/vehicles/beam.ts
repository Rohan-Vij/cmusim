/**
 * The race car's headlight beam as a sheet laid over what it falls on: it follows the ground up and down hills and over
 * decks, and where a wall or a parked car stands in the way it stops and climbs it. Plain numbers (tested in node:
 * tests/buggy.test.mjs); raceCarLive.ts draws it.
 */
import * as THREE from 'three';
import type { BuggyBody, BuggyWorld } from './physics';

export const ROWS = 15, COLS = 9;
/** the lamps, ahead of the origin and up; the beam starts START ahead and is LONG long and 2 x HALF wide at its far end */
const LAMP = 1.05, UP = 0.42, START = 1.4, LONG = 17, HALF = 3.6;
/** how far it climbs what it hits */
const CLIMB = 1.5;
/** neighbouring columns that end further apart than this (m) are not joined: no sheet hangs between a wall and the street behind it */
const TEAR = 1.6;
/** every SEG rows one ray looks for something standing in the way */
const SEG = 5;

const _o = new THREE.Vector3(), _d = new THREE.Vector3();

export class Beam {
  /** x, y, z per point (world) */
  readonly pos = new Float32Array(ROWS * COLS * 3);
  /** how far along 0..1 (as -1..1), how far across, brightness: per point, for the shader */
  readonly look = new Float32Array(ROWS * COLS * 3);
  readonly index = new Uint16Array((ROWS - 1) * (COLS - 1) * 6);
  /** indices in use */
  count = 0;
  /** where each column is stopped (m from START; LONG = nowhere) */
  readonly stop = new Float32Array(COLS);
  private readonly ground = new Float32Array(ROWS);

  lay(body: BuggyBody, world: BuggyWorld) {
    const s = Math.sin(body.yaw), c = Math.cos(body.yaw), { pos, look, ground } = this, { x: bx, y: by, z: bz } = body.pos;
    // on a bridge or a deck the height map alone is the ground below it
    const deck = Math.abs(body.groundAt(world, bx, bz, by) - world.heightAt(bx, bz)) > 0.05 || Math.abs(body.groundAt(world, bx - s * 9, bz - c * 9, by) - world.heightAt(bx - s * 9, bz - c * 9)) > 0.05;
    for (let j = 0; j < COLS; j++) {
      const w = (j / (COLS - 1)) * 2 - 1;
      const across = (t: number) => w * HALF * (0.3 + 0.7 * t);
      let stop = LONG, ref = by;
      for (let i = 0; i < ROWS; i++) {
        const t = i / (ROWS - 1), f = START + LONG * t, r = across(t), x = bx - s * f + c * r, z = bz - c * f - s * r;
        ref = ground[i] = deck ? body.groundAt(world, x, z, ref) : world.heightAt(x, z);
      }
      // straight stretches a lamp's height over that ground, the first from the lamps themselves
      for (let i = 0; world.raycast && i < ROWS - 1 && stop === LONG; i += SEG) {
        const k = Math.min(ROWS - 1, i + SEG), t0 = i / (ROWS - 1), t1 = k / (ROWS - 1);
        const f0 = i ? START + LONG * t0 : LAMP, r0 = i ? across(t0) : Math.max(-0.23, Math.min(0.23, across(0))), f1 = START + LONG * t1, r1 = across(t1);
        _o.set(bx - s * f0 + c * r0, (i ? ground[i] : by + Math.tan(body.pitch) * LAMP) + UP, bz - c * f0 - s * r0);
        _d.set(bx - s * f1 + c * r1, ground[k] + UP, bz - c * f1 - s * r1).sub(_o);
        const len = _d.length();
        const h = world.raycast(_o, _d.divideScalar(len), len);
        // (what it meets from above, a deck or a ramp, is ground)
        if (h && Math.abs(h.normal.y) < 0.6) stop = Math.max(0, f0 + (f1 - f0) * (h.distance / len) - START - 0.05);
      }
      this.stop[j] = stop;
      for (let i = 0; i < ROWS; i++) {
        const t = i / (ROWS - 1), d = LONG * t, at = Math.min(d, stop), u = at / LONG, f = START + at, r = across(u), n = (i * COLS + j) * 3;
        const g = u * (ROWS - 1), a = Math.min(ROWS - 2, Math.floor(g)), y = ground[a] + (ground[a + 1] - ground[a]) * (g - a);
        const climb = Math.min(CLIMB, (d - at) * 0.4);
        pos[n] = bx - s * f + c * r; pos[n + 1] = y + 0.05 + 0.03 * u + climb; pos[n + 2] = bz - c * f - s * r;
        look[n] = (u + (t - u) * 0.3) * 2 - 1; look[n + 1] = w * (0.3 + 0.7 * u); look[n + 2] = 1 - climb / CLIMB;
      }
    }
    let q = 0;
    for (let j = 0; j < COLS - 1; j++) {
      const lo = Math.min(this.stop[j], this.stop[j + 1]), torn = Math.abs(this.stop[j] - this.stop[j + 1]) > TEAR;
      for (let i = 0; i < ROWS - 1; i++) {
        if (torn && (LONG * (i + 1)) / (ROWS - 1) > lo) break;
        const a = i * COLS + j, b = a + COLS;
        this.index[q++] = a; this.index[q++] = a + 1; this.index[q++] = b + 1;
        this.index[q++] = a; this.index[q++] = b + 1; this.index[q++] = b;
      }
    }
    this.count = q;
  }
}
