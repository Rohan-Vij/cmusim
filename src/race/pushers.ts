import * as THREE from 'three';
import type { PlayerState } from '../player/state';
import type { Course, CourseSample, CourseSection } from './core';
import type { HandoffZone } from './handoff';

/**
 * The drawn pushers: a CMU-hoodie student (src/avatar) behind the local racer's buggy on the push sections, bent over
 * the push bar with both hands on it and the legs running at the buggy's speed.
 *
 * They follow the rule the push force uses (pusherOn in src/race/physics.ts, the start launch and the grid): whenever
 * the race pushes the buggy, a pusher has the bar. Each hill has its own pusher (costume seeded by the hill):
 *  - Hill 1's stands at the bar on the grid and pushes off from standing at the go.
 *  - The next hill's pusher waits at the side of the road at its line, starts running as the buggy comes up and runs
 *    alongside; a moment before the line (HANDOFF_LEAD s) the old pusher lets go and the new one slides in behind
 *    the buggy and takes the bar (ATTACH_MIN s or more). Hill 2 -> Hill 3 has no hand-off: the Hill 2 pusher lets go
 *    at the free roll, and the Hill 3 pusher waits up Frew St (or runs down to a buggy slowing in the rollout).
 *  - A pusher who lets go drops back: slows to a stop over a couple of seconds, peels off to the left and is gone
 *    once stopped and out of the way (or after DROP_LIFE s).
 * Two avatars do all of it (the one that let go is recycled as the next hill's). Pose: the avatar's own clips (idle /
 * walk / run, scaled to the speed) with a lean through the hips and spine, and two-bone IK putting the hands on the bar;
 * the body slides along the buggy's axis so the arms reach. Allocation-free per frame.
 *
 * The racer's part (src/race/rhythm.ts, src/race/handoff.ts), through the CrewFrame:
 *  - the pusher with the bar runs to the race's stride clock (`stride`: the avatar's run clip pinned to its phase), so
 *    the feet land on the beat the racer taps; `form` deepens the lean on a good streak and eases it off on a run of
 *    misses, and each `stumble` tick lurches them sideways for STUMBLE_S.
 *  - at a hand-off zone the race says who has the bar (`holder`): the old pusher until the racer presses, the runner
 *    alongside from the press (`grab` sets how long they take: quick for a perfect one, a stumbling reach for a
 *    fumble), a tired old pusher carrying on after a miss, while the runner who missed out (`dropped`) peels off.
 */

/** the part of src/avatar's Avatar the crew drives */
interface PusherAvatar {
  readonly object: THREE.Object3D;
  yaw: number;
  hideTag: boolean;
  hideBody: boolean;
  stride: number | null;
  update(state: PlayerState, anim: string, dt: number): void;
  bone(name: string): THREE.Bone | null;
  setCostume(costume: string): void;
  dispose(): void;
}
interface AvatarModule {
  createAvatar(opts: { name?: string; costume?: string; camera?: THREE.Camera }): PusherAvatar;
  costumeFor(seed: string): string;
}

/** What the crew needs from the race each frame (after the buggy moved). */
export interface CrewFrame {
  /** a run is on (grid, racing or done): false hides the crew */
  active: boolean;
  /** the pushers push now (the same rule as the force; on the grid, Hill 1's pusher holds the bar) */
  push: boolean;
  /** after the go and before the finish (a finished, wrong-way or stopped run lets go) */
  racing: boolean;
  /** the buggy: progress (m), lateral offset (m, + = left of the line), speed (m/s) */
  s: number;
  lat: number;
  v: number;
  /** its facing (local east, north; unit) */
  fx: number;
  fy: number;
  /** the push bar's handle (three.js world) */
  bar: THREE.Vector3;
  /** camera position (three.js world) */
  camera: THREE.Vector3;
  /**
   * The racer's hand-offs (src/race/handoff.ts), null when they don't decide: `holder` = the hill whose pusher has
   * the bar (else the rule in ownerAt), `dropped` = a next hill's pusher who gave up after a missed hand-off.
   */
  holder: string | null;
  dropped: string | null;
  /** the next pusher to take the bar takes this long (s; 0 = as usual): a quick perfect grab, a fumble */
  grab: number;
  /** the stride (src/race/rhythm.ts StrideClock.clipPhase) the pusher with the bar runs to; -1 = their own */
  stride: number;
  /** -1 losing their stride .. +1 driving hard (rhythm.ts pusherForm), and a counter that stumbles them when it changes */
  form: number;
  stumble: number;
}

