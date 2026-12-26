import type { Avatar } from '../avatar/avatar';
import { Engine } from './engine';
import type { SoundName } from './sounds';
import { World, type SoundWorld } from './world';

/** The sound of the campus: its own chunk, fetched by src/app/sound.ts once the player has entered with the sound on. */
export interface SoundHandle {
  update(dt: number): void;
  /** the slider, 0 for silence */
  volume(v: number): void;
  remote(a: Avatar, anim: string): void;
  stats(): Record<string, unknown>;
  readonly engine: Engine;
  readonly world: World;
}

export function startAudio(ctx: BaseAudioContext, app: SoundWorld, objects: readonly { type: string; x: number; y: number; size?: readonly number[] }[]): SoundHandle {
  const engine = new Engine(ctx);
  const fountains = objects.filter((o) => o.type === 'fountain').map((o) => ({ x: o.x, y: o.y, z: app.terrain.heightAt(o.x, o.y) + 0.8, r: Math.max(2.5, (o.size?.[0] ?? 2) * 0.6) }));
  const world = new World(engine, app, fountains);
  world.warm();
  let ms = 0, worst = 0;
  return {
    engine, world,
    update(dt) {
      const t = performance.now();
      world.update(Math.min(dt, 0.1));
      const d = performance.now() - t;
      ms += (d - ms) * 0.02;
      worst = Math.max(worst * 0.998, d);
    },
    volume: (v) => engine.volume(v),
    remote: (a, anim) => world.remote(a, anim),
    stats: () => ({ ms: +ms.toFixed(4), worstMs: +worst.toFixed(3), voices: engine.pool.count(), loops: engine.loopNames(), played: engine.played, refused: engine.refused, pending: engine.bank.pending, failed: engine.bank.failed, ...world.heard }),
  };
}
export type { SoundName };
