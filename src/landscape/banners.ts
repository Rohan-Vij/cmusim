import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { LandObject } from '../data';
import { finalizeMaterial } from '../render/materials';
import type { Kit } from './objects';
import { freeze, hashStr, tile, TILE, tileLOD, type Ground } from './util';

/**
 * Campus banners: fabric panels on lamp-post brackets, projecting from walls, or hung flat on facades
 * (spec objects of type "banner"). Its own chunk: ./objects.ts requests it at startup and builds the brackets
 * and any post through `bannerKit` like any other instanced site object; this module adds the fabric. Designs are painted procedurally into one canvas atlas (no artwork is
 * copied: plain colour fields, a generated tartan sett and canvas text), so every banner in a 64 m cell
 * is ONE instanced draw whatever its design. The fabric sways in the vertex shader from the shared wind
 * uniform, and at night it takes a warm glow from the lamp it hangs on (or the nearest lamp head), so it
 * reads at night on presets without pooled lamp lights too. Never casts shadows.
 *
 * Panel frame (object space, before the spec heading): the object's front faces -Z. A "pole" panel runs
 * from the pole axis out along +X (a double banner adds the mirror panel along -X); "blade" is the same
 * from a wall plate; "wall" hangs flat, centred on the object, with the facade behind it (+Z).
 */
export interface BannerObject extends LandObject {
  /** design id (BANNER_DESIGNS); unknown ids fall back to 'cmu_red' */
  design?: string;
  /** 'pole' (default) | 'blade' | 'wall' */
  mount?: string;
  /** a post drawn with the banner where the data has no lamp: 'lantern' | 'globe' | 'disc' */
  pole?: string;
}

/** Panel offset from the pole axis / wall plate to the fabric's inner edge (m). */
export const BANNER_INSET = 0.12;
/** Defaults per mount: panel [w, h] and the panel bottom above the ground. */
export const BANNER_DEFAULTS: Record<string, { w: number; h: number; bottom: number }> = {
  pole: { w: 0.6, h: 1.2, bottom: 2.25 },
  blade: { w: 0.6, h: 1.5, bottom: 2.6 },
  wall: { w: 4, h: 1, bottom: 5 },
};

/** Panel [w, h], bottom height and panel count of a banner spec (shared with the bracket builder). */
export function bannerLayout(o: BannerObject) {
  const mount = o.mount === 'wall' || o.mount === 'blade' ? o.mount : 'pole';
  const d = BANNER_DEFAULTS[mount];
  const w = o.size?.[0] || d.w, h = o.size?.[2] || d.h;
  const bottom = o.height ?? d.bottom;
  const count = mount === 'pole' ? Math.min(2, Math.max(1, Math.round(o.count ?? 1))) : 1;
  return { mount, w, h, bottom, count };
}

// ------------------------------------------------------------------------------------------ brackets, posts
const METAL = '#2c2f33', GLOW = '#fff1d0'; // objects.ts colours (GLOW is a lamp-glow colour, see LAMP_GLOW_COLOURS)
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** Height of the post a banner brings along (`pole`), clear above the panel top. */
function poleHeight(b: BannerObject) {
  const L = bannerLayout(b);
  return Math.max(b.pole === 'disc' ? 4.6 : b.pole === 'globe' ? 4.0 : 3.8, L.bottom + L.h + 0.45);
}

/** Object-space lamp heads of a banner's own post (none when it hangs on an existing lamp or wall). */
export function bannerHeads(o: LandObject): THREE.Vector3[] | null {
  const b = o as BannerObject, H = poleHeight(b);
  return b.pole === 'lantern' ? [V(0, H + 0.33, 0)] : b.pole === 'globe' ? [V(0, H + 0.22, 0)] : b.pole === 'disc' ? [V(0, H - 0.05, 0)] : null;
}