type Mode = 'off' | 'wait' | 'run' | 'attach' | 'push' | 'drop';

/** the next hill's pusher waits this far up the road from its line (m; - = short of it: they need a run-up to be level at the hand-off), on the right of the line (m) */
const WAIT_AHEAD = -10, WAIT_LAT = -1.7;
/** with a hand-off zone, the next pusher waits this far short of its first line (m): up to speed and level inside it */
const ZONE_WAIT = 4;
/** running alongside: this far right of the buggy (m) */
const SIDE = -1.25;
/** a waiting pusher appears when the buggy is this close to their line (m) */
const SPAWN_AHEAD = 150;
/** nominal distance from the buggy's middle back to a pusher's feet (m), for course-frame moves */
const BEHIND = 2.1;
/** the old pusher lets go and the new one reaches for the bar this long before a hand-off line (s) */
const HANDOFF_LEAD = 0.3;
/** sliding in to the bar takes at least this long (s); longer from further away */
const ATTACH_MIN = 0.3;
/** dropping back: deceleration (m/s²), peel-off to the left (m), gone after (s) */
const DROP_DECEL = 3.2, PEEL = 1.6, DROP_LIFE = 7;
/** the camera keeps the pushed framing this long after a pusher lets go (s) */
const FRAME_HOLD = 0.9;
const VMAX = 9.5;
/** a joiner runs at the buggy's speed less this share of the gap to their spot beside it (1/s) */
const CATCH = 1.4;
/** the pose is only adjusted within this distance of the camera (m): src/avatar's skinned level (LOD_NEAR 60) */
const NEAR = 58;
/** lean (degrees, about the body's left axis; + bends forward), at full effort */
const LEAN = { hips: 40, spine: 26, chest: 14, neck: -32, head: -24 };
/** form: the lean deepens by this share driving hard (and eases off losing the stride); a stumble's length (s), roll and dip (degrees) */
const FORM_LEAN = 0.25, STUMBLE_S = 0.45, STUMBLE_ROLL = 11, STUMBLE_DIP = 14;
/** a runner closes on their spot beside the buggy this much faster while a hand-off waits for the racer (1/s) */
const CATCH_ZONE = 3;
/** half the push bar's handle width (m), the wrist a palm short of the grip (m), arm reach used (of the full length) */
const GRIP_HALF = 0.085, PALM = 0.07, REACH = 0.94;
/** feet behind the bar (m): start value and limits of the reach solve */
const BACK0 = 0.8, BACK_MIN = 0.45, BACK_MAX = 1.5;

const UP = new THREE.Vector3(0, 1, 0);
const _fwd = new THREE.Vector3();
const _left = new THREE.Vector3();
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _d = new THREE.Vector3();
const _e = new THREE.Vector3();
const _S = new THREE.Vector3();
const _T = new THREE.Vector3();
const _pole = new THREE.Vector3();
const _scale = new THREE.Vector3();
const _pq = new THREE.Quaternion();
const _q = new THREE.Quaternion();
const _t = new THREE.Quaternion();
const _cs: CourseSample = { x: 0, y: 0, z: 0, tx: 0, ty: 0, w: 0, s: 0 };

const smooth = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
const toward = (x: number, to: number, step: number) => (x < to ? Math.min(to, x + step) : Math.max(to, x - step));

