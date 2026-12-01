import * as THREE from 'three';
import type { GroundFeature, Tree } from './data';
import { envUniforms } from './env';
import { finalizeMaterial } from './render/materials';
import { seasonUniforms } from './landscape/season';
import { GLSL_NOISE } from './landscape/util';

/**
 * Ground cover for the terrain, owned by the landscape renderer.
 *
 * Instead of one colour canvas, ground classes are rasterised into a 4096² class-ID map
 * (R = material slot, G = pattern angle; ≈0.14 m/px) with an exact scanline fill (no
 * anti-aliasing, so IDs never blend). The terrain shader reads the four nearest texels,
 * blends the two dominant slots along the bilinear indicator contour (crisp, sub-texel,
 * anti-aliased edges where paving meets lawn) and evaluates per-slot procedural detail in
 * world space: paver/slab joint grids, running bond, herringbone, basketweave, flagstone,
 * asphalt grain + crack seal + patches, mown lawn variation and stripes, mulch, gravel,
 * planks, track rubber, tactile domes, water ripples. Detail fades by pixel footprint into a
 * mip-mapped 2048² average-colour map for distance (no shimmer, cheap far away).
 *
 * Feature order: OSM ground cover then landscape surfaces (later on top).
 */

export const PAT = {
  plain: 0, grass: 1, asphalt: 2, slabs: 3, grid: 4, running_bond: 5, herringbone: 6, basketweave: 7,
  flagstone: 8, mulch: 9, gravel: 10, planks: 11, track: 12, turf: 13, water: 14, tactile: 15, soil: 16,
  forest: 17, stripes: 18,
} as const;
type PatName = keyof typeof PAT;
/** spec `pattern` values -> shader pattern */
const SPEC_PATTERN: Record<string, PatName> = {
  none: 'plain', slabs: 'slabs', grid: 'grid', running_bond: 'running_bond', herringbone: 'herringbone',
  basketweave: 'basketweave', flagstone: 'flagstone', planks: 'planks', stripes: 'stripes',
};

interface ClassDef {
  colour: string;
  pattern: PatName;
  /** [length along the pattern angle, width across] m */
  unit?: [number, number];
  joint?: string;
  /** per-unit tint variation */
  vary?: number;
  rough?: number;
  stripes?: number;
  /** grass blade height for the 3D grass ring (m); 0 = none */
  blade?: number;
  /** natural vegetation (dries in winter, gets leaf litter, dark soil line at hard edges) */
  natural?: boolean;
}

