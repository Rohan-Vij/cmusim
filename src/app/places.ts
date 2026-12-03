/**
 * Named places (public/data/places.json, hand-authored): the default spawn, viewpoints for ?place=<name>
 * (also used by scripts/counts.mjs), and the ?bench camera-path segments.
 *
 * Local frame: x east, y north (m). heading = compass degrees (0 north, 90 east), pitch = degrees up,
 * alt = metres above the ground (implies fly). The values below are the fallback when the file is missing,
 * and match the historic spawn and bench paths, so numbers stay comparable.
 */
export type XY = [number, number];

export interface Viewpoint {
  x: number;
  y: number;
  heading?: number;
  pitch?: number;
  alt?: number;
  note?: string;
}

export type BenchSegmentDef =
  | { name: string; kind: 'walk'; path: XY[]; yaw: { base: number; amp: number; freq: number }; pitch: number }
  | { name: string; kind: 'orbit'; centre: XY; radius: number; height: number; startTurn: number };

export interface Places {
  spawn: Viewpoint;
  viewpoints: Record<string, Viewpoint>;
  bench: { segments: BenchSegmentDef[] };
}

export const FALLBACK_PLACES: Places = {
  spawn: { x: 224, y: -86, heading: 192, pitch: 12 },
  viewpoints: {
    forbes: { x: -6, y: -59, heading: 8, pitch: 7 },
    quad: { x: 97, y: 5, heading: 312, pitch: -2 },
    aerial: { x: 25, y: -215, heading: 0, pitch: -33, alt: 150 },
  },
  bench: {
    segments: [
      { name: 'tepper-quad', kind: 'walk', path: [[118, -14], [97, 5], [72, 26]], yaw: { base: 0, amp: 35, freq: 2 }, pitch: -2 },
      { name: 'forbes', kind: 'walk', path: [[-62, -59.5], [-31, -59.5], [20, -57], [92, -55], [112, -54.5]], yaw: { base: 18, amp: 10, freq: 3 }, pitch: 1 },
      { name: 'aerial-orbit', kind: 'orbit', centre: [25, 15], radius: 230, height: 150, startTurn: -0.25 },
    ],
  },
};

const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const validView = (v: unknown): v is Viewpoint => !!v && finite((v as Viewpoint).x) && finite((v as Viewpoint).y);

/** Fetch places.json (never throws: a missing or malformed file falls back field by field). */
export async function loadPlaces(): Promise<Places> {
  try {
    const r = await fetch(`${import.meta.env.BASE_URL}data/places.json`);
    if (!r.ok) return FALLBACK_PLACES;
    const p = (await r.json()) as Partial<Places>;
    const viewpoints: Record<string, Viewpoint> = { ...FALLBACK_PLACES.viewpoints };
    for (const [k, v] of Object.entries(p.viewpoints ?? {})) if (validView(v)) viewpoints[k.toLowerCase()] = v;
    const segs = (p.bench?.segments ?? []).filter((s) => s && typeof s.name === 'string' && (s.kind === 'walk' ? Array.isArray(s.path) && s.path.length >= 2 : s.kind === 'orbit'));
    return {
      spawn: validView(p.spawn) ? p.spawn : FALLBACK_PLACES.spawn,
      viewpoints,
      bench: { segments: segs.length ? segs : FALLBACK_PLACES.bench.segments },
    };
  } catch {
    return FALLBACK_PLACES;
  }
}

/**
 * The start pose for this load: ?place=<name> (case-insensitive) or the default spawn, then any explicit
 * ?x= / ?y= / ?heading= / ?pitch= / ?alt= on top. `pitch` is null when an explicit ?x without ?pitch is given
 * (keep the camera level, as before).
 */
export function resolveStart(places: Places, params: URLSearchParams) {
  const name = params.get('place')?.toLowerCase() ?? null;
  const place = name ? places.viewpoints[name] ?? null : null;
  if (name && !place) console.warn(`unknown place "${name}" (known: ${Object.keys(places.viewpoints).join(', ')})`);
  const base = place ?? places.spawn;
  const num = (k: string, d: number | undefined) => (params.has(k) ? Number(params.get(k)) : d);
  const explicitXY = params.has('x');
  const alt = num('alt', base.alt);
  const pitch = params.has('pitch') ? Number(params.get('pitch')) : explicitXY && !place ? null : base.pitch ?? null;
  return {
    name: place ? name : null,
    x: num('x', base.x)!,
    y: num('y', base.y)!,
    heading: num('heading', base.heading) ?? 0,
    pitch,
    alt: alt ?? null,
  };
}
