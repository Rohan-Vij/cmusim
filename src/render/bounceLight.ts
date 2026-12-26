/**
 * What the baked grid is multiplied by, from the sky as it is now (src/env.ts): the weather half of the bounced light. No
 * three.js, so scripts/bounce-check.mjs uses it too.
 */

/** what a surface sees in the open, in the grid's own terms: n = up component of the normal */
export const openVis = (ny: number) => (ny > 0 ? ny * ny : 0) + 0.5 * (1 - ny * ny);

/**
 * How far a covered place's sky light goes down (1 = all the way) and what every place gets on top: the ambient light was
 * tuned with no occlusion at all, so the true amount would darken the whole campus by a quarter.
 */
export const DEPTH = 0.68, LIFT = 1.02;

export type RGB = [number, number, number];
/** the uniforms of CM_BOUNCE that follow the weather (src/render/bounce.ts fills them every frame) */
export interface BounceLight { ground: RGB; sky: RGB; sun: RGB }

/**
 * The indirect light `e` (what the open-country ambient gives a surface with normal n) where the grid says `vis` of the
 * sky is seen and `lit` comes back from the rest. In the open (vis = openVis) with ordinary ground it changes little.
 */
export function relight(e: RGB, ny: number, vis: number, lit: [number, number, number, number, number], L: BounceLight): RGB {
  const open = openVis(ny), ratio = LIFT * (1 + DEPTH * (Math.min(vis / Math.max(open, 0.02), 1.2) - 1));
  return [0, 1, 2].map((c) => Math.max(e[c] - (1 - open) * L.ground[c], 0) * ratio + (1 - vis) * 3 * lit[2 + c] * (lit[0] * L.sky[c] + lit[1] * L.sun[c])) as RGB;
}

/** the fields of `env` it depends on */
export interface BounceSky {
  sunColor: RGB; sunIntensity: number; skyColor: RGB; ambientIntensity: number; groundColor: RGB;
  snowCover: number; wetness: number;
}
/** the ambient light (IBL at 1.05 plus the 0.15 hemisphere, src/render/pipeline.ts) per unit of env.ambientIntensity */
const AMBIENT = 1.2;
/** how much of env.groundColor a surface facing it gets today (the sky model fades it into the horizon) */
const GROUND = 0.85;
/** gain on the light thrown back (1 = as computed): tuned with DEPTH and LIFT so the campus as a whole stays as bright as it was */
const SKY = 1.1, SUN = 0.8;
/** new snow throws back this much more than the ground and walls it lies on, and takes this much of their colour away */
const SNOW = 1.6, SNOW_WHITE = 0.75;
/** the colours returned are this much paler than baked: the lawns are drawn greener than life, and tinted whole walls */
const PALE = 0.3;

export function bounceLight(s: BounceSky) {
  const wet = 1 - 0.3 * s.wetness * (1 - s.snowCover), k = wet * (1 + SNOW * s.snowCover), a = s.ambientIntensity * AMBIENT, white = PALE + (SNOW_WHITE - PALE) * s.snowCover;
  const each = (f: (c: number) => number) => [f(0), f(1), f(2)] as RGB;
  return {
    ground: each((c) => s.groundColor[c] * a * GROUND),
    sky: each((c) => s.skyColor[c] * a * SKY * k),
    sun: each((c) => s.sunColor[c] * s.sunIntensity * SUN * k),
    white,
    /** the looked-up colour shares, made paler */
    tint: (l: [number, number, number, number, number]) => [l[0], l[1], ...[2, 3, 4].map((c) => l[c] + (1 / 3 - l[c]) * white)] as typeof l,
  } satisfies BounceLight & Record<string, unknown>;
}
