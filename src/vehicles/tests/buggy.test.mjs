// Deterministic buggy tests: physics, collisions, curbs, drive mode enter / exit, placement.
// Runs the TypeScript sources directly (Node type stripping):
//   node --test src/vehicles/tests/buggy.test.mjs
// Every scenario steps update(1/60) (or a coarser dt where it says so) in a loop: no clocks, no randomness.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import * as THREE from 'three';
import { MovingBoxes } from '../../physics/boxes.ts';
import { CurbIndex } from '../curbs.ts';
import { Beam } from '../beam.ts';
import { CM_HEAD_DECL, CM_HEADLIGHTS, HEAD_COLS, HEAD_MAX, HEAD_FLOATS, Headlights, headUniforms } from '../../render/headlights.ts';
import { Pack, dashBars, lampsWanted } from '../dash.ts';
import { DriveMode } from '../drive.ts';
import { PARKED, overdue } from '../parked.ts';
import { BuggyBody, PUSH_MAX, RACE_PUSH_ACC, RACE_PUSH_MAX } from '../physics.ts';
import { findSpawn } from '../placement.ts';
import { BUGGY_IDS, BUGGY_SPECS, FREE_RIDE, RACECAR, VEHICLE_IDS, buggySpec } from '../specs.ts';
import { FLOAT, FLOAT_DEEP, GROUND_GRIP, brush, groundGrip, loadGrip, slideGrip } from '../tyres.ts';

const DT = 1 / 60;
const FREE = { steer: 0, brake: 0, push: 0 };

/** a world from a height function and optional meshes (DoubleSide raycasts, like the ColliderSet adapter) */
function world(height, meshes = [], extra = {}) {
  const rc = new THREE.Raycaster();
  for (const m of meshes) m.updateMatrixWorld(true);
  return {
    heightAt: height,
    raycast: meshes.length ? (o, d, max) => {
      rc.set(o, d);
      rc.far = max;
      const h = rc.intersectObjects(meshes, false)[0];
      if (!h) return null;
      const n = h.face.normal.clone().transformDirection(h.object.matrixWorld);
      return { point: h.point, normal: n, distance: h.distance, object: h.object };
    } : null,
    ...extra,
  };
}

function box(w, h, d, x, y, z) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
  m.position.set(x, y, z);
  return m;
}

const flat = () => 0;

function run(body, w, seconds, ctl = FREE, dt = DT, each) {
  const n = Math.round(seconds / dt);
  for (let i = 0; i < n; i++) { body.step(dt, ctl, w); each?.(body, i); }
}

test('every variant: sane dimensions and a tipping limit between 0.5 g and 1 g', () => {
  assert.ok(BUGGY_SPECS.length >= 3 && BUGGY_SPECS.length <= 5);
  for (const s of BUGGY_SPECS) {
    assert.ok(s.length >= 2.5 && s.length <= 3.2, `${s.id} length ${s.length}`);
    assert.ok(s.width >= 0.55 && s.width <= 0.9, `${s.id} width`);
    assert.ok(s.height >= 0.5 && s.height <= 0.8, `${s.id} height`);
    assert.ok(s.clearance <= 0.05, `${s.id} clearance`);
    assert.equal(s.wheels.length, 3);
    assert.ok(s.tipAccel > 0.5 * 9.81 && s.tipAccel < 1.0 * 9.81, `${s.id} tipAccel ${s.tipAccel.toFixed(2)}`);
  }
});

test('released at the top of a slope it accelerates downhill, then stops on the flat', () => {
  // 8 % down toward -z (north) for 40 m, then flat
  const h = (x, z) => (z > -40 ? 0.08 * z : -3.2);
  const w = world(h);
  const b = new BuggyBody(buggySpec('comet'));
  b.place(0, -1.5, 0, w);
  // parking brake holds it
  run(b, w, 2);
  assert.ok(Math.abs(b.v) < 1e-6 && Math.abs(b.pos.z + 1.5) < 1e-3, 'held by the parking brake');
  b.brakeHold = false;
  const speeds = [];
  run(b, w, 6, FREE, DT, (bb, i) => { if (i % 60 === 59) speeds.push(bb.v); });
  for (let i = 1; i < speeds.length; i++) assert.ok(speeds[i] > speeds[i - 1], `accelerating downhill: ${speeds.map((v) => v.toFixed(2))}`);
  assert.ok(b.pos.z < -1.5 - 10, 'it went downhill');
  // energy bound: it can never beat a frictionless drop of 3.2 m
  let vmax = 0, stoppedAt = -1;
  run(b, w, 240, FREE, DT, (bb, i) => { vmax = Math.max(vmax, bb.v); if (stoppedAt < 0 && bb.pos.z < -40 && Math.abs(bb.v) < 1e-4) stoppedAt = i; });
  assert.ok(vmax < Math.sqrt(2 * 9.81 * 3.2), `vmax ${vmax.toFixed(2)} below the free-fall bound`);
  assert.ok(stoppedAt > 0, 'it came to rest on the flat');
  assert.ok(Math.abs(b.v) < 1e-4 && b.pos.z < -40, `rests on the flat at z ${b.pos.z.toFixed(1)}`);
});

test('rolling resistance and drag stop a coasting buggy on the flat in a realistic distance', () => {
  const w = world(flat);
  const b = new BuggyBody(buggySpec('kestrel'));
  b.place(0, 0, 0, w);
  b.brakeHold = false;
  b.v = 5;
  run(b, w, 200);
  const d = -b.pos.z;
  assert.equal(b.v, 0);
  assert.ok(d > 60 && d < 150, `coasted ${d.toFixed(1)} m from 5 m/s`);
});

test('the brake stops it from 15 mph inside the Sweepstakes brake-test distance (62 ft)', () => {
  const w = world(flat);
  for (const s of BUGGY_SPECS) {
    const b = new BuggyBody(s);
    b.place(0, 0, 0, w);
    b.occupied = true;
    b.v = 6.7;
    run(b, w, 6, { steer: 0, brake: 1, push: 0 });
    assert.equal(b.v, 0);
    assert.ok(-b.pos.z < 18.9, `${s.id} stopped in ${(-b.pos.z).toFixed(1)} m`);
  }
});

test('a building stops it: no tunnelling at 15 m/s (dt 1/60) or 30 m/s (dt 1/20), head-on or glancing', () => {
  const wall = box(200, 10, 10, 0, 5, -25);         // face at z = -20
  const w = world(flat, [wall]);
  for (const [v, dt, yaw] of [[15, DT, 0], [30, 1 / 20, 0], [12, DT, 0.6], [25, 1 / 30, -0.4]]) {
    const b = new BuggyBody(buggySpec('viper'));
    b.place(0, 0, yaw, w);
    b.brakeHold = false;
    b.occupied = true;
    b.v = v;
    let minNose = Infinity, impact = 0;
    run(b, w, 4, FREE, dt, (bb) => {
      // every probe corner stays on the near side of the face
      const s = Math.sin(bb.yaw), c = Math.cos(bb.yaw);
      // the real shell outline (pointed nose) from the section function
      for (const sf of [0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4]) {
        const f = bb.spec.length * (0.5 - sf), hw = bb.spec.section(sf).hw;
        for (const r of [-hw, 0, hw]) minNose = Math.min(minNose, bb.pos.z - c * f - s * r);
      }
      impact = Math.max(impact, bb.events.impact);
    });
    assert.ok(minNose > -20.05, `v ${v} dt ${dt.toFixed(3)} yaw ${yaw}: reached z ${minNose.toFixed(3)} (wall at -20)`);
    assert.ok(impact > 1, 'an impact was reported');
    if (yaw !== 0) assert.ok(Math.abs(b.pos.x) > 2, `glancing hit slides along the wall (x ${b.pos.x.toFixed(2)})`);
  }
});

