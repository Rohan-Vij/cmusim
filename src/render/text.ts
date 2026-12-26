import * as THREE from 'three';
import signData from '../../data/signs.json';
import type { LandObject, Landscape } from '../data';
import { onQuality, TILE, tile, type Ground } from '../landscape/util';
import { finalizeMaterial } from './materials';

/**
 * Sign text: real wording on signs, plaques, street-name blades and building lettering.
 *
 * One shared atlas (4096², R8, mipmapped) holds the shape of every distinct wording: how much of each texel its
 * letters (and frame) cover. The colours are the face's own, per vertex, and the shader puts them together, so faces in
 * other colours or sizes share a cell. The atlas has room for every sign (npm run check:signs) and never grows; new
 * cells go to the GPU a few per frame. Faces are quads in a single shared material (MeshStandardMaterial,
 * alpha-tested, finalized as 'emissive' so it takes the weather but no surface noise), so the whole
 * feature is one program, compiled with the landscape before the first frame.
 *
 *   landscape objects   buildSignText(): one merged mesh per 64 m cell and size class (C3) behind a
 *                       TileLOD, frozen (C5), no shadows. Faces come from the object's type (FACES below).
 *   hero SIGN_<n>       attachHeroSigns(): a hook on HeroManager adds one merged overlay per hero to its
 *                       LOD0 (it streams in and out with it) on the panels of SIGN_<n> nodes. Text comes
 *                       from the node's glTF extras {"text"} (userData.text), else data/signs.json.
 *                       Nodes that already are modelled letters (many triangles) get no overlay.
 *
 * Draw distance: every vertex carries its face's distance (m at `high`); the fragment shader dithers the
 * face out over the last 15 % (no popping, nothing drawn beyond it), and the cell LOD culls whole cells.
 * The per-preset scale is a uniform, so quality switches compile nothing (C1).
 *
 * Text markup: lines split on "\n"; a line starting with "^" is drawn at half size (street-sign
 * neighbourhood bands, "Carnegie Mellon University" over a building name). A face text starting with "("
 * is an authoring note and is not drawn.
 *
 * Fonts are the ground-text faces (groundText.ts fontCss: the sign faces plus roman, block, slab, athletic, ...).
 * Letter finishes are the same letters sampled a little to the side (no extra program): style.effect 'carved' (incised in stone: the
 * cut in a darker tone with a light lip along the lower edges, lit from above) or 'raised' (applied metal or
 * stone letters: a bevel highlight on top, a soft cast shadow below right). style.glow lights the face at night
 * (illuminated letters, light boxes): a per-vertex flag the one shader turns into emission scaled by the
 * atmosphere's night factor (uNight), so day and night share the program.
 */

// painted ground lettering (SDF glyph atlas) ships in this chunk too
export { buildGroundText, groundFontsReady, groundTextInfo } from './groundText';
import { fontCss, type GroundFont } from './groundText';

// ------------------------------------------------------------------------------------------ types
export type TextFont = GroundFont;
export interface TextStyle {
  font?: TextFont;
  /** letter colour */
  colour?: string;
  align?: 'left' | 'center' | 'right';
  /** cap on the letter (em) height of a full-size line, metres */
  size?: number;
  /** face fill, or 'none' for letters only (lettering on a wall) */
  background?: string;
  border?: string;
  /** letter finish: 'carved' (incised), 'raised' (applied letters casting a shadow); default flat paint / print */
  effect?: 'flat' | 'carved' | 'raised';
  /** extra letter spacing, em (widely spaced inscriptions) */
  tracking?: number;
  /** lit at night (illuminated letters, light boxes) */
  glow?: boolean;
}
/** A resolved face style: font, colours and alignment always set, finishes optional. */
export type FaceStyle = Required<Pick<TextStyle, 'font' | 'colour' | 'align' | 'background'>> & TextStyle;
/** A landscape object as build_landscape.py writes it, with the sign-text fields. */
export interface TextObject extends LandObject {
  text?: string | string[];
  textStyle?: TextStyle;
  textAuto?: boolean;
}
/** One rectangular face in object space: centre, outward normal (+/-X or +/-Z), size in metres. */
interface FaceDef {
  c: [number, number, number];
  n: 'x+' | 'x-' | 'z+' | 'z-';
  w: number;
  h: number;
  /** index into the object's text list (a string text is index 0) */
  t: number;
  /** split: 'head' = first line only, 'body' = the remaining lines */
  part?: 'head' | 'body';
  style?: TextStyle;
}
type SizeClass = 'small' | 'large';

// ------------------------------------------------------------------------------------------ tables
/** Draw distance (m) at `high`, per class; scaled per preset by DIST_SCALE. */
const CLASS_DIST: Record<SizeClass, number> = { small: 45, large: 140 };
const DIST_SCALE: Record<string, number> = { low: 0.7, medium: 0.85, high: 1, ultra: 1.4 };
/** faces whose letters are taller than this are 'large' (building lettering) */
const LARGE_LETTER = 0.25;

const PGH_BLUE = '#1f57a4';
/** Per-type defaults (object types drawn in src/landscape/objects.ts). */
const TYPE_STYLE: Record<string, TextStyle> = {
  street_sign: { font: 'sans', colour: '#ffffff', background: PGH_BLUE, border: '#ffffff', align: 'left' },
  traffic_signal: { font: 'sans', colour: '#ffffff', background: PGH_BLUE, border: '#ffffff', align: 'left' },
  stop_sign: { font: 'sans-bold', colour: '#ffffff', background: 'none', align: 'center' },
  sign: { font: 'sans-bold', colour: '#111111', background: '#f2f2f2', border: '#111111', align: 'center' },
  info_board: { font: 'sans', colour: '#1d1d1d', background: '#e8e4da', align: 'left' },
  bus_stop_pole: { font: 'sans-bold', colour: '#ffffff', background: '#1c4c8c', align: 'center' },
  kiosk: { font: 'sans-bold', colour: '#ffffff', background: 'none', align: 'center' },
  plaque: { font: 'serif', colour: '#e9d9a6', background: '#5a4126', border: '#b08d4f', align: 'center' },
  lettering: { font: 'sans', colour: '#f4f4f2', background: 'none', align: 'center' },
};

