/**
 * The race car's tyres (BuggySpec.tyres): each axle has a grip limit of its own, so the car can run wide (front gone), swing its
 * tail (rear gone) or spin. Steering, power and braking share that limit; weight moves back under power and forward under the
 * brakes, so lifting or braking in a bend loosens the tail. The buggies keep the simple rule in physics.ts: races are run on it.
 *
 * The friction is worked out from rubber and road (docs/TYRES.md has the derivation, the sources and the numbers): a brush model
 * for the force over the slip angle, rubber that grips less the faster it slides (which makes slow bends grip more and locked
 * wheels less), less friction per kilo the harder a tyre is pressed, and water, snow and soft ground. What is there only to make
 * it fun on a keyboard is in TyreSpec.help and SNOW_HELP, by name.
 *
 * Pure numbers, per unit of mass (forces in m/s²). + = right for steer, sideways speed, sideways force and turning rate.
 */
export interface TyreSpec {
  /** centre of mass, forward of the origin (m), and its height */
  cg: number; cgUp: number;
  /** turning inertia over mass (m²) */
  kz2: number;
  /** slip angle at which the whole contact patch slides (rad), on dry asphalt under a quarter of the car's weight */
  slip: number;
  /** share of the braking on the front wheels */
  bias: number;
  /** the handbrake on the rear wheels (m/s²) */
  hand: number;
  /** the rear tyres' grip over the front ones': above 1 it runs wide before it turns round */
  rear: number;
  /** how far the power is held back in a bend (1 = to exactly what the rear tyres have left) */
  tc: number;
  /** steering past what the bend needs at the limit (rad): this much too much washes out */
  over: number;
  /** playability, not physics: a driver's feel and electronics that a keyboard doesn't have */
  help: {
    /** the help for slow corners is all there up to `full` m/s and gone from `none` on */
    full: number; none: number;
    /** slow: how far the power is held back while the front tyres are at their limit */
    ease: number;
    /** slow: the most slip the steering asks of the front tyres, over the slip at which they grip best */
    hold: number;
    /** extra damping of the turn (1/s), and slow, unless the tail slides: there it mostly works against the front tyres */
    calm: number; calmSlow: number;
  };
}

/** how much of the help for slow corners counts at this speed over the ground (m/s), 0..1 */
export function slowness(speed: number, t: TyreSpec): number {
  const x = Math.min(1, Math.max(0, (t.help.none - speed) / (t.help.none - t.help.full)));
  return x * x * (3 - 2 * x);
}

export interface Motion { v: number; vLat: number; w: number }
export interface Push {
  steer: number;
  /** what the motor asks of the rear wheels, forward + (m/s²) */
  motor: number;
  /** pedal braking and handbrake asked (m/s², >= 0) */
  brake: number; hand: number;
  /** down the hill, forward and to the right */
  hill: number; side: number;
  /** air and rolling resistance */
  drag: number;
  /** weight on the tyres (m/s², 0 in the air), their friction on dry asphalt and the ground's share of it (groundGrip) */
  load: number; mu: number; grip: number;
}

const G = 9.81, TICK = 0.004;
/** friction lost per e-fold of sliding speed; the speed where it is 1 (the slip at the limit at 50 km/h); it levels off below CREEP (m/s) */
const FADE = 0.11, SLIDE_REF = 1.8, CREEP = 0.1;
/** friction goes with (load on the tyre) to the power -SENS, the slip angle at the limit with the power STRETCH */
const SENS = 0.18, STRETCH = 0.26;
/** slip ratio of a driven or braked wheel at its limit */
const ROLL_SLIP = 0.1;
/** the brush model grips best at this share of the slip where all of it slides, once the fall with sliding speed is in */
const BEST = 0.79;

/** rubber's friction at this sliding speed (m/s), 1 at SLIDE_REF: it falls with the logarithm of the speed */
export function slideGrip(speed: number): number { return Math.max(0.5, 1 - FADE * Math.log((speed + CREEP) / (SLIDE_REF + CREEP))); }
/** friction of a pair of tyres under loads a and b (m/s²), over that of one tyre under a quarter of the car's weight */
export function loadGrip(a: number, b: number): number {
  const s = a + b;
  return s > 0 ? (Math.pow(a, 1 - SENS) + Math.pow(b, 1 - SENS)) / s * Math.pow(G / 4, SENS) : 1;
}
/** share of its limit a tyre holds at slip x (1 = the whole contact patch slides) */
export function brush(x: number): number { const u = 1 - Math.min(1, Math.abs(x)); return Math.sign(x) * (1 - u * u * u); }

