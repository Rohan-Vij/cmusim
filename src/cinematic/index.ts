import * as THREE from 'three';
import shotsJson from '../../scripts/cinematic/shots.json';
import { registerActor, useRealAvatar, type ActorFactory } from './actors';
import { Director, type AppApi } from './director';
import { fencePainterFactory, paintFenceFinished, sprayerFactory, type FenceLike } from './fence';
import { loadFonts } from './overlay';
import { PreviewBar } from './preview';
import type { ShotListJson } from './shots';
import { locate } from './timeline';

/**
 * Cinematic mode (?cinematic): the launch-video camera system. Its own chunk; src/main.ts loads it only with
 * the flag:
 *
 *   if (params.has('cinematic')) void import('./cinematic').then((m) => m.installCinematic(api));
 *
 * It takes over the render loop (renderer.setAnimationLoop) and drives the app from the shot list
 * (scripts/cinematic/shots.json, bundled; ?shots=<url> fetches another). Two modes:
 *   preview  ?cinematic[&shot=N|id][&cut=vertical][&t=seconds][&paused]: plays in real time, scrub with keys and
 *            the bar (see docs/CINEMATIC.md). Quality is whatever the page loaded with (?quality=).
 *   capture  scripts/cinematic/capture.mjs calls begin() / captureFrame(i) / end(): no loop, frame i is rendered
 *            at t = i / fps exactly after hero streaming settles, composited with the overlay and returned.
 * Exiting the mode is a reload without ?cinematic (the app's own loop closure can't be restored).
 */
export interface CaptureOptions {
  cut?: string;
  /** output size multiplier (0.25 for a quick test at 480 × 270) */
  scale?: number;
  /** supersampling factor: the frame renders at ssaa × the output size and is downsampled */
  ssaa?: number;
  quality?: string;
  /** a shot list to use instead of the bundled one (the capture script passes the file on disk) */
  json?: ShotListJson;
}

export interface CaptureInfo {
  cut: string;
  frames: number;
  fps: number;
  width: number;
  height: number;
  duration: number;
  quality: string;
  renderSize: [number, number];
  /** per cut entry: its place on the timeline and the shot-local time it starts at (`from`, the trim) */
  shots: { id: string; start: number; dur: number; from: number; placeholder: string | null }[];
  warnings: string[];
}

const HIDE_KEEP = new Set(['scene', 'cinematic-bar', 'cinematic-overlay']);

export class Cinematic {
  readonly director: Director;
  mode: 'preview' | 'capture' = 'preview';
  t = 0;
  playing = true;
  free = false;
  loop = true;
  private bar: PreviewBar | null = null;
  private readonly overlay = document.createElement('canvas');
  private readonly octx: CanvasRenderingContext2D;
  private readonly out = document.createElement('canvas');
  private readonly cctx: CanvasRenderingContext2D;
  private frameW = 0;
  private frameH = 0;
  private lastCaptured = -2;
  private lastShotId = '';
  private hiddenEls = new Map<HTMLElement, HTMLElement['hidden']>();
  private hudAt = 0;
  private last = 0;

  constructor(readonly api: AppApi, json: ShotListJson, private readonly params: URLSearchParams) {
    this.director = new Director(api);
    this.director.load(json, params.get('cut') ?? 'main');
    this.octx = this.overlay.getContext('2d')!;
    this.cctx = this.out.getContext('2d')!;
    this.overlay.id = 'cinematic-overlay';
    Object.assign(this.overlay.style, { position: 'fixed', pointerEvents: 'none', zIndex: '35' });
    document.body.appendChild(this.overlay);
  }

  // ------------------------------------------------------------------ layout

