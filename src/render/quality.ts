import { gpuTier } from './gpuTier';

/**
 * Quality presets (contract C1). Rough GPU cost at 1080p, scene pass + shadows + post:
 *
 *            integrated (Ryzen 4750U Vega 7)   mid desktop (GTX 1660 / RX 6600)
 *   low      target ≥ 30 fps                   ~ 3-4 ms   1.0x res, FXAA, 1024² cascades (120 m), atlas
 *                                                         every 2nd frame, no AO / bloom / lamp lights
 *   medium   ~ 20-30 fps                       ~ 5-7 ms   1.0x res, SMAA, 2048² cascades (300 m),
 *                                                         half-res GTAO (8 samples), bloom, 4 lamp lights
 *   high     ~ 15-25 fps                       ~ 7-9 ms   1.0x res, SMAA, 2048² cascades (420 m),
 *                                                         half-res GTAO (8 samples), bloom, 8 lamp lights
 *   ultra    (opt-in, discrete GPUs)           ~ 9-12 ms  ≤1.5x res, 4x MSAA, 2048² cascades (420 m),
 *                                                         full-res GTAO (16 samples), bloom, 8 lamp lights
 *
 * The cost is mostly fill rate (shadow atlas, full-screen passes) plus vegetation triangles. The shadow
 * atlas is only re-rendered when the camera, the sun or a dynamic caster moved (src/render/pipeline.ts).
 * The default preset comes from the GPU (src/render/gpuTier.ts: integrated → low, otherwise high);
 * ?quality= wins. Modules that scale content keep their own tables read as T[q] ?? T.high and
 * listen for window 'cmusim:quality' (fired by the RenderPipeline; dispatch 'cmusim:quality-request'
 * to have it fired again).
 */
export type Quality = 'low' | 'medium' | 'high' | 'ultra';

export const QUALITIES: readonly Quality[] = ['low', 'medium', 'high', 'ultra'];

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
  /** re-render the shadow atlas at most every N frames (and only when something moved) */
  shadowInterval: number;
  ao: 'off' | 'half' | 'full';
  aoSamples: number;
  bloom: boolean;
  /** pooled point lights at the nearest street lamps (night) */
  lampLights: number;
  /** PMREM cube face size for the sky environment */
  envSize: number;
  /** shader micro-detail (0..1) */
  detail: number;
  /**
   * cloud layer (src/atmosphere/sky.ts): 'baked' samples a panorama the cloud march refreshes a few
   * rows per frame, 'aerial' marches live per sky pixel but bakes while flying high, 'live' always marches
   */
  skyClouds: 'baked' | 'aerial' | 'live';
}

export const QUALITY: Record<Quality, QualitySettings> = {
  low: { pixelRatio: 1, msaa: 0, aa: 'fxaa', shadowMap: 1024, shadowFar: 120, shadowRadius: 1.5, shadowInterval: 2, ao: 'off', aoSamples: 0, bloom: false, lampLights: 0, envSize: 64, detail: 0.5, skyClouds: 'baked' },
  medium: { pixelRatio: 1, msaa: 0, aa: 'smaa', shadowMap: 2048, shadowFar: 300, shadowRadius: 2, shadowInterval: 1, ao: 'half', aoSamples: 8, bloom: true, lampLights: 4, envSize: 128, detail: 1, skyClouds: 'baked' },
  high: { pixelRatio: 1, msaa: 0, aa: 'smaa', shadowMap: 2048, shadowFar: 420, shadowRadius: 2.5, shadowInterval: 1, ao: 'half', aoSamples: 8, bloom: true, lampLights: 8, envSize: 256, detail: 1, skyClouds: 'aerial' },
  // the pre-rebalance 'high', verbatim (opt-in)
  ultra: { pixelRatio: 1.5, msaa: 4, aa: 'none', shadowMap: 2048, shadowFar: 420, shadowRadius: 2.5, shadowInterval: 1, ao: 'full', aoSamples: 16, bloom: true, lampLights: 8, envSize: 256, detail: 1, skyClouds: 'live' },
};

export function isQuality(q: unknown): q is Quality {
  return typeof q === 'string' && (QUALITIES as readonly string[]).includes(q);
}

/** The preset the running pipeline uses (null until a RenderPipeline exists). */
let active: Quality | null = null;
let probedGpu: string | null = null;

/** Called by the RenderPipeline whenever its preset changes. */
export function setActiveQuality(q: Quality) {
  active = q;
}

/** Renderer string of a throwaway WebGL context (only used when no pipeline exists yet). */
function probeGpu(): string {
  if (probedGpu !== null) return probedGpu;
  probedGpu = '';
  try {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2') ?? canvas.getContext('webgl');
    if (gl) {
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      const v = gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
      probedGpu = typeof v === 'string' ? v : '';
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    }
  } catch { /* no WebGL: gpuTier('') → 'high' */ }
  return probedGpu;
}

/**
 * The active preset once a pipeline exists. Before that (the pipeline's first resolve): ?quality= if
 * given, else the GPU tier of `gpu` (a WebGL renderer string; probed from a throwaway context when
 * omitted).
 */
export function defaultQuality(params: URLSearchParams, gpu?: string): Quality {
  if (active) return active;
  const q = params.get('quality');
  if (isQuality(q)) return q;
  return gpuTier(gpu ?? probeGpu());
}
