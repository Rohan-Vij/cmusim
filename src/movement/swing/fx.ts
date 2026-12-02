import * as THREE from 'three';
import type { SwingFxSink } from './mode';

const SEGMENTS = 14;
const PUFFS = 4;
const PUFF_LIFE = 0.32;

/**
 * Web rendering: a thin camera-facing ribbon from the hand to the anchor (SEGMENTS segments, with a parabolic
 * sag that grows when the rope is slack and a slight wobble while the web is still flying) and a small puff
 * that pops at the anchor when a web sticks. One shared transparent MeshBasicMaterial (one program, compiled in
 * the loader's warm-up because both meshes stay in the scene with an empty draw range), no shadows, nothing
 * allocated per frame. Idle puffs are hidden, so an idle web costs no draw call. Group name 'swing-fx', userData.dynamic (C5).
 */
export class SwingFx implements SwingFxSink {
  readonly group = new THREE.Group();
  private readonly rope: THREE.Mesh;
  private readonly ropeGeo = new THREE.BufferGeometry();
  private readonly ropePos: Float32Array;
  private readonly puffs: { mesh: THREE.Mesh; mat: THREE.MeshBasicMaterial; t: number }[] = [];
  private readonly pts: THREE.Vector3[] = Array.from({ length: SEGMENTS + 1 }, () => new THREE.Vector3());
  private readonly camPos = new THREE.Vector3();
  private readonly tan = new THREE.Vector3();
  private readonly side = new THREE.Vector3();
  private readonly toCam = new THREE.Vector3();
  private clock = 0;
  private nextPuff = 0;

  constructor(color = 0xe4e4de) {
    this.group.name = 'swing-fx';
    this.group.userData.dynamic = true;
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.92, side: THREE.DoubleSide, depthWrite: false });
    this.ropePos = new Float32Array((SEGMENTS + 1) * 2 * 3);
    this.ropeGeo.setAttribute('position', new THREE.BufferAttribute(this.ropePos, 3).setUsage(THREE.DynamicDrawUsage));
    const idx: number[] = [];
    for (let i = 0; i < SEGMENTS; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    this.ropeGeo.setIndex(idx);
    this.ropeGeo.setDrawRange(0, 0);
    this.rope = new THREE.Mesh(this.ropeGeo, mat);
    this.rope.name = 'swing-web';
    this.rope.frustumCulled = false;
    this.rope.castShadow = false;
    this.rope.receiveShadow = false;
    this.rope.userData.collider = false;
    this.rope.renderOrder = 2;
    this.group.add(this.rope);
    const puffGeo = new THREE.IcosahedronGeometry(1, 1);
    for (let i = 0; i < PUFFS; i++) {
      // same material type and flags as the rope: one program
      const pm = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false });
      const mesh = new THREE.Mesh(puffGeo, pm);
      mesh.name = 'swing-puff';
      mesh.visible = false;
      mesh.userData.collider = false;
      mesh.castShadow = false;
      this.group.add(mesh);
      this.puffs.push({ mesh, mat: pm, t: PUFF_LIFE });
    }
  }

  puff(at: THREE.Vector3) {
    const p = this.puffs[this.nextPuff++ % PUFFS];
    p.t = 0;
    p.mesh.visible = true;
    p.mesh.position.copy(at);
    p.mesh.rotation.set(Math.random() * 6.28, Math.random() * 6.28, 0);
  }

  update(hand: THREE.Vector3, anchor: THREE.Vector3 | null, tip: number, slack: number, camera: THREE.Camera, dt: number) {
    this.clock += dt;
    for (const p of this.puffs) {
      if (p.t >= PUFF_LIFE) { p.mesh.visible = false; continue; }
      p.t += dt;
      const u = Math.min(1, p.t / PUFF_LIFE);
      p.mesh.scale.setScalar(0.15 + 0.75 * Math.sqrt(u));
      p.mat.opacity = 0.75 * (1 - u) * (1 - u);
    }
    if (!anchor || tip <= 0) { this.ropeGeo.setDrawRange(0, 0); return; }
    camera.getWorldPosition(this.camPos);
    const pts = this.pts;
    const len = hand.distanceTo(anchor);
    // sag: a little when taut, more when slack or flying; a fading wobble while the web travels
    const sag = len * (0.012 + 0.08 * Math.min(1, slack));
    const wob = tip < 1 ? 0.35 * (1 - tip) : 0;
    for (let i = 0; i <= SEGMENTS; i++) {
      const u = (i / SEGMENTS) * tip;
      const p = pts[i].lerpVectors(hand, anchor, u);
      p.y -= sag * 4 * u * (1 - u);
      if (wob) { const w = Math.sin(u * 22 - this.clock * 30) * wob * u; p.x += w; p.z -= w * 0.5; }
    }
    for (let i = 0; i <= SEGMENTS; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(SEGMENTS, i + 1)];
      this.tan.subVectors(b, a).normalize();
      this.toCam.subVectors(this.camPos, pts[i]);
      const d = this.toCam.length();
      this.side.crossVectors(this.tan, this.toCam).normalize();
      // ~2 cm thick up close, never thinner than ~1.5 px far away
      const half = Math.max(0.012, d * 0.0011);
      const o = i * 6;
      const q = pts[i];
      this.ropePos[o] = q.x - this.side.x * half; this.ropePos[o + 1] = q.y - this.side.y * half; this.ropePos[o + 2] = q.z - this.side.z * half;
      this.ropePos[o + 3] = q.x + this.side.x * half; this.ropePos[o + 4] = q.y + this.side.y * half; this.ropePos[o + 5] = q.z + this.side.z * half;
    }
    (this.ropeGeo.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
    this.ropeGeo.setDrawRange(0, SEGMENTS * 6);
  }

  dispose() {
    this.ropeGeo.dispose();
    (this.rope.material as THREE.Material).dispose();
    this.puffs[0]?.mesh.geometry.dispose();
    for (const p of this.puffs) p.mat.dispose();
    this.group.removeFromParent();
  }
}
