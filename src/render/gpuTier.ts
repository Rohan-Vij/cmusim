import type { Quality } from './quality';

/**
 * Default quality preset for a GPU, from its WEBGL_debug_renderer_info renderer string, e.g.
 *   "ANGLE (AMD, AMD Radeon(TM) Graphics (0x00001636) Direct3D11 vs_5_0 ps_5_0, D3D11)"  → medium
 *   "ANGLE (NVIDIA, NVIDIA GeForce RTX 3070 (0x00002484) Direct3D11 vs_5_0 ps_5_0, D3D11)" → high
 *   "ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) ...), SwiftShader driver)"   → high
 *
 * Mobile GPUs and Intel's UHD / HD Graphics (shared memory, low fill rate) start at 'low', the faster integrated ones
 * (Radeon, Iris, plain Apple M) at 'medium'; Auto measures and moves on from there. Software renderers and
 * unknown strings start at 'high' so headless screenshots keep the reference look; discrete GPUs
 * start at 'high' ('ultra' is always opt-in). Phones and tablets start at 'low' whatever their GPU string says
 * (src/render/quality.ts defaultQuality). Pure: no DOM or WebGL access.
 */
export function gpuTier(renderer: string | null | undefined): Quality {
  const s = (renderer ?? '').toLowerCase();
  if (!s) return 'high';
  // software rasterisers: keep today's look for screenshots / CI
  if (/swiftshader|llvmpipe|softpipe|software|microsoft basic render/.test(s)) return 'high';

  // AMD APUs: "AMD Radeon(TM) Graphics", "Radeon Graphics", "Radeon Vega 8 Graphics", "Radeon 680M/780M"
  // (a discrete Radeon always carries a model number: RX 6600, R9 390, Pro W6800 …)
  if (/radeon\s*(\(tm\))?\s*graphics/.test(s)) return 'medium';
  if (/radeon[^,)]*\bvega\b/.test(s) || /\bvega\s*\d+\s*graphics/.test(s)) return 'medium';
  if (/radeon\s*(\(tm\))?\s*\d{3}m\b/.test(s)) return 'medium';

  // Intel integrated: Iris, then UHD / HD Graphics (Arc is discrete)
  if (/\biris\b/.test(s)) return 'medium';
  if (/intel/.test(s) && /\b(uhd|hd graphics|hd \d{3,4})\b/.test(s)) return 'low';
  if (/\buhd graphics\b/.test(s)) return 'low';

  // Apple silicon: plain M1/M2/M3/M4 are integrated-class; Pro / Max / Ultra are not
  if (/apple/.test(s) && /\bm\d\b/.test(s) && !/\b(pro|max|ultra)\b/.test(s)) return 'medium';
  if (/apple gpu/.test(s)) return 'low';

  // mobile GPUs
  if (/\bmali\b|adreno|powervr|videocore|immortalis|xclipse/.test(s)) return 'low';

  return 'high';
}

/** The renderer string of a WebGL context (unmasked when the browser allows it), or ''. */
export function rendererString(gl: WebGLRenderingContext | WebGL2RenderingContext): string {
  try {
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const v = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
    return typeof v === 'string' ? v : '';
  } catch {
    return '';
  }
}
