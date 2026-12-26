import { gpuTier, rendererString } from './gpuTier';
import { LS_CHOICE, LS_MEASURED, readMeasured, resolveStartQuality, SS_STEPPED, type StartQuality } from './qualityAuto';

/**
 * Quality presets (contract C1). Rough GPU cost at 1080p, scene pass + shadows + post:
 *
 *            integrated (Ryzen 4750U Vega 7)   mid desktop (GTX 1660 / RX 6600)
 *   low      target ≥ 30 fps                   ~ 3-4 ms   1.0x res, FXAA, 1024² cascades (120 m), major
 *                                                         casters, throttled atlas, no AO / bloom / lamps
 *   medium   ~ 20-30 fps                       ~ 5-7 ms   1.0x res, SMAA, 2048² cascades (300 m),
 *                                                         half-res GTAO (8 samples), bloom, 4 lamp lights
 *   high     ~ 15-25 fps                       ~ 7-9 ms   1.0x res, SMAA, 2048² cascades (420 m),
 *                                                         half-res GTAO (8 samples), bloom, 8 lamp lights
 *   ultra    (opt-in, discrete GPUs)           ~ 9-12 ms  ≤1.5x res, 4x MSAA, 2048² cascades (420 m),
 *                                                         full-res GTAO (16 samples), bloom, 8 lamp lights
 *
 * The cost is mostly fill rate (shadow atlas, full-screen passes) plus vegetation triangles. The shadow
 * atlas is only re-rendered when the camera, the sun or a dynamic caster moved (src/render/pipeline.ts),
 * throttled per cascade at low / medium (SHADOW_CADENCE).
 * Which preset a session starts at (startQuality, the rules in src/render/qualityAuto.ts): ?quality= wins, then the
 * choice saved by the Graphics picker (the weather & time panel, T; the touch menu's GRAPHICS), then Auto: the preset
 * measured on this device with this build, else the detected one (detectQuality: phones / tablets low;
 * src/render/gpuTier.ts: integrated or mobile GPUs low, otherwise high), capped by any level Auto stepped down to
 * earlier in the session.
 * The picker switches live (src/render/qualityControl.ts → RenderPipeline.setQuality); in Auto a sustained frame rate
 * under ~24 fps steps down one preset, and a probe of the running scene in a quiet moment moves one preset up or down
 * (the numbers: AUTO in qualityAuto.ts). Modules that scale content keep their own tables read as T[q] ?? T.high and
 * listen for window 'cmusim:quality' (fired by the RenderPipeline; dispatch 'cmusim:quality-request'
 * to have it fired again).
 */
export type Quality = 'low' | 'medium' | 'high' | 'ultra';
/**
 * A pipeline tier: a preset, or 'cinema', the video-only tier (?quality=cinema, shots.json defaults.quality "cinema").
 * Cinema is ultra's content (modules are told 'ultra') with CINEMA's settings and the look of src/render/cinema.ts.
 */
export type Tier = Quality | 'cinema';

export const QUALITIES: readonly Quality[] = ['low', 'medium', 'high', 'ultra'];

export interface QualitySettings {
  /** max device pixel ratio */
  pixelRatio: number;
  /** MSAA samples on the HDR scene target (0 = off) */
  msaa: number;
  aa: 'none' | 'fxaa' | 'smaa';
  /** the lean post chain (src/render/leanChain.ts): half-size AO, quarter-size bloom, merged passes; not with msaa.
   *  Off: the classic composer chain (ultra, cinema, ?cinematic) */
  lean?: boolean;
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
  /** shadow cadence (SHADOW_CADENCE below; src/render/shadowPolicy.ts ShadowCascades): the far cascade's
   *  shadowInterval (default shadowInterval) */
  shadowFarInterval?: number;
  /** cascade coverage padding (fraction of the fitted radius): slack that keeps a stale cascade tile valid
   *  while the camera moves, for that much less texel density (default 0 = three's tight fit) */
  shadowPad?: number;
  /** 'major': only buildings, hero proxies, bridges, trees, terrain, tall walls and large structures cast;
   *  the C2 small casters (plants, hedges, rails, low walls, steps, poles) don't (default 'all') */
  shadowCasters?: 'all' | 'major';
  /**
   * compiled shading tier (`#define CM_DETAIL`, src/render/materials.ts): 0 lean (texture noise, no bumps,
   * cheap IBL), 1 reduced, 2 full, 3 full + the cinema surface terms. Part of the preset, so a quality switch is the
   * only recompile.
   */
  shading: 0 | 1 | 2 | 3;
  /**
   * cloud layer (src/atmosphere/sky.ts): 'baked' samples a panorama the cloud march refreshes a few
   * rows per frame, 'live' marches per sky pixel,
   * 'cinema' marches the volumetric clouds of src/atmosphere/cinemaClouds.ts
   */
  skyClouds: 'baked' | 'live' | 'cinema';
  /** cinema: jittered sub-frames averaged per captured frame (src/render/cinema.ts; default 1) */
  samples?: number;
}