test('a kerb blocks it from the road side, a dropped crossing lets it through', () => {
  // kerb along three z = -10 (local north y = 10), drawn east→west so the road (left) is to the south
  const run1 = { path: [[50, 10], [-50, 10]] };
  const run2 = { path: [[50, 10], [-50, 10]], drops: [[48, 52, 'crosswalk']] }; // s 48..52 ≈ x 2..-2
  for (const [runDef, through] of [[run1, false], [run2, true]]) {
    const w = world(flat, [], { curbs: new CurbIndex([runDef]) });
    const b = new BuggyBody(buggySpec('comet'));
    b.place(0, 0, 0, w);
    b.brakeHold = false; b.occupied = true; b.v = 6;
    run(b, w, 4);
    const nose = b.pos.z - b.spec.length / 2;
    if (through) assert.ok(b.pos.z < -10, `drove through the dropped kerb (z ${b.pos.z.toFixed(2)})`);
    else assert.ok(nose > -10.05, `held by the kerb (nose z ${nose.toFixed(3)})`);
  }
  // from the sidewalk side it drops off the kerb onto the road
  const w = world(flat, [], { curbs: new CurbIndex([run1]) });
  const b = new BuggyBody(buggySpec('comet'));
  b.place(0, -14, Math.PI, w);                          // north of the kerb, facing south
  b.brakeHold = false; b.occupied = true; b.v = 4;
  run(b, w, 3);
  assert.ok(b.pos.z > -8, `rolled off the kerb onto the road (z ${b.pos.z.toFixed(2)})`);
});

test('buggies collide with each other (swept circles) and pass on momentum', () => {
  const bodies = [];
  const w = world(flat, [], { bodies });
  const a = new BuggyBody(buggySpec('comet')), t = new BuggyBody(buggySpec('frost'));
  bodies.push(a, t);
  a.place(0, 0, 0, w); t.place(0, -8, 0, w);
  a.brakeHold = false; a.occupied = true; a.v = 9;
  t.brakeHold = false;
  let minGap = Infinity;
  for (let i = 0; i < 240; i++) {
    a.step(DT, FREE, w); t.step(DT, FREE, w);
    // centre distance of the nearest circles
    for (const f1 of a.spec.circles) for (const f2 of t.spec.circles) {
      const d = Math.hypot(0, (a.pos.z - f1) - (t.pos.z - f2));
      minGap = Math.min(minGap, d - a.spec.radius - t.spec.radius);
    }
  }
  assert.ok(minGap > -0.02, `no overlap (min gap ${minGap.toFixed(3)} m)`);
  assert.ok(t.pos.z < -8.5, 'the struck buggy moved');
  assert.ok(a.v < 9 * 0.6, 'the striker lost speed');
});

test('the push works only at low speed and on gentle grades', () => {
  const w = world(flat);
  const b = new BuggyBody(buggySpec('nova'));
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false;
  run(b, w, 8, { steer: 0, brake: 0, push: 1 });
  assert.ok(b.v > 2 && b.v <= PUSH_MAX, `pushed to ${b.v.toFixed(2)} m/s`);
  b.v = 10;
  run(b, w, 1, { steer: 0, brake: 0, push: 1 });
  assert.ok(b.v < 10, 'no push at speed');
  // up a 15 % grade pushing does not hold it
  const hill = world((x, z) => -0.15 * z);              // uphill toward -z
  const c = new BuggyBody(buggySpec('nova'));
  c.place(0, 0, 0, hill);
  c.occupied = true; c.brakeHold = false;
  run(c, hill, 3, { steer: 0, brake: 0, push: 1 });
  assert.ok(c.v < 0, `rolls back down the hill (v ${c.v.toFixed(2)})`);
});

test('steering: a gentle full-lock turn at low speed circles; at 16 m/s the tippiest buggy goes over', () => {
  const w = world(flat);
  const b = new BuggyBody(buggySpec('comet'));
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false; b.v = 5;
  const yaw0 = b.yaw;
  run(b, w, 2, { steer: 1, brake: 0, push: 0 });
  assert.ok(b.yaw < yaw0 - 0.3, `turned right (yaw ${b.yaw.toFixed(2)})`);
  assert.equal(b.tipped, 0, 'still upright at 5 m/s');
  // (the most stable ones, Comet included, skid and scrub off speed before they roll on the flat)
  const fast = new BuggyBody(buggySpec('kestrel'));
  fast.place(0, 0, 0, w);
  fast.occupied = true; fast.brakeHold = false; fast.v = 16;
  let tipped = false;
  run(fast, w, 6, { steer: 1, brake: 0, push: 0 }, DT, (bb) => { tipped ||= bb.events.tipped; });
  assert.ok(tipped && fast.tipped === -1, 'turning right hard at speed throws it onto its left side');
  assert.ok(Math.abs(fast.v) < 1, 'and it slides to a stop');
  fast.rightUp(w);
  assert.equal(fast.tipped, 0);
});

test('terrain following: bottoms out on a sharp hump, flies off a ramp lip and lands', () => {
  // 7 cm hump, 1.2 m wide, at z = -10
  const hump = (x, z) => Math.max(0, 0.07 - (0.07 * Math.abs(z + 10)) / 0.6);
  const w = world(hump);
  const b = new BuggyBody(buggySpec('kestrel'));
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false; b.v = 3;
  let scrape = 0;
  run(b, w, 6, FREE, DT, (bb) => { scrape = Math.max(scrape, bb.events.scrape); });
  assert.ok(scrape > 0.005, `scraped the belly (${(scrape * 100).toFixed(1)} cm)`);
  // ramp: 25 % up for 3 m then a 1 m drop
  const ramp = (x, z) => (z > -3 ? Math.max(0, -0.25 * z) : z > -4 ? 0.75 : -0.25);
  const w2 = world(ramp);
  const c = new BuggyBody(buggySpec('kestrel'));
  c.place(0, 3, 0, w2);
  c.occupied = true; c.brakeHold = false; c.v = 12;
  let air = 0, bump = 0;
  run(c, w2, 3, FREE, DT, (bb) => { if (!bb.grounded) air++; bump = Math.max(bump, bb.events.bump); });
  assert.ok(air > 3, `airborne for ${air} frames`);
  assert.ok(bump > 1.2, `landed with a jolt (${bump.toFixed(2)} m/s)`);
  assert.ok(c.grounded, 'back on the ground');
});

test('drive mode: enter sets mode drive, the camera chases low, exit puts the player beside the buggy', () => {
  const wall = box(0.5, 4, 60, -1.05, 2, -20);     // a wall along the left side, face at x = -0.8
  const w = world(flat, [wall]);
  const b = new BuggyBody(buggySpec('comet'));
  b.place(0, 0, 0, w);
  let occupied = false;
  const mode = new DriveMode();
  mode.world = w;
  mode.target = { body: b, setOccupied(on) { occupied = on; } };
  const state = { position: new THREE.Vector3(5, 0, 5), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0 };
  const input = { forward: 0, right: 0, up: 0, jump: false, sprint: false, fire: false, altFire: false, interact: true, yaw: 0, pitch: 0 };
  const camera = new THREE.PerspectiveCamera();
  const ctx = { state, input, camera, scene: new THREE.Scene(), heightAt: flat, raycast: w.raycast, collideCapsule: (f, t) => t };
  let exitAsked = 0;
  mode.onRequestExit = () => { exitAsked++; };
  mode.enter(ctx);
  assert.equal(state.mode, 'drive');
  assert.ok(occupied && b.occupied && !b.brakeHold);
  input.forward = 1;
  for (let i = 0; i < 180; i++) mode.update(DT, ctx);
  assert.equal(exitAsked, 0, 'the E press that got us in does not get us out');
  assert.ok(b.v > 1 && state.speed === Math.abs(b.v), 'pushed off');
  assert.ok(state.position.distanceTo(b.pos) < 1e-9, 'state follows the buggy');
  assert.ok(camera.position.z > b.pos.z + 2 && camera.position.y < b.pos.y + 1.5, 'low chase camera behind');
  input.forward = 0; input.jump = true; // Space only brakes (S would back up once stopped)
  for (let i = 0; i < 180; i++) mode.update(DT, ctx);
  input.jump = false;
  assert.equal(b.v, 0, 'braked to a stop');
  input.interact = false; mode.update(DT, ctx);
  input.interact = true; mode.update(DT, ctx);
  assert.equal(exitAsked, 1, 'a fresh E press asks to get out');
  mode.exit(ctx);
  assert.equal(state.mode, 'walk');
  assert.ok(!occupied && !b.occupied && b.brakeHold, 'parked again');
  // the left side is walled off, so the player gets out on the right
  const s = Math.sin(b.yaw), c = Math.cos(b.yaw);
  const right = c * (state.position.x - b.pos.x) - s * (state.position.z - b.pos.z);
  assert.ok(right > b.spec.width / 2 + 0.3, `got out on the right (${right.toFixed(2)} m)`);
  assert.equal(mode.target, null);
});

