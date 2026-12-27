/**
 * What the lawn's ground (src/groundcover.ts) and its 3D tufts (src/landscape/grass.ts) share, so blades, the ground
 * between them and the lawn beyond the last blade agree: the lawn's tone, where it is worn, and the baked close-up
 * textures (mown turf seen from above; hedge leaves for src/landscape/hedges.ts). Pure: no three.js, no DOM
 * (tests: src/landscape/tests/lawn.test.mjs).
 */

// ---------------------------------------------------------------------------- shared GLSL
/**
 * The macro tone of grass over a slot colour, in the two steps the terrain takes it: gLawnTone in the ground cover's
 * pattern (lawn / dry / clover = its G_LAWN, G_DRY, G_CLOVER noises), cmGrassTone in the pipeline's ground block
 * (n1 large patches, n2 clumps, midF = 1 near .. 0 far). The tufts run both per vertex.
 */
export const GLSL_GRASS_TONE = /* glsl */ `
vec3 cmGrassTone( vec3 c, float n1, float n2, float midF ) {
  vec3 g = c * ( 0.8 + 0.34 * n1 ) * mix( 1.0, 0.86 + 0.28 * n2, midF );
  return mix( g, g * vec3( 1.22, 1.08, 0.62 ), smoothstep( 0.62, 0.9, n1 ) * 0.55 );
}
`;

export const GLSL_LAWN = /* glsl */ `
vec3 gLawnTone(vec3 base, float lawn, float dry, float clover) {
  vec3 c = base * (0.84 + 0.32 * lawn);
  c = mix(c, c * vec3(1.16, 1.07, 0.7), smoothstep(0.5, 0.85, dry) * 0.55);
  return mix(c, c * vec3(0.78, 0.9, 0.8), smoothstep(0.55, 0.9, clover) * 0.35); // clover / weeds
}
// share of clover plants in the sward (0 .. 1), in the patches gLawnTone tints
float gCloverShare(float clover) { return smoothstep(0.55, 0.85, clover) * 0.6; }
// trampling 0 .. 1: paved = share of walks around (groundRaster.ts pavedMap: about 0.5 along a straight edge, more in
// the corner between two walks, where people cut across), n = patch noise: a trodden edge is never an even band
float gLawnWear(float paved, float n) {
  float w = smoothstep(0.15, 0.7, paved);
  return w * smoothstep(0.35, 0.75, n + 0.25 * w);
}
vec3 gDry(vec3 c, float amt) {
  vec3 straw = vec3(dot(c, vec3(0.45, 0.45, 0.1))) * vec3(1.32, 1.12, 0.66);
  return mix(c, straw, clamp(amt, 0.0, 1.0));
}
`;

// ---------------------------------------------------------------------------- tufts
/** tufts per grid cell in the geometry, triangles per tuft */
export const TUFTS = 3;
export const TUFT_TRIS = 6;

/**
 * TUFTS crowns of six blades. A crown is a ring of six feet and six tips: blade i is the triangle foot i, foot i + 1,
 * tip i, so eighteen blades take the triangles of six bent ones. The vertex shader places every crown by itself.
 *   position  feet: unit ring (x, z), y 0; tips: lean (x, z) and height, in blade heights
 *   color     (0 at the foot .. 1 at the tip, feet: every second one 1 (the notches of a clover leaf), tips: a random
 *             per blade, crown number)
 *   normal    outward in x, z
 */
export function tuftArrays() {
  const pos: number[] = [], col: number[] = [], nrm: number[] = [], idx: number[] = [];
  const n = TUFT_TRIS;
  for (let t = 0; t < TUFTS; t++) {
    const o = t * n * 2;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      pos.push(Math.cos(a), 0, Math.sin(a));
      col.push(0, i & 1, t);
      nrm.push(Math.cos(a), 0, Math.sin(a));
    }
    for (let i = 0; i < n; i++) {
      const r = hash(i, t, 5), q = hash(i, t, 6);
      const a = ((i + 0.5 + (q - 0.5) * 0.9) / n) * Math.PI * 2, lean = 0.12 + 0.5 * r * r + 0.1 * (i % 3);
      pos.push(Math.cos(a) * lean, 1.1 - 0.5 * q - 0.35 * lean, Math.sin(a) * lean);
      col.push(1, hash(i, t, 7), t);
      nrm.push(Math.cos(a), 0, Math.sin(a));
      idx.push(o + i, o + n + i, o + ((i + 1) % n));
    }
  }
  return { position: new Float32Array(pos), color: new Float32Array(col), normal: new Float32Array(nrm), index: new Uint16Array(idx) };
}

