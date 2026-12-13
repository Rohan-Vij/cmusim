import * as THREE from 'three';
import type { Building } from '../data';
import { env } from '../env';
import { objectMaterials } from './objects';

/**
 * Birds: now and then a small flock or a single bird crossing the sky, and pigeons perched on roof edges near the
 * player that flutter off when the player comes close and settle again once they have gone.
 *
 * Drawing: three InstancedMeshes (`birds:body`, `birds:wings`, `birds:perched`; at most FLY_MAX / 2 x FLY_MAX /
 * PERCH_MAX instances of a dozen triangles) on the site objects' shared 'hard' material (`objectMaterials().hard`)
 * with instanceColor, receiveShadow and position / color / normal attributes like every object mesh, so they reuse
 * that program variant and add none.
 * Wings are rigid instances hinged at the shoulder: each frame the CPU writes body x hinge x flap-rotation matrices
 * (the left wing mirrored; the wing is double-faced), with spells of gliding. No allocation per frame; the meshes
 * are `userData.dynamic` (C5), never cast, are not frustum-culled (their instances span the sky) and draw nothing
 * (count 0) while no bird is out.
 *
 * Flocks: one at a time, every 25-70 s by day (none at night or in strong wind, rarer in rain or snow), 1-9 birds in
 * a loose V crossing 55-105 m above the camera on a straight line passing 20-120 m from it, ~10 m/s, drifting with
 * the wind; flapping quickens with the wind. Pigeons: up to PERCH_GROUPS groups of 3-6 on flat roof edges 15-130 m
 * away (building footprint edges; the roof found by a ray down the collider just inside the edge), re-picked when
 * the player has moved 110 m. A group within FLUSH_DIST takes off a beat apart, circles above its roof and lands
 * back once the player is SETTLE_DIST away (or on the far end of its edge after ~25 s). They stay put at night.
 */

const FLY_MAX = 32;
const PERCH_GROUPS = 4;
const PERCH_PER = 6;
const PERCH_MAX = PERCH_GROUPS * PERCH_PER;
/** a perched group takes off when the camera comes this close (m, 3D) */
const FLUSH_DIST = 15;
/** and lands again once it is this far */
const SETTLE_DIST = 24;
/** wing hinge, body space (m): x from the axis, y up, -z is forward */
const HINGE_X = 0.035, HINGE_Y = 0.025, HINGE_Z = -0.005;

