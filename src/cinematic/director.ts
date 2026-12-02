import * as THREE from 'three';
import { envUniforms, syncEnvUniforms } from '../env';
import { seasonAt, seasonUniforms } from '../landscape/season';
import { heroManager } from '../models';
import { createActor, type ActorInstance } from './actors';
import { activeChain, DofPass } from './dof';
import { drawOverlay, type OverlayState } from './overlay';
import type { Vec3 } from './path';
import { resolveShotList, type Resolver, type Shot, type ShotList, type ShotListJson } from './shots';
import { nyTime, sunTimes } from './sun';
import { actorPose, buildCut, cameraAt, fadeAt, locate, simTimeAt, type Cut, type Located } from './timeline';

/**
 * The director: applies the shot list to the running app as a pure function of cut time, and renders frames.
 *
 * Determinism: a frame at cut time t sets the camera, the sim clock (sunrise / sunset sweeps), weather,
 * season uniforms, actors, the atmosphere's gust clock, the cloud drift, the pipeline clock and the shader
 * time from t alone, then runs the same per-frame steps as src/main.ts's render loop (atmosphere → env uniforms
 * → landscape → hero streaming → pipeline update → render). Nothing reads the wall clock, so frame N renders
 * the same whether it is the first frame of a session or the thousandth, in a preview or in a capture.
 * Hero LOD streaming is asynchronous: settle() waits until no stream-in is pending before a captured frame.
 *
 * Private fields of Atmosphere and RenderPipeline are written duck-typed (simMs, elapsed, skyClock, time);
 * if they are ever renamed, the frame still renders, only less reproducibly (see docs/CINEMATIC.md).
 */
export interface AppApi {
  camera: THREE.PerspectiveCamera;
  scene: THREE.Scene;
  renderer: THREE.WebGLRenderer;
  atmosphere: unknown;
  pipeline: unknown;
  landscape: { update(camera: THREE.Camera): void };
  terrain: { heightAt(x: number, y: number): number };
  places: { viewpoints: Record<string, { x: number; y: number; alt?: number; heading?: number; pitch?: number }> };
  player?: unknown;
  /** per-frame systems added later (avatar, remote players): called with (dt) each cinematic frame */
  frameHooks?: ((dt: number) => void)[];
}

interface AtmPriv {
  realClock: boolean;
  timeScale: number;
  simMs?: number;
  elapsed?: number;
  skyClock?: number;
  mode: string;
  live: boolean;
  lat?: number;
  lon?: number;
  setMode(mode: string, instant?: boolean): void;
  setLive(on: boolean): void;
  update(dt: number, cameraPos: THREE.Vector3): void;
  sky?: { uniforms?: { uCloudOffset?: { value: THREE.Vector2 } } };
  setSimTime?: (ms: number) => void;
}

interface PipelinePriv {
  quality: string;
  time?: number;
  sky?: { lastTime?: number };
  update(dt: number, focus: THREE.Vector3): void;
  render(): void;
  resize(w: number, h: number): void;
  override(o: Record<string, unknown> | null): unknown;
  setQuality(q: string): Promise<void>;
}

const SEASON_DOY: Record<string, number> = { blossom: 102, spring: 118, summer: 190, autumn: 293, fall: 293, late_autumn: 318, winter: 20 };
/** cloud drift for the deterministic offset: from the prevailing WSW (250°), ≈ 7.5 m/s aloft */
const DRIFT = new THREE.Vector2(Math.sin((70 * Math.PI) / 180), Math.cos((70 * Math.PI) / 180)).multiplyScalar(7.5);
const CLOUD_WRAP = 1e5;

export class Director {
  list!: ShotList;
  cut!: Cut;
  /** force the sky environment map fresh every frame (captures) instead of its real-time throttle */
  exact = false;
  letterbox = true;
  guides = false;
  /** preview authoring: the player flies the camera; everything else still follows t */
  freeCamera = false;
  readonly dof = new DofPass();
  private readonly atm: AtmPriv;
  private readonly pipe: PipelinePriv;
  private actors: { shot: Shot; list: { inst: ActorInstance; id: string }[] } | null = null;
  private loadingShot: Shot | null = null;
  private shotReady: Promise<void> | null = null;
  private weatherShot: Shot | null = null;
  private readonly baseSeason = new THREE.Vector4();
  private readonly tmp = new THREE.Vector3();
  private readonly box = new THREE.Box3();
  private lastLoc: Located | null = null;

