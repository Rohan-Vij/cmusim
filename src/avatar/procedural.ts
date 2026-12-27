import * as THREE from 'three';

/**
 * Procedural layers on top of the clip pose of one avatar (src/avatar/avatar.ts runs them after ClipPlayer.update):
 *
 *   sense(state, dt)  every frame, any LOD: reads the motion off the player state (local or remote alike: only
 *                     position, velocity, grounded, mode, heading and pitch) and integrates the springs
 *   apply(dt)         skinned level only: bends the bones the clip just wrote
 *
 * - Look: the head, neck and a little of the chest turn toward the view direction (state.heading / pitch: the local
 *   player's camera, a remote player's own camera), not past the shoulder (fades out looking backwards).
 * - Lean: a bank into turns from the path's curvature (atan of v * omega / g) and a lean with the acceleration
 *   (forward speeding up, back when stopping); returned as model angles (`bank`, `pitch`) plus a share on the spine.
 * - Landing: a crouch that scales with the fall speed (a hop dips a few cm, a drop from a height much deeper and
 *   slower), a critically damped spring; the hips drop and a two-bone IK keeps each foot where the clip put it.
 * - Crouching: `squat` holds the same bend for as long as the player crouches.
 * - Take-off: `hold` (m) keeps the body on the ground for the first frames of a jump while the clip's crouch
 *   extends (the controller launches at once; the push-off is shown instead of skipped). The avatar lowers the model.
 * - Slopes: the grade along the travel, from the ground-height change per metre moved; the feet follow the slope
 *   plane (raised in front going uphill, lowered behind), the hips drop to keep the lower foot in reach, the planted
 *   soles tilt with the ground. Stairs read as their average ramp (no per-step foot placement).
 * Allocation-free: module temporaries and per-avatar vectors only.
 */

const UP = new THREE.Vector3(0, 1, 0);
const SIDE = new THREE.Vector3(1, 0, 0);
const FRONT = new THREE.Vector3(0, 0, 1);
const G = 9.81;
const D = Math.PI / 180;

/** look: largest head turn (rad), the view angle where it starts fading and where it's gone (looking backwards) */
const LOOK_MAX = 72 * D, LOOK_FADE0 = 100 * D, LOOK_FADE1 = 135 * D;
/** look pitch: dead zone (rad, the camera usually looks a little down at the player), share, limit */
const PITCH_DEAD = 0.12, PITCH_SHARE = 0.6, PITCH_MAX = 0.42;
/** bank: share of the physical lean angle, limit (rad); acceleration lean: rad per m/s², limits */
const BANK_SHARE = 0.55, BANK_MAX = 0.2, ACC_LEAN = 0.009, ACC_FWD = 0.13, ACC_BACK = 0.11;
/** landing: fall speed (m/s) under which nothing shows, crouch depth (m) per m/s above it, deepest crouch (m) */
const LAND_MIN = 1.6, LAND_PER = 0.023, LAND_MAX = 0.26;
/** crouching (C / Ctrl): how far the hips drop (m), the fold of the back and how far the arms come forward (rad) */
const SQUAT = 0.5, SQUAT_FOLD = 0.62, SQUAT_ARMS = 0.45;
/** slope: the largest grade the feet follow */
const GRADE_MAX = 0.45;

const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _qa = new THREE.Quaternion();
const _qb = new THREE.Quaternion();
const _qp = new THREE.Quaternion();
const _qf = new THREE.Quaternion();
const _r0 = new THREE.Quaternion();
const _r2 = new THREE.Quaternion();
const _pa = new THREE.Vector3();
const _pb = new THREE.Vector3();
const _pc = new THREE.Vector3();
const _ax0 = new THREE.Vector3();
const _ax1 = new THREE.Vector3();
const _u = new THREE.Vector3();
const _w = new THREE.Vector3();
const _t = new THREE.Vector3();
const _side = new THREE.Vector3();
const _fwd = new THREE.Vector3();
const _up = new THREE.Vector3();
const _rootQ = new THREE.Quaternion();
const _rootP = new THREE.Vector3();
const _qh = new THREE.Quaternion();
const _scale = new THREE.Vector3();

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const smoothstep = (a: number, b: number, x: number) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
/** exponential approach factor for a rate (1/s) over dt */
const ease = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);

