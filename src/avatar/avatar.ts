import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { onQuality } from '../landscape/util';
import { finalizeMaterial } from '../render/materials';
import { ClipPlayer } from './clips';
import { aroundEye, hangFromEye, MotionLayer } from './procedural';
import {
  DEFAULT_COSTUME, SLOT_COUNT, costumeForSeed, costumeParts, decodeCostume, encodeCostume, isDetailed, scaleOf, slotColours, tartanOf, turbanOf,
  type Costume, type Tartan,
} from './costume';
import { farExtras, farGeometry } from './lod';
import { NameTag } from './nameTag';
import type { PlayerState } from '../player/state';
import type { AvatarInstance } from './types';
import type { WearBody } from './wear';


/**
 * Player avatars: the CMU student (public/models/characters/student.glb, built by
 * blender/characters/src/build_student.py), one skinned mesh + one material per player, one shared program.
 *
 *   await preloadAvatar();                         // once, before the loader warm-up
 *   const a = createAvatar({ name, costume });     // sync; an avatar created before the load fills in later
 *   scene.add(a.object); … a.update(state, '', dt) // '' = pick the clip from the state (animFor)
 *
 * - Clips: idle, walk (authored at the player's 2.6 m/s), run (authored at 6 m/s, played 1.33x at the player's 8),
 *   jump (once), fall, swing, drive, spray (spray-painting a low surface in front, a 1.6 s loop of two sweeps; the
 *   Fence's can and the cinematic painter): the network's names (ANIMS, `anim`). The avatar's own, never sent: idle
 *   variations (idle_shift, idle_look: every 5-13 s of standing, at random per avatar, so a crowd never breathes in
 *   step) and turn (stepping on the spot, blended in while the body turns without moving). ClipPlayer cross-fades
 *   (src/avatar/clips.ts; fades per transition, FADES) and scales walk / run playback to the ground speed so planted
 *   feet don't skate; walk ↔ run keep the stride (legs passing at the same moment); a start steps off from mid-stance.
 *   pose(anim, time) pins a clip at a time (no fade, no procedural layers): scripted, time-driven playback (the cinematic).
 * - Procedural layers (src/avatar/procedural.ts, from the state alone, so remote avatars get them too): the head looks
 *   toward the view, a bank into turns, a lean with the acceleration, a landing crouch scaled by the fall speed (feet
 *   kept planted by IK), the take-off push held on the ground, the feet following the slope.
 * - Facing: the movement direction while moving (else the last facing). First person follows state.heading with the
 *   upper body while the hips turn toward the travel (strafing sideways, walking backwards: the walk plays reversed),
 *   so the feet never moonwalk. Fly mode leans into the flight.
 * - LOD: skinned within LOD_NEAR (60 m), a rigid ~260-tri figure in the costume colours (src/avatar/lod.ts) to CULL (200 m), nothing
 *   beyond. Clips only play for the skinned level.
 * - Costumes (src/avatar/costume.ts): `costume` is the costume string (skin, hair style and colour, top, bottoms, shoes,
 *   hat, glasses), else one picked from the name. The glb holds every costume part in one skinned mesh with shared
 *   vertex buffers; an avatar draws one index buffer of just its parts (cached per combination), so it is still one
 *   draw + one shadow draw. Colours: every vertex has a slot (cmTint.x: skin, hair, top, accent, bottoms, shoes,
 *   hat) and a shade (cmTint.y); the vertex shader paints slot colour * shade from per-avatar uniforms. The kilt's
 *   slot is the tartan: the fragment shader weaves the costume's sett (uTt*) at (cmTint.y, cmTint.z) = (u, v) m.
 * - Detailed looks (docs/WARDROBE.md): a costume with anything from the crowd's wardrobe is drawn by src/avatar/wear.ts on
 *   the same skeleton and skinned mesh (its own geometry and material). That chunk and its file are fetched when the
 *   first such costume is worn; until then, and if it fails, the costume's nearest classic look shows. Height scales
 *   the model of any costume (never over 1 in first person).
 * - Shadows (C2): the skinned mesh casts into cascade 0 only, within SHADOW_DIST[q] m of the camera; it is
 *   userData.dynamic (C5) so the static freeze skips it and the shadow cadence redraws for it.
 * - Warm-up: on 'cmusim:warmup' begin every level and the tag show so their programs compile in the loader.
 */
