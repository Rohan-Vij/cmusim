import * as THREE from 'three';
import { Course, fmtTime, RACE, standings, type Race, type RaceOp, type RaceState } from './core';
import type { MapCourse } from '../ui/minimap';
import type { BuggyHandle, PlayersSource, SharedStateClient, SpawnBuggy } from './contracts';
import type { CourseGuide } from './guide';
import { RaceHud, type Callout, type SplitRow } from './hud';
import { LocalRaceStore } from './localShared';
import { spawnMockBuggy, type MockBuggy } from './mockBuggy';
import { PhaseTracker, racePhases, type RacePhase } from './phases';
import { BotDriver, PUSHER, pusherForce, pusherOn, type BuggyInput } from './physics';
import { PusherCrew, type CrewFrame } from './pushers';

/**
 * RaceController: joins the shared 'race' state (or the offline store), puts the local player in a buggy on the
 * start grid, holds it through the countdown, tracks checkpoint crossings and reports them, and drives the HUD.
 * Timing shown while racing is local; the splits, finish times and order that count are the server's (the
 * state's), which every client renders the same way.
 *
 * Guidance, the same online and offline (it follows the local racer only): a callout banner at every phase change
 * (src/race/phases.ts; the start after the GO, then each hill hand-off, the free roll, the Chute's flag and turn-in,
 * the rollout, Hills 3-5, the final push, and the finish, DNF or DSQ), the phase and the next checkpoint in the HUD, the chevrons
 * and the lit next gate on the road (src/race/guide.ts), an off-course / wrong-way warning (with hysteresis; the
 * pushers don't push a buggy going the wrong way), and the course on the minimap and full map through the minimap's
 * setCourse (found as window.cmusim.minimap once it installs; outside a race only a faint line on the full map).
 *
 * The pushers are drawn (src/race/pushers.ts) for the local racer: whenever the push force applies, a hoodie avatar has
 * the push bar, with the hand-offs between hills; while one does, the chase camera eases back and up over them
 * (`pushView`, passed to the buggy's camera through BuggyHandle.pushView, or used by the stand-in's chase camera here).
 */

/** Off course: this far beyond the road edge (m) for WARN_ON s; cleared back within WARN_OFF_NEAR m for WARN_OFF s. */
const OFF_COURSE = 5, WARN_OFF_NEAR = 2.5;
/** Wrong way: travel (or facing, when nearly stopped) against the course, cos < WRONG_DOT; cleared at cos > RIGHT_DOT. */
const WRONG_DOT = -0.35, RIGHT_DOT = 0.2;
const WARN_ON = 0.6, WARN_OFF = 0.4;
const CALLOUT_MS = 1800;
/** the chase camera eases to and from the pushed framing at this rate (1/s) */
const PUSH_VIEW_RATE = 2.2;

export interface RaceApp {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  terrain: { heightAt(x: number, y: number): number };
  player?: {
    feet?: THREE.Vector3;
    fly?: boolean;
    spawn?(x: number, y: number, heading?: number): void;
    controls?: { isLocked?: boolean; lock?(): void; unlock?(): void; addEventListener?(t: string, fn: () => void): void };
  };
}

export interface RaceOptions {
  /** multiplayer shared state; offline (LocalRaceStore) when absent or not connected */
  shared?: SharedStateClient | null;
  /** remote players, for live positions between checkpoints */
  players?: PlayersSource | null;
  /** the buggy package's spawner; a stand-in buggy is used when absent */
  spawnBuggy?: SpawnBuggy | null;
  /** player name (the avatar's name tag) */
  name?: () => string;
  /** lobby key (KeyboardEvent.code) */
  key?: string;
}

const BEST_KEY = 'cmusim:race:best';
const DRIVE_KEYS = 'R: lobby (leave a race there) | A/D or arrows: steer | S or Space: brake | the pushers push on the hills';

type Phase = 'idle' | 'grid' | 'racing' | 'done';

export class RaceController {
  readonly course: Course;
  readonly hud: RaceHud;
  readonly local: LocalRaceStore;
  private shared: SharedStateClient | null;
  private players: PlayersSource | null;
  private spawnBuggy: SpawnBuggy | null;
  private readonly name: () => string;
  private unsub: (() => void) | null = null;

  /** virtual clock for stepped tests (botTimeTrial); null = Date.now */
  private virtual: number | null = null;
  private skew = 0;
  phase: Phase = 'idle';
  raceId: string | null = null;
  private buggy: BuggyHandle | null = null;
  private mock: MockBuggy | null = null;
  private bot: BotDriver | null = null;
  private next = 0;
  private s = -1;
  private prev = { x: 0, y: 0 };
  /** local clock at the go signal, and provisional local splits */
  private goLocal = 0;
  private localSplits: number[] = [];
  private doneAt = 0;
  private wasFly = false;
  private readonly keys = new Set<string>();
  private steer = 0;
  private readonly camPos = new THREE.Vector3();
  private readonly tmpV = new THREE.Vector3();

