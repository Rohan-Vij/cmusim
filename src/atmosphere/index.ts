import * as THREE from 'three';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { env } from '../env';

/**
 * Atmosphere: sky, time of day, weather. Sole writer of `env` (see src/env.ts).
 * Owns: sky dome / clouds, scene.fog, precipitation particles, weather UI, live weather sync.
 * Does NOT own lights or post-processing (src/render/pipeline.ts reads env for those).
 *
 * Baseline implementation: fixed afternoon sun, Three.js Sky, linear-ish fog.
 */
export interface AtmosphereOptions {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  /** WGS84 origin of the local frame (for solar position / weather API) */
  origin: { lat: number; lon: number };
  params: URLSearchParams;
}

export class Atmosphere {
  private readonly sky: Sky;
  private readonly scene: THREE.Scene;

  constructor(opts: AtmosphereOptions) {
    this.scene = opts.scene;
    this.sky = new Sky();
    this.sky.scale.setScalar(1500); // must stay inside the camera far plane (box corners at √3·scale)
    const u = this.sky.material.uniforms;
    u.turbidity.value = 4; u.rayleigh.value = 1.2; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.8;
    u.sunPosition.value.copy(env.sunDir);
    opts.scene.add(this.sky);
    opts.scene.fog = new THREE.FogExp2(env.fogColor.getHex(), env.fogDensity);
  }

  /** Called once per frame before rendering. */
  update(_dt: number, cameraPos: THREE.Vector3) {
    this.sky.position.copy(cameraPos);
    this.sky.material.uniforms.sunPosition.value.copy(env.sunDir);
    const fog = this.scene.fog as THREE.FogExp2;
    fog.color.copy(env.fogColor);
    fog.density = env.fogDensity;
  }
}
