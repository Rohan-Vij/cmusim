/** What the race car's dash shows and when its lamps are lit: plain numbers, tested in node (tests/buggy.test.mjs). */
import type { BuggyBody } from './physics';

export type LightSwitch = 'auto' | 'on' | 'off';

/** a parked car's lights are off; 'auto' puts them on at dusk and in the wet, as the traffic's */
export function lampsWanted(s: LightSwitch, occupied: boolean, night: number, wet: number): boolean {
  return occupied && (s === 'on' || (s === 'auto' && (night > 0.2 || wet > 0.08)));
}

/** lights in the row along the top */
export const LEDS = 24;
const KWH = 6.5;
/** The battery: power drawn from throttle and speed, some of it won back by braking. It never strands you. */
export class Pack {
  charge = 0.97;
  /** kW, below 0 while braking feeds it */
  kw = 0;
  step(dt: number, body: Pick<BuggyBody, 'v' | 'throttle' | 'braking' | 'spec'>) {
    const sp = body.spec, m = sp.motor, v = Math.abs(body.v);
    const pull = m ? sp.mass * m.acc * body.throttle * Math.max(0, 1 - v / m.max) * v / 1000 + 3 * body.throttle : 0;
    const want = body.braking && v > 1 ? -Math.min(20, sp.mass * 3 * v / 1000) : pull;
    this.kw += (want - this.kw) * Math.min(1, dt * 8);
    this.charge = Math.min(1, Math.max(0.05, this.charge - (this.kw * dt) / 3600 / KWH));
  }
}

export function dashBars(body: Pick<BuggyBody, 'v' | 'spec'> & { speed?: number }, pack: Pack) {
  const v = body.speed ?? Math.abs(body.v);
  return {
    mph: Math.round(v * 2.23694),
    leds: Math.min(LEDS, Math.round((v / ((body.spec.motor?.max ?? 31) * 0.78)) * LEDS)),
    power: Math.abs(pack.kw) / 40,
    gear: body.v < -0.15 ? 'R' : v < 0.15 ? 'N' : 'D',
  };
}
