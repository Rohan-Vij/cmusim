import * as THREE from 'three';
import { findAimedAnchor, findAnchor, findZipTarget, type Anchor, type AnchorPoints } from './anchors';
import type { ModeContext, ModeInput, MovementMode } from './contracts';
import { SWING } from './tuning';

/** free: airborne, no web; firing: web in flight to the anchor; swing: on the rope; zip: pulled to a point; wall: clinging */
export type SwingPhase = 'free' | 'firing' | 'swing' | 'zip' | 'wall';
export type SwingAnim = 'swing' | 'jump' | 'fall' | 'idle';
type Button = 'fire' | 'altFire' | 'interact' | 'jump' | 'sprint';

/**
 * What the third-person camera should do while swinging. The mode never moves the camera itself: the camera
 * reads these (smoothed, frame-rate independent) and applies them on top of its own rig.
 */
export interface CameraHints {
  /** true while the swing mode is active */
  active: boolean;
  /** degrees to add to the base FOV (0 … SWING.fovMax with speed) */
  fovOffset: number;
  /** world-space offset to add to the look-at target (velocity lead, m) */
  lead: THREE.Vector3;
  /** multiply the boom length by this (pulls back at speed) */
  distanceScale: number;
  /** 0..1 speed factor, for shake / wind audio / motion lines */
  intensity: number;
}

/** The rope / puff renderer the mode drives (src/movement/swing/fx.ts implements it). */
export interface SwingFxSink {
  /** hand and anchor in world space; tip 0..1 = how far the web has travelled; slack 0..1 */
  update(hand: THREE.Vector3, anchor: THREE.Vector3 | null, tip: number, slack: number, camera: THREE.Camera, dt: number): void;
  puff(at: THREE.Vector3): void;
}

export interface SwingOptions {
  /** extra anchors outside the colliders (tree crowns): see treeAnchorPoints() / AnchorPoints */
  points?: AnchorPoints | null;
  /** which ModeInput flags drive the swing (held) and the zip (pressed). Defaults: fire, altFire */
  buttons?: { swing?: Button; zip?: Button };
  /** called once when the player lands (or the swing otherwise ends): switch back to walking */
  onDone?: () => void;
  /** rope + puff renderer */
  fx?: SwingFxSink | null;
  /** event hook (tests, audio, telemetry) */
  onEvent?: (type: 'web' | 'attach' | 'release' | 'jump' | 'zip' | 'perch' | 'wall' | 'land' | 'miss', at: THREE.Vector3) => void;
}

const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _n = new THREE.Vector3();
const _hand = new THREE.Vector3();
const _next = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _origin = new THREE.Vector3();
const _vin = new THREE.Vector3();

function pressed(input: ModeInput, b: Button): boolean { return Boolean(input[b]); }

/**
 * Spider-Man-style web swinging as a MovementMode ('swing').
 *
 * Hold the swing button in the air (or on the ground: you hop first) to fire a web at the best anchor ahead and
 * above (auto-aim over building walls, roof edges, heroes and tree crowns, 15-60 m preferred). The rope is a
 * one-sided distance constraint on the hand (taut pulls, slack doesn't push), solved in collision substeps with
 * gravity, quadratic air drag, steering, a swing assist and speed caps. Release to let go with your momentum;
 * keep holding to auto-chain at the top of each arc; jump on the rope for a boost (biggest at the bottom);
 * the zip button pulls you straight to the aimed point (perching on a roof edge when there is one); hitting a
 * wall in the air clings briefly (jump to kick off). Every step is swept through ctx.collideCapsule plus
 * leading rays, so nothing tunnels through walls at speed. Landing calls onDone (back to walking).
 */
export class SwingMode implements MovementMode {
  readonly id = 'swing';
  phase: SwingPhase = 'free';
  /** set once the player has landed; the controller should switch back to walking (onDone is also called) */
  done = false;
  /** web anchor (valid in firing / swing / zip): where the web is drawn to */
  readonly anchor = new THREE.Vector3();
  /** the rope's physics pivot: the anchor with most of its sideways offset from the travel line removed */
  readonly pivot = new THREE.Vector3();
  /** current rope length, the length at attach and the length it reels toward */
  ropeLength = 0;
  ropeRest = 0;
  ropeTarget = 0;
  readonly hints: CameraHints = { active: false, fovOffset: 0, lead: new THREE.Vector3(), distanceScale: 1, intensity: 0 };
  /** counters for tests / HUD */
  readonly stats = { webs: 0, attaches: 0, releases: 0, jumps: 0, zips: 0, walls: 0, misses: 0 };

