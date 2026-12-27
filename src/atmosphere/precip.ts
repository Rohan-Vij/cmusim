/**
 * GPU precipitation: one instanced draw per type (rain streaks, snow flakes). Particles live
 * in a box that wraps around the camera in world space, so they stay put as you walk and
 * never need CPU updates — the CPU only advances a wrapped fall offset each frame.
 */
import * as THREE from 'three';
import { CM_HEAD_DECL, HEAD_VECS, headUniforms } from '../render/headlights';

const RAIN_MAX = 24000;
const SNOW_MAX = 22000;

const common = /* glsl */ `
attribute vec4 aSeed;
uniform vec3 uBox;
uniform vec3 uOffset;
uniform vec3 uCam;
varying float vAlpha;
varying vec2 vQuad;
varying vec3 vHead;
${CM_HEAD_DECL}
// what a race car's headlights add to a drop or a flake at p
vec3 headLit(vec3 p) {
  float k = 0.0;
  vec3 l;
  for (int i = 0; i < uHeadN; i++) k += cmHeadAt(i * ${HEAD_VECS}, p, l);
  return CM_HEAD_COLOUR * k;
}
vec3 wrapPos() {
  vec3 p = aSeed.xyz * uBox + uOffset;
  return mod(p - uCam + uBox * 0.5, uBox) - uBox * 0.5 + uCam;
}
float edgeFade(vec3 p) {
  vec3 r = abs(p - uCam) / (uBox * 0.5);
  return (1.0 - smoothstep(0.7, 1.0, max(r.x, r.z))) * (1.0 - smoothstep(0.75, 1.0, r.y));
}`;

