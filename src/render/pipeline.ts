import * as THREE from 'three';
import { prepareGroundNoise } from './groundNoise';
import { SunLight } from 'three/examples/jsm/lights/SunLight.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { FXAAPass } from 'three/examples/jsm/postprocessing/FXAAPass.js';
import type { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import type { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import type { SMAAPass } from 'three/examples/jsm/postprocessing/SMAAPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { nyOffsetMin } from '../atmosphere/astro';
import { env } from '../env';
import { CompileGate, type Recorded } from './compileGate';
import { fitDevice, sceneColour, type Device } from './deviceFit';
import type { BounceLighting } from './bounce';
import { SkyEnvironment } from './environment';
import { gpuTier, rendererString } from './gpuTier';
import { rearView } from './rearView';
import { createGradePass } from './grade';
import { LampRegistry } from './lamps';
import { lampOn, type Solids } from './lampField';
import { litUse, sportsHours } from './lightHours';
import { LeanChain } from './leanChain';
import { finalizedMaterials, finalizeMaterial, followsDetail, renderUniforms } from './materials';
import { useSceneColour } from './postPasses';
import { CINEMA, defaultQuality, isQuality, QUALITY, setActiveQuality, type Quality, type QualitySettings, type Tier } from './quality';
import type { ShadowCascades } from './shadowCascades';
import { SceneCull } from './sceneCull';
import './shadowReceiver';
import { SHADOW_PROXY_LAYER, SHADOW_SLOTS, ShadowPolicy } from './shadowPolicy';

export { SHADOW_PROXY_LAYER };

/**
 * Render pipeline: lights, shadows, image-based lighting, post-processing, final render.
 * Reads `env` (written by src/atmosphere) every frame; never writes it.
 *
 *   scene → scene target (HalfFloat + depth texture; multisampled only when the preset has msaa > 0)
 *         → GTAO (reuses the scene depth; normals reconstructed) → bloom
 *         → OutputPass (ACES tone mapping, sRGB) → colour grade → SMAA/FXAA
 *   The post passes ping-pong between two single-sample HalfFloat targets without depth buffers;
 *   with msaa = 0 the scene draws straight into the first of them (which then carries the depth).
 *   That classic chain serves ultra, cinema and ?cinematic. With `lean` (low, medium, high) src/render/leanChain.ts
 *   does the same with half-size AO, quarter-size bloom and everything but the AA merged into one full-screen pass.
 *
 * Shadows: one SunLight (three r187 cascaded shadow light, 2 cascades in an atlas) that follows the
 * sun by day and the moon by night. sun.castShadow never changes after construction (flipping it
 * recompiles every program): a dim key light or switches.shadows = false clears the atlas once
 * instead. renderer.shadowMap.autoUpdate stays false. Static casters are cached (src/render/shadowCascades.ts, its own
 * chunk): two tiles, near and far, each redrawn over several frames and only when the camera has used up its slack, the
 * sun turned or a caster changed; moving casters are drawn over them every frame. Cinema, and the frames before the chunk
 * arrives, use three's own whole-atlas render. The receiver shader is src/render/shadowReceiver.ts. Per-object
 * policy (cascade-0-only casters, distance-limited casters, layer-3 proxies, the 'major' caster set):
 * src/render/shadowPolicy.ts.
 *
 * Ambient: sky-matched PMREM environment (IBL) plus a weak hemisphere fill. Night: a pool of point
 * lights, constant in size per preset (intensity 0 by day), at the nearest lamps (src/render/lamps.ts).
 *
 * Quality (contract C1): window 'cmusim:quality' {quality, settings} fires on construction, on every
 * setQuality / override and whenever 'cmusim:quality-request' arrives. setQuality() compiles the next
 * preset while the current one keeps rendering and swaps when ready.
 * Loading: precompile(object) starts an object's programs as soon as the loader has built it; warmup() then waits only
 * for what the start position can show (every heading), the shadow depth and post programs. The rest compiles in the
 * background a few objects per frame, behind src/render/compileGate.ts, which keeps a draw out until its program is
 * ready instead of blocking the frame. settled() resolves when nothing is left.
 * Scene changes (contract C4): window 'cmusim:scene-changed' rescans shadow policy and lamps (and redraws the
 * tiles), except when only hero LOD0 levels streamed in / out and they hold nothing either scan acts on.
 *
 * Cinema (the video-only tier, ?quality=cinema or setQuality('cinema')): quality stays 'ultra' (what content builds
 * for), the settings are CINEMA, and the cinema chunk (./cinema, loaded on demand) patches the sky and the materials;
 * with `accumulate` on (the cinematic capture sets it) render() averages CINEMA.samples jittered sub-frames.
 */
export interface PipelineOptions {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  quality?: Quality;
}

const FLASH = new THREE.Color(0.75, 0.82, 1.0);
const MOON = new THREE.Color(0.55, 0.66, 1.0);
/** a layer nothing is on: an atlas pass that sees only it just clears the map */
const EMPTY_LAYER = 30;
/** layer used while warming shadow-depth programs (the main pass sees nothing, the sun is on it) */
const WARM_LAYER = 29;
/** ms the loader waits for the programs the start view doesn't need; the late ones then begin with a plain stand-in */
const TAIL_MS = 1500;
/** ms a frame may spend on a new lamp field after loading (a step more at most: lampField.ts bakeSteps) */
const BAKE_SLICE = 3;
/** ms a frame gives to building the next preset's shaders (a quality switch); one program can take longer */
const PRESET_SLICE_MS = 8;

/**
 * Attribution switches (window.cmusim.pipeline.toggle(name, on?)). They survive quality changes.
 *   post         whole post chain (off = plain renderer.render, no tone-mapping pass)
 *   gtao, bloom, output, grade, aa   individual composer passes (skipped when off)
 *   shadows      sun/moon shadows (off = atlas cleared once, then never rendered; no recompile)
 *   shadowUpdate draw into the shadow maps (off = frozen maps: isolates its cost)
 *   lamps        pooled street-lamp point lights (off removes the lights: recompiles once)
 */
export const PIPELINE_SWITCHES = ['post', 'gtao', 'bloom', 'output', 'grade', 'aa', 'shadows', 'shadowUpdate', 'lamps'] as const;
export type PipelineSwitch = (typeof PIPELINE_SWITCHES)[number];

/** One post chain, cached per pass configuration so preset switches reuse its compiled programs. */
interface PostChain {
  key: string;
  /** the lean chain; the composer and its passes are then absent (see classic()) */
  lean: LeanChain | null;
  /** what the scene pass draws into (classic: === rt1 unless MSAA) */
  sceneRT: THREE.WebGLRenderTarget;
  w: number;
  h: number;
}
interface ClassicChain extends PostChain {
  lean: null;
  composer: EffectComposer;
  scenePass: RenderPass;
  rt1: THREE.WebGLRenderTarget;
  rt2: THREE.WebGLRenderTarget;
  gtao: GTAOPass | null;
  bloom: UnrealBloomPass | null;
  output: OutputPass;
  grade: ShaderPass;
  aa: SMAAPass | FXAAPass | null;
}
const classic = (c: PostChain) => (c.lean ? null : (c as ClassicChain));

export interface PipelineStats {
  /** PMREM regenerations since start */
  envRegens: number;
  /** frames that drew into the shadow maps */
  shadowUpdates: number;
  /** one-off atlas clears (dim key light / shadows switched off) */
  atlasClears: number;
  /** meshes with a patched intersectsFrustum (shadowCascade / shadowMaxDist) */
  patchedCasters: number;
  /** a moving shadow caster exists (drawn every frame, see src/render/shadowPolicy.ts) */
  dynamicCasters: boolean;
  /** tile renders per cascade (near, far) since start */
  cascadeRenders: number[];
  /** 'major': the C2 small casters are left out of the atlas (QualitySettings.shadowCasters) */
  shadowCasters: 'all' | 'major';
  lamps: number;
  lampScans: number;
  /** cached post chains */
  chains: number;
}

/**
 * GLSL that zeroes a non-finite colour. Valid in GLSL ES 1.00 (OutputPass is a RawShaderMaterial) and 3.00:
 * any comparison with NaN is false and +-Inf fails the range test, so both land in the branch.
 */
const glslSanitize = (v: string) => `if ( !all( lessThan( abs( ${v} ), vec3( 1e30 ) ) ) ) ${v} = vec3( 0.0 );`;

/**
 * SMAAPass and GTAOPass (~75 kB together; low uses neither) live in their own chunk (./postExtras), fetched
 * in parallel with the data at startup. A chain built before it arrives stands in FXAA for SMAA and no AO
 * (the effective settings are part of the chain key); warmup() and setQuality() wait for the chunk, so
 * every warmed chain is the real one.
 */
let extras: typeof import('./postExtras') | null = null;
const extrasReady: Promise<void> = import('./postExtras')
  .then((m) => { extras = m; })
  .catch((e) => { console.warn('[pipeline] SMAA / GTAO chunk failed to load: FXAA and no AO instead', e); });
/** Cached shadow tiles; until this chunk arrives three redraws the whole atlas. */
let cascadesMod: typeof import('./shadowCascades') | null = null;
const cascadesReady: Promise<void> = import('./shadowCascades')
  .then((m) => { cascadesMod = m; })
  .catch((e) => { console.warn('[pipeline] shadow cascade chunk failed to load: whole atlas every frame', e); });
const effectiveAA = (s: QualitySettings) => (s.aa === 'smaa' && !extras ? 'fxaa' : s.aa);
const effectiveAO = (s: QualitySettings) => (extras || s.lean ? s.ao : 'off');

const chainKey = (s: QualitySettings) => s.lean ? `lean|${effectiveAA(s)}|${s.ao !== 'off' ? 1 : 0}|${s.bloom ? 1 : 0}` : `${s.msaa}|${effectiveAA(s)}|${effectiveAO(s)}|${s.aoSamples}|${s.bloom ? 1 : 0}`;

/** Render targets owned by a post chain (its own + every pass's, one level of arrays deep). */
function chainTargets(chain: PostChain): THREE.WebGLRenderTarget[] {
  const c = classic(chain);
  if (!c) return chain.lean!.targets();
  const out = new Set<THREE.WebGLRenderTarget>([c.sceneRT, c.rt1, c.rt2]);
  for (const pass of c.composer.passes) {
    for (const v of Object.values(pass)) {
      for (const x of Array.isArray(v) ? v : [v]) if ((x as THREE.WebGLRenderTarget)?.isWebGLRenderTarget) out.add(x);
    }
  }
  return [...out];
}

/** ?cinematic: scripted captures keep the classic chain (src/cinematic/dof.ts inserts a pass into its composer) */
const CINEMATIC = new URLSearchParams(location.search).has('cinematic');

/** casters with the same key get the same shadow-depth program */
function depthKind(o: THREE.Mesh): string {
  const m = [o.material].flat()[0] as THREE.MeshStandardMaterial | undefined, g = o.geometry, i = o as unknown as THREE.InstancedMesh & THREE.SkinnedMesh;
  const cut = !!m && (m.alphaTest > 0 || m.alphaToCoverage || !!m.displacementMap);
  return [o.customDepthMaterial?.uuid, i.isInstancedMesh, !!i.instanceColor, i.isSkinnedMesh, (o as unknown as THREE.BatchedMesh).isBatchedMesh, (o as unknown as THREE.Points).isPoints, (o as unknown as THREE.Line).isLine,
    m?.side, m?.shadowSide, cut && m.uuid, !!m?.map, !!m?.wireframe, Object.keys(g.morphAttributes).join(), Object.entries(g.attributes).map(([n, a]) => n + a.itemSize).join()].join('|');
}

const tick = () => new Promise<void>((res) => setTimeout(res, 16));

export class RenderPipeline {
  /** layer seen only by the sun's shadow camera (contract C2) */
  readonly SHADOW_PROXY_LAYER = SHADOW_PROXY_LAYER;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;
  private readonly sun: SunLight;
  private readonly hemi: THREE.HemisphereLight;
  private readonly sky: SkyEnvironment;
  private readonly policy: ShadowPolicy;
  private cascades: ShadowCascades | null = null;
  private readonly lamps: LampRegistry;
  /** the baked bounced light (src/render/bounce.ts); null until its chunk is in */
  bounce: BounceLighting | null = null;
  private chain!: PostChain;
  private readonly chains = new Map<string, PostChain>();
  /** terrain height at a position of the scene (main sets it); without one the camera counts as near the ground */
  groundAt: ((x: number, z: number) => number) | null = null;
  /** per-setting overrides on top of the preset (see override()) */
  private overrides: Partial<QualitySettings> = {};
  readonly switches: Record<PipelineSwitch, boolean> = {
    post: true, gtao: true, bloom: true, output: true, grade: true, aa: true, shadows: true, shadowUpdate: true, lamps: true,
  };
  private lampLights: THREE.PointLight[] = [];
  /** holds the pooled lamp lights, so resizing the pool never changes scene.children */
  private readonly lampGroup = new THREE.Group();
  private lampIdx = new Int32Array(1);
  private lampD2 = new Float64Array(1);
  private lampsDark = false;
  private lampUpdateAt = 0;
  private lampScans = 0;
  private frame = 0;
  private time = 0;
  private width = innerWidth;
  private height = innerHeight;
  // shadow cadence
  private forceShadow = true;
  private atlasCleared = false;
  private clearAtlasPending = false;
  private shadowUpdates = 0;
  private atlasClears = 0;
  private depthWarmVersion = -1;
  /** hero ids of the 'heroes' / 'sign-text' scene changes since the last update(); otherChange: any other source */
  private readonly heroChanges = new Set<string>();
  private otherChange = false;
  private qToken = 0;
  /** flat scene walks over the static roots src/main.ts hands it (src/render/sceneCull.ts) */
  readonly cull: SceneCull;
  /** WebGL renderer string (WEBGL_debug_renderer_info) and the preset it maps to */
  readonly gpu: string;
  readonly gpuQuality: Quality;
  private readonly gate: CompileGate;
  /** materials x geometry layouts whose programs were started */
  private readonly compiled = new Set<string>();
  private settleWaiters: (() => void)[] = [];
  quality: Quality;
  /** the cinema tier is on (quality is then 'ultra') */
  cinema = false;
  /** cinema: render() averages jittered sub-frames (set by the cinematic capture) */
  accumulate = false;
  private cinemaFx: { render(): boolean } | null = null;
  private cinemaReady: Promise<void> | null = null;
  /** the preset last announced via 'cmusim:quality' (what content modules should build for) */
  contentQuality: Quality;
  settings: QualitySettings;
  /** turn post-processing off entirely (debug / comparison); same as toggle('post') */
  get postEnabled() { return this.switches.post; }
  set postEnabled(on: boolean) { this.switches.post = on; }

  constructor(opts: PipelineOptions) {
    ({ renderer: this.renderer, scene: this.scene, camera: this.camera } = opts);
    const r = this.renderer;
    r.debug.checkShaderErrors = false; // it stalls on every program's first use; the compile gate reports failed links
    this.gate = new CompileGate(r, this.scene, this.camera);
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFShadowMap;
    r.shadowMap.autoUpdate = false; // the cadence in updateShadows() sets needsUpdate
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = env.exposure;

    this.hemi = new THREE.HemisphereLight(env.skyColor, env.groundColor, env.ambientIntensity * 0.15);
    this.sun = new SunLight(env.sunColor, env.sunIntensity);
    this.sun.castShadow = true; // never flipped afterwards (see header)
    this.sun.shadow.camera.near = 0.5;
    this.sun.shadow.bias = -0.0002;
    this.sun.shadow.normalBias = 0.06;
    this.lampGroup.name = 'lampLights';
    this.scene.add(this.hemi, this.sun, this.lampGroup);

    this.gpu = rendererString(r.getContext());
    this.gpuQuality = gpuTier(this.gpu);
    const params = new URLSearchParams(location.search);
    this.quality = opts.quality ?? defaultQuality(params, this.gpu);
    this.cinema = !opts.quality && params.get('quality') === 'cinema';
    if (this.cinema) void this.loadCinema();
    this.contentQuality = this.quality;
    this.device = { maxTexture: r.capabilities.maxTextureSize, float: r.extensions.has('EXT_color_buffer_float'), half: r.extensions.has('EXT_color_buffer_half_float') };
    useSceneColour(sceneColour(this.device));
    if (!this.device.float) console.warn(`[pipeline] no float colour targets here: drawing the scene in ${sceneColour(this.device)}, without AO and MSAA`);
    this.settings = { ...this.preset() };
    setActiveQuality(this.quality);
    this.sky = new SkyEnvironment(r, this.settings.envSize);
    this.policy = new ShadowPolicy(this.scene, this.camera, this.sun);
    this.cull = new SceneCull(r, this.scene, this.sun);
    this.cull.drawable = (m) => this.gate.isReady(m);
    if (params.get('cull') === '0') this.cull.enabled = false;
    this.lamps = new LampRegistry(this.scene, (m) => this.adoptStray(m));
    this.policy.visit = (m) => this.adoptStray(m);
    this.applyQuality();
    addEventListener('cmusim:quality-request', this.onQualityRequest);
    addEventListener('cmusim:scene-changed', this.onSceneChanged);
    this.announce();
  }

  private readonly onQualityRequest = () => this.announce();

  private readonly onSceneChanged = (e: Event) => {
    const d = (e as CustomEvent<{ source?: string; id?: string } | undefined>).detail;
    if ((d?.source === 'heroes' || d?.source === 'sign-text') && d.id) this.heroChanges.add(d.id);
    else this.otherChange = true;
  };

  /**
   * True when every hero in heroChanges is a top-level hero root whose LOD0 (the level that streams) holds nothing
   * the shadow policy or the lamp registry acts on: no caster, no C2 / dynamic flags, no lamps, only finalized
   * materials. Then neither whole-scene rescan can change anything (the shadow / collision proxies and the
   * night-lighting anchor stay resident and were scanned when they were added).
   */
  private inertHeroChanges(): boolean {
    for (const id of this.heroChanges) {
      const root = this.scene.children.find((o) => o.name === `model:${id}` || (o.userData.hero as { id?: string } | undefined)?.id === id);
      const lod0 = (root as THREE.LOD | undefined)?.levels?.[0]?.object;
      if (!lod0) return false;
      let inert = true;
      lod0.traverse((o) => {
        const ud = o.userData;
        if (o.castShadow || ud.dynamic || ud.shadowCascade || ud.shadowMaxDist !== undefined || ud.lampHeads || ud.lightPoints) inert = false;
        const m = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh).material : null;
        for (const mat of m ? (Array.isArray(m) ? m : [m]) : []) {
          if ((mat as THREE.MeshStandardMaterial).isMeshStandardMaterial && !finalizedMaterials.has(mat)) inert = false;
        }
      });
      if (!inert) return false;
    }
    return true;
  }

  private announce() {
    this.contentQuality = this.quality;
    setActiveQuality(this.quality);
    dispatchEvent(new CustomEvent('cmusim:quality', { detail: { quality: this.quality, tier: this.tier, settings: { ...this.settings } } }));
  }

  /** the active tier: the preset, or 'cinema' */
  get tier(): Tier { return this.cinema ? 'cinema' : this.quality; }

  /** what the GPU can do: the presets are cut to it */
  private device!: Device;

  private preset(q = this.quality, cinema = this.cinema): QualitySettings {
    const s = cinema ? CINEMA : QUALITY[q];
    return fitDevice(CINEMATIC && s.lean ? { ...s, lean: false } : s, this.device, cinema ? 2 : SHADOW_SLOTS); // (cinema: three's own two cascades)
  }

  /** fetch the cinema chunk once and install its sky, surface terms and sub-frame renderer */
  private loadCinema(): Promise<void> {
    return (this.cinemaReady ??= import('./cinema').then((m) => {
      this.cinemaFx = m.installCinema({
        renderer: this.renderer, scene: this.scene, camera: this.camera, sun: this.sun, chain: () => this.chain as ClassicChain, // the cinema tier never runs the lean chain
        once: () => this.renderOnce(), active: () => this.cinema && this.postEnabled, envSize: () => this.settings.envSize,
        samples: () => (this.cinema && this.accumulate && this.postEnabled ? this.settings.samples ?? 1 : 1),
        lit: () => this.switches.shadows && this.switches.shadowUpdate && this.sun.intensity > 0.01,
      });
    }).catch((e) => { console.warn('[pipeline] cinema chunk failed to load: ultra look instead', e); }));
  }

  /** the active post chain's composer (null with the lean chain) */
  get composer(): EffectComposer | null { return classic(this.chain)?.composer ?? null; }
  private get gtao() { return this.chain.lean ? this.chain.lean.ao : classic(this.chain)!.gtao; }
  private get bloom() { return this.chain.lean ? this.chain.lean.bloom : classic(this.chain)!.bloom; }
  private get aa() { return this.chain.lean ? this.chain.lean.aa : classic(this.chain)!.aa; }

  get stats(): PipelineStats {
    return {
      envRegens: this.sky.regens,
      shadowUpdates: this.shadowUpdates + (this.cascades?.updates ?? 0),
      atlasClears: this.atlasClears,
      patchedCasters: this.policy.patched,
      dynamicCasters: this.policy.hasDynamic,
      cascadeRenders: this.cascades ? [...this.cascades.renders] : [],
      shadowCasters: this.policy.majorOnly ? 'major' : 'all',
      lamps: this.lamps.count,
      lampScans: this.lampScans,
      chains: this.chains.size,
    };
  }

  /** Ask for a shadow-atlas render on the next frame (e.g. after moving a static caster). */
  requestShadowUpdate() {
    this.forceShadow = true;
  }

  /**
   * Switch quality preset (also window.cmusim.pipeline.setQuality). The next preset's programs and
   * post chain compile while the current one keeps rendering; the promise resolves once swapped.
   * A newer call supersedes a pending one.
   */
  async setQuality(tier: Tier, moment?: () => Promise<void>): Promise<void> {
    const cinema = tier === 'cinema', q = cinema ? 'ultra' : tier;
    if (!isQuality(q)) throw new Error(`unknown quality ${q} (low | medium | high | ultra | cinema)`);
    const token = ++this.qToken;
    const t0 = performance.now();
    if (cinema) await this.loadCinema();
    const next = { ...this.preset(q, cinema), ...this.overrides };
    // (the ground's noise in slices meanwhile: else its first use builds it, some 100 ms in the first frame after the swap)
    await Promise.all([this.precompilePreset(next, () => token !== this.qToken), next.shading >= 2 ? prepareGroundNoise() : null]);
    await moment?.(); // Auto swaps while the player stands still
    if (token !== this.qToken) {
      // another choice came in between: the chain compiled for this one must not keep its targets (4x MSAA on ultra)
      for (const c of this.chains.values()) if (c !== this.chain) this.sleepChain(c);
      return;
    }
    this.quality = q;
    this.cinema = cinema;
    this.settings = next;
    this.applyQuality();
    this.announce();
    performance.measure('cm:quality-switch', { start: t0 });
  }

  /**
   * Override individual preset settings (kept across setQuality), e.g. override({ ao: 'off' }),
   * override({ shadowMap: 1024, pixelRatio: 1 }), override({ msaa: 0 }). override(null) clears all.
   * Applies immediately (a configuration never seen before compiles on the next frame).
   */
  override(o: Partial<QualitySettings> | null) {
    this.overrides = o ? { ...this.overrides, ...o } : {};
    this.settings = { ...this.preset(), ...this.overrides };
    this.applyQuality();
    this.announce();
    return { quality: this.quality, overrides: { ...this.overrides } };
  }

  /** Flip one attribution switch (see PIPELINE_SWITCHES); returns the full switch state. */
  toggle(name: PipelineSwitch, on = !this.switches[name]) {
    if (!(name in this.switches)) throw new Error(`unknown switch ${name} (${PIPELINE_SWITCHES.join(' | ')})`);
    this.switches[name] = on;
    if (name === 'lamps') this.setLampLightCount(on ? this.settings.lampLights : 0);
    if (name === 'shadows' || name === 'shadowUpdate') this.forceShadow = true;
    this.applySwitches();
    return this.passes();
  }

  /** Current switch state; a pass the preset doesn't build (e.g. gtao on low) reports 'n/a'. */
  passes(): Record<PipelineSwitch, boolean | 'n/a'> {
    const sw = this.switches;
    return {
      ...sw,
      gtao: this.gtao ? sw.gtao : 'n/a',
      bloom: this.bloom ? sw.bloom : 'n/a',
      aa: this.aa ? sw.aa : 'n/a',
    };
  }

  private applySwitches() {
    const sw = this.switches;
    const c = classic(this.chain);
    if (!c) {
      const { gtao, bloom, output, grade, aa } = sw;
      this.chain.lean!.on = { gtao, bloom, output, grade, aa };
      return;
    }
    if (c.gtao) c.gtao.enabled = sw.gtao;
    if (c.bloom) c.bloom.enabled = sw.bloom;
    if (c.aa) c.aa.enabled = sw.aa;
    c.output.enabled = sw.output;
    c.grade.enabled = sw.grade;
  }

  /** Device-pixel size of the post targets (floored: fractional DPRs never give fractional targets). */
  private pixelSize(s: QualitySettings) {
    const pr = Math.min(devicePixelRatio, s.pixelRatio);
    return { pr, w: Math.max(1, Math.floor(this.width * pr)), h: Math.max(1, Math.floor(this.height * pr)) };
  }

  private applyQuality() {
    const s = this.settings;
    const r = this.renderer;
    const { pr, w, h } = this.pixelSize(s);
    if (r.getPixelRatio() !== pr) r.setPixelRatio(pr);

    // shadows
    const sh = this.sun.shadow;
    if (sh.mapSize.x !== s.shadowMap) {
      sh.mapSize.set(s.shadowMap, s.shadowMap);
      sh.map?.dispose();
      (sh as unknown as { map: THREE.WebGLRenderTarget | null }).map = null;
    }
    sh.camera.far = s.shadowFar;
    sh.radius = s.shadowRadius;
    // world-space normal offset ≈ 1-2 texels of the near cascade
    sh.normalBias = 0.05 * (2048 / s.shadowMap) * (s.shadowFar / 420) + 0.02;
    this.setupCascades();
    this.policy.majorOnly = s.shadowCasters === 'major';
    this.forceShadow = true;

    // IBL resolution (one PMREM generator per size: no blur-program churn)
    this.sky.size = s.envSize;
    this.sky.update(this.time, true);
    this.scene.environment = this.sky.texture;

    renderUniforms.uDetail.value = s.detail;
    this.setLampLightCount(this.switches.lamps ? s.lampLights : 0);

    // post chain: cached per configuration; an idle chain frees its render targets
    const key = chainKey(s);
    let chain = this.chains.get(key);
    if (!chain) {
      chain = this.buildChain(s, w, h);
      this.chains.set(key, chain);
    } else if (chain.w !== w || chain.h !== h) {
      this.sizeChain(chain, w, h);
    }
    if (this.chain && this.chain !== chain) this.sleepChain(this.chain);
    this.chain = chain;
    this.applySwitches();
  }

  private buildChain(s: QualitySettings, w: number, h: number): PostChain {
    const r = this.renderer;
    if (s.lean) {
      const m = effectiveAA(s);
      const lean = new LeanChain({ ao: s.ao !== 'off', bloom: s.bloom }, m === 'smaa' && extras ? new extras.SMAAPass() : m === 'fxaa' ? new FXAAPass() : null);
      lean.setSize(w, h);
      return { key: chainKey(s), lean, sceneRT: lean.sceneRT, w, h };
    }
    const ms = s.msaa > 0;
    const ao = effectiveAO(s);
    const depthTex = ao !== 'off' || s.bloom; // GTAO and the bloom sky mask read the scene depth
    const target = (o: THREE.RenderTargetOptions) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 0, ...o });
    const rt1 = target({ depthBuffer: !ms, depthTexture: !ms && depthTex ? new THREE.DepthTexture(w, h) : null });
    const rt2 = target({ depthBuffer: false });
    const sceneRT = ms ? target({ samples: s.msaa, depthBuffer: true, depthTexture: depthTex ? new THREE.DepthTexture(w, h) : null }) : rt1;
    rt1.texture.name = 'cm.post.a';
    rt2.texture.name = 'cm.post.b';
    if (ms) sceneRT.texture.name = 'cm.scene.msaa';

    const composer = new EffectComposer(r, rt1);
    composer.renderTarget2.dispose(); // EffectComposer clones rt1 (samples, depth and all): use the lean one
    composer.renderTarget2 = rt2;
    composer.setPixelRatio(1); // sizes are already device pixels
    // the scene pass draws into sceneRT; the passes then ping-pong rt1/rt2 (sceneRT may be rt1)
    composer.swapBuffers = function (this: EffectComposer) {
      const prev = this.readBuffer;
      this.readBuffer = this.writeBuffer;
      this.writeBuffer = prev === sceneRT && sceneRT !== rt1 ? (this.readBuffer === rt1 ? rt2 : rt1) : prev;
    };
    const scenePass = new RenderPass(this.scene, this.camera);
    (scenePass as unknown as { target: THREE.WebGLRenderTarget }).target = sceneRT;
    composer.addPass(scenePass);

    let gtao: GTAOPass | null = null;
    if (ao !== 'off' && extras) {
      const { GTAOPass } = extras;
      gtao = new GTAOPass(this.scene, this.camera, w, h, { depthTexture: sceneRT.depthTexture! });
      if (ao === 'half') {
        const base = GTAOPass.prototype.setSize;
        const g = gtao;
        gtao.setSize = (sw: number, sh: number) => base.call(g, Math.ceil(sw / 2), Math.ceil(sh / 2));
      }
      // Contact-scale AO: a 2.5 m world radius with 2 m thickness keeps it to corners, wall feet, arcades and the
      // undersides of things (a 5 m radius / 8 m thickness drew dark halos behind trees and poles against walls far
      // behind them and greyed whole wall bases). The pass multiplies the lit colour, sunlit pixels included, so the
      // blend stays below full strength to keep it from doubling the shadow map in shade; the ground's baked contact
      // shadows (src/landscape/contact.ts) ease off on presets with GTAO for the same reason. Sky pixels have no
      // depth (the dome doesn't write it) and are skipped by the pass, so nothing bleeds into the sky.
      gtao.updateGtaoMaterial({ radius: 2.5, distanceExponent: 1.6, thickness: 2, distanceFallOff: 1, scale: 1.1, samples: s.aoSamples, screenSpaceRadius: false });
      gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 });
      gtao.blendIntensity = 0.8;
      composer.addPass(gtao);
    }
    let bloom: UnrealBloomPass | null = null;
    if (s.bloom) {
      bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.3, 0, 6);
      // tight falloff: most energy in the small mips (glints, lamps), little screen-wide haze
      bloom.compositeMaterial.uniforms.bloomFactors.value = [1.0, 0.7, 0.35, 0.12, 0.04];
      // soft-knee high pass (subtract the threshold) with a luminance cap; the HDR sky is damped
      // via the scene depth so a bright sky never washes over the city
      const hp = bloom.materialHighPassFilter;
      hp.uniforms.tDepth = { value: sceneRT.depthTexture };
      hp.defines = { ...(hp.defines ?? {}), CM_SKY_MASK: sceneRT.depthTexture ? 1 : 0 };
      hp.fragmentShader = hp.fragmentShader
        .replace('uniform float smoothWidth;', 'uniform float smoothWidth;\nuniform sampler2D tDepth;')
        // NaN-safe: one non-finite scene fragment must never be blurred over the whole screen
        .replace('vec4 texel = texture2D( tDiffuse, vUv );', `vec4 texel = texture2D( tDiffuse, vUv );\n${glslSanitize('texel.rgb')}`)
        .replace('gl_FragColor = mix( outputColor, texel, alpha );', `
        float k = max( v - luminosityThreshold, 0.0 ) / max( v, 1e-4 );
        vec3 c = texel.rgb * k;
        c *= min( 1.0, 6.0 / max( v * k, 1e-4 ) );
        #if CM_SKY_MASK == 1
          if ( texture2D( tDepth, vUv ).x >= 0.99999 ) c *= 0.1;
        #endif
        gl_FragColor = vec4( c, 1.0 );`);
      hp.needsUpdate = true;
      composer.addPass(bloom);
    }
    const output = new OutputPass();
    // the scene composite: a non-finite HDR value turns black here instead of reaching grade / AA
    output.material.fragmentShader = output.material.fragmentShader.replace(
      'gl_FragColor = texture2D( tDiffuse, vUv );',
      `gl_FragColor = texture2D( tDiffuse, vUv );\n${glslSanitize('gl_FragColor.rgb')}`,
    );
    output.material.needsUpdate = true;
    composer.addPass(output);
    const grade = createGradePass();
    composer.addPass(grade);
    let aa: SMAAPass | FXAAPass | null = null;
    const aaMode = effectiveAA(s);
    if (aaMode === 'smaa' && extras) aa = new extras.SMAAPass();
    else if (aaMode === 'fxaa') aa = new FXAAPass();
    if (aa) composer.addPass(aa);

    // full-screen passes never depth-test (rt1 may still hold the scene depth)
    for (const pass of composer.passes) {
      if (pass === scenePass) continue;
      for (const v of Object.values(pass)) {
        for (const m of Array.isArray(v) ? v : [v]) {
          if ((m as THREE.ShaderMaterial)?.isShaderMaterial) { m.depthTest = false; m.depthWrite = false; }
        }
      }
    }
    const chain: ClassicChain = { key: chainKey(s), lean: null, composer, scenePass, sceneRT, rt1, rt2, gtao, bloom, output, grade, aa, w, h };
    return chain;
  }

  private sizeChain(chain: PostChain, w: number, h: number) {
    chain.w = w;
    chain.h = h;
    const c = classic(chain);
    if (!c) { chain.lean!.setSize(w, h); return; }
    c.composer.setSize(w, h); // rt1, rt2 and every pass
    if (c.sceneRT !== c.rt1) c.sceneRT.setSize(w, h);
  }

  /** An idle chain keeps its passes (so its programs stay compiled) but frees its GPU targets. */
  private sleepChain(c: PostChain) {
    for (const rt of chainTargets(c)) rt.dispose();
  }

  private setLampLightCount(n: number) {
    while (this.lampLights.length > n) {
      const l = this.lampLights.pop()!;
      this.lampGroup.remove(l);
      l.dispose();
    }
    while (this.lampLights.length < n) {
      const l = new THREE.PointLight(0xffffff, 0, 30, 2);
      this.lampLights.push(l);
      this.lampGroup.add(l);
    }
    if (this.lampIdx.length < n + 1) { this.lampIdx = new Int32Array(n + 1); this.lampD2 = new Float64Array(n + 1); }
    this.lampsDark = false;
    this.lampUpdateAt = 0;
  }

  /** Any standard material that skipped the factory still gets the shared lighting treatment. */
  private adoptStray(mesh: THREE.Mesh) {
    const m = mesh.material;
    for (const mat of Array.isArray(m) ? m : [m]) {
      if (!finalizedMaterials.has(mat) && (mat as THREE.MeshStandardMaterial).isMeshStandardMaterial) finalizeMaterial(mat, 'hard');
    }
  }

  private scanLamps() {
    const t0 = performance.now();
    this.lamps.scan(env.night > 0.01);
    if (this.lamps.bakeField()) this.useLampField();
    this.lampScans++;
    this.lampUpdateAt = 0;
    performance.measure('cm:lamp-scan', { start: t0 });
  }

  private useLampField() {
    renderUniforms.uLampPool.value = this.lamps.field.texture;
    renderUniforms.uLampPoolBox.value.copy(this.lamps.field.box);
    this.lampUpdateAt = 0;
  }

  /** The ground's height and the buildings that stop lamp light (main.ts, once both are there). */
  setLampSite(ground: (x: number, z: number) => number, solids: Solids) { this.lamps.setSite(ground, solids); }

  /** local hour 0..24 in Pittsburgh; the UTC offset is looked up again only when the simulated time has moved an hour */
  private localHour(): number {
    const ms = env.time.getTime();
    if (!(Math.abs(ms - this.offsetAt) < 36e5)) { this.offsetAt = ms; this.offsetMin = nyOffsetMin(ms); }
    return (((ms / 6e4 + this.offsetMin) / 60) % 24 + 24) % 24;
  }
  private offsetAt = NaN;
  private offsetMin = 0;

  private updateLampLights() {
    const lights = this.lampLights, n = lights.length, night = env.night, hour = this.localHour();
    const sports = sportsHours(hour) * lampOn(1, night), field = this.lamps.field;
    litUse(hour, night, renderUniforms.uLitUse.value);
    // the baked lamp field (CM_LAMPS): the light of every lamp, everywhere
    renderUniforms.uLampK.value.set(night > 0.05 && field.texture ? 1 : 0, field.y0, field.yr, sports);
    if (!n) return;
    if (night <= 0.05 || !this.lamps.count) {
      if (!this.lampsDark) for (const l of lights) l.intensity = 0;
      this.lampsDark = true;
      return;
    }
    this.lampsDark = false;
    // glints: nearest N (+1 so the farthest pooled light fades out instead of popping)
    const c = this.camera.position;
    const idx = this.lampIdx, d2 = this.lampD2, p = this.lamps.positions;
    const found = this.lamps.nearest(c.x, c.y, c.z, n + 1, idx, d2);
    const cutoff = Math.sqrt(d2[Math.min(n, found - 1)]);
    for (let i = 0; i < n; i++) {
      const l = lights[i];
      if (i >= found) { l.intensity = 0; continue; }
      const fade = found > n ? 1 - THREE.MathUtils.smoothstep(Math.sqrt(d2[i]), cutoff * 0.75, cutoff) : 1;
      const k = idx[i] * 3, look = this.lamps.looks[idx[i]];
      l.position.set(p[k], p[k + 1], p[k + 2]);
      l.color.copy(look.colour);
      l.distance = look.range;
      l.intensity = look.cd * fade * this.lamps.on(idx[i], night, sports);
    }
  }

  /** Create the cached tiles once their chunk is in, and apply the preset to them. */
  private setupCascades() {
    if (!this.cascades && cascadesMod) {
      this.cascades = new cascadesMod.ShadowCascades(this.renderer, this.scene, this.sun, this.policy);
      this.cascades.pack = (casters) => this.cull.pack(casters);
    }
    const s = this.settings;
    this.cascades?.configure({ size: s.shadowMap, near: s.shadowNear, far: s.shadowReach }, this.cinema);
    this.forceShadow = true;
  }

  /** Per frame: hand the shadow pass its work (see header). */
  private updateShadows() {
    const sm = this.renderer.shadowMap;
    sm.autoUpdate = false;
    if (!this.cascades && cascadesMod) this.setupCascades();
    const tiles = this.cascades?.bypass ? null : this.cascades;
    const lit = this.switches.shadows && this.sun.intensity > 0.01;
    if (!lit) {
      if (this.atlasCleared) return;
      if (!tiles) { this.clearAtlasPending = true; return; }
      tiles.clear = true;
      sm.needsUpdate = true;
      this.atlasCleared = true;
      this.atlasClears++;
      return;
    }
    if (tiles) {
      tiles.clear = false;
      tiles.frozen = !this.switches.shadowUpdate;
      if (this.forceShadow) tiles.sync = true;
      sm.needsUpdate = true; // the tiles decide what, if anything, is drawn
    } else {
      if (!this.switches.shadowUpdate) return;
      sm.needsUpdate = true;
      this.shadowUpdates++;
    }
    this.forceShadow = false;
    this.atlasCleared = false;
  }

  /** Called once per frame after Atmosphere.update(). */
  update(dt: number, focus: THREE.Vector3) {
    this.time += dt;
    this.frame++;
    this.pumpCompiles(dt);
    void focus;

    // --- late scene changes (contract C4): shadow policy, lamp registry, stray materials
    if (this.heroChanges.size && !this.otherChange && this.inertHeroChanges()) {
      // only hero LOD0 levels streamed in / out, holding nothing either scan acts on: skip the two whole-scene
      // walks and the full atlas redraw (a stream event every second or so while flying made each a hitch)
      this.policy.markClean();
      this.lamps.dirty = false;
    }
    this.heroChanges.clear();
    this.otherChange = false;
    // (a whole-scene walk each: not both in one frame. The policy's hands the stray materials over in time)
    if (this.policy.check()) {
      if (!this.policy.changed || this.lamps.within(this.policy.changed)) this.lamps.dirty = true;
    } else if (this.lamps.dirty || (env.night > 0.01 && !this.lamps.nightScanned)) this.scanLamps();
    else if (this.lamps.step(BAKE_SLICE)) this.useLampField();

    // --- key light: sun by day, moon by night (one cascaded shadow light)
    const moonLight = env.moonIntensity * 0.9;
    const useMoon = env.sunIntensity < 0.05 && moonLight > env.sunIntensity;
    const dir = useMoon ? env.moonDir : env.sunDir;
    this.sun.position.copy(dir).normalize();
    if (this.sun.position.y < 0.02) this.sun.position.y = 0.02; // never light from below the horizon
    this.sun.position.normalize();
    if (useMoon) { this.sun.color.copy(MOON); this.sun.intensity = moonLight; }
    else { this.sun.color.copy(env.sunColor); this.sun.intensity = env.sunIntensity; }

    // --- ambient: IBL carries most of it, the hemisphere is a weak fill + lightning flash
    const flash = env.lightning;
    this.hemi.color.copy(env.skyColor).lerp(FLASH, Math.min(flash, 1));
    this.hemi.groundColor.copy(env.groundColor).lerp(FLASH, Math.min(flash, 1) * 0.5);
    this.hemi.intensity = env.ambientIntensity * 0.15 + flash * 6;
    renderUniforms.uIblDiffuse.value = 1.05 / Math.PI; // a touch of extra sky fill for the stylized look
    renderUniforms.uIblSpec.value = 1;
    renderUniforms.uSunColor.value.copy(env.sunColor).multiplyScalar(env.sunIntensity);
    renderUniforms.uRain.value = env.precipitation === 'rain' ? env.precipIntensity : 0;

    if (this.sky.update(this.time)) this.scene.environment = this.sky.texture;
    this.bounce?.update(dt, this.sun.position, this.sun.color, this.sun.intensity);

    // --- street lamps
    if (this.time >= this.lampUpdateAt) {
      this.updateLampLights();
      this.lampUpdateAt = this.time + 0.12;
    }

    this.updateShadows();

    // --- exposure, bloom and grade follow the mood
    this.renderer.toneMappingExposure = env.exposure * (1 + flash * 0.6);
    const bloom = this.bloom;
    if (bloom) {
      // the HDR sky is several units bright by day: only sun glints / the sun disc may bloom then;
      // at night the threshold drops so lamps and lit windows glow
      bloom.strength = 0.35 + 0.1 * env.night + 0.4 * flash;
      bloom.threshold = THREE.MathUtils.lerp(6, 0.9, Math.pow(env.night, 0.5));
    }
    const lean = this.chain.lean;
    if (lean) {
      const h = this.settings.aoHeight, p = this.camera.position, up = this.groundAt ? p.y - this.groundAt(p.x, p.z) : 0;
      lean.aoAmount = h && this.groundAt ? 1 - THREE.MathUtils.smoothstep(up, h[0], h[1]) : 1;
      // facades break up into dots seen from the air; at night a dot in the distance is a lamp or a window
      lean.speck.value = THREE.MathUtils.smoothstep(up, 10, 35) * (1 - Math.min(1, env.night * 2));
      lean.bloomIdle = !!this.settings.bloomNight && env.night < 0.01 && flash <= 0;
    }
    const g = (lean ?? classic(this.chain)!).grade.uniforms;
    const gloom = Math.max(env.cloudCover * 0.6, env.wetness * 0.5, env.precipIntensity * 0.7);
    g.uContrast.value = 0.14 - 0.05 * gloom;
    g.uSaturation.value = 1.07 - 0.17 * gloom - 0.2 * env.night;
    g.uShadowTint.value.set(-0.012, 0.0, 0.02 + 0.02 * env.night);
    g.uHighlightTint.value.set(0.024, 0.01, -0.018).multiplyScalar(1 - 0.6 * gloom);
    g.uVignette.value = 0.26 + 0.1 * env.night;
    g.uLift.value = 0.012 * env.night; // keep night shadows readable (moonlit blue-black, not void)
    g.uShadowTint.value.z += 0.01 * env.night;
    g.uTime.value = this.time;
  }

  resize(w: number, h: number) {
    this.width = w;
    this.height = h;
    const { pr, w: pw, h: ph } = this.pixelSize(this.settings);
    if (this.renderer.getPixelRatio() !== pr) this.renderer.setPixelRatio(pr);
    this.renderer.setSize(w, h);
    this.sizeChain(this.chain, pw, ph);
  }

  render() {
    if (!this.cinemaFx?.render()) this.renderOnce();
    this.over?.(this, this.renderer);
  }

  /** draws over the finished frame (the race car's mirror, src/vehicles/mirror.ts) */
  over: ((p: RenderPipeline, r: THREE.WebGLRenderer) => void) | null = null;

  /** the display grade's uniforms, for what draws over the frame */
  get grade(): Record<string, THREE.IUniform> { return (this.chain.lean ?? classic(this.chain)!).grade.uniforms; }

  /**
   * A small extra view of the scene into `to`, after the frame's own (render()): the frame's shadow maps, lights and
   * matrices as they are, linear colour, nothing smaller than `small` (radius over distance; > 0).
   */
  glance(cam: THREE.PerspectiveCamera, to: THREE.WebGLRenderTarget, small: number) {
    const r = this.renderer, sm = r.shadowMap, scene = this.scene, had = r.getRenderTarget(), pending = sm.needsUpdate, auto = scene.matrixWorldAutoUpdate;
    sm.needsUpdate = false;
    scene.matrixWorldAutoUpdate = false;
    cam.layers.mask = this.camera.layers.mask;
    const undo = rearView.hooks.map((f) => f());
    r.setRenderTarget(to);
    try { this.cull.glance(small, () => r.render(scene, cam)); } finally {
      for (const f of undo) f();
      scene.matrixWorldAutoUpdate = auto;
      sm.needsUpdate = pending;
      r.setRenderTarget(had);
    }
  }

  /** one pass of the scene and the post chain (render(); the cinema sub-frames call it once per sub-frame) */
  private renderOnce() {
    const r = this.renderer;
    const clear = this.clearAtlasPending;
    const shLayers = this.sun.shadow.camera.layers;
    const mask = shLayers.mask;
    if (clear) {
      // an atlas pass that sees no layer: allocates the map if needed, clears it, draws nothing
      shLayers.set(EMPTY_LAYER);
      r.shadowMap.needsUpdate = true;
    }
    try {
      if (!this.postEnabled) {
        r.render(this.scene, this.camera);
      } else if (this.chain.lean) {
        this.chain.lean.render(r, this.scene, this.camera);
      } else {
        const c = this.chain as ClassicChain;
        const comp = c.composer;
        comp.readBuffer = c.sceneRT;
        comp.writeBuffer = c.sceneRT === c.rt1 ? c.rt2 : c.rt1;
        comp.render();
      }
    } finally {
      this.cull.end();
      if (clear) {
        shLayers.mask = mask;
        this.clearAtlasPending = false;
        this.atlasCleared = true;
        this.atlasClears++;
      }
    }
  }

  // ---------------------------------------------------------------- shader warm-up

  /**
   * Start compiling what `roots` draw in the scene pass, without waiting: the loader calls it as soon as an object is
   * in the scene, so the driver works while the rest is built. (Lights, fog and environment are fixed by then.)
   */
  precompile(...roots: THREE.Object3D[]) {
    const list: THREE.Object3D[] = [];
    for (const root of roots) root.traverse((o) => { if (this.wants(o)) list.push(o); });
    this.issue(list);
  }

  /** What programs depend on besides the scene's objects: the late chunks. Before the first precompile(). */
  async prepare(): Promise<void> {
    await Promise.all([extrasReady, cascadesReady]);
    if (this.cinema) await this.loadCinema();
    this.setupCascades();
    if (chainKey(this.settings) !== this.chain.key) this.applyQuality(); // built with the stand-ins
  }

  /** Draw `mesh`'s material as `quick` (a cheap version of it, tier 0) until its own program is ready, then fade over. */
  standIn(mesh: THREE.Mesh, quick: THREE.Material) {
    finalizedMaterials.delete(quick); // it keeps its own shading tier
    quick.defines = { ...quick.defines, CM_DETAIL: 0 };
    this.gate.standIn(mesh.material as THREE.Material, quick);
    const as = new THREE.Mesh(mesh.geometry, quick);
    as.receiveShadow = mesh.receiveShadow;
    this.issue([as]);
  }

  /** Is this a drawable whose material and geometry layout haven't been started yet? (marks it) */
  private wants(o: THREE.Object3D, mark = true): boolean {
    const m = o as THREE.Mesh, key = this.layoutKey(o);
    if (key === null) return false;
    let fresh = false;
    for (const mat of [m.material].flat()) {
      const k = `${mat.id}|${mat.version}|${key}`;
      if (this.compiled.has(k)) continue;
      fresh = true;
      if (mark) this.compiled.add(k);
    }
    return fresh;
  }

  /** What a drawable's geometry adds to its material's program (null: nothing the camera ever draws). */
  private layoutKey(o: THREE.Object3D): string | null {
    const m = o as THREE.InstancedMesh & THREE.SkinnedMesh;
    if (!(m.isMesh || (o as THREE.Line).isLine || (o as THREE.Points).isPoints || (o as THREE.Sprite).isSprite) || !m.material) return null;
    if (m.isMesh) this.adoptStray(m);
    if (!(o.layers.mask & this.camera.layers.mask)) return null; // never drawn (collision only)
    // (a geometry without normals is shaded flat: another program)
    const g = m.geometry;
    return `${m.isInstancedMesh ? (m.instanceColor ? 'ic' : 'i') : ''}${m.isSkinnedMesh ? 's' : ''}${(o as THREE.BatchedMesh).isBatchedMesh ? 'b' : ''}` +
      `${g?.attributes.color?.itemSize === 4 ? 'a' : ''}${g?.attributes.tangent ? 't' : ''}${g?.attributes.normal ? 'n' : ''}${Object.keys(g?.morphAttributes ?? {}).join('')}`;
  }

  /** compile into the target the scene pass draws to (HDR: no tone mapping, linear output) */
  private issue(list: Iterable<THREE.Object3D>, again = false) {
    const r = this.renderer, prev = r.getRenderTarget();
    r.setRenderTarget(this.postEnabled ? this.chain.sceneRT : null);
    try { this.gate.issue(list, again); } finally { r.setRenderTarget(prev); }
  }

  /** What the camera's position shows in every direction (by material), without drawing it. */
  private viewNeeds(): Map<THREE.Material, THREE.Object3D[]> {
    const r = this.renderer, sm = r.shadowMap, prev = r.getRenderTarget(), pending = sm.needsUpdate;
    const cam = this.camera.clone();
    cam.fov = 100;
    cam.aspect = 1;
    cam.updateProjectionMatrix();
    this.camera.getWorldPosition(cam.position);
    sm.needsUpdate = false;
    r.setRenderTarget(this.chain.sceneRT);
    this.cull.dry = true;
    try {
      return this.gate.record(() => {
        for (let k = 0; k < 4; k++) {
          cam.rotation.set(0, this.camera.rotation.y + k * Math.PI / 2, 0, 'YXZ');
          cam.updateMatrixWorld(true);
          r.render(this.scene, cam);
        }
      }).view;
    } finally {
      this.cull.dry = false;
      r.setRenderTarget(prev);
      sm.needsUpdate = pending;
    }
  }

  /** Start the post passes' programs: the full-screen draws of one dry frame (each pass has set its defines by then). */
  private issuePost(): THREE.Material[] {
    const r = this.renderer, prev = r.getRenderTarget(), sm = r.shadowMap, pending = sm.needsUpdate;
    sm.needsUpdate = false;
    this.cull.dry = true;
    const { passes } = this.gate.record(() => this.render());
    this.cull.dry = false;
    sm.needsUpdate = pending;
    r.setRenderTarget(prev);
    this.compilePasses(passes);
    this.gate.track();
    return passes.map((p) => p.material);
  }

  /** Start the programs of recorded full-screen draws, without drawing. */
  private compilePasses(passes: Recorded['passes']) {
    const r = this.renderer, prev = r.getRenderTarget();
    for (const p of passes) {
      r.setRenderTarget(p.target);
      r.compile(new THREE.Mesh((p.object as THREE.Mesh).geometry, p.material), p.camera); // (a pass swaps its quad's material)
    }
    r.setRenderTarget(prev);
  }

  /**
   * Ready the first frame: compile what the start position can show in every direction, the shadow-depth variant of
   * every kind of caster and the post passes, and render one frame. Everything else the scene can draw (scene materials
   * exactly as the scene pass draws them) starts right behind it and gets TAIL_MS; what is late then draws as a plain
   * stand-in until it is ready (settled()). Only the ground is expected to take longer: it has its lean version.
   * With `presets`, everything is compiled here and now, those presets included (silently: no 'cmusim:quality'); the active one is restored.
   * Window 'cmusim:warmup' {phase: 'begin' | 'end'} brackets the look at the whole scene: systems that hide objects at
   * load (crowd cells, LODs) show everything they can draw on 'begin' and restore on 'end'.
   */
  async warmup(presets: Quality[] = []): Promise<void> {
    const t0 = performance.now();
    await this.prepare();
    this.policy.check();
    this.scanLamps(); // adopts stray materials before anything compiles
    if (presets.length || this.cinema) {
      await this.warmEverything(presets);
      performance.measure('cm:warmup', { start: t0 });
      return;
    }
    if (this.settings.shading >= 2) void prepareGroundNoise(); // while the driver compiles
    const needs = this.viewNeeds(), ground = [...needs.keys()].filter((m) => this.gate.standInOf(m));
    const first: THREE.Object3D[] = [], rest: THREE.Object3D[] = [];
    for (const list of needs.values()) for (const o of list) if (this.wants(o)) first.push(o);
    this.issue(first);
    const wait = new Set<THREE.Material>(this.issuePost());
    for (const m of needs.keys()) wait.add(this.gate.standInOf(m) ?? m);
    performance.measure('cm:warm-needs', { start: t0 });
    // the rest of the scene, all of it: the driver takes them in this order, nearest (for its size) first
    dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'begin' } }));
    try {
      const all: [number, THREE.Object3D][] = [], eye = this.camera.getWorldPosition(new THREE.Vector3()), at = new THREE.Vector3();
      this.scene.traverse((o) => {
        if (!(o as THREE.Mesh).material) return;
        const s = (o as THREE.Mesh).geometry?.boundingSphere;
        if (s) at.copy(s.center).applyMatrix4(o.matrixWorld); else at.setFromMatrixPosition(o.matrixWorld);
        all.push([at.distanceTo(eye) / Math.max(s?.radius ?? 1, 0.1), o]);
      });
      for (const [, o] of all.sort((a, b) => a[0] - b[0])) if (this.wants(o)) rest.push(o);
      const t1 = performance.now();
      this.warmShadowDepth(); // (these are waited for one by one: before the bulk of the queue)
      this.depthWarmVersion = this.policy.version;
      performance.measure('cm:warm-depth', { start: t1 });
      this.issue(rest, true);
    } finally {
      dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'end' } }));
    }
    const t2 = performance.now();
    await this.gate.ready(wait);
    performance.measure('cm:warm-wait', { start: t2 });
    const t3 = performance.now();
    await this.standInForLate([...first, ...rest], ground); // (a start-view object can share its material with a late layout)
    performance.measure('cm:warm-tail', { start: t3 });
    const t4 = performance.now();
    this.forceShadow = true;
    this.updateShadows();
    this.render();
    performance.measure('cm:warm-frame', { start: t4 });
    performance.measure('cm:warmup', { start: t0 });
  }

  /** Give the programs of `objects` TAIL_MS more, then a plain stand-in to what is still compiling: nothing is left out of a frame. */
  private async standInForLate(objects: THREE.Object3D[], own: THREE.Material[]) {
    const mats = new Set(objects.flatMap((o) => [(o as THREE.Mesh).material].flat()));
    for (const m of own) mats.delete(m);
    await this.gate.ready(mats, TAIL_MS);
    const by = new Map<THREE.Material, THREE.Material | null>(), stand: THREE.Object3D[] = [], wait = new Set<THREE.Material>();
    for (const m of mats) if (!this.gate.isReady(m)) { const p = this.gate.plain(m); by.set(m, p); wait.add(p ?? m); }
    for (const o of objects) {
      const m = o as THREE.Mesh, list = [m.material].flat();
      if (!list.some((x) => by.get(x))) continue;
      const as = Object.create(m, { material: { value: list.map((x) => by.get(x) ?? x) } }) as THREE.Object3D;
      stand.push(as);
    }
    this.issue(stand, true);
    await this.gate.ready(wait);
    this.gate.settle();
  }

  /** Per frame while programs of the warm-up are still compiling: take in the finished ones. */
  private pumpCompiles(dt: number) {
    if (this.gate.active) this.gate.poll(2, dt);
    if (this.compiling) return;
    for (const f of this.settleWaiters.splice(0)) f();
  }

  /**
   * Time one frame of the running scene, turned `turn` radians from the camera's heading: CPU ms to submit it, and ms
   * until the GPU finished it. Blocks for that long; call it before the frame's own render, which then replaces it.
   */
  probeFrame(turn: number): { cpuMs: number; totalMs: number } {
    const gl = this.renderer.getContext(), cam = this.camera, px = new Uint8Array(4), q = cam.quaternion.clone(), over = this.over;
    this.over = null; // (the mirror takes a picture only now and then: it would blur what a preset costs)
    const finish = () => { this.renderer.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
    finish(); // whatever was queued before
    cam.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), turn));
    cam.updateMatrixWorld();
    const t0 = performance.now();
    this.render();
    const t1 = performance.now();
    finish();
    const t2 = performance.now();
    this.over = over;
    cam.quaternion.copy(q);
    cam.updateMatrixWorld();
    return { cpuMs: t1 - t0, totalMs: t2 - t0 };
  }

  /** warmup's background tail is still running */
  get compiling() { return this.gate.active; }

  /** Resolves when every program the scene needs is ready (frames must keep rendering). */
  settled(): Promise<void> {
    return this.compiling ? new Promise((res) => this.settleWaiters.push(res)) : Promise.resolve();
  }

  private async warmEverything(presets: Quality[]) {
    dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'begin' } }));
    try {
      await this.warmCurrent();
      const home = this.quality;
      const others = [...new Set(presets)].filter((q) => isQuality(q) && q !== home);
      for (const q of others) {
        this.quality = q;
        this.settings = { ...this.preset(q, false), ...this.overrides };
        this.applyQuality();
        await this.warmCurrent();
      }
      if (others.length) {
        this.quality = home;
        this.settings = { ...this.preset(), ...this.overrides };
        this.applyQuality();
        await this.warmCurrent();
      }
    } finally {
      dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'end' } }));
      this.cull.freeMembers();
    }
  }

  private async warmCurrent() {
    const r = this.renderer;
    const before = new Set(r.info.programs ?? []);
    const prev = r.getRenderTarget();
    r.setRenderTarget(this.chain.sceneRT);
    const ready = r.compileAsync(this.scene, this.camera);
    r.setRenderTarget(prev);
    await ready;
    if (this.depthWarmVersion !== this.policy.version) {
      this.warmShadowDepth();
      this.depthWarmVersion = this.policy.version;
    }
    // one full frame with every pass on: shadow atlas + scene + post
    this.forceShadow = true;
    this.updateShadows();
    const sw = this.switches;
    const saved = { ...sw };
    sw.post = sw.gtao = sw.bloom = sw.output = sw.grade = sw.aa = true;
    this.applySwitches();
    try {
      this.render();
    } finally {
      Object.assign(sw, saved);
      this.applySwitches();
    }
    await this.waitPrograms(before);
  }

  /**
   * Compile a late add (a streamed-in hero level) as the scene pass will draw it: with the HDR scene target bound
   * when post is on (no tone mapping, linear output), not the canvas, whose variants the scene never uses.
   */
  compileLate(object: THREE.Object3D): Promise<unknown> {
    const r = this.renderer, prev = r.getRenderTarget();
    r.setRenderTarget(this.postEnabled ? this.chain.sceneRT : null);
    const depth: THREE.Object3D[] = [];
    object.traverse((o) => {
      this.wants(o);
      const twin = this.depthTwin(o as THREE.Mesh);
      if (twin) depth.push(twin);
    });
    try {
      // compile() walks the target scene for its lights only, and none of them is in a static root
      const only = { traverseVisible: { value: (f: (o: THREE.Object3D) => void) => this.cull.traverseMoving(f) } };
      const scene = r.compileAsync(object, this.camera, Object.create(this.scene, only) as THREE.Scene);
      if (!depth.length) return scene;
      // (the shadow pass draws without a scene: no fog, no environment)
      const list = { traverse: (f: (o: THREE.Object3D) => void) => depth.forEach(f), traverseVisible: () => { /* no lights in it */ } } as unknown as THREE.Object3D;
      return Promise.all([scene, r.compileAsync(list, this.camera, Object.create(new THREE.Scene(), only) as THREE.Scene)]);
    } finally {
      this.gate.ignoreNew(); // the caller waits before it shows the object
      r.setRenderTarget(prev);
    }
  }

  /** `m` with its own depth material, set up as WebGLShadowMap does it: without a compile ahead its first shadow waits. */
  private depthTwin(m: THREE.Mesh): THREE.Mesh | null {
    const d = m.customDepthMaterial as THREE.MeshDepthMaterial | undefined, mat = m.material as THREE.MeshStandardMaterial;
    if (!m.isMesh || !m.castShadow || !d || Array.isArray(mat)) return null;
    d.side = mat.shadowSide ?? (mat.side === THREE.FrontSide ? THREE.BackSide : mat.side === THREE.BackSide ? THREE.FrontSide : THREE.DoubleSide);
    d.alphaMap = mat.alphaMap;
    d.alphaTest = mat.alphaToCoverage ? 0.5 : mat.alphaTest;
    d.map = mat.map;
    return Object.create(m, { material: { value: d } }) as THREE.Mesh;
  }

  /**
   * Render the atlas once with every caster visible and unculled while the main pass sees nothing,
   * so the depth-material variant of each caster exists before it first enters a cascade.
   *
   * WebGLShadowMap shares one depth material per side among casters, and three only re-keys its program on some
   * changes (skinning, instancing, morphs...), not on whether the geometry has normals. So the variant a caster
   * gets depends on which caster drew before it: the hero shadow proxies (positions only) got theirs the first
   * time one drew right after the skinned avatar, mid-session (a late program near the Fence). During this pass
   * every caster marks the depth material it is handed as changed, so each one's own variant compiles here.
   */
  private warmShadowDepth() {
    const r = this.renderer, cam = this.camera, sun = this.sun;
    const hidden: THREE.Object3D[] = [], culled: THREE.Object3D[] = [];
    const hooked: [THREE.Object3D, THREE.Object3D['onBeforeShadow'] | null][] = [];
    const seen = new Set<string>(), skipped: THREE.Object3D[] = [];
    this.scene.traverse((o) => {
      if (!o.visible) { hidden.push(o); o.visible = true; }
      const drawable = (o as THREE.Mesh).isMesh || (o as THREE.Line).isLine || (o as THREE.Points).isPoints;
      if (o.castShadow && drawable) {
        // one caster of each kind: what decides a depth program, and nothing of what it draws
        const key = depthKind(o as THREE.Mesh);
        if (seen.has(key) || this.cull.mergedOnly(o)) { // (the hidden meshes of the draw batches stand for their kind)
          o.castShadow = false;
          skipped.push(o);
          return;
        }
        seen.add(key);
        const own = o.onBeforeShadow;
        hooked.push([o, Object.prototype.hasOwnProperty.call(o, 'onBeforeShadow') ? own : null]);
        o.onBeforeShadow = function (...a: Parameters<THREE.Object3D['onBeforeShadow']>) {
          (a[5] as THREE.Material).needsUpdate = true; // the depth material: re-key its program for this caster
          (a[5] as THREE.Material).colorWrite = false; // only depth is read
          own.apply(this, a);
        };
      }
      if (o.castShadow && o.frustumCulled && drawable) {
        culled.push(o);
        o.frustumCulled = false;
      }
    });
    const camMask = cam.layers.mask, sunMask = sun.layers.mask;
    cam.layers.set(WARM_LAYER);
    sun.layers.enable(WARM_LAYER);
    const prev = r.getRenderTarget();
    this.cull.bypass = true; // every caster itself, with its hook
    r.setRenderTarget(this.chain.sceneRT);
    r.shadowMap.needsUpdate = true;
    if (this.cascades) this.cascades.native = true;
    const copies = this.cascades?.warmMeshes() ?? [];
    this.scene.add(...copies);
    try {
      r.render(this.scene, cam);
    } finally {
      this.scene.remove(...copies);
      this.cull.bypass = false;
      if (this.cascades) this.cascades.native = false;
      r.setRenderTarget(prev);
      cam.layers.mask = camMask;
      sun.layers.mask = sunMask;
      for (const o of skipped) o.castShadow = true;
      for (const o of hidden) o.visible = false;
      for (const o of culled) o.frustumCulled = true;
      for (const [o, own] of hooked) {
        if (own) o.onBeforeShadow = own;
        else delete (o as Partial<THREE.Object3D>).onBeforeShadow; // back to the prototype's
      }
      this.forceShadow = true;
    }
  }

  /**
   * Compile what preset `next` needs while the current one keeps drawing, without a long frame: the post passes first,
   * then the scene's materials a few per frame, then the wait for the driver. Nothing of the next preset may be drawn before
   * its program is ready: that first draw would wait for everything queued before it (10 s for the first switch to ultra).
   */
  private async precompilePreset(next: QualitySettings, stale: () => boolean = () => false) {
    await extrasReady;
    const r = this.renderer;
    const before = new Set(r.info.programs ?? []);
    const { w, h } = this.pixelSize(next);
    const key = chainKey(next);
    let chain = this.chains.get(key);
    if (!chain) {
      chain = this.buildChain(next, w, h);
      this.chains.set(key, chain);
    } else if (chain !== this.chain && (chain.w !== w || chain.h !== h)) {
      this.sizeChain(chain, w, h);
    }
    const post = chain !== this.chain && this.switches.post;
    if (post) this.compilePasses(this.gate.record(() => this.warmChain(chain)).passes);
    this.gate.ignoreNew(); // this function waits for them; the current preset keeps drawing

    // the scene as the next preset lights it: its sky and lamp count, through a stand-in for the scene
    const lights: THREE.Object3D[] = [], lamps = this.switches.lamps ? next.lampLights : 0, own = new Set<THREE.Object3D>(this.lampLights);
    this.scene.traverseVisible((o) => { if ((o as THREE.Light).isLight && !own.has(o)) lights.push(o); });
    for (let i = 0; i < lamps; i++) lights.push(new THREE.PointLight(0xffffff, 0, 30, 2));
    const traverseVisible = { value: (f: (o: THREE.Object3D) => void) => lights.forEach(f) };
    const as = Object.create(this.scene, { environment: { value: this.sky.prepare(next.envSize) }, traverseVisible }) as THREE.Scene;
    const shadow = Object.create(new THREE.Scene(), { traverseVisible }) as THREE.Scene; // (the shadow pass draws without fog or sky)
    const done = new Set<string>();
    // (again after the wait: what streamed in meanwhile)
    for (let pass = 0; pass < 2; pass++) {
      const list: { o: THREE.Object3D; mat: THREE.Material; scene: THREE.Scene }[] = [];
      const add = (o: THREE.Object3D, mat: THREE.Material, layout: string, scene: THREE.Scene) => {
        const k = `${mat.uuid}|${layout}`;
        if (done.has(k)) return;
        done.add(k);
        list.push({ o: Object.create(o, { material: { value: mat } }) as THREE.Object3D, mat, scene });
      };
      this.scene.traverse((o) => {
        const layout = this.layoutKey(o);
        if (layout === null) return;
        const mesh = o as THREE.Mesh;
        for (const mat of [mesh.material].flat()) add(o, mat, layout, as);
        const depth = this.depthTwin(mesh);
        if (depth) add(mesh, depth.material as THREE.Material, layout, shadow);
      });
      for (let i = 0; i < list.length;) {
        const until = performance.now() + PRESET_SLICE_MS, prev = r.getRenderTarget();
        r.setRenderTarget(chain.sceneRT);
        try {
          do this.compileAs(list[i].o, list[i].mat, next.shading, list[i].scene); while (++i < list.length && performance.now() < until);
        } finally {
          r.setRenderTarget(prev);
          this.gate.ignoreNew();
        }
        await tick();
        if (stale()) return;
      }
      await this.waitPrograms(before, stale);
      if (stale()) return;
    }
    // every program is ready: run the passes once off screen (their targets and uniforms)
    if (post) this.warmChain(chain);
  }

  /** Start `mat`'s program for shading tier `tier` and the lights of `as`; the next frame finds its present one again. */
  private compileAs(o: THREE.Object3D, mat: THREE.Material, tier: number, as: THREE.Scene) {
    const was = followsDetail(mat) ? mat.defines!.CM_DETAIL as number : undefined;
    if (was !== undefined) mat.defines!.CM_DETAIL = tier;
    mat.needsUpdate = true;
    const one = { traverse: (f: (o: THREE.Object3D) => void) => f(o), traverseVisible: () => { /* no lights in it */ } } as unknown as THREE.Object3D;
    try { this.renderer.compile(one, this.camera, as); } finally {
      if (was !== undefined) mat.defines!.CM_DETAIL = was;
      mat.needsUpdate = true; // else a material that reads no lights keeps the new program, and the next frame waits for it
    }
  }

  /** Run the passes of an idle chain once off screen, without its scene pass. */
  private warmChain(chain: PostChain) {
    const r = this.renderer, off = classic(chain);
    if (!off) { chain.lean!.warm(r, this.camera); return; }
    const comp = off.composer, prev = r.getRenderTarget();
    off.scenePass.enabled = false;
    comp.renderToScreen = false;
    comp.readBuffer = chain.sceneRT;
    comp.writeBuffer = off.sceneRT === off.rt1 ? off.rt2 : off.rt1;
    try {
      comp.render();
    } finally {
      off.scenePass.enabled = true;
      comp.renderToScreen = true;
      r.setRenderTarget(prev);
    }
  }

  /** Resolve once every program created since `before` can draw: compiled (in parallel), and its uniforms read, a few a frame. */
  private async waitPrograms(before: Set<unknown>, stale: () => boolean = () => false) {
    const fresh = new Set((this.renderer.info.programs ?? []).filter((p) => !before.has(p)) as unknown as { isReady(): boolean; getUniforms(): unknown; program?: WebGLProgram }[]);
    for (const end = performance.now() + 60e3; fresh.size && performance.now() < end && !stale();) {
      let reads = 3;
      for (const p of fresh) {
        if (p.program && !p.isReady()) continue;
        if (p.program) { p.getUniforms(); reads--; }
        fresh.delete(p);
        if (!reads) break;
      }
      if (fresh.size) await tick();
    }
  }
}
