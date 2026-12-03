import * as THREE from 'three';
import type { GroundText } from '../data';
import { onQuality, TILE, tile, type Ground } from '../landscape/util';
import { finalizeMaterial } from './materials';

/**
 * Ground text: painted lettering and numbers lying flat on the ground (end-zone wordmarks, yard numbers,
 * lane numbers, road legends), from landscape specs' `ground_text` (pipeline/build_landscape.py).
 *
 * Letters are real font glyphs, never strokes: each distinct (font, character) is rasterized once with the
 * canvas text renderer and turned into a signed distance field (a Felzenszwalb/Huttenlocher euclidean distance
 * transform of the glyph's coverage, the TinySDF method). The fields share one R8 atlas (2048 wide, mipmapped,
 * anisotropic). Glyph positions come from the font's own advances and kerning (canvas measureText of each
 * prefix), so words space like the typeface. An SDF keeps edges sharp however close the camera gets: a glyph is
 * ~86 px of cap height in the atlas and the shader thresholds the interpolated distance, so 2 m end-zone letters
 * stay crisp underfoot. Outlines come from the same field (a second, lower quad per glyph draws the dilated
 * shape in the outline colour; the fill quad lies 5 mm above it, like paint laid in two coats).
 *
 * Geometry: one quad per glyph, subdivided about every 0.75 m and draped on the terrain (ground(x, y) + LIFT,
 * terrain normals), merged into one mesh per 64 m cell (C3) behind a bounds-based LOD, frozen (C5), no shadows
 * cast (it receives them). One material (MeshStandardMaterial finalized as 'ground', so wet / snow match the
 * ground under it) and one program for the whole feature, compiled with the landscape in the loader.
 *
 * Draw distance: each glyph carries its own (grows with letter height, see glyphDist); the fragment shader
 * dithers it out over the last 15 % (no popping); the per-preset scale is a uniform (no recompile on a
 * quality switch). `opacity` < 1 is worn paint: a fixed world-space fraction of the paint is missing, so the
 * turf or asphalt shows through without blending (alpha-tested, opaque pass, no sorting).
 */

export type GroundFont = GroundText['font'];

interface FontDef {
  /** canvas font with a {px} placeholder */
  css: string;
  /** a face shipped with the app (public/fonts), loaded by groundFontsReady() before the atlas is built */
  face?: { family: string; url: string };
}
/** Canvas fonts: the sign-text faces (src/render/text.ts) plus athletic faces for fields and courts. */
const FONTS: Record<string, FontDef> = {
  sans: { css: '600 {px}px "Helvetica Neue", Helvetica, Arial, sans-serif' },
  'sans-bold': { css: '700 {px}px "Helvetica Neue", Helvetica, Arial, sans-serif' },
  serif: { css: '600 {px}px Georgia, "Times New Roman", serif' },
  condensed: { css: '600 {px}px "Arial Narrow", "Roboto Condensed", Arial, sans-serif' },
  mono: { css: '600 {px}px Consolas, "Courier New", monospace' },
  // heavy athletic block (wordmarks, big field numerals)
  block: { css: '900 {px}px "Arial Black", "Helvetica Neue", Helvetica, Arial, sans-serif' },
  'condensed-bold': { css: '700 {px}px "Arial Narrow", "Roboto Condensed", "Helvetica Neue", Arial, sans-serif' },
  slab: { css: '700 {px}px Rockwell, "Roboto Slab", "Clarendon", Georgia, serif' },
  // classic high-contrast roman (wordmarks set in a Times-like serif)
  roman: { css: '700 {px}px "Times New Roman", Times, "Liberation Serif", "Nimbus Roman", serif' },
  // collegiate varsity block (yard numerals): Graduate, SIL OFL 1.1 (public/fonts/OFL-Graduate.txt)
  athletic: {
    css: '400 {px}px "CM Graduate", "Arial Black", Arial, sans-serif',
    face: { family: 'CM Graduate', url: 'fonts/graduate-latin.woff2' },
  },
};

let fontsReady: Promise<void> | null = null;
/**
 * Load the fonts the app ships (FontFace from public/fonts) so the canvas rasterizes real glyphs, not a fallback.
 * Awaited with the text chunk, before the landscape is built (src/main.ts); never rejects.
 */
