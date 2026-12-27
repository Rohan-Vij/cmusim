import * as THREE from 'three';
import streetData from '../../data/race/street_course.json';
import type { MapCourse } from '../ui/minimap';
import type { BuggyHandle, PlayersSource, SharedStateClient, SpawnBuggy } from './contracts';
import { Course, fmtTime, standings, type CourseData, type Race, type RaceOp, type RaceState } from './core';
import { boardRows, Gaps, gapText, turnList } from './gaps';
import { findBends, SIGN_TURN, type CourseGuide, type GuideStyle } from './guide';
import type { LobbyView, RaceHud } from './hud';
import { LocalRaceStore } from './localShared';
import type { RaceApp } from './session';
import { StreetHud } from './streetHud';

/**
 * The race car's race: one lap through Oakland and campus (data/race/street_course.json) with the city's traffic left where it
 * is. The rules, the server's timing and the leaderboard are the buggy race's own (src/race/core.ts) under a second key,
 * 'street-race'; so are the lobby, countdown, banners and warnings (the same RaceHud: only one race is on at a time) and the
 * guide on the road. What stands on the screen while racing is its own: src/race/streetHud.ts.
 * Vehicles near the grid are taken off as the view cuts to it; after that they are nobody's: they brake for you when they can.
 * The traffic is each player's own, so racers do not meet the same cars.
 */

export const STREET_KEY = 'street-race';
const BEST = 'cmusim:street-race:best', OFFLINE = 'cmusim:street-race:offline';
const KEYS = 'W: drive | S: brake, then back up | Space: handbrake | A/D or arrows: steer | E: back on the road | C: camera | H: lights | R: lobby (leave a race there). Traffic is real and does not know about the race.';
/** off the line by this much (m): the street and a bit; and how long before it is said (s) */
const OFF = 16, SAY = 0.7;
/** E puts you back at a standstill, for this long (s) */
const RESET_HOLD = 1.5;
/** vehicles nearer the start line than this go when the grid forms (m) */
const CLEAR = 55;

export interface StreetOptions {
  shared?: SharedStateClient | null;
  players?: PlayersSource | null;
  spawnCar?: SpawnBuggy | null;
  name: () => string;
  hud: RaceHud;
  /** the height of the road at local x, y, from about `near`: decks too */
  road: (x: number, y: number, near: number) => number;
  guide: (course: Course, ground: (x: number, y: number) => number, style: GuideStyle) => CourseGuide;
  clearTraffic?: (x: number, y: number, r: number) => void;
  /** the lobby is to be drawn again */
  changed: () => void;
}

export function streetCourse(): Course { return new Course(streetData as unknown as CourseData); }

export class StreetRace {
  readonly course = streetCourse();
  phase: 'idle' | 'grid' | 'racing' | 'done' = 'idle';
  private raceId: string | null = null;
  private readonly local: LocalRaceStore;
  private readonly guide: CourseGuide;
  private car: BuggyHandle | null = null;
  private next = 0;
  private s = 0;
  private readonly at = { x: 0, y: 0 };
  private goLocal = 0;
  private doneAt = 0;
  private go = 0;
  private held = 0;
  private skew = 0;
  private offT = 0;
  private wrongT = 0;
  private splits: number[] = [];
  private online = false;
  private readonly left = new Set<string>();
  private readonly started = new Set<string>();
  private readonly offs: (() => void)[] = [];
  /** road height along the course (decks too), read once at the first race */
  private z: Float32Array | null = null;
  private mapKey = '';
  private mapLine: Float32Array | null = null;
  private readonly f = new THREE.Vector3();
  private readonly panels = new StreetHud();
  private readonly gaps = new Gaps();
  private readonly turns = turnList(findBends(this.course), this.course.data.sections, SIGN_TURN);
  private boardT = 0;

  constructor(private readonly app: RaceApp, private readonly o: StreetOptions) {
    this.local = new LocalRaceStore(this.course, () => Date.now(), STREET_KEY, OFFLINE);
    this.guide = o.guide(this.course, (x, y) => this.ground(x, y), 'paint');
    const listen = (src: SharedStateClient) => src.subscribe(STREET_KEY, (value, op) => {
      if (src !== this.store) return;
      const st = value as RaceState | undefined;
      if (st && op && this.isOnline) this.skew = st.now - Date.now();
      this.onState();
    });
    this.offs.push(listen(this.local));
    if (o.shared) {
      this.offs.push(listen(o.shared));
      const rej = (o.shared as { onReject?(cb: (key: string, code: string) => void): () => void }).onReject;
      if (rej) this.offs.push(rej.call(o.shared, (key, code) => {
        if (key !== STREET_KEY) return;
        o.hud.toast(code === 'rate' ? 'Too many race actions at once: try again in a moment' : "That didn't work: the race started, filled up or closed", 3000);
      }));
    }
  }

