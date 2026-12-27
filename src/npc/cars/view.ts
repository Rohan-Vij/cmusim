import * as THREE from 'three';
import { env } from '../../env';
import { rearView } from '../../render/rearView';
import { SHADOW_PROXY_LAYER } from '../../render/shadowPolicy';
import { BusService } from './buses';
import type { BusSigns } from './busSigns';
import { groundMaterial, LAMP, STRIDE, vehicleMaterials } from './material';
import { basis, MaskBoxes } from './mask';
import { SHORT, type VehicleModels } from './models';
import type { Places } from './places';
import type { Car, Traffic, VehicleType } from './sim';

/**
 * Draws the traffic. Every level of every model is one instanced mesh whose instances (matrix and three vectors, 28 floats)
 * live in one interleaved buffer, rewritten each frame with the vehicles in view: one upload and one draw per mesh that
 * has any. Vehicles are culled one by one. Beyond the second level all share two far shapes, drawn as far as the eye reaches
 * (about 60 triangles each); the same shapes, on the shadow-only layer, cast the shadows of the near ones.
 */

/** distances (m, at a 60 degree lens) up to which the detailed and the simple model are drawn */
export interface ViewLevels { near: number; mid: number; shadow: number; pools: number }

class Batch {
  readonly mesh: THREE.InstancedMesh;
  readonly data: Float32Array;
  readonly buffer: THREE.InstancedInterleavedBuffer;
  private readonly range = { start: 0, count: 0 };
  n = 0;
  constructor(geometry: THREE.BufferGeometry, material: THREE.Material, readonly max: number, name: string, share?: Batch) {
    const b = (this.buffer = share?.buffer ?? new THREE.InstancedInterleavedBuffer(new Float32Array(max * STRIDE), STRIDE, 1));
    this.data = b.array as Float32Array;
    b.setUsage(THREE.DynamicDrawUsage);
    geometry.setAttribute('iA', new THREE.InterleavedBufferAttribute(b, 4, 16));
    geometry.setAttribute('iB', new THREE.InterleavedBufferAttribute(b, 4, 20));
    geometry.setAttribute('iC', new THREE.InterleavedBufferAttribute(b, 4, 24));
    const m = (this.mesh = new THREE.InstancedMesh(geometry, material, 0));
    // the matrix is the first 16 floats of the same buffer
    m.instanceMatrix = new THREE.InterleavedBufferAttribute(b, 16, 0) as unknown as THREE.InstancedBufferAttribute;
    m.name = name;
    m.frustumCulled = false;
    m.matrixAutoUpdate = false;
    m.count = 0;
    m.visible = false;
  }
  flush(n = this.n) {
    this.mesh.count = n;
    this.mesh.visible = n > 0;
    if (!n) return;
    const r = this.buffer.updateRanges;
    r.length = 0;
    this.range.start = 0; this.range.count = n * STRIDE;
    r.push(this.range);
    this.buffer.needsUpdate = true;
  }
}

/** what the view remembers of a vehicle between frames */
interface Seen { id: number; level: number; hx: number; hy: number; roll: number; rollV: number; pitch: number; pitchV: number; dark: number; paint: number; paint2: number; shirt: number; rnd: number }

const PAINTS = ['#e9eaea', '#e9eaea', '#d9dbdc', '#17181a', '#17181a', '#1f2124', '#55585c', '#6c7074', '#a9adb1', '#b4b7ba', '#1f3a63', '#2c4d78', '#7c1519', '#8f1d1d', '#23402f', '#8b8371', '#5a3320'];
const SCOOTERS = ['#7fb0ae', '#c8443b', '#e8e2d2', '#22252a', '#d9b13c'];
const BOXES = ['#e8e9e7', '#e8e9e7', '#d8d4c6', '#28497c', '#7a2a24', '#3f6b4c'];
const SHIRTS = ['#23262c', '#5b616b', '#8a8f96', '#223a5e', '#6d2630', '#2f5a45', '#c9c5ba', '#8c6a3f', '#4a3c66', '#b8bcc2'];
const pack = (list: string[]) => Float32Array.from(list, (c) => parseInt(c.slice(1), 16));
const P = { paint: pack(PAINTS), scooter: pack(SCOOTERS), box: pack(BOXES), shirt: pack(SHIRTS), white: 0xe6e8e8, blue: 0x24487d };

const NEVER = 1e6;

/** beyond this (m, 60 degree lens) a car is under 6 px: not worth a place in the mask of moving things */
const MASK_FAR = 700;

