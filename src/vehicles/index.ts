/**
 * CMU buggies you can spawn and drive (Phase D2 "buggy"). Its own chunk: src/main.ts imports it lazily.
 *
 *   B   put Carnegie Mellon Racing's electric race car in front of you (on a road / path / plaza; it lines up with the road);
 *       races put their buggies on the grid themselves (spawnBuggy)
 *   E   get in (within ~2 m of a buggy) / get out; on a tipped buggy, E first stands it back up
 *   while driving: W push (only at low speed), S or Space brake, A / D steer, C chase / driver's-eye camera, H the race
 *   car's headlights (they come on by themselves in the dark and the wet),
 *   Space on a tipped buggy that has stopped stands it up
 *
 * The 'drive' MovementMode (src/vehicles/drive.ts) plugs into the D1 player controller (registerMode /
 * setMode). Without one (today's src/player.ts), the system drives the buggy itself from update(dt), which must
 * then run after player.update(dt) in the render loop. Remote players in 'drive' mode get a buggy from
 * RemoteBuggies (src/vehicles/remote.ts). spawnBuggy() is the API race mode uses.
 *
 * Scene: one 'vehicles' group (userData.dynamic, C5); 'cmusim:scene-changed' {source: 'vehicles'} after adds and
 * removes (C4). Buggies are never in the ColliderSet: they collide through their own swept physics.
 */
import * as THREE from 'three';
import type { MovingBoxes } from '../physics/boxes';
import type { ModeContext, ModeHost, ModeInput, PlayerState, PlayerStateSource, PlayersSource } from './contracts';
import { CurbIndex, type CurbRunLike } from './curbs';
import { headlights } from '../render/headlights';
import { DriveMode, type CameraView } from './drive';
import { BuggyModels, type BuggyVisual } from './model';
import { BuggyBody, type BuggyWorld, type RayHit, type TrunkQuery } from './physics';
import { classAt, findSpawn, type GroundClassMap, type Placement, type RoadLike } from './placement';
import { Mirror } from './mirror';
import { PARKED, overdue } from './parked';
import { RemoteBuggies } from './remote';
import { Skids } from './skids';
import { groundGrip } from './tyres';
import { env } from '../env';
import { BUGGY_IDS, FREE_RIDE, VEHICLE_IDS, buggySpec } from './specs';
export { FREE_RIDE };

export { DriveMode } from './drive';
export { BuggyBody } from './physics';
export { BUGGY_SPECS, BUGGY_IDS, buggySpec } from './specs';
export { RemoteBuggies } from './remote';

export interface ColliderLike {
  raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number): THREE.Intersection | null;
}

export interface BuggySystemOptions {
  scene: THREE.Scene;
  camera: THREE.Camera;
  /** src/terrain.ts Terrain: heightAt(east, north) and its ground class map */
  terrain: { heightAt(x: number, y: number): number; ground?: GroundClassMap };
  /** the collision world (a getter: the ColliderSet is assigned after boot and its bodies build in a worker) */
  collider?: () => ColliderLike | null | undefined;
  /** tree trunks (a getter: the walker's TrunkSet, src/physics/trunks.ts, loads after the physics chunk) */
  trunks?: () => TrunkQuery | null | undefined;
  /** NPC vehicles and the train (a getter: the walker's MovingBoxes, src/physics/boxes.ts, which is replaced as they load) */
  boxes?: () => MovingBoxes | null | undefined;
  /** public/data/streets.json: roads (placement, alignment) and curbs (kerbs block buggies) */
  streets?: { roads?: RoadLike[]; curbs?: CurbRunLike[] } | null;
  /** D1 player controller (registerMode / setMode, getState) */
  host?: (ModeHost & Partial<PlayerStateSource>) | null;
  /** today's first-person Player (src/player.ts), used when there is no host */
  player?: { feet: THREE.Vector3; fly?: boolean } | null;
  /** remote players to draw in buggies */
  players?: PlayersSource | null;
  /** listen to B / E / C itself (default true) */
  keys?: boolean;
  spawnKey?: string;
  /** where buggy_<id>.glb live (default <base>models/vehicles/) */
  baseUrl?: string;
  /** empty ones kept at once (the oldest goes; default PARKED.most) */
  maxBuggies?: number;
}

