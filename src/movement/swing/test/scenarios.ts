import * as THREE from 'three';
import { AnchorPoints, findAnchor } from '../anchors';
import { SWING } from '../tuning';
import type { ModeInput } from '../contracts';
import { SwingMode, type SwingOptions } from '../mode';
import type { World } from './worlds';

/**
 * Deterministic swing scenarios: a Sim steps the mode at a fixed 1/60 s with scripted input, records the path
 * and checks every frame for clipping (the chest or head segment between two frames crossing a surface, or a
 * body point ending inside a building). Shared by the Node runner (test/run.mjs) and the in-app probe.
 */

export interface SimEvent { type: string; t: number; at: THREE.Vector3 }

const GRAV = 9.81;
const _p = new THREE.Vector3();
const _d = new THREE.Vector3();
const _o = new THREE.Vector3();

export class Sim {
  readonly mode: SwingMode;
  readonly events: SimEvent[] = [];
  readonly path: THREE.Vector3[] = [];
  readonly clips: string[] = [];
  /** walking stand-in: true while the swing mode is the active mode */
  active = false;
  t = 0;
  landedAt: THREE.Vector3 | null = null;
  maxSpeed = 0;
  /** lowest height above the terrain while airborne in the swing mode */
  minAir = Infinity;
  private readonly prev = new THREE.Vector3();

  constructor(readonly world: World, opts: SwingOptions = {}) {
    this.mode = new SwingMode({ ...opts, onEvent: (type, at) => { this.events.push({ type, t: this.t, at: at.clone() }); opts.onEvent?.(type, at); } });
  }

  get ctx() { return this.world.ctx; }
  get input(): ModeInput { return this.world.ctx.input; }
  get pos() { return this.world.ctx.state.position; }
  get vel() { return this.world.ctx.state.velocity; }
  count(type: string) { return this.events.filter((e) => e.type === type).length; }

  /** feet at `feet`, velocity `vel`, looking along compass-free yaw (radians, three.js convention) */
  place(feet: THREE.Vector3, vel: THREE.Vector3, yaw: number, grounded = false) {
    const st = this.ctx.state, inp = this.ctx.input;
    st.position.copy(feet); st.velocity.copy(vel); st.grounded = grounded; st.mode = 'walk'; st.heading = yaw;
    Object.assign(inp, { forward: 0, right: 0, up: 0, jump: false, sprint: false, fire: false, altFire: false, interact: false, yaw, pitch: 0 });
    this.active = false;
    this.landedAt = null;
    this.prev.copy(feet);
    this.path.length = 0;
    this.path.push(feet.clone());
  }

  frame(dt = 1 / 60) {
    const ctx = this.ctx, st = ctx.state;
    this.prev.copy(st.position);
    if (!this.active && this.mode.wants(ctx)) {
      this.mode.enter(ctx);
      this.active = true;
    }
    if (this.active) {
      this.mode.update(dt, ctx);
      if (this.mode.done) {
        this.mode.exit(ctx);
        this.active = false;
        st.mode = 'walk';
        this.landedAt = st.position.clone();
      } else if (!st.grounded) {
        this.minAir = Math.min(this.minAir, st.position.y - ctx.heightAt(st.position.x, st.position.z));
      }
    } else {
      this.walk(dt);
    }
    this.maxSpeed = Math.max(this.maxSpeed, st.velocity.length());
    this.checkClip();
    this.path.push(st.position.clone());
    this.t += dt;
  }

  /** run `seconds` of frames; `script(sim)` sets input before each frame; stops early when it returns true */
  run(seconds: number, script?: (sim: Sim) => boolean | void, dt = 1 / 60) {
    const n = Math.round(seconds / dt);
    for (let i = 0; i < n; i++) {
      if (script?.(this) === true) break;
      this.frame(dt);
    }
  }

  /** stand-in for the walking controller: run along on roofs/ground with the current horizontal velocity, fall off edges */
  private walk(dt: number) {
    const ctx = this.ctx, st = ctx.state, v = st.velocity;
    if (!st.grounded) v.y -= GRAV * dt;
    _p.copy(st.position).addScaledVector(v, dt);
    const res = ctx.collideCapsule(st.position, _p, 0.3);
    let g = ctx.heightAt(res.x, res.z);
    _o.set(res.x, res.y + 0.6, res.z);
    const hit = ctx.raycast(_o, _d.set(0, -1, 0), 1.4 + Math.max(0, -v.y * dt));
    if (hit && hit.normal.y > 0.5 && hit.point.y > g) g = hit.point.y;
    if (res.y <= g + (st.grounded ? 0.3 : 0)) { res.y = g; v.y = 0; st.grounded = true; }
    else st.grounded = false;
    st.position.copy(res);
  }

