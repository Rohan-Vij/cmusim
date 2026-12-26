import * as THREE from 'three';
import { bakeSteps, duskOrder, glint, KIND_NAMES, LAMP_KINDS, lampOn, type Lamp, type LampField, type LampKind, type Solids } from './lampField';

/**
 * Lamp registry (contract C4): every lamp in the scene, the baked lamp field they give (lampField.ts) and the nearest
 * ones for the pipeline's pooled point lights (glints on wet and smooth surfaces only; the field is the light itself).
 *
 * Lamps come only from scene metadata:
 *   - userData.lampHeads  on an InstancedMesh: object-space light positions, repeated per instance, with
 *                         userData.lampKind = their type (src/landscape/objects.ts); a head faces the object's front (-Z)
 *   - userData.lightPoints on any Object3D: world-space points, with userData.lampKind (default 'string') or lampKinds
 *                         (one per point) and userData.lightDirs = the way each faces (x, z) if it matters
 *
 * The scene is walked only when asked (construction, 'cmusim:scene-changed', a top-level object with lamps
 * that came or went, the first night frame) — never on a timer. The same walk hands every mesh
 * to `visit` (the pipeline adopts stray materials there), so there is exactly one traversal.
 *
 * nearest(): nearest-N by insertion into preallocated arrays (no per-call objects, no sort).
 */
export class LampRegistry {
  lamps: Lamp[] = [];
  /** the lamps that can glint: packed world positions x,y,z, and for each its colour, candela, range and dusk order */
  positions = new Float32Array(0);
  looks: { colour: THREE.Color; cd: number; range: number; order: number }[] = [];
  count = 0;
  /** walks of the scene so far */
  scans = 0;
  /** a scan has happened while it was night (the 'first night frame' rescan is done) */
  nightScanned = false;
  dirty = true;
  private readonly m = new THREE.Matrix4();
  private readonly v = new THREE.Vector3();
  private bestD = new Float64Array(0);
  private bestI = new Int32Array(0);
  /** the baked field: texture, world box (x0, z0, 1 / width, 1 / depth), and the height range of its lamps (y0, range) */
  readonly field = { texture: null as THREE.DataArrayTexture | null, box: new THREE.Vector4(), y0: 0, yr: 1, ms: 0 };
  private fieldSig = NaN;
  private baking: Generator<void, LampField | null> | null = null;
  /** bakes so far */
  bakes = 0;
  /** the ground's height and the buildings that stop light (setSite); without them lamps stand on flat, open ground */
  private site: { ground: (x: number, z: number) => number; solids: Solids } | null = null;

  constructor(private readonly scene: THREE.Scene, private readonly visit?: (mesh: THREE.Mesh) => void) {
    addEventListener('cmusim:scene-changed', this.onChanged);
  }

  private readonly onChanged = () => { this.dirty = true; };

  dispose() {
    removeEventListener('cmusim:scene-changed', this.onChanged);
  }

  setSite(ground: (x: number, z: number) => number, solids: Solids) {
    this.site = { ground, solids };
    this.fieldSig = NaN;
    this.dirty = true;
  }

  /** Does anything in these objects count as a lamp? */
  within(objects: THREE.Object3D[]): boolean {
    let found = false;
    for (const top of objects) top.traverse((o) => { if (o.userData.lightPoints || o.userData.lampHeads) found = true; });
    return found;
  }

  /** Walk the scene once: collect the lamps and visit every mesh. */
  scan(night = false) {
    const out: Lamp[] = [];
    const { m, v, visit } = this;
    this.scene.traverse((o) => {
      if (visit && (o as THREE.Mesh).isMesh) visit(o as THREE.Mesh);
      const ud = o.userData as { lightPoints?: THREE.Vector3[]; lightDirs?: THREE.Vector2[]; lampKinds?: LampKind[]; lampKind?: LampKind; lampHeads?: THREE.Vector3[] };
      if (ud.lightPoints?.length) {
        ud.lightPoints.forEach((p, i) => {
          const d = ud.lightDirs?.[i];
          out.push({ x: p.x, y: p.y, z: p.z, kind: ud.lampKinds?.[i] ?? ud.lampKind ?? 'string', fx: d?.x, fz: d?.y });
        });
        return;
      }
      const im = o as THREE.InstancedMesh;
      if (!ud.lampHeads?.length || !im.isInstancedMesh) return;
      im.updateWorldMatrix(true, false);
      for (let i = 0; i < im.count; i++) {
        im.getMatrixAt(i, m);
        m.premultiply(im.matrixWorld);
        const e = m.elements, l = Math.hypot(e[8], e[10]) || 1;
        for (const h of ud.lampHeads) {
          v.copy(h).applyMatrix4(m);
          out.push({ x: v.x, y: v.y, z: v.z, kind: ud.lampKind ?? 'lantern', fx: -e[8] / l, fz: -e[10] / l });
        }
      }
    });
    this.lamps = out;
    const near = out.filter((l) => LAMP_KINDS[l.kind].glint);
    this.positions = Float32Array.from(near.flatMap((l) => [l.x, l.y, l.z]));
    this.looks = near.map((l) => {
      const g = glint(l, this.site ? Math.max(0.3, l.y - this.site.ground(l.x, l.z)) : LAMP_KINDS[l.kind].h);
      return { colour: new THREE.Color(...LAMP_KINDS[l.kind].colour), ...g, order: l.kind === 'sports' ? -1 : duskOrder(l.x, l.z) };
    });
    this.count = near.length;
    this.scans++;
    this.dirty = false;
    if (night) this.nightScanned = true;
  }

