/**
 * Thunderstorm lightning: Poisson-timed strikes with multi-stroke flicker, plus a jagged,
 * branching bolt ribbon (cloud-to-ground strikes) drawn far out in the storm. Buffers are
 * preallocated; a strike rewrites them in place.
 */
import * as THREE from 'three';

const MAX_POINTS = 220;           // polyline vertices across main channel + branches
const MAX_SEGS = MAX_POINTS;
const VERTS_PER_SEG = 4;

const vert = /* glsl */ `
attribute float aCore;   // -1..1 across the ribbon
attribute float aBright;
varying float vCore;
varying float vBright;
void main() {
  vCore = aCore;
  vBright = aBright;
  gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
}`;
const frag = /* glsl */ `
uniform float uFlash;
varying float vCore;
varying float vBright;
void main() {
  float x = abs(vCore);
  float core = 1.0 - smoothstep(0.0, 0.18, x);
  float glow = exp(-x * x * 6.0) * 0.35;
  vec3 c = vec3(0.85, 0.88, 1.0) * (core * 6.0 + glow * 1.5) * vBright * uFlash;
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class Lightning {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  /** current flash 0..1 */
  flash = 0;
  readonly dir = new THREE.Vector3(0, 0.3, -1).normalize();
  private t = 99;          // seconds since strike start
  private strokes = [0, 0.09, 0.21, 0.33];
  private strokeAmp = [1, 0.6, 0.8, 0.4];
  private nStrokes = 1;
  private amp = 1;
  private hold = 0;        // testing: hold the flash at peak this many seconds
  private next = 4;
  private boltVisible = false;
  private warmFrames = 3;
  private readonly px = new Float32Array(MAX_POINTS);
  private readonly py = new Float32Array(MAX_POINTS);
  private readonly pz = new Float32Array(MAX_POINTS);
  private readonly pw = new Float32Array(MAX_POINTS); // width
  private readonly pb = new Float32Array(MAX_POINTS); // brightness
  private readonly segA = new Uint16Array(MAX_SEGS);
  private readonly segB = new Uint16Array(MAX_SEGS);
  private nPts = 0;
  private nSegs = 0;
  private readonly pos: THREE.BufferAttribute;
  private readonly core: THREE.BufferAttribute;
  private readonly bright: THREE.BufferAttribute;
  private readonly tmpA = new THREE.Vector3();
  private readonly tmpB = new THREE.Vector3();
  private readonly tmpS = new THREE.Vector3();
  private readonly tmpV = new THREE.Vector3();

  constructor() {
    const g = new THREE.BufferGeometry();
    this.pos = new THREE.BufferAttribute(new Float32Array(MAX_SEGS * VERTS_PER_SEG * 3), 3);
    this.core = new THREE.BufferAttribute(new Float32Array(MAX_SEGS * VERTS_PER_SEG), 1);
    this.bright = new THREE.BufferAttribute(new Float32Array(MAX_SEGS * VERTS_PER_SEG), 1);
    for (const a of [this.pos, this.core, this.bright]) a.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', this.pos);
    g.setAttribute('aCore', this.core);
    g.setAttribute('aBright', this.bright);
    const idx = new Uint16Array(MAX_SEGS * 6);
    for (let s = 0; s < MAX_SEGS; s++) {
      const v = s * 4;
      idx.set([v, v + 1, v + 2, v + 2, v + 1, v + 3], s * 6);
    }
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    g.setDrawRange(0, 0);
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
      name: 'LightningBolt', vertexShader: vert, fragmentShader: frag,
      uniforms: { uFlash: { value: 0 } },
      transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false, side: THREE.DoubleSide,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 5;
    this.mesh.material.visible = false; // material, not mesh: compiled by the loader with the scene (see precip.ts)
    this.mesh.name = 'LightningBolt';
  }

  /** force a strike now; `hold` keeps the flash at full brightness for that many seconds (screenshots) */
  strike(cam: THREE.Vector3, cloudBase: number, hold = 0, azimuthDeg?: number) {
    this.t = 0;
    this.hold = hold;
    this.nStrokes = 1 + Math.floor(Math.random() * 4);
    for (let i = 1; i < 4; i++) { this.strokes[i] = this.strokes[i - 1] + 0.05 + Math.random() * 0.12; this.strokeAmp[i] = 0.35 + Math.random() * 0.65; }
    const az = azimuthDeg != null ? azimuthDeg * Math.PI / 180 + (Math.random() - 0.5) * 0.3 : Math.random() * Math.PI * 2;
    const ground = hold > 0 || Math.random() < 0.55; // otherwise in-cloud sheet lightning
    const dist = ground ? 1800 + Math.random() * 1600 : 2500 + Math.random() * 4000;
    this.amp = ground ? 0.75 + Math.random() * 0.25 : 0.35 + Math.random() * 0.35;
    this.dir.set(Math.sin(az), Math.min(0.6, cloudBase / dist), -Math.cos(az)).normalize();
    this.boltVisible = ground;
    if (ground) this.buildBolt(cam, az, dist, cloudBase);
  }

  update(dt: number, rate: number, cam: THREE.Vector3, cloudBase: number, visibility: number) {
    if (rate > 0.05) {
      this.next -= dt;
      if (this.next <= 0) {
        this.strike(cam, cloudBase);
        this.next = -Math.log(1 - Math.random() * 0.98) * (60 / rate);
      }
    } else this.next = 2 + Math.random() * 4;

    if (this.hold > 0) { this.hold -= dt; this.flash = this.amp; }
    else {
      this.t += dt;
      let f = 0;
      for (let i = 0; i < this.nStrokes; i++) {
        const s = this.t - this.strokes[i];
        if (s >= 0) f = Math.max(f, this.strokeAmp[i] * Math.exp(-s / 0.045));
      }
      // faint afterglow
      if (this.t < 0.8) f = Math.max(f, 0.12 * (1 - this.t / 0.8));
      this.flash = f * this.amp;
    }
    const show = this.boltVisible && this.flash > 0.02;
    // the first real frames draw the (empty, drawRange 0) bolt so its program exists for the pipeline's targets
    const warm = dt > 0 && this.warmFrames > 0;
    if (warm) this.warmFrames--;
    this.mesh.material.visible = show || warm;
    if (show) {
      // haze dims distant bolts
      const vis = THREE.MathUtils.clamp(visibility / 3000, 0.25, 1);
      this.mesh.material.uniforms.uFlash.value = Math.min(1, this.flash * 1.4) * vis;
    }
  }

  private buildBolt(cam: THREE.Vector3, az: number, dist: number, cloudBase: number) {
    const top = Math.min(cloudBase, 1400) + 50;
    const bx = cam.x + Math.sin(az) * dist, bz = cam.z - Math.cos(az) * dist;
    const groundY = cam.y - 40;
    // main channel: random walk downward with occasional kinks
    this.nPts = 0; this.nSegs = 0;
    const n = 90;
    let x = bx + (Math.random() - 0.5) * 300, z = bz + (Math.random() - 0.5) * 300;
    const ex = bx, ez = bz;
    let prev = this.addPt(x, groundY + top, z, 7, 1);
    const branchFrom: number[] = [];
    for (let i = 1; i <= n; i++) {
      const f = i / n;
      const y = groundY + top * (1 - f);
      x += (ex - x) / (n - i + 1) + (Math.random() - 0.5) * 34;
      z += (ez - z) / (n - i + 1) + (Math.random() - 0.5) * 34;
      const cur = this.addPt(x, y, z, 7 - 3 * f, 1);
      this.addSeg(prev, cur);
      if (i > 6 && i < n * 0.75 && Math.random() < 0.07) branchFrom.push(cur);
      prev = cur;
    }
    // branches: thinner, dimmer, fizzle out
    for (const b of branchFrom) {
      if (this.nPts > MAX_POINTS - 30) break;
      let bx2 = this.px[b], by2 = this.py[b], bz2 = this.pz[b];
      const dAz = az + Math.PI / 2 + (Math.random() - 0.5) * Math.PI;
      const dx = Math.sin(dAz), dz = -Math.cos(dAz);
      const len = 8 + Math.floor(Math.random() * 18);
      let p = b;
      for (let k = 0; k < len; k++) {
        bx2 += dx * 14 + (Math.random() - 0.5) * 26;
        bz2 += dz * 14 + (Math.random() - 0.5) * 26;
        by2 -= 10 + Math.random() * 18;
        const fade = 1 - k / len;
        const q = this.addPt(bx2, by2, bz2, 3.2 * fade + 0.8, 0.55 * fade + 0.1);
        this.addSeg(p, q);
        p = q;
      }
    }
    this.writeRibbon(cam);
  }

  private addPt(x: number, y: number, z: number, w: number, b: number) {
    const i = this.nPts++;
    this.px[i] = x; this.py[i] = y; this.pz[i] = z; this.pw[i] = w; this.pb[i] = b;
    return i;
  }
  private addSeg(a: number, b: number) {
    if (this.nSegs >= MAX_SEGS) return;
    this.segA[this.nSegs] = a; this.segB[this.nSegs] = b; this.nSegs++;
  }

  /** camera-facing quads per segment (camera barely moves during a flash) */
  private writeRibbon(cam: THREE.Vector3) {
    const P = this.pos.array as Float32Array, C = this.core.array as Float32Array, B = this.bright.array as Float32Array;
    const a = this.tmpA, b = this.tmpB, side = this.tmpS, v = this.tmpV;
    for (let s = 0; s < this.nSegs; s++) {
      const i = this.segA[s], j = this.segB[s];
      a.set(this.px[i], this.py[i], this.pz[i]);
      b.set(this.px[j], this.py[j], this.pz[j]);
      v.copy(a).add(b).multiplyScalar(0.5).sub(cam);
      side.copy(b).sub(a).cross(v).normalize();
      const glow = 4; // ribbon is wider than the core: the shader draws a soft halo
      const wa = this.pw[i] * glow, wb = this.pw[j] * glow;
      const o = s * 12;
      P[o] = a.x - side.x * wa; P[o + 1] = a.y - side.y * wa; P[o + 2] = a.z - side.z * wa;
      P[o + 3] = a.x + side.x * wa; P[o + 4] = a.y + side.y * wa; P[o + 5] = a.z + side.z * wa;
      P[o + 6] = b.x - side.x * wb; P[o + 7] = b.y - side.y * wb; P[o + 8] = b.z - side.z * wb;
      P[o + 9] = b.x + side.x * wb; P[o + 10] = b.y + side.y * wb; P[o + 11] = b.z + side.z * wb;
      const c = s * 4;
      C[c] = -1; C[c + 1] = 1; C[c + 2] = -1; C[c + 3] = 1;
      B[c] = B[c + 1] = this.pb[i]; B[c + 2] = B[c + 3] = this.pb[j];
    }
    this.pos.needsUpdate = this.core.needsUpdate = this.bright.needsUpdate = true;
    this.mesh.geometry.setDrawRange(0, this.nSegs * 6);
  }
}
