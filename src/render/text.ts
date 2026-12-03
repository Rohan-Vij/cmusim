import * as THREE from 'three';
import signData from '../../data/signs.json';
import type { LandObject, Landscape } from '../data';
import { onQuality, TILE, tile, type Ground } from '../landscape/util';
import { finalizeMaterial } from './materials';

/**
 * Sign text: real wording on signs, plaques, street-name blades and building lettering.
 *
 * One shared canvas atlas (2048², sRGB, mipmapped) holds every distinct sign face, rasterized once with
 * its background, border and lines. Faces are quads in a single shared material (MeshStandardMaterial,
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
 */

// painted ground lettering (SDF glyph atlas) ships in this chunk too
export { buildGroundText, groundFontsReady, groundTextInfo } from './groundText';

// ------------------------------------------------------------------------------------------ types
export type TextFont = 'sans' | 'sans-bold' | 'serif' | 'condensed' | 'mono';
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
}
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

/** data/signs.json: hero sign wording keyed by hero slug and SIGN_<n> name (used when the glb has no extras). */
interface HeroSignEntry { text: string; style?: TextStyle; overlay?: boolean }
const HERO_SIGNS = (signData as unknown as { heroes?: Record<string, Record<string, HeroSignEntry>> }).heroes ?? {};
const HERO_DEFAULT: TextStyle = { font: 'sans', colour: '#f2f2f2', background: 'none', align: 'center' };

// ------------------------------------------------------------------------------------------ atlas
const ATLAS = 2048;
const GUTTER = 6;
/** target pixel height of a full-size line (em) in the atlas */
const LINE_PX = 72;
const FONT_STACK: Record<TextFont, string> = {
  sans: '600 {px}px "Helvetica Neue", Helvetica, Arial, sans-serif',
  'sans-bold': '700 {px}px "Helvetica Neue", Helvetica, Arial, sans-serif',
  serif: '600 {px}px Georgia, "Times New Roman", serif',
  condensed: '600 {px}px "Arial Narrow", "Roboto Condensed", Arial, sans-serif',
  mono: '600 {px}px Consolas, "Courier New", monospace',
};

interface Rect { u0: number; v0: number; u1: number; v1: number; letter: number }

class TextAtlas {
  readonly canvas: HTMLCanvasElement | OffscreenCanvas;
  private readonly ctx: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;
  readonly texture: THREE.CanvasTexture;
  private x = 0;
  private y = 0;
  private rowH = 0;
  private readonly rects = new Map<string, Rect | null>();
  faces = 0;
  usedRows = 0;

  constructor() {
    const c = typeof document !== 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(ATLAS, ATLAS);
    c.width = ATLAS;
    c.height = ATLAS;
    this.canvas = c;
    this.ctx = c.getContext('2d') as CanvasRenderingContext2D;
    this.texture = new THREE.CanvasTexture(c as HTMLCanvasElement);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.anisotropy = 8;
    this.texture.generateMipmaps = true;
    this.texture.minFilter = THREE.LinearMipmapLinearFilter;
    this.texture.name = 'cm-sign-text';
  }

  /** Rasterize one face (deduplicated by content); null when the text is empty or the atlas is full. */
  face(lines: string[], w: number, h: number, st: Required<Omit<TextStyle, 'size' | 'border'>> & TextStyle): Rect | null {
    const key = JSON.stringify([lines, w.toFixed(3), h.toFixed(3), st]);
    if (this.rects.has(key)) return this.rects.get(key)!;
    const r = this.draw(lines, w, h, st);
    this.rects.set(key, r);
    if (r) { this.faces++; this.texture.needsUpdate = true; }
    return r;
  }

  private font(f: TextFont, px: number) { return (FONT_STACK[f] ?? FONT_STACK.sans).replace('{px}', String(Math.max(1, Math.round(px)))); }

