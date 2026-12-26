/**
 * The lamp field: what every lamp on the map gives every place, baked once at load into a two-layer texture that all
 * materials read at night (CM_LAMPS, lampChunk.ts). It holds the diffuse light of all lamps, near and far, so there is
 * no hand-over at a distance and nothing to pick or sort per frame; the pooled point lights only add glints.
 *
 * Each fixture type has its own light (LAMP_KINDS). Light stops at buildings: a place behind a wall gets none, nor does the
 * ground under a building's footprint beyond the first metre or so, so nothing creeps into arcades or through walls.
 *
 *   layer 0  rgb = sqrt( light on level ground / E_MAX ), a = when it comes on (0 .. STREET: dusk order, 1: sports lights)
 *   layer 1  rg = mean direction to the light (x, z; 0.5 = none), b = its height over the ground / H_MAX, a = its height (y)
 *
 * From layer 1 a wall, a person or a tree crown works out its own distance and angle to the lamp (lampAt below, the same
 * arithmetic as the shader's). Two channels of colour temperature mix where pools meet. Plain numbers, no three.js, so node
 * can test it: src/render/tests/lampField.test.mjs. Units: candela and metres as three's PointLight has them.
 */
export type LampKind = 'lantern' | 'twin' | 'globe' | 'cobra' | 'sodium' | 'gooseneck' | 'bollard' | 'sports' | 'string' | 'door' | 'porch' | 'wash';

interface KindSpec {
  /** linear colour, brightest channel 1 (paler than the true black-body colour: the eye adapts to lamp light) */
  colour: readonly [number, number, number];
  /** intensity straight down (cd) for a head at `h` m; a taller or shorter one scales with (its height / h)^1.5 */
  cd: number; h: number;
  /** reach (m) */
  r: number;
  /** extra intensity towards the side (street optics throw light along the road) */
  side: number;
  /** shielded: no light above this elevation (sine, seen from the ground); 0 = shines all round */
  cut: number;
  /** may be one of the pooled point lights (glints on wet and smooth surfaces) */
  glint: boolean;
}

/** the older sodium lights on wooden poles; 3000-3500 K LEDs elsewhere (docs/LIGHTING.md has the evidence) */
export const LAMP_KINDS: Record<LampKind, KindSpec> = {
  lantern: { colour: [1, 0.74, 0.46], cd: 26, h: 4.1, r: 16, side: 0.2, cut: 0, glint: true },
  twin: { colour: [1, 0.74, 0.46], cd: 16, h: 4.1, r: 16, side: 0.2, cut: 0, glint: true }, // each head of a double lamp
  globe: { colour: [1, 0.76, 0.5], cd: 18, h: 3.6, r: 14, side: 0, cut: 0, glint: true },
  cobra: { colour: [1, 0.81, 0.59], cd: 85, h: 9.7, r: 28, side: 1, cut: 0.2, glint: true },
  sodium: { colour: [1, 0.58, 0.24], cd: 58, h: 8.3, r: 25, side: 0.8, cut: 0.15, glint: true },
  gooseneck: { colour: [1, 0.78, 0.54], cd: 28, h: 4.7, r: 14, side: 0.3, cut: 0.25, glint: true },
  bollard: { colour: [1, 0.76, 0.5], cd: 1.7, h: 0.82, r: 5, side: 0.6, cut: 0, glint: false },
  sports: { colour: [1, 0.97, 0.92], cd: 1.25, h: 22, r: 52, side: 0, cut: 0.2, glint: true },
  string: { colour: [1, 0.7, 0.42], cd: 16, h: 4, r: 13, side: 0, cut: 0, glint: true },
  door: { colour: [1, 0.74, 0.47], cd: 9, h: 2.8, r: 9, side: 0.2, cut: 0, glint: true },
  porch: { colour: [1, 0.66, 0.36], cd: 3.5, h: 2.4, r: 6, side: 0, cut: 0, glint: false },
  wash: { colour: [1, 0.66, 0.38], cd: 0.5, h: 0.65, r: 4.5, side: 0, cut: 0, glint: false },
};
export const KIND_NAMES = Object.keys(LAMP_KINDS) as LampKind[];

export interface Lamp {
  x: number; y: number; z: number;
  kind: LampKind;
  /** the way it faces (x, z; unit length): the pitch for sports lights, out of the building for a door */
  fx?: number; fz?: number;
}

