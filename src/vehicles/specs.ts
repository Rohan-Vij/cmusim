/**
 * CMU buggy variants and their physical constants. Geometry comes from src/vehicles/variants.json (the
 * same file blender/vehicles/build_buggies.py builds the glbs from); this module derives what the physics
 * needs: wheel positions, mass, drag area, the shell's belly line and the tipping threshold.
 *
 * Pure (imports only JSON): the Node tests in src/vehicles/tests/ load it directly.
 *
 * Body frame (three.js): origin on the road under the middle of the shell, x = right, y = up, nose toward -z.
 * `fwd` distances below are measured forward from the origin (fwd = -z).
 */
import type { TyreSpec } from './tyres';
import variantsJson from './variants.json' with { type: 'json' };

export interface VariantDef {
  id: string; name: string; layout: 'reverse' | 'forward';
  length: number; width: number; height: number; clearance: number;
  wheelRadius: number; wheelWidth: number; frontAxle: number; wheelbase: number; track: number;
  widthMaxAt: number; heightMaxAt: number; nose: number; tailWidth: number; tailHeight: number;
  windshield: [number, number]; cg: number; cgHeight: number;
  shellMass: number; driverMass: number; cd: number;
  livery: { pattern: string; base: string; stripe: string; accent: string; helmet: string };
}

export interface WheelDef {
  /** glb node name (WHEEL_FL, WHEEL_R, ...) */
  name: string;
  /** right offset (m) */
  x: number;
  /** forward offset from the origin (m) */
  fwd: number;
  steer: boolean;
}

export interface Section { hw: number; zc: number; up: number; down: number }

export interface BuggySpec extends VariantDef {
  wheels: WheelDef[];
  /** forward offsets of the front and rear axles */
  frontFwd: number; rearFwd: number;
  /** total mass with the driver (kg) */
  mass: number;
  /** drag area Cd·A (m²) */
  cdA: number;
  /** rolling resistance coefficient */
  crr: number;
  /** lateral tyre grip (μ) */
  mu: number;
  /** brake deceleration at full pedal (m/s²) */
  brake: number;
  /** most steering lock at rest (rad); it fades with speed (steerFade m/s) */
  maxSteer: number; steerFade: number;
  /** lateral acceleration that lifts the inside wheel(s) (m/s²) */
  tipAccel: number;
  /** collision circles along the body: forward offsets and radius */
  circles: number[]; radius: number;
  /** a motor of its own in free play: top speed (m/s) and pull at rest (m/s²); absent: the buggies' (physics.ts FREE_*) */
  motor?: { max: number; acc: number };
  /** how fast the wheels turn to the asked angle (rad/s) */
  steerRate?: number;
  /** the driver's eye, up and forward of the origin (absent: over the front of the windscreen) */
  eye?: { up: number; fwd: number; /** looks down by (rad) */ down?: number };
  /** has raceCarLive.ts: lamps, a steering wheel that turns, a dash */
  live?: boolean;
  /** rides up kerbs and low edges (a buggy stops at them) */
  climbsKerbs?: boolean;
  /** wing flaps that move (physics.ts trim): drag area open, and as an air brake (cdA is closed); downforce area closed and open (m²) */
  aero?: { open: number; brake: number; grip: number; low: number };
  /** grip axle by axle (tyres.ts): it can slide and spin; absent: the buggies' simple rule */
  tyres?: TyreSpec;
  /** springs and dampers: body bounce (Hz), damping ratio, how far a wheel moves up and down (m); absent: the body is on the road */
  ride?: { hz: number; damp: number; travel: number };
  /** the chase camera, back and up (absent: the buggies') */
  chase?: { back: number; up: number };
  /** shell section at length fraction s (0 nose .. 1 tail), in metres above the road */
  section(s: number): Section;
}

const DEFS = (variantsJson as unknown as { variants: VariantDef[] }).variants;

