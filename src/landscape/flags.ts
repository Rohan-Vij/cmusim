import * as THREE from 'three';
import type { LandObject } from '../data';
import { env } from '../env';
import { finalizeMaterial } from '../render/materials';
import { freeze, hashStr, tile, TILE, tileLOD, type Ground } from './util';

/**
 * Flag cloth on `flagpole` objects (./objects.ts instances the pole, finial and base; this module adds the
 * cloth). Its own chunk, requested when objects.ts loads, like ./banners.ts.
 *
 * - Every flag in a 64 m cell is ONE InstancedMesh (one shared material, one program, one draw) behind a
 *   'far' TileLOD, like the pole. Instance matrices are translations only (the pole top), so the vertex
 *   shader builds the cloth in world-aligned axes and turns it to stream downwind.
 * - Motion is all in the vertex shader: a drooping arc (limp in a calm, flat in a gale), travelling waves
 *   along the fly that grow from zero at the hoist toward the free end, a flutter at the fly end; normals
 *   by finite differences so the folds catch light. Both sides shade (DoubleSide).
 * - Wind: env.wind (live / preset, with gusts) smoothed here into the flag uniforms. The wave clock is
 *   integrated on the CPU (rate follows the wind), so speed changes never jump the phase. The clock only
 *   runs while some flag is drawn (it ticks from onBeforeRender): off-screen or beyond the draw distance
 *   flags cost nothing; beyond FREEZE_DIST of the camera a flag holds a still pose and skips the normal taps.
 * - Shadows: the cloth casts with its own instanced depth material (same deformation), only within the
 *   pole shadow distance (userData.shadowMaxDist, set by objects.ts with the pole casters).
 * - The US flag is drawn on a canvas (13 stripes, canton over 7 stripes and 0.4 of the fly, 50 stars in 9
 *   rows of 6 and 5); a plain-coloured flag ("flag": "#rrggbb", or the legacy pole `colour`) is a tint on the
 *   same material.
 */
export interface FlagObject extends LandObject {
  /** 'us' (default) | 'none' | '#rrggbb' plain colour */
  flag?: string;
}

/** Default cloth, metres: fly x hoist (US proportions 19:10). */
export const FLAG_FLY = 1.8, FLAG_HOIST = 0.95;
/** Cloth top below the pole top (the finial and truck sit above it). */
const TOP_DROP = 0.15;
/** Pole radius at the hoist (objects.ts flagpole: 0.04 at the top). */
const POLE_R = 0.045;
/** Beyond this distance from the camera a flag holds still (no waves, no normal taps). */
const FREEZE_DIST = 150;

/** Whether a flagpole spec carries cloth. */
export const hasFlag = (o: LandObject) => (o as FlagObject).flag !== 'none';

/** Cloth layout of a flagpole spec: fly, hoist (m), the top of the cloth above the ground, plain colour or null. */
export function flagLayout(o: FlagObject) {
  const fly = o.size?.[0] || FLAG_FLY;
  const hoist = o.size?.[2] || (o.size?.[0] ? fly * 10 / 19 : FLAG_HOIST);
  const top = (o.height ?? 10) - TOP_DROP;
  const f = o.flag;
  const plain = f && f !== 'us' && f !== 'none' ? f : f == null && o.colour ? o.colour : null;
  return { fly, hoist, top, plain };
}

// ------------------------------------------------------------------------------------------ texture
const RED = '#B22234', WHITE = '#FFFFFF', BLUE = '#3C3B6E';
let texture: THREE.Texture | null = null;

