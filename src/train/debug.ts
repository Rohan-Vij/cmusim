/**
 * ?train: a parked freight train on a test line, to look at the models in the app. Not the real track: the
 * P&W Subdivision line through Junction Hollow belongs to the track work; this only lays a short piece of
 * debug track (rails, ties, ballast) on open ground and stands the consist on it.
 *
 *   ?train                     the 'short' consist (2 SD70MACs + boxcar, tank car, covered hopper, gondola)
 *   ?train=manifest            the 10-vehicle manifest
 *   ?train=manifest,curve      round a 150 m radius, 45 degree curve instead of straight track
 *   &trainat=x,y,heading       where the line's middle is and its compass heading (default:
 *                              Gesling Stadium's field, along its long axis)
 *   &trainspeed=4              roll back and forth at 4 m/s (wheels turn); default parked
 *   &trainview=0               don't move the camera (it goes beside the lead locomotive unless the URL places it)
 *
 * window.cmusim.train = { train, line, setHead(s), stats() } for scripts.
 */
import * as THREE from 'three';
import { createTrain, TrackLine, TRAIN_STOCK, type Train, type Vec3 } from './index';

interface DebugApi {
  scene: THREE.Scene;
  terrain: { heightAt(x: number, y: number): number };
  teleport?: (x: number, y: number, heading?: number, fly?: boolean, z?: number) => void;
  look?: (pitchDeg: number) => void;
  [k: string]: unknown;
}

/** Gesling Stadium: down the middle of the football field, inside the ~175 m running-track oval (flat, open) */
const DEFAULT_AT = { x: 444, y: -201, heading: 106 };
/** top of rail over the subgrade: ballast + tie + rail */
const RAIL_TOP = 0.52;

function testLine(at: { x: number; y: number; heading: number }, length: number, curve: boolean, ground: (x: number, y: number) => number): Vec3[] {
  const h = THREE.MathUtils.degToRad(at.heading);
  const fx = Math.sin(h), fy = Math.cos(h);          // along
  const lx = -fy, ly = fx;                           // left
  const uv: [number, number][] = [];
  const step = 2;
  if (!curve) {
    for (let s = -length / 2; s <= length / 2 + 1e-6; s += step) uv.push([s, 0]);
  } else {
    // straight, a 150 m radius curve to the left through 45 degrees, straight
    const R = 150, sweep = THREE.MathUtils.degToRad(45), arc = R * sweep, st = Math.max(20, (length - arc) / 2);
    for (let s = 0; s < st; s += step) uv.push([s, 0]);
    for (let s = 0; s < arc; s += step) uv.push([st + R * Math.sin(s / R), R - R * Math.cos(s / R)]);
    const [eu, ev] = [st + R * Math.sin(sweep), R - R * Math.cos(sweep)];
    for (let s = 0; s <= st; s += step) uv.push([eu + Math.cos(sweep) * s, ev + Math.sin(sweep) * s]);
    // turn it so the chord between its ends runs along `heading` (the bend bulges to the right of it), centred on `at`
    const [u0, v0] = uv[0], [u1, v1] = uv[uv.length - 1];
    const ang = Math.atan2(v1 - v0, u1 - u0), c = Math.cos(-ang), sn = Math.sin(-ang);
    const mu = (u0 + u1) / 2, mv = (v0 + v1) / 2;
    for (const p of uv) {
      const du = p[0] - mu, dv = p[1] - mv;
      p[0] = du * c - dv * sn;
      p[1] = du * sn + dv * c;
    }
  }
  const xy = uv.map(([u, v]) => [at.x + fx * u + lx * v, at.y + fy * u + ly * v]);
  // rail height: the ground smoothed over +-12 m, so the track is a sensible grade line, not every bump
  const g = xy.map(([x, y]) => ground(x, y));
  const w = Math.round(12 / step);
  return xy.map(([x, y], i) => {
    let sum = 0, n = 0;
    for (let k = Math.max(0, i - w); k <= Math.min(g.length - 1, i + w); k++) { sum += g[k]; n++; }
    return [x, y, Math.max(sum / n, g[i] - 0.15) + RAIL_TOP];
  });
}