  // ------------------------------------------------------------ lobby
  private get isOnline() { return !!this.o.shared && this.o.shared.connected !== false; }
  private get store(): SharedStateClient { return this.isOnline ? this.o.shared! : this.local; }
  private get me() { return String(this.store.id ?? 'local'); }
  private get state() { return this.store.get<RaceState>(STREET_KEY); }
  private now() { return Date.now() + (this.isOnline ? this.skew : 0); }
  private send(op: RaceOp) { this.store.send(STREET_KEY, op); }

  current(): Race | null {
    const mine = (this.state?.races ?? []).filter((r) => r.racers.some((x) => x.id === this.me));
    return mine.find((r) => r.status !== 'finished') ?? mine.find((r) => r.id === this.raceId) ?? null;
  }
  /** in a race or its lobby */
  get engaged() { const r = this.current(); return this.phase !== 'idle' || (!!r && r.status !== 'finished' && r.racers.some((x) => x.id === this.me && x.status === 'racing')); }

  solo() { this.send({ t: 'create', name: this.o.name(), solo: true }); }
  create() { this.send({ t: 'create', name: this.o.name() }); }
  join(id: string) { this.send({ t: 'join', race: id, name: this.o.name() }); }
  start() { const r = this.current(); if (r) this.send({ t: 'start', race: r.id }); }
  leave() {
    const id = this.current()?.id ?? this.raceId;
    if (id) { this.left.add(id); this.send({ t: 'leave', race: id }); }
    this.end();
    this.raceId = null;
    this.o.changed();
  }

  view(): Omit<LobbyView, 'tabs'> {
    return {
      title: 'STREET RACE', online: this.isOnline, me: this.me, races: this.state?.races ?? [], current: this.current(), leaderboard: this.state?.leaderboard ?? [], driveKeys: KEYS,
      courseLine: `${(this.course.length / 1609.344).toFixed(1)} mi | CMR race car, real traffic | Forbes, Morewood, Fifth, Bigelow, Schenley Dr, Tech St, Margaret Morrison`,
    };
  }

  private onState() {
    const race = this.current(), mine = race?.racers.find((x) => x.id === this.me);
    if (race && race.status !== 'finished') this.raceId = race.id;
    if (race?.solo && race.status === 'lobby' && race.host === this.me && !this.started.has(`${this.isOnline}:${race.id}`)) {
      this.started.add(`${this.isOnline}:${race.id}`);
      this.start();
      return;
    }
    if (race && mine) {
      if (mine.status === 'racing' && !this.left.has(race.id) && (race.status === 'countdown' || race.status === 'running') && this.phase === 'idle') this.grid(mine.lane);
      else if (this.phase === 'grid' || this.phase === 'racing') {
        if (mine.status === 'finished') this.finish(race, mine.finishMs!, mine.splits);
        else if (mine.status !== 'racing') { this.o.hud.callout({ title: mine.status.toUpperCase(), sub: mine.reason ?? 'out of the race', kind: 'bad' }, performance.now(), 3000); this.over(); }
      }
    }
    this.o.changed();
  }

  // ------------------------------------------------------------ the run
  private ground(x: number, y: number) {
    const t = this.app.terrain.heightAt(x, y);
    if (!this.z) return t;
    const i = this.course.project(x, y, this.s, 160).s / this.course.step, k = Math.min(this.z.length - 2, Math.floor(i)), z = this.z[k] + (this.z[k + 1] - this.z[k]) * (i - k);
    return z > t + 0.5 ? z : t;
  }

  private grid(lane: number) {
    const slot = this.course.gridSlot(lane), hud = this.o.hud;
    if (!this.z) {
      let z = this.app.terrain.heightAt(this.course.xs[0], this.course.ys[0]);
      this.z = Float32Array.from(this.course.xs, (x, i) => (z = this.o.road(x, this.course.ys[i], z)));
    }
    this.car?.dispose?.();
    if (!this.o.spawnCar) return;
    const st = this.course.sample(this.course.start);
    this.o.clearTraffic?.(st.x, st.y, CLEAR);
    this.car = this.o.spawnCar(new THREE.Vector3(slot.x, this.app.terrain.heightAt(slot.x, slot.y), -slot.y), slot.heading);
    this.car.enter?.();
    this.car.hold?.(true);
    this.phase = 'grid'; this.next = 0; this.s = slot.s; this.at.x = slot.x; this.at.y = slot.y;
    this.splits = []; this.go = this.held = this.offT = this.wrongT = 0;
    hud.showLobby(null);
    this.gaps.clear(); this.boardT = 0;
    this.panels.show(true);
    document.documentElement.dataset.street = ''; // (small screens: the map goes below the panel)
    this.guide.setVisible(true);
  }

