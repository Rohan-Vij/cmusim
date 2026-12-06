/**
 * Freight train on a track centre line: its own chunk (import('./train')), so nothing loads unless a train is
 * used. Today only the ?train debug view (src/train/debug.ts) imports it; the track (the CSX P&W Subdivision
 * through Junction Hollow and the Schenley Tunnel) will drive it with setLine() / setHead().
 *
 *   const { createTrain } = await import('./train');
 *   const train = await createTrain({ consist: 'manifest', line: points });   // points: [x, y, z] local, top of rail
 *   scene.add(train.root);
 *   train.setHead(s);           // front coupler face at s m along the line; the train trails toward smaller s
 *
 * Pose math: src/train/consist.ts (pure). Models: src/train/model.ts. Specs: src/train/specs.ts.
 */
import * as THREE from 'three';
import { TrackLine, poseConsist, consistLength, type Vec3, type VehiclePose } from './consist';
import { TrainModels, TrainVisual } from './model';
import { consistVehicles, POSE_OPTIONS, type ConsistEntry } from './specs';

export { TrackLine, poseConsist, consistLength, toThree, headingPitch } from './consist';
export type { Vec3, VehiclePose, TruckPose, CouplerPose, ConsistVehicle, VehicleGeometry, PoseOptions } from './consist';
export { TRAIN_STOCK, TRAIN_TYPES, trainType, consistEntries, consistVehicles, POSE_OPTIONS } from './specs';
export type { TrainTypeSpec, ConsistEntry } from './specs';
export { TrainModels, TrainVisual, trainMaterials } from './model';

let sharedModels: TrainModels | null = null;

export interface TrainOptions {
  /** a named consist from rollingStock.json ('short', 'manifest') or a list (default 'manifest') */
  consist?: string | ConsistEntry[];
  /** the track centre line: [x, y, z] local metres at top of rail, or a TrackLine */
  line?: Vec3[] | TrackLine;
  /** where the head starts (default: the whole train on the line, its head at the line's far end) */
  head?: number;
  models?: TrainModels;
}

export class Train {
  readonly root: THREE.Group;
  readonly vehicles: ReturnType<typeof consistVehicles>;
  readonly visual: TrainVisual;
  /** over the end couplers on straight track (m) */
  readonly length: number;
  line: TrackLine | null = null;
  head = 0;
  poses: VehiclePose[] = [];

  constructor(vehicles: ReturnType<typeof consistVehicles>, visual: TrainVisual) {
    this.vehicles = vehicles;
    this.visual = visual;
    this.root = visual.root;
    this.length = consistLength(vehicles);
  }

  setLine(line: Vec3[] | TrackLine) {
    this.line = line instanceof TrackLine ? line : new TrackLine(line);
    this.setHead(this.head);
  }

  /** Put the head (leading coupler face) at distance s along the line and pose every vehicle. */
  setHead(s: number) {
    this.head = s;
    if (!this.line) return;
    this.poses = poseConsist(this.line, this.vehicles, s, POSE_OPTIONS);
    this.visual.setPoses(this.poses);
  }

  dispose() {
    this.visual.dispose();
  }
}

/** Load the consist's models (once per type, shared) and build a Train. */
export async function createTrain(opts: TrainOptions = {}): Promise<Train> {
  const vehicles = consistVehicles(opts.consist ?? 'manifest');
  const models = opts.models ?? (sharedModels ??= new TrainModels());
  performance.mark('cm:train:start');
  const assets = await models.loadAll(vehicles.map((v) => v.spec.id));
  const visual = new TrainVisual(vehicles, assets);
  const train = new Train(vehicles, visual);
  if (opts.line) {
    train.line = opts.line instanceof TrackLine ? opts.line : new TrackLine(opts.line);
    train.setHead(opts.head ?? train.line.length);
  }
  performance.measure('cm:train', 'cm:train:start');
  return train;
}