export const GROUND_CLASSES: Record<string, ClassDef> = {
  base: { colour: '#76924f', pattern: 'grass', blade: 0.1, natural: true },
  grass: { colour: '#729a4c', pattern: 'grass', blade: 0.11, natural: true },
  forest: { colour: '#5a7440', pattern: 'forest', natural: true, blade: 0.14 },
  scrub: { colour: '#6f8a4a', pattern: 'forest', natural: true, blade: 0.16 },
  sand: { colour: '#d6c7a0', pattern: 'plain', rough: 1 },
  water: { colour: '#4f7f9e', pattern: 'water', rough: 0.06 },
  paved_area: { colour: '#c6bfb3', pattern: 'slabs', unit: [1.5, 1.5], joint: '#8f897f', vary: 0.07 },
  parking: { colour: '#55575b', pattern: 'asphalt', rough: 0.95 },
  pitch: { colour: '#5b8f4b', pattern: 'grass', stripes: 5, blade: 0.06, natural: true },
  road: { colour: '#4f5155', pattern: 'asphalt', rough: 0.95 },
  sidewalk: { colour: '#c5c0b6', pattern: 'slabs', unit: [1.5, 1.5], joint: '#8c877e', vary: 0.06 },
  path: { colour: '#c9c2b4', pattern: 'slabs', unit: [1.5, 1.5], joint: '#908a80', vary: 0.06 },
  steps: { colour: '#b8afa1', pattern: 'slabs', unit: [2.0, 0.35], joint: '#7e776c' },
  // hand-authored landscape surfaces
  lawn: { colour: '#6f9f49', pattern: 'grass', stripes: 2.2, blade: 0.12, natural: true },
  planting: { colour: '#4a3527', pattern: 'mulch', rough: 1, natural: true },
  mulch: { colour: '#654532', pattern: 'mulch', rough: 1, natural: true },
  flower_bed: { colour: '#463224', pattern: 'mulch', rough: 1, natural: true },
  groundcover: { colour: '#4b6a35', pattern: 'forest', rough: 1, natural: true },
  meadow: { colour: '#879c55', pattern: 'grass', blade: 0.3, natural: true },
  pavers_light: { colour: '#d4cab8', pattern: 'running_bond', unit: [0.6, 0.3], joint: '#9c9486', vary: 0.1 },
  pavers_dark: { colour: '#8b847b', pattern: 'running_bond', unit: [0.6, 0.3], joint: '#5e5953', vary: 0.12 },
  pavers_red: { colour: '#a35b46', pattern: 'running_bond', unit: [0.2, 0.1], joint: '#8a8276', vary: 0.14 },
  brick_pavers: { colour: '#a55d47', pattern: 'herringbone', unit: [0.2, 0.1], joint: '#8e8579', vary: 0.16 },
  concrete: { colour: '#c9c4ba', pattern: 'slabs', unit: [1.5, 1.5], joint: '#8f8a81', vary: 0.05 },
  asphalt: { colour: '#535559', pattern: 'asphalt', rough: 0.95 },
  gravel: { colour: '#bfb397', pattern: 'gravel', rough: 1 },
  stone: { colour: '#ada490', pattern: 'flagstone', unit: [0.7, 0.7], joint: '#7c7466', vary: 0.18 },
  granite: { colour: '#a19d97', pattern: 'grid', unit: [0.9, 0.45], joint: '#6f6b66', vary: 0.1 },
  cobble: { colour: '#878079', pattern: 'grid', unit: [0.12, 0.12], joint: '#5d5852', vary: 0.22 },
  crosswalk: { colour: '#e6e4de', pattern: 'plain' },
  sports: { colour: '#4f9a4c', pattern: 'turf', stripes: 4.5, rough: 0.9 },
  turf: { colour: '#4b984a', pattern: 'turf', stripes: 4.5, rough: 0.9 },
  track: { colour: '#9e4535', pattern: 'track', rough: 0.9 },
  rubber: { colour: '#5d6b4c', pattern: 'track', rough: 0.95 },
  wood_deck: { colour: '#987150', pattern: 'planks', unit: [2.4, 0.14], joint: '#4a372a', vary: 0.18 },
  tactile: { colour: '#d4ac33', pattern: 'tactile', unit: [0.6, 0.6], joint: '#9c8a50' },
  dirt: { colour: '#7a6046', pattern: 'soil', rough: 1, natural: true },
};

interface Slot { key: string; cls: string; def: ClassDef; pattern: number; unit: [number, number]; colour: THREE.Color; joint: THREE.Color; stripes: number }

export interface GroundBounds { x0: number; y0: number; w: number; d: number }

const RES = 4096;
const COL_RES = 2048;
const CANOPY_RES = 1024;

export class GroundMap {
  readonly res = RES;
  readonly ids = new Uint8Array(RES * RES * 2);
  readonly slots: Slot[] = [];
  readonly idTex: THREE.DataTexture;
  readonly slotTex: THREE.DataTexture;
  readonly colTex: THREE.DataTexture;
  readonly canopyTex: THREE.DataTexture;
  private readonly slotIndex = new Map<string, number>();

  constructor(features: GroundFeature[], readonly b: GroundBounds, trees: Tree[] = []) {
    this.slot('base', {});
    for (const f of features) this.fill(f);
    this.idTex = new THREE.DataTexture(this.ids, RES, RES, THREE.RGFormat, THREE.UnsignedByteType);
    this.idTex.magFilter = this.idTex.minFilter = THREE.NearestFilter;
    this.idTex.generateMipmaps = false;
    this.idTex.needsUpdate = true;

    // slot table: 4 rows of RGBA float
    const n = 256;
    const st = new Float32Array(n * 4 * 4);
    this.slots.forEach((s, i) => {
      const put = (row: number, v: number[]) => st.set(v, (row * n + i) * 4);
      put(0, [s.colour.r, s.colour.g, s.colour.b, s.pattern]);
      put(1, [s.joint.r, s.joint.g, s.joint.b, s.def.vary ?? 0.08]);
      put(2, [s.unit[0], s.unit[1], s.def.rough ?? 0.88, s.stripes]);
      put(3, [s.def.blade ?? 0, s.def.natural ? 1 : 0, 0, 0]);
    });
    this.slotTex = new THREE.DataTexture(st, n, 4, THREE.RGBAFormat, THREE.FloatType);
    this.slotTex.magFilter = this.slotTex.minFilter = THREE.NearestFilter;
    this.slotTex.needsUpdate = true;

    this.colTex = this.buildColour();
    this.canopyTex = this.buildCanopy(trees);
  }