  /**
   * Fit the output aspect into the window (preview) or size the canvas to the exact output (capture). The
   * canvas's device size is css × devicePixelRatio; capture asks for ssaa × output in device pixels.
   */
  layout(w?: number, h?: number, ssaa = 1) {
    const cut = this.director.cut;
    const renderer = this.api.renderer, canvas = renderer.domElement;
    const pipe = this.api.pipeline as { resize(w: number, h: number): void; override(o: Record<string, unknown>): unknown };
    let cssW: number, cssH: number, left = 0, top = 0;
    if (w && h) {
      const dpr = devicePixelRatio || 1;
      pipe.override({ pixelRatio: dpr });
      cssW = (w * ssaa) / dpr; cssH = (h * ssaa) / dpr;
      this.frameW = w; this.frameH = h;
    } else {
      const aspect = cut.width / cut.height;
      cssW = innerWidth; cssH = innerWidth / aspect;
      if (cssH > innerHeight) { cssH = innerHeight; cssW = innerHeight * aspect; }
      cssW = Math.floor(cssW); cssH = Math.floor(cssH);
      left = Math.floor((innerWidth - cssW) / 2); top = Math.floor((innerHeight - cssH) / 2);
      this.frameW = cssW; this.frameH = cssH;
    }
    pipe.resize(cssW, cssH);
    Object.assign(canvas.style, { position: 'fixed', left: `${left}px`, top: `${top}px` });
    this.api.camera.aspect = cut.width / cut.height;
    this.api.camera.updateProjectionMatrix();
    const ow = Math.round(this.frameW * (w ? 1 : devicePixelRatio || 1)), oh = Math.round(this.frameH * (w ? 1 : devicePixelRatio || 1));
    this.overlay.width = ow; this.overlay.height = oh;
    Object.assign(this.overlay.style, { left: `${left}px`, top: `${top}px`, width: `${cssW}px`, height: `${cssH}px` });
    this.overlay.hidden = !!w;
    document.body.style.background = '#000';
  }

  /** hide every page element but the canvas and our own (HUD, crosshair, panels, D1's minimap …) */
  hideUi() {
    for (const el of Array.from(document.body.children) as HTMLElement[]) {
      if (HIDE_KEEP.has(el.id) || el.tagName === 'SCRIPT') continue;
      if (!this.hiddenEls.has(el)) this.hiddenEls.set(el, el.hidden);
      el.hidden = true;
      if (el.style.display !== 'none' && getComputedStyle(el).display !== 'none') el.style.setProperty('display', 'none', 'important');
    }
  }

  // ------------------------------------------------------------------ preview

  startPreview() {
    this.mode = 'preview';
    this.bar = new PreviewBar((t) => { this.t = t; });
    this.bar.setCut(this.director.cut);
    const p = this.params;
    const shot = p.get('shot');
    if (shot) this.seekShot(/^\d+$/.test(shot) ? Number(shot) - 1 : this.director.cut.entries.findIndex((e) => e.shot.id === shot));
    if (p.has('t')) this.t = Number(p.get('t')) || 0;
    if (p.has('paused')) this.playing = false;
    this.layout();
    addEventListener('resize', () => { if (this.mode === 'preview') this.layout(); });
    addEventListener('keydown', (e) => this.key(e));
    this.api.renderer.domElement.addEventListener('click', () => {
      if (this.free) (this.api.player as { controls?: { lock(): void } } | undefined)?.controls?.lock();
    });
    this.hideUi();
    setInterval(() => { if (this.mode === 'preview') this.hideUi(); }, 1000);
    void loadFonts();
    this.last = performance.now();
    this.api.renderer.setAnimationLoop((now) => this.previewFrame(now));
  }