  /** how far glint lamp i is on, for a night and the sports lights' switch */
  on(i: number, night: number, sports: number): number {
    const o = this.looks[i].order;
    return o < 0 ? sports : lampOn(o, night);
  }

  /**
   * Bake the lamp field, only when the lamps have changed (their order in the scene doesn't matter). The first one is done here
   * and now, behind the loading screen, and returns true; a later one runs in slices (step) and the old field stays until it is done.
   */
  bakeField(): boolean {
    let sum = this.lamps.length;
    for (const l of this.lamps) {
      const at = (Math.round(l.x * 4) * 73856093) ^ (Math.round(l.y * 4) * 19349663) ^ (Math.round(l.z * 4) * 83492791) ^ (KIND_NAMES.indexOf(l.kind) * 2654435);
      sum = (sum + Math.imul(at ^ (at >>> 15), 0x2c1b3c6d)) | 0;
    }
    if (sum === this.fieldSig) return false;
    this.fieldSig = sum;
    this.bakes++;
    this.baking = bakeSteps(this.lamps, this.site?.ground ?? null, this.site?.solids ?? null);
    this.field.ms = 0;
    return this.field.texture ? false : this.step(Infinity);
  }

  /** Go on with a bake for about `ms`. True when the new field has just come in. */
  step(ms: number): boolean {
    if (!this.baking) return false;
    const t0 = performance.now(), out = this.field;
    let s = this.baking.next();
    while (!s.done && performance.now() - t0 < ms) s = this.baking.next();
    out.ms += performance.now() - t0;
    if (!s.done) return false;
    this.baking = null;
    const f: LampField | null = s.value;
    out.texture?.dispose();
    out.texture = null;
    if (f) {
      const t = new THREE.DataArrayTexture(f.data as Uint8Array<ArrayBuffer>, f.w, f.h, 2);
      t.name = 'cm.lamp-field';
      t.format = THREE.RGBAFormat;
      t.type = THREE.UnsignedByteType;
      t.magFilter = t.minFilter = THREE.LinearFilter;
      t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
      t.generateMipmaps = false;
      t.needsUpdate = true;
      out.texture = t;
      out.box.set(f.x0, f.z0, 1 / (f.w * f.cell), 1 / (f.h * f.cell));
      out.y0 = f.y0; out.yr = f.yr;
    }
    return true;
  }

  /**
   * Indices of the `n` lamps nearest to (x, y, z), closest first, written into `idx`; squared
   * distances into `d2`. Returns how many were found (≤ n).
   */
  nearest(x: number, y: number, z: number, n: number, idx: Int32Array, d2: Float64Array): number {
    if (this.bestD.length < n) { this.bestD = new Float64Array(n); this.bestI = new Int32Array(n); }
    const bd = this.bestD, bi = this.bestI, p = this.positions;
    let found = 0;
    for (let i = 0, c = this.count; i < c; i++) {
      const dx = p[i * 3] - x, dy = p[i * 3 + 1] - y, dz = p[i * 3 + 2] - z;
      const d = dx * dx + dy * dy + dz * dz;
      if (found === n && d >= bd[n - 1]) continue;
      let j = found < n ? found++ : n - 1;
      while (j > 0 && bd[j - 1] > d) { bd[j] = bd[j - 1]; bi[j] = bi[j - 1]; j--; }
      bd[j] = d; bi[j] = i;
    }
    for (let k = 0; k < found; k++) { idx[k] = bi[k]; d2[k] = bd[k]; }
    return found;
  }
}
