import * as THREE from 'three';
import { env } from '../env';

/**
 * Image-based lighting that follows the current sky: a tiny gradient + sun-disc scene built
 * from the env colours, prefiltered with PMREM. Regenerated only when the sky changes
 * (time of day, weather), at most every `minInterval` seconds.
 *
 * The signature is built from view-independent inputs only (sun direction, sun colour × intensity,
 * sky / ground colour × ambient, cloud cover, night, moon) and quantised to 1/256, so turning the
 * camera never regenerates it (env.fogColor follows the view direction and is NOT used).
 *
 * One PMREMGenerator + target per cube size: switching quality presets back and forth never
 * disposes (and later recompiles) the blur programs, and prepare(size) can build the environment of
 * another preset ahead of a switch.
 *
 * Radiance scale: zenith ≈ skyColor × ambientIntensity, so reflections on glass/puddles are
 * about as bright as the sky looks; the pipeline scales its *diffuse* contribution separately
 * (renderUniforms.uIblDiffuse) so it matches the hemisphere-ambient level atmosphere intends.
 */
const SIG_LEN = 20;

interface SizedEnv {
  pmrem: THREE.PMREMGenerator;
  target: THREE.WebGLRenderTarget | null;
  /** quantised signature the target was built from */
  sig: Int32Array;
}

export class SkyEnvironment {
  private readonly scene = new THREE.Scene();
  private readonly mat: THREE.ShaderMaterial;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly sized = new Map<number, SizedEnv>();
  private readonly raw = new Float32Array(SIG_LEN);
  private readonly sig = new Int32Array(SIG_LEN);
  private readonly tmp = new THREE.Color();
  private lastTime = -1e9;
  /** PMREM regenerations so far (all sizes) */
  regens = 0;
  size: number;
  minInterval = 0.4;