  /** the phases of the course and the local racer's place in them */
  readonly tracker: PhaseTracker;
  /** phase changes of the current run, where (s, m) and when (ms after the go, local clock): tests and probes */
  readonly phaseLog: { id: string; s: number; ms: number }[] = [];
  /** how long a callout stays up (ms) */
  calloutMs = CALLOUT_MS;
  private pendingStart: RacePhase | null = null;
  private guide: CourseGuide | null = null;
  private wrongWay = false;
  private offCourse = false;
  private wrongT = 0;
  private offT = 0;
  private map: { setCourse(c: MapCourse | null): void } | null = null;
  private mapKey = '';
  private mapLine: Float32Array | null = null;
  /** the drawn pushers behind the local racer's buggy (src/race/pushers.ts) */
  readonly crew: PusherCrew;
  /** 0..1: the chase camera's pushed framing (pulled back and up over the pusher), eased */
  pushView = 0;
  private readonly barV = new THREE.Vector3();
  private readonly crewFrame: CrewFrame;

  constructor(private readonly app: RaceApp, course: Course, opts: RaceOptions = {}) {
    this.course = course;
    this.tracker = new PhaseTracker(racePhases(course));
    this.local = new LocalRaceStore(course, () => this.now());
    this.shared = opts.shared ?? null;
    this.players = opts.players ?? null;
    this.spawnBuggy = opts.spawnBuggy ?? null;
    this.name = opts.name ?? (() => { try { return localStorage.getItem('cmusim:name') || 'Racer'; } catch { return 'Racer'; } });
    this.hud = new RaceHud({
      solo: () => this.solo(),
      create: () => this.send({ t: 'create', name: this.name() }),
      join: (id) => this.send({ t: 'join', race: id, name: this.name() }),
      start: () => this.raceId && this.send({ t: 'start', race: this.raceId }),
      leave: () => this.leave(),
      close: () => this.closeLobby(),
    });
    this.crew = new PusherCrew(course, (x, y) => app.terrain.heightAt(x, y), app.camera);
    this.crewFrame = { active: true, push: false, racing: false, s: 0, lat: 0, v: 0, fx: 0, fy: 1, bar: this.barV, camera: app.camera.position };
    app.scene.add(this.crew.group);
    void this.crew.load();
    this.attach();
    const key = opts.key ?? 'KeyR';
    addEventListener('keydown', (e) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, [contenteditable]')) return;
      this.keys.add(e.code);
      if (e.code === key && !e.repeat) this.toggleLobby();
      if (e.code === 'Escape' && this.hud.lobbyOpen) this.closeLobby();
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.keys.clear());
    // opening the lobby unlocks the pointer; keep the pause screen from covering it
    app.player?.controls?.addEventListener?.('unlock', () => {
      if (this.hud.lobbyOpen) { const o = document.getElementById('overlay'); if (o) o.hidden = true; }
    });
  }

  /** Switch to (or away from) a multiplayer client at any time, e.g. once the socket connects. */
  setNetwork(shared: SharedStateClient | null, players: PlayersSource | null = this.players) {
    this.shared = shared;
    this.players = players;
    this.attach();
  }

  get online(): boolean { return !!this.shared && this.shared.connected !== false; }
  private get store(): SharedStateClient { return this.online ? this.shared! : this.local; }
  get me(): string { return String(this.store.id ?? 'local'); }
  get state(): RaceState | undefined { return this.store.get<RaceState>('race'); }

  /** server-clock estimate (ms) */
  now(): number { return (this.virtual ?? Date.now()) + (this.online ? this.skew : 0); }

  /**
   * Listen to the offline store and, when there is one, the shared client, both for good: `store` picks the live
   * one on every read, so a client that connects (or drops) after install follows without re-attaching. The
   * SharedState keeps 'race' subscribed across reconnects (it resubscribes every key it has listeners for).
   */
  private attach() {
    this.unsub?.();
    const listen = (src: SharedStateClient) => src.subscribe('race', (value, op) => {
      if (src !== this.store) return; // the other store's news: not what we show
      const st = value as RaceState | undefined;
      if (st && op && this.online) this.skew = st.now - (this.virtual ?? Date.now());
      this.onState();
    });
    const offs = [listen(this.local)];
    if (this.shared) offs.push(listen(this.shared));
    // the server refuses ops that change nothing, a full race list, too many races from one IP, too many ops: say so
    const rej = (this.shared as { onReject?(cb: (key: string, code: string, req?: number) => void): () => void } | null)?.onReject;
    if (rej) offs.push(rej.call(this.shared, (key, code) => { if (key === 'race') this.onReject(code); }));
    this.unsub = () => { for (const off of offs) off(); };
    this.wasOnline = this.online;
    this.onState();
  }