export class Tyres {
  /** how much each axle slides, 0..1 */
  front = 0; rear = 0;
  /** rear wheels stopped by the handbrake, or front ones by the pedal */
  lockedF = false; lockedR = false;
  /** acceleration forward, smoothed: the weight's move */
  private ax = 0;
  /** acceleration sideways, smoothed: the weight's move to the outer wheels */
  private ay = 0;
  private used = 0;
  /** how near the front tyres are to their limit, 0..1 */
  private nose = 0;
  /** the front tyres' slip angle at their best (rad), as they are loaded now */
  best = 0.13;

  reset() { this.front = this.rear = this.ax = this.ay = this.used = this.nose = 0; this.lockedF = this.lockedR = false; }

  step(h: number, m: Motion, p: Push, t: TyreSpec, frontFwd: number, wheelbase: number, track: number) {
    const n = Math.max(1, Math.ceil(h / TICK));
    for (let i = 0; i < n; i++) this.tick(h / n, m, p, t, frontFwd - t.cg, wheelbase, track);
  }

  private tick(h: number, m: Motion, p: Push, t: TyreSpec, a: number, L: number, track: number) {
    const b = L - a, speed = Math.hypot(m.v, m.vLat);
    // (at a crawl the slip is taken over 3 m/s, which keeps the step stable and the car still)
    const over = Math.max(3, Math.abs(m.v)), tan = Math.tan(p.steer);
    const af = Math.atan((m.vLat + m.w * a - m.v * tan) / over), ar = Math.atan((m.vLat - m.w * b) / over);
    const shift = p.load ? (this.ax * t.cgUp) / L : 0;
    // weight on each axle, and what moves to its outer wheel
    const nF = Math.max(0.12 * p.load, (p.load * b) / L - shift), nR = Math.max(0.12 * p.load, (p.load * a) / L + shift);
    const roll = p.load ? Math.min(0.48, (Math.abs(this.ay) * t.cgUp) / (track * p.load)) : 0;
    const mu = p.mu * p.grip, bf = p.brake * t.bias, br = p.brake * (1 - t.bias) + p.hand;
    // how fast the rubber slides: aside, and along as far as the wheel is driven or braked
    const rub = (slip: number, along: number, most: number) => slideGrip(Math.abs(m.v) * Math.hypot(Math.sin(slip), ROLL_SLIP * Math.min(1, most ? along / most : 0)));
    const holdF = mu * nF * loadGrip(nF * (0.5 + roll), nF * (0.5 - roll)), holdR = mu * t.rear * nR * loadGrip(nR * (0.5 + roll), nR * (0.5 - roll));
    const rubF = rub(af, bf, holdF), rubR = rub(ar, Math.abs(p.motor) + br, holdR), capF = holdF * rubF, capR = holdR * rubR;
    // slip at which all of the contact patch slides: 3 x friction x load / cornering stiffness
    const reach = (n: number, r: number) => Math.max(0.04, t.slip * p.grip * r * Math.pow((2 * n) / G, STRETCH));
    const endF = reach(nF, rubF), endR = reach(nR, rubR);
    this.best = endF * BEST;
    const way = Math.sign(m.v);
    // the driver aid of these cars: power is held to what the rear tyres have left over from the bend, near enough. In slow
    // bends also to what leaves weight on a front axle that is at its limit
    const slow = slowness(speed, t);
    const left = capR * Math.sqrt(1 - (t.tc * Math.min(1, this.used)) ** 2) * (1 - t.help.ease * slow * this.nose) * (1 - t.tc * this.rear);
    const motor = Math.max(-left, Math.min(left, p.motor));
    this.lockedF = bf > capF && Math.abs(m.v) > 0.5; this.lockedR = br > capR && Math.abs(m.v) > 0.5;
    // a stopped wheel drags against the way it moves, at the friction of that speed
    const drag = slideGrip(speed), dragF = holdF * drag, dragR = holdR * drag;
    const hold = (cap: number, x: number, along: number) => -cap * brush(x) * Math.sqrt(1 - Math.min(0.94, cap ? Math.abs(along) / cap : 0) ** 2);
    const yf = this.lockedF ? -dragF * Math.sin(af) : hold(capF, af / endF, bf), yr = this.lockedR ? -dragR * Math.sin(ar) : hold(capR, ar / endR, motor - br);
    const stopF = this.lockedF ? dragF * Math.cos(af) : Math.min(bf, capF), stopR = this.lockedR ? dragR * Math.cos(ar) : Math.min(br, capR);
    this.used = capR ? Math.abs(yr) / capR : 0;
    this.nose += (Math.min(1, Math.abs(af) / this.best) ** 2 - this.nose) * Math.min(1, h * 25);
    const cos = Math.cos(p.steer), sin = Math.sin(p.steer);
    const drive = motor + p.hill - yf * sin, resist = stopF + stopR + p.drag;
    // brakes stop it, they never push it backwards
    let ax: number;
    if (Math.abs(m.v) < 1e-4) ax = Math.abs(drive) <= resist ? -m.v / h : drive - Math.sign(drive) * resist;
    else {
      ax = drive - way * resist;
      if (Math.sign(m.v + ax * h) !== way && Math.abs(drive) <= resist) ax = -m.v / h;
    }
    this.ax += (Math.max(-20, Math.min(20, ax)) - this.ax) * Math.min(1, h * 9);
    this.ay += (yf * cos + yr - this.ay) * Math.min(1, h * 9);
    const calm = t.help.calm + (t.help.calmSlow - t.help.calm) * slow * (1 - this.rear);
    const v = m.v + (ax + m.w * m.vLat) * h;
    m.vLat += (yf * cos + yr + p.side - m.w * m.v) * h;
    m.w += ((a * yf * cos - b * yr) / t.kz2 - (p.load ? calm * m.w : 0)) * h;
    m.v = v;
    const go = Math.min(1, Math.max(0, (speed - 2) / 3)) * (p.load ? 1 : 0);
    const slide = (x: number, end: number) => Math.min(1, Math.max(0, (Math.abs(x) / (end * BEST) - 1.15) / 1.3));
    this.front += ((this.lockedF ? 1 : slide(af, endF)) * go - this.front) * Math.min(1, h * 25);
    this.rear += ((this.lockedR ? 1 : slide(ar, endR)) * go - this.rear) * Math.min(1, h * 25);
  }
}

