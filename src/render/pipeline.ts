import * as THREE from 'three';
import { SunLight } from 'three/examples/jsm/lights/SunLight.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { FXAAPass } from 'three/examples/jsm/postprocessing/FXAAPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import type { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { SMAAPass } from 'three/examples/jsm/postprocessing/SMAAPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { env } from '../env';
import { SkyEnvironment } from './environment';
import { createGradePass } from './grade';
import { finalizedMaterials, finalizeMaterial, renderUniforms } from './materials';
import { defaultQuality, QUALITY, type Quality, type QualitySettings } from './quality';

/**
 * Render pipeline: lights, shadows, image-based lighting, post-processing, final render.
 * Reads `env` (written by src/atmosphere) every frame; never writes it.
 *
 *   scene → HDR target (HalfFloat, optional MSAA, depth texture)
 *         → GTAO (reuses the scene depth; normals reconstructed) → bloom
 *         → OutputPass (ACES tone mapping, sRGB) → colour grade → SMAA/FXAA
 *
 * Shadows: one SunLight (three r187 cascaded shadow light, 2 cascades in an atlas) that follows
 * the sun by day and the moon by night. Ambient: sky-matched PMREM environment (IBL) plus a
 * weak hemisphere fill. Night: pooled point lights at the nearest street lamps.
 */
export interface PipelineOptions {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  quality?: Quality;
}

/** lamp furniture types (InstancedMesh named `objects:<type>` by landscape.ts) and head offsets */
const LAMP_TYPES: Record<string, THREE.Vector3> = {
  lamp: new THREE.Vector3(0, 4.13, 0),
  light_post_tall: new THREE.Vector3(0, 9.71, -2.55),
};

const FLASH = new THREE.Color(0.75, 0.82, 1.0);
const MOON = new THREE.Color(0.55, 0.66, 1.0);
const LAMP_COLOUR = new THREE.Color(1.0, 0.74, 0.46);

/**
 * Attribution switches (window.cmusim.pipeline.toggle(name, on?)). They survive quality changes.
 *   post         whole post chain (off = plain renderer.render, no tone-mapping pass)
 *   gtao, bloom, output, grade, aa   individual composer passes (skipped when off)
 *   shadows      sun/moon shadow casting (toggling recompiles shaders once)
 *   shadowUpdate re-render the shadow atlas every frame (off = frozen map, isolates shadow-pass cost)
 *   lamps        pooled street-lamp point lights + the periodic lamp scan (off removes the lights)
 */
export const PIPELINE_SWITCHES = ['post', 'gtao', 'bloom', 'output', 'grade', 'aa', 'shadows', 'shadowUpdate', 'lamps'] as const;
export type PipelineSwitch = (typeof PIPELINE_SWITCHES)[number];

export class RenderPipeline {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;
  private readonly sun: SunLight;
  private readonly hemi: THREE.HemisphereLight;
  private readonly sky: SkyEnvironment;
  private composer!: EffectComposer;
  private gtao: GTAOPass | null = null;
  private bloom: UnrealBloomPass | null = null;
  private grade!: ShaderPass;
  private output!: OutputPass;
  private aa: SMAAPass | FXAAPass | null = null;
  /** per-setting overrides on top of the preset (see override()) */
  private overrides: Partial<QualitySettings> = {};
  readonly switches: Record<PipelineSwitch, boolean> = {
    post: true, gtao: true, bloom: true, output: true, grade: true, aa: true, shadows: true, shadowUpdate: true, lamps: true,
  };
  private lampLights: THREE.PointLight[] = [];
  private lampPositions: THREE.Vector3[] = [];
  private lampScanAt = 0;
  private lampUpdateAt = 0;
  private frame = 0;
  private time = 0;
  private width = innerWidth;
  private height = innerHeight;
  quality: Quality;
  settings: QualitySettings;
  /** turn post-processing off entirely (debug / comparison); same as toggle('post') */
  get postEnabled() { return this.switches.post; }
  set postEnabled(on: boolean) { this.switches.post = on; }

  constructor(opts: PipelineOptions) {
    ({ renderer: this.renderer, scene: this.scene, camera: this.camera } = opts);
    const r = this.renderer;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFShadowMap;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = env.exposure;

    this.hemi = new THREE.HemisphereLight(env.skyColor, env.groundColor, env.ambientIntensity * 0.15);
    this.sun = new SunLight(env.sunColor, env.sunIntensity);
    this.sun.castShadow = true;
    this.sun.shadow.camera.near = 0.5;
    this.sun.shadow.bias = -0.0002;
    this.sun.shadow.normalBias = 0.06;
    this.scene.add(this.hemi, this.sun);

    this.quality = opts.quality ?? defaultQuality(new URLSearchParams(location.search));
    this.settings = QUALITY[this.quality];
    this.sky = new SkyEnvironment(r, this.settings.envSize);
    this.applyQuality();
  }

  /** Switch quality preset at runtime (also exposed as window.cmusim.pipeline.setQuality). */
  setQuality(q: Quality) {
    if (!QUALITY[q]) throw new Error(`unknown quality ${q} (low | medium | high)`);
    this.quality = q;
    this.settings = { ...QUALITY[q], ...this.overrides };
    this.applyQuality();
  }

  /**
   * Override individual preset settings (kept across setQuality), e.g. override({ ao: 'off' }),
   * override({ shadowMap: 1024, pixelRatio: 1 }), override({ msaa: 0 }). override(null) clears all.
   */
  override(o: Partial<QualitySettings> | null) {
    this.overrides = o ? { ...this.overrides, ...o } : {};
    this.settings = { ...QUALITY[this.quality], ...this.overrides };
    this.applyQuality();
    return { quality: this.quality, overrides: { ...this.overrides } };
  }

  /** Flip one attribution switch (see PIPELINE_SWITCHES); returns the full switch state. */
  toggle(name: PipelineSwitch, on = !this.switches[name]) {
    if (!(name in this.switches)) throw new Error(`unknown switch ${name} (${PIPELINE_SWITCHES.join(' | ')})`);
    this.switches[name] = on;
    if (name === 'lamps') this.setLampLightCount(on ? this.settings.lampLights : 0);
    if (name === 'lamps' && on) this.lampScanAt = 0;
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
    if (this.gtao) this.gtao.enabled = sw.gtao;
    if (this.bloom) this.bloom.enabled = sw.bloom;
    if (this.aa) this.aa.enabled = sw.aa;
    if (this.output) this.output.enabled = sw.output;
    if (this.grade) this.grade.enabled = sw.grade;
    this.renderer.shadowMap.autoUpdate = sw.shadowUpdate;
    if (!sw.shadowUpdate) this.renderer.shadowMap.needsUpdate = false;
  }

  private applyQuality() {
    const s = this.settings;
    const r = this.renderer;
    r.setPixelRatio(Math.min(devicePixelRatio, s.pixelRatio));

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

    // IBL resolution
    this.sky.size = s.envSize;
    this.sky.update(this.time, true);
    this.scene.environment = this.sky.texture;

    renderUniforms.uDetail.value = s.detail;
    this.setLampLightCount(this.switches.lamps ? s.lampLights : 0);
    this.buildComposer();
    this.applySwitches();
  }

  private buildComposer() {
    const s = this.settings;
    this.composer?.dispose();
    this.gtao?.dispose();
    this.bloom?.dispose();
    this.gtao = this.bloom = this.aa = null;
    const pr = this.renderer.getPixelRatio();
    const w = Math.max(1, Math.floor(this.width * pr)), h = Math.max(1, Math.floor(this.height * pr));
    const target = new THREE.WebGLRenderTarget(w, h, {
      type: THREE.HalfFloatType,
      samples: s.msaa,
      depthTexture: s.ao !== 'off' ? new THREE.DepthTexture(w, h) : null,
    });
    const composer = new EffectComposer(this.renderer, target);
    composer.setPixelRatio(pr);
    composer.setSize(this.width, this.height);
    composer.addPass(new RenderPass(this.scene, this.camera));

    if (s.ao !== 'off') {
      const gtao = new GTAOPass(this.scene, this.camera, w, h, { depthTexture: target.depthTexture! });
      if (s.ao === 'half') {
        const base = GTAOPass.prototype.setSize;
        gtao.setSize = (sw: number, sh: number) => base.call(gtao, Math.ceil(sw / 2), Math.ceil(sh / 2));
      }
      gtao.updateGtaoMaterial({ radius: 5, distanceExponent: 1.2, thickness: 8, distanceFallOff: 1, scale: 1.3, samples: s.aoSamples, screenSpaceRadius: false });
      gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 });
      gtao.blendIntensity = 0.9;
      composer.addPass(gtao);
      this.gtao = gtao;
    }
    if (s.bloom) {
      this.bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.3, 0, 6);
      // tight falloff: most energy in the small mips (glints, lamps), little screen-wide haze
      this.bloom.compositeMaterial.uniforms.bloomFactors.value = [1.0, 0.7, 0.35, 0.12, 0.04];
      // soft-knee high pass (subtract the threshold) with a luminance cap; the HDR sky is damped
      // via the scene depth so a bright sky never washes over the city
      const hp = this.bloom.materialHighPassFilter;
      hp.uniforms.tDepth = { value: null };
      hp.defines = { ...(hp.defines ?? {}), CM_SKY_MASK: s.ao !== 'off' ? 1 : 0 };
      hp.fragmentShader = hp.fragmentShader
        .replace('uniform float smoothWidth;', 'uniform float smoothWidth;\nuniform sampler2D tDepth;')
        .replace('gl_FragColor = mix( outputColor, texel, alpha );', `
        float k = max( v - luminosityThreshold, 0.0 ) / max( v, 1e-4 );
        vec3 c = texel.rgb * k;
        c *= min( 1.0, 6.0 / max( v * k, 1e-4 ) );
        #if CM_SKY_MASK == 1
          if ( texture2D( tDepth, vUv ).x >= 0.99999 ) c *= 0.1;
        #endif
        gl_FragColor = vec4( c, 1.0 );`);
      hp.needsUpdate = true;
      composer.addPass(this.bloom);
    }
    this.output = new OutputPass();
    composer.addPass(this.output);
    this.grade = createGradePass();
    composer.addPass(this.grade);
    if (s.aa === 'smaa') this.aa = new SMAAPass();
    else if (s.aa === 'fxaa') this.aa = new FXAAPass();
    if (this.aa) composer.addPass(this.aa);
    this.composer = composer;
  }

  private setLampLightCount(n: number) {
    while (this.lampLights.length > n) {
      const l = this.lampLights.pop()!;
      this.scene.remove(l);
      l.dispose();
    }
    while (this.lampLights.length < n) {
      const l = new THREE.PointLight(LAMP_COLOUR, 0, 26, 2);
      l.visible = true;
      this.lampLights.push(l);
      this.scene.add(l);
    }
  }

  /** Find street lamps in the scene (instanced furniture from landscape.ts). */
  private scanLamps() {
    const out: THREE.Vector3[] = [];
    const m = new THREE.Matrix4();
    this.scene.traverse((o) => {
      // architectural fixtures of hero buildings (src/render/archLighting.ts): world-space points
      const pts = o.userData.lightPoints as THREE.Vector3[] | undefined;
      if (pts?.length) { for (const p of pts) out.push(p.clone()); return; }
      const im = o as THREE.InstancedMesh;
      if (!im.isInstancedMesh) return;
      // Light sources describe their own heads (object-space offsets) in userData.lampHeads
      // (src/landscape/objects.ts); LAMP_TYPES is only a fallback for older meshes.
      const type = im.name.startsWith('objects:') ? im.name.slice(8) : '';
      const heads: THREE.Vector3[] | undefined = im.userData.lampHeads ?? (LAMP_TYPES[type] ? [LAMP_TYPES[type]] : undefined);
      if (!heads?.length) return;
      im.updateWorldMatrix(true, false);
      for (let i = 0; i < im.count; i++) {
        im.getMatrixAt(i, m);
        for (const head of heads) out.push(head.clone().applyMatrix4(m).applyMatrix4(im.matrixWorld));
      }
    });
    this.lampPositions = out;
  }

  /** Any standard material that skipped the factory still gets the shared lighting treatment. */
  private adoptStrayMaterials() {
    this.scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      for (const mat of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
        if (!finalizedMaterials.has(mat) && (mat as THREE.MeshStandardMaterial).isMeshStandardMaterial) finalizeMaterial(mat, 'hard');
      }
    });
  }

  private updateLampLights(camPos: THREE.Vector3) {
    const lights = this.lampLights;
    if (!lights.length) return;
    const night = env.night;
    if (night <= 0.01 || !this.lampPositions.length) {
      for (const l of lights) l.intensity = 0;
      return;
    }
    // nearest N (+1 to fade the farthest smoothly instead of popping)
    const n = lights.length;
    const best: { d: number; p: THREE.Vector3 }[] = [];
    for (const p of this.lampPositions) {
      const d = p.distanceToSquared(camPos);
      if (best.length < n + 1 || d < best[best.length - 1].d) {
        best.push({ d, p });
        best.sort((a, b) => a.d - b.d);
        if (best.length > n + 1) best.pop();
      }
    }
    const cutoff = Math.sqrt(best[Math.min(n, best.length - 1)].d);
    for (let i = 0; i < n; i++) {
      const l = lights[i];
      const b = best[i];
      if (!b) { l.intensity = 0; continue; }
      const d = Math.sqrt(b.d);
      const fade = best.length > n ? THREE.MathUtils.smoothstep(cutoff, cutoff * 0.75, d) : 1;
      l.position.copy(b.p);
      l.intensity = 22 * night * fade;
    }
  }

  /** Called once per frame after Atmosphere.update(). */
  update(dt: number, focus: THREE.Vector3) {
    this.time += dt;
    this.frame++;
    const camPos = this.camera.position;

    // --- key light: sun by day, moon by night (one cascaded shadow light)
    const moonLight = env.moonIntensity * 0.9;
    const useMoon = env.sunIntensity < 0.05 && moonLight > env.sunIntensity;
    const dir = useMoon ? env.moonDir : env.sunDir;
    this.sun.position.copy(dir).normalize();
    if (this.sun.position.y < 0.02) this.sun.position.y = 0.02; // never light from below the horizon
    this.sun.position.normalize();
    if (useMoon) { this.sun.color.copy(MOON); this.sun.intensity = moonLight; }
    else { this.sun.color.copy(env.sunColor); this.sun.intensity = env.sunIntensity; }
    this.sun.castShadow = this.switches.shadows && this.sun.intensity > 0.01;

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

    // --- street lamps
    if (this.time >= this.lampScanAt) {
      if (this.switches.lamps) this.scanLamps();
      this.adoptStrayMaterials();
      this.lampScanAt = this.time + (this.lampPositions.length ? 10 : 1);
    }
    if (this.time >= this.lampUpdateAt) {
      this.updateLampLights(camPos);
      this.lampUpdateAt = this.time + 0.12;
    }
    void focus;

    // --- exposure, bloom and grade follow the mood
    this.renderer.toneMappingExposure = env.exposure * (1 + flash * 0.6);
    if (this.bloom) {
      // the HDR sky is several units bright by day: only sun glints / the sun disc may bloom then;
      // at night the threshold drops so lamps and lit windows glow
      this.bloom.strength = 0.35 + 0.1 * env.night + 0.4 * flash;
      this.bloom.threshold = THREE.MathUtils.lerp(6, 0.9, Math.pow(env.night, 0.5));
    }
    const g = this.grade.uniforms;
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
    this.renderer.setSize(w, h);
    this.composer.setSize(w, h);
  }

  render() {
    if (!this.postEnabled) {
      this.renderer.render(this.scene, this.camera);
      return;
    }
    if (this.gtao) {
      // GTAO reuses the depth of the scene pass; RenderPass draws into the composer's read buffer
      const depth = this.composer.readBuffer.depthTexture;
      if (depth && this.gtao.depthTexture !== depth) {
        this.gtao.depthTexture = depth;
        this.gtao.gtaoMaterial.uniforms.tDepth.value = depth;
        this.gtao.pdMaterial.uniforms.tDepth.value = depth;
        this.gtao.depthRenderMaterial.uniforms.tDepth.value = depth;
      }
    }
    if (this.bloom) {
      const depth = this.composer.readBuffer.depthTexture;
      if (depth) this.bloom.materialHighPassFilter.uniforms.tDepth.value = depth;
    }
    this.composer.render();
  }
}
