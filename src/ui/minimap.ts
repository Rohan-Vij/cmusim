import { panels } from './panels';
import type { BridgeDeck } from '../bridges';
import type { BusMapSource } from '../npc/cars/buses';
import { BusMap } from './busMap';
import { loadAll, type Building, type GroundFeature, type Landscape, type Meta, type Streets, type XY } from '../data';
import type { PlayersSource, RemotePlayer } from '../net/types';
import type { PlayerStateSource } from '../player/state';

/**
 * Corner minimap and the full-screen campus map (key M), drawn from our own data: building footprints (hand-built
 * heroes in CMU red), roads, paths and sidewalks, lawns, the landscape specs' surfaces, bridges, a lidar hillshade
 * and the map boundary. Its own chunk; see "Hookup" below.
 *
 * Cost model. Every polygon class is one Path2D in world metres (rings re-wound so a nonzero fill unions features
 * and keeps holes), built once in idle slices after load. The minimap's static layer is those paths rendered once
 * into an offscreen canvas over the whole terrain (≈2–3 px/m, devicePixelRatio aware); per frame the minimap blits
 * the part around the player (one drawImage) and draws the dynamic markers (arrow, other players, a few labels),
 * and it skips the frame entirely when nothing moved. The full map redraws its vectors only on pan / zoom / resize
 * and draws markers on a second canvas.
 *
 * Hookup (src/main.ts, after `window.cmusim = api`, next to the feedback tool):
 *   void import('./ui/minimap').then((m) => m.installMinimap(api));
 * It reads `api.player` (getState() when the walking package has landed, else feet + camera), `api.camera`,
 * `api.places`, the data from loadAll(), and `api.players` (a PlayersSource) when multiplayer provides one
 * (or call `minimap.setPlayers(src)` later). It drives itself with requestAnimationFrame; pass { manual: true } and
 * call `minimap.update()` from the render loop instead if the integrator prefers. `api.minimap` is set to the
 * instance. While the full map is open the pointer lock is released (player.controls.unlock()) and taken back on
 * close with M or the close button (player.controls.lock(); that key press or click is the user gesture). Esc closes
 * without relocking (not a user activation); the pause screen underneath then asks for a click.
 *
 * Keys: M full map (Esc closes it), = / - zoom the minimap (the full map while open); on a touch screen the full map
 * pans with one finger and pinch-zooms with two, a tap on the minimap opens it, and the system back gesture closes it
 * (opening it pushes a history entry; closing it otherwise takes that entry back). The full map's header toggles
 * north-up vs. rotate-with-player for the minimap (stored in localStorage).
 * ?nohud or ?nomap hides the minimap.
 */

// heading is three.js yaw (rotation about +Y: 0 = facing -Z = north, + = turning left), so compass = -heading

type V3 = { x: number; y: number; z: number };

/** What the minimap needs from the app; window.cmusim (the `api` object in src/main.ts) has all of it. */
export interface MinimapApp {
  player: Partial<PlayerStateSource> & {
    feet?: V3;
    controls?: { isLocked?: boolean; lock?(): void; unlock?(): void };
  };
  camera?: { matrixWorld: { elements: ArrayLike<number> } };
  places?: { viewpoints?: Record<string, { x: number; y: number; alt?: number }> };
  players?: PlayersSource | null;
  [k: string]: unknown;
}

export interface MinimapData {
  meta: Meta;
  buildings: Building[];
  ground: GroundFeature[];
  landscape: Landscape;
  streets: Streets;
  bridges?: BridgeDeck[];
  heights?: Float32Array;
}

export interface MinimapOptions {
  /** world data (default: the app's loadAll(), already resolved once the app is up) */
  data?: MinimapData;
  /** other players; default app.players */
  players?: PlayersSource | null;
  /** this client's id, skipped in players.list() */
  selfId?: string;
  /** don't run an own requestAnimationFrame loop; the caller calls update() every frame */
  manual?: boolean;
  /** element to append to (default document.body) */
  parent?: HTMLElement;
  /** full map opened / closed (default: release / retake app.player.controls' pointer lock; not retaken on Esc) */
  onFullMap?: (open: boolean) => void;
  /** the railway (public/data/railway.json, src/railway.ts loadRailway): its tracks are drawn, the bore's part dashed */
  railway?: Promise<MapRailway | null> | MapRailway | null;
}

/** what the maps need of the railway data */
export interface MapRailway { tracks: { pts: number[][]; tunnel?: number }[] }
/** the moving train (src/train/line.ts sets app.trainLine.map) */
export interface MapTrain {
  /** the cars now: x0, y0, x1, y1, under (1 in a tunnel bore) per car part; null between runs */
  cars(): ArrayLike<number> | null;
}

// ---- style
const FONT = '"VT323", ui-monospace, Consolas, monospace';
const BG = '#151213';
const OUTSIDE = '#0d0b0b';
/** fill per ground / surface class (OSM ground classes and landscape surface types) */
const FILL: Record<string, string> = {
  forest: '#1d3222', wood: '#1d3222', scrub: '#26392a', grass: '#2a442c', lawn: '#2e4d2e', turf: '#2c5333', meadow: '#34472b',
  pitch: '#2a5532', groundcover: '#2a4229', planting: '#29392a', mulch: '#352a22', flower_bed: '#43302f', rain_garden: '#2f3a2a', setts: '#3e3b39',
  parking: '#2b2a2c', paved_area: '#3a3735', road: '#353538', asphalt: '#353538', gravel: '#46413b',
  sidewalk: '#4f4a45', path: '#57514b', concrete: '#524d47', granite: '#57524c', stone: '#57524c', pavers_light: '#5a544d',
  brick_pavers: '#573f3b', tactile: '#5d5034', steps: '#655e55', water: '#1c3550',
};
const FILL_DEFAULT = '#45403c';
/** draw order (later on top); classes not listed go after these, before steps */
const ORDER = ['forest', 'wood', 'scrub', 'meadow', 'grass', 'lawn', 'turf', 'pitch', 'groundcover', 'planting', 'mulch', 'flower_bed',
  'water', 'parking', 'paved_area', 'road', 'asphalt', 'gravel', 'sidewalk', 'path', 'concrete', 'granite', 'stone', 'pavers_light',
  'brick_pavers', 'tactile', 'steps'];
const BUILDING = { fill: '#6c6760', stroke: '#8f8980' };
const HERO = { fill: '#74192a', stroke: '#ff6b7e' };
/** hand-built neighbours that aren't CMU's (hero.cmu false): a muted gold, neither CMU red nor procedural grey */
const NEIGHBOUR = { fill: '#5a4a1e', stroke: '#e0b84f', label: '#f3e2b0' };
/** the railway: a grey line with pale ties; the train's cars in amber */
const RAIL = { base: '#77716a', tie: '#cbc3b6', car: '#f0a33a', carEdge: '#1a0f08' };
const ACCENT = '#c41230';
const PHOS = '#ff6b7e';
const LABEL = '#f3e6e7';

/** places.json viewpoints shown as landmarks (others are camera spots or duplicate a building label) */
const PLACE_LABELS: Record<string, string | null> = {
  quad: 'Tepper Quad', 'the-cut': 'The Cut', fence: 'The Fence', mall: 'The Mall',
  forbes: null, tepper: null, cfa: null, hunt: null, uc: null, aerial: null, gesling: null, 'hill-dorms': null, 'campus-aerial': null,
  'sei-flag': null, 'walking-to-the-sky': null,
};
/** Walking to the Sky is a standalone hero with no footprint: data/heroes/walking_to_the_sky.json standalone {x, y} */
const STANDALONE: Record<string, XY> = { 'node/1704446281': [221.6, -95.5] };

const MINI_ZOOMS = [0.45, 0.7, 1.0, 1.5, 2.2]; // CSS px per metre
const FULL_MIN = 0.2, FULL_MAX = 14;
const LS_ROTATE = 'cmusim:minimap:rotate';
const LS_ZOOM = 'cmusim:minimap:zoom';

const lsGet = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } };

/**
 * A course drawn over the maps (race mode sets it through `setCourse`; src/race/session.ts): its centre line, and
 * marks along it. 'race' draws it on the minimap and the full map; 'faint' only as a thin line on the full map.
 */
export interface MapCourse {
  /** centre line in local metres: x0, y0, x1, y1, ... */
  line: ArrayLike<number>;
  mode: 'race' | 'faint';
  marks?: { x: number; y: number; kind: 'start' | 'finish' | 'next'; label?: string }[];
}

interface Label { text: string; x: number; y: number; prio: number; kind: 'hero' | 'neighbour' | 'building' | 'place' | 'road'; angle?: number; size?: number; w?: number }
interface Hit { b: Building; hero: boolean; /** CMU's (CMU red); false for hand-built neighbours (hero.cmu false, drawn gold) */ cmu: boolean; minX: number; minY: number; maxX: number; maxY: number; area: number; cx: number; cy: number }
interface Layer { path: Path2D; fill?: string; stroke?: string; widthM?: number; widthPx?: number; cap?: CanvasLineCap }