interface Rig {
  hips: THREE.Bone; spine: THREE.Bone; chest: THREE.Bone; neck: THREE.Bone; head: THREE.Bone;
  thighL: THREE.Bone; thighR: THREE.Bone;
  uaL: THREE.Bone; faL: THREE.Bone; hL: THREE.Bone;
  uaR: THREE.Bone; faR: THREE.Bone; hR: THREE.Bone;
}

class Pusher {
  mode: Mode = 'off';
  /** the push section (hill id) this pusher works */
  hill: string | null = null;
  /** course frame (wait, run, drop): progress, lateral offset, speed along the course */
  ps = 0; plat = 0; vp = 0;
  /** time in the current mode (s) */
  t = 0;
  attachT = ATTACH_MIN;
  /** feet behind the bar (m), from the reach solve */
  back = BACK0;
  lean = 0;
  ik = 0;
  peel = 0;
  /** form, eased (-1 losing their stride .. +1 driving hard), and time into a stumble (s; -1 = none) */
  form = 0;
  stumbleT = -1;
  yaw = 0;
  /** attach: the facing it started from */
  yaw0 = 0;
  /** feet (three.js world) */
  readonly pos = new THREE.Vector3();
  /** attach: start offset from the bar position */
  readonly off = new THREE.Vector3();
  readonly state: PlayerState = { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0 };
  rig: Rig | null = null;
  costume = '';
  constructor(readonly av: PusherAvatar) {}
}

export class PusherCrew {
  readonly group = new THREE.Group();
  readonly pushers: Pusher[] = [];
  /** 1 while a pusher has (or is taking) the bar, else 0: the race eases the chase camera with it */
  framing = 0;
  private mod: AvatarModule | null = null;
  private loading = false;
  private lastS = -1e9;
  private readonly hills: CourseSection[];

  private stumbleSeen = 0;

  /** where each hill's pusher waits (m along the course): a little short of their hand-off zone, else WAIT_AHEAD from their line */
  private readonly waitAt = new Map<string, number>();

  /** `zones`: the hand-off zones (src/race/handoff.ts): the automatic hand-off is in their middle, and the pushers push all through them */
  constructor(private readonly course: Course, private readonly heightAt: (x: number, y: number) => number, private readonly camera: THREE.Camera,
    private readonly zones: readonly HandoffZone[] = []) {
    for (const z of zones) this.waitAt.set(z.to, z.a - ZONE_WAIT);
    this.group.name = 'race:pushers';
    this.group.userData.dynamic = true;
    this.group.userData.collider = false;
    this.hills = course.data.sections.filter((x) => x.kind === 'push').sort((a, b) => a.from - b.from);
  }

  /** Load the avatar module and make the two pushers (once; the crew draws nothing until then). */
  load(): Promise<void> | null {
    if (this.mod || this.loading) return null;
    this.loading = true;
    return import('../avatar/avatar').then((m) => {
      this.mod = m as unknown as AvatarModule;
      for (let i = 0; i < 2; i++) {
        const av = this.mod.createAvatar({ name: '', camera: this.camera });
        av.hideTag = true;
        av.object.name = `race:pusher:${i}`;
        av.object.visible = false;
        this.group.add(av.object);
        this.pushers.push(new Pusher(av));
      }
    }).catch((e) => { console.warn('[race] pushers: no avatar module', e); });
  }

  /** debug / probes: what each pusher is doing */
  get debug() {
    return this.pushers.map((p) => ({ mode: p.mode, hill: p.hill, ps: Math.round(p.ps * 10) / 10, vp: Math.round(p.vp * 10) / 10, back: Math.round(p.back * 100) / 100, lean: Math.round(p.lean * 100) / 100,
      form: Math.round(p.form * 100) / 100, stumbling: p.stumbleT >= 0, stride: p.av.stride }));
  }

  reset() {
    for (const p of this.pushers) if (p.mode !== 'off') this.setMode(p, 'off');
    this.framing = 0;
  }

