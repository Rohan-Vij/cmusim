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

export interface GroundFeature { cls: string; rings: XY[][] }

export interface Tree { id: string; x: number; y: number; h: number; r: number; kind: 'deciduous' | 'conifer' | 'ornamental'; species?: string }

export interface Landscape {
  surfaces: { id: string; type: string; rings: XY[][] }[];
  lines: { id: string; type: string; path: XY[]; height: number; width: number; closed: boolean }[];
  steps: { id: string; bottom: XY[]; top: XY[]; risers: number; zBottom?: number; zTop?: number; material: string }[];
  objects: { id: string; type: string; x: number; y: number; heading: number }[];
  areas: { area: string; title: string; boundary: XY[] }[];
}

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
  const [r, trees, landscape] = await Promise.all([
    fetch(`${base}data/${meta.terrain.file}`),
    json<{ trees: Tree[] }>('data/trees.json').catch(() => ({ trees: [] as Tree[] })),
    json<Landscape>('data/landscape.json').catch(
      () => ({ surfaces: [], lines: [], steps: [], objects: [], areas: [] }) as Landscape),
  ]);
  const heights = new Float32Array(await r.arrayBuffer());
  return { meta, buildings: buildings.buildings, ground: ground.features, heights, trees: trees.trees, landscape };
}