/** Brackets (+ the post, if any) into an objects.ts Kit; `lamp` is the objects.ts lamp builder. */
export function bannerKit(k: Kit, o: LandObject, lamp: (k: Kit, o: LandObject) => void) {
  const b = o as BannerObject, L = bannerLayout(b), c = o.colour ?? METAL, H = poleHeight(b);
  if (b.pole === 'lantern') lamp(k, { ...o, height: H, colour: undefined });
  else if (b.pole === 'globe') {
    const pc = '#4f5d57';
    k.cyl(0.14, 0.21, 0.6, pc, 0, 0, 0, 10);
    k.cyl(0.06, 0.075, H - 0.6, pc, 0, 0.6, 0, 8);
    k.cyl(0.09, 0.07, 0.12, pc, 0, H - 0.08, 0, 8);
    k.sphere(0.22, GLOW, 0, H + 0.22, 0, 'emissive');
  } else if (b.pole === 'disc') {
    k.cyl(0.07, 0.08, H, METAL, 0, 0, 0, 8);
    k.cyl(0.33, 0.33, 0.07, METAL, 0, H, 0, 16);
    k.cyl(0.27, 0.27, 0.012, GLOW, 0, H - 0.012, 0, 16, 'emissive');
  }
  const ys = [L.bottom, L.bottom + L.h];
  if (L.mount === 'wall') {
    // top and bottom rods across the panel, on short stand-offs to the facade behind (+Z)
    for (const y of ys) {
      k.bar(V(-L.w / 2 - 0.05, y, 0), V(L.w / 2 + 0.05, y, 0), 0.014, c, 5);
      for (const x of [-L.w / 2 - 0.02, L.w / 2 + 0.02]) k.bar(V(x, y, 0), V(x, y, 0.12), 0.012, c, 4);
    }
    return;
  }
  // arms through the top and bottom hems, ball finials, collars round the pole (or a wall plate for a blade)
  const reach = BANNER_INSET + L.w + 0.05, x0 = L.count > 1 ? -reach : 0;
  for (const y of ys) {
    k.bar(V(x0, y, 0), V(reach, y, 0), 0.016, c, 6);
    k.sphere(0.03, c, reach, y, 0);
    if (L.count > 1) k.sphere(0.03, c, -reach, y, 0);
    if (L.mount === 'pole') k.cyl(0.08, 0.08, 0.08, c, 0, y - 0.04, 0, 10);
  }
  if (L.mount === 'blade') k.box(0.15, L.h + 0.25, 0.04, c, 0, L.bottom + L.h / 2, 0, 'hard', Math.PI / 2);
}

// ------------------------------------------------------------------------------------------ designs
const RED = '#c41230', DARK_RED = '#8f0d23', WHITE = '#ffffff', GREY = '#6d6e71', IRON = '#2b2b2b';
const SERIF = '"Georgia", "Times New Roman", serif';
const SANS = '"Helvetica Neue", "Arial", sans-serif';

type Painter = (g: CanvasRenderingContext2D, w: number, h: number) => void;
interface Design { shape: 'v' | 'h'; paint: Painter }

/** Lines of text centred at x, from y, each fitted to maxW. */
function lines(g: CanvasRenderingContext2D, text: string[], x: number, y: number, size: number, lead: number, maxW: number, font: string, colour: string) {
  g.fillStyle = colour;
  g.textAlign = 'center';
  g.textBaseline = 'alphabetic';
  text.forEach((t, i) => {
    let s = Math.round(size);
    g.font = font.replace('FONTPX', `${s}px`);
    while (g.measureText(t).width > maxW && s > 8) { s -= 2; g.font = font.replace('FONTPX', `${s}px`); }
    g.fillText(t, x, y + i * lead);
  });
}

/** A small generated tartan sett (red / black / grey / white stripes, 2/2 twill look). */
function tartan(g: CanvasRenderingContext2D, x0: number, y0: number, w: number, h: number, scale = 1) {
  const sett: [string, number][] = [[RED, 16], [IRON, 6], [RED, 4], [GREY, 10], [RED, 4], [IRON, 6], [RED, 16], [WHITE, 2]];
  const total = sett.reduce((s, [, n]) => s + n, 0);
  const colourAt = (p: number) => {
    let q = ((p / scale) % total + total) % total;
    for (const [c, n] of sett) { if (q < n) return c; q -= n; }
    return RED;
  };
  g.save();
  g.beginPath(); g.rect(x0, y0, w, h); g.clip();
  for (let x = 0; x < w; x += 2) { g.fillStyle = colourAt(x); g.fillRect(x0 + x, y0, 2, h); }
  g.globalAlpha = 0.5;
  for (let y = 0; y < h; y += 2) { g.fillStyle = colourAt(y); g.fillRect(x0, y0 + y, w, 2); }
  g.globalAlpha = 0.12;
  g.fillStyle = '#000';
  for (let d = -h; d < w; d += 4) { g.beginPath(); g.moveTo(x0 + d, y0 + h); g.lineTo(x0 + d + h, y0); g.lineTo(x0 + d + h + 1.5, y0); g.lineTo(x0 + d + 1.5, y0 + h); g.fill(); }
  g.restore();
}