  constructor(readonly api: AppApi) {
    this.atm = api.atmosphere as AtmPriv;
    this.pipe = api.pipeline as PipelinePriv;
    this.baseSeason.copy(seasonUniforms.uLsSeason.value);
  }

  // ------------------------------------------------------------------ shot list

  ground = (x: number, y: number) => this.api.terrain.heightAt(x, y);

  resolver(): Resolver {
    const lat = this.atm.lat ?? 40.445, lon = this.atm.lon ?? -79.9455;
    const t = (this.api.terrain as unknown as { t?: { x0: number; y0: number; nx: number; ny: number; cell: number } }).t;
    return {
      ground: this.ground,
      place: (name) => this.api.places.viewpoints[name.toLowerCase()] ?? null,
      object: (name) => {
        const o = this.api.scene.getObjectByName(name);
        if (!o) return null;
        this.box.setFromObject(o, true);
        if (this.box.isEmpty()) return null;
        const c = this.box.getCenter(this.tmp);
        return [c.x, c.y, c.z];
      },
      sun: (date) => sunTimes(date, lat, lon),
      nyTime,
      bounds: t ? { x0: t.x0, y0: t.y0, x1: t.x0 + (t.nx - 1) * t.cell, y1: t.y0 + (t.ny - 1) * t.cell } : undefined,
    };
  }

  load(json: ShotListJson, cutName = 'main') {
    this.list = resolveShotList(json, this.resolver());
    for (const w of this.list.warnings) console.warn('[cinematic]', w);
    this.setCut(cutName);
  }

  setCut(name: string) {
    this.cut = buildCut(this.list, name);
    this.lastLoc = null;
  }

  // ------------------------------------------------------------------ per shot

