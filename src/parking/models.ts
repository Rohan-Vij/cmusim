import * as THREE from 'three';

/**
 * Procedural parked-car bodies (generic, unbranded: no logos, badges or plate text), built once per type and
 * merged per 64 m cell by src/parking/index.ts.
 *
 * Car-local three.js frame: origin on the ground under the middle of the wheelbase, y up, x to the right, the
 * nose toward -Z (the landscape objects' convention: a compass heading turns -Z toward it).
 *
 * A body is a lofted tub (bumpers, hood, beltline, trunk or bed: a 6-point section per station with a shoulder and
 * a tucked sill) under a lofted glasshouse (windshield, roof, rear window, side glass; the roof is painted), four
 * wheels (tread, a tyre face and a silver hub standing just proud of the body side), head and tail lights, a dark
 * grille, a blank rear plate and two mirrors. Vertices flagged `paint` take the car's colour; the rest keep their
 * own (glass, tyres, lights, trim). Flat shaded by the shared object material (normals are added when a cell is merged, see index.ts).
 *
 * The far level is two boxes (tub and glasshouse, no floor: 20 triangles) in the same colours. The collider is
 * two boxes as well (src/parking/index.ts), from just under the ground to the beltline and to the roof.
 */

export interface CarSpec {
  id: string;
  /** overall length, width, height (m): the data's sizes (pipeline/build_parking.py TYPES) */
  length: number;
  width: number;
  height: number;
}

/** geometry in car-local coordinates: xyz positions, linear rgb colours, a paint flag per vertex, triangles */
export interface CarMesh {
  pos: Float32Array;
  col: Float32Array;
  paint: Uint8Array;
  index: Uint16Array;
}

export interface CarShape {
  spec: CarSpec;
  near: CarMesh;
  far: CarMesh;
  /** track and wheelbase (m): where the wheels touch the ground, for pitch and roll on slopes */
  track: number;
  wheelbase: number;
  /** collider boxes: tub to the beltline, glasshouse to the roof (car-local, z = forward extent) */
  belt: number;
  cabin: { zFront: number; zRear: number; halfWidth: number };
}

// ---------------------------------------------------------------------------- colours (sRGB hex)
const GLASS = '#2a343e', TYRE = '#1a1b1d', HUB = '#8e9398', TRIM = '#222326', GRILLE = '#16171a';
const HEAD = '#d6dbde', TAIL = '#8d1316', PLATE = '#d9dad5', BED = '#2a2b2d', CLAD = '#2b2c2f';

/** type parameters: heights in m; z positions in m from the nose (+) / tail (-) as noted */
interface Params {
  wheelR: number;
  /** sill height (bottom of the tub) */
  sill: number;
  /** nose and tail bumper tops */
  bumperF: number;
  bumperR: number;
  /** hood leading edge, cowl (windshield base), beltline (under the side glass), deck (trunk / hatch / bed rim) */
  hood: number;
  cowl: number;
  belt: number;
  deck: number;
  /** front overhang, wheelbase */
  overhang: number;
  wheelbase: number;
  /** glasshouse stations measured from the nose: windshield base, roof front, roof rear, rear glass base */
  aBase: number;
  roofF: number;
  roofR: number;
  cBase: number;
  /** tumblehome: how much narrower the roof is than the body, per side */
  tumble: number;
  /** a pickup's open bed behind the cab (dark top), from cBase to the tail */
  bed?: boolean;
  /** dark plastic cladding on the lower sides (SUVs, pickups) */
  clad?: boolean;
  /** the tail is a near-vertical hatch (hatchback, SUVs): the deck station sits at the very tail */
  hatch?: boolean;
}

