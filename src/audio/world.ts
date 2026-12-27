import { Vector3 } from 'three';
import plumes from '../../data/plumes.json';
import { env } from '../env';
import { seasonDoy } from '../landscape/season';
import type { Avatar } from '../avatar/avatar';
import type { AddWalker, Body } from '../npc/types';
import type { PlayerState } from '../player/state';
import type { Engine } from './engine';
import type { SoundName } from './sounds';
import {
  airLevel, BIRDS, callRate, cicadaLevel, clamp, cricketLevel, crowdLevel, landed, LANDS, leafLevel, type Outside, rainHeavy, rainLight, restedGain,
  roughRoll, smooth, splash, stepSound, strikeDistance, tire, windLevel,
} from './logic';

/**
 * What makes a sound, read from the systems themselves (never written to):
 *   every frame   the listener (the camera), the feet of the player, the players and the people near it, one-off events
 *   20 a second   cars, buses, the train, buggies, the web and the spray can
 *   5 a second    wind, rain, thunder, insects, birds, the crowd, fountains, the steam stack
 * Loops of a tick belong to its group (GROUP), so what is not asked for again fades out.
 */
interface CarLike { id: number; slot: number; v: number; a: number; look: number; honk: number; doors: number; type: { kind: string; id: string } }
interface CarsPart { sim?: { cars: readonly CarLike[] }; places?: { x: Float64Array; y: Float64Array; z: Float64Array; hx: Float64Array; hy: Float64Array; id: Int32Array } }
/** how far a remote race car's tyres slide (0..1), from the way it moves against the way it points */
const slideOf = (s: { heading: number; velocity: Vec }) => {
  const sin = Math.sin(s.heading), cos = Math.cos(s.heading);
  return smooth(0.06, 0.35, Math.atan2(Math.abs(s.velocity.x * cos - s.velocity.z * sin), Math.abs(s.velocity.x * sin + s.velocity.z * cos)));
};

interface Vec { x: number; y: number; z: number }
interface BuggyLike { id: number; variant?: string; body: { pos: Vec; v: number; vLat: number; grounded: boolean; tipped: number; yaw: number; speed: number; velocity(out: Vec): Vec; tyres?: { front: number; rear: number } | null; events: { impact: number; skid: number } } }
interface TrainLike { train: { length: number; poses: readonly { position: readonly number[]; heading: number }[] }; run: number; state(): { phase: string; head: number } }
interface Remote { anim?: string; id: string; state: PlayerState }

export interface SoundWorld {
  camera: { matrixWorld: { elements: ArrayLike<number> } };
  player: { feet: Vec; state: PlayerState; modeId: string; fly: boolean; motor: { crouching: boolean } | null };
  /** the local player's avatar: its gait is what the feet do */
  avatar: { avatar: Avatar };
  terrain: { heightAt(x: number, y: number): number; ground: { classAt(x: number, y: number): string } };
  atmosphere?: { cloudBase?: number };
  birds?: { group: { children: readonly { count?: number; instanceMatrix?: { array: ArrayLike<number> } }[] } };
  buggies?: { buggies: readonly BuggyLike[]; driving: unknown };
  fence?: { tool: { equipped: boolean; spraying: boolean } } | null;
  swing?: { mode: { phase: string } };
  players?: { list(): readonly Remote[] } | null;
  npc?: { parts: { cars?: unknown; people?: { near(x: number, y: number, r: number, out: Body[]): number; walkers?(x: number, z: number, r: number, add: AddWalker): void } } };
  trainLine?: TrainLike;
}

const GROUP = { near: 1, far: 2 };
/** how far steps carry (m) */
const STEPS = 16;
const TRACK_WALKERS = 12, CARS = 5;
/** people this near make the murmur (m) */
const CROWD = 38;

interface Feet { gait: string | null; phase: number; vy: number; ground: boolean }
const feet = (): Feet => ({ gait: null, phase: 0, vy: 0, ground: true });

