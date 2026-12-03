import * as THREE from 'three';
import type { Course, CourseSample } from './core';

/**
 * In-race path indicators drawn in the world: chevrons standing on the road along the racing line ahead of the
 * buggy, and the next checkpoint gate lit up (two light posts, a bar across the road and a floating arrow over it).
 *
 * The chevrons follow the course's centre line, the middle of the kerb-free race corridor (COURSE_KERB_FREE,
 * src/race/core.ts): each is 2 m wide, inside the corridor's 3.5 m. They sit at fixed arc lengths (every
 * CHEVRON_STEP m) so they read as markers on the road that the buggy drives through, from CHEVRON_NEAR to
 * CHEVRON_FAR m ahead: fading in close to the buggy, full strength to CHEVRON_FADE m, then fading out with distance
 * to the last one at CHEVRON_FAR; amber where the line bends hard (the Chute, the top of Tech St).
 * They stand up off the road, pitched CHEVRON_PITCH from it with the tip up and forward, from 0.08 to ~1 m: the
 * race's chase camera rides about 1 m over the road, where flat paint 1-2 m long is edge-on (a pixel tall past
 * 20 m) and the buggy hides the line right ahead; standing, the row ahead shows over the buggy and around bends.
 * Each is draped on the ground: its base follows the slope along and across the road.
 *
 * Cost: two instanced draws (chevrons, gate parts) and one more for the arrow, all on one unlit transparent
 * program (MeshBasicMaterial + a per-instance fade), compiled in the loader's warm-up ('cmusim:warmup'); per frame
 * at most CHEVRON_MAX instance matrices. Hidden (no draws) outside a race. Group name 'race-guide', userData.dynamic.
 */

export const CHEVRON_STEP = 5;
export const CHEVRON_NEAR = 6;
export const CHEVRON_FAR = 120;
/** where the chevrons start fading out (m ahead): full strength up to here, gone just past CHEVRON_FAR */
export const CHEVRON_FADE = 60;
export const CHEVRON_MAX = Math.ceil((CHEVRON_FAR - CHEVRON_NEAR) / CHEVRON_STEP) + 1;
export const CHEVRON_HALF_WIDTH = 1.0;
/** angle of a chevron off the road (rad): tip up and forward */
export const CHEVRON_PITCH = (65 * Math.PI) / 180;
/** chevron length in its own plane (m) and the height of its lowest point over the road */
const CHEVRON_LEN = 1.0, CHEVRON_BASE = 0.08;
/** height of the top of a chevron over the road (m) */
export const CHEVRON_TOP = CHEVRON_BASE + CHEVRON_LEN * Math.sin(CHEVRON_PITCH);

const HOT = new THREE.Color('#ff1f3d');
const AMBER = new THREE.Color('#ffb30f');
const GATE = new THREE.Color('#ff6b7e');

export type Ground = (x: number, y: number) => number;

/** One chevron's pose, for probes: centre (local x, y, ground z) and its fade. */
export interface ChevronInfo { s: number; x: number; y: number; z: number; fade: number; lat: number }

export interface CourseGuide {
  group: THREE.Group;
  /** Per frame while racing: progress s (m), next checkpoint index (-1: none), clock (s, for the gate's pulse). */
  update(s: number, nextGate: number, t: number): void;
  setVisible(on: boolean): void;
  readonly visible: boolean;
  /** what the last update placed (probes / tests) */
  readonly chevrons: ChevronInfo[];
  dispose(): void;
}

/**
 * A chevron pointing +X (forward), across Z, y up: drawn flat (tip CHEVRON_LEN / 2 ahead of its centre, arms
 * CHEVRON_HALF_WIDTH to each side, a 0.36 m stroke), then pitched CHEVRON_PITCH up about Z and stood on y = 0 at
 * CHEVRON_BASE.
 */