// ---- geometry helpers
function ringArea2(r: XY[]): number {
  let s = 0;
  for (let i = 0, n = r.length; i < n; i++) { const a = r[i], b = r[(i + 1) % n]; s += a[0] * b[1] - b[0] * a[1]; }
  return s;
}
function pointInRing(x: number, y: number, r: XY[]): boolean {
  let inside = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
/** Add a ring with the winding a nonzero fill needs: CCW (positive area) for outers, CW for holes. */
function addRing(p: Path2D, r: XY[], outer: boolean) {
  if (r.length < 3) return;
  const fwd = ringArea2(r) > 0 === outer;
  const n = r.length;
  for (let k = 0; k < n; k++) {
    const [x, y] = r[fwd ? k : n - 1 - k];
    if (k) p.lineTo(x, y); else p.moveTo(x, y);
  }
  p.closePath();
}
/** Even-odd rings (ground.json / landscape surfaces) → nonzero: a ring inside an odd number of others is a hole. */
function addEvenOdd(p: Path2D, rings: XY[][]) {
  if (rings.length === 1) { addRing(p, rings[0], true); return; }
  rings.forEach((r, i) => {
    if (!r.length) return;
    let depth = 0;
    for (let j = 0; j < rings.length; j++) if (j !== i && rings[j].length > 2 && pointInRing(r[0][0], r[0][1], rings[j])) depth++;
    addRing(p, r, depth % 2 === 0);
  });
}
function centroid(r: XY[]): [number, number, number] {
  let a = 0, cx = 0, cy = 0;
  for (let i = 0, n = r.length; i < n; i++) {
    const p = r[i], q = r[(i + 1) % n], f = p[0] * q[1] - q[0] * p[1];
    a += f; cx += (p[0] + q[0]) * f; cy += (p[1] + q[1]) * f;
  }
  if (Math.abs(a) < 1e-9) return [r[0][0], r[0][1], 0];
  return [cx / (3 * a), cy / (3 * a), Math.abs(a / 2)];
}
const idle = (fn: () => void) => {
  const ric = (globalThis as { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number }).requestIdleCallback;
  if (ric) ric(fn, { timeout: 300 }); else setTimeout(fn, 16);
};
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const wrapAngle = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** Compass heading (radians, clockwise from north) the camera looks along. */
function cameraHeading(m: ArrayLike<number>): number {
  let fx = -m[8], fz = -m[10];
  if (fx * fx + fz * fz < 1e-6) { fx = m[4]; fz = m[6]; } // looking straight down: the top of the screen is "forward"
  return Math.atan2(fx, -fz);
}

export class Minimap {
  readonly root: HTMLDivElement;
  readonly full: HTMLDivElement;
  /** ready once the static layer is built (a few idle slices after install) */
  ready = false;
  rotate = false;
  zoom = 1.0;

  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private readonly fStatic: HTMLCanvasElement;
  private readonly fDyn: HTMLCanvasElement;
  private readonly fsx: CanvasRenderingContext2D;
  private readonly fdx: CanvasRenderingContext2D;
  private readonly tip: HTMLDivElement;
  private readonly info: HTMLDivElement;
  private readonly coords: HTMLSpanElement;
  private readonly rotBtn: HTMLButtonElement;

  private readonly buses: BusMap;
  /** buses on the minimap at the last draw */
  private busesShown = 0;
  private players: PlayersSource | null = null;
  private unsubPlayers: (() => void) | null = null;
  private playersDirty = false;
  private layers: Layer[] = [];
  private buildingLayers: Layer[] = [];
  private hits: Hit[] = [];
  private labels: Label[] = [];
  private hill: HTMLCanvasElement | null = null;
  private cache: HTMLCanvasElement | null = null;
  /** cache pixels per metre */
  private cacheK = 1;
  /** world extent covered by the cache / hillshade: west, south, east, north (m) */
  private ext = { x0: 0, y0: 0, x1: 1, y1: 1 };
  private aoi: { x0: number; y0: number; x1: number; y1: number } | null = null;

  // minimap per-frame state
  private size = 0;
  private dpr = 1;
  private last = { x: NaN, y: NaN, view: NaN, arrow: NaN, t: 0, n: 0 };
  private forceDraw = true;
  private raf = 0;
  /** CPU time of the last minimap draw (ms), the running max and the number of draws vs. skipped frames */
  readonly perf = { lastMs: 0, maxMs: 0, avgMs: 0, draws: 0, skips: 0 };
  /** state of the last draw, for probes: player in local metres, arrow and map rotation (radians, compass) */
  readonly drawn = { x: 0, y: 0, arrow: 0, mapRotation: 0, labels: 0, others: 0, course: 0, fullCourse: 0 };
  private course: MapCourse | null = null;
  /** railway tracks in world metres: in the open, and inside tunnel bores */
  private rails: { open: Path2D; under: Path2D } | null = null;
  /** the train was on the map at the last draw (one more draw clears it when it leaves) */
  private trainShown = false;

  // full map state
  private fullOpen = false;
  private view = { cx: 150, cy: -140, k: 1 };
  private viewSet = false;
  private W = 0;
  private H = 0;
  private fullDirty = true;
  private dynDirty = true;
  private fullRaf = 0;
  private drag: { x: number; y: number; cx: number; cy: number; moved: boolean; id: number } | null = null;
  /** fingers on the full map (two pinch-zoom about their midpoint) and the last spread between them */
  private readonly touches = new Map<number, { x: number; y: number }>();
  private pinch = 0;
  private hover: Hit | null = null;
  private selected: Hit | null = null;
  private lastVectorMs = 0;
  /** openFull pushed a history entry (touch), so the back gesture closes the map */
  private backEntry = false;
  private ownBacks = 0;
  private settleTimer = 0;
  private readonly listeners: [EventTarget, string, EventListener][] = [];

  constructor(private readonly app: MinimapApp, private readonly data: MinimapData, private readonly opts: MinimapOptions = {}) {
    const params = new URLSearchParams(location.search);
    const parent = opts.parent ?? document.body;

    this.root = document.createElement('div');
    this.root.id = 'minimap';
    this.root.innerHTML = '<canvas aria-label="Minimap"></canvas><div class="mm-cap"><span>CMU</span><span class="mm-key">M map</span></div>';
    this.root.hidden = params.has('nohud') || params.has('nomap');
    this.canvas = this.root.querySelector('canvas')!;
    this.ctx = this.canvas.getContext('2d')!;
    parent.appendChild(this.root);

    this.full = document.createElement('div');
    this.full.id = 'mm-full';
    this.full.hidden = true;
    this.full.innerHTML = `
      <canvas class="mmf-static"></canvas><canvas class="mmf-dyn"></canvas>
      <header class="mmf-head"><b>CMU SIM</b><span class="mmf-title">campus map</span><span class="mmf-coords"></span>
        <span class="mmf-gap"></span>
        <button data-act="me" title="Centre on you">me</button>
        <button data-act="fit" title="Whole map">fit</button>
        <button data-act="rotate" title="Minimap orientation"></button>
        <button data-act="buses" title="Bus routes and buses">buses</button>
        <button data-act="close" title="Close (M / Esc)">close<span class="mmf-k"> [M]</span></button></header>
      <div class="mmf-tip" hidden></div>
      <div class="mmf-info" hidden></div>
      <div class="mmf-bus" hidden></div>
      <footer class="mmf-foot">drag to pan | wheel or = / - to zoom | click a building | M or Esc to close<span class="mmf-credit">map data © OpenStreetMap contributors | terrain USGS 3DEP 2024 lidar</span></footer>`;
    this.fStatic = this.full.querySelector('.mmf-static')!;
    this.fDyn = this.full.querySelector('.mmf-dyn')!;
    this.fsx = this.fStatic.getContext('2d')!;
    this.fdx = this.fDyn.getContext('2d')!;
    this.tip = this.full.querySelector('.mmf-tip')!;
    this.info = this.full.querySelector('.mmf-info')!;
    this.coords = this.full.querySelector('.mmf-coords')!;
    this.rotBtn = this.full.querySelector('[data-act="rotate"]')!;
    parent.appendChild(this.full);
    this.buses = new BusMap(() => (this.app as { npc?: { parts?: { cars?: { busMap?: BusMapSource } } } }).npc?.parts?.cars?.busMap,
      () => { this.dynDirty = this.forceDraw = true; this.scheduleFull(); }, this.full.querySelector('[data-act="buses"]')!, this.full.querySelector('.mmf-bus')!);

    this.rotate = lsGet(LS_ROTATE) === '1';
    const z = Number(lsGet(LS_ZOOM));
    if (MINI_ZOOMS.includes(z)) this.zoom = z;
    this.syncRotateButton();

    this.on(window, 'keydown', (e) => this.onKey(e as KeyboardEvent));
    this.on(window, 'resize', () => { this.forceDraw = true; if (this.fullOpen) this.resizeFull(); });
    this.on(this.full, 'click', (e) => this.onFullClick(e as MouseEvent));
    this.on(this.fDyn, 'pointerdown', (e) => this.onDown(e as PointerEvent));
    this.on(this.fDyn, 'pointermove', (e) => this.onMove(e as PointerEvent));
    this.on(this.fDyn, 'pointerup', (e) => this.onUp(e as PointerEvent));
    this.on(this.fDyn, 'pointercancel', (e) => this.onUp(e as PointerEvent));
    this.on(this.fDyn, 'pointerleave', () => this.setHover(null));
    this.on(this.fDyn, 'wheel', (e) => this.onWheel(e as WheelEvent), { passive: false });
    this.on(this.fDyn, 'dblclick', (e) => { const me = e as MouseEvent; this.zoomAt(me.clientX, me.clientY, 2); });
    this.on(this.canvas, 'click', () => this.openFull());
    // touch: the system back gesture closes the full map (openFull pushes a history entry for it)
    this.on(window, 'popstate', () => {
      if (this.ownBacks) { this.ownBacks--; return; } // the history.back() of closeFull below
      if (this.fullOpen && this.backEntry) { this.backEntry = false; this.closeFull(); }
    });

    this.setPlayers(opts.players !== undefined ? opts.players : app.players ?? null);
    if (opts.railway) void Promise.resolve(opts.railway).then((r) => this.setRailway(r)).catch(() => {});
    this.prepare();
    if (!opts.manual) {
      const tick = () => { this.raf = requestAnimationFrame(tick); this.update(); };
      this.raf = requestAnimationFrame(tick);
    }
  }

  // ---------------------------------------------------------------- public API

  /** Other players (a PlayersSource); null removes them. */
  setPlayers(src: PlayersSource | null) {
    this.unsubPlayers?.();
    this.unsubPlayers = null;
    this.players = src;
    if (src) this.unsubPlayers = src.onChange(() => { this.playersDirty = true; this.dynDirty = true; });
    this.forceDraw = true;
  }

  setRotate(on: boolean) {
    this.rotate = on;
    lsSet(LS_ROTATE, on ? '1' : '0');
    this.syncRotateButton();
    this.forceDraw = true;
  }

  setZoom(cssPxPerMetre: number) {
    this.zoom = clamp(cssPxPerMetre, MINI_ZOOMS[0], MINI_ZOOMS[MINI_ZOOMS.length - 1]);
    lsSet(LS_ZOOM, String(this.zoom));
    this.forceDraw = true;
  }

  setVisible(on: boolean) { this.root.hidden = !on; this.forceDraw = true; }

  /** A course over the maps (race mode), or null to remove it. Call again when its marks change. */
  setCourse(c: MapCourse | null) {
    this.course = c;
    this.forceDraw = this.dynDirty = true;
    this.scheduleFull();
  }

  /** The railway's tracks (null removes them); the bore's part (before `tunnel` m along a track) is drawn dashed. */
  setRailway(r: MapRailway | null) {
    this.rails = null;
    if (r) {
      const open = new Path2D(), under = new Path2D();
      for (const t of r.tracks) {
        const pts = t.pts, T = t.tunnel ?? 0;
        if (pts.length < 2) continue;
        let s = 0, inBore = T > 0;
        (inBore ? under : open).moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) {
          const [ax, ay] = pts[i - 1], [bx, by] = pts[i];
          const l = Math.hypot(bx - ax, by - ay);
          if (inBore && s + l >= T) {
            const f = l ? (T - s) / l : 0, mx = ax + (bx - ax) * f, my = ay + (by - ay) * f;
            under.lineTo(mx, my);
            open.moveTo(mx, my);
            inBore = false;
          }
          (inBore ? under : open).lineTo(bx, by);
          s += l;
        }
      }
      this.rails = { open, under };
    }
    this.forceDraw = this.dynDirty = true;
    this.scheduleFull();
  }

  get isFullOpen() { return this.fullOpen; }

  toggleFull() { if (this.fullOpen) this.closeFull(); else this.openFull(); }

  openFull() {
    if (this.fullOpen) return;
    this.fullOpen = true;
    this.full.hidden = false;
    panels.set('map', true);
    if (this.opts.onFullMap) this.opts.onFullMap(true); else this.app.player.controls?.unlock?.();
    if (document.documentElement.classList.contains('touch') && !this.backEntry) {
      try { history.pushState({ ...(history.state ?? {}), cmusimMap: 1 }, ''); this.backEntry = true; } catch { /* history blocked */ }
    }
    this.resizeFull();
    if (!this.viewSet) this.fit();
    this.buses.load(); this.buses.sync();
    this.fullDirty = this.dynDirty = true;
    this.scheduleFull();
  }

  /** relock: take the pointer lock back (needs a user gesture: M or a click; Esc is not one, so it passes false) */
  closeFull(relock = true) {
    if (!this.fullOpen) return;
    this.fullOpen = false;
    this.full.hidden = true;
    this.setHover(null);
    this.drag = null;
    panels.set('map', false); // Esc (relock false): main.ts falls back to the pause screen if the lock is refused
    // closed by a button or a key: take back the history entry the back gesture would have used
    if (this.backEntry) { this.backEntry = false; try { this.ownBacks++; history.back(); } catch { this.ownBacks = 0; } }
    if (this.opts.onFullMap) this.opts.onFullMap(false); else if (relock) this.app.player.controls?.lock?.();
    this.forceDraw = true;
  }

  /** Full-map view: centre (local metres) and CSS px per metre. */
  setView(cx: number, cy: number, k = this.view.k) {
    this.view = { cx, cy, k: clamp(k, FULL_MIN, FULL_MAX) };
    this.viewSet = true;
    this.fullDirty = this.dynDirty = true;
    this.scheduleFull();
  }

  /** Building under a local point (hit test of the footprints), for the full map and probes. */
  buildingAt(x: number, y: number): { id: string; name: string; hero: boolean } | null {
    const h = this.hitAt(x, y);
    return h ? { id: h.b.id, name: h.b.name, hero: h.hero } : null;
  }

  /** Per-frame entry point (called by the own rAF loop, or by the render loop with { manual: true }). */
  update() {
    if (this.fullOpen) {
      this.trackPlayerForFull();
      return;
    }
    if (this.root.hidden || !this.ready) return;
    const t0 = performance.now();
    const p = this.readPlayer();
    if (!p) return;
    this.checkSize();
    const others = this.players ? this.players.list() : null;
    const L = this.last;
    const moved = Math.abs(p.x - L.x) * this.zoom > 0.15 || Math.abs(p.y - L.y) * this.zoom > 0.15;
    const turned = Math.abs(wrapAngle(p.arrow - L.arrow)) > 0.004 || (this.rotate && Math.abs(wrapAngle(p.view - L.view)) > 0.004);
    const cars = this.trainCars();
    // remote players and the train move on their own: ≤ 20 Hz
    const live = (!!others?.length || !!cars?.length) && t0 - L.t > 50 || (this.busesShown > 0 || this.buses.live > 0) && t0 - L.t > 250; // buses at 4 Hz
    const trainGone = this.trainShown && !cars?.length;
    if (!this.forceDraw && !moved && !turned && !live && !this.playersDirty && !trainGone) { this.perf.skips++; return; }
    this.forceDraw = this.playersDirty = false;
    L.x = p.x; L.y = p.y; L.view = p.view; L.arrow = p.arrow; L.t = t0;
    this.drawMini(p.x, p.y, p.arrow, p.view, others, cars);
    const ms = performance.now() - t0;
    const pf = this.perf;
    pf.lastMs = ms;
    pf.maxMs = Math.max(pf.maxMs, ms);
    pf.avgMs = pf.draws ? pf.avgMs * 0.95 + ms * 0.05 : ms;
    pf.draws++;
  }

  dispose() {
    cancelAnimationFrame(this.raf);
    cancelAnimationFrame(this.fullRaf);
    clearTimeout(this.settleTimer);
    this.unsubPlayers?.();
    for (const [t, n, f] of this.listeners) t.removeEventListener(n, f);
    this.root.remove();
    this.full.remove();
  }

  // ---------------------------------------------------------------- data → paths, labels, cache

  private prepare() {
    // each step returns true while it has more to do; a slice runs steps until ~8 ms are spent, then yields
    const steps: ((deadline: number) => boolean | void)[] = [
      () => this.buildGround(),
      () => this.buildBuildings(),
      (dl) => this.buildHillshade(dl),
      () => this.buildLabels(),
      (dl) => this.renderCache(dl),
    ];
    const run = () => {
      const t0 = performance.now(), deadline = t0 + 8;
      while (steps.length && performance.now() < deadline) {
        let more: boolean | void = false;
        try { more = steps[0](deadline); } catch (e) { console.warn('minimap:', e); }
        if (!more) steps.shift();
      }
      performance.measure?.('cm:minimap-build', { start: t0, end: performance.now() });
      if (steps.length) { idle(run); return; }
      this.ready = true; this.forceDraw = true; this.fullDirty = true; this.scheduleFull();
    };
    idle(run);
  }

  private buildGround() {
    const d = this.data;
    const t = d.meta.terrain;
    this.ext = { x0: t.x0, y0: t.y0, x1: t.x0 + (t.nx - 1) * t.cell, y1: t.y0 + (t.ny - 1) * t.cell };
    if (d.meta.aoi) {
      const [cx, cy] = d.meta.aoi.center, [hx, hy] = d.meta.aoi.half;
      this.aoi = { x0: cx - hx, y0: cy - hy, x1: cx + hx, y1: cy + hy };
    }
    // OSM ground cover first, then the landscape specs on top (the same order the terrain paints them)
    const passes: { cls: string; rings: XY[][] }[][] = [
      d.ground.map((f) => ({ cls: f.cls, rings: f.rings })),
      d.landscape.surfaces.map((s) => ({ cls: s.type, rings: s.rings })),
    ];
    const rank = (c: string) => { const i = ORDER.indexOf(c); return i < 0 ? ORDER.length - 1.5 : i; };
    for (const [pi, pass] of passes.entries()) {
      const byCls = new Map<string, Path2D>();
      for (const f of pass) {
        let p = byCls.get(f.cls);
        if (!p) byCls.set(f.cls, (p = new Path2D()));
        addEvenOdd(p, f.rings);
      }
      const classes = [...byCls.keys()].sort((a, b) => rank(a) - rank(b));
      for (const c of classes) {
        this.layers.push({ path: byCls.get(c)!, fill: FILL[c] ?? FILL_DEFAULT });
        // roads: centrelines with their real width go under the first pass's carriageway polygons
        if (pi === 0 && c === 'parking') this.addRoadStrokes();
      }
      if (pi === 0 && !byCls.has('parking')) this.addRoadStrokes();
    }
    // bridge decks over whatever they cross
    const decks = new Map<string, Path2D>();
    for (const b of d.bridges ?? []) {
      if (b.path.length < 2) continue;
      const key = `${b.kind === 'road' ? 'road' : 'path'}:${Math.round(b.width * 2) / 2}`;
      let p = decks.get(key);
      if (!p) decks.set(key, (p = new Path2D()));
      b.path.forEach(([x, y], i) => (i ? p!.lineTo(x, y) : p!.moveTo(x, y)));
    }
    for (const [key, path] of decks) {
      const [kind, w] = key.split(':');
      this.layers.push({ path, stroke: kind === 'road' ? '#404044' : '#6a645c', widthM: Number(w), cap: 'butt' });
    }
  }

  private roadsAdded = false;
  private addRoadStrokes() {
    if (this.roadsAdded) return;
    this.roadsAdded = true;
    const byW = new Map<number, Path2D>();
    for (const r of this.data.streets.roads) {
      if (r.path.length < 2) continue;
      const w = Math.max(3, Math.round(r.width * 2) / 2);
      let p = byW.get(w);
      if (!p) byW.set(w, (p = new Path2D()));
      r.path.forEach(([x, y], i) => (i ? p!.lineTo(x, y) : p!.moveTo(x, y)));
    }
    for (const [w, path] of byW) this.layers.push({ path, stroke: FILL.road, widthM: w, cap: 'round' });
  }

  private buildBuildings() {
    const proc = new Path2D(), hero = new Path2D(), neighbour = new Path2D();
    for (const b of this.data.buildings) {
      const isHero = !!b.model;
      // only CMU's own heroes are CMU red; hand-built neighbours (Phipps, Central Catholic ...) are gold
      const cmu = isHero && (b as Building & { hero?: { cmu?: boolean } }).hero?.cmu !== false;
      const target = cmu ? hero : isHero ? neighbour : proc;
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity, best = 0, cx = 0, cy = 0, area = 0;
      for (const part of b.parts) {
        if (part.outer.length < 3) continue;
        addRing(target, part.outer, true);
        for (const h of part.holes) addRing(target, h, false);
        for (const [x, y] of part.outer) { minX = Math.min(minX, x); minY = Math.min(minY, y); maxX = Math.max(maxX, x); maxY = Math.max(maxY, y); }
        const [px, py, a] = centroid(part.outer);
        area += a;
        if (a > best) { best = a; cx = px; cy = py; }
      }
      if (minX === Infinity) continue;
      const hit: Hit = { b, hero: isHero, cmu, minX, minY, maxX, maxY, area, cx, cy };
      if (!this.hitAt(cx, cy, hit)) { cx = (minX + maxX) / 2; cy = (minY + maxY) / 2; hit.cx = cx; hit.cy = cy; }
      this.hits.push(hit);
    }
    // small (and hero) footprints are hit first: a hero inside a procedural outline wins the click
    this.hits.sort((a, b) => Number(b.hero) - Number(a.hero) || a.area - b.area);
    this.buildingLayers = [
      { path: proc, fill: BUILDING.fill, stroke: BUILDING.stroke, widthPx: 0.75 },
      { path: hero, fill: HERO.fill, stroke: HERO.stroke, widthPx: 1 },
      { path: neighbour, fill: NEIGHBOUR.fill, stroke: NEIGHBOUR.stroke, widthPx: 1 },
    ];
  }

  /** Lidar hillshade, grey around 128 for flat ground, used with an 'overlay' blend. One pixel per terrain cell. */
  private hillJob: { img: ImageData; g: CanvasRenderingContext2D; c: HTMLCanvasElement; j: number } | null = null;
  private buildHillshade(deadline: number): boolean {
    const h = this.data.heights;
    const t = this.data.meta.terrain;
    if (!h || h.length !== t.nx * t.ny) return false;
    const { nx, ny, cell } = t;
    if (!this.hillJob) {
      const c = document.createElement('canvas');
      c.width = nx; c.height = ny;
      const g = c.getContext('2d');
      if (!g) return false;
      this.hillJob = { c, g, img: g.createImageData(nx, ny), j: 0 };
    }
    const job = this.hillJob;
    const px = job.img.data;
    // light from the north-west, 45° up; z exaggerated 2x so campus terraces read
    const lx = -0.5, ly = 0.5, lz = Math.SQRT1_2, ex = 2 / (2 * cell);
    for (let j = job.j; j < ny; j++) {
      if ((j & 31) === 0 && j > job.j && performance.now() > deadline) { job.j = j; return true; }
      const row = (ny - 1 - j) * nx * 4; // image row 0 = north
      const jm = j > 0 ? j - 1 : j, jp = j < ny - 1 ? j + 1 : j;
      for (let i = 0; i < nx; i++) {
        const im = i > 0 ? i - 1 : i, ip = i < nx - 1 ? i + 1 : i;
        const dx = (h[j * nx + ip] - h[j * nx + im]) * ex, dy = (h[jp * nx + i] - h[jm * nx + i]) * ex;
        const inv = 1 / Math.sqrt(dx * dx + dy * dy + 1);
        const shade = (-dx * lx - dy * ly + lz) * inv; // n = (-dx, -dy, 1) / |n|
        const v = clamp(128 + (shade - lz) * 260, 40, 230);
        const o = row + i * 4;
        px[o] = px[o + 1] = px[o + 2] = v;
        px[o + 3] = 255;
      }
    }
    job.g.putImageData(job.img, 0, 0);
    this.hill = job.c;
    this.hillJob = null;
    return false;
  }

  private buildLabels() {
    const out: Label[] = [];
    for (const h of this.hits) {
      const name = h.b.name?.trim();
      if (!name || name.length > 40) continue; // some OSM "names" are descriptions
      out.push({ text: name, x: h.cx, y: h.cy, prio: (h.hero ? 2e6 : 0) + h.area, kind: h.cmu ? 'hero' : h.hero ? 'neighbour' : 'building', size: Math.sqrt(h.area) });
    }
    for (const b of this.data.buildings) {
      const at = STANDALONE[b.id];
      if (at && b.name) out.push({ text: b.name, x: at[0], y: at[1], prio: 3e6, kind: 'place' });
    }
    // places.json landmarks; the Cut goes on the centroid of its lawns when the landscape spec has them
    const vps = this.app.places?.viewpoints ?? {};
    for (const [key, v] of Object.entries(vps)) {
      const text = key in PLACE_LABELS ? PLACE_LABELS[key] : v.alt == null ? key.replace(/[-_]+/g, ' ').replace(/\b\w/g, (m) => m.toUpperCase()) : null;
      if (!text) continue;
      let x = v.x, y = v.y;
      if (key === 'the-cut') {
        let a = 0, sx = 0, sy = 0;
        for (const s of this.data.landscape.surfaces) {
          if (!s.id.startsWith('the_cut:') || s.type !== 'lawn' || !s.rings[0]) continue;
          const [cx, cy, ar] = centroid(s.rings[0]);
          a += ar; sx += cx * ar; sy += cy * ar;
        }
        if (a > 0) { x = sx / a; y = sy / a; }
      }
      out.push({ text, x, y, prio: 4e6, kind: 'place' });
    }
    // roads: one label per name, on the longest piece
    const longest = new Map<string, { len: number; path: XY[] }>();
    for (const r of this.data.streets.roads) {
      if (!r.name) continue;
      let len = 0;
      for (let i = 1; i < r.path.length; i++) len += Math.hypot(r.path[i][0] - r.path[i - 1][0], r.path[i][1] - r.path[i - 1][1]);
      const cur = longest.get(r.name);
      if (!cur || len > cur.len) longest.set(r.name, { len, path: r.path });
    }
    for (const [name, { len, path }] of longest) {
      if (len < 40) continue;
      let acc = 0;
      for (let i = 1; i < path.length; i++) {
        const [ax, ay] = path[i - 1], [bx, by] = path[i];
        const s = Math.hypot(bx - ax, by - ay);
        if (acc + s >= len / 2) {
          const f = (len / 2 - acc) / (s || 1);
          let ang = Math.atan2(by - ay, bx - ax);
          if (ang > Math.PI / 2) ang -= Math.PI; else if (ang < -Math.PI / 2) ang += Math.PI;
          out.push({ text: name, x: ax + (bx - ax) * f, y: ay + (by - ay) * f, prio: 1e6 + len, kind: 'road', angle: ang });
          break;
        }
        acc += s;
      }
    }
    out.sort((a, b) => b.prio - a.prio);
    this.labels = out;
  }

  /** Render the static layer once over the whole terrain extent (the minimap blits from it), a few parts per slice. */
  private cacheJob: { c: HTMLCanvasElement; g: CanvasRenderingContext2D; k: number; part: number } | null = null;
  private renderCache(deadline: number): boolean {
    const { x0, y0, x1, y1 } = this.ext;
    if (!this.cacheJob) {
      const w = x1 - x0, h = y1 - y0;
      const dpr = Math.min(devicePixelRatio || 1, 2);
      const want = MINI_ZOOMS[MINI_ZOOMS.length - 2] * dpr * 1.4; // crisp up to the second-largest zoom
      const k = Math.min(want, 3072 / Math.max(w, h)); // ≤ 3072 px a side (≈35 MB at most)
      const c = document.createElement('canvas');
      c.width = Math.ceil(w * k); c.height = Math.ceil(h * k);
      const g = c.getContext('2d');
      if (!g) return false;
      this.cacheJob = { c, g, k, part: 0 };
    }
    const job = this.cacheJob;
    const n = this.staticParts();
    while (job.part < n) {
      this.drawStatic(job.g, job.k, x0, y1, job.c.width, job.c.height, 1, job.part, job.part + 1);
      job.part++;
      if (performance.now() > deadline && job.part < n) return true;
    }
    this.cache = job.c;
    this.cacheK = job.k;
    this.cacheJob = null;
    return false;
  }

  /** drawStatic's parts: background, each area / line layer, hillshade, buildings, boundary */
  private staticParts() { return this.layers.length + 4; }

  /**
   * Static vector layer. World (x, y) → canvas ((x - wx) * k, (wy - y) * k) in device pixels: (wx, wy) is the
   * world point at the canvas' top-left. pxScale converts "CSS px" stroke widths to device pixels.
   */
  private drawStatic(g: CanvasRenderingContext2D, k: number, wx: number, wy: number, cw: number, ch: number, pxScale: number,
    from = 0, to = this.staticParts()) {
    const L = this.layers.length;
    const has = (i: number) => from <= i && i < to;
    const { x0, y0, x1, y1 } = this.ext;
    g.setTransform(k, 0, 0, -k, -wx * k, wy * k);
    g.lineJoin = 'round';
    if (has(0)) {
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.fillStyle = OUTSIDE;
      g.fillRect(0, 0, cw, ch);
      g.setTransform(k, 0, 0, -k, -wx * k, wy * k);
      g.fillStyle = BG;
      g.fillRect(x0, y0, x1 - x0, y1 - y0);
    }
    for (let i = Math.max(from, 1); i < Math.min(to, L + 1); i++) this.drawLayer(g, this.layers[i - 1], k, pxScale);
    if (this.hill && has(L + 1)) {
      g.save();
      g.setTransform(k, 0, 0, k, (x0 - wx) * k, (wy - y1) * k);
      g.globalCompositeOperation = 'overlay';
      g.globalAlpha = 0.55;
      g.imageSmoothingEnabled = true;
      g.drawImage(this.hill, 0, 0, x1 - x0 + this.data.meta.terrain.cell, y1 - y0 + this.data.meta.terrain.cell);
      g.restore();
    }
    if (has(L + 2)) for (const l of this.buildingLayers) this.drawLayer(g, l, k, pxScale);
    if (this.aoi && has(L + 3)) {
      const a = this.aoi;
      g.save();
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.fillStyle = 'rgba(8, 4, 5, 0.55)';
      const sx0 = (a.x0 - wx) * k, sx1 = (a.x1 - wx) * k, sy0 = (wy - a.y1) * k, sy1 = (wy - a.y0) * k;
      g.beginPath();
      g.rect(0, 0, cw, ch);
      g.rect(sx0, sy1, sx1 - sx0, sy0 - sy1); // CCW against the CW outer: a hole
      g.fill('evenodd');
      g.strokeStyle = ACCENT;
      g.lineWidth = 1.5 * pxScale;
      g.setLineDash([6 * pxScale, 4 * pxScale]);
      g.strokeRect(sx0, sy0, sx1 - sx0, sy1 - sy0);
      g.restore();
    }
    g.setTransform(1, 0, 0, 1, 0, 0);
  }

  private drawLayer(g: CanvasRenderingContext2D, l: Layer, k: number, pxScale: number) {
    if (l.fill) { g.fillStyle = l.fill; g.fill(l.path); }
    if (l.stroke) {
      const w = l.widthM ?? (l.widthPx ?? 1) * pxScale / k;
      if (l.widthM != null && l.widthM * k < 0.3) return;
      g.strokeStyle = l.stroke;
      g.lineWidth = w;
      g.lineCap = l.cap ?? 'butt';
      g.stroke(l.path);
    }
  }

  // ---------------------------------------------------------------- minimap

  private readPlayer(): { x: number; y: number; arrow: number; view: number } | null {
    const pl = this.app.player;
    const cam = this.app.camera?.matrixWorld.elements;
    const view = cam ? cameraHeading(cam) : NaN;
    if (typeof pl.getState === 'function') {
      const s = pl.getState();
      const arrow = Number.isFinite(s.heading) ? -s.heading : view;
      return { x: s.position.x, y: -s.position.z, arrow, view: Number.isFinite(view) ? view : arrow };
    }
    if (!pl.feet || !Number.isFinite(view)) return null;
    return { x: pl.feet.x, y: -pl.feet.z, arrow: view, view };
  }

  private checkSize() {
    const css = this.canvas.clientWidth || 200;
    const dpr = Math.min(devicePixelRatio || 1, 3);
    if (css === this.size && dpr === this.dpr) return;
    this.size = css; this.dpr = dpr;
    this.canvas.width = this.canvas.height = Math.round(css * dpr);
    this.forceDraw = true;
  }

  /** the train's cars now (app.trainLine.map, src/train/line.ts), or null */
  private trainCars(): ArrayLike<number> | null {
    const t = (this.app.trainLine as { map?: MapTrain } | undefined)?.map;
    return t ? t.cars() : null;
  }

  /**
   * The railway and the train with world → canvas set up by `world()` (y north); `pxM` is canvas pixels per metre
   * and `s` the pixel scale for line widths. Returns the midpoint of the first car drawn (for a label), or null.
   */
  private drawTrain(g: CanvasRenderingContext2D, world: () => void, pxM: number, s: number, cars: ArrayLike<number> | null): [number, number] | null {
    const w = (px: number) => (px * s) / pxM; // canvas px → metres
    g.save();
    world();
    g.lineJoin = 'round';
    if (this.rails) {
      g.lineCap = 'butt';
      g.strokeStyle = RAIL.base;
      g.lineWidth = Math.max(1.6, w(2.5));
      g.globalAlpha = 0.9;
      g.stroke(this.rails.open);
      g.strokeStyle = RAIL.tie;
      g.lineWidth = Math.max(0.6, w(1));
      g.setLineDash([Math.max(1.2, w(3)), Math.max(1.2, w(3))]);
      g.stroke(this.rails.open);
      g.strokeStyle = RAIL.base;
      g.lineWidth = Math.max(1, w(1.5));
      g.globalAlpha = 0.6;
      g.setLineDash([Math.max(2, w(4)), Math.max(2, w(4))]);
      g.stroke(this.rails.under);
      g.setLineDash([]);
      g.globalAlpha = 1;
    }
    let mid: [number, number] | null = null;
    if (cars?.length) {
      g.lineCap = 'round';
      const body = Math.max(3.2, w(5)), edge = body + Math.max(1, w(2));
      for (const pass of [0, 1]) {
        for (let i = 0; i + 4 < cars.length; i += 5) {
          const under = cars[i + 4] === 1;
          g.globalAlpha = under ? 0.4 : 1;
          g.beginPath(); g.moveTo(cars[i], cars[i + 1]); g.lineTo(cars[i + 2], cars[i + 3]);
          g.strokeStyle = pass ? RAIL.car : RAIL.carEdge;
          g.lineWidth = pass ? body : edge;
          g.stroke();
        }
      }
      g.globalAlpha = 1;
      mid = [(cars[0] + cars[2]) / 2, (cars[1] + cars[3]) / 2];
    }
    g.restore();
    this.trainShown = !!cars?.length;
    return mid;
  }

  private drawMini(px: number, py: number, arrow: number, viewH: number, others: RemotePlayer[] | null, cars: ArrayLike<number> | null = null) {
    const g = this.ctx, cache = this.cache;
    const S = this.canvas.width, half = S / 2, dpr = this.dpr;
    const k = this.zoom * dpr; // device px per metre
    const rot = this.rotate ? viewH : 0;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = OUTSIDE;
    g.fillRect(0, 0, S, S);
    if (cache) {
      // the source square around the player that covers the (possibly rotated) view
      const r = (half * Math.SQRT2) / k + 2; // metres
      const ck = this.cacheK;
      const u = (px - this.ext.x0) * ck, v = (this.ext.y1 - py) * ck;
      const sx = Math.floor(u - r * ck), sy = Math.floor(v - r * ck), sw = Math.ceil(2 * r * ck);
      // clip the source rect to the cache (drawImage needs it inside)
      const cx0 = Math.max(0, sx), cy0 = Math.max(0, sy), cx1 = Math.min(cache.width, sx + sw), cy1 = Math.min(cache.height, sy + sw);
      if (cx1 > cx0 && cy1 > cy0) {
        g.save();
        g.translate(half, half);
        if (rot) g.rotate(-rot);
        const s = k / ck;
        g.imageSmoothingEnabled = true;
        g.imageSmoothingQuality = 'medium';
        g.drawImage(cache, cx0, cy0, cx1 - cx0, cy1 - cy0, (cx0 - u) * s, (cy0 - v) * s, (cx1 - cx0) * s, (cy1 - cy0) * s);
        g.restore();
      }
    }
    // world → minimap device pixels
    const cs = Math.cos(rot), sn = Math.sin(rot);
    const toScreen = (x: number, y: number): [number, number] => {
      const dx = (x - px) * k, dy = (y - py) * k; // east, north
      return [half + dx * cs - dy * sn, half - (dx * sn + dy * cs)];
    };

    // the railway and the train, then the race course (under the labels and markers)
    this.drawTrain(g, () => { g.translate(half, half); if (rot) g.rotate(-rot); g.scale(k, -k); g.translate(-px, -py); }, k, dpr, cars);
    this.busesShown = this.buses.drawMini(g, toScreen, S, dpr);
    this.drawn.course = this.course?.mode === 'race' ? this.drawCourse(g, this.course, toScreen, dpr, S, S) : 0;

    g.textAlign = 'center';
    g.textBaseline = 'middle';
    const pad = 4 * dpr;
    // north marker on the frame: north's screen angle from straight up, clockwise, is -rot
    const north = ((dx: number, dy: number) => {
      const t = (half - 9 * dpr) / Math.max(Math.abs(dx), Math.abs(dy));
      return [half + dx * t, half + dy * t];
    })(Math.sin(-rot), -Math.cos(-rot));
    // reserved: the scale bar (bottom-right), the north marker and other players' name tags
    const nr = 10 * dpr;
    const boxes: number[] = [S - 80 * dpr, S - 24 * dpr, S, S, north[0] - nr, north[1] - nr, north[0] + nr, north[1] + nr];

    // other players: placed first (their tags win over landmark labels), drawn last
    const dots: number[] = [];
    const tags: (string | null)[] = [];
    if (others) {
      g.font = `${Math.round(13 * dpr)}px ${FONT}`;
      const m = 5 * dpr;
      for (const o of others) {
        if (o.id === this.opts.selfId) continue;
        const [x, y] = toScreen(o.state.position.x, -o.state.position.z);
        const cx = clamp(x, m, S - m), cy = clamp(y, m, S - m);
        const off = cx !== x || cy !== y;
        dots.push(cx, cy, off ? 1 : 0);
        const tag = !off && o.name ? o.name : null;
        tags.push(tag);
        if (tag) {
          const w = g.measureText(tag).width;
          boxes.push(cx - w / 2 - 2 * dpr, cy - 16 * dpr, cx + w / 2 + 2 * dpr, cy + 4 * dpr);
        }
      }
    }

    // labels: places and heroes, greedy without overlaps
    g.font = `${Math.round(15 * dpr)}px ${FONT}`;
    let nLabels = 0;
    for (const l of this.labels) {
      if (nLabels >= 8) break;
      if (l.kind === 'road' || (l.kind === 'building' && (this.zoom < 1.4 || (l.size ?? 0) * k < 40 * dpr))) continue;
      const [x, y] = toScreen(l.x, l.y);
      // the anchor must be on the map: a label pulled in from off the edge lands on some other building
      if (x < pad || x > S - pad || y < pad || y > S - pad) continue;
      l.w ??= g.measureText(l.text).width / dpr;
      const w = l.w * dpr, h = 13 * dpr;
      if (w > S - 2 * pad) continue;
      // building and hero names sit centred on their footprint or not at all; only area (place) names slide to fit
      let bx = x - w / 2;
      if (l.kind === 'place') bx = clamp(bx, pad, S - pad - w);
      else if (bx < pad || bx + w > S - pad) continue;
      const by = y - h / 2;
      if (by < pad || by + h > S - pad) continue;
      if (Math.hypot(x - half, y - half) < 18 * dpr) continue; // keep the arrow clear
      let clash = false;
      for (let i = 0; i < boxes.length; i += 4) {
        if (bx < boxes[i + 2] && bx + w > boxes[i] && by < boxes[i + 3] && by + h > boxes[i + 1]) { clash = true; break; }
      }
      if (clash) continue;
      boxes.push(bx - 3 * dpr, by - 1 * dpr, bx + w + 3 * dpr, by + h + 1 * dpr);
      this.drawLabel(g, l.text, bx + w / 2, y, l.kind, dpr);
      nLabels++;
    }

    g.font = `${Math.round(13 * dpr)}px ${FONT}`;
    for (let i = 0, j = 0; i < dots.length; i += 3, j++) {
      const cx = dots[i], cy = dots[i + 1], off = dots[i + 2] === 1;
      g.beginPath();
      g.arc(cx, cy, (off ? 2.5 : 3.5) * dpr, 0, Math.PI * 2);
      g.fillStyle = off ? 'rgba(120, 210, 255, 0.6)' : '#78d2ff';
      g.fill();
      g.lineWidth = 1 * dpr;
      g.strokeStyle = '#0b1a22';
      g.stroke();
      const tag = tags[j];
      if (tag) {
        g.lineWidth = 3 * dpr;
        g.strokeStyle = 'rgba(10, 5, 6, 0.9)';
        g.strokeText(tag, cx, cy - 9 * dpr);
        g.fillStyle = '#cfeeff';
        g.fillText(tag, cx, cy - 9 * dpr);
      }
    }
    const nOthers = dots.length / 3;

    // scale bar (bottom-right)
    this.drawScale(g, k, S - 8 * dpr, S - 8 * dpr, dpr, 'right');

    // north marker on the frame
    {
      const [x, y] = north;
      g.font = `${Math.round(15 * dpr)}px ${FONT}`;
      g.fillStyle = 'rgba(12, 6, 7, 0.85)';
      g.beginPath(); g.arc(x, y, 7.5 * dpr, 0, Math.PI * 2); g.fill();
      g.fillStyle = PHOS;
      g.fillText('N', x, y + 0.5 * dpr);
    }

    // the player
    this.drawArrow(g, half, half, arrow - rot, dpr);

    this.drawn.x = px; this.drawn.y = py; this.drawn.arrow = arrow; this.drawn.mapRotation = rot;
    this.drawn.labels = nLabels; this.drawn.others = nOthers;
  }

  /**
   * The course line and its marks through `toScreen` (world → canvas pixels at scale `s`); returns the number of
   * line points inside the W × H canvas.
   */
  private drawCourse(g: CanvasRenderingContext2D, c: MapCourse, toScreen: (x: number, y: number) => [number, number], s: number, W: number, H: number): number {
    const L = c.line;
    if (L.length < 4) return 0;
    let inside = 0;
    const path = new Path2D();
    for (let i = 0; i + 1 < L.length; i += 2) {
      const [x, y] = toScreen(L[i], L[i + 1]);
      if (x >= 0 && x <= W && y >= 0 && y <= H) inside++;
      if (i) path.lineTo(x, y); else path.moveTo(x, y);
    }
    g.save();
    g.lineJoin = 'round';
    g.lineCap = 'round';
    if (c.mode === 'faint') {
      g.strokeStyle = 'rgba(255, 107, 126, 0.45)';
      g.lineWidth = 2 * s;
      g.setLineDash([6 * s, 5 * s]);
      g.stroke(path);
      g.restore();
      return inside;
    }
    g.strokeStyle = 'rgba(10, 5, 6, 0.85)';
    g.lineWidth = 6 * s;
    g.stroke(path);
    g.strokeStyle = PHOS;
    g.lineWidth = 2.75 * s;
    g.stroke(path);
    g.font = `${Math.round(13 * s)}px ${FONT}`;
    g.textAlign = 'center';
    g.textBaseline = 'bottom';
    for (const m of c.marks ?? []) {
      const [x, y] = toScreen(m.x, m.y);
      if (x < -20 * s || x > W + 20 * s || y < -20 * s || y > H + 20 * s) continue;
      g.lineWidth = 1.5 * s;
      g.strokeStyle = '#0c0607';
      if (m.kind === 'finish') {
        const q = 3 * s; // a 2 x 2 chequer
        for (let i = 0; i < 4; i++) { g.fillStyle = (i === 0 || i === 3) ? '#f4f2ec' : '#151515'; g.fillRect(x - q + (i % 2) * q, y - q + Math.floor(i / 2) * q, q, q); }
        g.strokeRect(x - q, y - q, 2 * q, 2 * q);
      } else if (m.kind === 'start') {
        g.beginPath(); g.arc(x, y, 4 * s, 0, Math.PI * 2);
        g.fillStyle = '#f4f2ec'; g.fill(); g.stroke();
      } else {
        g.beginPath(); g.arc(x, y, 6 * s, 0, Math.PI * 2);
        g.lineWidth = 3 * s; g.strokeStyle = '#0c0607'; g.stroke();
        g.lineWidth = 1.75 * s; g.strokeStyle = '#ffe066'; g.stroke();
      }
      if (m.label) {
        g.lineWidth = 3 * s;
        g.strokeStyle = 'rgba(10, 5, 6, 0.9)';
        g.strokeText(m.label, x, y - 7 * s);
        g.fillStyle = m.kind === 'next' ? '#ffe066' : LABEL;
        g.fillText(m.label, x, y - 7 * s);
      }
    }
    g.restore();
    return inside;
  }

  private drawLabel(g: CanvasRenderingContext2D, text: string, x: number, y: number, kind: Label['kind'], dpr: number) {
    g.lineWidth = 3 * dpr;
    g.strokeStyle = 'rgba(10, 5, 6, 0.9)';
    g.lineJoin = 'round';
    g.strokeText(text, x, y);
    g.fillStyle = kind === 'hero' ? '#ffd1d8' : kind === 'neighbour' ? NEIGHBOUR.label : kind === 'place' ? PHOS : kind === 'road' ? '#c9c2b8' : LABEL;
    g.fillText(text, x, y);
  }

  /** Heading `a` (radians, clockwise from screen-up). */
  private drawArrow(g: CanvasRenderingContext2D, x: number, y: number, a: number, dpr: number) {
    g.save();
    g.translate(x, y);
    g.rotate(a);
    const s = dpr;
    // view wedge
    const grad = g.createRadialGradient(0, 0, 0, 0, 0, 34 * s);
    grad.addColorStop(0, 'rgba(255, 107, 126, 0.35)');
    grad.addColorStop(1, 'rgba(255, 107, 126, 0)');
    g.fillStyle = grad;
    g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 34 * s, -Math.PI / 2 - 0.55, -Math.PI / 2 + 0.55); g.closePath(); g.fill();
    g.beginPath();
    g.moveTo(0, -8 * s); g.lineTo(5.5 * s, 6 * s); g.lineTo(0, 3 * s); g.lineTo(-5.5 * s, 6 * s); g.closePath();
    g.lineJoin = 'round';
    g.lineWidth = 2.5 * s;
    g.strokeStyle = '#ffffff';
    g.stroke();
    g.fillStyle = ACCENT;
    g.fill();
    g.restore();
  }

  private drawScale(g: CanvasRenderingContext2D, k: number, x: number, y: number, dpr: number, align: 'left' | 'right') {
    const target = 60 * dpr / k; // metres in ~60 CSS px
    const steps = [5, 10, 20, 25, 50, 100, 200, 250, 500, 1000];
    const m = steps.find((s) => s >= target * 0.6) ?? 1000;
    const len = m * k;
    const x0 = align === 'right' ? x - len : x;
    g.save();
    g.lineWidth = 3 * dpr;
    g.strokeStyle = 'rgba(10, 5, 6, 0.85)';
    g.beginPath(); g.moveTo(x0, y - 4 * dpr); g.lineTo(x0, y); g.lineTo(x0 + len, y); g.lineTo(x0 + len, y - 4 * dpr); g.stroke();
    g.lineWidth = 1.25 * dpr;
    g.strokeStyle = LABEL;
    g.stroke();
    g.font = `${Math.round(14 * dpr)}px ${FONT}`;
    g.textAlign = 'center';
    g.textBaseline = 'bottom';
    g.lineWidth = 3 * dpr;
    g.strokeStyle = 'rgba(10, 5, 6, 0.85)';
    g.strokeText(`${m} m`, x0 + len / 2, y - 2 * dpr);
    g.fillStyle = LABEL;
    g.fillText(`${m} m`, x0 + len / 2, y - 2 * dpr);
    g.restore();
  }

  // ---------------------------------------------------------------- full map

  private syncRotateButton() {
    this.rotBtn.innerHTML = `<span class="mmf-long">minimap: </span>${this.rotate ? 'follow' : 'north up'}`;
    this.rotBtn.classList.toggle('on', this.rotate);
  }

  private fit() {
    const e = this.aoi ?? this.ext;
    const k = Math.min((this.W - 40) / (e.x1 - e.x0), (this.H - 110) / (e.y1 - e.y0));
    this.view = { cx: (e.x0 + e.x1) / 2, cy: (e.y0 + e.y1) / 2 - 10 / Math.max(k, 0.1), k: clamp(k, FULL_MIN, FULL_MAX) };
    this.viewSet = true;
    this.fullDirty = this.dynDirty = true;
    this.scheduleFull();
  }

  private resizeFull() {
    const W = this.full.clientWidth || innerWidth, H = this.full.clientHeight || innerHeight;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    this.W = W; this.H = H;
    for (const c of [this.fStatic, this.fDyn]) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    this.fullDirty = this.dynDirty = true;
    this.scheduleFull();
  }

  private scheduleFull() {
    if (!this.fullOpen || this.fullRaf) return;
    this.fullRaf = requestAnimationFrame(() => { this.fullRaf = 0; this.renderFull(); });
  }

  /** world → full-map CSS pixels */
  private fx(x: number) { return (x - this.view.cx) * this.view.k + this.W / 2; }
  private fy(y: number) { return (this.view.cy - y) * this.view.k + this.H / 2; }
  private wx(sx: number) { return (sx - this.W / 2) / this.view.k + this.view.cx; }
  private wy(sy: number) { return this.view.cy - (sy - this.H / 2) / this.view.k; }

  /** Draw the full map now (static if dirty, then markers); also what the rAF schedules. */
  renderFull() {
    if (!this.fullOpen) return;
    const dpr = this.fStatic.width / Math.max(1, this.W);
    if (this.fullDirty && this.ready) {
      this.fullDirty = false;
      const t0 = performance.now();
      const g = this.fsx, { k } = this.view;
      const kd = k * dpr;
      const wx = this.wx(0), wy = this.wy(0);
      // zoomed out to the cache's resolution (or panning when vectors are slow): blit the cache
      const blit = this.cache && (kd <= this.cacheK * 1.05 || (this.drag?.moved && this.lastVectorMs > 12));
      if (blit && this.cache) {
        g.setTransform(1, 0, 0, 1, 0, 0);
        g.fillStyle = OUTSIDE;
        g.fillRect(0, 0, this.fStatic.width, this.fStatic.height);
        const s = kd / this.cacheK;
        g.imageSmoothingEnabled = true;
        g.imageSmoothingQuality = 'high';
        g.drawImage(this.cache, (this.ext.x0 - wx) * kd, (wy - this.ext.y1) * kd, this.cache.width * s, this.cache.height * s);
      } else {
        this.drawStatic(g, kd, wx, wy, this.fStatic.width, this.fStatic.height, dpr);
        this.lastVectorMs = performance.now() - t0;
      }
      this.drawFullLabels(g, dpr);
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      this.drawScale(g, k, this.W - 16, this.H - 40, 1, 'right');
      g.setTransform(1, 0, 0, 1, 0, 0);
      if (blit && this.drag?.moved) {
        clearTimeout(this.settleTimer);
        this.settleTimer = window.setTimeout(() => { this.fullDirty = true; this.scheduleFull(); }, 160);
      }
    }
    if (this.dynDirty) { this.dynDirty = false; this.drawFullDynamic(dpr); }
  }

  private drawFullLabels(g: CanvasRenderingContext2D, dpr: number) {
    const k = this.view.k, W = this.W, H = this.H;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    const boxes: number[] = [];
    const fits = (x0: number, y0: number, x1: number, y1: number) => {
      for (let i = 0; i < boxes.length; i += 4) if (x0 < boxes[i + 2] && x1 > boxes[i] && y0 < boxes[i + 3] && y1 > boxes[i + 1]) return false;
      boxes.push(x0, y0, x1, y1);
      return true;
    };
    for (const l of this.labels) {
      const x = this.fx(l.x), y = this.fy(l.y);
      if (x < -200 || x > W + 200 || y < 40 || y > H - 30) continue;
      let size = 16;
      if (l.kind === 'building') {
        if (k < 0.9 || (l.size ?? 0) * k < 34) continue;
        size = k > 3 ? 18 : 15;
      } else if (l.kind === 'hero' || l.kind === 'neighbour') size = k > 2 ? 19 : 16;
      else if (l.kind === 'road') { if (k < 1.1) continue; size = 15; }
      else size = 18;
      g.font = `${size}px ${FONT}`;
      const w = g.measureText(l.text).width, h = size * 0.8;
      if (l.kind === 'road') {
        const a = -(l.angle ?? 0);
        const ex = Math.abs(Math.cos(a)) * w / 2 + Math.abs(Math.sin(a)) * h / 2, ey = Math.abs(Math.sin(a)) * w / 2 + Math.abs(Math.cos(a)) * h / 2;
        if (!fits(x - ex, y - ey, x + ex, y + ey)) continue;
        g.save();
        g.translate(x, y);
        g.rotate(a);
        this.drawLabel(g, l.text, 0, 0, 'road', 1);
        g.restore();
        continue;
      }
      if (!fits(x - w / 2 - 3, y - h / 2 - 2, x + w / 2 + 3, y + h / 2 + 2)) continue;
      if (l.kind === 'place') {
        g.fillStyle = PHOS;
        g.save(); g.translate(x, y - h / 2 - 6); g.rotate(Math.PI / 4); g.fillRect(-3, -3, 6, 6); g.restore();
      }
      this.drawLabel(g, l.text, x, y, l.kind, 1);
    }
  }

  private drawFullDynamic(dpr: number) {
    const g = this.fdx;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, this.fDyn.width, this.fDyn.height);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const k = this.view.k;
    const outline = (h: Hit, colour: string, width: number, fill?: string) => {
      g.save();
      g.setTransform(k * dpr, 0, 0, -k * dpr, (this.W / 2 - this.view.cx * k) * dpr, (this.H / 2 + this.view.cy * k) * dpr);
      const p = new Path2D();
      for (const part of h.b.parts) { addRing(p, part.outer, true); for (const ho of part.holes) addRing(p, ho, false); }
      if (fill) { g.fillStyle = fill; g.fill(p); }
      g.strokeStyle = colour;
      g.lineWidth = width / k;
      g.lineJoin = 'round';
      g.stroke(p);
      g.restore();
    };
    if (this.selected) outline(this.selected, '#ffffff', 2.5, 'rgba(255, 107, 126, 0.25)');
    if (this.hover && this.hover !== this.selected) outline(this.hover, PHOS, 2, 'rgba(255, 255, 255, 0.08)');
    this.buses.drawFull(g, k, (x) => this.fx(x), (y) => this.fy(y), this.W, this.H, () => g.setTransform(k * dpr, 0, 0, -k * dpr, (this.W / 2 - this.view.cx * k) * dpr, (this.H / 2 + this.view.cy * k) * dpr));
    const trainAt = this.drawTrain(g, () => g.setTransform(k * dpr, 0, 0, -k * dpr, (this.W / 2 - this.view.cx * k) * dpr, (this.H / 2 + this.view.cy * k) * dpr),
      k * dpr, dpr, this.trainCars());
    if (trainAt) {
      g.font = `15px ${FONT}`;
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      this.drawLabel(g, 'freight train', this.fx(trainAt[0]), this.fy(trainAt[1]) - 14, 'building', 1);
    }
    this.drawn.fullCourse = this.course ? this.drawCourse(g, this.course, (x, y) => [this.fx(x), this.fy(y)], 1.25, this.W, this.H) : 0;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    if (this.players) {
      g.font = `15px ${FONT}`;
      for (const o of this.players.list()) {
        if (o.id === this.opts.selfId) continue;
        const x = this.fx(o.state.position.x), y = this.fy(-o.state.position.z);
        g.beginPath(); g.arc(x, y, 5, 0, Math.PI * 2);
        g.fillStyle = '#78d2ff'; g.fill();
        g.lineWidth = 1.5; g.strokeStyle = '#0b1a22'; g.stroke();
        if (o.name) { g.fillStyle = '#cfeeff'; g.fillText(o.name, x, y - 12); }
      }
    }
    const p = this.readPlayer();
    if (p) {
      this.drawArrow(g, this.fx(p.x), this.fy(p.y), p.arrow, 1.25);
      this.coords.textContent = `you  E ${p.x.toFixed(0)}  N ${p.y.toFixed(0)}  |  ${Math.round(((p.arrow * 180) / Math.PI + 360) % 360)}°`;
    }
  }

  private trackPlayerForFull() {
    const p = this.readPlayer();
    if (p) {
      const L = this.last;
      if (Math.abs(p.x - L.x) > 0.2 || Math.abs(p.y - L.y) > 0.2 || Math.abs(wrapAngle(p.arrow - L.arrow)) > 0.02) {
        L.x = p.x; L.y = p.y; L.arrow = p.arrow;
        this.dynDirty = true;
      }
    }
    this.buses.load();
    const moving = !!this.players || this.buses.live > 0 || !!this.trainCars()?.length || this.trainShown;
    if (moving && performance.now() - this.last.t > 100) { this.last.t = performance.now(); this.dynDirty = true; }
    if (this.dynDirty || this.fullDirty) this.scheduleFull();
  }

  private hitAt(x: number, y: number, only?: Hit): Hit | null {
    for (const h of only ? [only] : this.hits) {
      if (x < h.minX || x > h.maxX || y < h.minY || y > h.maxY) continue;
      for (const part of h.b.parts) {
        if (!pointInRing(x, y, part.outer)) continue;
        if (part.holes.some((ho) => pointInRing(x, y, ho))) continue;
        return h;
      }
    }
    return null;
  }

  private setHover(h: Hit | null, sx = 0, sy = 0) {
    if (h !== this.hover) { this.hover = h; this.dynDirty = true; this.scheduleFull(); }
    if (h) {
      this.tip.hidden = false;
      this.tip.textContent = h.b.name || 'unnamed building';
      this.tip.style.transform = `translate(${Math.round(sx + 14)}px, ${Math.round(sy + 12)}px)`;
    } else this.tip.hidden = true;
  }

  private select(h: Hit | null) {
    this.selected = h;
    this.dynDirty = true;
    this.scheduleFull();
    if (!h) { this.info.hidden = true; return; }
    const b = h.b;
    const top = Math.max(0, ...b.parts.map((p) => p.height));
    const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]!);
    this.info.innerHTML =
      `<b>${esc(b.name || 'Unnamed building')}</b>` +
      (h.hero ? '<span class="mmf-badge">hand-built</span>' : '') +
      `<small>${esc(b.type && b.type !== 'yes' ? b.type : 'building')} | ${top ? `${top.toFixed(0)} m tall | ` : ''}${Math.round(h.area).toLocaleString()} m² | ${esc(b.id)}</small>`;
    this.info.hidden = false;
  }

  private onFullClick(e: MouseEvent) {
    const btn = (e.target as HTMLElement).closest('button');
    if (!btn) return;
    const act = btn.dataset.act;
    if (act === 'close') this.closeFull();
    else if (act === 'fit') this.fit();
    else if (act === 'buses') this.buses.toggle();
    else if (act === 'rotate') this.setRotate(!this.rotate);
    else if (act === 'me') { const p = this.readPlayer(); if (p) this.setView(p.x, p.y, Math.max(this.view.k, 2)); }
  }

  private onDown(e: PointerEvent) {
    if (e.button !== 0) return;
    this.fDyn.setPointerCapture?.(e.pointerId);
    if (e.pointerType === 'touch') {
      this.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      // a second finger: pinch instead of drag (the drag ends without selecting)
      if (this.touches.size === 2) { this.pinch = this.spread(); this.drag = null; this.fullDirty = true; return; }
    }
    this.drag = { x: e.clientX, y: e.clientY, cx: this.view.cx, cy: this.view.cy, moved: false, id: e.pointerId };
  }

  private spread(): number {
    const [a, b] = [...this.touches.values()];
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
  }

  private onMove(e: PointerEvent) {
    const t = this.touches.get(e.pointerId);
    if (t) {
      t.x = e.clientX; t.y = e.clientY;
      if (this.touches.size === 2) {
        const p = this.spread(), [a, b] = [...this.touches.values()];
        if (this.pinch > 0 && p > 0) this.zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, p / this.pinch);
        this.pinch = p;
        return;
      }
    }
    const d = this.drag;
    if (d && d.id === e.pointerId) {
      const dx = e.clientX - d.x, dy = e.clientY - d.y;
      if (!d.moved && Math.hypot(dx, dy) < 4) return;
      d.moved = true;
      this.fDyn.style.cursor = 'grabbing';
      this.setHover(null);
      this.setView(d.cx - dx / this.view.k, d.cy + dy / this.view.k);
      return;
    }
    if (e.pointerType === 'touch') return; // no hover tooltip under a finger
    const r = this.fDyn.getBoundingClientRect();
    const sx = e.clientX - r.left, sy = e.clientY - r.top;
    this.setHover(this.hitAt(this.wx(sx), this.wy(sy)), sx, sy);
  }

  private onUp(e: PointerEvent) {
    if (this.touches.delete(e.pointerId) && this.touches.size) { this.pinch = 0; return; }
    const d = this.drag;
    if (!d || d.id !== e.pointerId) return;
    this.drag = null;
    this.fDyn.style.cursor = '';
    if (!d.moved) {
      const r = this.fDyn.getBoundingClientRect();
      this.select(this.hitAt(this.wx(e.clientX - r.left), this.wy(e.clientY - r.top)));
    } else { this.fullDirty = true; this.scheduleFull(); }
  }

  private onWheel(e: WheelEvent) {
    e.preventDefault();
    const f = Math.exp(-clamp(e.deltaY * (e.deltaMode === 1 ? 33 : 1), -300, 300) * 0.0015);
    this.zoomAt(e.clientX, e.clientY, f);
  }

  private zoomAt(clientX: number, clientY: number, f: number) {
    const r = this.fDyn.getBoundingClientRect();
    this.zoomScreen(clientX - r.left, clientY - r.top, f);
  }

  /** Zoom by f about a point in full-map CSS pixels. */
  private zoomScreen(sx: number, sy: number, f: number) {
    const wx = this.wx(sx), wy = this.wy(sy);
    const k = clamp(this.view.k * f, FULL_MIN, FULL_MAX);
    // keep the world point under the cursor fixed
    this.setView(wx - (sx - this.W / 2) / k, wy + (sy - this.H / 2) / k, k);
  }

  private onKey(e: KeyboardEvent) {
    if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target as HTMLElement | null;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
    if (e.code === 'KeyM') { this.toggleFull(); return; }
    if (e.code === 'Escape' && this.fullOpen) { this.closeFull(false); return; }
    const dir = e.code === 'Equal' || e.code === 'NumpadAdd' ? 1 : e.code === 'Minus' || e.code === 'NumpadSubtract' ? -1 : 0;
    if (!dir) return;
    if (this.fullOpen) { this.zoomScreen(this.W / 2, this.H / 2, dir > 0 ? 1.5 : 1 / 1.5); return; }
    const i = MINI_ZOOMS.indexOf(this.zoom);
    this.setZoom(MINI_ZOOMS[clamp((i < 0 ? 2 : i) + dir, 0, MINI_ZOOMS.length - 1)]);
  }

  private on(t: EventTarget, name: string, f: EventListener, o?: AddEventListenerOptions) {
    t.addEventListener(name, f, o);
    this.listeners.push([t, name, f]);
  }
}

/**
 * Install the minimap on the app (window.cmusim). Data defaults to loadAll() (already resolved once the app is up).
 * Sets app.minimap.
 */
export async function installMinimap(app: object, opts: MinimapOptions = {}): Promise<Minimap> {
  const a = app as MinimapApp;
  if (a.minimap instanceof Minimap) return a.minimap;
  const data = opts.data ?? ((await loadAll()) as MinimapData);
  const m = new Minimap(a, data, opts);
  a.minimap = m;
  return m;
}

/** Same as `new Minimap(app, data, opts)`, for callers that already hold the data. */
export function createMinimap(app: object, data: MinimapData, opts: MinimapOptions = {}): Minimap {
  return new Minimap(app as MinimapApp, data, opts);
}