  private readonly pos = new THREE.Vector3();
  private readonly vel = new THREE.Vector3();
  private readonly fwd = new THREE.Vector3();
  private readonly right = new THREE.Vector3();
  private readonly zipTarget = new THREE.Vector3();
  private readonly perchPoint = new THREE.Vector3();
  /** horizontal travel direction when the rope attached */
  private readonly swingDir = new THREE.Vector3();
  private readonly wallNormal = new THREE.Vector3();
  private readonly contact = new THREE.Vector3();
  private readonly anchorBuf: Anchor = { point: new THREE.Vector3(), normal: new THREE.Vector3(), distance: 0, score: 0, kind: 'surface' };
  private pending: { kind: 'web'; anchor: Anchor } | { kind: 'zip'; target: THREE.Vector3; anchor: THREE.Vector3; perch: boolean } | null = null;
  private zipPerch = false;
  private grounded = false;
  private webT = 0;
  private webDist = 0;
  private retry = 0;
  private phaseT = 0;
  private stall = 0;
  private prevVy = 0;
  private touched = false;
  private spent = 0;
  private readonly framePos = new THREE.Vector3();
  private hang = 0;
  private prevSwing = false;
  private prevZip = false;
  private prevJump = false;
  private wantsCalls = 0;
  private wantsPrevSwing = false;
  private wantsPrevZip = false;
  private readonly buttons: { swing: Button; zip: Button };

  constructor(private readonly opts: SwingOptions = {}) {
    this.buttons = { swing: opts.buttons?.swing ?? 'fire', zip: opts.buttons?.zip ?? 'altFire' };
  }

  /** the avatar animation to play */
  get anim(): SwingAnim {
    if (this.phase === 'swing' || this.phase === 'zip') return 'swing';
    if (this.grounded) return 'idle';
    return this.vel.y > 1 ? 'jump' : 'fall';
  }
  /** feet position / velocity the mode is integrating (read-only views) */
  get position(): Readonly<THREE.Vector3> { return this.pos; }
  get velocity(): Readonly<THREE.Vector3> { return this.vel; }
  get attached(): boolean { return this.phase === 'swing'; }

  /** points the extra anchors at a new set (e.g. after the trees load) */
  setPoints(points: AnchorPoints | null) { this.opts.points = points; }

  /**
   * Call every frame from the walking controller while this mode is NOT active: true when the player asks for a
   * swing or zip that has somewhere to go (then call setMode('swing')). An anchorless press returns false, so
   * pressing the swing button in an open field does nothing.
   */
  wants(ctx: ModeContext): boolean {
    const input = ctx.input, st = ctx.state;
    const sw = pressed(input, this.buttons.swing), zp = pressed(input, this.buttons.zip);
    const swEdge = sw && !this.wantsPrevSwing, zpEdge = zp && !this.wantsPrevZip;
    this.wantsPrevSwing = sw; this.wantsPrevZip = zp;
    this.pending = null;
    if (zpEdge) {
      const z = this.aimZip(ctx, st.position);
      if (z) { this.pending = { kind: 'zip', ...z }; return true; }
    }
    // held in the air: retry every few frames (≈ SWING.retry at 60 fps) until an anchor comes into reach
    if (sw && (swEdge || (!st.grounded && ++this.wantsCalls % 6 === 0))) {
      const a = this.aimAnchor(ctx, st.position, st.velocity);
      if (a) { this.pending = { kind: 'web', anchor: a }; return true; }
      if (swEdge) this.opts.onEvent?.('miss', st.position);
    }
    return false;
  }