test('placement: fits on open ground, refuses steep ground and walls, avoids other buggies', () => {
  const spec = buggySpec('comet');
  const open = world(flat, [box(0.5, 0.5, 0.5, 100, 0, 100)]);
  const r = findSpawn(spec, 0, 0, 0, open);
  assert.ok(r.ok, r.reason);
  assert.ok(r.z < -spec.length / 2, 'in front of the player');
  const steep = world((x, z) => -0.4 * z);
  assert.equal(findSpawn(spec, 0, 0, 0, steep).reason, 'too steep');
  const walled = world(flat, [box(40, 4, 40, 0, 2, -22)]);   // wall face 2 m ahead, covers the whole fan
  assert.equal(findSpawn(spec, 0, 0, 0, walled).ok, false);
  const bodies = [];
  const w = world(flat, [box(0.5, 0.5, 0.5, 100, 0, 100)], { bodies });
  const first = findSpawn(spec, 0, 0, 0, w);
  const b = new BuggyBody(spec); b.place(first.x, first.z, first.yaw, w); bodies.push(b);
  const second = findSpawn(spec, 0, 0, 0, w);
  assert.ok(second.ok && Math.hypot(second.x - first.x, second.z - first.z) > 0.5, 'the second goes beside the first');
  // aligned with a road under it
  const roads = [{ width: 10, path: [[-50, 5], [50, 5]] }];             // east-west road through z = -5
  const onRoad = findSpawn(spec, 0, 0, 0.3, open, { roads });
  assert.ok(onRoad.ok && Math.abs(Math.abs(onRoad.yaw) - Math.PI / 2) < 1e-6, `faces along the road (yaw ${onRoad.yaw.toFixed(2)})`);
});

// ------------------------------------------------------------------ the Sweepstakes course with the real street kerbs
import fs from 'node:fs';
import { COURSE_KERB_FREE, Course } from '../../race/core.ts';
import { BotDriver, PUSHER, pusherForce } from '../../race/physics.ts';

const ROOT = new URL('../../../', import.meta.url);
const course = new Course(JSON.parse(fs.readFileSync(new URL('data/race/course.json', ROOT), 'utf8')));
const streets = JSON.parse(fs.readFileSync(new URL('public/data/streets.json', ROOT), 'utf8'));

/** blocking (up) kerb crossings along the course line offset `off` m to the left */
function kerbsOnLine(curbs, off) {
  const hits = [];
  let px = null, py = null;
  for (let s = course.start - 20; s <= course.finish + 5; s += 0.25) {
    const p = course.sample(s);
    const x = p.x - p.ty * off, y = p.y + p.tx * off;
    if (px != null) {
      const h = curbs.cross(px, -py, x, -y);
      if (h?.up) hits.push(`s ${s.toFixed(1)} (${x.toFixed(0)}, ${y.toFixed(0)})`);
    }
    px = x; py = y;
  }
  return hits;
}

test('course: no blocking kerb within ±1.5 m of the race line once the race corridor is open', () => {
  const raw = new CurbIndex(streets.curbs);
  // the street data closes a corner island over the Chute apex: the raw kerbs block the line there
  assert.ok(kerbsOnLine(raw, 0).length > 0, 'the raw street kerbs cross the race line (the test would catch a regression)');
  const open = new CurbIndex(streets.curbs, { open: course.corridor(COURSE_KERB_FREE) });
  for (let off = -1.5; off <= 1.5; off += 0.25) {
    assert.deepEqual(kerbsOnLine(open, off), [], `offset ${off} m`);
  }
  // kerbs away from the course stay
  assert.ok(open.count > raw.count * 0.95, `${open.count} of ${raw.count} kerb segments kept`);
});

/** the real BuggyBody driven by the race bot over the course profile, with the street kerbs */
function realTrial(curbs) {
  const spec = BUGGY_SPECS[0];
  let hint = -1;
  const heightAt = (x, z) => { const p = course.project(x, -z, hint, 40); hint = p.s; return course.sample(p.s).z; };
  const w = { heightAt, raycast: null, curbs, bodies: [] };
  const b = new BuggyBody(spec);
  const g = course.gridSlot(0);
  b.place(g.x, -g.y, -g.heading * Math.PI / 180, w);
  b.occupied = true; b.brakeHold = false;
  w.bodies.push(b);
  // a cautious speed plan (lateral 4 m/s²): the real buggy's steering lock fades with speed, the stand-in's doesn't
  const bot = new BotDriver(course, 0, 4);
  // BotDriver drives the race's stand-in (compass heading, local frame): an adapter over the body
  const view = { x: 0, y: 0, heading: 0, v: 0, p: { wheelbase: spec.wheelbase, maxSteer: spec.maxSteer, brake: spec.brake } };
  let t = 0, maxImpact = 0, hits = 0, s = g.s, slowAfterChute = 0;
  for (; t < 400; t += DT) {
    view.x = b.pos.x; view.y = -b.pos.z; view.heading = -b.yaw; view.v = b.v;
    view.p.maxSteer = spec.maxSteer / (1 + (b.v / spec.steerFade) ** 2);
    const inp = bot.drive(view);
    s = bot.s;
    b.pushForce = s < course.start + 1 ? PUSHER.force : pusherForce(course, s, b.v);
    b.step(DT, { steer: inp.steer, brake: inp.brake, push: 0 }, w);
    if (b.events.impact > 0.3) hits++;
    maxImpact = Math.max(maxImpact, b.events.impact);
    // from the apex itself: a buggy thrown off its line by the corner kerb can come to rest within metres of it
    if (s > course.data.chute.apex && s < course.data.chute.apex + 100 && b.v < 3.5) slowAfterChute += DT;
    if (s >= course.finish || b.tipped) break;
  }
  return { finished: s >= course.finish, t, maxImpact, hits, slowAfterChute, tipped: !!b.tipped, s };
}

test('course: the real buggy runs the whole course over the street kerbs without hitting one', () => {
  const run = realTrial(new CurbIndex(streets.curbs, { open: course.corridor(COURSE_KERB_FREE) }));
  console.log(`     real buggy: ${run.t.toFixed(1)} s, max impact ${run.maxImpact.toFixed(2)} m/s, ${run.hits} impact frames, ${run.slowAfterChute.toFixed(1)} s under 3.5 m/s out of the Chute`);
  assert.ok(run.finished, `finished (stopped at s ${run.s.toFixed(0)}, tipped ${run.tipped})`);
  assert.equal(run.hits, 0, `no kerb impacts (max ${run.maxImpact.toFixed(2)} m/s)`);
  assert.ok(run.slowAfterChute < 2, `no crawl out of the Chute (${run.slowAfterChute.toFixed(1)} s under 3.5 m/s)`);
  assert.ok(run.t < 170, `time ${run.t.toFixed(1)} s`);
  // the same run on the raw street kerbs slams into the Chute island (what the corridor fixes)
  const raw = realTrial(new CurbIndex(streets.curbs));
  assert.ok(raw.maxImpact > 1 && raw.slowAfterChute > 5, `raw kerbs: max impact ${raw.maxImpact.toFixed(2)} m/s, ${raw.slowAfterChute.toFixed(1)} s crawling`);
});