/** 0..1 envelope along the length: super-elliptic nose up to `at`, cosine taper to `tail` (build_buggies.py frac_profile). */
export function fracProfile(s: number, at: number, nose: number, tail: number): number {
  if (s <= at) {
    const u = Math.max(0, s / at);
    return Math.max(0, 1 - (1 - u) ** nose) ** (1 / nose);
  }
  const u = (s - at) / (1 - at);
  const g = 0.5 + 0.5 * Math.cos(Math.PI * u);
  return tail + (1 - tail) * g ** 0.7;
}

/** build_buggies.py section(): half width, centre height, half heights up / down at length fraction s. */
export function shellSection(v: VariantDef, s: number): Section {
  const { width: W, height: H, clearance: c } = v;
  const fw = fracProfile(s, v.widthMaxAt, v.nose, v.tailWidth);
  const fh = fracProfile(s, v.heightMaxAt, v.nose, v.tailHeight);
  const mid = (c + H) * 0.5;
  const zn = c + 0.36 * (H - c);
  const zt = c + 0.5 * (H - c);
  const zc = s < v.heightMaxAt ? zn + (mid - zn) * Math.min(1, s / v.heightMaxAt) : mid + (zt - mid) * (s - v.heightMaxAt) / (1 - v.heightMaxAt);
  return { hw: W * 0.5 * fw, zc, up: (H - zc) * fh, down: (zc - c) * fh ** 0.45 };
}

function derive(v: VariantDef): BuggySpec {
  const frontFwd = v.length * 0.5 - v.frontAxle;
  const rearFwd = frontFwd - v.wheelbase;
  const t = v.track * 0.5;
  const wheels: WheelDef[] = v.layout === 'reverse'
    ? [{ name: 'WHEEL_FL', x: -t, fwd: frontFwd, steer: true }, { name: 'WHEEL_FR', x: t, fwd: frontFwd, steer: true }, { name: 'WHEEL_R', x: 0, fwd: rearFwd, steer: false }]
    : [{ name: 'WHEEL_F', x: 0, fwd: frontFwd, steer: true }, { name: 'WHEEL_RL', x: -t, fwd: rearFwd, steer: false }, { name: 'WHEEL_RR', x: t, fwd: rearFwd, steer: false }];
  // frontal area: the largest section, an ellipse-ish super-ellipse (≈ 0.88 of its box)
  let area = 0;
  for (let i = 0; i <= 20; i++) {
    const sec = shellSection(v, i / 20);
    area = Math.max(area, 0.88 * 2 * sec.hw * (sec.up + sec.down));
  }
  // tipping: distance from the centre of mass (plan view) to the line through the outer wheels, over its height
  const cgFwd = v.length * (0.5 - v.cg);
  const pair = v.layout === 'reverse' ? frontFwd : rearFwd;
  const single = v.layout === 'reverse' ? rearFwd : frontFwd;
  const L = Math.abs(pair - single);
  const along = Math.abs(cgFwd - single);     // from the single wheel toward the pair
  const d = (t * along) / Math.hypot(L, t);
  const tipAccel = 9.81 * d / v.cgHeight;
  const radius = v.width * 0.5;
  const reach = v.length * 0.5 - radius;
  const n = Math.max(3, Math.ceil((2 * reach) / radius) + 1);
  const circles = Array.from({ length: n }, (_, i) => reach - (2 * reach * i) / (n - 1));
  return {
    ...v, wheels, frontFwd, rearFwd,
    mass: v.shellMass + v.driverMass,
    cdA: v.cd * area,
    crr: 0.009,
    mu: 0.85,
    brake: 4.5,
    maxSteer: 0.26, steerFade: 9,
    tipAccel,
    circles, radius,
    section: (s: number) => shellSection(v, s),
  };
}

const LENGTH = 2.876, FRONT = 0.555, REAR = -0.995, TRACK = 1.249, RADIUS = 0.62, REACH = LENGTH / 2 - RADIUS;