export const QUALITY: Record<Quality, QualitySettings> = {
  low: { pixelRatio: 1, msaa: 0, aa: 'fxaa', lean: true, shadowMap: 1024, shadowFar: 120, shadowRadius: 1.5, shadowInterval: 2, ao: 'off', aoSamples: 0, bloom: false, lampLights: 0, envSize: 64, detail: 0.5, shading: 0, skyClouds: 'baked' },
  medium: { pixelRatio: 1, msaa: 0, aa: 'smaa', lean: true, shadowMap: 2048, shadowFar: 300, shadowRadius: 2, shadowInterval: 1, ao: 'half', aoSamples: 8, bloom: true, lampLights: 4, envSize: 128, detail: 1, shading: 1, skyClouds: 'baked' },
  high: { pixelRatio: 1, msaa: 0, aa: 'smaa', lean: true, shadowMap: 2048, shadowFar: 420, shadowRadius: 2.5, shadowInterval: 1, ao: 'half', aoSamples: 8, bloom: true, lampLights: 8, envSize: 256, detail: 1, shading: 2, skyClouds: 'baked' },
  // the pre-rebalance 'high', verbatim (opt-in)
  ultra: { pixelRatio: 1.5, msaa: 4, aa: 'none', shadowMap: 2048, shadowFar: 420, shadowRadius: 2.5, shadowInterval: 1, ao: 'full', aoSamples: 16, bloom: true, lampLights: 8, envSize: 256, detail: 1, shading: 2, skyClouds: 'live' },
};

/**
 * Shadow cadence per preset, laid over QUALITY (its shadowInterval wins over the table above). At low /
 * medium the near cascade re-renders at most every 4th / 2nd frame while the view moves and the far one
 * every 8th / 4th, sooner when a tile stops covering the view; only major casters draw into the atlas.
 * high / ultra keep the per-frame atlas with every caster.
 */
const SHADOW_CADENCE: Record<Quality, Pick<QualitySettings, 'shadowInterval' | 'shadowFarInterval' | 'shadowPad' | 'shadowCasters'>> = {
  low: { shadowInterval: 4, shadowFarInterval: 8, shadowPad: 0.1, shadowCasters: 'major' },
  medium: { shadowInterval: 2, shadowFarInterval: 4, shadowPad: 0.1, shadowCasters: 'major' },
  high: { shadowInterval: 1, shadowFarInterval: 1, shadowPad: 0, shadowCasters: 'all' },
  ultra: { shadowInterval: 1, shadowFarInterval: 1, shadowPad: 0, shadowCasters: 'all' },
};
for (const q of QUALITIES) Object.assign(QUALITY[q], SHADOW_CADENCE[q]);

/**
 * The cinema tier (offline video only, never a default): ultra plus 4096² cascades with a tighter PCF (the sub-frames'
 * sun-disc jitter makes the penumbra), 32 GTAO samples, a 512² IBL, the cinema shading (3) and sky, and 8 sub-frames.
 */
export const CINEMA: QualitySettings = {
  ...QUALITY.ultra, shadowMap: 4096, shadowRadius: 1.5, aoSamples: 32, envSize: 512, shading: 3, skyClouds: 'cinema', samples: 8,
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

/** main's renderer options: probeGpu() makes the page's one context with them, and the renderer picks the same one up */
export const RENDERER_OPTIONS = { antialias: false, stencil: false, powerPreference: 'high-performance' } as const; // AA happens in the post pipeline

/** Renderer string of the scene canvas's context (a throwaway one on pages without it), when no pipeline exists yet. */
function probeGpu(): string {
  if (probedGpu !== null) return probedGpu;
  probedGpu = '';
  try {
    const scene = document.getElementById('scene') as HTMLCanvasElement | null;
    // the attributes three asks for (WebGLRenderer): a second getContext() returns this context as it is
    const gl = scene?.getContext?.('webgl2', { alpha: true, depth: true, premultipliedAlpha: true, preserveDrawingBuffer: false, failIfMajorPerformanceCaveat: false, ...RENDERER_OPTIONS })
      ?? document.createElement('canvas').getContext('webgl2');
    if (gl) {
      probedGpu = rendererString(gl);
      if (gl.canvas !== scene) gl.getExtension('WEBGL_lose_context')?.loseContext();
    }
  } catch { /* no WebGL: gpuTier('') → 'high' */ }
  return probedGpu;
}

/**
 * What Auto detects for this device: phones and tablets 'low', else the GPU tier of `gpu` (a WebGL renderer string;
 * probed from a throwaway context when omitted).
 */
export function detectQuality(gpu?: string): Quality {
  // a phone or tablet (a coarse primary pointer, no mouse or trackpad): 'low' whatever the GPU string says (browsers
  // mask or genericise it, and a tablet's fill rate can't take 'medium' at its native size either)
  if (globalThis.matchMedia?.('(pointer:coarse)').matches && !matchMedia('(any-pointer:fine)').matches) return 'low';
  return gpuTier(gpu ?? probeGpu());
}

const readStore = (s: () => Storage, k: string) => { try { return s().getItem(k); } catch { return null; } };

/** The preset a session starts at, and why: ?quality= > the saved choice > Auto (see the header). */
export function startQuality(params: URLSearchParams, gpu?: string): StartQuality {
  return resolveStartQuality({
    url: params.get('quality'),
    saved: readStore(() => localStorage, LS_CHOICE),
    stepped: readStore(() => sessionStorage, SS_STEPPED),
    detected: detectQuality(gpu),
    measured: readMeasured(readStore(() => localStorage, LS_MEASURED), measuredFor(gpu ?? probeGpu()))?.preset,
  });
}

/** What a stored measurement holds for: this build (its entry script's hashed name), this GPU, this window size. */
export function measuredFor(gpu: string) {
  const src = document.querySelector<HTMLScriptElement>('script[type="module"][src]')?.src ?? '';
  return { build: src.slice(src.lastIndexOf('/') + 1), gpu, pixels: innerWidth * innerHeight * devicePixelRatio ** 2 };
}

/**
 * The active preset once a pipeline exists. Before that (the pipeline's first resolve): startQuality()'s, i.e.
 * ?quality= if given, else the saved choice, else Auto's.
 */
export function defaultQuality(params: URLSearchParams, gpu?: string): Quality {
  if (active) return active;
  return startQuality(params, gpu).quality;
}
