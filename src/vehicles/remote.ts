/**
 * Buggies under remote players: every RemotePlayer whose state.mode is 'drive' gets a buggy model at its
 * position and heading, settled on the local ground (pitch / roll from the wheel contacts), wheels spinning
 * with state.speed and the helmet showing. Players that stop driving or leave lose theirs.
 *
 * The variant comes from `variantOf(player)` (default: from the anim string 'drive-<variant>' when the sender
 * puts it there, else a stable hash of the player id). The integrator hides a remote player's avatar while it
 * is in 'drive' mode (the driver lies inside the shell).
 */
import * as THREE from 'three';
import type { PlayersSource, RemotePlayer } from './contracts';
import type { BuggyModels, BuggyVisual } from './model';
import { BuggyBody, type BuggyWorld } from './physics';
import { BUGGY_IDS, VEHICLE_IDS, buggySpec } from './specs';

interface Entry { vis: BuggyVisual; body: BuggyBody; seen: number }

export function defaultVariantOf(p: RemotePlayer): string {
  const m = /^drive[-:]([a-z]+)/.exec(p.anim ?? '');
  if (m && VEHICLE_IDS.includes(m[1])) return m[1];
  let h = 0;
  for (let i = 0; i < p.id.length; i++) h = (h * 31 + p.id.charCodeAt(i)) | 0;
  return BUGGY_IDS[Math.abs(h) % BUGGY_IDS.length];
}

export class RemoteBuggies {
  readonly group = new THREE.Group();
  variantOf: (p: RemotePlayer) => string = defaultVariantOf;
  private readonly entries = new Map<string, Entry>();
  private frame = 0;
  private unsub: (() => void) | null = null;
  private source: PlayersSource | null = null;

  constructor(private readonly models: BuggyModels, private readonly world: () => BuggyWorld) {
    this.group.name = 'vehicles:remote';
    this.group.userData.dynamic = true;
  }

  /** Follow a PlayersSource; update() then reads it every frame. */
  attach(source: PlayersSource) {
    this.unsub?.();
    this.source = source;
    this.unsub = source.onChange(() => { /* update() polls list(); nothing to do eagerly */ });
  }

  /** Call once per frame (with the players list, or after attach()). */
  update(dt: number, players?: readonly RemotePlayer[]) {
    const list = players ?? this.source?.list() ?? [];
    const f = ++this.frame;
    const world = this.world();
    let changed = false;
    for (const p of list) {
      if (p.state?.mode !== 'drive') continue;
      let e = this.entries.get(p.id);
      const variant = this.variantOf(p);
      if (e && e.body.spec.id !== variant) { e.vis.dispose(); this.entries.delete(p.id); e = undefined; changed = true; }
      if (!e) {
        const vis = this.models.create(variant);
        vis.setOccupied(true);
        if (vis.live) vis.live.world = world;
        this.group.add(vis.root);
        e = { vis, body: new BuggyBody(buggySpec(variant)), seen: f };
        this.entries.set(p.id, e);
        changed = true;
      }
      e.seen = f;
      const st = p.state;
      const sn = Math.sin(st.heading), cs = Math.cos(st.heading), along = -st.velocity.x * sn - st.velocity.z * cs, aside = st.velocity.x * cs - st.velocity.z * sn;
      // (the speed that is sent is over the ground; the race car's splits into along and aside)
      const slides = !!e.body.spec.tyres && Math.abs(aside) > 1;
      const v = slides ? along : Math.sign(along || 1) * (st.speed ?? 0);
      e.body.pose(st.position.x, st.position.y, st.position.z, st.heading, v, dt, world, slides ? aside : 0);
      if (e.body.spec.tyres) this.onSlide?.(e.body);
      e.vis.sync(e.body);
    }
    for (const [id, e] of this.entries) {
      if (e.seen !== f) { e.vis.dispose(); this.entries.delete(id); changed = true; }
    }
    if (changed) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'vehicles' } }));
  }

  /** each race car, once a frame (tyre marks) */
  onSlide: ((b: BuggyBody) => void) | null = null;

  get count() { return this.entries.size; }

  dispose() {
    this.unsub?.();
    for (const e of this.entries.values()) e.vis.dispose();
    this.entries.clear();
    this.group.removeFromParent();
  }
}