  enter(ctx: ModeContext): void {
    const st = ctx.state;
    this.pos.copy(st.position);
    this.vel.copy(st.velocity);
    this.done = false;
    this.grounded = st.grounded;
    this.phase = 'free';
    this.phaseT = 0;
    this.retry = 0;
    this.prevSwing = pressed(ctx.input, this.buttons.swing);
    this.prevZip = pressed(ctx.input, this.buttons.zip);
    this.prevJump = ctx.input.jump;
    this.prevVy = this.vel.y;
    this.hints.active = true;
    const p = this.pending;
    this.pending = null;
    if (p?.kind === 'zip') this.startZip(p.target, p.anchor, p.perch);
    else if (p?.kind === 'web') this.fireWeb(p.anchor.point);
    if (this.grounded && (this.phase as SwingPhase) === 'firing') {
      // a press on the ground: hop into the air as the web flies
      this.vel.y = Math.max(this.vel.y, 6.5);
      this.grounded = false;
    }
    st.mode = 'swing';
  }

  exit(_ctx: ModeContext): void {
    this.phase = 'free';
    this.hints.active = false;
    this.hints.fovOffset = 0;
    this.hints.lead.set(0, 0, 0);
    this.hints.distanceScale = 1;
    this.hints.intensity = 0;
    this.opts.fx?.update(this.pos, null, 0, 0, _ctx.camera, 0);
  }

  update(dt: number, ctx: ModeContext): void {
    dt = Math.min(Math.max(dt, 0), 0.05);
    const st = ctx.state, input = ctx.input;
    // the controller may have moved the player (teleport): follow it
    if (st.position.distanceToSquared(this.pos) > 1e-6) this.pos.copy(st.position);
    if (this.done) { this.writeState(ctx, dt); return; }

    this.fwd.set(-Math.sin(input.yaw), 0, -Math.cos(input.yaw));
    this.right.set(-this.fwd.z, 0, this.fwd.x);
    const sw = pressed(input, this.buttons.swing), zp = pressed(input, this.buttons.zip);
    const swEdge = sw && !this.prevSwing, zpEdge = zp && !this.prevZip, jumpEdge = input.jump && !this.prevJump;
    this.prevSwing = sw; this.prevZip = zp; this.prevJump = input.jump;
    this.phaseT += dt;
    this.retry -= dt;

    // ---- discrete actions
    if (zpEdge) {
      const z = this.aimZip(ctx, this.pos);
      if (z) this.startZip(z.target, z.anchor, z.perch);
    }
    if (jumpEdge && this.phase === 'swing') this.jumpRelease();
    else if (jumpEdge && this.phase === 'wall') this.wallJump();
    if (this.phase === 'swing' && !sw) this.release();
    if (this.phase === 'firing' && !sw) { this.phase = 'free'; this.phaseT = 0; }
    if ((this.phase === 'free' || this.phase === 'wall') && sw && (swEdge || this.retry <= 0)) {
      this.retry = SWING.retry;
      const a = this.aimAnchor(ctx, this.pos, this.vel);
      if (a && this.phase === 'wall') {
        // webbing off a wall: kick away from it first so the swing starts clear of the facade
        this.vel.copy(this.wallNormal).multiplyScalar(SWING.wallKick).addScaledVector(this.fwd, 2);
        this.vel.y = SWING.wallKick * 0.6;
      }
      if (a) this.fireWeb(a.point);
      else if (swEdge) { this.stats.misses++; this.opts.onEvent?.('miss', this.pos); }
    }
    if (this.phase === 'firing') {
      this.webT += dt;
      if (this.webT * SWING.webSpeed >= this.webDist) this.attach(ctx);
    }

    // ---- physics in substeps short enough that no step moves further than SWING.maxStep
    const sp = this.vel.length() + (this.phase === 'zip' ? SWING.zipSpeed : 0);
    const n = Math.min(SWING.maxSubsteps, Math.max(2, Math.ceil((sp * dt) / SWING.maxStep)));
    const h = dt / n;
    this.framePos.copy(this.pos);
    this.touched = false;
    for (let i = 0; i < n && !this.done; i++) this.step(h, ctx);

    // ---- auto-chain: still holding on the way up the forward side of the arc (rope ~30 deg past vertical, the
    // velocity pointing forward and up), or at the latest at the top → let go and fire the next web
    if (this.phase === 'swing' && sw && this.phaseT > 0.6) {
      // how far past the pivot along the direction the swing started in
      _a.subVectors(this.pos, this.pivot);
      const ahead = _a.x * this.swingDir.x + _a.z * this.swingDir.z;
      // (a swing circling a corner never gets "ahead": after maxHold it lets go on any upswing)
      if ((ahead > 0 && ((this.prevVy > 0 && this.vel.y <= 0) || (ahead > SWING.autoRelease * this.ropeLength && this.vel.y > 0)))
        || (this.phaseT > SWING.maxHold && this.vel.y > 1)) {
        this.release();
        this.retry = 0.05;
      }
    }
    // dangling still on the rope, or pinned against a facade by it → let go (clinging to the wall if touching one)
    if (this.phase === 'swing') {
      const slow = this.pos.distanceTo(this.framePos) < SWING.pinnedSpeed * dt;
      this.hang = (slow && (this.touched || this.vel.lengthSq() < 1)) ? this.hang + dt : 0;
      // a spent swing: dangling slowly for a while
      this.spent = this.vel.lengthSq() < SWING.spentSpeed * SWING.spentSpeed ? this.spent + dt : 0;
      if (this.hang > (this.touched ? SWING.pinnedRelease : SWING.hangRelease) || this.spent > SWING.spentRelease) {
        this.spent = 0;
        this.hang = 0;
        this.release();
        this.retry = 0.3;
        if (this.touched && Math.abs(this.contact.y) < 0.35 && !this.grounded) this.cling(this.contact);
      }
    }
    this.prevVy = this.vel.y;
    this.writeState(ctx, dt);
  }