  /** online at the last state change: a flip (socket up or down) re-renders from the other store */
  private wasOnline = false;

  private lastOp: RaceOp | null = null;
  private send(op: RaceOp) { this.lastOp = op; this.store.send('race', op); }

  private onReject(code: string) {
    const t = this.lastOp?.t;
    if (code === 'rate') this.hud.toast('Too many race actions at once: try again in a moment', 3000);
    else if (t === 'create') this.hud.toast(`Can't open a race: the list is full (${RACE.maxRaces} live races) or this network hosts ${RACE.maxRacesPerIp} already`, 4000);
    else if (t === 'join') this.hud.toast("Can't join: that race started, filled up or closed", 3000);
    else if (t === 'start') this.hud.toast('Only the host can start, and only from the lobby', 3000);
  }

  /** My race: the live one I'm in, else the most recent finished one I was in. */
  myRace(): Race | null {
    const st = this.state;
    if (!st) return null;
    const mine = st.races.filter((r) => r.racers.some((x) => x.id === this.me));
    return mine.find((r) => r.status !== 'finished') ?? (this.raceId ? mine.find((r) => r.id === this.raceId) ?? null : null);
  }

  solo() { this.send({ t: 'create', name: this.name(), solo: true }); }

  toggleLobby() { if (this.hud.lobbyOpen) this.closeLobby(); else this.openLobby(); }

  openLobby() {
    this.renderLobby(true);
    this.app.player?.controls?.unlock?.();
  }

  closeLobby() {
    this.hud.showLobby(null);
    const c = this.app.player?.controls;
    if (c && !c.isLocked) {
      c.lock?.();
      // without a user gesture the lock is refused: fall back to the pause screen (click to resume)
      setTimeout(() => { if (!c.isLocked) { const o = document.getElementById('overlay'); if (o) o.hidden = false; } }, 150);
    }
  }

  leave() {
    const racing = this.phase === 'racing';
    if (this.raceId) { this.left.add(this.raceId); this.send({ t: 'leave', race: this.raceId }); }
    // (offline the store already answered with the DNF, and onState announced it)
    if (racing && this.phase === 'racing') this.announce({ title: 'DNF', sub: 'left the race', kind: 'bad' });
    this.endRun();
    this.raceId = null;
    this.renderLobby(this.hud.lobbyOpen);
  }

  private renderLobby(open: boolean) {
    if (!open) return;
    const st = this.state;
    this.hud.showLobby({
      online: this.online,
      me: this.me,
      courseLine: `${(this.course.length / 1609.344).toFixed(2)} mi | Tech St, Schenley Dr, the Chute, Frew St | 5 hills`,
      races: st?.races ?? [],
      current: this.myRace(),
      leaderboard: st?.leaderboard ?? [],
      driveKeys: DRIVE_KEYS,
    });
  }

  private onState() {
    const race = this.myRace();
    if (race && race.id !== this.raceId && race.status !== 'finished') this.raceId = race.id;
    // a solo time trial starts as soon as it exists
    // (once per race: a second start would be refused as a no-op)
    if (race && race.solo && race.status === 'lobby' && race.host === this.me && !this.autoStarted.has(`${this.online}:${race.id}`)) {
      this.autoStarted.add(`${this.online}:${race.id}`);
      this.send({ t: 'start', race: race.id });
    }
    const r = this.myRace();
    // only while still in it: a racer who left (DNF), was disqualified or finished stays out of the running race
    const mine = r?.racers.find((x) => x.id === this.me);
    // (and never back into one this client left: another racer's op can arrive before the server applied our leave)
    if (r && mine?.status === 'racing' && !this.left.has(r.id) && (r.status === 'countdown' || r.status === 'running') && this.phase === 'idle') this.toGrid(r);
    if (r && this.phase !== 'idle') {
      const me = r.racers.find((x) => x.id === this.me);
      if (me && me.status === 'dsq' && this.phase !== 'done') { this.announce({ title: 'DSQ', sub: me.reason ?? 'disqualified', kind: 'bad' }, 3000); this.finishRun(); }
      if (me && me.status === 'dnf' && this.phase === 'racing') { this.announce({ title: 'DNF', sub: me.reason ?? 'did not finish', kind: 'bad' }, 3000); this.finishRun(); }
      if (me && me.status === 'finished' && this.phase === 'racing') this.finishRun();
    }
    this.renderLobby(this.hud.lobbyOpen);
  }

