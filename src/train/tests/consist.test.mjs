// Train pose math (src/train/consist.ts), Node >= 22.18, no dependencies:
//   node --test src/train/tests/consist.test.mjs
// 1. TrackLine: arc length, points past the ends, chordBack / chordAhead land exactly at the chord distance
// 2. straight level line: vehicles end to end at their real lengths, trucks at their truck centres, no pitch,
//    couplers straight, spin = distance / wheel radius
// 3. curved line (plan curve + vertical curve): every truck pivot stays on the line, the pivots of each
//    vehicle stay exactly truckCentres apart, coupled pivots exactly 2 x reach apart, as the train moves
// 4. a reversed vehicle faces backward and its wheels turn the other way
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { TrackLine, poseConsist, consistLength } from '../consist.ts';
import { consistVehicles, POSE_OPTIONS, trainType } from '../specs.ts';

const EPS = 1e-6;
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** distance from p to the polyline (min over segments) */
function distToLine(line, p) {
  let best = Infinity;
  const P = line.points;
  for (let i = 0; i < P.length - 1; i++) {
    const a = P[i], b = P[i + 1];
    const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const ap = [p[0] - a[0], p[1] - a[1], p[2] - a[2]];
    const L2 = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2;
    const t = Math.max(0, Math.min(1, (ab[0] * ap[0] + ab[1] * ap[1] + ab[2] * ap[2]) / L2));
    best = Math.min(best, dist(p, [a[0] + ab[0] * t, a[1] + ab[1] * t, a[2] + ab[2] * t]));
  }
  return best;
}

/** a branch-line alignment: 120 m straight, a 150 m radius curve through 70 degrees on a sag/crest, 120 m straight */
function curvedLine() {
  const pts = [];
  const R = 150, sweep = (70 * Math.PI) / 180, step = 2;
  for (let s = 0; s < 120; s += step) pts.push([0, s, 0]);
  const arc = R * sweep;
  for (let s = 0; s <= arc; s += step) {
    const th = s / R;
    pts.push([R - R * Math.cos(th), 120 + R * Math.sin(th), 3 * (1 - Math.cos((Math.PI * s) / arc))]);
  }
  const end = pts[pts.length - 1], th = sweep;
  for (let s = step; s <= 120; s += step) pts.push([end[0] + Math.sin(th) * s, end[1] + Math.cos(th) * s, end[2]]);
  return new TrackLine(pts);
}

test('TrackLine: length, extension and chords', () => {
  const line = new TrackLine([[0, 0, 0], [10, 0, 0], [10, 10, 0], [10, 10, 0]]);
  assert.equal(line.length, 20);
  assert.deepEqual(line.pointAt(15), [10, 5, 0]);
  assert.deepEqual(line.pointAt(-5), [-5, 0, 0]);
  assert.deepEqual(line.pointAt(25), [10, 15, 0]);
  for (const [s, d] of [[15, 3], [15, 8], [12, 2], [10, 5], [5, 20], [20, 1], [25, 4]]) {
    const b = line.chordBack(s, d);
    assert.ok(b < s, `chordBack(${s}, ${d}) = ${b} is behind`);
    assert.ok(Math.abs(dist(line.pointAt(b), line.pointAt(s)) - d) < EPS, `chordBack(${s}, ${d})`);
    const a = line.chordAhead(b, d);
    assert.ok(Math.abs(dist(line.pointAt(a), line.pointAt(b)) - d) < EPS, `chordAhead(${b}, ${d})`);
  }
});

