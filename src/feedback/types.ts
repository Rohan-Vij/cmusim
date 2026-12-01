/**
 * Feedback tags: what the user pinned, where they stood, and what they said about it.
 * Local frame everywhere unless a field says `three`: x = east, y = north, z = up (m, NAVD88 − elevOffset).
 * The on-disk format (data/feedback/feedback.jsonl) is one JSON object per line: `{op: 'save', ...FeedbackTag}`,
 * `{op: 'delete', id, time}` or `{op: 'resolve', id, time, note?, commit?}`; later lines win (see foldLines()).
 */

export type XYZ = [number, number, number];

/** Who most likely fixes an issue on this kind of thing (the triage skill groups by it). */
export type Owner = 'landscape-spec' | 'hero-model' | 'procedural-pipeline' | 'renderer';

interface PickBase {
  /** suggested fixer; the comment can still say it is a rendering problem */
  owner: Owner;
  /** one-line human summary (panel, comment box) */
  label: string;
  /** three.js object name that was hit and its material name */
  mesh?: string;
  material?: string;
  instanceId?: number;
  faceIndex?: number;
  /** landscape area (data/landscape/<area>.json) whose boundary contains the hit point, if any */
  area?: string | null;
}

export interface BuildingPick extends PickBase {
  kind: 'building';
  osm: string;
  name: string;
  type: string;
  part: {
    id: string; kind: string; heightSource: string; height: number; top: number; bottom: number;
    roofShape: string; roofSource: string; lidarHeight?: number; delta?: number;
  } | null;
  flags: string[];
}

export interface HeroPick extends PickBase {
  kind: 'hero';
  osm: string;
  name: string;
  slug: string | null;
  glb: string | null;
  /** 0 = full detail, 1 = the far shell (shadow-proxy geometry) */
  lod: 0 | 1;
  /** source glb node and material of the hit triangle (LOD0 merged meshes keep a per-triangle table) */
  node: string | null;
  nodeMaterial: string | null;
}

export type LandscapeGroup = 'object' | 'line' | 'steps' | 'ramp' | 'handrail' | 'marking' | 'crosswalk' | 'curb' |
  'fixture' | 'surface' | 'plants';

export interface LandscapePick extends PickBase {
  kind: 'landscape';
  group: LandscapeGroup;
  /** 'spec' = data/landscape/<area>.json (id is `<area>:<name>`), 'streets' = OSM streetscape (public/data/streets.json) */
  source: 'spec' | 'streets';
  specId: string | null;
  /** object / line / surface type (lamp, light_post_tall, curb, hedge, brick ...) */
  type: string | null;
  /** index into the source array (streets.json entries have no id) */
  index?: number;
  /** 'exact' = from the instance id map; 'nearest' = nearest feature to the hit point (matchDistance m) */
  match: 'exact' | 'nearest';
  matchDistance?: number;
}

export interface TreePick extends PickBase {
  kind: 'tree';
  treeId: string;
  species: string | null;
  treeKind?: string;
  h?: number;
  r?: number;
  match: 'exact' | 'nearest';
}

export interface TerrainPick extends PickBase {
  kind: 'terrain';
  groundClass: string;
  /** landscape surface polygon under the point, if any */
  surface: { specId: string; type: string } | null;
  /** spec steps / ramp whose footprint holds the point (the lidar surface may hide the modelled flight) */
  structure?: { specId: string; type: 'steps' | 'ramp' } | null;
}

export interface BridgePick extends PickBase {
  kind: 'bridge';
  deck: string;
  name: string;
  bridgeKind?: string;
}

export interface SkyPick extends PickBase {
  kind: 'sky';
  heading: number;
  pitch: number;
  sunElevation: number;
  weather: string;
  cloudCover: number;
}

export interface OtherPick extends PickBase {
  kind: 'other';
}

export type PickIdentity = BuildingPick | HeroPick | LandscapePick | TreePick | TerrainPick | BridgePick | SkyPick | OtherPick;

export interface CameraPose {
  /** local frame camera position */
  local: XYZ;
  /** three.js camera position */
  three: XYZ;
  heading: number;
  pitch: number;
  fov: number;
  fly: boolean;
  /** metres above the terrain (camera feet), only when flying */
  alt: number | null;
}

export interface FeedbackTag {
  id: string;
  /** ISO time the tag was created / last edited */
  time: string;
  updated?: string;
  comment: string;
  pick: PickIdentity;
  /** hit point; null for the sky */
  position: { three: XYZ; local: XYZ; elevNAVD88: number; distance: number } | null;
  /** bounds of the highlighted thing in the local frame */
  box: { min: XYZ; max: XYZ } | null;
  camera: CameraPose;
  /** reload this to stand where the tag was made: ?x=&y=&heading=&pitch=&alt=&time=&date=&weather=&quality= */
  url: string;
  quality: string;
  sim: { time: string; date: string; weather: string; live: boolean };
  /** data:image/jpeg in the browser; `thumbs/<id>.jpg` (next to the jsonl) once written by the dev server */
  thumbnail: string | null;
  app: { viewport: [number, number]; userAgent: string; build: string };
  /** set by the triage loop: 'fixed' after an `op: 'resolve'` line */
  status?: 'open' | 'fixed';
  resolution?: { time: string; note?: string; commit?: string };
  /** false until the dev server stored it */
  synced?: boolean;
}

/** Fold JSONL records (oldest first) into the current tags. Shared by the dev server and the browser. */
export function foldLines(lines: Record<string, unknown>[]): FeedbackTag[] {
  const out = new Map<string, FeedbackTag>();
  for (const l of lines) {
    const id = typeof l.id === 'string' ? l.id : null;
    if (!id) continue;
    const op = (l.op as string | undefined) ?? 'save';
    if (op === 'delete') out.delete(id);
    else if (op === 'resolve') {
      const t = out.get(id);
      if (t) { t.status = 'fixed'; t.resolution = { time: String(l.time ?? ''), note: l.note as string | undefined, commit: l.commit as string | undefined }; }
    } else if (op === 'reopen') {
      const t = out.get(id);
      if (t) { t.status = 'open'; delete t.resolution; }
    } else {
      const { op: _op, ...tag } = l;
      void _op;
      const prev = out.get(id);
      out.set(id, { ...(tag as unknown as FeedbackTag), status: prev?.status ?? 'open', resolution: prev?.resolution });
    }
  }
  return [...out.values()];
}