export const AVATAR_URL = `${import.meta.env.BASE_URL}models/characters/student.glb`;
export const LOD_NEAR = 60;
export const CULL = 200;
/** shadow casting distance of the skinned mesh per preset (C1 table) */
const SHADOW_DIST: Record<string, number> = { low: 25, medium: 40, high: 60, ultra: 80 };
export const ANIMS = ['idle', 'walk', 'run', 'jump', 'fall', 'swing', 'drive', 'spray'] as const;
export type AvatarAnim = (typeof ANIMS)[number];
const WALK_SPEED = 2.6, RUN_SPEED = 6, RUN_FROM = 3.6; // clips' authored speeds; the player walks 2.6 and runs 8 m/s
const FADE = 0.18;
/** cross-fade (s) per transition 'from>to' (else FADE): a jump snaps in, landings and stops settle */
const FADES: Record<string, number> = {
  'idle>jump': 0.07, 'walk>jump': 0.07, 'run>jump': 0.07, 'fall>jump': 0.07,
  'jump>idle': 0.1, 'jump>walk': 0.1, 'jump>run': 0.1, 'fall>idle': 0.1, 'fall>walk': 0.1, 'fall>run': 0.1,
  'walk>idle': 0.22, 'run>idle': 0.22, 'idle>walk': 0.15, 'idle>run': 0.15, 'walk>run': 0.2, 'run>walk': 0.2,
};
/** idle variations (one-shot clips the avatar plays on its own while standing) and their fade */
const IDLE_VARIANTS = ['idle_shift', 'idle_look'];
const IDLE_FADE = 0.5;
/** one-shot clips (hold their last frame) */
const ONCE = new Set(['jump', 'idle_shift', 'idle_look']);
/** walk / run phase where the legs pass (left mid-stance): a start steps off from here, walk <-> run line up here */
const WALK_PASS = 0.28, RUN_PASS = 0.335;
/** a tartan's full sett (both halves) spans this many metres of cloth */
const SETT_M = 0.22;
/** stripes per half sett the shader reads (src/avatar/costume.ts TARTANS stay within it) */
const SETT_MAX = 14;
export { HAIR_COLOURS, SKIN_TONES } from './costume';

export type { AvatarInstance };

interface Template {
  scene: THREE.Object3D;
  clips: Map<string, THREE.AnimationClip>;
  /** the full skinned geometry (every part); per-costume geometries share its attributes */
  base: THREE.BufferGeometry;
  /** triangle indices per part name */
  parts: Map<string, number[]>;
  /** costume part list → geometry */
  geometries: Map<string, THREE.BufferGeometry>;
}

/** the student's mesh as src/avatar/wear.ts needs it: its own pieces, and the space its vertices are bound in */
export interface ClassicModel {
  geometry: THREE.BufferGeometry;
  parts: Map<string, number[]>;
  skeleton: THREE.Skeleton;
  /** rest * restInverse takes a vertex to metres (any bone's: they all agree at rest) */
  rest: THREE.Matrix4;
  restInverse: THREE.Matrix4;
}
let classic: ClassicModel | null = null;
/** a new detailed dress for an avatar; null until loaded */
let tailor: ((tartan: TartanUniforms, plain: boolean) => WearBody) | null = null;
let tailoring: Promise<void> | null = null;
/** its scene program has been compiled (the first one waits for the compiler in the background) */
let wearCompiled = false;
type Compiler = { compileLate?: (o: THREE.Object3D) => Promise<unknown> };

function callTailor(): Promise<void> {
  return (tailoring ??= Promise.all([import('./wear'), preloadAvatar()]).then(async ([m]) => {
    const lib = await m.loadWardrobe(classic!);
    tailor = (tartan, plain) => new m.WearBody(lib, tartan, plain);
  }).catch((e) => { tailoring = null; throw e; }));
}

/**
 * In a running world people are dressed in slices of a few ms per frame, one after the other: the first in a set of clothes
 * is 100 ms of work or more, and a full server's players arrive together.
 */
const fittings: Generator<void, void>[] = [];
const FIT_MS = 4;
function fitLater(job: Generator<void, void>) {
  if (fittings.push(job) === 1) requestAnimationFrame(fitNext);
}
function fitNext() {
  const end = performance.now() + FIT_MS;
  do {
    let done = true;
    try { done = !!fittings[0].next().done; } catch (e) { console.warn(`[avatar] ${(e as Error).message}: the classic look stays`); }
    if (done) fittings.shift();
  } while (fittings.length && performance.now() < end);
  if (fittings.length) requestAnimationFrame(fitNext);
}
const frame = () => new Promise<void>((r) => requestAnimationFrame(() => r()));

let template: Template | null = null;
let loading: Promise<Template> | null = null;
let defaultCamera: THREE.Camera | null = null;
const live = new Set<Avatar>();
let shadowDist = SHADOW_DIST.high;
let qualityHooked = false;

/** The camera that LOD, culling and tag sizing measure from (set once; createAvatar({camera}) overrides). */
export function setAvatarCamera(camera: THREE.Camera) { defaultCamera = camera; }

/** The loaded scene's skinned mesh, its attributes and parts made ready (exported for the tests, which load the file themselves). */
export function prepareClassic(scene: THREE.Object3D): ClassicModel {
  let found: ClassicModel | null = null;
  scene.traverse((o) => {
    const m = o as THREE.SkinnedMesh;
    if (!m.isSkinnedMesh || found) return;
    const parts = splitParts(m.geometry, String(m.userData.cm_parts ?? 'body').split(','));
    fixedBounds(m.geometry);
    scene.updateMatrixWorld(true);
    found = { geometry: m.geometry, parts, skeleton: m.skeleton, rest: m.skeleton.bones[0].matrixWorld.clone(), restInverse: m.skeleton.boneInverses[0].clone() };
  });
  if (!found) throw new Error('avatar: no skinned mesh in the model');
  return found;
}

/** Load the glb once (cached). Resolves when createAvatar() returns a fully built avatar. */
export function preloadAvatar(url = AVATAR_URL): Promise<void> {
  loading ??= new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url).then((gltf) => {
    const t0 = performance.now();
    const scene = gltf.scene;
    classic = prepareClassic(scene);
    const { geometry: base, parts } = classic;
    const clips = new Map(gltf.animations.map((c) => [c.name, c]));
    template = { scene, clips, base, parts, geometries: new Map() };
    performance.measure?.('cm:avatar', { start: t0, end: performance.now() });
    for (const a of live) a.build();
    if (live.size) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'avatar' } }));
    return template;
  });
  return loading.then(() => undefined);
}