export class TrafficView {
  readonly group = new THREE.Group();
  levels: ViewLevels = { near: 45, mid: 170, shadow: 70, pools: 260 };
  private readonly lod0: Batch[] = [];
  private readonly glass: (Batch | null)[] = [];
  private readonly lod1: Batch[] = [];
  private readonly far: Batch[] = [];
  private readonly shade: Batch[] = [];
  /** model index per vehicle type; the articulated rear is the one after its front */
  private readonly model: number[] = [];
  readonly solid: THREE.Material;
  private readonly ground: { mesh: THREE.InstancedMesh; a: THREE.InstancedInterleavedBuffer; data: Float32Array; max: number };
  private readonly range = { start: 0, count: 0 };
  private readonly seen: Seen[] = [];
  private readonly scale: number;
  private readonly frustum = new THREE.Frustum();
  private readonly pm = new THREE.Matrix4();
  private readonly materials: THREE.Material[] = [];
  private readonly mask: MaskBoxes;
  /** the scheduled buses' destination signs */
  signs: BusSigns | null = null;
  private nG = 0;
  private tick = 0;
  drawn = 0;

  constructor(private readonly sim: Traffic, private readonly places: Places, types: VehicleType[], models: VehicleModels, readonly capacity: number) {
    this.scale = models.scale;
    this.group.name = 'npc-cars';
    this.mask = new MaskBoxes(capacity + 64, places.slots);
    this.group.userData.maskProxy = this.mask.mesh;
    const { solid, glass } = vehicleMaterials();
    this.materials.push(solid, glass);
    this.solid = solid;
    const add = (b: Batch, order = 0) => { b.mesh.receiveShadow = order === 0; b.mesh.renderOrder = order; this.group.add(b.mesh); return b; };
    for (const t of types) {
      this.model.push(this.lod0.length);
      for (const id of t.joint ? [`${t.id}_a`, `${t.id}_b`] : [t.id]) {
        const m = models.byId.get(id)!;
        const near = add(new Batch(m.lod0, solid, 48, `npc-${id}`));
        this.lod0.push(near);
        this.glass.push(m.glass ? add(new Batch(m.glass, glass, 48, `npc-${id}-glass`, near), 3) : null);
        this.lod1.push(add(new Batch(m.lod1!, solid, 128, `npc-${id}-1`)));
      }
    }
    for (const id of ['far_car', 'far_box']) {
      const g = models.byId.get(id)!.lod0;
      this.far.push(add(new Batch(g, solid, capacity + 32, `npc-${id}`)));
      const s = new Batch(shadowGeometry(g), solid, 96, `npc-${id}-shadow`);
      s.mesh.layers.set(SHADOW_PROXY_LAYER);
      s.mesh.castShadow = true;
      // culled by the shadow policy only (the near cascade): the sphere is everywhere
      s.mesh.frustumCulled = true;
      s.mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
      s.mesh.userData.dynamic = true;
      s.mesh.userData.shadowCascade = 'near';
      this.shade.push(s);
      this.group.add(s.mesh);
    }
    const q = new THREE.PlaneGeometry(2, 2, 1, 1).rotateX(-Math.PI / 2), max = (capacity + 32) * 2;
    const a = new THREE.InstancedInterleavedBuffer(new Float32Array(max * 12), 12, 1);
    a.setUsage(THREE.DynamicDrawUsage);
    const g = new THREE.InstancedBufferGeometry();
    g.setIndex(q.index); g.setAttribute('position', q.getAttribute('position'));
    g.setAttribute('gA', new THREE.InterleavedBufferAttribute(a, 4, 0));
    g.setAttribute('gB', new THREE.InterleavedBufferAttribute(a, 4, 4));
    g.setAttribute('gC', new THREE.InterleavedBufferAttribute(a, 4, 8));
    g.instanceCount = 0;
    const gm = groundMaterial();
    this.materials.push(gm);
    const mesh = new THREE.Mesh(g, gm) as unknown as THREE.InstancedMesh;
    mesh.name = 'npc-car-ground'; mesh.frustumCulled = false; mesh.renderOrder = 1; mesh.matrixAutoUpdate = false; mesh.visible = false;
    this.ground = { mesh, a, data: a.array as Float32Array, max };
    this.group.add(mesh);
  }

  /** everything drawn once, off screen order kept: for the background compile */
  showAll(on: boolean) {
    for (const o of this.group.children) o.visible = on;
  }