  private slot(cls: string, f: Partial<GroundFeature>): number {
    const def = GROUND_CLASSES[cls] ?? GROUND_CLASSES.concrete;
    const patName = (f.pattern && SPEC_PATTERN[f.pattern]) || def.pattern;
    const unit: [number, number] = f.unit ?? def.unit ?? [1, 1];
    const stripes = f.stripes ?? def.stripes ?? 0;
    const key = `${cls}|${patName}|${unit}|${f.colour ?? ''}|${stripes}`;
    let i = this.slotIndex.get(key);
    if (i != null) return i;
    if (this.slots.length >= 255) return 0;
    i = this.slots.length;
    const colour = new THREE.Color(f.colour ?? def.colour);
    const joint = new THREE.Color(def.joint ?? def.colour).multiplyScalar(f.colour ? 0.75 : 1);
    if (f.colour && def.joint) joint.copy(colour).multiplyScalar(0.7);
    this.slots.push({ key, cls, def, pattern: PAT[patName], unit, colour, joint, stripes });
    this.slotIndex.set(key, i);
    return i;
  }

  /** Exact even-odd scanline fill of a feature's rings (pixel centres). */
  private fill(f: GroundFeature) {
    const slot = this.slot(f.cls, f);
    const ang = Math.round(((((f.angle ?? 0) % 180) + 180) % 180) / 180 * 256) & 255;
    const { x0, y0, w, d } = this.b;
    const sx = RES / w, sy = RES / d;
    const edges: number[] = []; // x0, y0, x1, y1 in pixel space
    let ymin = Infinity, ymax = -Infinity;
    for (const ring of f.rings) {
      for (let i = 0; i < ring.length; i++) {
        const a = ring[i], c = ring[(i + 1) % ring.length];
        const ay = (a[1] - y0) * sy, cy = (c[1] - y0) * sy;
        if (ay === cy) continue;
        edges.push((a[0] - x0) * sx, ay, (c[0] - x0) * sx, cy);
        ymin = Math.min(ymin, ay, cy); ymax = Math.max(ymax, ay, cy);
      }
    }
    const j0 = Math.max(0, Math.ceil(ymin - 0.5)), j1 = Math.min(RES - 1, Math.floor(ymax - 0.5));
    const xs: number[] = [];
    const ids = this.ids;
    for (let j = j0; j <= j1; j++) {
      const yc = j + 0.5;
      xs.length = 0;
      for (let e = 0; e < edges.length; e += 4) {
        const ay = edges[e + 1], cy = edges[e + 3];
        if ((ay <= yc) !== (cy <= yc)) {
          const t = (yc - ay) / (cy - ay);
          xs.push(edges[e] + (edges[e + 2] - edges[e]) * t);
        }
      }
      xs.sort((p, q) => p - q);
      for (let k = 0; k + 1 < xs.length; k += 2) {
        const i0 = Math.max(0, Math.ceil(xs[k] - 0.5)), i1 = Math.min(RES - 1, Math.floor(xs[k + 1] - 0.5));
        for (let i = i0; i <= i1; i++) {
          const o = (j * RES + i) * 2;
          ids[o] = slot;
          ids[o + 1] = ang;
        }
      }
    }
  }

  private buildColour() {
    const out = new Uint8Array(COL_RES * COL_RES * 4);
    const k = RES / COL_RES;
    const srgb = this.slots.map((s) => {
      const c = s.colour.clone().convertLinearToSRGB();
      return [c.r * 255, c.g * 255, c.b * 255, s.def.natural ? 255 : 0];
    });
    for (let j = 0; j < COL_RES; j++) {
      for (let i = 0; i < COL_RES; i++) {
        let r = 0, g = 0, bb = 0, a = 0;
        for (let dj = 0; dj < k; dj++) for (let di = 0; di < k; di++) {
          const c = srgb[this.ids[((j * k + dj) * RES + i * k + di) * 2]];
          r += c[0]; g += c[1]; bb += c[2]; a += c[3];
        }
        const o = (j * COL_RES + i) * 4, n = k * k;
        out[o] = r / n; out[o + 1] = g / n; out[o + 2] = bb / n; out[o + 3] = a / n;
      }
    }
    const tex = new THREE.DataTexture(out, COL_RES, COL_RES, THREE.RGBAFormat, THREE.UnsignedByteType);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.magFilter = THREE.LinearFilter;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.generateMipmaps = true;
    tex.anisotropy = 8;
    tex.needsUpdate = true;
    return tex;
  }

