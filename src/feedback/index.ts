import { panels } from '../ui/panels';
import * as THREE from 'three';
import { loadAll, type LoadedData } from '../data';
import { FeedbackLayer } from './highlight';
import { Picker, type PickResult } from './pick';
import { FeedbackStore } from './store';
import { CommentBox, ListPanel, Toast } from './ui';
import type { CameraPose, FeedbackTag, XYZ } from './types';

/**
 * Feedback tagging tool. While walking: aim at anything that looks wrong and press G (or middle-click),
 * type a comment, Enter saves (Esc cancels). L opens the tag list (review, edit, delete, go there, download).
 * Tags persist in localStorage and, through the dev server (scripts/vite-feedback.mjs), in
 * data/feedback/feedback.jsonl of the main checkout; tools/skills/triage-feedback/SKILL.md reads them.
 *
 * Wiring (src/main.ts, after `window.cmusim = api`):   installFeedback(api);
 * Idle cost: two window listeners (keydown, mousedown). No per-frame hook, no scene content until the first
 * pin, and the three highlight/marker programs are compiled only then.
 */

/** What the tool needs from the app; window.cmusim (the `api` object in src/main.ts) has all of it. */
export interface FeedbackApp {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  terrain: { heightAt(x: number, y: number): number; ground?: { classAt(x: number, y: number): string } };
  player: {
    feet: THREE.Vector3;
    fly: boolean;
    collider?: unknown;
    controls: THREE.EventDispatcher<{ lock: object; unlock: object }> & { isLocked: boolean; lock(): void; unlock(): void };
    spawn(x: number, y: number, heading?: number): void;
  };
  pipeline?: { quality?: string; render?: () => void };
  env?: { time: Date; weather?: string; live?: boolean };
  [k: string]: unknown;
}

export interface FeedbackOptions {
  /** world data (default: the app's loadAll() promise, already resolved by the time the app is up) */
  data?: LoadedData;
  /** keys (KeyboardEvent.code) */
  pinKey?: string;
  listKey?: string;
}

const EYE = 1.65;
const MARKERS_KEY = 'cmusim:feedback:markers';
const deg = THREE.MathUtils.radToDeg;
const r2 = (v: number) => Math.round(v * 100) / 100;
const r3 = (v: number) => Math.round(v * 1000) / 1000;
const xyz = (v: THREE.Vector3, f = r3): XYZ => [f(v.x), f(v.y), f(v.z)];
const toLocal = (v: THREE.Vector3, f = r3): XYZ => [f(v.x), f(-v.z), f(v.y)];

export class FeedbackTool {
  readonly store = new FeedbackStore();
  readonly layer: FeedbackLayer;
  readonly box = new CommentBox();
  readonly list: ListPanel;
  private readonly toast = new Toast();
  private picker: Picker | null = null;
  private data: LoadedData | null = null;
  private readonly dataP: Promise<LoadedData>;
  private busy = false;
  private wasLocked = false;
  private markersAlways = false;
  /** the last pick (probes read it) */
  last: PickResult | null = null;
  private readonly onKey: (e: KeyboardEvent) => void;
  private readonly onMouse: (e: MouseEvent) => void;
  private readonly onUnlock: () => void;

