import * as THREE from 'three';
import type { Crosswalk, Marking, Streets, XY } from '../data';
import { finalizeMaterial } from '../render/materials';
import { FarPaint, ROAD_PX, roadTest, uPaintFade, type PaintLine } from './farPaint';
import { along, cumLen, drape, freeze, GLSL_NOISE, lodByTile, measureStep, offsetPath, slice, TiledBuilder, type Ground } from './util';

/**
 * Streetscape draped on the terrain: lane / centre / bike / stop-bar lines, parking stall lines,
 * crosswalk bars (continental zebra, ladder, transverse lines), manhole covers + storm drains (all as
 * decals with worn-paint breakup), and 3D curbs along road edges (gutter pan, 15 cm face, top,
 * and a back slope that lifts the sidewalk edge; where a tree lawn or no paving is behind the kerb, `soft`, a short
 * steep back instead). Curbs are continuous runs (rounded corner returns come from the pipeline); at crosswalks and
 * driveway mouths (`drops`) they flare down over FLARE m to a flush ramp with the tactile pad behind it, and open
 * ends taper into the ground.
 * Beyond the paint tiles' range the lines come from one mesh for the whole map (farPaint.ts).
 * Every layer is split into 64 m tiles (`streets:<layer>:<i>,<j>`) with tight bounds, so only the
 * tiles in view are drawn; paths are draped adaptively (util.drape) instead of every metre.
 * Paint, decals and curbs are too thin to cast shadows.
 */

const PAINT: Record<string, string> = { white: '#f0efea', yellow: '#e6b520', blue: '#2a66c8', red: '#c42a2e', green: '#3a9a4a' };
const LIFT = 0.025;