  private checkClip() {
    const ctx = this.ctx, a = this.prev, b = ctx.state.position;
    for (const h of [0.95, 1.55]) {
      _o.set(a.x, a.y + h, a.z);
      _d.set(b.x - a.x, b.y - a.y, b.z - a.z);
      const len = _d.length();
      if (len < 1e-6) continue;
      _d.divideScalar(len);
      const hit = ctx.raycast(_o, _d, len);
      if (hit) this.clips.push(`t=${this.t.toFixed(2)} crossed a surface at ${fmt(hit.point)} (h ${h})`);
    }
    for (const h of [0.5, 1.2]) {
      _p.set(b.x, b.y + h, b.z);
      if (this.world.inside(_p)) this.clips.push(`t=${this.t.toFixed(2)} inside a solid at ${fmt(_p)}`);
    }
  }
}

export function fmt(v: THREE.Vector3) { return `(${v.x.toFixed(1)}, ${v.y.toFixed(1)}, ${v.z.toFixed(1)})`; }

export class Fail extends Error {}
export function check(cond: unknown, msg: string): asserts cond { if (!cond) throw new Fail(msg); }

export interface Test { name: string; run: () => string }
export interface Result { name: string; ok: boolean; detail: string; ms: number }

export function runTests(tests: Test[]): Result[] {
  const out: Result[] = [];
  for (const t of tests) {
    const t0 = performance.now();
    try { out.push({ name: t.name, ok: true, detail: t.run(), ms: performance.now() - t0 }); }
    catch (e) { out.push({ name: t.name, ok: false, detail: e instanceof Error ? e.message : String(e), ms: performance.now() - t0 }); }
  }
  return out;
}

/** yaw (three.js convention) that looks along compass heading `deg` (0 north, 90 east) */
export const yawOf = (deg: number) => -deg * Math.PI / 180;
/** horizontal velocity along compass heading `deg` */
export const along = (deg: number, speed: number, up = 0) => new THREE.Vector3(Math.sin(deg * Math.PI / 180) * speed, up, -Math.cos(deg * Math.PI / 180) * speed);

const noClip = (s: Sim) => check(s.clips.length === 0, `clipped ${s.clips.length}x: ${s.clips.slice(0, 3).join('; ')}`);