  // ------------------------------------------------------------ the run

  private toGrid(race: Race) {
    const me = race.racers.find((x) => x.id === this.me);
    if (!me) return;
    const slot = this.course.gridSlot(me.lane);
    const g = this.app.terrain.heightAt(slot.x, slot.y);
    const at = new THREE.Vector3(slot.x, g, -slot.y);
    this.disposeBuggy();
    if (this.spawnBuggy) {
      this.buggy = this.spawnBuggy(at, slot.heading);
      this.buggy.place?.(at, slot.heading);
      this.buggy.enter?.();
    } else {
      this.mock = spawnMockBuggy((x, y) => this.app.terrain.heightAt(x, y), at, slot.heading);
      this.app.scene.add(this.mock.object);
      this.buggy = this.mock;
      const p = this.app.player;
      if (p) { this.wasFly = !!p.fly; p.fly = true; }
    }
    this.buggy.hold?.(true);
    this.phase = 'grid';
    this.next = 0;
    this.s = slot.s;
    this.prev = { x: slot.x, y: slot.y };
    this.localSplits = [];
    this.goLocal = 0;
    this.steer = 0;
    this.camPos.set(0, 0, 0);
    this.hud.showLobby(null);
    this.hud.showHud(true);
    this.hud.setPhase('On the grid', null);
    this.tracker.reset();
    this.phaseLog.length = 0;
    this.pendingStart = null;
    this.wrongWay = this.offCourse = false;
    this.wrongT = this.offT = 0;
    this.guide?.setVisible(true);
  }

  private finishRun() {
    this.phase = 'done';
    this.doneAt = this.clock();
    this.pendingStart = null;
    this.guide?.setVisible(false);
    this.hud.setWarning(null);
    this.hud.setNext(null);
    const race = this.myRace();
    const me = race?.racers.find((x) => x.id === this.me);
    if (me?.status === 'finished' && me.finishMs != null) {
      const pos = race ? standings(race).findIndex((x) => x.id === this.me) + 1 : 1;
      this.hud.setPhase('Finish', 'end');
      this.phaseLog.push({ id: 'finish', s: this.s, ms: this.clock() - this.goLocal });
      this.announce({ title: 'FINISH', sub: `${fmtTime(me.finishMs)}${race && race.racers.length > 1 ? ` | P${pos} of ${race.racers.length}` : ' | time trial'}`, kind: 'end' }, 3000);
      this.saveBest(me.splits, me.finishMs);
    } else if (me?.status === 'dsq' || me?.status === 'dnf') this.hud.setPhase(me.status.toUpperCase(), null);
  }

  /** the clock callouts and the run use: virtual in stepped tests, else performance.now() (ms) */
  private clock(): number { return this.virtual ?? performance.now(); }

  /** A callout banner now (replacing the one on screen). */
  private announce(c: Callout, ms = this.calloutMs) {
    this.hud.callout(c, this.clock(), Math.max(ms, this.calloutMs));
  }

  private announcePhase(ph: RacePhase) {
    this.phaseLog.push({ id: ph.id, s: Math.round(this.s * 10) / 10, ms: Math.round(this.clock() - this.goLocal) });
    this.announce({ title: ph.title, sub: ph.sub, kind: ph.kind === 'end' ? 'end' : ph.kind });
  }

  /** The in-world guide (chevrons and the next gate; src/race/index.ts builds it). */
  setGuide(g: CourseGuide | null) {
    this.guide = g;
    g?.setVisible(this.phase === 'grid' || this.phase === 'racing');
  }

  /**
   * The course on the minimap / full map: bold with start, finish and the next checkpoint during a run, a faint
   * line on the full map otherwise. The minimap is its own chunk and installs after the race: looked up until found.
   */
  private syncMap() {
    if (!this.map) {
      const m = (globalThis as { cmusim?: { minimap?: { setCourse?: unknown } } }).cmusim?.minimap;
      if (!m || typeof m.setCourse !== 'function') return;
      this.map = m as { setCourse(c: MapCourse | null): void };
      this.mapKey = '';
    }
    const racing = this.phase !== 'idle';
    const gate = racing && this.phase !== 'done' ? this.course.gates[this.next] : undefined;
    const key = racing ? `race:${gate?.id ?? '-'}` : 'faint';
    if (key === this.mapKey) return;
    this.mapKey = key;
    if (!this.mapLine) {
      const c = this.course, pts: number[] = [];
      for (let s = c.start; s < c.finish; s += 4) { const p = c.sample(s); pts.push(p.x, p.y); }
      const f = c.sample(c.finish);
      pts.push(f.x, f.y);
      this.mapLine = new Float32Array(pts);
    }
    const st = this.course.sample(this.course.start), fin = this.course.sample(this.course.finish);
    const marks: NonNullable<MapCourse['marks']> = [{ x: st.x, y: st.y, kind: 'start', label: racing ? 'START' : undefined }, { x: fin.x, y: fin.y, kind: 'finish', label: racing ? 'FINISH' : undefined }];
    if (gate && gate.i > 0 && gate.i < this.course.gates.length - 1) marks.push({ x: gate.x, y: gate.y, kind: 'next', label: gate.name });
    this.map.setCourse({ line: this.mapLine, mode: racing ? 'race' : 'faint', marks: racing ? marks : [] });
  }