class Decals {
  gb = new TiledBuilder();
  /**
   * `far`: the same paint for the air (farPaint.ts), `coarse` the lift that clears the terrain's coarse levels at a
   * point. strip() copies its strips there; dashed lines and zebras go as one strip with a dash pattern instead.
   */
  constructor(private ground: Ground, private far: FarPaint | null = null, private coarse: Ground = () => 0) {}
  /** set for the marking being drawn: how its strips look from the air (null: they were added as a whole) */
  private farLine: PaintLine | null = {};
  /** the far copy of a strip draped as `p` */
  private farStrip(p: XY[], L: XY[], R: XY[], w: number, colour: THREE.Color, line: PaintLine) {
    const P = (q: XY) => [q[0], this.ground(q[0], q[1]) + LIFT, -q[1]];
    // a station's lift clears the ground half a segment either way, on both edges of a wide strip
    const rise = new Array<number>(p.length).fill(0);
    for (let i = 1; i < p.length; i++) {
      const n = Math.max(2, Math.ceil(Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])));
      for (let k = 0; k <= n; k++) for (const [a, b] of w > 1 ? [[L[i - 1], L[i]], [R[i - 1], R[i]]] : [[p[i - 1], p[i]]]) {
        const h = this.coarse(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n);
        if (h > rise[i - 1]) rise[i - 1] = h;
        if (h > rise[i]) rise[i] = h;
      }
    }
    this.far!.strip(L.map(P), R.map(P), colour, line, rise);
  }
  /** a whole line for the far paint only: one strip with its dash pattern */
  private farWhole(path: XY[], w: number, colour: THREE.Color, off: number, line: PaintLine) {
    if (!this.far) return;
    const p = drape(path, this.ground);
    if (p.length > 1) this.farStrip(p, offsetPath(p, off - w / 2), offsetPath(p, off + w / 2), w, colour, line);
  }
  /** strip of width w centred `off` m to the right of the path */
  strip(path: XY[], w: number, colour: THREE.Color, off = 0, lift = LIFT) {
    const p = drape(path, this.ground);
    if (p.length < 2) return;
    const L = offsetPath(p, off - w / 2), R = offsetPath(p, off + w / 2);
    const P = (q: XY) => [q[0], this.ground(q[0], q[1]) + lift, -q[1]];
    for (let i = 0; i < p.length - 1; i++) {
      // CCW seen from above in three coords
      this.gb.quad(P(L[i]), P(R[i]), P(R[i + 1]), P(L[i + 1]), colour);
    }
    if (this.far && this.farLine) this.farStrip(p, L, R, w, colour, this.farLine);
  }
  dashed(path: XY[], w: number, colour: THREE.Color, on: number, off: number, lateral = 0) {
    const cum = cumLen(path), L = cum[cum.length - 1];
    const line = this.farLine;
    if (line) this.farWhole(path, w, colour, lateral, { ...line, dash: [on, off] });
    this.farLine = null;
    for (let d = 0; d < L; d += on + off) this.strip(slice(path, cum, d, Math.min(d + on, L)), w, colour, lateral);
    this.farLine = line;
  }
  marking(m: Marking, floor = 0) {
    this.farLine = { floor: /^double/.test(m.style) ? floor * 0.7 : /^(solid|dashed|dotted)$/.test(m.style) ? floor : 0 };
    const c = new THREE.Color(PAINT[m.colour] ?? PAINT.white);
    const w = m.width || 0.12;
    const [on, off] = m.dash ?? (m.style === 'dotted' ? [0.4, 0.6] : [3, 9]);
    switch (m.style) {
      case 'hatch': case 'fill': this.hatch(m, c); break;
      case 'kerb': this.kerb(m.path, c); break;
      case 'bike': case 'sharrow': case 'arrow': this.symbol(m, c); break;
      case 'double': this.strip(m.path, w, c, -w * 1.4); this.strip(m.path, w, c, w * 1.4); break;
      case 'double_dashed': this.dashed(m.path, w, c, on, off, -w * 1.4); this.dashed(m.path, w, c, on, off, w * 1.4); break;
      case 'dashed': case 'dotted': this.dashed(m.path, w, c, on, off); break;
      default: this.strip(m.path, w, c);
    }
  }
  /**
   * Hatched buffer / gore (diagonal stripes inside the area, with its outline) or a solid fill (dense stripes along
   * the area's long axis). The area is a closed polygon, or a `band` m wide strip centred on the path, whose stripes
   * follow the path's bends.
   */
  hatch(m: Marking, c: THREE.Color) {
    const w = m.width || 0.12, fill = m.style === 'fill';
    const sw = fill ? 0.5 : w, pitch = fill ? 0.46 : Math.max(m.spacing ?? 1.5, sw * 1.5);
    const ang = THREE.MathUtils.degToRad(fill ? 0 : m.angle ?? 45);
    if (m.band) {
      const hb = m.band / 2, path = m.path;
      if (fill) { this.strip(path, m.band, c); return; }
      if (m.outline !== false) { this.strip(path, w, c, -hb + w / 2); this.strip(path, w, c, hb - w / 2); }
      // one stripe per `pitch` m along the path, from the left edge forward to the right edge at `angle`
      const cum = cumLen(path), L = cum[cum.length - 1], run = m.band / Math.tan(ang);
      for (let d = pitch / 2; d + run <= L + 1e-6; d += pitch) {
        const a = along(path, cum, d), b = along(path, cum, d + run);
        const pa: XY = [a.p[0] - a.t[1] * hb, a.p[1] + a.t[0] * hb], pb: XY = [b.p[0] + b.t[1] * hb, b.p[1] - b.t[0] * hb];
        this.strip([pa, pb], sw, c);
      }
      return;
    }
    const ring = m.path[0][0] === m.path[m.path.length - 1][0] && m.path[0][1] === m.path[m.path.length - 1][1] ? m.path.slice(0, -1) : m.path;
    if (ring.length < 3) return;
    if (!fill && m.outline !== false) this.strip([...ring, ring[0]], w, c);
    // axis: the longest edge; stripes at `ang` to it, clipped to the ring by even-odd crossings
    let best = -1, ax = 1, ay = 0;
    for (let i = 0; i < ring.length; i++) {
      const p = ring[i], q = ring[(i + 1) % ring.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (l > best) { best = l; ax = (q[0] - p[0]) / l; ay = (q[1] - p[1]) / l; }
    }
    const dx = ax * Math.cos(ang) - ay * Math.sin(ang), dy = ax * Math.sin(ang) + ay * Math.cos(ang); // stripe direction
    const nx = -dy, ny = dx;
    let n0 = Infinity, n1 = -Infinity;
    for (const p of ring) { const v = p[0] * nx + p[1] * ny; n0 = Math.min(n0, v); n1 = Math.max(n1, v); }
    for (let v = n0 + pitch / 2; v < n1; v += pitch) {
      const ts: number[] = [];
      for (let i = 0; i < ring.length; i++) {
        const p = ring[i], q = ring[(i + 1) % ring.length];
        const vp = p[0] * nx + p[1] * ny - v, vq = q[0] * nx + q[1] * ny - v;
        if ((vp < 0) === (vq < 0)) continue;
        const f = vp / (vp - vq), x = p[0] + (q[0] - p[0]) * f, y = p[1] + (q[1] - p[1]) * f;
        ts.push(x * dx + y * dy);
      }
      ts.sort((a, b) => a - b);
      for (let k = 0; k + 1 < ts.length; k += 2) {
        const P = (t: number): XY => [dx * t + nx * v, dy * t + ny * v];
        const inset = fill ? 0 : w * 0.5;
        if (ts[k + 1] - ts[k] > inset * 2 + 0.05) this.strip([P(ts[k] + inset), P(ts[k + 1] - inset)], sw, c);
      }
    }
  }
  /** paint over a kerb's face and top: the path runs along the kerb line with the roadway on its left */
  kerb(path: XY[], c: THREE.Color) {
    const p = drape(path, this.ground);
    if (p.length < 2) return;
    // [lateral offset (right = sidewalk), height] over the gutter edge, the 15 cm face and the top (curbProfile(1))
    const prof: [number, number][] = [[-0.028, 0.008], [-0.006, 0.156], [0.03, 0.176], [0.17, 0.176]];
    const offs = prof.map(([u]) => offsetPath(p, u));
    const P = (k: number, i: number) => { const [x, y] = offs[k][i]; return [x, this.ground(x, y) + prof[k][1], -y]; };
    for (let i = 0; i < p.length - 1; i++) for (let k = 0; k < prof.length - 1; k++) this.gb.quad(P(k, i), P(k + 1, i), P(k + 1, i + 1), P(k, i + 1), c);
  }
  /**
   * Painted symbols from path[0] (tail) to path[1] (tip): the bike-lane cyclist (side view, front wheel forward, the
   * top toward the left of the lane), a sharrow (cyclist under two chevrons), lane-use arrows.
   */
  symbol(m: Marking, c: THREE.Color) {
    const [t0, t1] = m.path;
    const L = Math.hypot(t1[0] - t0[0], t1[1] - t0[1]);
    if (L < 0.3) return;
    const fx = (t1[0] - t0[0]) / L, fy = (t1[1] - t0[1]) / L; // forward
    const rx = fy, ry = -fx; // right
    /** (forward from the tail, right of the axis) -> local xy */
    const W = (f: number, r: number): XY => [t0[0] + fx * f + rx * r, t0[1] + fy * f + ry * r];
    const line = (pts: [number, number][], w: number) => this.strip(pts.map(([f, r]) => W(f, r)), w, c);
    const tri = (a: [number, number], b: [number, number], d: [number, number]) => {
      const z = (q: XY) => this.ground(q[0], q[1]) + LIFT;
      const [A, B, D] = [W(...a), W(...b), W(...d)];
      // CCW seen from above in three coords (x, -y): order by the sign of the local-xy area
      const cr = (B[0] - A[0]) * (D[1] - A[1]) - (B[1] - A[1]) * (D[0] - A[0]);
      const [p, q] = cr > 0 ? [B, D] : [D, B];
      this.gb.tri([A[0], z(A), -A[1]], [p[0], z(p), -p[1]], [q[0], z(q), -q[1]], c);
      // from the air an arrow head is a stroke from its tip to its base, of its mean width
      if (this.far) this.farWhole([A, [(B[0] + D[0]) / 2, (B[1] + D[1]) / 2]], Math.hypot(B[0] - D[0], B[1] - D[1]) / 2, c, 0, {});
    };
    const bike = (f0: number, len: number) => {
      // drawn in (forward f, up u) with u toward the left; 1.76 x 1.37 units, centred on the axis
      const s = len / 1.76, uc = 0.66;
      const P = (f: number, u: number): [number, number] => [f0 + (f + 0.88) * s, -(u - uc) * s];
      const lw = 0.075 * s;
      for (const cf of [-0.55, 0.55]) {
        const ring: [number, number][] = [];
        for (let i = 0; i <= 16; i++) { const a = (i / 16) * Math.PI * 2; ring.push(P(cf + Math.cos(a) * 0.33, Math.sin(a) * 0.33)); }
        line(ring, lw);
      }
      line([P(-0.55, 0), P(-0.05, 0), P(-0.2, 0.5), P(-0.55, 0)], lw); // chain stay, seat tube, seat stay
      line([P(-0.2, 0.5), P(0.38, 0.52), P(-0.05, 0)], lw); // top tube, down tube
      line([P(0.55, 0), P(0.4, 0.62), P(0.5, 0.68)], lw); // fork, stem, bar
      line([P(-0.3, 0.58), P(-0.1, 0.58)], lw * 1.2); // saddle
      // rider: leg, torso, arm, head
      line([P(-0.15, 0.62), P(0.15, 0.36), P(0.0, 0.03)], lw * 1.3);
      line([P(-0.15, 0.62), P(0.14, 1.06)], lw * 1.6);
      line([P(0.14, 1.04), P(0.47, 0.7)], lw * 1.1);
      const [hf, hr] = P(0.28, 1.24), hw = W(hf, hr);
      this.disc(hw[0], hw[1], 0.13 * s, c, 12);
    };
    const chevron = (f: number, size: number) => {
      const w = 0.16 * size / 1.0;
      line([[f - 0.45 * size, -0.5 * size], [f, 0], [f - 0.45 * size, 0.5 * size]], w);
    };
    if (m.style === 'bike') { bike(0, L); return; }
    if (m.style === 'sharrow') {
      // MUTCD 9C-9: cyclist (55 % of the length) and two chevrons ahead of it
      bike(0, L * 0.52);
      chevron(L * 0.78, Math.min(1.0, L * 0.3));
      chevron(L * 0.98, Math.min(1.0, L * 0.3));
      return;
    }
    // lane-use arrows: shaft 0.15 m, head 0.5 m wide (scaled down below 2.4 m)
    const k = Math.min(1, L / 2.4), sw = 0.15 * k, hw = 0.28 * k, hl = Math.min(0.9 * k, L * 0.38);
    const kind = m.arrow ?? 'straight';
    const straight = kind === 'straight' || kind.startsWith('straight_');
    const turns = (kind === 'left' || kind === 'straight_left' || kind === 'left_right' ? [-1] : []).concat(kind === 'right' || kind === 'straight_right' || kind === 'left_right' ? [1] : []);
    const fk = straight ? L * 0.42 : L - 0.45 * k - hl * 0.4; // where a turn shaft leaves the stem
    line([[0, 0], [straight ? L - hl + 0.02 : fk, 0]], sw);
    if (straight) tri([L, 0], [L - hl, -hw], [L - hl, hw]);
    for (const sgn of turns) {
      const rho = 0.45 * k, pts: [number, number][] = [];
      for (let i = 0; i <= 6; i++) { const a = (i / 6) * Math.PI / 2; pts.push([fk + Math.sin(a) * rho, sgn * (rho - Math.cos(a) * rho)]); }
      pts.push([fk + rho, sgn * (rho + 0.05)]);
      line(pts, sw);
      const tipR = sgn * (rho + 0.05 + hl);
      tri([fk + rho, tipR], [fk + rho - hw, sgn * (rho + 0.05)], [fk + rho + hw, sgn * (rho + 0.05)]);
    }
  }
  crosswalk(cw: Crosswalk) {
    const c = new THREE.Color(PAINT.white);
    const dx = cw.b[0] - cw.a[0], dy = cw.b[1] - cw.a[1];
    const L = Math.hypot(dx, dy);
    if (L < 0.5) return;
    const tx = dx / L, ty = dy / L, nx = ty, ny = -tx;
    const hw = cw.width / 2;
    if (cw.style !== 'lines') {
      const bar = 0.6, gap = 0.6;
      const n = Math.max(1, Math.floor((L - 0.2 + gap) / (bar + gap)));
      const s0 = (L - (n * bar + (n - 1) * gap)) / 2;
      this.farLine = null;
      this.farWhole([[cw.a[0] + tx * s0, cw.a[1] + ty * s0], [cw.b[0] - tx * s0, cw.b[1] - ty * s0]], cw.width, c, 0, { dash: [bar, gap] });
      for (let k = 0; k < n; k++) {
        const s = s0 + k * (bar + gap) + bar / 2;
        const px = cw.a[0] + tx * s, py = cw.a[1] + ty * s;
        this.strip([[px - nx * hw, py - ny * hw], [px + nx * hw, py + ny * hw]], bar, c);
      }
    }
    this.farLine = {};
    if (cw.style !== 'zebra') {
      for (const sgn of [-1, 1]) {
        const ox = nx * (hw + 0.15) * sgn, oy = ny * (hw + 0.15) * sgn;
        this.strip([[cw.a[0] + ox, cw.a[1] + oy], [cw.b[0] + ox, cw.b[1] + oy]], 0.3, c);
      }
    }
  }
  disc(x: number, y: number, r: number, colour: THREE.Color, seg = 16, lift = LIFT + 0.004) {
    const z = (px: number, py: number) => this.ground(px, py) + lift;
    for (let i = 0; i < seg; i++) {
      const a0 = (i / seg) * Math.PI * 2, a1 = ((i + 1) / seg) * Math.PI * 2;
      const p0: XY = [x + Math.cos(a0) * r, y + Math.sin(a0) * r], p1: XY = [x + Math.cos(a1) * r, y + Math.sin(a1) * r];
      this.gb.tri([x, z(x, y), -y], [p0[0], z(...p0), -p0[1]], [p1[0], z(...p1), -p1[1]], colour);
    }
  }
  rect(x: number, y: number, headingDeg: number, w: number, d: number, colour: THREE.Color, lift = LIFT + 0.004) {
    // a strip of width d along the rect's right axis (w long), centred on (x, y)
    const h = THREE.MathUtils.degToRad(headingDeg), rx = Math.cos(h) * w / 2, ry = -Math.sin(h) * w / 2;
    this.strip([[x - rx, y - ry], [x + rx, y + ry]], d, colour, 0, lift);
  }
}