// ------------------------------------------------------------------------------------------------ synthetic
export function syntheticTests(world: World): Test[] {
  return [
    {
      name: 'anchors: found on the towers beside the avenue, ahead and above',
      run: () => {
        const a = findAnchor(world.ctx, new THREE.Vector3(0, 12, -100), new THREE.Vector3(0, 0, -10), yawOf(0));
        check(a, 'no anchor found in the avenue');
        check(a.point.y > 12 + 4 && a.point.z < -100, `anchor not ahead/above: ${fmt(a.point)}`);
        check(Math.abs(a.point.x) > 19.5, `anchor not on a tower: ${fmt(a.point)}`);
        check(a.distance >= 6 && a.distance <= 100, `distance ${a.distance.toFixed(1)}`);
        return `anchor ${fmt(a.point)} at ${a.distance.toFixed(1)} m, score ${a.score.toFixed(2)}`;
      },
    },
    {
      name: 'anchors: none in open sky (no web, no swing)',
      run: () => {
        let found = 0;
        for (const [x, y, z] of [[1000, 20, 0], [1000, 60, -300], [600, 5, 200]]) {
          for (let k = 0; k < 8; k++) if (findAnchor(world.ctx, new THREE.Vector3(x, y, z), new THREE.Vector3(), (k * Math.PI) / 4)) found++;
        }
        check(found === 0, `${found} anchors found in open sky`);
        const s = new Sim(world);
        s.place(new THREE.Vector3(1000, 40, 0), along(0, 10), yawOf(0));
        s.run(4, (sim) => { sim.input.fire = true; });
        check(s.count('attach') === 0 && s.count('web') === 0, `webbed the sky: ${s.count('web')} webs`);
        check(s.ctx.state.grounded, 'did not fall to the ground');
        return `0 anchors from 24 probes; holding swing for 4 s in open sky just falls (${fmt(s.pos)})`;
      },
    },
    {
      name: 'release preserves momentum',
      run: () => {
        const s = new Sim(world);
        s.place(new THREE.Vector3(0, 22, -60), along(0, 12), yawOf(0));
        let before: THREE.Vector3 | null = null, after: THREE.Vector3 | null = null;
        s.run(6, (sim) => {
          const attachedFor = sim.mode.attached ? sim.t - (sim.events.filter((e) => e.type === 'attach').pop()?.t ?? sim.t) : 0;
          if (!before && sim.mode.attached && attachedFor > 1.0) { before = sim.vel.clone(); sim.input.fire = false; return; }
          if (before && !after) { after = sim.vel.clone(); return true; }
          sim.input.fire = !before;
        });
        check(before && after, 'never attached long enough to release');
        const b = before as THREE.Vector3, a = after as THREE.Vector3;
        const dv = Math.abs(a.length() - b.length());
        const ang = (b.angleTo(a) * 180) / Math.PI;
        check(dv < 0.6, `speed changed by ${dv.toFixed(2)} m/s on release`);
        check(ang < 4, `direction changed by ${ang.toFixed(1)} deg on release`);
        const hs0 = Math.hypot(a.x, a.z);
        s.run(0.5);
        const hs1 = Math.hypot(s.vel.x, s.vel.z);
        check(s.mode.phase !== 'swing', 'still attached after release');
        check(hs1 > hs0 * 0.9, `horizontal speed decayed ${hs0.toFixed(1)} -> ${hs1.toFixed(1)}`);
        noClip(s);
        return `|v| ${b.length().toFixed(2)} -> ${a.length().toFixed(2)} m/s (${ang.toFixed(2)} deg) on release; horizontal ${hs0.toFixed(1)} -> ${hs1.toFixed(1)} m/s 0.5 s later`;
      },
    },
    {
      name: 'chaining 3+ swings down the avenue without touching the ground or clipping',
      run: () => {
        const s = new Sim(world);
        s.place(new THREE.Vector3(0, 24, -10), along(0, 10), yawOf(0));
        // press, hold ~1.4 s (or until past the bottom and rising), release, short gap, press again
        let held = 0, gap = 0;
        s.run(14, (sim) => {
          if (sim.landedAt || sim.pos.z < -560) return true;
          if (sim.input.fire) {
            held += 1 / 60;
            if (sim.mode.attached && held > 0.9 && sim.vel.y > 2) { sim.input.fire = false; gap = 0; }
          } else {
            gap += 1 / 60;
            if (gap > 0.25) { sim.input.fire = true; held = 0; }
          }
        });
        const attaches = s.count('attach');
        const z = -s.pos.z;
        check(attaches >= 3, `only ${attaches} swings`);
        check(z > 200, `only travelled ${z.toFixed(0)} m`);
        check(!s.landedAt || -s.landedAt.z > 200, `landed early at ${s.landedAt && fmt(s.landedAt)}`);
        check(s.maxSpeed <= SWING.maxSpeed + 0.01, `speed cap exceeded: ${s.maxSpeed.toFixed(1)} m/s`);
        noClip(s);
        return `${attaches} swings, ${z.toFixed(0)} m down the avenue in ${s.t.toFixed(1)} s, max ${s.maxSpeed.toFixed(1)} m/s, min ${s.minAir.toFixed(1)} m above ground`;
      },
    },
    {
      name: 'auto-chain: holding the button keeps swinging',
      run: () => {
        const s = new Sim(world);
        s.place(new THREE.Vector3(0, 24, -10), along(0, 10), yawOf(0));
        s.run(12, (sim) => { if (sim.landedAt || sim.pos.z < -560) return true; sim.input.fire = true; });
        check(s.count('attach') >= 3, `only ${s.count('attach')} swings`);
        noClip(s);
        return `${s.count('attach')} swings, ${(-s.pos.z).toFixed(0)} m, ${s.landedAt ? `landed at ${fmt(s.landedAt)}` : 'still airborne'}`;
      },
    },
    {
      name: 'no tunnelling: 40 m/s into a 0.2 m wall',
      run: () => {
        const s = new Sim(world);
        s.place(new THREE.Vector3(0, 10, -600), along(0, 40), yawOf(0));
        s.mode.enter(s.ctx); s.active = true;
        s.run(2);
        check(s.pos.z > -640, `went through the wall: ${fmt(s.pos)}`);
        noClip(s);
        return `stopped at z ${s.pos.z.toFixed(2)} (wall at -639.9), ${s.count('wall')} wall cling`;
      },
    },
    {
      name: 'jump at the bottom of the arc boosts more than mid-arc',
      run: () => {
        const boost = (bottom: boolean) => {
          const s = new Sim(world);
          s.place(new THREE.Vector3(0, 22, -60), along(0, 12), yawOf(0));
          let vy0 = 0, vy1 = 0, done = false, prevVy = 0;
          s.run(6, (sim) => {
            if (done) return true;
            sim.input.fire = true;
            if (sim.mode.attached && !sim.input.jump) {
              const a = sim.mode.pivot, p = sim.pos;
              const below = (a.y - p.y - 1.75) / Math.max(1, sim.mode.ropeLength);
              // bottom: the frame the swing stops descending; mid: on the way down, rope 45 deg or more from vertical
              const atBottom = prevVy < 0 && sim.vel.y >= 0;
              const atMid = below < 0.7 && sim.vel.y < 0;
              if (sim.t > (bottom ? 0.4 : 0.15) && (bottom ? atBottom : atMid)) { vy0 = sim.vel.y; sim.input.jump = true; return; }
            }
            prevVy = sim.vel.y;
            if (sim.input.jump) { vy1 = sim.vel.y; done = true; }
          });
          check(done, `never reached the ${bottom ? 'bottom' : 'mid'} of a swing`);
          void vy0;
          return vy1;
        };
        const b = boost(true), m = boost(false);
        check(b > m + 1.5, `upward speed after a bottom jump ${b.toFixed(2)} vs mid-arc ${m.toFixed(2)}`);
        return `upward speed after the jump: ${b.toFixed(1)} m/s at the bottom vs ${m.toFixed(1)} m/s mid-arc`;
      },
    },
    {
      name: 'web zip perches on a roof edge',
      run: () => {
        const s = new Sim(world);
        // standing in the avenue looking up at the near tower's top edge
        s.place(new THREE.Vector3(-14, 0, -20), new THREE.Vector3(), yawOf(270), true);
        const cam = s.ctx.camera;
        cam.position.set(-14, 1.6, -20);
        cam.updateMatrixWorld();
        const top = 32; // tower 0 west: 32 m
        s.input.yaw = yawOf(270);
        s.input.pitch = Math.atan2(top - 1.6 - 0.2, 6);
        s.run(5, (sim) => { if (sim.landedAt) return true; sim.input.altFire = sim.t < 0.1; });
        check(s.count('zip') === 1, `zips: ${s.count('zip')}`);
        check(s.count('perch') === 1, `no perch (ended at ${fmt(s.pos)})`);
        check(Math.abs(s.pos.y - top) < 0.3, `not on the roof: ${fmt(s.pos)}`);
        noClip(s);
        return `zipped and perched on the roof at ${fmt(s.pos)} after ${s.t.toFixed(2)} s`;
      },
    },
    {
      name: 'wall cling: hitting a wall in the air sticks briefly, jump kicks off',
      run: () => {
        const s = new Sim(world);
        // flying west into the near tower's east face (x = -20) at 10 m up
        s.place(new THREE.Vector3(-10, 10, -20), along(270, 12, 2), yawOf(270));
        s.mode.enter(s.ctx); s.active = true;
        let clungAt = -1, kicked = false, vx = 0;
        s.run(3, (sim) => {
          if (sim.mode.phase === 'wall' && clungAt < 0) clungAt = sim.t;
          if (clungAt >= 0 && !kicked && sim.t - clungAt > 0.4) { sim.input.jump = true; kicked = true; return; }
          if (kicked && sim.input.jump) { sim.input.jump = false; vx = sim.vel.x; }
        });
        check(clungAt >= 0, 'never clung to the wall');
        check(kicked && vx > 3, `wall jump did not push off the wall (vx ${vx.toFixed(1)})`);
        noClip(s);
        return `clung at t=${clungAt.toFixed(2)} s, wall jump out at ${vx.toFixed(1)} m/s`;
      },
    },
    {
      name: 'tree anchors: a tall crown in the open works, one behind a tower does not',
      run: () => {
        // a 20 m tree crown out in the open east of the avenue, and one hidden behind the first west tower
        const open = new THREE.Vector3(700, 18, -60), hidden = new THREE.Vector3(-70, 18, -20);
        const pts = new AnchorPoints([open, hidden]);
        const a = findAnchor(world.ctx, new THREE.Vector3(700, 4, -30), new THREE.Vector3(0, 0, -8), yawOf(0), pts);
        check(a && a.kind === 'point' && a.point.distanceTo(open) < 0.01, `open crown not used: ${a ? fmt(a.point) : 'none'}`);
        const b = findAnchor(world.ctx, new THREE.Vector3(10, 4, -20), new THREE.Vector3(), yawOf(270), new AnchorPoints([hidden]));
        check(!b || b.kind !== 'point', 'webbed a crown through a building');
        return `open crown at ${a.distance.toFixed(1)} m used; occluded crown rejected${b ? ` (took a wall at ${fmt(b.point)} instead)` : ''}`;
      },
    },
    {
      name: 'landing hands back to walking (onDone)',
      run: () => {
        let doneCalls = 0;
        const s = new Sim(world, { onDone: () => doneCalls++ });
        s.place(new THREE.Vector3(0, 22, -60), along(0, 12), yawOf(0));
        s.run(10, (sim) => { if (sim.landedAt) return true; sim.input.fire = sim.t < 1.5; });
        check(s.landedAt && doneCalls === 1, `landed ${!!s.landedAt}, onDone x${doneCalls}`);
        check(Math.abs(s.landedAt.y) < 0.05 || s.ctx.state.grounded, `landing height ${fmt(s.landedAt)}`);
        noClip(s);
        return `landed at ${fmt(s.landedAt)} after ${s.t.toFixed(1)} s, onDone once`;
      },
    },
  ];
}

