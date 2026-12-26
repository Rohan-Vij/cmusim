// Types for the pipeline outputs in public/data and small loaders.
// Local frame: x = east, y = north, z = up (metres). three.js: (x, z, -y).

export type HeightSource = 'override' | 'osm_height' | 'osm_levels' | 'lidar' | 'default';
export type XY = [number, number];
export type XYZ = [number, number, number];

export interface RoofFace { ring: XYZ[]; holes: XYZ[][] }

export interface Part {
  id: string;
  kind: 'part' | 'outline' | 'auto';
  outer: XY[];
  holes: XY[][];
  wallTop: number[];
  holeTop: number[][];
  bottom: number;
  roofShape: string;
  roofFaces: RoofFace[];
  height: number;
  minHeight: number;
  top: number;
  heightSource: HeightSource;
  roofSource: string;
  roofHeight: number;
  colour: string;
  roofColour: string;
  area: number;
  lidarHeight?: number;
  lidarPoints?: number;
  delta?: number;
  level?: number;
}

export interface Building {
  id: string;
  name: string;
  type: string;
  parts: Part[];
  groundMin: number;
  flags: string[];
  model?: string;
  modelNote?: string;
}

export interface Meta {
  origin: { lat: number; lon: number };
  elevOffset: number;
  /** largest distance from the origin to an AOI edge (m) */
  halfSize: number;
  /** the AOI rectangle in local metres (centre and half-extents); absent in data from before the map expansion */
  aoi?: { center: [number, number]; half: [number, number] };
  lidar: string;
  terrain: {
    file: string; nx: number; ny: number; cell: number; x0: number; y0: number; min: number; max: number; source: string;
    /** absent: little-endian Float32 [ny][nx]. 'u16-delta': Uint16 row deltas of round((h - offset) / scale) */
    encoding?: 'u16-delta';
    scale?: number;
    offset?: number;
  };
}

/** Ground-cover polygon painted into the terrain's class map (OSM classes or landscape surface types). */
export interface GroundFeature {
  cls: string;
  rings: XY[][];
  /** paving/joint orientation, degrees CCW from east */
  angle?: number;
  pattern?: string;
  unit?: [number, number];
  colour?: string;
  stripes?: number;
  /** paint it last, and only where it lies whole on these classes (a patch in the asphalt: src/landscape/wear.ts) */
  onto?: string[];
}

export type TreeForm = 'round' | 'oval' | 'columnar' | 'vase' | 'weeping' | 'conifer' | 'ornamental' | 'spreading';

export interface Tree {
  id: string; x: number; y: number; h: number; r: number;
  kind: 'deciduous' | 'conifer' | 'ornamental';
  species?: string | null;
  form?: TreeForm;
  /** string lights (read by src/landscape/trees.ts); null takes them off */
  lights?: { style?: 'wrap' | 'canopy'; colour?: string; density?: number } | null;
}

export interface Surface {
  id: string; type: string; rings: XY[][];
  pattern?: string; unit?: [number, number]; angle?: number; colour?: string; stripes?: number;
  /** plant scatter (planting / mulch / flower_bed / groundcover / meadow) */
  density?: number; mix?: Record<string, number>; seed?: number;
}
export interface LandLine {
  id: string; type: string; path: XY[]; height: number; width: number; closed: boolean;
  colour?: string; material?: string; cap?: boolean;
  /** retaining_wall: absolute local z of its level top (else `height` over the highest ground along it) */
  top?: number;
}
export type Handrails = 'left' | 'right' | 'both' | 'center' | 'all';
export interface Steps {
  id: string; bottom: XY[]; top: XY[]; risers: number; zBottom?: number; zTop?: number; material: string;
  landings?: { after: number; depth: number }[]; handrails?: Handrails; cheeks?: boolean;
}
export interface Ramp {
  id: string; bottom: XY[]; top: XY[]; zBottom?: number; zTop?: number; material: string;
  handrails?: Handrails; curbs?: boolean;
}
export interface Marking {
  id?: string; path: XY[];
  /** hatch / fill: a closed polygon or a `band` along the path; kerb: paint on the kerb (roadway left of the path);
   *  bike / sharrow / arrow: a symbol from path[0] (tail) to path[1] (tip) (src/landscape/streets.ts) */
  style: 'solid' | 'dashed' | 'double' | 'double_dashed' | 'dotted' | 'hatch' | 'fill' | 'kerb' | 'bike' | 'sharrow' | 'arrow';
  colour: 'white' | 'yellow' | 'blue' | 'red' | 'green';
  width: number; dash?: [number, number];
  /** hatch / fill: width of the strip centred on an open path (m) */
  band?: number;
  /** hatch: stripe pitch (m) and angle to the path / polygon axis (deg); outline false = stripes only */
  spacing?: number; angle?: number; outline?: boolean;
  arrow?: 'straight' | 'left' | 'right' | 'straight_left' | 'straight_right' | 'left_right';
}
export interface Crosswalk { id?: string; a: XY; b: XY; width: number; style: 'zebra' | 'ladder' | 'lines' }
/** lamp head other than the plain form of its type */
export type LampHead = 'bell' | 'cylinder';