  // ---------------------------------------------------------------------------------------------------------
  /** The web goes where the crosshair points when that's a usable anchor; otherwise the auto-aim picks one. */
  private aimAnchor(ctx: ModeContext, feet: THREE.Vector3, vel: THREE.Vector3): Anchor | null {
    const p = ctx.input.pitch, y = ctx.input.yaw;
    _dir.set(-Math.sin(y) * Math.cos(p), Math.sin(p), -Math.cos(y) * Math.cos(p));
    ctx.camera.getWorldPosition(_origin);
    if (_origin.distanceToSquared(feet) > 15 * 15) _origin.copy(feet).add(_c.set(0, SWING.hand, 0));
    return findAimedAnchor(ctx, _origin, _dir, feet, this.opts.points, this.anchorBuf)
      ?? findAnchor(ctx, feet, vel, y, this.opts.points, this.anchorBuf);
  }

  private aimZip(ctx: ModeContext, feet: THREE.Vector3) {
    const p = ctx.input.pitch, y = ctx.input.yaw;
    _dir.set(-Math.sin(y) * Math.cos(p), Math.sin(p), -Math.cos(y) * Math.cos(p));
    ctx.camera.getWorldPosition(_origin);
    // a camera far from the player (or not placed yet) aims from the head instead
    if (_origin.distanceToSquared(feet) > 15 * 15) _origin.copy(feet).add(_c.set(0, SWING.hand, 0));
    return findZipTarget(ctx, _origin, _dir, feet);
  }

  private fireWeb(point: THREE.Vector3) {
    this.anchor.copy(point);
    _hand.copy(this.pos); _hand.y += SWING.hand;
    this.webDist = _hand.distanceTo(point);
    this.webT = 0;
    this.phase = 'firing';
    this.phaseT = 0;
    this.stats.webs++;
    this.opts.onEvent?.('web', point);
  }

