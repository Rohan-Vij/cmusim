import { buildPath, isEase, lookFromAngles, type CameraPath, type EaseName, type Interp, type PathKey, type Timing, type Vec3 } from './path';

/**
 * The shot list (scripts/cinematic/shots.json): schema, validation and resolution into world-space camera
 * paths. Pure (the scene-dependent lookups come in through a `Resolver`), so scripts/cinematic/test.mjs
 * validates the real file in Node.
 *
 * JSON points use the sim's local frame (x east, y north, metres; see ARCHITECTURE.md "Coordinate frame"):
 *   [x, y, alt]                         alt = metres above the terrain at (x, y)
 *   {"x", "y", "alt"} | {"x", "y", "z"}  z = absolute local height (the same z as public/data/*.json)
 *   "place:<name>" | {"ref": "place:<name>", "offset": [dx, dy, dz], "alt": a}
 *                                       a public/data/places.json viewpoint, eye height (1.65 m) + its alt
 *   "model:<osm id>" | {"ref": "model:<osm id>", "offset": [...]}
 *                                       centre of a hero's bounding box (e.g. model:node/1704446281)
 * They resolve to three.js world coordinates (X east, Y up, Z = -north).
 */

// ------------------------------------------------------------------ JSON schema

export type PointJson = [number, number, number?] | { x: number; y: number; alt?: number; z?: number } | string | { ref: string; offset?: number[]; alt?: number };

export interface KeyJson {
  /** seconds from the shot start (spread evenly over the shot when omitted) */
  t?: number;
  pos: PointJson;
  /** look-at target; or heading / pitch (compass degrees, degrees up) */
  look?: PointJson;
  heading?: number;
  pitch?: number;
  /** vertical field of view (deg) */
  fov?: number;
  roll?: number;
  ease?: EaseName;
  /** Bezier handles, local [dx, dy, dz] offsets from pos (interp "bezier") */
  in?: number[];
  out?: number[];
}

/** 'HH:MM', 'HH:MM:SS', 'sunrise', 'sunset', 'sunrise+15', 'sunset-40' (minutes) */
export type TimeSpec = string;

export interface ActorJson {
  id: string;
  /** buggy | avatar | fence | anything a feature registered (src/cinematic/actors.ts) */
  kind: string;
  /** ground path in local [x, y] (or [x, y, alt]); the actor follows the terrain */
  path?: number[][];
  /** standing position when there is no path */
  at?: number[];
  /** facing (compass deg) when standing */
  heading?: number;
  /** fixed facing (compass deg) even while moving along the path (a painter sidestepping along the Fence) */
  face?: number;
  /** m/s along the path */
  speed?: number;
  /** seconds into the shot before it starts moving */
  start?: number;
  /** metres along the path at the start */
  offset?: number;
  anim?: string;
  name?: string;
  color?: string;
  /** fence: paint progress over the shot [from, to] (0..1) */
  progress?: number[];
  /** free-form note for the integrator / final capture */
  note?: string;
}

