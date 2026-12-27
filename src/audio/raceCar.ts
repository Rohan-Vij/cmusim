/**
 * The sound of the electric race car (src/vehicles, variant 'racecar'): what is played, how loud and at what pitch. The sounds
 * themselves are made in src/audio/synth.ts. src/audio/world.ts calls event() every frame and tick() 20 times a second.
 *
 *   ev_drive    the motor pulling: growl and gear mesh, pitched by the speed, brighter with the load
 *   ev_regen    the same shaft with the power off: a hollow falling howl, louder while the brakes feed the battery
 *   ev_whistle  the inverter, at launch and in the last metres of a stop: its pitch hardly follows the speed
 *   car_road / car_rough, car_brake, and squeal (tail out) / scrub (front washing out) / skid_wet (wet, snow, grass)
 *   car_on, car_off, aero (the flaps), car_thump, car_crash: one-shots
 *
 * Another player's car sounds from its speed, velocity and heading alone: whether it pulls or brakes shows in how its speed changes.
 */
import { env } from '../env';
import type { Engine } from './engine';
import { clamp, roughRoll, smooth } from './logic';

interface Vec { x: number; y: number; z: number }
export interface CarBody {
  pos: Vec; v: number; speed: number; grounded: boolean;
  throttle?: number; braking?: boolean; flap?: number;
  tyres?: { front: number; rear: number; lockedR?: boolean } | null;
  events: { impact: number; bump?: number };
}
export interface CarState { position: Vec; velocity: Vec; speed: number; heading: number }

/** what one car's motor is doing, eased from tick to tick */
export class Motor {
  /** 0..1: power, and braking on the motor (0.35 = off the pedal) */
  pull = 0; regen = 0;
  /** 0..1: how long the same note has been held */
  rest = 0;
  /** speed change (m/s²), eased */
  acc = 0;
  private v = -1;

  /** the car's own pedals */
  own(dt: number, v: number, throttle: number, braking: boolean) {
    this.change(dt, v, 0.1);
    this.ease(dt, throttle * (0.6 + 0.4 * (1 - clamp(v / 38, 0, 1))), braking ? 1 : 0.35 * (1 - throttle));
  }
  /** a car known only by its speed */
  seen(dt: number, v: number) {
    this.change(dt, v, 0.2);
    this.ease(dt, smooth(-3, 4, this.acc), smooth(1.5, 7, -this.acc));
  }
  private change(dt: number, v: number, tau: number) {
    if (dt <= 0) return;
    const a = this.v < 0 ? 0 : clamp((v - this.v) / dt, -25, 25);
    this.v = v;
    this.acc += (a - this.acc) * (1 - Math.exp(-dt / tau));
    this.rest = clamp(this.rest + (Math.abs(this.acc) < 1.5 ? dt / 14 : -dt / 2.5), 0, 1);
  }
  private ease(dt: number, pull: number, regen: number) {
    this.pull += (pull - this.pull) * (1 - Math.exp(-dt / (pull > this.pull ? 0.06 : 0.11)));
    this.regen += (regen - this.regen) * (1 - Math.exp(-dt / 0.1));
  }
}

export interface Mix { pitch: number; drive: number; regen: number; whistle: number; whistlePitch: number; bright: number }
/** levels and pitches of the three motor layers at v m/s; a note held for long steps back to under half */
export function motorMix(m: Pick<Motor, 'pull' | 'regen' | 'rest'>, v: number, out: Mix): Mix {
  const held = 1 - 0.55 * smooth(0, 1, m.rest), go = smooth(0.2, 3, v), fast = clamp(v / 30, 0, 1);
  out.pitch = 0.1 + 0.045 * Math.min(v, 40);
  out.drive = (m.pull * (0.42 + 0.14 * fast) * (0.45 + 0.55 * go) + (1 - m.pull) * 0.05 * go * fast) * held;
  out.regen = m.regen * (0.16 + 0.2 * fast) * smooth(1, 7, v) * (1 - 0.8 * m.pull) * held;
  out.whistle = 0.17 * m.pull * (1 - smooth(6, 19, v)) + 0.1 * smooth(0.5, 1, m.regen) * smooth(0.4, 2, v) * (1 - smooth(4, 11, v));
  out.whistlePitch = 0.72 + 0.034 * Math.min(v, 20);
  out.bright = 900 + 1400 * out.pitch + 5200 * m.pull * m.pull + 1500 * m.regen;
  return out;
}

/** how far a remote car's tyres slide (0..1), from the way it moves against the way it points */
export const slideOf = (s: { heading: number; velocity: Vec }) => {
  const sin = Math.sin(s.heading), cos = Math.cos(s.heading);
  return smooth(0.06, 0.35, Math.atan2(Math.abs(s.velocity.x * cos - s.velocity.z * sin), Math.abs(s.velocity.x * sin + s.velocity.z * cos)));
};
/** the whole Doppler shift: a race car going by is known by it (everything else gets the softened one, logic.ts) */
export const passBy = (closing: number) => clamp(1 + closing / 343, 0.84, 1.2);