/**
 * Text faces per object type, in the object-local frame of objects.ts (origin at the ground, y up, the
 * readable front toward -Z). Kept next to the geometry they sit on: each face is 3-5 mm proud of it.
 */
const FACES: Record<string, (o: TextObject) => FaceDef[]> = {
  street_sign: () => [
    { c: [0, 3.1, -0.014], n: 'z-', w: 0.9, h: 0.18, t: 0 },
    { c: [0, 3.1, 0.014], n: 'z+', w: 0.9, h: 0.18, t: 0 },
    { c: [0.014, 3.32, 0], n: 'x+', w: 0.9, h: 0.18, t: 1 },
    { c: [-0.014, 3.32, 0], n: 'x-', w: 0.9, h: 0.18, t: 1 },
  ],
  stop_sign: () => [{ c: [0, 2.1, -0.064], n: 'z-', w: 0.56, h: 0.3, t: 0 }],
  // the street-name blade on the mast arm (both sides): it names the street the arm runs along
  traffic_signal: (o) => {
    if (o.blade === false) return [];
    const z = -(o.length ?? 7) * 0.25;
    return [
      { c: [0.134, 6.15, z], n: 'x+', w: 1.4, h: 0.25, t: 0 },
      { c: [0.106, 6.15, z], n: 'x-', w: 1.4, h: 0.25, t: 0 },
    ];
  },
  sign: () => [{ c: [0, 1.9, -0.079], n: 'z-', w: 0.9, h: 0.6, t: 0 }],
  info_board: () => [
    { c: [0, 2.06, -0.044], n: 'z-', w: 1.2, h: 0.2, t: 0, part: 'head', style: { colour: '#ffffff', background: 'none', align: 'center', font: 'sans-bold' } },
    { c: [0, 1.45, -0.034], n: 'z-', w: 1.16, h: 0.96, t: 0, part: 'body' },
  ],
  bus_stop_pole: () => [
    { c: [0, 2.6, -0.064], n: 'z-', w: 0.45, h: 0.6, t: 0 },
    { c: [0, 2.6, -0.036], n: 'z+', w: 0.45, h: 0.6, t: 0 },
  ],
  kiosk: (o) => {
    const [w, d, h] = o.size ?? [3, 2.2, 2.6];
    return [{ c: [0, h, -(d + 0.6) / 2 - 0.004], n: 'z-', w: w + 0.5, h: 0.14, t: 0 }];
  },
  plaque: (o) => o.height != null
    ? [{ c: [0, o.height, -0.012], n: 'z-', w: 0.6, h: 0.45, t: 0 }]
    : [{ c: [0, 0.78, -0.172], n: 'z-', w: 0.42, h: 0.3, t: 0 }],
  lettering: (o) => {
    const [w, , h] = o.size ?? [4, 0, 0.6];
    return [{ c: [0, o.height ?? 3, 0], n: 'z-', w: w || 4, h: h || 0.6, t: 0 }];
  },
};
export const TEXT_TYPES = Object.keys(FACES);

/**
 * data/signs.json: hero sign wording keyed by hero slug and SIGN_<n> name, used when the glb has no extras, or
 * always when `override` is set (a wording correction without a re-export). `up` (compass degrees the tops of
 * the letters point) lets a flat-lying panel, such as a ground plaque, carry text. `face` (compass degrees) picks
 * the side of a panel closed on both sides when "away from the building centre" is wrong (a stadium's press box
 * band and scoreboard face the field, which is the hero's centre).
 */
interface HeroSignEntry { text: string; style?: TextStyle; overlay?: boolean; override?: boolean; up?: number; face?: number }
const HERO_SIGNS = (signData as unknown as { heroes?: Record<string, Record<string, HeroSignEntry>> }).heroes ?? {};
const HERO_DEFAULT: TextStyle = { font: 'sans', colour: '#f2f2f2', background: 'none', align: 'center' };

// ------------------------------------------------------------------------------------------ atlas
/** atlas width and height (px); v runs down */
const ATLAS = 4096;
/** new cells sent to the GPU per text draw call at most (all of them at the first one) */
const UPLOADS = 4;
const GUTTER = 6;
/** widest cell (px) */
const MAX_CELL_W = 2036;
/** target pixel height of a full-size line (em) in the atlas */
const LINE_PX = 56;
/** ... for letters of 0.4 m em and more */
const LINE_PX_FAR = 36;
/** tallest cell (px): a face with much more background than text gets fewer pixels per letter, not more atlas */
const MAX_CELL_H = 160;
/** room around the letters of a cropped cell (em): the finishes reach 0.06 */
const INK_MARGIN = 0.1;

type UV = [u0: number, v0: number, u1: number, v1: number];
/** An atlas cell: its uv box (v0 below v1), the letter size (m), and the part of the face it covers (face-normalized, y up). */
interface Rect {
  u0: number; v0: number; u1: number; v1: number; letter: number; fx0: number; fx1: number; fy0: number; fy1: number;
  /** offset of the letter finish (uv) */
  d: number;
  /** the cell covers only the text block of a filled face: the whole face is drawn in its plain colour first, or as `frame` */
  plain?: boolean;
  frame?: UV;
}

class TextAtlas {
  /** one cell at a time is drawn here and read back (a CPU canvas: nothing waits for the GPU) */
  private readonly ctx: CanvasRenderingContext2D;
  readonly texture: THREE.DataTexture;
  /** skyline packing: the top edge of the used area as runs of [x, y, width], left to right */
  private readonly sky: [number, number, number][] = [[0, 0, ATLAS]];
  private readonly rects = new Map<string, Rect | null>();
  /** drawn cells by what they show (wording, font, shape in em): faces of other sizes and colours share them; `px`: letter em (px) */
  private readonly shared = new Map<string, { x: number; y: number; w: number; h: number; px: number }>();
  faces = 0;
  /** cells the GPU doesn't have yet */
  private readonly pending: { x: number; y: number; w: number; h: number; data: Uint8Array }[] = [];
  private live = false;
  /** cell sizes, largest first in signTextInfo() (diagnostics) */
  readonly cells: { text: string; w: number; h: number }[] = [];
  usedRows = 0;

