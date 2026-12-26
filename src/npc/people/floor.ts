import type { NpcContext } from '../types';

/**
 * The floor people walk on. `NpcContext.ground` knows the terrain, the site's steps and ramps and the bridges, but not the
 * floors that belong to building models (arcades, plinths, entrance slabs). Near those buildings a ray into the player's own
 * collision world (`NpcContext.floor`) measures how far the model's floor lies above the ground, a few rays a frame, where
 * people walk; every 0.5 m cell is remembered, so a busy walk soon costs nothing.
 *
 * The ray starts UP above the path's own height, so a canopy, a balcony or a bridge overhead is never taken for the floor.
 */
const CELL = 0.5, TILE = 8;
/** highest model floor above the ground, and how long a measurement holds (models may load late) */
const UP = 0.62, KEEP = 60;
const SLOTS = 1 << 15;

export class Floors {
  /** rays a frame */
  budget = 5;
  rays = 0;
  /** height of the floor over the ground at the last `at` */
  lift = 0;
  private left = 0;
  private now = 0;
  private n = 0;
  private readonly near = new Set<number>();
  private readonly key = new Int32Array(SLOTS).fill(-1);
  private readonly up = new Float32Array(SLOTS);
  private readonly when = new Float32Array(SLOTS);
  private readonly ctx: Pick<NpcContext, 'ground' | 'floor'>;

  /** `buildings`: those with a `model` of their own count */
  constructor(ctx: Pick<NpcContext, 'ground' | 'floor'>, buildings: readonly { model?: string; parts: readonly { outer: readonly (readonly number[])[] }[] }[]) {
    this.ctx = ctx;
    for (const b of buildings) {
      if (!b.model) continue;
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of b.parts) for (const [x, y] of p.outer) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
      for (let i = Math.floor((x0 - 5) / TILE); i <= (x1 + 5) / TILE; i++) for (let j = Math.floor((y0 - 5) / TILE); j <= (y1 + 5) / TILE; j++) this.near.add((i + 4096) * 8192 + j + 4096);
    }
  }

  /** a new frame: new rays */
  tick(dt: number) { this.now += dt; this.left = this.budget; }

  /** `near`: the walker's height; `keen` false: takes a ray only when there are plenty (far away); `lift`: what is assumed when nothing has been measured here and no ray is left */
  at(x: number, y: number, near: number | undefined, lift: number, keen = true): number {
    // a model's floor lies over the ground: ask for the surface under it, from where the walker would be without it
    const base = this.ctx.ground(x, y, near === undefined ? undefined : near - Math.min(lift, 0.5) + 0.05);
    this.lift = 0;
    if (!this.ctx.floor || !this.near.has((Math.floor(x / TILE) + 4096) * 8192 + Math.floor(y / TILE) + 4096)) return base;
    const k = ((Math.floor(x / CELL) & 0x1fff) << 13 | (Math.floor(y / CELL) & 0x1fff)) * 16 + (Math.floor(base / 3) & 15);
    let s = (Math.imul(k, 0x9e3779b1) >>> 17) & (SLOTS - 1);
    while (this.key[s] !== -1 && this.key[s] !== k) s = (s + 1) & (SLOTS - 1);
    const known = this.key[s] === k;
    if (this.left > (keen ? 0 : 3) && (!known || this.now - this.when[s] > KEEP)) {
      this.left--; this.rays++;
      const h = this.ctx.floor(x, y, base + UP, UP - 0.02);
      if (!known) {
        if (++this.n > SLOTS * 0.7) { this.key.fill(-1); this.n = 1; s = (Math.imul(k, 0x9e3779b1) >>> 17) & (SLOTS - 1); }
        this.key[s] = k;
      }
      this.up[s] = Number.isNaN(h) ? 0 : h - base;
      this.when[s] = this.now;
    } else if (!known) { this.lift = lift; return base + lift; }
    this.lift = this.up[s];
    return base + this.lift;
  }
}