export class World {
  private t = 0;
  private nearT = 0;
  private farT = 0.13;
  private readonly me = feet();
  private readonly others = new WeakMap<object, Feet>();
  private readonly walk = Array.from({ length: TRACK_WALKERS }, () => ({ uid: -1, phase: 0, seen: 0 }));
  private readonly bodies: Body[] = [];
  private readonly pickI = new Int32Array(CARS);
  private readonly pickD = new Float64Array(CARS);
  private readonly honks = new Map<number, boolean>();
  private readonly outside: Outside = { doy: 1, sun: 0, morning: true, tempC: null, rain: 0, snow: 0, wind: 0 };
  private readonly perch = BIRDS.map(() => ({ x: 0, y: 0, z: 0, left: 0 }));
  private readonly claps = Array.from({ length: 3 }, () => ({ at: -1, dist: 0, pan: 0 }));
  private clear = true;
  private lastEar = 1e9;
  private tired = 0;
  private lastSwing = '';
  private hadCan = false;
  private readonly sprayer = { x: 0, y: 0, z: 0, at: -9 };
  private flying = 0;
  private flockHeard = false;
  private horned = '';
  private seasonT = 0;
  private speed = 0;
  /** what the last slow tick found: for tests and `stats()` */
  readonly heard = { people: 0, cars: 0, crowd: 0, wind: 0, air: 0, steps: 0, lastStep: '' };

  constructor(private readonly e: Engine, private readonly w: SoundWorld, private readonly fountains: readonly { x: number; y: number; z: number; r: number }[]) {}

  /** ready what is wanted first */
  warm() {
    const b = this.e.bank;
    for (const s of ['step_concrete', 'step_grass', 'step_asphalt', 'wind', 'car_drive', 'air'] as const) b.warm(s);
  }

  update(dt: number) {
    this.t += dt;
    this.listen(dt);
    this.ownFeet(dt);
    this.peopleFeet();
    this.events();
    if ((this.nearT -= dt) <= 0) { this.nearT = Math.max(0, this.nearT + 0.05); this.near(); }
    if ((this.farT -= dt) <= 0) { this.farT = 0.2; this.far(0.2); }
  }

  // ---------------------------------------------------------------- the listener
  private listen(dt: number) {
    const m = this.w.camera.matrixWorld.elements, ear = this.e.ear, x = m[12], y = m[13], z = m[14];
    const l = Math.hypot(m[0], m[2]) || 1;
    ear.rx = m[0] / l; ear.rz = m[2] / l;
    if (dt > 1e-4) {
      const dx = x - ear.x, dy = y - ear.y, dz = z - ear.z, d = Math.hypot(dx, dy, dz);
      if (d > 30 || this.lastEar === 1e9) ear.vx = ear.vy = ear.vz = 0; // a teleport, a cut of the tour
      else { const k = 1 - Math.exp(-dt * 8); ear.vx += (dx / dt - ear.vx) * k; ear.vy += (dy / dt - ear.vy) * k; ear.vz += (dz / dt - ear.vz) * k; }
      this.lastEar = d;
      this.speed = Math.hypot(ear.vx, ear.vy, ear.vz);
    }
    ear.x = x; ear.y = y; ear.z = z;
  }

