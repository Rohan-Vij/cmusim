import * as THREE from 'three';
import { env } from '../env';

/**
 * Image-based lighting that follows the current sky: a tiny gradient + sun-disc scene built
 * from the env colours, prefiltered with PMREM. Regenerated only when the sky changes
 * noticeably (time of day, weather), at most every `minInterval` seconds.
 *
 * Radiance scale: zenith ≈ skyColor × ambientIntensity, so reflections on glass/puddles are
 * about as bright as the sky looks; the pipeline scales its *diffuse* contribution separately
 * (renderUniforms.uIblDiffuse) so it matches the hemisphere-ambient level atmosphere intends.
 */
export class SkyEnvironment {
  private readonly scene = new THREE.Scene();
  private readonly mat: THREE.ShaderMaterial;
  private readonly pmrem: THREE.PMREMGenerator;
  private target: THREE.WebGLRenderTarget | null = null;
  private readonly sig = new Float32Array(18);
  private lastTime = -1e9;
  size: number;
  minInterval = 0.4;

  constructor(renderer: THREE.WebGLRenderer, size = 128) {
    this.size = size;
    this.pmrem = new THREE.PMREMGenerator(renderer);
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

  get texture(): THREE.Texture | null {
    return this.target?.texture ?? null;
  }

  private fillUniforms() {
    const u = this.mat.uniforms;
    const amb = env.ambientIntensity;
    const clear = (1 - env.cloudCover) * (1 - env.night);
    // zenith: a deeper, bluer version of the ambient sky colour on clear days
    const zen = (u.uZenith.value as THREE.Color).copy(env.skyColor);
    zen.lerp(new THREE.Color(env.skyColor.r * 0.6, env.skyColor.g * 0.75, env.skyColor.b * 1.0), clear * 0.8);
    zen.multiplyScalar(amb);
    (u.uHorizon.value as THREE.Color).copy(env.fogColor).lerp(env.skyColor, 0.3).multiplyScalar(amb * 1.05);
    (u.uGround.value as THREE.Color).copy(env.groundColor).multiplyScalar(amb);
    (u.uSunDir.value as THREE.Vector3).copy(env.sunDir).normalize();
    (u.uSunCol.value as THREE.Color).copy(env.sunColor).multiplyScalar(env.sunIntensity);
    (u.uMoonDir.value as THREE.Vector3).copy(env.moonDir).normalize();
    (u.uMoonCol.value as THREE.Color).setRGB(0.6, 0.7, 1).multiplyScalar(env.moonIntensity);
    u.uCloud.value = env.cloudCover;
  }

  private signature(out: Float32Array) {
    let i = 0;
    for (const c of [env.skyColor, env.fogColor, env.groundColor, env.sunColor]) { out[i++] = c.r; out[i++] = c.g; out[i++] = c.b; }
    out[i++] = env.sunDir.x; out[i++] = env.sunDir.y; out[i++] = env.sunDir.z;
    out[i++] = env.sunIntensity * 0.25; out[i++] = env.ambientIntensity; out[i++] = env.cloudCover;
    out[i++] = env.moonIntensity; out[i++] = env.night;
  }

  /** Regenerate if the sky changed. Returns true when a new texture was made. */
  update(now: number, force = false): boolean {
    const next = new Float32Array(this.sig.length);
    this.signature(next);
    let diff = 0;
    for (let i = 0; i < next.length; i++) diff = Math.max(diff, Math.abs(next[i] - this.sig[i]));
    if (!force && (diff < 0.004 || now - this.lastTime < this.minInterval)) return false;
    if (!force && this.target && diff < 0.004) return false;
    this.sig.set(next);
    this.lastTime = now;
    this.fillUniforms();
    const old = this.target;
    this.target = this.pmrem.fromScene(this.scene, 0, 0.1, 100, { size: this.size });
    old?.dispose();
    return true;
  }

  dispose() {
    this.target?.dispose();
    this.pmrem.dispose();
    this.mat.dispose();
  }
}