  /** E: at a standstill on the line, where you left it */
  reset() {
    if (this.phase !== 'racing' || !this.car) return;
    const p = this.course.sample(this.s);
    // (the height it is put at tells the car a deck from the ground below it)
    this.car.place?.(new THREE.Vector3(p.x, this.ground(p.x, p.y), -p.y), (Math.atan2(p.tx, p.ty) * 180) / Math.PI);
    this.at.x = p.x; this.at.y = p.y;
    this.car.hold?.(true);
    this.held = RESET_HOLD;
    this.o.hud.toast('Back on the road', RESET_HOLD * 1000);
  }

  private finish(race: Race, ms: number, splits: number[]) {
    const pos = standings(race).findIndex((x) => x.id === this.me) + 1, best = this.best();
    this.o.hud.callout({ title: 'FINISH', sub: `${fmtTime(ms)}${race.racers.length > 1 ? ` | P${pos} of ${race.racers.length}` : !best || ms < best.ms ? ' | your best' : ' | time trial'}`, kind: 'end' }, performance.now(), 3500);
    if (!best || ms < best.ms) try { localStorage.setItem(BEST, JSON.stringify({ ms, splits })); } catch { /* blocked storage */ }
    this.over();
  }
  private best(): { ms: number; splits: number[] } | null { try { return JSON.parse(localStorage.getItem(BEST) ?? 'null'); } catch { return null; } }

  private over() {
    this.phase = 'done'; this.doneAt = performance.now();
    this.guide.setVisible(false);
    this.panels.hideTurn();
    this.o.hud.setWarning(null); this.o.hud.setCountdown(null);
  }

  /** the race lets go of the car: you stay in it */
  private end() {
    if (this.phase === 'idle') return;
    this.phase = 'idle';
    this.car?.hold?.(false);
    this.car?.release?.();
    this.car = null;
    this.guide.setVisible(false);
    this.o.hud.setCountdown(null);
    this.o.hud.setWarning(null);
    this.panels.show(false);
    delete document.documentElement.dataset.street;
    this.map(null);
  }

  /** Per frame, after the car. */
  update(dt: number) {
    if (this.online !== this.isOnline) { this.online = this.isOnline; this.onState(); }
    if (!this.isOnline) this.local.tick();
    if (this.phase === 'idle') return;
    const race = this.current(), hud = this.o.hud, t = performance.now(), st = this.car?.getState?.();
    if (!race || race.goAt == null || !st) { this.end(); return; }
    const toGo = race.goAt - this.now();
    if (this.phase === 'grid') {
      hud.setCountdown(toGo > 0 ? String(Math.ceil(toGo / 1000)) : null);
      if (toGo <= 0) { this.phase = 'racing'; this.goLocal = t + toGo; this.car!.hold?.(false); hud.setCountdown('GO'); this.go = 1; }
    } else if (this.go > 0 && (this.go -= dt) <= 0) hud.setCountdown(null);
    if (this.held > 0 && (this.held -= dt) <= 0) this.car!.hold?.(false);

    const x = st.position.x, y = -st.position.z, c = this.course, pr = c.project(x, y, this.s, 90);
    this.s = pr.s;
    if (this.phase === 'racing') {
      while (this.next < c.gates.length && c.crossed(c.gates[this.next], this.at.x, this.at.y, x, y)) {
        this.splits[this.next] = t - this.goLocal;
        this.send({ t: 'cp', race: race.id, i: this.next++, x: Math.round(x * 100) / 100, y: Math.round(y * 100) / 100 });
        if (this.phase !== 'racing') break; // (offline the answer is there at once)
      }
    }
    this.at.x = x; this.at.y = y;

    const mine = race.racers.find((r) => r.id === this.me), running = this.phase === 'racing', g = this.phase === 'done' ? undefined : c.gates[this.next];
    if (this.phase !== 'done') {
      const turn = this.turns.find((q) => (q.from + q.to) / 2 > this.s) ?? null;
      this.panels.setTurn(turn, (turn ? turn.from : c.finish) - this.s, (st.speed ?? 0) * 2.23694);
    }
    if (this.phase !== 'done') this.guide.update(this.s, g ? this.next : -1, t / 1000);
    if (running) this.warn(dt, pr.d, pr.lat, st);
    const best = this.best();
    this.panels.setTime(mine?.finishMs ?? (running ? t - this.goLocal : null), c.gates.slice(1).flatMap((q) => {
      const ms = mine?.splits[q.i] ?? this.splits[q.i], b = best?.splits[q.i];
      return ms == null ? [] : [{ name: q.name, ms, delta: b != null ? ms - b : null }];
    }));
    this.leaderboard(race, t / 1000, best?.ms ?? null);
    this.map(g && this.next > 0 && this.next < c.gates.length - 1 ? g : null);
    if (this.phase === 'done' && t - this.doneAt > 5000) this.end();
  }