  // ---------------------------------------------------------------- feet
  /** the ground under a foot: the painted class, or concrete on decks, stairs and roofs standing over the terrain */
  private surface(x: number, y: number, z: number): string {
    const t = this.w.terrain;
    return y - t.heightAt(x, -z) > 0.35 ? 'deck' : t.ground.classAt(x, -z);
  }
  private step(x: number, y: number, z: number, gain: number, pitch = 1) {
    const e = this.e, s = stepSound(this.surface(x, y, z), env.snowCover), wet = splash(s, env.wetness);
    const g = gain * (0.85 + 0.3 * Math.random()), p = pitch * (0.95 + 0.1 * Math.random());
    e.play(s, g, p);
    if (wet > 0.05) e.play('step_wet', g * wet * 0.8, p);
    this.heard.steps++; this.heard.lastStep = s;
  }
  private gaitStep(f: Feet, a: Avatar): boolean {
    const gait = a.gait, phase = a.gaitPhase;
    const hit = gait !== null && gait === f.gait && landed(f.phase, phase, LANDS[gait]);
    f.gait = gait; f.phase = phase;
    return hit;
  }
  private ownFeet(dt: number) {
    const p = this.w.player, s = p.state, f = this.me, e = this.e;
    const walking = s.mode === 'walk';
    e.flat();
    const hit = this.gaitStep(f, this.w.avatar.avatar);
    // a camera on a tour hears the player where they stand
    const c = e.ear, away = Math.hypot(s.position.x - c.x, s.position.y - c.y, s.position.z - c.z) > 14;
    if (away && !e.place(s.position.x, s.position.y, s.position.z, 3, 40)) { f.ground = s.grounded; f.vy = s.velocity.y; return; }
    const pos = s.position;
    if (walking && s.grounded && !f.ground && f.vy < -1.4) {
      const hard = clamp((-f.vy - 1.4) / 9, 0, 1);
      this.step(pos.x, pos.y, pos.z, 0.26 + 0.4 * hard, 0.86 - 0.1 * hard);
      this.step(pos.x, pos.y, pos.z, 0.2 + 0.25 * hard, 0.97);
    } else if (hit && walking && s.grounded) {
      const v = s.speed;
      this.step(pos.x, pos.y, pos.z, f.gait === 'turn' ? 0.06 : p.motor?.crouching ? 0.06 : 0.14 + 0.18 * smooth(1, 8, v), v > 4 ? 0.96 : 1);
    }
    if (dt > 0) { f.ground = s.grounded; f.vy = s.velocity.y; }
  }
  /** another player's avatar has been posed (src/app/social.ts onRemoteAvatar) */
  remote(a: Avatar, anim: string) {
    const p = a.object.position, e = this.e;
    let f = this.others.get(a);
    if (!f) this.others.set(a, (f = feet()));
    const hit = this.gaitStep(f, a);
    if (anim.startsWith('spray')) { this.sprayer.x = p.x; this.sprayer.y = p.y + 1.2; this.sprayer.z = p.z; this.sprayer.at = this.t; }
    if (hit && a.object.visible && e.place(p.x, p.y, p.z, 2, STEPS * 1.5)) this.step(p.x, p.y, p.z, f.gait === 'run' ? 0.17 : 0.1);
  }
  private readonly addWalker: AddWalker = (uid, x, y, z, phase, speed) => {
    let k = -1, old = 0;
    for (let i = 0; i < TRACK_WALKERS; i++) { const w = this.walk[i]; if (w.uid === uid) { k = i; break; } if (w.seen < this.walk[old].seen) old = i; }
    if (k < 0) { const w = this.walk[old]; w.uid = uid; w.phase = phase; w.seen = this.t; return; }
    const w = this.walk[k], hit = this.t - w.seen < 0.3 && landed(w.phase, phase, 0);
    w.phase = phase; w.seen = this.t;
    if (hit && this.e.place(x, y, z, 2, STEPS)) this.step(x, y, z, speed > 2 ? 0.12 : 0.07, 1.03);
  };
  private peopleFeet() {
    const ear = this.e.ear;
    this.w.npc?.parts.people?.walkers?.(ear.x, ear.z, STEPS, this.addWalker);
  }