  constructor() {
    const c = document.createElement('canvas');
    c.width = MAX_CELL_W + 2 * GUTTER;
    c.height = MAX_CELL_H + 2 * GUTTER;
    this.ctx = c.getContext('2d', { willReadFrequently: true })!;
    const t = new THREE.DataTexture(null, ATLAS, ATLAS, THREE.RedFormat);
    t.source.dataReady = false; // allocated (zeroed) without an upload; upload() fills it
    t.unpackAlignment = 1;
    t.anisotropy = 8;
    t.generateMipmaps = true;
    t.magFilter = THREE.LinearFilter;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.name = 'cm-sign-text';
    t.needsUpdate = true;
    this.texture = t;
  }

  /** Rasterize one face (deduplicated by content); null when the text is empty or the atlas is full. */
  face(lines: string[], w: number, h: number, st: FaceStyle): Rect | null {
    const key = JSON.stringify([lines, w.toFixed(3), h.toFixed(3), st]);
    if (this.rects.has(key)) return this.rects.get(key)!;
    const r = this.draw(lines, w, h, st);
    this.rects.set(key, r);
    if (r) this.faces++;
    return r;
  }

  /** Before a text mesh draws: send the cells drawn since the last frame (a few per frame), one mip update for all of them. */
  upload(renderer: THREE.WebGLRenderer) {
    if (!this.pending.length) return;
    const t = this.texture, cells = this.pending.splice(0, this.live ? UPLOADS : Infinity), at = new THREE.Vector2();
    cells.forEach(({ x, y, w, h, data }, i) => {
      t.mipmapsAutoUpdate = i === cells.length - 1;
      renderer.copyTextureToTexture(new THREE.DataTexture(data, w, h, THREE.RedFormat), t, null, at.set(x, y));
    });
    t.mipmapsAutoUpdate = true;
    this.live = true;
  }

  /** Top-left pixel of a free pw × ph cell (plus gutters), or null when the atlas is full (bottom-left skyline). */
  private alloc(pw: number, ph: number): [number, number] | null {
    const W = pw + 2 * GUTTER, H = ph + 2 * GUTTER, sky = this.sky;
    let bi = -1, bx = 0, by = Infinity;
    for (let i = 0; i < sky.length; i++) {
      const x = sky[i][0];
      if (x + W > ATLAS) break;
      // the cell rests on the highest run it spans
      let y = 0;
      for (let j = i, left = W; left > 0 && j < sky.length; j++) { y = Math.max(y, sky[j][1]); left -= sky[j][2]; }
      if (y + H <= ATLAS && y < by) { by = y; bx = x; bi = i; }
    }
    if (bi < 0) return null;
    // replace the runs under [bx, bx + W) with one run at by + H
    const end = bx + W, out: [number, number, number][] = [];
    for (const [x, y, w] of sky) {
      const x1 = x + w;
      if (x1 <= bx || x >= end) { out.push([x, y, w]); continue; }
      if (x < bx) out.push([x, y, bx - x]);
      if (x1 > end) out.push([end, y, x1 - end]);
    }
    out.push([bx, by + H, W]);
    out.sort((p, q) => p[0] - q[0]);
    // merge neighbouring runs at the same height
    sky.length = 0;
    for (const r of out) {
      const last = sky[sky.length - 1];
      if (last && last[1] === r[1] && last[0] + last[2] === r[0]) last[2] += r[2]; else sky.push(r);
    }
    this.usedRows = Math.max(this.usedRows, by + H);
    return [bx + GUTTER, by + GUTTER];
  }

  /**
   * The cell for `key` with at least `px` pixels per em: an earlier one, or a new pw × ph one that `paint` covers (white on
   * nothing, clipped to the cell; x and y are its corner on the canvas). Null when the atlas is full.
   */
  private cell(key: string, px: number, pw: number, ph: number, text: string, paint: (ctx: CanvasRenderingContext2D, x: number, y: number) => void) {
    const same = this.shared.get(key);
    if (same && same.px >= px * 0.97) return same;
    const at = this.alloc(pw, ph);
    if (!at) {
      console.warn(`sign-text: atlas full, "${text}" not drawn`);
      return null;
    }
    const ctx = this.ctx, W = pw + 2 * GUTTER, H = ph + 2 * GUTTER;
    ctx.save();
    ctx.clearRect(0, 0, W, H);
    ctx.beginPath();
    ctx.rect(GUTTER, GUTTER, pw, ph);
    ctx.clip();
    ctx.fillStyle = ctx.strokeStyle = '#ffffff';
    paint(ctx, GUTTER, GUTTER);
    ctx.restore();
    const rgba = ctx.getImageData(0, 0, W, H).data, data = new Uint8Array(W * H);
    for (let i = 0; i < data.length; i++) data[i] = rgba[i * 4 + 3];
    this.pending.push({ x: at[0] - GUTTER, y: at[1] - GUTTER, w: W, h: H, data });
    this.cells.push({ text: text.slice(0, 40), w: pw, h: ph });
    const c = { x: at[0], y: at[1], w: pw, h: ph, px };
    this.shared.set(key, c);
    return c;
  }

  private font(f: TextFont, px: number) { return fontCss(f ?? 'sans', Math.max(1, Math.round(px))); }

