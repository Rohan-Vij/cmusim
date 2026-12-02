import { ease, samplePath, shake, type Vec3 } from './path';
import type { Actor, CutShotJson, Shot, ShotList } from './shots';

/**
 * A cut (the main 16:9 film, the vertical 9:16 version, …) laid out on one timeline, and the pure sampling
 * of everything that is a function of time: the camera pose, the sim clock and the actors' poses. Frame i is
 * at t = i / fps exactly (no accumulation), so any frame can be rendered alone and comes out the same.
 */
export interface CutEntry {
  shot: Shot;
  /** start on the cut's timeline (s) */
  start: number;
  /** shot-local time where this entry begins (trim start) */
  from: number;
  dur: number;
  fov: number | null;
  fovScale: number;
}

export interface Cut {
  name: string;
  width: number;
  height: number;
  letterbox: number | false;
  /** draw the shots' lower-third captions (cuts.<name>.labels, default true) */
  labels: boolean;
  fps: number;
  entries: CutEntry[];
  duration: number;
  frames: number;
}

export function buildCut(list: ShotList, name = 'main'): Cut {
  const c = list.cuts[name];
  if (!c) throw new Error(`no cut "${name}" (have ${Object.keys(list.cuts).join(', ')})`);
  const entries: CutEntry[] = [];
  let at = 0;
  for (const e of c.shots) {
    const o: CutShotJson = typeof e === 'string' ? { id: e } : e;
    const shot = list.shots.find((s) => s.id === o.id)!;
    const from = o.trim?.[0] ?? 0, to = o.trim?.[1] ?? shot.duration;
    // a length within 1/1000 of a frame of whole frames is whole frames (trims written to 7 decimals: 77 / 30 s)
    const n = (to - from) * list.fps;
    const dur = Math.abs(n - Math.round(n)) < 1e-3 ? Math.round(n) / list.fps : to - from;
    entries.push({ shot, start: at, from, dur, fov: o.fov ?? null, fovScale: o.fovScale ?? c.fovScale ?? 1 });
    at += dur;
  }
  const fps = list.fps;
  return {
    name, width: c.size[0], height: c.size[1], letterbox: c.letterbox ?? list.letterbox, labels: c.labels !== false, fps, entries,
    duration: at, frames: Math.max(1, Math.round(at * fps)),
  };
}

export interface Located {
  entry: CutEntry;
  index: number;
  /** shot-local time (s) */
  local: number;
  /** time since the entry began (s), for fades */
  sinceStart: number;
  untilEnd: number;
}

/** The entry playing at cut time t (clamped to the cut). */
export function locate(cut: Cut, t: number): Located {
  const tc = Math.min(Math.max(t, 0), cut.duration - 1e-9);
  let i = 0;
  // (1e-9: entry starts are sums of frame lengths, a frame time is i / fps; the two may differ in the last bit)
  while (i < cut.entries.length - 1 && tc >= cut.entries[i + 1].start - 1e-9) i++;
  const e = cut.entries[i];
  const since = tc - e.start;
  return { entry: e, index: i, local: e.from + since, sinceStart: since, untilEnd: e.dur - since };
}

export const frameTime = (cut: Cut, frame: number) => frame / cut.fps;

/** shot time after the shot's own easing */
export const easedTime = (shot: Shot, local: number) => shot.duration * ease(shot.ease, local / shot.duration);

/** UTC ms of the sim clock at shot-local time (linear sweep start → end) */
export function simTimeAt(shot: Shot, local: number): number {
  const u = shot.duration > 0 ? Math.min(Math.max(local / shot.duration, 0), 1) : 0;
  return shot.simStart + (shot.simEnd - shot.simStart) * u;
}

export interface ActorPose {
  /** three.js world position (feet / wheels on the terrain) */
  pos: Vec3;
  /** compass heading of travel (deg) */
  heading: number;
  speed: number;
  /** metres travelled along the path */
  travelled: number;
  moving: boolean;
}

