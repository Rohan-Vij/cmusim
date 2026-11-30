import * as THREE from 'three';
import { env } from '../env';

/**
 * Render pipeline: lights, shadows, post-processing, final render.
 * Reads `env` (written by src/atmosphere) every frame; never writes it.
 *
 * Baseline implementation: one shadow-casting sun + hemisphere light, direct render.
 */
export interface PipelineOptions {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
}

export class RenderPipeline {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;
  private readonly sun: THREE.DirectionalLight;
  private readonly hemi: THREE.HemisphereLight;

  constructor(opts: PipelineOptions) {
    ({ renderer: this.renderer, scene: this.scene, camera: this.camera } = opts);
    const r = this.renderer;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = env.exposure;

    this.hemi = new THREE.HemisphereLight(env.skyColor, env.groundColor, env.ambientIntensity);
    this.sun = new THREE.DirectionalLight(env.sunColor, env.sunIntensity);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(4096, 4096);
    const sc = this.sun.shadow.camera;
    sc.left = sc.bottom = -180; sc.right = sc.top = 180; sc.near = 1; sc.far = 900;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.4;
    this.scene.add(this.hemi, this.sun, this.sun.target);
  }

  /** Called once per frame after Atmosphere.update(). */
  update(_dt: number, focus: THREE.Vector3) {
    this.hemi.color.copy(env.skyColor);
    this.hemi.groundColor.copy(env.groundColor);
    this.hemi.intensity = env.ambientIntensity;
    this.sun.color.copy(env.sunColor);
    this.sun.intensity = env.sunIntensity;
    // keep the shadow frustum centred on the player
    this.sun.target.position.copy(focus);
    this.sun.position.copy(focus).addScaledVector(env.sunDir, 400);
    this.renderer.toneMappingExposure = env.exposure;
  }

  resize(w: number, h: number) {
    this.renderer.setSize(w, h);
  }

  render() {
    this.renderer.render(this.scene, this.camera);
  }
}