  private draw(rawLines: string[], w: number, h: number, st: FaceStyle): Rect | null {
    const lines = rawLines.map((l) => (l.startsWith('^^') ? { s: l.slice(2), k: 0.45 } : l.startsWith('^') ? { s: l.slice(1), k: 0.65 } : { s: l, k: 1 })).filter((l) => l.s.trim());
    if (!lines.length) return null;
    const ctx = this.ctx;
    // layout in metres: em size e for full lines (k = 1); line pitch 1.2 em
    const pad = Math.min(w, h) * (st.background === 'none' ? 0.02 : 0.1);
    const aw = w - 2 * pad, ah = h - 2 * pad;
    ctx.font = this.font(st.font, 100);
    const tr = st.tracking ?? 0;
    spacing(ctx, tr * 100);
    let wPerEm = 0, hEm = 0;
    /** top and bottom of the letters themselves (em from the top of the text block) */
    let ink0 = Infinity, ink1 = -Infinity;
    for (const l of lines) {
      const t = ctx.measureText(l.s), base = hEm + 0.86 * l.k; // (the baseline drawn below)
      // canvas letter spacing also follows the last letter: take it off again
      wPerEm = Math.max(wPerEm, ((t.width - tr * 100) / 100) * l.k);
      ink0 = Math.min(ink0, base - (t.actualBoundingBoxAscent / 100) * l.k);
      ink1 = Math.max(ink1, base + (t.actualBoundingBoxDescent / 100) * l.k);
      hEm += 1.2 * l.k;
    }
    hEm -= 0.2 * lines[lines.length - 1].k; // no leading under the last line
    let em = Math.min(aw / Math.max(wPerEm, 1e-3), ah / hEm);
    if (st.size) em = Math.min(em, st.size);
    if (!(em > 0.005)) return null;
    // the rasterized region (face metres from the top left): the whole face, or with letters only just the
    // text block and a margin for descenders and finishes, so lettering on a big wall panel costs no atlas
    let rx = 0, ry = 0, rw = w, rh = h;
    // a filled face whose plain part dominates is drawn as a swatch quad under a cropped text cell (not when it
    // has a drawn frame)
    const framed = st.background !== 'none' && !!st.border && st.effect !== 'carved' && st.effect !== 'raised';
    // (nor when the frame has the letters' colour: then one cell covers both)
    const blockArea = (wPerEm * em + em * 0.28) * (hEm * em + em * 0.28);
    const ownFrame = framed && st.border!.toLowerCase() !== st.colour.toLowerCase();
    const plain = st.background !== 'none' && !framed && w * h > 2 * blockArea;
    // pixels per metre: LINE_PX per em, bounded by the atlas (and by the cell height, for the block with its leading)
    // big letters (building names, read from metres away) get fewer pixels per em than plaques read up close
    const cropped = st.background === 'none' || plain || ownFrame;
    const linePx = LINE_PX - (LINE_PX - LINE_PX_FAR) * Math.min(1, Math.max(0, (em - 0.12) / 0.28));
    let ppm = Math.min(linePx / em, 900);
    const facePpm = Math.min(ppm, MAX_CELL_W / w, MAX_CELL_H / h);
    /** a frame's line width and its distance from the edge, for a w × h px cell */
    const line = (cw: number, ch: number) => Math.max(1.5, Math.min(cw, ch) * 0.045);
    if (cropped) {
      const m = em * 0.14;
      rw = Math.min(w, wPerEm * em + 2 * m);
      rh = Math.min(h, hEm * em + 2 * m);
      rx = st.align === 'left' ? pad - m : st.align === 'right' ? w - pad + m - rw : (w - rw) / 2;
      rx = Math.min(Math.max(rx, 0), w - rw);
      ppm = Math.min(ppm, MAX_CELL_H / rh);
      // the cell holds the letters and INK_MARGIN for their finish, not the empty leading above and below them
      const top = (h - hEm * em) / 2, y0 = Math.max(0, top + (ink0 - INK_MARGIN) * em), y1 = Math.min(h, top + (ink1 + INK_MARGIN) * em);
      if (y1 > y0) { ry = y0; rh = y1 - y0; }
      if (ownFrame) { // stay inside the frame
        ppm = Math.min(ppm, facePpm);
        const inset = (line(w * facePpm, h * facePpm) * 1.7 + 1) / facePpm;
        const x0 = Math.max(rx, inset), x1 = Math.min(rx + rw, w - inset), t0 = Math.max(ry, inset), t1 = Math.min(ry + rh, h - inset);
        rx = x0; rw = x1 - x0; ry = t0; rh = t1 - t0;
      }
    }
    ppm = Math.min(ppm, MAX_CELL_W / rw, MAX_CELL_H / rh);
    const pw = Math.ceil(rw * ppm), ph = Math.ceil(rh * ppm);
    const emPx = em * ppm, text = rawLines.join(' / '), q = (v: number) => Math.round((v / em) * 100);
    // the wording in its font at the same proportions: one cell, whatever the size and the colours
    const key = JSON.stringify([rawLines, st.font, tr, st.align, framed && !ownFrame, q(rw), q(rh), q(rx + rw / 2 - w / 2), q(ry + rh / 2 - h / 2)]);
    const c = this.cell(key, emPx, pw, ph, text, (ctx, x0, y0) => {
      if (framed && !ownFrame) {
        const bw = line(pw, ph);
        ctx.lineWidth = bw;
        ctx.strokeRect(x0 + bw * 1.2, y0 + bw * 1.2, pw - bw * 2.4, ph - bw * 2.4);
      }
      ctx.textBaseline = 'alphabetic';
      // face origin in canvas pixels (the face may extend beyond the cell)
      const fx = x0 - rx * ppm, fw = w * ppm;
      let yy = y0 - ry * ppm + (h * ppm - hEm * emPx) / 2;
      const padPx = pad * ppm + (st.border && st.background !== 'none' ? Math.min(w, h) * ppm * 0.05 : 0);
      for (const l of lines) {
        const fpx = emPx * l.k;
        ctx.font = this.font(st.font, fpx);
        spacing(ctx, tr * fpx);
        ctx.textAlign = st.align === 'left' ? 'left' : st.align === 'right' ? 'right' : 'center';
        // (the trailing letter space shifts centred and right-aligned lines: put it back)
        const tx = st.align === 'left' ? fx + padPx : st.align === 'right' ? fx + fw - padPx + tr * fpx : fx + fw / 2 + (tr * fpx) / 2;
        // baseline: cap height ≈ 0.72 em, centred in the 1.0 em band
        ctx.fillText(l.s, tx, yy + fpx * 0.86);
        yy += fpx * 1.2;
      }
    });
    if (!c) return null;
    let frame: UV | undefined;
    if (ownFrame) {
      const fw = Math.ceil(w * facePpm), fh = Math.ceil(h * facePpm);
      const f = this.cell(`frame ${Math.round((w / h) * 100)}`, fh, fw, fh, `frame of ${text}`, (ctx, x0, y0) => {
        const bw = line(fw, fh);
        ctx.lineWidth = bw;
        ctx.strokeRect(x0 + bw * 1.2, y0 + bw * 1.2, fw - bw * 2.4, fh - bw * 2.4);
      });
      if (f) frame = box(f);
    }
    const [u0, v0, u1, v1] = box(c);
    return {
      u0, v0, u1, v1, letter: em, fx0: rx / w, fx1: (rx + rw) / w, fy0: 1 - (ry + rh) / h, fy1: 1 - ry / h,
      d: Math.max(1, c.px * 0.04) / ATLAS, // finish offset: ~4 % of the letter size
      ...(frame ? { frame } : plain || ownFrame ? { plain: true } : {}),
    };
  }
}