/** two rails, ties and a ballast shoulder swept along the line (three draws) */
function debugTrack(line: TrackLine): THREE.Group {
  const group = new THREE.Group();
  group.name = 'train:debug-track';
  const sweep = (profile: [number, number][], closed = false) => {
    const pos: number[] = [], idx: number[] = [];
    const n = profile.length;
    const P = line.points;
    for (let i = 0; i < P.length; i++) {
      const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)];
      const tx = b[0] - a[0], ty = b[1] - a[1], L = Math.hypot(tx, ty) || 1;
      const rx = ty / L, ry = -tx / L;            // right
      for (const [off, dz] of profile) pos.push(P[i][0] + rx * off, P[i][2] + dz, -(P[i][1] + ry * off));
      if (i) {
        for (let k = 0; k < (closed ? n : n - 1); k++) {
          const k2 = (k + 1) % n, a0 = (i - 1) * n + k, a1 = (i - 1) * n + k2, b0 = i * n + k, b1 = i * n + k2;
          idx.push(a0, b0, a1, a1, b0, b1);
        }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    return geo;
  };
  const rx = TRAIN_STOCK.gauge / 2 + 0.0365;
  const railProfile: [number, number][] = [];
  for (const s of [-1, 1]) {
    // a rail head + web + foot cross-section (debug materials are double-sided, so the winding doesn't matter)
    const c = s * rx;
    railProfile.length = 0;
    railProfile.push([c + 0.075, -0.17], [c + 0.075, -0.155], [c + 0.012, -0.14], [c + 0.012, -0.045], [c + 0.036, -0.035],
      [c + 0.036, 0], [c - 0.036, 0], [c - 0.036, -0.035], [c - 0.012, -0.045], [c - 0.012, -0.14], [c - 0.075, -0.155], [c - 0.075, -0.17]);
    const rail = new THREE.Mesh(sweep(railProfile, false), new THREE.MeshStandardMaterial({ color: '#6c655d', roughness: 0.45, metalness: 0.6, side: THREE.DoubleSide }));
    rail.name = 'rail';
    group.add(rail);
  }
  const ballast = new THREE.Mesh(sweep([[2.6, -0.9], [1.75, -0.34], [-1.75, -0.34], [-2.6, -0.9]]),
    new THREE.MeshStandardMaterial({ color: '#6f6961', roughness: 1, side: THREE.DoubleSide }));
  ballast.name = 'ballast';
  ballast.receiveShadow = true;
  group.add(ballast);
  const nTies = Math.floor(line.length / 0.6);
  const ties = new THREE.InstancedMesh(new THREE.BoxGeometry(2.6, 0.18, 0.23), new THREE.MeshStandardMaterial({ color: '#4a3d33', roughness: 0.9 }), nTies);
  ties.name = 'ties';
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), up = new THREE.Vector3(0, 1, 0);
  for (let i = 0; i < nTies; i++) {
    const s = 0.3 + i * 0.6;
    const a = line.pointAt(s), t = line.tangentAt(s);
    p.set(a[0], a[2] - 0.17 - 0.09, -a[1]);
    q.setFromAxisAngle(up, Math.atan2(t[0], t[1]) * -1);
    ties.setMatrixAt(i, m.compose(p, q, one));
  }
  ties.receiveShadow = true;
  ties.computeBoundingSphere();
  group.add(ties);
  group.traverse((o) => { o.userData.collider = false; });
  return group;
}

export async function installTrainDebug(api: DebugApi, params: URLSearchParams): Promise<Train> {
  const tokens = (params.get('train') ?? '').split(',').map((t) => t.trim()).filter(Boolean);
  const consist = tokens.find((t) => t in TRAIN_STOCK.consists) ?? 'short';
  const curve = tokens.includes('curve');
  const atRaw = params.get('trainat')?.split(',').map(Number);
  const at = atRaw && atRaw.length >= 2 && atRaw.every(Number.isFinite)
    ? { x: atRaw[0], y: atRaw[1], heading: atRaw[2] ?? 0 } : DEFAULT_AT;
  const train = await createTrain({ consist });
  const line = new TrackLine(testLine(at, train.length + (curve ? 80 : 30), curve, (x, y) => api.terrain.heightAt(x, y)));
  train.setLine(line);
  // park it in the middle of the line
  const parked = (line.length + train.length) / 2;
  train.setHead(parked);
  const track = debugTrack(line);
  api.scene.add(track, train.root);
  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'train', id: 'train:debug' } }));

  // stand beside the lead locomotive's cab, looking back along the train
  const placed = params.has('x') || params.has('place');
  if (params.get('trainview') !== '0' && !placed && api.teleport) {
    const lead = train.poses[0];
    const h = lead.heading;
    const fx = Math.sin(h), fy = Math.cos(h);
    const ex = lead.position[0] + fx * 16 + fy * 9, ey = lead.position[1] + fy * 16 - fx * 9;
    const look = Math.atan2(lead.position[0] - ex, lead.position[1] - ey);
    api.teleport(ex, ey, (THREE.MathUtils.radToDeg(look) + 360) % 360);
    api.look?.(-4);
  }

  // optional rolling back and forth
  const speed = Number(params.get('trainspeed') ?? 0);
  if (speed > 0) {
    let s = parked, dir = 1, last = performance.now();
    const lo = train.length + 4, hi = line.length - 4;
    const tick = (now: number) => {
      const dt = Math.min(0.1, (now - last) / 1000);
      last = now;
      s += dir * speed * dt;
      if (s > hi) { s = hi; dir = -1; }
      if (s < lo) { s = lo; dir = 1; }
      train.setHead(s);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  api.train = {
    train, line,
    setHead: (s: number) => train.setHead(s),
    stats: () => ({ length: train.length, line: line.length, head: train.head, ...train.visual.stats() }),
  };
  console.info(`[train] ${consist}${curve ? ' (curve)' : ''}: ${train.vehicles.length} vehicles, ${train.length.toFixed(1)} m over couplers`);
  return train;
}