export interface ShotJson {
  id: string;
  title?: string;
  note?: string;
  /** 'scene' (default) or 'title' (title card drawn over the scene, or over black with background "black") */
  kind?: 'scene' | 'title';
  duration: number;
  date?: string;
  /** a single time, or a sweep across the shot */
  time?: TimeSpec | { start: TimeSpec; end: TimeSpec };
  weather?: string;
  /** phenology preset for the ground / grass shaders: spring | summer | autumn | late_autumn | winter | blossom */
  season?: string;
  camera: {
    interp?: Interp;
    timing?: Timing;
    /** easing of the shot's time (applies before the key / arc-length timing) */
    ease?: EaseName;
    keys: KeyJson[];
    shake?: { amp: number; freq?: number };
    /** the camera never goes below terrain + clearance (m) */
    clearance?: number;
  };
  /** aim at an actor: look = mix(path look, actor + offset, weight); lead = seconds ahead */
  track?: { actor: string; weight?: number; lead?: number; offset?: number[] };
  dof?: DofJson | false;
  bloom?: { strength?: number; threshold?: number; radius?: number } | false;
  /** exposure multiplier */
  exposure?: number;
  /** colour grade nudges (added to the pipeline's values) */
  grade?: { saturation?: number; contrast?: number; vignette?: number };
  /** fade from / to black (seconds) */
  fade?: { in?: number; out?: number };
  /** lower-third caption: [start, end] seconds of the shot; fade [in, out] seconds (default 0.6, 0.6) and type
   *  (seconds to type the line on, default 0.7): 0 holds a caption over a cut from the shot before */
  caption?: { text: string; sub?: string; at?: number[]; fade?: number[]; type?: number };
  /**
   * kind 'title': the card. `at`: seconds into the cut entry before the card starts (the scene plays clean until
   * then); `dim`: how dark the card's background gets over the scene (0..1, default 0.9); `delay`: seconds from the
   * card's start to its first letter (default 0.3 on black, 0.9 over the scene); `credit`: a small line at the
   * bottom centre (a music credit), fading in with the card.
   */
  card?: { text: string; sub?: string; background?: 'scene' | 'black'; type?: number; at?: number; dim?: number; delay?: number; credit?: string };
  actors?: ActorJson[];
  /** what the final capture still needs from features in flight */
  placeholder?: string;
}

export interface DofJson {
  /** 'look' (the look-at target), 'actor:<id>', or a distance in metres */
  focus?: 'look' | string | number;
  /** circle of confusion scale: bigger = shallower (0.5 subtle … 3 strong) */
  aperture?: number;
  /** max blur radius in output pixels at 1080p */
  maxBlur?: number;
}

export interface CutShotJson {
  id: string;
  /** shot-local [start, end] seconds */
  trim?: number[];
  /** absolute vertical fov for this cut (deg), or a multiplier */
  fov?: number;
  fovScale?: number;
}

export interface CutJson {
  size: number[];
  /** aspect of the letterbox bars (2.39), or false */
  letterbox?: number | false;
  fovScale?: number;
  /** lower-third captions (shot `caption`); false leaves them out of this cut (title cards still draw) */
  labels?: boolean;
  /** the music the cut is edited to (a note for the encode: scripts/cinematic/encode.mjs --audio) */
  music?: { file?: string; from?: number; to?: number; fadeIn?: number; fadeOut?: number };
  shots: (string | CutShotJson)[];
}

export interface ShotListJson {
  version?: number;
  fps?: number;
  defaults?: {
    date?: string;
    weather?: string;
    season?: string;
    quality?: string;
    ssaa?: number;
    letterbox?: number | false;
    dof?: DofJson | false;
    fade?: { in?: number; out?: number };
    fov?: number;
    clearance?: number;
  };
  shots: ShotJson[];
  cuts?: Record<string, CutJson>;
}

// ------------------------------------------------------------------ resolved form

export interface Resolver {
  /** absolute local z of the terrain */
  ground(x: number, y: number): number;
  place(name: string): { x: number; y: number; alt?: number; heading?: number; pitch?: number } | null;
  /** three.js world centre of a named scene object (e.g. 'model:node/1704446281') */
  object(name: string): Vec3 | null;
  /** UTC ms of sunrise / sunset on a New York date */
  sun(date: string): { sunrise: number; sunset: number };
  /** UTC ms of a New York wall-clock time */
  nyTime(date: string, h: number, m: number, s: number): number;
  /** local x/y bounds of the map, for validation */
  bounds?: { x0: number; y0: number; x1: number; y1: number };
}

export interface Actor {
  id: string;
  kind: string;
  /** ground path in local [x, y, alt]; a constant-speed spline (path.ts, timing 'constant') */
  path: CameraPath | null;
  at: Vec3 | null;
  heading: number;
  speed: number;
  start: number;
  offset: number;
  json: ActorJson;
}

