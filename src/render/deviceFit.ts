import type { QualitySettings } from './quality';

/**
 * What a preset becomes on a device that cannot do all of it (src/render/pipeline.ts preset()). Pure: tested by
 * src/render/tests/deviceFit.test.mjs.
 */
export interface Device {
  /** MAX_TEXTURE_SIZE */
  maxTexture: number;
  /** EXT_color_buffer_float: float, half-float and R11F_G11F_B10F targets */
  float: boolean;
  /** EXT_color_buffer_half_float: half-float targets only */
  half: boolean;
}

/** what the scene is drawn into: small floats, half floats, or 8 bits (light over 1 is lost: a white sky, no bloom) */
export type SceneColour = 'r11g11b10' | 'rgba16f' | 'rgba8';
export const sceneColour = (d: Pick<Device, 'float' | 'half'>): SceneColour => (d.float ? 'r11g11b10' : d.half ? 'rgba16f' : 'rgba8');

/** a shadow tile's size is a multiple of this: src/render/shadowCascades.ts splits it in 32 blocks and 4 strips */
const TILE_STEP = 128;

/** `tiles`: how many shadow tiles of `shadowMap` texels lie side by side in the atlas */
export function fitDevice(s: QualitySettings, d: Device, tiles: number): QualitySettings {
  const most = Math.floor(d.maxTexture / tiles / TILE_STEP) * TILE_STEP;
  if (s.shadowMap > most) s = { ...s, shadowMap: Math.max(TILE_STEP, most) };
  // half-size AO keeps depth in a 32-bit float target; the classic chain (MSAA, GTAO) is all half floats
  if (!d.float) s = { ...s, ao: 'off', lean: true, msaa: 0, aa: s.aa === 'none' ? 'smaa' : s.aa };
  return s;
}
