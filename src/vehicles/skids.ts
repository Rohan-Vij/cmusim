/**
 * What sliding tyres leave: black marks on the road (one ring of quads, the oldest go first; each fades after a minute and a half) and puffs of smoke (one instanced
 * draw). One Skids serves every race car near you, your own and other players'. Nothing is drawn or updated while nobody slides.
 */
import * as THREE from 'three';
import { env } from '../env';
import type { BuggyBody, BuggyWorld } from './physics';

const QUADS = 1400, HALF = 0.085, STEP = 0.16, PUFFS = 40, LIFE = 0.9;
/** s a mark lies there, and how long its fading takes */
const STAY = 60, FADE = 30;
interface Trail { x: number; y: number; z: number; nx: number; nz: number; a: number; on: boolean }
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _c = new THREE.Color();

export class Skids {
  readonly group = new THREE.Group();
  private readonly pos = new Float32Array(QUADS * 12);
  private readonly alpha = new Float32Array(QUADS * 4);
  private readonly born = new Float32Array(QUADS * 4);
  private readonly now = { value: 0 };
  private last = 0;
  private readonly marks: THREE.Mesh;
  private next = 0;
  private count = 0;
  private readonly trails = new WeakMap<BuggyBody, Trail[]>();
  private readonly smoke: THREE.InstancedMesh;
  private readonly puffs = Array.from({ length: PUFFS }, () => ({ x: 0, y: 0, z: 0, vx: 0, vz: 0, t: LIFE, k: 0 }));
  private puff = 0;
  private wait = 0;