export function isAvatarLoaded() { return template !== null; }

/** Create an avatar. Synchronous: before preloadAvatar() resolves it is an empty group that fills in. */
export function createAvatar(opts: AvatarOptions = {}): AvatarInstance & Avatar {
  if (!loading) void preloadAvatar();
  return new Avatar(opts);
}

/** The clip a player state asks for (no hysteresis; Avatar.update adds that). */
export function animFor(state: PlayerState): AvatarAnim {
  if (state.mode === 'swing') return 'swing';
  if (state.mode === 'drive') return 'drive';
  if (state.mode === 'fly') return horizontalSpeed(state) > 3 ? 'fall' : 'idle';
  if (!state.grounded) return state.velocity.y > 0.5 ? 'jump' : 'fall';
  const s = horizontalSpeed(state);
  return s < 0.15 ? 'idle' : s < RUN_FROM ? 'walk' : 'run';
}

const horizontalSpeed = (s: PlayerState) => Math.hypot(s.velocity.x, s.velocity.z);
const wrapAngle = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** A stable costume string for a name (random when the name is empty): skin and hair vary, the CMU hoodie stays. */
export function costumeFor(seed: string): string {
  return encodeCostume(costumeForSeed(seed));
}

/** Decode a costume string (src/avatar/costume.ts decodeCostume): null when nothing in it is usable. */
export function parseCostume(c: string | undefined): Costume | null {
  return decodeCostume(c);
}

const fixedBounds = (g: THREE.BufferGeometry) => {
  // generous fixed bounds (arms up, jump): never recomputed per pose
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.95, 0), 1.35);
  g.boundingBox = new THREE.Box3(new THREE.Vector3(-1, -0.4, -1), new THREE.Vector3(1, 2.3, 1));
};

/**
 * Prepare the loaded mesh: fold the costume attributes (_cmslot, _cmshade, _cmv from build_student.py) into one
 * vec3 `cmTint` = (slot, shade or tartan u, tartan v) and bucket the triangles by part (_cmpart). A glb without them
 * (an older build) draws whole, with its baked colours.
 */
function splitParts(g: THREE.BufferGeometry, names: string[]): Map<string, number[]> {
  const n = g.getAttribute('position').count;
  const slot = g.getAttribute('_cmslot'), shade = g.getAttribute('_cmshade'), v = g.getAttribute('_cmv');
  const part = g.getAttribute('_cmpart');
  const tint = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    tint[i * 3] = slot ? Math.round(slot.getX(i)) : 0;
    tint[i * 3 + 1] = shade ? shade.getX(i) : 1;
    tint[i * 3 + 2] = v ? v.getX(i) : 0;
  }
  g.setAttribute('cmTint', new THREE.BufferAttribute(tint, 3));
  const buckets = names.map(() => [] as number[]);
  const idx = g.index;
  const count = idx ? idx.count : n;
  for (let t = 0; t + 2 < count; t += 3) {
    const a = idx ? idx.getX(t) : t, b = idx ? idx.getX(t + 1) : t + 1, c = idx ? idx.getX(t + 2) : t + 2;
    const p = part ? Math.round(part.getX(a)) : 0;
    (buckets[p] ?? buckets[0]).push(a, b, c);
  }
  for (const k of ['_cmslot', '_cmshade', '_cmv', '_cmpart']) g.deleteAttribute(k);
  return new Map(names.map((name, i) => [name, buckets[i]]));
}

/** The geometry for a costume's parts: the template's attributes and an index of just those parts (cached). */
function geometryFor(t: Template, parts: string[]): THREE.BufferGeometry {
  const have = parts.filter((p) => t.parts.has(p));
  const key = have.join(',');
  let g = t.geometries.get(key);
  if (g) return g;
  if (!t.parts.has('body')) return t.base; // an older glb: one undivided mesh
  g = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(t.base.attributes)) g.setAttribute(name, a);
  let len = 0;
  for (const p of have) len += t.parts.get(p)!.length;
  const n = t.base.getAttribute('position').count;
  const idx = n > 65535 ? new Uint32Array(len) : new Uint16Array(len);
  let o = 0;
  for (const p of have) { idx.set(t.parts.get(p)!, o); o += t.parts.get(p)!.length; }
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.name = `avatar:${key}`;
  fixedBounds(g);
  t.geometries.set(key, g);
  return g;
}

export interface TartanUniforms {
  uTtCol: { value: THREE.Color[] };
  uTtEdge: { value: THREE.Vector4[] };
  /** x: half sett (threads), y: threads per metre, z: stripes */
  uTt: { value: THREE.Vector4 };
}
/** Per-avatar shader inputs: slot colours and the tartan (the same uniform objects every compile picks up). */
interface AvatarUniforms extends TartanUniforms {
  uAvCol: { value: THREE.Color[] };
}