/** distance-parameterised point on an actor path ([x, alt, -y] keys), heights from `ground` */
function pathPoint(a: Actor, d: number, ground: (x: number, y: number) => number): Vec3 {
  const p = a.path!;
  const s = p.length > 0 ? d / p.length : 0;
  const q = samplePath(p, s * p.duration).pos;
  return [q[0], ground(q[0], -q[2]) + q[1], q[2]];
}

/** where an actor is at shot-local time `local` */
export function actorPose(a: Actor, local: number, ground: (x: number, y: number) => number): ActorPose {
  if (!a.path) {
    const at = a.at!;
    return { pos: [at[0], ground(at[0], -at[2]) + at[1], at[2]], heading: a.heading, speed: 0, travelled: 0, moving: false };
  }
  const len = a.path.length;
  const run = Math.max(0, local - a.start);
  const d = Math.min(len, a.offset + a.speed * run);
  const pos = pathPoint(a, d, ground);
  const d0 = Math.max(0, Math.min(len - 0.5, d - 0.25)), d1 = Math.min(len, d0 + 0.5);
  const p0 = pathPoint(a, d0, ground), p1 = pathPoint(a, d1, ground);
  const heading = (Math.atan2(p1[0] - p0[0], -(p1[2] - p0[2])) * 180) / Math.PI;
  const moving = a.speed > 0 && local >= a.start && d < len;
  const face = a.json.face;
  return { pos, heading: typeof face === 'number' ? face : (heading + 360) % 360, speed: moving ? a.speed : 0, travelled: d, moving };
}

export interface CameraSample {
  pos: Vec3;
  look: Vec3;
  fov: number;
  roll: number;
}

/**
 * The camera at shot-local time: the eased path, the cut's fov override, the deterministic shake, the actor
 * track (look blended toward the tracked actor), and the terrain clearance.
 */
export function cameraAt(entry: CutEntry, local: number, ground: (x: number, y: number) => number): CameraSample {
  const shot = entry.shot;
  const pose = samplePath(shot.path, easedTime(shot, local));
  const pos = pose.pos, look = pose.look;
  if (shot.shake.amp) {
    const s = shake(local, shot.shake.amp, shot.shake.freq, shot.index);
    pos[0] += s[0]; pos[1] += s[1]; pos[2] += s[2];
    // the aim wobbles less than the body: half the shake on the target keeps the horizon calm
    look[0] += s[0] * 0.5; look[1] += s[1] * 0.5; look[2] += s[2] * 0.5;
  }
  if (shot.track) {
    const a = shot.actors.find((x) => x.id === shot.track!.actor);
    if (a) {
      const ap = actorPose(a, local + shot.track.lead, ground).pos;
      const w = Math.min(Math.max(shot.track.weight, 0), 1);
      const o = shot.track.offset;
      look[0] += (ap[0] + o[0] - look[0]) * w;
      look[1] += (ap[1] + o[1] - look[1]) * w;
      look[2] += (ap[2] + o[2] - look[2]) * w;
    }
  }
  const floor = ground(pos[0], -pos[2]) + shot.clearance;
  if (pos[1] < floor) pos[1] = floor;
  const fov = entry.fov ?? pose.fov * entry.fovScale;
  return { pos, look, fov: Math.min(Math.max(fov, 5), 120), roll: pose.roll };
}

/** 0 = clear, 1 = black: the shot's fade-in / fade-out at this point of the cut */
export function fadeAt(loc: Located): number {
  const f = loc.entry.shot.fade;
  let k = 0;
  if (f.in > 0 && loc.sinceStart < f.in) k = Math.max(k, 1 - loc.sinceStart / f.in);
  if (f.out > 0 && loc.untilEnd < f.out) k = Math.max(k, 1 - loc.untilEnd / f.out);
  return Math.min(Math.max(k, 0), 1);
}