const PARAMS: Record<string, (L: number) => Params> = {
  compact: (L) => ({ wheelR: 0.31, sill: 0.24, bumperF: 0.58, bumperR: 0.64, hood: 0.78, cowl: 0.95, belt: 0.97, deck: 0.98,
    overhang: 0.9, wheelbase: 2.7, aBase: 1.5, roofF: 2.2, roofR: 3.3, cBase: L - 0.95, tumble: 0.17 }),
  sedan: (L) => ({ wheelR: 0.33, sill: 0.25, bumperF: 0.6, bumperR: 0.66, hood: 0.8, cowl: 0.97, belt: 0.99, deck: 1.0,
    overhang: 0.95, wheelbase: 2.85, aBase: 1.58, roofF: 2.35, roofR: 3.55, cBase: L - 1.0, tumble: 0.18 }),
  hatchback: (L) => ({ wheelR: 0.31, sill: 0.24, bumperF: 0.58, bumperR: 0.66, hood: 0.8, cowl: 0.96, belt: 0.98, deck: 0.98,
    overhang: 0.86, wheelbase: 2.65, aBase: 1.42, roofF: 2.12, roofR: L - 0.5, cBase: L - 0.08, tumble: 0.16, hatch: true }),
  small_suv: (L) => ({ wheelR: 0.36, sill: 0.33, bumperF: 0.7, bumperR: 0.76, hood: 0.95, cowl: 1.07, belt: 1.09, deck: 1.1,
    overhang: 0.92, wheelbase: 2.7, aBase: 1.5, roofF: 2.18, roofR: L - 0.36, cBase: L - 0.08, tumble: 0.14, clad: true, hatch: true }),
  large_suv: (L) => ({ wheelR: 0.39, sill: 0.37, bumperF: 0.78, bumperR: 0.82, hood: 1.04, cowl: 1.15, belt: 1.17, deck: 1.18,
    overhang: 0.95, wheelbase: 2.95, aBase: 1.62, roofF: 2.3, roofR: L - 0.28, cBase: L - 0.06, tumble: 0.13, clad: true, hatch: true }),
  pickup: () => ({ wheelR: 0.4, sill: 0.42, bumperF: 0.8, bumperR: 0.85, hood: 1.08, cowl: 1.18, belt: 1.2, deck: 1.16,
    overhang: 0.95, wheelbase: 3.55, aBase: 1.68, roofF: 2.2, roofR: 3.25, cBase: 3.32, tumble: 0.1, clad: true, bed: true }),
};

const _c = new THREE.Color();
function lin(hex: string): [number, number, number] {
  _c.set(hex);
  return [_c.r, _c.g, _c.b];
}

const _n = new THREE.Vector3(), _e1 = new THREE.Vector3(), _e2 = new THREE.Vector3(), _m = new THREE.Vector3();

/**
 * Triangle builder with per-vertex colour and paint flag (indexed, vertices shared within a face). Every face is
 * wound to face away from a reference point (the car's middle unless given), so the loft and the parts never
 * have to get their vertex order right by hand.
 */
class Builder {
  ref = new THREE.Vector3();
  pos: number[] = [];
  col: number[] = [];
  paint: number[] = [];
  index: number[] = [];
  private vert(p: THREE.Vector3, c: [number, number, number], paint: boolean) {
    this.pos.push(p.x, p.y, p.z);
    this.col.push(c[0], c[1], c[2]);
    this.paint.push(paint ? 1 : 0);
    return this.pos.length / 3 - 1;
  }
  /** convex polygon in either winding, turned to face away from `ref`; colour null = takes the car colour */
  poly(pts: THREE.Vector3[], colour: string | null, ref: THREE.Vector3 = this.ref) {
    if (pts.length < 3) return;
    if (normalOf(pts, _n).lengthSq() > 1e-12 && _n.dot(centroid(pts, _m).sub(ref)) < 0) pts = [...pts].reverse();
    const c = colour ? lin(colour) : ([1, 1, 1] as [number, number, number]);
    const base = this.pos.length / 3;
    for (const p of pts) this.vert(p, c, colour == null);
    for (let i = 1; i < pts.length - 1; i++) this.index.push(base, base + i, base + i + 1);
  }
  /** a flat quad decal on a face, pushed `out` m along the face's outward normal */
  decal(pts: THREE.Vector3[], colour: string, out = 0.012) {
    const n = normalOf(pts, new THREE.Vector3()).normalize();
    if (n.dot(centroid(pts, _m).sub(this.ref)) < 0) n.negate();
    this.poly(pts.map((p) => p.clone().addScaledVector(n, out)), colour);
  }
  /** axis-aligned box (all six faces unless `floor` is false) */
  box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, colour: string | null, floor = true) {
    const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
    const c = V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
    this.poly([V(x0, y1, z0), V(x0, y1, z1), V(x1, y1, z1), V(x1, y1, z0)], colour, c); // top
    this.poly([V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)], colour, c); // +z
    this.poly([V(x1, y0, z0), V(x0, y0, z0), V(x0, y1, z0), V(x1, y1, z0)], colour, c); // -z
    this.poly([V(x1, y0, z1), V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1)], colour, c); // +x
    this.poly([V(x0, y0, z0), V(x0, y0, z1), V(x0, y1, z1), V(x0, y1, z0)], colour, c); // -x
    if (floor) this.poly([V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)], colour, c);
  }
  done(): CarMesh {
    return { pos: new Float32Array(this.pos), col: new Float32Array(this.col), paint: new Uint8Array(this.paint), index: new Uint16Array(this.index) };
  }
}

