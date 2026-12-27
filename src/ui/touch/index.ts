import * as THREE from 'three';
import { sound } from '../../audio/settings';
import { CHOICES } from '../../render/qualityAuto';
import { graphics } from '../../render/qualityControl';
import { panels } from '../panels';
import { Thumbstick } from './stick';
import './touch.css';

/**
 * On-screen controls for phones and tablets (its own chunk, loaded only on touch-primary devices: src/app/play.ts).
 * Nothing here is a second input system: the buttons send the same KeyboardEvents (on document.body) and mouse
 * buttons (on the canvas) the keyboard and mouse do, so every feature keeps its own key handling; the thumbstick
 * writes the analog axis of the controller's KeyboardInput (src/player/input.ts `stick`); a drag on the right
 * side turns the camera the way PointerLockControls does with the mouse, and a pinch zooms the third-person camera.
 *
 * Pointer lock does not exist on phones (iOS Safari has no requestPointerLock; Android Chrome refuses it), and the
 * app enters, pauses and hands the pointer to panels through `player.controls` lock / unlock. install() swaps those
 * two for a virtual lock (isLocked plus the same 'lock' / 'unlock' events), so the loading screen's tap enters, the
 * race lobby, the full map and the feedback box "release" and "retake" it as on desktop, and the controls hide
 * while anything has it. The mouse look of PointerLockControls is switched off.
 *
 * Layout per mode (CSS in touch.css; positions are centres from the bottom-right corner, px at scale 1):
 *   walk   JUMP, SWING (hold: web swing, drag on it to aim), ZIP, FLY, GET IN (near a buggy; JOIN at the racing club's booth)
 *   fly    UP, DOWN, LAND, FAST (run lock)
 *   swing  BOOST (Space), SWING (hold), ZIP
 *   drive  PUSH (W), BRAKE (Space), REVERSE (S), GET OUT (E); the stick only steers (BUGGY VIEW, C, is in the menu)
 *   race   PUSH (W: with a pusher on, tap it on the beats, and a green beat hands off; without one, hold to push yourself
 *          along under 15 mph; lit green while a hand-off is on), BRAKE (Space), REVERSE (S); the stick only steers
 *   spray  SPRAY (hold; drag on it to aim, at half the look speed), COLOUR (opens the tray: the Fence panel's palette,
 *          custom colour and nozzles), JUMP, DONE (P: put the can away). A finger put down on the Fence (right of the
 *          stick's share) paints where it touches and follows the finger, without turning the camera; a ring on the
 *          surface (projected from the tool's hit) shows where the paint lands, in the paint colour
 *   walk near the Fence: CAN (P) takes the can out
 * The menu (top right) holds the rest: map (M), view (V), weather (T), race lobby (R), buggy (B), spray can (P),
 * wardrobe (I), sit and watch (N), run lock, look speed, GRAPHICS (cycles Auto / Low / Medium / High / Ultra, applied once
 * the taps pause: src/render/qualityControl.ts), SOUND on / off (U; its volume is in the weather panel), full screen, and the tag tool (G) where it exists. docs/CONTROLS.md lists it all.
 */

type Mode = 'walk' | 'fly' | 'swing' | 'drive' | 'race' | 'spray';

interface LockControls {
  isLocked: boolean;
  enabled?: boolean;
  lock(): void;
  unlock(): void;
  addEventListener(type: 'lock' | 'unlock', fn: () => void): void;
  dispatchEvent(e: { type: 'lock' | 'unlock' }): void;
}

export interface TouchDeps {
  camera: THREE.Camera;
  player: {
    controls: LockControls;
    motor: { keyboard: { stick: { forward: number; right: number; sprint: boolean } } } | null;
    readonly modeId: string;
    readonly fly: boolean;
  };
  /** the third-person camera rig (pinch zoom) */
  rig?: { mode: string; zoom(f: number): void } | null;
  buggies: { driving: { variant: string } | null; buggyRace: boolean; exitLock: { car?: unknown } | null; buggies: readonly unknown[]; nearest(): unknown };
  race: { controller: { phase: string; manualPush: boolean; shoveOn: boolean; beatOn: boolean } };
  fence: {
    tool: {
      equipped: boolean; spraying: boolean; color: number; readonly radiusM: number;
      hit: { point: THREE.Vector3 } | null; aimNdc: THREE.Vector2 | null;
      setSpraying(on: boolean): void; probe(ndc: THREE.Vector2): unknown;
    };
    near(): boolean;
  };
  /** the racing club's booth: E opens its panel when near */
  booth?: { near(): boolean } | null;
  /** a line on the loading screen */
  log(tag: string, text: string): void;
  /** the tag tool (G) is in this build */
  tags?: boolean;
  /** hide the controls (?nohud) */
  hidden?: boolean;
}

