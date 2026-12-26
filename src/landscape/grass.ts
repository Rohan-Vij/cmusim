import * as THREE from 'three';
import { envUniforms } from '../env';
import { GLSL_GROUND_DECL } from '../groundcover';
import { GLSL_GROUND_NOISE, groundNoiseUniforms } from '../render/groundNoise';
import { finalizeMaterial } from '../render/materials';
import type { Terrain } from '../terrain';
import { skipNearVegetation } from './impostors';
import { seasonUniforms } from './season';
import { GLSL_NOISE } from './util';

/**
 * 3D grass tufts in a ring around the camera, generated entirely on the GPU: instanced draws of a
 * fixed grid (cells snapped to the world so tufts never swim), each tuft looks up the ground class
 * map (blade height per class: lawn, meadow, pitch, forest floor ...) and the terrain height texture
 * in the vertex shader; non-grass cells collapse to nothing. Height fades out with distance.
 *
 * The ring is a 4 x 4 grid of patches (one draw each, own bounding sphere, frustum culled). The
 * middle 2 x 2 patches use 0.25 m cells, the outer ring 0.5 m cells (fewer, wider tufts where the
 * blades are already fading). Radius follows the quality preset (GRASS_QUALITY, 0 = off), and so
 * do the blades drawn per tuft (GRASS_BLADES: a draw range over the same tuft, no rebuild); the
 * ring hides when the camera is more than 25 m above the ground, and below ultra while flying (the player's fly
 * mode, src/landscape/impostors.ts skipNearVegetation). low has no ring at all. update() is allocation-free.
 *
 * Colour: a blade must follow the lawn under it, patch by patch, so at the full tier it reads the ground's own baked
 * noise (render/groundNoise.ts, CM_GROUND_NOISE), as the terrain does; another noise would put light tufts on dark
 * patches and the blades would melt into the lawn.
 */
const FINE = 0.25;
const COARSE = 0.5;
/** fine cells out to this half-size (m) */
const FINE_HALF = 10;
const MAX_ALT = 25;
/** divisor for the per-patch attribute: every instance of a draw reads element 0 */
const PER_DRAW = 1 << 24;

/** ring radius (m) per quality preset, read as GRASS_QUALITY[q] ?? GRASS_QUALITY.high */
export const GRASS_QUALITY: Record<string, number> = { low: 0, medium: 10, high: 16, ultra: 19 };
const grassRadius = (q: string) => GRASS_QUALITY[q] ?? GRASS_QUALITY.high;
/** blades drawn per tuft (of TUFT_BLADES) per quality preset, read as GRASS_BLADES[q] ?? GRASS_BLADES.high */
export const GRASS_BLADES: Record<string, number> = { low: 4, medium: 4, high: 6, ultra: 6 };
const TUFT_BLADES = 6;
/**
 * What the half-size AO of medium and high (render/postPasses.ts HalfAO) misses on something a pixel or two wide, as a
 * factor on the blade's colour at its foot (30 % of it left at the tip). ultra's full AO sees the blades itself.
 */
const GRASS_OCCLUSION: Record<string, number> = { medium: 0.8, high: 0.82 };
/** indices per blade (three triangles over its five vertices) */
const BLADE_VERTS = 9;

function tuftAttributes() {
  const pos: number[] = [], col: number[] = [], nrm: number[] = [], idx: number[] = [];
  const n = TUFT_BLADES;
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2 + k * 0.7;
    const ca = Math.cos(a), sa = Math.sin(a);
    const ox = Math.cos(a * 2.3) * 0.09, oz = Math.sin(a * 1.7) * 0.09;
    const w = 0.011, lean = 0.03 + (k % 3) * 0.018, h = 0.75 + (k % 2) * 0.35;
    const bx = ox - sa * w, bz = oz + ca * w, cx = ox + sa * w, cz = oz - ca * w;
    const mx = ox + ca * lean * 0.4, mz = oz + sa * lean * 0.4;
    const v = [[bx, 0, bz, 0], [cx, 0, cz, 0], [mx + sa * w * 0.6, h * 0.55, mz - ca * w * 0.6, 0.55], [mx - sa * w * 0.6, h * 0.55, mz + ca * w * 0.6, 0.55], [ox + ca * lean, h, oz + sa * lean, 1]];
    for (const i of [0, 1, 2, 0, 2, 3, 3, 2, 4]) idx.push(k * 5 + i);
    for (let i = 0; i < 5; i++) {
      pos.push(v[i][0], v[i][1], v[i][2]);
      col.push(v[i][3], v[i][3], v[i][3]);
      nrm.push(ca * 0.3, 0.95, sa * 0.3);
    }
  }
  return {
    index: new THREE.Uint16BufferAttribute(idx, 1),
    position: new THREE.Float32BufferAttribute(pos, 3),
    normal: new THREE.Float32BufferAttribute(nrm, 3),
    color: new THREE.Float32BufferAttribute(col, 3),
  };
}