  private previewFrame(now: number) {
    const realDt = Math.min(0.1, Math.max(0, (now - this.last) / 1000));
    this.last = now;
    const d = this.director, dur = d.cut.duration;
    if (this.playing) {
      this.t += realDt;
      if (this.t >= dur) { if (this.loop) this.t = 0; else { this.t = dur - 1e-6; this.playing = false; } }
    }
    const dt = 1 / d.cut.fps;
    if (this.free) {
      const pl = this.api.player as { update(dt: number): void } | undefined;
      d.apply(this.t, dt);
      pl?.update(realDt);
    } else d.apply(this.t, dt);
    d.tick(this.t, dt);
    d.render();
    const ctx = this.octx;
    ctx.clearRect(0, 0, this.overlay.width, this.overlay.height);
    d.drawOverlay(ctx, this.overlay.width, this.overlay.height, this.t);
    if (now >= this.hudAt) {
      this.hudAt = now + 100;
      const i = d.info(this.t);
      const n = d.cut.entries.length;
      const clock = new Date(i.simMs).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour12: false });
      const frame = Math.floor(this.t * d.cut.fps);
      this.bar?.update(this.t, `${d.cut.name} ${d.cut.width}×${d.cut.height} @ ${d.cut.fps} | shot ${i.index + 1}/${n} ${i.shot.id} ` +
        `${i.local.toFixed(2)} / ${i.shot.duration.toFixed(1)} s | frame ${frame}/${d.cut.frames} | ${this.t.toFixed(2)} / ${d.cut.duration.toFixed(1)} s | ` +
        `${clock} ${i.shot.weather}${this.playing ? '' : ' | paused'}${this.free ? ' | FREE CAMERA' : ''}` +
        `${i.shot.placeholder ? ` | placeholder: ${i.shot.placeholder}` : ''}`);
    }
  }

  private key(e: KeyboardEvent) {
    if (this.mode !== 'preview') return;
    const d = this.director, fps = d.cut.fps;
    const step = e.shiftKey ? 1 : 1 / fps;
    const cur = locate(d.cut, this.t).index;
    switch (e.code) {
      case 'Space': this.playing = !this.playing; break;
      case 'ArrowRight': this.playing = false; this.t = Math.min(d.cut.duration - 1e-6, this.t + step); break;
      case 'ArrowLeft': this.playing = false; this.t = Math.max(0, this.t - step); break;
      case 'PageDown': case 'BracketRight': this.seekShot(cur + 1); break;
      case 'PageUp': case 'BracketLeft': this.seekShot(this.t - d.cut.entries[cur].start > 0.5 ? cur : cur - 1); break;
      case 'Home': this.seekShot(cur); break;
      case 'End': { const en = d.cut.entries[cur]; this.t = en.start + en.dur - 1 / fps; this.playing = false; break; }
      case 'KeyX': d.letterbox = !d.letterbox; break;
      case 'KeyO': d.guides = !d.guides; break;
      case 'KeyH': if (this.bar) this.bar.hidden = !this.bar.hidden; break;
      case 'KeyC': this.setFree(!this.free); break;
      case 'KeyK': {
        const k = d.keyframeHere();
        const s = `{ "t": ${locate(d.cut, this.t).local.toFixed(2)}, "pos": [${k.pos.join(', ')}], "look": [${k.look.join(', ')}], "fov": ${k.fov} }`;
        console.log('[cinematic] keyframe', s);
        void navigator.clipboard?.writeText(s).catch(() => {});
        break;
      }
      default:
        if (/^Digit[1-9]$/.test(e.code)) this.seekShot(Number(e.code.slice(5)) - 1);
        else return;
    }
    e.preventDefault();
    e.stopImmediatePropagation();
  }

  private setFree(on: boolean) {
    this.free = on;
    this.director.freeCamera = on;
    const pl = this.api.player as { feet?: THREE.Vector3; fly?: boolean; controls?: { unlock(): void } } | undefined;
    const cam = this.api.camera;
    if (on && pl?.feet) {
      this.playing = false;
      pl.feet.set(cam.position.x, cam.position.y - 1.65, cam.position.z);
      pl.fly = true;
      const e = new THREE.Euler().setFromQuaternion(cam.quaternion, 'YXZ');
      cam.rotation.set(e.x, e.y, 0, 'YXZ');
    } else pl?.controls?.unlock();
  }

  seekShot(i: number) {
    const es = this.director.cut.entries;
    const e = es[Math.min(Math.max(i, 0), es.length - 1)];
    this.t = e.start;
  }

  // ------------------------------------------------------------------ capture (scripts/cinematic/capture.mjs)

  async begin(o: CaptureOptions = {}): Promise<CaptureInfo> {
    this.mode = 'capture';
    this.api.renderer.setAnimationLoop(null);
    this.bar?.dispose();
    this.bar = null;
    this.hideUi();
    const d = this.director;
    if (o.json) d.load(o.json, o.cut ?? 'main');
    else d.setCut(o.cut ?? d.cut.name);
    // 'cinema' is a tier over ultra (src/render/cinema.ts): pipe.tier names it, and the capture averages its sub-frames
    const pipe = this.api.pipeline as { quality: string; tier?: string; accumulate?: boolean; setQuality(q: string): Promise<void> };
    if (o.quality && (pipe.tier ?? pipe.quality) !== o.quality) await pipe.setQuality(o.quality);
    pipe.accumulate = true;
    const scale = o.scale ?? 1, ssaa = o.ssaa ?? 1;
    const w = Math.round(d.cut.width * scale), h = Math.round(d.cut.height * scale);
    this.layout(w, h, ssaa);
    this.out.width = w; this.out.height = h;
    d.exact = true;
    d.letterbox = true;
    d.guides = false;
    await loadFonts();
    this.lastCaptured = -2;
    const c = this.api.renderer.domElement;
    return {
      cut: d.cut.name, frames: d.cut.frames, fps: d.cut.fps, width: w, height: h, duration: d.cut.duration, quality: pipe.tier ?? pipe.quality,
      renderSize: [c.width, c.height],
      shots: d.cut.entries.map((e) => ({ id: e.shot.id, start: e.start, dur: e.dur, from: e.from, placeholder: e.shot.placeholder })),
      warnings: d.list.warnings,
    };
  }

  /** render the frame at cut time t (after streaming settles), composite the overlay, return a data URL */
  async captureAt(t: number, frameIndex: number, type = 'image/png', quality?: number): Promise<string> {
    const d = this.director;
    await d.settle(t);
    const shotId = locate(d.cut, t).entry.shot.id;
    // a cut or a seek: one throw-away frame first (shadow atlas, lamp pool, streamed LODs at their final state)
    if (frameIndex !== this.lastCaptured + 1 || shotId !== this.lastShotId) {
      d.frame(t);
      await d.settle(t);
    }
    this.lastCaptured = frameIndex;
    this.lastShotId = shotId;
    d.frame(t);
    // same task as the render: the WebGL drawing buffer is still intact
    const ctx = this.cctx, w = this.out.width, h = this.out.height;
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(this.api.renderer.domElement, 0, 0, w, h);
    d.drawOverlay(ctx, w, h, t);
    return this.out.toDataURL(type, quality);
  }

  captureFrame(i: number, type = 'image/png', quality?: number): Promise<string> {
    return this.captureAt(i / this.director.cut.fps, i, type, quality);
  }

  /** a still of a shot at a fraction u of it (0..1), for screenshots */
  still(shotId: string, u = 0.5, type = 'image/png'): Promise<string> {
    const e = this.director.cut.entries.find((x) => x.shot.id === shotId);
    if (!e) throw new Error(`shot "${shotId}" is not in cut "${this.director.cut.name}"`);
    return this.captureAt(e.start + Math.min(Math.max(u, 0), 0.999) * e.dur, -10, type);
  }

  /** a feature's real actor replaces the placeholder (kind 'buggy', 'fence', 'avatar', …) */
  registerActor(kind: string, factory: ActorFactory) {
    registerActor(kind, factory);
  }
}