  private attach(ctx: ModeContext) {
    _hand.copy(this.pos); _hand.y += SWING.hand;
    // pivot: keep only part of the anchor's sideways offset from the travel line, so the arc carries the player
    // forward along the street instead of into the building the web is on
    // the travel axis is where the player looks: the camera steers the swing, as in the Spider-Man games
    _b.copy(this.fwd);
    this.swingDir.copy(_b);
    _a.subVectors(this.anchor, _hand).setY(0);
    const f = _a.dot(_b);
    _c.copy(_a).addScaledVector(_b, -f);
    // (never more than lateralShift of the web's length: the pivot stays close to the building it hangs from)
    const lat = _c.length();
    const shift = Math.min(lat * (1 - SWING.lateralKeep), SWING.lateralShift * _hand.distanceTo(this.anchor));
    this.pivot.copy(this.anchor);
    if (lat > 1e-3) this.pivot.addScaledVector(_c, -shift / lat);
    const L0 = Math.max(SWING.minRope, _hand.distanceTo(this.pivot));
    // ground clearance: the arc's low point is under the pivot
    const g = Math.max(ctx.heightAt(this.pivot.x, this.pivot.z, this.pivot.y), ctx.heightAt(this.pos.x, this.pos.z, this.pos.y));
    const clear = this.pivot.y - SWING.hand - g - SWING.clearance;
    this.ropeRest = L0;
    this.ropeLength = L0;
    this.ropeTarget = Math.min(L0, Math.max(SWING.minRope, clear));
    // taut from the start: velocity heading in toward the pivot turns along the arc (most of its speed kept), so
    // the swing begins at once instead of after a slack free fall
    _n.subVectors(_hand, this.pivot).divideScalar(L0);
    const vr = this.vel.dot(_n);
    if (vr < 0) {
      const sp = this.vel.length();
      this.vel.addScaledVector(_n, -vr);
      const t = this.vel.length();
      if (t > 1e-3) this.vel.multiplyScalar((sp * SWING.tautKeep + t * (1 - SWING.tautKeep)) / t);
    }
    this.phase = 'swing';
    this.phaseT = 0;
    this.hang = 0;
    this.spent = 0;
    this.stats.attaches++;
    this.opts.fx?.puff(this.anchor);
    this.opts.onEvent?.('attach', this.anchor);
  }

  private release() {
    this.phase = 'free';
    this.phaseT = 0;
    this.stats.releases++;
    this.opts.onEvent?.('release', this.pos);
  }

  private jumpRelease() {
    _hand.copy(this.pos); _hand.y += SWING.hand;
    // 1 at the bottom of the arc, 0 level with the anchor
    const bottom = THREE.MathUtils.clamp((this.pivot.y - _hand.y) / Math.max(1, this.ropeLength), 0, 1);
    const hs = Math.hypot(this.vel.x, this.vel.z);
    if (hs > 0.5) { this.vel.x += (this.vel.x / hs) * SWING.jumpForward * bottom; this.vel.z += (this.vel.z / hs) * SWING.jumpForward * bottom; }
    this.vel.y = Math.max(this.vel.y, 0) + SWING.jumpUp + SWING.jumpUpBottom * bottom * bottom;
    this.release();
    this.stats.jumps++;
    this.retry = SWING.jumpCooldown;
    this.opts.onEvent?.('jump', this.pos);
  }

  private wallJump() {
    this.vel.copy(this.wallNormal).multiplyScalar(SWING.wallJumpOut).addScaledVector(this.fwd, 2);
    this.vel.y = SWING.wallJumpUp;
    this.phase = 'free';
    this.phaseT = 0;
    this.retry = SWING.jumpCooldown;
    this.stats.jumps++;
    this.opts.onEvent?.('jump', this.pos);
  }

  private startZip(target: THREE.Vector3, anchor: THREE.Vector3, perch: boolean) {
    this.zipTarget.copy(target);
    if (perch) {
      // approach a point just off the edge and above it, then vault on (arriveZip)
      this.perchPoint.copy(target);
      _a.subVectors(this.pos, target).setY(0);
      if (_a.lengthSq() > 1e-6) _a.normalize();
      this.zipTarget.addScaledVector(_a, SWING.radius + 0.45);
      this.zipTarget.y += 1.0;
    }
    this.anchor.copy(anchor);
    this.zipPerch = perch;
    this.phase = 'zip';
    this.phaseT = 0;
    this.stall = 0;
    this.grounded = false;
    this.stats.zips++;
    this.opts.fx?.puff(anchor);
    this.opts.onEvent?.('zip', anchor);
  }

  private land() {
    if (this.done) return;
    this.done = true;
    this.phase = 'free';
    this.vel.y = 0;
    this.opts.onEvent?.('land', this.pos);
    this.opts.onDone?.();
  }