// ------------------------------------------------------------------ tree trunks (the walker's TrunkSet)
import { TrunkSet } from '../../physics/trunks.ts';

test('trunks: a buggy hits a tree trunk like a wall and slides off it; a glancing pass goes by', () => {
  const spec = buggySpec('comet');
  // one tree 20 m north of the origin (local y = 20 -> three.js z = -20); trunk radius from the crown (0.55 m cap)
  const trunks = new TrunkSet([{ x: 0, y: 20, h: 12, r: 8 }], () => 0);
  for (const [label, x0] of [['head on', 0], ['off-centre', 0.6]]) {
    const w = world(flat, [], { trunks, bodies: [] });
    const b = new BuggyBody(spec);
    b.place(x0, -5, 0, w);                                 // facing north (-z), 15 m short of the trunk
    b.occupied = true; b.brakeHold = false;
    b.v = 10;
    let maxImpact = 0, minD = Infinity;
    for (let i = 0; i < 180; i++) {
      b.step(DT, FREE, w);
      maxImpact = Math.max(maxImpact, b.events.impact);
      for (const f of spec.circles) {
        const cx = b.pos.x + Math.sin(b.yaw) * -f, cz = b.pos.z - Math.cos(b.yaw) * f;
        minD = Math.min(minD, Math.hypot(cx - 0, cz + 20));
      }
    }
    assert.ok(maxImpact > 2, `${label}: impact ${maxImpact.toFixed(2)} m/s`);
    assert.ok(minD > spec.radius + 0.55 - 0.05, `${label}: no circle inside the trunk (closest ${minD.toFixed(2)} m)`);
    assert.ok(b.pos.z > -20 || Math.abs(b.pos.x) > spec.radius + 0.5, `${label}: did not pass through (at ${b.pos.x.toFixed(2)}, ${b.pos.z.toFixed(2)})`);
  }
  // far to the side: no contact
  const w = world(flat, [], { trunks, bodies: [] });
  const b = new BuggyBody(spec);
  b.place(3, -5, 0, w);
  b.occupied = true; b.brakeHold = false; b.v = 10;
  let maxImpact = 0;
  for (let i = 0; i < 180; i++) { b.step(DT, FREE, w); maxImpact = Math.max(maxImpact, b.events.impact); }
  assert.equal(maxImpact, 0);
  assert.ok(b.pos.z < -25, 'rolled on past');
});

test('tipping: a quick jerk of the wheel at speed does not roll it (the limit has to hold for half a second)', () => {
  const w = world(flat);
  const b = new BuggyBody(buggySpec('kestrel'));
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false; b.v = 14;
  run(b, w, 0.3, { steer: 1, brake: 0, push: 0 });
  run(b, w, 2, { steer: 0, brake: 0, push: 0 });
  assert.equal(b.tipped, 0, 'still upright after a 0.3 s jerk at 14 m/s');
});