export interface LandObject {
  id: string; type: string; x: number; y: number; heading: number;
  size?: [number, number, number]; rows?: number; count?: number; length?: number; height?: number; colour?: string;
  /** traffic_signal: false = the mast arm carries no street-name blade */
  blade?: boolean;
  /** flagpole cloth (src/landscape/flags.ts): 'us' (default) | 'none' | '#rrggbb' plain colour; size = [fly, 0, hoist] m */
  flag?: string;
  /** utility_pole: false = a bare pole without the cobra-head street light */
  light?: boolean;
  /** lamp: 'cylinder', light_post_tall: 'bell'; without one, the place decides (headOf in src/landscape/objects.ts) */
  head?: LampHead;
  /** statue: the figure's pose (default standing) */
  pose?: 'standing' | 'seated';
  /** statue: dressed stone die (default) or a rough granite boulder */
  pedestal?: 'block' | 'rock';
}

/** Painted lettering flat on the ground (spec `ground_text`; drawn from font glyphs by src/render/groundText.ts). */
export interface GroundText {
  id: string; text: string; x: number; y: number;
  /** compass direction the tops of the letters point (the text reads toward heading + 90) */
  heading: number;
  /** cap height of a full-size line (m) */
  height: number;
  font: 'sans' | 'sans-bold' | 'serif' | 'condensed' | 'mono' | 'block' | 'condensed-bold' | 'slab' | 'roman' | 'athletic';
  colour: string;
  opacity?: number;
  /** the widest line is stretched or condensed to this width (m) */
  width?: number;
  /** extra letter spacing (em) */
  tracking?: number;
  align?: 'left' | 'center' | 'right';
  /** line pitch in cap heights */
  lineGap?: number;
  outline?: string;
  outlineWidth?: number;
  area?: string;
}

export interface Landscape {
  surfaces: Surface[];
  lines: LandLine[];
  steps: Steps[];
  ramps: Ramp[];
  markings: Marking[];
  crosswalks: Crosswalk[];
  objects: LandObject[];
  groundText?: GroundText[];
  areas: { area: string; title: string; boundary: XY[] }[];
}

/** Automatic streetscape from OSM (pipeline/build_ground.py). Curbs: roadway on the left of the path. */
export interface Streets {
  roads: { id: number; name: string; cls: string; width: number; lanes: [number, number]; path: XY[] }[];
  markings: Marking[];
  crosswalks: Crosswalk[];
  /** closed loops, kerb drops and lawn-backed stretches (arc lengths in m) from pipeline/build_ground.py; see CurbRun in src/landscape/streets.ts */
  curbs: { path: XY[]; closed?: boolean; drops?: [number, number, string][]; soft?: [number, number][] }[];
  fixtures: { type: 'manhole' | 'drain'; x: number; y: number; heading: number }[];
}

const EMPTY_LANDSCAPE: Landscape = { surfaces: [], lines: [], steps: [], ramps: [], markings: [], crosswalks: [], objects: [], areas: [] };
const EMPTY_STREETS: Streets = { roads: [], markings: [], crosswalks: [], curbs: [], fixtures: [] };

import type { BridgeDeck } from './bridges';
import { cloudNoiseData } from './atmosphere/noise';

const base = import.meta.env.BASE_URL;
/** terrain file the pipeline writes; fetched speculatively alongside meta.json, then checked against meta.terrain.file */
const TERRAIN_DEFAULT = 'terrain.u16d.bin';