/** size of a texel (m) */
export const CELL = 1.5;
export const E_MAX = 4, H_MAX = 25.5;
/** street lamps' part of the switch-on axis; the rest up to 1 is the share of light that sports lights give */
export const STREET = 0.2;
/** night (0..1, env.ts) at which the first lamp comes on, how much later the last one, and how long one takes */
export const DUSK = { first: 0.1, spread: 0.35, warm: 0.05 };
/** brightest a surface close to a head gets */
const NEAR_MAX = 6;
/** the same for leaves: a crown beside a street light must not turn lime */
const LEAF_MAX = 0.55;
/** how far lamp light on leaves goes towards white: warm light on green would come out a yellow green */
const LEAF_PALE = 0.6;
/** closest distance² (m²) a surface counts as being from a head */
const NEAR2 = 0.6;
/** how far the shader looks in front of a surface (m), so a wall never reads what is behind it */
export const LOOK = 0.8;

const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** 0..1, fixed for a place: which lamps come on first */
export function duskOrder(x: number, z: number): number {
  const s = Math.sin(Math.round(x) * 12.9898 + Math.round(z) * 78.233) * 43758.5453;
  return s - Math.floor(s);
}
/** how far a lamp at `order` 0..1 is on when it is this dark */
export const lampOn = (order: number, night: number) => smooth(DUSK.first + order * DUSK.spread, DUSK.first + order * DUSK.spread + DUSK.warm, night);

/** intensity (cd) of a head `h` m over the ground, straight down */
export function headCd(kind: LampKind, h: number): number {
  const k = LAMP_KINDS[kind];
  return k.cd * (kind === 'sports' ? 1 : Math.min(1.6, Math.max(0.3, h / k.h)) ** 1.5);
}

/** Light on level ground at (dx, dz) from a lamp `h` m above it: brightest channel, before walls. */
export function lampGround(l: Lamp, cd: number, h: number, dx: number, dz: number): number {
  const k = LAMP_KINDS[l.kind], o2 = dx * dx + dz * dz;
  if (h < 0.1 || o2 >= k.r * k.r) return 0;
  const edge = 1 - o2 / (k.r * k.r), out = l.fx === undefined ? 0 : dx * l.fx + dz * l.fz!;
  if (l.kind === 'sports') {
    // floodlights are aimed at the pitch, 1.3 mast heights out, not at the foot of the mast
    const across = dx * -(l.fz ?? 0) + dz * (l.fx ?? 0), a = (out - 1.3 * h) / (0.85 * h), b = across / (1.05 * h);
    return cd * Math.exp(-a * a - b * b) * edge;
  }
  if ((l.kind === 'door' || l.kind === 'porch') && out < -1) return 0;
  const d2 = Math.max(o2 + h * h, NEAR2), up = h / Math.sqrt(o2 + h * h);
  return cd * up / d2 * (1 + k.side * (1 - up * up)) * (k.cut ? smooth(k.cut, k.cut + 0.2, up) : 1) * edge * edge;
}

// ------------------------------------------------------------------------------------------------ buildings

export interface Footprint { /** x east, y north */ outer: ArrayLike<readonly [number, number]>; /** height of its roof (y) */ top: number }