type Tri = number[][];
function geometry(tris: [Tri, number][], doubleSided = false): THREE.BufferGeometry {
  const P: number[] = [], C: number[] = [];
  for (const [t, c] of tris) {
    const order = doubleSided ? [t, [t[0], t[2], t[1]]] : [t];
    for (const o of order) for (const v of o) { P.push(v[0], v[1], v[2]); C.push(c, c, c); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  // position + color + normal, exactly like the object meshes' geometry (objects.ts Kit.build): three keys its
  // program variants on the normal attribute being there (vertexNormals / flat shading)
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

/** body + head + tail fan; -z is the nose */
function bodyTris(): [Tri, number][] {
  const n = [0, 0.01, -0.17], t = [0, 0.015, 0.12], l = [-0.045, 0, -0.02], r = [0.045, 0, -0.02], u = [0, 0.045, -0.03], d = [0, -0.04, -0.02];
  const B = 0.8, W = 0.95;
  return [
    [[n, l, u], B], [[n, u, r], B], [[n, d, l], W], [[n, r, d], W],
    [[t, u, l], B], [[t, r, u], B], [[t, l, d], W], [[t, d, r], W],
    [[[0, 0.015, 0.1], [-0.05, 0.01, 0.22], [0.05, 0.01, 0.22]], 0.7],
  ];
}
/** one (right) wing hinged at the origin, spread along +x: inner panel and a swept tip */
function wingGeometry(): THREE.BufferGeometry {
  const a = [0, 0, -0.055], b = [0, 0, 0.05], c = [0.18, 0, -0.03], e = [0.16, 0, 0.07], tip = [0.34, 0, 0.06];
  return geometry([[[a, c, b], 0.74], [[b, c, e], 0.74], [[c, tip, e], 0.6]], true);
}
function perchedGeometry(): THREE.BufferGeometry {
  return geometry([
    ...bodyTris(),
    [[[-0.04, 0.03, -0.06], [-0.055, 0.02, 0.15], [-0.01, 0.045, 0.02]], 0.75],
    [[[0.04, 0.03, -0.06], [0.01, 0.045, 0.02], [0.055, 0.02, 0.15]], 0.75],
    // legs (a sliver each)
    [[[-0.015, -0.035, -0.02], [-0.012, -0.08, -0.01], [-0.02, -0.035, 0.0]], 0.35],
    [[[0.015, -0.035, -0.02], [0.02, -0.035, 0.0], [0.012, -0.08, -0.01]], 0.35],
  ]);
}

interface Perch { x: number; y: number; z: number; heading: number }
type PigeonState = 'perched' | 'flying' | 'landing';
interface Pigeon {
  group: number; state: PigeonState; perch: Perch; t: number; delay: number; phase: number;
  cx: number; cy: number; cz: number; radius: number; speed: number; ang: number;
  x: number; y: number; z: number; yaw: number; sx: number; sy: number; sz: number;
}
interface Edge { ax: number; ay: number; bx: number; by: number; top: number; cx: number; cy: number }

interface RayHit { point: THREE.Vector3; face?: { normal: THREE.Vector3 } | null }
export interface BirdDeps {
  scene: THREE.Scene;
  buildings: Building[];
  terrain: { heightAt(x: number, y: number): number };
  /** the collision world (src/player.ts `player.collider`), read when perches are picked */
  collider: () => { raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number): RayHit | null } | null | undefined;
}

export interface Birds {
  group: THREE.Group;
  update(dt: number, camera: THREE.Camera): void;
  stats(): { flying: number; perched: number; flock: number };
}

const _m = new THREE.Matrix4(), _w = new THREE.Matrix4(), _h = new THREE.Matrix4(), _r = new THREE.Matrix4();
const _q = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _p = new THREE.Vector3(), _s = new THREE.Vector3(1, 1, 1);
const _ray = new THREE.Ray(), _col = new THREE.Color();
const MIRROR = new THREE.Matrix4().makeScale(-1, 1, 1);

/** small xorshift PRNG */
function rng(seed: number) {
  let s = seed >>> 0 || 1;
  return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return (s >>> 0) / 4294967296; };
}

export function installBirds(deps: BirdDeps): Birds {
  const hard = objectMaterials().hard;
  const group = new THREE.Group();
  group.name = 'birds';
  const make = (geo: THREE.BufferGeometry, count: number, name: string) => {
    const m = new THREE.InstancedMesh(geo, hard, count);
    m.name = name;
    m.count = 0;
    m.frustumCulled = false;
    m.castShadow = false;
    m.receiveShadow = true; // like the object meshes: the same program variant
    m.userData.dynamic = true;
    m.userData.collider = false;
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < count; i++) m.setColorAt(i, _col.setRGB(1, 1, 1));
    return m;
  };
  const body = make(geometry(bodyTris()), FLY_MAX, 'birds:body');
  const wings = make(wingGeometry(), FLY_MAX * 2, 'birds:wings');
  const perched = make(perchedGeometry(), PERCH_MAX, 'birds:perched');
  group.add(body, wings, perched);
  deps.scene.add(group);

  const rand = rng(0x5eed ^ Math.floor(Date.now() / 1000));
  let clock = 0, nf = 0;

  /** one flying bird: body at _p with yaw/pitch/roll, wings at flap angle `flap` (rad, + = up) */
  const putFlying = (yaw: number, pitch: number, roll: number, scale: number, flap: number, r: number, g: number, b: number) => {
    if (nf >= FLY_MAX) return;
    _e.set(pitch, yaw, roll);
    _m.compose(_p, _q.setFromEuler(_e), _s.setScalar(scale));
    body.setMatrixAt(nf, _m);
    body.setColorAt(nf, _col.setRGB(r, g, b));
    for (let side = 0; side < 2; side++) {
      _h.makeTranslation(side ? -HINGE_X : HINGE_X, HINGE_Y, HINGE_Z);
      _r.makeRotationZ(side ? -flap : flap);
      _w.multiplyMatrices(_m, _h).multiply(_r);
      if (side) _w.multiply(MIRROR);
      wings.setMatrixAt(nf * 2 + side, _w);
      wings.setColorAt(nf * 2 + side, _col.setRGB(r, g, b));
    }
    nf++;
  };
  /** flap angle: a beat with spells of gliding (wings held slightly up); glide > 1 never glides */
  const flapAngle = (phase: number, rate: number, glide: number) => {
    const beat = Math.sin(clock * rate + phase);
    const g = THREE.MathUtils.smoothstep(Math.sin(clock * 0.37 + phase * 2.1), glide, glide + 0.25); // 1 = gliding
    return (0.15 + 0.75 * beat) * (1 - g) + 0.12 * g;
  };

  // ---- flocks ----------------------------------------------------------------------------------------------
  const flock = { n: 0, t: 0, dur: 0, x0: 0, z0: 0, dx: 0, dz: 0, y: 0, speed: 10, wait: 6 + rand() * 15, kind: 0 };
  const off = new Float32Array(FLY_MAX * 4); // per bird: across, behind, up, phase
  const flockColours = [[0.17, 0.17, 0.18], [0.32, 0.3, 0.29], [0.46, 0.48, 0.52]];
  function startFlock(cam: THREE.Vector3) {
    const wind = Math.hypot(env.wind.x, env.wind.y);
    if (env.night > 0.5 || wind > 12) { flock.wait = 30; return; }
    const r = rand();
    flock.n = Math.min(r < 0.25 ? 1 : r < 0.45 ? 2 + Math.floor(rand() * 2) : 4 + Math.floor(rand() * 6), FLY_MAX - PERCH_MAX);
    flock.kind = Math.floor(rand() * flockColours.length);
    const dir = rand() * Math.PI * 2, side = (rand() < 0.5 ? -1 : 1) * (20 + rand() * 100), half = 300;
    flock.dx = Math.cos(dir); flock.dz = Math.sin(dir);
    flock.x0 = cam.x - flock.dx * half - flock.dz * side;
    flock.z0 = cam.z - flock.dz * half + flock.dx * side;
    flock.y = Math.max(cam.y, deps.terrain.heightAt(cam.x, -cam.z)) + 55 + rand() * 50;
    flock.speed = 9 + rand() * 4;
    flock.dur = (half * 2) / flock.speed;
    flock.t = 0;
    for (let i = 0; i < flock.n; i++) {
      const row = Math.ceil(i / 2), s = i === 0 ? 0 : i % 2 ? -1 : 1; // a loose V
      off[i * 4] = s * row * (1.4 + rand() * 0.8) + (rand() - 0.5);
      off[i * 4 + 1] = row * (1.2 + rand() * 0.9) + (rand() - 0.5) * 1.5;
      off[i * 4 + 2] = (rand() - 0.5) * 2.5;
      off[i * 4 + 3] = rand() * 6.283;
    }
  }

  // ---- pigeons --------------------------------------------------------------------------------------------
  const edges: Edge[] = [];
  for (const b of deps.buildings) {
    for (const p of b.parts) {
      if (p.outer.length < 3 || p.minHeight > 0.5) continue;
      let cx = 0, cy = 0;
      for (const [x, y] of p.outer) { cx += x; cy += y; }
      cx /= p.outer.length; cy /= p.outer.length;
      for (let i = 0; i < p.outer.length; i++) {
        const a = p.outer[i], c = p.outer[(i + 1) % p.outer.length];
        if (Math.hypot(c[0] - a[0], c[1] - a[1]) > 4) edges.push({ ax: a[0], ay: a[1], bx: c[0], by: c[1], top: p.top, cx, cy });
      }
    }
  }
  const perches: Perch[][] = [];
  const pigeons: Pigeon[] = [];
  const pickedAt = new THREE.Vector3(1e9, 0, 0);
  /** a perch on edge e at fraction f: a ray down the collider 0.35 m inside the edge, on a flat roof 3 m up or more */
  function perchOn(e: Edge, f: number): Perch | null {
    const col = deps.collider();
    if (!col) return null;
    const x = e.ax + (e.bx - e.ax) * f, y = e.ay + (e.by - e.ay) * f;
    let nx = -(e.by - e.ay), ny = e.bx - e.ax;
    const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
    if (nx * (e.cx - x) + ny * (e.cy - y) < 0) { nx = -nx; ny = -ny; } // inward
    const px = x + nx * 0.35, py = y + ny * 0.35;
    const ground = deps.terrain.heightAt(px, py);
    _ray.origin.set(px, Math.max(e.top, ground) + 30, -py);
    _ray.direction.set(0, -1, 0);
    const hit = col.raycastFirst(_ray, THREE.DoubleSide, 0, 200);
    if (!hit || hit.point.y < ground + 3 || (hit.face && Math.abs(hit.face.normal.y) < 0.8)) return null;
    // facing out over the edge (yaw 0 faces -z)
    return { x: px, y: hit.point.y, z: -py, heading: Math.atan2(nx, -ny) };
  }
  function pickPerches(cam: THREE.Vector3) {
    pickedAt.copy(cam);
    perches.length = 0;
    pigeons.length = 0;
    const cx = cam.x, cy = -cam.z;
    const near = edges.filter((e) => {
      const mx = (e.ax + e.bx) / 2 - cx, my = (e.ay + e.by) / 2 - cy, d2 = mx * mx + my * my;
      return d2 > 15 * 15 && d2 < 130 * 130;
    });
    for (let tries = 0; tries < 40 && perches.length < PERCH_GROUPS && near.length; tries++) {
      const e = near[Math.floor(rand() * near.length)];
      const base = perchOn(e, 0.2 + rand() * 0.6);
      if (!base || base.y > cam.y + 45) continue;
      const ex = e.bx - e.ax, ey = e.by - e.ay, el = Math.hypot(ex, ey);
      const n = 3 + Math.floor(rand() * (PERCH_PER - 2));
      const list: Perch[] = [];
      for (let k = 0; k < n; k++) {
        const s = ((k - (n - 1) / 2) * (0.35 + rand() * 0.25)) / el; // spaced along the edge
        list.push({ x: base.x + ex * s, y: base.y, z: base.z - ey * s, heading: base.heading + (rand() - 0.5) * 0.9 });
      }
      perches.push(list);
    }
    perches.forEach((list, g) => {
      for (const p of list) {
        pigeons.push({
          group: g, state: 'perched', perch: p, t: 0, delay: 0, phase: rand() * 6.283, cx: 0, cy: 0, cz: 0, radius: 8, speed: 7, ang: 0,
          x: p.x, y: p.y, z: p.z, yaw: p.heading, sx: 0, sy: 0, sz: 0,
        });
      }
    });
    for (let i = 0; i < pigeons.length; i++) {
      const g = 0.5 + rand() * 0.2;
      perched.setColorAt(i, _col.setRGB(g * 0.92, g * 0.95, g * 1.05));
    }
    if (perched.instanceColor) perched.instanceColor.needsUpdate = true;
  }

  const update = (dt: number, camera: THREE.Camera) => {
    dt = Math.min(dt, 0.1);
    clock += dt;
    const cam = camera.position;
    const wind = Math.hypot(env.wind.x, env.wind.y);
    nf = 0;
    let np = 0;

    // flock
    if (flock.n === 0) {
      flock.wait -= dt;
      if (flock.wait <= 0) startFlock(cam);
    } else {
      flock.t += dt;
      const s = flock.t * flock.speed;
      const wx = env.wind.x * 0.25 * flock.t, wz = -env.wind.y * 0.25 * flock.t;
      const yaw = Math.atan2(-flock.dx, -flock.dz);
      const c = flockColours[flock.kind];
      for (let i = 0; i < flock.n; i++) {
        const across = off[i * 4], behind = off[i * 4 + 1], up = off[i * 4 + 2], ph = off[i * 4 + 3];
        const wob = Math.sin(clock * 0.7 + ph) * 0.8;
        _p.set(
          flock.x0 + flock.dx * (s - behind) - flock.dz * (across + wob) + wx,
          flock.y + up + Math.sin(clock * 0.9 + ph * 1.3) * 0.6,
          flock.z0 + flock.dz * (s - behind) + flock.dx * (across + wob) + wz,
        );
        const flap = flapAngle(ph, 11 + wind * 0.5, 0.35 - Math.min(wind, 10) * 0.03);
        putFlying(yaw + Math.sin(clock * 0.3 + ph) * 0.08, Math.sin(clock * 0.5 + ph) * 0.05, Math.sin(clock * 0.6 + ph) * 0.12, flock.kind === 0 ? 1.2 : 1.05, flap, c[0], c[1], c[2]);
      }
      if (flock.t > flock.dur) {
        flock.n = 0;
        flock.wait = (25 + rand() * 45) * (1 + env.precipIntensity * 3);
      }
    }

    // pigeons: re-pick perches once the player has moved far from where they were picked
    if (cam.distanceToSquared(pickedAt) > 110 * 110) pickPerches(cam);
    const night = env.night > 0.6;
    for (let g = 0; g < perches.length; g++) {
      const list = perches[g], p0 = list[0];
      const d = Math.hypot(p0.x - cam.x, p0.y - cam.y, p0.z - cam.z);
      for (const b of pigeons) {
        if (b.group !== g) continue;
        if (b.state === 'perched' && d < FLUSH_DIST && !night) {
          // take off a beat apart, out over the edge and up into a circle above it
          b.state = 'flying'; b.t = 0; b.delay = rand() * 0.6;
          b.radius = 6 + rand() * 6; b.speed = 6.5 + rand() * 2;
          b.cx = b.perch.x - Math.sin(b.perch.heading) * b.radius;
          b.cz = b.perch.z - Math.cos(b.perch.heading) * b.radius;
          b.cy = b.perch.y + 5 + rand() * 6;
          b.ang = Math.atan2(b.perch.z - b.cz, b.perch.x - b.cx);
          b.x = b.perch.x; b.y = b.perch.y; b.z = b.perch.z;
        } else if (b.state === 'flying' && b.t > 6 && (d > SETTLE_DIST || b.t > 25)) {
          if (d <= SETTLE_DIST) {
            // the player is still there: settle on the end of the group's edge farthest from them
            let far = list[0], fd = -1;
            for (const q of list) { const qd = (q.x - cam.x) ** 2 + (q.z - cam.z) ** 2; if (qd > fd) { fd = qd; far = q; } }
            b.perch.x = far.x + (rand() - 0.5) * 1.2; b.perch.z = far.z + (rand() - 0.5) * 1.2; b.perch.y = far.y;
          }
          b.state = 'landing'; b.t = 0; b.sx = b.x; b.sy = b.y; b.sz = b.z;
        }
      }
    }
    for (const b of pigeons) {
      if (b.state === 'perched') {
        if (np >= PERCH_MAX) continue;
        // now and then a turn on the spot
        const look = Math.sin(clock * 0.37 + b.phase * 3) > 0.93 ? 0.6 : 0;
        _p.set(b.perch.x, b.perch.y + 0.08, b.perch.z);
        _e.set(0, b.perch.heading + look, 0);
        perched.setMatrixAt(np++, _m.compose(_p, _q.setFromEuler(_e), _s.setScalar(1.05)));
        continue;
      }
      b.t += dt;
      let flap: number;
      if (b.state === 'flying') {
        if (b.t < b.delay) { _p.set(b.perch.x, b.perch.y + 0.08, b.perch.z); flap = 0.1; }
        else {
          const k = Math.min(1, (b.t - b.delay) / 1.5); // climb out into the circle
          b.ang += (b.speed / b.radius) * dt;
          const tx = b.cx + Math.cos(b.ang) * b.radius, tz = b.cz + Math.sin(b.ang) * b.radius, ty = b.cy + Math.sin(b.ang * 2) * 0.8;
          _p.set(b.perch.x + (tx - b.perch.x) * k, b.perch.y + (ty - b.perch.y) * k, b.perch.z + (tz - b.perch.z) * k);
          flap = flapAngle(b.phase, k < 1 ? 19 : 13, k < 1 ? 2 : 0.55); // a burst of beats on take-off
        }
      } else {
        // landing: a glide down to the perch over ~2.2 s, a flurry at the end
        const k = Math.min(1, b.t / 2.2), e = k * k * (3 - 2 * k);
        _p.set(b.sx + (b.perch.x - b.sx) * e, b.sy + (b.perch.y + 0.08 - b.sy) * e + Math.sin(e * Math.PI) * 1.2, b.sz + (b.perch.z - b.sz) * e);
        flap = k > 0.75 ? flapAngle(b.phase, 20, 2) : 0.25;
        if (k >= 1) b.state = 'perched';
      }
      const vx = _p.x - b.x, vz = _p.z - b.z;
      if (vx * vx + vz * vz > 1e-6) b.yaw = Math.atan2(-vx, -vz);
      b.x = _p.x; b.y = _p.y; b.z = _p.z;
      putFlying(b.yaw, 0, b.state === 'flying' ? -0.3 : 0, 0.95, flap, 0.55, 0.57, 0.63);
    }

    body.count = nf;
    wings.count = nf * 2;
    perched.count = np;
    if (nf) {
      body.instanceMatrix.needsUpdate = true; wings.instanceMatrix.needsUpdate = true;
      body.instanceColor!.needsUpdate = true; wings.instanceColor!.needsUpdate = true;
    }
    if (np) perched.instanceMatrix.needsUpdate = true;
  };
  return { group, update, stats: () => ({ flying: nf, perched: perched.count, flock: flock.n }) };
}