function makeCanvas(w: number, h: number): HTMLCanvasElement | OffscreenCanvas | null {
  if (typeof document !== 'undefined') { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  if (typeof OffscreenCanvas !== 'undefined') return new OffscreenCanvas(w, h);
  return null;
}

/**
 * The US flag (Executive Order 10834 proportions, in units of the hoist): 13 stripes, canton 7/13 of the
 * hoist by 0.76 (= 0.4 of the 1.9 fly), 50 stars of diameter 0.0616 on a 9 x 11 grid (rows of 6 and 5).
 * The canvas is 2:1; x and y are scaled separately so the stars stay round on the 19:10 cloth.
 * u = 0 is the hoist (pole side), the canton is at the top of the hoist.
 */
export function flagTexture(): THREE.Texture {
  if (texture) return texture;
  const W = 1024, H = 512;
  const c = makeCanvas(W, H);
  const g = c?.getContext('2d') as CanvasRenderingContext2D | null;
  if (c && g) {
    const sx = W / 1.9, sy = H; // canvas px per hoist unit
    for (let i = 0; i < 13; i++) {
      g.fillStyle = i % 2 ? WHITE : RED;
      g.fillRect(0, Math.floor(i * H / 13), W, Math.ceil(H / 13) + 1);
    }
    const cw = 0.76, ch = 7 / 13;
    g.fillStyle = BLUE;
    g.fillRect(0, 0, Math.round(cw * sx), Math.round(ch * sy));
    const E = ch / 10, G = cw / 12, R = 0.0616 / 2, r = R * 0.381966; // inner radius of a regular star
    g.fillStyle = WHITE;
    for (let row = 1; row <= 9; row++) {
      const cols = row % 2 ? [1, 3, 5, 7, 9, 11] : [2, 4, 6, 8, 10];
      for (const col of cols) {
        const cx = col * G, cy = row * E;
        g.beginPath();
        for (let k = 0; k < 10; k++) {
          const rad = k % 2 ? r : R, a = -Math.PI / 2 + k * Math.PI / 5;
          const x = (cx + rad * Math.cos(a)) * sx, y = (cy + rad * Math.sin(a)) * sy;
          if (k) g.lineTo(x, y); else g.moveTo(x, y);
        }
        g.closePath();
        g.fill();
      }
    }
  }
  const t = c ? new THREE.CanvasTexture(c as HTMLCanvasElement) : new THREE.DataTexture(new Uint8Array([178, 34, 52, 255]), 1, 1);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.name = 'cm-flag-us';
  t.needsUpdate = true;
  return (texture = t);
}

// ------------------------------------------------------------------------------------------ wind
/** Shared flag uniforms: smoothed downwind direction (three.js xz), wave clock and wind response, eye. */
const U = {
  uFlagDir: { value: new THREE.Vector2(1, 0) },
  /** x wave clock (rad), y wind strength 0..1, z droop (rad), w unused */
  uFlagMotion: { value: new THREE.Vector4(0, 0.2, 0.9, 0) },
  /** main-camera position: the freeze distance is measured from it (also in the shadow pass) */
  uFlagEye: { value: new THREE.Vector3() },
};
const smoothed = new THREE.Vector2(1.2, 0.4); // env (east, north) m/s
let last = -1;

/** Advance the flag uniforms; called from every flag mesh's onBeforeRender (cheap, dt-based, so repeats are harmless). */
function tick(camera: THREE.Camera) {
  const now = performance.now() / 1000;
  const dt = last < 0 ? 0 : Math.min(0.1, Math.max(0, now - last));
  last = now;
  if ((camera as THREE.PerspectiveCamera).isPerspectiveCamera) U.uFlagEye.value.setFromMatrixPosition(camera.matrixWorld);
  // direction turns over ~2 s, speed follows gusts over ~0.6 s
  const w = env.wind;
  smoothed.x += (w.x - smoothed.x) * (1 - Math.exp(-dt / 1.2));
  smoothed.y += (w.y - smoothed.y) * (1 - Math.exp(-dt / 1.2));
  const raw = smoothed.length();
  if (raw > 0.05) U.uFlagDir.value.set(smoothed.x / raw, -smoothed.y / raw);
  // a gentle breeze at least: a flag on a still day still lifts and ripples a little
  const speed = Math.max(raw, 1.2);
  const m = U.uFlagMotion.value;
  const ws = THREE.MathUtils.clamp((speed - 0.6) / 9, 0, 1);
  m.y += (ws - m.y) * (1 - Math.exp(-dt / 0.6));
  m.z = 1.2 - 1.1 * Math.pow(m.y, 0.6); // droop: ~70 degrees at the fly end in a calm, ~6 in a gale
  // waves run faster in stronger wind; the clock wraps at a whole number of every wave period (x1, x1.6, x2.4)
  m.x = (m.x + dt * (3.2 + 9 * m.y)) % (Math.PI * 2000);
}

// ------------------------------------------------------------------------------------------ shader
/** Vertex pars: the cloth function. Object space = world-aligned, origin at the cloth's top hoist corner. */
const FLAG_PARS = /* glsl */ `
uniform vec2 uFlagDir;
uniform vec4 uFlagMotion;
uniform vec3 uFlagEye;
attribute vec4 flagParam; // x fly m, y hoist m, z phase, w pole radius
attribute vec4 flagTint;  // rgb plain colour (linear), a 1 = plain, 0 = the US flag
// cloth at (s along the fly 0..1, t up the hoist 0..1) in the flag frame: x downwind, y up, z across
vec3 cmFlagShape( vec2 st, float clock, float ws, float droop, vec4 fp ) {
  float fly = fp.x, hoist = fp.y, ph = fp.z;
  float s = st.x, t = st.y;
  // the fly bends down along a circular arc (length kept), a little more along the lower edge
  float th = droop * ( 1.0 + 0.12 * ( 1.0 - t ) );
  float a = th * s;
  vec3 p = vec3( fly * sin( a ) / th, fly * ( cos( a ) - 1.0 ) / th, 0.0 );
  p.y -= ( 1.0 - t ) * hoist * ( 1.0 - 0.15 * ( 1.0 - ws ) * s ); // a limp flag narrows toward the fly
  // travelling waves along the fly: zero at the hoist, growing to the free end
  float L = s * fly;
  float k = 6.2832 / ( fly * mix( 0.95, 0.6, ws ) );
  float A = fly * ( 0.05 + 0.055 * ws );
  float grow = pow( s, 1.3 );
  float p1 = k * L - clock + ph + 0.55 * t;
  float p2 = 1.73 * k * L - 1.6 * clock + 1.3 * ph - 1.3 * t;
  float z = A * grow * ( sin( p1 ) + 0.35 * sin( p2 ) );
  // quick flutter at the free end
  z += A * 0.3 * s * s * s * sin( 3.1 * k * L - 2.4 * clock + 2.2 * t + ph );
  p.z = z;
  p.y += A * 0.16 * grow * sin( p1 + 1.3 );
  // the folds take up cloth: the fly end draws in toward the pole
  p.x *= 1.0 - 0.07 * grow * ( 0.6 + 0.4 * ws );
  p.x += fp.w;
  return p;
}
vec3 cmFlagWorldDir( vec3 p ) {
  vec3 X = vec3( uFlagDir.x, 0.0, uFlagDir.y );
  vec3 Z = vec3( - uFlagDir.y, 0.0, uFlagDir.x ); // cross( X, up ): keeps (s, t, normal) right-handed
  return X * p.x + vec3( 0.0, p.y, 0.0 ) + Z * p.z;
}
vec3 cmFlagPos;
vec3 cmFlagNormal;
void cmFlag( vec2 st, bool normals ) {
  float clock = uFlagMotion.x;
  vec3 o = vec3( 0.0 );
  #ifdef USE_INSTANCING
    o = ( instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
  #endif
  o = ( modelMatrix * vec4( o, 1.0 ) ).xyz;
  bool frozen = distance( o, uFlagEye ) > ${FREEZE_DIST.toFixed(1)};
  if ( frozen ) clock = 0.0;
  vec3 p = cmFlagShape( st, clock, uFlagMotion.y, uFlagMotion.z, flagParam );
  cmFlagPos = cmFlagWorldDir( p );
  if ( !normals ) return;
  vec3 n;
  if ( frozen ) {
    // still pose far away: the arc's normal, no taps
    n = vec3( 0.0, 0.0, 1.0 );
  } else {
    const float e = 0.02;
    vec3 ps = cmFlagShape( st + vec2( e, 0.0 ), clock, uFlagMotion.y, uFlagMotion.z, flagParam );
    vec3 pt = cmFlagShape( st + vec2( 0.0, e ), clock, uFlagMotion.y, uFlagMotion.z, flagParam );
    n = normalize( cross( ps - p, pt - p ) );
  }
  cmFlagNormal = cmFlagWorldDir( n );
}
`;

let material: THREE.MeshStandardMaterial | null = null;
let depthMaterial: THREE.MeshDepthMaterial | null = null;

/** The one flag material (one program): US flag map or a plain tint, cloth motion, both sides lit. */
export function flagMaterial(): THREE.MeshStandardMaterial {
  if (material) return material;
  const m = new THREE.MeshStandardMaterial({ map: flagTexture(), roughness: 0.82, metalness: 0, side: THREE.DoubleSide });
  m.name = 'cm-flag';
  m.userData.uniforms = U;
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
${FLAG_PARS}
varying vec4 vFlagTint;`)
      .replace('#include <beginnormal_vertex>', `cmFlag( position.xy, true );
vec3 objectNormal = cmFlagNormal;
vFlagTint = flagTint;`)
      .replace('#include <begin_vertex>', 'vec3 transformed = cmFlagPos;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec4 vFlagTint;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
diffuseColor.rgb = mix( diffuseColor.rgb, vFlagTint.rgb, vFlagTint.a );`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
// campus flags are floodlit at night (OSM lit=yes): a soft uplight so the cloth still reads
totalEmissiveRadiance += diffuseColor.rgb * ( 0.1 * uNight );`);
  };
  // 'emissive' kind: env / weather / IBL scaling like the other site detail, no surface noise
  material = finalizeMaterial(m, 'emissive');
  return material;
}

/** Instanced shadow-pass material with the same cloth motion (C2: explicit instanced customDepthMaterial). */
export function flagDepthMaterial(): THREE.MeshDepthMaterial {
  if (depthMaterial) return depthMaterial;
  const d = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
  d.name = 'cm-flag-depth';
  d.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
${FLAG_PARS}`)
      .replace('#include <begin_vertex>', `cmFlag( position.xy, false );
vec3 transformed = cmFlagPos;`);
  };
  d.customProgramCacheKey = () => 'cm-flag-depth';
  return (depthMaterial = d);
}