/** A bone and the model's up / side axes in its parent's rest frame (a rotation about a model axis, as the
 *  authoring script's rot(): premultiply the local quaternion). */
interface Joint {
  bone: THREE.Bone;
  up: THREE.Vector3;
  side: THREE.Vector3;
  front: THREE.Vector3;
}

interface Leg {
  thigh: THREE.Bone;
  shin: THREE.Bone;
  foot: THREE.Bone;
  /** where the ankle goes (world) and the sole's world rotation to keep */
  target: THREE.Vector3;
  footQ: THREE.Quaternion;
}

export interface MotionSense {
  /** view yaw relative to the body (rad, + = to the body's left) and pitch (rad, + = up); look weight 0..1 */
  lookYaw: number;
  lookPitch: number;
  look: number;
}

export class MotionLayer {
  /** model-level lean the avatar adds: roll into turns, pitch with the acceleration (rad) */
  bank = 0;
  pitch = 0;
  /** take-off hold: lower the model this much (m) */
  hold = 0;
  /** landing crouch (m) and its rate */
  crouch = 0;
  private crouchV = 0;
  /** crouching: what it eases to (set each frame) and where it is, 0..1; `upright`: no fold (first person: the back would be in the view) */
  crouching = false;
  upright = false;
  squat = 0;
  private crouchW = 14;
  /** grade along the travel (rise per metre) */
  grade = 0;
  /** smoothed look angles */
  private lookYaw = 0;
  private lookPitch = 0;
  /** twist the upper body by this (rad) about the spine (first person: the legs go where the body moves) */
  twist = 0;
  /** the look's (src/avatar/wearLook.ts bearing): arms held off a broad body or a coat, the left one also off a bag, a stoop (rad) */
  spread = 0;
  left = 0;
  stoop = 0;

  private readonly hips: Joint | null;
  private readonly spine: Joint | null;
  private readonly chest: Joint | null;
  private readonly neck: Joint | null;
  private readonly head: Joint | null;
  private readonly arms: Joint[] = [];
  private readonly legs: Leg[] = [];
  /** the hips' down direction in its parent's frame (the hips bone's position track lives there) */
  private readonly hipsDown = new THREE.Vector3(0, -1, 0);

  // sensing state
  private primed = false;
  private wasGrounded = true;
  private airVy = 0;
  private airT = 0;
  private holdT = -1;
  private holdY = 0;
  private velYaw = 0;
  private omega = 0;
  private prevSpeed = 0;
  private acc = 0;
  private prevY = 0;
  private readonly prevXZ = new THREE.Vector2();

  private readonly root: THREE.Object3D;

  constructor(root: THREE.Object3D) {
    this.root = root;
    const byName = new Map<string, THREE.Bone>();
    root.traverse((o) => { if ((o as THREE.Bone).isBone) byName.set(o.name, o as THREE.Bone); });
    root.updateMatrixWorld(true);
    root.getWorldQuaternion(_rootQ).invert();
    const joint = (name: string): Joint | null => {
      const bone = byName.get(name);
      if (!bone) return null;
      // the parent's rest orientation relative to the avatar root (the model frame)
      const parent = bone.parent ?? root;
      parent.getWorldQuaternion(_q);
      _q.premultiply(_rootQ).invert();
      return { bone, up: UP.clone().applyQuaternion(_q), side: SIDE.clone().applyQuaternion(_q), front: FRONT.clone().applyQuaternion(_q) };
    };
    this.hips = joint('hips');
    this.spine = joint('spine');
    this.chest = joint('chest');
    this.neck = joint('neck');
    this.head = joint('head');
    for (const s of ['L', 'R']) {
      const a = joint(`upper_arm_${s}`);
      if (a) this.arms.push(a);
      const thigh = byName.get(`thigh_${s}`), shin = byName.get(`shin_${s}`), foot = byName.get(`foot_${s}`);
      if (thigh && shin && foot) this.legs.push({ thigh, shin, foot, target: new THREE.Vector3(), footQ: new THREE.Quaternion() });
    }
    if (this.hips) {
      (this.hips.bone.parent ?? root).getWorldQuaternion(_q);
      _q.premultiply(_rootQ).invert();
      this.hipsDown.set(0, -1, 0).applyQuaternion(_q);
    }
  }

