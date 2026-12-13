import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { onQuality } from '../landscape/util';
import { finalizeMaterial } from '../render/materials';
import { ClipPlayer } from './clips';
import {
  DEFAULT_COSTUME, SLOT_COUNT, costumeForSeed, costumeParts, decodeCostume, encodeCostume, slotColours, tartanOf, turbanOf,
  type Costume, type Tartan,
} from './costume';
import { farGeometry } from './lod';
import { NameTag } from './nameTag';
import type { PlayerState } from '../player/state';
import type { AvatarInstance } from './types';


/**
 * Player avatars: the CMU student (public/models/characters/student.glb, built by
 * blender/characters/src/build_student.py), one skinned mesh + one material per player, one shared program.
 *
 *   await preloadAvatar();                         // once, before the loader warm-up
 *   const a = createAvatar({ name, costume });     // sync; an avatar created before the load fills in later
 *   scene.add(a.object); … a.update(state, '', dt) // '' = pick the clip from the state (animFor)
 *
 * - Clips: idle, walk (authored at 1.5 m/s), run (4.5 m/s), jump (once), fall, swing, drive, spray (spray-painting a
 *   low surface in front, a 1.6 s loop of two sweeps; the Fence's can and the cinematic painter). ClipPlayer cross-fades
 *   (0.18 s; src/avatar/clips.ts) and scales walk / run playback to the ground speed; walk ↔ run keep the stride phase.
 *   pose(anim, time) pins a clip at a time (no fade): scripted, time-driven playback (the cinematic).
 * - Facing: the movement direction while moving (else the last facing); `faceHeading` (first person) follows
 *   state.heading. Fly mode leans into the flight.
 * - LOD: skinned within LOD_NEAR (60 m), a rigid ~260-tri figure in the costume colours (src/avatar/lod.ts) to CULL (200 m), nothing
 *   beyond. Clips only play for the skinned level.
 * - Costumes (src/avatar/costume.ts): `costume` is the costume string (skin, hair style and colour, top, bottoms, shoes,
 *   hat, glasses), else one picked from the name. The glb holds every costume part in one skinned mesh with shared
 *   vertex buffers; an avatar draws one index buffer of just its parts (cached per combination), so it is still one
 *   draw + one shadow draw. Colours: every vertex has a slot (cmTint.x: skin, hair, top, accent, bottoms, shoes,
 *   hat) and a shade (cmTint.y); the vertex shader paints slot colour * shade from per-avatar uniforms. The kilt's
 *   slot is the tartan: the fragment shader weaves the costume's sett (uTt*) at (cmTint.y, cmTint.z) = (u, v) m.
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
const WALK_SPEED = 1.5, RUN_SPEED = 4.5, RUN_FROM = 3.6; // clips' authored speeds; the player walks 2.6 and runs 8 m/s
const FADE = 0.18;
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

let template: Template | null = null;
let loading: Promise<Template> | null = null;
let defaultCamera: THREE.Camera | null = null;
const live = new Set<Avatar>();
let shadowDist = SHADOW_DIST.high;
let qualityHooked = false;

/** The camera that LOD, culling and tag sizing measure from (set once; createAvatar({camera}) overrides). */
export function setAvatarCamera(camera: THREE.Camera) { defaultCamera = camera; }

