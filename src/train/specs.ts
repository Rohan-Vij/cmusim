/**
 * Freight train equipment specs, from src/train/rollingStock.json (which blender/train/build_train.py also
 * reads, so the glbs and the pose math share one set of numbers; sources in blender/train/NOTES.md).
 *
 * Pure (imports only JSON): the Node tests in src/train/tests/ load it directly.
 */
import stockJson from './rollingStock.json' with { type: 'json' };
import type { ConsistVehicle, VehicleGeometry } from './consist';

export interface TrainTypeSpec extends VehicleGeometry {
  id: string;
  kind: 'locomotive' | 'car';
  name: string;
  /** file name under public/models/train/ */
  glb: string;
  width: number;
  height: number;
  /** reporting mark painted with the number (CSX on the locomotives, CSXT / TILX on the cars) */
  reporting: string;
  /** road numbers: the glb's MARKS_<k> node k carries numbers[k] */
  numbers: string[];
}

/** one vehicle of a consist: a type, which MARKS_<k> variant to show, and whether it runs backward */
export interface ConsistEntry {
  type: string;
  number?: number;
  reversed?: boolean;
}

export const TRAIN_STOCK = stockJson as unknown as {
  gauge: number;
  couplerHeight: number;
  couplerReach: number;
  types: TrainTypeSpec[];
  consists: Record<string, ConsistEntry[]>;
};

export const TRAIN_TYPES: TrainTypeSpec[] = TRAIN_STOCK.types;

export function trainType(id: string): TrainTypeSpec {
  const t = TRAIN_TYPES.find((x) => x.id === id);
  if (!t) throw new Error(`unknown train vehicle type '${id}'`);
  return t;
}

/** A named consist from rollingStock.json ('short', 'manifest') or an explicit list. */
export function consistEntries(c: string | ConsistEntry[]): ConsistEntry[] {
  if (Array.isArray(c)) return c;
  const e = TRAIN_STOCK.consists[c];
  if (!e) throw new Error(`unknown consist '${c}' (have ${Object.keys(TRAIN_STOCK.consists).join(', ')})`);
  return e;
}

/** The pose-math view of a consist (src/train/consist.ts poseConsist). */
export function consistVehicles(c: string | ConsistEntry[]): (ConsistVehicle & { spec: TrainTypeSpec; number: number })[] {
  return consistEntries(c).map((e) => ({ spec: trainType(e.type), reversed: !!e.reversed, number: e.number ?? 0 }));
}

/** pose options from the shared numbers (coupler reach and height) */
export const POSE_OPTIONS = { couplerReach: TRAIN_STOCK.couplerReach, couplerHeight: TRAIN_STOCK.couplerHeight };
