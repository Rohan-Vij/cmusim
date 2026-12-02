import * as THREE from 'three';
import { SnapshotBuffer } from './interp';
import { modeName, STATE_LEN, type RosterEntry, type StateTuple } from './protocol';
import type { PlayersSource, RemotePlayer } from './types';

interface Entry {
  player: RemotePlayer;
  buffer: SnapshotBuffer;
  /** local time (ms) of the last sample */
  seenAt: number;
}

/**
 * The remote players this client knows about (PlayersSource). NetClient feeds it the roster and snapshot
 * samples; update(serverNow) interpolates every player once per frame, so list() is cheap and always shows
 * the state at the current render time. A player is listed from its first state sample on (joining
 * players have no position yet); onChange fires on join, leave, rename, costume and that first sample.
 */
export class RemotePlayers implements PlayersSource {
  private readonly map = new Map<string, Entry>();
  private listCache: RemotePlayer[] = [];
  private readonly cbs = new Set<() => void>();
  private readonly tmp: number[] = new Array(STATE_LEN).fill(0);

  list(): RemotePlayer[] {
    return this.listCache;
  }

  onChange(cb: () => void): () => void {
    this.cbs.add(cb);
    return () => this.cbs.delete(cb);
  }

  get(id: string): RemotePlayer | undefined {
    return this.map.get(id)?.player;
  }

  /** ms since this player's last sample (local clock), or Infinity */
  age(id: string, now = performance.now()): number {
    const e = this.map.get(id);
    return e && e.buffer.size ? now - e.seenAt : Infinity;
  }

  get size() { return this.map.size; }

  // ---- fed by NetClient ----

  join(r: RosterEntry): void {
    const id = String(r.id);
    const existing = this.map.get(id);
    if (existing) {
      existing.player.name = r.name;
      existing.player.costume = r.costume;
      if (r.uid) existing.player.uid = r.uid;
    } else {
      this.map.set(id, {
        player: {
          id, uid: r.uid, name: r.name, costume: r.costume, anim: 'idle',
          state: {
            position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0,
            grounded: true, mode: 'walk', speed: 0,
          },
        },
        buffer: new SnapshotBuffer(),
        seenAt: 0,
      });
    }
    this.changed();
  }

  leave(id: number | string): void {
    if (this.map.delete(String(id))) this.changed();
  }

  rename(id: number | string, name: string): void {
    const e = this.map.get(String(id));
    if (e && e.player.name !== name) { e.player.name = name; this.changed(); }
  }

  setCostume(id: number | string, costume: string): void {
    const e = this.map.get(String(id));
    if (e && e.player.costume !== costume) { e.player.costume = costume; this.changed(); }
  }

  ingest(id: number, serverTime: number, d: StateTuple, anim: string, tp: number, now = performance.now()): void {
    const e = this.map.get(String(id));
    if (!e) return;
    const first = e.buffer.size === 0;
    e.buffer.push({ t: serverTime, d, anim, tp });
    e.seenAt = now;
    if (first) {
      // show at once (not at the origin until the next update()), and list it from now on
      this.write(e, d as number[], anim);
      this.changed();
    }
  }

  clear(): void {
    if (this.map.size === 0) return;
    this.map.clear();
    this.changed();
  }

  /** Interpolate every player at serverNow (server clock, ms). */
  update(serverNow: number): void {
    for (const e of this.map.values()) {
      if (e.buffer.size === 0) continue;
      const anim = e.buffer.sample(serverNow, this.tmp);
      this.write(e, this.tmp, anim);
    }
  }

  private write(e: Entry, d: number[], anim: string) {
    const s = e.player.state;
    s.position.set(d[0], d[1], d[2]);
    s.velocity.set(d[3], d[4], d[5]);
    s.heading = d[6];
    s.pitch = d[7];
    s.mode = modeName(d[8]);
    s.grounded = d[9] === 1;
    s.speed = d[10];
    e.player.anim = anim;
  }

  private changed() {
    // players without a sample yet have no position: they are listed from their first sample on
    this.listCache = [...this.map.values()].filter((e) => e.buffer.size > 0).map((e) => e.player);
    for (const cb of [...this.cbs]) cb();
  }
}
