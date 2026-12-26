import * as THREE from 'three';
import { env } from '../../env';
import { onQuality } from '../../landscape/util';
import { finalizeMaterial } from '../../render/materials';
import { SHADOW_PROXY_LAYER } from '../../render/shadowPolicy';
import { ACTIVITIES, type Activity, type AddWalker, type PeopleState } from '../types';
import { loadPeople, type ClipInfo, type PeopleData } from './data';
import { climateOf, person, SLOT, turned, type Climate, type Person } from './look';
import { gaitFor, overlayOf, PIVOT, seatedClip, standingClip, stay, strideFor } from './motion';
import {
  FRAG_COLOR, FRAG_GLOW, FRAG_METAL, FRAG_PARS, FRAG_ROUGH, LOOK_W, oneShadowSample, POSE_VERT, POSE_W, poseBones, poseFrag, STATE_W, VERTEX_BEGIN, VERTEX_END,
  VERTEX_NORMAL, vertexPars,
} from './shaders';

/**
 * PeopleRenderer draws a PeopleState (src/npc/types.ts): several hundred different, animated people in at most six
 * draws (four levels of detail, whoever is changing between two, and one shadow caster) and one tiny pose pass.
 *
 *   const r = await PeopleRenderer.create({ state, camera, renderer });
 *   scene.add(r.group);  … r.update(dt);          // once per frame, before the scene renders
 *   … r.contacts(contactBodies.add)               // blobs under the people near the camera
 *
 * - One vertex pool, one program. A person at a level of detail is a block of triangle indices holding just their parts,
 *   each index carrying their row number, so different clothes never cost a draw. Blocks are written when somebody
 *   changes level or props, not per frame.
 * - Posing is on the GPU (shaders.ts POSE): the CPU keeps two texels of a clip track per person and writes them only
 *   when something changes; a person walking at a steady speed costs one position a frame.
 * - Levels change by height on the screen with hysteresis and a dither over FADE_S, never twice at once for one person.
 * - Levels beyond the first use a cheaper material (no cloth detail, one shadow sample). Near is drawn first, all before
 *   the rest of the scene, so what people hide is not shaded.
 * - Shadows: the level 1 parts of people within LEVELS.shadow, near cascade only, on the shadow proxy layer.
 *
 * Seats: a seated person's x, z is the middle of the seat and y the ground (PeopleState.seat gives its height, else SEAT).
 * The clips stand SIT_FRONT ahead of that origin at their standing end; when the simulation moves the origin by as much
 * as somebody sits down or has got up, `shift` takes the jump out of the picture.
 */
export const SIT_S = 1.6, SIT_FRONT = 0.36;
/** what there are clips for (Rocketbox motion); somebody told to do anything else just stands, walks or sits */
export const SUPPORTED_ACTIVITIES: readonly Activity[] = ['walk', 'jog', 'stand', 'talk', 'phone', 'sit', 'eat', 'wave', 'umbrella'];
export interface PeopleRendererOptions {
  state: PeopleState;
  camera: THREE.PerspectiveCamera;
  /** default: the app's (window.cmusim.renderer) */
  renderer?: THREE.WebGLRenderer;
  /** who people look at and wave to; default: the camera when it is at head height */
  player?: () => { x: number; y: number; z: number } | null;
  /** the weather to dress for; default: src/env.ts */
  climate?: () => Climate;
}

/** distances (m) where each level ends, for a picture 1080 pixels high and a 62 degree lens (a person 14 m off is then
 * 112 pixels tall): what counts is a figure's height on the screen, see `zoom` (nobody may be seen beyond the simulation's `show`, 230 m: it fills the map out
 * there), people at level 0 at most, shadow reach */
const LEVELS: Record<string, { near: number; mid: number; far: number; cull: number; close: number; shadow: number }> = {
  low: { near: 7, mid: 24, far: 60, cull: 170, close: 10, shadow: 0 },
  medium: { near: 9, mid: 34, far: 80, cull: 220, close: 24, shadow: 25 },
  high: { near: 14, mid: 48, far: 110, cull: 220, close: 40, shadow: 35 },
  ultra: { near: 24, mid: 65, far: 150, cull: 220, close: 48, shadow: 50 },
};
const FADE_S = 0.35;
const same = (a: readonly string[], b: readonly string[]) => a.length === b.length && a.every((x, i) => x === b[i]);
/** beyond LAZY m a person's clothes and clips are looked at every 4th frame; place and level of detail every frame */
const LAZY = 25;
/** beyond LIMB m only their place is brought up to date in between; with nobody closer everything rests in between (update) */
const LIMB = 60;
const GONE = 4;
/** triangles a block unit holds, per level: blocks are whole units */
const UNIT = [512, 128, 64, 32];
const FADE_UNIT = 64, FADE_UNITS = 4096;
const REBASE = 2048; // seconds: the shader clock starts over, so floats keep their millisecond

/** Index memory of one level: units handed out first fit, contiguous per person. */
class Blocks {
  readonly attr: THREE.BufferAttribute;
  readonly geometry = new THREE.BufferGeometry();
  private readonly used: Uint8Array;
  top = 0;
  tris = 0;
  constructor(units: number, readonly unit: number) {
    this.used = new Uint8Array(units);
    this.attr = new THREE.BufferAttribute(new Uint32Array(units * unit * 3), 1);
    this.attr.setUsage(THREE.DynamicDrawUsage);
    this.geometry.setIndex(this.attr);
    this.geometry.setDrawRange(0, 0);
    this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  }
  alloc(tris: number): number {
    const n = Math.ceil(tris / this.unit);
    let run = 0;
    for (let i = 0; i < this.used.length; i++) {
      run = this.used[i] ? 0 : run + 1;
      if (run === n) {
        const at = i - n + 1;
        this.used.fill(1, at, i + 1);
        if (i + 1 > this.top) { this.top = i + 1; this.range(); }
        return at;
      }
    }
    return -1;
  }
  free(at: number, tris: number) {
    const n = Math.ceil(tris / this.unit), s = this.unit * 3;
    this.used.fill(0, at, at + n);
    (this.attr.array as Uint32Array).fill(0, at * s, (at + n) * s);
    this.dirty(at * s, n * s);
    this.tris -= tris;
    let top = this.top;
    while (top > 0 && !this.used[top - 1]) top--;
    if (top !== this.top) { this.top = top; this.range(); }
  }
  dirty(start: number, count: number) { this.attr.addUpdateRange(start, count); this.attr.needsUpdate = true; }
  private range() { this.geometry.setDrawRange(0, this.top * this.unit * 3); }
}