export const BANNER_DESIGNS: Record<string, Design> = {
  /** cardinal red, white serif "Carnegie Mellon University", grey footer band (lamps by Hunt Library) */
  cmu_red: {
    shape: 'v',
    paint(g, w, h) {
      g.fillStyle = RED; g.fillRect(0, 0, w, h);
      g.fillStyle = WHITE; g.fillRect(w * 0.12, h * 0.1, w * 0.76, 3);
      lines(g, ['Carnegie', 'Mellon', 'University'], w / 2, h * 0.27, w * 0.2, h * 0.11, w * 0.84, `FONTPX ${SERIF}`, WHITE);
      g.fillStyle = WHITE; g.fillRect(w * 0.12, h * 0.56, w * 0.76, 3);
      g.fillStyle = '#d9d9d6'; g.fillRect(0, h * 0.82, w, h * 0.18);
      lines(g, ['cmu.edu'], w / 2, h * 0.93, w * 0.13, 0, w * 0.8, `FONTPX ${SANS}`, GREY);
    },
  },
  /** red field with a big white CMU and the full name (UC walkway lamp) */
  cmu_mark: {
    shape: 'v',
    paint(g, w, h) {
      g.fillStyle = RED; g.fillRect(0, 0, w, h);
      lines(g, ['CMU'], w / 2, h * 0.42, w * 0.36, 0, w * 0.86, `bold FONTPX ${SERIF}`, WHITE);
      g.fillStyle = WHITE; g.fillRect(w * 0.2, h * 0.5, w * 0.6, 2);
      lines(g, ['Carnegie', 'Mellon', 'University'], w / 2, h * 0.6, w * 0.12, h * 0.065, w * 0.8, `FONTPX ${SERIF}`, WHITE);
      tartan(g, 0, h * 0.86, w, h * 0.14, 0.8);
    },
  },
  /** tartan field with a red name panel (generic campus styling) */
  cmu_tartan: {
    shape: 'v',
    paint(g, w, h) {
      tartan(g, 0, 0, w, h, 1);
      g.fillStyle = RED; g.fillRect(w * 0.08, h * 0.2, w * 0.84, h * 0.42);
      g.strokeStyle = WHITE; g.lineWidth = 2; g.strokeRect(w * 0.11, h * 0.215, w * 0.78, h * 0.39);
      lines(g, ['Carnegie', 'Mellon', 'University'], w / 2, h * 0.32, w * 0.17, h * 0.1, w * 0.72, `FONTPX ${SERIF}`, WHITE);
    },
  },
  /** light event banner, red title (walkway from Forbes Ave to the Cut, 2017) */
  event_white: {
    shape: 'v',
    paint(g, w, h) {
      g.fillStyle = '#f2f0ec'; g.fillRect(0, 0, w, h);
      g.fillStyle = RED; g.fillRect(0, 0, w, h * 0.06);
      lines(g, ['Carnegie Mellon'], w / 2, h * 0.16, w * 0.15, 0, w * 0.86, `FONTPX ${SERIF}`, RED);
      // a photo-like block in muted tones (stands in for event imagery)
      const grd = g.createLinearGradient(0, h * 0.22, 0, h * 0.66);
      grd.addColorStop(0, '#8fa3b5'); grd.addColorStop(0.55, '#c9b79a'); grd.addColorStop(1, '#6b5a4a');
      g.fillStyle = grd; g.fillRect(w * 0.08, h * 0.22, w * 0.84, h * 0.44);
      lines(g, ['University', 'Center'], w / 2, h * 0.76, w * 0.14, h * 0.07, w * 0.84, `FONTPX ${SANS}`, '#3a3a3a');
      g.fillStyle = RED; g.fillRect(0, h * 0.94, w, h * 0.06);
    },
  },
  /** purple campaign banner by Doherty Hall's east entrance (2013): "We cultivate! the curious and the collaborative" */
  we_cultivate: {
    shape: 'v',
    paint(g, w, h) {
      g.fillStyle = '#4b2d83'; g.fillRect(0, 0, w, h);
      g.fillStyle = '#e8b53c';
      g.beginPath(); g.arc(w / 2, h * 0.22, w * 0.34, 0, Math.PI * 2); g.fill();
      lines(g, ['We'], w / 2, h * 0.25, w * 0.3, 0, w * 0.6, `bold FONTPX ${SANS}`, WHITE);
      lines(g, ['cultivate!'], w / 2, h * 0.32, w * 0.12, 0, w * 0.6, `italic FONTPX ${SERIF}`, DARK_RED);
      lines(g, ['the'], w / 2, h * 0.55, w * 0.1, 0, w * 0.8, `FONTPX ${SANS}`, WHITE);
      lines(g, ['curious'], w / 2, h * 0.65, w * 0.2, 0, w * 0.86, `bold FONTPX ${SANS}`, WHITE);
      lines(g, ['and the'], w / 2, h * 0.73, w * 0.1, 0, w * 0.8, `FONTPX ${SANS}`, WHITE);
      lines(g, ['collaborative'], w / 2, h * 0.81, w * 0.13, 0, w * 0.88, `bold FONTPX ${SANS}`, WHITE);
    },
  },
  /** wide entrance banner over Doherty Hall's east door (student-event banners hang here; generic wording) */
  doherty_entrance: {
    shape: 'h',
    paint(g, w, h) {
      tartan(g, 0, 0, w, h, 1.2);
      g.fillStyle = RED; g.fillRect(w * 0.06, h * 0.14, w * 0.88, h * 0.72);
      g.strokeStyle = WHITE; g.lineWidth = 3; g.strokeRect(w * 0.075, h * 0.19, w * 0.85, h * 0.62);
      lines(g, ['Carnegie Mellon University'], w / 2, h * 0.52, h * 0.3, 0, w * 0.78, `FONTPX ${SERIF}`, WHITE);
      lines(g, ['Doherty Hall'], w / 2, h * 0.74, h * 0.13, 0, w * 0.6, `FONTPX ${SANS}`, WHITE);
    },
  },
};

