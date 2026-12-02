import * as THREE from 'three';
import { ThirdPersonCamera, type RayCollider, type ViewMode } from './camera';
import { createAvatar, setAvatarCamera, type Avatar } from './avatar';
import type { PlayerState, PlayerStateSource } from '../player/state';

/**
 * The local player's avatar: the student model under the player, the third-person camera rig, V to switch first /
 * third person (your own name tag stays hidden; others see it). One object for the integrator (src/main.ts):
 *
 *   const me = new LocalAvatar({ scene, camera, state, collider: () => player.collider,
 *                                groundY: (x, z) => terrain.heightAt(x, -z), name: nameEntry.get() });
 *   per frame, after player.update(dt):  me.update(dt, !benchDriving)
 *
 * `state` is any PlayerStateSource: the Player controller (src/player.ts) in the app.
 *
 * View: ?view=first|third wins; else first person when the URL pins a camera (x, place, alt, fly, bench, nohud,
 * stress: screenshot and benchmark tooling expects the eye camera), else the last choice (localStorage
 * 'cmusim:view'), else third person.
 */
export interface LocalAvatarOptions {
  scene: THREE.Object3D;
  camera: THREE.PerspectiveCamera;
  state: PlayerStateSource;
  collider?: RayCollider | null | (() => RayCollider | null | undefined);
  groundY?: (x: number, z: number) => number;
  name?: string;
  costume?: string;
  /** override the URL / stored view choice */
  view?: ViewMode;
  /** key that toggles the view (default 'KeyV') */
  toggleKey?: string;
}

const VIEW_KEY = 'cmusim:view';
/** rig distance (m) under which the camera is inside the body: hide the whole model */
const BODY_HIDE = 0.5;
const PINNED = ['x', 'place', 'alt', 'fly', 'bench', 'nohud', 'stress'];

export function initialView(params = new URLSearchParams(location.search)): ViewMode {
  const v = params.get('view');
  if (v === 'first' || v === 'third') return v;
  if (PINNED.some((k) => params.has(k))) return 'first';
  try {
    const s = localStorage.getItem(VIEW_KEY);
    if (s === 'first' || s === 'third') return s;
  } catch { /* storage blocked */ }
  return 'third';
}

export class LocalAvatar {
  readonly avatar: Avatar;
  readonly rig: ThirdPersonCamera;
  private readonly state: PlayerStateSource;
  private readonly onKey: (e: KeyboardEvent) => void;

  constructor(opts: LocalAvatarOptions) {
    this.state = opts.state;
    setAvatarCamera(opts.camera);
    this.avatar = createAvatar({ name: opts.name, costume: opts.costume, camera: opts.camera });
    this.avatar.object.name = 'avatar:local';
    // no own name tag: it sits on the line of sight (1.8 m up) and fills the screen when zoomed in
    this.avatar.hideTag = true;
    opts.scene.add(this.avatar.object);
    this.rig = new ThirdPersonCamera({
      camera: opts.camera, collider: opts.collider, groundY: opts.groundY, mode: opts.view ?? initialView(),
    });
    const key = opts.toggleKey ?? 'KeyV';
    this.onKey = (e: KeyboardEvent) => {
      if (e.code !== key || e.repeat) return;
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
      const mode = this.rig.toggle();
      try { localStorage.setItem(VIEW_KEY, mode); } catch { /* storage blocked */ }
    };
    addEventListener('keydown', this.onKey);
  }

  get view(): ViewMode { return this.rig.mode; }
  setView(mode: ViewMode) { this.rig.setMode(mode); }
  setName(name: string) { this.avatar.setName(name); }
  setCostume(costume: string) { this.avatar.setCostume(costume); }

  /** After the controller's update. `moveCamera` false while something else (the bench) drives the camera. */
  update(dt: number, moveCamera = true) {
    // a source that can step explicitly (sample(dt)) advances with this frame's dt: deterministic in tests
    const src = this.state as PlayerStateSource & { sample?: (dt: number) => PlayerState };
    const s = src.sample ? src.sample(dt) : src.getState();
    const first = this.rig.mode === 'first' || !moveCamera;
    // the rig first, so this frame's pull-in decides what the avatar shows (it only moves the camera)
    if (moveCamera) this.rig.update(dt, s.position);
    const close = !first && this.rig.tooClose;
    this.avatar.firstPerson = first;
    // camera pulled into the head by a wall: collapse the head and hide the tag; inside the body: hide it all
    this.avatar.hideHead = close;
    this.avatar.hideBody = close && this.rig.current < BODY_HIDE;
    this.avatar.update(s, '', dt);
  }

  dispose() {
    removeEventListener('keydown', this.onKey);
    this.rig.dispose();
    this.avatar.dispose();
  }
}
