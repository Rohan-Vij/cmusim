import * as THREE from 'three';
import { ThirdPersonCamera, type RayCollider, type ViewMode } from './camera';
import { createAvatar, setAvatarCamera, type Avatar } from './avatar';
import type { PlayerState, PlayerStateSource } from './types';

/**
 * The local player's avatar: the student model under the player, the third-person camera rig, V to switch first /
 * third person, the floating name. One object for the integrator (src/main.ts):
 *
 *   const me = new LocalAvatar({ scene, camera, state, collider: () => player.collider,
 *                                groundY: (x, z) => terrain.heightAt(x, -z), name: nameEntry.get() });
 *   per frame, after player.update(dt):  me.update(dt, !benchDriving)
 *
 * `state` is any PlayerStateSource (src/player/state.ts once the walking package lands); LegacyPlayerState below
 * derives one from today's Player (feet, fly, camera) for builds without it.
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
    // a source that can step explicitly (LegacyPlayerState) advances with this frame's dt: deterministic in tests
    const src = this.state as PlayerStateSource & { sample?: (dt: number) => PlayerState };
    const s = src.sample ? src.sample(dt) : src.getState();
    const first = this.rig.mode === 'first' || !moveCamera;
    this.avatar.firstPerson = first;
    this.avatar.update(s, '', dt);
    if (moveCamera) {
      this.rig.update(dt, s.position);
      // camera pulled into the head by a wall: hide the head like first person (keeps the tag hidden too)
      if (this.rig.tooClose) this.avatar.firstPerson = true;
    }
  }

  dispose() {
    removeEventListener('keydown', this.onKey);
    this.rig.dispose();
    this.avatar.dispose();
  }
}

/**
 * PlayerStateSource for today's first-person Player (src/player.ts): position = feet, velocity by finite
 * difference, heading / pitch from the camera, grounded from the controller's private onGround (duck-typed),
 * mode walk / fly. Call sample(dt) once per frame after player.update(dt) (LocalAvatar does not, so the owner
 * decides the order), or let getState() sample lazily from performance.now().
 */
export class LegacyPlayerState implements PlayerStateSource {
  private readonly s: PlayerState = {
    position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0,
  };
  private readonly last = new THREE.Vector3();
  private has = false;
  private lastT = 0;
  private readonly euler = new THREE.Euler(0, 0, 0, 'YXZ');

  constructor(private readonly player: { feet: THREE.Vector3; fly?: boolean }, private readonly camera: THREE.Camera) {}

  /** Advance with an explicit step (deterministic tests); returns the state. */
  sample(dt: number): PlayerState {
    const s = this.s;
    const p = this.player.feet;
    if (this.has && dt > 0) {
      const v = s.velocity.set((p.x - this.last.x) / dt, (p.y - this.last.y) / dt, (p.z - this.last.z) / dt);
      // a teleport is not a velocity
      if (v.lengthSq() > 200 * 200) v.set(0, 0, 0);
    } else {
      s.velocity.set(0, 0, 0);
    }
    this.has = true;
    this.last.copy(p);
    s.position.copy(p);
    this.euler.setFromQuaternion(this.camera.quaternion, 'YXZ');
    s.heading = this.euler.y;
    s.pitch = this.euler.x;
    s.mode = this.player.fly ? 'fly' : 'walk';
    const og = (this.player as unknown as { onGround?: boolean }).onGround;
    s.grounded = s.mode === 'fly' ? false : og ?? Math.abs(s.velocity.y) < 0.5;
    s.speed = Math.hypot(s.velocity.x, s.velocity.z);
    this.lastT = performance.now();
    return s;
  }

  getState(): PlayerState {
    const now = performance.now();
    if (!this.has) return this.sample(0);
    if (now - this.lastT > 1) return this.sample(Math.min(0.1, (now - this.lastT) / 1000));
    return this.s;
  }
}