export interface TouchControls {
  readonly root: HTMLElement;
  /** the layout showing */
  readonly mode: Mode;
  readonly stick: Thumbstick;
  /** look speed: 0 slow, 1 normal, 2 fast */
  look: number;
  /** run without pushing the stick past its ring */
  runLock: boolean;
  /** per frame (src/app/play.ts) */
  update(dt: number): void;
  /** the buttons showing now, by id (tests) */
  visibleButtons(): string[];
  dispose(): void;
}

/** A button: `code` is the key it holds (KeyboardEvent.code), `mouse` the mouse button; `look` lets a drag on it aim. */
interface Btn { id: string; label: string; cap: string; code?: string; mouse?: 0 | 2; look?: boolean; primary?: boolean }

const BUTTONS: Btn[] = [
  { id: 'jump', label: 'JUMP', cap: 'Space', code: 'Space', primary: true },
  { id: 'swing', label: 'SWING', cap: 'hold', mouse: 0, look: true },
  { id: 'zip', label: 'ZIP', cap: 'RMB', mouse: 2 },
  { id: 'fly', label: 'FLY', cap: 'F', code: 'KeyF' },
  { id: 'use', label: 'GET IN', cap: 'E', code: 'KeyE' },
  { id: 'up', label: 'UP', cap: 'Space', code: 'Space', primary: true },
  { id: 'down', label: 'DOWN', cap: 'C', code: 'KeyC' },
  { id: 'fast', label: 'FAST', cap: 'Shift' },
  { id: 'push', label: 'DRIVE', cap: 'W', code: 'KeyW', primary: true },
  { id: 'brake', label: 'BRAKE', cap: 'Space', code: 'Space' },
  { id: 'rev', label: 'REVERSE', cap: 'S', code: 'KeyS' },
  { id: 'stride', label: 'STRIDE', cap: 'W', code: 'KeyW', primary: true },
  { id: 'handoff', label: 'HAND-OFF', cap: 'F', code: 'KeyF' },
  { id: 'can', label: 'CAN', cap: 'P', code: 'KeyP' },
  { id: 'paint', label: 'COLOUR', cap: 'nozzle' },
];

/** per mode: button id → [x, y, size] (centre from the bottom-right corner, px at scale 1) and a label override */
const LAYOUT: Record<Mode, Record<string, [number, number, number, string?]>> = {
  walk: { jump: [62, 62, 88], swing: [166, 50, 68], zip: [150, 140, 56], fly: [54, 168, 54], use: [150, 222, 58], can: [150, 300, 58] },
  fly: { up: [62, 62, 88], down: [166, 50, 68], fast: [150, 140, 56], fly: [54, 168, 54, 'LAND'] },
  swing: { jump: [62, 62, 88, 'BOOST'], swing: [166, 50, 68], zip: [150, 140, 56] },
  drive: { push: [62, 62, 88], brake: [166, 50, 68], rev: [150, 140, 56], use: [54, 168, 54, 'GET OUT'] },
  race: { stride: [66, 66, 104, 'PUSH'], brake: [186, 48, 70], rev: [150, 150, 62] },
  spray: { swing: [66, 66, 104, 'SPRAY'], paint: [166, 50, 70], jump: [150, 150, 56], can: [54, 180, 60, 'DONE'] },
};