export function groundFontsReady(): Promise<void> {
  if (fontsReady) return fontsReady;
  const base = (import.meta as unknown as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/';
  const faces = Object.values(FONTS).flatMap((f) => (f.face ? [f.face] : []));
  fontsReady = Promise.all(faces.map(async ({ family, url }) => {
    try {
      if (typeof FontFace === 'undefined' || typeof document === 'undefined') return;
      const face = new FontFace(family, `url(${base}${url})`);
      await face.load();
      document.fonts.add(face);
    } catch (e) {
      console.warn(`ground text: font ${family} failed to load, using a fallback`, e);
    }
  })).then(() => undefined);
  return fontsReady;
}
/** canvas font string for a face (sign text uses the same faces: src/render/text.ts) */
export const fontCss = (f: string, px: number) => (FONTS[f] ?? FONTS['sans-bold']).css.replace('{px}', String(px));

// ------------------------------------------------------------------------------------------ SDF atlas
/** raster size of a glyph's em (px): cap height is ~0.72 of it */
const FONT_PX = 120;
/** distance-field spread (px) and the empty margin around each glyph cell */
const RADIUS = 24;
const BUF = 24;
/** field value at the glyph edge; values below it are outside (EDGE * RADIUS px of outside range for outlines) */
const EDGE = 0.66;
const ATLAS_W = 2048;
const INF = 1e20;

interface Glyph {
  /** atlas cell in px (x < 0 until packed) */
  x: number; y: number; w: number; h: number;
  /** quad relative to the pen position on the baseline, px (y up) */
  qx0: number; qy0: number;
  data: Uint8Array;
}

/** 1D squared euclidean distance transform (Felzenszwalb & Huttenlocher) over grid[offset + i * stride]. */
function edt1d(grid: Float64Array, offset: number, stride: number, length: number, f: Float64Array, v: Uint16Array, z: Float64Array) {
  v[0] = 0; z[0] = -INF; z[1] = INF;
  for (let q = 0; q < length; q++) f[q] = grid[offset + q * stride];
  for (let q = 1, k = 0, s = 0; q < length; q++) {
    do {
      const r = v[k];
      s = (f[q] - f[r] + q * q - r * r) / (q - r) / 2;
    } while (s <= z[k] && --k > -1);
    k++;
    v[k] = q; z[k] = s; z[k + 1] = INF;
  }
  for (let q = 0, k = 0; q < length; q++) {
    while (z[k + 1] < q) k++;
    const r = v[k], qr = q - r;
    grid[offset + q * stride] = f[r] + qr * qr;
  }
}

function edt2d(grid: Float64Array, w: number, h: number) {
  const n = Math.max(w, h);
  const f = new Float64Array(n), v = new Uint16Array(n), z = new Float64Array(n + 1);
  for (let x = 0; x < w; x++) edt1d(grid, x, w, h, f, v, z);
  for (let y = 0; y < h; y++) edt1d(grid, y * w, 1, w, f, v, z);
}

class GlyphAtlas {
  private readonly ctx: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;
  private readonly canvas: HTMLCanvasElement | OffscreenCanvas;
  readonly glyphs = new Map<string, Glyph | null>();
  /** cap height (px at FONT_PX) per font */
  private readonly caps = new Map<string, number>();

  constructor() {
    const c = typeof document !== 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(256, 256);
    c.width = c.height = 256;
    this.canvas = c;
    this.ctx = c.getContext('2d', { willReadFrequently: true }) as CanvasRenderingContext2D;
  }

  cap(font: string): number {
    let v = this.caps.get(font);
    if (v == null) {
      this.ctx.font = fontCss(font, FONT_PX);
      v = this.ctx.measureText('H').actualBoundingBoxAscent || FONT_PX * 0.72;
      this.caps.set(font, v);
    }
    return v;
  }

  /** pen x (px at FONT_PX) of every character of `s`: the font's own advances and kerning */
  advances(font: string, s: string): { xs: number[]; width: number } {
    const ctx = this.ctx;
    ctx.font = fontCss(font, FONT_PX);
    const chars = [...s];
    const xs: number[] = [];
    let pre = '';
    for (const ch of chars) {
      xs.push(pre ? ctx.measureText(pre).width : 0);
      pre += ch;
    }
    return { xs, width: ctx.measureText(s).width };
  }

  /** the glyph's SDF cell (rasterized on first use); null for blank characters */
  glyph(font: string, ch: string): Glyph | null {
    const key = `${font}\u0000${ch}`;
    if (this.glyphs.has(key)) return this.glyphs.get(key)!;
    const g = ch.trim() ? this.rasterize(font, ch) : null;
    this.glyphs.set(key, g);
    return g;
  }

  private rasterize(font: string, ch: string): Glyph | null {
    const ctx = this.ctx;
    ctx.font = fontCss(font, FONT_PX);
    const m = ctx.measureText(ch);
    const L = Math.ceil(m.actualBoundingBoxLeft), R = Math.ceil(m.actualBoundingBoxRight);
    const A = Math.ceil(m.actualBoundingBoxAscent), D = Math.ceil(m.actualBoundingBoxDescent);
    if (L + R <= 0 || A + D <= 0) return null;
    const w = L + R + 2 * BUF, h = A + D + 2 * BUF;
    if (this.canvas.width < w || this.canvas.height < h) {
      this.canvas.width = Math.max(this.canvas.width, w);
      this.canvas.height = Math.max(this.canvas.height, h);
    }
    ctx.clearRect(0, 0, w, h);
    ctx.font = fontCss(font, FONT_PX); // resizing the canvas resets the context state
    ctx.fillStyle = '#ffffff';
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    ctx.fillText(ch, BUF + L, BUF + A);
    const img = ctx.getImageData(0, 0, w, h).data;
    const n = w * h;
    const outer = new Float64Array(n), inner = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const a = img[i * 4 + 3] / 255;
      if (a >= 1) { outer[i] = 0; inner[i] = INF; } else if (a <= 0) { outer[i] = INF; inner[i] = 0; } else {
        // sub-pixel edge from the anti-aliased coverage
        const d = 0.5 - a;
        outer[i] = d > 0 ? d * d : 0;
        inner[i] = d < 0 ? d * d : 0;
      }
    }
    edt2d(outer, w, h);
    edt2d(inner, w, h);
    const data = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      const d = Math.sqrt(outer[i]) - Math.sqrt(inner[i]); // > 0 outside the glyph
      data[i] = Math.max(0, Math.min(255, Math.round(255 * (EDGE - d / RADIUS))));
    }
    return { x: -1, y: 0, w, h, qx0: -(BUF + L), qy0: -(D + BUF), data };
  }

  private px = 0;
  private py = 0;
  private rowH = 0;
  private data = new Uint8Array(0);
  height = 0;
  tex: THREE.DataTexture | null = null;

  /**
   * Shelf-pack the glyphs not packed yet into the one R8 texture. Packed glyphs never move: a later build (a
   * lazily loaded chunk's lettering) only appends, growing the texture height to the next power of two, so
   * every mesh built earlier keeps sampling the right cells (uv v is stored in V_UNITS rows, the shader rescales).
   */
  texture(): THREE.DataTexture {
    let fresh = false;
    for (const g of this.glyphs.values()) {
      if (!g || g.x >= 0) continue;
      if (this.px + g.w > ATLAS_W) { this.px = 0; this.py += this.rowH; this.rowH = 0; }
      g.x = this.px; g.y = this.py;
      this.px += g.w; this.rowH = Math.max(this.rowH, g.h);
      fresh = true;
    }
    const need = Math.max(64, THREE.MathUtils.ceilPowerOfTwo(Math.max(1, this.py + this.rowH)));
    if (!this.tex || need > this.height) {
      const data = new Uint8Array(ATLAS_W * need);
      data.set(this.data);
      this.data = data;
      this.height = need;
      this.tex?.dispose();
      const t = new THREE.DataTexture(data, ATLAS_W, need, THREE.RedFormat, THREE.UnsignedByteType);
      t.generateMipmaps = true;
      t.minFilter = THREE.LinearMipmapLinearFilter;
      t.magFilter = THREE.LinearFilter;
      t.anisotropy = 8;
      t.colorSpace = THREE.NoColorSpace;
      t.name = 'cm-ground-text-sdf';
      this.tex = t;
      fresh = true;
    }
    if (fresh) {
      for (const g of this.glyphs.values()) {
        if (!g) continue;
        for (let r = 0; r < g.h; r++) this.data.set(g.data.subarray(r * g.w, (r + 1) * g.w), (g.y + r) * ATLAS_W + g.x);
      }
      this.tex.needsUpdate = true;
    }
    return this.tex;
  }
}