/** Buildings as a grid of roof heights: where light can't pass. */
export class Solids {
  static readonly CELL = 1;
  readonly top: Float32Array;
  /** cells with a building in the rectangle from the origin (summed), to skip the walk where there are none */
  private readonly sum: Int32Array;
  readonly x0: number; readonly z0: number;
  readonly w: number; readonly h: number;
  constructor(x0: number, z0: number, w: number, h: number, prints: Footprint[]) {
    this.x0 = x0; this.z0 = z0; this.w = w; this.h = h;
    this.top = new Float32Array(w * h).fill(-1e9);
    for (const p of prints) this.fill(p);
    // one cell off all round: a lamp on a wall mustn't be cut off by the wall's own ragged edge in the grid
    const full = this.top.slice();
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const at = j * w + i;
      if (full[at] < -1e8) continue;
      this.top[at] = Math.min(full[at], i ? full[at - 1] : -1e9, i < w - 1 ? full[at + 1] : -1e9, j ? full[at - w] : -1e9, j < h - 1 ? full[at + w] : -1e9);
    }
    this.sum = new Int32Array((w + 1) * (h + 1));
    for (let j = 0; j < h; j++) for (let i = 0, run = 0; i < w; i++) {
      if (this.top[j * w + i] > -1e8) run++;
      this.sum[(j + 1) * (w + 1) + i + 1] = this.sum[j * (w + 1) + i + 1] + run;
    }
  }
  private fill(p: Footprint) {
    const n = p.outer.length, { x0, z0, w, h, top } = this;
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < n; i++) { lo = Math.min(lo, -p.outer[i][1]); hi = Math.max(hi, -p.outer[i][1]); }
    const xs: number[] = [];
    for (let j = Math.max(0, Math.floor(lo - z0)); j <= Math.min(h - 1, Math.ceil(hi - z0)); j++) {
      const z = z0 + j + 0.5;
      xs.length = 0;
      for (let i = 0; i < n; i++) {
        const [ax, ay] = p.outer[i], [bx, by] = p.outer[(i + 1) % n];
        if ((-ay <= z) !== (-by <= z)) xs.push(ax + (bx - ax) * (z + ay) / (ay - by));
      }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) {
        for (let i = Math.max(0, Math.ceil(xs[k] - x0 - 0.5)); i <= Math.min(w - 1, Math.floor(xs[k + 1] - x0 - 0.5)); i++) top[j * w + i] = Math.max(top[j * w + i], p.top);
      }
    }
  }
  roof(x: number, z: number): number {
    const i = Math.floor(x - this.x0), j = Math.floor(z - this.z0);
    return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1e9 : this.top[j * this.w + i];
  }
  /** is there any building in the box between two places? */
  any(xa: number, za: number, xb: number, zb: number): boolean {
    const { w, h, x0, z0, sum } = this, W = w + 1;
    const i0 = Math.min(w, Math.max(0, Math.floor(Math.min(xa, xb) - x0))), i1 = Math.min(w, Math.max(0, Math.floor(Math.max(xa, xb) - x0) + 1));
    const j0 = Math.min(h, Math.max(0, Math.floor(Math.min(za, zb) - z0))) * W, j1 = Math.min(h, Math.max(0, Math.floor(Math.max(za, zb) - z0) + 1)) * W;
    return sum[j1 + i1] - sum[j0 + i1] - sum[j1 + i0] + sum[j0 + i0] > 0;
  }
  /**
   * Does a building stand between a lamp and a place on the ground (its outer metre is let pass, see above)? A lamp that stands inside a footprint (under an arcade, on a porch) lights what is around it there.
   */
  blocks(lx: number, ly: number, lz: number, x: number, y: number, z: number): boolean {
    if (!this.any(lx, lz, x, z)) return false;
    const dx = x - lx, dz = z - lz, d = Math.sqrt(dx * dx + dz * dz), n = Math.ceil(d);
    let inside = this.roof(lx, lz) > ly;
    for (let k = 1; k <= n; k++) {
      const t = k / n, solid = this.roof(lx + dx * t, lz + dz * t) > ly + (y - ly) * t;
      if (inside) { if (!solid) inside = false; else if (t * d > 5) return true; continue; }
      if (solid) return true;
    }
    return false;
  }
}

// ------------------------------------------------------------------------------------------------ the bake

export interface LampField {
  /** RGBA8, layer 0 then layer 1 */
  data: Uint8Array;
  w: number; h: number;
  x0: number; z0: number;
  /** size of a texel (m); above CELL only if the map would be larger than MAX_SIDE */
  cell: number;
  /** layer 1's a: lowest lamp (y) and the range up to the highest */
  y0: number; yr: number;
}
const MAX_SIDE = 2048, BAND = 64;

export function bakeLampField(lamps: readonly Lamp[], ground: ((x: number, z: number) => number) | null, solids: Solids | null): LampField | null {
  const steps = bakeSteps(lamps, ground, solids);
  for (;;) { const s = steps.next(); if (s.done) return s.value; }
}