  update(dt: number, f: CrewFrame) {
    if (!f.active) { this.reset(); this.lastS = -1e9; return; }
    if (!this.mod) { void this.load(); return; }
    // a jump (debug placement, a new run): start over from where the buggy is
    if (Math.abs(f.s - this.lastS) > 15) this.reset();
    this.lastS = f.s;
    _fwd.set(f.fx, 0, -f.fy).normalize();
    _left.set(_fwd.z, 0, -_fwd.x);

    // (the race decides `push` on the step's start; a boundary crossed in this step keeps whoever has the bar)
    // the racer's hand-off decides when there is one waiting, made or missed
    let owner = f.push ? f.holder ?? this.ownerAt(f.s, f.v) ?? this.onBar()?.hill ?? null : null;
    // a missed hand-off: the next hill's pusher gives up and drops away to the right
    if (f.dropped) for (const p of this.pushers) if (p.hill === f.dropped && (p.mode === 'wait' || p.mode === 'run')) this.release(p, f, -1);
    // the rollout pusher stays with the buggy up to their hill: the push there comes and goes with the speed (v < 3),
    // the pusher doesn't (hands on a moment without a push is fine; a push without hands never happens)
    if (!owner && f.racing) {
      const p = this.onBar(), h = p && this.hill(p.hill);
      if (h && f.s > this.course.data.chute.apex + 10 && f.s < h.from + 1) owner = h.id;
    }
    for (const p of this.pushers) if ((p.mode === 'push' || p.mode === 'attach') && p.hill !== owner) this.release(p, f);
    if (owner) {
      const p = this.working(owner);
      if (p) { if (p.mode === 'wait' || p.mode === 'run') this.attach(p, f); }
      else {
        const q = this.take(true);
        if (q) {
          const fresh = q.mode === 'off';
          this.assign(q, owner);
          // the start of a run or a jump: straight onto the bar; else (one that let go, pushed again) back to it
          if (fresh) { this.setMode(q, 'push'); q.lean = q.ik = 1; q.back = BACK0; } else this.attach(q, f);
        }
      }
    }
    // the next hill's pusher, waiting up the road
    const next = this.nextHill(f.s, owner);
    if (next && next.from - f.s < SPAWN_AHEAD && !this.working(next.id)) {
      const p = this.take(false);
      if (p) {
        this.assign(p, next.id);
        this.setMode(p, 'wait');
        p.ps = this.waitAt.get(next.id) ?? next.from + WAIT_AHEAD; p.plat = WAIT_LAT; p.vp = 0;
      }
    }
    // the rhythm: a stumble for the pusher with the bar when the race says so
    if (f.stumble !== this.stumbleSeen) {
      this.stumbleSeen = f.stumble;
      const p = this.onBar();
      if (p && p.mode === 'push') p.stumbleT = 0;
    }
    let framing = 0;
    for (const p of this.pushers) {
      this.step(p, dt, f, next);
      // (and a moment after letting go, so the camera doesn't close in on the pusher dropping back)
      if (p.mode === 'push' || p.mode === 'attach' || (p.mode === 'drop' && p.t < FRAME_HOLD)) framing = 1;
    }
    this.framing = framing;
  }

  dispose() {
    for (const p of this.pushers) p.av.dispose();
    this.pushers.length = 0;
    this.group.removeFromParent();
  }

  // ------------------------------------------------------------ who pushes

  /** The hill whose pusher has the bar at s: Hill 1 at the start, the next hill's in the rollout, the next one just before a hand-off. */
  private ownerAt(s: number, v: number): string | null {
    const hills = this.hills;
    if (!hills.length) return null;
    // a hand-off zone: the outgoing pusher to the middle of it (less the lead), then the incoming one
    for (const z of this.zones) if (s >= z.a && s <= z.b) return s < z.at - Math.max(0.4, v * HANDOFF_LEAD) ? z.from : z.to;
    let cur: CourseSection | null = null;
    if (s < this.course.start + 1) cur = hills[0];
    else for (const h of hills) if (s >= h.from && s < h.to) cur = h;
    // the rollout: the next hill's pusher came down to meet the buggy
    if (!cur && s > this.course.data.chute.apex + 10) cur = hills.find((h) => h.from > s) ?? hills[hills.length - 1];
    if (!cur) return null;
    const i = hills.indexOf(cur);
    const nx = hills[i + 1];
    if (nx && Math.abs(nx.from - cur.to) < 0.5 && s >= cur.from - 1 && cur.to - s < Math.max(0.4, v * HANDOFF_LEAD)) cur = nx;
    return cur.id;
  }