  private look(c: Car): Seen {
    let s = this.seen[c.slot];
    if (!s) s = this.seen[c.slot] = { id: -1, level: 2, hx: 0, hy: 0, roll: 0, rollV: 0, pitch: 0, pitchV: 0, dark: 0, paint: 0, paint2: 0, shirt: 0, rnd: 0 };
    if (s.id !== c.id) {
      const k = c.look, t = c.type;
      s.id = c.id; s.level = 2; s.roll = s.rollV = s.pitch = s.pitchV = s.hx = s.hy = 0;
      s.rnd = ((k >>> 4) & 4095) / 4096;
      s.dark = 0.12 + 0.3 * s.rnd;
      s.shirt = P.shirt[(k >>> 16) % P.shirt.length];
      const pale = t.kind === 'bus' || t.id === 'boxtruck' || (t.id === 'van' && (k & 15) < 12);
      s.paint = pale ? P.white : t.kind === 'bike' ? P.scooter[(k >>> 8) % P.scooter.length] : P.paint[(k >>> 8) % P.paint.length];
      s.paint2 = t.kind === 'bus' ? P.blue : P.box[(k >>> 20) % P.box.length];
    }
    return s;
  }

  /** One instance into a batch: origin (three.js x, y, z), forward (hx, hy) with slopes ahead and to the right. */
  private put(b: Batch, x: number, y: number, z: number, hx: number, hy: number, gf: number, gr: number, sx: number, sy: number, sz: number,
    wheel: number, steer: number, bits: number, doors: number, s: Seen, front: number, rear: number, roll: number, pitch: number) {
    if (b.n >= b.max) return;
    const d = b.data, o = b.n++ * STRIDE;
    basis(d, o, x, y, z, hx, hy, gf, gr, sx, sy, sz);
    d[o + 16] = wheel; d[o + 17] = steer; d[o + 18] = bits; d[o + 19] = doors;
    d[o + 20] = s.paint; d[o + 21] = s.paint2; d[o + 22] = s.shirt; d[o + 23] = s.rnd;
    d[o + 24] = front; d[o + 25] = rear; d[o + 26] = roll; d[o + 27] = pitch;
  }

  private patch(x: number, y: number, z: number, hx: number, hy: number, hl: number, hw: number, gf: number, gr: number, dark: number, light: number, red: number) {
    const G = this.ground;
    if (this.nG >= G.max) return;
    const d = G.data, o = this.nG++ * 12;
    d[o] = x; d[o + 1] = y; d[o + 2] = z; d[o + 3] = Math.atan2(hx, hy);
    d[o + 4] = hl; d[o + 5] = hw; d[o + 6] = gf; d[o + 7] = gr;
    d[o + 8] = dark; d[o + 9] = light; d[o + 10] = red; d[o + 11] = 0;
  }