/** The same bake in small steps (a millisecond or two each), for when the lamps change while the player is moving. */
export function* bakeSteps(lamps: readonly Lamp[], ground: ((x: number, z: number) => number) | null, solids: Solids | null): Generator<void, LampField | null> {
  if (!lamps.length) return null;
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const l of lamps) {
    const r = LAMP_KINDS[l.kind].r + 2 * CELL;
    x0 = Math.min(x0, l.x - r); x1 = Math.max(x1, l.x + r);
    z0 = Math.min(z0, l.z - r); z1 = Math.max(z1, l.z + r);
    y0 = Math.min(y0, l.y); y1 = Math.max(y1, l.y);
  }
  const cell = Math.max(CELL, (x1 - x0) / MAX_SIDE, (z1 - z0) / MAX_SIDE), yr = Math.max(1, y1 - y0);
  const w = Math.ceil((x1 - x0) / cell), h = Math.ceil((z1 - z0) / cell);
  const data = new Uint8Array(w * h * 8), layer = w * h * 4;
  new Uint32Array(data.buffer, layer).fill(0x00008080); // (little-endian r g b a: no direction, no height)
  const info = lamps.map((l) => {
    const k = LAMP_KINDS[l.kind], H = ground ? Math.max(0.3, l.y - ground(l.x, l.z)) : k.h;
    return { l, k, cd: headCd(l.kind, H), foot: l.y - H, walls: !!solids?.any(l.x - k.r, l.z - k.r, l.x + k.r, l.z + k.r), order: l.kind === 'sports' ? 1 : duskOrder(l.x, l.z) * STREET };
  });
  yield;
  const spread = (from: number, to: number) => { for (let c = 0; c < 4; c++) data[to + c] = data[from + c]; data[to - layer + 3] = data[from - layer + 3]; };
  // a band of rows at a time keeps the sums small: r g b, direction x z, height, y, order, weight
  const N = 9, acc = new Float32Array(w * BAND * N), floor = new Float32Array(w * BAND), touched = new Int32Array(w * BAND);
  for (let j0 = 0; j0 < h; j0 += BAND) {
    const rows = Math.min(BAND, h - j0);
    acc.fill(0);
    floor.fill(NaN);
    let n = 0;
    for (const { l, k, cd, foot, walls, order } of info) {
      const u0 = Math.max(0, Math.floor((l.x - k.r - x0) / cell)), u1 = Math.min(w - 1, Math.ceil((l.x + k.r - x0) / cell));
      const v0 = Math.max(j0, Math.floor((l.z - k.r - z0) / cell)), v1 = Math.min(j0 + rows - 1, Math.ceil((l.z + k.r - z0) / cell));
      if (v0 <= v1) yield;
      for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) {
        const x = x0 + (u + 0.5) * cell, z = z0 + (v + 0.5) * cell, dx = x - l.x, dz = z - l.z, at = (v - j0) * w + u;
        if (dx * dx + dz * dz >= k.r * k.r) continue;
        if (Number.isNaN(floor[at])) floor[at] = ground ? ground(x, z) : foot;
        const H = l.y - floor[at], e = lampGround(l, cd, H, dx, dz);
        if (e < 1e-4 || (walls && solids!.blocks(l.x, l.y, l.z, x, floor[at], z))) continue;
        const d = Math.sqrt(dx * dx + dz * dz + H * H), o = at * N;
        if (!acc[o + 8]) touched[n++] = at;
        acc[o] += e * k.colour[0]; acc[o + 1] += e * k.colour[1]; acc[o + 2] += e * k.colour[2];
        acc[o + 3] -= e * dx / d; acc[o + 4] -= e * dz / d;
        acc[o + 5] += e * H; acc[o + 6] += e * l.y; acc[o + 7] += e * order; acc[o + 8] += e;
      }
    }
    for (let t = 0; t < n; t++) {
      if (t % 8192 === 0) yield;
      const i = touched[t], o = i * N, e = acc[o + 8], a = (j0 * w + i) * 4, b = a + layer;
      for (let c = 0; c < 3; c++) data[a + c] = Math.round(Math.sqrt(Math.min(1, acc[o + c] / E_MAX)) * 255);
      data[a + 3] = Math.round(acc[o + 7] / e * 255);
      data[b] = Math.round(128 + acc[o + 3] / e * 127); data[b + 1] = Math.round(128 + acc[o + 4] / e * 127);
      data[b + 2] = Math.round(Math.min(1, acc[o + 5] / e / H_MAX) * 255);
      data[b + 3] = Math.round((acc[o + 6] / e - y0) / yr * 255);
    }
    // the dark texels round a pool take its direction and height: the filter must not pull its edge towards zero
    for (let t = 0; t < n; t++) {
      if (t % 8192 === 0) yield;
      const i = touched[t], u = i % w, b = layer + (j0 * w + i) * 4;
      if (u && !acc[(i - 1) * N + 8]) spread(b, b - 4);
      if (u < w - 1 && !acc[(i + 1) * N + 8]) spread(b, b + 4);
      if (i >= w && !acc[(i - w) * N + 8]) spread(b, b - w * 4);
      if (i < (rows - 1) * w && !acc[(i + w) * N + 8]) spread(b, b + w * 4);
    }
  }
  return { data, w, h, x0, z0, cell, y0, yr };
}