  /** Back to walking: buggy removed, the player standing beside where it stopped. */
  private endRun() {
    if (this.phase === 'idle') return;
    const pos = this.pose();
    this.crew.reset();
    this.pushView = 0;
    this.buggy?.pushView?.(0);
    this.disposeBuggy();
    const p = this.app.player;
    if (pos && p?.spawn) {
      const c = this.course.sample(Math.max(0, this.course.project(pos.x, pos.y, this.s).s));
      const off = c.w / 2 + 1.5;
      p.spawn(c.x - c.ty * off, c.y + c.tx * off, (Math.atan2(c.tx, c.ty) * 180) / Math.PI);
    }
    this.phase = 'idle';
    this.pendingStart = null;
    this.guide?.setVisible(false);
    this.hud.showHud(false);
    this.hud.setCountdown(null);
  }

  private disposeBuggy() {
    if (this.buggy) {
      this.buggy.exit?.();
      this.buggy.dispose?.();
    }
    if (this.mock) {
      const p = this.app.player;
      if (p) p.fly = this.wasFly;
    }
    this.buggy = null;
    this.mock = null;
  }

  /** local (x, y) of the buggy, its speed, and the direction it travels (or faces, nearly stopped) */
  private pose(): { x: number; y: number; v: number; dx: number; dy: number; fx: number; fy: number } | null {
    const b = this.buggy;
    if (!b) return null;
    const st = b.getState?.();
    const p = st?.position ?? b.object?.position;
    if (!p) return null;
    const v = st?.speed ?? (st?.velocity ? Math.hypot(st.velocity.x, st.velocity.z) : 0);
    // facing (local x, y)
    let fx = 0, fy = 0;
    if (this.mock) { fx = Math.sin(this.mock.sim.heading); fy = Math.cos(this.mock.sim.heading); }
    else if (b.object) {
      // the real buggy's nose is its -Z (src/vehicles/physics.ts)
      const f = this.tmpV.set(0, 0, -1).applyQuaternion(b.object.quaternion);
      const l = Math.hypot(f.x, f.z) || 1;
      fx = f.x / l; fy = -f.z / l;
    }
    // travelling: the velocity, else (nearly stopped) the facing
    const vh = st?.velocity ? Math.hypot(st.velocity.x, st.velocity.z) : 0;
    const dx = vh > 1.2 ? st!.velocity!.x / vh : fx, dy = vh > 1.2 ? -st!.velocity!.z / vh : fy;
    return { x: p.x, y: -p.z, v, dx, dy, fx, fy };
  }

  /** Off-course and wrong-way warnings, with hysteresis (on after WARN_ON s, off after WARN_OFF s). */
  private warnings(dt: number, cur: { dx: number; dy: number }, off: number, d: number, lat: number) {
    const c = this.course.sample(this.s);
    const dot = cur.dx * c.tx + cur.dy * c.ty;
    const moving = cur.dx !== 0 || cur.dy !== 0;
    if (!this.wrongWay) { this.wrongT = moving && dot < WRONG_DOT ? this.wrongT + dt : 0; if (this.wrongT >= WARN_ON) { this.wrongWay = true; this.wrongT = 0; } }
    else { this.wrongT = dot > RIGHT_DOT ? this.wrongT + dt : 0; if (this.wrongT >= WARN_OFF) { this.wrongWay = false; this.wrongT = 0; } }
    if (!this.offCourse) { this.offT = off > OFF_COURSE ? this.offT + dt : 0; if (this.offT >= WARN_ON) { this.offCourse = true; this.offT = 0; } }
    else { this.offT = off < WARN_OFF_NEAR ? this.offT + dt : 0; if (this.offT >= WARN_OFF) { this.offCourse = false; this.offT = 0; } }
    // lat > 0: left of the line (facing along the course), so the line is to the right
    if (this.wrongWay) this.hud.setWarning('WRONG WAY', 'turn around: the course runs the other way');
    else if (this.offCourse) this.hud.setWarning('OFF COURSE', `the line is ${Math.round(d)} m to your ${lat > 0 ? 'right' : 'left'}`);
    else this.hud.setWarning(null);
  }