  /** Forget the motion history (a teleport, a new avatar). */
  reset() {
    this.primed = false;
    this.squat = this.crouching ? 1 : 0;
    this.crouch = this.crouchV = this.hold = this.bank = this.pitch = this.omega = this.acc = 0;
    this.holdT = -1;
  }

  /**
   * Read this frame's motion. `yaw`: the model's facing (three.js rotation.y); `look`: 0..1 how much the head
   * follows the view (0 in first person, driving, swinging); `onFoot`: the walk mode (landings, slopes, take-off).
   */
  sense(p: THREE.Vector3, v: THREE.Vector3, grounded: boolean, heading: number, pitch: number, yaw: number,
    onFoot: boolean, look: number, dt: number) {
    const hs = Math.hypot(v.x, v.z);
    if (!this.primed || dt <= 0) {
      this.primed = true;
      this.wasGrounded = grounded;
      this.prevY = p.y;
      this.prevXZ.set(p.x, p.z);
      this.prevSpeed = hs;
      this.velYaw = Math.atan2(v.x, v.z);
      return;
    }
    dt = Math.min(dt, 0.1);

    // bank into turns: the path's turn rate (from the velocity direction) times the speed, as a lean angle
    const vy = Math.atan2(v.x, v.z);
    const raw = hs > 0.8 ? wrap(vy - this.velYaw) / dt : 0;
    this.velYaw = vy;
    this.omega += (clamp(raw, -12, 12) - this.omega) * ease(8, dt);
    const bankTo = onFoot || hs > 3 ? -Math.atan((this.omega * hs) / G) * BANK_SHARE * smoothstep(0.8, 2.5, hs) : 0;
    this.bank += (clamp(bankTo, -BANK_MAX, BANK_MAX) - this.bank) * ease(7, dt);

    // lean with the acceleration along the travel (speeding up: forward; braking: back)
    const a = (hs - this.prevSpeed) / dt;
    this.prevSpeed = hs;
    this.acc += (clamp(a, -40, 40) - this.acc) * ease(9, dt);
    const pitchTo = onFoot && grounded ? clamp(this.acc * ACC_LEAN, -ACC_BACK, ACC_FWD) : 0;
    this.pitch += (pitchTo - this.pitch) * ease(8, dt);

    // landing: the fall speed just before touching down sets the crouch
    if (!grounded) {
      this.airT += dt;
      this.airVy = Math.min(this.airVy, v.y);
    }
    if (grounded && !this.wasGrounded && onFoot && this.airT > 0.12) {
      const impact = -this.airVy;
      if (impact > LAND_MIN) {
        let depth = Math.min(LAND_MAX, 0.02 + LAND_PER * (impact - LAND_MIN));
        depth *= 1 - 0.35 * smoothstep(3, 7, hs); // running landings roll through
        this.crouchW = 16 - 7 * (depth / LAND_MAX);
        this.crouchV += depth * this.crouchW * Math.E;
      }
    }
    if (grounded) { this.airT = 0; this.airVy = 0; }
    // critically damped spring back to standing (substeps: stable at any frame time)
    const n = Math.ceil(dt / (1 / 120));
    const h = dt / n, w = this.crouchW;
    for (let i = 0; i < n; i++) {
      this.crouchV += (-w * w * this.crouch - 2 * w * this.crouchV) * h;
      this.crouch += this.crouchV * h;
    }
    if (this.crouch < 0) { this.crouch = 0; this.crouchV = Math.max(0, this.crouchV); }
    if (Math.abs(this.crouch) < 1e-4 && Math.abs(this.crouchV) < 1e-3) this.crouch = this.crouchV = 0;

    // (as the eye does: src/player/motor.ts cameraHeight)
    this.squat += ((this.crouching && onFoot ? 1 : 0) - this.squat) * ease(12, dt);
    if (this.squat < 1e-3 && !this.crouching) this.squat = 0;

    // take-off: hold the body down while the jump clip's crouch extends (the controller has already launched)
    if (!grounded && this.wasGrounded && onFoot && v.y > 1.5) { this.holdT = 0; this.holdY = p.y; }
    if (this.holdT >= 0) {
      this.holdT += dt;
      const rise = Math.max(0, p.y - this.holdY);
      this.hold = Math.min(0.45, rise) * (1 - smoothstep(0.04, 0.15, this.holdT));
      if (this.holdT > 0.15 || grounded) { this.holdT = -1; this.hold = 0; }
    }
    this.wasGrounded = grounded;

    // slope: rise per metre along the travel while walking on the ground; kept while standing (slowly fading)
    const dx = p.x - this.prevXZ.x, dz = p.z - this.prevXZ.y, dyp = p.y - this.prevY;
    const moved = Math.hypot(dx, dz);
    this.prevXZ.set(p.x, p.z);
    this.prevY = p.y;
    if (onFoot && grounded && hs > 0.5 && moved > 1e-4 && moved < 2) {
      // the grade along the body's facing: the travel's grade times how much the travel is along the facing
      const along = (dx * Math.sin(yaw) + dz * Math.cos(yaw)) / moved;
      const g = clamp(dyp / moved, -1, 1) * along;
      this.grade += (clamp(g, -GRADE_MAX, GRADE_MAX) - this.grade) * ease(5, dt);
    } else {
      this.grade -= this.grade * ease(grounded && onFoot ? 0.4 : 4, dt);
    }

    // look toward the view, not past the shoulder
    const rel = wrap(heading + Math.PI - yaw);
    const fade = 1 - smoothstep(LOOK_FADE0, LOOK_FADE1, Math.abs(rel));
    const yawTo = clamp(rel, -LOOK_MAX, LOOK_MAX) * fade * look;
    const pd = Math.abs(pitch) > PITCH_DEAD ? pitch - Math.sign(pitch) * PITCH_DEAD : 0;
    const pitchLook = clamp(pd * PITCH_SHARE, -PITCH_MAX, PITCH_MAX) * look;
    this.lookYaw += (yawTo - this.lookYaw) * ease(5, dt);
    this.lookPitch += (pitchLook - this.lookPitch) * ease(5, dt);
  }

