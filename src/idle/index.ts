import * as THREE from 'three';
import tourJson from '../../data/idle_tour.json';
import { BAKE_HZ, bakeLength, bakeShot, poseAt, resolveTour, shotFocus, STRIDE, type TourJson, type TourShot } from './shots';
import './idle.css';

/**
 * Sit and watch: after a while with no input (src/app/idle.ts decides when, and loads this chunk), the camera leaves
 * the player and drifts through views of the campus (data/idle_tour.json, validated by scripts/idle-tour.mjs and
 * validate() below), with a dip to black between shots and the place's name as a caption. The first input of any kind
 * only brings the player back: it never reaches the game (no jump, step, click, web or spray), and the camera, the
 * first / third person view and the pointer lock are exactly what they were.
 *
 * How it shares the camera with the player: the player, its avatar and multiplayer run as usual every frame on the
 * player's own camera pose (restoreFrame(), called before player.update(), puts it back), so the controller, the
 * heading other players see and the third-person rig never notice; the tour then places the camera for the render
 * (frame(), after the play layer and before the streaming and render passes, which all key off the camera). Everything
 * that streams by distance follows the camera, so the shots draw whole; the hero LOD0s of the next shot are streamed
 * in during the current one (HeroManager.setFocus).
 *
 * Allocation-free per frame: each shot is baked once (shots.ts bakeShot) into a shared table, and the fade writes
 * one of 33 prebuilt opacity strings.
 */
export interface TourDeps {
  camera: THREE.PerspectiveCamera;
  /** the player: its pointer lock (controls), the held keys to drop (motor.keyboard), the collider for validate() */
  player: {
    controls: THREE.EventDispatcher<{ lock: object; unlock: object }> & { isLocked: boolean };
    motor: { keyboard: { clear(): void } } | null;
    collider: { raycastFirst(ray: THREE.Ray, side?: THREE.Side, near?: number, far?: number): THREE.Intersection | null } | null;
  };
  /** the third-person rig: switched to third person for the tour (first person hides the avatar's head) */
  rig: { mode: 'first' | 'third'; setMode(m: 'first' | 'third'): void };
  terrain: { heightAt(x: number, y: number): number };
  places: Record<string, { x: number; y: number; alt?: number }>;
  /** the hero streamer (src/heroes/manager.ts) */
  heroes: { setFocus(points: readonly THREE.Vector3[] | null): void } | null;
  /** tree crowns (src/avatar/crowns.ts), for validate() */
  crowns: { contains(p: THREE.Vector3): boolean } | null;
  /** still fine to be away: no panel, walking, the pointer held (the tour ends the moment this turns false) */
  eligible(): boolean;
  /** told when the tour ends (the idle clock restarts) */
  onEnd(): void;
}

export interface Tour {
  readonly active: boolean;
  /** the shot on screen (null between, or off) */
  readonly shot: string | null;
  start(opts?: { first?: string }): void;
  stop(): void;
  /** before player.update(): the player's own camera pose back */
  restoreFrame(): void;
  /** after the play layer: the tour's camera for this frame */
  frame(dt: number): void;
  /** jump to a shot at a time (tests and screenshots; `hold` stops the clock there): the tour must be active */
  seek(id: string, t: number, hold?: boolean): boolean;
  ids(): string[];
  /** every shot sampled against the real colliders, the terrain and the tree crowns */
  validate(): ValidateReport;
}

export interface ValidateReport { shots: number; samples: number; fails: { id: string; t: number; what: string }[] }

/** seconds: the first fade to black over the player's view, and each shot's fade in / out */
const INTRO = 0.9, FADE_IN = 1.1, FADE_OUT = 1.1;
/** the caption: in at CAP_IN s into a shot, out CAP_OUT s before its end */
const CAP_IN = 1.4, CAP_OUT = 2.2;
/** the "move or press any key" hint shows for this long at the start */
const HINT_S = 5;
/** px of mouse travel that count as moving it (a desk knock is less) */
const MOUSE_PX = 8;
/** after the exit, the same gesture's follow-up events (mouseup, click, the touch's compat mouse) are dropped this long (ms) */
const TAIL_MS = 400;
/** ms past the last tail before the listeners go (events of a long frame arrive late) */
const UNLISTEN_SLACK = 1000;
// ...and in frames: a wheel gesture lasts until this many frames pass with no wheel, however long a frame takes
// (a stalled frame delivers a burst of notches late and far apart; they are still the one gesture)
const WHEEL_FRAMES = 4;
/** the camera never goes below this over the terrain (validated far above it) */
const FLOOR = 0.8;
const FADES = Array.from({ length: 33 }, (_, i) => (i / 32).toFixed(3));