const box = (c: { x: number; y: number; w: number; h: number }): UV => [c.x / ATLAS, (c.y + c.h) / ATLAS, (c.x + c.w) / ATLAS, c.y / ATLAS];

/** Canvas letter spacing in px (where the browser supports it). */
function spacing(ctx: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D, px: number) {
  const c = ctx as unknown as { letterSpacing?: string };
  if ('letterSpacing' in c) c.letterSpacing = `${px}px`;
}

/** #rrggbb mixed toward white by k (0..1) */
function tint(hex: string, k: number): string {
  return `#${new THREE.Color(hex).lerp(new THREE.Color(1, 1, 1), k).getHexString()}`;
}

/** sRGB bytes of a CSS colour */
function rgb(css: string): [number, number, number] {
  const n = new THREE.Color(css).getHex();
  return [n >> 16, (n >> 8) & 255, n & 255];
}

let atlas: TextAtlas | null = null;
let material: THREE.MeshStandardMaterial | null = null;
const distScale = { value: DIST_SCALE.high };

/** The shared atlas (created on first use). */
export function textAtlas(): TextAtlas {
  return (atlas ??= new TextAtlas());
}

/** The one sign-text material (shared by landscape cells and hero overlays: one program). */
export function textMaterial(): THREE.MeshStandardMaterial {
  if (material) return material;
  const m = new THREE.MeshStandardMaterial({
    map: textAtlas().texture, alphaTest: 0.5, roughness: 0.62, metalness: 0,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4,
  });
  m.name = 'cm-sign-text';
  m.userData.uniforms = { uTextDistScale: distScale };
  m.onBeforeRender = (r) => textAtlas().upload(r); // (the material's hook: one on a mesh would keep it out of the draw batches)
  m.onBeforeCompile = (s) => {
    const vary = 'varying vec4 vTextFg;\nvarying vec4 vTextBg;\nvarying vec4 vTextFin;\nvarying vec3 vTextMeta;\nvarying vec3 vTextW;';
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nattribute vec4 textFg;\nattribute vec4 textBg;\nattribute vec4 textFin;\nattribute vec3 textMeta;\n${vary}`)
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvTextFg = textFg;\nvTextBg = textBg;\nvTextFin = textFin;\nvTextMeta = textMeta;\nvTextW = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uTextDistScale;\n${vary}`)
      // the face put together from the letters' coverage, in sRGB as a canvas would: ground, finish, letters.
      // textMeta: draw distance, finish offset (uv), 1 = raised letters
      .replace('#include <map_fragment>', `{
  float d = vTextMeta.y, raised = vTextMeta.z;
  // carved: the lower walls of the cut catch the light (a lip under each stroke). raised: a soft shadow below right ...
  float fin = texture2D( map, vMapUv - vec2( raised, 1.0 + 0.5 * raised ) * d ).r * vTextFin.a;
  // ... and a bevel highlight along the tops
  float hi = texture2D( map, vMapUv + vec2( 0.0, 0.6 * d ) ).r * raised;
  float ink = texture2D( map, vMapUv ).r;
  vec4 c = vec4( vTextBg.rgb, 1.0 ) * vTextBg.a;
  c = mix( c, vec4( vTextFin.rgb, 1.0 ), fin );
  c = mix( c, vec4( sRGBTransferOETF( vec4( mix( sRGBTransferEOTF( vec4( vTextFg.rgb, 1.0 ) ).rgb, vec3( 1.0 ), 0.35 ), 1.0 ) ).rgb, 1.0 ), hi );
  c = mix( c, vec4( vTextFg.rgb, 1.0 ), ink );
  diffuseColor *= vec4( sRGBTransferEOTF( vec4( c.rgb / max( c.a, 1e-3 ), 1.0 ) ).rgb, c.a );
}`)
      // illuminated letters / light boxes: the face colour as emission, fading in with the night (uNight)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * ( vTextFg.a * 1.6 * smoothstep( 0.05, 0.5, uNight ) );')
      .replace('#include <alphamap_fragment>', `#include <alphamap_fragment>
{
  // dithered fade over the last 15 % of the face's draw distance (alpha-tested: no sorting, no blending)
  float tdMax = vTextMeta.x * uTextDistScale;
  float td = ( distance( vTextW, cameraPosition ) - 0.85 * tdMax ) / ( 0.15 * tdMax );
  float tdN = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
  if ( td > tdN ) discard;
}`);
  };
  material = finalizeMaterial(m, 'emissive');
  onQuality((q) => { distScale.value = DIST_SCALE[q] ?? DIST_SCALE.high; });
  return material;
}