/** menu items: [id, label, key] (the key is sent as a tap) */
const MENU: [string, string, string?][] = [
  ['map', 'MAP', 'KeyM'], ['view', 'VIEW', 'KeyV'], ['weather', 'WEATHER', 'KeyT'], ['race', 'RACE', 'KeyR'],
  ['buggy', 'RACE CAR', 'KeyB'], ['spray', 'SPRAY CAN', 'KeyP'], ['bview', 'CAR VIEW', 'KeyC'], ['blights', 'CAR LIGHTS', 'KeyH'], ['bclear', 'CLEAR CARS', 'Backspace'], ['tag', 'TAG', 'KeyG'],
  ['wardrobe', 'WARDROBE', 'KeyI'], ['watch', 'WATCH', 'KeyN'],
  ['run', 'RUN'], ['look', 'LOOK'], ['gfx', 'GRAPHICS'], ['sound', 'SOUND', 'KeyU'], ['full', 'FULL SCREEN'],
];

const KEY_NAMES: Record<string, string> = { Space: ' ', Escape: 'Escape' };
/** radians of turn per px of drag, x the screen's short side: a drag across it turns about 90 degrees (normal) */
const LOOK_SPEED = [1.0, 1.6, 2.4];
const LOOK_NAMES = ['SLOW', 'NORMAL', 'FAST'];
const LS_LOOK = 'cmusim:touch:look', LS_RUN = 'cmusim:touch:run';
/** GRAPHICS cycles the choice; it applies (and compiles) once the taps pause this long (ms) */
const GFX_SETTLE_MS = 900;
/** the thumbstick takes touches that start in this left share of the screen */
const STICK_SHARE = 0.45;
const _euler = new THREE.Euler(0, 0, 0, 'YXZ');
const HALF_PI = Math.PI / 2;

const lsGet = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* storage blocked */ } };

/** Send a key the way the keyboard does (window listeners see it bubble up from <body>). */
function key(code: string, down: boolean) {
  const name = KEY_NAMES[code] ?? code.replace(/^(Key|Digit)/, '').toLowerCase();
  document.body.dispatchEvent(new KeyboardEvent(down ? 'keydown' : 'keyup', { code, key: name, bubbles: true, cancelable: true }));
}

/** Send a mouse button on the canvas (the web swing, the spray can and the zip read these). */
function mouse(button: 0 | 2, down: boolean) {
  const target = document.getElementById('scene') ?? document.body;
  const x = innerWidth / 2, y = innerHeight / 2;
  target.dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', { button, buttons: down ? (button ? 2 : 1) : 0, clientX: x, clientY: y, bubbles: true, cancelable: true }));
}

/** Swap PointerLockControls' lock for a virtual one: the same isLocked and events, no pointer lock. */
function virtualLock(c: LockControls) {
  c.enabled = false; // its mouse look (touch drags turn the camera here instead)
  c.lock = () => {
    (document.activeElement as HTMLElement | null)?.blur?.(); // the name field's soft keyboard goes away on entering
    if (c.isLocked) return;
    c.isLocked = true;
    c.dispatchEvent({ type: 'lock' });
  };
  c.unlock = () => {
    if (!c.isLocked) return;
    c.isLocked = false;
    c.dispatchEvent({ type: 'unlock' });
  };
}

type Role = { kind: 'stick' } | { kind: 'look'; x: number; y: number } | { kind: 'btn'; id: string; x: number; y: number } | { kind: 'menu' }
  | { kind: 'paint' } | { kind: 'tray' };
/** a drag on SPRAY aims at this share of the look speed: paint wants a finer hand than turning around */
const SPRAY_LOOK = 0.5;
/** the thumb has to stay past the stick's ring this long (s) before the player runs */
const RUN_HOLD = 0.5;
const _ndc = new THREE.Vector2();
const _v = new THREE.Vector3();