  /** who is where, a few times a second; alone: the times to beat */
  private leaderboard(race: Race, t: number, best: number | null) {
    if (t < this.boardT) return;
    this.boardT = t + 0.25;
    if (race.racers.length < 2) {
      const top = this.state?.leaderboard[0];
      this.panels.setBoard([{ place: '', name: 'Time trial', gap: '', me: true }, { place: '', name: 'Your best', gap: best != null ? fmtTime(best) : 'none yet' },
        ...(top ? [{ place: '', name: `Record: ${top.name}`, gap: fmtTime(top.ms) }] : [])]);
      return;
    }
    const at = new Map<string, number>(), live = this.phase !== 'grid';
    for (const r of race.racers) {
      const s = r.id === this.me ? this.s : this.progress(r.id);
      if (s == null) continue;
      at.set(r.id, s);
      if (live && r.status === 'racing') this.gaps.note(r.id, s, t);
    }
    const order = standings(race, (id) => at.get(id)), me = Math.max(0, order.findIndex((r) => r.id === this.me)), shown = boardRows(order.length, me, this.panels.rows);
    this.panels.setBoard(shown.map((i, k) => {
      const r = order[i], s = at.get(r.id);
      return { place: String(i + 1), name: r.id === this.me ? 'You' : r.name, me: r.id === this.me, skip: k > 0 && i > shown[k - 1] + 1,
        gap: live ? gapText(r, i, order[0], i && s != null ? this.gaps.behind(order[0].id, s, t) : null) : '' };
    }));
  }

  private warn(dt: number, d: number, lat: number, st: { velocity?: THREE.Vector3; speed?: number }) {
    const p = this.course.sample(this.s), v = st.velocity;
    this.offT = d > OFF ? this.offT + dt : 0;
    // (backing out of a wall is not a wrong way)
    if (this.car?.object) this.f.set(0, 0, -1).applyQuaternion(this.car.object.quaternion);
    this.wrongT = v && (st.speed ?? 0) > 3 && v.x * p.tx - v.z * p.ty < -1.5 && this.f.x * p.tx - this.f.z * p.ty < -0.3 ? this.wrongT + dt : 0;
    if (this.wrongT > SAY) this.o.hud.setWarning('WRONG WAY', 'turn around: the course runs the other way');
    else if (this.offT > SAY) this.o.hud.setWarning('OFF COURSE', `the line is ${Math.round(d)} m to your ${lat > 0 ? 'right' : 'left'} | E: back on the road`);
    else this.o.hud.setWarning(null);
  }

  private progress(id: string) {
    const p = this.o.players?.list().find((q) => (q.uid ?? q.id) === id)?.state.position;
    if (!p) return undefined;
    // (the line passes the start twice: the checkpoints say which time it is)
    const r = this.current()?.racers.find((q) => q.id === id), g = this.course.gates;
    const a = g[Math.max(0, (r?.next ?? 0) - 1)].s, b = g[Math.min(g.length - 1, r?.next ?? 0)].s;
    return this.course.project(p.x, -p.z, (a + b) / 2, (b - a) / 2 + 40).s;
  }

  /** the course on the maps while it runs; the buggy race's faint line comes back by itself */
  private map(next: { id: string; x: number; y: number; name: string } | null) {
    const key = this.phase === 'idle' ? '' : `on:${next?.id ?? ''}`;
    const m = (globalThis as { cmusim?: { minimap?: { setCourse?(c: MapCourse | null): void } } }).cmusim?.minimap;
    if (key === this.mapKey || !m?.setCourse) return;
    this.mapKey = key;
    if (!key) return;
    const c = this.course;
    if (!this.mapLine) {
      const p: number[] = [];
      for (let s = c.start; s <= c.finish; s += 4) { const q = c.sample(s); p.push(q.x, q.y); }
      this.mapLine = new Float32Array(p);
    }
    const st = c.sample(c.start);
    m.setCourse({ line: this.mapLine, mode: 'race', marks: [{ x: st.x, y: st.y, kind: 'start', label: 'START / FINISH' }, ...(next ? [{ x: next.x, y: next.y, kind: 'next' as const, label: next.name }] : [])] });
  }

  dispose() { this.end(); for (const f of this.offs) f(); this.guide.dispose(); this.panels.dispose(); }
}