  /** Soft tree-canopy coverage (shade + leaf litter under trees). */
  private buildCanopy(trees: Tree[]) {
    const out = new Uint8Array(CANOPY_RES * CANOPY_RES);
    const { x0, y0, w, d } = this.b;
    const sx = CANOPY_RES / w, sy = CANOPY_RES / d;
    for (const t of trees) {
      const r = Math.max(t.r, 1.2) * 1.1;
      const ci = (t.x - x0) * sx, cj = (t.y - y0) * sy, rp = r * sx;
      for (let j = Math.max(0, Math.floor(cj - rp)); j <= Math.min(CANOPY_RES - 1, Math.ceil(cj + rp)); j++) {
        for (let i = Math.max(0, Math.floor(ci - rp)); i <= Math.min(CANOPY_RES - 1, Math.ceil(ci + rp)); i++) {
          const q = Math.hypot(i + 0.5 - ci, j + 0.5 - cj) / rp;
          if (q >= 1) continue;
          const v = Math.round(255 * (1 - q * q));
          const o = j * CANOPY_RES + i;
          if (v > out[o]) out[o] = v;
        }
      }
    }
    const tex = new THREE.DataTexture(out, CANOPY_RES, CANOPY_RES, THREE.RedFormat, THREE.UnsignedByteType);
    tex.magFilter = THREE.LinearFilter;
    tex.minFilter = THREE.LinearFilter;
    tex.needsUpdate = true;
    return tex;
  }

  private texel(x: number, y: number) {
    const i = Math.min(RES - 1, Math.max(0, Math.floor((x - this.b.x0) / this.b.w * RES)));
    const j = Math.min(RES - 1, Math.max(0, Math.floor((y - this.b.y0) / this.b.d * RES)));
    return (j * RES + i) * 2;
  }

  /** Ground class name at local (x, y). */
  classAt(x: number, y: number): string {
    return this.slots[this.ids[this.texel(x, y)]]?.cls ?? 'base';
  }

  /** Shader uniforms for sampling the map (shared by terrain + grass ring). */
  uniforms() {
    return {
      uGIds: { value: this.idTex },
      uGSlots: { value: this.slotTex },
      uGCol: { value: this.colTex },
      uGCanopy: { value: this.canopyTex },
      uGBounds: { value: new THREE.Vector4(this.b.x0, this.b.y0, this.b.w, this.b.d) },
      uGRes: { value: RES },
    };
  }
}

/** GLSL: declarations for sampling the ground map (uniform names from GroundMap.uniforms()). */
export const GLSL_GROUND_DECL = /* glsl */ `
uniform sampler2D uGIds;
uniform sampler2D uGSlots;
uniform sampler2D uGCol;
uniform sampler2D uGCanopy;
uniform vec4 uGBounds;
uniform float uGRes;
vec4 gSlot(int s, int row) { return texelFetch(uGSlots, ivec2(s, row), 0); }
int gSlotAt(vec2 lp) {
  ivec2 t = clamp(ivec2((lp - uGBounds.xy) / uGBounds.zw * uGRes), ivec2(0), ivec2(int(uGRes) - 1));
  return int(texelFetch(uGIds, t, 0).r * 255.0 + 0.5);
}
`;