  private hill(id: string | null): CourseSection | null {
    for (const h of this.hills) if (h.id === id) return h;
    return null;
  }

  /** the pusher on (or taking) the bar */
  private onBar(): Pusher | null {
    for (const p of this.pushers) if (p.mode === 'push' || p.mode === 'attach') return p;
    return null;
  }

  /** the pusher working `hill` (waiting, running up, taking or on the bar) */
  private working(hill: string): Pusher | null {
    for (const p of this.pushers) if (p.hill === hill && p.mode !== 'off' && p.mode !== 'drop') return p;
    return null;
  }

  private nextHill(s: number, owner: string | null): CourseSection | null {
    for (const h of this.hills) if (h.from > s && h.id !== owner) return h;
    return null;
  }

  /** a pusher to put to work: an idle one, else the one that let go longest ago (`force`: any that isn't pushing) */
  private take(force: boolean): Pusher | null {
    let best: Pusher | null = null;
    for (const p of this.pushers) if (p.mode === 'off') return p;
    for (const p of this.pushers) if (p.mode === 'drop' && (force || p.t > 2) && (!best || p.t > best.t)) best = p;
    if (best || !force) return best;
    for (const p of this.pushers) if (p.mode === 'wait' || p.mode === 'run') return p;
    return null;
  }

  private assign(p: Pusher, hill: string) {
    p.hill = hill;
    const c = this.mod!.costumeFor(`pusher:${hill}`);
    if (c !== p.costume) { p.costume = c; p.av.setCostume(c); }
  }

  private setMode(p: Pusher, m: Mode) {
    p.mode = m;
    p.t = 0;
    if (m === 'off') { p.hill = null; p.av.object.visible = false; p.lean = p.ik = 0; p.vp = 0; p.form = 0; p.stumbleT = -1; p.av.stride = null; }
  }

  private attach(p: Pusher, f: CrewFrame) {
    this.barRoot(p, f, _a);
    p.off.subVectors(p.pos, _a);
    p.off.y = 0;
    p.attachT = f.grab > 0 ? f.grab : Math.min(1.1, Math.max(ATTACH_MIN, p.off.length() / 5));
    p.yaw0 = p.yaw;
    p.stumbleT = f.grab > ATTACH_MIN * 2 ? 0 : -1; // a fumbled grab: they stumble getting to the bar
    this.setMode(p, 'attach');
  }

  /** let go and drop back, peeling off to the left (`side` 1) or the right (-1, a runner who never took the bar) */
  private release(p: Pusher, f: CrewFrame, side = 1) {
    const pr = this.course.project(p.pos.x, -p.pos.z, f.s);
    p.ps = pr.s; p.plat = pr.lat; p.vp = side > 0 ? Math.max(0, f.v) : Math.max(0, p.vp);
    p.peel = pr.lat + PEEL * side;
    p.stumbleT = -1;
    this.setMode(p, 'drop');
    p.hill = null;
  }

  // ------------------------------------------------------------ motion

  /** where the feet go with the hands on the bar (horizontal, `back` m behind it, on the ground) */
  private barRoot(p: Pusher, f: CrewFrame, out: THREE.Vector3) {
    out.copy(f.bar).addScaledVector(_fwd, -p.back);
    out.y = this.heightAt(out.x, -out.z);
    return out;
  }

