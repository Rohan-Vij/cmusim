/**
 * Quality presets. Rough cost at 1080p on a mid-range desktop GPU (GTX 1660 / RX 6600 class):
 *   low     ~ 3-4 ms   1.0x res, FXAA, 1024² shadow cascades (200 m), no AO / bloom, no lamp lights
 *   medium  ~ 6-8 ms   1.0x res, SMAA, 2048² cascades (300 m), half-res GTAO, bloom, 4 lamp lights
 *   high    ~ 9-12 ms  ≤1.5x res, 4x MSAA, 2048² cascades (420 m), GTAO, bloom, 8 lamp lights
 * (the scene itself is a handful of draw calls; the cost is fill-rate: shadow atlas + passes)
 */
export type Quality = 'low' | 'medium' | 'high';

export interface QualitySettings {
  /** max device pixel ratio */
  pixelRatio: number;
  /** MSAA samples on the HDR scene target (0 = off) */
  msaa: number;
  aa: 'none' | 'fxaa' | 'smaa';
  /** per-cascade shadow map size (the sun uses a 2-cascade atlas) */
  shadowMap: number;
  /** shadow distance from the camera (m) */
  shadowFar: number;
  /** PCF filter radius (texels) */
  shadowRadius: number;
  ao: 'off' | 'half' | 'full';
  aoSamples: number;
  bloom: boolean;
  /** pooled point lights at the nearest street lamps (night) */
  lampLights: number;
  /** PMREM cube face size for the sky environment */
  envSize: number;
  /** shader micro-detail (0..1) */
  detail: number;
}

export const QUALITY: Record<Quality, QualitySettings> = {
  low: { pixelRatio: 1, msaa: 0, aa: 'fxaa', shadowMap: 1024, shadowFar: 200, shadowRadius: 1.5, ao: 'off', aoSamples: 0, bloom: false, lampLights: 0, envSize: 64, detail: 0.5 },
  medium: { pixelRatio: 1, msaa: 0, aa: 'smaa', shadowMap: 2048, shadowFar: 300, shadowRadius: 2, ao: 'half', aoSamples: 12, bloom: true, lampLights: 4, envSize: 128, detail: 1 },
  high: { pixelRatio: 1.5, msaa: 4, aa: 'none', shadowMap: 2048, shadowFar: 420, shadowRadius: 2.5, ao: 'full', aoSamples: 16, bloom: true, lampLights: 8, envSize: 256, detail: 1 },
};

export function defaultQuality(params: URLSearchParams): Quality {
  const q = params.get('quality');
  if (q === 'low' || q === 'medium' || q === 'high') return q;
  const mobile = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent);
  return mobile ? 'medium' : 'high';
}
