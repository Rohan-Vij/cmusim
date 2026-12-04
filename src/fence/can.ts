/**
 * The spray can in the painter's hand, and where the spray leaves it. One InstancedMesh draws every can on screen
 * (the local player's and remote painters'), one draw call and one program however many people paint.
 *
 * - Third person (and other players): the can sits in the right fist, placed from the avatar's hand_R / forearm_R
 *   bones each frame the way the cinematic painter holds it (src/cinematic/fence.ts): upright when the forearm is
 *   level, along the facing when the arm hangs; the nozzle is the top of its cap.
 * - First person: the can is held at the lower right of the view, its cap leaning toward the aim point.
 * The mist (src/fence/tool.ts) runs from that nozzle to the hit point; the aim itself still comes from the camera.
 */
import * as THREE from 'three';

/** the bones a held can follows (src/avatar/avatar.ts `bone()`) */
export interface BoneSource { bone(name: string): THREE.Bone | null; readonly yaw?: number }

/** can body radius and height (m), cap height; the nozzle is the top of the cap */
const R = 0.033, H = 0.19, CAP = 0.035;
const NOZZLE_UP = H / 2 + CAP - 0.005;
/** first person: the can's place in the view (camera space, m: right, up, forward) */
const VIEW = new THREE.Vector3(0.15, -0.17, -0.38);

