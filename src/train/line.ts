/**
 * The freight train on the real line: the 'manifest' consist on the P&W Subdivision's main track
 * (public/data/railway.json, src/railway.ts), on a loop. It comes up Junction Hollow from the south edge of the map,
 * under Schenley Drive and Forbes Avenue, over the Boundary Street crossing and through the Schenley Tunnel to the
 * north edge of the map; after a pause it comes back down the tunnel and runs south off the map; another pause, and
 * round again.
 *
 * The clock is the wall clock (Date.now), so everyone sees the train in the same place. Both ends hide the train
 * in the train's own shader (src/train/model.ts TRAIN_CLIP): past either end of the track (both at the map edge,
 * the north one at the end of the tunnel's bore) it isn't drawn, and past the portal face it darkens as the bore's
 * lining does (the lamps stay lit). Far from the camera it is posed only now and then and not drawn.
 *
 * Collision: one upright box per car (src/physics/boxes.ts, on the player's CharacterWorld): the cars push the player
 * aside, can be stood on (and carry whoever stands on top along) and stop rays (the web-swing and zip, the camera).
 * Only while the train runs and is near; between runs there are none.
 *
 * Own chunk (with src/train/*): main.ts imports it after load, not under ?cinematic (whose time is virtual) or
 * ?notrain. For scripts: window.cmusim.trainLine = { train, at(t), state(), freeze(t | null), map }, and
 * ?traint=<s> freezes the loop that many seconds into its cycle.
 */
import * as THREE from 'three';
import { createTrain, TrackLine, type Train, type Vec3 } from './index';
import { TRAIN_CLIP } from './model';
import { MovingBoxes } from '../physics/boxes';

/** what this needs of src/railway.ts's data (type-only: the railway chunk stays separate) */
interface LineData {
  railH: number;
  tracks: { id: string; pts: [number, number, number][]; tunnel?: number }[];
  portal?: { track: string; x: number; y: number; z: number; dir: [number, number] };
}
interface LineApi {
  scene: THREE.Scene;
  camera: THREE.Camera;
  pipeline?: { compileLate(o: THREE.Object3D): Promise<unknown> };
  player?: { ready?: Promise<{ world: { boxes: MovingBoxes | null } } | unknown> };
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
  // the track's points run from the north map edge (the end of the bore; the portal at s = `tunnel`) to the south
  // map edge; top of rail = z + railH
  const top: Vec3[] = main.pts.map(([x, y, z]) => [x, y, z + data.railH]);
  const toTunnel = new TrackLine([...top].reverse());   // northbound: south map edge -> through the bore -> north edge
  const fromTunnel = new TrackLine(top);                // southbound
  const train: Train = await createTrain({ consist: 'manifest', line: toTunnel, head: 0 });
  train.root.name = 'train:line';
  await api.pipeline?.compileLate(train.root).catch(() => { /* then on its first draw */ }); // (drawn uncompiled it froze the page for seconds)
  api.scene.add(train.root);

  // the cut-offs (three.js ground coords: x, -y)
  const n = top.length, e = top[n - 1], e0 = top[n - 2];
  const el = Math.hypot(e[0] - e0[0], e[1] - e0[1]) || 1;
  const nE = top[0], nE0 = top[1];
  const nl = Math.hypot(nE[0] - nE0[0], nE[1] - nE0[1]) || 1;
  TRAIN_CLIP.uTrClip.value.set(e[0], -e[1], (e[0] - e0[0]) / el, -(e[1] - e0[1]) / el);
  TRAIN_CLIP.uTrClipN.value.set(nE[0], -nE[1], (nE[0] - nE0[0]) / nl, -(nE[1] - nE0[1]) / nl);
  TRAIN_CLIP.uTrBore.value.set(portal.x, -portal.y, portal.dir[0], -portal.dir[1]);

  const L = toTunnel.length;
  /** a run: from all of it past the south map edge to all of it past the north one at the bore's end (or back) */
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