  /** one physics substep of length h */
  private step(h: number, ctx: ModeContext) {
    const v = this.vel, p = this.pos, input = ctx.input;
    const phase = this.phase;
    // ---- forces
    const gScale = phase === 'swing' ? SWING.swingScale : phase === 'zip' ? 0 : phase === 'wall' ? 0.12 : SWING.fallScale;
    _a.set(0, -SWING.gravity * gScale, 0);
    const speed = v.length();
    _a.addScaledVector(v, -SWING.drag * speed);
    _b.set(0, 0, 0).addScaledVector(this.fwd, input.forward).addScaledVector(this.right, input.right);
    if (_b.lengthSq() > 1) _b.normalize();
    if (phase === 'swing') {
      _hand.copy(p); _hand.y += SWING.hand;
      _n.subVectors(_hand, this.pivot);
      const dist = _n.length();
      _n.divideScalar(Math.max(dist, 1e-6));
      // steering, tangential to the rope
      _b.addScaledVector(_n, -_b.dot(_n));
      _a.addScaledVector(_b, SWING.swingSteer);
      // A/D turn the travel plane itself, so the swing carves toward the steering side
      if (Math.abs(input.right) >= 0.2) {
        const ang = -input.right * SWING.swingTurn * h, c = Math.cos(ang), s = Math.sin(ang);
        const x = this.swingDir.x, z = this.swingDir.z;
        this.swingDir.set(x * c - z * s, 0, x * s + z * c).normalize();
      }
      // S: a gentle brake along the travel direction
      if (input.forward < -0.3) {
        const along = v.x * this.swingDir.x + v.z * this.swingDir.z;
        if (along > 0) { _a.x -= this.swingDir.x * along * SWING.swingBrake; _a.z -= this.swingDir.z * along * SWING.swingBrake; }
      }
      // keep the arc in the travel plane: damp sideways drift (unless the player steers sideways)
      if (Math.abs(input.right) < 0.2) {
        const side = v.x * -this.swingDir.z + v.z * this.swingDir.x;
        _a.x -= -this.swingDir.z * side * SWING.sideDamp;
        _a.z -= this.swingDir.x * side * SWING.sideDamp;
      }
      // swing assist below the anchor: push along the tangential travel direction while under cruise speed
      if (_hand.y < this.pivot.y && speed < SWING.cruise) {
        _c.copy(v).addScaledVector(_n, -v.dot(_n));
        const t = _c.length();
        if (t > 0.5) _a.addScaledVector(_c, (SWING.assist * (1 - speed / SWING.cruise)) / t);
        else _a.addScaledVector(this.fwd, SWING.assist * 0.5);
      }
    } else if (phase === 'free' || phase === 'firing') {
      _a.addScaledVector(_b, SWING.airSteer);
    }
    v.addScaledVector(_a, h);

    if (phase === 'zip') {
      _c.subVectors(this.zipTarget, p);
      const d = _c.length();
      const want = Math.min(SWING.zipSpeed, d / Math.max(h, 1e-3), 6 + d * 3);
      _c.multiplyScalar(want / Math.max(d, 1e-6)).sub(v);
      const dv = _c.length(), lim = SWING.zipAccel * h;
      if (dv > lim) _c.multiplyScalar(lim / dv);
      v.add(_c);
      if (d < 0.6 || this.phaseT > SWING.zipMaxTime) { this.arriveZip(ctx); return; }
    } else if (phase === 'wall') {
      v.x = 0; v.z = 0;
      v.y = Math.max(v.y, -SWING.wallSlide);
      if (this.phaseT > SWING.wallTime) { this.phase = 'free'; this.phaseT = 0; v.addScaledVector(this.wallNormal, 1); }
    }

    // ---- rope: reel toward the target length, then remove outward radial velocity when taut
    if (phase === 'swing') {
      const pull = input.forward > 0.3 ? this.ropeRest * (1 - SWING.pullFraction) : this.ropeRest;
      const target = Math.max(SWING.minRope, Math.min(this.ropeTarget, pull));
      if (this.ropeLength > target) {
        // long webs reel in hard (a pull across open ground), short corrections gently; faster on the ground
        const excess = this.ropeLength - target;
        const rate = Math.min(SWING.reelMax, Math.max(this.grounded ? SWING.reelSpeedGrounded : SWING.reelSpeed, excess * SWING.reelGain));
        this.ropeLength = Math.max(target, this.ropeLength - rate * h);
      }
      _hand.copy(p); _hand.y += SWING.hand;
      _n.subVectors(_hand, this.pivot);
      const dist = _n.length();
      if (dist >= this.ropeLength - 1e-3) {
        _n.divideScalar(dist);
        const vr = v.dot(_n);
        if (vr > 0) v.addScaledVector(_n, -vr);
      }
    }
    // ---- caps
    const s2 = v.length();
    const cap = phase === 'zip' ? SWING.zipSpeed * 1.2 : SWING.maxSpeed;
    if (s2 > cap) v.multiplyScalar(cap / s2);
    const hs = Math.hypot(v.x, v.z);
    if (hs > SWING.maxHorizontal && phase !== 'zip') { v.x *= SWING.maxHorizontal / hs; v.z *= SWING.maxHorizontal / hs; }

    // ---- integrate + rope position projection
    _next.copy(p).addScaledVector(v, h);
    if (phase === 'swing') {
      _hand.copy(_next); _hand.y += SWING.hand;
      _n.subVectors(_hand, this.pivot);
      const dist = _n.length();
      if (dist > this.ropeLength) _next.copy(this.pivot).addScaledVector(_n, this.ropeLength / dist).y -= SWING.hand;
    }

    // ---- swept move against the world
    const intoBefore = _vin.copy(v);
    _hand.copy(p);
    _dir.subVectors(_next, p);
    const want = _dir.length();
    const hit = this.move(ctx, p, _next);
    if (hit) {
      const vn = v.dot(this.contact);
      if (vn < 0) v.addScaledVector(this.contact, -vn);
      // never keep more speed along the attempted move than the move achieved (no velocity builds up while
      // pinned against geometry)
      if (want > 1e-6) {
        _dir.divideScalar(want);
        const achieved = Math.max(0, (p.x - _hand.x) * _dir.x + (p.y - _hand.y) * _dir.y + (p.z - _hand.z) * _dir.z) / h;
        const along = v.dot(_dir);
        if (along > achieved) v.addScaledVector(_dir, achieved - along);
      }
      const wallish = Math.abs(this.contact.y) < 0.35;
      this.touched = true;
      if (wallish && (this.phase === 'free' || this.phase === 'firing') && -intoBefore.dot(this.contact) > SWING.wallMinSpeed && !this.grounded) {
        this.cling(this.contact);
      }
      if (this.phase === 'zip') { this.stall += h; if (this.stall > 0.25) { this.arriveZip(ctx); return; } }
    }

    // ---- ground (terrain, or a roof / deck right under the feet)
    const gy = this.groundAt(ctx, p);
    if (p.y <= gy + 0.05 && v.y <= 0.01) {
      p.y = gy;
      if (v.y < 0) v.y = 0;
      this.grounded = true;
      if (this.phase === 'swing') {
        // running along the ground on the rope: friction, and give up when slow
        const f = Math.max(0, 1 - 2.5 * h);
        v.x *= f; v.z *= f;
        if (Math.hypot(v.x, v.z) < 4) { this.release(); this.land(); }
      } else if (this.phase !== 'zip') {
        this.land();
      }
    } else {
      this.grounded = false;
    }
  }