  constructor() {
    this.group.name = 'skids';
    this.group.userData.dynamic = true;
    const g = new THREE.BufferGeometry(), idx = new Uint16Array(QUADS * 6);
    for (let i = 0; i < QUADS; i++) idx.set([0, 1, 2, 2, 1, 3].map((k) => i * 4 + k), i * 6);
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('alpha', new THREE.BufferAttribute(this.alpha, 1).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('born', new THREE.BufferAttribute(this.born, 1).setUsage(THREE.DynamicDrawUsage));
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    const uniforms = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {}]);
    uniforms.uNow = this.now;
    // it darkens what is there: no light of its own to work out
    this.marks = new THREE.Mesh(g, new THREE.ShaderMaterial({
      name: 'skid-marks', uniforms, fog: true, transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -3,
      vertexShader: `attribute float alpha;\nattribute float born;\nuniform float uNow;\nvarying float vA;\n#include <fog_pars_vertex>\nvoid main() {\n  vA = alpha * clamp( ( ${STAY + FADE}.0 - uNow + born ) / ${FADE}.0, 0.0, 1.0 );\n  vec4 mvPosition = viewMatrix * vec4( position, 1.0 );\n  gl_Position = projectionMatrix * mvPosition;\n  #include <fog_vertex>\n}`,
      fragmentShader: 'varying float vA;\n#include <fog_pars_fragment>\nvoid main() {\n  float a = vA;\n#if defined( USE_FOG ) && defined( FOG_EXP2 )\n  a *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );\n#endif\n  gl_FragColor = vec4( 0.004, 0.004, 0.005, a );\n}',
    }));
    this.marks.frustumCulled = false; this.marks.visible = false; this.marks.renderOrder = 2;
    const tex = puffTexture();
    this.smoke = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ name: 'tyre-smoke', map: tex, transparent: true, depthWrite: false, opacity: 0.5 }), PUFFS);
    this.smoke.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < PUFFS; i++) this.smoke.setColorAt(i, _c.set(1, 1, 1));
    this.smoke.frustumCulled = false; this.smoke.visible = false; this.smoke.renderOrder = 3;
    for (const o of [this.marks, this.smoke]) { o.userData.collider = false; o.castShadow = o.receiveShadow = false; this.group.add(o); }
  }

  /** for the loader's shader warm-up */
  warm(on: boolean) { this.marks.visible = this.smoke.visible = on; }

  /** Once a frame per race car that is in reach. */
  add(b: BuggyBody, world: BuggyWorld, dt: number) {
    const sp = b.spec, s = Math.sin(b.yaw), c = Math.cos(b.yaw);
    let tr = this.trails.get(b);
    if (!tr) this.trails.set(b, (tr = sp.wheels.map(() => ({ x: 0, y: 0, z: 0, nx: 0, nz: 0, a: 0, on: false }))));
    const wet = Math.max(env.wetness, env.snowCover), hard = b.grip > 0.8 ? 1 : 0;
    this.wait -= dt;
    for (let i = 0; i < sp.wheels.length; i++) {
      const w = sp.wheels[i], k = (w.steer ? b.tyres.front : b.tyres.rear) * (b.grounded && !b.tipped ? 1 : 0), t = tr[i];
      // (soft ground and water take no rubber)
      const a = k > 0.25 ? 0.62 * k * hard * (1 - 0.8 * wet) : 0;
      if (a < 0.04) { t.on = false; } else {
        const x = b.pos.x - s * w.fwd + c * w.x, z = b.pos.z - c * w.fwd - s * w.x, dx = x - t.x, dz = z - t.z, d = Math.hypot(dx, dz);
        if (!t.on || d > 4) Object.assign(t, { x, z, y: b.groundAt(world, x, z, b.pos.y) + 0.025, nx: 0, nz: 0, a: 0, on: true });
        else if (d >= STEP) {
          const nx = -dz / d, nz = dx / d, y = b.groundAt(world, x, z, b.pos.y) + 0.025;
          if (!t.nx && !t.nz) { t.nx = nx; t.nz = nz; }
          this.quad(t, x, y, z, nx, nz, a);
          Object.assign(t, { x, y, z, nx, nz, a });
        }
      }
      if (k > 0.55 && this.wait <= 0 && Math.hypot(b.v, b.vLat) > 5 && wet < 0.9) {
        const p = this.puffs[this.puff = (this.puff + 1) % PUFFS];
        p.x = b.pos.x - s * w.fwd + c * w.x; p.z = b.pos.z - c * w.fwd - s * w.x; p.y = b.pos.y + 0.12; p.t = 0; p.k = k * (1 - 0.6 * wet);
        p.vx = (-s * b.v + c * b.vLat) * 0.22; p.vz = (-c * b.v - s * b.vLat) * 0.22;
      }
    }
    if (this.wait <= 0) this.wait = 0.045;
  }

  private quad(t: Trail, x: number, y: number, z: number, nx: number, nz: number, a: number) {
    const i = this.next, p = this.pos, o = i * 12;
    this.next = (i + 1) % QUADS; this.count = Math.min(QUADS, this.count + 1);
    p[o] = t.x - t.nx * HALF; p[o + 1] = t.y; p[o + 2] = t.z - t.nz * HALF;
    p[o + 3] = t.x + t.nx * HALF; p[o + 4] = t.y; p[o + 5] = t.z + t.nz * HALF;
    p[o + 6] = x - nx * HALF; p[o + 7] = y; p[o + 8] = z - nz * HALF;
    p[o + 9] = x + nx * HALF; p[o + 10] = y; p[o + 11] = z + nz * HALF;
    this.alpha[i * 4] = this.alpha[i * 4 + 1] = t.a; this.alpha[i * 4 + 2] = this.alpha[i * 4 + 3] = a;
    this.born.fill(this.now.value, i * 4, i * 4 + 4); this.last = this.now.value;
    const g = this.marks.geometry, bo = g.getAttribute('born') as THREE.BufferAttribute, pa = g.getAttribute('position') as THREE.BufferAttribute, al = g.getAttribute('alpha') as THREE.BufferAttribute;
    pa.addUpdateRange(o, 12); al.addUpdateRange(i * 4, 4); bo.addUpdateRange(i * 4, 4);
    bo.needsUpdate = pa.needsUpdate = al.needsUpdate = true;
    g.setDrawRange(0, this.count * 6);
    this.marks.visible = true;
  }

  /** Once a frame, after the cars. */
  update(dt: number, cam: THREE.Camera) {
    let live = false;
    this.now.value += dt;
    if (this.count && this.now.value - this.last > STAY + FADE) { this.marks.visible = false; this.count = this.next = 0; }
    for (let i = 0; i < PUFFS; i++) {
      const p = this.puffs[i];
      if (p.t >= LIFE) { if (this.smoke.visible) this.smoke.setMatrixAt(i, _m.makeScale(0, 0, 0)); continue; }
      live = true;
      p.t += dt; p.x += p.vx * dt; p.z += p.vz * dt; p.y += 0.5 * dt;
      const u = Math.min(1, p.t / LIFE), size = (0.35 + 1.5 * u) * Math.min(1, (1 - u) * 3) * (0.5 + 0.5 * p.k);
      // toward black it would show as soot: it thins by shrinking, and takes the light of the day
      const l = 0.18 + 0.7 * (1 - env.night);
      this.smoke.setColorAt(i, _c.setRGB(l, l, l * 1.02));
      this.smoke.setMatrixAt(i, _m.compose(_p.set(p.x, p.y + size * 0.3, p.z), _q.copy(cam.quaternion), _s.setScalar(size)));
    }
    this.smoke.visible = live;
    if (live) { this.smoke.instanceMatrix.needsUpdate = true; this.smoke.instanceColor!.needsUpdate = true; }
  }

  dispose() {
    this.group.removeFromParent();
    for (const o of [this.marks, this.smoke]) { o.geometry.dispose(); const m = o.material as THREE.MeshBasicMaterial; m.map?.dispose(); m.dispose(); }
    this.smoke.dispose();
  }
}

function puffTexture() {
  const n = 64, d = new Uint8Array(n * n * 4);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const x = (i + 0.5) / n * 2 - 1, y = (j + 0.5) / n * 2 - 1, r = Math.hypot(x, y), lump = 0.85 + 0.15 * Math.sin(5 * x + 3 * y) * Math.cos(4 * y - 2 * x);
    d.set([255, 255, 255, 255 * Math.max(0, 1 - r) ** 1.4 * lump], (j * n + i) * 4);
  }
  const t = new THREE.DataTexture(d, n, n);
  t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  return t;
}
