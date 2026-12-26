import * as THREE from 'three';
import type { GroundFeature, Tree } from './data';
import { CANOPY_RES, COL_RES, EDGE_R, RES, rasterGround, type GroundBounds, type RasterFeature } from './groundRaster';
import { inGroundWorker } from './groundWorker';
import { envUniforms } from './env';
import { finalizeMaterial, NOISE_TEXELS_PER_CELL } from './render/materials';
import { GLSL_GROUND_NOISE, groundNoiseUniforms } from './render/groundNoise';
import { CM_NOISE_CELLS } from './render/shaderchunks';
import { GLSL_TURF, turfUniforms } from './landscape/closeup';
import { GLSL_LAWN } from './landscape/lawn';
import { seasonUniforms } from './landscape/season';
import { GLSL_NOISE } from './landscape/util';

/**
 * Ground cover for the terrain, owned by the landscape renderer.
 *
 * Instead of one colour canvas, ground classes are rasterised into a 4096² class-ID map
 * (≈0.14 m/px) with an exact scanline fill (no anti-aliasing, so IDs never blend):
 *   R = material slot, G = pattern angle,
 *   B = distance from the texel centre to the nearest class boundary (0..EDGE_R texels),
 *   A = the slot on the other side of that boundary.
 * The distances are exact (point-to-segment against the feature polygons, kept only where the final
 * map really changes class across the edge), so the terrain shader rebuilds a signed distance field
 * from the four nearest texels. Bilinear interpolation reproduces a straight edge exactly, at any
 * angle, so class edges are crisp, sub-texel and anti-aliased (no texel staircase). Lawn/bed edges
 * against paving get a soil gap, worn grass and washed-in soil; hard/hard edges a thin seam.
 * The shader evaluates per-slot procedural detail in
 * world space: paver/slab joint grids, running bond, herringbone, basketweave, flagstone,
 * asphalt grain + cracks (patches and utility cuts are areas of their own: src/landscape/wear.ts), mown lawn variation and stripes, mulch, gravel,
 * planks, track rubber, tactile domes, water ripples. Mown grass takes its blades from a baked tile
 * (src/landscape/closeup.ts) and is trodden along the walks (gLawnWear, src/landscape/lawn.ts). Detail fades by pixel footprint into a
 * mip-mapped 2048² average-colour map for distance (no shimmer, cheap far away).
 *
 * Feature order: OSM ground cover then landscape surfaces (later on top).
 * The rasters are drawn by src/groundRaster.ts in a worker (GroundMap.ready).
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
  /** a lawn people cross: clover in it, trodden along the walks (not sports turf, not meadow) */
  lawn?: boolean;
  /** paving people walk on: wears the lawn beside it */
  walk?: boolean;
  /** natural vegetation (dries in winter, gets leaf litter, dark soil line at hard edges) */
  natural?: boolean;
}

export const GROUND_CLASSES: Record<string, ClassDef> = {
  base: { colour: '#76924f', pattern: 'grass', blade: 0.085, natural: true, lawn: true },
  grass: { colour: '#729a4c', pattern: 'grass', blade: 0.08, natural: true, lawn: true },
  forest: { colour: '#5a7440', pattern: 'forest', natural: true, blade: 0.14 },
  scrub: { colour: '#6f8a4a', pattern: 'forest', natural: true, blade: 0.16 },
  sand: { colour: '#d6c7a0', pattern: 'plain', rough: 1 },
  water: { colour: '#4f7f9e', pattern: 'water', rough: 0.06 },
  paved_area: { colour: '#c6bfb3', pattern: 'slabs', unit: [1.5, 1.5], joint: '#8f897f', vary: 0.07, walk: true },
  parking: { colour: '#55575b', pattern: 'asphalt', rough: 0.95 },
  pitch: { colour: '#5b8f4b', pattern: 'grass', stripes: 5, blade: 0.045, natural: true },
  road: { colour: '#4f5155', pattern: 'asphalt', rough: 0.95 },
  // street sidewalks and campus walks: poured concrete scored square across the walk every 1.5 m (the pipeline gives
  // each straight stretch the walk's own direction as its angle), no lengthwise joints: their lateral phase would not
  // follow the walk's edges
  sidewalk: { colour: '#c5c0b6', pattern: 'slabs', unit: [1.5, 1000], joint: '#8c877e', vary: 0.06, walk: true },
  path: { colour: '#c9c2b4', pattern: 'slabs', unit: [1.5, 1000], joint: '#908a80', vary: 0.06, walk: true },
  steps: { colour: '#b8afa1', pattern: 'slabs', unit: [2.0, 0.35], joint: '#7e776c', walk: true },
  // hand-authored landscape surfaces
  lawn: { colour: '#6f9f49', pattern: 'grass', stripes: 2.2, blade: 0.075, natural: true, lawn: true },
  planting: { colour: '#4a3527', pattern: 'mulch', rough: 1, natural: true },
  mulch: { colour: '#654532', pattern: 'mulch', rough: 1, natural: true },
  flower_bed: { colour: '#463224', pattern: 'mulch', rough: 1, natural: true },
  groundcover: { colour: '#4b6a35', pattern: 'forest', rough: 1, natural: true },
  meadow: { colour: '#879c55', pattern: 'grass', blade: 0.3, natural: true },
  pavers_light: { colour: '#d4cab8', pattern: 'running_bond', unit: [0.6, 0.3], joint: '#9c9486', vary: 0.1, walk: true },
  pavers_dark: { colour: '#8b847b', pattern: 'running_bond', unit: [0.6, 0.3], joint: '#5e5953', vary: 0.12, walk: true },
  pavers_red: { colour: '#a35b46', pattern: 'running_bond', unit: [0.2, 0.1], joint: '#8a8276', vary: 0.14, walk: true },
  brick_pavers: { colour: '#a55d47', pattern: 'herringbone', unit: [0.2, 0.1], joint: '#8e8579', vary: 0.16, walk: true },
  concrete: { colour: '#c9c4ba', pattern: 'slabs', unit: [1.5, 1.5], joint: '#8f8a81', vary: 0.05, walk: true },
  asphalt: { colour: '#535559', pattern: 'asphalt', rough: 0.95, walk: true },
  gravel: { colour: '#bfb397', pattern: 'gravel', rough: 1, walk: true },
  stone: { colour: '#ada490', pattern: 'flagstone', unit: [0.7, 0.7], joint: '#7c7466', vary: 0.18, walk: true },
  granite: { colour: '#a19d97', pattern: 'grid', unit: [0.9, 0.45], joint: '#6f6b66', vary: 0.1, walk: true },
  cobble: { colour: '#878079', pattern: 'grid', unit: [0.12, 0.12], joint: '#5d5852', vary: 0.22, walk: true },
  // Belgian block / granite setts: oblong blocks in courses across the street (angle = the road's direction + 90)
  setts: { colour: '#7b766f', pattern: 'running_bond', unit: [0.26, 0.14], joint: '#4c4945', vary: 0.24, rough: 0.9 },
  // rain garden: a sunken bed of dark wet soil and shredded mulch, planted with sedges, rushes and wet-meadow flowers
  rain_garden: { colour: '#4a3a2c', pattern: 'mulch', rough: 1, natural: true },
  crosswalk: { colour: '#e6e4de', pattern: 'plain' },
  sports: { colour: '#4f9a4c', pattern: 'turf', stripes: 4.5, rough: 0.9 },
  turf: { colour: '#4b984a', pattern: 'turf', stripes: 4.5, rough: 0.9 },
  track: { colour: '#9e4535', pattern: 'track', rough: 0.9 },
  rubber: { colour: '#5d6b4c', pattern: 'track', rough: 0.95 },
  wood_deck: { colour: '#987150', pattern: 'planks', unit: [2.4, 0.14], joint: '#4a372a', vary: 0.18, walk: true },
  tactile: { colour: '#d4ac33', pattern: 'tactile', unit: [0.6, 0.6], joint: '#9c8a50', walk: true },
  dirt: { colour: '#7a6046', pattern: 'soil', rough: 1, natural: true, walk: true },
};