  // ---------------------------------------------------------------- things that happen
  private events() {
    const e = this.e, w = this.w;
    // the web: a shot leaves the hand, a zip pulls
    const ph = w.player.modeId === 'swing' ? w.swing?.mode.phase ?? '' : '';
    if (ph !== this.lastSwing) {
      e.flat();
      if (ph === 'firing' || (ph === 'swing' && this.lastSwing !== 'firing')) e.play('thwip', 0.2, 0.95 + 0.1 * Math.random());
      else if (ph === 'zip') { e.play('thwip', 0.24, 0.8); }
      else if (ph === 'wall') this.step(e.ear.x, 1e4, e.ear.z, 0.25, 0.85);
      this.lastSwing = ph;
    }
    const can = !!w.fence?.tool.equipped;
    if (can && !this.hadCan) { e.flat(); e.play('shake', 0.2); }
    this.hadCan = can;
    // lightning: the flash now, the thunder when it gets here (flicker within a second is the same strike)
    const lit = env.lightning > 0.25;
    if (lit && this.clear) {
      const d = strikeDistance(env.lightningDir.y, w.atmosphere?.cloudBase ?? 900), c: { at: number; dist: number; pan: number } | undefined = this.claps.find(free);
      if (c) { c.at = this.t + d / 343; c.dist = d; c.pan = env.lightningDir.x * e.ear.rx + env.lightningDir.z * e.ear.rz; }
      this.flashT = this.t;
    }
    this.clear = !lit && this.t - this.flashT > 1;
    for (let i = 0; i < 3; i++) {
      const c = this.claps[i];
      if (c.at < 0 || this.t < c.at) continue;
      c.at = -1;
      e.flat(); e.pan = c.pan * 0.6;
      e.play(c.dist < 2600 ? 'thunder_near' : 'thunder_far', 0.95 * clamp(1700 / c.dist, 0.25, 1), 0.92 + 0.14 * Math.random());
    }
    // pigeons taking off: the last bird drawn is one of them
    const b = w.birds?.group.children[0], n = b?.count ?? 0;
    if (n > this.flying && b?.instanceMatrix) { const a: ArrayLike<number> = b.instanceMatrix.array, o = (n - 1) * 16; if (e.place(a[o + 12], a[o + 13], a[o + 14], 7, 45)) e.play('wings', 0.32); }
    this.flying = n;
  }
  private flashT = -9;

  // ---------------------------------------------------------------- 20 a second: what moves
  private near() {
    const e = this.e;
    e.begin(GROUP.near);
    this.cars();
    this.train();
    this.buggies();
    const w = this.w, tool = w.fence?.tool;
    e.flat();
    if (tool?.spraying) e.loop(1, 'spray', 0.55, 1, 0.03);
    else if (this.t - this.sprayer.at < 0.2 && e.place(this.sprayer.x, this.sprayer.y, this.sprayer.z, 2, 25)) e.loop(2, 'spray', 0.4, 1, 0.03);
    // the listener's own rush through the air; it settles on a long flight
    const swing = w.player.modeId === 'swing', a = airLevel(this.speed) * (swing ? 1.5 : 1);
    this.tired = tire(this.tired, swing ? 0 : a, 0.05);
    const air = (this.heard.air = a * restedGain(this.tired));
    e.flat();
    if (air > 0.005) { e.cutoff = 700 + 45 * Math.min(90, this.speed); e.loop(3, 'air', 0.5 * air, 0.8 + 0.5 * clamp(this.speed / 100, 0, 1), 0.15); }
    e.end(GROUP.near);
  }

  private cars() {
    const part = this.w.npc?.parts.cars as CarsPart | undefined, list = part?.sim?.cars, at = part?.places, e = this.e;
    this.heard.cars = 0;
    if (!list || !at) return;
    const { pickI, pickD } = this, ex = e.ear.x, ey = -e.ear.z;
    pickD.fill(1e9);
    for (let i = 0; i < list.length; i++) {
      const c: CarLike = list[i], k: number = c.slot, dx = at.x[k] - ex, dy = at.y[k] - ey, big = c.type.kind === 'bus';
      let d = dx * dx + dy * dy;
      if (d > (big ? 16900 : 8100) || at.id[k] !== c.id) continue;
      if (c.honk > 0) this.honk(c, k, at);
      else if (this.honks.size) this.honks.delete(c.id);
      if (big) d *= 0.5;
      if (c.v < 1) d *= 2.5; // who only idles matters less
      for (let j = 0; j < CARS; j++) if (d < pickD[j]) {
        for (let q = CARS - 1; q > j; q--) { pickD[q] = pickD[q - 1]; pickI[q] = pickI[q - 1]; }
        pickD[j] = d; pickI[j] = i;
        break;
      }
    }
    for (let j = 0; j < CARS && pickD[j] < 1e9; j++) {
      const c = list[pickI[j]], k = c.slot, bus = c.type.kind === 'bus', heavy = bus || c.type.id === 'boxtruck', v = c.v;
      if (!e.place(at.x[k], at.z[k] + 0.6, -at.y[k], bus ? 7 : 5, bus ? 130 : 90, at.hx[k] * v, 0, -at.hy[k] * v)) continue;
      this.heard.cars++;
      const own = 0.94 + 0.12 * ((c.look & 255) / 255), id = c.id & 0xffff, small = c.type.kind === 'bike';
      const wet = 1 + 0.5 * smooth(0.3, 0.9, env.wetness) * (1 - env.snowCover), hush = 1 - 0.35 * env.snowCover;
      const go = smooth(0.5, 3, v);
      if (go > 0) e.loop(id, heavy ? 'bus_drive' : 'car_drive', (heavy ? 0.75 : small ? 0.3 : 0.55) * wet * hush * (0.1 + 0.9 * clamp(v / 14, 0, 1)) * go, own * (small ? 1.5 : 1) * (0.72 + 0.026 * v + 0.03 * clamp(c.a, -1, 2)));
      if (go < 1) e.loop(id, heavy ? 'bus_idle' : 'car_idle', (heavy ? 0.4 : 0.16) * (1 - go), own * (small ? 1.4 : 1));
      if (bus) { const open = c.doors > 0.02 && c.doors < 0.98, was = this.doors.get(c.id) ?? false; if (open !== was) { if (this.doors.size > 60) this.doors.clear(); this.doors.set(c.id, open); if (open) e.play('door', 0.35); } }
    }
  }
  private readonly doors = new Map<number, boolean>();
  private honk(c: CarLike, k: number, at: NonNullable<CarsPart['places']>) {
    if (this.honks.has(c.id)) return;
    this.honks.set(c.id, true);
    if (this.e.place(at.x[k], at.z[k] + 0.6, -at.y[k], 9, 130)) this.e.play('horn', 0.3, 0.92 + 0.16 * ((c.look & 255) / 255));
  }