/**
 * Friction of the ground, over dry asphalt's: [dry, wet]. Sourced, derived and judged values are told apart in docs/TYRES.md.
 * Every class of src/groundcover.ts is here.
 */
const PAVED: [number, number] = [1, 0.77], SMOOTH: [number, number] = [1, 0.85], BRICK: [number, number] = [0.92, 0.65], SETTS: [number, number] = [0.85, 0.4];
const GRASS: [number, number] = [0.5, 0.24], EARTH: [number, number] = [0.8, 0.6], CHIPS: [number, number] = [0.5, 0.4], GRAVEL: [number, number] = [0.7, 0.65];
export const GROUND_GRIP: Record<string, [number, number]> = {
  road: PAVED, asphalt: PAVED, parking: PAVED,
  sidewalk: SMOOTH, path: SMOOTH, concrete: SMOOTH, paved_area: SMOOTH, steps: SMOOTH,
  brick_pavers: BRICK, pavers_red: BRICK, pavers_light: BRICK, pavers_dark: BRICK, tactile: BRICK,
  stone: [0.9, 0.55], granite: [0.9, 0.5], cobble: SETTS, setts: SETTS,
  crosswalk: [0.95, 0.6], track: [1, 0.77], rubber: [1, 0.77], wood_deck: [0.8, 0.45],
  base: GRASS, grass: GRASS, lawn: GRASS, meadow: GRASS, pitch: GRASS, forest: GRASS, scrub: GRASS, groundcover: GRASS,
  sports: [0.7, 0.55], turf: [0.7, 0.55],
  dirt: EARTH, gravel: GRAVEL, sand: [0.5, 0.5], mulch: CHIPS, planting: CHIPS, flower_bed: CHIPS, rain_garden: CHIPS, water: [0.4, 0.4],
};
/** packed snow over dry asphalt, as measured on ordinary tyres */
const SNOW = 0.24;
/** playability, not physics: with SNOW alone it takes nearly twice as far to stop and hardly turns; this much times the grip */
export const SNOW_HELP = 1.8;
/** speed at which a rolling tyre at 12 psi floats on deep water (Horne), then on the half millimetre of a wet street (m/s) */
export const FLOAT_DEEP = 10.35 * Math.sqrt(12) * 0.44704;
export const FLOAT = FLOAT_DEEP * Math.pow(2.5 / 0.5, 1 / 6);
/** share of the water's lift left by the grooves of rain tyres (which the car is taken to wear in the wet) */
const GROOVES = 0.2;

/** Friction of a ground class (null: a deck) in this weather (0..1 each) at this speed (m/s), over dry asphalt's. */
export function groundGrip(cls: string | null, wet = 0, snow = 0, speed = 0): number {
  const [dry, soaked] = (cls && GROUND_GRIP[cls]) || PAVED, w = Math.min(1, Math.max(0, wet)), s = Math.min(1, Math.max(0, snow));
  const lift = Math.min(0.6, w * GROOVES * (speed / FLOAT) ** 2);
  const road = (dry + (soaked - dry) * w) * (1 - lift);
  return road + (Math.min(road, SNOW * SNOW_HELP) - road) * s;
}