interface Patch {
  mesh: THREE.Mesh<THREE.InstancedBufferGeometry>;
  /** (origin cell x, origin cell z, cells across, cell size): offsets from the snapped centre */
  info: THREE.InstancedBufferAttribute;
  /** patch rect relative to the snapped centre (m) */
  x0: number; x1: number; z0: number; z1: number;
}

export class GrassRing {
  /** 'grass-ring': the 16 patch meshes */
  readonly group = new THREE.Group();
  private readonly patches: Patch[] = [];
  private readonly centre = new THREE.Vector2();
  private readonly snap = new THREE.Vector2(NaN, NaN);
  private readonly uniforms: Record<string, THREE.IUniform>;
  private radius = 0;
  private quality = 'high';
  /** hidden last frame because the camera is flying (hysteresis for skipNearVegetation) */
  private flying = false;

  constructor(private readonly terrain: Terrain, quality = 'high') {
    this.group.name = 'grass-ring';
    this.uniforms = {
      ...terrain.ground.uniforms(),
      uHeights: { value: terrain.heightTex },
      uHGrid: { value: terrain.grid() },
      uGrassCentre: { value: this.centre },
      uGrassSnap: { value: this.snap },
      uGrassR: { value: 1 },
      uGrassFoot: { value: 1 },
      uLsSeason: seasonUniforms.uLsSeason,
      uLsTime: envUniforms.uTime,
      uLsWind: envUniforms.uWind,
      ...groundNoiseUniforms,
    };
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0, side: THREE.DoubleSide });
    mat.defines = { CM_GROUND_NOISE: '' }; // CM_GROUND reads gA / gB / gC, set below
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.uniforms);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', `#include <common>
          ${GLSL_NOISE}
          ${GLSL_GROUND_DECL}
          uniform sampler2D uHeights; uniform vec4 uHGrid;
          uniform vec2 uGrassCentre, uGrassSnap; uniform float uGrassR, uGrassFoot;
          uniform vec4 uLsSeason; uniform float uLsTime; uniform vec2 uLsWind;
          #if CM_DETAIL >= 2
            ${GLSL_GROUND_NOISE}
          #endif
          attribute vec4 aGrassPatch;
          float gTerrain(vec2 lp) {
            vec2 f = (lp - uHGrid.xy) / uHGrid.z;
            f = clamp(f, vec2(0.0), vec2(uHGrid.w - 1.001));
            ivec2 i = ivec2(floor(f)); vec2 t = f - vec2(i);
            float a = texelFetch(uHeights, i, 0).r, b = texelFetch(uHeights, i + ivec2(1, 0), 0).r;
            float c = texelFetch(uHeights, i + ivec2(0, 1), 0).r, e = texelFetch(uHeights, i + ivec2(1, 1), 0).r;
            return t.x >= t.y ? a + (b - a) * t.x + (e - b) * t.y : a + (e - c) * t.x + (c - a) * t.y;
          }
          vec3 gwPos; float gwScale; vec3 gwTint; float gwRot; float gwWide;`)
        .replace('#include <color_vertex>', `#include <color_vertex>
          {
            float nx = aGrassPatch.z, cell = aGrassPatch.w;
            float id = float(gl_InstanceID);
            vec2 cellI = aGrassPatch.xy + vec2(mod(id, nx), floor(id / nx));
            vec2 cellW = floor(uGrassSnap / cell + 0.5) + cellI;           // integer cell in three xz
            vec2 h2 = lsHash22(cellW + (cell > 0.3 ? 517.0 : 0.0));
            vec2 wp = (cellW + 0.15 + 0.7 * h2) * cell;
            vec2 lp = vec2(wp.x, -wp.y);
            int s = gSlotAt(lp);
            float blade = gSlot(s, 3).x;
            float dist = length(wp - uGrassCentre);
            float fade = 1.0 - smoothstep(uGrassR * 0.55, uGrassR, dist);
            float patchy = 0.7 + 0.6 * lsNoise(lp * 0.4);
            // tufts next to paving keep inside the lawn (gEdgeM from gSlotAt), so the path edge stays a clean line
            gwScale = blade * fade * patchy * (1.0 - 0.45 * uLsSeason.x) * step(0.04, gEdgeM);
            gwWide = cell > 0.3 ? 1.4 : 1.0;                                 // coarse cells: wider tufts
            gwPos = vec3(wp.x, gTerrain(lp) - 0.01, wp.y);
            gwRot = h2.x * 6.2831;
            vec3 base = gSlot(s, 0).rgb;
            float dry = uLsSeason.x * gSlot(s, 3).y * (0.7 + 0.6 * lsNoise(lp * 0.05));
            vec3 straw = vec3(dot(base, vec3(0.45, 0.45, 0.1))) * vec3(1.32, 1.12, 0.66);
            #if CM_DETAIL >= 2
              gFw = 0.0;
              float lawn = gNoiseA(lp).r;                                    // the lawn's own tone here (groundcover.ts G_LAWN)
            #else
              float lawn = lsNoise(lp * 0.13);
            #endif
            gwTint = mix(base, straw, clamp(dry, 0.0, 1.0)) * (0.85 + 0.3 * lawn);
            vColor.rgb = gwTint * mix(0.55, 1.18, vColor.r) * mix(uGrassFoot, 1.0, 0.7 * vColor.r);
          }`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          {
            float cs = cos(gwRot), sn = sin(gwRot);
            transformed.xz = mat2(cs, -sn, sn, cs) * transformed.xz;
            float hgt = transformed.y;
            float xzs = min((0.7 + 2.5 * max(gwScale, 0.0)) * gwWide, gEdgeM * 6.0);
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
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>
          #if CM_DETAIL >= 2
            ${GLSL_GROUND_NOISE}
            float gH = 0.0;
          #endif`)
        .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
          normal = normalize(vNormal);
          #if CM_DETAIL >= 2
          {
            // the footprint on the lawn, not the blade's own derivatives: a blade stands on edge over the ground plan
            vec2 lp = vec2(vCmW.x, -vCmW.z);
            gFw = distance(vCmW, cameraPosition) * 0.0015;
            gA = gNoiseA(lp); gB = gNoiseB(lp); gC = gNoiseC(lp);
          }
          #endif`);
    };
    mat.customProgramCacheKey = () => 'cmusim-grass-ring-patches';
    // 'ground' kind: wet / snow response like the lawn under it, and no instance-less foliage sway
    mat.defines = { ...(mat.defines ?? {}), CM_BOUNCE_VERTEX: '' }; // (render/bounceChunk.ts)
    const material = finalizeMaterial(mat, 'ground');
    const { index, ...attrs } = tuftAttributes();
    for (let k = 0; k < 16; k++) {
      const geo = new THREE.InstancedBufferGeometry();
      geo.setIndex(index);
      for (const [name, a] of Object.entries(attrs)) geo.setAttribute(name, a);
      const info = new THREE.InstancedBufferAttribute(new Float32Array(4), 4, false, PER_DRAW);
      info.setUsage(THREE.DynamicDrawUsage);
      geo.setAttribute('aGrassPatch', info);
      geo.instanceCount = 0;
      geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1);
      const mesh = new THREE.Mesh(geo, material);
      mesh.name = `grass-ring:${k}`;
      mesh.frustumCulled = true;
      mesh.receiveShadow = true;
      mesh.castShadow = false;
      mesh.matrixAutoUpdate = false;
      mesh.userData.dynamic = true; // bounds follow the camera
      this.patches.push({ mesh, info, x0: 0, x1: 0, z0: 0, z1: 0 });
      this.group.add(mesh);
    }
    this.group.matrixAutoUpdate = false;
    this.setQuality(quality);
  }

  /** ring radius for a quality preset (0 hides the ring); keeps every geometry, only re-lays the patches */
  setQuality(quality: string) {
    this.quality = quality;
    const blades = Math.min(TUFT_BLADES, Math.max(1, Math.round(GRASS_BLADES[quality] ?? GRASS_BLADES.high)));
    for (const p of this.patches) p.mesh.geometry.setDrawRange(0, blades * BLADE_VERTS);
    this.uniforms.uGrassFoot.value = GRASS_OCCLUSION[quality] ?? 1;
    this.setRadius(grassRadius(quality));
  }

  setRadius(radius: number) {
    // patch boundaries on the 0.5 m grid: [-R, -H, 0, H, R], fine cells inside +-H
    const R = Math.max(0, Math.round(radius / COARSE) * COARSE);
    const H = Math.min(FINE_HALF, Math.round((R * 0.625) / COARSE) * COARSE);
    this.radius = R;
    this.uniforms.uGrassR.value = Math.max(R, 0.01);
    const B = [-R, -H, 0, H, R];
    let k = 0;
    for (let j = 0; j < 4; j++) {
      for (let i = 0; i < 4; i++, k++) {
        const p = this.patches[k];
        const inner = i >= 1 && i <= 2 && j >= 1 && j <= 2;
        const cell = inner ? FINE : COARSE;
        p.x0 = B[i]; p.x1 = B[i + 1]; p.z0 = B[j]; p.z1 = B[j + 1];
        const nx = Math.round((p.x1 - p.x0) / cell), nz = Math.round((p.z1 - p.z0) / cell);
        p.info.setXYZW(0, Math.round(p.x0 / cell), Math.round(p.z0 / cell), Math.max(nx, 1), cell);
        p.info.needsUpdate = true;
        p.mesh.geometry.instanceCount = nx * nz;
      }
    }
    this.snap.set(NaN, NaN); // re-fit the bounds on the next update
  }

  /** follow the camera (three.js world position); no allocations */
  update(cam: THREE.Vector3) {
    let off = this.radius <= 0;
    if (!off) {
      const above = cam.y - this.terrain.heightAt(cam.x, -cam.z);
      this.flying = skipNearVegetation(this.quality, above, this.flying);
      off = this.flying || above > MAX_ALT;
    }
    for (let k = 0; k < this.patches.length; k++) {
      const p = this.patches[k];
      p.mesh.visible = !off && p.mesh.geometry.instanceCount > 0;
    }
    if (off) {
      this.snap.set(NaN, NaN); // bounds are stale while hidden
      return;
    }
    this.centre.set(cam.x, cam.z);
    const sx = Math.floor(cam.x / COARSE) * COARSE, sz = Math.floor(cam.z / COARSE) * COARSE;
    if (sx === this.snap.x && sz === this.snap.y) return;
    this.snap.set(sx, sz);
    for (let k = 0; k < this.patches.length; k++) {
      const p = this.patches[k];
      if (!p.mesh.visible) continue;
      // bounds: patch rect (+ one coarse cell of jitter / tuft lean) x terrain range + blade height
      const ax = sx + p.x0 - COARSE, bx = sx + p.x1 + COARSE, az = sz + p.z0 - COARSE, bz = sz + p.z1 + COARSE;
      let lo = Infinity, hi = -Infinity;
      for (let u = 0; u <= 2; u++) {
        for (let v = 0; v <= 2; v++) {
          const h = this.terrain.heightAt(ax + (bx - ax) * u * 0.5, -(az + (bz - az) * v * 0.5));
          if (h < lo) lo = h;
          if (h > hi) hi = h;
        }
      }
      hi += 1.6;
      const s = p.mesh.geometry.boundingSphere!;
      s.center.set((ax + bx) / 2, (lo + hi) / 2, (az + bz) / 2);
      // terrain between the 9 samples can bulge: 1 m slack
      s.radius = Math.hypot((bx - ax) / 2, (hi - lo) / 2, (bz - az) / 2) + 1;
    }
  }
}