  private train() {
    const T = this.w.trainLine, e = this.e;
    if (!T) return;
    const st = T.state();
    if (st.phase !== 'north' && st.phase !== 'south') { this.horned = ''; return; }
    // the nearest car in the open; what is in the bore is not heard through the hill
    const ps = T.train.poses, ear = e.ear;
    let best = -1, bd = 1e12;
    for (let i = 0; i < ps.length; i++) {
      const p = ps[i].position, dx = p[0] - ear.x, dz = -p[1] - ear.z, d = dx * dx + dz * dz;
      if (d < bd && !this.buried(p)) { bd = d; best = i; }
    }
    if (best >= 0 && bd < 500 * 500) {
      const p = ps[best].position;
      if (e.place(p[0], p[2] + 1, -p[1], 11, 480)) e.loop(1, 'train_roll', 0.8, 1, 0.2);
    }
    const l = ps[0];
    if (!l || this.buried(l.position)) return;
    const h = l.heading, v = 6.7, p = l.position;
    if (!e.place(p[0], p[2] + 2.5, -p[1], 12, 600, Math.sin(h) * v, 0, -Math.cos(h) * v)) return;
    e.loop(2, 'loco', 0.8, 1, 0.2);
    // for the Boundary Street crossing (382 .. 404 m from the north end): coming up to it, or out of the tunnel
    const L = T.run * 6.7056 - T.train.length - 5, at = st.phase === 'north' ? L - 404 - 110 : 288;
    if (this.horned !== st.phase && st.head > at && st.head < at + 40 && e.play('train_horn', 0.6)) this.horned = st.phase;
  }
  private buried(p: readonly number[]) { return this.w.terrain.heightAt(p[0], p[1]) - p[2] > 4; }

