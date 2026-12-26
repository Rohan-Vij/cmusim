import { gpuTier, rendererString } from './gpuTier';
import { LS_CHOICE, LS_MEASURED, readMeasured, resolveStartQuality, SS_STEPPED, type StartQuality } from './qualityAuto';

/**
 * Quality presets (contract C1). Rough GPU cost at 1080p, scene pass + shadows + post:
 *
 *            integrated (Ryzen 4750U Vega 7)   mid desktop (GTX 1660 / RX 6600)
 *   low      46-60 fps                         ~ 3-4 ms   1.0x res, FXAA, 1024² cascades (120 m), major
 *                                                         casters, throttled atlas, no AO / bloom / lamps
 *   medium   33-41 fps                         ~ 5-7 ms   1.0x res, SMAA (FXAA breaks far lane lines
 *                                                         into dashes), 2048² cascades (300 m),
 *                                                         half-res GTAO (8 samples; not from high up), bloom at
 *                                                         night, 4 lamp lights
 *   high     30-37 fps                         ~ 7-9 ms   1.0x res, SMAA, 2048² cascades (420 m),
 *                                                         half-res GTAO (8 samples), bloom, 8 lamp lights
 *   ultra    (opt-in, discrete GPUs)           ~ 9-12 ms  ≤1.5x res, 4x MSAA, 2048² cascades (420 m),
 *                                                         full-res GTAO (16 samples), bloom, 8 lamp lights
 *
 * The cost is mostly fill rate (shadow atlas, full-screen passes) plus vegetation triangles. The shadow
 * atlas is cached on every preset (src/render/shadowCascades.ts): static casters are redrawn a few per frame as the
 * camera moves on, moving ones every frame.
 * Which preset a session starts at (startQuality, the rules in src/render/qualityAuto.ts): ?quality= wins, then the
 * choice saved by the Graphics picker (the weather & time panel, T; the touch menu's GRAPHICS), then Auto: the preset
 * measured on this device with this build, else the detected one (detectQuality: phones / tablets low;
 * src/render/gpuTier.ts: mobile and older integrated GPUs low, newer integrated ones medium, otherwise high), capped by any level Auto stepped down to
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
  /** shadow distance of three's own cascade fit (m along the view; cinema only) */
  shadowFar: number;
  /** distance from the camera (m, any direction) the sharp cascade and all shadows reach (src/render/shadowCascades.ts) */
  shadowNear: number;
  shadowReach: number;
  /** PCF filter radius (texels) */
  shadowRadius: number;
  ao: 'off' | 'half' | 'full';
  aoSamples: number;
  /** lean chain: AO fades out between these heights over the ground (m) and isn't drawn above; from up there its 2.5 m
   *  reach is a few pixels (default: at any height) */
  aoHeight?: readonly [number, number];
  bloom: boolean;
  /** lean chain: no bloom by day, when only the sun's own glints pass its threshold */
  bloomNight?: boolean;
  /** pooled point lights at the nearest street lamps (night) */
  lampLights: number;
  /** PMREM cube face size for the sky environment */
  envSize: number;
  /** shader micro-detail (0..1) */
  detail: number;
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
  low: { pixelRatio: 1, msaa: 0, aa: 'fxaa', lean: true, shadowMap: 1024, shadowFar: 120, shadowNear: 45, shadowReach: 170, shadowRadius: 1.5, ao: 'off', aoSamples: 0, bloom: false, lampLights: 0, envSize: 64, detail: 0.5, shading: 0, skyClouds: 'baked' },
  medium: { pixelRatio: 1, msaa: 0, aa: 'smaa', lean: true, shadowMap: 2048, shadowFar: 300, shadowNear: 105, shadowReach: 400, shadowRadius: 2, ao: 'half', aoSamples: 8, aoHeight: [35, 55], bloom: true, bloomNight: true, lampLights: 4, envSize: 128, detail: 1, shading: 1, skyClouds: 'baked' },
  high: { pixelRatio: 1, msaa: 0, aa: 'smaa', lean: true, shadowMap: 2048, shadowFar: 420, shadowNear: 130, shadowReach: 560, shadowRadius: 2.5, ao: 'half', aoSamples: 8, bloom: true, lampLights: 8, envSize: 256, detail: 1, shading: 2, skyClouds: 'baked' },
  // the pre-rebalance 'high', verbatim (opt-in)
  ultra: { pixelRatio: 1.5, msaa: 4, aa: 'none', shadowMap: 2048, shadowFar: 420, shadowNear: 130, shadowReach: 560, shadowRadius: 2.5, ao: 'full', aoSamples: 16, bloom: true, lampLights: 8, envSize: 256, detail: 1, shading: 2, skyClouds: 'live' },
};

/** Caster set per preset. Cached shadows (src/render/shadowCascades.ts) make small casters nearly free per frame. */
const SHADOW_CASTERS: Record<Quality, QualitySettings['shadowCasters']> = { low: 'major', medium: 'all', high: 'all', ultra: 'all' };
for (const q of QUALITIES) QUALITY[q].shadowCasters = SHADOW_CASTERS[q];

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

/** What a stored measurement holds for: this build (its entry script's hashed name), this GPU, this window size; and the time now. */
export function measuredFor(gpu: string) {
  const src = document.querySelector<HTMLScriptElement>('script[type="module"][src]')?.src ?? '';
  return { build: src.slice(src.lastIndexOf('/') + 1), gpu, pixels: innerWidth * innerHeight * devicePixelRatio ** 2, at: Date.now() };
}

/**
 * The active preset once a pipeline exists. Before that (the pipeline's first resolve): startQuality()'s, i.e.
 * ?quality= if given, else the saved choice, else Auto's.
 */
export function defaultQuality(params: URLSearchParams, gpu?: string): Quality {
  if (active) return active;
  return startQuality(params, gpu).quality;
}