// ---------------------------------------------------------------------------- baked close-up textures
/** integer hash to [0, 1) */
export function hash(x: number, y: number, seed: number) {
  let h = Math.imul(x, 0x27d4eb2d) ^ Math.imul(y, 0x165667b1) ^ Math.imul(seed, 0x9e3779b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

export const TILE = 512;
/** metres one tile covers */
export const TURF_M = 1.6, LEAF_M = 1.0;

/** shift a channel to mean 0.5 (127.5) */
function centre(d: Uint8Array, c: number) {
  let s = 0;
  for (let i = c; i < d.length; i += 4) s += d[i];
  const k = 127.5 - s / (d.length / 4);
  for (let i = c; i < d.length; i += 4) d[i] = Math.max(0, Math.min(255, d[i] + k + 0.5));
}

/**
 * Mown turf from above, tiling: thousands of blade strokes laid over each other in a jittered grid (so no patch is
 * denser than the next and the mips settle to one even tone).
 *   r  light (mean 0.5: gaps dark, upper blades bright)   g  one random per blade (its hue)
 *   b  clover leaves (0 = none, else their light)         a  soil crumbs for worn spots
 */
export function turfTile(): Uint8Array<ArrayBuffer> {
  const S = TILE, M = S - 1, d = new Uint8Array(S * S * 4), px = S / TURF_M;
  const G = 92; // strokes per side and layer
  for (let i = 0; i < S * S; i++) {
    d[i * 4] = 40;
    d[i * 4 + 1] = 110;
    d[i * 4 + 3] = 90 + 90 * hash(i % S >> 1, (i / S) >> 1, 3) + 60 * hash(i % S, (i / S) | 0, 4);
  }
  for (let layer = 0; layer < 3; layer++) {
    for (let j = 0; j < G; j++) for (let i = 0; i < G; i++) {
      const k = layer * 8 + 20, h1 = hash(i, j, k), h2 = hash(i, j, k + 1), h3 = hash(i, j, k + 2), h4 = hash(i, j, k + 3);
      const a = h1 * Math.PI * 2, len = (0.022 + 0.03 * h2) * px, bend = (h3 - 0.5) * 1.2;
      let x = ((i + h3) / G) * S, y = ((j + h4) / G) * S;
      const light = 78 + layer * 34 + 50 * hash(i, j, k + 4), hue = 255 * hash(i, j, k + 5);
      const n = Math.ceil(len);
      for (let s = 0; s < n; s++) {
        const u = s / n, b = a + bend * u, dx = Math.cos(b), dy = Math.sin(b);
        x += dx; y += dy;
        const v = light * (0.72 + 0.4 * u);
        // two texels (6 mm) wide, one at the tip
        for (let w = 0; w < (u < 0.75 ? 2 : 1); w++) {
          const o = (((Math.floor(y + dx * w) & M) * S) + (Math.floor(x - dy * w) & M)) * 4;
          d[o] = v; d[o + 1] = hue;
        }
      }
    }
  }
  centre(d, 0);
  centre(d, 1);
  // clover: three round leaflets, 15 mm each
  const C = 34, r = 0.0075 * px;
  for (let j = 0; j < C; j++) for (let i = 0; i < C; i++) {
    const cx = ((i + hash(i, j, 50)) / C) * S, cy = ((j + hash(i, j, 51)) / C) * S, a0 = hash(i, j, 52) * 6.283;
    const light = 130 + 110 * hash(i, j, 53);
    for (let l = 0; l < 3; l++) {
      const a = a0 + (l * Math.PI * 2) / 3, lx = cx + Math.cos(a) * r * 1.15, ly = cy + Math.sin(a) * r * 1.15;
      for (let y = Math.floor(ly - r); y <= ly + r; y++) for (let x = Math.floor(lx - r); x <= lx + r; x++) {
        const q = Math.hypot(x + 0.5 - lx, y + 0.5 - ly) / r;
        if (q < 1) d[((y & M) * S + (x & M)) * 4 + 2] = light * (1.05 - 0.35 * q);
      }
    }
  }
  return d;
}

/**
 * The face of a clipped hedge, tiling: small oval leaves laid over each other.
 *   r  light (midrib and rim, darker the deeper the leaf)   g  one random per leaf   b  depth (0 = the dark inside)
 */
export function leafTile(): Uint8Array<ArrayBuffer> {
  const S = TILE, M = S - 1, d = new Uint8Array(S * S * 4), px = S / LEAF_M;
  for (let i = 0; i < d.length; i += 4) { d[i] = 26; d[i + 1] = 128; d[i + 3] = 255; }
  const LAYERS = 4, G = 48;
  for (let layer = 0; layer < LAYERS; layer++) {
    for (let j = 0; j < G; j++) for (let i = 0; i < G; i++) {
      const k = 100 + layer * 8, a = hash(i, j, k) * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
      const L = (0.011 + 0.006 * hash(i, j, k + 1)) * px, W = L * (0.48 + 0.14 * hash(i, j, k + 2));
      const cx = ((i + hash(i, j, k + 3)) / G) * S, cy = ((j + hash(i, j, k + 4)) / G) * S;
      const depth = (layer + 0.6 + 0.4 * hash(i, j, k + 5)) / LAYERS, tilt = (hash(i, j, k + 6) - 0.5) * 0.5, hue = 255 * hash(i, j, k + 7);
      const R = Math.ceil(L);
      for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) {
        const u = (x * ca + y * sa) / L, v = (y * ca - x * sa) / (W * (1 - 0.35 * u));
        const q = u * u + v * v;
        if (q >= 1) continue;
        const o = (((Math.floor(cy) + y) & M) * S + ((Math.floor(cx) + x) & M)) * 4;
        // the two halves of a leaf catch the light differently, the midrib is a pale line
        const rib = Math.abs(v) < 0.14 ? 0.16 : 0;
        d[o] = 255 * Math.min(1, (0.16 + 0.56 * depth) * (1 + tilt * Math.sign(v) - 0.25 * q + rib));
        d[o + 1] = hue;
        d[o + 2] = 255 * depth * (1 - 0.3 * q);
      }
    }
  }
  return d;
}