// ------------------------------------------------------------------------------------------ geometry
/** Quads accumulated in some frame; `geometry()` makes one indexed BufferGeometry. */
class QuadBatch {
  readonly pos: number[] = [];
  readonly nrm: number[] = [];
  readonly uv: number[] = [];
  readonly meta: number[] = [];
  readonly fg: number[] = [];
  readonly bg: number[] = [];
  readonly fin: number[] = [];
  readonly idx: number[] = [];
  maxDist = 0;
  /** centre c, unit right r, unit up u, normal n (all in the batch frame), size w × h */
  quad(c: THREE.Vector3, r: THREE.Vector3, u: THREE.Vector3, n: THREE.Vector3, w: number, h: number, rect: Rect, dist: number, st: FaceStyle) {
    const fg = rgb(st.colour), ground = st.background === 'none' ? null : rgb(st.background), glow = st.glow ? 255 : 0, none = [0, 0, 0, 0];
    const bg = ground ? [...ground, 255] : none, whole: UV = [-0.5, -0.5, 0.5, 0.5];
    if (ground && (rect.plain || rect.frame)) {
      // the whole face in its plain colour (or with its frame), the text cell 2 mm in front of it
      this.corners(c, r, u, n, w, h, whole, rect.frame ?? [0, 0, 0, 0], [dist, 0, 0], [...(rect.frame ? rgb(st.border!) : ground), glow], bg, none);
      c = c.clone().addScaledVector(n, 0.002);
    }
    const raised = st.effect === 'raised', finish = raised || st.effect === 'carved';
    // carved: a light lip; raised: a shadow
    const fin = !finish ? none : st.border ? [...rgb(st.border), 255] : raised ? [0, 0, 0, 140] : [...rgb(tint(st.colour, 0.55)), 255];
    // the cell covers part of the face (letters-only faces are cropped to their text)
    this.corners(c, r, u, n, w, h, [rect.fx0 - 0.5, rect.fy0 - 0.5, rect.fx1 - 0.5, rect.fy1 - 0.5], [rect.u0, rect.v0, rect.u1, rect.v1],
      [dist, finish ? rect.d : 0, raised ? 1 : 0], [...fg, glow], bg, fin);
  }
  /** one quad over the part `at` of the face (left, bottom, right, top), with the uv box `uv` */
  private corners(c: THREE.Vector3, r: THREE.Vector3, u: THREE.Vector3, n: THREE.Vector3, w: number, h: number, at: UV, uv: UV, meta: number[], fg: number[], bg: number[], fin: number[]) {
    const base = this.pos.length / 3;
    for (const [i, j] of [[0, 1], [2, 1], [2, 3], [0, 3]]) {
      const a = at[i] * w, b = at[j] * h;
      this.pos.push(c.x + r.x * a + u.x * b, c.y + r.y * a + u.y * b, c.z + r.z * a + u.z * b);
      this.nrm.push(n.x, n.y, n.z);
      this.uv.push(uv[i], uv[j]);
      this.meta.push(...meta);
      this.fg.push(...fg);
      this.bg.push(...bg);
      this.fin.push(...fin);
    }
    this.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
    this.maxDist = Math.max(this.maxDist, meta[0]);
  }
  get empty() { return this.idx.length === 0; }
  geometry(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nrm, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('textMeta', new THREE.Float32BufferAttribute(this.meta, 3));
    g.setAttribute('textFg', new THREE.Uint8BufferAttribute(this.fg, 4, true));
    g.setAttribute('textBg', new THREE.Uint8BufferAttribute(this.bg, 4, true));
    g.setAttribute('textFin', new THREE.Uint8BufferAttribute(this.fin, 4, true));
    g.setIndex(this.idx);
    g.computeBoundingBox();
    g.computeBoundingSphere();
    return g;
  }
}

function textMesh(g: THREE.BufferGeometry, name: string): THREE.Mesh {
  const m = new THREE.Mesh(g, textMaterial());
  m.name = name;
  m.castShadow = false;
  m.receiveShadow = true;
  m.userData.collider = false;
  m.userData.signText = true;
  m.updateMatrix();
  m.matrixAutoUpdate = false;
  return m;
}

function resolveStyle(type: string, own?: TextStyle, face?: TextStyle) {
  const s = { ...TYPE_STYLE.sign, ...(TYPE_STYLE[type] ?? {}), ...(face ?? {}), ...(own ?? {}) };
  // a face style that sets 'none' (info board header) keeps it, whatever the object says
  if (face?.background) s.background = face.background;
  if (face?.colour && type === 'info_board') s.colour = face.colour;
  return s as FaceStyle;
}

function faceLines(text: string | string[] | undefined, f: FaceDef): string[] | null {
  if (text == null) return null;
  const s = Array.isArray(text) ? text[f.t] : f.t === 0 ? text : undefined;
  if (s == null || s.trim().startsWith('(')) return null;
  const lines = s.split('\n');
  if (f.part === 'head') return lines.slice(0, 1);
  if (f.part === 'body') return lines.length > 1 ? lines.slice(1) : null;
  return lines;
}

const NORMALS: Record<FaceDef['n'], [number, number, number]> = { 'x+': [1, 0, 0], 'x-': [-1, 0, 0], 'z+': [0, 0, 1], 'z-': [0, 0, -1] };
const _q = new THREE.Quaternion(), _c = new THREE.Vector3(), _r = new THREE.Vector3(), _u = new THREE.Vector3(), _n = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);

// ------------------------------------------------------------------------------------------ landscape
/** A 64 m cell's text, hidden beyond its farthest face's draw distance (bounds-based, like TileLOD). */
class TextCell extends THREE.LOD {
  readonly bounds = new THREE.Box3();
  maxDist = 0;
  private readonly cam = new THREE.Vector3();
  override update(camera: THREE.Camera) {
    const lv = this.levels;
    if (lv.length < 2) return;
    this.cam.setFromMatrixPosition(camera.matrixWorld);
    const near = this.bounds.distanceToPoint(this.cam) < this.maxDist * distScale.value;
    lv[0].object.visible = near;
    lv[1].object.visible = !near;
    (this as unknown as { _currentLevel: number })._currentLevel = near ? 0 : 1;
  }
}

export interface SignTextStats { faces: number; atlasFaces: number; cells: number; meshes: number; atlasRows: number }

/**
 * Text for every landscape object that has some (build_landscape.py `text`), batched per 64 m cell and
 * size class. Returns a frozen group named 'sign-text' (add it to the landscape group).
 */