  /** Bend the bones the clips just posed (call after ClipPlayer.update, skinned level only). */
  apply() {
    const ly = this.lookYaw, lp = this.lookPitch, tw = this.twist, sq = this.squat;
    const c = this.crouch * (1 - 0.6 * sq), fold = sq * (this.upright ? 0.15 : SQUAT_FOLD);
    // upper body: the look (yaw shared chest / neck / head, pitch neck / head), the first-person twist, the
    // acceleration lean on the spine and the landing's forward fold
    const lean = this.pitch * 0.6 + c * 1.6 + fold;
    turn(this.spine, 'up', -0.3 * tw);
    turn(this.spine, 'side', lean * 0.5);
    turn(this.chest, 'up', 0.18 * ly - 0.4 * tw);
    turn(this.chest, 'side', lean * 0.5);
    turn(this.neck, 'up', 0.32 * ly - 0.3 * tw);
    turn(this.neck, 'side', -0.35 * lp - c * 0.6 - fold * 0.35);
    turn(this.head, 'up', 0.5 * ly);
    turn(this.head, 'side', -0.65 * lp - c * 0.4 - fold * 0.55);
    if (this.spread || this.left) for (let i = 0; i < this.arms.length; i++) turn(this.arms[i], 'front', i ? -this.spread : this.spread + this.left); // (left, right)
    if (this.stoop) { turn(this.chest, 'side', this.stoop); turn(this.neck, 'side', -0.3 * this.stoop); turn(this.head, 'side', -0.6 * this.stoop); }
    if (c > 0 || sq > 0) for (const arm of this.arms) turn(arm, 'side', -c * 1.2 - sq * SQUAT_ARMS); // the arms come forward to balance

    // legs: a landing crouch and the slope, with the feet kept on their targets
    const g = this.grade;
    if (!this.hips || this.legs.length < 2 || (c < 1e-3 && sq < 1e-3 && Math.abs(g) < 0.02)) return;
    const hips = this.hips.bone;
    const rig = hips.parent ?? this.root;
    // world matrices of the clip pose: the avatar and its parents, then every bone (read straight from matrixWorld
    // below: getWorldPosition / getWorldQuaternion would recompute the parent chain on every call)
    rig.updateWorldMatrix(true, false);
    hips.updateMatrixWorld(true);
    this.root.matrixWorld.decompose(_rootP, _rootQ, _scale);
    rig.matrixWorld.decompose(_t, _qh, _scale);
    _qh.multiply(hips.quaternion); // the hips' world rotation (the crouch only moves them)
    _side.copy(SIDE).applyQuaternion(_rootQ);
    _fwd.set(0, 0, 1).applyQuaternion(_rootQ);
    _up.copy(UP).applyQuaternion(_rootQ);
    let low = 0;
    for (let i = 0; i < this.legs.length; i++) {
      const leg = this.legs[i];
      leg.target.setFromMatrixPosition(leg.foot.matrixWorld);
      leg.footQ.copy(_qh).multiply(leg.thigh.quaternion).multiply(leg.shin.quaternion).multiply(leg.foot.quaternion);
      // the slope plane through the root: a point f m ahead rises g * f
      _t.copy(leg.target).sub(_rootP);
      const rise = g * _t.dot(_fwd);
      leg.target.addScaledVector(_up, rise);
      low = Math.min(low, rise);
      // planted soles tilt with the ground (toes up going uphill)
      const planted = 1 - smoothstep(0.1, 0.2, _t.dot(_up));
      if (planted > 0) leg.footQ.premultiply(_q.setFromAxisAngle(_side, -Math.atan(g) * planted));
    }
    // the hips drop for the crouch and to keep the lower foot in reach
    hips.position.addScaledVector(this.hipsDown, c + sq * SQUAT - low * 0.9);
    hips.updateMatrixWorld(true);
    for (let i = 0; i < this.legs.length; i++) solveLeg(this.legs[i], _side, _qh);
  }
}

