import * as THREE from 'three';
import { DEV_TOOLS } from '../app/buildMode';

/**
 * Never wait for a shader: while programs compile in the background (the loader's tail, src/render/pipeline.ts warmup()),
 * this gate sits in front of renderer.renderBufferDirect and draws an object whose program the driver hasn't finished with a
 * stand-in material that is ready (warmup() gives every material still compiling one, so nothing is missing from the
 * picture). Without it three blocks the frame on the first use of such a program
 * (a link query waits for the compiler: seconds for the big ones). Once nothing is pending the gate takes itself out.
 *
 *   record(fn)     run fn with every draw noted instead of issued: what a view needs
 *   issue(list)    start compiling the materials of these objects (no waiting)
 *   poll(n)        once per frame: which programs finished; reads the uniforms of up to n of them (a few ms each)
 *   standIn(m, s)  draw m's meshes with s until m's program is ready, then fade s out over it
 */

interface Program { isReady(): boolean; getUniforms(): unknown; /** undefined once three has deleted it */ program: WebGLProgram | undefined; name: string }
type Direct = THREE.WebGLRenderer['renderBufferDirect'];
export interface Recorded {
  /** the scene's draws by material */
  view: Map<THREE.Material, THREE.Object3D[]>;
  /** the full-screen draws, each with the target it goes to */
  passes: { object: THREE.Object3D; camera: THREE.Camera; material: THREE.Material; target: THREE.WebGLRenderTarget | null }[];
}

/** `on` while a frame is only noted (record()), not drawn: what renders to its own targets must not count it as done */
export const dryFrame = { on: false };

/** seconds over which a stand-in fades out over the finished material */
const FADE_S = 0.6;

export class CompileGate {
  /** issued, not finished by the driver */
  private readonly waiting = new Set<Program>();
  /** finished, uniforms not read yet */
  private readonly finished: Program[] = [];
  private readonly known = new WeakSet<Program>();
  private direct: Direct | null = null;
  private recording: Recorded | null = null;
  private readonly stand = new Map<THREE.Material, { by: THREE.Material; fade: number; plain: boolean }>();
  /** draws left out so far: a program still compiling and no stand-in for it (none expected after the loader) */
  skipped = 0;

  constructor(private readonly renderer: THREE.WebGLRenderer, private readonly scene: THREE.Scene, private readonly camera: THREE.Camera) {}

  private install() {
    if (this.direct) return;
    const direct = this.renderer.renderBufferDirect;
    this.direct = direct;
    this.renderer.renderBufferDirect = (camera, scene, geometry, material, object, group) => {
      if (this.recording) {
        const { view, passes } = this.recording;
        if (scene === this.scene) {
          const l = view.get(material);
          if (l) l.push(object); else view.set(material, [object]);
        } else if (scene) passes.push({ object, camera, material, target: this.renderer.getRenderTarget() });
        return;
      }
      // the shadow pass (no scene) always draws: its programs are only ever made by a draw, so there is no wait to save, and
      // the cached cascades (shadowCascades.ts) draw a still caster once: one left out would stay without a shadow
      if (!scene) return direct.call(this.renderer, camera, scene, geometry, material, object, group);
      // the post passes (their own scenes) must draw; a wait there can't be avoided
      if (scene && scene !== this.scene) return direct.call(this.renderer, camera, scene, geometry, material, object, group);
      const s = this.stand.get(material);
      if (this.blocked(material)) {
        // (three draws double-sided glass twice, back faces first; its stand-in does both sides at once)
        if (s?.plain && material.side === THREE.BackSide && s.by.side === THREE.DoubleSide) return;
        if (s && !this.blocked(s.by)) direct.call(this.renderer, camera, scene, geometry, s.by, object, group);
        else this.skipped++;
        return;
      }
      direct.call(this.renderer, camera, scene, geometry, material, object, group);
      if (s && !s.plain && s.fade < 1 && scene === this.scene) direct.call(this.renderer, camera, scene, geometry, s.by, object, group);
    };
  }

  private uninstall() {
    if (!this.direct) return;
    this.renderer.renderBufferDirect = this.direct;
    this.direct = null;
  }

  private programs(material: THREE.Material): Map<string, Program> | undefined {
    return (this.renderer.properties.get(material) as { programs?: Map<string, Program> }).programs;
  }

  private blocked(material: THREE.Material): boolean {
    if (!this.waiting.size && !this.finished.length) return false;
    const programs = this.programs(material);
    if (programs) for (const p of programs.values()) if (this.waiting.has(p) || this.finished.includes(p)) return true;
    return false;
  }

  /** Everything `render` draws in the scene pass and in the post passes, without drawing it. */
  record(render: () => void): Recorded {
    const out: Recorded = { view: new Map(), passes: [] }, was = this.direct !== null;
    this.install();
    this.recording = out;
    dryFrame.on = true;
    try { render(); } finally {
      this.recording = null;
      dryFrame.on = false;
      if (!was) this.uninstall();
    }
    return out;
  }

  /** the scene as compile() sees it: its own walk for the lights is most of a small batch's cost, so it gets a kept list */
  private target: THREE.Scene | null = null;