  private step(p: Pusher, dt: number, f: CrewFrame, next: CourseSection | null) {
    if (p.mode === 'off') return;
    p.t += dt;
    const c = this.course;
    let speed = 0;
    let onBar = false;
    if (p.mode === 'wait' || p.mode === 'run') {
      const sp = f.s - BEHIND;
      // rollout: a buggy slowing after the Chute, short of this pusher's hill: they run down to it
      const rollout = next != null && p.hill === next.id && f.s > c.data.chute.apex + 10 && f.s < next.from && f.v < 4;
      // the speed that brings them alongside: the buggy's, less a share of the gap still ahead of it (so they're up
      // to speed as it draws level), more when it's past; forwards only unless running down to meet it
      // (while the racer's hand-off waits, they hold level with the buggy: the zone is where they're there to take it)
      const want = Math.max(rollout ? -6 : 0, Math.min(VMAX, f.v + (f.holder && f.holder !== p.hill && p.mode === 'run' ? CATCH_ZONE : CATCH) * (sp - p.ps)));
      if (p.mode === 'wait') {
        p.vp = 0;
        if (rollout || want > 0.3) this.setMode(p, 'run');
      } else {
        p.vp = toward(p.vp, want, (want > p.vp ? 6 : 7) * dt);
        p.ps += p.vp * dt;
        p.plat = toward(p.plat, f.lat + SIDE, 1.5 * dt);
      }
      speed = p.vp;
      this.coursePos(p, p.ps, p.plat, p.vp < -0.4);
    } else if (p.mode === 'drop') {
      p.vp = Math.max(0, p.vp - DROP_DECEL * dt);
      p.ps += p.vp * dt;
      if (p.vp > 0.3) p.plat = toward(p.plat, p.peel, 1.6 * dt);
      speed = p.vp;
      this.coursePos(p, p.ps, p.plat, false);
      const far = p.pos.distanceTo(f.camera);
      if (p.t > DROP_LIFE || (p.vp === 0 && p.t > 2.5 && far > 16) || far > 90) { this.setMode(p, 'off'); return; }
    } else {
      // attach / push: behind the bar, facing along the buggy
      this.barRoot(p, f, p.pos);
      if (p.mode === 'attach') {
        const k = 1 - smooth(p.t / p.attachT);
        p.pos.addScaledVector(p.off, k);
        p.pos.y = this.heightAt(p.pos.x, -p.pos.z);
        if (p.t >= p.attachT) this.setMode(p, 'push');
      }
      const yaw = Math.atan2(_fwd.x, _fwd.z);
      // (taking the bar: turn from the way they were running, e.g. back down the road in the rollout)
      p.yaw = p.mode === 'attach' ? p.yaw0 + Math.atan2(Math.sin(yaw - p.yaw0), Math.cos(yaw - p.yaw0)) * smooth(p.t / p.attachT) : yaw;
      speed = f.v;
      onBar = true;
    }
    // effort: lean and hands on the bar ease in and out
    const k = p.mode === 'attach' ? smooth(p.t / p.attachT) : onBar ? 1 : 0;
    p.lean = p.mode === 'attach' ? Math.max(p.lean, k) : toward(p.lean, k, 3.5 * dt);
    p.ik = p.mode === 'attach' ? k : toward(p.ik, onBar ? 1 : 0, 6 * dt);
    // the rhythm: driving hard or losing the stride (the one with the bar), and a stumble playing out
    p.form = toward(p.form, onBar ? f.form : 0, 2.5 * dt);
    if (p.stumbleT >= 0) { p.stumbleT += dt; if (p.stumbleT > STUMBLE_S) p.stumbleT = -1; }
    this.pose(p, dt, f, Math.abs(speed), onBar);
  }

  /** feet at (s, lat) on the course, facing along it (or back down it) */
  private coursePos(p: Pusher, s: number, lat: number, backwards: boolean) {
    const cs = this.course.sample(s, _cs);
    const x = cs.x - cs.ty * lat, y = cs.y + cs.tx * lat;
    p.pos.set(x, this.heightAt(x, y), -y);
    p.yaw = Math.atan2(cs.tx, -cs.ty) + (backwards ? Math.PI : 0);
  }