  constructor(private readonly app: FeedbackApp, opts: FeedbackOptions = {}) {
    this.layer = new FeedbackLayer(app.scene, app.renderer, app.camera);
    this.dataP = opts.data ? Promise.resolve(opts.data) : loadAll();
    this.dataP.then((d) => { this.data = d; }).catch(() => {});
    try { this.markersAlways = localStorage.getItem(MARKERS_KEY) === '1'; } catch { /* default off */ }
    this.list = new ListPanel({
      go: (t) => this.goTo(t),
      select: (t) => this.showTag(t),
      edit: (t, c) => { void this.store.save({ ...t, comment: c, updated: new Date().toISOString() }); },
      remove: (t) => { this.layer.clear(); void this.store.remove(t.id); },
      download: () => this.store.download(),
      markersAlways: (on) => {
        if (on !== undefined) {
          this.markersAlways = on;
          try { localStorage.setItem(MARKERS_KEY, on ? '1' : '0'); } catch { /* per-session only */ }
          this.syncMarkers();
        }
        return this.markersAlways;
      },
      close: () => this.closeList(),
    });
    this.store.onChange(() => { this.syncMarkers(); this.list.render(this.store.tags, this.statusLine()); });

    const pinCode = opts.pinKey ?? 'KeyG', listCode = opts.listKey ?? 'KeyL';
    this.onKey = (e) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      const t = e.target as HTMLElement | null;
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      if (e.code === pinCode) { e.preventDefault(); void this.pin(); }
      else if (e.code === listCode) { e.preventDefault(); this.toggleList(); }
    };
    this.onMouse = (e) => {
      if (e.button !== 1) return;
      const canvas = app.renderer.domElement;
      if (document.pointerLockElement) { e.preventDefault(); void this.pin(); return; }
      if (e.target !== canvas) return;
      e.preventDefault();
      const r = canvas.getBoundingClientRect();
      void this.pin(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1));
    };
    // the app shows its pause screen on unlock; keep it hidden while our UI has the pointer
    this.onUnlock = () => { if (this.box.open || this.list.open) this.pauseScreen(false); };
    addEventListener('keydown', this.onKey);
    addEventListener('mousedown', this.onMouse);
    app.player.controls.addEventListener('unlock', this.onUnlock);
    void this.store.load();
  }

  get tags(): FeedbackTag[] { return this.store.tags; }

  /** the world data the picker identifies against (probes use it to choose targets) */
  world(): Promise<LoadedData> { return this.dataP; }

  private statusLine() {
    const s = this.store;
    const where = s.serverOk ? `saved to ${s.file ?? 'data/feedback/feedback.jsonl'}` : s.serverOk === false ? 'no dev server: tags are in this browser only (Download to export)' : 'connecting to dev server…';
    return `${s.tags.length} tag${s.tags.length === 1 ? '' : 's'} · ${where}`;
  }

  private pauseScreen(show: boolean) {
    const o = document.getElementById('overlay');
    if (o && !o.classList.contains('booting')) o.hidden = !show;
  }

  private releasePointer() {
    this.wasLocked = this.wasLocked || this.app.player.controls.isLocked;
    panels.set('feedback', true); // before the unlock event, so main.ts doesn't show the pause screen
    if (this.app.player.controls.isLocked) this.app.player.controls.unlock();
    this.pauseScreen(false);
  }

  /** back to walking: re-lock the pointer when this came from a key press (user activation), else the pause screen */
  private restorePointer(canLock: boolean) {
    if (this.box.open || this.list.open) return;
    panels.set('feedback', false);
    const was = this.wasLocked;
    this.wasLocked = false;
    if (!was) return;
    if (canLock) {
      const controls = this.app.player.controls;
      // requestPointerLock may refuse (no user activation left): then show the pause screen, which re-locks on click
      const onRefused = () => this.pauseScreen(true);
      document.addEventListener('pointerlockerror', onRefused, { once: true });
      try { controls.lock(); } catch { onRefused(); }
      setTimeout(() => {
        document.removeEventListener('pointerlockerror', onRefused);
        if (!controls.isLocked && !this.box.open && !this.list.open) onRefused();
      }, 600);
    } else this.pauseScreen(true);
  }

  /** Identify what is under the crosshair (or `ndc`) without any UI. */
  async identify(ndc?: THREE.Vector2): Promise<PickResult> {
    const data = this.data ?? (await this.dataP);
    this.picker ??= new Picker({ scene: this.app.scene, terrain: this.app.terrain, player: this.app.player, data });
    const res = this.picker.pick(this.app.camera, ndc);
    this.last = res;
    return res;
  }

  /**
   * Pin what is under the crosshair: highlight it, capture a thumbnail, ask for a comment, save.
   * Resolves to the saved tag, or null when cancelled.
   */
  async pin(ndc?: THREE.Vector2): Promise<FeedbackTag | null> {
    if (this.busy) return null;
    this.busy = true;
    try {
      const res = await this.identify(ndc);
      this.layer.show(res.overlays, res.box);
      const thumbnail = this.capture();
      const camera = this.pose();
      this.releasePointer();
      const comment = await this.box.ask(res.identity);
      if (comment === null) {
        this.layer.clear();
        this.restorePointer(false);
        return null;
      }
      const tag = this.makeTag(res, comment, camera, thumbnail);
      const ok = await this.store.save(tag);
      this.toast.show(ok ? `Tag saved · ${res.identity.label}` : 'Saved in this browser only (no dev server) · L → Download');
      if (!this.list.open) this.layer.clear();
      this.restorePointer(true);
      return tag;
    } finally {
      this.busy = false;
    }
  }

  /** scripted: submit / cancel the open comment box */
  submit(comment: string) { this.box.submit(comment); }
  cancel() { this.box.cancel(); }

  private capture(): string | null {
    try {
      const { renderer, scene, camera } = this.app;
      if (this.app.pipeline?.render) this.app.pipeline.render(); else renderer.render(scene, camera);
      const src = renderer.domElement;
      const w = 320, h = Math.max(1, Math.round((320 * src.height) / Math.max(1, src.width)));
      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      c.getContext('2d')!.drawImage(src, 0, 0, w, h);
      return c.toDataURL('image/jpeg', 0.72);
    } catch {
      return null;
    }
  }

  private pose(): CameraPose {
    const cam = this.app.camera, p = this.app.player;
    cam.updateMatrixWorld();
    const pos = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld);
    const e = new THREE.Euler().setFromQuaternion(cam.getWorldQuaternion(new THREE.Quaternion()), 'YXZ');
    const heading = ((-deg(e.y) % 360) + 360) % 360;
    const ground = this.app.terrain.heightAt(p.feet.x, -p.feet.z);
    return {
      local: toLocal(pos), three: xyz(pos), heading: r2(heading), pitch: r2(deg(e.x)), fov: cam.fov,
      fly: p.fly, alt: p.fly ? r2(p.feet.y - ground) : null,
    };
  }

  private simClock() {
    const env = this.app.env;
    const t = env?.time ?? new Date();
    const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
      timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    }).formatToParts(t).map((x) => [x.type, x.value]));
    return { time: `${parts.hour}:${parts.minute}`, date: `${parts.year}-${parts.month}-${parts.day}`, weather: env?.weather ?? 'clear', live: !!env?.live };
  }

  private makeTag(res: PickResult, comment: string, camera: CameraPose, thumbnail: string | null): FeedbackTag {
    const now = new Date();
    const sim = this.simClock();
    const quality = String(this.app.pipeline?.quality ?? new URLSearchParams(location.search).get('quality') ?? '');
    const feet = this.app.player.feet;
    const q = new URLSearchParams(location.search);
    for (const k of ['place', 'x', 'y', 'heading', 'pitch', 'alt', 'fly', 'time', 'date', 'weather', 'quality', 'live', 'bench']) q.delete(k);
    q.set('x', r2(feet.x).toString());
    q.set('y', r2(-feet.z).toString());
    q.set('heading', camera.heading.toString());
    q.set('pitch', camera.pitch.toString());
    if (camera.alt != null) q.set('alt', camera.alt.toString());
    q.set('time', sim.time);
    q.set('date', sim.date);
    q.set('weather', sim.weather);
    if (quality) q.set('quality', quality);
    const elevOffset = this.data?.meta.elevOffset ?? 0;
    const box = res.box ? (() => {
      const a = toLocal(res.box!.min), b = toLocal(res.box!.max);
      return { min: [a[0], Math.min(a[1], b[1]), a[2]] as XYZ, max: [b[0], Math.max(a[1], b[1]), b[2]] as XYZ };
    })() : null;
    const id = `fb-${now.toISOString().slice(0, 19).replace(/[-:T]/g, '').replace(/^(\d{8})/, '$1-')}-${Math.random().toString(36).slice(2, 6)}`;
    return {
      id, time: now.toISOString(), comment,
      pick: res.identity,
      position: res.point ? { three: xyz(res.point), local: toLocal(res.point), elevNAVD88: r2(res.point.y + elevOffset), distance: r2(res.distance) } : null,
      box, camera,
      url: `${location.origin}${location.pathname}?${q.toString()}`,
      quality, sim, thumbnail,
      app: { viewport: [innerWidth, innerHeight], userAgent: navigator.userAgent, build: import.meta.env.MODE },
    };
  }

  // ------------------------------------------------------------------ list panel, markers
  toggleList() { if (this.list.open) this.closeList(); else this.openList(); }

  openList() {
    if (this.box.open) return;
    this.releasePointer();
    this.list.show(this.store.tags, this.statusLine());
    this.syncMarkers();
  }

  closeList() {
    this.list.hide();
    this.layer.clear();
    this.syncMarkers();
    this.restorePointer(true);
  }

  private syncMarkers() {
    const pts = this.store.tags.filter((t) => t.position).map((t) => new THREE.Vector3(...t.position!.three));
    this.layer.setMarkers(pts, this.markersAlways || this.list.open);
  }

  private showTag(t: FeedbackTag | null) {
    if (!t?.box) { this.layer.clear(); return; }
    const { min, max } = t.box;
    this.layer.show([], new THREE.Box3(new THREE.Vector3(min[0], min[2], -max[1]), new THREE.Vector3(max[0], max[2], -min[1])));
  }

  /** stand where the tag was made (same pose as its reproduce URL) */
  goTo(t: FeedbackTag) {
    const c = t.camera, p = this.app.player;
    p.spawn(c.local[0], c.local[1], c.heading);
    p.fly = c.fly;
    p.feet.y = c.three[1] - EYE;
    this.app.camera.rotation.set(THREE.MathUtils.degToRad(c.pitch), THREE.MathUtils.degToRad(-c.heading), 0, 'YXZ');
    this.showTag(t);
  }

  dispose() {
    removeEventListener('keydown', this.onKey);
    removeEventListener('mousedown', this.onMouse);
    this.app.player.controls.removeEventListener('unlock', this.onUnlock);
    this.layer.clear();
    this.layer.group.removeFromParent();
  }
}

/**
 * Install the feedback tool on the running app and expose it as `app.feedback` (so `window.cmusim.feedback`).
 * Call once, after the app object exists (it needs scene, camera, renderer, terrain, player; pipeline and env
 * are optional). Safe to call again (returns the existing tool).
 */
export function installFeedback(app: object, opts: FeedbackOptions = {}): FeedbackTool {
  const a = app as FeedbackApp;
  const existing = a.feedback as FeedbackTool | undefined;
  if (existing instanceof FeedbackTool) return existing;
  const tool = new FeedbackTool(a, opts);
  a.feedback = tool;
  return tool;
}
