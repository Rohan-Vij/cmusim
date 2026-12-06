/**
 * The freight train on the real line: the 'manifest' consist on the P&W Subdivision's main track
 * (public/data/railway.json, src/railway.ts), on a loop. It comes up Junction Hollow from the south edge of the map,
 * under Schenley Drive and Forbes Avenue, over the Boundary Street crossing and into the Schenley Tunnel; after a
 * pause it comes back out of the tunnel and runs south off the map; another pause, and round again.
 *
 * The clock is the wall clock (Date.now), so everyone sees the train in the same place. Both ends hide the train
 * in the train's own shader (src/train/model.ts TRAIN_CLIP): past the track's end at the map edge it isn't drawn,
 * and in the bore it darkens as the lining does and isn't drawn past the bore's end (the lamps stay lit). Far from
 * the camera it is posed only now and then and not drawn.
 *
 * Own chunk (with src/train/*): main.ts imports it after load, not under ?cinematic (whose time is virtual) or
 * ?notrain. For scripts: window.cmusim.trainLine = { train, at(t), state(), freeze(t | null) }, and
 * ?traint=<s> freezes the loop that many seconds into its cycle.
 */
import * as THREE from 'three';
import { createTrain, TrackLine, type Train, type Vec3 } from './index';
import { TRAIN_CLIP } from './model';

/** what this needs of src/railway.ts's data (type-only: the railway chunk stays separate) */
interface LineData {
  railH: number;
  tracks: { id: string; pts: [number, number, number][]; tunnel?: number }[];
  portal?: { track: string; x: number; y: number; z: number; dir: [number, number]; depth: number };
}
interface LineApi {
  scene: THREE.Scene;
  camera: THREE.Camera;
  [k: string]: unknown;
}

export const TRAIN_LINE = {
  /** m/s: 15 mph, a branch-line freight through the hollow */
  speed: 15 * 0.44704,
  /** s between runs (the train in the tunnel, or gone south) */
  pause: 45,
  /** m: past this from the camera, posed only every `farEvery` frames and not drawn */
  near: 900,
  farEvery: 30,
};

export interface TrainLineState { phase: 'north' | 'tunnel' | 'south' | 'gone'; head: number; t: number; cycle: number }

export async function runTrainLine(api: LineApi, data: LineData | null, params = new URLSearchParams(location.search)) {
  const main = data?.tracks.find((t) => t.id === 'main');
  const portal = data?.portal;
  if (!data || !main || !portal || main.pts.length < 2) return null;
  // the track's points run from inside the bore (portal at s = `tunnel`) to the map edge; top of rail = z + railH
  const top: Vec3[] = main.pts.map(([x, y, z]) => [x, y, z + data.railH]);
  const toTunnel = new TrackLine([...top].reverse());   // northbound: map edge -> the bore's end
  const fromTunnel = new TrackLine(top);                // southbound
  const train: Train = await createTrain({ consist: 'manifest', line: toTunnel, head: 0 });
  train.root.name = 'train:line';
  api.scene.add(train.root);

  // the cut-offs (three.js ground coords: x, -y)
  const n = top.length, e = top[n - 1], e0 = top[n - 2];
  const el = Math.hypot(e[0] - e0[0], e[1] - e0[1]) || 1;
  TRAIN_CLIP.uTrClip.value.set(e[0], -e[1], (e[0] - e0[0]) / el, -(e[1] - e0[1]) / el);
  TRAIN_CLIP.uTrBore.value.set(portal.x, -portal.y, portal.dir[0], -portal.dir[1]);
  TRAIN_CLIP.uTrBoreLen.value = portal.depth;

  const L = toTunnel.length;
  /** a run: from all of it past the map edge to all of it past the bore's end (or back) */
  const run = (L + train.length + 5) / TRAIN_LINE.speed;
  const cycle = 2 * (run + TRAIN_LINE.pause);
  let frozen: number | null = params.has('traint') ? Number(params.get('traint')) : null;

  const at = (t: number): TrainLineState => {
    t = ((t % cycle) + cycle) % cycle;
    if (t < run) return { phase: 'north', head: t * TRAIN_LINE.speed, t, cycle };
    if (t < run + TRAIN_LINE.pause) return { phase: 'tunnel', head: 0, t, cycle };
    if (t < 2 * run + TRAIN_LINE.pause) return { phase: 'south', head: (t - run - TRAIN_LINE.pause) * TRAIN_LINE.speed, t, cycle };
    return { phase: 'gone', head: 0, t, cycle };
  };

  const cam = new THREE.Vector3();
  let state = at(0), frame = 0, far = false;
  /** the camera's ground distance (m) to the nearer end of the train */
  const distance = () => {
    const p = train.poses;
    if (!p.length) return Infinity;
    api.camera.getWorldPosition(cam);
    const d = (v: Vec3) => Math.hypot(v[0] - cam.x, -v[1] - cam.z);
    return Math.min(d(p[0].position), d(p[p.length - 1].position), d(p[p.length >> 1].position));
  };
  const tick = () => {
    requestAnimationFrame(tick);
    state = at(frozen ?? Date.now() / 1000);
    const running = state.phase === 'north' || state.phase === 'south';
    if (!running) { train.root.visible = false; return; }
    if (far && frame++ % TRAIN_LINE.farEvery !== 0) return;
    const line = state.phase === 'north' ? toTunnel : fromTunnel;
    if (train.line !== line) train.line = line;
    train.setHead(state.head);
    far = distance() > TRAIN_LINE.near;
    train.root.visible = !far;
  };
  requestAnimationFrame(tick);

  const handle = {
    train,
    at,
    state: () => state,
    /** hold the loop at t s into its cycle (null: back to the clock) */
    freeze: (t: number | null) => { frozen = t; far = false; },
    run, cycle,
  };
  (api as Record<string, unknown>).trainLine = handle;
  return handle;
}