// ------------------------------------------------------------------------------------------------ campus
/** feet on the roof (or ground) under local (east, north) */
export function standOn(world: World, x: number, y: number): THREE.Vector3 {
  const hit = world.ctx.raycast(new THREE.Vector3(x, 200, -y), new THREE.Vector3(0, -1, 0), 400);
  const g = world.ground(x, y);
  return new THREE.Vector3(x, Math.max(g, hit && hit.normal.y > 0.5 ? hit.point.y : g), -y);
}

export function campusTests(world: World): Test[] {
  return [
    {
      name: 'campus: anchors near buildings (Tepper, Doherty, Wean, Hamerschlag, Hunt, Gates, Purnell)',
      run: () => {
        // [x, y (local), heading deg] standing 6-12 m up beside each building, looking toward it
        const spots: [string, number, number, number][] = [
          ['Tepper (quad side)', 95, 15, 300], ['Doherty (Mall)', 90, -330, 0], ['Wean (Mall)', 0, -300, 0],
          ['Hamerschlag', -55, -290, 270], ['Hunt (CFA lawn)', 150, -392, 180], ['Gates', 80, -125, 180],
          ['Purnell (the Cut)', 215, -160, 270],
        ];
        const lines: string[] = [];
        for (const [name, x, y, hd] of spots) {
          const feet = standOn(world, x, y);
          check(feet.y - world.ground(x, y) < 1, `${name} spot is on a roof`);
          feet.y += 8;
          const a = findAnchor(world.ctx, feet, new THREE.Vector3(), yawOf(hd));
          check(a, `no anchor near ${name} from ${fmt(feet)}`);
          lines.push(`${name}: ${a.distance.toFixed(0)} m, +${(a.point.y - feet.y).toFixed(0)} m`);
        }
        return lines.join('; ');
      },
    },
    {
      name: 'campus: anchors only on buildings; none in open sky or far from buildings',
      run: () => {
        let probes = 0, found = 0, far = 0, farFound = 0, high = 0;
        const off: string[] = [];
        // a 20 m grid over the map, 10 m above the ground, looking 4 ways
        for (let x = -280; x <= 580; x += 20) for (let y = -540; y <= 260; y += 20) {
          const feet = standOn(world, x, y);
          if (feet.y - world.ground(x, y) > 1) continue; // on a roof
          feet.y += 10;
          const isFar = world.solidDistance(feet) > SWING.rayMax;
          for (let k = 0; k < 4; k++) {
            probes++;
            const a = findAnchor(world.ctx, feet, new THREE.Vector3(), (k * Math.PI) / 2);
            if (isFar) far++;
            if (!a) continue;
            found++;
            if (isFar) farFound++;
            // the anchor must be on a building (within 0.5 m of a solid's bounds)
            if (world.solidDistance(a.point) > 0.5 && off.length < 3) off.push(fmt(a.point));
          }
        }
        // straight up into the sky, 120 m above the campus
        for (const [x, y] of [[100, -150], [150, -300], [250, -200], [60, 10]]) {
          const feet = standOn(world, x, y); feet.y = 120;
          for (let k = 0; k < 8; k++) if (findAnchor(world.ctx, feet, new THREE.Vector3(), (k * Math.PI) / 4)) high++;
        }
        check(off.length === 0, `anchors off the buildings: ${off.join(', ')}`);
        check(farFound === 0, `${farFound} anchors found more than ${SWING.rayMax} m from any building`);
        check(high === 0, `${high} anchors found 120 m up`);
        check(found > probes * 0.3, `anchors found from only ${found}/${probes} ground probes`);
        return `${found}/${probes} ground-level probes found an anchor, all on buildings; ${far} probes far from buildings and 32 probes 120 m up found none`;
      },
    },
    {
      name: 'campus: chained swings west down the Mall (Doherty/Wean ↔ Baker/Porter) toward Hamerschlag',
      run: () => {
        const s = new Sim(world);
        const start = standOn(world, 132, -332); start.y += 12;
        s.place(start, along(272, 10), yawOf(272));
        s.run(12, (sim) => { if (sim.landedAt || sim.pos.x < -60) return true; sim.input.fire = true; sim.input.yaw = yawOf(272); });
        noClip(s);
        const travelled = start.x - s.pos.x;
        check(s.count('attach') >= 3, `only ${s.count('attach')} swings`);
        check(travelled > 120, `only ${travelled.toFixed(0)} m along the Mall`);
        return `${s.count('attach')} swings, ${travelled.toFixed(0)} m west in ${s.t.toFixed(1)} s, max ${s.maxSpeed.toFixed(1)} m/s, min ${s.minAir.toFixed(1)} m above ground${s.landedAt ? `, landed at local (${s.landedAt.x.toFixed(0)}, ${(-s.landedAt.z).toFixed(0)})` : ''}`;
      },
    },
    {
      name: "campus: from Tepper's roofline across the Tepper Quad (no clipping)",
      run: () => {
        const s = new Sim(world);
        // the upper roofline of Tepper (33.1 m, ~23 m above the lawn) at its east edge: a running jump off it,
        // heading east-north-east over the quad toward the Morewood E-Tower, swing button and forward held
        const start = standOn(world, 47, 28);
        const roof = start.y;
        const hd = 75;
        s.place(start, along(hd, 7, 4), yawOf(hd), false);
        let quadTouch: THREE.Vector3 | null = null;
        s.run(12, (sim) => {
          if (sim.landedAt) return true;
          sim.input.fire = true;
          sim.input.yaw = yawOf(hd);
          sim.input.forward = 1;
          const p = sim.pos, x = p.x, y = -p.z;
          // the quad: the lawn and paths between Tepper (west), the E-Tower (east), Forbes (south) and Morewood Ave
          if (!quadTouch && sim.ctx.state.grounded && x > 56 && x < 150 && y > -40 && y < 75) quadTouch = p.clone();
        });
        noClip(s);
        const end = s.landedAt ?? s.pos;
        check(s.count('attach') >= 1, 'no web stuck');
        check(!quadTouch, `touched the quad lawn at ${quadTouch && fmt(quadTouch)}`);
        check(end.x > 140, `only reached x ${end.x.toFixed(1)}`);
        return `roof ${roof.toFixed(1)} m: ${s.count('attach')} webs, ended at ${fmt(end)} (local ${end.x.toFixed(0)}, ${(-end.z).toFixed(0)}) after ${s.t.toFixed(1)} s, max ${s.maxSpeed.toFixed(1)} m/s, min ${s.minAir.toFixed(1)} m above ground`;
      },
    },
  ];
}