const GLSL_PATTERNS = /* glsl */ `
uniform vec4 uLsSeason;
uniform float uLsTime;

vec3 gDry(vec3 c, float amt) {
  vec3 straw = vec3(dot(c, vec3(0.45, 0.45, 0.1))) * vec3(1.32, 1.12, 0.66);
  return mix(c, straw, clamp(amt, 0.0, 1.0));
}

// distance (m) to the nearest joint of a unit cell, fr = cell-local 0..1
float gEdge(vec2 fr, vec2 unit) { vec2 d = min(fr, 1.0 - fr) * unit; return min(d.x, d.y); }

void gUnits(int pat, vec2 q, vec2 unit, out vec2 id, out float e) {
  if (pat == ${PAT.herringbone}) {
    float w = unit.y;
    vec2 v = vec2(q.x - q.y, q.x + q.y) * 0.70710678 / w; // 45 degrees: zig-zag runs along the pattern axis
    float a = floor(v.y);
    float r = v.x - a - 4.0 * floor((v.x - a) / 4.0);
    if (r < 2.0) { float fy = v.y - a; id = vec2(a, floor((v.x - a) / 4.0)); e = min(min(r, 2.0 - r), min(fy, 1.0 - fy)) * w; }
    else { float bx = floor(v.x); float t = v.y - bx + 3.0; float r2 = t - 4.0 * floor(t / 4.0); float fx = v.x - bx;
      id = vec2(bx + 101.0, floor(t / 4.0)); e = min(min(fx, 1.0 - fx), min(r2, 2.0 - r2)) * w; }
  } else if (pat == ${PAT.basketweave}) {
    float w = unit.y;
    vec2 c = floor(q / (2.0 * w)); vec2 f = fract(q / (2.0 * w)) * 2.0;
    float par = mod(c.x + c.y, 2.0);
    vec2 g = par < 0.5 ? vec2(f.x * 0.5, f.y) : vec2(f.x, f.y * 0.5);
    vec2 sub = floor(g); vec2 fr = fract(g);
    id = c * 4.0 + sub + par;
    e = par < 0.5 ? min(min(fr.x, 1.0 - fr.x) * 2.0 * w, min(fr.y, 1.0 - fr.y) * w)
                  : min(min(fr.x, 1.0 - fr.x) * w, min(fr.y, 1.0 - fr.y) * 2.0 * w);
  } else if (pat == ${PAT.flagstone}) {
    vec2 cu = q / unit.x; vec2 g = floor(cu), f = fract(cu);
    float F1 = 8.0, F2 = 8.0; vec2 best = g;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 o = vec2(float(i), float(j));
      vec2 r = o + lsHash22(g + o) * 0.8 + 0.1 - f;
      float d = dot(r, r);
      if (d < F1) { F2 = F1; F1 = d; best = g + o; } else if (d < F2) { F2 = d; }
    }
    id = best; e = (sqrt(F2) - sqrt(F1)) * 0.5 * unit.x;
  } else {
    vec2 cu = vec2(q.x / unit.x, q.y / unit.y);
    if (pat == ${PAT.running_bond} || pat == ${PAT.planks}) cu.x += pat == ${PAT.planks} ? lsHash12(vec2(floor(cu.y), 3.0)) : 0.5 * mod(floor(cu.y), 2.0);
    id = floor(cu); e = gEdge(fract(cu), unit);
  }
}

vec3 gPattern(int s, vec2 p, float ang, float fp, out float rough, out float hgt) {
  vec4 r0 = gSlot(s, 0), r1 = gSlot(s, 1), r2 = gSlot(s, 2);
  vec3 base = r0.rgb; int pat = int(r0.a + 0.5); vec3 jc = r1.rgb; float vary = r1.a;
  vec2 unit = max(r2.xy, vec2(0.02)); rough = r2.z; float stripes = r2.w;
  hgt = 0.0;
  float ca = cos(ang), sa = sin(ang);
  vec2 q = vec2(ca * p.x + sa * p.y, -sa * p.x + ca * p.y);
  float detail = 1.0 - smoothstep(0.03, 0.22, fp);
  float jfade = 1.0 - smoothstep(0.015, 0.09, fp);
  vec3 c = base;
  if (pat == ${PAT.grass} || pat == ${PAT.turf}) {
    float n1 = lsFbm(p * 0.13);
    c = base * (0.84 + 0.32 * n1);
    if (pat == ${PAT.grass}) {
      c = mix(c, c * vec3(1.16, 1.07, 0.7), smoothstep(0.5, 0.85, lsNoise(p * 0.04 + 3.0)) * 0.55);
      c = mix(c, c * vec3(0.78, 0.9, 0.8), smoothstep(0.55, 0.9, lsNoise(p * 0.6 + 9.0)) * 0.35); // clover / weeds
    }
    c *= 1.0 + (lsNoise(p * 7.0) - 0.5) * 0.16 * detail;
    c *= 1.0 + (lsNoise(p * 70.0) - 0.5) * 0.3 * (1.0 - smoothstep(0.004, 0.025, fp));
    if (stripes > 0.0) { float band = smoothstep(0.42, 0.58, abs(fract(q.x / (2.0 * stripes)) - 0.5) * 2.0); c *= mix(0.94, 1.06, band); }
    if (pat == ${PAT.grass}) c = gDry(c, uLsSeason.x * (0.7 + 0.6 * lsNoise(p * 0.05)));
    rough = 0.96;
  } else if (pat == ${PAT.asphalt}) {
    c = base * (0.88 + 0.22 * lsFbm(p * 0.3));
    float fineFade = 1.0 - smoothstep(0.004, 0.025, fp);
    c *= 1.0 + (lsNoise(p * 55.0) - 0.5) * 0.28 * fineFade + (lsNoise(p * 13.0) - 0.5) * 0.12 * detail;
    c += step(0.965, lsNoise(p * 90.0)) * 0.05 * fineFade;
    // tyre-polished wheel paths are a touch darker and smoother
    rough -= 0.05 * smoothstep(0.55, 0.75, lsNoise(p * 0.15 + 4.0));
    float patchy = smoothstep(0.7, 0.73, lsNoise(p * 0.08 + 11.0));
    c = mix(c, c * 0.72, patchy * 0.85);
    float crack = 1.0 - smoothstep(0.0, 0.006 + fp * 0.6, abs(lsNoise(p * 0.35 + 3.0) - 0.5) * 0.5);
    crack *= smoothstep(0.45, 0.6, lsNoise(p * 0.11 + 5.0));
    c = mix(c, base * 0.45, crack * jfade * 0.8);
    hgt = -crack * 0.002;
  } else if (pat == ${PAT.slabs} || pat == ${PAT.grid} || pat == ${PAT.running_bond} || pat == ${PAT.herringbone} ||
             pat == ${PAT.basketweave} || pat == ${PAT.flagstone} || pat == ${PAT.planks}) {
    vec2 id; float e;
    gUnits(pat, q, unit, id, e);
    bool slab = pat == ${PAT.slabs};
    float jw = slab ? 0.005 : (pat == ${PAT.flagstone} ? 0.012 : 0.0025);
    float joint = 1.0 - smoothstep(jw, jw + fp * 0.8 + 0.0015, e);
    float t = lsHash12(id + 0.37);
    c = base * (1.0 + (t - 0.5) * 2.0 * vary);
    if (pat == ${PAT.flagstone}) c *= mix(vec3(1.0), vec3(1.08, 0.98, 0.9), lsHash12(id + 5.1));
    c *= 0.93 + 0.12 * lsFbm(p * (slab ? 0.6 : 1.7));
    c *= 1.0 + (lsNoise(p * 38.0) - 0.5) * 0.14 * detail;
    if (pat == ${PAT.planks}) c *= 0.9 + 0.2 * lsNoise(vec2(q.x * 2.5, q.y * 90.0)) * detail;
    float bevel = slab ? 1.0 : smoothstep(0.0, 0.012, e);
    c *= mix(1.0, 0.86 + 0.14 * bevel, jfade);
    c = mix(c, jc, joint * jfade);
    hgt = -(joint * (slab ? 0.004 : 0.003) + (1.0 - bevel) * 0.003) * jfade;
    rough = rough - 0.04 * t;
  } else if (pat == ${PAT.mulch}) {
    float chips = lsNoise(vec2(q.x * 22.0, q.y * 7.0)) * 0.55 + lsNoise(p * 11.0) * 0.45;
    c = base * (0.62 + 0.72 * mix(0.5, chips, detail));
    c = mix(c, c * vec3(1.25, 0.92, 0.72), lsNoise(p * 0.35) * 0.45);
  } else if (pat == ${PAT.gravel}) {
    vec2 g = p * 26.0; float h = lsHash12(floor(g));
    float pebble = smoothstep(0.55, 0.2, length(fract(g) - 0.5));
    c = base * (0.82 + 0.36 * mix(0.5, h, detail)) * mix(1.0, 0.82 + 0.22 * pebble, detail);
    c *= mix(vec3(1.0), vec3(1.06, 1.0, 0.92), lsHash12(floor(g) + 3.0) * detail);
    hgt = pebble * 0.004 * detail;
  } else if (pat == ${PAT.track}) {
    c = base * (0.9 + 0.16 * lsFbm(p * 0.4));
    c *= 1.0 + (lsNoise(p * 80.0) - 0.5) * 0.25 * (1.0 - smoothstep(0.004, 0.025, fp));
  } else if (pat == ${PAT.water}) {
    float w = lsNoise(p * 1.4 + vec2(uLsTime * 0.35, uLsTime * 0.21)) + lsNoise(p * 3.3 - vec2(uLsTime * 0.27, -uLsTime * 0.31));
    c = base * (0.8 + 0.22 * w);
    hgt = w * 0.012;
  } else if (pat == ${PAT.tactile}) {
    vec2 fr = fract(q / 0.06) - 0.5;
    float dome = smoothstep(0.34, 0.22, length(fr));
    c = base * (0.86 + 0.22 * dome * detail + (1.0 - detail) * 0.06);
    float e = gEdge(fract(vec2(q.x / unit.x, q.y / unit.y)), unit);
    c = mix(c, jc, (1.0 - smoothstep(0.004, 0.006 + fp, e)) * jfade);
    hgt = dome * 0.004 * detail;
  } else if (pat == ${PAT.soil} || pat == ${PAT.forest}) {
    c = base * (0.75 + 0.45 * lsFbm(p * 1.3));
    if (pat == ${PAT.forest}) c = mix(c, vec3(0.16, 0.11, 0.06), smoothstep(0.45, 0.8, lsNoise(p * 0.5 + 2.0)) * 0.6);
    c *= 1.0 + (lsNoise(p * 16.0) - 0.5) * 0.3 * detail;
    rough = 1.0;
  } else if (pat == ${PAT.stripes}) {
    float band = smoothstep(0.45, 0.55, abs(fract(q.x / (2.0 * unit.x)) - 0.5) * 2.0);
    c = mix(base, jc, band) * (0.95 + 0.08 * lsFbm(p * 0.7));
  } else {
    c = base * (0.94 + 0.1 * lsFbm(p * 0.5));
    c *= 1.0 + (lsNoise(p * 20.0) - 0.5) * 0.08 * detail;
  }
  // large-scale grime / wear so big areas never look flat
  c *= 0.93 + 0.13 * lsFbm(p * 0.025 + 7.0);
  return c;
}

// season + canopy effects (leaf litter, shade); natural = 1 for vegetated classes
vec3 gSeasonal(vec3 c, vec2 p, float natural, float canopy, float detail) {
  float litterAmt = uLsSeason.y * (0.12 + 0.88 * canopy) * mix(0.06, 1.0, natural) * (0.6 + 0.8 * lsNoise(p * 0.3));
  vec2 lc = floor(p * 11.0); vec2 lf = fract(p * 11.0) - 0.5;
  float la = lsHash12(lc + 2.0) * 6.2831;
  lf = mat2(cos(la), -sin(la), sin(la), cos(la)) * (lf + (lsHash22(lc) - 0.5) * 0.3);
  float shape = 1.0 - smoothstep(0.24, 0.3, length(lf * vec2(1.0, 1.9)));
  float leaf = step(1.0 - litterAmt * 0.8, lsHash12(lc)) * shape;
  vec3 leafCol = mix(vec3(0.36, 0.15, 0.05), vec3(0.5, 0.33, 0.08), lsHash12(lc + 4.0));
  leafCol = mix(leafCol, vec3(0.24, 0.16, 0.1), lsHash12(lc + 9.0) * 0.7);
  c = mix(c, mix(c, leafCol, litterAmt * 0.45), 1.0 - detail);
  c = mix(c, leafCol, leaf * detail);
  c *= 1.0 - canopy * 0.12 * natural;
  return c;
}
`;