function turn(j: Joint | null, axis: 'up' | 'side' | 'front', angle: number) {
  if (!j || angle === 0) return;
  j.bone.quaternion.premultiply(_q2.setFromAxisAngle(j[axis], angle));
}

/**
 * Two-bone IK (thigh, shin) bringing the ankle to leg.target, the knee bending in its current plane (the hinge
 * `side` when the leg is straight), then the foot set to leg.footQ in the world.
 */
function solveLeg(leg: Leg, side: THREE.Vector3, hipsQ: THREE.Quaternion) {
  const { thigh, shin, foot, target } = leg;
  _pa.setFromMatrixPosition(thigh.matrixWorld);
  _pb.setFromMatrixPosition(shin.matrixWorld);
  _pc.setFromMatrixPosition(foot.matrixWorld);
  const lab = _pa.distanceTo(_pb), lcb = _pb.distanceTo(_pc);
  const lat = clamp(_pa.distanceTo(target), 0.01, (lab + lcb) * 0.999);
  _u.subVectors(_pc, _pa).normalize();
  _w.subVectors(_pb, _pa).normalize();
  const acab0 = Math.acos(clamp(_u.dot(_w), -1, 1));
  _w.subVectors(_pa, _pb).normalize();
  _t.subVectors(_pc, _pb).normalize();
  const babc0 = Math.acos(clamp(_w.dot(_t), -1, 1));
  _t.subVectors(target, _pa).normalize();
  const acat0 = Math.acos(clamp(_u.dot(_t), -1, 1));
  const acab1 = Math.acos(clamp((lcb * lcb - lab * lab - lat * lat) / (-2 * lab * lat), -1, 1));
  const babc1 = Math.acos(clamp((lat * lat - lab * lab - lcb * lcb) / (-2 * lab * lcb), -1, 1));
  // bend axis: the leg's plane (knee side), else the body's side axis oriented like a forward knee bend
  _w.subVectors(_pb, _pa);
  _ax0.crossVectors(_u, _w);
  if (_ax0.lengthSq() < 1e-8) _ax0.copy(side).negate();
  _ax0.normalize();
  _ax1.crossVectors(_u, _t);
  const swing = _ax1.lengthSq() > 1e-10;
  if (swing) _ax1.normalize();

  _qp.copy(hipsQ);
  _qa.copy(hipsQ).multiply(thigh.quaternion);
  _qb.copy(_qa).multiply(shin.quaternion);
  _r0.setFromAxisAngle(_ax0, acab1 - acab0);
  if (swing) _r2.setFromAxisAngle(_ax1, acat0); else _r2.identity();
  // new world rotations: thigh r2 r0 qa; shin r2 r0 r1 qb (r0, r1 share the axis)
  _q.setFromAxisAngle(_ax0, babc1 - babc0);
  _qb.premultiply(_q).premultiply(_r0).premultiply(_r2);
  _qa.premultiply(_r0).premultiply(_r2);
  thigh.quaternion.copy(_qp.invert().multiply(_qa));
  shin.quaternion.copy(_qf.copy(_qa).invert().multiply(_qb));
  foot.quaternion.copy(_qb.invert().multiply(leg.footQ));
}