const TINT_VERT_PARS = /* glsl */ `
attribute vec3 cmTint;
uniform vec3 uAvCol[${SLOT_COUNT}];
varying vec3 vCmTartan;
`;
const TINT_VERT = /* glsl */ `
vCmTartan = vec3( 0.0 );
#ifdef USE_COLOR
{
  int cmS = int( cmTint.x + 0.5 );
  if ( cmS == 11 ) vCmTartan = vec3( 1.0, cmTint.yz );
  else if ( cmS > 0 && cmS < ${SLOT_COUNT} ) vColor.rgb = uAvCol[ cmS ] * cmTint.y;
}
#endif
`;
export const TARTAN_FRAG_PARS = /* glsl */ `
varying vec3 vCmTartan;
uniform vec3 uTtCol[${SETT_MAX}];
uniform vec4 uTtEdge[${Math.ceil(SETT_MAX / 4)}];
uniform vec4 uTt;
// the stripe colour at thread t of a symmetric sett (mirrored at both pivots)
vec3 cmSett( float t ) {
  float h = uTt.x;
  float p = mod( t, 2.0 * h );
  p = p > h ? 2.0 * h - p : p;
  vec3 c = uTtCol[ 0 ];
  for ( int i = 0; i < ${SETT_MAX}; i++ ) {
    if ( float( i ) >= uTt.z ) break;
    c = uTtCol[ i ];
    if ( p < uTtEdge[ i / 4 ][ i - ( i / 4 ) * 4 ] ) break;
  }
  return c;
}
// warp and weft at (u, v) m, box-filtered over the pixel, in a 2/2 twill where a thread is wider than a pixel
vec3 cmTartan( vec2 uv ) {
  vec2 th = uv * uTt.y;
  vec2 fw = fwidth( th ) * 0.33;
  vec3 wa = ( cmSett( th.x - fw.x ) + cmSett( th.x ) + cmSett( th.x + fw.x ) ) / 3.0;
  vec3 we = ( cmSett( th.y - fw.y ) + cmSett( th.y ) + cmSett( th.y + fw.y ) ) / 3.0;
  float twill = step( 2.0, mod( floor( th.x ) + floor( th.y ), 4.0 ) );
  float weave = 1.0 - smoothstep( 0.15, 0.4, max( fw.x, fw.y ) );
  return mix( mix( wa, we, 0.5 ), mix( wa, we, twill ), weave * 0.8 );
}
`;
const TINT_FRAG = /* glsl */ `
if ( vCmTartan.x > 0.5 ) diffuseColor.rgb = cmTartan( vCmTartan.yz );
`;

/** Shared onBeforeCompile (same source for every avatar = one program): slot colours, the kilt's tartan. */
function tintShader(this: THREE.Material, shader: THREE.WebGLProgramParametersWithUniforms) {
  Object.assign(shader.uniforms, this.userData.av as AvatarUniforms);
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>${TINT_VERT_PARS}`)
    .replace('#include <color_vertex>', `#include <color_vertex>${TINT_VERT}`);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>${TARTAN_FRAG_PARS}`)
    .replace('#include <color_fragment>', `#include <color_fragment>${TINT_FRAG}`);
}

function avatarUniforms(): AvatarUniforms {
  return {
    uAvCol: { value: Array.from({ length: SLOT_COUNT }, () => new THREE.Color(1, 1, 1)) },
    uTtCol: { value: Array.from({ length: SETT_MAX }, () => new THREE.Color(0, 0, 0)) },
    uTtEdge: { value: Array.from({ length: Math.ceil(SETT_MAX / 4) }, () => new THREE.Vector4(1e9, 1e9, 1e9, 1e9)) },
    uTt: { value: new THREE.Vector4(1, 1, 1, 0) },
  };
}

/** Write a costume's colours and tartan into an avatar's uniforms. */
function applyCostume(u: AvatarUniforms, c: Costume) {
  const cols = slotColours(c);
  for (let i = 0; i < SLOT_COUNT; i++) u.uAvCol.value[i].set(cols[i]);
  setTartan(u, tartanOf(c));
}

function setTartan(u: AvatarUniforms, t: Tartan) {
  const sett = t.sett.slice(0, SETT_MAX);
  let acc = 0;
  sett.forEach(([k, n], i) => {
    acc += n;
    u.uTtCol.value[i].set(t.colours[k] ?? '#808080');
    u.uTtEdge.value[i >> 2].setComponent(i & 3, acc);
  });
  u.uTt.value.set(acc, (2 * acc) / SETT_M, sett.length, 0);
}

function avatarMaterial(u: AvatarUniforms): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, metalness: 0 });
  m.name = 'Avatar';
  m.userData.av = u;
  m.onBeforeCompile = tintShader;
  return finalizeMaterial(m, 'hard');
}

/** Plain (unfinalized) avatar material for a renderer of its own (the customization preview: no scene lighting). */
function previewMaterial(u: AvatarUniforms): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, metalness: 0 });
  m.name = 'AvatarPreview';
  m.userData.av = u;
  m.onBeforeCompile = tintShader;
  return m;
}


export interface AvatarOptions {
  name?: string;
  costume?: string;
  camera?: THREE.Camera;
  /** a plain material for a renderer of its own (the customization preview), not the scene's shading */
  plain?: boolean;
}

const _cam = new THREE.Vector3();
const _neck = new THREE.Vector3();
const _camQ = new THREE.Quaternion();