interface Slot { key: string; cls: string; def: ClassDef; pattern: number; unit: [number, number]; colour: THREE.Color; joint: THREE.Color; stripes: number }

/** contact-shadow texture (src/landscape/contact.ts): texels across the terrain's width (~0.41 m each) */
const CONTACT_RES = 4096;
/** added to a slot's pattern id (slot table row 0, w) when its class is vegetated */
const G_NATURAL = 64;
/** ... and when it is a lawn people cross (ClassDef.lawn) */
const G_LAWNS = 128;
/** moving bodies with a contact disc (CONTACT_BODIES in src/landscape/contact.ts) */
const G_OCC = 6;

const measure = (name: string, start: number) => {
  try { performance.measure(name, { start, end: performance.now() }); } catch { /* no User Timing L3 */ }
};

export class GroundMap {
  readonly res = RES;
  /** RGBA per texel: slot, angle, edge distance (0..255 = 0..EDGE_R texels), slot across the edge (see groundRaster.ts); empty until `ready` */
  ids: Uint8Array = new Uint8Array(0);
  /** resolves when the rasters are in (a worker draws them while the rest of the scene is built) */
  readonly ready: Promise<void>;
  readonly slots: Slot[] = [];
  readonly idTex: THREE.DataTexture;
  readonly slotTex: THREE.DataTexture;
  readonly colTex: THREE.DataTexture;
  readonly canopyTex: THREE.DataTexture;
  /** contact shadows (src/landscape/contact.ts): darkening 0..1 where things meet the ground, R8, bilinear */
  readonly contactTex: THREE.DataTexture;
  /** moving bodies' contact discs (local x, y, radius m, darkening), filled per frame by ContactBodies */
  readonly bodies = Array.from({ length: G_OCC }, () => new THREE.Vector4(0, 0, 1, 0));
  /** strength of the baked contact texture (eased where GTAO also darkens the same corners) */
  readonly contactK = { value: 1 };
  private readonly slotIndex = new Map<string, number>();

  private overflowWarned = false;