  constructor(renderer: THREE.WebGLRenderer, size = 128) {
    this.renderer = renderer;
    this.size = size;
    this.mat = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uZenith: { value: new THREE.Color() },
        uHorizon: { value: new THREE.Color() },
        uGround: { value: new THREE.Color() },
        uSunDir: { value: new THREE.Vector3(0, 1, 0) },
        uSunCol: { value: new THREE.Color() },
        uMoonDir: { value: new THREE.Vector3(0, -1, 0) },
        uMoonCol: { value: new THREE.Color() },
        uCloud: { value: 0 },
      },
      vertexShader: /* glsl */ `
        varying vec3 vDir;
        void main() {
          vDir = position;
          gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
        }`,
      fragmentShader: /* glsl */ `
        uniform vec3 uZenith, uHorizon, uGround, uSunDir, uSunCol, uMoonDir, uMoonCol;
        uniform float uCloud;
        varying vec3 vDir;
        void main() {
          vec3 d = normalize( vDir );
          float h = d.y;
          vec3 sky = mix( uHorizon, uZenith, pow( clamp( h, 0.0, 1.0 ), 0.5 ) );
          // overcast skies are flatter and greyer
          sky = mix( sky, vec3( dot( sky, vec3( 0.3, 0.5, 0.2 ) ) ) * 1.05, uCloud * 0.6 );
          float s = max( dot( d, uSunDir ), 0.0 );
          float clear = 1.0 - 0.8 * uCloud;
          sky += uSunCol * ( pow( s, 5.0 ) * 0.06 + pow( s, 48.0 ) * 0.25 ) * clear;
          // a broad, moderate disc: a tiny very bright one makes PMREM's GGX sampling sparkle on glass
          sky += uSunCol * smoothstep( 0.996, 0.9985, s ) * 7.0 * ( 1.0 - 0.95 * uCloud );
          float m = max( dot( d, uMoonDir ), 0.0 );
          sky += uMoonCol * smoothstep( 0.997, 0.999, m ) * 6.0 * clear;
          vec3 gnd = mix( uHorizon * 0.7, uGround, smoothstep( 0.0, - 0.25, h ) );
          vec3 col = mix( sky, gnd, smoothstep( 0.015, - 0.03, h ) );
          gl_FragColor = vec4( col, 1.0 );
        }`,
    });
    const sphere = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), this.mat);
    this.scene.add(sphere);
  }

  private entry(size: number): SizedEnv {
    let e = this.sized.get(size);
    if (!e) {
      e = { pmrem: new THREE.PMREMGenerator(this.renderer), target: null, sig: new Int32Array(SIG_LEN) };
      this.sized.set(size, e);
    }
    return e;
  }

  /** Environment texture at the current size. */
  get texture(): THREE.Texture | null {
    return this.sized.get(this.size)?.target?.texture ?? null;
  }

  private fillUniforms() {
    const u = this.mat.uniforms;
    const amb = env.ambientIntensity;
    const clear = (1 - env.cloudCover) * (1 - env.night);
    // zenith: a deeper, bluer version of the ambient sky colour on clear days
    const sky = env.skyColor;
    const zen = (u.uZenith.value as THREE.Color).copy(sky);
    zen.lerp(this.tmp.setRGB(sky.r * 0.6, sky.g * 0.75, sky.b * 1.0), clear * 0.8);
    zen.multiplyScalar(amb);
    // horizon: a paler, brighter sky colour (view-independent; the scene fog colour follows the view)
    const l = 0.3 * sky.r + 0.5 * sky.g + 0.2 * sky.b;
    (u.uHorizon.value as THREE.Color).copy(sky).lerp(this.tmp.setRGB(l, l, l).multiplyScalar(1.12), 0.55).multiplyScalar(amb * 1.05);
    (u.uGround.value as THREE.Color).copy(env.groundColor).multiplyScalar(amb);
    (u.uSunDir.value as THREE.Vector3).copy(env.sunDir).normalize();
    (u.uSunCol.value as THREE.Color).copy(env.sunColor).multiplyScalar(env.sunIntensity);
    (u.uMoonDir.value as THREE.Vector3).copy(env.moonDir).normalize();
    (u.uMoonCol.value as THREE.Color).setRGB(0.6, 0.7, 1).multiplyScalar(env.moonIntensity);
    u.uCloud.value = env.cloudCover;
  }

  /** Quantised (1/256) view-independent signature of the sky into this.sig. */
  private signature() {
    const o = this.raw;
    const amb = env.ambientIntensity, si = env.sunIntensity * 0.25;
    o[0] = env.sunDir.x; o[1] = env.sunDir.y; o[2] = env.sunDir.z;
    o[3] = env.sunColor.r * si; o[4] = env.sunColor.g * si; o[5] = env.sunColor.b * si;
    o[6] = env.skyColor.r * amb; o[7] = env.skyColor.g * amb; o[8] = env.skyColor.b * amb;
    o[9] = env.groundColor.r * amb; o[10] = env.groundColor.g * amb; o[11] = env.groundColor.b * amb;
    o[12] = env.cloudCover; o[13] = env.night;
    o[14] = env.moonDir.x; o[15] = env.moonDir.y; o[16] = env.moonDir.z; o[17] = env.moonIntensity;
    o[18] = 0; o[19] = 0;
    for (let i = 0; i < SIG_LEN; i++) this.sig[i] = Math.round(o[i] * 256);
  }

  private stale(e: SizedEnv): boolean {
    if (!e.target) return true;
    for (let i = 0; i < SIG_LEN; i++) if (e.sig[i] !== this.sig[i]) return true;
    return false;
  }

  private regenerate(e: SizedEnv, size: number) {
    this.fillUniforms();
    const old = e.target;
    e.target = e.pmrem.fromScene(this.scene, 0, 0.1, 100, { size });
    old?.dispose();
    e.sig.set(this.sig);
    this.regens++;
  }

  /**
   * Regenerate the current size if the sky changed (rate-limited to minInterval unless `force`).
   * Returns true when a new texture was made.
   */
  update(now: number, force = false): boolean {
    this.signature();
    const e = this.entry(this.size);
    if (!this.stale(e)) return false;
    if (!force && e.target && now - this.lastTime < this.minInterval) return false;
    this.lastTime = now;
    this.regenerate(e, this.size);
    return true;
  }

  /** Make sure the environment for `size` is current (ahead of a quality switch); returns it. */
  prepare(size: number): THREE.Texture {
    this.signature();
    const e = this.entry(size);
    if (this.stale(e)) this.regenerate(e, size);
    return e.target!.texture;
  }

  dispose() {
    for (const e of this.sized.values()) { e.target?.dispose(); e.pmrem.dispose(); }
    this.sized.clear();
    this.mat.dispose();
  }
}