export function buildSignText(land: Pick<Landscape, 'objects'>, ground: Ground): { group: THREE.Group; stats: SignTextStats } {
  const t0 = performance.now();
  const group = new THREE.Group();
  group.name = 'sign-text';
  const batches = new Map<string, { i: number; j: number; small: QuadBatch; large: QuadBatch }>();
  const A = textAtlas();
  let faces = 0;
  for (const o of land.objects as TextObject[]) {
    const def = FACES[o.type];
    const text = o.text ?? (o.type === 'stop_sign' ? 'STOP' : undefined);
    if (!def || text == null) continue;
    const [i, j] = tile(o.x, o.y);
    const key = `${i},${j}`;
    let B = batches.get(key);
    if (!B) batches.set(key, (B = { i, j, small: new QuadBatch(), large: new QuadBatch() }));
    // object frame -> world: rotate by -heading about Y, then translate to the ground point (objects.ts)
    _q.setFromAxisAngle(UP, THREE.MathUtils.degToRad(-o.heading));
    const gx = o.x, gy = ground(o.x, o.y), gz = -o.y;
    for (const f of def(o)) {
      const lines = faceLines(text, f);
      if (!lines) continue;
      const st = resolveStyle(o.type, o.textStyle, f.style);
      const rect = A.face(lines, f.w, f.h, st);
      if (!rect) continue;
      _n.set(...NORMALS[f.n]).applyQuaternion(_q);
      _u.copy(UP);
      _r.crossVectors(_u, _n).normalize(); // right = up × normal (text reads left to right facing the viewer)
      _c.set(...f.c).applyQuaternion(_q);
      _c.x += gx; _c.y += gy; _c.z += gz;
      const large = rect.letter >= LARGE_LETTER;
      // cell-relative positions (the cell LOD sits at the cell centre)
      _c.x -= (i + 0.5) * TILE; _c.z += (j + 0.5) * TILE;
      (large ? B.large : B.small).quad(_c, _r, _u, _n, f.w, f.h, rect, CLASS_DIST[large ? 'large' : 'small'], st);
      faces++;
    }
  }
  let meshes = 0;
  for (const B of batches.values()) {
    const cell = new TextCell();
    cell.name = `tile:sign-text:${B.i},${B.j}`;
    cell.position.set((B.i + 0.5) * TILE, 0, -(B.j + 0.5) * TILE);
    const content = new THREE.Group();
    content.name = `${cell.name}:near`;
    const far = new THREE.Object3D();
    far.name = `${cell.name}:far`;
    for (const [cls, b] of [['small', B.small], ['large', B.large]] as const) {
      if (b.empty) continue;
      const m = textMesh(b.geometry(), `sign-text:${cls}:${B.i},${B.j}`);
      content.add(m);
      cell.maxDist = Math.max(cell.maxDist, b.maxDist);
      meshes++;
    }
    if (!content.children.length) continue;
    cell.addLevel(content, 0);
    cell.addLevel(far, 1e9);
    for (const o of [cell, content, far]) { o.updateMatrix(); o.matrixAutoUpdate = false; }
    cell.updateMatrixWorld(true);
    cell.bounds.setFromObject(content);
    group.add(cell);
  }
  group.updateMatrix();
  group.matrixAutoUpdate = false;
  try { performance.measure('cm:sign-text', { start: t0, end: performance.now() }); } catch { /* old browsers */ }
  const stats = { faces, atlasFaces: A.faces, cells: group.children.length, meshes, atlasRows: A.usedRows };
  group.userData.stats = stats;
  return { group, stats };
}

// ------------------------------------------------------------------------------------------ heroes
/** Hero SIGN_<n> nodes that are already modelled letters keep their own look (no overlay). */
const MAX_PANEL_TRIS = 48;

interface HeroManagerLike { addMeshHook(root: THREE.Object3D, hook: (mesh: THREE.Mesh) => void): boolean }

/** Text of a hero sign: glTF extras (userData.text, also on an ancestor node) or data/signs.json. */
function heroSignText(mesh: THREE.Mesh, slug: string | null): HeroSignEntry | null {
  const fb = slug ? HERO_SIGNS[slug]?.[mesh.name] : undefined;
  if (fb?.override) return fb;
  for (let o: THREE.Object3D | null = mesh; o; o = o.parent) {
    if (typeof o.userData?.text === 'string') {
      return { text: o.userData.text, style: fb?.style, overlay: fb?.overlay, up: fb?.up, face: fb?.face };
    }
    if (/^lod0:/.test(o.name)) break;
  }
  return fb ?? null;
}

interface Panel { c: THREE.Vector3; r: THREE.Vector3; u: THREE.Vector3; n: THREE.Vector3; w: number; h: number }

/**
 * The front faces of a sign node's panels, in the mesh's parent frame (hero-local). A node can hold
 * several disconnected panels (the packer joins identical plates), so triangles are split into connected
 * parts first. Per part: the largest flat face; when the panel is closed on both sides, the side that
 * points out of the building (away from `centre`).
 */