  private cling(normal: THREE.Vector3) {
    this.wallNormal.set(normal.x, 0, normal.z).normalize();
    this.phase = 'wall';
    this.phaseT = 0;
    this.vel.set(0, Math.max(this.vel.y, 0) * 0.3, 0);
    this.stats.walls++;
    this.opts.onEvent?.('wall', this.pos);
  }

  private arriveZip(ctx: ModeContext) {
    const v = this.vel, p = this.pos;
    if (this.zipPerch && p.distanceTo(this.zipTarget) < 2) {
      // perch: rise above the edge, step over onto the roof and settle there
      _next.copy(p); _next.y = Math.max(p.y, this.perchPoint.y + 0.6);
      this.move(ctx, p, _next);
      _next.set(this.perchPoint.x, p.y, this.perchPoint.z);
      this.move(ctx, p, _next);
      p.y = Math.max(this.groundAt(ctx, p), Math.min(p.y, this.perchPoint.y));
      v.set(0, 0, 0);
      this.opts.onEvent?.('perch', p);
      this.phase = 'free';
      this.grounded = true;
      this.land();
      return;
    }
    _c.subVectors(this.zipTarget, p).setY(0);
    if (_c.lengthSq() > 1e-6) _c.normalize();
    v.copy(_c).multiplyScalar(3);
    v.y = SWING.zipPopUp;
    this.phase = 'free';
    this.phaseT = 0;
  }