function chevronGeometry(): THREE.BufferGeometry {
  const H = CHEVRON_HALF_WIDTH, L = CHEVRON_LEN / 2, k = 0.36 / 2;
  const P: [number, number][] = [[L, 0], [-L + 2 * k, H], [-L, H], [L - 2 * k, 0], [-L, -H], [-L + 2 * k, -H]];
  const tris = [0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5];
  const pos: number[] = [];
  for (const i of tris) pos.push(P[i][0], 0, P[i][1]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.rotateZ(CHEVRON_PITCH);
  g.translate(0, CHEVRON_BASE + L * Math.sin(CHEVRON_PITCH), 0);
  return g;
}

/** A downward arrow standing in the YZ plane (faces ±X, i.e. along the road): 1.4 m wide, 1 m tall. */
function arrowGeometry(): THREE.BufferGeometry {
  const P: [number, number][] = [[0, -0.5], [0.7, 0.15], [0.3, 0.15], [0.3, 0.5], [-0.3, 0.5], [-0.3, 0.15], [-0.7, 0.15]];
  const tris = [0, 1, 2, 0, 2, 5, 0, 5, 6, 2, 3, 4, 2, 4, 5];
  const pos: number[] = [];
  for (const i of tris) pos.push(0, P[i][1], P[i][0]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  return g;
}

function fadeAttribute(geo: THREE.BufferGeometry, n: number): THREE.InstancedBufferAttribute {
  const a = new THREE.InstancedBufferAttribute(new Float32Array(n), 1);
  a.setUsage(THREE.DynamicDrawUsage);
  geo.setAttribute('aFade', a);
  return a;
}

/** Unlit, transparent, per-instance fade (attribute aFade multiplies the alpha). One program for every guide mesh. */
function guideMaterial(): THREE.MeshBasicMaterial {
  // not tone-mapped: signal colours at full strength over the graded scene, in any light
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });
  m.name = 'race-guide';
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aFade;\nvarying float vFade;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFade = aFade;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vFade;')
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.a *= vFade;');
  };
  m.customProgramCacheKey = () => 'race-guide';
  return m;
}

const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