export interface BuggyHandle {
  readonly id: number;
  readonly variant: string;
  readonly body: BuggyBody;
  readonly visual: BuggyVisual;
  /** release the parking brake (it rolls if on a slope) */
  release(): void;
  remove(): void;
}

interface Buggy extends BuggyHandle {
  setOccupied(on: boolean): void; sync(): void; born: number;
  /** s since somebody sat in it (parked.ts); `kept`: a race's own, only the race takes it away */
  empty: number; kept: boolean;
}

const ENTER_DIST = 2.2;
const DRAW_DIST = 300;
const UP = new THREE.Vector3(0, 1, 0);

export class BuggySystem {
  readonly group = new THREE.Group();
  readonly mode = new DriveMode();
  readonly models: BuggyModels;
  readonly remote: RemoteBuggies;
  readonly world: BuggyWorld;
  readonly buggies: Buggy[] = [];
  private readonly going: { visual: BuggyVisual; t: number }[] = [];
  /** tyre marks and smoke of the race cars */
  readonly skids = new Skids();
  /** the race car's rear-view mirror (src/main.ts lets the pipeline draw it) */
  readonly mirror: Mirror;
  /** the buggy being driven, if any */
  driving: Buggy | null = null;
  /** last spawn attempt */
  lastPlacement: Placement | null = null;
  /**
   * set by whoever owns the ride (race mode): E doesn't get out, it shows `toast`; the HUD shows `keys` instead of
   * the free-drive keys. exit() still works (the owner leaves through it).
   */
  exitLock: { toast: string; /** a race car's race: its own motor, the traffic stays, and E does this */ car?: () => void } | null = null;
  /** a buggy race owns the ride: gravity and pushers, no traffic */
  get buggyRace() { return !!this.exitLock && !this.exitLock.car; }

  private readonly opts: BuggySystemOptions;
  private readonly bodies: BuggyBody[] = [];
  private nextId = 1;
  private nextVariant = 0;
  private readonly ray = new THREE.Ray();
  private readonly hit: RayHit = { point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: 0 };
  private readonly keys = new Set<string>();
  private legacyYaw = 0;
  private readonly legacyState: PlayerState = { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0 };
  private legacyCtx: ModeContext | null = null;
  private hud: HTMLElement | null = null;
  private toastEl: HTMLElement | null = null;
  private toastUntil = 0;
  private hudAt = 0;
  private warm: BuggyVisual[] = [];
  private readonly listeners: [string, EventListener][] = [];
  private readonly scratch = new THREE.Vector3();

  constructor(opts: BuggySystemOptions) {
    this.opts = opts;
    this.group.name = 'vehicles';
    this.group.userData.dynamic = true;
    this.group.userData.collider = false;
    opts.scene.add(this.group);
    this.mirror = new Mirror(opts.scene);
    this.models = new BuggyModels(opts.baseUrl);
    const curbs = opts.streets?.curbs?.length ? new CurbIndex(opts.streets.curbs) : null;
    const terrain = opts.terrain, exitLocked = () => this.buggyRace;
    this.world = {
      heightAt: (x, z) => terrain.heightAt(x, -z),
      raycast: (o, d, max) => this.raycast(o, d, max),
      curbs,
      get trunks() { return opts.trunks?.() ?? null; },
      // (not on a race's ride: its result never depends on the traffic, which is off the course then: src/npc/closure.ts)
      get boxes() { return exitLocked() ? null : opts.boxes?.() ?? null; },
      bodies: this.bodies,
      // (on a deck the ground below doesn't count, the weather does)
      gripAt: (x, y, z, speed) => groundGrip(y > terrain.heightAt(x, -z) + 0.4 ? null : classAt(terrain.ground, x, z), env.wetness, env.snowCover, speed),
    };
    this.mode.world = this.world;
    this.remote = new RemoteBuggies(this.models, () => this.world);
    this.group.add(this.remote.group, this.skids.group);
    this.remote.onSlide = (b) => this.leave(b, this.dt);
    if (opts.players) this.remote.attach(opts.players);
    const host = opts.host;
    if (host?.registerMode) host.registerMode(this.mode);
    this.mode.onRequestExit = () => this.requestExit();
    this.mode.interactExits = opts.keys === false;
    if (opts.keys !== false) this.listenKeys();
    this.on('cmusim:warmup', (e) => this.onWarmup((e as CustomEvent).detail?.phase));
  }