/** what a person is doing, per row */
class Row {
  uid = -1;
  live = false;
  who: Person | null = null;
  parts: string[] = [];
  far: string[] = [];
  act: Activity | '' = '';
  posture: 'stand' | 'sit' = 'stand';
  base: ClipInfo | null = null;
  over: ClipInfo | null = null;
  /** time the base clip may change next, and the end of a one-shot */
  busy = 0;
  next = 0;
  /** a clip to go to when the one-shot ends */
  shot = false;
  rate = 0;
  level = GONE;
  fading = 0;
  /** the weather they dressed for, and the activity their hands and shoulders are laden for */
  wear: Climate | null = null;
  laden = -1;
  /** until when things put away and taken out are in the fading draw (0: none), and all they have on after that */
  swap = 0;
  readonly swapAt = [-1, -1];
  readonly swapN = [0, 0];
  nextParts: string[] = [];
  nextFar: string[] = [];
  look0 = 0; look1 = 0; want0 = 0; want1 = 0;
  waveUntil = 0; waveNext = 0;
  wheel = 0;
  readonly at = [-1, -1, -1, -1];
  readonly n = [0, 0, 0, 0];
  shAt = -1; shN = 0;
  /** copies in the fading draw: the level left and the one entered */
  readonly fadeLevel = [-1, -1];
  readonly fadeAt = [-1, -1];
  readonly fadeN = [0, 0];
  /** the activity and time since the last full look (update) */
  seen = -1;
  idle = 0;
  /** getting up: the origin has yet to move from the seat to the feet */
  rising = false;
  /** the origin just jumped by about SIT_FRONT */
  jumped = false;
  /** metres along the heading that fade out with the last clip */
  shift = 0;
  x = 0; z = 0; h = NaN;
  /** how fast the feet have to go for what the body does (m/s): on, aside, or round on the spot */
  go = 0; steps = false;
  /** the share of the stride taken away (motion.ts strideFor) */
  less = 0;
  /** the ground they are drawn on: eased over a step's riser (place) */
  y = NaN;
}

export class PeopleRenderer {
  readonly group = new THREE.Group();
  private readonly state: PeopleState;
  private readonly rows: Row[] = [];
  private readonly people: number;
  private readonly byUid = new Map<number, number>();
  private readonly slotOf: Int32Array;
  private readonly root: Float32Array;
  private readonly st: Float32Array;
  private readonly rootTex: THREE.DataTexture;
  private readonly stTex: THREE.DataTexture;
  private readonly lookTex: THREE.DataTexture;
  private readonly pose: THREE.WebGLRenderTarget;
  private readonly poseScene = new THREE.Scene();
  private readonly poseCam = new THREE.Camera();
  private readonly poseMat: THREE.ShaderMaterial;
  private readonly levels: Blocks[];
  private readonly shade: Blocks;
  private readonly fades = new Blocks(FADE_UNITS, FADE_UNIT);
  private readonly meshes: THREE.Mesh[] = [];
  private readonly caster: THREE.Mesh;
  private readonly fader: THREE.Mesh;
  /** a capsule round everybody who is on the move, for the mask of moving things (group.userData.maskProxy, ARCHITECTURE.md C5) */
  private readonly movers: THREE.InstancedMesh;
  /** level 0 and, cheaper, the others: no cloth detail, one shadow sample */
  private readonly material: THREE.MeshStandardMaterial;
  private readonly farMaterial: THREE.MeshStandardMaterial;
  private readonly fadeMaterial: THREE.MeshStandardMaterial;
  private readonly depth: THREE.MeshDepthMaterial;
  private readonly uT = { value: 0 };
  private q = LEVELS.high;
  private t = 1;
  private frame = 0;
  /** what newcomers dress for: follows the weather when it has really turned */
  private climate: Climate;
  private climateAt = 0;
  private rootTop = 0;
  /** people drawn in the last frame */
  private drawn = 0;
  /** frames and seconds since the last update, distance (as seen) of the nearest person drawn then */
  private rest = 0; private owed = 0; private nearest = 0;
  private close = 0;
  private builds = 0;
  private arrivals = 0;
  private cpu = 0;
  private readonly look = new THREE.Vector3();

  /** the pose program is compiled: until then `update` works everything out but the poses, which are not drawn yet */
  ready: Promise<unknown> = Promise.resolve();
  /** everybody but the closest: compiled and shown before the fine detail, the shadow and the fade between levels */
  get first(): readonly THREE.Object3D[] { return this.meshes.slice(1); }
  /** false while only `first` can be drawn: nobody is at level 0 then, and changes are made at once */
  whole = true;
  private posing = false;

  static async create(o: PeopleRendererOptions): Promise<PeopleRenderer> {
    const data = await loadPeople();
    const renderer = o.renderer ?? (window as unknown as { cmusim?: { renderer?: THREE.WebGLRenderer } }).cmusim?.renderer;
    if (!renderer) throw new Error('people: no renderer');
    if (!renderer.extensions.has('EXT_color_buffer_float')) throw new Error('people: no float render targets here');
    const p = new PeopleRenderer(data, renderer, o);
    // the pose program in the background, for its own target: the first update would wait for it otherwise
    const prev = renderer.getRenderTarget();
    renderer.setRenderTarget(p.pose);
    p.ready = renderer.compileAsync(p.poseScene, p.poseCam).then(() => { p.posing = true; });
    renderer.setRenderTarget(prev);
    return p;
  }

