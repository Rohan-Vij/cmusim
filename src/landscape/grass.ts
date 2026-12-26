import * as THREE from 'three';
import { envUniforms } from '../env';
import { GLSL_GROUND_DECL } from '../groundcover';
import { GLSL_GROUND_NOISE, groundNoiseUniforms } from '../render/groundNoise';
import { finalizeMaterial } from '../render/materials';
import { CM_NOISE_CELLS } from '../render/shaderchunks';
import type { Terrain } from '../terrain';
import { skipNearVegetation } from './impostors';
import { seasonUniforms } from './season';
import { GLSL_GRASS_TONE, GLSL_LAWN, tuftArrays, TUFT_TRIS, TUFTS } from './lawn';
import { GLSL_NOISE } from './util';

/**
 * 3D grass tufts in a ring around the camera, generated entirely on the GPU: instanced draws of a fixed grid (cells
 * snapped to the world so tufts never swim). A cell holds up to three tufts (lawn.ts tuftArrays), and the vertex shader
 * gives each its own place in the cell: it looks up the ground class map there (blade height per class: lawn, meadow,
 * pitch, forest floor ...), the terrain height and slope, and the wear map. Tufts on other ground collapse to nothing.
 *
 * What a tuft looks like: clumps (the lawn's own noise) set how tall and thick it stands; a few are dry; in the lawn's
 * clover patches some are clover, a three-lobed leaf or in summer a flower head; trodden ground (gLawnWear) thins and
 * shortens them. Only lawns have clover and wear: pitches and other mown fields stay even, meadows stay meadows.
 *
 * No visible ring: away from the camera tufts drop out one by one while the rest widen (never under about a pixel), their
 * own colours fade into the lawn's, and the ground shader carries the turf where they end.
 *
 * The ring is a 4 x 4 grid of patches (one draw each, own bounding sphere, frustum culled). The middle 2 x 2 patches use
 * 0.25 m cells, the outer ring 0.5 m cells. Radius follows the quality preset (GRASS_QUALITY, 0 = off), and so do the
 * tufts per cell (GRASS_TUFTS: a draw range over the same geometry, no rebuild); the
 * ring hides when the camera is more than 25 m above the ground, and below ultra while flying (the player's fly
 * mode, src/landscape/impostors.ts skipNearVegetation). low has no ring at all. update() is allocation-free.
 *
 * Colour: a blade must follow the lawn under it, patch by patch, so the vertex shader runs the ground's own tone
 * (GLSL_LAWN, GLSL_GRASS_TONE) on the ground's own noise: the baked textures at the full tier (render/groundNoise.ts), the
 * shared noise texture at medium. Another noise would put light tufts on dark patches. Per vertex, so a blade's pixel
 * reads no noise at all (CM_BLADE in render/shaderchunks.ts).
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
/** tufts drawn per cell (of TUFTS) per quality preset, read as GRASS_TUFTS[q] ?? GRASS_TUFTS.high */
export const GRASS_TUFTS: Record<string, number> = { low: 2, medium: 2, high: 3, ultra: 3 };
/**
 * What the half-size AO of medium and high (render/postPasses.ts HalfAO) misses on something a pixel or two wide, as a
 * factor on the blade's colour at its foot (30 % of it left at the tip). ultra's full AO sees the blades itself.
 */