  // collision: a box per car over its body (above the trucks' axles, up to its roof), in three.js coordinates
  const boxes = new MovingBoxes();
  void api.player?.ready?.then((m) => {
    const w = (m as { world?: { boxes: MovingBoxes | null } } | undefined)?.world;
    if (w) w.boxes = boxes;
  });
  const BOX_BOTTOM = 0.25, BOX_END = 0.15;
  // stamped with the loop's own clock (the cars' poses are a function of it), so the box velocities are exact
  let now = 0;
  const setBoxes = () => {
    boxes.clear(now);
    train.poses.forEach((p, i) => {
      const spec = train.vehicles[i].spec;
      const [x, y, z] = p.position;
      boxes.add(i, x, -y, Math.sin(p.heading), -Math.cos(p.heading), spec.length / 2 - BOX_END, spec.width / 2, z + BOX_BOTTOM, z + spec.height);
    });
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
    now = frozen ?? Date.now() / 1000;
    state = at(now);
    const running = state.phase === 'north' || state.phase === 'south';
    if (!running) { train.root.visible = false; boxes.clear(now); return; }
    if (far && frame++ % TRAIN_LINE.farEvery !== 0) return;
    const line = state.phase === 'north' ? toTunnel : fromTunnel;
    if (train.line !== line) train.line = line;
    train.setHead(state.head);
    far = distance() > TRAIN_LINE.near;
    train.root.visible = !far;
    if (far) boxes.clear(now); else setBoxes();
  };
  requestAnimationFrame(tick);

  // the maps' view of the train (src/ui/minimap.ts reads api.trainLine.map.cars()): each car as a segment between its
  // couplers, cut where the 3D train is cut (past either end of the track), split at the portal face
  const edge = { x: e[0], y: e[1], dx: (e[0] - e0[0]) / el, dy: (e[1] - e0[1]) / el };
  const edgeN = { x: nE[0], y: nE[1], dx: (nE[0] - nE0[0]) / nl, dy: (nE[1] - nE0[1]) / nl };
  const bore = { x: portal.x, y: portal.y, dx: portal.dir[0], dy: portal.dir[1] };
  const seg: number[] = [];
  /** keep the part of a -> b with dot(p - P, D) <= lim; false when none of it is left */
  const keep = (a: number[], b: number[], P: typeof edge, lim: number) => {
    const fa = (a[0] - P.x) * P.dx + (a[1] - P.y) * P.dy - lim, fb = (b[0] - P.x) * P.dx + (b[1] - P.y) * P.dy - lim;
    if (fa > 0 && fb > 0) return false;
    const cut = (p: number[], fp: number, fq: number, q: number[]) => { const t = fp / (fp - fq); p[0] += (q[0] - p[0]) * t; p[1] += (q[1] - p[1]) * t; };
    if (fa > 0) cut(a, fa, fb, b); else if (fb > 0) cut(b, fb, fa, a);
    return true;
  };
  const cars = (): number[] | null => {
    if (state.phase !== 'north' && state.phase !== 'south') return null;
    seg.length = 0;
    for (const p of train.poses) {
      const a = [p.couplers[0].pivot[0], p.couplers[0].pivot[1]], b = [p.couplers[1].pivot[0], p.couplers[1].pivot[1]];
      if (!keep(a, b, edge, 0) || !keep(a, b, edgeN, 0)) continue;
      const da = (a[0] - bore.x) * bore.dx + (a[1] - bore.y) * bore.dy, db = (b[0] - bore.x) * bore.dx + (b[1] - bore.y) * bore.dy;
      if ((da > 0) === (db > 0)) { seg.push(a[0], a[1], b[0], b[1], da > 0 ? 1 : 0); continue; }
      const t = da / (da - db), m = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
      seg.push(a[0], a[1], m[0], m[1], da > 0 ? 1 : 0, m[0], m[1], b[0], b[1], db > 0 ? 1 : 0);
    }
    return seg;
  };

  const handle = {
    train,
    at,
    state: () => state,
    /** for the maps: the cars now, x0, y0, x1, y1, under (1 in the bore) each; null between runs */
    map: { cars },
    /** the cars' collision boxes (src/physics/boxes.ts) */
    boxes,
    /** hold the loop at t s into its cycle (null: back to the clock) */
    freeze: (t: number | null) => { frozen = t; far = false; },
    run, cycle,
  };
  (api as Record<string, unknown>).trainLine = handle;
  return handle;
}