  /** Start compiling the programs of `objects` for the bound render target. `again`: the lights are those of the last call. */
  issue(objects: Iterable<THREE.Object3D>, again = false) {
    const list = [...objects];
    if (!list.length) return;
    if (!again || !this.target) {
      const lights: THREE.Object3D[] = [];
      this.scene.traverseVisible((o) => { if ((o as THREE.Light).isLight) lights.push(o); });
      this.target = Object.create(this.scene, { traverseVisible: { value: (f: (o: THREE.Object3D) => void) => lights.forEach(f) } }) as THREE.Scene;
    }
    // compile() walks what it is given with traverse(): hand it exactly these, not their children
    const flat = { traverse: (f: (o: THREE.Object3D) => void) => list.forEach(f), traverseVisible: () => { /* no lights in it */ } } as unknown as THREE.Object3D;
    this.renderer.compile(flat, this.camera, this.target);
    this.track();
  }

  /** Note the programs made since the last call. */
  track() {
    for (const p of (this.renderer.info.programs ?? []) as unknown as Program[]) {
      if (this.known.has(p)) continue;
      this.known.add(p);
      this.waiting.add(p);
    }
    if (this.waiting.size) this.install();
  }

  /** Programs made since the last call are somebody else's to wait for (the next preset's, a streamed level's). */
  ignoreNew() {
    for (const p of (this.renderer.info.programs ?? []) as unknown as Program[]) this.known.add(p);
  }

  /** `by` draws in place of `material` until its program is ready. */
  standIn(material: THREE.Material, by: THREE.Material) {
    by.transparent = false;       // stays in the opaque pass, where its mesh was sorted
    by.blending = THREE.CustomBlending;
    by.blendSrc = THREE.SrcAlphaFactor;
    by.blendDst = THREE.OneMinusSrcAlphaFactor;
    this.stand.set(material, { by, fade: 0, plain: false });
  }

  /**
   * A stand-in for a material of finalizeMaterial() whose program is late: three's own standard shader with the same
   * colours, maps and transparency, without the surface detail. It compiles in a fraction of the time and leaves in one
   * frame, without a fade. Null for a material whose look or shape is made in its own shader.
   */
  plain(material: THREE.Material): THREE.Material | null {
    const m = material as THREE.MeshStandardMaterial;
    if (!m.isMeshStandardMaterial || !m.userData.cmPlain) return null;
    const by = new THREE.MeshStandardMaterial({
      name: `plain:${m.name}`, color: m.color, map: m.map, vertexColors: m.vertexColors, roughness: m.roughness, metalness: m.metalness,
      emissive: m.emissive, emissiveMap: m.emissiveMap, emissiveIntensity: m.emissiveIntensity, flatShading: m.flatShading, side: m.side,
      transparent: m.transparent, opacity: m.opacity, alphaTest: m.alphaTest, alphaMap: m.alphaMap, depthWrite: m.depthWrite,
      polygonOffset: m.polygonOffset, polygonOffsetFactor: m.polygonOffsetFactor, polygonOffsetUnits: m.polygonOffsetUnits, forceSinglePass: true,
    });
    this.stand.set(material, { by, fade: 0, plain: true });
    return by;
  }

  /** the material drawn in place of `material` for now */
  standInOf(material: THREE.Material) { return this.stand.get(material)?.by; }

  /** Is this material's program finished and ready to draw without a wait? */
  isReady(material: THREE.Material) { return !!this.programs(material)?.size && !this.blocked(material); }

  /** Per frame while pending: `reads` = programs whose uniforms may be read now, `dt` s since the last call. */
  poll(reads = 1, dt = 0) {
    // (a program deleted meanwhile, its material disposed, never reports ready: nothing draws with it any more)
    for (const p of this.waiting) if (!p.program) this.waiting.delete(p); else if (p.isReady()) { this.waiting.delete(p); this.finished.push(p); }
    for (let i = this.finished.length - 1; i >= 0; i--) if (!this.finished[i].program) this.finished.splice(i, 1);
    for (; reads > 0 && this.finished.length; reads--) {
      const p = this.finished[0];
      if (DEV_TOOLS) this.check(p);
      p.getUniforms();
      this.finished.shift();
    }
    for (const [m, s] of this.stand) {
      if (!dt || !this.isReady(m)) continue;
      s.fade += s.plain ? 1 : dt / FADE_S;
      s.by.opacity = Math.max(0, 1 - s.fade);
      if (s.fade >= 1) { this.stand.delete(m); s.by.dispose(); }
    }
    if (!this.pending && !this.stand.size) this.uninstall();
  }

  /** Before the first frame: a stand-in nobody has seen needs no fade when the real program is ready. */
  settle() {
    for (const [m, s] of this.stand) if (this.isReady(m)) { this.stand.delete(m); s.by.dispose(); }
    if (!this.pending && !this.stand.size) this.uninstall();
  }

  /** programs not ready to draw with */
  get pending() { return this.waiting.size + this.finished.length; }
  get active() { return this.direct !== null; }

  /** Resolve when every program of `materials` (default: all issued so far) can draw, or after `ms`. */
  async ready(materials?: Iterable<THREE.Material>, ms = Infinity) {
    const list = materials ? [...materials] : null, end = performance.now() + ms;
    for (;;) {
      this.poll(8);
      if ((list ? !list.some((m) => this.blocked(m)) : !this.pending) || performance.now() > end) return;
      await new Promise((r) => setTimeout(r, 8));
    }
  }

  /** three's own error check is off (it stalls on every first use): report a failed link here instead. */
  private check(p: Program) {
    const gl = this.renderer.getContext();
    if (!p.program || gl.getProgramParameter(p.program, gl.LINK_STATUS)) return;
    const logs = (gl.getAttachedShaders(p.program) ?? []).map((s) => gl.getShaderInfoLog(s)).join('\n');
    console.error(`shader ${p.name}: ${gl.getProgramInfoLog(p.program)}\n${logs}`);
  }
}
