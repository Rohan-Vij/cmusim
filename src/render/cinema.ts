import * as THREE from 'three';
import type { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import type { SunLight } from 'three/examples/jsm/lights/SunLight.js';
import { cinemaSkyUniforms, patchSky } from '../atmosphere/cinemaClouds';
import { setSkyCinema } from '../atmosphere/sky';
import { setCinemaSurface } from './materials';

/**
 * The cinema tier (src/render/quality.ts CINEMA): the look of the offline cinematic render, loaded as its own chunk
 * only when the pipeline is asked for 'cinema' (?quality=cinema, or the capture's quality). Nothing here runs at the
 * game's presets. installCinema() puts in:
 *
 * - the sky: volumetric clouds and soft cirrus (src/atmosphere/cinemaClouds.ts) through setSkyCinema;
 * - the surface terms (materials CM_DETAIL 3): broad weathering mottle, faint vertical rain streaks and roughness
 *   variation on facades and hard landscape, so sunlit masonry and concrete aren't flat plastic; metals by material
 *   name (aluminium, steel, zinc, mullions, bronze, metal roofs: uCineMetal) shade as metal, smoother, so they take
 *   the sun's highlight and reflect;
 * - reflections: a probe at the camera, rendered fresh every frame (a cube of the real scene: sky, clouds, sun disc,
 *   buildings, trees; prefiltered by PMREM at the environment's size), is the specular IBL of every smooth or metallic
 *   surface (glass, windows, metals, puddles, wet paving) instead of the sky-only gradient environment. Before it the
 *   shadow atlas is fitted to this frame's view by a pass that draws nothing else, so the probe's shadows are this
 *   frame's (no history);
 * - sub-frame accumulation: with `accumulate` on (the capture), each render() is `samples` full renders of the scene
 *   and post chain, each with the projection jittered by a sub-pixel Halton offset and the sun / moon moved to a
 *   point of its disc (0.53°, a Vogel spiral; the shadow atlas re-renders each time), averaged in a half-float target
 *   and copied to the canvas. That is antialiasing beyond the supersampling, true penumbrae (sharp at contact, wider
 *   with distance to the occluder, from the sun's real size) and the clouds' jitter averaged out. Each frame is still
 *   a pure function of its time: every sub-frame is recomputed from scratch inside the frame.
 */

export interface CinemaHost {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  /** the cinema tier is active */
  active(): boolean;
  /** the environment's PMREM cube size (the probe matches it: the materials' CUBEUV defines come from it) */
  envSize(): number;
  sun: SunLight;
  chain(): { composer: EffectComposer; w: number; h: number };
  /** one render of the scene and the post chain */
  once(): void;
  /** sub-frames for this render (1 = plain render) */
  samples(): number;
  /** the key light casts shadows this frame */
  lit(): boolean;
}

/** sun / moon angular radius (rad) */
const DISC_R = 0.00465;
/** a layer nothing is on (the shadow-only pass) */
const NO_LAYER = 30;

/** metal strength by material name (0 = leave alone): bright metals 1, dark / coated ones less, patina and rust none */
function metalOf(name: string): number {
  if (!name || /patina|corten|rust|membrane|glass|solar|pv/i.test(name)) return 0;
  if (/alumin|silver|stainless|chrome|zinc|steel|galv|flue/i.test(name)) return 1;
  if (/mullion|metal|bronze|brass|copper|louvre|frame|rail|fin/i.test(name)) return 0.7;
  return 0;
}

const PARS_GLSL = /* glsl */ `
#if CM_DETAIL >= 3
  uniform sampler2D uCineProbe;
  uniform float uCineProbeOn;
  uniform float uCineMetal;
#endif
`;

/**
 * Smooth or metallic surfaces take their specular IBL from the probe (after CM_IBL_SCALE, so none of the sky-only map's
 * occlusion guesses apply to it): weight 1 below roughness 0.3, fading out by 0.7, at least the metalness.
 */
const IBL_GLSL = /* glsl */ `
#if CM_DETAIL >= 3 && defined( USE_ENVMAP ) && defined( RE_IndirectSpecular ) && defined( ENVMAP_TYPE_CUBE_UV )
  if ( uCineProbeOn > 0.5 ) {
    float cpw = max( 1.0 - smoothstep( 0.3, 0.7, material.roughness ), metalnessFactor );
    vec3 crv = reflect( - geometryViewDir, geometryNormal );
    crv = inverseTransformDirection( normalize( mix( crv, geometryNormal, pow4( material.roughness ) ) ), viewMatrix );
    radiance = mix( radiance, textureCubeUV( uCineProbe, envMapRotation * crv, material.roughness ).rgb * envMapIntensity * uIblSpec, cpw );
  }
#endif
#if CM_DETAIL >= 3 && defined( RE_IndirectSpecular )
  {
    // sun glint: the sun seen in a smooth surface, spread by panel waviness (glass ~0.6 deg) or roughness, with its
    // energy kept (a Gaussian lobe of solid angle pi w^2 over the sun's irradiance). The direct GGX term draws a
    // pinpoint there; this is the glare off a curtain wall or a fin. Rough surfaces keep the GGX highlight alone.
    float smooth_ = 1.0 - smoothstep( 0.08, 0.2, material.roughness );
    vec3 gR = inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix );
    float ca = dot( gR, uSunDir );
    if ( smooth_ > 0.0 && ca > 0.99 && uSunDir.y > - 0.02 ) {
      float w = mix( 0.0105, 0.035, smoothstep( 0.02, 0.2, material.roughness ) );
      float g = exp( - 2.0 * ( 1.0 - ca ) / ( w * w ) ) / ( PI * w * w );
      float vis = 1.0;
      #if defined( USE_SHADOWMAP ) && NUM_SUN_LIGHT_SHADOWS > 0
        if ( receiveShadow ) vis = getSunShadow( sunShadowMap[ 0 ], sunLightShadows[ 0 ], 0 );
      #endif
      radiance += uSunColor * min( g, 600.0 ) * smooth_ * vis * smoothstep( - 0.02, 0.04, uSunDir.y );
    }
  }
#endif
`;

/** CM_DETAIL 3 surface terms (after the kind block, before weather): metals; facades (1) and hard landscape (2) */
const SURFACE_GLSL = /* glsl */ `
#if CM_DETAIL >= 3 && CM_KIND != 5
{
  // metal: by name (uCineMetal), or any part modelled with some metalness and not rough (hero classes merge their
  // materials and keep only per-vertex roughness / metalness; stone, brick, concrete and roofing are 0 there)
  float cmet = max( uCineMetal, smoothstep( 0.08, 0.25, metalnessFactor ) * ( 1.0 - smoothstep( 0.6, 0.8, roughnessFactor ) ) );
  if ( cmet > 0.0 ) {
    metalnessFactor = mix( metalnessFactor, 1.0, cmet );
    roughnessFactor = mix( roughnessFactor, clamp( roughnessFactor * 0.55 + 0.04, 0.12, 0.45 ), cmet );
  }
}
#endif
#if CM_DETAIL >= 3 && CM_KIND == 5
  cmF0 = max( cmF0, 0.22 ); // architectural (coated) glazing reflects far more than bare glass's 4 %
  diffuseColor.rgb *= 0.6;   // and lets less of the (dim) interior through: the reflection dominates by day
#endif
#if CM_DETAIL >= 3 && ( CM_KIND == 1 || CM_KIND == 2 )
{
  vec3 cw = vCmW;
  float wall = 1.0 - abs( cmN.y );
  float cmott = cmNoise( cw.xz * 0.23 + cw.y * 0.17 ) * 0.55 + cmNoise( vec2( cw.x + cw.z, cw.y ) * 0.83 ) * 0.3
    + cmNoise( cw.xz * 3.7 + cw.y * 2.9 ) * 0.15;
  float cstreak = smoothstep( 0.5, 0.85, cmNoise( vec2( ( cw.x - cw.z ) * 1.9, cw.y * 0.07 ) ) ) * wall;
  float cfar = 1.0 - 0.6 * smoothstep( 80.0, 400.0, cmDist );
  diffuseColor.rgb *= 1.0 + ( ( cmott - 0.5 ) * 0.16 - cstreak * 0.08 ) * cfar;
  roughnessFactor = clamp( roughnessFactor + ( cmott - 0.5 ) * 0.14 * cfar, 0.03, 1.0 );
}
#endif
`;

const halton = (i: number, b: number) => {
  let f = 1, r = 0;
  for (; i > 0; i = Math.floor(i / b)) { f /= b; r += f * (i % b); }
  return r;
};

class Accumulator {
  private target: THREE.WebGLRenderTarget | null = null;
  private readonly add = new FullScreenQuad(new THREE.ShaderMaterial({
    name: 'CinemaAccumulate',
    uniforms: { tSrc: { value: null }, uWeight: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
    fragmentShader: 'uniform sampler2D tSrc; uniform float uWeight; varying vec2 vUv; void main() { gl_FragColor = vec4( texture2D( tSrc, vUv ).rgb * uWeight, 1.0 ); }',
    depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    blendEquation: THREE.AddEquation,
  }));
  private readonly copy = new FullScreenQuad(new THREE.ShaderMaterial({
    name: 'CinemaResolve',
    uniforms: { tSrc: { value: null } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
    fragmentShader: 'uniform sampler2D tSrc; varying vec2 vUv; void main() { gl_FragColor = vec4( texture2D( tSrc, vUv ).rgb, 1.0 ); }',
    depthTest: false, depthWrite: false, blending: THREE.NoBlending,
  }));
  private cube: THREE.WebGLCubeRenderTarget | null = null;
  private cubeCam: THREE.CubeCamera | null = null;
  private readonly pmrem: THREE.PMREMGenerator;
  private probe: THREE.WebGLRenderTarget | null = null;
  private readonly sun0 = new THREE.Vector3();
  private readonly u = new THREE.Vector3();
  private readonly v = new THREE.Vector3();
  private readonly clear = new THREE.Color();

  constructor(private readonly host: CinemaHost, private readonly seed: THREE.IUniform<number>, private readonly probeU: {
    uCineProbe: THREE.IUniform<THREE.Texture | null>; uCineProbeOn: THREE.IUniform<number>;
  }) {
    this.pmrem = new THREE.PMREMGenerator(host.renderer);
  }

  /** the shadow atlas for this frame's view and the unjittered sun, drawing nothing else */
  private shadowPass() {
    const { renderer: r, scene, camera: cam } = this.host;
    const mask = cam.layers.mask;
    cam.layers.set(NO_LAYER);
    r.shadowMap.needsUpdate = true;
    try {
      r.setRenderTarget(this.target);
      r.render(scene, cam);
    } finally {
      cam.layers.mask = mask;
    }
  }

  /** the reflection probe: a cube of the scene at the camera, prefiltered (uses the current shadow atlas) */
  private updateProbe() {
    const { renderer: r, scene, camera: cam } = this.host;
    const size = this.host.envSize();
    if (!this.cube || this.cube.width !== size) {
      this.cube?.dispose();
      this.cube = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: false });
      this.cube.texture.name = 'cm.cinema.probe-cube';
      this.cubeCam = new THREE.CubeCamera(0.3, cam.far, this.cube);
    }
    const cc = this.cubeCam!;
    cc.position.copy(cam.position);
    cc.layers.mask = cam.layers.mask;
    cc.updateMatrixWorld(true);
    const needs = r.shadowMap.needsUpdate;
    r.shadowMap.needsUpdate = false;
    // the cube sees surfaces with the sky-only environment: no probe inside the probe, so no history either
    this.probeU.uCineProbeOn.value = 0;
    try {
      cc.update(r, scene);
    } finally {
      r.shadowMap.needsUpdate = needs;
    }
    // (three's typings say a cube target; it takes and returns the CubeUV 2D target it reuses)
    this.probe = this.pmrem.fromCubemap(this.cube.texture, this.probe as unknown as THREE.WebGLCubeRenderTarget) as THREE.WebGLRenderTarget;
    this.probeU.uCineProbe.value = this.probe.texture;
    this.probeU.uCineProbeOn.value = 1;
  }

  render(): boolean {
    const h = this.host;
    if (!h.active()) { this.probeU.uCineProbeOn.value = 0; return false; }
    const n = h.samples();
    const r = h.renderer, cam = h.camera, sun = h.sun;
    const chain = h.chain(), comp = chain.composer;
    const prevRT = r.getRenderTarget();
    if (!this.target || this.target.width !== chain.w || this.target.height !== chain.h) {
      this.target?.dispose();
      this.target = new THREE.WebGLRenderTarget(chain.w, chain.h, { type: THREE.HalfFloatType, depthBuffer: false });
      this.target.texture.name = 'cm.cinema.accumulate';
    }
    // reflections: this frame's atlas first when capturing (the live view reuses the last one), then the probe
    if (n > 1 && h.lit()) this.shadowPass();
    this.updateProbe();
    r.setRenderTarget(prevRT);
    if (n <= 1) { h.once(); return true; }
    const P = cam.projectionMatrix, e = P.elements, p8 = e[8], p9 = e[9];
    this.sun0.copy(sun.position);
    // a basis across the light direction for the disc samples
    this.u.set(0, 1, 0).cross(this.sun0);
    if (this.u.lengthSq() < 1e-8) this.u.set(1, 0, 0);
    this.u.normalize();
    this.v.copy(this.sun0).normalize().cross(this.u);
    const lit = h.lit();
    const addM = this.add.material as THREE.ShaderMaterial;
    const prevClear = r.getClearColor(this.clear), prevAlpha = r.getClearAlpha();
    comp.renderToScreen = false;
    try {
      for (let k = 0; k < n; k++) {
        e[8] = p8 + (2 * (halton(k + 1, 2) - 0.5)) / chain.w;
        e[9] = p9 + (2 * (halton(k + 1, 3) - 0.5)) / chain.h;
        cam.projectionMatrixInverse.copy(P).invert();
        const rad = DISC_R * Math.sqrt((k + 0.5) / n), a = k * 2.39996323;
        sun.position.copy(this.sun0).normalize()
          .addScaledVector(this.u, rad * Math.cos(a)).addScaledVector(this.v, rad * Math.sin(a)).normalize();
        if (lit) r.shadowMap.needsUpdate = true;
        this.seed.value = k;
        h.once();
        addM.uniforms.tSrc.value = comp.readBuffer.texture;
        addM.uniforms.uWeight.value = 1 / n;
        r.setRenderTarget(this.target);
        if (k === 0) { r.setClearColor(0x000000, 0); r.clear(true, false, false); }
        // renderer.render would clear the sum first
        const auto = r.autoClear;
        r.autoClear = false;
        try { this.add.render(r); } finally { r.autoClear = auto; }
      }
    } finally {
      e[8] = p8; e[9] = p9;
      cam.projectionMatrixInverse.copy(P).invert();
      sun.position.copy(this.sun0);
      this.seed.value = 0;
      comp.renderToScreen = true;
      r.setClearColor(prevClear, prevAlpha);
    }
    (this.copy.material as THREE.ShaderMaterial).uniforms.tSrc.value = this.target.texture;
    r.setRenderTarget(null);
    this.copy.render(r);
    return true;
  }
}

/** Install the cinema sky and surface terms; returns the sub-frame renderer the pipeline calls from render(). */
export function installCinema(host: CinemaHost): { render(): boolean } {
  const uniforms = cinemaSkyUniforms();
  setSkyCinema(patchSky, uniforms);
  const probe = { uCineProbe: { value: null as THREE.Texture | null }, uCineProbeOn: { value: 0 } };
  const off = { value: 0 }, metals = new Map<number, THREE.IUniform<number>>();
  setCinemaSurface({ pars: PARS_GLSL, surface: SURFACE_GLSL, ibl: IBL_GLSL }, (mat) => {
    const k = metalOf(mat.name);
    let u = off;
    if (k > 0) { u = metals.get(k) ?? { value: k }; metals.set(k, u); }
    return { ...probe, uCineMetal: u };
  });
  return new Accumulator(host, uniforms.uCineSeed, probe);
}