/** loop ids: the player's own car, then one per other car (+ 100: the water off the tyres) */
const OWN = 1000, OTHER = 1200, SLOTS = 60, NEAREST = 3, HEARD = 170;
interface Seen { motor: Motor; slot: number; at: number }

export class CarSound {
  private readonly motor = new Motor();
  private readonly mix: Mix = { pitch: 0, drive: 0, regen: 0, whistle: 0, whistlePitch: 0, bright: 0 };
  private inside = false;
  /** until when the start-up sound may still begin (it is made on the first ride) */
  private bootBy = -1;
  private readied = false;
  private flap = 0;
  private flapT = -9; private hitT = -9; private bumpT = -9; private hit = 0;
  private air = 0;
  private lastTick = 0;
  private readonly others = new Map<string, Seen>();
  private slots = 0;
  private readonly pick: ({ id: string; state: CarState } | null)[] = Array(NEAREST).fill(null);
  private readonly far = new Float64Array(NEAREST);
  /** the wind in the driver's ears, times the usual */
  wind = 1;

  private readonly e: Engine;
  private readonly surface: (x: number, y: number, z: number) => string;

  constructor(e: Engine, surface: (x: number, y: number, z: number) => string) { this.e = e; this.surface = surface; }

  /** have it all made before somebody gets in; what is heard first, first */
  ready() {
    if (this.readied) return;
    this.readied = true;
    for (const s of ['car_on', 'ev_drive', 'ev_whistle', 'ev_regen', 'car_road', 'aero', 'car_brake', 'squeal', 'scrub', 'car_thump', 'car_crash', 'car_rough', 'skid_wet', 'car_off'] as const) this.e.bank.warm(s);
  }

  /** every frame: getting in and out, and what only shows for one step of the physics. `b`: the car the player drives, if any */
  event(t: number, b: CarBody | null) {
    const e = this.e;
    if (!!b !== this.inside) {
      this.inside = !!b;
      if (b) { this.ready(); this.bootBy = t + 2.5; this.motor.rest = 0; this.flap = 0; } else { this.bootBy = -1; this.wind = 1; e.flat(); e.play('car_off', 0.3); }
    }
    if (!b) return;
    e.flat();
    if (this.bootBy >= 0 && (t > this.bootBy || e.play('car_on', 0.34))) this.bootBy = -1;
    // (a scrape along a wall is one hit, unless it gets worse)
    const im = b.events.impact, since = t - this.hitT;
    if (im > 1.2 && (since > 0.6 || (since > 0.12 && im > this.hit * 1.5))) {
      this.hitT = t; this.hit = im;
      if (im > 3.5) e.play('car_crash', clamp(0.25 + im / 18, 0, 1), 1.08 - 0.012 * Math.min(im, 20) + 0.06 * Math.random());
      else e.play('car_thump', 0.12 + 0.09 * im, 1.1 + 0.1 * Math.random());
    }
    const bump = b.events.bump ?? 0;
    if (bump > 1.3 && t - this.bumpT > 0.13) { this.bumpT = t; e.play('car_thump', (0.3 + 0.5 * smooth(1.4, 6, bump)) * (0.4 + 0.6 * clamp(b.speed / 12, 0, 1)), 0.92 + 0.16 * Math.random()); }
    const f = b.flap ?? 0, at = f > 0.5 ? 1 : f < -0.5 ? -1 : f > -0.3 && f < 0.3 ? 0 : this.flap;
    if (at !== this.flap) {
      if (t - this.flapT > 0.3) { this.flapT = t; e.play('aero', at < 0 ? 0.2 : 0.11, at > 0 ? 1.15 : at < 0 ? 0.82 : 0.98); }
      this.flap = at;
    }
  }

  /** 20 a second, between the engine's begin() and end(): the player's own car, heard from it */
  tick(t: number, b: CarBody | null) {
    const e = this.e, dt = clamp(t - this.lastTick, 0, 0.2);
    this.lastTick = t;
    if (!b) return;
    const v = Math.abs(b.v), speed = b.speed, brake = !!b.braking;
    this.motor.own(dt, v, b.throttle ?? 0, brake);
    this.wind = 1.5 * (1 + 0.8 * clamp(-(b.flap ?? 0), 0, 1));
    e.flat();
    this.play(OWN, v, 1);
    // (a hop over a crest is no gap in the road)
    this.air = b.grounded ? 0 : this.air + dt;
    if (this.air > 0.12 || speed < 0.25) return;
    e.flat();
    const rough = this.road(OWN, b.pos, speed, 1);
    if (brake && v > 1) { e.flat(); e.loop(OWN, 'car_brake', 0.13 * this.motor.regen * smooth(1, 9, v), 0.55 + 0.025 * Math.min(v, 32), 0.06); }
    if (b.tyres) { e.flat(); this.tyres(OWN, b.tyres.front, b.tyres.rear, !!b.tyres.lockedR, speed, rough, 1); }
  }