  constructor(features: GroundFeature[], readonly b: GroundBounds, trees: Tree[] = []) {
    const t0 = performance.now();
    this.slot('base', {});
    const fs: RasterFeature[] = features.map((f) => ({
      slot: this.slot(f.cls, f), ang: Math.round(((((f.angle ?? 0) % 180) + 180) % 180) / 180 * 256) & 255, rings: f.rings,
    }));
    const tex = (w: number, format: THREE.PixelFormat, filter: THREE.MagnificationTextureFilter) => {
      const t = new THREE.DataTexture(null, w, w, format, THREE.UnsignedByteType);
      t.magFilter = t.minFilter = filter;
      return t;
    };
    this.idTex = tex(RES, THREE.RGBAFormat, THREE.NearestFilter);
    // the far view's colours, mipmapped
    this.colTex = tex(COL_RES, THREE.RGBAFormat, THREE.LinearFilter);
    this.colTex.colorSpace = THREE.SRGBColorSpace;
    this.colTex.minFilter = THREE.LinearMipmapLinearFilter;
    this.colTex.generateMipmaps = true;
    this.colTex.anisotropy = 8;
    // R: soft tree-canopy coverage (shade + leaf litter under trees), G: share of walked paving (lawn wear)
    this.canopyTex = tex(CANOPY_RES, THREE.RGFormat, THREE.LinearFilter);

    // slot table: 4 rows of RGBA float
    const n = 256;
    const st = new Float32Array(n * 4 * 4);
    features.forEach(({ onto }, i) => { if (onto) fs[i].onto = this.slots.flatMap((s, k) => (onto.includes(s.cls) ? [k] : [])); });
    this.slots.forEach((s, i) => {
      const put = (row: number, v: number[]) => st.set(v, (row * n + i) * 4);
      put(0, [s.colour.r, s.colour.g, s.colour.b, s.pattern + (s.def.natural ? G_NATURAL : 0) + (s.def.lawn ? G_LAWNS : 0)]);
      put(1, [s.joint.r, s.joint.g, s.joint.b, s.def.vary ?? 0.08]);
      put(2, [s.unit[0], s.unit[1], s.def.rough ?? 0.88, s.stripes]);
      put(3, [s.def.blade ?? 0, s.def.natural ? 1 : 0, s.def.lawn ? 1 : 0, 0]);
    });
    this.slotTex = new THREE.DataTexture(st, n, 4, THREE.RGBAFormat, THREE.FloatType);
    this.slotTex.magFilter = this.slotTex.minFilter = THREE.NearestFilter;
    this.slotTex.needsUpdate = true;

    const lut = new Float64Array(256 * 4);
    this.slots.forEach((s, i) => {
      const c = s.colour.clone().convertLinearToSRGB();
      lut.set([c.r * 255, c.g * 255, c.b * 255, s.def.natural ? 255 : 0], i * 4);
    });
    this.ready = inGroundWorker('ground', { bounds: b, features: fs, lut, walk: Uint8Array.from({ length: 256 }, (_, i) => (this.slots[i]?.def.walk ? 1 : 0)), trees: Float64Array.from(trees.flatMap((t) => [t.x, t.y, t.r])) }, rasterGround).then((r) => {
      this.ids = r.ids;
      const show = (t: THREE.DataTexture, data: Uint8Array) => { t.image.data = data as Uint8Array<ArrayBuffer>; t.needsUpdate = true; };
      show(this.idTex, r.ids);
      show(this.colTex, r.colour);
      show(this.canopyTex, r.canopy);
      measure('cm:groundmap', t0);
    });
    {
      const w = CONTACT_RES, h = Math.max(1, Math.round(CONTACT_RES * this.b.d / this.b.w));
      const t = new THREE.DataTexture(new Uint8Array(w * h), w, h, THREE.RedFormat, THREE.UnsignedByteType);
      t.name = 'cm-contact';
      t.magFilter = t.minFilter = THREE.LinearFilter;
      t.minFilter = THREE.LinearMipmapNearestFilter; // (stains and wall feet fade into their mean from the air; so soft that levels needn't blend)
      t.generateMipmaps = true;
      t.unpackAlignment = 1;
      t.needsUpdate = true;
      this.contactTex = t;
    }
  }

  private slot(cls: string, f: Partial<GroundFeature>): number {
    const def = GROUND_CLASSES[cls] ?? GROUND_CLASSES.concrete;
    const patName = (f.pattern && SPEC_PATTERN[f.pattern]) || def.pattern;
    const unit: [number, number] = f.unit ?? def.unit ?? [1, 1];
    const stripes = f.stripes ?? def.stripes ?? 0;
    const key = `${cls}|${patName}|${unit}|${f.colour ?? ''}|${stripes}`;
    let i = this.slotIndex.get(key);
    if (i != null) return i;
    if (this.slots.length >= 255) {
      if (!this.overflowWarned) console.warn(`[groundcover] more than 255 ground material slots; "${key}" and later ones fall back to the base slot`);
      this.overflowWarned = true;
      return 0;
    }
    i = this.slots.length;
    const colour = new THREE.Color(f.colour ?? def.colour);
    const joint = new THREE.Color(def.joint ?? def.colour).multiplyScalar(f.colour ? 0.75 : 1);
    if (f.colour && def.joint) joint.copy(colour).multiplyScalar(0.7);
    this.slots.push({ key, cls, def, pattern: PAT[patName], unit, colour, joint, stripes });
    this.slotIndex.set(key, i);
    return i;
  }

  /** The contact texture's buffer in local metres, for src/landscape/contact.ts to draw into. */
  contactRaster() {
    const img = this.contactTex.image as { data: Uint8Array; width: number; height: number };
    return { data: img.data, w: img.width, h: img.height, x0: this.b.x0, y0: this.b.y0, sx: img.width / this.b.w, sy: img.height / this.b.d };
  }

  /** Show the contact texture drawn from contactRaster(). */
  contactUploaded(data: Uint8Array) {
    this.contactTex.image.data = data as Uint8Array<ArrayBuffer>;
    this.contactTex.needsUpdate = true;
  }

