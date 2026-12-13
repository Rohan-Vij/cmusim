import { buildPath, ease, isEase, samplePath, type CameraPath, type EaseName, type PathKey, type Vec3 } from '../cinematic/path';
import { resolvePoint, type PointJson, type Resolver } from '../cinematic/shots';

/**
 * The sit-and-watch tour's shot list (data/idle_tour.json): schema, resolution into camera paths and baking into
 * a flat pose table. Pure (no three.js, no DOM): scripts/idle-tour.mjs loads it in Node to validate every path
 * against the terrain, the building footprints and the tree crowns, and src/idle/index.ts plays it in the app.
 *
 * Points are the cinematic's (src/cinematic/shots.ts): [x, y, alt] (alt above the terrain), {x, y, z} (absolute
 * local height), "place:<name>". A shot is either keyed (`keys`, a centripetal Catmull-Rom through them, moving at
 * an even speed) or an `orbit` (an arc round `center` at a fixed absolute height, keys generated every 10 degrees).
 * The whole shot's time is eased (`ease`, default inOutSine), so every move starts and ends at rest.
 */
export type ShotKind = 'aerial' | 'orbit' | 'street' | 'lawn';

export interface TourKeyJson { pos: PointJson; look: PointJson; fov?: number }

export interface TourShotJson {
  id: string;
  /** caption: the place's name */
  title: string;
  /** caption's small second line */
  sub?: string;
  kind: ShotKind;
  /** seconds (8..14) */
  duration: number;
  ease?: EaseName;
  fov?: number;
  keys?: TourKeyJson[];
  orbit?: {
    /** local [x, y] of the centre */
    center: number[];
    radius: number;
    /** compass bearings (deg) of the camera from the centre at the start and the end */
    from: number;
    to: number;
    /** absolute local height of the camera, and of the point it looks at over the centre */
    z: number;
    lookZ: number;
    /** the radius at the end (default: radius), for a slow spiral in or out */
    radiusEnd?: number;
    /** height at the end (default: z) */
    zEnd?: number;
  };
}

export interface TourJson { _doc?: string; shots: TourShotJson[] }

export interface TourShot {
  id: string;
  title: string;
  sub: string;
  kind: ShotKind;
  duration: number;
  ease: EaseName;
  path: CameraPath;
}

export const KINDS: ShotKind[] = ['aerial', 'orbit', 'street', 'lawn'];
const DEG = Math.PI / 180;

class TourError extends Error {}

/** Resolve the list to world-space paths (three.js: X east, Y up, Z south). Throws with the JSON path on bad data. */
export function resolveTour(json: TourJson, r: Pick<Resolver, 'ground' | 'place'> & Partial<Resolver>): TourShot[] {
  if (!json || !Array.isArray(json.shots) || !json.shots.length) throw new TourError('shots: at least one');
  const res = { object: () => null, sun: () => ({ sunrise: 0, sunset: 0 }), nyTime: () => 0, ...r } as Resolver;
  const ids = new Set<string>();
  return json.shots.map((j, i) => {
    const w = `shots[${i}]${j?.id ? ` (${j.id})` : ''}`;
    if (!j?.id || ids.has(j.id)) throw new TourError(`${w}: missing or duplicate id`);
    ids.add(j.id);
    if (!j.title) throw new TourError(`${w}: needs a title`);
    if (!KINDS.includes(j.kind)) throw new TourError(`${w}.kind: ${KINDS.join(' | ')}`);
    if (!(j.duration >= 6 && j.duration <= 16)) throw new TourError(`${w}.duration: 6..16 s`);
    const e = j.ease ?? 'inOutSine';
    if (!isEase(e)) throw new TourError(`${w}.ease: unknown easing "${e}"`);
    const fov0 = j.fov ?? 45;
    let keys: PathKey[];
    if (j.orbit) {
      const o = j.orbit;
      const [cx, cy] = o.center;
      const steps = Math.max(2, Math.ceil(Math.abs(o.to - o.from) / 10));
      keys = [];
      for (let k = 0; k <= steps; k++) {
        const f = k / steps, b = (o.from + (o.to - o.from) * f) * DEG;
        const rad = o.radius + ((o.radiusEnd ?? o.radius) - o.radius) * f;
        const z = o.z + ((o.zEnd ?? o.z) - o.z) * f;
        const x = cx + Math.sin(b) * rad, y = cy + Math.cos(b) * rad;
        keys.push({ t: f * j.duration, pos: [x, z, -y], look: [cx, o.lookZ, -cy], fov: fov0, roll: 0 });
      }
    } else {
      if (!Array.isArray(j.keys) || j.keys.length < 2) throw new TourError(`${w}: needs "orbit" or 2+ "keys"`);
      keys = j.keys.map((k, n) => ({
        t: (n / (j.keys!.length - 1)) * j.duration,
        pos: resolvePoint(k.pos, res, `${w}.keys[${n}].pos`),
        look: resolvePoint(k.look, res, `${w}.keys[${n}].look`),
        fov: k.fov ?? fov0, roll: 0,
      }));
    }
    return { id: j.id, title: j.title, sub: j.sub ?? '', kind: j.kind, duration: j.duration, ease: e, path: buildPath(keys, 'catmull', 'constant', j.duration) };
  });
}

/** floats per baked sample: position xyz, look xyz, fov */
export const STRIDE = 7;
/** baked samples per second (the player interpolates linearly between them) */
export const BAKE_HZ = 30;

/** samples a shot needs */
export const bakeLength = (shot: TourShot) => Math.ceil(shot.duration * BAKE_HZ) + 1;

/** Bake the eased pose of `shot` at BAKE_HZ into `out` (allocates per sample: call once per shot, not per frame). */
export function bakeShot(shot: TourShot, out: Float32Array): number {
  const n = bakeLength(shot);
  for (let i = 0; i < n; i++) {
    const t = Math.min(i / BAKE_HZ, shot.duration);
    const p = samplePath(shot.path, ease(shot.ease, t / shot.duration) * shot.duration);
    const o = i * STRIDE;
    out[o] = p.pos[0]; out[o + 1] = p.pos[1]; out[o + 2] = p.pos[2];
    out[o + 3] = p.look[0]; out[o + 4] = p.look[1]; out[o + 5] = p.look[2];
    out[o + 6] = p.fov;
  }
  return n;
}

/** The pose at shot time t (s) from a baked table, into `out` (length STRIDE). Allocation-free. */
export function poseAt(table: Float32Array, n: number, t: number, out: Float32Array | number[]) {
  const f = Math.min(Math.max(t * BAKE_HZ, 0), n - 1);
  const i = Math.min(Math.floor(f), n - 2), u = f - i;
  const a = i * STRIDE, b = a + STRIDE;
  for (let k = 0; k < STRIDE; k++) out[k] = table[a + k] + (table[b + k] - table[a + k]) * u;
}

/** A few points along the shot (three.js world), for streaming ahead of it. */
export function shotFocus(shot: TourShot, count = 5): Vec3[] {
  const pts: Vec3[] = [];
  for (let i = 0; i < count; i++) pts.push(samplePath(shot.path, (i / (count - 1)) * shot.duration).pos);
  return pts;
}

export { TourError };