export interface Shot {
  id: string;
  index: number;
  title: string;
  kind: 'scene' | 'title';
  duration: number;
  path: CameraPath;
  ease: EaseName;
  shake: { amp: number; freq: number };
  clearance: number;
  date: string;
  simStart: number;
  simEnd: number;
  weather: string;
  season: string | null;
  track: { actor: string; weight: number; lead: number; offset: Vec3 } | null;
  dof: Required<DofJson> | null;
  bloom: { strength?: number; threshold?: number; radius?: number } | null;
  exposure: number;
  grade: { saturation: number; contrast: number; vignette: number };
  fade: { in: number; out: number };
  caption: { text: string; sub: string; at: [number, number]; fade: [number, number]; type: number } | null;
  card: { text: string; sub: string; background: 'scene' | 'black'; type: number; at: number; dim: number; delay: number; credit: string } | null;
  actors: Actor[];
  placeholder: string | null;
}

export interface ShotList {
  fps: number;
  quality: string;
  ssaa: number;
  letterbox: number | false;
  date: string;
  season: string | null;
  shots: Shot[];
  cuts: Record<string, CutJson>;
  /** non-fatal problems (validation): "shots[2].camera.keys[0].pos: outside the map" */
  warnings: string[];
}

export const WEATHER_MODES = ['clear', 'partly_cloudy', 'overcast', 'fog', 'drizzle', 'rain', 'thunderstorm', 'sleet', 'snow', 'blizzard'];
const EYE = 1.65;

class ShotError extends Error {}

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const toThree = (x: number, y: number, z: number): Vec3 => [x, z, -y];
const localOffset = (o: number[] | undefined): Vec3 => (o ? [o[0] ?? 0, o[2] ?? 0, -(o[1] ?? 0)] : [0, 0, 0]);

/** Resolve one JSON point to three.js world coordinates. Throws ShotError with a readable message. */
export function resolvePoint(p: PointJson, r: Resolver, where: string, warnings?: string[]): Vec3 {
  const check = (x: number, y: number) => {
    const b = r.bounds;
    if (warnings && b && (x < b.x0 || x > b.x1 || y < b.y0 || y > b.y1)) warnings.push(`${where}: (${x.toFixed(0)}, ${y.toFixed(0)}) is outside the map`);
  };
  if (Array.isArray(p)) {
    const [x, y, alt = 0] = p;
    if (!isNum(x) || !isNum(y) || !isNum(alt)) throw new ShotError(`${where}: expected [x, y, alt] numbers`);
    check(x, y);
    return toThree(x, y, r.ground(x, y) + alt);
  }
  if (typeof p === 'string') return resolvePoint({ ref: p }, r, where, warnings);
  if (p && typeof p === 'object' && 'ref' in p && typeof p.ref === 'string') {
    const off = localOffset(p.offset);
    const [kind, name] = [p.ref.slice(0, p.ref.indexOf(':')), p.ref.slice(p.ref.indexOf(':') + 1)];
    if (kind === 'place') {
      const v = r.place(name);
      if (!v) throw new ShotError(`${where}: unknown place "${name}"`);
      const x = v.x + (p.offset?.[0] ?? 0), y = v.y + (p.offset?.[1] ?? 0);
      check(x, y);
      return toThree(x, y, r.ground(x, y) + (p.alt ?? (v.alt ?? 0) + EYE) + (p.offset?.[2] ?? 0));
    }
    if (kind === 'model') {
      const c = r.object(`model:${name}`);
      if (!c) throw new ShotError(`${where}: no scene object "model:${name}"`);
      return [c[0] + off[0], c[1] + off[1], c[2] + off[2]];
    }
    throw new ShotError(`${where}: unknown ref "${p.ref}" (place:<name> or model:<osm id>)`);
  }
  if (p && typeof p === 'object' && 'x' in p && isNum(p.x) && isNum(p.y)) {
    check(p.x, p.y);
    if (isNum(p.z)) return toThree(p.x, p.y, p.z);
    return toThree(p.x, p.y, r.ground(p.x, p.y) + (isNum(p.alt) ? p.alt : 0));
  }
  throw new ShotError(`${where}: not a point (${JSON.stringify(p)})`);
}