  /**
   * Open the kerbs where `mask` (local east, north) says so: the race corridor, so a buggy on the Sweepstakes line
   * never meets a kerb the street data drew across it. Rebuilds the curb index (once, at install).
   */
  openCurbs(mask: ((x: number, y: number) => boolean) | null) {
    const runs = this.opts.streets?.curbs;
    this.world.curbs = runs?.length ? new CurbIndex(runs, { open: mask }) : null;
  }

  // ------------------------------------------------------------------------------------------ world
  private raycast(o: THREE.Vector3, d: THREE.Vector3, max: number): RayHit | null {
    const c = this.opts.collider?.();
    if (!c) return null;
    this.ray.origin.copy(o);
    this.ray.direction.copy(d);
    const h = c.raycastFirst(this.ray, THREE.DoubleSide, 0, max);
    if (!h || h.distance > max) return null;
    this.hit.point.copy(h.point);
    this.hit.normal.copy(h.face?.normal ?? UP);
    this.hit.distance = h.distance;
    this.hit.object = h.object;
    return this.hit;
  }

  // ------------------------------------------------------------------------------------------ spawning
  /** Load every variant's glb and keep one hidden instance for the loader's shader warm-up. */
  async preload(): Promise<void> {
    await Promise.all(VEHICLE_IDS.map((id) => this.models.load(id)));
    if (!this.warm.length) {
      this.warm = [BUGGY_IDS[0], FREE_RIDE].map((id) => {
        const w = this.models.create(id);
        w.setOccupied(true);
        w.live?.warm();
        w.root.visible = false;
        w.root.name = 'vehicles:warmup';
        this.group.add(w.root);
        return w;
      });
    }
  }

  private onWarmup(phase: string | undefined) {
    if (phase === 'begin') {
      // in front of the camera so the warm-up render sees it
      const cam = this.opts.camera;
      cam.getWorldDirection(this.scratch);
      this.skids.warm(true);
      for (const w of this.warm) { w.root.position.copy(cam.position).addScaledVector(this.scratch, 4); w.root.visible = true; }
    } else if (phase === 'end') { this.skids.warm(false); for (const w of this.warm) w.root.visible = false; }
  }