function panelFaces(mesh: THREE.Mesh, centre: THREE.Vector3, flatUp?: number, faceHeading?: number): Panel[] {
  const g = mesh.geometry, p = g.getAttribute('position');
  const idx = g.index;
  const tris = (idx ? idx.count : p.count) / 3;
  if (tris > MAX_PANEL_TRIS || tris < 1) return [];
  mesh.updateMatrix();
  const v = new THREE.Vector3();
  const vi = (k: number) => (idx ? idx.getX(k) : k);
  const world: THREE.Vector3[] = [];
  for (let i = 0; i < p.count; i++) world.push(v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrix).clone());
  // connected parts: union-find over vertices welded at 1 mm
  const parent = world.map((_, i) => i);
  const find = (i: number): number => (parent[i] === i ? i : (parent[i] = find(parent[i])));
  const weld = new Map<string, number>();
  for (let i = 0; i < world.length; i++) {
    const w = world[i], key = `${Math.round(w.x * 1000)},${Math.round(w.y * 1000)},${Math.round(w.z * 1000)}`;
    const j = weld.get(key);
    if (j === undefined) weld.set(key, i); else parent[find(i)] = find(j);
  }
  for (let t = 0; t < tris; t++) {
    const a = find(vi(t * 3)), b = find(vi(t * 3 + 1)), c = find(vi(t * 3 + 2));
    parent[b] = a; parent[find(c)] = a;
  }
  const parts = new Map<number, number[]>();
  for (let t = 0; t < tris; t++) {
    const r = find(vi(t * 3));
    (parts.get(r) ?? parts.set(r, []).get(r)!).push(t);
  }
  const out: Panel[] = [];
  const n = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  for (const list of parts.values()) {
    const groups: { n: THREE.Vector3; area: number }[] = [];
    const pts: THREE.Vector3[] = [];
    for (const t of list) {
      const a = world[vi(t * 3)], b = world[vi(t * 3 + 1)], c = world[vi(t * 3 + 2)];
      pts.push(a, b, c);
      n.crossVectors(e1.subVectors(c, b), e2.subVectors(a, b));
      const area = n.length() / 2;
      if (area < 1e-6) continue;
      n.normalize();
      const gr = groups.find((q) => q.n.dot(n) > 0.98);
      if (gr) gr.area += area; else groups.push({ n: n.clone(), area });
    }
    if (!groups.length) continue;
    groups.sort((x, y) => y.area - x.area);
    let front = groups[0].n.clone();
    const back = groups.find((q) => q.n.dot(front) < -0.98);
    const mid = pts.reduce((sum, q) => sum.add(q), new THREE.Vector3()).multiplyScalar(1 / pts.length);
    if (back && back.area > 0.7 * groups[0].area) {
      // closed panel: face away from the building centre (horizontal), or the given compass heading
      const fh = faceHeading == null ? 0 : THREE.MathUtils.degToRad(faceHeading);
      const away = faceHeading == null ? new THREE.Vector3(mid.x - centre.x, 0, mid.z - centre.z) : new THREE.Vector3(Math.sin(fh), 0, -Math.cos(fh));
      if (away.dot(front) < 0) front = back.n.clone();
    }
    let up: THREE.Vector3;
    if (Math.abs(front.y) > 0.7) {
      // a flat-lying panel carries text only when told where its letters' tops point (a ground plaque)
      if (flatUp == null) continue;
      if (front.y < 0) front.negate(); // the top face (d1 below is the highest point along it)
      const a = THREE.MathUtils.degToRad(flatUp);
      up = new THREE.Vector3(Math.sin(a), 0, -Math.cos(a)); // compass -> three (x east, -z north)
      up.addScaledVector(front, -front.dot(up)).normalize();
    } else {
      up = UP.clone().addScaledVector(front, -front.dot(UP)).normalize();
    }
    const right = new THREE.Vector3().crossVectors(up, front).normalize();
    let r0 = Infinity, r1 = -Infinity, u0 = Infinity, u1 = -Infinity, d1 = -Infinity;
    for (const q of pts) {
      const rr = q.dot(right), uu = q.dot(up), dd = q.dot(front);
      r0 = Math.min(r0, rr); r1 = Math.max(r1, rr); u0 = Math.min(u0, uu); u1 = Math.max(u1, uu); d1 = Math.max(d1, dd);
    }
    if (r1 - r0 < 0.02 || u1 - u0 < 0.02) continue;
    const c = new THREE.Vector3().addScaledVector(right, (r0 + r1) / 2).addScaledVector(up, (u0 + u1) / 2).addScaledVector(front, d1 + 0.004);
    out.push({ c, r: right, u: up, n: front, w: r1 - r0, h: u1 - u0 });
  }
  return out;
}

/**
 * Text overlays for a hero's SIGN_<n> panels. Installs a mesh hook on the hero (HeroManager.addMeshHook):
 * whenever LOD0 streams in, one merged overlay mesh for all its signs is added under the first sign
 * mesh (so it is disposed with LOD0), in the same material as the landscape text (no new program).
 * Returns false when `root` is not a managed hero.
 */
export function attachHeroSigns(root: THREE.Object3D, manager: HeroManagerLike): boolean {
  const info = root.userData.hero as { id?: string; slug?: string | null } | undefined;
  const slug = info?.slug ?? null;
  const box = (root as unknown as { localBox?: THREE.Box3 }).localBox;
  const centre = box && !box.isEmpty() ? box.getCenter(new THREE.Vector3()) : new THREE.Vector3();
  let pending: THREE.Mesh[] = [];
  let scheduled = false;
  const flush = () => {
    scheduled = false;
    const signs = pending;
    pending = [];
    const batch = new QuadBatch();
    let host: THREE.Mesh | null = null;
    for (const s of signs) {
      const entry = heroSignText(s, slug);
      if (!entry || entry.overlay === false) continue;
      const lines = faceLines(entry.text, { c: [0, 0, 0], n: 'z-', w: 1, h: 1, t: 0 });
      if (!lines) continue;
      const st = { ...HERO_DEFAULT, ...(entry.style ?? {}) } as FaceStyle;
      for (const face of panelFaces(s, centre, entry.up, entry.face)) {
        const rect = textAtlas().face(lines, face.w, face.h, st);
        if (!rect) continue;
        batch.quad(face.c, face.r, face.u, face.n, face.w, face.h, rect, CLASS_DIST[rect.letter >= LARGE_LETTER ? 'large' : 'small'], st);
        host ??= s;
      }
    }
    if (batch.empty || !host) return;
    const m = textMesh(batch.geometry(), `sign-text:${info?.id ?? root.name}`);
    // the overlay is built in the sign's parent (hero-local) frame: undo the host's own transform
    m.matrix.copy(host.matrix).invert();
    m.matrix.decompose(m.position, m.quaternion, m.scale);
    m.matrixWorldNeedsUpdate = true;
    host.add(m);
    host.updateMatrixWorld(true);
    // a late add (stream-in after loading) is announced (C4); during loading the app is not up yet
    if ((window as unknown as { cmusim?: unknown }).cmusim) {
      dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'sign-text', id: info?.id } }));
    }
  };
  return manager.addMeshHook(root, (mesh) => {
    if (!/^SIGN_/i.test(mesh.name) || mesh.userData.signText) return;
    if (mesh.children.some((c) => c.userData.signText)) return;
    pending.push(mesh);
    if (!scheduled) { scheduled = true; queueMicrotask(flush); }
  });
}

/** Diagnostics for probes (also globalThis.cmusimSignText()): atlas fill. */
export function signTextInfo() {
  const A = atlas;
  const big = [...(A?.cells ?? [])].sort((a, b) => b.w * b.h - a.w * a.h).slice(0, 8);
  const area = (A?.cells ?? []).reduce((s, c) => s + (c.w + 2 * GUTTER) * (c.h + 2 * GUTTER), 0);
  return { atlasFaces: A?.faces ?? 0, atlasRows: A?.usedRows ?? 0, atlasSize: ATLAS, fill: +(area / (ATLAS * ATLAS)).toFixed(3), distScale: distScale.value, big };
}
(globalThis as { cmusimSignText?: typeof signTextInfo }).cmusimSignText = signTextInfo;