  private buggies() {
    const e = this.e, B = this.w.buggies;
    if (B) for (let i = 0; i < B.buggies.length && i < 6; i++) {
      const b = B.buggies[i].body, mine = B.driving === B.buggies[i], v = b.speed, car = B.buggies[i].variant === 'racecar';
      if (mine && b.events.impact > 1) { e.flat(); if (this.t - this.bumpT > 0.4) { this.bumpT = this.t; e.play('step_wood', clamp(b.events.impact / 12, 0.1, 0.5), 0.7); } }
      if (v < 0.25 || !b.grounded || b.tipped) continue;
      b.velocity(this.vel);
      this.roll(i, b.pos.x, b.pos.y, b.pos.z, v, this.vel.x, this.vel.z, mine);
      if (mine && car) this.motor(32 + i, Math.abs(b.v), true);
      if (car && b.tyres) this.squeal(64 + i, Math.max(b.tyres.front * 0.8, b.tyres.rear), v, b.pos, mine);
    }
    const others = this.w.players?.list();
    if (others) for (let i = 0, n = 0; i < others.length && n < 3; i++) {
      const s = others[i].state;
      if (s.mode === 'drive' && s.speed > 0.25) { n++; this.roll(16 + i, s.position.x, s.position.y, s.position.z, s.speed, s.velocity.x, s.velocity.z, false); if (others[i].anim === 'drive-racecar') { this.motor(48 + i, s.speed, false); this.squeal(80 + i, slideOf(s), s.speed, s.position, false); } }
    }
  }
  private bumpT = -9;
  private readonly vel = new Vector3();
  /** tyres sliding (0..1) on something hard, where the last roll() was placed */
  private squeal(id: number, slide: number, v: number, p: Vec, mine: boolean) {
    const k = smooth(0.25, 0.9, slide) * smooth(2, 8, v);
    if (k < 0.03 || roughRoll(this.surface(p.x, p.y, p.z))) return;
    // (wet or snowed over, they hiss more than they howl)
    this.e.loop(id, 'squeal', (mine ? 0.13 : 0.2) * k * (1 - 0.7 * Math.min(1, env.wetness + env.snowCover)), 0.82 + 0.3 * clamp(v / 30, 0, 1) - 0.1 * slide, 0.05);
  }
  /** the race car's electric whine, where the last roll() was placed */
  private motor(id: number, v: number, mine: boolean) {
    this.e.loop(id, 'motor', (mine ? 0.1 : 0.16) * (0.25 + 0.75 * clamp(v / 25, 0, 1)), 0.4 + 0.052 * Math.min(v, 38), 0.08);
  }
  private roll(id: number, x: number, y: number, z: number, v: number, vx: number, vz: number, mine: boolean) {
    const e = this.e;
    if (mine) e.flat(); else if (!e.place(x, y, z, 4, 90, vx, 0, vz)) return;
    const cls = this.surface(x, y, z), rough = roughRoll(cls);
    e.loop(id, rough ? 'wheels_rough' : 'wheels', (mine ? 0.42 : 0.5) * (rough ? 1.2 : 1) * Math.pow(clamp(v / 14, 0, 1.3), 0.8), 0.62 + 0.045 * Math.min(v, 20), 0.08);
  }

  // ---------------------------------------------------------------- 5 a second: the place
  private far(dt: number) {
    const e = this.e, ear = e.ear, o = this.outside, w = this.w;
    if ((this.seasonT -= dt) <= 0) { this.seasonT = 5; o.doy = seasonDoy(); }
    o.sun = env.sunElevation; o.morning = env.sunDir.x > 0; o.tempC = env.temperatureC;
    o.rain = env.precipitation === 'rain' ? env.precipIntensity : 0;
    o.snow = env.precipitation === 'snow' ? env.precipIntensity : 0;
    o.wind = Math.hypot(env.wind.x, env.wind.y);
    const ground = w.terrain.heightAt(ear.x, -ear.z), h = ear.y - ground, open = h < -2 ? 0.15 : 1, low = 1 - smooth(25, 90, h);
    e.begin(GROUP.far);
    this.open = open;
    this.heard.wind = windLevel(o.wind, h);
    this.bed(1, 'wind', 0.42 * this.heard.wind ** 1.3, -0.25);
    this.bed(2, 'leaves', 0.34 * leafLevel(o.doy) * smooth(1.5, 11, o.wind) * low, 0.3);
    this.bed(3, 'rain', 0.42 * rainLight(o.rain) * (0.45 + 0.55 * low), 0.15);
    this.bed(4, 'rain_heavy', 0.5 * rainHeavy(o.rain) * (0.45 + 0.55 * low), -0.15);
    this.bed(5, 'cricket', 0.17 * cricketLevel(o) * low, 0.35);
    this.bed(6, 'cicada', 0.13 * cicadaLevel(o) * low, -0.35);
    this.crowd();
    for (let i = 0; i < this.fountains.length; i++) { const f = this.fountains[i]; if (e.place(f.x, f.z, -f.y, f.r, f.r * 9)) e.loop(16 + i, 'fountain', 0.4, 1, 0.3); }
    for (let i = 0; i < plumes.plumes.length; i++) { const p = plumes.plumes[i]; if (e.place(p.x, p.z, -p.y, 14, 190)) e.loop(32 + i, 'plume', 0.4 * p.rate, 1, 0.3); }
    e.end(GROUP.far);
    if (open === 1) this.birds(dt, ground, 1 - smooth(20, 70, h));
  }