/** 'HH:MM[:SS]' | 'sunrise±min' | 'sunset±min' → UTC ms on `date` */
export function resolveTime(spec: TimeSpec, date: string, r: Resolver, where: string): number {
  const s = String(spec).trim().toLowerCase();
  const m = s.match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
  if (m) return r.nyTime(date, Number(m[1]), Number(m[2]), Number(m[3] ?? 0));
  const e = s.match(/^(sunrise|sunset)\s*(?:([+-])\s*(\d+(?:\.\d+)?))?$/);
  if (e) {
    const base = r.sun(date)[e[1] as 'sunrise' | 'sunset'];
    const off = e[2] ? (e[2] === '-' ? -1 : 1) * Number(e[3]) : 0;
    return base + off * 60000;
  }
  throw new ShotError(`${where}: time "${spec}" is not HH:MM, sunrise±N or sunset±N`);
}

function resolveActor(a: ActorJson, r: Resolver, where: string, warnings: string[]): Actor {
  if (!a || typeof a.id !== 'string' || typeof a.kind !== 'string') throw new ShotError(`${where}: an actor needs "id" and "kind"`);
  let path: CameraPath | null = null;
  if (Array.isArray(a.path) && a.path.length >= 2) {
    // positions carry local (x, alt, -y): the height is applied at runtime from the terrain under the actor
    const keys: PathKey[] = a.path.map((q, i) => {
      if (!isNum(q[0]) || !isNum(q[1])) throw new ShotError(`${where}.path[${i}]: expected [x, y]`);
      const b = r.bounds;
      if (b && (q[0] < b.x0 || q[0] > b.x1 || q[1] < b.y0 || q[1] > b.y1)) warnings.push(`${where}.path[${i}]: outside the map`);
      const pos: Vec3 = [q[0], q[2] ?? 0, -q[1]];
      return { t: i, pos, look: pos, fov: 0, roll: 0 };
    });
    path = buildPath(keys, 'catmull', 'constant', 1);
  }
  const at = Array.isArray(a.at) && isNum(a.at[0]) && isNum(a.at[1]) ? ([a.at[0], a.at[2] ?? 0, -a.at[1]] as Vec3) : null;
  if (!path && !at) throw new ShotError(`${where}: an actor needs a "path" (2+ points) or "at"`);
  return { id: a.id, kind: a.kind, path, at, heading: a.heading ?? 0, speed: a.speed ?? 0, start: a.start ?? 0, offset: a.offset ?? 0, json: a };
}