export function installTouch(d: TouchDeps): TouchControls {
  const { player, camera } = d;
  const controls = player.controls;
  virtualLock(controls);
  document.documentElement.classList.add('touch');

  const root = document.createElement('div');
  root.id = 'touch';
  root.hidden = true;
  root.setAttribute('aria-hidden', 'true'); // the keyboard and the panels stay the accessible way in
  const stick = new Thumbstick(root);
  const els = new Map<string, HTMLElement>();
  const btns = new Map<string, Btn>();
  for (const b of BUTTONS) {
    const el = document.createElement('div');
    el.className = `t-btn${b.primary ? ' primary' : ''}`;
    el.dataset.b = b.id;
    el.innerHTML = `<span class="t-l">${b.label}</span><span class="t-cap">${b.cap}</span>`;
    el.hidden = true;
    root.appendChild(el);
    els.set(b.id, el);
    btns.set(b.id, b);
  }
  const menuBtn = document.createElement('div');
  menuBtn.className = 't-menu-btn';
  menuBtn.innerHTML = '<i></i><i></i><i></i>';
  menuBtn.dataset.m = 'toggle';
  const menu = document.createElement('div');
  menu.className = 't-menu ui-panel solid';
  menu.hidden = true;
  menu.innerHTML = MENU.map(([id, label, code]) =>
    `<div class="t-item" data-m="${id}"><span class="t-l">${label}</span><span class="t-cap">${code ? code.replace(/^Key/, '') : ''}</span></div>`).join('');
  // the spray reticle: a ring where the paint lands (or a dashed one at the aim, with a tip, off the Fence)
  const aim = document.createElement('div');
  aim.className = 't-aim';
  aim.hidden = true;
  aim.innerHTML = '<span class="t-aim-tip">aim at the Fence, within reach</span>';
  const tip = aim.firstElementChild as HTMLElement;
  root.append(menuBtn, menu, aim);
  document.body.appendChild(root);
  const item = (id: string) => menu.querySelector<HTMLElement>(`[data-m="${id}"]`)!;
  const fullscreen = !!document.fullscreenEnabled && !!document.documentElement.requestFullscreen;
  item('full').hidden = !fullscreen;
  item('tag').hidden = !d.tags;

  const ctl: TouchControls = {
    root, stick,
    get mode() { return mode; },
    look: ({ '0': 0, '2': 2 } as Record<string, number>)[lsGet(LS_LOOK) ?? ''] ?? 1,
    runLock: lsGet(LS_RUN) === '1',
    update,
    visibleButtons: () => [...els].filter(([, e]) => !e.hidden).map(([id]) => id),
    dispose,
  };

  // ---- pointers: each one has a role from where it came down
  const roles = new Map<number, Role>();
  /** fingers on each button (a key goes down with the first and up with the last) */
  const held = new Map<string, number>();

  const press = (id: string) => {
    const n = held.get(id) ?? 0;
    held.set(id, n + 1);
    if (n) return;
    const b = btns.get(id)!;
    els.get(id)!.classList.add('down');
    if (b.code) key(b.code, true);
    if (b.mouse != null) mouse(b.mouse, true);
    if (id === 'fast') { ctl.runLock = !ctl.runLock; lsSet(LS_RUN, ctl.runLock ? '1' : '0'); syncMenu(); }
    if (id === 'paint') showTray(!trayOpen());
  };
  const release = (id: string) => {
    const n = (held.get(id) ?? 0) - 1;
    if (n > 0) { held.set(id, n); return; }
    held.delete(id);
    const b = btns.get(id)!, el = els.get(id)!;
    el.classList.remove('down');
    if (b.code) key(b.code, false);
    if (b.mouse != null) mouse(b.mouse, false);
    if (id === 'swing' && painting != null) tool.setSpraying(true); // a finger still paints on the Fence
    if (!LAYOUT[mode][id]) el.hidden = true; // kept through a mode change while held (layout below)
  };

  // ---- the spray can: paint where a finger touches the Fence; the colour tray is the Fence panel
  const tool = d.fence.tool;
  /** the finger painting on the Fence (pointer id), if any */
  let painting: number | null = null;
  const toNdc = (x: number, y: number, out: THREE.Vector2) => out.set((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1);
  const tray = () => document.getElementById('fence-panel');
  const trayOpen = () => !!tray()?.classList.contains('open');
  function showTray(on: boolean) {
    tray()?.classList.toggle('open', on);
    els.get('paint')!.classList.toggle('lit', on);
  }
  // picking a colour closes the tray (a nozzle doesn't: pick both in one go); the custom colour closes it when chosen
  const onTrayClick = (e: Event) => { if ((e.target as HTMLElement).closest?.('#fence-panel .sw')) showTray(false); };
  const onTrayChange = (e: Event) => { if ((e.target as HTMLElement).closest?.('#fence-panel')) showTray(false); };
  document.addEventListener('click', onTrayClick, true); // capture: the swatches stop their clicks' propagation
  document.addEventListener('change', onTrayChange);
  function endPaint() {
    if (painting == null) return;
    painting = null;
    tool.aimNdc = null;
    tool.setSpraying(held.has('swing'));
  }

  const look = (dx: number, dy: number, f = 1) => {
    const k = (f * LOOK_SPEED[ctl.look]) / Math.max(320, Math.min(innerWidth, innerHeight));
    _euler.setFromQuaternion(camera.quaternion, 'YXZ');
    _euler.y -= dx * k;
    _euler.x = Math.min(HALF_PI, Math.max(-HALF_PI, _euler.x - dy * k));
    camera.quaternion.setFromEuler(_euler);
  };

  /** two fingers on the look side: pinch zooms the third-person camera */
  let pinch = 0;
  const lookers = () => [...roles.values()].filter((r): r is Extract<Role, { kind: 'look' }> => r.kind === 'look');
  const spread = () => { const l = lookers(); return l.length >= 2 ? Math.hypot(l[0].x - l[1].x, l[0].y - l[1].y) : 0; };

  const onDown = (e: PointerEvent) => {
    e.preventDefault(); // no compatibility mouse events (they would fire the web swing) and no text selection
    const t = e.target as HTMLElement;
    if (!menu.hidden && !t.closest('.t-menu, .t-menu-btn')) { showMenu(false); return; }
    // a tap beside the open colour tray closes it (and does nothing else: no stray spray or turn)
    if (trayOpen() && !t.closest('[data-b=paint]')) { roles.set(e.pointerId, { kind: 'tray' }); showTray(false); return; }
    const m = t.closest<HTMLElement>('[data-m]');
    if (m) {
      roles.set(e.pointerId, { kind: 'menu' });
      if (m.dataset.m === 'toggle') showMenu(menu.hidden !== false);
      else menuItem(m.dataset.m!, m);
      return;
    }
    root.setPointerCapture?.(e.pointerId);
    const b = t.closest<HTMLElement>('[data-b]');
    if (b && !b.hidden) {
      roles.set(e.pointerId, { kind: 'btn', id: b.dataset.b!, x: e.clientX, y: e.clientY });
      press(b.dataset.b!);
      return;
    }
    // spray mode: a finger put down on the Fence within reach paints there (and keeps painting where it moves)
    if (mode === 'spray' && tool.equipped && painting == null && e.clientX >= innerWidth * STICK_SHARE && tool.probe(toNdc(e.clientX, e.clientY, _ndc))) {
      roles.set(e.pointerId, { kind: 'paint' });
      painting = e.pointerId;
      tool.aimNdc = (tool.aimNdc ?? new THREE.Vector2()).copy(_ndc);
      tool.setSpraying(true);
      return;
    }
    if (e.clientX < innerWidth * STICK_SHARE && !stick.active) {
      roles.set(e.pointerId, { kind: 'stick' });
      stick.start(e.pointerId, e.clientX, e.clientY);
      return;
    }
    roles.set(e.pointerId, { kind: 'look', x: e.clientX, y: e.clientY });
    pinch = spread();
  };

  const onMove = (e: PointerEvent) => {
    const r = roles.get(e.pointerId);
    if (!r) return;
    e.preventDefault();
    if (r.kind === 'stick') { stick.move(e.clientX, e.clientY); return; }
    if (r.kind === 'menu' || r.kind === 'tray') return;
    if (r.kind === 'paint') { if (tool.aimNdc) toNdc(e.clientX, e.clientY, tool.aimNdc); return; }
    const dx = e.clientX - r.x, dy = e.clientY - r.y;
    r.x = e.clientX; r.y = e.clientY;
    if (r.kind === 'btn') { if (btns.get(r.id)?.look) look(dx, dy, mode === 'spray' ? SPRAY_LOOK : 1); return; }
    const p = spread();
    if (p && pinch) {
      if (d.rig?.mode === 'third') d.rig.zoom(pinch / p);
      pinch = p;
      return;
    }
    look(dx, dy);
  };

  const onUp = (e: PointerEvent) => {
    const r = roles.get(e.pointerId);
    if (!r) return;
    roles.delete(e.pointerId);
    if (r.kind === 'stick') stick.end();
    else if (r.kind === 'btn') release(r.id);
    else if (r.kind === 'paint') endPaint();
    pinch = spread();
  };

  const releaseAll = () => {
    endPaint();
    for (const [id, r] of roles) { if (r.kind === 'btn') release(r.id); roles.delete(id); }
    for (const id of [...held.keys()]) { held.set(id, 1); release(id); }
    stick.end();
    pinch = 0;
    showMenu(false);
    writeStick(0);
  };

  root.addEventListener('pointerdown', onDown);
  root.addEventListener('pointermove', onMove);
  root.addEventListener('pointerup', onUp);
  root.addEventListener('pointercancel', onUp);
  root.addEventListener('lostpointercapture', onUp);
  // no page scroll, pinch-zoom, rubber-banding, compatibility mouse events or callouts from the controls (iOS needs
  // the touch events stopped as well as touch-action: none)
  const stop = (e: Event) => e.preventDefault();
  root.addEventListener('touchstart', stop, { passive: false });
  root.addEventListener('touchmove', stop, { passive: false });
  root.addEventListener('contextmenu', (e) => e.preventDefault());
  const onGesture = (e: Event) => e.preventDefault();
  document.addEventListener('gesturestart', onGesture);
  const onContext = (e: Event) => { if ((e.target as HTMLElement)?.id === 'scene') e.preventDefault(); };
  addEventListener('contextmenu', onContext);
  // a text field (the name on the loader, the tag box) closes its soft keyboard: put the page back where it was
  const onFocusOut = (e: FocusEvent) => {
    if ((e.target as HTMLElement)?.matches?.('input, textarea')) setTimeout(() => { if (scrollX || scrollY) scrollTo(0, 0); }, 60);
  };
  document.addEventListener('focusout', onFocusOut);
  // switching apps: let go of everything and pause (tap to resume), like losing the pointer lock on desktop
  const onVisibility = () => { if (document.hidden) { releaseAll(); if (controls.isLocked && !panels.any()) controls.unlock(); } };
  document.addEventListener('visibilitychange', onVisibility);
  const onLock = () => { root.hidden = !!d.hidden; };
  const onUnlock = () => { releaseAll(); root.hidden = true; };
  controls.addEventListener('lock', onLock);
  controls.addEventListener('unlock', onUnlock);

  // ---- the loading / pause screen speaks touch: "tap to enter", and the touch controls at the end of its log
  const status = document.getElementById('status');
  let told = false;
  const retext = () => {
    if (!status || !/click/.test(status.textContent ?? '')) return;
    status.textContent = status.textContent!.replace(/click/g, 'tap');
    if (told) return;
    told = true;
    d.log('touch', 'left thumb: move (hold past the ring: run) | right side: drag to look, pinch to zoom');
    d.log('touch', 'JUMP, SWING (hold, drag to aim), ZIP, FLY, GET IN near a buggy | menu: map, view, weather, race, buggy');
    d.log('touch', 'spray can (CAN by the Fence, or the menu): touch the Fence to paint, or hold SPRAY and drag | COLOUR: palette, nozzle | DONE');
  };
  const obs = status ? new MutationObserver(retext) : null;
  if (status) obs!.observe(status, { childList: true, characterData: true, subtree: true });
  retext();

  // ---- menu
  function syncMenu() {
    item('run').querySelector('.t-cap')!.textContent = ctl.runLock ? 'ON' : 'OFF';
    item('look').querySelector('.t-cap')!.textContent = LOOK_NAMES[ctl.look];
    const g = graphics.state;
    item('gfx').querySelector('.t-cap')!.textContent = g.preparing ? 'PREPARING…' : graphics.label.toUpperCase();
    item('sound').querySelector('.t-cap')!.textContent = sound.off ? 'OFF' : 'ON';
    item('race').querySelector('.t-l')!.textContent = mode === 'race' ? 'LOBBY' : 'RACE';
    item('bview').hidden = mode !== 'drive' && mode !== 'race';
    item('blights').hidden = mode !== 'drive';
    item('bclear').hidden = mode === 'drive' || !d.buggies.buggies.length;
    item('buggy').hidden = mode === 'race';
    els.get('fast')!.classList.toggle('lit', ctl.runLock);
  }
  function showMenu(on: boolean) {
    menu.hidden = !on;
    menuBtn.classList.toggle('down', on);
    root.classList.toggle('menu', on); // over the minimap and the weather button while open
    if (on) syncMenu();
  }
  function menuItem(id: string, el: HTMLElement) {
    const code = MENU.find((m) => m[0] === id)?.[2];
    el.classList.add('down');
    setTimeout(() => el.classList.remove('down'), 120);
    if (id === 'run') { ctl.runLock = !ctl.runLock; lsSet(LS_RUN, ctl.runLock ? '1' : '0'); syncMenu(); return; }
    if (id === 'look') { ctl.look = (ctl.look + 1) % 3; lsSet(LS_LOOK, String(ctl.look)); syncMenu(); return; }
    if (id === 'gfx') { graphics.choose(CHOICES[(CHOICES.indexOf(graphics.state.choice) + 1) % CHOICES.length], GFX_SETTLE_MS); return; }
    if (id === 'sound') { key('KeyU', true); key('KeyU', false); syncMenu(); return; }
    if (id === 'full') {
      if (document.fullscreenElement) void document.exitFullscreen?.().catch(() => {});
      else void document.documentElement.requestFullscreen?.({ navigationUI: 'hide' }).catch(() => {});
      showMenu(false);
      return;
    }
    showMenu(false);
    if (code) { key(code, true); key(code, false); }
  }

  // ---- per frame: the layout for what the player is doing, the stick into the controller
  let mode: Mode = 'walk';
  let laidOut: Mode | null = null;
  let ctxAt = 0;
  function currentMode(): Mode {
    if (d.fence.tool.equipped) return 'spray';
    if (player.modeId === 'drive') return d.buggies.buggyRace ? 'race' : 'drive';
    if (player.modeId === 'swing') return 'swing';
    return player.fly ? 'fly' : 'walk';
  }
  function layout(m: Mode) {
    const L = LAYOUT[m];
    for (const [id, el] of els) {
      const p = L[id];
      // a button held through the change (the swing button as the web fires) keeps its place until it is let go
      if (!p) { if (!held.has(id)) el.hidden = true; continue; }
      el.hidden = false;
      el.style.setProperty('--x', String(p[0]));
      el.style.setProperty('--y', String(p[1]));
      el.style.setProperty('--s', String(p[2]));
      el.querySelector('.t-l')!.textContent = p[3] ?? btns.get(id)!.label;
    }
    stick.axis = m === 'drive' || m === 'race' ? 'x' : 'xy';
    if (m !== 'spray') { showTray(false); endPaint(); aim.hidden = true; }
    root.dataset.mode = m;
    document.documentElement.dataset.touchMode = m;
    laidOut = m;
    ctxAt = 0; // the context buttons below follow at once (no GET IN flash on entering walk)
    syncMenu();
  }
  /** seconds the thumb has been held past the ring; running starts at RUN_HOLD (a brief overshoot only walks) */
  let overT = 0;
  function writeStick(dt: number) {
    const st = player.motor?.keyboard.stick;
    if (!st) return;
    const steerOnly = mode === 'drive' || mode === 'race';
    overT = stick.over && !steerOnly ? Math.min(RUN_HOLD, overT + dt) : 0;
    const running = overT >= RUN_HOLD;
    stick.el.classList.toggle('over', running);
    st.right = stick.x;
    st.forward = steerOnly ? 0 : -stick.y;
    st.sprint = !steerOnly && (running || (ctl.runLock && (stick.x !== 0 || stick.y !== 0)));
  }
  function update(dt = 1 / 60) {
    if (root.hidden) return;
    mode = currentMode();
    if (mode !== laidOut) layout(mode);
    writeStick(dt);
    // PUSH follows the hand-off prompt every frame (lit green in the zone's green): it lasts about a second at speed
    if (mode === 'race') { const ho = document.getElementById('race-ho'); els.get('stride')!.dataset.st = ho && !ho.hidden ? ho.dataset.st ?? '' : ''; }
    if (mode === 'spray') sprayFrame();
    const now = performance.now();
    if (now < ctxAt) return;
    ctxAt = now + 100;
    // context: GET IN only beside a buggy; PUSH only when it counts
    if (mode === 'walk') {
      const join = !!d.booth?.near(), near = join || (d.buggies.buggies.length > 0 && !!d.buggies.nearest());
      const use = els.get('use')!, l = use.querySelector('.t-l')!, what = join ? 'JOIN' : 'GET IN';
      if (l.textContent !== what) l.textContent = what;
      if (!held.has('use')) use.hidden = !near;
      if (!held.has('can')) els.get('can')!.hidden = !d.fence.near();
    } else if (mode === 'drive') {
      // the race car: Space is its handbrake and S its brake, which gets the bigger button; in its race E puts it back on the road
      const car = d.buggies.driving?.variant === 'racecar', label = (id: string, t: string) => { const l = els.get(id)!.querySelector('.t-l')!; if (l.textContent !== t) l.textContent = t; };
      label('brake', car ? 'DRIFT' : 'BRAKE'); label('rev', car ? 'BRAKE' : 'REVERSE');
      const at = (id: string, p: [number, number, number, string?]) => ['--x', '--y', '--s'].forEach((k, i) => els.get(id)!.style.setProperty(k, String(p[i])));
      at('brake', car ? LAYOUT.drive.rev : LAYOUT.drive.brake); at('rev', car ? LAYOUT.drive.brake : LAYOUT.drive.rev);
      label('use', d.buggies.exitLock?.car ? 'RESET' : 'GET OUT');
    } else if (mode === 'race') {
      const rc = d.race.controller, manual = rc.manualPush;
      // PUSH counts under 15 mph (the racer's own shove) or while a pusher's beat is on
      els.get('stride')!.classList.toggle('off', rc.phase !== 'racing' || !(rc.shoveOn || (manual && rc.beatOn)));
    }
  }

  /** per frame in spray mode: the colour chip, and the reticle on the surface where the paint lands */
  function sprayFrame() {
    const hex = `#${tool.color.toString(16).padStart(6, '0')}`;
    els.get('paint')!.style.setProperty('--paint', hex);
    aim.hidden = false;
    aim.style.setProperty('--paint', hex);
    aim.classList.toggle('spraying', tool.spraying);
    const hit = tool.hit;
    aim.classList.toggle('off', !hit);
    let x = innerWidth / 2, y = innerHeight / 2, size = 34;
    if (hit) {
      _v.copy(hit.point).project(camera);
      x = ((_v.x + 1) / 2) * innerWidth;
      y = ((1 - _v.y) / 2) * innerHeight;
      // the nozzle footprint at that distance, never smaller than a fingertip ring
      const fov = ((camera as THREE.PerspectiveCamera).fov ?? 70) * (Math.PI / 180);
      const dist = Math.max(0.05, camera.getWorldPosition(_v).distanceTo(hit.point));
      size = Math.min(160, Math.max(26, (tool.radiusM * innerHeight) / (dist * Math.tan(fov / 2))));
    } else if (painting != null && tool.aimNdc) {
      x = ((tool.aimNdc.x + 1) / 2) * innerWidth;
      y = ((1 - tool.aimNdc.y) / 2) * innerHeight;
    }
    aim.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    if (!hit) { // the tip stays on screen near the edges
      const half = tip.offsetWidth / 2 + 8;
      tip.style.marginLeft = `${(Math.min(innerWidth - half, Math.max(half, x)) - x).toFixed(0)}px`;
    }
    aim.style.setProperty('--d', `${size.toFixed(1)}px`);
  }

  // the GRAPHICS cap follows the picker (applying, a step-down, the weather panel's choice)
  const offGraphics = graphics.subscribe(() => { if (!menu.hidden) syncMenu(); });
  function dispose() {
    offGraphics();
    releaseAll();
    document.removeEventListener('click', onTrayClick, true);
    document.removeEventListener('change', onTrayChange);
    obs?.disconnect();
    document.removeEventListener('gesturestart', onGesture);
    removeEventListener('contextmenu', onContext);
    document.removeEventListener('focusout', onFocusOut);
    document.removeEventListener('visibilitychange', onVisibility);
    root.remove();
    document.documentElement.classList.remove('touch');
  }

  layout('walk');
  if (controls.isLocked) onLock();
  return ctl;
}