  private draw(rawLines: string[], w: number, h: number, st: Required<Omit<TextStyle, 'size' | 'border'>> & TextStyle): Rect | null {
    const lines = rawLines.map((l) => (l.startsWith('^^') ? { s: l.slice(2), k: 0.45 } : l.startsWith('^') ? { s: l.slice(1), k: 0.65 } : { s: l, k: 1 })).filter((l) => l.s.trim());
    if (!lines.length) return null;
    const ctx = this.ctx;
    // layout in metres: em size e for full lines (k = 1); line pitch 1.2 em
    const pad = Math.min(w, h) * (st.background === 'none' ? 0.02 : 0.1);
    const aw = w - 2 * pad, ah = h - 2 * pad;
    ctx.font = this.font(st.font, 100);
    let wPerEm = 0, hEm = 0;
    for (const l of lines) {
      wPerEm = Math.max(wPerEm, (ctx.measureText(l.s).width / 100) * l.k);
      hEm += 1.2 * l.k;
    }
    hEm -= 0.2 * lines[lines.length - 1].k; // no leading under the last line
    let em = Math.min(aw / Math.max(wPerEm, 1e-3), ah / hEm);
    if (st.size) em = Math.min(em, st.size);
    if (!(em > 0.005)) return null;
    // pixels per metre: LINE_PX per em, bounded by the atlas
    let ppm = Math.min(LINE_PX / em, 900);
    ppm = Math.min(ppm, (ATLAS - 2 * GUTTER) / w, (ATLAS / 4) / h);
    const pw = Math.ceil(w * ppm), ph = Math.ceil(h * ppm);
    // shelf packing
    if (this.x + pw + 2 * GUTTER > ATLAS) { this.x = 0; this.y += this.rowH; this.rowH = 0; }
    if (this.y + ph + 2 * GUTTER > ATLAS) {
      console.warn(`sign-text: atlas full, "${rawLines.join(' / ')}" not drawn`);
      return null;
    }
    const x0 = this.x + GUTTER, y0 = this.y + GUTTER;
    this.x += pw + 2 * GUTTER;
    this.rowH = Math.max(this.rowH, ph + 2 * GUTTER);
    this.usedRows = this.y + this.rowH;

    ctx.save();
    ctx.clearRect(x0 - GUTTER, y0 - GUTTER, pw + 2 * GUTTER, ph + 2 * GUTTER);
    if (st.background !== 'none') {
      // fill the gutter too, so mip levels don't fade the face edge
      ctx.fillStyle = st.background;
      ctx.fillRect(x0 - GUTTER, y0 - GUTTER, pw + 2 * GUTTER, ph + 2 * GUTTER);
      if (st.border) {
        const bw = Math.max(1.5, Math.min(pw, ph) * 0.045);
        ctx.strokeStyle = st.border;
        ctx.lineWidth = bw;
        ctx.strokeRect(x0 + bw * 1.2, y0 + bw * 1.2, pw - bw * 2.4, ph - bw * 2.4);
      }
    }
    ctx.fillStyle = st.colour;
    ctx.textBaseline = 'alphabetic';
    const emPx = em * ppm;
    const blockH = hEm * emPx;
    let yy = y0 + (ph - blockH) / 2;
    const padPx = pad * ppm + (st.border && st.background !== 'none' ? Math.min(pw, ph) * 0.05 : 0);
    for (const l of lines) {
      const fpx = emPx * l.k;
      ctx.font = this.font(st.font, fpx);
      ctx.textAlign = st.align === 'left' ? 'left' : st.align === 'right' ? 'right' : 'center';
      const tx = st.align === 'left' ? x0 + padPx : st.align === 'right' ? x0 + pw - padPx : x0 + pw / 2;
      // baseline: cap height ≈ 0.72 em, centred in the 1.0 em band
      ctx.fillText(l.s, tx, yy + fpx * 0.86);
      yy += fpx * 1.2;
    }
    ctx.restore();
    return { u0: x0 / ATLAS, u1: (x0 + pw) / ATLAS, v0: 1 - (y0 + ph) / ATLAS, v1: 1 - y0 / ATLAS, letter: em };
  }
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
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float textDist;\nvarying float vTextDist;\nvarying vec3 vTextW;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvTextDist = textDist;\nvTextW = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uTextDistScale;\nvarying float vTextDist;\nvarying vec3 vTextW;')
      .replace('#include <alphamap_fragment>', `#include <alphamap_fragment>
{
  // dithered fade over the last 15 % of the face's draw distance (alpha-tested: no sorting, no blending)
  float tdMax = vTextDist * uTextDistScale;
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
  readonly dist: number[] = [];
  readonly idx: number[] = [];
  maxDist = 0;
  /** centre c, unit right r, unit up u, normal n (all in the batch frame), size w × h */
  quad(c: THREE.Vector3, r: THREE.Vector3, u: THREE.Vector3, n: THREE.Vector3, w: number, h: number, rect: Rect, dist: number) {
    const base = this.pos.length / 3;
    const corners: [number, number, number, number][] = [[-0.5, -0.5, rect.u0, rect.v0], [0.5, -0.5, rect.u1, rect.v0], [0.5, 0.5, rect.u1, rect.v1], [-0.5, 0.5, rect.u0, rect.v1]];
    for (const [a, b, uu, vv] of corners) {
      this.pos.push(c.x + r.x * a * w + u.x * b * h, c.y + r.y * a * w + u.y * b * h, c.z + r.z * a * w + u.z * b * h);
      this.nrm.push(n.x, n.y, n.z);
      this.uv.push(uu, vv);
      this.dist.push(dist);
    }
    this.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
    this.maxDist = Math.max(this.maxDist, dist);
  }
  get empty() { return this.idx.length === 0; }
  geometry(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nrm, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('textDist', new THREE.Float32BufferAttribute(this.dist, 1));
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
  return s as Required<Omit<TextStyle, 'size' | 'border'>> & TextStyle;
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
    camera.getWorldPosition(this.cam);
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
      (large ? B.large : B.small).quad(_c, _r, _u, _n, f.w, f.h, rect, CLASS_DIST[large ? 'large' : 'small']);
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
  for (let o: THREE.Object3D | null = mesh; o; o = o.parent) {
    if (typeof o.userData?.text === 'string') {
      const fb = slug ? HERO_SIGNS[slug]?.[mesh.name] : undefined;
      return { text: o.userData.text, style: fb?.style, overlay: fb?.overlay };
    }
    if (/^lod0:/.test(o.name)) break;
  }
  return slug ? HERO_SIGNS[slug]?.[mesh.name] ?? null : null;
}

interface Panel { c: THREE.Vector3; r: THREE.Vector3; u: THREE.Vector3; n: THREE.Vector3; w: number; h: number }

/**
 * The front faces of a sign node's panels, in the mesh's parent frame (hero-local). A node can hold
 * several disconnected panels (the packer joins identical plates), so triangles are split into connected
 * parts first. Per part: the largest flat face; when the panel is closed on both sides, the side that
 * points out of the building (away from `centre`).
 */
function panelFaces(mesh: THREE.Mesh, centre: THREE.Vector3): Panel[] {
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
      // closed panel: face away from the building centre (horizontal)
      const away = new THREE.Vector3(mid.x - centre.x, 0, mid.z - centre.z);
      if (away.dot(front) < 0) front = back.n.clone();
    }
    if (Math.abs(front.y) > 0.7) continue; // a flat-lying panel is no sign face
    const up = UP.clone().addScaledVector(front, -front.dot(UP)).normalize();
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
      const st = { ...HERO_DEFAULT, ...(entry.style ?? {}) } as Required<Omit<TextStyle, 'size' | 'border'>> & TextStyle;
      for (const face of panelFaces(s, centre)) {
        const rect = textAtlas().face(lines, face.w, face.h, st);
        if (!rect) continue;
        batch.quad(face.c, face.r, face.u, face.n, face.w, face.h, rect, CLASS_DIST[rect.letter >= LARGE_LETTER ? 'large' : 'small']);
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

/** Diagnostics for probes: atlas fill and the text of every landscape face. */
export function signTextInfo() {
  const A = atlas;
  return { atlasFaces: A?.faces ?? 0, atlasRows: A?.usedRows ?? 0, atlasSize: ATLAS, distScale: distScale.value };
}
