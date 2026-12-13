import * as THREE from 'three';
import type { AvatarFactory, AvatarInstance } from './avatarTypes';
import { INTEREST_RADIUS } from './protocol';
import type { PlayersSource, RemotePlayer } from './types';

export interface RemoteAvatarsOptions {
  camera: THREE.Camera;
  /** createAvatar from src/avatar, or the fallback */
  factory: AvatarFactory;
  /** draw at most this many avatars (the nearest); default 16 */
  maxVisible?: number;
  /** and only within this distance (m); default INTEREST_RADIUS */
  maxDistance?: number;
}

interface Slot {
  avatar: AvatarInstance;
  name: string;
  costume: string | undefined;
}

/**
 * Draws the remote players: one avatar per player in a `players` group (userData.dynamic, C5), created and
 * disposed as players join and leave (each change dispatches 'cmusim:scene-changed', C4). Per frame only the
 * nearest `maxVisible` within `maxDistance` are shown and animated, which caps draws and CPU however many
 * players are online.
 *
 * Shaders: on 'cmusim:warmup' begin a template avatar stands in front of the camera so its programs
 * (body, name label, shadow depth) compile behind the loading screen; on end it leaves the scene but is
 * kept, so the programs stay cached and the first player to join compiles nothing. Construct this before
 * RenderPipeline.warmup() runs, or call warm() / unwarm() around your own warm-up.
 */
export class RemoteAvatars {
  readonly group = new THREE.Group();
  private readonly slots = new Map<string, Slot>();
  private readonly players: PlayersSource;
  private readonly opts: Required<RemoteAvatarsOptions>;
  private readonly off: () => void;
  private template: AvatarInstance | null = null;
  private readonly order: { slot: Slot; player: RemotePlayer; d2: number }[] = [];
  private readonly camPos = new THREE.Vector3();
  private readonly onWarmup = (e: Event) => {
    const phase = (e as CustomEvent<{ phase?: string }>).detail?.phase;
    if (phase === 'begin') this.warm();
    else if (phase === 'end') this.unwarm();
  };

  constructor(players: PlayersSource, opts: RemoteAvatarsOptions) {
    this.players = players;
    this.opts = {
      camera: opts.camera,
      factory: opts.factory,
      maxVisible: opts.maxVisible ?? 16,
      maxDistance: opts.maxDistance ?? INTEREST_RADIUS,
    };
    this.group.name = 'players';
    this.group.userData.dynamic = true;
    this.off = players.onChange(() => this.sync());
    addEventListener('cmusim:warmup', this.onWarmup);
    this.sync();
  }

  get count() { return this.slots.size; }

  /** Show a template avatar in front of the camera (for a shader warm-up). */
  warm(): void {
    if (!this.template) this.template = this.opts.factory({ name: 'warmup' });
    const cam = this.opts.camera;
    const t = this.template;
    cam.getWorldPosition(this.camPos);
    const fwd = cam.getWorldDirection(new THREE.Vector3());
    t.object.position.copy(this.camPos).addScaledVector(fwd, 6);
    t.object.position.y -= 1;
    t.object.visible = true;
    t.update(templateState(t.object.position), 'walk', 0);
    this.group.add(t.object);
  }

  /** Take the template out of the scene again (kept alive: its programs stay cached). */
  unwarm(): void {
    if (!this.template) return;
    this.template.object.removeFromParent();
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'players' } }));
  }

  update(dt: number): void {
    const { camera, maxVisible, maxDistance } = this.opts;
    camera.getWorldPosition(this.camPos);
    const order = this.order;
    order.length = 0;
    const max2 = maxDistance * maxDistance;
    for (const p of this.players.list()) {
      const slot = this.slots.get(p.id);
      if (!slot) continue;
      const d2 = p.state.position.distanceToSquared(this.camPos);
      if (d2 > max2) { slot.avatar.object.visible = false; continue; }
      order.push({ slot, player: p, d2 });
    }
    if (order.length > maxVisible) order.sort((a, b) => a.d2 - b.d2);
    for (let i = 0; i < order.length; i++) {
      const { slot, player } = order[i];
      const show = i < maxVisible;
      slot.avatar.object.visible = show;
      if (show) slot.avatar.update(player.state, player.anim, dt);
    }
  }

  dispose(): void {
    this.off();
    removeEventListener('cmusim:warmup', this.onWarmup);
    for (const s of this.slots.values()) s.avatar.dispose();
    this.slots.clear();
    this.template?.dispose();
    this.template = null;
    this.group.removeFromParent();
  }

  /** Create / rename / dispose avatars to match the player list. */
  private sync() {
    const seen = new Set<string>();
    let changed = false;
    for (const p of this.players.list()) {
      seen.add(p.id);
      let slot = this.slots.get(p.id);
      if (slot && slot.costume !== p.costume) {
        // a new costume: in place when the avatar can (no rebuild, no pop), else a fresh avatar
        if (p.costume && slot.avatar.setCostume?.(p.costume)) slot.costume = p.costume;
        else {
          slot.avatar.dispose();
          this.slots.delete(p.id);
          slot = undefined;
        }
      }
      if (!slot) {
        const avatar = this.opts.factory({ name: p.name, costume: p.costume });
        avatar.object.visible = false; // until the first update() places it
        avatar.object.userData.playerId = p.id;
        this.group.add(avatar.object);
        this.slots.set(p.id, { avatar, name: p.name, costume: p.costume });
        changed = true;
      } else if (slot.name !== p.name) {
        slot.avatar.setName(p.name);
        slot.name = p.name;
      }
    }
    for (const [id, s] of this.slots) {
      if (!seen.has(id)) {
        s.avatar.dispose();
        this.slots.delete(id);
        changed = true;
      }
    }
    if (changed) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'players' } }));
  }
}

function templateState(at: THREE.Vector3) {
  return {
    position: at.clone(), velocity: new THREE.Vector3(1, 0, 0), heading: 0, pitch: 0,
    grounded: true, mode: 'walk' as const, speed: 1,
  };
}