  private constructor(private readonly data: PeopleData, private readonly renderer: THREE.WebGLRenderer, private readonly o: PeopleRendererOptions) {
    this.state = o.state;
    this.people = o.state.capacity + 1; // (row 0 stays empty: arrive)
    const n = this.people;
    for (let i = 0; i < n; i++) this.rows.push(new Row());
    this.slotOf = new Int32Array(this.people).fill(-1);
    const rh = Math.ceil(n / 32);
    this.root = new Float32Array(32 * rh * 4);
    this.st = new Float32Array(STATE_W * n * 4);
    const tex = (a: Float32Array, w: number, h: number, name: string) => {
      const t = new THREE.DataTexture(a, w, h, THREE.RGBAFormat, THREE.FloatType);
      t.internalFormat = 'RGBA32F'; t.name = name; t.needsUpdate = true;
      return t;
    };
    this.rootTex = tex(this.root, 32, rh, 'npc-people-root');
    this.stTex = tex(this.st, STATE_W, n, 'npc-people-state');
    this.lookTex = tex(new Float32Array(LOOK_W * n * 4), LOOK_W, n, 'npc-people-look');
    this.pose = new THREE.WebGLRenderTarget(POSE_W, n, { type: THREE.FloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, generateMipmaps: false });
    this.pose.texture.name = 'npc-people-pose';
    this.poseMat = new THREE.ShaderMaterial({
      name: 'npc-people-pose', vertexShader: POSE_VERT, fragmentShader: poseFrag(data.meta), depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false,
      uniforms: { tClip: { value: data.clipTex }, tRoot: { value: this.rootTex }, tState: { value: this.stTex }, tLook: { value: this.lookTex }, uT: this.uT, ...poseBones(data.meta) },
    });
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    const pm = new THREE.Mesh(tri, this.poseMat);
    pm.frustumCulled = false;
    this.poseScene.add(pm);
    this.poseScene.matrixWorldAutoUpdate = false;

    // ---- the crowd's one material
    const uniforms = { tVerts: { value: data.vertexTex }, tPose: { value: this.pose.texture }, tLook: { value: this.lookTex } };
    const patch = (vs: string, shadow: boolean) => vs
      .replace('#include <common>', `#include <common>\n${vertexPars(data.meta, shadow)}`)
      .replace('#include <beginnormal_vertex>', shadow ? '' : VERTEX_NORMAL)
      .replace('#include <begin_vertex>', shadow ? VERTEX_NORMAL + VERTEX_BEGIN : VERTEX_BEGIN)
      .replace('#include <color_vertex>', '')
      .replace(/\}\s*$/, `${VERTEX_END}\n}`);
    const make = (far: boolean, fade = false) => {
      const m = new THREE.MeshStandardMaterial({ roughness: 0.9, metalness: 0 });
      m.name = far ? 'NpcPeopleFar' : fade ? 'NpcPeopleFade' : 'NpcPeople';
      const defs = `#undef FLAT_SHADED\n${far ? '#define NPC_FAR\n' : ''}${fade ? '#define NPC_FADE\n' : ''}`;
      m.onBeforeCompile = (s) => {
        Object.assign(s.uniforms, uniforms);
        // three takes a geometry without a normal attribute for a flat-shaded one
        s.vertexShader = `${defs}${patch(s.vertexShader, false)}`;
        s.fragmentShader = `${defs}${s.fragmentShader}`
          .replace('#include <common>', `#include <common>\n${FRAG_PARS}`)
          .replace('#include <color_fragment>', FRAG_COLOR)
          .replace('#include <roughnessmap_fragment>', FRAG_ROUGH)
          .replace('#include <metalnessmap_fragment>', FRAG_METAL)
          .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${FRAG_GLOW}`)
          .replace('#include <shadowmap_pars_fragment>', far ? oneShadowSample(THREE.ShaderChunk.shadowmap_pars_fragment) : '#include <shadowmap_pars_fragment>');
      };
      m.customProgramCacheKey = () => (far ? 'npc-people-far' : fade ? 'npc-people-fade' : 'npc-people');
      return finalizeMaterial(m, 'emissive'); // no surface noise of its own (it would swim over a moving body); weather applies
    };
    this.material = make(false);
    this.farMaterial = make(true);
    this.fadeMaterial = make(false, true);
    this.depth = new THREE.MeshDepthMaterial();
    this.depth.name = 'npc-people-depth';
    this.depth.onBeforeCompile = (s) => { Object.assign(s.uniforms, uniforms); s.vertexShader = patch(s.vertexShader, true); };
    this.depth.customProgramCacheKey = () => 'npc-people-depth';

    // ---- index memory: enough for the busiest preset
    this.levels = [new Blocks(48 * 16, UNIT[0]), new Blocks(Math.min(n, 190) * 18, UNIT[1]), new Blocks(n * 10, UNIT[2]), new Blocks(n * 6, UNIT[3])];
    this.shade = new Blocks(90 * 18, UNIT[1]);
    this.group.name = 'npc:people';
    this.group.userData.dynamic = true;
    this.group.userData.collider = false;
    this.levels.forEach((b, i) => {
      const m = new THREE.Mesh(b.geometry, i ? this.farMaterial : this.material);
      m.renderOrder = i - 4; // near to far and before the scene: what they hide is never shaded
      m.name = `npc:people:${i}`;
      this.meshes.push(m);
    });
    this.caster = new THREE.Mesh(this.shade.geometry, this.material);
    this.caster.name = 'npc:people:shadow';
    this.caster.layers.set(SHADOW_PROXY_LAYER);
    this.caster.customDepthMaterial = this.depth;
    this.caster.castShadow = true;
    this.caster.userData.shadowCascade = 'near';
    this.fader = new THREE.Mesh(this.fades.geometry, this.fadeMaterial);
    this.fader.name = 'npc:people:fade';
    for (const m of [...this.meshes, this.caster, this.fader]) {
      m.frustumCulled = m === this.caster; // (the shadow policy's cascade test hangs on it; the bounds are infinite)
      m.receiveShadow = m !== this.caster;
      m.userData.collider = false;
      m.userData.dynamic = true;
      m.matrixAutoUpdate = false;
      m.visible = false;
      this.group.add(m);
    }
    // 2 m tall, 0.5 m to each side: a stride, a swinging arm and a bag stay inside
    const capsule = new THREE.CapsuleGeometry(0.5, 1.0, 1, 6);
    capsule.translate(0, 0.98, 0);
    this.movers = new THREE.InstancedMesh(capsule, new THREE.MeshBasicMaterial(), n);
    this.movers.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.movers.name = 'npc:people:mask';
    this.movers.frustumCulled = false;
    this.movers.count = 0;
    const m4 = this.movers.instanceMatrix.array;
    for (let i = 0; i < n; i++) m4[i * 16] = m4[i * 16 + 5] = m4[i * 16 + 10] = m4[i * 16 + 15] = 1;
    this.group.userData.maskProxy = this.movers;
    this.climate = this.readClimate();
    onQuality((q) => { this.q = LEVELS[q] ?? LEVELS.high; });
  }

  private readClimate(): Climate { return this.o.climate ? this.o.climate() : climateOf(env); }

  // ---------------------------------------------------------------------------------------------- per frame
  update(dt: number) {
    const t0 = performance.now();
    const s = this.state;
    // nobody within LIMB m: a walker moves less than half a pixel a frame there, so everything (places, levels, uploads,
    // the pose pass) is done every 2nd frame, from twice as far (or with nobody in sight) every 3rd
    this.owed += dt;
    const shownYet = this.group.parent !== null; // (before that a few newcomers in every update, so no frame takes them all)
    if (++this.rest < (!shownYet || this.nearest < LIMB ? 1 : this.nearest < 2 * LIMB ? 2 : 3)) { this.cpu += (performance.now() - t0 - this.cpu) * 0.05; return; }
    this.rest = 0;
    dt = this.owed; this.owed = 0;
    this.t += Math.min(dt, 0.25);
    if (this.t > REBASE) this.rebase();
    const t = this.uT.value = this.t;
    this.frame++;
    this.builds = this.arrivals = 0;
    if (t > this.climateAt) { // the weather, now and then
      this.climateAt = t + 3;
      const now = this.readClimate();
      if (turned(this.climate, now)) this.climate = now;
    }
    const cam = this.o.camera, e = cam.matrixWorld.elements;
    const cx = e[12], cy = e[13], cz = e[14];
    // a longer lens or a finer picture shows detail from farther away
    const zoom = Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2) / 0.6 * Math.max(0.6, Math.min(1.5, 1080 / this.renderer.domElement.height));
    const who = this.o.player ? this.o.player() : null;
    const look = this.look;
    if (who) look.set(who.x, who.y, who.z); else look.set(cx, cy, cz);

    // ---- people who left (their slot reused or the count shrank), then everybody
    const count = Math.min(s.count, this.people);
    for (let i = 0; i < count; i++) {
      let r = this.slotOf[i];
      if (r < 0 || this.rows[r].uid !== s.uid[i]) r = this.slotOf[i] = this.byUid.get(s.uid[i]) ?? -1;
      if (r >= 0) this.rows[r].live = true;
    }
    for (let r = 0; r < this.people; r++) {
      const w = this.rows[r];
      if (w.uid >= 0 && !w.live) this.leave(r);
      w.live = false;
    }
    let top = 0, close = 1e9, drawn = 0;
    this.movers.count = 0;
    for (let i = 0; i < count; i++) {
      let r = this.slotOf[i];
      if (r < 0 && this.arrivals++ < (shownYet ? 32 : 10)) r = this.arrive(i); // (the rest next frame)
      if (r < 0) continue;
      const w = this.rows[r];
      const x = s.x[i], y = s.y[i], z = s.z[i];
      if (r >= top) top = r + 1;
      w.idle += dt;
      const known = w.who !== null && w.seen === s.activity[i];
      w.jumped = w.base !== null && Math.abs(x - w.x) + Math.abs(z - w.z) > 0.25;
      if (w.jumped || !(dt > 0) || w.h !== w.h) w.go = s.speed[i];
      else {
        const mx = x - w.x, mz = z - w.z, a = s.heading[i] - w.h, round = Math.abs(a > Math.PI ? a - 2 * Math.PI : a < -Math.PI ? a + 2 * Math.PI : a) * PIVOT;
        w.go += (Math.max(Math.sqrt(mx * mx + mz * mz), round) / dt - w.go) * Math.min(1, dt * 12);
      }
      w.x = x; w.z = z; w.h = s.heading[i];
      const dx = x - cx, dy = y + 0.9 - cy, dz = z - cz;
      const real = Math.sqrt(dx * dx + dy * dy + dz * dz), dist = real * zoom;
      const shown = w.level < GONE || w.fading > 0;
      if (shown) { drawn++; if (dist < close) close = dist; }
      if (known && dist > LAZY && !w.jumped && this.frame + r & 3) {
        if (!shown && real > this.q.cull) continue; // nobody to draw
        if (dist > LIMB && shown && w.shift === 0) { // a few pixels: just where they are
          const o = r * 4, R = this.root;
          if (s.speed[i] > 0.12) {
            const m = this.movers, k = m.count++ * 16 + 12, a = m.instanceMatrix.array;
            a[k] = R[o] = x; a[k + 1] = R[o + 1] += y - w.y; a[k + 2] = R[o + 2] = z;
            w.y = y;
          }
          R[o + 3] = s.heading[i];
          if (w.fading || w.swap) this.level(r, dist, real);
          continue;
        }
        this.place(r, i, dt);
        this.level(r, dist, real);
        continue;
      }
      w.seen = s.activity[i];
      // out of the picture: nobody sees them change (behind the camera, or not drawn at all)
      const hidden = !shownYet || (w.level === GONE && !w.fading) || (dist > this.q.mid && dx * e[8] + dy * e[9] + dz * e[10] > 0);
      this.dress(r, s.activity[i], s.look[i], hidden);
      this.act(r, s.activity[i], s.speed[i], s.since[i], dist, i, w.idle);
      this.place(r, i, dt);
      if (dist < 9) this.notice(r, x, y, z, s.heading[i], dt, s.gaze ? -s.gaze[i] : undefined); else if (w.look0 !== 0 || w.look1 !== 0) this.gaze(r, 0, 0, w.idle);
      w.idle = 0;
      this.level(r, dist, real);
    }
    this.rootTop = top;
    // (nobody in sight, as from high up: nothing to draw, upload or pose; the frame after somebody was, once more)
    this.nearest = close;
    const idle = !drawn && !this.drawn;
    this.drawn = drawn;
    if (!top || (idle && !this.builds)) { for (const m of this.meshes) m.visible = false; this.caster.visible = this.fader.visible = false; return; }
    this.rootTex.needsUpdate = true;
    this.movers.instanceMatrix.needsUpdate = true;
    for (let k = 0; k < 4; k++) this.meshes[k].visible = this.levels[k].top > 0;
    this.caster.visible = this.shade.top > 0;
    this.fader.visible = this.fades.top > 0;
    this.renderPose(top);
    this.cpu += (performance.now() - t0 - this.cpu) * 0.05;
  }

  /** the root in the world: the person's place, their seat's height, and the origin's jumps at a seat taken out */
  private place(r: number, i: number, dt: number) {
    const s = this.state, w = this.rows[r], o = r * 4, h = s.heading[i];
    // a stair's riser is taken in about 0.15 s; a new place at once (unless w.y is close: also NaN)
    const rise = s.y[i] - w.y;
    w.y = Math.abs(rise) < 0.45 && !w.jumped ? w.y + rise * (1 - Math.exp(-dt / 0.05)) : s.y[i];
    let ahead = 0, up = 0;
    if (w.shift !== 0) {
      const S = r * STATE_W * 4, k = Math.max(0, Math.min(1, (this.t - this.st[S + 17]) * this.st[S + 18]));
      if (k >= 1) w.shift = 0; else ahead = w.shift * (1 - k * k * (3 - 2 * k));
    }
    const seat = s.seat ? s.seat[i] : 0;
    if (seat > 0) {
      const down = w.posture === 'sit' || (w.who!.wheelchair && (w.act === 'sit' || w.act === 'eat')), k = Math.max(0, Math.min(1, s.since[i] / SIT_S)), e = k * k * (3 - 2 * k), on = down ? e : 1 - e;
      if (w.who!.wheelchair) ahead += down ? SIT_FRONT + 0.4 * e : SIT_FRONT + 0.4 * (1 - e); // parked in front of the bench
      else up = (seat - this.data.meta.seat) * on;
    }
    this.root[o] = s.x[i] + Math.sin(h) * ahead;
    if (w.who!.wheelchair) up = this.data.meta.chair - this.data.meta.seat;
    this.root[o + 1] = w.y + up;
    this.root[o + 2] = s.z[i] - Math.cos(h) * ahead;
    this.root[o + 3] = h;
    if (s.speed[i] > 0.12 && w.level < GONE) {
      const m = this.movers, k = m.count++ * 16 + 12, a = m.instanceMatrix.array;
      a[k] = this.root[o]; a[k + 1] = this.root[o + 1]; a[k + 2] = this.root[o + 2];
    }
  }

  private renderPose(rows: number) {
    if (!this.posing) return;
    const r = this.renderer, prev = r.getRenderTarget(), auto = r.autoClear, info = r.info.autoReset, shadow = r.shadowMap.autoUpdate;
    const need = r.shadowMap.needsUpdate;
    this.pose.viewport.set(0, 0, POSE_W, rows);
    r.autoClear = false;
    r.info.autoReset = false;
    r.shadowMap.autoUpdate = false;
    r.shadowMap.needsUpdate = false;
    r.setRenderTarget(this.pose);
    r.render(this.poseScene, this.poseCam);
    r.setRenderTarget(prev);
    r.autoClear = auto;
    r.info.autoReset = info;
    r.shadowMap.autoUpdate = shadow;
    r.shadowMap.needsUpdate = need;
  }

  // ---------------------------------------------------------------------------------------------- people come and go
  private arrive(i: number): number {
    for (let r = 1; r < this.people; r++) { // row 0 stays empty: spare indices point at it
      const w = this.rows[r];
      if (w.uid >= 0) continue;
      w.uid = this.state.uid[i];
      w.act = ''; w.posture = 'stand'; w.base = w.over = null; w.busy = w.next = 0; w.shot = false; w.rate = 0; w.level = GONE; w.fading = w.swap = 0; w.wear = null; w.laden = -1; w.parts = []; w.far = []; w.seen = -1; w.idle = 0; w.y = NaN;
      w.look0 = w.look1 = 0; w.waveUntil = 0; w.waveNext = this.t + 4; w.wheel = 0; w.who = null; w.rising = w.jumped = w.steps = false; w.shift = 0; w.h = NaN; w.go = w.less = 0;
      this.byUid.set(w.uid, r);
      this.slotOf[i] = r;
      const o = r * STATE_W * 4;
      this.st.fill(0, o, o + STATE_W * 4);
      this.st[o + 24] = this.st[o + 25] = GONE;
      this.wrote(r);
      return r;
    }
    return -1;
  }

  private leave(r: number) {
    const w = this.rows[r];
    for (let k = 0; k < 4; k++) this.drop(w, k);
    this.dropShadow(w);
    this.dropFade(w);
    this.dropSwap(w);
    this.byUid.delete(w.uid);
    w.uid = -1;
    w.who = null;
  }

  private wrote(r: number) {
    this.stTex.addUpdateRange(r * STATE_W * 4, STATE_W * 4);
    this.stTex.needsUpdate = true;
  }

  private writeLook(r: number, look: Float32Array) {
    (this.lookTex.image.data as unknown as Float32Array).set(look, r * LOOK_W * 4);
    this.lookTex.addUpdateRange(r * LOOK_W * 4, LOOK_W * 4);
    this.lookTex.needsUpdate = true;
  }

  /**
   * Clothes and things to carry. The clothes are for the weather somebody came out in and stay on; after it has turned
   * they change where nobody sees it. What is carried goes with the activity: put away and taken out by a dither.
   */
  private dress(r: number, activity: number, seed: number, hidden: boolean) {
    const w = this.rows[r], wear = w.wear && !(hidden && w.wear !== this.climate) ? w.wear : this.climate;
    if (wear === w.wear && w.laden === activity) return;
    if (!hidden && (w.fading || w.swap)) return; // one change after the other
    const p = person(seed, activity, wear), had = w.who;
    w.wear = wear;
    w.laden = activity;
    if (had) { // a cup keeps its colour while it is put away
      const none = (q: Person) => !q.wheelchair && !q.parts.includes('cup') && !q.parts.includes('umbrella');
      if (none(p) && !none(had)) for (let k = SLOT.prop * 4; k < SLOT.prop * 4 + 3; k++) p.look[k] = had.look[k];
    }
    w.who = p;
    this.writeLook(r, p.look);
    if (w.swap) this.dropSwap(w);
    if (same(w.parts, p.parts) && same(w.far, p.far)) return;
    if (hidden || !this.whole || w.level >= GONE || !this.swapProps(r, p)) this.wearNow(r, p.parts, p.far);
  }

  /** all of it at once */
  private wearNow(r: number, parts: string[], far: string[]) {
    const w = this.rows[r];
    w.parts = parts;
    w.far = far;
    this.rebuild(r);
    this.dropShadow(w);
    if (w.fading) {
      const [a, b] = w.fadeLevel;
      this.dropFade(w);
      this.copyFade(r, a, b);
    }
  }

  private rebuild(r: number) {
    const w = this.rows[r];
    for (let k = 0; k < 4; k++) if (w.at[k] >= 0) {
      this.drop(w, k);
      if (!this.build(r, k)) w.level = GONE; // no room: in again as a newcomer, at a level that has some
    }
  }

  /** what they no longer carry goes and what they now carry comes, in the fading draw; false: no room there */
  private swapProps(r: number, p: Person): boolean {
    const w = this.rows[r], k = w.level, old = k < 2 ? w.parts : w.far, now = k < 2 ? p.parts : p.far;
    const lists = [old.filter((x) => !now.includes(x)), now.filter((x) => !old.includes(x))];
    if (!lists[0].length && !lists[1].length) return false; // nothing of it to be seen at this level
    for (let j = 0; j < 2; j++) {
      if (!lists[j].length) continue;
      const n = this.trisOf(lists[j], k), at = this.fades.alloc(n);
      if (at < 0) { this.dropSwap(w); return false; }
      this.fill(this.fades, at, r, lists[j], k, j + 1);
      this.fades.tris += n;
      w.swapAt[j] = at;
      w.swapN[j] = n;
    }
    const both = (a: string[], b: string[]) => b.filter((x) => a.includes(x));
    w.nextParts = p.parts;
    w.nextFar = p.far;
    w.parts = both(w.parts, p.parts);
    w.far = both(w.far, p.far);
    this.rebuild(r);
    const o = r * STATE_W * 4;
    this.st[o] = this.t;
    this.st[o + 1] = 1 / FADE_S;
    this.wrote(r);
    w.swap = this.t + FADE_S;
    return true;
  }

  private swapped(r: number) {
    const w = this.rows[r];
    this.dropSwap(w);
    this.wearNow(r, w.nextParts, w.nextFar);
  }

  private dropSwap(w: Row) {
    for (let j = 0; j < 2; j++) {
      if (w.swapAt[j] >= 0) this.fades.free(w.swapAt[j], w.swapN[j]);
      w.swapAt[j] = -1;
    }
    w.swap = 0;
  }

  // ---------------------------------------------------------------------------------------------- levels of detail
  /** dist: scaled by the lens; real: metres */
  private level(r: number, dist: number, real: number) {
    const w = this.rows[r], q = this.q, t = this.t;
    if (w.swap) {
      if (t < w.swap) return;
      this.swapped(r);
    }
    if (w.fading) {
      if (t < w.fading) return;
      this.dropFade(w);
      w.fading = 0;
    }
    const h = 1.1, cur = w.level;
    let want = dist < q.near ? 0 : dist < q.mid ? 1 : dist < q.far ? 2 : 3;
    // hysteresis: a step down only past the edge
    if (want > cur && cur < GONE && cur < 3 && dist < (cur === 0 ? q.near : cur === 1 ? q.mid : q.far) * h) want = cur;
    if (real > (cur < GONE ? q.cull : q.cull * 0.96)) want = GONE;
    if (want === 0 && cur !== 0 && (this.close >= q.close || !this.whole)) want = 1;
    // from one level to the next only, quicker when several are due (flying past)
    let fade = FADE_S;
    if (cur < GONE && Math.abs(want - cur) > 1) { want = cur + Math.sign(want - cur); fade = 0.12; }
    this.shadow(r, dist);
    if (want === cur) return;
    if (want < GONE && w.at[want] < 0) {
      if (this.builds >= (want === 0 ? 3 : 24)) return; // the rest next frame
      if (!this.build(r, want)) { if (want !== 0 || cur === 1 || !this.build(r, want = 1)) return; }
    }
    // during the change both levels are in the fading draw; no room there (very many at once): at once
    if (!this.whole || !this.copyFade(r, cur, want)) fade = 1e-3;
    if (cur < GONE) this.drop(w, cur);
    // somebody new appears by the same dither
    const o = r * STATE_W * 4;
    this.st[o + 24] = fade < 0.01 ? want : cur === GONE ? want + 0.999 : cur;
    this.st[o + 25] = want;
    this.st[o + 26] = t;
    this.st[o + 27] = 1 / fade;
    this.wrote(r);
    w.level = want;
    w.fading = t + fade;
    this.countClose();
  }

  /** a person's triangles at two levels (GONE: none) into the fading draw */
  private copyFade(r: number, a: number, b: number): boolean {
    const w = this.rows[r];
    for (let k = 0; k < 2; k++) {
      const level = k ? b : a;
      w.fadeLevel[k] = level;
      if (level < 0 || level >= GONE) continue;
      const list = level < 2 ? w.parts : w.far, n = this.trisOf(list, level), at = this.fades.alloc(n);
      if (at < 0) { this.dropFade(w); return false; }
      this.fill(this.fades, at, r, list, level);
      this.fades.tris += n;
      w.fadeAt[k] = at;
      w.fadeN[k] = n;
    }
    return true;
  }

  private dropFade(w: Row) {
    for (let k = 0; k < 2; k++) {
      if (w.fadeAt[k] >= 0) this.fades.free(w.fadeAt[k], w.fadeN[k]);
      w.fadeAt[k] = w.fadeLevel[k] = -1;
    }
  }

  private countClose() {
    let n = 0;
    for (let i = 1; i < this.people; i++) if (this.rows[i].level === 0 && this.rows[i].uid >= 0) n++;
    this.close = n;
  }

  /** list: parts for level 0 and 1, far pieces for 2 and 3 */
  private trisOf(list: readonly string[], level: number): number {
    let n = 0;
    for (const p of list) n += this.data.meta.parts[level < 2 ? p : `l${level}_${p}`][level][1];
    return n / 3;
  }

  /** Write a person's triangles for a level into free index memory. */
  private build(r: number, level: number): boolean {
    const w = this.rows[r], list = level < 2 ? w.parts : w.far;
    const n = this.trisOf(list, level);
    const at = this.levels[level].alloc(n);
    if (at < 0) return false;
    this.fill(this.levels[level], at, r, list, level);
    this.levels[level].tris += n;
    w.at[level] = at;
    w.n[level] = n;
    this.builds++;
    return true;
  }

  /** prop: 1 being put away, 2 being taken out (shaders.ts) */
  private fill(b: Blocks, at: number, r: number, list: readonly string[], level: number, prop = 0) {
    const src = this.data.index, dst = b.attr.array as Uint32Array, parts = this.data.meta.parts, tag = r << 16 | prop << 26;
    const start = at * b.unit * 3;
    let o = start;
    for (let i = 0; i < list.length; i++) {
      const [a, n] = parts[level < 2 ? list[i] : `l${level}_${list[i]}`][level];
      for (let k = a; k < a + n; k++) dst[o++] = src[k] | tag;
    }
    const end = start + Math.ceil((o - start) / (b.unit * 3)) * b.unit * 3;
    dst.fill(0, o, end);
    b.dirty(start, end - start);
  }

  private drop(w: Row, level: number) {
    if (w.at[level] < 0) return;
    this.levels[level].free(w.at[level], w.n[level]);
    w.at[level] = -1;
  }

  private shadow(r: number, dist: number) {
    const w = this.rows[r];
    if (w.shAt >= 0) { if (dist > this.q.shadow * 1.1) this.dropShadow(w); return; }
    if (dist > this.q.shadow || this.builds >= 24) return;
    const n = this.trisOf(w.parts, 1), at = this.shade.alloc(n);
    if (at < 0) return;
    this.fill(this.shade, at, r, w.parts, 1);
    this.shade.tris += n;
    w.shAt = at; w.shN = n;
    this.builds++;
  }

  private dropShadow(w: Row) {
    if (w.shAt >= 0) this.shade.free(w.shAt, w.shN);
    w.shAt = -1;
  }

  // ---------------------------------------------------------------------------------------------- motion
  private clip(name: string): ClipInfo { return this.data.clips.get(name)!; }

  /** Move the tracks' reference time to now (their rates are about to change). */
  private settle(o: number) {
    const s = this.st, d = this.t - s[o + 16];
    if (d === 0) return;
    for (let k = 4; k <= 12; k += 4) { s[o + k + 2] += s[o + k + 3] * d; if (s[o + k + 1] > 0) s[o + k + 2] -= Math.floor(s[o + k + 2]); }
    s[o + 16] = this.t;
  }

  private play(r: number, c: ClipInfo, phase: number, rate: number, fade: number, less = 0) {
    const w = this.rows[r], s = this.st, o = r * STATE_W * 4;
    this.settle(o);
    for (let k = 0; k < 4; k++) s[o + 8 + k] = s[o + 4 + k]; // what played goes on under the fade
    s[o + 4] = c.row + (c.kind === 'sit' ? 0 : 0.5);
    s[o + 5] = c.loop ? c.frames : -c.frames;
    s[o + 6] = phase;
    s[o + 7] = rate;
    s[o + 30] = Math.round(w.less * 100) + less;
    w.less = less;
    s[o + 17] = w.base ? this.t : this.t - 10; // the first clip starts whole
    s[o + 18] = 1 / fade;
    w.base = c;
    w.rate = rate;
    w.busy = this.t + fade;
    w.shift = 0;
    this.wrote(r);
  }

  private overlay(r: number, name: string | null, mask: number, tempo: number) {
    const c = name ? this.clip(name) : null;
    const w = this.rows[r], s = this.st, o = r * STATE_W * 4;
    if (w.over === c) return;
    this.settle(o);
    const now = this.overWeight(o);
    s[o + 20] = c && w.over ? 0.35 * now : now; // one overlay to another dips on the way
    s[o + 21] = c ? 1 : 0;
    s[o + 22] = this.t;
    s[o + 23] = 1 / 0.4;
    if (c) {
      s[o + 12] = c.row + 0.5; s[o + 13] = c.loop ? c.frames : -c.frames; s[o + 14] = c.loop ? this.random(r, c.row) : 0; s[o + 15] = (c.loop ? tempo : 1) / c.seconds;
      s[o + 19] = (s[o + 19] & ~15) | mask;
    }
    w.over = c;
    this.wrote(r);
  }

  private overWeight(o: number) {
    const s = this.st, k = Math.max(0, Math.min(1, (this.t - s[o + 22]) * s[o + 23]));
    return s[o + 20] + (s[o + 21] - s[o + 20]) * k * k * (3 - 2 * k);
  }

  private flag(r: number, bit: number, on: boolean) {
    const o = r * STATE_W * 4 + 19, v = this.st[o], n = on ? v | bit : v & ~bit;
    if (n !== v) { this.st[o] = n; this.wrote(r); }
  }

  /** a stable random number of a row's person */
  private random(r: number, salt: number) {
    let h = Math.imul(this.rows[r].uid ^ Math.imul(salt + 1, 0x9e3779b1), 0x85ebca6b);
    h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }

  private act(r: number, activity: number, speed: number, since: number, dist: number, i: number, dt: number) {
    const w = this.rows[r], p = w.who!, t = this.t, a = ACTIVITIES[activity] ?? 'stand', S = r * STATE_W * 4;
    const first = w.act === '', changed = a !== w.act;
    if (changed) {
      w.act = a;
      w.next = 0;
      this.flag(r, 64, a === 'talk');
      this.flag(r, 32, p.wheelchair);
    }
    const moving = speed > 0.12;
    if (p.wheelchair) { // a powered chair: seated, whatever they do
      const c = this.clip(seatedClip(p));
      if (w.base !== c) this.play(r, c, this.random(r, 3), p.tempo / c.seconds, 0.4);
      if (moving) { w.wheel = (w.wheel + speed * dt / this.data.meta.wheel) % (Math.PI * 2); this.st[S + 31] = w.wheel; this.wrote(r); }
      this.arms(r, a, p, true);
      return;
    }
    // ---- sitting down and getting up take their time
    const posture = (a === 'sit' || a === 'sitLaptop' || a === 'eat') && !moving ? 'sit' : 'stand';
    if (posture !== w.posture) {
      const skip = first || dist > this.q.far;
      if (posture === 'sit' && !skip && since < 1) {
        this.play(r, this.clip(`${p.sex}_sit_down`), 0, 1 / SIT_S, 0.3);
        w.busy = t + SIT_S; w.shot = true;
        if (w.jumped) w.shift = SIT_FRONT;
      } else if (posture === 'stand' && !skip && !moving) {
        this.play(r, this.clip(`${p.sex}_get_up`), 0, 1 / SIT_S, 0.3);
        w.rising = this.state.seat !== undefined && this.state.seat[i] > 0;
        w.busy = t + SIT_S + (w.rising ? 0.3 : 0); w.shot = true;
      } else if (!first) w.busy = 0;
      w.posture = posture;
      w.next = 0;
    }
    let jump = false;
    if (w.rising && (w.jumped || t >= w.busy)) { w.rising = false; w.busy = 0; jump = w.jumped; }
    if (w.shot && moving && posture === 'stand') { w.shot = false; w.busy = 0; } // already on the way
    if (t < w.busy) return;
    const steps = w.steps = posture === 'stand' && w.go > (w.steps ? 0.07 : 0.12);
    const landed = w.shot;
    w.shot = false;

    if (steps) {
      const c = this.clip(gaitFor(this.data.clips, p, w.go / (p.scale * p.leg), w.base?.kind === 'gait' ? w.base : null));
      const full = w.go / (c.stride * p.scale * p.leg), stride = strideFor(full * c.seconds), pace = full / stride;
      if (w.base !== c) {
        // every gait begins at the left foot's landing: in step with the last one, or off on the left foot
        const phase = w.base?.kind === 'gait' ? this.st[S + 6] + this.st[S + 7] * (t - this.st[S + 16]) : first ? this.random(r, 5) : 0.5;
        this.play(r, c, phase, pace, first ? 0.01 : 0.28, 1 - stride);
      } else this.pace(r, w, pace, 1 - stride);
    } else {
      let name = w.base && w.base.kind !== 'gait' && w.next > t ? w.base.name : '', now = 0;
      if (!name) {
        const n = Math.floor(t * 0.37) + 11;
        name = posture === 'sit' ? seatedClip(p) : standingClip(p, a, this.random(r, n));
        now = stay(this.clip(name), p.tempo, this.random(r, n + 1));
      }
      const c = this.clip(name);
      if (w.base !== c) this.play(r, c, c.loop ? (landed || first ? this.random(r, c.row) : 0) : Math.min(1, since / c.seconds), (c.loop ? p.tempo : 1) / c.seconds, first ? 0.01 : c.loop ? 0.5 : 0.25);
      if (now) w.next = t + now;
    }
    if (jump && t < w.busy) w.shift = -SIT_FRONT;
    this.arms(r, a, p, steps || posture === 'sit');
  }

  /** The arms' own clip over whatever the legs do: a cup, a phone, an umbrella, a wave. */
  private arms(r: number, a: Activity, p: Person, over: boolean) {
    const w = this.rows[r], o = overlayOf(p, a, over, this.t < w.waveUntil);
    this.overlay(r, o?.clip ?? null, o?.mask ?? 0, p.tempo);
  }

  /** keep a gait at the ground's speed; small changes wait */
  private pace(r: number, w: Row, rate: number, less: number) {
    const o = r * STATE_W * 4;
    if (Math.abs(rate - w.rate) < 0.012 * w.rate && Math.abs(less - w.less) < 0.01) return;
    this.settle(o);
    this.st[o + 7] = rate;
    this.st[o + 30] = Math.floor(this.st[o + 30]) + less;
    w.less = less;
    w.rate = rate;
    this.wrote(r);
  }

  // ---------------------------------------------------------------------------------------------- noticing the player
  private notice(r: number, x: number, y: number, z: number, heading: number, dt: number, given?: number) {
    const w = this.rows[r], p = this.look;
    const dx = p.x - x, dz = p.z - z, d = Math.hypot(dx, dz), dy = p.y - (y + 1.6);
    const reach = this.random(r, 21) < 0.65 ? 5.5 : 2.6; // some take more notice than others
    let a0 = 0, a1 = 0;
    if (d < reach && d > 0.35 && Math.abs(dy) < 2.5 && w.act !== 'phone') {
      // the angle from straight ahead, + to their left
      const fx = Math.sin(heading), fz = -Math.cos(heading);
      const ang = Math.atan2(dx * fz - dz * fx, dx * fx + dz * fz);
      if (Math.abs(ang) < 1.75) {
        a0 = Math.max(-1.15, Math.min(1.15, ang));
        a1 = Math.max(-0.5, Math.min(0.5, -Math.atan2(dy, d)));
        // a wave back, now and then
        if (given === undefined && w.who!.waves && this.t > w.waveNext && Math.abs(ang) < 0.9 && d < 4.5 && w.posture === 'stand' && w.who!.carry === 'none' && (w.act === 'stand' || w.act === 'walk')) {
          w.waveUntil = this.t + 2.1;
          w.waveNext = this.t + 45;
        }
      }
    }
    if (given !== undefined) { // the simulation says where to look (and waves itself); up or down only at the player
      if (Math.abs(given - a0) > 0.4) a1 = 0;
      a0 = Math.max(-1.15, Math.min(1.15, given));
    }
    this.gaze(r, a0, a1, dt);
  }

  private gaze(r: number, a0: number, a1: number, dt: number) {
    const w = this.rows[r], k = Math.min(1, dt * 4.5), o = r * STATE_W * 4;
    const n0 = Math.abs(a0 - w.look0) < 0.004 ? a0 : w.look0 + (a0 - w.look0) * k, n1 = Math.abs(a1 - w.look1) < 0.004 ? a1 : w.look1 + (a1 - w.look1) * k;
    if (n0 === w.look0 && n1 === w.look1) return;
    w.look0 = n0; w.look1 = n1;
    this.st[o + 28] = n0; this.st[o + 29] = n1;
    this.wrote(r);
  }

  // ---------------------------------------------------------------------------------------------- the rest
  private rebase() {
    const d = this.t - 1, s = this.st;
    this.t = 1;
    for (let r = 0; r < this.rows.length; r++) {
      const o = r * STATE_W * 4, w = this.rows[r];
      s[o] -= d; s[o + 16] -= d; s[o + 17] -= d; s[o + 22] -= d; s[o + 26] -= d;
      w.busy -= d; w.next -= d; w.waveUntil -= d; w.waveNext -= d;
      if (w.fading) w.fading = Math.max(1e-6, w.fading - d);
      if (w.swap) w.swap = Math.max(1e-6, w.swap - d);
    }
    this.climateAt = 0;
    this.stTex.clearUpdateRanges();
    this.stTex.needsUpdate = true;
  }

  /** Report the people near the camera to the contact shadows (src/landscape/contact.ts ContactBodies.add). */
  contacts(add: (x: number, y: number, z: number, radius: number, a: number) => void) {
    const e = this.o.camera.matrixWorld.elements, R = this.root;
    let n = 0;
    for (let r = 1; r < this.rootTop && n < 24; r++) {
      const w = this.rows[r];
      if (w.uid < 0 || w.level > 1) continue;
      const o = r * 4, dx = R[o] - e[12], dz = R[o + 2] - e[14];
      if (dx * dx + dz * dz > 225) continue; // (the ground takes six discs)
      add(R[o], R[o + 1], R[o + 2], w.posture === 'stand' ? 0.5 : 0.65, 0.40);
      n++;
    }
  }

  /** Who walks within r of (x, z), with the phase of their gait: for the sound of their steps (src/audio/world.ts). */
  walkers(x: number, z: number, r: number, add: AddWalker) {
    const R = this.root, s = this.st;
    for (let k = 1; k < this.rootTop; k++) {
      const w = this.rows[k], c = w.base;
      if (w.uid < 0 || w.level > 1 || c?.kind !== 'gait' || !w.who) continue;
      const o = k * 4, dx = R[o] - x, dz = R[o + 2] - z;
      if (dx * dx + dz * dz > r * r) continue;
      const S = k * STATE_W * 4, p = s[S + 6] + s[S + 7] * (this.t - s[S + 16]);
      add(w.uid, R[o], R[o + 1], R[o + 2], p - Math.floor(p), w.rate * c.stride * w.who.scale * w.who.leg);
    }
  }

  stats(): Record<string, number> {
    const n = [0, 0, 0, 0];
    for (const w of this.rows) if (w.uid >= 0 && w.level < 4) n[w.level]++;
    return {
      people: Math.min(this.state.count, this.people), l0: n[0], l1: n[1], l2: n[2], l3: n[3],
      tris0: this.levels[0].tris, tris1: this.levels[1].tris, tris2: this.levels[2].tris, tris3: this.levels[3].tris, trisShadow: this.shade.tris,
      draws: this.meshes.filter((m) => m.visible).length + (this.fader.visible ? 1 : 0) + 1, trisFade: this.fades.tris, shadowDraws: this.caster.visible && this.shade.top ? 1 : 0, cpuMs: Math.round(this.cpu * 1000) / 1000,
    };
  }

  dispose() {
    this.group.removeFromParent();
    for (const b of [...this.levels, this.shade, this.fades]) b.geometry.dispose();
    for (const t of [this.rootTex, this.stTex, this.lookTex]) t.dispose();
    this.pose.dispose();
    this.poseMat.dispose();
    this.material.dispose();
    this.farMaterial.dispose();
    this.fadeMaterial.dispose();
    this.movers.geometry.dispose();
    (this.movers.material as THREE.Material).dispose();
    this.movers.dispose();
    this.depth.dispose();
  }
}
