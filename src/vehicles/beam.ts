/**
 * The race car's headlight beam as the shaders take it (src/render/headlights.ts): where the lamps are, which way they point and
 * how far the light gets in each of HEAD_COLS directions before a wall, a parked car or the traffic stops it. The light itself
 * is worked out per pixel, so it lies on whatever ground, wall or tree is there. Plain numbers, tested in node
 * (tests/buggy.test.mjs); raceCarLive.ts owns one per car.
 */
import * as THREE from 'three';
import { HEAD_COLS, HEAD_FLOATS, HEAD_WIDE, type HeadSource } from '../render/headlights.ts';
import type { BuggyBody, BuggyWorld } from './physics';

/** the lamps, ahead of the origin and up */
const LAMP = 1.07, UP = 0.385;
/** rays look this far ahead in stretches, each at lamp height over the ground there */
const ENDS = [11, 27, 60];
/** the beam levels itself by the ground this far ahead, half way, at most this much off the car's own pitch */
const LEVEL = 24, LEVEL_MAX = 0.1;

const _o = new THREE.Vector3(), _d = new THREE.Vector3(), _n: number[] = [0, 0, 0];

export class Beam implements HeadSource {
  /** place and strength; direction; 1 / distance to what stops the light, per column */
  readonly data = new Float32Array(HEAD_FLOATS);
  stamp = 0;
  private readonly seen = new Float32Array(HEAD_COLS);
  private readonly ground = new Float32Array(ENDS.length);
  private turn = -1;

  /** 1 / distance (m ahead) to what stops column j; 0: nothing does */
  stop(j: number) { return this.data[8 + j]; }

  /** forget what it saw: every column is looked at afresh by the next lay() */
  reset() { this.turn = -1; }

  /** Once a frame while lit, at strength k. The columns take turns: half of them look again each time. */
  lay(body: BuggyBody, world: BuggyWorld, k: number) {
    const s = Math.sin(body.yaw), c = Math.cos(body.yaw), { data, seen, ground } = this, { x: bx, y: by, z: bz } = body.pos;
    const x0 = bx - s * LAMP, z0 = bz - c * LAMP, y0 = by + Math.tan(body.pitch) * LAMP + UP;
    // on a bridge or a deck the height map alone is the ground below it
    const deck = Math.abs(body.groundAt(world, bx, bz, by) - world.heightAt(bx, bz)) > 0.05 || Math.abs(body.groundAt(world, bx - s * 9, bz - c * 9, by) - world.heightAt(bx - s * 9, bz - c * 9)) > 0.05;
    const at = (x: number, z: number, ref: number) => (deck ? body.groundAt(world, x, z, ref) : world.heightAt(x, z));
    const rise = Math.atan((at(x0 - s * LEVEL, z0 - c * LEVEL, by) + UP - y0) / LEVEL) - body.pitch;
    const aim = body.pitch + 0.5 * Math.max(-LEVEL_MAX, Math.min(LEVEL_MAX, rise)), flat = Math.cos(aim);
    data[0] = x0; data[1] = y0; data[2] = z0; data[3] = k;
    data[4] = -s * flat; data[5] = Math.sin(aim); data[6] = -c * flat;
    if (deck) { let ref = by; for (let i = 0; i < ENDS.length; i++) ref = ground[i] = at(x0 - s * ENDS[i], z0 - c * ENDS[i], ref); }

    const fresh = this.turn < 0;
    this.turn = fresh ? 0 : 1 - this.turn;
    for (let j = fresh ? 0 : this.turn; j < HEAD_COLS; j += fresh ? 1 : 2) {
      const w = ((j / (HEAD_COLS - 1)) * 2 - 1) * HEAD_WIDE, dx = -s + c * w, dz = -c - s * w, l = Math.hypot(1, w);
      let stop = Infinity, from = 0, y = y0;
      for (let i = 0; world.raycast && i < ENDS.length; i++) {
        const to = ENDS[i], y1 = (deck ? ground[i] : world.heightAt(x0 + dx * to, z0 + dz * to)) + UP;
        _o.set(x0 + dx * from, y, z0 + dz * from);
        _d.set(dx * (to - from), y1 - y, dz * (to - from));
        const len = _d.length(), h = world.raycast(_o, _d.divideScalar(len), len);
        // (what it meets from above, a deck or a ramp, is ground)
        if (h && Math.abs(h.normal.y) < 0.6) { stop = from + (to - from) * (h.distance / len); break; }
        from = to; y = y1;
      }
      if (world.boxes?.n) {
        const b = world.boxes.raycast(x0, y0, z0, (dx / l) * flat, data[5], (dz / l) * flat, ENDS[ENDS.length - 1], _n);
        if (b >= 0) stop = Math.min(stop, b * flat / l);
      }
      seen[j] = stop === Infinity ? 0 : 1 / Math.max(stop, 0.3);
    }
    for (let j = 0; j < HEAD_COLS; j++) {
      let v = seen[j];
      // a pole or someone on foot further off is narrower than a column: no shadow, rather than one that jumps about
      const beside = Math.max(seen[Math.max(0, j - 1)] * +(j > 0), seen[Math.min(HEAD_COLS - 1, j + 1)] * +(j < HEAD_COLS - 1));
      if (v < 1 / 5 && beside < v * 0.6) v = beside;
      const was = data[8 + j];
      data[8 + j] = fresh || v > was ? v : was + (v - was) * 0.2; // (light comes back softly)
    }
    this.stamp++;
  }
}