test('reverse: S brakes to a stop, then backs up (to about 3 m/s), in free play and on a race ride', () => {
  const w = world(flat);
  const b = new BuggyBody(buggySpec('comet'));
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false; b.freePlay = true; b.v = 5;
  run(b, w, 0.5, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(b.v > 0 && b.v < 5, `still braking forward (${b.v.toFixed(2)})`);
  run(b, w, 6, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(b.v < -2.5 && b.v >= -3.01, `backing up at ${b.v.toFixed(2)} m/s`);
  run(b, w, 3, { steer: 0, brake: 1, push: 0, reverse: 0 });
  assert.ok(Math.abs(b.v) < 0.05, 'Space alone (brake, no reverse) stops it');
  const race = new BuggyBody(buggySpec('comet'));
  race.place(0, 0, 0, w);
  race.occupied = true; race.brakeHold = false; race.freePlay = false; race.driverPush = false; race.v = 2;
  run(race, w, 0.3, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(race.v > 0, `a race ride brakes first (${race.v.toFixed(2)})`);
  run(race, w, 6, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(race.v < -2.5 && race.v >= -3.01, `a race ride backs up too (${race.v.toFixed(2)} m/s)`);
  run(race, w, 3, { steer: 0, brake: 1, push: 0, reverse: 0 });
  assert.ok(Math.abs(race.v) < 0.05, 'Space alone stops the race ride');
  // a race ride held on the grid never backs up
  race.held = true; race.v = 0;
  run(race, w, 1, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(Math.abs(race.v) < 0.01, 'held on the grid, S does nothing');
  race.held = false;
  // free play: W while backing up stops it and pulls forward at once (no waiting to come to rest)
  b.v = -3;
  run(b, w, 0.5, { steer: 0, brake: 0, push: 1, reverse: 0 });
  assert.ok(b.v > 0, `W while rolling backwards pulls forward within half a second (${b.v.toFixed(2)})`);
  // and on a 20 % grade, rolling back, W stops the roll
  const hill = world((x, z) => -0.2 * z);
  const c = new BuggyBody(buggySpec('comet'));
  c.place(0, 0, 0, hill);
  c.occupied = true; c.brakeHold = false; c.freePlay = true; c.v = -3;
  run(c, hill, 1.5, { steer: 0, brake: 0, push: 1, reverse: 0 });
  assert.ok(c.v > -0.05, `W on a hill stops the roll back (${c.v.toFixed(2)})`);
});

test('race ride: W shoves as hard as reverse, and gives out at 15 mph', () => {
  const w = world(flat);
  const race = () => {
    const b = new BuggyBody(buggySpec('comet'));
    b.place(0, 0, 0, w);
    b.occupied = true; b.brakeHold = false; b.freePlay = false; b.driverPush = false; b.racePush = true;
    return b;
  };
  const W = { steer: 0, brake: 0, push: 1, reverse: 0 }, S = { steer: 0, brake: 1, push: 0, reverse: 1 };
  // from rest: the same force as backing up (over the first 0.1 s, before reverse eases off toward its 3 m/s)
  const f = race(); run(f, w, 0.1, W);
  const r = race(); run(r, w, 0.1, S);
  assert.ok(Math.abs(f.v + r.v) < 0.02, `forward ${f.v.toFixed(3)} vs backward ${r.v.toFixed(3)} m/s`);
  assert.ok(Math.abs(f.v / 0.1 - RACE_PUSH_ACC) < 0.15, `about ${RACE_PUSH_ACC} m/s² from rest (${(f.v / 0.1).toFixed(2)})`);
  // held: it tops out at 15 mph on the flat and goes no faster
  run(f, w, 12, W);
  assert.ok(f.v > RACE_PUSH_MAX - 0.6 && f.v <= RACE_PUSH_MAX + 0.01, `tops out at ${(f.v * 2.23694).toFixed(1)} mph`);
  // over 15 mph (a hill's speed) W adds nothing: it coasts down exactly as with no input
  const a = race(), c = race(); a.v = c.v = 9;
  run(a, w, 1, W); run(c, w, 1, { steer: 0, brake: 0, push: 0, reverse: 0 });
  assert.ok(Math.abs(a.v - c.v) < 1e-9, `no shove at 20 mph (${a.v.toFixed(3)} vs ${c.v.toFixed(3)})`);
  // not on a free-play or non-race ride flag
  const off = race(); off.racePush = false; run(off, w, 1, W);
  assert.ok(Math.abs(off.v) < 0.01, 'racePush off: W does nothing on a race ride');
});

/** a car 4.6 x 1.8 m whose middle is at (x, z), heading along the unit (ax, az) at speed v: its boxes frame by frame */
function traffic(x, z, ax, az, v = 0) {
  const boxes = new MovingBoxes();
  const car = { boxes, x, z, t: 0, tick(dt) {
    car.t += dt; car.x += ax * v * dt; car.z += az * v * dt;
    boxes.clear(car.t);
    boxes.add(1000, car.x, car.z, ax, az, 2.3, 0.9, 0.1, 0.95);
    boxes.add(1001, car.x, car.z, ax, az, 1, 0.72, 0.87, 1.45);
  } };
  car.tick(0); car.tick(1e-3);
  return car;
}
/** how deep the buggy's circles are in the car (m) */
function depthIn(b, car) {
  const s = Math.sin(b.yaw), c = Math.cos(b.yaw), out = { t: 0, nx: 0, nz: 0, depth: 0, id: 0 };
  let d = 0;
  for (const f of b.spec.circles) if (car.boxes.sweep(b.pos.x - s * f, b.pos.z - c * f, 0, 0, 0, 0.05, 0.55, b.spec.radius, out)) d = Math.max(d, out.depth);
  return d;
}

test('a standing car stops every buggy at any speed: no tunnelling, no launch, and the car stays put', () => {
  for (const spec of BUGGY_SPECS) for (const [v, dt] of [[6, DT], [15, DT], [24, 1 / 30], [30, 1 / 20], [40, 0.1]]) for (const [ax, az, yaw] of [[1, 0, 0], [0, 1, 0], [0.8, 0.6, 0], [1, 0, 0.5]]) {
    const car = traffic(yaw ? -10 : 0, -20, ax, az), w = world(flat, [], { boxes: car.boxes }), b = new BuggyBody(spec);
    b.place(0, 0, yaw, w);
    b.brakeHold = false; b.occupied = true; b.v = v;
    let deepest = 0, impact = 0, high = 0, fast = 0;
    run(b, w, 4, FREE, dt, () => { deepest = Math.max(deepest, depthIn(b, car)); impact = Math.max(impact, b.events.impact); high = Math.max(high, b.pos.y); fast = Math.max(fast, Math.hypot(b.v, b.vLat)); car.tick(dt); });
    const at = `${spec.id} v ${v} dt ${dt.toFixed(3)} axis ${ax},${az} yaw ${yaw}`;
    assert.ok(deepest < 0.05, `${at}: ${deepest.toFixed(3)} m into the car`);
    assert.ok(impact > 1, `${at}: an impact was reported`);
    assert.ok(high < 0.05 && fast <= v + 0.01, `${at}: thrown (y ${high.toFixed(2)}, ${fast.toFixed(1)} m/s)`);
    assert.ok(car.x === (yaw ? -10 : 0) && car.z === -20);
    if (!yaw && ax !== 0.8) assert.ok(b.pos.z > -20 && Math.abs(b.v) < 7, `${at}: still going (z ${b.pos.z.toFixed(1)}, v ${b.v.toFixed(1)})`);
  }
});

test('a car that drives into a buggy shoves it along gently; against a wall it does not go through the wall', () => {
  const car = traffic(-12, 0, 1, 0, 10), w = world(flat, [], { boxes: car.boxes }), b = new BuggyBody(buggySpec('viper'));
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false;
  let fast = 0, high = 0;
  run(b, w, 1.5, FREE, DT, () => { car.tick(DT); fast = Math.max(fast, Math.hypot(b.v, b.vLat)); high = Math.max(high, b.pos.y); });
  assert.ok(b.pos.x > car.x + 2.2, `left behind or run through: buggy ${b.pos.x.toFixed(2)}, car ${car.x.toFixed(2)}`);
  assert.ok(fast < 3.5 && high < 0.05, `launched: ${fast.toFixed(1)} m/s, y ${high.toFixed(2)}`);

  const car2 = traffic(-12, 0, 1, 0, 10), wall = box(1, 10, 60, 1.5, 5, 0), w2 = world(flat, [wall], { boxes: car2.boxes }), b2 = new BuggyBody(buggySpec('viper'));
  b2.place(0, 0, 0, w2);
  b2.occupied = true; b2.brakeHold = false;
  run(b2, w2, 1.5, FREE, DT, () => car2.tick(DT));
  assert.ok(b2.pos.x < 1 && Number.isFinite(b2.pos.x) && b2.pos.y < 0.05, `x ${b2.pos.x}, y ${b2.pos.y}`);
});

test('behind a slower car the buggy takes its speed; a car on the bridge above is not in the way', () => {
  const car = traffic(0, -8, 0, -1, 5), w = world(flat, [], { boxes: car.boxes }), b = new BuggyBody(buggySpec('viper'));
  b.place(0, 0, 0, w);
  b.brakeHold = false; b.occupied = true; b.v = 12;
  run(b, w, 3, FREE, DT, () => { assert.ok(depthIn(b, car) < 0.1); car.tick(DT); });
  assert.ok(b.v > 3 && b.v <= 5.2, `v ${b.v.toFixed(2)}`);
  const up = new MovingBoxes();
  up.add(1, 0, -8, 1, 0, 2.3, 0.9, 5.1, 6.5);
  const b2 = new BuggyBody(buggySpec('viper')), w2 = world(flat, [], { boxes: up });
  b2.place(0, 0, 0, w2);
  b2.brakeHold = false; b2.occupied = true; b2.v = 12;
  run(b2, w2, 2, FREE);
  assert.ok(b2.pos.z < -15);
});

test('placement: not into a car', () => {
  const car = traffic(0, 0, 1, 0), free = findSpawn(buggySpec('viper'), 0, 8, 0, world(flat, [], { boxes: car.boxes }));
  assert.ok(!free.ok || Math.hypot(free.x, free.z) > 1.5);
  const all = new MovingBoxes();
  all.add(1, 0, 0, 1, 0, 30, 30, 0.1, 1);
  assert.equal(findSpawn(buggySpec('viper'), 0, 0, 0, world(flat, [], { boxes: all })).reason, 'a car is in the way');
});

test('the race car: B gives it, races do not; it pulls to about 70 mph, brakes hard, turns tight and stays on its wheels', () => {
  assert.equal(FREE_RIDE, 'racecar');
  assert.ok(!BUGGY_IDS.includes('racecar') && VEHICLE_IDS.includes('racecar'));
  assert.equal(buggySpec('racecar'), RACECAR);
  const w = world(flat), b = new BuggyBody(RACECAR);
  b.place(0, 0, 0, w);
  b.occupied = true; b.brakeHold = false; b.freePlay = true;
  let t60 = 0;
  run(b, w, 12, { steer: 0, brake: 0, push: 1 }, DT, (bb, i) => { if (!t60 && bb.v > 20) t60 = i * DT; });
  assert.ok(t60 > 1.5 && t60 < 5, `45 mph after ${t60.toFixed(1)} s`);
  assert.ok(b.v > 30 && b.v < 34, `${b.v.toFixed(1)} m/s flat out`);
  const z = b.pos.z;
  run(b, w, 4, { steer: 0, brake: 1, push: 0 });
  assert.equal(b.v, 0);
  assert.ok(z - b.pos.z < 48, `stops in ${(z - b.pos.z).toFixed(0)} m`);
  // full lock at any speed: it slides, it never rolls over
  for (const v of [4, 12, 28]) { b.place(0, 0, 0, w); b.v = v; run(b, w, 4, { steer: 1, brake: 0, push: 1 }); assert.equal(b.tipped, 0, `upright at ${v} m/s`); }
  // a tight walking-pace turn: under 5 m radius
  b.place(0, 0, 0, w); b.v = 2;
  let x1 = 0;
  run(b, w, 8, { steer: 1, brake: 0, push: 0.1 }, DT, (bb) => { x1 = Math.max(x1, Math.abs(bb.pos.x)); });
  assert.ok(x1 < 10, `turns within ${x1.toFixed(1)} m`);
});

test('the race car sits on its four wheels on a slope along and across, and a parked one stays put', () => {
  const w = world((x, z) => 0.06 * x - 0.08 * z), b = new BuggyBody(RACECAR);
  b.place(5, 5, 0, w);
  assert.ok(Math.abs(b.pitch - Math.atan(0.08)) < 1e-6 && Math.abs(b.roll + Math.atan(0.06)) < 1e-6, `pitch ${b.pitch}, roll ${b.roll}`);
  assert.ok(Math.abs(b.pos.y - (0.3 - 0.4)) < 1e-6);
  run(b, w, 3);
  assert.ok(Math.hypot(b.pos.x - 5, b.pos.z - 5) < 1e-3);
});

test('the race car opens in first person every time; the buggies keep the view last chosen for them', () => {
  const mode = new DriveMode(), w = world(flat);
  const ctx = { input: { interact: false, jump: false }, state: { position: new THREE.Vector3(), velocity: new THREE.Vector3() }, heightAt: () => 0, raycast: () => null };
  mode.world = w;
  const drive = (spec, during) => {
    const body = new BuggyBody(spec);
    body.place(0, 0, 0, w);
    mode.target = { body, setOccupied() {} };
    mode.enter(ctx);
    const at = mode.view;
    during?.();
    mode.exit(ctx);
    return at;
  };
  assert.equal(drive(BUGGY_SPECS[0]), 'chase');
  assert.equal(drive(RACECAR, () => { mode.view = 'chase'; }), 'driver');
  assert.equal(drive(RACECAR), 'driver');
  assert.equal(drive(BUGGY_SPECS[0]), 'chase');
});

test('the race car: brake light with the brake, not while reversing or parked; a remote one from how it slows', () => {
  const w = world(flat), b = new BuggyBody(RACECAR);
  b.place(0, 0, 0, w); b.occupied = true; b.brakeHold = false; b.freePlay = true;
  run(b, w, 2, { steer: 0, brake: 0, push: 1 });
  assert.ok(!b.braking && b.throttle === 1);
  run(b, w, 0.2, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(b.braking && b.throttle === 0 && b.v > 1);
  run(b, w, 5, { steer: 0, brake: 1, push: 0, reverse: 1 });
  assert.ok(!b.braking && b.v < 0, 'backing up');
  b.occupied = false; b.brakeHold = true;
  run(b, w, 1);
  assert.ok(!b.braking, 'parked');
  const r = new BuggyBody(RACECAR);
  let z = 0, on = 0, off = 0;
  const drive = (v0, v1, t) => { for (let i = 0; i < t * 60; i++) { const v = v0 + (v1 - v0) * i / (t * 60); z -= v / 60; r.pose(0, null, z, 0, v, 1 / 60, w); if (r.braking) on++; else off++; } };
  drive(0, 0, 1); on = off = 0;
  drive(0, 20, 3); drive(20, 20, 1); assert.equal(on, 0);
  drive(20, 18, 2); assert.equal(on, 0, 'coasting');
  off = 0; drive(18, 0, 1.6); assert.ok(on > 70, `${on} frames lit`);
  drive(0, 0, 1); assert.ok(!r.braking);
});

test('the race car: lamps by themselves in the dark and the wet, by hand otherwise; the battery drains, wins some back and never strands you', () => {
  assert.equal(lampsWanted('auto', true, 0, 0), false);
  assert.equal(lampsWanted('auto', true, 0.6, 0), true);
  assert.equal(lampsWanted('auto', true, 0, 0.5), true);
  assert.equal(lampsWanted('off', true, 1, 1), false);
  assert.equal(lampsWanted('on', true, 0, 0), true);
  assert.equal(lampsWanted('on', false, 1, 0), false);
  const p = new Pack(), at = (o) => ({ spec: RACECAR, v: 15, throttle: 0, braking: false, ...o });
  for (let i = 0; i < 600; i++) p.step(0.1, at({ throttle: 1 }));
  assert.ok(p.kw > 15 && p.kw < 40 && p.charge < 0.95 && p.charge > 0.8, `${p.kw} kW, ${p.charge}`);
  const c = p.charge;
  for (let i = 0; i < 20; i++) p.step(0.1, at({ braking: true }));
  assert.ok(p.kw < 0 && p.charge > c);
  for (let i = 0; i < 40000; i++) p.step(0.1, at({ throttle: 1 }));
  assert.equal(p.charge, 0.05);
  assert.deepEqual(dashBars(at({ v: -1 }), p).gear, 'R');
  assert.equal(dashBars(at({ v: 22.352 }), p).mph, 50);
});

test('the headlight beam follows the road up and down hills, and a wall or a vehicle stops it', () => {
  const b = new BuggyBody(RACECAR), beam = new Beam(), stops = () => Array.from({ length: HEAD_COLS }, (_, j) => beam.stop(j));
  const go = (w, k = 1) => { b.place(0, 0, 0, w); beam.reset(); beam.lay(b, w, k); return beam.data; };
  // level road: straight ahead (-z) from the lamps, nothing in the way
  const d = go(world(flat), 7);
  assert.ok(Math.abs(d[0]) < 1e-6 && d[1] > 0.3 && d[1] < 0.5 && d[2] < -1 && d[3] === 7);
  assert.ok(Math.abs(d[4]) < 1e-6 && Math.abs(d[5]) < 1e-3 && Math.abs(d[6] + 1) < 1e-3);
  assert.ok(stops().every((s) => s === 0));
  // all of one slope: along it; a hill ahead lifts it, a drop ahead lowers it, neither by much
  const up = go(world((x, z) => -z * 0.1))[5];
  assert.ok(Math.abs(up - Math.sin(Math.atan(0.1))) < 0.01, `${up}`);
  const hill = go(world((x, z) => Math.max(0, -z - 6) * 0.15))[5], drop = go(world((x, z) => -Math.max(0, -z - 6) * 0.15))[5];
  assert.ok(hill > 0.02 && hill < 0.06 && drop < -0.02 && drop > -0.06, `${hill} ${drop}`);
  // a wall across the left half, 8 m ahead of the car: 1 / distance is the same all along it
  const wall = { heightAt: flat, raycast(o, d, max) {
    if (d.z >= 0) return null;
    const t = (-8 - o.z) / d.z, x = o.x + d.x * t;
    return t >= 0 && t <= max && x < 0 ? { point: new THREE.Vector3(x, o.y + d.y * t, -8), normal: new THREE.Vector3(0, 0, 1), distance: t } : null;
  } };
  go(wall);
  const ahead = 1 / (8 + beam.data[2]);
  stops().forEach((s, j) => assert.ok(j < HEAD_COLS / 2 ? Math.abs(s - ahead) < 1e-4 : s === 0, `column ${j}: ${s}`));
  // it goes away: the light comes back over a few frames, not at once
  const open = world(flat);
  beam.lay(b, open, 1); beam.lay(b, open, 1);
  assert.ok(beam.stop(2) > 0 && beam.stop(2) < ahead);
  for (let i = 0; i < 60; i++) beam.lay(b, open, 1);
  assert.ok(beam.stop(2) < 1e-3);
  // a vehicle 6 m ahead
  const boxes = { n: 1, raycast: (ox, oy, oz, vx, vy, vz) => { const t = (-8 - oz) / vz; return Math.abs(ox + vx * t) < 0.9 ? t : -1; } };
  go({ ...world(flat), boxes });
  assert.ok(beam.stop(HEAD_COLS / 2) > 0.1 && beam.stop(0) === 0 && beam.stop(HEAD_COLS - 1) === 0);
});

test('the shaders get the lit cars nearest the camera, and none that went dark', () => {
  const h = new Headlights(), eye = new THREE.Vector3(), n = headUniforms.uHeadN, out = headUniforms.uHead.value;
  const cars = Array.from({ length: HEAD_MAX + 2 }, (_, i) => { const data = new Float32Array(HEAD_FLOATS); data[0] = 100 - i * 20; data[3] = 5; return { data, stamp: 0 }; });
  for (const c of cars) h.add(c);
  h.update(eye);
  assert.equal(n.value, 0);
  const lit = (...on) => { for (const i of on) cars[i].stamp++; h.update(eye); return Array.from({ length: n.value }, (_, i) => out[i * HEAD_FLOATS]); };
  assert.deepEqual(lit(0, 1, 2, 3, 4), [20, 40, 60]);
  assert.deepEqual(lit(1), [80]);
  assert.equal(out[3], 5);
  h.drop(cars[1]);
  assert.deepEqual(lit(1), []);
  for (const s of [CM_HEAD_DECL, CM_HEADLIGHTS]) {
    const count = (re) => (s.match(re) ?? []).length;
    assert.equal(count(/{/g), count(/}/g));
    assert.equal(count(/^\s*#if/gm), count(/^\s*#endif/gm));
    assert.ok(!/undefined|NaN|\$\{/.test(s));
  }
});

test('active aero: flat on the straight, closed in a corner, up when braking; it goes faster, holds more and stops shorter with it', () => {
  const w = world(flat), fixed = { ...RACECAR, aero: undefined };
  const go = (spec) => { const b = new BuggyBody(spec); b.place(0, 0, 0, w); b.occupied = true; b.brakeHold = false; b.freePlay = true; return b; };
  const a = go(RACECAR), f = go(fixed);
  for (const b of [a, f]) run(b, w, 15, { steer: 0, brake: 0, push: 1 });
  assert.equal(a.flap, 1); assert.equal(f.flap, 0);
  assert.ok(a.v > f.v + 0.8, `${a.v.toFixed(1)} and ${f.v.toFixed(1)} m/s`);
  a.v = f.v = 28;
  const za = a.pos.z, zf = f.pos.z;
  run(a, w, 0.5, { steer: 0, brake: 1, push: 0 });
  assert.equal(a.flap, -1);
  run(f, w, 0.5, { steer: 0, brake: 1, push: 0 });
  for (const b of [a, f]) run(b, w, 5, { steer: 0, brake: 1, push: 0 });
  assert.ok(za - a.pos.z < zf - f.pos.z - 0.5);
  assert.ok(Math.abs(a.flap) < 1e-6, 'closed at rest');
  for (const b of [a, f]) { b.place(0, 0, 0, w); b.v = 22; run(b, w, 1, { steer: 1, brake: 0, push: 1 }); }
  assert.ok(Math.abs(a.flap) < 1e-6 && Math.abs(a.yaw) > Math.abs(f.yaw) * 1.05, `turned ${a.yaw.toFixed(2)} and ${f.yaw.toFixed(2)}`);
  assert.equal(a.tipped, 0);
  assert.ok(BUGGY_SPECS.every((s) => !s.aero));
});

/** the race car at v m/s on a road of this grip (or a rule for it), through steps of [seconds, controls]; what it did in each */
function drive(v, steps, grip = 1, spec = RACECAR, dt = DT) {
  const w = world(flat, [], { gripAt: (x, y, z, speed) => typeof grip === 'number' ? grip : grip(speed) }), b = new BuggyBody(spec);
  b.place(0, 0, 0, w); b.occupied = true; b.brakeHold = false; b.freePlay = true; b.v = v;
  const out = steps.map(([t, c]) => {
    const r = { front: 0, rear: 0, slip: 0 };
    run(b, w, t, { ...FREE, ...c }, dt, () => { r.front = Math.max(r.front, b.tyres.front); r.rear = Math.max(r.rear, b.tyres.rear); r.slip = Math.max(r.slip, Math.abs(Math.atan2(b.vLat, Math.abs(b.v)))); });
    return r;
  });
  return { b, out };
}

test('grip: too much steering at speed runs wide, a gentle bend does not slide', () => {
  const hard = drive(14, [[1, { steer: 1 }]]), easy = drive(14, [[1, { steer: 0.35 }]]), crawl = drive(3, [[1, { steer: 1 }]]);
  assert.ok(hard.out[0].front > 0.4, `front ${hard.out[0].front.toFixed(2)}`);
  assert.ok(easy.out[0].front < 0.1 && easy.out[0].rear < 0.1);
  assert.ok(crawl.out[0].rear < 0.1);
  assert.equal(hard.b.tipped, 0);
});

test('grip: the brake in a bend loosens the tail, the handbrake swings it round, and it comes back', () => {
  const steady = drive(22, [[0.7, { steer: 1 }], [0.8, { steer: 1 }]]), braked = drive(22, [[0.7, { steer: 1 }], [0.8, { steer: 1, brake: 1 }]]);
  assert.ok(braked.out[1].slip > steady.out[1].slip + 0.1, `${braked.out[1].slip.toFixed(2)} and ${steady.out[1].slip.toFixed(2)}`);
  const hand = drive(14, [[0.3, { steer: 1 }], [0.6, { steer: 1, hand: 1 }], [2.5, { push: 1 }]]);
  assert.ok(hand.out[1].rear > 0.7 && hand.out[1].slip > 0.5, `slid ${hand.out[1].slip.toFixed(2)}`);
  assert.ok(hand.b.tyres.rear < 0.2 && Math.abs(hand.b.vLat) < 1, 'straight again');
});

test('grip: a wet road stops it later and slides it sooner', () => {
  const far = (g) => { const { b } = drive(20, [[6, { brake: 1 }]], g); assert.ok(Math.abs(b.v) < 0.1); return -b.pos.z; };
  assert.ok(far(0.68) > far(1) * 1.2);
  const wet = drive(14, [[2, { steer: 1, push: 1 }]], 0.68).out[0], dry = drive(14, [[2, { steer: 1, push: 1 }]]).out[0];
  assert.ok(wet.slip > dry.slip, `${wet.slip.toFixed(2)} and ${dry.slip.toFixed(2)}`);
});

const WET = (v) => groundGrip('road', 1, 0, v), SNOW = (v) => groundGrip('road', 0, 1, v);

test('tyre model: rubber grips less the faster it slides, and less per kilo the harder it is pressed', () => {
  let last = Infinity;
  for (let v = 0; v < 40; v += 0.25) { const g = slideGrip(v); assert.ok(g < last && last - g < 0.2 || last === Infinity); last = g; }
  assert.ok(Math.abs(slideGrip(1.8) - 1) < 1e-9 && slideGrip(0) < 1.4);
  // a stopped wheel at 50 km/h against the best a rolling one does: 0.75 / 0.85 on ordinary tyres, less on harder data
  assert.ok(slideGrip(14) > 0.65 && slideGrip(14) < 0.88);
  const q = 9.81 / 4;
  assert.ok(Math.abs(loadGrip(q, q) - 1) < 1e-9);
  assert.ok(Math.abs(loadGrip(2 * q, 2 * q) - 0.97 / 1.1) < 0.01, 'twice the load: as measured');
  assert.ok(loadGrip(1.6 * q, 0.4 * q) < 0.98, 'weight on one side costs grip');
  assert.ok(brush(0) === 0 && brush(1) === 1 && brush(2) === 1 && brush(-0.5) === -brush(0.5) && brush(0.3) > 0.6);
});

test('ground: every class has its friction, in the right order, and water costs more the faster it goes', () => {
  const src = readFileSync(new URL('../../groundcover.ts', import.meta.url), 'utf8'), from = src.indexOf('GROUND_CLASSES');
  const classes = [...src.slice(from, src.indexOf('\n};', from)).matchAll(/^  (\w+): \{/gm)].map((m) => m[1]);
  assert.ok(classes.length > 30);
  assert.deepEqual(classes.filter((c) => !GROUND_GRIP[c]), []);
  for (const c of classes) for (const v of [0, 15, 32]) {
    const d = groundGrip(c, 0, 0, v), w = groundGrip(c, 1, 0, v), s = groundGrip(c, 0, 1, v);
    assert.ok(d <= 1 && w <= d && s <= d && Math.min(w, s) > 0.1, `${c} at ${v}: ${d} ${w} ${s}`);
  }
  const order = (...g) => g.forEach((x, i) => assert.ok(!i || x < g[i - 1], g.join(' ')));
  order(groundGrip('road'), groundGrip('brick_pavers'), groundGrip('setts'), groundGrip('gravel'), groundGrip('lawn'));
  order(groundGrip('concrete', 1), groundGrip('road', 1), groundGrip('crosswalk', 1), groundGrip('setts', 1), groundGrip('lawn', 1));
  order(groundGrip('road'), groundGrip('road', 1), groundGrip('road', 0, 1));
  order(...[0, 10, 20, 30].map(WET));
  assert.equal(groundGrip(null), 1);
  assert.ok(Math.abs(FLOAT_DEEP - 16) < 0.1 && FLOAT > FLOAT_DEEP);
});

test('grip: slow bends turn in, power and all, without the front letting go', () => {
  const turned = (v, push, g) => { const { b, out } = drive(v, [[1, { steer: 1, push }]], g); return [-b.yaw * 180 / Math.PI, out[0].front, out[0].rear]; };
  // (what it did before the model, with everything else the same: 60 and 50 degrees under power, 81 coasting from 8 m/s)
  for (const [v, push, least] of [[5, 1, 80], [8, 1, 70], [8, 0, 88]]) {
    const [yaw, front, rear] = turned(v, push, 1);
    assert.ok(yaw > least && front < 0.6 && rear < 0.1, `${v} m/s, power ${push}: ${yaw.toFixed(0)} degrees, front ${front.toFixed(2)}, rear ${rear.toFixed(2)}`);
    assert.ok(turned(v, push, SNOW)[0] < turned(v, push, WET)[0] && turned(v, push, WET)[0] < yaw * 0.95);
  }
});

test('grip: no step in it as the speed changes and no wobble, at 60 and at 20 frames a second', () => {
  for (const dt of [1 / 60, 1 / 20]) for (const g of [1, WET, SNOW]) {
    for (const push of [0, 1]) {
      let last = null;
      for (let v = 3; v <= 28; v += 0.5) {
        const yaw = -drive(v, [[1, { steer: 1, push }]], g, RACECAR, dt).b.yaw;
        if (last !== null) assert.ok(Math.abs(yaw - last) < 0.13, `${((yaw - last) * 57.3).toFixed(1)} degrees at ${v} m/s`);
        last = yaw;
      }
    }
    // left, right, left, then hands off: straight again
    for (const v of [5, 9, 13, 20]) {
      const c = (steer) => ({ steer, push: 0.3 }), { b, out } = drive(v, [[0.4, c(1)], [0.4, c(-1)], [0.4, c(1)], [2, c(0)]], g, RACECAR, dt);
      assert.ok(Math.abs(b.turn) < 0.02 && Math.abs(b.vLat) < 0.05 && out.every((o) => o.slip < 0.3), `${v} m/s`);
    }
  }
});

test('grip: it still pulls away, tops out, corners and stops like a formula student car', () => {
  const { b } = drive(0, [[2.4, { push: 1 }]]);
  assert.ok(Math.abs(b.v / 0.44704 - 45) < 1.2, `${(b.v / 0.44704).toFixed(1)} mph after 2.4 s`);
  run(b, world(flat), 20, { steer: 0, brake: 0, push: 1 });
  assert.ok(Math.abs(b.v / 0.44704 - 72) < 0.5);
  const stop = (g) => -drive(20, [[8, { brake: 1 }]], g).b.pos.z;
  assert.ok(stop(1) > 12 && stop(1) < 16 && stop(WET) > stop(1) * 1.15 && stop(SNOW) > stop(WET) * 1.3);
});

test('grip: two wheels on the grass cost half of what four do, whichever way it points', () => {
  const at = (x, yaw) => { const w = world(flat, [], { gripAt: (px) => px > 0 ? 0.5 : 1 }), b = new BuggyBody(RACECAR); b.place(x, 0, yaw, w); b.occupied = true; run(b, w, DT, { ...FREE }); return b.grip; };
  assert.deepEqual([at(-3, 0), at(0, 0), at(0, Math.PI), at(3, 0)], [1, 0.75, 0.75, 0.5]);
});

test('grip: the buggies keep their own rule (races are run on it)', () => {
  assert.ok(BUGGY_SPECS.every((s) => !s.tyres));
  const w = (g) => world(flat, [], { gripAt: () => g }), ends = [1, 0.5].map((g) => {
    const b = new BuggyBody(buggySpec(BUGGY_IDS[0])), q = w(g); b.place(0, 0, 0, q); b.occupied = true; b.brakeHold = false; b.v = 9;
    run(b, q, 2, { steer: 0.6, brake: 0.2, push: 0 });
    return [b.pos.x, b.pos.z, b.yaw];
  });
  assert.deepEqual(ends[0], ends[1]);
});

test('springs: creases in the road stay in the wheels, it keeps its grip, and it settles at 60 and at 20 frames a second', () => {
  // the ground is flat triangles a metre long: a crease of a centimetre or so at every one
  const at = (i) => 0.012 * Math.sin(i * 12.9898) + 0.006 * Math.sin(i * 4.1);
  const creased = (x, z) => { const i = Math.floor(-z), f = -z - i; return at(i) * (1 - f) + at(i + 1) * f; };
  const shake = (spec, dt) => {
    const w = world(creased), b = new BuggyBody(spec);
    b.place(0, 0, 0, w); b.occupied = true; b.brakeHold = false; b.freePlay = true; b.v = 25;
    let y = b.pos.y, vy = 0, sum = 0, n = 0, air = 0, tilt = 0, p = b.pitch;
    run(b, w, 6, { ...FREE, push: 0.4 }, dt, (q, i) => {
      const v = (q.pos.y - y) / dt;
      if (i > 5) { sum += ((v - vy) / dt) ** 2; tilt += ((q.pitch - p) / dt) ** 2; n++; if (!q.grounded) air++; }
      y = q.pos.y; vy = v; p = q.pitch;
    });
    return { g: Math.sqrt(sum / n) / 9.81, tilt: Math.sqrt(tilt / n), air: air / n };
  };
  for (const dt of [1 / 60, 1 / 20]) { // (20 looks a second miss part of the stiff one's shaking)
    const soft = shake(RACECAR, dt), stiff = shake({ ...RACECAR, ride: undefined }, dt);
    assert.ok(soft.g < stiff.g * (dt < 0.03 ? 0.5 : 0.75) && soft.tilt < stiff.tilt * 0.5, `dt ${dt}: ${JSON.stringify({ soft, stiff })}`);
    assert.equal(soft.air, 0);
  }
  // up a kerb-high step and on: no hop, back at rest on the ground, then asleep
  for (const dt of [1 / 60, 1 / 20]) {
    const w = world((x, z) => (z < -10 ? 0.15 : 0)), b = new BuggyBody(RACECAR);
    b.place(0, 0, 0, w); b.occupied = true; b.brakeHold = false; b.v = 8;
    let top = 0;
    run(b, w, 3, FREE, dt, (q) => { top = Math.max(top, q.pos.y); });
    assert.ok(top < 0.3, `hop ${top}`);
    b.v = 0; b.occupied = false; b.brakeHold = true;
    run(b, w, 4, FREE, dt);
    assert.ok(b.sleeping && Math.abs(b.pos.y - 0.15) < 0.005 && Math.abs(b.pitch) < 0.004, `${b.sleeping} ${b.pos.y} ${b.pitch}`);
    assert.ok(b.travel.every((t) => Math.abs(t) < 0.01));
  }
});

test('parked cars go by themselves: sooner when you are far, never from under your hand', () => {
  assert.ok(!overdue(PARKED.away - 1, 500) && overdue(PARKED.away + 1, 500));
  assert.ok(!overdue(PARKED.away + 1, 20) && overdue(PARKED.near + 1, 20));
  assert.ok(!overdue(1e6, 2));
});