/** the one glyph atlas (every buildGroundText call adds to it) */
let glyphAtlas: GlyphAtlas | null = null;
/** uv v unit (px): stored glyph v = rows / V_UNITS; uGlyphVScale = V_UNITS / atlas height */
const V_UNITS = 4096;
const vScale = { value: 1 };

// ------------------------------------------------------------------------------------------ material
const DIST_SCALE: Record<string, number> = { low: 0.7, medium: 0.85, high: 1, ultra: 1.4 };
const distScale = { value: DIST_SCALE.high };
const sdfUniform: { value: THREE.Texture | null } = { value: null };
let material: THREE.MeshStandardMaterial | null = null;

/** The one ground-text material (one program for every glyph of every cell). */
function groundTextMaterial(): THREE.MeshStandardMaterial {
  if (material) return material;
  const m = new THREE.MeshStandardMaterial({
    vertexColors: true, roughness: 0.82, metalness: 0,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4,
  });
  m.name = 'cm-ground-text';
  m.userData.uniforms = { uGroundTextDistScale: distScale, uGlyphSDF: sdfUniform, uGlyphVScale: vScale };
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
attribute vec2 glyphUv;
attribute vec3 glyphStyle;
varying vec2 vGlyphUv;
varying vec3 vGlyphStyle;
varying vec3 vGlyphW;`)
      .replace('#include <fog_vertex>', `#include <fog_vertex>
vGlyphUv = glyphUv;
vGlyphStyle = glyphStyle;
vGlyphW = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
uniform sampler2D uGlyphSDF;
uniform float uGlyphVScale;
uniform float uGroundTextDistScale;
varying vec2 vGlyphUv;
varying vec3 vGlyphStyle;
varying vec3 vGlyphW;`)
      .replace('#include <alphamap_fragment>', `#include <alphamap_fragment>
{
  // glyph coverage: the distance field thresholded at the edge (x = outline reach for the outline coat)
  float gsd = texture2D( uGlyphSDF, vec2( vGlyphUv.x, vGlyphUv.y * uGlyphVScale ) ).r;
  if ( gsd < ${EDGE.toFixed(3)} - vGlyphStyle.x ) discard;
  // worn paint: a fixed world-space fraction of 2 cm flecks is missing (y = opacity)
  if ( vGlyphStyle.y < 0.999 ) {
    vec2 gq = floor( vGlyphW.xz * 50.0 );
    float gn = fract( sin( dot( gq, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
    if ( gn > vGlyphStyle.y ) discard;
  }
  // dithered fade over the last 15 % of the glyph's draw distance (z, m at 'high')
  float gdMax = vGlyphStyle.z * uGroundTextDistScale;
  float gd = ( distance( vGlyphW, cameraPosition ) - 0.85 * gdMax ) / ( 0.15 * gdMax );
  float gdN = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
  if ( gd > gdN ) discard;
}`);
  };
  m.customProgramCacheKey = () => 'cmusim-ground-text';
  material = finalizeMaterial(m, 'ground');
  onQuality((q) => { distScale.value = DIST_SCALE[q] ?? DIST_SCALE.high; });
  return material;
}

// ------------------------------------------------------------------------------------------ geometry
/** lift of the outline coat and of the fill coat above the terrain (m); road paint sits at 0.025 */
const LIFT_OUTLINE = 0.03;
const LIFT_FILL = 0.035;
/** subdivide glyph quads about this often (m) so they follow the terrain */
const DRAPE_STEP = 0.75;
/** draw distance (m at 'high') of a glyph with cap height h (m) */
const glyphDist = (h: number) => THREE.MathUtils.clamp(70 + 85 * h, 60, 300);

class Batch {
  readonly pos: number[] = [];
  readonly nrm: number[] = [];
  readonly col: number[] = [];
  readonly uv: number[] = [];
  readonly style: number[] = [];
  readonly idx: number[] = [];
  maxDist = 0;
  get empty() { return this.idx.length === 0; }
  geometry(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nrm, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.setAttribute('glyphUv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('glyphStyle', new THREE.Float32BufferAttribute(this.style, 3));
    g.setIndex(this.idx);
    g.computeBoundingBox();
    g.computeBoundingSphere();
    return g;
  }
}

/** A 64 m cell's lettering, hidden beyond its farthest glyph's draw distance (bounds-based). */
class GroundTextCell extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  maxDist = 0;
  private readonly cam = new THREE.Vector3();
  override update(camera: THREE.Camera) {
    const lv = this.levels;
    if (lv.length < 2) return;
    camera.getWorldPosition(this.cam);
    const near = this.bounds.distanceToPoint(this.cam) < this.maxDist * distScale.value;
    lv[0].object.visible = near;
    lv[1].object.visible = !near;
    (this as unknown as { _currentLevel: number })._currentLevel = near ? 0 : 1;
  }
}

export interface GroundTextStats { items: number; glyphs: number; atlasGlyphs: number; atlasHeight: number; cells: number; ms: number }

interface PlacedGlyph {
  g: Glyph;
  /** quad corners in local metres: origin + ax * a + ay * b for a in [0, 1] across, b in [0, 1] up */
  o: [number, number]; ax: [number, number]; ay: [number, number];
  colour: THREE.Color; reach: number; opacity: number; dist: number; lift: number;
  hM: number; wM: number;
}

/**
 * Lay out every ground_text item into glyph quads (local metres), then build one merged mesh per 64 m cell.
 * Returns a frozen group named `name` (default 'ground-text': the landscape's, add it to the landscape group; its
 * stats are what groundTextInfo() reports; the race course's lettering is 'race-text').
 */
export function buildGroundText(items: GroundText[], ground: Ground, name = 'ground-text'): { group: THREE.Group; stats: GroundTextStats } {
  const t0 = performance.now();
  const group = new THREE.Group();
  group.name = name;
  const atlas = (glyphAtlas ??= new GlyphAtlas());
  const placed: PlacedGlyph[] = [];
  for (const it of items ?? []) {
    if (it.text.trim().startsWith('(')) continue; // an authoring note (wording not confirmed), not paint
    const font = FONTS[it.font] ? it.font : 'sans-bold';
    const lines = it.text.split('\n');
    const capPx = atlas.cap(font);
    const s = it.height / capPx; // m per px, vertical
    const em = FONT_PX;
    const tr = (it.tracking ?? 0) * em;
    const lay = lines.map((l) => {
      const a = atlas.advances(font, l);
      const n = [...l].length;
      return { chars: [...l], xs: a.xs.map((x, i) => x + i * tr), w: a.width + Math.max(0, n - 1) * tr };
    });
    const maxW = Math.max(1e-6, ...lay.map((l) => l.w));
    const sx = it.width ? it.width / (maxW * s) : 1; // horizontal stretch to the requested width
    const h = THREE.MathUtils.degToRad(it.heading);
    const R: [number, number] = [Math.cos(h), -Math.sin(h)]; // reading direction (heading + 90)
    const U: [number, number] = [Math.sin(h), Math.cos(h)]; // letter tops point along heading
    const pitch = (it.lineGap ?? 1.4) * it.height;
    const colour = new THREE.Color(it.colour ?? '#ffffff');
    const outline = it.outline ? new THREE.Color(it.outline) : null;
    const reach = outline ? Math.min((it.outlineWidth ?? 0.08 * it.height) / s / RADIUS, EDGE - 0.02) : 0;
    const opacity = it.opacity ?? 1;
    const dist = glyphDist(it.height);
    lay.forEach((l, k) => {
      const align = it.align ?? 'center';
      const x0 = align === 'left' ? -maxW / 2 : align === 'right' ? maxW / 2 - l.w : -l.w / 2;
      const capMid = ((lines.length - 1) / 2 - k) * pitch;
      const base = capMid - it.height / 2; // baseline (m, along U)
      l.chars.forEach((ch, i) => {
        const g = atlas.glyph(font, ch);
        if (!g) return;
        const px = (x0 + l.xs[i] + g.qx0) * s * sx; // quad left (m, along R)
        const py = base + g.qy0 * s; // quad bottom (m, along U)
        const wM = g.w * s * sx, hM = g.h * s;
        const o: [number, number] = [it.x + R[0] * px + U[0] * py, it.y + R[1] * px + U[1] * py];
        const ax: [number, number] = [R[0] * wM, R[1] * wM], ay: [number, number] = [U[0] * hM, U[1] * hM];
        if (outline) placed.push({ g, o, ax, ay, colour: outline, reach, opacity, dist, lift: LIFT_OUTLINE, hM, wM });
        placed.push({ g, o, ax, ay, colour, reach: 0, opacity, dist, lift: LIFT_FILL, hM, wM });
      });
    });
  }
  if (!placed.length) return { group, stats: { items: 0, glyphs: 0, atlasGlyphs: 0, atlasHeight: 0, cells: 0, ms: 0 } };

  const tex = atlas.texture();
  sdfUniform.value = tex;
  vScale.value = V_UNITS / atlas.height;
  const AW = ATLAS_W, AH = atlas.height;
  const batches = new Map<string, { i: number; j: number; b: Batch }>();
  const nrm = (x: number, y: number) => {
    const e = 0.5;
    const dx = (ground(x + e, y) - ground(x - e, y)) / (2 * e), dy = (ground(x, y + e) - ground(x, y - e)) / (2 * e);
    // three coords: X east, Y up, Z = -north
    const n = new THREE.Vector3(-dx, 1, dy);
    return n.normalize();
  };
  for (const p of placed) {
    const cx = p.o[0] + (p.ax[0] + p.ay[0]) / 2, cy = p.o[1] + (p.ax[1] + p.ay[1]) / 2;
    const [i, j] = tile(cx, cy);
    const key = `${i},${j}`;
    let B = batches.get(key);
    if (!B) batches.set(key, (B = { i, j, b: new Batch() }));
    const b = B.b;
    const ox = (i + 0.5) * TILE, oz = -(j + 0.5) * TILE; // cell-relative positions
    const nx = Math.max(1, Math.ceil(p.wM / DRAPE_STEP)), ny = Math.max(1, Math.ceil(p.hM / DRAPE_STEP));
    const base = b.pos.length / 3;
    const g = p.g;
    for (let v = 0; v <= ny; v++) {
      for (let u = 0; u <= nx; u++) {
        const a = u / nx, c = v / ny;
        const x = p.o[0] + p.ax[0] * a + p.ay[0] * c, y = p.o[1] + p.ax[1] * a + p.ay[1] * c;
        b.pos.push(x - ox, ground(x, y) + p.lift, -y - oz);
        const n = nrm(x, y);
        b.nrm.push(n.x, n.y, n.z);
        b.col.push(p.colour.r, p.colour.g, p.colour.b);
        // atlas rows run top-down: the quad's top (c = 1) is the cell's first row
        b.uv.push((g.x + a * g.w) / AW, (g.y + (1 - c) * g.h) / V_UNITS);
        b.style.push(p.reach, p.opacity, p.dist);
      }
    }
    for (let v = 0; v < ny; v++) {
      for (let u = 0; u < nx; u++) {
        const q = base + v * (nx + 1) + u;
        // corners CCW seen from above (reading direction x letter-up is right-handed in local x/y)
        b.idx.push(q, q + 1, q + nx + 2, q, q + nx + 2, q + nx + 1);
      }
    }
    b.maxDist = Math.max(b.maxDist, p.dist);
  }
  const mat = groundTextMaterial();
  for (const { i, j, b } of batches.values()) {
    if (b.empty) continue;
    const cell = new GroundTextCell();
    cell.name = `tile:${name}:${i},${j}`;
    cell.position.set((i + 0.5) * TILE, 0, -(j + 0.5) * TILE);
    const content = new THREE.Group();
    content.name = `${cell.name}:near`;
    const far = new THREE.Object3D();
    far.name = `${cell.name}:far`;
    const mesh = new THREE.Mesh(b.geometry(), mat);
    mesh.name = `${name}:${i},${j}`;
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.userData.collider = false;
    content.add(mesh);
    cell.maxDist = b.maxDist;
    cell.addLevel(content, 0);
    cell.addLevel(far, 1e9);
    for (const o of [cell, content, far, mesh]) { o.updateMatrix(); o.matrixAutoUpdate = false; }
    cell.updateMatrixWorld(true);
    cell.bounds.setFromObject(content);
    group.add(cell);
  }
  group.updateMatrix();
  group.matrixAutoUpdate = false;
  const ms = performance.now() - t0;
  try { performance.measure(`cm:${name}`, { start: t0, end: performance.now() }); } catch { /* old browsers */ }
  const stats: GroundTextStats = {
    items: items.length, glyphs: placed.length, atlasGlyphs: [...atlas.glyphs.values()].filter(Boolean).length,
    atlasHeight: AH, cells: group.children.length, ms: Math.round(ms),
  };
  group.userData.stats = stats;
  if (name === 'ground-text') lastStats = stats;
  return { group, stats };
}

let lastStats: GroundTextStats | null = null;
/** Diagnostics for probes: glyph counts, atlas size, build time. */
export function groundTextInfo() {
  return { ...(lastStats ?? {}), distScale: distScale.value };
}