  private open = 1;
  private bed(id: number, name: SoundName, g: number, pan: number) {
    if (g <= 0.002) return;
    this.e.flat(); this.e.pan = pan;
    this.e.loop(id, name, g * this.open, 1, 0.8);
  }

  private readonly sum = { g: 0, x: 0, z: 0, heads: 0 };
  /** somebody at a place counts by how near they are, and little while walking by */
  private head(x: number, y: number, z: number, still: boolean) {
    const ear = this.e.ear, s = this.sum, dx = x - ear.x, dz = z - ear.z, d = Math.hypot(dx, y - ear.y, dz);
    if (d > CROWD) return;
    const g = (1 - d / CROWD) * (still ? 1 : 0.3);
    s.heads++; s.g += g; s.x += dx * g; s.z += dz * g;
  }
  private crowd() {
    const e = this.e, ear = e.ear, s = this.sum;
    s.g = s.x = s.z = s.heads = 0;
    const n = this.w.npc?.parts.people?.near(ear.x, -ear.z, CROWD, this.bodies) ?? 0;
    for (let i = 0; i < n; i++) { const b = this.bodies[i]; this.head(b.x, b.z ?? ear.y, -b.y, b.vx * b.vx + b.vy * b.vy < 0.04); }
    const others = this.w.players?.list();
    if (others) for (let i = 0; i < others.length; i++) { const p = others[i].state; this.head(p.position.x, p.position.y, p.position.z, p.speed < 0.2); }
    // (a head at the edge counts little: half the weight of one close by, on average)
    const level = crowdLevel(s.g * 1.6);
    this.heard.people = s.heads; this.heard.crowd = level;
    if (level <= 0) return;
    e.flat();
    const l = Math.hypot(s.x, s.z) || 1;
    e.pan = 0.6 * ((s.x * ear.rx + s.z * ear.rz) / l) * clamp(l / (s.g * 12), 0, 1);
    e.cutoff = 5200;
    e.loop(48, 'crowd', 0.34 * level * (1 - 0.5 * smooth(0.55, 1, level)), 1, 0.8);
    if (level > 0.55) e.loop(49, 'crowd_big', 0.34 * level * smooth(0.55, 1, level), 1, 0.8);
  }

  private birds(dt: number, ground: number, low: number) {
    const e = this.e, ear = e.ear, o = this.outside;
    for (let i = 0; i < BIRDS.length; i++) {
      const b = BIRDS[i];
      if (Math.random() >= (callRate(b, o) * low * dt) / 60) continue;
      const p = this.perch[i];
      // a singer keeps its perch for a while
      if (p.left-- <= 0 || Math.hypot(p.x - ear.x, p.z - ear.z) > b.far * 1.6) {
        const a = Math.random() * 6.2832, d = b.near + (b.far - b.near) * Math.random();
        p.x = ear.x + Math.cos(a) * d; p.z = ear.z + Math.sin(a) * d; p.y = ground + 5 + d * 0.12; p.left = 2 + Math.floor(6 * Math.random());
      }
      if (e.place(p.x, p.y, p.z, 9, b.far * 2.2)) e.play(b.sound, b.gain, 0.97 + 0.06 * Math.random());
    }
    // geese in the autumn and winter sky, when a big flock is really passing
    const m = this.w.birds?.group.children[0], n = m?.count ?? 0;
    if (n < 4) this.flockHeard = false;
    else if (!this.flockHeard && m?.instanceMatrix && (o.doy > 265 || o.doy < 80)) {
      const a = m.instanceMatrix.array;
      if (e.place(a[12], a[13], a[14], 45, 150) && e.play('geese', 0.4)) this.flockHeard = true;
    }
  }
}
const free = (c: { at: number }) => c.at < 0;
