/**
 * The race car's tyres (BuggySpec.tyres): each axle has a grip limit of its own, so the car can run wide (front gone), swing its
 * tail (rear gone) or spin. Steering, power and braking share that limit; weight moves back under power and forward under the
 * brakes, so lifting or braking in a bend loosens the tail. The buggies keep the simple rule in physics.ts: races are run on it.
 *
 * Pure numbers, per unit of mass (forces in m/s²). + = right for steer, sideways speed, sideways force and turning rate.
 */
export interface TyreSpec {
  /** centre of mass, forward of the origin (m), and its height */
  cg: number; cgUp: number;
  /** turning inertia over mass (m²) */
  kz2: number;
  /** slip angle at the most grip (rad); past it the tyre slides and holds a little less */
  peak: number;
  /** share of the braking on the front wheels */
  bias: number;
  /** the handbrake on the rear wheels (m/s²) */
  hand: number;
  /** the rear tyres' grip over the front ones': above 1 it runs wide before it turns round */
  rear: number;
  /** how far the power is held back in a bend (1 = to exactly what the tyres have left) */
  tc: number;
  /** damping of the turn (1/s) */
  calm: number;
  /** steering past what the bend needs at the limit (rad): this much too much washes out */
  over: number;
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
  /** weight on the tyres (m/s², 0 in the air) and their friction */
  load: number; mu: number;
}

const C = 1.45, TICK = 0.004;

export class Tyres {
  /** how much each axle slides, 0..1 */
  front = 0; rear = 0;
  /** rear wheels stopped by the handbrake, or front ones by the pedal */
  lockedF = false; lockedR = false;
  /** acceleration forward, smoothed: the weight's move */
  private ax = 0;
  private used = 0;

  reset() { this.front = this.rear = this.ax = this.used = 0; this.lockedF = this.lockedR = false; }

  step(h: number, m: Motion, p: Push, t: TyreSpec, frontFwd: number, wheelbase: number) {
    const n = Math.max(1, Math.ceil(h / TICK));
    for (let i = 0; i < n; i++) this.tick(h / n, m, p, t, frontFwd - t.cg, wheelbase);
  }

  private tick(h: number, m: Motion, p: Push, t: TyreSpec, a: number, L: number) {
    const b = L - a, B = Math.tan(Math.PI / 2 / C) / t.peak;
    // (at a crawl the slip is taken over 3 m/s, which keeps the step stable and the car still)
    const over = Math.max(3, Math.abs(m.v)), tan = Math.tan(p.steer);
    const af = Math.atan((m.vLat + m.w * a - m.v * tan) / over), ar = Math.atan((m.vLat - m.w * b) / over);
    const shift = p.load ? (this.ax * t.cgUp) / L : 0;
    const capF = p.mu * Math.max(0.12 * p.load, (p.load * b) / L - shift), capR = p.mu * t.rear * Math.max(0.12 * p.load, (p.load * a) / L + shift);
    const way = Math.sign(m.v);
    // the driver aid of these cars: power is held to what the rear tyres have left over from the bend, near enough
    const left = capR * Math.sqrt(1 - (t.tc * Math.min(1, this.used)) ** 2);
    const motor = Math.max(-left, Math.min(left, p.motor));
    const bf = p.brake * t.bias, br = p.brake * (1 - t.bias) + p.hand;
    this.lockedF = bf > capF && Math.abs(m.v) > 0.5; this.lockedR = br > capR && Math.abs(m.v) > 0.5;
    const hold = (cap: number, slip: number, along: number, locked: boolean) =>
      locked ? -0.86 * cap * Math.sin(slip) : -cap * Math.sin(C * Math.atan(B * slip)) * Math.sqrt(1 - Math.min(0.94, cap ? Math.abs(along) / cap : 0) ** 2);
    const yf = hold(capF, af, bf, this.lockedF), yr = hold(capR, ar, motor - br, this.lockedR);
    const stopF = this.lockedF ? 0.86 * capF * Math.cos(af) : Math.min(bf, capF), stopR = this.lockedR ? 0.86 * capR * Math.cos(ar) : Math.min(br, capR);
    this.used = capR ? Math.abs(yr) / capR : 0;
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
    const v = m.v + (ax + m.w * m.vLat) * h;
    m.vLat += (yf * cos + yr + p.side - m.w * m.v) * h;
    m.w += ((a * yf * cos - b * yr) / t.kz2 - (p.load ? t.calm * m.w : 0)) * h;
    m.v = v;
    const go = Math.min(1, Math.max(0, (Math.hypot(m.v, m.vLat) - 2) / 3)) * (p.load ? 1 : 0);
    const slide = (x: number) => Math.min(1, Math.max(0, (Math.abs(x) / t.peak - 1.15) / 1.3));
    this.front += ((this.lockedF ? 1 : slide(af)) * go - this.front) * Math.min(1, h * 25);
    this.rear += ((this.lockedR ? 1 : slide(ar)) * go - this.rear) * Math.min(1, h * 25);
  }
}

/** grip of a ground class (src/groundcover.ts), 1 = dry asphalt; then the weather's share */
export function surfaceGrip(cls: string | null): number {
  if (!cls) return 1;
  if (/grass|lawn|meadow|mulch|plant|flower|groundcover|wood|soil|dirt/.test(cls)) return 0.55;
  if (/gravel|sand|aggregate/.test(cls)) return 0.7;
  if (/brick|paver|granite|flagstone/.test(cls)) return 0.92;
  return 1;
}
export function weatherGrip(wet: number, snow: number): number { return (1 - 0.32 * Math.min(1, wet)) * (1 - 0.5 * Math.min(1, snow)); }