export function buildGuide(course: Course, ground: Ground): CourseGuide {
  const group = new THREE.Group();
  group.name = 'race-guide';
  group.userData.dynamic = true;
  group.visible = false;
  const mat = guideMaterial();

  const mk = (geo: THREE.BufferGeometry, n: number, name: string) => {
    const fade = fadeAttribute(geo, n);
    const m = new THREE.InstancedMesh(geo, mat, n);
    m.name = name;
    m.frustumCulled = false; // instances move every frame; ~25 of them
    m.userData.collider = false;
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < n; i++) m.setColorAt(i, HOT);
    m.instanceColor!.setUsage(THREE.DynamicDrawUsage);
    m.count = 0;
    group.add(m);
    return { m, fade };
  };
  const chev = mk(chevronGeometry(), CHEVRON_MAX, 'race-guide:chevrons');
  // the gate: two posts and a bar across (a unit box scaled per instance)
  const gate = mk(new THREE.BoxGeometry(1, 1, 1), 3, 'race-guide:gate');
  const arrow = mk(arrowGeometry(), 1, 'race-guide:arrow');

  const M = new THREE.Matrix4();
  const fwd = new THREE.Vector3(), up = new THREE.Vector3(), side = new THREE.Vector3(), pos = new THREE.Vector3(), scl = new THREE.Vector3();
  const col = new THREE.Color();
  const q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0);
  const tmp: CourseSample = { x: 0, y: 0, z: 0, tx: 0, ty: 0, w: 0, s: 0 };
  const chevrons: ChevronInfo[] = [];

  /** basis at local (x, y) facing (tx, ty), draped: forward and side follow the ground's slope */
  const draped = (x: number, y: number, tx: number, ty: number, lift: number, sx: number, sy: number, sz: number) => {
    const z = ground(x, y);
    const zf = ground(x + tx * 0.6, y + ty * 0.6), zb = ground(x - tx * 0.6, y - ty * 0.6);
    const nx = -ty, ny = tx; // left
    const zl = ground(x + nx * 0.9, y + ny * 0.9), zr = ground(x - nx * 0.9, y - ny * 0.9);
    // three.js: local (x, y, z) -> (x, z, -y)
    fwd.set(tx * 1.2, zf - zb, -ty * 1.2).normalize();
    side.set(nx * 1.8, zl - zr, -ny * 1.8).normalize().negate(); // +Z of the chevron = right of travel
    up.crossVectors(side, fwd).normalize();
    side.crossVectors(fwd, up).normalize();
    M.makeBasis(fwd, up, side);
    M.scale(scl.set(sx, sy, sz));
    M.setPosition(pos.set(x, z + lift, -y));
    return z;
  };

  let visible = false;
  // the loader's warm-up: show one of each (fully faded) so the program compiles there, not on the first race
  let warming = false;
  const onWarmup = (e: Event) => {
    const phase = (e as CustomEvent<{ phase: string }>).detail?.phase;
    if (phase === 'begin' && !visible) {
      warming = true;
      group.visible = true;
      for (const o of [chev, gate, arrow]) { o.m.setMatrixAt(0, M.identity()); o.fade.setX(0, 0); o.m.count = 1; o.m.instanceMatrix.needsUpdate = true; o.fade.needsUpdate = true; }
    } else if (phase === 'end' && warming) {
      warming = false;
      if (!visible) { group.visible = false; chev.m.count = gate.m.count = arrow.m.count = 0; }
    }
  };
  addEventListener('cmusim:warmup', onWarmup);
  return {
    group,
    chevrons,
    get visible() { return visible; },
    setVisible(on: boolean) {
      visible = on;
      group.visible = on;
      if (!on) { chev.m.count = gate.m.count = arrow.m.count = 0; chevrons.length = 0; }
    },
    update(s: number, nextGate: number, t: number) {
      if (!visible) return;
      // chevrons at fixed marks ahead, up to the finish line
      chevrons.length = 0;
      let n = 0;
      const end = Math.min(s + CHEVRON_FAR, course.finish - 1);
      for (let cs = Math.ceil((s + CHEVRON_NEAR) / CHEVRON_STEP) * CHEVRON_STEP; cs <= end && n < CHEVRON_MAX; cs += CHEVRON_STEP) {
        const p = course.sample(cs, tmp);
        const d = cs - s;
        const fade = smooth(CHEVRON_NEAR - 2, CHEVRON_NEAR + 4, d) * (1 - smooth(CHEVRON_FADE, CHEVRON_FAR + 10, d));
        const z = draped(p.x, p.y, p.tx, p.ty, 0, 1, 1, 1);
        chev.m.setMatrixAt(n, M);
        // amber where the line bends hard (the Chute, the top of Tech St)
        const k = Math.abs(course.curvature(cs, 4));
        chev.m.setColorAt(n, col.copy(HOT).lerp(AMBER, smooth(0.008, 0.03, k)));
        chev.fade.setX(n, fade);
        chevrons.push({ s: cs, x: p.x, y: p.y, z, fade, lat: 0 });
        n++;
      }
      chev.m.count = n;
      chev.m.instanceMatrix.needsUpdate = true;
      chev.m.instanceColor!.needsUpdate = true;
      chev.fade.needsUpdate = true;

      // the next checkpoint gate
      const g = nextGate >= 0 ? course.gates[nextGate] : undefined;
      if (g) {
        const p = course.sample(g.s, tmp);
        const half = p.w / 2 + 0.5; // where the gate's cones stand
        const nx = -p.ty, ny = p.tx;
        const pulse = 0.62 + 0.2 * Math.sin(t * 5);
        const H = 3.4;
        let top = -Infinity;
        for (const [i, sgn] of [[0, 1], [1, -1]] as const) {
          const x = p.x + nx * half * sgn, y = p.y + ny * half * sgn;
          const z = ground(x, y);
          top = Math.max(top, z + H);
          M.compose(pos.set(x, z + H / 2, -y), q.identity(), scl.set(0.16, H, 0.16));
          gate.m.setMatrixAt(i, M);
          gate.fade.setX(i, pulse);
        }
        // the bar across, level at the higher post's top
        const yaw = Math.atan2(p.ty, p.tx);
        M.compose(pos.set(p.x, top, -p.y), q.setFromAxisAngle(Y, yaw), scl.set(0.16, 0.16, 2 * half));
        gate.m.setMatrixAt(2, M);
        gate.fade.setX(2, pulse);
        gate.m.count = 3;
        gate.m.instanceMatrix.needsUpdate = true;
        gate.fade.needsUpdate = true;
        // the arrow, bobbing above the bar
        M.compose(pos.set(p.x, top + 1.3 + 0.25 * Math.sin(t * 2.2), -p.y), q.setFromAxisAngle(Y, yaw), scl.set(1, 1, 1));
        arrow.m.setMatrixAt(0, M);
        arrow.m.setColorAt(0, GATE);
        arrow.fade.setX(0, 0.9);
        arrow.m.count = 1;
        arrow.m.instanceMatrix.needsUpdate = true;
        arrow.m.instanceColor!.needsUpdate = true;
        arrow.fade.needsUpdate = true;
      } else gate.m.count = arrow.m.count = 0;
    },
    dispose() {
      for (const o of [chev, gate, arrow]) { o.m.geometry.dispose(); o.m.dispose(); }
      mat.dispose();
      group.removeFromParent();
      removeEventListener('cmusim:warmup', onWarmup);
    },
  };
}