const rainVert = /* glsl */ `
${common}
uniform vec3 uVel;
uniform float uLen;
uniform float uWidth;
void main() {
  vec3 head = wrapPos();
  vec3 vdir = normalize(uVel);
  float len = uLen * (0.6 + 0.8 * aSeed.w);
  vec3 p = head - vdir * len * position.y;
  vec3 toCam = normalize(cameraPosition - p);
  vec3 side = normalize(cross(vdir, toCam));
  float dist = length(p - cameraPosition);
  // keep streaks at least ~1 px wide far away (fades instead of aliasing)
  float w = max(uWidth, dist * 0.0016);
  p += side * position.x * w;
  vAlpha = edgeFade(head) * smoothstep(0.4, 2.0, dist) * sqrt(uWidth / w) * (0.55 + 0.45 * aSeed.w);
  vQuad = position.xy;
  vHead = headLit(head) * 0.12;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;

const rainFrag = /* glsl */ `
uniform vec3 uColor;
uniform float uOpacity;
varying float vAlpha;
varying vec2 vQuad;
varying vec3 vHead;
void main() {
  // soft across the streak, tapered at both ends (motion-blur look)
  float across = 1.0 - abs(vQuad.x) * 2.0;
  float along = smoothstep(0.0, 0.25, vQuad.y) * (1.0 - smoothstep(0.55, 1.0, vQuad.y));
  float a = across * along * vAlpha * uOpacity;
  if (a < 0.003) discard;
  gl_FragColor = vec4(uColor + vHead, a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const snowVert = /* glsl */ `
${common}
uniform float uTime;
uniform float uSize;
void main() {
  vec3 c = wrapPos();
  // flutter: each flake sways on its own little helix
  float ph = aSeed.w * 6.2831;
  c.x += sin(uTime * (0.9 + aSeed.w) + ph) * 0.35;
  c.z += cos(uTime * (0.7 + aSeed.y) + ph * 1.3) * 0.35;
  vec4 mv = viewMatrix * vec4(c, 1.0);
  float dist = -mv.z;
  float s = uSize * (0.55 + 0.9 * aSeed.w);
  float px = dist * 0.0012;
  float sz = max(s, px);
  mv.xy += position.xy * sz;
  vAlpha = edgeFade(c) * smoothstep(0.25, 1.2, dist) * (s / sz) * (s / sz) * (0.6 + 0.4 * aSeed.y);
  vQuad = position.xy;
  vHead = headLit(c) * 0.15;
  gl_Position = projectionMatrix * mv;
}`;

const snowFrag = /* glsl */ `
uniform vec3 uColor;
uniform float uOpacity;
varying float vAlpha;
varying vec2 vQuad;
varying vec3 vHead;
void main() {
  float r = length(vQuad) * 2.0;
  float a = (1.0 - smoothstep(0.3, 1.0, r)) * vAlpha * uOpacity;
  if (a < 0.003) discard;
  gl_FragColor = vec4(uColor + vHead, a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function particleGeometry(count: number, quad: number[]): THREE.InstancedBufferGeometry {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(quad, 3));
  g.setIndex([0, 1, 2, 2, 1, 3]);
  const seeds = new Float32Array(count * 4);
  for (let i = 0; i < seeds.length; i++) seeds[i] = Math.random();
  g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
  g.instanceCount = 0;
  return g;
}

export class Precipitation {
  readonly group = new THREE.Group();
  private readonly rain: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.ShaderMaterial>;
  private readonly snow: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.ShaderMaterial>;
  private readonly rainOffset = new THREE.Vector3();
  private readonly snowOffset = new THREE.Vector3();
  private readonly rainVel = new THREE.Vector3();
  private readonly snowVel = new THREE.Vector3();
  private time = 0;
  /** first real frames draw both meshes with zero instances, so their programs exist for the render targets the pipeline actually uses */
  private warmFrames = 3;
  private quality = 1;

  constructor() {
    const rainBox = new THREE.Vector3(36, 22, 36);
    const snowBox = new THREE.Vector3(26, 16, 26);
    const cam = new THREE.Vector3();
    this.rain = new THREE.Mesh(
      particleGeometry(RAIN_MAX, [-0.5, 0, 0, 0.5, 0, 0, -0.5, 1, 0, 0.5, 1, 0]),
      new THREE.ShaderMaterial({
        name: 'Rain', vertexShader: rainVert, fragmentShader: rainFrag, transparent: true, depthWrite: false, fog: false,
        side: THREE.DoubleSide, // streak quads are built in world space; winding depends on the view
        uniforms: {
          ...headUniforms,
          uBox: { value: rainBox }, uOffset: { value: this.rainOffset }, uCam: { value: cam }, uVel: { value: this.rainVel },
          uLen: { value: 0.55 }, uWidth: { value: 0.006 }, uColor: { value: new THREE.Color(0.7, 0.75, 0.8) }, uOpacity: { value: 0.5 },
        },
      }),
    );
    this.snow = new THREE.Mesh(
      particleGeometry(SNOW_MAX, [-0.5, -0.5, 0, 0.5, -0.5, 0, -0.5, 0.5, 0, 0.5, 0.5, 0]),
      new THREE.ShaderMaterial({
        name: 'Snow', vertexShader: snowVert, fragmentShader: snowFrag, transparent: true, depthWrite: false, fog: false,
        uniforms: {
          ...headUniforms,
          uBox: { value: snowBox }, uOffset: { value: this.snowOffset }, uCam: { value: cam }, uTime: { value: 0 },
          uSize: { value: 0.042 }, uColor: { value: new THREE.Color(1, 1, 1) }, uOpacity: { value: 0.9 },
        },
      }),
    );
    for (const m of [this.rain, this.snow]) {
      m.frustumCulled = false;
      m.renderOrder = 10;
      // hide via the material, not the mesh: the loader's compileAsync walks visible meshes only, so the
      // particle programs are built at load (plus warmFrames) and the first rain / snow never compiles mid-game
      m.material.visible = false;
      this.group.add(m);
    }
    this.group.name = 'Precipitation';
  }

  /** 0.25..1 scales the max particle counts (for a perf setting) */
  setQuality(q: number) { this.quality = THREE.MathUtils.clamp(q, 0.1, 1); }

  /**
   * @param dt real seconds
   * @param rain 0..1, snow 0..1 intensities
   * @param wind m/s (x east, y north)
   * @param light linear colour the particles are lit with (ambient + lightning)
   */
  update(dt: number, cam: THREE.Vector3, rain: number, snow: number, wind: THREE.Vector2, light: THREE.Color, night: number) {
    this.time += dt;
    const warm = dt > 0 && this.warmFrames > 0;
    if (warm) this.warmFrames--;
    const ru = this.rain.material.uniforms, su = this.snow.material.uniforms;
    (ru.uCam.value as THREE.Vector3).copy(cam);

    // rain: terminal velocity ~9 m/s (drizzle slower), carried by the wind
    const rFall = 5 + 5 * rain;
    this.rainVel.set(wind.x * 0.9, -rFall, -wind.y * 0.9);
    advance(this.rainOffset, this.rainVel, dt, ru.uBox.value as THREE.Vector3);
    this.rain.geometry.instanceCount = Math.round(RAIN_MAX * this.quality * Math.min(1, rain * 1.1) ** 1.3);
    this.rain.material.visible = warm || this.rain.geometry.instanceCount > 0;
    ru.uLen.value = 0.35 + 0.85 * rain;
    ru.uOpacity.value = 0.35 + 0.35 * rain + 0.1 * night;
    (ru.uColor.value as THREE.Color).copy(light).multiplyScalar(1.7);

    // snow: ~1 m/s fall, drifts strongly with the wind
    const sFall = 0.9 + 0.5 * snow;
    this.snowVel.set(wind.x * 0.85, -sFall, -wind.y * 0.85);
    advance(this.snowOffset, this.snowVel, dt, su.uBox.value as THREE.Vector3);
    this.snow.geometry.instanceCount = Math.round(SNOW_MAX * this.quality * Math.min(1, snow * 1.1));
    this.snow.material.visible = warm || this.snow.geometry.instanceCount > 0;
    (su.uCam.value as THREE.Vector3).copy(cam);
    su.uTime.value = this.time;
    (su.uColor.value as THREE.Color).copy(light).multiplyScalar(1.15);
  }
}

function advance(offset: THREE.Vector3, vel: THREE.Vector3, dt: number, box: THREE.Vector3) {
  offset.addScaledVector(vel, dt);
  offset.x = ((offset.x % box.x) + box.x) % box.x;
  offset.y = ((offset.y % box.y) + box.y) % box.y;
  offset.z = ((offset.z % box.z) + box.z) % box.z;
}