/** Load the glb once (cached). Resolves when createAvatar() returns a fully built avatar. */
export function preloadAvatar(url = AVATAR_URL): Promise<void> {
  loading ??= new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url).then((gltf) => {
    const t0 = performance.now();
    const scene = gltf.scene;
    let base: THREE.BufferGeometry | null = null;
    let parts = new Map<string, number[]>();
    scene.traverse((o) => {
      const m = o as THREE.SkinnedMesh;
      if (!m.isSkinnedMesh || base) return;
      parts = splitParts(m.geometry, String(m.userData.cm_parts ?? 'body').split(','));
      base = m.geometry;
      fixedBounds(base);
    });
    if (!base) throw new Error('avatar: no skinned mesh in ' + url);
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

/** Per-avatar shader inputs: slot colours and the tartan (the same uniform objects every compile picks up). */
interface AvatarUniforms {
  uAvCol: { value: THREE.Color[] };
  uTtCol: { value: THREE.Color[] };
  uTtEdge: { value: THREE.Vector4[] };
  /** x: half sett (threads), y: threads per metre, z: stripes */
  uTt: { value: THREE.Vector4 };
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
const TINT_FRAG_PARS = /* glsl */ `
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
    .replace('#include <common>', `#include <common>${TINT_FRAG_PARS}`)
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
  private player: ClipPlayer | null = null;
  private head: THREE.Bone | null = null;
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
  private faced = false;
  private airTime = 0;
  private lean = 0;
  private warm = false;
  private level: 0 | 1 | 2 = 0;
  private disposed = false;

  constructor(opts: AvatarOptions) {
    this.camera = opts.camera ?? null;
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
    });
    this.applyShadow();
    this.model.add(root);
    this.player = new ClipPlayer(root, template.clips.values(), new Set(['jump']));
    const first = this.player.get(this.anim);
    if (first) first.weight = 1;
    this.player.update(0);
  }

  private applyShadow() {
    if (this.skinned) this.skinned.userData.shadowMaxDist = shadowDist;
  }

  /** Turn to the state's heading on the next update (after a teleport). */
  faceHeading() { this.faced = false; }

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
    if (this.skinned && template) this.skinned.geometry = geometryFor(template, costumeParts(c));
    this.far.geometry = farGeometry(turbanOf(c) ?? 'hair'); // a turban has its own far silhouette (same program)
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
    let target = this.yaw;
    if (this.firstPerson) target = state.heading + Math.PI;
    else if (hs > 0.3) target = Math.atan2(vx, vz);
    const turn = Math.atan2(Math.sin(target - this.yaw), Math.cos(target - this.yaw));
    this.yaw += this.firstPerson ? turn : turn * Math.min(1, dt * 10);
    // lean into flight
    const leanTarget = state.mode === 'fly' ? Math.min(1.1, hs * 0.035) : 0;
    this.lean += (leanTarget - this.lean) * Math.min(1, dt * 4);
    this.model.rotation.set(this.lean, this.yaw, 0, 'YXZ');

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
      // cross-fade: the current clip rises, the others fall, at 1 / FADE per second
      const k = Math.min(1, dt / FADE);
      for (const c of pl.clips.values()) {
        c.weight = c.name === this.anim ? Math.min(1, c.weight + k) : Math.max(0, c.weight - k);
      }
      if (this.level === 0) {
        const sp = Math.max(state.speed, hs);
        const walk = pl.get('walk'), run = pl.get('run');
        if (walk) walk.timeScale = THREE.MathUtils.clamp(sp / WALK_SPEED, 0.5, 2.4);
        if (run) run.timeScale = THREE.MathUtils.clamp(sp / RUN_SPEED, 0.6, 2.0);
        // a stride clock someone else runs (the race's pushers): walk and run pinned to its phase
        const st = this.stride;
        if (st != null && walk) { walk.timeScale = 0; walk.phase = st; }
        if (st != null && run) { run.timeScale = 0; run.phase = st; }
        pl.update(dt);
        this.head?.scale.setScalar(this.firstPerson || this.hideHead ? 0.0001 : 1);
      }
    }

    // driving: the driver lies inside the buggy's shell (the buggy draws the helmet); only the name tag shows
    const driving = state.mode === 'drive';
    this.model.visible = !this.hideBody && !driving;
    if (driving) this.far.visible = false;
    else if (!this.warm) this.far.visible = this.level === 1 || (!this.skinned && this.level === 0);
    const tagOn = !this.firstPerson && !this.hideHead && !this.hideBody && !this.hideTag && level < 2;
    this.tag.place(0, state.mode === 'drive' ? 0.7 : 1.8, 0, dist, tagOn, _camQ);
  }

  /**
   * Pin clip `anim` at `time` seconds (wrapped for loops), fully weighted, the others off: a pose that is a pure
   * function of the caller's clock. Call after update() (which places and turns the avatar).
   */
  pose(anim: AvatarAnim, time: number) {
    const pl = this.player;
    if (!pl || !pl.get(anim)) return;
    this.anim = anim;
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
    const prev = this.player?.get(this.anim);
    const next = this.player?.get(name);
    if (next && prev && ((this.anim === 'walk' && name === 'run') || (this.anim === 'run' && name === 'walk'))) {
      next.phase = prev.phase; // keep the stride phase
    } else if (next && (next.weight === 0 || name === 'jump')) {
      next.time = 0;
    }
    this.anim = name;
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

  /** Model-space height of the head top (m), for tags and cameras. */
  get height() { return 1.8; }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    live.delete(this);
    removeEventListener('cmusim:warmup', this.onWarmup);
    this.material.dispose();
    this.tag.dispose();
    this.object.removeFromParent();
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'avatar' } }));
  }
}