test('straight level line: real lengths, truck centres, spin', () => {
  const line = new TrackLine([[0, 0, 0], [0, 500, 0]]);
  const consist = consistVehicles('manifest');
  const head = 300;
  const poses = poseConsist(line, consist, head, POSE_OPTIONS);
  assert.equal(poses.length, consist.length);
  let front = head;
  for (const [i, p] of poses.entries()) {
    const g = consist[i].spec;
    // the body centre sits half a length behind this vehicle's front face, on the line
    assert.ok(Math.abs(p.position[1] - (front - g.length / 2)) < 1e-6, `vehicle ${i} centre`);
    assert.ok(Math.abs(p.position[0]) < EPS && Math.abs(p.position[2]) < EPS);
    assert.ok(Math.abs(dist(p.trucks[0].position, p.trucks[1].position) - g.truckCentres) < EPS);
    assert.ok(Math.abs(p.pitch) < EPS);
    assert.ok(Math.abs(p.heading - (consist[i].reversed ? Math.PI : 0)) < EPS || Math.abs(Math.abs(p.heading) - Math.PI) < EPS);
    assert.ok(Math.abs(p.trucks[0].heading) < EPS && Math.abs(Math.abs(p.trucks[1].heading) - Math.PI) < EPS, 'trucks face their ends');
    for (const c of p.couplers) assert.ok(Math.abs(c.pivot[2] - POSE_OPTIONS.couplerHeight) < EPS);
    const sMid = front - g.length / 2;
    assert.ok(Math.abs(p.spin - (consist[i].reversed ? -sMid : sMid) / (g.wheelDiameter / 2)) < 1e-6, `vehicle ${i} spin`);
    front -= g.length;
  }
  // over couplers, the whole train is the sum of its vehicles
  const last = poses[poses.length - 1], lg = consist[consist.length - 1].spec;
  assert.ok(Math.abs((head - (last.position[1] - lg.length / 2)) - consistLength(consist)) < 1e-6);
});

test('curved line: trucks on the line, truck centres and coupled length constant as the train moves', () => {
  const line = curvedLine();
  const consist = consistVehicles('manifest');
  const reach = POSE_OPTIONS.couplerReach;
  let checked = 0;
  for (let head = consistLength(consist) + 5; head <= line.length; head += 3.7) {
    const poses = poseConsist(line, consist, head, POSE_OPTIONS);
    for (const [i, p] of poses.entries()) {
      const g = consist[i].spec;
      for (const t of p.trucks) {
        assert.ok(distToLine(line, t.position) < 1e-6, `head ${head}: vehicle ${i} truck off the line by ${distToLine(line, t.position)}`);
        assert.ok(Math.abs(dist(line.pointAt(t.s), t.position)) < EPS);
      }
      assert.ok(Math.abs(dist(p.trucks[0].position, p.trucks[1].position) - g.truckCentres) < 1e-6, `head ${head}: vehicle ${i} truck centres`);
      // the body sits midway between its pivots
      const m = p.trucks[0].position.map((v, k) => (v + p.trucks[1].position[k]) / 2);
      assert.ok(dist(m, p.position) < EPS);
      if (i > 0) {
        const gap = dist(poses[i - 1].couplers[1].pivot, p.couplers[0].pivot);
        assert.ok(Math.abs(gap - 2 * reach) < 1e-6, `head ${head}: coupled pivots ${i - 1}-${i} ${gap}`);
        // the pair's couplers point at each other
        const a = poses[i - 1].couplers[1], b = p.couplers[0];
        const dh = Math.abs(((a.heading - b.heading + 3 * Math.PI) % (2 * Math.PI)) - Math.PI);
        assert.ok(Math.abs(dh - Math.PI) < 1e-6, 'coupled couplers face each other');
      }
      checked++;
    }
  }
  assert.ok(checked > 500);
  // on the curve the bodies really do turn and the ends overhang the line (sanity: not a straight-line answer)
  const poses = poseConsist(line, consist, 120 + 150 * 0.6 + 80, POSE_OPTIONS);
  const headings = poses.map((p) => p.heading);
  assert.ok(Math.max(...headings) - Math.min(...headings) > 0.3, 'the train bends round the curve');
  const loco = poses[0], g = consist[0].spec;
  const nose = loco.couplers[0].pivot;
  assert.ok(distToLine(line, [nose[0], nose[1], loco.position[2]]) > 0.05, 'the nose overhangs the curve');
  void g;
});

test('a reversed vehicle faces backward and its wheels turn the other way', () => {
  const line = new TrackLine([[0, 0, 0], [500, 0, 0]]);
  const fwd = [{ spec: trainType('gondola') }];
  const back = [{ spec: trainType('gondola'), reversed: true }];
  const a = poseConsist(line, fwd, 200, POSE_OPTIONS)[0], b = poseConsist(line, back, 200, POSE_OPTIONS)[0];
  assert.ok(Math.abs(a.heading - Math.PI / 2) < EPS, 'east');
  assert.ok(Math.abs(b.heading + Math.PI / 2) < EPS, 'west');
  assert.ok(Math.abs(a.spin + b.spin) < EPS);
  const a2 = poseConsist(line, fwd, 201, POSE_OPTIONS)[0];
  assert.ok(Math.abs(a2.spin - a.spin - 1 / (trainType('gondola').wheelDiameter / 2)) < 1e-9, '1 m = 1 / r rad');
});