function normalOf(pts: THREE.Vector3[], out: THREE.Vector3) {
  out.set(0, 0, 0);
  for (let i = 1; i < pts.length - 1; i++) {
    _e1.subVectors(pts[i], pts[0]);
    _e2.subVectors(pts[i + 1], pts[0]);
    out.add(_e1.cross(_e2));
  }
  return out;
}
function centroid(pts: THREE.Vector3[], out: THREE.Vector3) {
  out.set(0, 0, 0);
  for (const p of pts) out.add(p);
  return out.multiplyScalar(1 / pts.length);
}

/** a tub / glasshouse station: z (car-local, nose at -L/2), bottom, top, half widths at the sill and the top */
interface Station { z: number; y0: number; y1: number; w0: number; w1: number }

/**
 * Loft through stations (ordered tail to nose, z decreasing). Each section: sill (w0, y0), shoulder (w0 + flare,
 * shoulder height), top edge (w1, y1). `colour(seg, face)` picks a face's colour (null = paint); faces: 'lower' (sill
 * to shoulder), 'upper' (shoulder to top edge), 'top'. Caps close the two ends unless `caps` is false.
 */
function loft(b: Builder, st: Station[], shoulder: (s: Station) => number, colour: (seg: number, face: 'lower' | 'upper' | 'top') => string | null,
  capColour: [string | null, string | null] = [null, null], caps = true) {
  const sec = (s: Station) => {
    const ys = shoulder(s);
    return [
      new THREE.Vector3(-s.w0, s.y0, s.z), new THREE.Vector3(-s.w0 - 0.015, ys, s.z), new THREE.Vector3(-s.w1, s.y1, s.z),
      new THREE.Vector3(s.w1, s.y1, s.z), new THREE.Vector3(s.w0 + 0.015, ys, s.z), new THREE.Vector3(s.w0, s.y0, s.z),
    ];
  };
  const S = st.map(sec);
  for (let k = 0; k < st.length - 1; k++) {
    const a = S[k], c = S[k + 1]; // a: rearward section, c: forward one (more negative z)
    // left side (x < 0): outward normal -x; the CCW order seen from the left
    b.poly([a[0], a[1], c[1], c[0]], colour(k, 'lower'));
    b.poly([a[1], a[2], c[2], c[1]], colour(k, 'upper'));
    b.poly([a[2], a[3], c[3], c[2]], colour(k, 'top'));
    b.poly([a[3], a[4], c[4], c[3]], colour(k, 'upper'));
    b.poly([a[4], a[5], c[5], c[4]], colour(k, 'lower'));
  }
  if (!caps) return;
  const t = S[0], n = S[S.length - 1];
  b.poly([t[5], t[4], t[3], t[2], t[1], t[0]], capColour[0]); // tail, seen from behind (+z)
  b.poly([n[0], n[1], n[2], n[3], n[4], n[5]], capColour[1]); // nose, seen from the front (-z)
}

/** point on the segment between two stations' top edges at lateral x, fraction t from `a` to `b` */
function onTop(a: Station, b: Station, x: number, t: number): THREE.Vector3 {
  return new THREE.Vector3(x, a.y1 + (b.y1 - a.y1) * t, a.z + (b.z - a.z) * t);
}

function wheel(b: Builder, x: number, z: number, r: number, width: number, side: 1 | -1, seg = 8) {
  const xo = x, xi = x - side * width;
  const rim: THREE.Vector3[] = [], inner: THREE.Vector3[] = [], hub: THREE.Vector3[] = [];
  for (let i = 0; i < seg; i++) {
    const a = ((i + 0.5) / seg) * Math.PI * 2;
    const y = r + Math.sin(a) * r, zz = z + Math.cos(a) * r;
    rim.push(new THREE.Vector3(xo, y, zz));
    inner.push(new THREE.Vector3(xi, y, zz));
    hub.push(new THREE.Vector3(xo + side * 0.012, r + Math.sin(a) * r * 0.6, z + Math.cos(a) * r * 0.6));
  }
  const c = new THREE.Vector3(x - side * width / 2, r, z);
  for (let i = 0; i < seg; i++) {
    const j = (i + 1) % seg;
    b.poly([inner[i], rim[i], rim[j], inner[j]], TYRE, c); // tread
  }
  b.poly(rim, TYRE, c); // tyre face
  b.poly(hub, HUB, c);
}