// ------------------------------------------------------------------------------------------ geometry
let clothGeo: THREE.BufferGeometry | null = null;
/** Unit cloth: position.xy = (s, t) in [0, 1] (s along the fly, t up the hoist), uv the same. */
function clothGeometry(): THREE.BufferGeometry {
  return (clothGeo ??= new THREE.PlaneGeometry(1, 1, 20, 10).translate(0.5, 0.5, 0));
}

/**
 * Cloth for every flagpole spec that carries one: one InstancedMesh per 64 m cell behind a 'far' TileLOD.
 * Returns the group and the meshes that cast (objects.ts gives them the pole shadow distance).
 */
export function buildFlags(objects: FlagObject[], ground: Ground): { group: THREE.Group; casters: THREE.InstancedMesh[] } {
  const group = new THREE.Group();
  group.name = 'objects:flags';
  const casters: THREE.InstancedMesh[] = [];
  const specs = objects.filter(hasFlag);
  if (!specs.length) return { group: freeze(group), casters };
  const mat = flagMaterial(), depth = flagDepthMaterial(), geo = clothGeometry();
  const cells = new Map<string, { i: number; j: number; pos: THREE.Vector3[]; param: number[]; tint: number[]; ids: string[]; reach: number }>();
  const col = new THREE.Color();
  for (const o of specs) {
    const [i, j] = tile(o.x, o.y);
    const k = `${i},${j}`;
    let c = cells.get(k);
    if (!c) cells.set(k, (c = { i, j, pos: [], param: [], tint: [], ids: [], reach: 0 }));
    const L = flagLayout(o);
    c.pos.push(new THREE.Vector3(o.x, ground(o.x, o.y) + L.top, -o.y));
    c.param.push(L.fly, L.hoist, hashStr(o.id) * 6.283, POLE_R);
    if (L.plain) { col.set(L.plain); c.tint.push(col.r, col.g, col.b, 1); } else c.tint.push(1, 1, 1, 0);
    c.ids.push(o.id);
    c.reach = Math.max(c.reach, L.fly + POLE_R, L.hoist);
  }
  for (const c of cells.values()) {
    const { lod, content } = tileLOD(`tile:objects:flags:${c.i},${c.j}`, c.i, c.j, 'far', ground((c.i + 0.5) * TILE, (c.j + 0.5) * TILE));
    // per-cell copy sharing the cloth's attributes, with its own instanced attributes and bounds: the
    // shader places the cloth anywhere within `reach` of the hoist top (it turns with the wind)
    const g = new THREE.BufferGeometry();
    for (const [name, a] of Object.entries(geo.attributes)) g.setAttribute(name, a);
    g.setIndex(geo.index);
    g.setAttribute('flagParam', new THREE.InstancedBufferAttribute(new Float32Array(c.param), 4));
    g.setAttribute('flagTint', new THREE.InstancedBufferAttribute(new Float32Array(c.tint), 4));
    const R = c.reach + 0.3;
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, -R / 2, 0), R * 1.12);
    g.boundingBox = new THREE.Box3(new THREE.Vector3(-R, -R * 1.1, -R), new THREE.Vector3(R, 0.3, R));
    const inst = new THREE.InstancedMesh(g, mat, c.pos.length);
    const m = new THREE.Matrix4();
    c.pos.forEach((p, n) => inst.setMatrixAt(n, m.makeTranslation(p.x - lod.position.x, p.y - lod.position.y, p.z - lod.position.z)));
    inst.castShadow = true;
    inst.userData.shadowDynamic = true; // C2: the cloth waves, so its shadow is drawn every frame
    inst.customDepthMaterial = depth;
    inst.receiveShadow = true;
    inst.name = 'objects:flagpole:flag';
    inst.userData.tile = [c.i, c.j];
    inst.userData.ids = c.ids; // spec object id per instance (feedback picking)
    inst.onBeforeRender = (_r, _s, camera) => tick(camera);
    inst.computeBoundingBox();
    inst.computeBoundingSphere();
    content.add(freeze(inst, false));
    casters.push(inst);
    group.add(lod);
  }
  return { group: freeze(group), casters };
}
