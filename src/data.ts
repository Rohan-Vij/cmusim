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
  halfSize: number;
  lidar: string;
  terrain: { file: string; nx: number; ny: number; cell: number; x0: number; y0: number; min: number; max: number; source: string };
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
}

export type TreeForm = 'round' | 'oval' | 'columnar' | 'vase' | 'weeping' | 'conifer' | 'ornamental' | 'spreading';

export interface Tree {
  id: string; x: number; y: number; h: number; r: number;
  kind: 'deciduous' | 'conifer' | 'ornamental';
  species?: string | null;
  form?: TreeForm;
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
  style: 'solid' | 'dashed' | 'double' | 'double_dashed' | 'dotted';
  colour: 'white' | 'yellow' | 'blue' | 'red' | 'green';
  width: number; dash?: [number, number];
}
export interface Crosswalk { id?: string; a: XY; b: XY; width: number; style: 'zebra' | 'ladder' | 'lines' }
export interface LandObject {
  id: string; type: string; x: number; y: number; heading: number;
  size?: [number, number, number]; rows?: number; count?: number; length?: number; height?: number; colour?: string;
}

export interface Landscape {
  surfaces: Surface[];
  lines: LandLine[];
  steps: Steps[];
  ramps: Ramp[];
  markings: Marking[];
  crosswalks: Crosswalk[];
  objects: LandObject[];
  areas: { area: string; title: string; boundary: XY[] }[];
}

/** Automatic streetscape from OSM (pipeline/build_ground.py). Curbs: roadway on the left of the path. */
export interface Streets {
  roads: { id: number; name: string; cls: string; width: number; lanes: [number, number]; path: XY[] }[];
  markings: Marking[];
  crosswalks: Crosswalk[];
  curbs: { path: XY[] }[];
  fixtures: { type: 'manhole' | 'drain'; x: number; y: number; heading: number }[];
}

const EMPTY_LANDSCAPE: Landscape = { surfaces: [], lines: [], steps: [], ramps: [], markings: [], crosswalks: [], objects: [], areas: [] };
const EMPTY_STREETS: Streets = { roads: [], markings: [], crosswalks: [], curbs: [], fixtures: [] };

import type { BridgeDeck } from './bridges';

const base = import.meta.env.BASE_URL;

async function json<T>(path: string): Promise<T> {
  const r = await fetch(`${base}${path}`);
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status} (run \`npm run data\`)`);
  return r.json() as Promise<T>;
}

export async function loadAll() {
  const [meta, buildings, ground] = await Promise.all([
    json<Meta>('data/meta.json'),
    json<{ buildings: Building[] }>('data/buildings.json'),
    json<{ features: GroundFeature[] }>('data/ground.json'),
  ]);
  const [r, trees, landscape, streets, bridges] = await Promise.all([
    fetch(`${base}data/${meta.terrain.file}`),
    json<{ trees: Tree[] }>('data/trees.json').catch(() => ({ trees: [] as Tree[] })),
    json<Partial<Landscape>>('data/landscape.json').catch(() => ({})),
    json<Partial<Streets>>('data/streets.json').catch(() => ({})),
    json<{ bridges: BridgeDeck[] }>('data/bridges.json').catch(() => ({ bridges: [] as BridgeDeck[] })),
  ]);
  const heights = new Float32Array(await r.arrayBuffer());
  return {
    meta, buildings: buildings.buildings, ground: ground.features, heights, trees: trees.trees,
    landscape: { ...EMPTY_LANDSCAPE, ...landscape } as Landscape,
    streets: { ...EMPTY_STREETS, ...streets } as Streets,
    bridges: bridges.bridges,
  };
}
