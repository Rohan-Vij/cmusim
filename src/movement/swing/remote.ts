import * as THREE from 'three';
import type { PlayersSource } from '../../net/types';
import { SwingFx } from './fx';
import type { SwingMode } from './mode';
import { SWING } from './tuning';

/**
 * Other players' webs. The swing travels in the multiplayer animation id (src/app/social.ts setSendAnim): while the
 * rope is attached (phase 'swing' or 'zip') a swinging player sends 'w' + the anchor as three base-36 triplets
 * (three.js world x, y, z in decimetres, offset so ±2,332 m fit), which passes the server's [a-z0-9_-]{1,16} check.
 * Absolute coordinates keep the far end of a remote web still while its owner's position is interpolated.
 * Receivers decode it to the avatar's 'swing' clip and draw the web from that player's hand with a SwingFx from a
 * small pool (same material as the local web: no new programs).
 */

const OFFSET = 23328; // 36³ / 2
const CODE = /^w([0-9a-z]{3})([0-9a-z]{3})([0-9a-z]{3})$/;

function enc(v: number): string {
  const n = Math.max(0, Math.min(46655, Math.round(v * 10) + OFFSET));
  return n.toString(36).padStart(3, '0');
}

/** 'w' + anchor, or null when the rope isn't attached. */
export function encodeSwingAnim(mode: Pick<SwingMode, 'phase' | 'anchor'>): string | null {
  if (mode.phase !== 'swing' && mode.phase !== 'zip') return null;
  const a = mode.anchor;
  return `w${enc(a.x)}${enc(a.y)}${enc(a.z)}`;
}

/** The anchor in a swing animation id, or null for any other id. */
export function decodeSwingAnim(anim: string, out = new THREE.Vector3()): THREE.Vector3 | null {
  const m = CODE.exec(anim);
  if (!m) return null;
  const d = (s: string) => (parseInt(s, 36) - OFFSET) / 10;
  return out.set(d(m[1]), d(m[2]), d(m[3]));
}

const MAX_WEBS = 6;
const MAX_DIST = 250;

export class RemoteWebs {
  readonly group = new THREE.Group();
  private readonly pool: SwingFx[] = [];
  private readonly owner = new Map<string, SwingFx>();
  private readonly anchor = new THREE.Vector3();
  private readonly hand = new THREE.Vector3();
  private readonly camPos = new THREE.Vector3();

  constructor(private readonly players: PlayersSource, private readonly camera: THREE.Camera) {
    this.group.name = 'swing-fx:remote';
    this.group.userData.dynamic = true;
  }

  update(dt: number) {
    this.camera.getWorldPosition(this.camPos);
    const live = new Set<string>();
    for (const p of this.players.list()) {
      if (p.state.mode !== 'swing' || !decodeSwingAnim(p.anim, this.anchor)) continue;
      const pos = p.state.position;
      if (pos.distanceTo(this.camPos) > MAX_DIST) continue;
      let fx = this.owner.get(p.id);
      if (!fx) {
        if (this.owner.size >= MAX_WEBS) continue;
        fx = this.pool.pop() ?? this.make();
        this.owner.set(p.id, fx);
      }
      live.add(p.id);
      this.hand.set(pos.x, pos.y + SWING.hand, pos.z);
      fx.update(this.hand, this.anchor, 1, 0, this.camera, dt);
    }
    for (const [id, fx] of this.owner) {
      if (live.has(id)) continue;
      fx.update(this.hand, null, 0, 0, this.camera, dt);
      this.owner.delete(id);
      this.pool.push(fx);
    }
  }

  private make(): SwingFx {
    const fx = new SwingFx();
    this.group.add(fx.group);
    return fx;
  }

  dispose() {
    for (const fx of [...this.pool, ...this.owner.values()]) fx.dispose();
    this.pool.length = 0;
    this.owner.clear();
    this.group.removeFromParent();
  }
}