  /** the nearest of the other players' cars; `list` holds whoever drives one */
  rivals(t: number, list: readonly { id: string; state: CarState }[], n: number) {
    const e = this.e, ear = e.ear, { pick, far } = this;
    if (!n) { if (this.others.size) this.others.clear(); return; }
    this.ready();
    far.fill(HEARD * HEARD); pick.fill(null);
    for (let i = 0; i < n; i++) {
      const p = list[i].state.position, d = (p.x - ear.x) ** 2 + (p.y - ear.y) ** 2 + (p.z - ear.z) ** 2;
      for (let j = 0; j < NEAREST; j++) if (d < far[j]) {
        for (let q = NEAREST - 1; q > j; q--) { far[q] = far[q - 1]; pick[q] = pick[q - 1]; }
        far[j] = d; pick[j] = list[i];
        break;
      }
    }
    for (let j = 0; j < NEAREST; j++) {
      const o = pick[j];
      if (!o) break;
      let k = this.others.get(o.id);
      if (!k) { if (this.others.size > 40) this.others.clear(); this.others.set(o.id, (k = { motor: new Motor(), slot: this.slots++ % SLOTS, at: t })); }
      const s = o.state, p = s.position, u = s.velocity, dt = t - k.at;
      k.at = t;
      if (dt > 0.5) k.motor = new Motor(); // out of earshot for a while
      else k.motor.seen(dt, s.speed);
      if (s.speed < 0.25) continue;
      const id = OTHER + k.slot, m = motorMix(k.motor, s.speed, this.mix);
      // one voice for the motor, a second only while it slows
      if (e.place(p.x, p.y + 0.4, p.z, 7, HEARD, u.x, 0, u.z)) {
        const shift = passBy(e.closing), air = e.cutoff;
        e.pitch = shift; e.cutoff = Math.min(air, m.bright);
        e.loop(id, 'ev_drive', 1.1 * (m.drive + 0.05), m.pitch, 0.08);
        if (m.regen > 0.06) e.loop(id, 'ev_regen', 1.1 * m.regen, m.pitch, 0.08);
      }
      if (e.place(p.x, p.y, p.z, 4, 90, u.x, 0, u.z)) {
        const g = e.gain, cut = e.cutoff, rough = this.road(id, p, s.speed, 1.2), slide = slideOf(s);
        e.gain = g; e.cutoff = cut;
        this.tyres(id, 0, slide, false, s.speed, rough, 1.4);
      }
    }
  }

  private play(id: number, v: number, k: number) {
    const e = this.e, m = motorMix(this.motor, v, this.mix);
    e.cutoff = m.bright;
    if (m.drive > 0.006) e.loop(id, 'ev_drive', k * m.drive, m.pitch, 0.06);
    if (m.regen > 0.006) e.loop(id, 'ev_regen', k * m.regen, m.pitch, 0.06);
    e.cutoff = 6000;
    if (m.whistle > 0.006) e.loop(id, 'ev_whistle', k * m.whistle, m.whistlePitch, 0.06);
  }
  /** the road under the tyres, where the engine's place is set; true: loose or uneven ground */
  private road(id: number, p: Vec, v: number, k: number): boolean {
    const e = this.e, rough = roughRoll(this.surface(p.x, p.y, p.z)), snow = env.snowCover, wet = smooth(0.3, 0.9, env.wetness) * (1 - snow);
    const g = k * (1 - 0.4 * snow) * Math.pow(clamp(v / 30, 0, 1.2), 0.75), cut = e.cutoff;
    e.cutoff = Math.min(cut, 700 + 130 * v + (rough ? 2500 : 0));
    e.loop(id, rough ? 'car_rough' : 'car_road', (rough ? 0.42 : 0.24) * g, 0.7 + 0.016 * Math.min(v, 38), 0.08);
    e.cutoff = cut;
    if (wet > 0.05 && !rough) e.loop(id + 100, 'skid_wet', 0.12 * wet * g, 1.15, 0.1); // the water it throws up
    return rough;
  }
  /** tyres sliding (0..1 at each end) */
  private tyres(id: number, front: number, rear: number, locked: boolean, v: number, rough: boolean, k: number) {
    const e = this.e, go = smooth(2, 8, v), f = smooth(0.1, 0.8, front) * go, r = smooth(0.25, 0.9, rear) * go, most = Math.max(f, r);
    if (most < 0.03) return;
    // wet, snowed over or on loose ground they hiss; dry on the road they howl
    const hiss = rough ? 1 : clamp(1.15 * (smooth(0.2, 0.8, env.wetness) + env.snowCover), 0, 1), howl = k * (1 - hiss), fast = clamp(v / 30, 0, 1);
    if (hiss > 0.03) e.loop(id, 'skid_wet', k * 0.26 * hiss * most, (rough ? 0.62 : 0.85) + 0.25 * fast, 0.06);
    if (r * howl > 0.03) e.loop(id, 'squeal', (locked ? 0.34 : 0.28) * howl * r, (locked ? 0.8 : 0.9) + 0.22 * fast - 0.08 * rear, 0.05);
    if (f * howl > 0.03) e.loop(id, 'scrub', 0.28 * howl * f * (1 - 0.5 * r), 0.85 + 0.35 * fast, 0.05);
  }
}
