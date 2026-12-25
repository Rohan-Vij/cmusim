import * as THREE from 'three';
import { env } from '../../env';
import { onQuality } from '../../landscape/util';
import { finalizeMaterial } from '../../render/materials';
import { SHADOW_PROXY_LAYER } from '../../render/shadowPolicy';
import { ACTIVITIES, type Activity, type NpcContext, type PeopleState } from '../types';
import { loadPeople, type ClipInfo, type PeopleData } from './data';
import { climateKey, climateOf, dogLook, person, type Climate, type Person } from './look';
import {
  FRAG_COLOR, FRAG_GLOW, FRAG_METAL, FRAG_PARS, FRAG_ROUGH, LOOK_W, POSE_VERT, POSE_W, poseFrag, STATE_W, VERTEX_BEGIN, VERTEX_END,
  VERTEX_NORMAL, vertexPars,
} from './shaders';

/**
 * PeopleRenderer draws a PeopleState (src/npc/types.ts): several hundred different, animated people in at most five
 * draws (four levels of detail and one shadow caster) and one tiny pose pass.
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
 * - Levels change by distance with hysteresis and a dither over FADE_S, never twice at once for one person.
 * - Shadows: the level 1 parts of people within SHADOW_DIST, near cascade only, on the shadow proxy layer.
 *
 * Seats: a seated person's x, z is the middle of the seat and y the ground (PeopleState.seat gives its height, else SEAT).
 * The clips stand SIT_FRONT ahead of that origin at their standing end; when the simulation moves the origin by as much
 * as somebody sits down or has got up, `shift` takes the jump out of the picture.
 */
export const SIT_S = 1.3, GROUND_S = 1.8, THROW_S = 1.8, SIT_FRONT = 0.36;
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

/** distances (m) where each level ends (nobody may be seen beyond the simulation's `show`, 230 m: it fills the map out
 * there), people at level 0 at most, shadow reach */
const LEVELS: Record<string, { near: number; mid: number; far: number; cull: number; close: number; shadow: number }> = {
  low: { near: 7, mid: 24, far: 60, cull: 170, close: 10, shadow: 0 },
  medium: { near: 11, mid: 34, far: 80, cull: 220, close: 24, shadow: 25 },
  high: { near: 17, mid: 48, far: 110, cull: 220, close: 40, shadow: 35 },
  ultra: { near: 24, mid: 65, far: 150, cull: 220, close: 48, shadow: 50 },
};
const FADE_S = 0.35;
const DOGS = 48;
const GONE = 4;
/** triangles a block unit holds, per level: blocks are whole units */
const UNIT = [512, 128, 64, 32];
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

/** what a person is doing, per row (people first, then dogs) */
class Row {
  uid = -1;
  live = false;
  who: Person | null = null;
  parts: string[] = [];
  far: string[] = [];
  act: Activity | '' = '';
  posture: 'stand' | 'sit' | 'ground' | 'lie' = 'stand';
  base: ClipInfo | null = null;
  over: ClipInfo | null = null;
  /** time the base clip may change next, and the end of a one-shot */
  busy = 0;
  next = 0;
  /** a clip to go to when the one-shot ends */
  shot = false;
  rate = 0;
  stride = 0;
  level = GONE;
  fading = 0;
  dressed = '';
  look0 = 0; look1 = 0; want0 = 0; want1 = 0;
  waveUntil = 0; waveNext = 0;
  wheel = 0;
  dog = 0; owner = -1;
  readonly at = [-1, -1, -1, -1];
  readonly n = [0, 0, 0, 0];
  shAt = -1; shN = 0;
  /** getting up: the origin has yet to move from the seat to the feet */
  rising = false;
  /** the origin just jumped by about SIT_FRONT */
  jumped = false;
  /** metres along the heading that fade out with the last clip */
  shift = 0;
  x = 0; z = 0;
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
  private readonly meshes: THREE.Mesh[] = [];
  private readonly caster: THREE.Mesh;
  private readonly material: THREE.MeshStandardMaterial;
  private readonly depth: THREE.MeshDepthMaterial;
  private readonly uT = { value: 0 };
  private q = LEVELS.high;
  private t = 1;
  private frame = 0;
  private climate: Climate;
  private climateId = '';
  private climateAt = 0;
  private rootTop = 0;
  private close = 0;
  private builds = 0;
  private cpu = 0;
  private readonly look = new THREE.Vector3();