  /** the warning on screen for probes: 'wrong-way', 'off-course' or null */
  get warning(): 'wrong-way' | 'off-course' | null { return this.wrongWay ? 'wrong-way' : this.offCourse ? 'off-course' : null; }

  /** Per frame, after the player controller (so the chase camera wins). */
  update(dt: number) {
    dt = Math.min(dt, 0.05);
    if (this.online !== this.wasOnline) { this.wasOnline = this.online; this.onState(); }
    if (!this.online) this.local.tick();
    this.hud.tickCallout(this.clock());
    this.syncMap();
    if (this.phase === 'idle') return;
    const race = this.myRace();
    const nowS = this.now();
    if (!race || race.goAt == null) { this.endRun(); return; }

    // countdown and the go signal
    const toGo = race.goAt - nowS;
    if (this.phase === 'grid') {
      this.hud.setCountdown(toGo > 0 ? String(Math.ceil(toGo / 1000)) : null);
      this.hud.setTimer(null);
      if (toGo <= 0) {
        this.phase = 'racing';
        this.goLocal = (this.virtual ?? performance.now()) + toGo;
        this.buggy?.hold?.(false);
        this.hud.setCountdown('GO');
        this.goFlash = 1;
        // Hill 1: called once the GO has cleared the screen
        this.pendingStart = this.tracker.go();
        if (this.pendingStart) this.phaseLog.push({ id: this.pendingStart.id, s: Math.round(this.s * 10) / 10, ms: 0 });
      }
    } else if (this.goFlash > 0) {
      this.goFlash -= dt;
      if (this.goFlash <= 0) {
        this.hud.setCountdown(null);
        if (this.pendingStart && this.phase === 'racing') this.announce({ title: this.pendingStart.title, sub: this.pendingStart.sub, kind: 'push' });
        this.pendingStart = null;
      }
    }

    // drive: the stand-in buggy is stepped here (keyboard or bot); a real buggy drives itself and only gets pushed
    const prog = this.s;
    const before = this.pose();
    // the pushers don't push a buggy pointed back down the course (at once: their push would drive it the wrong way)
    const t0 = this.course.sample(prog);
    const backwards = !!before && this.phase === 'racing' && before.fx * t0.tx + before.fy * t0.ty < WRONG_DOT;
    // the rule the push force follows (with the launch off the line); the drawn pushers follow it too
    const pushing = this.phase === 'racing' && !backwards && (prog < this.course.start + 1 || pusherOn(this.course, prog, before?.v ?? 0));
    if (this.mock && this.phase !== 'grid') {
      const inp = this.bot ? this.bot.drive(this.mock.sim) : this.keyboardInput(dt, before?.v ?? 0, prog);
      // the Hill 1 pushers launch the buggy from the line
      if (prog < this.course.start + 1) inp.push = Math.max(inp.push, PUSHER.force);
      if (this.phase === 'done' || backwards) inp.push = 0;
      if (this.phase === 'done') inp.brake = Math.max(inp.brake, 0.6);
      this.mock.step(dt, inp);
    } else if (this.buggy && this.phase === 'racing') {
      this.buggy.push?.(backwards ? 0 : prog < this.course.start + 1 ? PUSHER.force : pusherForce(this.course, prog, before?.v ?? 0));
    }
    const cur = this.pose();
    if (!cur) return;
    const pr = this.course.project(cur.x, cur.y, this.s);
    this.s = pr.s;
    const here = this.course.sample(this.s);
    /** metres beyond the road edge (negative: on the road) */
    const off = pr.d - here.w / 2;

    // checkpoints, in order; several can fall in one step
    if (this.phase !== 'done') {
      const gates = this.course.gates;
      while (this.next < gates.length && this.course.crossed(gates[this.next], this.prev.x, this.prev.y, cur.x, cur.y)) {
        const g = gates[this.next];
        // the crossing point on the gate line
        const da = (this.prev.x - g.x) * g.tx + (this.prev.y - g.y) * g.ty, db = (cur.x - g.x) * g.tx + (cur.y - g.y) * g.ty;
        const t = da / (da - db || 1);
        const x = this.prev.x + (cur.x - this.prev.x) * t, y = this.prev.y + (cur.y - this.prev.y) * t;
        this.localSplits[this.next] = (this.virtual ?? performance.now()) - this.goLocal;
        if (this.raceId) this.send({ t: 'cp', race: this.raceId, i: this.next, x: Math.round(x * 100) / 100, y: Math.round(y * 100) / 100 });
        this.next++;
      }
    }
    this.prev = { x: cur.x, y: cur.y };

    // the pushers: Hill 1's at the bar on the grid, then whoever the push rule says, hand-offs and all
    const bar = this.buggy?.pushBar?.(this.barV) ?? this.barV.set(cur.x - cur.fx * 1.25, this.app.terrain.heightAt(cur.x, cur.y) + 0.62, -(cur.y - cur.fy * 1.25));
    const cf = this.crewFrame;
    cf.push = this.phase === 'grid' || pushing;
    cf.racing = this.phase === 'racing' && !backwards;
    cf.s = this.s; cf.lat = pr.lat; cf.v = cur.v; cf.fx = cur.fx; cf.fy = cur.fy;
    cf.bar = bar;
    this.crew.update(dt, cf);
    this.pushView += (this.crew.framing - this.pushView) * (1 - Math.exp(-dt * PUSH_VIEW_RATE));
    this.buggy?.pushView?.(this.pushView);

    // HUD
    const me = race.racers.find((x) => x.id === this.me);
    const running = this.phase === 'racing';
    this.hud.setTimer(me?.finishMs != null ? me.finishMs : running ? (this.virtual ?? performance.now()) - this.goLocal : null);
    this.hud.setSpeed(cur.v);

    // phases (callouts), warnings, the guide
    if (running) {
      for (const ph of this.tracker.update(this.s, off)) this.announcePhase(ph);
      this.warnings(dt, cur, off, pr.d, pr.lat);
    }
    if (this.phase !== 'done') {
      const ph = this.tracker.current;
      this.hud.setPhase(ph?.label ?? 'On the grid', ph?.kind === 'end' ? 'end' : ph?.kind ?? null);
      const g = this.course.gates[this.next];
      this.hud.setNext(g ? g.name : null, g ? g.s - this.s : 0);
      this.guide?.update(this.s, g ? this.next : -1, this.clock() / 1000);
    }
    const order = standings(race, (id) => (id === this.me ? this.s : this.remoteProgress(id)));
    this.hud.setPosition(Math.max(1, order.findIndex((x) => x.id === this.me) + 1), race.racers.length);
    this.renderSplits(me?.splits ?? []);

    if (this.mock) this.chaseCamera(dt);
    // after the finish: roll out, then back to walking
    if (this.phase === 'done' && (this.virtual ?? performance.now()) - this.doneAt > 4000) this.endRun();
  }