  /** Feet height of the ground at p: the terrain, or a roof / deck / step just under the feet. */
  private groundAt(ctx: ModeContext, p: THREE.Vector3): number {
    let g = ctx.heightAt(p.x, p.z, p.y);
    _origin.set(p.x, p.y + 0.6, p.z);
    const hit = ctx.raycast(_origin, _dir.set(0, -1, 0), 1.4);
    if (hit && Math.abs(hit.normal.y) > 0.5 && hit.point.y > g) g = hit.point.y;
    return g;
  }

  /**
   * Moves the feet from `from` to `to` (in place on `from`): leading rays at three heights stop the step at the
   * first surface (nothing tunnels, however fast), then ctx.collideCapsule resolves the capsule. Sets
   * this.contact to the contact normal and returns true when something was hit.
   */
  private move(ctx: ModeContext, from: THREE.Vector3, to: THREE.Vector3): boolean {
    _b.subVectors(to, from);
    const len = _b.length();
    if (len < 1e-7) return false;
    _b.divideScalar(len);
    let allowed = len, hit = false;
    for (const o of [0.35, 0.95, 1.55]) {
      _origin.set(from.x, from.y + o, from.z);
      const margin = 0.06 + Math.max(0, _b.y) * (SWING.height - o) + Math.max(0, -_b.y) * o;
      const r = ctx.raycast(_origin, _b, len + margin + SWING.radius);
      if (!r) continue;
      _n.copy(r.normal);
      if (_n.dot(_b) > 0) _n.negate();
      // grazing hits along a wall we slide on don't stop the step
      if (_n.dot(_b) > -0.02) continue;
      const a = Math.max(0, r.distance - margin);
      if (a < allowed) { allowed = a; this.contact.copy(_n); hit = true; }
    }
    _c.copy(from).addScaledVector(_b, allowed);
    const res = ctx.collideCapsule(from, _c, SWING.radius);
    _a.subVectors(res, _c);
    const push = _a.length();
    if (push > 1e-4) {
      if (!hit) this.contact.copy(_a).divideScalar(push);
      hit = true;
    }
    from.copy(res);
    return hit;
  }

  private writeState(ctx: ModeContext, dt: number) {
    const st = ctx.state, v = this.vel;
    st.position.copy(this.pos);
    st.velocity.copy(v);
    st.grounded = this.grounded;
    st.mode = 'swing';
    st.speed = v.length();
    const hs = Math.hypot(v.x, v.z);
    if (hs > 1.5) st.heading = Math.atan2(-v.x, -v.z);
    st.pitch = ctx.input.pitch;
    // camera hints, smoothed
    const k = 1 - Math.exp(-dt * 4);
    const f = THREE.MathUtils.smoothstep(st.speed, SWING.fovSpeedLo, SWING.fovSpeedHi);
    const hint = this.hints;
    hint.intensity += (f - hint.intensity) * k;
    hint.fovOffset += (SWING.fovBase + SWING.fovMax * f - hint.fovOffset) * k;
    hint.distanceScale += (1 + 0.35 * f - hint.distanceScale) * k;
    _a.copy(v).multiplyScalar(SWING.leadTime);
    if (_a.length() > SWING.leadMax) _a.setLength(SWING.leadMax);
    hint.lead.lerp(_a, k);
    // rope fx
    const fx = this.opts.fx;
    if (fx) {
      _hand.copy(this.pos); _hand.y += SWING.hand;
      if (this.phase === 'firing') fx.update(_hand, this.anchor, Math.min(1, (this.webT * SWING.webSpeed) / Math.max(this.webDist, 1e-3)), 0.6, ctx.camera, dt);
      else if (this.phase === 'swing') fx.update(_hand, this.anchor, 1, THREE.MathUtils.clamp(1 - _hand.distanceTo(this.pivot) / Math.max(this.ropeLength, 1e-3), 0, 1) * 4, ctx.camera, dt);
      else if (this.phase === 'zip') fx.update(_hand, this.anchor, 1, 0, ctx.camera, dt);
      else fx.update(_hand, null, 0, 0, ctx.camera, dt);
    }
  }
}