const _look = new THREE.Vector3();
const _pose = new Float32Array(STRIDE);

export function createTour(d: TourDeps): Tour {
  const cam = d.camera;
  const shots: TourShot[] = resolveTour(tourJson as TourJson, {
    ground: (x, y) => d.terrain.heightAt(x, y),
    place: (n) => d.places[n] ?? null,
  });
  const focusOf = shots.map((s) => shotFocus(s, 5).map((p) => new THREE.Vector3(p[0], p[1], p[2])));
  const maxLen = Math.max(...shots.map(bakeLength));
  const table = new Float32Array(maxLen * STRIDE);
  const focus: THREE.Vector3[] = [];

  // ---- DOM: the black, the caption and the hint (src/idle/idle.css)
  const root = document.createElement('div');
  root.id = 'idle-tour';
  root.innerHTML = '<div class="it-black"></div><div class="it-cap"><b></b><small></small></div><div class="it-hint"></div>';
  document.body.append(root);
  const black = root.querySelector<HTMLElement>('.it-black')!;
  const cap = root.querySelector<HTMLElement>('.it-cap')!;
  const capTitle = cap.querySelector('b')!, capSub = cap.querySelector('small')!;
  const hint = root.querySelector<HTMLElement>('.it-hint')!;
  const html = document.documentElement;

  // ---- state
  let active = false;
  let phase: 'intro' | 'shot' = 'intro';
  let cur = -1, n = 0, t = 0, since = 0;
  let capOn = false, hintOn = false, fadeIdx = -1;
  let wasFirst = false, switched = false;
  let hold = false;
  const saved = { pos: new THREE.Vector3(), rx: 0, ry: 0, rz: 0, order: 'YXZ' as THREE.EulerOrder, fov: 50 };
  // shuffled order, never the same shot twice running, and kinds alternating where the bag allows
  let bag: number[] = [];
  let last = -1;
  const pick = (first?: string): number => {
    const f = first ? shots.findIndex((s) => s.id === first) : -1;
    if (f >= 0) { bag = bag.filter((i) => i !== f); return f; }
    if (!bag.length) bag = shots.map((_, i) => i).filter((i) => i !== last);
    const prevKind = last >= 0 ? shots[last].kind : null;
    // the opening shot is high up: the LOD1 shells carry it while the next shot's heroes stream in
    const want = last < 0 ? bag.filter((i) => shots[i].kind === 'aerial') : bag.filter((i) => shots[i].kind !== prevKind);
    const from = want.length ? want : bag;
    const i = from[Math.floor(Math.random() * from.length)];
    bag.splice(bag.indexOf(i), 1);
    return i;
  };
  let next = -1;

  const setFade = (a: number) => {
    const i = Math.round(Math.min(Math.max(a, 0), 1) * 32);
    if (i === fadeIdx) return;
    fadeIdx = i;
    black.style.opacity = FADES[i];
  };
  const setCap = (on: boolean) => { if (on !== capOn) { capOn = on; cap.classList.toggle('on', on); } };
  const setHint = (on: boolean) => { if (on !== hintOn) { hintOn = on; hint.classList.toggle('on', on); } };

  const begin = (i: number) => {
    // first person hides the avatar's head: third person while away (from the first shot on, under the black)
    if (wasFirst && !switched) { d.rig.setMode('third'); switched = true; }
    cur = i;
    last = i;
    phase = 'shot';
    t = 0;
    n = bakeShot(shots[i], table);
    capTitle.textContent = shots[i].title;
    capSub.textContent = shots[i].sub;
    setCap(false);
    next = pick();
    // stream this shot and the next: their heroes' LOD0 come in now and stay until the shot after
    focus.length = 0;
    focus.push(...focusOf[i], ...focusOf[next]);
    d.heroes?.setFocus(focus);
  };

  // ---- input: the first one ends the tour and is eaten, with the rest of its gesture
  let mouseAcc = 0, mouseAt = 0;
  let tailUntil = 0, wheelUntil = 0, moveUntil = 0, pointerDown = false;
  const heldKeys = new Set<string>();
  let listening = false;
  // frames counted only while a tail is being eaten (from the exit until the listeners go)
  let tick = 0, wheelTick = -1e9, ticking = 0;
  const onTick = () => { tick++; ticking = listening && !active ? requestAnimationFrame(onTick) : 0; };
  const wheelGesture = () => tick - wheelTick < WHEEL_FRAMES;
  const eat = (e: Event) => { e.stopImmediatePropagation(); if (e.cancelable) e.preventDefault(); };
  const browserKey = (e: KeyboardEvent) => e.ctrlKey || e.metaKey || e.altKey || /^F\d+$/.test(e.code);
  // an event from before the start belongs to the gesture that started it (the touch menu's WATCH: its touchstart
  // follows the pointerdown that sent N): eaten, but it doesn't end the tour
  let startedAt = 0;
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.repeat) { if (active || heldKeys.has(e.code)) eat(e); return; }
    if (!active) return;
    if (e.timeStamp < startedAt) { eat(e); return; }
    heldKeys.add(e.code);
    e.stopImmediatePropagation();
    if (!browserKey(e)) e.preventDefault(); // F5, F11, Ctrl+R still work (and still bring you back)
    stop();
  };
  const onKeyUp = (e: KeyboardEvent) => { heldKeys.delete(e.code); maybeUnlisten(); };
  const onDown = (e: Event) => {
    const now = e.timeStamp; // input time: a busy frame may deliver the gesture late
    if (active) { eat(e); if (e.timeStamp >= startedAt) { pointerDown = true; tailUntil = now + TAIL_MS; stop(); } return; }
    if (now < tailUntil || pointerDown) { pointerDown = true; tailUntil = now + TAIL_MS; eat(e); }
  };
  const onUp = (e: Event) => {
    const now = e.timeStamp; // input time: a busy frame may deliver the gesture late
    if (active) { eat(e); return; }
    if (pointerDown || now < tailUntil) {
      eat(e);
      if (e.type === 'pointerup' || e.type === 'mouseup' || e.type === 'touchend' || e.type === 'pointercancel') { pointerDown = false; tailUntil = now + TAIL_MS; }
      maybeUnlisten();
    }
  };
  const onTail = (e: Event) => { if (active || pointerDown || e.timeStamp < tailUntil) eat(e); };
  const onWheel = (e: WheelEvent) => {
    const now = e.timeStamp; // input time: a busy frame may deliver the gesture late
    if (active) { wheelUntil = now + TAIL_MS; wheelTick = tick; eat(e); if (e.timeStamp >= startedAt) stop(); return; }
    // the rest of the notches, and a trackpad's momentum scroll: one gesture
    if (now < wheelUntil || wheelGesture()) { wheelUntil = now + TAIL_MS; wheelTick = tick; eat(e); }
  };
  const onMove = (e: MouseEvent) => {
    const now = e.timeStamp; // input time: a busy frame may deliver the gesture late
    if (!active) { if (now < moveUntil) eat(e); return; }
    eat(e); // the camera is the tour's: no mouse look behind it
    if (now - mouseAt > 500) mouseAcc = 0;
    mouseAt = now;
    mouseAcc += Math.abs(e.movementX || 0) + Math.abs(e.movementY || 0);
    if (mouseAcc > MOUSE_PX && since > 0.3) { moveUntil = now + 150; stop(); }
  };
  const onUnlock = () => { if (active) stop(); };
  const LISTEN: [string, EventListener, AddEventListenerOptions][] = [
    ['keydown', onKeyDown as EventListener, { capture: true }],
    ['keyup', onKeyUp as EventListener, { capture: true }],
    ['pointerdown', onDown, { capture: true }],
    ['mousedown', onDown, { capture: true }],
    ['touchstart', onDown, { capture: true, passive: false }],
    ['pointerup', onUp, { capture: true }],
    ['pointercancel', onUp, { capture: true }],
    ['mouseup', onUp, { capture: true }],
    ['touchend', onUp, { capture: true, passive: false }],
    ['pointermove', onTail, { capture: true }],
    ['touchmove', onTail, { capture: true, passive: false }],
    ['click', onTail, { capture: true }],
    ['auxclick', onTail, { capture: true }],
    ['dblclick', onTail, { capture: true }],
    ['contextmenu', onTail, { capture: true }],
    ['wheel', onWheel as EventListener, { capture: true, passive: false }],
    ['mousemove', onMove as EventListener, { capture: true }],
  ];
  const listen = () => {
    if (listening) return;
    listening = true;
    for (const [type, fn, o] of LISTEN) addEventListener(type, fn, o);
    d.player.controls.addEventListener('unlock', onUnlock);
  };
  // the listeners stay a moment after the exit, for the gesture's tail, then go: nothing runs while the tour is off
  let unlistenTimer = 0;
  function maybeUnlisten() {
    if (active || !listening) return;
    clearTimeout(unlistenTimer);
    const wait = Math.max(tailUntil, wheelUntil, moveUntil) + UNLISTEN_SLACK - performance.now();
    if (pointerDown || heldKeys.size || wait > 0 || wheelGesture()) { unlistenTimer = window.setTimeout(maybeUnlisten, Math.max(wait, 100) + 20); return; }
    listening = false;
    for (const [type, fn, o] of LISTEN) removeEventListener(type, fn, o);
    if (ticking) { cancelAnimationFrame(ticking); ticking = 0; }
    d.player.controls.removeEventListener('unlock', onUnlock);
  }

  function start(opts: { first?: string } = {}) {
    if (active || !d.eligible()) return;
    active = true;
    startedAt = performance.now();
    hold = false;
    saved.pos.copy(cam.position);
    saved.rx = cam.rotation.x; saved.ry = cam.rotation.y; saved.rz = cam.rotation.z; saved.order = cam.rotation.order;
    saved.fov = cam.fov;
    wasFirst = d.rig.mode === 'first';
    switched = false;
    d.player.motor?.keyboard.clear(); // a key held when N went down stops walking
    heldKeys.clear();
    pointerDown = false;
    mouseAcc = 0;
    listen();
    phase = 'intro';
    t = 0; since = 0; cur = -1;
    bag = [];
    last = -1;
    next = pick(opts.first);
    // stream the first shot during the fade
    focus.length = 0;
    focus.push(...focusOf[next]);
    d.heroes?.setFocus(focus);
    fadeIdx = -1;
    setFade(0);
    capOn = true; setCap(false);
    hint.textContent = html.classList.contains('touch') ? 'tap to return' : 'move or press any key to return';
    html.classList.add('idle-tour');
    root.classList.add('on');
    setHint(true);
  }

  function stop() {
    if (!active) return;
    active = false;
    cam.position.copy(saved.pos);
    cam.rotation.set(saved.rx, saved.ry, saved.rz, saved.order);
    if (cam.fov !== saved.fov) { cam.fov = saved.fov; cam.updateProjectionMatrix(); }
    cam.updateMatrixWorld();
    if (switched) d.rig.setMode('first');
    switched = false;
    d.heroes?.setFocus(null);
    focus.length = 0;
    html.classList.remove('idle-tour');
    root.classList.remove('on');
    setCap(false);
    setHint(false);
    fadeIdx = -1;
    black.style.opacity = '0';
    cur = -1;
    d.onEnd();
    if (!ticking) ticking = requestAnimationFrame(onTick);
    maybeUnlisten();
  }

  function restoreFrame() {
    if (!active) return;
    cam.position.copy(saved.pos);
    cam.rotation.set(saved.rx, saved.ry, saved.rz, saved.order);
  }

  function place() {
    poseAt(table, n, t, _pose);
    const x = _pose[0], z = _pose[2];
    let y = _pose[1];
    const floor = d.terrain.heightAt(x, -z) + FLOOR;
    if (y < floor) y = floor;
    cam.position.set(x, y, z);
    cam.lookAt(_look.set(_pose[3], _pose[4], _pose[5]));
    if (Math.abs(cam.fov - _pose[6]) > 1e-3) { cam.fov = _pose[6]; cam.updateProjectionMatrix(); }
    cam.updateMatrixWorld();
  }

  function frame(dt: number) {
    if (!active) return;
    if (!d.eligible()) { stop(); return; }
    dt = Math.min(Math.max(dt, 0), 0.1); // back from a hidden tab: carry on, don't jump
    since += dt;
    if (!hold) t += dt;
    if (hintOn && since > HINT_S) setHint(false);
    if (phase === 'intro') {
      setFade(t / INTRO);
      if (t >= INTRO) begin(next);
      else return; // the player's own view, fading
    } else if (t >= shots[cur].duration) begin(next);
    const dur = shots[cur].duration;
    place();
    setFade(t < FADE_IN ? 1 - t / FADE_IN : t > dur - FADE_OUT ? (t - (dur - FADE_OUT)) / FADE_OUT : 0);
    setCap(t > CAP_IN && t < dur - CAP_OUT);
  }

  function seek(id: string, at: number, stay = false): boolean {
    const i = shots.findIndex((s) => s.id === id);
    if (!active || i < 0) return false;
    hold = stay;
    begin(i);
    t = Math.min(Math.max(at, 0), shots[i].duration);
    since = Math.max(since, HINT_S + 1);
    place();
    return true;
  }

  function validate(): ValidateReport {
    const fails: ValidateReport['fails'] = [];
    const tab = new Float32Array(maxLen * STRIDE);
    const p = new THREE.Vector3(), q = new THREE.Vector3(), dir = new THREE.Vector3(), ray = new THREE.Ray();
    const DIRS = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]].map(([a, b, c]) => new THREE.Vector3(a, b, c));
    const col = d.player.collider;
    let samples = 0;
    for (const s of shots) {
      const m = bakeShot(s, tab);
      for (let i = 0; i < m; i++) {
        samples++;
        const o = i * STRIDE, ts = +(i / BAKE_HZ).toFixed(2);
        p.set(tab[o], tab[o + 1], tab[o + 2]);
        const g = d.terrain.heightAt(p.x, -p.z);
        if (p.y - g < 1.2) fails.push({ id: s.id, t: ts, what: `${(p.y - g).toFixed(2)} m over the terrain` });
        if (d.crowns?.contains(p)) fails.push({ id: s.id, t: ts, what: 'inside a tree crown' });
        if (!col) continue;
        // nothing solid within 1.5 m in any direction (the near plane, and a camera inside a closed mesh sees its inside)
        for (const v of DIRS) {
          ray.set(p, v);
          const h = col.raycastFirst(ray, THREE.DoubleSide, 0, 1.5);
          if (h) { fails.push({ id: s.id, t: ts, what: `${h.distance.toFixed(2)} m from ${(h.object?.name || 'a collider')} (${v.toArray().join(',')})` }); break; }
        }
        // and no wall between this sample and the last
        if (i) {
          q.set(tab[o - STRIDE], tab[o - STRIDE + 1], tab[o - STRIDE + 2]);
          const len = dir.subVectors(p, q).length();
          if (len > 1e-4) {
            ray.set(q, dir.divideScalar(len));
            const h = col.raycastFirst(ray, THREE.DoubleSide, 0, len);
            if (h) fails.push({ id: s.id, t: ts, what: `passes through ${h.object?.name || 'a collider'}` });
          }
        }
      }
    }
    return { shots: shots.length, samples, fails };
  }

  return {
    get active() { return active; },
    get shot() { return active && phase === 'shot' && cur >= 0 ? shots[cur].id : null; },
    start, stop, restoreFrame, frame, seek, validate,
    ids: () => shots.map((s) => s.id),
  };
}