export class Avatar implements AvatarInstance {
  /** root: positioned at the feet, never rotated (the tag hangs here); `model` turns and leans */
  readonly object = new THREE.Group();
  private readonly model = new THREE.Group();
  private readonly far: THREE.Mesh;
  private readonly tag: NameTag;
  private skinned: THREE.SkinnedMesh | null = null;
  private readonly material: THREE.MeshStandardMaterial;
  private readonly uniforms = avatarUniforms();
  private look: Costume = { ...DEFAULT_COSTUME };
  private lookString = '';
  /** the detailed character, while the costume needs it and it is loaded */
  private wear: WearBody | null = null;
  private readonly plain: boolean;
  private tall = 1;
  private player: ClipPlayer | null = null;
  private head: THREE.Bone | null = null;
  private neck: THREE.Bone | null = null;
  private camera: THREE.Camera | null;
  /** the clip playing (after hysteresis): what a multiplayer client sends */
  anim: AvatarAnim = 'idle';
  /** yaw of the model (radians, three.js rotation.y; the model faces +Z at 0) */
  yaw = 0;
  /** first person: follow state.heading, collapse the head (camera sits inside it), hide the tag */
  firstPerson = false;
  /** hide the tag only (e.g. the local player's own tag) */
  hideTag = false;
  /** collapse the head and hide the tag without first-person facing (third-person camera pulled in by a wall) */
  hideHead = false;
  /** hide the whole model (the camera is inside the body) */
  hideBody = false;
  /**
   * When set (0..1), the walk and run clips play at this phase of their cycle instead of their own clock: a stride
   * the caller runs (the race's pushers, whose footfalls are the racer's beat: src/race/rhythm.ts).
   */
  stride: number | null = null;
  /** idle variations on their own clock (off for scripted actors that want a plain idle) */
  idleVariations = true;
  private faced = false;
  private airTime = 0;
  private lean = 0;
  /** the clip playing for `anim`: anim itself, or an idle variation */
  private clip = 'idle';
  private fade = FADE;
  private idleFor = 0;
  private nextIdle = 0;
  private rng = (Math.random() * 0x7fffffff) | 1;
  /** body turn rate (rad/s, smoothed); first person: the hips' turn toward the travel, walking backwards */
  private yawRate = 0;
  private lowerYaw = 0;
  private backwards = false;
  private motion: MotionLayer | null = null;
  private warm = false;
  private level: 0 | 1 | 2 = 0;
  private disposed = false;

  constructor(opts: AvatarOptions) {
    this.camera = opts.camera ?? null;
    this.plain = !!opts.plain;
    this.material = opts.plain ? previewMaterial(this.uniforms) : avatarMaterial(this.uniforms);
    this.object.name = 'avatar';
    this.object.userData.dynamic = true; // C5
    this.model.name = 'avatar:model';
    this.object.add(this.model);
    // the far figure shares the avatar's material (its colours; a non-skinned variant of the same program)
    this.far = new THREE.Mesh(farGeometry(), this.material);
    this.far.name = 'avatar:far';
    this.far.castShadow = false;
    this.far.userData.collider = false;
    this.far.visible = false;
    this.model.add(this.far);
    this.tag = new NameTag(opts.name ?? '');
    this.object.add(this.tag.mesh);
    if (!opts.costume || !this.setCostume(opts.costume)) this.setCostume(costumeFor(opts.name ?? ''));
    live.add(this);
    addEventListener('cmusim:warmup', this.onWarmup);
    if (!qualityHooked) {
      qualityHooked = true;
      onQuality((q) => { shadowDist = SHADOW_DIST[q] ?? SHADOW_DIST.high; for (const a of live) a.applyShadow(); });
    }
    if (template) this.build();
  }

