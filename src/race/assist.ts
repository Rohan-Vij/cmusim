import type { Course, CourseSample } from './core';

/**
 * Steering help while a pusher has the bar: the buggy follows the course's bends on the line the racer is on, so the
 * racer's hands are free for the stride (and the hand-off, which is a stride: src/race/handoff.ts). It holds a
 * lateral offset from the centre line (`hold`, + = left, the line the buggy was on when the help came on) and asks for
 * the curvature that takes it there (pure pursuit, as the bots steer: src/race/physics.ts BotDriver). The racer
 * steers over it: the consumer adds the help to the racer's own steering, scaled down by how hard they steer
 * (assistSteer), and `hold` drifts toward wherever the buggy actually is, so a line the racer steers to becomes the
 * line held. The help eases in and out (ASSIST.rate) and is off in the free roll and the Chute.
 *
 * Pure (type-only imports): the browser and the Node tests run the same code.
 */
export const ASSIST = {
  /** look-ahead (m): at least `look`, else `lookPerMs` x speed */
  look: 5,
  lookPerMs: 0.6,
  /** how fast the help eases in / out (1/s) */
  rate: 3,
  /** how fast the held line follows the buggy's actual one (m/s): the racer's steering moves it */
  follow: 0.8,
  /** kept this far inside the road edge (m) */
  edge: 0.8,
};

export class SteerAssist {
  /** 0..1, eased */
  weight = 0;
  /** the held line: lateral offset from the centre line (m, + = left); NaN until the help first comes on */
  hold = NaN;
  private readonly tmp: CourseSample = { x: 0, y: 0, z: 0, tx: 0, ty: 0, w: 0, s: 0 };

  reset() { this.weight = 0; this.hold = NaN; }

  /**
   * One step. `on`: a pusher has the bar (and the run is going the right way). Pose in local metres, compass heading
   * from the facing (fx, fy); `s` and `lat` the buggy's projection on the course. Returns the curvature the help asks
   * for (1/m, + = turning right), already scaled by `weight`.
   */
  update(dt: number, course: Course, on: boolean, x: number, y: number, fx: number, fy: number, v: number, s: number, lat: number): number {
    const k = 1 - Math.exp(-ASSIST.rate * dt);
    this.weight += ((on ? 1 : 0) - this.weight) * k;
    if (!on && this.weight < 0.01) { this.weight = 0; this.hold = NaN; return 0; }
    const here = course.sample(s, this.tmp);
    const lim = Math.max(0, here.w / 2 - ASSIST.edge);
    if (Number.isNaN(this.hold)) this.hold = lat;
    // the held line follows the buggy's own (the racer steering to a new line), a little at a time
    const dl = lat - this.hold, step = ASSIST.follow * dt;
    this.hold += Math.max(-step, Math.min(step, dl));
    this.hold = Math.max(-lim, Math.min(lim, this.hold));
    const hold = this.hold;
    const t = course.sample(s + Math.max(ASSIST.look, Math.abs(v) * ASSIST.lookPerMs), this.tmp);
    const tx = t.x - t.ty * hold, ty = t.y + t.tx * hold;
    const want = Math.atan2(tx - x, ty - y), head = Math.atan2(fx, fy);
    let alpha = want - head;
    while (alpha > Math.PI) alpha -= 2 * Math.PI;
    while (alpha < -Math.PI) alpha += 2 * Math.PI;
    const dist = Math.hypot(tx - x, ty - y) || 1;
    return ((2 * Math.sin(alpha)) / dist) * this.weight;
  }
}

/**
 * The racer's steering (-1..1, + = right) with the help added: `curvature` (1/m, from SteerAssist.update) as a
 * steering angle for this wheelbase, over the lock available now (rad), scaled down as the racer steers harder
 * themselves (full lock = the racer's alone).
 */
export function assistSteer(player: number, curvature: number, wheelbase: number, lock: number): number {
  if (!curvature || lock <= 0) return player;
  const help = Math.atan(curvature * wheelbase) / lock;
  const out = player + help * (1 - Math.min(1, Math.abs(player)));
  return Math.max(-1, Math.min(1, out));
}