/**
 * Install cinematic mode on the app (window.cmusim). Returns the controller, also at cmusim.cinematic.
 * `opts.capture` skips the preview loop (the capture script calls begin()).
 */
export async function installCinematic(app: unknown, opts: { capture?: boolean; params?: URLSearchParams } = {}): Promise<Cinematic> {
  const api = app as AppApi & Record<string, unknown>;
  const params = opts.params ?? new URLSearchParams(location.search);
  let json = shotsJson as unknown as ShotListJson;
  const url = params.get('shots');
  if (url) json = await (await fetch(url)).json();
  await useRealAvatar();
  // real actors other features registered on the app before the cinematic loaded (src/app/play.ts: buggy, fence)
  const extra = (api.cinematicActors ?? {}) as Record<string, ActorFactory>;
  for (const [kind, factory] of Object.entries(extra)) registerActor(kind, factory);
  // the real Fence takes a fresh coat as the painter walks along it (src/cinematic/fence.ts); every other shot sees it finished
  const fence = api.fence as FenceLike | undefined;
  if (fence?.atlas && fence.layout) {
    registerActor('fence', fencePainterFactory(fence));
    registerActor('sprayer', sprayerFactory(fence));
    paintFenceFinished(fence);
  }
  // let src/main.ts finish starting its own loop first, so ours replaces it (not the other way round)
  await new Promise((r) => requestAnimationFrame(() => r(null)));
  const cine = new Cinematic(api, json, params);
  api.cinematic = cine;
  for (const w of cine.director.list.warnings) console.warn('[cinematic]', w);
  if (!opts.capture && !params.has('capture')) cine.startPreview();
  return cine;
}

export type { ShotListJson };