/** half width, and top height, along the car: front wing, nose between the wheels, floor, rear wing (for collision and the camera) */
function racecarSection(s: number): Section {
  const hw = s < 0.2 ? 0.7 : s < 0.8 ? 0.72 : 0.5;
  const top = s < 0.2 ? 0.34 : s < 0.45 ? 0.57 : s < 0.62 ? 0.6 : 1.1;
  const low = 0.04;
  return { hw, zc: (top + low) / 2, up: (top - low) / 2, down: (top - low) / 2 };
}

/**
 * Carnegie Mellon Racing's electric Formula SAE car: what B puts in front of you outside a race. It rides on the buggy
 * dynamics (physics.ts) with four wheels, a motor of its own, slicks and real brakes. The model comes from the team's CAD
 * (blender/vehicles/build_racecar.py); wheelbase, track and tyre size are measured from it.
 */
export const RACECAR: BuggySpec = {
  id: 'racecar', name: 'CMR race car', layout: 'forward',
  length: LENGTH, width: 1.44, height: 1.15, clearance: 0.04,
  wheelRadius: 0.203, wheelWidth: 0.19, frontAxle: LENGTH / 2 - FRONT, wheelbase: FRONT - REAR, track: TRACK,
  widthMaxAt: 0.5, heightMaxAt: 0.8, nose: 2, tailWidth: 0.7, tailHeight: 1,
  windshield: [0.4, 0.6], cg: 0.53, cgHeight: 0.28,
  shellMass: 215, driverMass: 68, cd: 1.3,
  livery: { pattern: 'racecar', base: '#b3121d', stripe: '#17181b', accent: '#eceae4', helmet: '#eceae4' },
  wheels: [
    { name: 'WHEEL_FL', x: -TRACK / 2, fwd: FRONT, steer: true }, { name: 'WHEEL_FR', x: TRACK / 2, fwd: FRONT, steer: true },
    { name: 'WHEEL_RL', x: -TRACK / 2, fwd: REAR, steer: false }, { name: 'WHEEL_RR', x: TRACK / 2, fwd: REAR, steer: false },
  ],
  frontFwd: FRONT, rearFwd: REAR,
  mass: 283,
  cdA: 1.3,
  crr: 0.015,
  mu: 1.6,
  brake: 13,
  maxSteer: 0.42, steerFade: 11,
  // slicks let go long before it lifts a wheel
  tipAccel: 9.81 * (TRACK / 2) / 0.28,
  circles: [REACH, REACH / 3, -REACH / 3, -REACH], radius: RADIUS,
  motor: { max: 38.8, acc: 13.2 },
  steerRate: 2.2,
  eye: { up: 0.775, fwd: -0.47, down: 0.13 },
  live: true,
  climbsKerbs: true,
  aero: { open: 0.95, brake: 2.3, grip: 3, low: 1.1 },
  tyres: { cg: -0.24, cgUp: 0.28, kz2: 0.66, slip: 0.17, bias: 0.7, hand: 11, rear: 1.08, tc: 0.84, over: 0.16,
    help: { full: 9, none: 16, ease: 0.5, hold: 1.05, calm: 1.9, calmSlow: 0.6 } },
  ride: { hz: 1.6, damp: 0.85, travel: 0.07 },
  chase: { back: 4.9, up: 1.55 },
  section: racecarSection,
};

export const BUGGY_SPECS: BuggySpec[] = DEFS.map(derive);
export const BUGGY_IDS = BUGGY_SPECS.map((s) => s.id);

/** what B puts in front of you outside a race */
export const FREE_RIDE = RACECAR.id;
/** everything that can be driven: the buggies (races) and the race car */
export const VEHICLE_IDS = [...BUGGY_IDS, RACECAR.id];

export function buggySpec(id?: string): BuggySpec {
  if (id === RACECAR.id) return RACECAR;
  return BUGGY_SPECS.find((s) => s.id === id) ?? BUGGY_SPECS[0];
}