  private goFlash = 0;
  /** solo trials this client already sent 'start' for (store:race id) */
  private readonly autoStarted = new Set<string>();
  /** races this client left (never put back on their grid) */
  private readonly left = new Set<string>();

  private remoteProgress(id: string): number | undefined {
    const rp = this.players?.list().find((p) => (p.uid ?? p.id) === id);
    if (!rp) return undefined;
    const p = rp.state.position;
    return this.course.project(p.x, -p.z).s;
  }

  private keyboardInput(dt: number, v: number, s: number): BuggyInput {
    const k = this.keys;
    const want = (k.has('KeyA') || k.has('ArrowLeft') ? -1 : 0) + (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0);
    // steering ramps in and self-centres; less lock at speed
    const rate = want ? 2.2 : 3.5;
    this.steer += Math.max(-rate * dt, Math.min(rate * dt, want / (1 + v / 14) - this.steer));
    const brake = k.has('KeyS') || k.has('ArrowDown') || k.has('Space') ? 1 : 0;
    // compass heading turns clockwise: steer right (+) = heading increases
    return { steer: this.steer, brake, push: pusherForce(this.course, s, v) };
  }

  private chaseCamera(dt: number) {
    const b = this.mock!.sim;
    const fx = Math.sin(b.heading), fy = Math.cos(b.heading);
    // pushed: pulled back and up so the pusher and the buggy are both in frame
    const k = this.pushView, back = 6.5 + 1.8 * k, up = 2.2 + 1.0 * k;
    const want = this.tmpV.set(b.x - fx * back, b.z + up, -(b.y - fy * back));
    const gz = this.app.terrain.heightAt(want.x, -want.z) + 1.2;
    if (want.y < gz) want.y = gz;
    if (this.camPos.lengthSq() === 0) this.camPos.copy(want);
    else this.camPos.lerp(want, 1 - Math.exp(-dt * 6));
    const cam = this.app.camera;
    cam.position.copy(this.camPos);
    cam.lookAt(b.x + fx * 6, b.z + 0.6, -(b.y + fy * 6));
    const p = this.app.player;
    if (p?.feet) p.feet.set(b.x, b.z, -b.y);
  }