// ------------------------------------------------------------------------------------------------ reading it

function texel(f: LampField, layer: number, x: number, z: number): [number, number, number, number] {
  const u = (x - f.x0) / f.cell - 0.5, v = (z - f.z0) / f.cell - 0.5, i = Math.floor(u), j = Math.floor(v), out: [number, number, number, number] = [0, 0, 0, 0];
  for (const [di, dj, k] of [[0, 0, (1 - u + i) * (1 - v + j)], [1, 0, (u - i) * (1 - v + j)], [0, 1, (1 - u + i) * (v - j)], [1, 1, (u - i) * (v - j)]]) {
    const a = (layer * f.w * f.h + Math.min(f.h - 1, Math.max(0, j + dj)) * f.w + Math.min(f.w - 1, Math.max(0, i + di))) * 4;
    for (let c = 0; c < 4; c++) out[c] += f.data[a + c] / 255 * k;
  }
  return out;
}

/** share of the light at a texel that is on: `a` of layer 0, how dark it is, and the sports lights' switch (0..1) */
export function fieldOn(a: number, night: number, sports: number): number {
  const s = Math.min(1, Math.max(0, (a - STREET) / (1 - STREET)));
  return lampOn(Math.min(a, STREET) / STREET, night) * (1 - s) + sports * s;
}

/**
 * Light (rgb irradiance) on a surface at p facing n, as CM_LAMPS works it out; `level` = it is the ground itself.
 * `wrap` is the foliage term (light passes round leaves).
 */
export function lampAt(f: LampField, p: readonly number[], n: readonly number[], night = 1, sports = 1, level = false, wrap = false): [number, number, number] {
  const x = p[0] + (level ? 0 : n[0] * LOOK), z = p[2] + (level ? 0 : n[2] * LOOK);
  const A = texel(f, 0, x, z), on = fieldOn(A[3], night, sports);
  const E = [0, 1, 2].map((c) => A[c] * A[c] * E_MAX * on) as [number, number, number];
  if (level || Math.max(...E) <= 0) return E;
  const B = texel(f, 1, x, z), dx = (B[0] - 128 / 255) * 2.008, dz = (B[1] - 128 / 255) * 2.008, H = Math.max(B[2] * H_MAX, 0.3);
  const dy = Math.sqrt(Math.max(1 - dx * dx - dz * dz, 0.02)), ox = dx * H / dy, oz = dz * H / dy;
  const l = [ox + x - p[0], f.y0 + B[3] * f.yr - p[1], oz + z - p[2]];
  const d2 = Math.max(l[0] ** 2 + l[1] ** 2 + l[2] ** 2, NEAR2), d = Math.sqrt(d2), up = l[1] / d;
  let nl = (l[0] * n[0] + l[1] * n[1] + l[2] * n[2]) / d;
  nl = wrap ? Math.max(0, nl * 0.4 + 0.2) : Math.max(0, nl);
  // what the head sends up: a lantern glows all round, a street light is shielded
  const above = 0.3 + (0.03 - 0.3) * smooth(5, 8, H);
  const k = (ox * ox + oz * oz + H * H) / dy * nl / d2 * (above + (1 - above) * smooth(-0.1, 0.25, up));
  const top = Math.max(...E) * k, most = wrap ? LEAF_MAX : NEAR_MAX, cap = top > most ? most / top : 1;
  const grey = (E[0] + E[1] + E[2]) / 3;
  return E.map((e) => (wrap ? e + (grey - e) * LEAF_PALE : e) * k * cap) as [number, number, number];
}
/** what one pooled point light needs to stand for this lamp's glints: candela (half: the lens is no point) and range */
export const glint = (l: Lamp, h: number) => ({ cd: l.kind === 'sports' ? 400 : headCd(l.kind, h) * 0.5, range: LAMP_KINDS[l.kind].r * 1.2 });
export const FIELD_NEAR = { max: NEAR_MAX, leaf: LEAF_MAX, pale: LEAF_PALE, d2: NEAR2 };