export interface GroundMaterialOptions { map: GroundMap }

/** Terrain material: class map + procedural detail. Passed through finalizeMaterial(…, 'ground'). */
export function groundMaterial({ map }: GroundMaterialOptions): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.92, metalness: 0 });
  const uniforms = { ...map.uniforms(), uLsSeason: seasonUniforms.uLsSeason, uLsTime: envUniforms.uTime };
  mat.userData.groundUniforms = uniforms;
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vGW;\n${GLSL_NOISE}\n${GLSL_GROUND_DECL}\n${GLSL_PATTERNS}\nfloat gRough; float gH;`)
      .replace('#include <map_fragment>', /* glsl */ `
        {
          vec2 lp = vec2(vGW.x, -vGW.z);
          vec2 guv = (lp - uGBounds.xy) / uGBounds.zw;
          float fp = max(length(dFdx(lp)), length(dFdy(lp)));
          vec4 far = texture(uGCol, guv);
          float canopy = texture(uGCanopy, guv).r;
          vec3 col = gDry(far.rgb, uLsSeason.x * far.a);
          gRough = 0.92; gH = 0.0;
          if (fp < 0.45) {
            vec2 tc = guv * uGRes - 0.5; vec2 i0 = floor(tc); vec2 f = tc - i0;
            ivec2 bi = ivec2(i0); ivec2 hi = ivec2(int(uGRes) - 1);
            vec4 t0 = texelFetch(uGIds, clamp(bi, ivec2(0), hi), 0);
            vec4 t1 = texelFetch(uGIds, clamp(bi + ivec2(1, 0), ivec2(0), hi), 0);
            vec4 t2 = texelFetch(uGIds, clamp(bi + ivec2(0, 1), ivec2(0), hi), 0);
            vec4 t3 = texelFetch(uGIds, clamp(bi + ivec2(1, 1), ivec2(0), hi), 0);
            int s[4]; s[0] = int(t0.r * 255.0 + 0.5); s[1] = int(t1.r * 255.0 + 0.5); s[2] = int(t2.r * 255.0 + 0.5); s[3] = int(t3.r * 255.0 + 0.5);
            float an[4]; an[0] = t0.g; an[1] = t1.g; an[2] = t2.g; an[3] = t3.g;
            float w[4]; w[0] = (1.0 - f.x) * (1.0 - f.y); w[1] = f.x * (1.0 - f.y); w[2] = (1.0 - f.x) * f.y; w[3] = f.x * f.y;
            float tot[4];
            for (int k = 0; k < 4; k++) { tot[k] = 0.0; for (int j = 0; j < 4; j++) tot[k] += s[j] == s[k] ? w[j] : 0.0; }
            int k1 = 0; for (int k = 1; k < 4; k++) if (tot[k] > tot[k1]) k1 = k;
            int k2 = -1; float W2 = 0.0;
            for (int k = 0; k < 4; k++) if (s[k] != s[k1] && tot[k] > W2) { k2 = k; W2 = tot[k]; }
            float r1, h1;
            float A = 3.14159265 * 255.0 / 256.0;
            vec3 c1 = gPattern(s[k1], lp, an[k1] * A, fp, r1, h1);
            vec3 c = c1; float rr = r1, hh = h1; float nat = gSlot(s[k1], 3).y;
            if (k2 >= 0) {
              float dd = tot[k1] - W2;
              float e = max(fwidth(dd) * 0.8, 1e-3);
              float t = clamp(0.5 + dd / (2.0 * e), 0.0, 1.0);
              float nat2 = gSlot(s[k2], 3).y;
              if (t < 0.999) {
                float r2, h2;
                vec3 c2 = gPattern(s[k2], lp, an[k2] * A, fp, r2, h2);
                c = mix(c2, c1, t); rr = mix(r2, r1, t); hh = mix(h2, h1, t); nat = mix(nat2, nat, t);
              }
              // lawn / bed edge: a thin dark soil line on the vegetated side where it meets hard paving
              if (gSlot(s[k1], 3).y > 0.5 && nat2 < 0.5) {
                float edge = 1.0 - smoothstep(0.0, 0.4, dd);
                c *= 1.0 - 0.28 * edge * (1.0 - smoothstep(0.02, 0.1, fp));
                hh -= 0.006 * edge;
              }
            }
            float detail = 1.0 - smoothstep(0.03, 0.22, fp);
            c = gSeasonal(c, lp, nat, canopy, detail);
            float k = smoothstep(0.22, 0.45, fp);
            col = mix(c, gSeasonal(col, lp, far.a, canopy, 0.0), k);
            gRough = mix(rr, 0.92, k); gH = hh * (1.0 - k);
          } else {
            col = gSeasonal(col, lp, far.a, canopy, 0.0);
          }
          diffuseColor.rgb *= col;
        }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = gRough;')
      .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
        {
          vec2 dH = vec2(dFdx(gH), dFdy(gH));
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
          vec3 R1 = cross(sy, normal), R2 = cross(normal, sx);
          float det = dot(sx, R1) * faceDirection;
          vec3 grad = sign(det) * (dH.x * R1 + dH.y * R2);
          normal = normalize(abs(det) * normal - grad);
          // runs after the render pipeline's ground block: keep glossy classes (water) glossy
          if (gRough < 0.5) roughnessFactor = min(roughnessFactor, gRough);
        }`);
  };
  mat.customProgramCacheKey = () => 'cmusim-ground-v1';
  return finalizeMaterial(mat, 'ground');
}

/** Back-compat helper: a GroundMap over the given features. */
export function buildGroundMap(features: GroundFeature[], b: GroundBounds, trees: Tree[] = []) {
  return new GroundMap(features, b, trees);
}