  // ------------------------------------------------------------ pose

  private pose(p: Pusher, dt: number, f: CrewFrame, speed: number, solveReach: boolean) {
    const av = p.av;
    const st = p.state;
    st.position.copy(p.pos);
    st.velocity.set(Math.sin(p.yaw) * speed, 0, Math.cos(p.yaw) * speed);
    st.heading = p.yaw - Math.PI;
    st.speed = speed;
    av.yaw = p.yaw;
    // on the bar in a race, they run to the race's stride clock (its footfalls are the racer's beat), from the first step
    const paced = solveReach && f.racing && f.stride >= 0;
    av.stride = paced ? f.stride : null;
    const anim = paced ? 'run' : speed < 0.25 ? 'idle' : speed < 3.2 ? 'walk' : 'run';
    av.object.visible = true;
    av.update(st, anim, dt);
    const rig = p.rig ?? (p.rig = this.rig(av));
    // the bones only carry a clip pose (which the lean and the IK go on top of) for the skinned level, near the camera
    const near = av.object.position.distanceToSquared(f.camera) < NEAR * NEAR;
    if (rig && near && (p.lean > 1e-3 || p.ik > 1e-3)) {
      av.object.updateMatrixWorld(true);
      const yaw = p.yaw;
      const ax = _c.set(Math.cos(yaw), 0, -Math.sin(yaw)); // the body's left: + bends forward
      const D = Math.PI / 180;
      // a stumble: a lurch sideways and the chest dropping, over STUMBLE_S
      const sk = p.stumbleT >= 0 ? Math.sin((Math.PI * p.stumbleT) / STUMBLE_S) : 0;
      const w = p.lean * (1 + FORM_LEAN * p.form) + (sk * STUMBLE_DIP) / LEAN.hips;
      if (sk > 0) {
        _d.set(Math.sin(yaw), 0, Math.cos(yaw)); // facing: + rolls to the right
        rotWorld(rig.hips, _d, STUMBLE_ROLL * sk * D * (this.stumbleSeen % 2 ? 1 : -1));
      }
      rotWorld(rig.hips, ax, LEAN.hips * w * D);
      rotWorld(rig.thighL, ax, -LEAN.hips * w * D);
      rotWorld(rig.thighR, ax, -LEAN.hips * w * D);
      rotWorld(rig.spine, ax, LEAN.spine * w * D);
      rotWorld(rig.chest, ax, LEAN.chest * w * D);
      rotWorld(rig.neck, ax, LEAN.neck * w * D);
      rotWorld(rig.head, ax, LEAN.head * w * D);
      if (p.ik > 1e-3) {
        if (solveReach) this.solveReach(p, rig, f);
        armIK(rig.uaL, rig.faL, rig.hL, f.bar, 1, p.ik);
        armIK(rig.uaR, rig.faR, rig.hR, f.bar, -1, p.ik);
      }
    }
    // never let the camera sit inside the body
    _a.copy(av.object.position).y += 1.0;
    av.hideBody = _a.distanceToSquared(f.camera) < 0.85 * 0.85;
  }

  /** slide the body along the buggy's axis so the shoulders are an arm's reach from the bar */
  private solveReach(p: Pusher, rig: Rig, f: CrewFrame) {
    rig.uaL.getWorldPosition(_a);
    rig.uaR.getWorldPosition(_b);
    _S.addVectors(_a, _b).multiplyScalar(0.5);
    rig.faL.getWorldPosition(_d);
    rig.hL.getWorldPosition(_e);
    const arm = (_a.distanceTo(_d) + _d.distanceTo(_e) + PALM) * REACH;
    const dy = _S.y - f.bar.y;
    const want = Math.sqrt(Math.max(0.0025, arm * arm - dy * dy));
    const have = _T.subVectors(f.bar, _S).dot(_fwd);
    let shift = have - want;
    const back = Math.min(BACK_MAX, Math.max(BACK_MIN, p.back - shift));
    shift = p.back - back;
    p.back = back;
    if (Math.abs(shift) > 1e-5) {
      p.av.object.position.addScaledVector(_fwd, shift);
      p.pos.addScaledVector(_fwd, shift);
      p.av.object.updateMatrixWorld(true);
    }
  }