const GRASS_OCCLUSION: Record<string, number> = { medium: 0.8, high: 0.82 };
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
      uGrassH: { value: 1 },
      uGrassFoot: { value: 1 },
      uLsSeason: seasonUniforms.uLsSeason,
      uLsTime: envUniforms.uTime,
      uLsWind: envUniforms.uWind,
      ...groundNoiseUniforms,
    };
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0, side: THREE.DoubleSide });
    mat.defines = { CM_BLADE: '' };
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.uniforms);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', `#include <common>
          ${GLSL_NOISE}
          ${GLSL_GROUND_DECL}
          uniform sampler2D uHeights; uniform vec4 uHGrid;
          uniform vec2 uGrassCentre, uGrassSnap; uniform float uGrassR, uGrassH, uGrassFoot;
          uniform vec4 uLsSeason; uniform float uLsTime; uniform vec2 uLsWind;
          uniform float uSnow;
          ${GLSL_LAWN}
          ${GLSL_GRASS_TONE}
          // the ground's noises at lp (groundcover.ts G_* and CM_GROUND's n1): lawn tone, dry patches, clover, clumps
          #if CM_DETAIL >= 2
            ${GLSL_GROUND_NOISE}
            vec4 gwNoise(vec2 lp, out float n1) {
              gFw = 0.0;
              vec4 a = gNoiseA(lp), b = gNoiseB(lp);
              n1 = a.a;
              return vec4(a.rg, b.rg);
            }
            float gwDry(vec2 lp) { return gTapB(lp * 0.05, 0.05); }
          #else
            uniform sampler2D uCmNoise;
            #define gwT(x) textureLod(uCmNoise, (x) * ${(1 / CM_NOISE_CELLS).toFixed(8)}, 0.0)
            vec4 gwNoise(vec2 lp, out float n1) {
              vec2 p = vec2(lp.x, -lp.y);
              n1 = gwT(p * 0.045).g;
              return vec4(gwT(lp * 0.13).a, gwT(lp * 0.04 + 3.0).r, gwT(lp * 0.6 + 9.0).b, gwT(p * 0.7).r);
            }
            float gwDry(vec2 lp) { return gwT(lp * 0.05).r; }
          #endif
          attribute vec4 aGrassPatch;
          // terrain height and up vector (three.js) at lp, on the heightfield's own triangles
          vec4 gTerrain(vec2 lp) {
            vec2 f = (lp - uHGrid.xy) / uHGrid.z;
            f = clamp(f, vec2(0.0), vec2(uHGrid.w - 1.001));
            ivec2 i = ivec2(floor(f)); vec2 t = f - vec2(i);
            float a = texelFetch(uHeights, i, 0).r, b = texelFetch(uHeights, i + ivec2(1, 0), 0).r;
            float c = texelFetch(uHeights, i + ivec2(0, 1), 0).r, e = texelFetch(uHeights, i + ivec2(1, 1), 0).r;
            vec2 g = t.x >= t.y ? vec2(b - a, e - b) : vec2(e - c, c - a);
            return vec4(normalize(vec3(-g.x, uHGrid.z, g.y)), a + dot(g, t));
          }
          // the tuft: foot, height (m), how far its blades may lean, rotation, widening, kind (1 clover leaf, 2 flower)
          vec3 gwPos, gwUp; float gwH, gwLean, gwRot, gwWide, gwKind;`)
        .replace('#include <color_vertex>', `#include <color_vertex>
          gwH = 0.0; gwPos = vec3(0.0); gwUp = vec3(0.0, 1.0, 0.0); gwKind = 0.0; gwLean = 0.0; gwRot = 0.0; gwWide = 1.0; gEdgeM = 9.0;
          {
            float nx = aGrassPatch.z, cell = aGrassPatch.w;
            float id = float(gl_InstanceID);
            vec2 cellI = aGrassPatch.xy + vec2(mod(id, nx), floor(id / nx));
            vec2 cellW = floor(uGrassSnap / cell + 0.5) + cellI;           // integer cell in three xz
            vec2 seed = cellW + color.b * vec2(37.0, 113.0) + (cell > 0.3 ? 517.0 : 0.0);
            vec2 h2 = lsHash22(seed), h3 = lsHash22(seed + 71.3), h4 = lsHash22(seed + 191.7);
            vec2 wp = (cellW + h2) * cell;
            float dist = length(wp - uGrassCentre);
            // fine cells thin to the outer ring's density on the way there, the tufts left widen to match
            float share = cell > 0.3 ? 0.25 : mix(1.0, 0.25, smoothstep(0.35, 0.92, dist / uGrassH));
            float on = cell > 0.3 ? 1.0 : clamp((share * 1.1 - h3.x) * 10.0, 0.0, 1.0);
            on *= 1.0 - smoothstep(uGrassR * 0.6, uGrassR, dist + (h3.y - 0.5) * 0.2 * uGrassR);
            if (on > 0.02) { // the lookups only for tufts that stand
              vec2 lp = vec2(wp.x, -wp.y);
              int s = gSlotAt(lp);
              vec4 look = gSlot(s, 3);                                      // blade height, natural, lawn
              if (look.x > 0.0 && gEdgeM > 0.015) {
                float n1;
                vec4 n = gwNoise(lp, n1);
                vec2 around = textureLod(uGCanopy, (lp - uGBounds.xy) / uGBounds.zw, 0.0).rg; // tree shade, walks
                float wear = look.z * gLawnWear(around.g, n.w);
                on *= 1.0 - clamp((wear * 0.9 + 0.25 * around.r * look.z - h4.x) * 8.0, 0.0, 1.0);
                gwKind = look.z * uLsSeason.w * gCloverShare(n.z) * (1.0 - 0.5 * wear) > h4.y ? (h2.x < 0.12 * uLsSeason.z ? 2.0 : 1.0) : 0.0;
                gwH = look.x * on * (0.62 + 0.76 * n.w) * (0.8 + 0.4 * h3.y) * (1.0 - 0.45 * wear) * (1.0 - 0.3 * uLsSeason.x) * (1.0 - 0.75 * uSnow);
                vec4 terrain = gTerrain(lp);
                gwUp = terrain.xyz;
                gwPos = vec3(wp.x, terrain.w - 0.006, wp.y);
                gwLean = min(gwH, gEdgeM + 0.02);                           // hang over a path by 2 cm at most
                gwRot = h2.y * 6.2831;
                gwWide = inversesqrt(share) * (1.0 + 0.05 * dist);
                // the lawn's colour here, then the tuft's own share of it, which fades out toward the ring's edge
                float nearK = 1.0 - smoothstep(0.12, 0.62, dist / uGrassR);
                vec3 c = gLawnTone(gSlot(s, 0).rgb, n.x, n.y, look.z * n.z);
                float tk = color.r;
                float dry = 0.025 + 0.1 * smoothstep(0.55, 0.85, n.y) + 0.3 * wear;
                vec3 own = c * (0.85 + 0.3 * h4.y) * mix(vec3(0.92, 0.99, 1.06), vec3(1.08, 1.01, 0.9), fract(h3.x * 9.7));
                if (fract(h4.x * 7.3 + h3.y) < dry) own = mix(c, vec3(1.25, 1.05, 0.42) * dot(c, vec3(0.3, 0.6, 0.1)), 0.65) * 1.1; // straw
                if (gwKind > 0.5) own = c * vec3(0.72, 0.95, 0.78);
                own *= mix(0.95, 1.4, tk) * mix(uGrassFoot, 1.0, 0.7 * tk);
                c = mix(c, own, 0.08 + 0.92 * nearK);
                if (uLsSeason.x > 0.0) c = gDry(c, uLsSeason.x * look.y * (0.7 + 0.6 * gwDry(lp)));
                c = cmGrassTone(c, n1, n.w, 1.0);
                if (gwKind > 1.5) c = mix(vec3(0.62, 0.6, 0.55), vec3(0.8, 0.78, 0.74), tk);
                vColor.rgb = c;
              }
            }
          }`)
        .replace('#include <beginnormal_vertex>', `
          mat2 gwM = mat2(cos(gwRot), -sin(gwRot), sin(gwRot), cos(gwRot));
          // lit like the ground it stands on, a little to its own side
          vec3 objectNormal = gwUp;
          objectNormal.xz += gwM * normal.xz * 0.3;
          objectNormal = normalize(objectNormal);`)
        .replace('#include <begin_vertex>', `
          vec3 transformed = vec3(0.0, -1000.0, 0.0);
          if (gwH > 0.004) {
            float tip = color.r;
            vec2 dir = gwM * position.xz;
            if (gwKind > 0.5) {
              // the crown laid flat: tips to the middle, every second foot pulled in: a clover leaf (or a flower head)
              float r = (gwKind > 1.5 ? 0.008 : 0.017 * mix(1.0, 0.45, color.g)) * gwWide;
              transformed.xz = dir * r * (1.0 - tip);
              transformed.y = gwKind > 1.5 ? gwH * 0.8 + 0.01 * tip : gwH * 0.6 - 0.003 * tip;
            } else {
              float r = min((0.007 + 0.035 * gwH) * gwWide, gEdgeM);
              transformed.xz = dir * mix(r, gwLean, tip);
              transformed.y = position.y * gwH;
            }
            // gusts run over the lawn downwind; at 9 m/s and more a blade leans by a third of its height
            float ws = length(uLsWind), str = min(ws, 9.0) * tip * gwH;
            vec2 wd = vec2(uLsWind.x, -uLsWind.y) / max(ws, 0.01);
            float gust = 0.35 + 0.65 * (0.5 + 0.5 * sin(uLsTime * 1.7 - dot(gwPos.xz, wd) * 0.55 + gwPos.x * 0.13));
            transformed.xz += wd * str * 0.037 * gust + vec2(cos(gwRot), sin(gwRot)) * str * 0.006 * sin(uLsTime * 5.3 + gwRot * 3.0);
            transformed += gwPos;
          }`);
      s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');
    };
    mat.customProgramCacheKey = () => 'cmusim-grass-tufts';
    // 'ground' kind: wet / snow response like the lawn under it, and no instance-less foliage sway
    mat.defines = { ...(mat.defines ?? {}), CM_BOUNCE_VERTEX: '' }; // (render/bounceChunk.ts)
    const material = finalizeMaterial(mat, 'ground');
    const tufts = tuftArrays();
    const index = new THREE.BufferAttribute(tufts.index, 1);
    const attrs = { position: new THREE.BufferAttribute(tufts.position, 3), normal: new THREE.BufferAttribute(tufts.normal, 3), color: new THREE.BufferAttribute(tufts.color, 3) };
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
    const tufts = Math.min(TUFTS, Math.max(1, Math.round(GRASS_TUFTS[quality] ?? GRASS_TUFTS.high)));
    for (const p of this.patches) p.mesh.geometry.setDrawRange(0, tufts * TUFT_TRIS * 3);
    this.uniforms.uGrassFoot.value = GRASS_OCCLUSION[quality] ?? 1;
    this.setRadius(grassRadius(quality));
  }

  setRadius(radius: number) {
    // patch boundaries on the 0.5 m grid: [-R, -H, 0, H, R], fine cells inside +-H
    const R = Math.max(0, Math.round(radius / COARSE) * COARSE);
    const H = Math.min(FINE_HALF, Math.round((R * 0.625) / COARSE) * COARSE);
    this.radius = R;
    this.uniforms.uGrassR.value = Math.max(R, 0.01);
    this.uniforms.uGrassH.value = Math.max(H, 0.01);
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
