import type { QualitySettings } from './quality';

/**
 * What a preset becomes on a device that cannot do all of it (src/render/pipeline.ts preset()). Pure: tested by
 * src/render/tests/deviceFit.test.mjs.
 */
export interface Device {
  /** MAX_TEXTURE_SIZE */
  maxTexture: number;
}

/** a shadow tile's size is a multiple of this: src/render/shadowCascades.ts splits it in 32 blocks and 4 strips */
const TILE_STEP = 128;

/** `tiles`: how many shadow tiles of `shadowMap` texels lie side by side in the atlas */
export function fitDevice(s: QualitySettings, d: Device, tiles: number): QualitySettings {
  const most = Math.floor(d.maxTexture / tiles / TILE_STEP) * TILE_STEP;
  if (s.shadowMap > most) s = { ...s, shadowMap: Math.max(TILE_STEP, most) };
  return s;
}