/** One merged can: metal body (fixed grey), a paint band and the cap in the instance colour (colour attribute < 0). */
function canGeometry(): THREE.BufferGeometry {
  const parts: [THREE.BufferGeometry, number][] = [
    [new THREE.CylinderGeometry(R, R, H, 14), 0.78],
    [new THREE.CylinderGeometry(R * 1.02, R * 1.02, H * 0.47, 14, 1, true), -1],
    [new THREE.CylinderGeometry(R * 0.6, R * 0.8, CAP, 12).translate(0, H / 2 + CAP / 2, 0), -1],
  ];
  const pos: number[] = [], nrm: number[] = [], col: number[] = [], idx: number[] = [];
  for (const [g, c] of parts) {
    const base = pos.length / 3;
    const p = g.getAttribute('position'), n = g.getAttribute('normal');
    for (let i = 0; i < p.count; i++) {
      pos.push(p.getX(i), p.getY(i), p.getZ(i));
      nrm.push(n.getX(i), n.getY(i), n.getZ(i));
      col.push(c, c, c);
    }
    const ix = g.getIndex()!;
    for (let i = 0; i < ix.count; i++) idx.push(base + ix.getX(i));
    g.dispose();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  return g;
}

const Y = new THREE.Vector3(0, 1, 0);

export class SprayCans {
  readonly mesh: THREE.InstancedMesh;
  private n = 0;
  private readonly bones = new WeakMap<BoneSource, { hand: THREE.Bone; fore: THREE.Bone } | null>();
  private readonly hand = new THREE.Vector3();
  private readonly fore = new THREE.Vector3();
  private readonly dir = new THREE.Vector3();
  private readonly up = new THREE.Vector3();
  private readonly side = new THREE.Vector3();
  private readonly ref = new THREE.Vector3();
  private readonly pos = new THREE.Vector3();
  private readonly m4 = new THREE.Matrix4();
  private readonly q = new THREE.Quaternion();
  private readonly col = new THREE.Color();

  constructor(max = 8) {
    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.32, metalness: 0.55, vertexColors: true, name: 'spray-can' });
    // painted parts carry colour -1: they take the instance colour, the metal keeps its own grey
    mat.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <color_vertex>', `
#include <color_vertex>
#ifdef USE_INSTANCING_COLOR
  vColor.xyz = color.x < 0.0 ? instanceColor.xyz : color.xyz;
#endif`);
    };
    mat.customProgramCacheKey = () => 'spray-can';
    this.mesh = new THREE.InstancedMesh(canGeometry(), mat, max);
    this.mesh.name = 'fence-cans';
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.setColorAt(0, this.col.set(0xffffff)); // creates instanceColor before the first compile
    this.mesh.count = 0;
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.userData.dynamic = true;
    this.mesh.userData.collider = false;
  }

  /** start a frame: no cans */
  begin(): void { this.n = 0; }

  /** end a frame: draw the cans placed since begin() */
  end(): void {
    const m = this.mesh;
    m.count = this.n;
    m.visible = this.n > 0;
    if (this.n) {
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }
  }

  /**
   * A can in an avatar's right fist. Writes the nozzle (world) and the can's axis (cap direction) and returns true,
   * or false when the avatar has no skinned rig to hold it (not loaded, or far: its rigid LOD has no bones).
   */
  inHand(av: BoneSource, color: number, nozzle: THREE.Vector3, axis?: THREE.Vector3): boolean {
    let b = this.bones.get(av);
    if (b === undefined) {
      const hand = av.bone('hand_R'), fore = av.bone('forearm_R');
      b = hand && fore ? { hand, fore } : null;
      if (b) this.bones.set(av, b); // not cached while missing: the model may still be loading
    }
    if (!b) return false;
    b.hand.updateWorldMatrix(true, false);
    b.fore.updateWorldMatrix(true, false);
    this.hand.setFromMatrixPosition(b.hand.matrixWorld);
    this.fore.setFromMatrixPosition(b.fore.matrixWorld);
    const dir = this.dir.subVectors(this.hand, this.fore);
    if (dir.lengthSq() < 1e-8) return false;
    dir.normalize(); // along the forearm, to the fingers
    // the can stands square to the forearm: up when the arm is level, forward along the facing when it hangs
    const yaw = av.yaw ?? 0;
    const hang = Math.abs(dir.y);
    this.ref.set(Math.sin(yaw) * hang, 1 - hang, Math.cos(yaw) * hang);
    const up = this.up.copy(this.ref).addScaledVector(dir, -this.ref.dot(dir));
    if (up.lengthSq() < 1e-6) up.copy(Y).addScaledVector(dir, -dir.y);
    up.normalize();
    this.pos.copy(this.hand).addScaledVector(dir, 0.07).addScaledVector(up, -0.02);
    this.put(this.pos, up, dir, color);
    nozzle.copy(this.pos).addScaledVector(up, NOZZLE_UP).addScaledVector(dir, 0.015);
    axis?.copy(up);
    return true;
  }

  /** First person: the can at the lower right of the view, its cap leaning toward `aim` (or ahead). Writes the nozzle. */
  inView(camera: THREE.Camera, aim: THREE.Vector3 | null, color: number, nozzle: THREE.Vector3): void {
    camera.updateMatrixWorld();
    const pos = this.pos.copy(VIEW);
    // a narrow (portrait) view: in from the right edge, so the whole can shows
    const pc = camera as THREE.PerspectiveCamera;
    if (pc.isPerspectiveCamera) pos.x = Math.min(VIEW.x, -VIEW.z * Math.tan((pc.fov * Math.PI) / 360) * pc.aspect * 0.62);
    pos.applyMatrix4(camera.matrixWorld);
    const camQ = camera.getWorldQuaternion(this.q);
    const fwd = this.dir.set(0, 0, -1).applyQuaternion(camQ);
    const camUp = this.side.set(0, 1, 0).applyQuaternion(camQ);
    // the cap leans forward to the aim: mostly up in the view, a third of the way toward the target
    const toward = aim ? this.ref.subVectors(aim, pos).normalize() : this.ref.copy(fwd);
    const up = this.up.copy(camUp).multiplyScalar(0.75).addScaledVector(toward, 0.55).normalize();
    const along = this.hand.copy(fwd).addScaledVector(up, -fwd.dot(up)).normalize();
    this.put(pos, up, along, color);
    nozzle.copy(pos).addScaledVector(up, NOZZLE_UP);
  }

  /** an instance with its y axis along `up` and z along `along` (unit, square to each other) */
  private put(pos: THREE.Vector3, up: THREE.Vector3, along: THREE.Vector3, color: number): void {
    if (this.n >= this.mesh.instanceMatrix.count) return;
    const x = this.fore.crossVectors(up, along).normalize();
    const z = this.side.crossVectors(x, up);
    this.m4.makeBasis(x, up, z).setPosition(pos);
    this.mesh.setMatrixAt(this.n, this.m4);
    this.mesh.setColorAt(this.n, this.col.setHex(color));
    this.n++;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.dispose();
  }
}
