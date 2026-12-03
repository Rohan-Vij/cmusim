import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { onQuality } from '../landscape/util';
import { finalizeMaterial } from '../render/materials';
import { ClipPlayer } from './clips';
import { farGeometry, farMaterial } from './lod';
import { NameTag } from './nameTag';
import type { PlayerState } from '../player/state';
import type { AvatarInstance } from './types';


/**
 * Player avatars: the CMU student (public/models/characters/student.glb, built by
 * blender/characters/src/build_student.py), one skinned mesh + one material, cloned per player.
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
 * - LOD: skinned within LOD_NEAR (60 m), a rigid ~150-tri figure (src/avatar/lod.ts) to CULL (200 m), nothing
 *   beyond. Clips only play for the skinned level.
 * - Costumes: `costume` = 's<skin>h<hair>' (indices into SKIN_TONES / HAIR_COLOURS), else picked from the name.
 *   Skin and hair are recoloured in the vertex shader (per-avatar uniforms, one shared program).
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
/** default colours baked into the glb (linear, as vertex colours are stored); the shader swaps these */
const SKIN_KEY = new THREE.Color('#c8946e');
const HAIR_KEY = new THREE.Color('#3a271b');
export const SKIN_TONES = ['#f2cdb0', '#e3b08c', '#c8946e', '#a66e48', '#7b4c30', '#55331f'];
export const HAIR_COLOURS = ['#3a271b', '#16110e', '#6b4428', '#b08a52', '#7a3519', '#2c2c30'];

export type { AvatarInstance };

interface Template {
  scene: THREE.Object3D;
  clips: Map<string, THREE.AnimationClip>;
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
    scene.traverse((o) => {
      const m = o as THREE.SkinnedMesh;
      if (!m.isSkinnedMesh) return;
      addTint(m.geometry);
      // generous fixed bounds (arms up, jump): never recomputed per pose
      m.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.95, 0), 1.35);
      m.geometry.boundingBox = new THREE.Box3(new THREE.Vector3(-1, -0.4, -1), new THREE.Vector3(1, 2.3, 1));
    });
    const clips = new Map(gltf.animations.map((c) => [c.name, c]));
    template = { scene, clips };
    performance.measure?.('cm:avatar', { start: t0, end: performance.now() });
    for (const a of live) a.build();
    if (live.size) dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'avatar' } }));
    return template;
  });
  return loading.then(() => undefined);
}

export function isAvatarLoaded() { return template !== null; }

/** Create an avatar. Synchronous: before preloadAvatar() resolves it is an empty group that fills in. */
export function createAvatar(opts: { name?: string; costume?: string; camera?: THREE.Camera } = {}): AvatarInstance & Avatar {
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

/** 's<skin>h<hair>' for a name (stable), or random when the name is empty. */
export function costumeFor(seed: string): string {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) h = Math.imul(h ^ seed.charCodeAt(i), 16777619);
  if (!seed) h = (Math.random() * 0xffffffff) >>> 0;
  h >>>= 0;
  return `s${h % SKIN_TONES.length}h${(h >>> 8) % HAIR_COLOURS.length}`;
}

export function parseCostume(c: string | undefined): { skin: number; hair: number } | null {
  const m = /^s(\d+)h(\d+)$/.exec(c ?? '');
  if (!m) return null;
  return { skin: Math.min(Number(m[1]), SKIN_TONES.length - 1), hair: Math.min(Number(m[2]), HAIR_COLOURS.length - 1) };
}

/** Per-vertex tint class from the baked colours: 1 = skin, 2 = hair, 0 = clothes (fixed colours). */
function addTint(g: THREE.BufferGeometry) {
  const col = g.getAttribute('color');
  if (!col) return;
  const n = col.count;
  const tint = new Float32Array(n);
  const near = (i: number, c: THREE.Color) => Math.abs(col.getX(i) - c.r) + Math.abs(col.getY(i) - c.g) + Math.abs(col.getZ(i) - c.b) < 0.02;
  for (let i = 0; i < n; i++) tint[i] = near(i, SKIN_KEY) ? 1 : near(i, HAIR_KEY) ? 2 : 0;
  g.setAttribute('cmTint', new THREE.BufferAttribute(tint, 1));
}

/** Shared onBeforeCompile (same source for every avatar = one program): skin / hair recolour. */
function tintShader(this: THREE.Material, shader: THREE.WebGLProgramParametersWithUniforms) {
  shader.uniforms.uAvSkin = this.userData.avSkin;
  shader.uniforms.uAvHair = this.userData.avHair;
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nattribute float cmTint;\nuniform vec3 uAvSkin;\nuniform vec3 uAvHair;')
    .replace('#include <color_vertex>', '#include <color_vertex>\n#ifdef USE_COLOR\nif ( cmTint > 0.5 ) vColor.rgb = cmTint > 1.5 ? uAvHair : uAvSkin;\n#endif');
}

function avatarMaterial(skin: THREE.Color, hair: THREE.Color): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, metalness: 0 });
  m.name = 'Avatar';
  m.userData.avSkin = { value: skin };
  m.userData.avHair = { value: hair };
  m.onBeforeCompile = tintShader;
  return finalizeMaterial(m, 'hard');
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
  private material: THREE.MeshStandardMaterial | null = null;
  private player: ClipPlayer | null = null;
  private head: THREE.Bone | null = null;
  private camera: THREE.Camera | null;
  private skin = new THREE.Color();
  private hair = new THREE.Color();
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

  constructor(opts: { name?: string; costume?: string; camera?: THREE.Camera }) {
    this.camera = opts.camera ?? null;
    this.object.name = 'avatar';
    this.object.userData.dynamic = true; // C5
    this.model.name = 'avatar:model';
    this.object.add(this.model);
    this.far = new THREE.Mesh(farGeometry(), farMaterial());
    this.far.name = 'avatar:far';
    this.far.castShadow = false;
    this.far.userData.collider = false;
    this.far.visible = false;
    this.model.add(this.far);
    this.tag = new NameTag(opts.name ?? '');
    this.object.add(this.tag.mesh);
    this.setCostume(opts.costume ?? costumeFor(opts.name ?? ''));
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
    this.material = avatarMaterial(this.skin, this.hair);
    root.traverse((o) => {
      const m = o as THREE.SkinnedMesh;
      if (m.isSkinnedMesh) {
        this.skinned = m;
        m.material = this.material!;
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

  /** 's<skin>h<hair>' (see SKIN_TONES / HAIR_COLOURS); unknown strings keep the current look */
  setCostume(costume: string) {
    const c = parseCostume(costume);
    if (!c) return;
    this.skin.set(SKIN_TONES[c.skin]);
    this.hair.set(HAIR_COLOURS[c.hair]);
  }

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
    this.material?.dispose();
    this.tag.dispose();
    this.object.removeFromParent();
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'avatar' } }));
  }
}