function paintMaterial() {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  mat.onBeforeCompile = (s) => {
    s.uniforms.uPaintFade = uPaintFade;
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vPW;\nuniform vec2 uPaintFade;\n${GLSL_NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          if (distance(vPW, cameraPosition) > uPaintFade.y) discard; // the far paint has taken over (farPaint.ts)
          vec2 p = vPW.xz;
          float wear = lsNoise(p * 0.9) * 0.6 + lsNoise(p * 7.0) * 0.4;
          float grit = lsHash12(floor(p * 70.0));
          if (wear * 0.75 + grit * 0.35 > 0.86) discard;
          diffuseColor.rgb *= 0.88 + 0.12 * lsNoise(p * 3.0);
        }`);
  };
  mat.customProgramCacheKey = () => 'cmusim-paint';
  return finalizeMaterial(mat, 'ground');
}

function decalMaterial() {
  return finalizeMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.3, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), 'ground');
}

export interface StreetOptions { markings: Marking[]; crosswalks: Crosswalk[] }

export function buildStreets(streets: Streets, extra: StreetOptions, ground: Ground, coarse?: Ground): THREE.Group {
  const t0 = performance.now();
  const g = new THREE.Group();
  g.name = 'streets';
  const far = new FarPaint(), onRoad = roadTest(streets.roads);
  const paint = new Decals(ground, far, coarse);
  for (const m of streets.markings) paint.marking(m, ROAD_PX);
  for (const m of extra.markings) paint.marking(m, m.path.length && m.path.every(onRoad) ? ROAD_PX : 0);
  for (const c of [...streets.crosswalks, ...extra.crosswalks]) paint.crosswalk(c);
  const air = far.mesh('streets:far');
  if (air) g.add(air);
  // worn paint near the camera only (DRAW_DIST.lane), iron decals and curbs by quality
  for (const l of lodByTile('streets:paint', paint.gb.meshes('streets:paint', paintMaterial(), false), 'lane')) g.add(l);

  const iron = new Decals(ground);
  const ironC = new THREE.Color('#3a3a3c'), rim = new THREE.Color('#58585a'), slot = new THREE.Color('#151516');
  for (const f of streets.fixtures) {
    if (f.type === 'manhole') {
      iron.disc(f.x, f.y, 0.36, rim);
      iron.disc(f.x, f.y, 0.31, ironC, 16, LIFT + 0.006);
    } else {
      iron.rect(f.x, f.y, f.heading, 0.9, 0.45, rim);
      for (let k = 0; k < 6; k++) {
        const h = THREE.MathUtils.degToRad(f.heading);
        const o = (k - 2.5) * 0.13;
        iron.rect(f.x + Math.cos(h) * o, f.y - Math.sin(h) * o, f.heading, 0.05, 0.36, slot, LIFT + 0.007);
      }
    }
  }
  for (const l of lodByTile('streets:fixtures', iron.gb.meshes('streets:fixtures', decalMaterial(), false), 'paint')) g.add(l);

  // curbs: roadway on the LEFT of the path (u < 0), sidewalk on the right (u > 0)
  const cb = new TiledBuilder();
  for (const c of streets.curbs as CurbRun[]) buildCurb(cb, c, ground);
  const curbMat = finalizeMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }), 'hard');
  for (const l of lodByTile('streets:curbs', cb.meshes('streets:curbs', curbMat, false), 'detail')) g.add(l);
  freeze(g, false);
  measureStep('streets', t0);
  return g;
}

// ---------------------------------------------------------------------------- curbs
/**
 * streets.json curb run (see pipeline/build_ground.py); `drops` = [s0, s1, kind] arc-length intervals, `soft` = [s0, s1]
 * intervals with unpaved ground (a tree lawn) right behind the kerb (pipeline/sidewalks.py)
 */
export interface CurbRun { path: XY[]; closed?: boolean; drops?: [number, number, string][]; soft?: [number, number][] }

/** length of the ramp between full height and a drop, and of the taper at an open end (m) */
const FLARE = 1.2, TAPER = 0.9;
/** length of the blend between the sloped back (paving behind) and the short back (lawn behind), m */
const SOFT_RAMP = 0.5;
const CURB_C = {
  gutter: new THREE.Color('#a8a49b'), face: new THREE.Color('#bdb8ae'), top: new THREE.Color('#cbc6bc'), back: new THREE.Color('#c4bfb5'),
};
const CURB_BANDS = [CURB_C.back, CURB_C.top, CURB_C.top, CURB_C.face, CURB_C.gutter];

/**
 * Cross-section at raise k (1 = full 15 cm kerb, 0 = dropped flush), right (sidewalk) to left (road):
 * [lateral offset m, height above the terrain m]. Dropped, the back slope pulls in and sinks so the
 * tactile pad painted on the ground behind the ramp stays visible. With lawn behind it (g = 1) the back is short and
 * steep, so the grass meets the kerb instead of a concrete slope. With paving behind it buildCurb() carries the top level
 * to the walk instead of using these heights.
 */
function curbProfile(k: number, g = 0): [number, number][] {
  const top = 0.016 + 0.154 * k, face = 0.014 + 0.136 * k;
  const back = (0.3 + 0.7 * k) * (1 - g) + (0.2 + 0.1 * k) * g;
  return [[back, -0.02 + 0.032 * k], [0.16, top], [0.03, top], [0.0, face], [-0.02, 0.012], [-0.42, 0.006]];
}

const smooth = (t: number) => { const x = Math.min(Math.max(t, 0), 1); return x * x * (3 - 2 * x); };

/** 0 inside any of the intervals, easing up to 1 over `r` m outside them */
function away(s: number, ivs: readonly (readonly [number, number, ...unknown[]])[], r: number) {
  let k = 1;
  for (const [a, b] of ivs) k = Math.min(k, s >= a && s <= b ? 0 : smooth((s < a ? a - s : s - b) / r));
  return k;
}

/** offset of a polyline that wraps around (closed: last point == first) */
function offsetRing(path: XY[], off: number, closed: boolean): XY[] {
  if (!closed || path.length < 3) return offsetPath(path, off);
  const n = path.length;
  const o = offsetPath([path[n - 2], ...path, path[1]], off).slice(1, n + 1);
  o[n - 1] = o[0];
  return o;
}

function buildCurb(gb: TiledBuilder, c: CurbRun, ground: Ground) {
  const closed = Boolean(c.closed) && c.path.length > 2;
  const src = closed && (c.path[0][0] !== c.path[c.path.length - 1][0] || c.path[0][1] !== c.path[c.path.length - 1][1]) ? [...c.path, c.path[0]] : c.path;
  const draped = drape(src, ground);
  if (draped.length < 2) return;
  const drops = c.drops ?? [];
  // add stations through the flares and end tapers so the height ramps are smooth
  const cum = cumLen(draped), L = cum[cum.length - 1];
  const extra: number[] = [];
  const ramp = (a: number, b: number) => { const n = Math.ceil((b - a) / 0.2); for (let q = 0; q <= n; q++) extra.push(a + ((b - a) * q) / n); };
  for (const [a, b] of drops) { ramp(a - FLARE, a); ramp(b, b + FLARE); }
  const soft = c.soft ?? [];
  for (const [a, b] of soft) { ramp(a - SOFT_RAMP, a); ramp(b, b + SOFT_RAMP); }
  if (!closed) { ramp(0, TAPER); ramp(L - TAPER, L); }
  const st = [...cum, ...extra.filter((v) => v > 0 && v < L)].sort((x, y) => x - y);
  const path: XY[] = [], ss: number[] = [];
  let seg = 1;
  for (const v of st) {
    if (ss.length && v - ss[ss.length - 1] < 0.02) continue;
    while (seg < cum.length - 1 && cum[seg] < v) seg++;
    const a = draped[seg - 1], b = draped[seg];
    const f = Math.min(Math.max((v - cum[seg - 1]) / (cum[seg] - cum[seg - 1] || 1), 0), 1);
    path.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]);
    ss.push(v);
  }
  if (closed) { path[path.length - 1] = path[0]; }
  const n = path.length;
  if (n < 2) return;
  // kerb raise (0..1): drops with smooth flares, tapered open ends; soft (0..1): lawn behind
  const ks = ss.map((v) => Math.min(away(v, drops, FLARE), closed ? 1 : Math.min(smooth(v / TAPER), smooth((L - v) / TAPER))));
  const profs = ks.map((k, i) => curbProfile(k, 1 - away(ss[i], soft, SOFT_RAMP)));
  const P = profs[0].length;
  // per profile point: offset polylines at the full-kerb and dropped offsets, blended per station
  const offs = new Map<number, XY[]>();
  const offAt = (u: number) => { let o = offs.get(u); if (!o) { o = offsetRing(path, u, closed); offs.set(u, o); } return o; };
  const full = curbProfile(1), flat = curbProfile(0);
  const V = (i: number, k: number): number[] => {
    const u = profs[i][k][0];
    const a = offAt(full[k][0])[i], b = offAt(flat[k][0])[i];
    const t = full[k][0] === flat[k][0] ? 0 : (u - full[k][0]) / (flat[k][0] - full[k][0]);
    const x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t;
    return [x, ground(x, y) + profs[i][k][1], -y];
  };
  // paving behind: the kerb's top runs level with the walk (the terrain rises to it under the kerb's back, see
  // pipeline/condition_terrain.py), at least a low kerb over the gutter
  const rows = path.map((p, i) => {
    const row = profs[i].map((_, k) => V(i, k));
    const g = 1 - away(ss[i], soft, SOFT_RAMP);
    if (g < 1) {
      const level = Math.max(row[0][1] + 0.006, ground(p[0], p[1]) + 0.016 + 0.09 * ks[i]);
      for (const k of [1, 2, 3]) row[k][1] = row[k][1] * g + (level - (k === 3 ? 0.02 * ks[i] : 0)) * (1 - g);
    }
    return row;
  });
  for (let i = 0; i < n - 1; i++) {
    for (let k = 0; k < P - 1; k++) {
      // profile runs right -> left over the top: (i,k),(i+1,k),(i+1,k+1),(i,k+1) is CCW from outside
      gb.quad(rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1], CURB_BANDS[k]);
    }
  }
}