/** Build one car type at the data's exact length / width / height. */
export function buildCar(spec: CarSpec): CarShape {
  const L = spec.length, W = spec.width, H = spec.height;
  const p = PARAMS[spec.id]?.(L) ?? PARAMS.sedan(L);
  const hw = W / 2 - 0.015;
  const nose = -L / 2, tail = L / 2;
  const zf = (fromNose: number) => nose + fromNose; // car-local z of a distance from the nose
  const front = zf(p.overhang), rear = zf(p.overhang + p.wheelbase);
  const track = W - 0.24;
  const b = new Builder();
  b.ref.set(0, H * 0.45, 0);

  // ---- tub: tail to nose
  const st: Station[] = [];
  const S = (z: number, y0: number, y1: number, k0 = 1, k1 = 1): Station => ({ z, y0, y1, w0: hw * k0, w1: (hw - 0.07) * k1 });
  if (p.bed) {
    st.push(S(tail, p.sill + 0.08, p.bumperR, 0.97, 0.97), S(tail - 0.04, p.sill + 0.02, p.deck, 1, 1),
      S(zf(p.cBase) + 0.08, p.sill, p.deck), S(zf(p.cBase), p.sill, p.belt));
  } else if (p.hatch) {
    st.push(S(tail, p.sill + 0.08, p.bumperR, 0.95, 0.95), S(tail - 0.05, p.sill + 0.02, p.deck, 0.99, 0.97), S(zf(p.cBase), p.sill, p.belt));
  } else {
    st.push(S(tail, p.sill + 0.08, p.bumperR, 0.95, 0.93), S(tail - 0.12, p.sill + 0.02, p.deck - 0.02, 0.99, 0.96),
      S(zf(p.cBase) + 0.25, p.sill, p.deck), S(zf(p.cBase), p.sill, p.belt));
  }
  st.push(S(zf(p.aBase), p.sill, p.cowl), S(zf(0.3), p.sill + 0.02, p.hood, 0.98, 0.94), S(nose, p.sill + 0.08, p.bumperF, 0.93, 0.9));
  const bedSegs = p.bed ? new Set([1]) : new Set<number>();
  const shoulder = (s: Station) => s.y1 - Math.min(0.14, (s.y1 - s.y0) * 0.3);
  loft(b, st, shoulder, (k, face) => (face === 'top' && bedSegs.has(k) ? BED : face === 'lower' && p.clad ? CLAD : null));

  // ---- glasshouse: tail-side rear glass base, roof rear, roof front, windshield base
  const belt = (z: number) => {
    for (let k = 0; k < st.length - 1; k++) {
      const a = st[k], c = st[k + 1];
      if (z <= a.z && z >= c.z) { const t = (a.z - z) / (a.z - c.z || 1); return a.y1 + (c.y1 - a.y1) * t; }
    }
    return p.belt;
  };
  const gw = hw - 0.08, rw = hw - p.tumble;
  const zc = zf(p.cBase), zrr = zf(p.roofR), zrf = zf(p.roofF), za = zf(p.aBase);
  const yc = belt(zc + 0.001), ya = belt(za - 0.001);
  const G: Station[] = [
    { z: zc, y0: yc, y1: yc + 0.02, w0: gw, w1: gw },
    { z: zrr, y0: belt(zrr), y1: H, w0: gw, w1: rw },
    { z: zrf, y0: belt(zrf), y1: H, w0: gw, w1: rw },
    { z: za, y0: ya, y1: ya + 0.02, w0: gw, w1: gw },
  ];
  // glasshouse faces: sides glass, roof paint, windshield / rear glass
  const gsec = (s: Station) => [new THREE.Vector3(-s.w0, s.y0, s.z), new THREE.Vector3(-s.w1, s.y1, s.z),
    new THREE.Vector3(s.w1, s.y1, s.z), new THREE.Vector3(s.w0, s.y0, s.z)];
  const GS = G.map(gsec);
  for (let k = 0; k < G.length - 1; k++) {
    const a = GS[k], c = GS[k + 1];
    const top = k === 1 ? null : GLASS;
    b.poly([a[0], a[1], c[1], c[0]], GLASS);
    b.poly([a[1], a[2], c[2], c[1]], top);
    b.poly([a[2], a[3], c[3], c[2]], GLASS);
  }
  // roof edge strips (paint) over the side glass: a slightly wider band at the roof line reads as the drip rail
  b.poly([new THREE.Vector3(-rw - 0.01, H - 0.06, zrr), new THREE.Vector3(-rw, H, zrr), new THREE.Vector3(-rw, H, zrf), new THREE.Vector3(-rw - 0.01, H - 0.06, zrf)], null);
  b.poly([new THREE.Vector3(rw + 0.01, H - 0.06, zrf), new THREE.Vector3(rw, H, zrf), new THREE.Vector3(rw, H, zrr), new THREE.Vector3(rw + 0.01, H - 0.06, zrr)], null);

  // ---- wheels: tyre faces just proud of the body side
  for (const z of [front, rear]) for (const s of [1, -1] as const) wheel(b, s * (hw + 0.02), z, p.wheelR, 0.24, s);

  // ---- lights, grille, plate (decals on the tub)
  const n0 = st[st.length - 1], n1 = st[st.length - 2]; // nose section, hood leading edge
  const t0 = st[0], t1 = st[1];
  const lx0 = hw * 0.5, lx1 = hw * 0.9;
  for (const s of [1, -1]) {
    // headlights: on the slope from the bumper top to the hood edge
    const q = [onTop(n0, n1, s * lx1, 0.15), onTop(n0, n1, s * lx0, 0.15), onTop(n0, n1, s * lx0, 0.75), onTop(n0, n1, s * lx1, 0.75)];
    b.decal(s > 0 ? q : [q[1], q[0], q[3], q[2]], HEAD);
    // tail lights: on the tail slope (bumper top to the deck), wrapping the corners
    const r = [onTop(t0, t1, s * hw * 0.55, 0.25), onTop(t0, t1, s * hw * 0.95, 0.25), onTop(t0, t1, s * hw * 0.95, 0.85), onTop(t0, t1, s * hw * 0.55, 0.85)];
    b.decal(s > 0 ? r : [r[1], r[0], r[3], r[2]], TAIL);
  }
  // grille: the nose cap between the bumper and the hood line, middle half
  const gy0 = n0.y0 + (n0.y1 - n0.y0) * 0.35, gy1 = n0.y1 - 0.04;
  b.decal([new THREE.Vector3(-hw * 0.42, gy0, nose), new THREE.Vector3(hw * 0.42, gy0, nose), new THREE.Vector3(hw * 0.42, gy1, nose), new THREE.Vector3(-hw * 0.42, gy1, nose)].reverse(), GRILLE, 0.01);
  // blank rear plate on the tail cap
  const py0 = t0.y0 + 0.1, py1 = py0 + 0.15;
  b.decal([new THREE.Vector3(-0.26, py0, tail), new THREE.Vector3(0.26, py0, tail), new THREE.Vector3(0.26, py1, tail), new THREE.Vector3(-0.26, py1, tail)], PLATE, 0.01);
  // mirrors: small dark boxes at the windshield base
  for (const s of [1, -1]) {
    const x0 = s > 0 ? hw - 0.02 : -hw - 0.16, x1 = s > 0 ? hw + 0.16 : -hw + 0.02;
    b.box(x0, x1, ya + 0.04, ya + 0.17, za + 0.12, za + 0.26, TRIM, false);
  }
  const near = b.done();

  // ---- far level: two boxes, no floor
  const f = new Builder();
  f.box(-hw, hw, p.sill, p.belt, nose, tail, null, false);
  const roof = f.paint.length; // the cabin box's first face is its top: the roof takes the paint
  f.box(-rw, rw, p.belt, H, zrf - 0.1, zrr + 0.1, GLASS, false);
  for (let i = roof; i < roof + 4; i++) f.paint[i] = 1;
  const far = f.done();

  return { spec, near, far, track, wheelbase: p.wheelbase, belt: p.belt, cabin: { zFront: zrf, zRear: zrr, halfWidth: rw } };
}