  private texel(x: number, y: number) {
    const i = Math.min(RES - 1, Math.max(0, Math.floor((x - this.b.x0) / this.b.w * RES)));
    const j = Math.min(RES - 1, Math.max(0, Math.floor((y - this.b.y0) / this.b.d * RES)));
    return (j * RES + i) * 4;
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
      uGContact: { value: this.contactTex },
      uGOcc: { value: this.bodies },
      uGContactK: this.contactK,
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
uniform sampler2D uGContact;
uniform vec4 uGOcc[${G_OCC}]; uniform float uGContactK;
uniform vec4 uGBounds;
uniform float uGRes;
// range of the id map's edge-distance channel (B), in texels (EDGE_R in groundRaster.ts)
#define G_EDGE_R ${EDGE_R}.0
vec4 gSlot(int s, int row) { return texelFetch(uGSlots, ivec2(s, row), 0); }
// ground slot at local (x, y); exact to the sub-texel edge (signed distance from the 4 nearest texels). Also sets
// gEdgeM: the distance (m) from lp to the nearest class edge with no grass across it (paving), else 9 (a texel's
// distance away from the edge, exact close to it)
float gEdgeM;
int gSlotAt(vec2 lp) {
  vec2 tc = (lp - uGBounds.xy) / uGBounds.zw * uGRes;
  ivec2 hi = ivec2(int(uGRes) - 1);
  vec4 n = texelFetch(uGIds, clamp(ivec2(tc), ivec2(0), hi), 0);
  int s = int(n.r * 255.0 + 0.5);
  gEdgeM = n.b > 0.99 || gSlot(int(n.a * 255.0 + 0.5), 3).x > 0.0 ? 9.0 : n.b * G_EDGE_R * uGBounds.z / uGRes;
  if (n.b * G_EDGE_R > 0.75) return s; // the nearest centre is further from any edge than from lp
  vec2 c = tc - 0.5, f = fract(c); float p[4];
  for (int k = 0; k < 4; k++) {
    vec4 t = texelFetch(uGIds, clamp(ivec2(floor(c)) + ivec2(k & 1, k >> 1), ivec2(0), hi), 0);
    p[k] = int(t.r * 255.0 + 0.5) == s ? t.b : -t.b;
  }
  float e = mix(mix(p[0], p[1], f.x), mix(p[2], p[3], f.x), f.y);
  int o = int(n.a * 255.0 + 0.5);
  if (e < 0.0) { int q = s; s = o; o = q; }
  gEdgeM = gSlot(o, 3).x > 0.0 ? 9.0 : abs(e) * G_EDGE_R * uGBounds.z / uGRes;
  return s;
}
`;

/*
 * Detail tiers (CM_DETAIL, the preset's `shading`; see render/materials.ts setShadingDetail):
 *   2 = full: noise from the baked ground textures (render/groundNoise.ts; the terms every ground pixel needs are
 *       channels of gA / gB / gC), and hashed value noise (lsNoise) only for what a texture can't hold: blade- and
 *       grain-sized noise under the camera, and thin iso-lines (cracks, patch edges)
 *   1 = every noise call is one tap of the shared noise texture (uCmNoise, declared by the pipeline's
 *       CM_FRAG_PARS; fbm baked in), fine grain included
 *   0 = texture taps, no fine-grain taps (their mean, 0.5, stands in), no cracks, a tighter near radius
 * Bump: full tier only. A term is skipped, not just faded, once its footprint fade reaches 0. Noise calls are gN (value noise), gF (fbm) and gFn (fine grain), each given the
 * noise coordinate x and its scale s per metre: in the lean tiers s and the pixel footprint gFp (set before
 * the near-field branch, inside which implicit derivatives are undefined) pick the mip.
 */
const GLSL_PATTERNS = /* glsl */ `
uniform vec4 uLsSeason;
uniform float uLsTime;
#ifndef CM_DETAIL
  #define CM_DETAIL 2
#endif
#if CM_DETAIL >= 2
  ${GLSL_GROUND_NOISE}
  #define gN(x, s) gTapB(x, s)
  #define gF(x, s) gTapF(x, s)
  #define gFn(x, s) gTapN(x, s)
  #define gLine(x, s) lsNoise(x)
  #define gFp gFw
  #define G_LAWN gA.r
  #define G_DRY gA.g
  #define G_GRIME gA.b
  #define G_CLOVER gB.r
  #define G_CLUMP gB.g
  #define G_ASPHALT gB.b
  #define G_WHEEL gB.a
  #define G_TUFT gC.g
  #define G_STONE gC.b
#else
  float gFp;
  vec4 gTex(vec2 x, float s) {
    return textureLod(uCmNoise, x * ${(1 / CM_NOISE_CELLS).toFixed(8)}, log2(max(gFp * s * ${NOISE_TEXELS_PER_CELL.toFixed(1)}, 1e-4)));
  }
  #define gN(x, s) gTex(x, s).r
  #define gF(x, s) gTex(x, s).a
  #if CM_DETAIL == 1
    #define gFn(x, s) gTex(x, s).b
  #else
    #define gFn(x, s) 0.5
  #endif
  #define gLine(x, s) gN(x, s)
  #define G_LAWN gF(p * 0.13, 0.13)
  #define G_DRY gN(p * 0.04 + 3.0, 0.04)
  #define G_GRIME gF(p * 0.025 + 7.0, 0.025)
  #define G_CLOVER gFn(p * 0.6 + 9.0, 0.6)
  #define G_CLUMP gN(vec2(p.x, -p.y) * 0.7, 0.7)
  #define G_ASPHALT gF(p * 0.3, 0.3)
  #define G_WHEEL gFn(p * 0.15 + 4.0, 0.15)
  #define G_TUFT gFn(p * 7.0, 7.0)
  #define G_STONE gFn(p * 13.0, 13.0)
#endif
#if CM_DETAIL >= 1
  // pixel footprint (m) below which the procedural patterns run, and where they start fading out
  #define G_NEAR 0.45
  #define G_FADE 0.22
#else
  #define G_NEAR 0.16
  #define G_FADE 0.08
#endif
// ... and out to which the class edges are rebuilt exactly from the id map (flat slot colours beyond G_NEAR)
#define G_CRISP 1.1

${GLSL_LAWN}
#if CM_DETAIL >= 1
  ${GLSL_TURF}
#endif
float gPaved = 0.0; // share of walked paving around (lawn wear)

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

#if CM_DETAIL >= 1
// A concrete walk in use (src/landscape/wear.ts has the rest): some slabs replaced (paler) or stained, dirt along the
// joints, gum trodden flat, and now and then a hairline crack across a slab. h = a hash of the slab. Keeps the mean colour.
vec3 gUsedSlab(vec3 c, vec3 base, vec2 p, vec2 q, vec2 unit, vec2 id, float e, float h, float fp, float jfade, float fineFade, inout float hgt) {
  c *= 1.0 + (0.07 * step(0.92, h) - 0.056 * step(h, 0.1)) * jfade;
  float dirt = 1.0 - smoothstep(0.0, 0.08, e);
  c *= 1.0 + (0.007 - 0.13 * dirt) * jfade;
  if (fineFade > 0.0) {
    vec2 g = p * 1.6, r = lsHash22(floor(g));
    float d = length(fract(g) - 0.15 - 0.7 * r) / 1.6;
    c *= 1.0 - 0.3 * step(0.86, fract(r.x * 23.7 + r.y)) * (1.0 - smoothstep(0.014, 0.024 + fp, d)) * fineFade;
  }
  if (jfade > 0.0 && abs(h - 0.5) < 0.05) {
    float w = 0.5 + 0.35 * (lsNoise(vec2(q.y * 1.7, id.x * 7.3 + id.y)) - 0.5);
    float crack = 1.0 - smoothstep(0.0, 0.003 + fp * 0.7, abs(fract(q.x / unit.x) - w) * unit.x);
    crack *= jfade * min(1.0, 0.004 / max(fp, 1e-4)); // under a pixel wide: fainter instead of wider
    c = mix(c, base * 0.5, crack * 0.75);
    hgt -= crack * 0.0015;
  }
  return c;
}
#endif

vec3 gPattern(int s, vec4 r0, vec2 p, float ang, float fp, out float rough, out float hgt) {
  vec4 r1 = gSlot(s, 1), r2 = gSlot(s, 2);
  vec3 base = r0.rgb; int pat = int(r0.a + 0.5) & ${G_NATURAL - 1}; vec3 jc = r1.rgb; float vary = r1.a;
  vec2 unit = max(r2.xy, vec2(0.02)); rough = r2.z; float stripes = r2.w;
  hgt = 0.0;
  float ca = cos(ang), sa = sin(ang);
  vec2 q = vec2(ca * p.x + sa * p.y, -sa * p.x + ca * p.y);
  float detail = 1.0 - smoothstep(0.03, 0.22, fp);
  float jfade = 1.0 - smoothstep(0.015, 0.09, fp);
  float fineFade = 1.0 - smoothstep(0.004, 0.025, fp);
  vec3 c = base;
  // blade / grit-sized noise under the camera: one hashed noise for the patterns that have it
  float grain = 0.5;
#if CM_DETAIL >= 2
  if (fineFade > 0.0 && (pat == ${PAT.plain} || pat == ${PAT.asphalt} || pat == ${PAT.turf} || pat == ${PAT.track}))
    grain = lsNoise(p * (pat == ${PAT.asphalt} ? 55.0 : pat == ${PAT.track} ? 80.0 : 70.0));
#elif CM_DETAIL == 1
  float gs = pat == ${PAT.asphalt} ? 55.0 : pat == ${PAT.track} ? 80.0 : 70.0;
  if (pat != ${PAT.grass}) grain = gFn(p * gs, gs);
#endif
  if (pat == ${PAT.grass} || pat == ${PAT.turf}) {
    if (pat == ${PAT.grass}) c = gLawnTone(base, G_LAWN, G_DRY, G_CLOVER);
    else {
      c = base * (0.84 + 0.32 * G_LAWN);
#if CM_DETAIL >= 1
      c *= 1.0 + (lsHash12(floor(p * 28.0)) - 0.5) * 0.36 * fineFade; // synthetic turf: coarse, even grain
#endif
    }
    c *= 1.0 + (G_TUFT - 0.5) * 0.16 * detail;
    c *= 1.0 + (grain - 0.5) * 0.3 * fineFade;
    if (stripes > 0.0) { float band = smoothstep(0.42, 0.58, abs(fract(q.x / (2.0 * stripes)) - 0.5) * 2.0); c *= mix(0.94, 1.06, band); }
    if (pat == ${PAT.grass}) {
#if CM_DETAIL >= 1
      // up close the baked turf: blades over dark gaps, a yellow one here and there, clover leaves in its patches. Its
      // light has mean 1 and its mips settle there, so the lawn keeps its tone from the feet to the horizon
      bool lawn = r0.a > ${G_LAWNS - 0.5};
      float turfK = 1.0 - smoothstep(0.014, 0.035, gFp);
      vec4 turf = vec4(0.5, 0.5, 0.0, 0.6);
      if (turfK > 0.0) {
        turf = gTurf(p, gFp);
        c *= 1.0 + (turf.r - 0.5) * 1.1 * turfK;
        c = mix(c, c * vec3(1.2, 1.06, 0.62), smoothstep(0.8, 0.95, turf.g) * 0.7 * turfK);
        if (lawn) c = mix(c, c * vec3(0.72, 0.95, 0.78) * (0.55 + 0.75 * turf.b), min(turf.b * 3.0, 1.0) * gCloverShare(G_CLOVER) * uLsSeason.w * turfK);
        hgt = (turf.r - 0.5) * 0.006 * turfK;
      }
      if (uLsSeason.x > 0.0) c = gDry(c, uLsSeason.x * (0.7 + 0.6 * gN(p * 0.05, 0.05)));
      if (lawn && gPaved > 0.2) {
        // trodden: straw and packed soil between what is left of the grass
        float w = gLawnWear(gPaved, G_CLUMP);
        c = mix(c, gDry(c, 0.8), 0.6 * w);
        c = mix(c, vec3(0.2, 0.145, 0.09) * (0.55 + 0.75 * turf.a), w * 0.75 * (1.0 - smoothstep(0.25, 0.75, turf.r + 0.25 * (1.0 - w))));
      }
#else
      if (uLsSeason.x > 0.0) c = gDry(c, uLsSeason.x * (0.7 + 0.6 * gN(p * 0.05, 0.05)));
#endif
    }
    rough = 0.96;
  } else if (pat == ${PAT.asphalt}) {
    c = base * (0.88 + 0.22 * G_ASPHALT);
    c *= 1.0 + (grain - 0.5) * 0.28 * fineFade + (G_STONE - 0.5) * 0.12 * detail;
    c += step(0.965, grain) * 0.05 * fineFade;
    // tyre-polished wheel paths are a touch darker and smoother
    rough -= 0.05 * smoothstep(0.55, 0.75, G_WHEEL);
#if CM_DETAIL >= 1
    if (jfade > 0.0) {
      float crack = smoothstep(0.45, 0.6, gLine(p * 0.11 + 5.0, 0.11)); // gLine: which stretches crack stays put
      if (crack > 0.0) {
        // about metres from the line (the noise climbs some 0.35 a metre there), ragged by the stones; fainter, not wider, when under a pixel
        float cd = abs(gLine(p * 0.35 + 3.0, 0.35) - 0.5) * 2.9 + (G_STONE - 0.5) * 0.02 * detail;
        crack *= (1.0 - smoothstep(0.0, 0.012 + fp * 0.9, abs(cd))) * min(1.0, 0.016 / max(fp, 1e-4));
        c = mix(c, base * 0.45, crack * jfade * 0.8);
        hgt = -crack * 0.002;
      }
    }
#endif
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
#if CM_DETAIL >= 1
    if (slab && jfade > 0.0) c = gUsedSlab(c, base, p, q, unit, id, e, fract(t * 57.31), fp, jfade, fineFade, hgt);
#endif
    c *= 0.93 + 0.12 * gF(p * (slab ? 0.6 : 1.7), slab ? 0.6 : 1.7);
    c *= 1.0 + (gFn(p * 38.0, 38.0) - 0.5) * 0.14 * detail;
    if (pat == ${PAT.planks}) c *= 0.9 + 0.2 * gFn(vec2(q.x * 2.5, q.y * 90.0), 90.0) * detail;
    float bevel = slab ? 1.0 : smoothstep(0.0, 0.012, e);
    c *= mix(1.0, 0.86 + 0.14 * bevel, jfade);
    c = mix(c, jc, joint * jfade);
    hgt -= (joint * (slab ? 0.004 : 0.003) + (1.0 - bevel) * 0.003) * jfade;
    rough = rough - 0.04 * t;
  } else if (pat == ${PAT.mulch}) {
    float chips = gFn(vec2(q.x * 22.0, q.y * 7.0), 22.0) * 0.55 + gFn(p * 11.0, 11.0) * 0.45;
    c = base * (0.62 + 0.72 * mix(0.5, chips, detail));
    c = mix(c, c * vec3(1.25, 0.92, 0.72), gN(p * 0.35, 0.35) * 0.45);
  } else if (pat == ${PAT.gravel}) {
    vec2 g = p * 26.0; float h = lsHash12(floor(g));
    float pebble = smoothstep(0.55, 0.2, length(fract(g) - 0.5));
    c = base * (0.82 + 0.36 * mix(0.5, h, detail)) * mix(1.0, 0.82 + 0.22 * pebble, detail);
    c *= mix(vec3(1.0), vec3(1.06, 1.0, 0.92), lsHash12(floor(g) + 3.0) * detail);
    hgt = pebble * 0.004 * detail;
  } else if (pat == ${PAT.track}) {
    c = base * (0.9 + 0.16 * gF(p * 0.4, 0.4));
    c *= 1.0 + (grain - 0.5) * 0.25 * fineFade;
  } else if (pat == ${PAT.water}) {
    float w = gN(p * 1.4 + vec2(uLsTime * 0.35, uLsTime * 0.21), 1.4) + gFn(p * 3.3 - vec2(uLsTime * 0.27, -uLsTime * 0.31), 3.3);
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
    c = base * (0.75 + 0.45 * gF(p * 1.3, 1.3));
    if (pat == ${PAT.forest}) c = mix(c, vec3(0.16, 0.11, 0.06), smoothstep(0.45, 0.8, gN(p * 0.5 + 2.0, 0.5)) * 0.6);
    c *= 1.0 + (gFn(p * 16.0, 16.0) - 0.5) * 0.3 * detail;
    rough = 1.0;
  } else if (pat == ${PAT.stripes}) {
    float band = smoothstep(0.45, 0.55, abs(fract(q.x / (2.0 * unit.x)) - 0.5) * 2.0);
    c = mix(base, jc, band) * (0.95 + 0.08 * gF(p * 0.7, 0.7));
  } else {
    c = base * (0.94 + 0.1 * gF(p * 0.5, 0.5));
    c *= 1.0 + (gFn(p * 20.0, 20.0) - 0.5) * 0.08 * detail;
  }
  // large-scale grime / wear so big areas never look flat
  c *= 0.93 + 0.13 * G_GRIME;
  return c;
}

// season + canopy effects (leaf litter, shade); natural = 1 for vegetated classes
vec3 gSeasonal(vec3 c, vec2 p, float natural, float canopy, float detail) {
  if (uLsSeason.y > 0.0) { // leaf litter (autumn / winter only: a uniform branch)
    float litterAmt = uLsSeason.y * (0.12 + 0.88 * canopy) * mix(0.06, 1.0, natural) * (0.6 + 0.8 * gN(p * 0.3, 0.3));
    vec2 lc = floor(p * 11.0); vec2 lf = fract(p * 11.0) - 0.5;
    float la = lsHash12(lc + 2.0) * 6.2831;
    lf = mat2(cos(la), -sin(la), sin(la), cos(la)) * (lf + (lsHash22(lc) - 0.5) * 0.3);
    float shape = 1.0 - smoothstep(0.24, 0.3, length(lf * vec2(1.0, 1.9)));
    float leaf = step(1.0 - litterAmt * 0.8, lsHash12(lc)) * shape;
    vec3 leafCol = mix(vec3(0.36, 0.15, 0.05), vec3(0.5, 0.33, 0.08), lsHash12(lc + 4.0));
    leafCol = mix(leafCol, vec3(0.24, 0.16, 0.1), lsHash12(lc + 9.0) * 0.7);
    c = mix(c, mix(c, leafCol, litterAmt * 0.45), 1.0 - detail);
    c = mix(c, leafCol, leaf * detail);
  }
  c *= 1.0 - canopy * 0.12 * natural;
  return c;
}
`;

export interface GroundMaterialOptions { map: GroundMap }

/** Terrain material: class map + procedural detail. Passed through finalizeMaterial(…, 'ground'). */
export function groundMaterial({ map }: GroundMaterialOptions): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.92, metalness: 0 });
  mat.defines = { CM_GROUND_NOISE: '', CM_BOUNCE_VERTEX: '' }; // (render/bounceChunk.ts: a vertex every 1 to 4 m, the grid every 3)
  // CM_GROUND reads gA / gB / gC (render/groundNoise.ts)
  const uniforms = { ...map.uniforms(), uLsSeason: seasonUniforms.uLsSeason, uLsTime: envUniforms.uTime, ...groundNoiseUniforms, ...turfUniforms };
  mat.userData.groundUniforms = uniforms;
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${GLSL_NOISE}\n${GLSL_GROUND_DECL}\n${GLSL_PATTERNS}\nfloat gRough; float gH;`)
      .replace('#include <map_fragment>', /* glsl */ `
        {
          vec2 lp = vec2(vCmW.x, -vCmW.z);
          vec2 guv = (lp - uGBounds.xy) / uGBounds.zw;
          float fp = max(length(dFdx(lp)), length(dFdy(lp)));
          #if CM_DETAIL < 2
            gFp = fp;
          #endif
          // id-map texel coordinates per screen pixel (taken here, in uniform control flow)
          vec2 gDx = dFdx(guv), gDy = dFdy(guv);
          vec2 gTcDx = gDx * uGRes, gTcDy = gDy * uGRes;
          vec2 around = texture(uGCanopy, guv).rg;
          float canopy = around.r;
          gPaved = around.g;
          // the colour map only shows from G_CRISP * 0.6 on: nearer pixels skip its (anisotropic) tap
          vec4 far = vec4(0.0);
          if (fp > G_CRISP * 0.6) far = textureGrad(uGCol, guv, gDx, gDy);
          vec3 col = gDry(far.rgb, uLsSeason.x * far.a);
          float farN = far.a;
          #if CM_DETAIL >= 2
            gFw = sqrt(length(dFdx(lp)) * length(dFdy(lp)));
            gA = gNoiseA(lp); gB = gNoiseB(lp); gC = vec4(0.5);
            if (fp < 0.22 || distance(vCmW, cameraPosition) < 140.0) gC = gNoiseC(lp);
          #endif
          gRough = 0.92; gH = 0.0;
          ivec2 hi = ivec2(int(uGRes) - 1);
          vec4 tn = texelFetch(uGIds, clamp(ivec2(guv * uGRes), ivec2(0), hi), 0);
          // the slot here (sa, angle ga) and the one across the nearest edge (sf), mixed by te (1 = all here);
          // sb = the slot across an edge close enough to dress (soil gap, seam), -1 = none
          int sa = int(tn.r * 255.0 + 0.5), sf = sa, sb = -1; float te = 1.0, ga = tn.g;
          float phi = 1.0, aa = 0.0;
          // B = 255 (solid): no edge within reach of any of the four taps, so the nearest texel says it all; mid range
          // two texels or more from any class edge does too
          if (tn.b < 0.998 && (fp < G_NEAR || (fp < G_CRISP && tn.b < 0.99))) {
            vec2 tc = guv * uGRes - 0.5, f = fract(tc);
            // the four texels round the pixel, (0,0) (1,0) (0,1) (1,1): slot, angle (g), edge distance in m (b * tm),
            // slot across it (a)
            float tm = uGBounds.z / uGRes * G_EDGE_R;
            ivec2 i0 = ivec2(floor(tc));
            vec4 t0 = texelFetch(uGIds, clamp(i0, ivec2(0), hi), 0), t1 = texelFetch(uGIds, clamp(i0 + ivec2(1, 0), ivec2(0), hi), 0);
            vec4 t2 = texelFetch(uGIds, clamp(i0 + ivec2(0, 1), ivec2(0), hi), 0), t3 = texelFetch(uGIds, clamp(i0 + 1, ivec2(0), hi), 0);
            vec4 S = vec4(t0.r, t1.r, t2.r, t3.r), D = vec4(t0.b, t1.b, t2.b, t3.b) * tm;
            vec4 W = vec4(1.0 - f.x, f.x, 1.0 - f.x, f.x) * vec4(1.0 - f.y, 1.0 - f.y, f.y, f.y);
            // each slot's share of the pixel; the largest is the slot here, the next one lies across the edge
            vec4 tot = vec4(dot(W, vec4(equal(S, S.xxxx))), dot(W, vec4(equal(S, S.yyyy))), dot(W, vec4(equal(S, S.zzzz))), dot(W, vec4(equal(S, S.wwww))));
            vec2 best = vec2(S.x, t0.g); float m = tot.x;
            if (tot.y > m) { best = vec2(S.y, t1.g); m = tot.y; }
            if (tot.z > m) { best = vec2(S.z, t2.g); m = tot.z; }
            if (tot.w > m) best = vec2(S.w, t3.g);
            vec4 here = vec4(equal(S, best.xxxx)), other = tot * (1.0 - here);
            float s2 = S.x; m = other.x;
            if (other.y > m) { s2 = S.y; m = other.y; }
            if (other.z > m) { s2 = S.z; m = other.z; }
            if (other.w > m) { s2 = S.w; m = other.w; }
            // signed distance (m) to the edge of the slot here: bilinear over the taps (exact for straight
            // edges at any angle); its screen-space width comes from the analytic gradient, so it never
            // depends on derivatives taken inside this branch
            vec4 P = D * (2.0 * here - 1.0);
            phi = dot(P, W);
            vec2 gphi = vec2(mix(P.y - P.x, P.w - P.z, f.y), mix(P.z - P.x, P.w - P.y, f.x));
            aa = abs(dot(gphi, gTcDx)) + abs(dot(gphi, gTcDy));
            // the larger share is not always the side the pixel lies on (corners, bends): the distance decides, or the
            // pixel would show the flat colour of the slot across the edge instead of its pattern
            if (phi < 0.0) {
              float s1 = best.x;
              best = vec2(s2, s2 == S.x ? t0.g : s2 == S.y ? t1.g : s2 == S.z ? t2.g : t3.g);
              s2 = s1; phi = -phi;
            }
            sa = sf = int(best.x * 255.0 + 0.5); ga = best.y;
            // the class across the nearest edge: the other slot in this cell, else (a cell of one slot
            // near an edge) the across-slot stored with the nearest tap
            if (m > 0.0) { sf = sb = int(s2 * 255.0 + 0.5); te = clamp(0.5 + phi / max(aa, 0.003), 0.0, 1.0); }
            else if (phi < 0.3) {
              vec2 near = vec2(t0.b, t0.a);
              if (t1.b < near.x) near = t1.ba;
              if (t2.b < near.x) near = t2.ba;
              if (t3.b < near.x) near = t3.ba;
              if (near.x < 0.99) sb = int(near.y * 255.0 + 0.5);
            }
          }
          // the slots' colours (rgb) and pattern + vegetated flag (w)
          vec4 ra = vec4(0.0), rf = ra;
          if (fp < G_CRISP) { ra = gSlot(sa, 0); rf = ra; if (te < 0.999) rf = gSlot(sf, 0); }
          if (fp < G_CRISP && fp > G_FADE) {
            // out to G_CRISP the flat slot colours with the exact edge replace the colour map (one texel per two id
            // texels, filtered), so path and lawn edges stay sharp in the middle distance and from the air
            float ck = smoothstep(G_CRISP * 0.6, G_CRISP, fp);
            farN = mix(mix(step(63.5, rf.w), step(63.5, ra.w), te), far.a, ck);
            col = mix(gDry(mix(rf.rgb, ra.rgb, te), uLsSeason.x * farN), col, ck);
          }
          if (fp < G_NEAR) {
            float r1, h1;
            float A = 3.14159265 * 255.0 / 256.0;
            vec3 c1 = gPattern(sa, ra, lp, ga * A, fp, r1, h1);
            vec3 c = c1; float rr = r1, hh = h1; float nat1 = step(63.5, ra.w), nat = nat1;
            vec4 rb = sb >= 0 ? gSlot(sb, 0) : ra;
            float nat2 = step(63.5, rb.w);
            bool soft = sb >= 0 && abs(nat1 - nat2) > 0.5; // lawn / bed against paving
            float edgeK = 1.0 - smoothstep(0.02, 0.12, fp);
            if (te < 0.999) {
              // the other side of an edge (a pixel-wide anti-aliasing band) is its flat slot colour, the mean of its
              // pattern: one gPattern per pixel, and one inlined copy (a second one took D3D seconds to compile)
              float r2 = gSlot(sf, 2).z, h2 = 0.0;
              vec3 c2 = rf.rgb;
              if ((int(rf.w + 0.5) & ${G_NATURAL - 1}) == ${PAT.grass}) c2 = gDry(c2, uLsSeason.x); // as gPattern does
              c = mix(c2, c1, te); rr = mix(r2, r1, te); hh = mix(h2, h1, te); nat = mix(nat2, nat1, te);
            }
            if (soft) {
              // + on the vegetated side: a dark soil gap at the cut edge, worn grass behind it, and soil
              // washed a few cm onto the paving. A lawn's edge is no ruled line: the gap opens and closes (d2) and
              // in places the grass creeps a few cm over the paving
              float dl = nat1 > 0.5 ? phi : -phi, d2 = dl;
              vec4 rv = nat1 > 0.5 ? ra : rb;
              #if CM_DETAIL >= 1
              if ((int(rv.w + 0.5) & ${G_NATURAL - 1}) == ${PAT.grass}) {
                vec2 p = lp;
                float rag = G_TUFT + 0.5 * G_CLUMP - 0.75;
                d2 += rag * 0.06;
                float creep = smoothstep(0.0, 0.012 + aa, d2 - 0.012) * step(dl, 0.0) * edgeK;
                c = mix(c, gDry(rv.rgb, uLsSeason.x) * (0.45 + G_TUFT), creep * 0.9);
              }
              #endif
              float ew = max(aa, 0.004);
              float inV = smoothstep(-ew * 0.5, ew * 0.5, dl);
              float gap = inV * (1.0 - smoothstep(0.02, 0.055 + ew, d2));
              float worn = inV * (1.0 - smoothstep(0.05, 0.28, d2));
              float wash = (1.0 - inV) * (1.0 - smoothstep(0.0, 0.05 + ew, -dl));
              c *= 1.0 - 0.14 * worn * edgeK;
              c = mix(c, vec3(0.13, 0.095, 0.065), gap * 0.75 * edgeK);
              c = mix(c, c * vec3(0.84, 0.8, 0.74), wash * edgeK);
              hh -= 0.012 * gap * edgeK;
              rr = mix(rr, 1.0, gap * edgeK);
            } else if (sb >= 0 && nat1 < 0.5) {
              // two hard surfaces (sidewalk / road, paving / plaza): a thin dark joint along the edge
              float seam = 1.0 - smoothstep(0.006, 0.014 + aa, abs(phi));
              c *= 1.0 - 0.3 * seam * edgeK;
              hh -= 0.003 * seam * edgeK;
            }
            float detail = 1.0 - smoothstep(0.03, 0.22, fp);
            c = gSeasonal(c, lp, nat, canopy, detail);
            float k = smoothstep(G_FADE, G_NEAR, fp);
            col = k > 0.0 ? mix(c, gSeasonal(col, lp, farN, canopy, 0.0), k) : c;
            gRough = mix(rr, 0.92, k); gH = hh * (1.0 - k);
          } else col = gSeasonal(col, lp, farN, canopy, 0.0);
          // contact shadows (src/landscape/contact.ts): baked wall-foot bands and furniture blobs, and soft discs
          // under the nearby moving bodies (avatars, buggies)
          float gao = texture(uGContact, guv, -1.0).r * uGContactK;
          if (uGOcc[0].w > 0.0) {
            vec2 cd = vCmW.xz - cameraPosition.xz;
            if (dot(cd, cd) < 3600.0) {
              for (int k = 0; k < ${G_OCC}; k++) {
                vec4 o = uGOcc[k];
                vec2 dd = (lp - o.xy) / o.z;
                float q = max(1.0 - dot(dd, dd), 0.0);
                gao = max(gao, o.w * q * q);
              }
            }
          }
          diffuseColor.rgb *= col * (1.0 - gao);
        }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = gRough;')
      .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
        {
          // runs after the render pipeline's ground block: keep glossy classes (water) glossy
          if (gRough < 0.5) roughnessFactor = min(roughnessFactor, gRough);
        }`);
  };
  mat.customProgramCacheKey = () => 'cmusim-ground-v7';
  return finalizeMaterial(mat, 'ground');
}

/** Back-compat helper: a GroundMap over the given features. */
export function buildGroundMap(features: GroundFeature[], b: GroundBounds, trees: Tree[] = []) {
  return new GroundMap(features, b, trees);
}