/** the eye over the neck's joint when standing: the shoulders stay this far below it */
const EYE_OVER_NECK = 0.2;
/**
 * First person on foot: the body hangs from the eye. Crouched (`bend` 0..1), or as a hard landing dips the eye, the shoulders
 * stay under it (the feet may sink a little); the eye would look into the chest otherwise. `neck` and `eye` (its height): from the feet.
 */
export function hangFromEye(model: THREE.Object3D, neck: THREE.Vector3, eye: number, bend: number) {
  model.position.y -= clamp(neck.y + EYE_OVER_NECK - eye, 0, 0.5);
  model.position.x -= neck.x * bend;
  model.position.z -= neck.z * bend;
}

/** the camera's height over the feet (src/player/motor.ts EYE) */
const EYE = 1.65;
const _eye = new THREE.Vector3();
/**
 * First person in flight: the lean turns the body about the eye instead of the feet, so it trails behind the camera.
 * About the feet the headless shoulders would swing 1.5 m forward, into the view. Fades in with the lean (walking: none).
 */
export function aroundEye(model: THREE.Object3D, lean: number) {
  const k = Math.min(1, Math.abs(lean) / 0.25);
  if (k === 0) return;
  _eye.set(0, EYE, 0).applyQuaternion(model.quaternion);
  model.position.x -= _eye.x * k;
  model.position.y += (EYE - _eye.y) * k;
  model.position.z -= _eye.z * k;
}