  /** actors, weather and season for a shot (async: actor factories may load models) */
  ensureShot(shot: Shot): Promise<void> {
    if (this.actors?.shot === shot) return Promise.resolve();
    if (this.loadingShot === shot && this.shotReady) return this.shotReady;
    this.loadingShot = shot;
    this.shotReady = (async () => {
      const ctx = { scene: this.api.scene, shot, ground: this.ground, camera: this.api.camera };
      const created: { inst: ActorInstance; id: string }[] = [];
      for (const a of shot.actors) {
        try { created.push({ inst: await createActor(a, ctx), id: a.id }); } catch (e) { console.warn(`[cinematic] actor ${a.id} (${a.kind}) failed`, e); }
      }
      if (this.loadingShot !== shot) { for (const c of created) c.inst.dispose(); return; } // superseded
      this.clearActors();
      for (const c of created) this.api.scene.add(c.inst.object);
      this.actors = { shot, list: created };
      if (created.length) {
        // compile the actors' programs now rather than on their first visible frame
        try { await this.api.renderer.compileAsync(this.api.scene, this.api.camera); } catch { /* compiles on render */ }
        dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'cinematic', id: shot.id } }));
      }
    })();
    return this.shotReady;
  }

  clearActors() {
    if (!this.actors) return;
    for (const a of this.actors.list) a.inst.dispose();
    const had = this.actors.list.length;
    this.actors = null;
    if (had) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'cinematic' } }));
  }

  private applyShotEnv(shot: Shot) {
    if (this.weatherShot === shot) return;
    this.weatherShot = shot;
    if (this.atm.live) this.atm.setLive(false);
    if (this.atm.mode !== shot.weather || !this.weatherShotSet) this.atm.setMode(shot.weather, true);
    this.weatherShotSet = true;
    const doy = shot.season ? SEASON_DOY[shot.season] : undefined;
    if (doy) {
      const s = seasonAt(doy);
      seasonUniforms.uLsSeason.value.set(s.dryness, s.litter, s.bloom, s.growth);
    } else seasonUniforms.uLsSeason.value.copy(this.baseSeason);
  }
  private weatherShotSet = false;

  // ------------------------------------------------------------------ one frame

  /** everything that is a function of cut time t: camera, sim clock, weather, actors */
  apply(t: number, dt: number): Located {
    const loc = locate(this.cut, t);
    const shot = loc.entry.shot;
    this.lastLoc = loc;
    void this.ensureShot(shot);
    this.applyShotEnv(shot);

    if (!this.freeCamera) {
      const cam = this.api.camera;
      const s = cameraAt(loc.entry, loc.local, this.ground);
      cam.position.set(s.pos[0], s.pos[1], s.pos[2]);
      cam.up.set(0, 1, 0);
      cam.lookAt(s.look[0], s.look[1], s.look[2]);
      if (s.roll) cam.rotateZ((s.roll * Math.PI) / 180);
      if (cam.fov !== s.fov) { cam.fov = s.fov; cam.updateProjectionMatrix(); }
      cam.updateMatrixWorld(true);
    }

    // sim clock (the sun) at this instant, frozen between frames
    const atm = this.atm;
    const ms = simTimeAt(shot, loc.local);
    if (typeof atm.setSimTime === 'function') atm.setSimTime(ms);
    else { atm.realClock = false; atm.timeScale = 0; atm.simMs = ms; }

    if (this.actors?.shot === shot) {
      for (const a of this.actors.list) {
        const actor = shot.actors.find((x) => x.id === a.id)!;
        a.inst.update(actorPose(actor, loc.local, this.ground), loc.local, dt);
      }
    }
    return loc;
  }

  /** the render loop body of src/main.ts, with every clock set from t */
  tick(t: number, dt: number) {
    const { camera, scene, landscape } = this.api;
    const atm = this.atm;
    if (typeof atm.elapsed === 'number') atm.elapsed = t - dt;
    if (typeof atm.skyClock === 'number') atm.skyClock = t - dt;
    atm.update(dt, camera.position);
    // cloud drift as a function of t (the atmosphere integrates gusty wind otherwise)
    const off = atm.sky?.uniforms?.uCloudOffset?.value;
    if (off) {
      off.set(((DRIFT.x * t) % CLOUD_WRAP + CLOUD_WRAP) % CLOUD_WRAP, ((-DRIFT.y * t) % CLOUD_WRAP + CLOUD_WRAP) % CLOUD_WRAP);
      (envUniforms as unknown as { uCloudOffset?: { value: THREE.Vector2 } }).uCloudOffset?.value.copy(off);
    }
    syncEnvUniforms(t);
    landscape.update(camera);
    for (const o of scene.children) (o.userData.cmUpdate as ((c: THREE.Camera) => void) | undefined)?.(camera);
    for (const h of this.api.frameHooks ?? []) h(dt);
    const pipe = this.pipe;
    if (typeof pipe.time === 'number') pipe.time = t - dt;
    if (this.exact && pipe.sky && typeof pipe.sky.lastTime === 'number') pipe.sky.lastTime = -1e9;
    pipe.update(dt, camera.position);
    this.applyLook();
  }

  /** per-shot bloom / exposure / grade / depth of field, on top of what pipeline.update() just set */
  private applyLook() {
    const loc = this.lastLoc;
    if (!loc) return;
    const shot = loc.entry.shot;
    const chain = activeChain(this.pipe);
    if (chain?.bloom && shot.bloom) {
      if (shot.bloom.strength != null) chain.bloom.strength = shot.bloom.strength;
      if (shot.bloom.threshold != null) chain.bloom.threshold = shot.bloom.threshold;
      if (shot.bloom.radius != null) chain.bloom.radius = shot.bloom.radius;
    }
    if (shot.exposure !== 1) this.api.renderer.toneMappingExposure *= shot.exposure;
    const g = chain?.grade?.uniforms;
    if (g) {
      if (shot.grade.saturation && g.uSaturation) (g.uSaturation.value as number) += shot.grade.saturation;
      if (shot.grade.contrast && g.uContrast) (g.uContrast.value as number) += shot.grade.contrast;
      if (shot.grade.vignette && g.uVignette) (g.uVignette.value as number) += shot.grade.vignette;
    }
    const hasDepth = this.dof.attach(this.pipe);
    const d = shot.dof;
    if (!d || !hasDepth) { this.dof.set(false, this.api.camera, 1, 0, 0); return; }
    this.dof.set(true, this.api.camera, this.focusDistance(loc, d.focus), d.aperture, d.maxBlur);
  }

  private focusDistance(loc: Located, focus: string | number): number {
    if (typeof focus === 'number') return focus;
    const cam = this.api.camera.position;
    if (focus.startsWith('actor:')) {
      const a = loc.entry.shot.actors.find((x) => x.id === focus.slice(6));
      if (a) {
        const p = actorPose(a, loc.local, this.ground).pos;
        return Math.hypot(p[0] - cam.x, p[1] + 0.6 - cam.y, p[2] - cam.z);
      }
    }
    const s = cameraAt(loc.entry, loc.local, this.ground);
    return Math.hypot(s.look[0] - cam.x, s.look[1] - cam.y, s.look[2] - cam.z);
  }

  render() {
    this.pipe.render();
  }

  /** apply + tick + render the frame at cut time t */
  frame(t: number) {
    const dt = 1 / this.cut.fps;
    this.apply(t, dt);
    this.tick(t, dt);
    this.render();
  }

  /** stream heroes (and the shot's actors) in for the camera at cut time t, then wait until nothing is pending */
  async settle(t: number, maxRounds = 6): Promise<void> {
    const loc = locate(this.cut, t);
    await this.ensureShot(loc.entry.shot);
    const dt = 1 / this.cut.fps;
    this.apply(t, dt);
    const mgr = heroManager() as unknown as { whenIdle?: () => Promise<void>; stats?: () => { inflight: number } };
    for (let i = 0; i < maxRounds; i++) {
      for (const o of this.api.scene.children) (o.userData.cmUpdate as ((c: THREE.Camera) => void) | undefined)?.(this.api.camera);
      if (!mgr.whenIdle) break;
      const before = mgr.stats?.().inflight ?? 0;
      await mgr.whenIdle();
      if (before === 0 && (mgr.stats?.().inflight ?? 0) === 0 && i > 0) break;
    }
  }

  overlayState(t: number): OverlayState {
    const loc = locate(this.cut, t);
    return {
      shot: loc.entry.shot, local: loc.local, since: loc.sinceStart, fade: fadeAt(loc),
      letterbox: this.letterbox ? this.cut.letterbox : false, labels: this.cut.labels, guides: this.guides,
    };
  }

  /** draw the overlay for cut time t onto a w × h context (transparent background) */
  drawOverlay(ctx: CanvasRenderingContext2D, w: number, h: number, t: number) {
    drawOverlay(ctx, w, h, this.overlayState(t));
  }

  /** current shot-local info for the preview HUD */
  info(t: number) {
    const loc = locate(this.cut, t);
    return { shot: loc.entry.shot, index: loc.index, local: loc.local, entry: loc.entry, simMs: simTimeAt(loc.entry.shot, loc.local) };
  }

  /** a keyframe JSON for the current camera (authoring: fly somewhere, print, paste into shots.json) */
  keyframeHere(lookDist = 60): { pos: number[]; look: number[]; fov: number } {
    const cam = this.api.camera;
    const dir = cam.getWorldDirection(new THREE.Vector3());
    const p = cam.position;
    const l = p.clone().addScaledVector(dir, lookDist);
    const r1 = (v: number) => Math.round(v * 10) / 10;
    const gx = this.ground(p.x, -p.z), gl = this.ground(l.x, -l.z);
    return { pos: [r1(p.x), r1(-p.z), r1(p.y - gx)], look: [r1(l.x), r1(-l.z), r1(l.y - gl)], fov: Math.round(cam.fov) };
  }

  dispose() {
    this.clearActors();
    this.dof.detach();
    seasonUniforms.uLsSeason.value.copy(this.baseSeason);
  }
}

export type { Vec3 };