async function json<T>(path: string): Promise<T> {
  const r = await fetch(`${base}${path}`);
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status} (run \`npm run data\`)`);
  return r.json() as Promise<T>;
}

async function bin(file: string): Promise<ArrayBuffer> {
  const r = await fetch(`${base}data/${file}`);
  if (!r.ok) throw new Error(`data/${file}: HTTP ${r.status} (run \`npm run data\`)`);
  return r.arrayBuffer();
}

/**
 * Terrain heights as Float32 [ny][nx]. 'u16-delta' (pipeline/build_terrain.py, scripts/quantize-terrain.mjs):
 * each row is Uint16 deltas of q = round((h - offset) / scale); a per-row prefix sum with 16-bit wrap gives q back.
 */
export function decodeTerrain(buf: ArrayBuffer, t: Meta['terrain']): Float32Array {
  const n = t.nx * t.ny;
  if (t.encoding === 'u16-delta') {
    if (buf.byteLength !== n * 2) throw new Error(`data/${t.file}: ${buf.byteLength} bytes, expected ${n * 2} (${t.nx}x${t.ny} u16)`);
    const d = new Uint16Array(buf), out = new Float32Array(n);
    const scale = t.scale ?? 0.01, offset = t.offset ?? t.min;
    for (let j = 0; j < t.ny; j++) {
      let q = 0;
      for (let i = 0, k = j * t.nx; i < t.nx; i++, k++) { q = (q + d[k]) & 0xffff; out[k] = offset + q * scale; }
    }
    return out;
  }
  if (t.encoding) throw new Error(`data/${t.file}: unknown terrain encoding "${t.encoding}"`);
  if (buf.byteLength !== n * 4) throw new Error(`data/${t.file}: ${buf.byteLength} bytes, expected ${n * 4} (${t.nx}x${t.ny} f32)`);
  return new Float32Array(buf);
}

async function fetchWave() {
  performance.mark('cm:data-start');
  // One wave: every file starts now. The terrain is requested by its default name before meta.json says what it is.
  const metaP = json<Meta>('data/meta.json');
  const terrainGuess = bin(TERRAIN_DEFAULT);
  terrainGuess.catch(() => {}); // a miss is handled below, once meta.json names the real file
  const [meta, buildings, ground, trees, landscape, streets, bridges] = await Promise.all([
    metaP,
    json<{ buildings: Building[] }>('data/buildings.json'),
    json<{ features: GroundFeature[] }>('data/ground.json'),
    json<{ trees: Tree[] }>('data/trees.json').catch(() => ({ trees: [] as Tree[] })),
    json<Partial<Landscape>>('data/landscape.json').catch(() => ({})),
    json<Partial<Streets>>('data/streets.json').catch(() => ({})),
    json<{ bridges: BridgeDeck[] }>('data/bridges.json').catch(() => ({ bridges: [] as BridgeDeck[] })),
  ]);
  const buf = meta.terrain.file === TERRAIN_DEFAULT ? await terrainGuess : await bin(meta.terrain.file);
  const t0 = performance.now();
  const heights = decodeTerrain(buf, meta.terrain);
  performance.measure('cm:terrain-decode', { start: t0, end: performance.now() });
  performance.measure('cm:data', 'cm:data-start');
  return {
    meta, buildings: buildings.buildings, ground: ground.features, heights, trees: trees.trees,
    landscape: { ...EMPTY_LANDSCAPE, ...landscape } as Landscape,
    streets: { ...EMPTY_STREETS, ...streets } as Streets,
    bridges: bridges.bridges,
  };
}

export type LoadedData = Awaited<ReturnType<typeof fetchWave>>;
let wave: Promise<LoadedData> | null = null;

/** Start fetching every data file (at most once; later calls return the same promise). */
export function prefetchAll(): Promise<LoadedData> {
  wave ??= fetchWave();
  return wave;
}

export async function loadAll(): Promise<LoadedData> {
  return prefetchAll();
}

// Kick off the downloads and the cloud-noise worker as soon as this module is evaluated (before main() runs).
prefetchAll().catch(() => {}); // errors surface through loadAll()
cloudNoiseData();