  /** (internal) clone the loaded template into this avatar */
  build() {
    if (!template || this.skinned || this.disposed) return;
    const root = cloneSkinned(template.scene);
    root.name = 'avatar:skinned';
    root.traverse((o) => {
      const m = o as THREE.SkinnedMesh;
      if (m.isSkinnedMesh && !this.skinned) {
        this.skinned = m;
        m.geometry = geometryFor(template!, costumeParts(this.look));
        m.material = this.material;
        m.castShadow = true;
        m.receiveShadow = true;
        m.userData.collider = false;
        m.userData.shadowCascade = 'near';
        // SkinnedMesh culls with its own sphere (computed once from the first pose): make it cover every clip
        m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.95, 0), 1.35);
      }
      const b = o as THREE.Bone;
      if (b.isBone && b.name === 'head') this.head = b;
      if (b.isBone && b.name === 'neck') this.neck = b;
    });
    this.applyShadow();
    this.motion = new MotionLayer(root); // reads the rest pose: before the model turns it or a clip plays
    this.model.add(root);
    this.player = new ClipPlayer(root, template.clips.values(), ONCE);
    const first = this.player.get(this.anim);
    if (first) first.weight = 1;
    // every avatar breathes on its own clock
    const idle = this.player.get('idle');
    if (idle) idle.phase = this.random();
    this.nextIdle = 5 + 8 * this.random();
    this.player.update(0);
    this.dress();
  }

  /** waiting for its turn to be dressed */
  private fitting = false;
  private* fit(): Generator<void, void> {
    try {
      for (let l: Costume | null = null; l !== this.look && isDetailed(this.look) && !this.disposed;) { // (again if it changed meanwhile)
        l = this.look;
        yield* (this.wear ??= tailor!(this.uniforms, this.plain)).prepare(l);
      }
    } finally { this.fitting = false; }
    this.dress(true);
  }

  /** Put the detailed character on the skinned mesh, or take it off, as the costume asks. `now`: its turn has come. */
  private dress(now = false) {
    const mesh = this.skinned;
    if (!mesh || !template || this.disposed) return;
    if (!isDetailed(this.look)) {
      mesh.geometry = geometryFor(template, costumeParts(this.look));
      mesh.material = this.material;
      this.wear?.dispose();
      this.wear = null;
    } else if (!tailor) {
      mesh.geometry = geometryFor(template, costumeParts(this.look));
      callTailor().then(() => this.dress()).catch((e) => console.warn(`[avatar] ${(e as Error).message}: the classic look stays`));
      return;
    } else {
      const pl = (window as unknown as { cmusim?: { pipeline?: Compiler } }).cmusim?.pipeline;
      if (!now && !this.plain && pl?.compileLate) {
        if (!this.wear) mesh.geometry = geometryFor(template, costumeParts(this.look)); // the classic look until its turn
        if (this.fitting) return;
        this.fitting = true;
        fitLater(this.fit());
        return;
      }
      const wear = (this.wear ??= tailor(this.uniforms, this.plain));
      const fresh = wear.set(this.look);
      const on = () => {
        if (this.wear !== wear || this.disposed) return;
        fixedBounds(wear.geometry);
        mesh.geometry = wear.geometry;
        mesh.material = wear.material;
        this.bear();
      };
      if (this.plain || wearCompiled || mesh.material === wear.material || !pl?.compileLate) {
        if (!this.plain) wearCompiled = true;
        on();
      } else if (fresh) {
        // the first one in a running world: its program compiles in the background, the classic look shows meanwhile
        mesh.geometry = geometryFor(template, costumeParts(this.look));
        const probe = new THREE.SkinnedMesh(wear.geometry, wear.material);
        probe.bind(mesh.skeleton, mesh.bindMatrix);
        probe.castShadow = probe.receiveShadow = true;
        pl.compileLate(probe).catch(() => { /* compiles when drawn */ }).then(async () => {
          // in the scene without a triangle for two frames: the program's uniforms and the buffers have frames of their own
          const range = { ...wear.geometry.drawRange };
          probe.castShadow = false;
          probe.frustumCulled = false;
          wear.geometry.setDrawRange(0, 0);
          this.model.add(probe);
          await frame(); await frame();
          probe.removeFromParent();
          probe.geometry.setDrawRange(range.start, range.count);
          wearCompiled = true;
          on();
        });
      }
      return;
    }
    this.bear();
  }

  /** how the skeleton carries the look (src/avatar/wearLook.ts bearing) */
  private bear() {
    if (!this.motion) return;
    const on = this.wear && this.skinned?.material === this.wear.material ? this.wear : null;
    this.motion.spread = on?.bearing.spread ?? 0;
    this.motion.left = on?.bearing.left ?? 0;
    this.motion.stoop = on?.bearing.stoop ?? 0;
  }

  private applyShadow() {
    if (this.skinned) this.skinned.userData.shadowMaxDist = shadowDist;
  }

  /** Turn to the state's heading on the next update (after a teleport). */
  faceHeading() { this.faced = false; this.motion?.reset(); }

  /** 0..1 from the avatar's own generator (xorshift: no allocation) */
  private random() {
    let x = this.rng;
    x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
    this.rng = x | 0 || 1;
    return ((x >>> 0) % 1000003) / 1000003;
  }

  setName(name: string) {
    this.tag.set(name);
  }

  get name() { return this.tag.text; }

  /**
   * Wear a costume string (src/avatar/costume.ts; old 's<skin>h<hair>' strings too). Strings with nothing usable keep
   * the current look and return false. Cheap: uniforms and a cached index buffer, no shader work.
   */
  setCostume(costume: string): boolean {
    const c = parseCostume(costume);
    if (!c) return false;
    this.look = c;
    this.lookString = encodeCostume(c);
    applyCostume(this.uniforms, c);
    this.tall = scaleOf(c);
    this.far.geometry = farGeometry(turbanOf(c) ?? 'hair', farExtras(c)); // a turban has its own far silhouette (same program)
    this.dress();
    return true;
  }

  /** the costume worn, as its (normalized) string */
  get costume(): string { return this.lookString; }

  update(state: PlayerState, anim: string, dt: number) {
    if (this.disposed) return;
    const p = state.position;
    this.object.position.copy(p);
    const cam = this.camera ?? defaultCamera;
    let dist = 0;
    if (cam) {
      cam.getWorldPosition(_cam);
      cam.getWorldQuaternion(_camQ);
      dist = _cam.distanceTo(p);
    }
    const level: 0 | 1 | 2 = this.warm ? 0 : dist < LOD_NEAR ? 0 : dist < CULL ? 1 : 2;
    this.setLevel(level);

    // facing: movement direction while moving; heading in first person (or when idle and asked to)
    const vx = state.velocity.x, vz = state.velocity.z;
    const hs = Math.hypot(vx, vz);
    if (!this.faced) { this.faced = true; this.yaw = state.heading + Math.PI; } // spawn facing the view
    const yaw0 = this.yaw;
    if (this.firstPerson) {
      // the upper body stays on the view; the hips turn toward the travel (up to sideways), backing up walks backwards
      let low = 0;
      this.backwards = false;
      if (hs > 0.3 && state.mode === 'walk') {
        const rel = wrapAngle(Math.atan2(vx, vz) - state.heading - Math.PI);
        if (Math.abs(rel) <= 1.75) low = rel;
        else { low = wrapAngle(rel - Math.PI); this.backwards = true; }
        low = THREE.MathUtils.clamp(low, -Math.PI / 2, Math.PI / 2);
      }
      this.lowerYaw += (low - this.lowerYaw) * Math.min(1, dt * 10);
      this.yaw = state.heading + Math.PI + this.lowerYaw;
    } else {
      this.lowerYaw = 0;
      this.backwards = false;
      const target = hs > 0.3 ? Math.atan2(vx, vz) : this.yaw;
      this.yaw += wrapAngle(target - this.yaw) * Math.min(1, dt * 10);
    }
    if (dt > 0) this.yawRate += (wrapAngle(this.yaw - yaw0) / dt - this.yawRate) * Math.min(1, dt * 10);
    // the procedural layers' view of the motion (any LOD: their springs keep running)
    const motion = this.motion;
    if (motion) {
      const look = this.firstPerson || this.hideHead || (state.mode !== 'walk' && state.mode !== 'fly') ? 0 : 1;
      motion.twist = this.lowerYaw;
      motion.crouching = !!state.crouching;
      motion.upright = this.firstPerson;
      motion.sense(p, state.velocity, state.grounded, state.heading, state.pitch, this.yaw, state.mode === 'walk', look, dt);
    }
    // lean into flight, into turns, with the acceleration; held down at a take-off
    const leanTarget = state.mode === 'fly' ? Math.min(1.1, hs * 0.035) : 0;
    this.lean += (leanTarget - this.lean) * Math.min(1, dt * 4);
    this.model.rotation.set(this.lean + (motion ? motion.pitch * 0.4 : 0), this.yaw, motion ? motion.bank : 0, 'YXZ');
    this.model.position.set(0, motion ? -motion.hold : 0, 0);
    // height is the model's scale; in first person never over 1, or the shoulders reach the eye
    this.model.scale.setScalar(this.firstPerson ? Math.min(1, this.tall) : this.tall);
    // about the camera's height whatever the figure's own: a short one leans about the same eye
    if (this.firstPerson) aroundEye(this.model, this.lean);

    // clip with hysteresis: bumps of a few frames off the ground don't start a fall
    let want = (anim || animFor(state)) as AvatarAnim;
    if (!anim) {
      this.airTime = state.grounded ? 0 : this.airTime + dt;
      if (want === 'fall' && state.mode === 'walk' && this.airTime < 0.25 && this.anim !== 'jump' && this.anim !== 'fall') want = this.anim;
    }
    if (this.player && !this.player.get(want)) want = 'idle';
    if (want !== this.anim) this.play(want);

    const pl = this.player;
    if (pl) {
      // standing: now and then a variation of the idle (its own clock per avatar), then back
      if (this.anim === 'idle' && hs < 0.2 && this.idleVariations) {
        this.idleFor += dt;
        const cur = pl.get(this.clip);
        if (this.clip === 'idle' && this.idleFor > this.nextIdle) {
          const pick = IDLE_VARIANTS[Math.floor(this.random() * IDLE_VARIANTS.length)];
          const v = pl.get(pick);
          if (v) { v.time = 0; this.clip = pick; this.fade = IDLE_FADE; }
          this.nextIdle = this.idleFor + 5 + 8 * this.random();
        } else if (this.clip !== 'idle' && cur && cur.time >= cur.duration - IDLE_FADE) {
          this.clip = 'idle';
          this.fade = IDLE_FADE;
          this.nextIdle = this.idleFor + 5 + 8 * this.random();
        }
      } else if (this.anim !== 'idle') this.idleFor = 0;
      // turning on the spot steps (blended over the idle by the turn rate)
      const turnClip = pl.get('turn');
      const turnW = turnClip && this.anim === 'idle' && state.mode === 'walk' && state.grounded && hs < 0.6
        ? THREE.MathUtils.clamp((Math.abs(this.yawRate) - 0.7) / 2, 0, 1) : 0;
      // cross-fade: the playing clip rises, the others fall, at 1 / fade per second
      const k = Math.min(1, dt / this.fade);
      for (let i = 0; i < pl.list.length; i++) {
        const c = pl.list[i];
        const to = c.name === this.clip ? 1 - turnW : c === turnClip ? turnW : 0;
        c.weight += THREE.MathUtils.clamp(to - c.weight, -k, k);
      }
      if (this.level === 0) {
        const sp = Math.max(state.speed, hs) / this.model.scale.x; // a shorter stride at the same speed is a quicker one
        const walk = pl.get('walk'), run = pl.get('run');
        // ground speed / authored speed (planted feet move with the ground); a fading clip follows the body to a stop
        const dir = this.backwards ? -1 : 1;
        if (walk) walk.timeScale = dir * (this.clip === 'walk' ? THREE.MathUtils.clamp(sp / WALK_SPEED, 0.3, 2.4) : Math.min(2.4, sp / WALK_SPEED));
        if (run) run.timeScale = dir * (this.clip === 'run' ? THREE.MathUtils.clamp(sp / RUN_SPEED, 0.5, 2.0) : Math.min(2.0, sp / RUN_SPEED));
        if (turnClip) turnClip.timeScale = 0.7 + Math.min(1.3, Math.abs(this.yawRate) * 0.3);
        // a stride clock someone else runs (the race's pushers): walk and run pinned to its phase
        const st = this.stride;
        if (st != null && walk) { walk.timeScale = 0; walk.phase = st; }
        if (st != null && run) { run.timeScale = 0; run.phase = st; }
        pl.update(dt);
        this.head?.scale.setScalar(this.firstPerson || this.hideHead ? 0.0001 : 1);
        if (motion) {
          if (motion.left && this.wear) motion.left = this.wear.bearing.left + this.wear.bearing.run * (run?.weight ?? 0);
          motion.apply();
          if (this.firstPerson && cam && state.mode === 'walk') this.hang(motion, _cam.y - p.y, Math.hypot(_cam.x - p.x, _cam.z - p.z));
        }
        this.wear?.update(dt, this.firstPerson || this.hideHead, dist);
      }
    }

    // driving: the driver lies inside the buggy's shell (the buggy draws the helmet); only the name tag shows
    const driving = state.mode === 'drive';
    this.model.visible = !this.hideBody && !driving;
    if (driving) this.far.visible = false;
    else if (!this.warm) this.far.visible = this.level === 1 || (!this.skinned && this.level === 0);
    const tagOn = !this.firstPerson && !this.hideHead && !this.hideBody && !this.hideTag && level < 2;
    this.tag.place(0, state.mode === 'drive' ? 0.7 : this.height, 0, dist, tagOn, _camQ);
  }

  /** First person, on foot: see hangFromEye(). */
  private hang(motion: MotionLayer, eye: number, off: number) {
    if (!this.neck || off > 0.4 || eye < 0.4 || eye > 2) return; // (another camera)
    this.object.updateMatrixWorld(true);
    _neck.setFromMatrixPosition(this.neck.matrixWorld).sub(this.object.position);
    hangFromEye(this.model, _neck, eye, Math.min(1, motion.squat + motion.crouch / 0.1));
  }

  /**
   * Pin clip `anim` at `time` seconds (wrapped for loops), fully weighted, the others off: a pose that is a pure
   * function of the caller's clock. Call after update() (which places and turns the avatar).
   */
  pose(anim: AvatarAnim, time: number) {
    const pl = this.player;
    if (!pl || !pl.get(anim)) return;
    this.anim = anim;
    this.clip = anim;
    for (const c of pl.clips.values()) {
      c.weight = c.name === anim ? 1 : 0;
      if (c.name === anim) { c.time = 0; c.advance(time); }
    }
    if (this.level === 0) pl.update(0);
  }

  /** a bone of the skinned rig by name (e.g. 'hand_R', for a held prop), once the model is loaded */
  bone(name: string): THREE.Bone | null {
    let found: THREE.Bone | null = null;
    this.skinned?.skeleton.bones.forEach((b) => { if (b.name === name) found = b; });
    return found;
  }

  private play(name: AvatarAnim) {
    const prev = this.player?.get(this.clip);
    const next = this.player?.get(name);
    this.fade = FADES[`${this.anim}>${name}`] ?? FADE;
    if (next && prev && ((this.anim === 'walk' && name === 'run') || (this.anim === 'run' && name === 'walk'))) {
      // keep the stride: the legs pass at the same moment in both cycles
      const p = prev.phase + (name === 'run' ? RUN_PASS - WALK_PASS : WALK_PASS - RUN_PASS);
      next.phase = p - Math.floor(p);
    } else if (next && name !== 'idle' && (next.weight === 0 || name === 'jump')) {
      // a start steps off from the legs passing (no foot slides forward into the first stride); the idle keeps its
      // own clock (every avatar's breath out of step)
      next.phase = name === 'walk' ? WALK_PASS : name === 'run' ? RUN_PASS : 0;
    }
    this.anim = name;
    this.clip = name;
  }

  private setLevel(level: 0 | 1 | 2, force = false) {
    if (level === this.level && !this.warm && !force) return;
    this.level = level;
    const root = this.skinned?.parent ?? null;
    if (this.warm) {
      if (root) root.visible = true;
      this.far.visible = true;
      this.object.visible = true;
      return;
    }
    this.object.visible = level < 2;
    if (root) root.visible = level === 0;
    this.far.visible = level === 1 || (!this.skinned && level === 0);
  }

  private readonly onWarmup = (e: Event) => {
    const phase = (e as CustomEvent<{ phase?: string }>).detail?.phase;
    this.warm = phase === 'begin';
    if (this.warm) {
      this.setLevel(0);
      this.tag.mesh.visible = true;
    } else {
      this.setLevel(0, true);
    }
  };

  /** what the feet are doing, for the sound of the steps (src/audio/world.ts): the gait playing, or null */
  get gait(): 'walk' | 'run' | 'turn' | null {
    if (!this.player || this.level !== 0) return null;
    if (this.clip === 'walk' || this.clip === 'run') return this.clip;
    return this.clip === 'idle' && (this.player.get('turn')?.weight ?? 0) > 0.4 ? 'turn' : null;
  }
  /** and where in its cycle it is, 0..1 */
  get gaitPhase(): number { const g = this.gait; return g ? this.player!.get(g)!.phase : 0; }

  /** Model-space height of the head top (m), for tags and cameras. */
  get height() { return 1.8 * this.tall; }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    live.delete(this);
    removeEventListener('cmusim:warmup', this.onWarmup);
    this.material.dispose();
    this.wear?.dispose();
    this.tag.dispose();
    this.object.removeFromParent();
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'avatar' } }));
  }
}
