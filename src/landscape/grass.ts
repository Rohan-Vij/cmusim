import * as THREE from 'three';
import { envUniforms } from '../env';
import { GLSL_GROUND_DECL } from '../groundcover';
import { finalizeMaterial } from '../render/materials';
import type { Terrain } from '../terrain';
import { seasonUniforms } from './season';
import { GLSL_NOISE } from './util';

/**
 * 3D grass tufts in a ring around the camera, generated entirely on the GPU: one instanced draw
 * of a fixed grid (cell snapped to the camera so tufts never swim), each tuft looks up the ground
 * class map (blade height per class: lawn, meadow, pitch, forest floor ...) and the terrain height
 * texture in the vertex shader; non-grass cells collapse to nothing. Height fades out with distance.
 * No per-frame allocation: update() only moves one uniform.
 */
const CELL = 0.25;

function tuftGeometry() {
  const pos: number[] = [], col: number[] = [], nrm: number[] = [];
  const n = 6;
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2 + k * 0.7;
    const ca = Math.cos(a), sa = Math.sin(a);
    const ox = Math.cos(a * 2.3) * 0.09, oz = Math.sin(a * 1.7) * 0.09;
    const w = 0.011, lean = 0.03 + (k % 3) * 0.018, h = 0.75 + (k % 2) * 0.35;
    const bx = ox - sa * w, bz = oz + ca * w, cx = ox + sa * w, cz = oz - ca * w;
    const mx = ox + ca * lean * 0.4, mz = oz + sa * lean * 0.4;
    const v = [[bx, 0, bz, 0], [cx, 0, cz, 0], [mx + sa * w * 0.6, h * 0.55, mz - ca * w * 0.6, 0.55], [mx - sa * w * 0.6, h * 0.55, mz + ca * w * 0.6, 0.55], [ox + ca * lean, h, oz + sa * lean, 1]];
    for (const i of [0, 1, 2, 0, 2, 3, 3, 2, 4]) {
      pos.push(v[i][0], v[i][1], v[i][2]);
      col.push(v[i][3], v[i][3], v[i][3]);
      nrm.push(ca * 0.3, 0.95, sa * 0.3);
    }
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  return g;
}

export class GrassRing {
  readonly mesh: THREE.Mesh;
  private readonly centre = new THREE.Vector2();
  private readonly uniforms: Record<string, THREE.IUniform>;

  constructor(terrain: Terrain, radius = 19) {
    const N = Math.ceil((radius * 2) / CELL);
    const geo = tuftGeometry();
    geo.instanceCount = N * N;
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    this.uniforms = {
      ...terrain.ground.uniforms(),
      uHeights: { value: terrain.heightTex },
      uHGrid: { value: terrain.grid() },
      uGrassCentre: { value: this.centre },
      uGrassN: { value: N },
      uGrassCell: { value: CELL },
      uGrassR: { value: radius },
      uLsSeason: seasonUniforms.uLsSeason,
      uLsTime: envUniforms.uTime,
      uLsWind: envUniforms.uWind,
    };
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0, side: THREE.DoubleSide });
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.uniforms);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', `#include <common>
          ${GLSL_NOISE}
          ${GLSL_GROUND_DECL}
          uniform sampler2D uHeights; uniform vec4 uHGrid;
          uniform vec2 uGrassCentre; uniform float uGrassN, uGrassCell, uGrassR;
          uniform vec4 uLsSeason; uniform float uLsTime; uniform vec2 uLsWind;
          float gTerrain(vec2 lp) {
            vec2 f = (lp - uHGrid.xy) / uHGrid.z;
            f = clamp(f, vec2(0.0), vec2(uHGrid.w - 1.001));
            ivec2 i = ivec2(floor(f)); vec2 t = f - vec2(i);
            float a = texelFetch(uHeights, i, 0).r, b = texelFetch(uHeights, i + ivec2(1, 0), 0).r;
            float c = texelFetch(uHeights, i + ivec2(0, 1), 0).r, e = texelFetch(uHeights, i + ivec2(1, 1), 0).r;
            return t.x >= t.y ? a + (b - a) * t.x + (e - b) * t.y : a + (e - c) * t.x + (c - a) * t.y;
          }
          vec3 gwPos; float gwScale; vec3 gwTint; float gwRot;`)
        .replace('#include <color_vertex>', `#include <color_vertex>
          {
            float N = uGrassN;
            float id = float(gl_InstanceID);
            vec2 cellI = vec2(mod(id, N), floor(id / N)) - N * 0.5;
            vec2 cellW = floor(uGrassCentre / uGrassCell) + cellI;       // integer cell in three xz
            vec2 h2 = lsHash22(cellW);
            vec2 wp = (cellW + 0.15 + 0.7 * h2) * uGrassCell;
            vec2 lp = vec2(wp.x, -wp.y);
            int s = gSlotAt(lp);
            float blade = gSlot(s, 3).x;
            float dist = length(wp - uGrassCentre);
            float fade = 1.0 - smoothstep(uGrassR * 0.55, uGrassR, dist);
            float patchy = 0.7 + 0.6 * lsNoise(lp * 0.4);
            gwScale = blade * fade * patchy * (1.0 - 0.45 * uLsSeason.x);
            gwPos = vec3(wp.x, gTerrain(lp) - 0.01, wp.y);
            gwRot = h2.x * 6.2831;
            vec3 base = gSlot(s, 0).rgb;
            float dry = uLsSeason.x * gSlot(s, 3).y * (0.7 + 0.6 * lsNoise(lp * 0.05));
            vec3 straw = vec3(dot(base, vec3(0.45, 0.45, 0.1))) * vec3(1.32, 1.12, 0.66);
            gwTint = mix(base, straw, clamp(dry, 0.0, 1.0)) * (0.85 + 0.3 * lsNoise(lp * 0.13));
            vColor.rgb = gwTint * mix(0.55, 1.18, vColor.r);
          }`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          {
            float cs = cos(gwRot), sn = sin(gwRot);
            transformed.xz = mat2(cs, -sn, sn, cs) * transformed.xz;
            float hgt = transformed.y;
            float xzs = 0.7 + 2.5 * max(gwScale, 0.0);
            transformed *= vec3(xzs, gwScale, xzs);
            float ph = uLsTime * 2.2 + gwPos.x * 0.35 + gwPos.z * 0.27;
            vec2 wind = vec2(uLsWind.x, -uLsWind.y) * 0.015 + vec2(sin(ph), cos(ph * 0.8)) * 0.012;
            transformed.xz += wind * hgt * hgt * gwScale * 6.0;
            transformed += gwPos;
            if (gwScale < 0.004) transformed = vec3(0.0, -1000.0, 0.0);
          }`);
    };
    const prevCompile = mat.onBeforeCompile;
    mat.onBeforeCompile = (s, r) => {
      prevCompile.call(mat, s, r);
      s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');
    };
    mat.customProgramCacheKey = () => 'cmusim-grass-ring';
    // 'ground' kind: wet / snow response like the lawn under it, and no instance-less foliage sway
    this.mesh = new THREE.Mesh(geo, finalizeMaterial(mat, 'ground'));
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.castShadow = false;
    this.mesh.name = 'grass-ring';
  }

  update(cam: THREE.Vector3) {
    this.centre.set(cam.x, cam.z);
  }
}