  static async create(o: PeopleRendererOptions): Promise<PeopleRenderer> {
    const data = await loadPeople();
    const renderer = o.renderer ?? (window as unknown as { cmusim?: { renderer?: THREE.WebGLRenderer } }).cmusim?.renderer;
    if (!renderer) throw new Error('people: no renderer');
    if (!renderer.extensions.has('EXT_color_buffer_float')) throw new Error('people: no float render targets here');
    return new PeopleRenderer(data, renderer, o);
  }

  private constructor(private readonly data: PeopleData, private readonly renderer: THREE.WebGLRenderer, private readonly o: PeopleRendererOptions) {
    this.state = o.state;
    this.people = o.state.capacity;
    const n = this.people + DOGS;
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
      uniforms: { tClip: { value: data.clipTex }, tRoot: { value: this.rootTex }, tState: { value: this.stTex }, tLook: { value: this.lookTex }, uT: this.uT },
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
    this.material = new THREE.MeshStandardMaterial({ roughness: 0.9, metalness: 0 });
    this.material.name = 'NpcPeople';
    this.material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, uniforms);
      // three takes a geometry without a normal attribute for a flat-shaded one
      s.vertexShader = `#undef FLAT_SHADED\n${patch(s.vertexShader, false)}`;
      s.fragmentShader = `#undef FLAT_SHADED\n${s.fragmentShader}`
        .replace('#include <common>', `#include <common>\n${FRAG_PARS}`)
        .replace('#include <color_fragment>', FRAG_COLOR)
        .replace('#include <roughnessmap_fragment>', FRAG_ROUGH)
        .replace('#include <metalnessmap_fragment>', FRAG_METAL)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${FRAG_GLOW}`);
    };
    this.material.customProgramCacheKey = () => 'npc-people';
    finalizeMaterial(this.material, 'emissive'); // no surface noise of its own (it would swim over a moving body); weather applies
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
      const m = new THREE.Mesh(b.geometry, this.material);
      m.name = `npc:people:${i}`;
      this.meshes.push(m);
    });
    this.caster = new THREE.Mesh(this.shade.geometry, this.material);
    this.caster.name = 'npc:people:shadow';
    this.caster.layers.set(SHADOW_PROXY_LAYER);
    this.caster.customDepthMaterial = this.depth;
    this.caster.castShadow = true;
    this.caster.userData.shadowCascade = 'near';
    for (const m of [...this.meshes, this.caster]) {
      m.frustumCulled = m === this.caster; // (the shadow policy's cascade test hangs on it; the bounds are infinite)
      m.receiveShadow = m !== this.caster;
      m.userData.collider = false;
      m.userData.dynamic = true;
      m.matrixAutoUpdate = false;
      m.visible = false;
      this.group.add(m);
    }
    this.climate = this.readClimate();
    this.climateId = climateKey(this.climate);
    onQuality((q) => { this.q = LEVELS[q] ?? LEVELS.high; });
  }

  private readClimate(): Climate { return this.o.climate ? this.o.climate() : climateOf(env); }

  // ---------------------------------------------------------------------------------------------- per frame
  update(dt: number) {
    const t0 = performance.now();
    const s = this.state;
    this.t += Math.min(dt, 0.25);
    if (this.t > REBASE) this.rebase();
    const t = this.uT.value = this.t;
    this.frame++;
    this.builds = 0;
    if (t > this.climateAt) { // the weather, now and then
      this.climateAt = t + 3;
      this.climate = this.readClimate();
      this.climateId = climateKey(this.climate);
    }
    const cam = this.o.camera, e = cam.matrixWorld.elements;
    const cx = e[12], cy = e[13], cz = e[14];
    const zoom = Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2) / 0.6; // a longer lens sees detail from farther away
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
    let top = 0;
    for (let i = 0; i < count; i++) {
      let r = this.slotOf[i];
      if (r < 0) r = this.arrive(i);
      if (r < 0) continue;
      const w = this.rows[r];
      const x = s.x[i], y = s.y[i], z = s.z[i];
      w.jumped = w.base !== null && Math.abs(x - w.x) + Math.abs(z - w.z) > 0.25;
      w.x = x; w.z = z;
      if (r >= top) top = r + 1;
      const dx = x - cx, dy = y + 0.9 - cy, dz = z - cz;
      const dist = Math.sqrt(dx * dx + dy * dy + dz * dz) * zoom;
      this.dress(r, s.activity[i], s.look[i], dist);
      this.act(r, s.activity[i], s.speed[i], s.since[i], dist, i);
      this.place(r, i);
      if (dist < 9 && w.posture !== 'lie') this.notice(r, x, y, z, s.heading[i], dt, s.gaze ? -s.gaze[i] : undefined); else if (w.look0 !== 0 || w.look1 !== 0) this.gaze(r, 0, 0, dt);
      this.level(r, dist, dist / zoom);
      if (w.dog) { this.walkDog(r, dt, zoom, cx, cy, cz); if (w.dog >= top) top = w.dog + 1; }
    }
    this.rootTop = top;
    if (!top) { for (const m of this.meshes) m.visible = false; this.caster.visible = false; return; }
    this.rootTex.needsUpdate = true;
    for (let k = 0; k < 4; k++) this.meshes[k].visible = this.levels[k].top > 0;
    this.caster.visible = this.shade.top > 0;
    this.renderPose(top);
    this.cpu += (performance.now() - t0 - this.cpu) * 0.05;
  }

  /** the root in the world: the person's place, their seat's height, and the origin's jumps at a seat taken out */
  private place(r: number, i: number) {
    const s = this.state, w = this.rows[r], o = r * 4, h = s.heading[i];
    let ahead = 0, up = 0;
    if (w.shift !== 0) {
      const S = r * STATE_W * 4, k = Math.max(0, Math.min(1, (this.t - this.st[S + 17]) * this.st[S + 18]));
      if (k >= 1) w.shift = 0; else ahead = w.shift * (1 - k * k * (3 - 2 * k));
    }
    const seat = s.seat ? s.seat[i] : 0;
    if (seat > 0) {
      const down = w.act === 'sit' || w.act === 'sitLaptop' || w.act === 'eat', k = Math.max(0, Math.min(1, s.since[i] / SIT_S)), e = k * k * (3 - 2 * k), on = down ? e : 1 - e;
      if (w.who!.wheelchair) ahead += down ? SIT_FRONT + 0.4 * e : SIT_FRONT + 0.4 * (1 - e); // parked in front of the bench
      else up = (seat - this.data.meta.seat) * on;
    }
    this.root[o] = s.x[i] + Math.sin(h) * ahead;
    this.root[o + 1] = s.y[i] + up;
    this.root[o + 2] = s.z[i] - Math.cos(h) * ahead;
    this.root[o + 3] = h;
  }

  private renderPose(rows: number) {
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
      w.act = ''; w.posture = 'stand'; w.base = w.over = null; w.busy = w.next = 0; w.shot = false; w.rate = 0; w.level = GONE; w.fading = 0; w.dressed = '';
      w.look0 = w.look1 = 0; w.waveUntil = 0; w.waveNext = this.t + 4; w.wheel = 0; w.dog = 0; w.who = null; w.rising = w.jumped = false; w.shift = 0;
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
    if (w.dog) { this.leave(w.dog); w.dog = 0; }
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

  /** Clothes and props for the activity and the weather; people change out of sight (or far off). */
  private dress(r: number, activity: number, seed: number, dist: number) {
    const w = this.rows[r];
    const a = ACTIVITIES[activity] ?? 'stand';
    if (w.who && w.dressed.endsWith(this.climateId) && w.act === a) return;
    if (w.who && w.act === a && dist < this.q.mid) return; // only the weather changed: not in front of the camera
    const key = `${a}|${this.climateId}`;
    if (w.dressed === key) return;
    w.dressed = key;
    const p = person(seed, activity, this.climate);
    w.who = p;
    this.writeLook(r, p.look);
    const same = p.parts.length === w.parts.length && p.parts.every((x, i) => x === w.parts[i]);
    w.parts = p.parts;
    w.far = p.far;
    if (!same) {
      for (let k = 0; k < 4; k++) if (w.at[k] >= 0) { this.drop(w, k); this.build(r, k); }
      if (w.shAt >= 0) this.dropShadow(w);
    }
    if (p.dog && !w.dog) this.addDog(r, seed); else if (!p.dog && w.dog) { this.leave(w.dog); w.dog = 0; }
    const o = r * STATE_W * 4;
    this.st[o + 30] = w.dog;
    this.wrote(r);
  }

  // ---------------------------------------------------------------------------------------------- levels of detail
  /** dist: scaled by the lens; real: metres */
  private level(r: number, dist: number, real: number) {
    const w = this.rows[r], q = this.q, t = this.t;
    if (w.fading) {
      if (t < w.fading) return;
      for (let k = 0; k < 4; k++) if (k !== w.level) this.drop(w, k);
      if (w.at[0] < 0) this.countClose();
      w.fading = 0;
    }
    const h = 1.1, cur = w.level;
    let want = dist < q.near ? 0 : dist < q.mid ? 1 : dist < q.far ? 2 : 3;
    // hysteresis: a step down only past the edge
    if (want > cur && cur < GONE && cur < 3 && dist < (cur === 0 ? q.near : cur === 1 ? q.mid : q.far) * h) want = cur;
    if (real > (cur < GONE ? q.cull : q.cull * 0.96)) want = GONE;
    if (want === 0 && cur !== 0 && this.close >= q.close) want = 1;
    // from one level to the next only, quicker when several are due (flying past)
    let fade = FADE_S;
    if (cur < GONE && Math.abs(want - cur) > 1) { want = cur + Math.sign(want - cur); fade = 0.12; }
    this.shadow(r, dist);
    if (want === cur) return;
    if (want < GONE && w.at[want] < 0) {
      if (this.builds >= (want === 0 ? 3 : 24)) return; // the rest next frame
      if (!this.build(r, want)) { if (want !== 0 || cur === 1 || !this.build(r, want = 1)) return; }
    }
    // somebody new appears by the same dither
    const o = r * STATE_W * 4;
    this.st[o + 24] = cur === GONE ? want + 0.999 : cur;
    this.st[o + 25] = want;
    this.st[o + 26] = t;
    this.st[o + 27] = 1 / fade;
    this.wrote(r);
    w.level = want;
    w.fading = t + fade;
    this.countClose();
  }

  private countClose() {
    let n = 0;
    for (let i = 1; i < this.people; i++) if (this.rows[i].level === 0 && this.rows[i].uid >= 0) n++;
    this.close = n;
  }

  private trisOf(w: Row, level: number): number {
    let n = 0;
    if (level < 2) for (const p of w.parts) n += this.data.meta.parts[p][level][1];
    else for (const p of w.far) n += this.data.meta.parts[`l${level}_${p}`][level][1];
    return n / 3;
  }

  /** Write a person's triangles for a level into free index memory. */
  private build(r: number, level: number): boolean {
    const w = this.rows[r];
    const n = this.trisOf(w, level);
    const at = this.levels[level].alloc(n);
    if (at < 0) return false;
    this.fill(this.levels[level], at, r, w, level);
    this.levels[level].tris += n;
    w.at[level] = at;
    w.n[level] = n;
    this.builds++;
    return true;
  }

  private fill(b: Blocks, at: number, r: number, w: Row, level: number) {
    const src = this.data.index, dst = b.attr.array as Uint32Array, parts = this.data.meta.parts, tag = r << 16;
    const start = at * b.unit * 3;
    let o = start;
    const list = level < 2 ? w.parts : w.far;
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
    const n = this.trisOf(w, 1), at = this.shade.alloc(n);
    if (at < 0) return;
    this.fill(this.shade, at, r, w, 1);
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

  private play(r: number, c: ClipInfo, phase: number, rate: number, fade: number) {
    const w = this.rows[r], s = this.st, o = r * STATE_W * 4;
    this.settle(o);
    for (let k = 0; k < 4; k++) s[o + 8 + k] = s[o + 4 + k]; // what played goes on under the fade
    s[o + 4] = c.row + (c.kind === 'gait' || c.kind === 'stand' || c.kind === 'over' ? 0.5 : 0);
    s[o + 5] = c.loop ? c.frames : -c.frames;
    s[o + 6] = phase;
    s[o + 7] = rate;
    s[o + 17] = w.base ? this.t : this.t - 10; // the first clip starts whole
    s[o + 18] = 1 / fade;
    w.base = c;
    w.rate = rate;
    w.busy = this.t + fade;
    w.shift = 0;
    this.wrote(r);
  }

  private overlay(r: number, c: ClipInfo | null, tempo: number) {
    const w = this.rows[r], s = this.st, o = r * STATE_W * 4;
    if (w.over === c) return;
    this.settle(o);
    const now = this.overWeight(o);
    s[o + 20] = c && w.over ? 0.35 * now : now; // one overlay to another dips on the way
    s[o + 21] = c ? 1 : 0;
    s[o + 22] = this.t;
    s[o + 23] = 1 / 0.4;
    if (c) {
      s[o + 12] = c.row + 0.5; s[o + 13] = c.frames; s[o + 14] = c.name === 'ov_wave' ? 0 : this.random(r, c.row); s[o + 15] = c.frames > 1 ? tempo / c.seconds : 0;
      s[o + 19] = (s[o + 19] & ~15) | c.mask;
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

  private act(r: number, activity: number, speed: number, since: number, dist: number, i: number) {
    const w = this.rows[r], p = w.who!, t = this.t, a = ACTIVITIES[activity] ?? 'stand';
    const o = r * STATE_W * 4, s = this.st;
    const changed = a !== w.act;
    const first = w.act === '';
    if (changed) {
      w.act = a;
      w.next = 0;
      this.flag(r, 64, a === 'talk');
      this.flag(r, 128, a === 'throw');
      this.flag(r, 256, a === 'catch');
      this.flag(r, 32, p.wheelchair);
      if (a === 'throw') this.aim(i, r);
    }
    const moving = speed > 0.12;
    // ---- wheelchair: one posture
    if (p.wheelchair) {
      const c = this.clip(moving ? 'chair_push' : 'chair');
      if (w.base !== c && t >= w.busy) this.play(r, c, moving ? 0 : this.random(r, 3), 1 / c.seconds, 0.45);
      if (moving) { // the hands follow the wheels
        this.pace(o, w, speed / 1.45);
        w.wheel += speed * (t - (w.next || t)) / this.data.meta.wheel;
        s[o + 31] = w.wheel % (Math.PI * 2);
        this.wrote(r);
      }
      w.next = t;
      this.overlay(r, moving ? null : this.overFor(a, p, w), p.tempo);
      return;
    }
    // ---- posture: sitting down and getting up take their time
    const posture = a === 'sit' || a === 'sitLaptop' || (a === 'eat' && !moving) ? 'sit' : a === 'sitGround' ? 'ground' : a === 'lie' ? 'lie' : 'stand';
    if (posture !== w.posture) {
      const down = posture === 'sit' ? 'sit_down' : 'ground_down', up = w.posture === 'sit' ? 'sit_down' : 'ground_down';
      const skip = first || dist > this.q.far;
      if (posture !== 'stand' && !skip && w.posture === 'stand' && since < 1) {
        const c = this.clip(down);
        this.play(r, c, 0, 1 / c.seconds, 0.3);
        w.busy = t + c.seconds; w.shot = true;
        if (w.jumped) w.shift = SIT_FRONT;
      } else if (posture === 'stand' && !skip && !moving) {
        const c = this.clip(up);
        this.play(r, c, 1, -1 / c.seconds, 0.3);
        w.rising = this.state.seat !== undefined && this.state.seat[i] > 0 && up === 'sit_down';
        w.busy = t + c.seconds + (w.rising ? 0.3 : 0); w.shot = true;
      } else if (!first) w.busy = 0;
      w.posture = posture;
      w.next = 0;
    }
    let jump = false;
    if (w.rising && (w.jumped || t >= w.busy)) { w.rising = false; w.busy = 0; jump = w.jumped; }
    if (w.shot && moving && posture === 'stand') { w.shot = false; w.busy = 0; } // already on the way
    if (t < w.busy) return;
    const afterShot = w.shot;
    w.shot = false;

    // ---- the body
    if (posture === 'stand' && moving) {
      const fast = speed > 2.2;
      let g = fast ? (speed > 3.15 ? 'jog_fast' : 'jog') : p.gait;
      if (!fast && !p.cane && speed > 1.75) g = 'walk_brisk';
      if (g === 'walk_brisk' && speed < 1.45 && p.gait !== 'walk_brisk') g = p.gait;
      const c = this.clip(g);
      const pace = speed / (c.stride * p.scale * p.leg);
      if (w.base !== c) {
        const phase = w.base?.kind === 'gait' ? s[o + 6] + s[o + 7] * (t - s[o + 16]) : first ? this.random(r, 5) : 0.28;
        w.stride = c.stride;
        this.play(r, c, phase, pace, first ? 0.01 : 0.28);
      } else this.pace(o, w, pace, r);
    } else {
      let name = '', stay = 0;
      if (a === 'throw' || a === 'catch') name = a;
      else if (w.base && t < w.next) name = w.base.name;
      else {
        const n = Math.floor(t * 0.37) + 11;
        const some = (l: readonly string[]) => l[Math.floor(this.random(r, n) * l.length)];
        switch (a) {
          case 'talk': name = some(TALK); break;
          case 'sit': name = some(SIT); break;
          case 'eat': name = 'sit_a'; break;
          case 'sitLaptop': name = 'sit_laptop'; break;
          case 'sitGround': name = this.random(r, 7) < 0.55 ? 'ground_a' : 'ground_b'; break;
          case 'lie': name = p.parts.includes('book_open') ? 'lie_b' : 'lie_a'; break;
          case 'phone': case 'umbrella': case 'photo': case 'wave': case 'dogwalk': name = 'idle_a'; break;
          default: name = p.carry === 'none' ? some(p.idles) : 'idle_a';
        }
        stay = 9 + 16 * this.random(r, n + 1);
      }
      const c = this.clip(name);
      if (w.base !== c || (changed && !c.loop)) {
        const phase = c.loop ? (afterShot ? 0 : this.random(r, c.row)) : Math.min(1, since / c.seconds);
        this.play(r, c, phase, (c.loop ? p.tempo : 1) / c.seconds, first ? 0.01 : c.loop ? 0.55 : 0.18);
      }
      if (stay) w.next = t + stay;
    }
    if (jump && t < w.busy) w.shift = -SIT_FRONT;
    this.overlay(r, t < w.waveUntil ? this.clip('ov_wave') : this.overFor(a, p, w), p.tempo);
  }

  /** the arms' business over whatever the legs do */
  private overFor(a: Activity, p: Person, w: Row): ClipInfo | null {
    switch (a) {
      case 'phone': return this.clip('ov_phone');
      case 'eat': return this.clip('ov_eat');
      case 'wave': return this.clip('ov_wave');
      case 'photo': return this.clip('ov_photo');
      case 'umbrella': return p.wheelchair ? null : this.clip('ov_umbrella');
      case 'dogwalk': return this.clip('ov_leash');
      case 'walk': case 'stand': break;
      default: return null;
    }
    if (p.cane || p.wheelchair) return null;
    switch (p.carry) {
      case 'cup': return this.clip('ov_cup');
      case 'books': return this.clip('ov_books');
      case 'strap': return this.clip('ov_strap');
      case 'pockets': return w.base?.name === 'idle_pockets' ? null : this.clip('ov_pockets');
      case 'phone': return this.clip('ov_phone');
      case 'call': return this.clip('ov_call');
      default: return null;
    }
  }

  /** keep a gait at the ground's speed; small changes wait */
  private pace(o: number, w: Row, rate: number, r = o / (STATE_W * 4)) {
    if (Math.abs(rate - w.rate) < 0.012 * w.rate) return;
    this.settle(o);
    this.st[o + 7] = rate;
    w.rate = rate;
    this.wrote(r);
  }

  /** the thrower's disc flies to whoever faces them (the catcher begins their clip later) */
  private aim(i: number, r: number) {
    const s = this.state, fx = Math.sin(s.heading[i]), fz = -Math.cos(s.heading[i]);
    let best = 0;
    for (let k = 0; k < s.count; k++) {
      if (k === i || s.speed[k] > 0.3 || Math.sin(s.heading[k]) * fx - Math.cos(s.heading[k]) * fz > -0.8) continue;
      const dx = s.x[k] - s.x[i], dz = s.z[k] - s.z[i], f = dx * fx + dz * fz, side = Math.abs(dx * fz - dz * fx);
      if (f > 3 && f < 40 && side < 0.6 + f * 0.06 && (!best || f < best)) best = f;
    }
    this.st[r * STATE_W * 4 + 31] = best || 9;
    this.wrote(r);
  }

  // ---------------------------------------------------------------------------------------------- noticing the player
  private notice(r: number, x: number, y: number, z: number, heading: number, dt: number, given?: number) {
    const w = this.rows[r], p = this.look;
    const dx = p.x - x, dz = p.z - z, d = Math.hypot(dx, dz), dy = p.y - (y + 1.6);
    const reach = this.random(r, 21) < 0.65 ? 5.5 : 2.6; // some take more notice than others
    let a0 = 0, a1 = 0;
    if (d < reach && d > 0.35 && Math.abs(dy) < 2.5 && w.act !== 'phone' && w.act !== 'eat' && w.act !== 'sitLaptop' && w.act !== 'photo' && w.act !== 'throw' && w.act !== 'catch') {
      // the angle from straight ahead, + to their left
      const fx = Math.sin(heading), fz = -Math.cos(heading);
      const ang = Math.atan2(dx * fz - dz * fx, dx * fx + dz * fz);
      if (Math.abs(ang) < 1.75) {
        a0 = Math.max(-1.15, Math.min(1.15, ang));
        a1 = Math.max(-0.5, Math.min(0.5, -Math.atan2(dy, d)));
        // a wave back, now and then
        if (given === undefined && w.who!.waves && this.t > w.waveNext && Math.abs(ang) < 0.9 && d < 4.5 && w.posture === 'stand' && (w.who!.carry === 'none' || w.who!.carry === 'strap') && !w.who!.cane && (w.act === 'stand' || w.act === 'walk')) {
          w.waveUntil = this.t + 2.3;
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

  // ---------------------------------------------------------------------------------------------- dogs
  private addDog(owner: number, seed: number) {
    for (let r = this.people; r < this.rows.length; r++) {
      const w = this.rows[r];
      if (w.uid >= 0) continue;
      const look = dogLook(this.rows[owner].who!, seed);
      w.uid = this.rows[owner].uid; w.owner = owner; w.parts = look.parts; w.far = look.far; w.who = null; w.base = null; w.busy = 0; w.next = 0; w.level = GONE; w.fading = 0; w.dog = 0; w.rate = 0; w.wheel = look.scale;
      const o = r * STATE_W * 4;
      this.st.fill(0, o, o + STATE_W * 4);
      this.st[o + 19] = 16;
      this.st[o + 24] = this.st[o + 25] = GONE;
      this.writeLook(r, look.look);
      this.wrote(r);
      const a = owner * 4, b = r * 4, h = this.root[a + 3];
      this.root[b] = this.root[a] + Math.sin(h) * 0.9 - Math.cos(h) * -0.6;
      this.root[b + 1] = this.root[a + 1];
      this.root[b + 2] = this.root[a + 2] - Math.cos(h) * 0.9 + Math.sin(h) * -0.6;
      this.root[b + 3] = h;
      this.rows[owner].dog = r;
      return;
    }
  }

  /** the dog trots a little ahead on its owner's left, and sits or sniffs when they stand */
  private walkDog(owner: number, dt: number, zoom: number, cx: number, cy: number, cz: number) {
    const r = this.rows[owner].dog, w = this.rows[r], a = owner * 4, b = r * 4, R = this.root;
    const h = R[a + 3], fx = Math.sin(h), fz = -Math.cos(h);
    const wander = Math.sin(this.t * 0.31 + owner) * 0.35, ahead = 0.95 + 0.4 * Math.sin(this.t * 0.23 + owner * 2);
    // left of the heading (fx, fz) is (fz, -fx)
    const tx = R[a] + fx * ahead + fz * (0.55 + wander), tz = R[a + 2] + fz * ahead - fx * (0.55 + wander);
    const dx = tx - R[b], dz = tz - R[b + 2], d = Math.hypot(dx, dz);
    let v = 0;
    if (d > 6) { R[b] = tx; R[b + 2] = tz; } else if (d > (w.rate > 0 ? 0.08 : 0.45)) {
      v = Math.min(3.5, d * 2.6);
      const st = Math.min(d, v * dt);
      R[b] += dx / d * st; R[b + 2] += dz / d * st;
      const yaw = Math.atan2(dx, -dz);
      R[b + 3] += Math.atan2(Math.sin(yaw - R[b + 3]), Math.cos(yaw - R[b + 3])) * Math.min(1, dt * 5);
    }
    R[b + 1] += (R[a + 1] - R[b + 1]) * Math.min(1, dt * 6);
    const t = this.t, o = r * STATE_W * 4, moving = v > 0.15;
    if (t >= w.busy) {
      const name = moving ? (v / w.wheel > 1.5 ? 'dog_trot' : 'dog_walk') : w.base && w.base.kind === 'dog' && t < w.next && w.rate < 0.2 ? w.base.name : this.random(owner, Math.floor(t * 0.2)) < 0.5 ? 'dog_sit' : 'dog_stand';
      const c = this.clip(name);
      const rate = name === 'dog_trot' ? v / (0.98 * w.wheel) : name === 'dog_walk' ? v / (0.62 * w.wheel) : 1 / c.seconds;
      if (w.base !== c) { this.play(r, c, moving ? 0 : this.random(owner, 4), rate, 0.3); if (!moving) w.next = t + 8 + 8 * this.random(owner, 9); } else if (moving) this.pace(o, w, rate, r);
    }
    const ex = R[b] - cx, ey = R[b + 1] + 0.4 - cy, ez = R[b + 2] - cz;
    const far = Math.sqrt(ex * ex + ey * ey + ez * ez);
    this.level(r, far * zoom, far);
  }

  // ---------------------------------------------------------------------------------------------- the rest
  private rebase() {
    const d = this.t - 1, s = this.st;
    this.t = 1;
    for (let r = 0; r < this.rows.length; r++) {
      const o = r * STATE_W * 4, w = this.rows[r];
      s[o + 16] -= d; s[o + 17] -= d; s[o + 22] -= d; s[o + 26] -= d;
      w.busy -= d; w.next -= d; w.waveUntil -= d; w.waveNext -= d;
      if (w.fading) w.fading = Math.max(1e-6, w.fading - d);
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
      if (dx * dx + dz * dz > 900) continue;
      add(R[o], R[o + 1], R[o + 2], w.posture === 'lie' ? 0.9 : w.posture === 'stand' ? 0.5 : 0.65, 0.40);
      n++;
    }
  }

  stats(): Record<string, number> {
    const n = [0, 0, 0, 0];
    for (const w of this.rows) if (w.uid >= 0 && w.level < 4) n[w.level]++;
    return {
      people: Math.min(this.state.count, this.people), l0: n[0], l1: n[1], l2: n[2], l3: n[3],
      tris0: this.levels[0].tris, tris1: this.levels[1].tris, tris2: this.levels[2].tris, tris3: this.levels[3].tris, trisShadow: this.shade.tris,
      draws: this.meshes.filter((m) => m.visible).length + 1, shadowDraws: this.caster.visible && this.shade.top ? 1 : 0, cpuMs: Math.round(this.cpu * 1000) / 1000,
    };
  }

  dispose() {
    this.group.removeFromParent();
    for (const b of [...this.levels, this.shade]) b.geometry.dispose();
    for (const t of [this.rootTex, this.stTex, this.lookTex]) t.dispose();
    this.pose.dispose();
    this.poseMat.dispose();
    this.material.dispose();
    this.depth.dispose();
  }
}

const TALK = ['talk_a', 'talk_b', 'listen', 'listen', 'talk_a'] as const;
const SIT = ['sit_a', 'sit_b', 'sit_c'] as const;

/** The people part's way in (src/npc/people/index.ts). */
export function createPeopleRenderer(ctx: NpcContext, state: PeopleState): Promise<PeopleRenderer> {
  return PeopleRenderer.create({ state, camera: ctx.camera });
}