function resolveShot(j: ShotJson, index: number, list: ShotListJson, r: Resolver, warnings: string[]): Shot {
  const w = `shots[${index}]${j && typeof j.id === 'string' ? ` (${j.id})` : ''}`;
  if (!j || typeof j.id !== 'string' || !j.id) throw new ShotError(`${w}: missing "id"`);
  if (!isNum(j.duration) || j.duration <= 0) throw new ShotError(`${w}: "duration" must be > 0 seconds`);
  const d = list.defaults ?? {};
  const cam = j.camera;
  if (!cam || !Array.isArray(cam.keys) || cam.keys.length === 0) throw new ShotError(`${w}.camera.keys: at least one key`);
  const interp: Interp = cam.interp ?? 'catmull';
  if (!['catmull', 'bezier', 'linear'].includes(interp)) throw new ShotError(`${w}.camera.interp: catmull | bezier | linear`);
  const timing: Timing = cam.timing ?? 'keys';
  if (!['keys', 'constant'].includes(timing)) throw new ShotError(`${w}.camera.timing: keys | constant`);
  if (cam.ease != null && !isEase(cam.ease)) throw new ShotError(`${w}.camera.ease: unknown easing "${cam.ease}"`);
  const n = cam.keys.length;
  const keys: PathKey[] = cam.keys.map((k, i) => {
    const kw = `${w}.camera.keys[${i}]`;
    const pos = resolvePoint(k.pos, r, `${kw}.pos`, warnings);
    let look: Vec3;
    if (k.look != null) look = resolvePoint(k.look, r, `${kw}.look`, warnings);
    else if (isNum(k.heading)) look = lookFromAngles(pos, k.heading, k.pitch ?? 0);
    else throw new ShotError(`${kw}: needs "look" or "heading"`);
    if (k.ease != null && !isEase(k.ease)) throw new ShotError(`${kw}.ease: unknown easing "${k.ease}"`);
    const t = isNum(k.t) ? k.t : n === 1 ? 0 : (j.duration * i) / (n - 1);
    if (t < 0 || t > j.duration + 1e-6) warnings.push(`${kw}.t: ${t} is outside the shot (0..${j.duration})`);
    const fov = isNum(k.fov) ? k.fov : d.fov ?? 50;
    if (fov < 5 || fov > 120) throw new ShotError(`${kw}.fov: ${fov} is not a sensible vertical fov (5..120)`);
    return {
      t, pos, look, fov, roll: k.roll ?? 0, ease: k.ease,
      inH: k.in ? localOffset(k.in) : undefined, outH: k.out ? localOffset(k.out) : undefined,
    };
  });
  for (let i = 1; i < keys.length; i++) if (keys[i].t < keys[i - 1].t) throw new ShotError(`${w}.camera.keys[${i}].t: key times must increase`);
  const path = buildPath(keys, interp, timing, j.duration);

  const date = j.date ?? d.date;
  if (!date || !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new ShotError(`${w}: "date" (YYYY-MM-DD, here or in defaults)`);
  const time = j.time ?? '12:00';
  const [ts, te] = typeof time === 'string' ? [time, time] : [time.start, time.end];
  const simStart = resolveTime(ts, date, r, `${w}.time`);
  const simEnd = resolveTime(te, date, r, `${w}.time`);
  const weather = j.weather ?? d.weather ?? 'clear';
  if (!WEATHER_MODES.includes(weather)) throw new ShotError(`${w}.weather: "${weather}" (one of ${WEATHER_MODES.join(', ')})`);

  const dofJ = j.dof === false ? false : { ...(d.dof || {}), ...(j.dof || {}) };
  const dof = dofJ && (j.dof || d.dof) ? { focus: dofJ.focus ?? 'look', aperture: dofJ.aperture ?? 1, maxBlur: dofJ.maxBlur ?? 10 } : null;
  const actors = (j.actors ?? []).map((a, i) => resolveActor(a, r, `${w}.actors[${i}]`, warnings));
  const ids = new Set(actors.map((a) => a.id));
  if (ids.size !== actors.length) throw new ShotError(`${w}.actors: actor ids must be unique within a shot`);
  if (j.track && !ids.has(j.track.actor)) throw new ShotError(`${w}.track.actor: no actor "${j.track.actor}" in this shot`);
  if (dof && typeof dof.focus === 'string' && dof.focus.startsWith('actor:') && !ids.has(dof.focus.slice(6))) throw new ShotError(`${w}.dof.focus: no actor "${dof.focus.slice(6)}"`);
  const kind = j.kind ?? 'scene';
  if (kind === 'title' && !j.card?.text) throw new ShotError(`${w}: a title shot needs card.text`);
  if (j.card?.type != null && (!isNum(j.card.type) || j.card.type < 0)) throw new ShotError(`${w}.card.type: seconds per character, >= 0`);
  if (j.card?.at != null && (!isNum(j.card.at) || j.card.at < 0 || j.card.at >= j.duration)) throw new ShotError(`${w}.card.at: seconds within 0..${j.duration}`);
  if (j.card?.dim != null && (!isNum(j.card.dim) || j.card.dim < 0 || j.card.dim > 1)) throw new ShotError(`${w}.card.dim: 0..1`);
  if (j.card?.delay != null && (!isNum(j.card.delay) || j.card.delay < 0)) throw new ShotError(`${w}.card.delay: seconds, >= 0`);
  const fade = { in: j.fade?.in ?? d.fade?.in ?? 0, out: j.fade?.out ?? d.fade?.out ?? 0 };

  return {
    id: j.id, index, title: j.title ?? j.id, kind, duration: j.duration, path,
    ease: cam.ease ?? 'linear',
    shake: { amp: cam.shake?.amp ?? 0, freq: cam.shake?.freq ?? 1 },
    clearance: cam.clearance ?? d.clearance ?? 0.6,
    date, simStart, simEnd, weather, season: j.season ?? null,
    track: j.track ? { actor: j.track.actor, weight: j.track.weight ?? 1, lead: j.track.lead ?? 0, offset: localOffset(j.track.offset) } : null,
    dof,
    bloom: j.bloom === false ? { strength: 0 } : j.bloom ?? null,
    exposure: j.exposure ?? 1,
    grade: { saturation: j.grade?.saturation ?? 0, contrast: j.grade?.contrast ?? 0, vignette: j.grade?.vignette ?? 0 },
    fade,
    caption: j.caption?.text ? {
      text: j.caption.text, sub: j.caption.sub ?? '', at: [j.caption.at?.[0] ?? 0.6, j.caption.at?.[1] ?? j.duration - 0.6],
      fade: [j.caption.fade?.[0] ?? 0.6, j.caption.fade?.[1] ?? 0.6], type: j.caption.type ?? 0.7,
    } : null,
    card: kind === 'title' && j.card ? { text: j.card.text, sub: j.card.sub ?? '', background: j.card.background ?? 'scene', type: j.card.type ?? 0.11,
      at: j.card.at ?? 0, dim: j.card.dim ?? 0.9, delay: j.card.delay ?? (j.card.background === 'black' ? 0.3 : 0.9),
      credit: typeof j.card.credit === 'string' ? j.card.credit : '' } : null,
    actors,
    placeholder: j.placeholder ?? null,
  };
}

/**
 * Validate and resolve the whole list. Hard errors (missing fields, bad references) throw with the JSON path;
 * soft ones (a point off the map, a key time past the end) land in `warnings`.
 */
export function resolveShotList(json: ShotListJson, r: Resolver): ShotList {
  if (!json || !Array.isArray(json.shots) || json.shots.length === 0) throw new ShotError('shots: at least one shot');
  const warnings: string[] = [];
  const shots = json.shots.map((s, i) => resolveShot(s, i, json, r, warnings));
  const ids = new Set<string>();
  for (const s of shots) {
    if (ids.has(s.id)) throw new ShotError(`shots: duplicate id "${s.id}"`);
    ids.add(s.id);
  }
  const d = json.defaults ?? {};
  const cuts: Record<string, CutJson> = { ...(json.cuts ?? {}) };
  if (!cuts.main) cuts.main = { size: [1920, 1080], letterbox: d.letterbox ?? false, shots: shots.map((s) => s.id) };
  for (const [name, c] of Object.entries(cuts)) {
    if (!Array.isArray(c.size) || !isNum(c.size[0]) || !isNum(c.size[1])) throw new ShotError(`cuts.${name}.size: [width, height]`);
    if (!Array.isArray(c.shots) || !c.shots.length) throw new ShotError(`cuts.${name}.shots: at least one shot`);
    if (c.labels != null && typeof c.labels !== 'boolean') throw new ShotError(`cuts.${name}.labels: true or false`);
    c.shots.forEach((e, i) => {
      const id = typeof e === 'string' ? e : e?.id;
      const shot = shots.find((s) => s.id === id);
      if (!shot) throw new ShotError(`cuts.${name}.shots[${i}]: no shot "${id}"`);
      if (typeof e === 'object' && e.trim) {
        const [a, b] = e.trim;
        if (!isNum(a) || !isNum(b) || a < 0 || b <= a || b > shot.duration + 1e-6) throw new ShotError(`cuts.${name}.shots[${i}].trim: [start, end] within 0..${shot.duration}`);
      }
    });
  }
  return {
    fps: json.fps ?? 30, quality: d.quality ?? 'ultra', ssaa: d.ssaa ?? 1.5, letterbox: d.letterbox ?? false,
    date: d.date ?? shots[0].date, season: d.season ?? null, shots, cuts, warnings,
  };
}

export { ShotError };