  /**
   * Put a buggy at three.js (x, z) facing `yaw` (radians, three.js rotation.y), on the ground, parking brake on.
   * No placement check unless opts.validate (race grids place their own).
   */
  spawnBuggy(at: { x: number; z: number }, yaw: number, variant?: string, opts: { validate?: boolean; keep?: boolean } = {}): BuggyHandle | null {
    const spec = buggySpec(variant ?? BUGGY_IDS[this.nextVariant++ % BUGGY_IDS.length]);
    if (opts.validate) {
      const r = findSpawn(spec, at.x, at.z, yaw, this.world, this.placementOpts());
      if (!r.ok) return null;
    }
    this.trim();
    const body = new BuggyBody(spec);
    body.place(at.x, at.z, yaw, this.world);
    const visual = this.models.create(spec.id);
    if (visual.live) visual.live.world = this.world;
    const id = this.nextId++;
    const self = this;
    const b: Buggy = {
      id, variant: spec.id, body, visual, born: performance.now(), empty: 0, kept: !!opts.keep,
      release() { body.brakeHold = false; body.wake(); },
      remove() { self.remove(b); },
      setOccupied(on: boolean) { visual.setOccupied(on); },
      sync() { visual.sync(body); },
    };
    visual.sync(body);
    this.group.add(visual.root);
    this.buggies.push(b);
    this.bodies.push(body);
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'vehicles', id: `buggy:${id}` } }));
    return b;
  }

  /** B: the race car in front of the player, on a valid spot. */
  spawnInFront(variant: string = FREE_RIDE, from: { pos: { x: number; z: number }; yaw: number } = this.viewer()): BuggyHandle | null {
    if (this.driving) return null;
    const { pos, yaw } = from;
    const spec = buggySpec(variant);
    const r = findSpawn(spec, pos.x, pos.z, yaw, this.world, this.placementOpts());
    this.lastPlacement = r;
    if (!r.ok) { this.toast(`Can't put the ${spec.name} here: ${r.reason}`); return null; }
    const b = this.spawnBuggy({ x: r.x, z: r.z }, r.yaw, spec.id);
    if (b) this.toast(`${spec.name} on the ${r.surface ?? 'ground'}. Walk up and press E to get in`);
    return b;
  }

  remove(h: BuggyHandle, slowly = false) {
    const i = this.buggies.indexOf(h as Buggy);
    if (i < 0) return;
    if (this.driving === h) this.exit();
    this.buggies.splice(i, 1);
    this.bodies.splice(this.bodies.indexOf(h.body), 1);
    if (slowly) this.going.push({ visual: h.visual, t: 0 });
    else h.visual.dispose();
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'vehicles', id: `buggy:${h.id}` } }));
  }

  private trim() {
    const spare = this.spare().sort((a, b) => b.empty - a.empty), max = this.opts.maxBuggies ?? PARKED.most;
    while (spare.length >= max) this.fade(spare.shift()!);
  }

  /** the ones nobody sits in and no race owns */
  private spare() { return this.buggies.filter((b) => b !== this.driving && !b.kept && !b.body.occupied); }

  /** Every empty car goes now (Backspace, the phone's CLEAR CARS); returns how many. */
  clearParked(): number {
    const gone = this.spare();
    for (const b of gone) this.fade(b);
    this.toast(gone.length ? `Cleared ${gone.length} parked car${gone.length > 1 ? 's' : ''}` : 'No parked cars to clear');
    return gone.length;
  }

  /** Out of the way at once, out of sight in a moment. */
  private fade(b: Buggy) {
    this.remove(b, b.visual.root.visible);
  }

  /** What stood about too long goes; what is going shrinks. */
  private tidy(dt: number) {
    if (this.buggies.length) {
      const { pos } = this.viewer();
      for (const b of this.spare()) {
        b.empty += dt;
        if (overdue(b.empty, Math.hypot(b.body.pos.x - pos.x, b.body.pos.z - pos.z))) this.fade(b);
      }
      if (this.driving) this.driving.empty = 0;
    }
    for (let i = this.going.length - 1; i >= 0; i--) {
      const g = this.going[i];
      g.t += dt / 0.35;
      if (g.t < 1) g.visual.root.scale.setScalar(1 - g.t * g.t);
      else { g.visual.dispose(); this.going.splice(i, 1); }
    }
  }

  private placementOpts() {
    return { ground: this.opts.terrain.ground ?? null, roads: this.opts.streets?.roads ?? null };
  }

  // ------------------------------------------------------------------------------------------ enter / exit
  /** The nearest buggy within reach of the player (distance to its outline), or null. */
  nearest(maxDist = ENTER_DIST): Buggy | null {
    const { pos } = this.viewer();
    let best: Buggy | null = null, bestD = maxDist;
    for (const b of this.buggies) {
      const d = outlineDistance(b.body, pos.x, pos.z);
      if (d < bestD && Math.abs(b.body.pos.y - pos.y) < 2) { bestD = d; best = b; }
    }
    return best;
  }

  /** E: get into the nearest buggy (a tipped one is stood up first). */
  enterNearest(): boolean {
    const b = this.nearest();
    if (!b) { this.toast('Nothing to drive within reach'); return false; }
    if (b.body.tipped) { b.body.rightUp(this.world); b.sync(); this.toast('Stood it back up. E again to get in'); return false; }
    return this.enter(b);
  }

  enter(h: BuggyHandle): boolean {
    const b = h as Buggy;
    if (this.driving) return false;
    this.driving = b;
    this.mode.target = b;
    const host = this.opts.host;
    if (host?.setMode) host.setMode('drive');
    else {
      if (this.opts.player) this.opts.player.fly = false;
      this.legacyYaw = 0;
      this.mode.enter(this.legacyContext());
    }
    this.showHud(true);
    return true;
  }

  /** E while driving: get out, unless a race owns the buggy (then say how to leave instead) */
  requestExit(): boolean {
    if (!this.driving) return false;
    if (this.exitLock?.car) { this.exitLock.car(); return false; }
    if (this.exitLock) { this.toast(this.exitLock.toast, 3000); return false; }
    this.exit();
    return true;
  }

  exit() {
    const b = this.driving;
    if (!b) return;
    const host = this.opts.host;
    if (host?.setMode) host.setMode(null);
    else {
      const ctx = this.legacyContext();
      this.mode.exit(ctx);
      const p = this.opts.player;
      if (p) p.feet.copy(ctx.state.position);
      const cam = this.opts.camera;
      cam.up.copy(UP);
      cam.rotation.set(0, ctx.state.heading, 0, 'YXZ');
      if (p) cam.position.set(p.feet.x, p.feet.y + 1.65, p.feet.z);
    }
    if (this.mode.target) {
      // the host did not call mode.exit(): release the buggy ourselves
      b.body.occupied = false;
      b.body.brakeHold = true;
      b.setOccupied(false);
      this.mode.target = null;
    }
    this.driving = null;
    this.showHud(false);
  }

  setView(v: CameraView) { this.mode.view = v; }

  // ------------------------------------------------------------------------------------------ per frame
  /** Once per frame. Without a D1 host, call it after player.update(dt). */
  update(dt: number) {
    dt = Math.min(dt, 0.1);
    if (this.driving && !this.opts.host?.setMode) {
      const ctx = this.legacyContext();
      this.mode.update(dt, ctx);
      this.opts.player?.feet.copy(this.driving.body.pos);
    }
    if (this.driving) {
      this.driving.body.freePlay = !this.buggyRace; // race-owned rides stay gravity + pushers
      this.driving.body.driverPush = !this.buggyRace; // (W there is the race's own shove, under 15 mph, and its stride key)
      this.driving.body.racePush = this.buggyRace;
    }
    const none = { steer: 0, brake: 0, push: 0 };
    const cam = this.opts.camera.position;
    for (const b of this.buggies) {
      if (b.visual.live) b.visual.live.dashOn = b === this.driving && this.mode.view === 'driver';
      if (b !== this.driving) b.body.step(Math.min(dt, 0.05), none, this.world);
      const far = Math.hypot(b.body.pos.x - cam.x, b.body.pos.z - cam.z) > DRAW_DIST;
      b.visual.root.visible = !far;
      if (!far) b.sync();
      if (b.body.occupied && b.body.spec.tyres) this.leave(b.body, dt);
    }
    const seat = this.driving?.visual.live && this.mode.view === 'driver' ? this.driving : null;
    this.mirror.update(seat?.body ?? null, seat?.visual.root ?? null);
    this.tidy(dt);
    this.dt = dt;
    this.remote.update(dt);
    headlights.update(this.opts.camera.position);
    this.skids.update(dt, this.opts.camera);
    this.updateHud();
  }

  private dt = 0;
  /** what its tyres leave on the road, near enough to see */
  private leave(b: BuggyBody, dt: number) {
    const c = this.opts.camera.position;
    if (Math.hypot(b.pos.x - c.x, b.pos.z - c.z) < 120) this.skids.add(b, this.world, dt);
  }

  private viewer(): { pos: THREE.Vector3; yaw: number } {
    const cam = this.opts.camera;
    cam.getWorldDirection(this.scratch);
    const yaw = Math.atan2(-this.scratch.x, -this.scratch.z);
    const st = this.opts.host?.getState?.();
    const pos = st?.position ?? this.opts.player?.feet ?? cam.position;
    return { pos, yaw };
  }

  private legacyContext(): ModeContext {
    const k = this.keys;
    const input: ModeInput = {
      forward: (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0),
      right: (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0),
      up: 0, jump: k.has('Space'), sprint: k.has('ShiftLeft'), fire: false, altFire: false, interact: false,
      yaw: this.legacyYaw, pitch: 0,
    };
    if (!this.legacyCtx) {
      this.legacyCtx = {
        state: this.legacyState, input,
        raycast: (o, d, m) => this.raycast(o, d, m),
        collideCapsule: (_f, t) => t.clone(),
        heightAt: (x, z) => this.world.heightAt(x, z),
        camera: this.opts.camera, scene: this.opts.scene,
      };
    }
    this.legacyCtx.input = input;
    return this.legacyCtx;
  }

  // ------------------------------------------------------------------------------------------ input + HUD
  private on(type: string, fn: EventListener) {
    addEventListener(type, fn);
    this.listeners.push([type, fn]);
  }

  private listenKeys() {
    const spawnKey = this.opts.spawnKey ?? 'KeyB';
    this.on('keydown', (ev) => {
      const e = ev as KeyboardEvent;
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
      this.keys.add(e.code);
      if (e.repeat) return;
      if (e.code === spawnKey) this.spawnInFront();
      else if (e.code === 'Backspace') this.clearParked();
      else if (e.code === 'KeyE') { if (this.driving) this.requestExit(); else this.enterNearest(); }
      else if (e.code === 'KeyH' && this.driving) this.driving.visual.live?.toggleLights();
      else if (e.code === 'KeyC' && this.driving) this.mode.view = this.mode.view === 'chase' ? 'driver' : 'chase';
    });
    this.on('keyup', (e) => this.keys.delete((e as KeyboardEvent).code));
    this.on('blur', () => this.keys.clear());
    this.on('mousemove', (ev) => {
      const e = ev as MouseEvent;
      if (this.driving && document.pointerLockElement) this.legacyYaw -= (e.movementX || 0) * 0.002;
    });
  }

  private ensureDom() {
    if (this.hud || typeof document === 'undefined') return;
    // look and placement: #buggy-hud / #buggy-toast in src/style.css (theme panels, clear of the minimap)
    this.hud = document.createElement('div');
    this.hud.id = 'buggy-hud';
    this.hud.className = 'ui-panel';
    this.hud.hidden = true;
    this.toastEl = document.createElement('div');
    this.toastEl.id = 'buggy-toast';
    this.toastEl.className = 'ui-panel ui-toast';
    this.toastEl.hidden = true;
    document.body.append(this.hud, this.toastEl);
  }

  toast(text: string, ms = 2600) {
    this.ensureDom();
    if (!this.toastEl) return;
    this.toastEl.textContent = text;
    this.toastEl.hidden = false;
    this.toastUntil = performance.now() + ms;
  }

  private showHud(on: boolean) {
    this.ensureDom();
    if (this.hud) this.hud.hidden = !on;
    this.hudAt = 0;
  }

  private updateHud() {
    const now = performance.now();
    if (this.toastEl && !this.toastEl.hidden && now > this.toastUntil) this.toastEl.hidden = true;
    if (now < this.hudAt) return;
    this.hudAt = now + 250;
    if (this.driving && this.hud) {
      const b = this.driving.body;
      const kmh = b.speed * 3.6;
      const state = b.tipped ? (Math.abs(b.v) < 0.3 ? 'TIPPED: Space to stand it up' : 'TIPPED') : !b.grounded ? 'airborne' : b.events.scrape > 0 ? 'scraping' : '';
      // keys live in the bottom controls strip; in a race the race HUD shows the speed, so only a state is worth a panel
      const text = `${b.spec.name}  ${kmh.toFixed(0).padStart(3)} km/h ${(kmh / 1.609).toFixed(0).padStart(3)} mph` +
        `${state ? `  [${state}]` : ''}`;
      this.hud.hidden = Boolean(this.exitLock) && !(this.exitLock!.car ? b.tipped : state); // (the race car's dash has the rest, and it leaves the ground often)
      if (this.hud.textContent !== text) this.hud.textContent = text;
    } else if (!this.driving && this.buggies.length && this.nearest()) {
      if (this.toastEl && (this.toastEl.hidden || now > this.toastUntil - 2000)) this.toast(this.nearest()!.body.tipped ? 'E to stand it up' : 'E to get in', 400);
    }
  }

  dispose() {
    if (this.driving) this.exit();
    for (const [t, fn] of this.listeners) removeEventListener(t, fn);
    for (const b of [...this.buggies]) this.remove(b);
    for (const g of this.going) g.visual.dispose();
    this.remote.dispose();
    this.skids.dispose();
    this.mirror.dispose();
    this.hud?.remove();
    this.toastEl?.remove();
    this.group.removeFromParent();
  }
}

/** Plan distance from (x, z) to the buggy's outline (0 inside). */
function outlineDistance(body: BuggyBody, x: number, z: number): number {
  const s = Math.sin(body.yaw), c = Math.cos(body.yaw);
  const dx = x - body.pos.x, dz = z - body.pos.z;
  const f = -s * dx - c * dz, r = c * dx - s * dz;          // forward / right in the body frame
  const hl = body.spec.length * 0.5, hw = body.spec.width * 0.5;
  const ex = Math.max(0, Math.abs(f) - hl), ey = Math.max(0, Math.abs(r) - hw);
  return Math.hypot(ex, ey);
}

export function createBuggySystem(opts: BuggySystemOptions): BuggySystem {
  return new BuggySystem(opts);
}