  update(dt: number, camera: THREE.PerspectiveCamera, time: number) {
    const { sim, places, frustum, levels } = this, { p1, p2 } = places, U = this.scale, inv = 1 / U;
    camera.updateMatrixWorld();
    frustum.setFromProjectionMatrix(this.pm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const e = camera.matrixWorld.elements, cx = e[12], cy = e[13], cz = e[14];
    const zoom = Math.tan((camera.fov * Math.PI) / 360) / 0.5774;
    for (const b of this.lod0) b.n = 0;
    for (const b of this.lod1) b.n = 0;
    for (const b of this.far) b.n = 0;
    for (const b of this.shade) b.n = 0;
    this.nG = 0; this.drawn = 0; this.tick++;
    this.mask.begin();
    this.signs?.begin();
    const night = env.night, rain = env.precipIntensity > 0.08 && env.precipitation !== 'none', planes = frustum.planes;
    // light on the road: as bright as the picture is exposed for
    const pool = 0.55 * Math.max(0, Math.min(1, (night - 0.15) * 1.6)) / Math.max(env.exposure, 0.2);
    const cars = sim.cars;
    for (let i = 0; i < cars.length; i++) {
      const c = cars[i], t = c.type, k = c.slot;
      if (k >= places.slots) continue;
      const s = this.look(c);
      // out of sight and far away: its place every fourth frame is enough
      const ox = places.x[k] - cx, oz = -places.y[k] - cz, away = ox * ox + oz * oz;
      const back = t.fo + t.wb / 2, R = t.length * 0.5 + 2;
      let inside = true;
      const fresh = s.hx === 0 && s.hy === 0;
      if (!fresh) for (let q = 0; q < 6 && inside; q++) { const pl = planes[q], n = pl.normal; inside = n.x * places.x[k] + n.y * places.z[k] - n.z * places.y[k] + pl.constant > -R - 6; }
      // (or in the race car's mirror, where it is small)
      const mirrored = !inside && rearView.sees(places.x[k], places.z[k], -places.y[k], R + 6);
      inside ||= mirrored;
      if (!inside && away > 16000 && ((this.tick + k) & 3) !== 0) continue;
      const up = places.z[k] - cy;
      places.place(c, !fresh && away + up * up > 120 * 120);
      const h = places.z[k], gf = places.slope;
      const hx0 = fresh ? p1.hx : s.hx, hy0 = fresh ? p1.hy : s.hy;
      s.hx = p1.hx; s.hy = p1.hy;
      if (fresh) this.mask.forget(k);
      if (!inside && away > 10000) continue;

      const X = p1.x, Z = -p1.y, dx = X - cx, dy = h + 1 - cy, dz = Z - cz, dist = Math.sqrt(dx * dx + dy * dy + dz * dz) * zoom;
      const near = dist < levels.shadow;
      if (!inside && !near) continue;
      const f0 = c.on[0], gr = f0.cross ? f0.cross[Math.max(0, Math.min(f0.n - 1, Math.round(c.s / f0.ds)))] : 0;

      // the map's edge: what is still (or already) beyond it is not drawn
      let ahead = -NEVER, behind = NEVER, back2 = NEVER, ahead2 = -NEVER;
      const last = c.on[c.on.length - 1], sl = c.odo - c.on0[c.on0.length - 1];
      if (last.edgeIn && !last.innerIn && sl < t.length + 1) { behind = sl - back; if (t.joint) back2 = sl - t.joint; }
      if (f0.edgeOut && !f0.innerOut && c.s > f0.len - 1) { ahead = c.s - f0.len - back; if (t.joint) ahead2 = c.s - f0.len - t.joint; }

      // level, with some give so that it does not flicker between two
      const L0 = levels.near * (s.level === 0 ? 1.08 : 1), L1 = levels.mid * (s.level <= 1 ? 1.06 : 1);
      const level = mirrored ? (dist < L1 * rearView.scale ? 1 : 2) : dist < L0 ? 0 : dist < L1 ? 1 : 2;
      s.level = level;

      // lamps
      const on = night > s.dark || rain, half = ((time * 1.45 + s.rnd) % 1) < 0.55;
      let bits = 0;
      if (on) bits = LAMP.DRIVE | LAMP.TAIL;
      if (c.brake) bits |= LAMP.BRAKE;
      if (half && (c.signal < 0 || c.hazard)) bits |= LAMP.LEFT;
      if (half && (c.signal > 0 || c.hazard)) bits |= LAMP.RIGHT;
      if (c.honk > 0 && ((c.honk * 5) % 1) < 0.5) bits |= LAMP.FLASH;
      if (t.kind === 'bus') { bits |= LAMP.SIGN; if (night > 0.2) bits |= LAMP.CABIN; }

      // the body on its springs
      if (level < 2 && dt > 0) {
        const yaw = (hx0 * p1.hy - hy0 * p1.hx) / dt, soft = t.kind === 'bus' ? 0.006 : t.kind === 'bike' ? 0 : 0.0085;
        const wantR = Math.max(-0.05, Math.min(0.05, -yaw * c.v * soft)), wantP = Math.max(-0.035, Math.min(0.045, -c.a * soft));
        const h1 = Math.min(dt, 0.04);
        s.rollV += ((wantR - s.roll) * 55 - s.rollV * 8) * h1; s.roll += s.rollV * h1;
        s.pitchV += ((wantP - s.pitch) * 55 - s.pitchV * 7) * h1; s.pitch += s.pitchV * h1;
      } else { s.roll = s.pitch = s.rollV = s.pitchV = 0; }
      const wheel = (c.odo / t.wheelR) % 6.2831853, m = this.model[c.typeIndex];
      // (a bus kneels to the kerb while its doors are open)
      const roll = t.kind === 'bike' ? 0 : c.service ? s.roll - 0.03 * c.doors : s.roll;

      if (inside) {
        this.drawn++;
        if (c.v > 0.05 && dist < MASK_FAR) {
          const L = t.joint ?? t.length, mid = back - L / 2;
          this.mask.add(k * 2, this.tick, X + p1.hx * mid, h + gf * mid, Z - p1.hy * mid, p1.hx, p1.hy, gf, gr, t.width, t.height, L);
          if (t.joint) {
            const L2 = t.length - t.joint, g = L2 / 2;
            this.mask.add(k * 2 + 1, this.tick, p2.x - p2.hx * g, h - gf * (t.joint - back + g), -(p2.y - p2.hy * g), p2.hx, p2.hy, gf, gr, t.width, t.height, L2);
          }
        }
        if (level < 2) {
          const B = level ? this.lod1 : this.lod0;
          this.put(B[m], X, h, Z, p1.hx, p1.hy, gf, gr, inv, inv, inv, wheel, p1.steer, bits, c.doors, s, ahead * U, behind * U, roll, s.pitch);
          if (c.service) this.signs?.add(BusService.signNow(c.service), p1, h, gf, gr, roll, s.pitch, ahead, behind, dist, cx, cz);
          if (t.joint) {
            const z2 = sim.heightAt(c, t.axle3!), len = t.axle3! - t.joint, zj = h + gf * -(t.joint - back);
            this.put(B[m + 1], p2.x, zj, -p2.y, p2.hx, p2.hy, (zj - z2) / len, gr, inv, inv, inv, wheel, 0, bits, c.doors, s, ahead2 * U, back2 * U, roll * 0.7, 0);
          }
        }
        if (dist < 260) this.patch(X + p1.hx * (back - (t.joint ?? t.length) / 2), h, Z - p1.hy * (back - (t.joint ?? t.length) / 2), p1.hx, p1.hy,
          (t.joint ?? t.length) / 2 + 0.25, t.width / 2 + 0.3, gf, gr, t.kind === 'bike' ? 0.3 : 0.62, 0, 0);
        if (on && pool > 0.01 && dist < levels.pools && ahead < -NEVER / 2) {
          const q = back + 6.4;
          this.patch(X + p1.hx * q, h + gf * q, Z - p1.hy * q, p1.hx, p1.hy, 6.6, 3.1, gf, gr, 0, pool * (t.kind === 'bike' ? 0.5 : 1), 0);
        }
      }
      // far shapes: the last level, and the shadow of the near ones
      const box = t.kind === 'van' || t.kind === 'bus' ? 1 : 0;
      for (let pass = level === 2 && inside ? 0 : 1; pass < (near ? 2 : 1); pass++) {
        // (the shadow is drawn with three's own depth material, which takes the positions as they are: SHORT goes into the matrix)
        const B = pass ? this.shade[box] : this.far[box], L = t.joint ?? t.length, mid = back - L / 2, inv = (pass ? SHORT : 1) / U;
        this.put(B, X + p1.hx * mid, h + gf * mid, Z - p1.hy * mid, p1.hx, p1.hy, gf, gr, t.width * inv, t.height * inv, L * inv, 0, 0, bits, 0, s,
          ((ahead + mid) / L) * U, ((behind + mid) / L) * U, 0, 0);
        if (t.joint) {
          const L2 = t.length - t.joint, g = L2 / 2;
          this.put(B, p2.x - p2.hx * g, h - gf * (t.joint - back + g), -(p2.y - p2.hy * g), p2.hx, p2.hy, gf, gr, t.width * inv, t.height * inv, L2 * inv, 0, 0, bits & ~LAMP.DRIVE, 0, s,
            ((ahead2 - g) / L2) * U, ((back2 - g) / L2) * U, 0, 0);
        }
      }
      if (t.joint && inside && dist < 260) this.patch(p2.x - p2.hx * 4.1, h - gf * (t.joint - back + 4.1), -(p2.y - p2.hy * 4.1), p2.hx, p2.hy, 4.3, 1.55, gf, gr, 0.62, 0, 0);
    }
    for (let i = 0; i < this.lod0.length; i++) { this.lod0[i].flush(); this.glass[i]?.flush(this.lod0[i].n); this.lod1[i].flush(); }
    for (const b of this.far) b.flush();
    for (const b of this.shade) b.flush();
    this.mask.end();
    this.signs?.end();
    const G = this.ground;
    (G.mesh.geometry as unknown as THREE.InstancedBufferGeometry).instanceCount = this.nG;
    G.mesh.visible = this.nG > 0;
    if (this.nG) { const r = G.a.updateRanges; r.length = 0; this.range.count = this.nG * 12; r.push(this.range); G.a.needsUpdate = true; }
  }

  draws() { let n = 0; for (const o of this.group.children) if (o.visible) n++; return n; }

  dispose() {
    this.mask.dispose();
    this.signs?.dispose();
    for (const o of this.group.children) (o as THREE.Mesh).geometry.dispose();
    for (const m of this.materials) m.dispose();
  }
}

/** the same arrays under a geometry of its own (its instances are others) */
function shadowGeometry(g: THREE.BufferGeometry) {
  const s = new THREE.BufferGeometry();
  for (const k of Object.keys(g.attributes)) if (!/^i[ABC]$/.test(k)) s.setAttribute(k, g.attributes[k]);
  s.setIndex(g.index);
  s.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  return s;
}