  private rig(av: PusherAvatar): Rig | null {
    const b = (n: string) => av.bone(n);
    const r = {
      hips: b('hips'), spine: b('spine'), chest: b('chest'), neck: b('neck'), head: b('head'),
      thighL: b('thigh_L'), thighR: b('thigh_R'),
      uaL: b('upper_arm_L'), faL: b('forearm_L'), hL: b('hand_L'),
      uaR: b('upper_arm_R'), faR: b('forearm_R'), hR: b('hand_R'),
    };
    return Object.values(r).every(Boolean) ? (r as Rig) : null;
  }
}

/** Turn a bone by `angle` about a world axis (its parent's world matrix must be current); updates its subtree. */
function rotWorld(bone: THREE.Bone, axis: THREE.Vector3, angle: number) {
  if (Math.abs(angle) < 1e-5) return;
  _q.setFromAxisAngle(axis, angle);
  turnWorld(bone, _q);
}

/** apply a world-space rotation q to a bone: local' = parentQ⁻¹ · q · parentQ · local */
function turnWorld(bone: THREE.Bone, q: THREE.Quaternion) {
  bone.parent!.matrixWorld.decompose(_e, _pq, _scale);
  _t.copy(_pq).invert().multiply(q).multiply(_pq);
  bone.quaternion.premultiply(_t).normalize();
  bone.updateMatrixWorld(true);
}

/**
 * Two-bone IK: the wrist a palm short of the grip (the bar's handle, `side` = +1 left hand / -1 right hand), weight
 * `w` from the clip's pose to the grip; the elbow bends out and down. Upper arm, then forearm, aimed in world space.
 */
function armIK(ua: THREE.Bone, fa: THREE.Bone, hand: THREE.Bone, bar: THREE.Vector3, side: number, w: number) {
  ua.getWorldPosition(_S);
  fa.getWorldPosition(_a);
  hand.getWorldPosition(_b);
  const L1 = _S.distanceTo(_a), L2 = _a.distanceTo(_b);
  // the grip: the bar's handle, either side of its middle
  _T.copy(bar).addScaledVector(_left, side * GRIP_HALF);
  _d.subVectors(_T, _S).normalize();
  _T.addScaledVector(_d, -PALM);
  _T.lerpVectors(_b, _T, w);
  _d.subVectors(_T, _S);
  const d = Math.min(L1 + L2 - 1e-4, Math.max(Math.abs(L1 - L2) + 1e-3, _d.length()));
  _d.normalize();
  // pole: out to the side, down, a little back
  _pole.copy(_left).multiplyScalar(side * 0.6).addScaledVector(UP, -0.6).addScaledVector(_fwd, -0.4);
  _pole.addScaledVector(_d, -_pole.dot(_d)).normalize();
  const a = (L1 * L1 - L2 * L2 + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  // elbow target E, in _c
  _c.copy(_S).addScaledVector(_d, a).addScaledVector(_pole, h);
  aim(ua, _a.sub(_S), _e.subVectors(_c, _S));
  fa.getWorldPosition(_a);
  hand.getWorldPosition(_b);
  _T.copy(_S).addScaledVector(_d, d);
  aim(fa, _b.sub(_a), _e.subVectors(_T, _a));
}

/** turn a bone so the world direction `from` (its segment now) points along `to` */
function aim(bone: THREE.Bone, from: THREE.Vector3, to: THREE.Vector3) {
  const lf = from.length(), lt = to.length();
  if (lf < 1e-6 || lt < 1e-6) return;
  _q.setFromUnitVectors(from.divideScalar(lf), to.divideScalar(lt));
  turnWorld(bone, _q);
}