// ------------------------------------------------------------------------------------------ atlas
const ATLAS_W = 2048, ATLAS_H = 1024;
/** vertical cells 256 x 512 along the top row, horizontal cells 1024 x 256 below */
const V_CELL: [number, number] = [256, 512], H_CELL: [number, number] = [1024, 256];

interface Atlas { texture: THREE.Texture; rects: Map<string, THREE.Vector4> }
let atlas: Atlas | null = null;

function makeCanvas(w: number, h: number): HTMLCanvasElement | OffscreenCanvas | null {
  if (typeof document !== 'undefined') { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  if (typeof OffscreenCanvas !== 'undefined') return new OffscreenCanvas(w, h);
  return null;
}

/** The shared banner atlas: every design painted once; rects are (u0, v0, u1, v1) in texture space. */
export function bannerAtlas(): Atlas {
  if (atlas) return atlas;
  const c = makeCanvas(ATLAS_W, ATLAS_H);
  const g = c?.getContext('2d') as CanvasRenderingContext2D | null;
  const rects = new Map<string, THREE.Vector4>();
  let vi = 0, hi = 0;
  for (const [id, d] of Object.entries(BANNER_DESIGNS)) {
    const [cw, ch] = d.shape === 'v' ? V_CELL : H_CELL;
    const cx = d.shape === 'v' ? vi * cw : (hi % 2) * cw;
    const cy = d.shape === 'v' ? 0 : V_CELL[1] + Math.floor(hi / 2) * ch;
    if (d.shape === 'v') vi++; else hi++;
    if (cx + cw > ATLAS_W || cy + ch > ATLAS_H) { console.warn(`banners: atlas full, ${id} not drawn`); continue; }
    if (g) {
      g.save();
      g.translate(cx, cy);
      g.beginPath(); g.rect(0, 0, cw, ch); g.clip();
      d.paint(g, cw, ch);
      g.restore();
    }
    // half-texel inset against bleeding between cells
    rects.set(id, new THREE.Vector4((cx + 0.5) / ATLAS_W, 1 - (cy + ch - 0.5) / ATLAS_H, (cx + cw - 0.5) / ATLAS_W, 1 - (cy + 0.5) / ATLAS_H));
  }
  const texture = c ? new THREE.CanvasTexture(c as HTMLCanvasElement) : new THREE.DataTexture(new Uint8Array([196, 18, 48, 255]), 1, 1);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  texture.generateMipmaps = true;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.name = 'cm-banners';
  texture.needsUpdate = true;
  return (atlas = { texture, rects });
}

// ------------------------------------------------------------------------------------------ material
let material: THREE.MeshStandardMaterial | null = null;

/** The one banner material (one program): atlas map, wind sway, lamp glow at night. */
export function bannerMaterial(): THREE.MeshStandardMaterial {
  if (material) return material;
  const m = new THREE.MeshStandardMaterial({ map: bannerAtlas().texture, roughness: 0.86, metalness: 0 });
  m.name = 'cm-banner';
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
attribute vec4 bannerRect;
attribute vec4 bannerParam; // x phase, y sway scale (1 hanging, ~0.2 flat on a wall), z lamp glow 0..1, w unused
varying float vBannerGlow;
varying float vBannerV;`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>
vMapUv = mix( bannerRect.xy, bannerRect.zw, uv );`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{
  // panel space: x 0 (pole / wall side) .. 1 (free edge), y 0 (bottom) .. 1 (top); displaced along z.
  // instanceMatrix keeps z unscaled, so the displacement is in metres.
  float bu = position.x, bv = position.y;
  vec2 wind = uWind;
  float ws = clamp( length( wind ) / 9.0, 0.0, 1.0 );
  vec3 pn = vec3( 0.0, 0.0, 1.0 );
  #ifdef USE_INSTANCING
    pn = normalize( mat3( instanceMatrix ) * pn );
  #endif
  // steady billow away from the wind (sign from the panel's facing), plus a travelling flutter
  float facing = dot( vec2( pn.x, - pn.z ), wind ) / max( length( wind ), 0.01 );
  float bulge = sin( 3.14159 * bv ) * ( 0.25 + 0.75 * bu );
  float t = uTime * ( 1.3 + 1.7 * ws ) + bannerParam.x;
  float flutter = sin( t + bu * 2.4 + bv * 1.1 ) * 0.7 + sin( 2.3 * t + bu * 5.0 ) * 0.3;
  transformed.z += bannerParam.y * bulge * ( 0.035 + 0.12 * ws * flutter - 0.09 * ws * facing );
  vBannerGlow = bannerParam.z;
  vBannerV = bv;
}`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
varying float vBannerGlow;
varying float vBannerV;`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
// warm light from the lamp head above: strongest at the top of the panel
totalEmissiveRadiance += diffuseColor.rgb * vec3( 1.0, 0.84, 0.62 ) * ( vBannerGlow * uNight * ( 0.25 + 0.5 * vBannerV ) );`);
  };
  // 'emissive' kind: env / weather / IBL scaling like the other site detail, no surface noise
  material = finalizeMaterial(m, 'emissive');
  return material;
}

// ------------------------------------------------------------------------------------------ geometry
let panelGeo: THREE.BufferGeometry | null = null;
/** Unit panel x, y in [0, 1]: a back face (+Z, u = x) and a front face (-Z, u = 1 - x), both readable. */
function panelGeometry(): THREE.BufferGeometry {
  if (panelGeo) return panelGeo;
  const back = new THREE.PlaneGeometry(1, 1, 3, 8).translate(0.5, 0.5, 0);
  const front = new THREE.PlaneGeometry(1, 1, 3, 8).translate(0.5, 0.5, 0).rotateY(Math.PI).translate(1, 0, 0);
  panelGeo = mergeGeometries([back, front], false)!;
  return panelGeo;
}

/** Panel matrices in object space (before heading) for a banner spec. */
export function panelMatrices(o: BannerObject): THREE.Matrix4[] {
  const L = bannerLayout(o);
  const s = new THREE.Matrix4().makeScale(L.w, L.h, 1);
  if (L.mount === 'wall') return [new THREE.Matrix4().makeTranslation(-L.w / 2, L.bottom, 0).multiply(s)];
  const out = [new THREE.Matrix4().makeTranslation(BANNER_INSET, L.bottom, 0).multiply(s)];
  if (L.count > 1) out.push(new THREE.Matrix4().makeRotationY(Math.PI).multiply(out[0].clone()));
  return out;
}

/**
 * Fabric for every banner spec: one InstancedMesh per 64 m cell (all designs share the atlas), behind a
 * TileLOD ('medium' draw class). `lampHeads` are world-space (three.js) lamp positions; a banner's glow
 * fades with the distance from its panel top to the nearest one (its own pole's head is ~0.5 m away).
 */
export function buildBannerPanels(objects: BannerObject[], ground: Ground, lampHeads: THREE.Vector3[]): THREE.Group {
  const group = new THREE.Group();
  group.name = 'objects:banners';
  if (!objects.length) return freeze(group);
  const { rects } = bannerAtlas();
  const mat = bannerMaterial();
  const geo = panelGeometry();
  const cells = new Map<string, { i: number; j: number; mats: THREE.Matrix4[]; rect: number[]; param: number[]; ids: string[] }>();
  const q = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0), world = new THREE.Matrix4(), top = new THREE.Vector3();
  for (const o of objects) {
    const [i, j] = tile(o.x, o.y);
    const k = `${i},${j}`;
    let c = cells.get(k);
    if (!c) cells.set(k, (c = { i, j, mats: [], rect: [], param: [], ids: [] }));
    const rect = rects.get(o.design ?? '') ?? rects.get('cmu_red')!;
    const L = bannerLayout(o);
    q.setFromAxisAngle(UP, THREE.MathUtils.degToRad(-o.heading));
    const base = new THREE.Matrix4().compose(new THREE.Vector3(o.x, ground(o.x, o.y), -o.y), q, new THREE.Vector3(1, 1, 1));
    // glow from the nearest lamp head to the panel top
    top.set(0, L.bottom + L.h, 0).applyMatrix4(base);
    let d2 = Infinity;
    for (const h of lampHeads) d2 = Math.min(d2, h.distanceToSquared(top));
    const glow = Math.max(0, 1 - Math.sqrt(d2) / 6);
    panelMatrices(o).forEach((pm, n) => {
      world.multiplyMatrices(base, pm);
      c!.mats.push(world.clone());
      c!.rect.push(rect.x, rect.y, rect.z, rect.w);
      c!.param.push(hashStr(`${o.id}:${n}`) * 6.283, L.mount === 'wall' ? 0.2 : 1, glow, 0);
      c!.ids.push(o.id);
    });
  }
  for (const c of cells.values()) {
    const { lod, content } = tileLOD(`tile:objects:banners:${c.i},${c.j}`, c.i, c.j, 'medium', ground((c.i + 0.5) * TILE, (c.j + 0.5) * TILE));
    // per-cell instanced attributes live on the cell's own (attribute-sharing) copy of the panel
    const g = new THREE.BufferGeometry();
    for (const [name, a] of Object.entries(geo.attributes)) g.setAttribute(name, a);
    g.setIndex(geo.index);
    g.setAttribute('bannerRect', new THREE.InstancedBufferAttribute(new Float32Array(c.rect), 4));
    g.setAttribute('bannerParam', new THREE.InstancedBufferAttribute(new Float32Array(c.param), 4));
    const inst = new THREE.InstancedMesh(g, mat, c.mats.length);
    const toLocal = new THREE.Matrix4().makeTranslation(-lod.position.x, -lod.position.y, -lod.position.z);
    c.mats.forEach((m, n) => inst.setMatrixAt(n, m.clone().premultiply(toLocal)));
    inst.castShadow = false;
    inst.receiveShadow = true;
    inst.name = 'objects:banner:fabric';
    inst.userData.tile = [c.i, c.j];
    inst.userData.ids = c.ids; // spec object id per instance (feedback picking)
    inst.computeBoundingBox();
    inst.computeBoundingSphere();
    content.add(freeze(inst, false));
    group.add(lod);
  }
  return freeze(group);
}