  private renderSplits(server: number[]) {
    const best = this.loadBest();
    const rows: SplitRow[] = [];
    this.course.gates.forEach((g, i) => {
      if (i === 0) return;
      const ms = server[i] ?? (this.localSplits[i] != null ? this.localSplits[i] : null);
      const b = best?.splits[i];
      rows.push({ name: g.name, ms, delta: ms != null && b != null ? ms - b : null });
    });
    this.hud.setSplits(best ? `SPLITS | best ${fmtTime(best.ms)}` : 'SPLITS', rows);
  }

  private loadBest(): { ms: number; splits: number[] } | null {
    try { return JSON.parse(localStorage.getItem(BEST_KEY) ?? 'null'); } catch { return null; }
  }

  private saveBest(splits: number[], ms: number) {
    const best = this.loadBest();
    if (best && best.ms <= ms) return;
    try { localStorage.setItem(BEST_KEY, JSON.stringify({ ms, splits })); } catch { /* ignore */ }
  }

  // ------------------------------------------------------------ test hooks

  /**
   * Deterministic offline time trial with the bot driving the stand-in buggy on the real terrain: steps the
   * controller at `dt` on a virtual clock and returns the offline store's (server-rule) result.
   */
  botTimeTrial(opts: { dt?: number; maxTime?: number; onStep?: (c: RaceController, step: number) => void } = {}) {
    const dt = opts.dt ?? 1 / 60, maxTime = opts.maxTime ?? 600;
    const saved = { shared: this.shared, spawn: this.spawnBuggy };
    this.shared = null;
    this.spawnBuggy = null;
    this.attach();
    this.virtual = 1_000_000;
    let steps = 0;
    try {
      this.solo();
      if (!this.mock) throw new Error('time trial did not start');
      this.bot = new BotDriver(this.course, 0);
      for (let t = 0; t < maxTime && this.phase !== 'idle'; t += dt) {
        this.virtual += dt * 1000;
        this.update(dt);
        steps++;
        opts.onStep?.(this, steps);
        if (this.phase === 'done') break;
      }
      const race = this.myRace();
      const me = race?.racers.find((x) => x.id === this.me);
      return {
        race: race?.id, status: me?.status, reason: me?.reason ?? null, finishMs: me?.finishMs ?? null, time: fmtTime(me?.finishMs),
        splits: this.course.gates.map((g, i) => ({ id: g.id, ms: me?.splits[i] ?? null })), steps,
        leaderboard: this.state?.leaderboard.slice(0, 3),
        phases: this.phaseLog.slice(),
      };
    } finally {
      this.bot = null;
      // a trial that didn't finish is abandoned, so it can't come back as a live race
      if (this.raceId && this.myRace()?.status !== 'finished') this.send({ t: 'leave', race: this.raceId });
      this.endRun();
      this.raceId = null;
      this.virtual = null;
      // its callout was timed on the virtual clock: don't leave it up on the real one
      this.hud.clearCallout();
      this.shared = saved.shared;
      this.spawnBuggy = saved.spawn;
      this.attach();
    }
  }

  /**
   * Test hook (probes, screenshots): during a run, put the buggy at arc length `s` (`lat` m left of the line,
   * `reverse` pointing back down the course) and the run's bookkeeping with it: the next checkpoint is the first one
   * ahead, and the phase is the one before `s` when `announce` (so the next update calls the phase at `s`), else
   * the one at `s`. Checkpoints jumped over are not reported, so the run can't finish after this.
   */
  debugPlace(s: number, opts: { lat?: number; reverse?: boolean; announce?: boolean } = {}) {
    if (!this.buggy || (this.phase !== 'racing' && this.phase !== 'grid')) return false;
    const p = this.course.sample(s);
    const lat = opts.lat ?? 0;
    const x = p.x - p.ty * lat, y = p.y + p.tx * lat;
    let heading = (Math.atan2(p.tx, p.ty) * 180) / Math.PI;
    if (opts.reverse) heading += 180;
    const at = new THREE.Vector3(x, this.app.terrain.heightAt(x, y), -y);
    this.buggy.place?.(at, heading);
    this.s = s;
    this.prev = { x, y };
    this.next = this.course.gates.findIndex((g) => g.s > s);
    if (this.next < 0) this.next = this.course.gates.length;
    this.tracker.seek(s);
    if (opts.announce && this.tracker.index > 0) this.tracker.index--;
    this.pendingStart = null;
    this.goFlash = 0;
    this.hud.setCountdown(null);
    this.wrongWay = this.offCourse = false;
    this.wrongT = this.offT = 0;
    return true;
  }

  dispose() {
    this.endRun();
    this.unsub?.();
    this.crew.dispose();
    this.hud.dispose();
  }
}
