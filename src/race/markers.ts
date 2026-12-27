import * as THREE from 'three';
import type { GroundText } from '../data';
import { buildGroundText } from '../render/groundText';
import { landscapeMaterial } from '../render/materials';
import { compassDeg, type Course } from './core';
import { buildDressing } from './dressing';
import type { HandoffZone } from './handoff';

/**
 * The course's Raceday look, built once before the loader's warm-up (so its programs compile there) and never
 * toggled (data/race/RESEARCH.md):
 *  - paint (one merged mesh): the three lanes' staggered start lines with a V behind each, the lane lines on Hills 1
 *    and 2 up to the single line that ends them, the two lines of each transition zone (per lane on T12, staggered
 *    6 ft a lane; across the road on T34 and T45) with a thin green edge along the middle (perfect) third, and a
 *    plain white finish line across the road. Lines are 2-6 in wide like the rulebook's, lane lines 3-3.5 in.
 *  - "HAND-OFF" lettered in each zone: real font glyphs from the ground-text SDF atlas (src/render/groundText.ts,
 *    its own build and material on the shared program), not the sign-text atlas
 *  - the furniture (src/race/dressing.ts): hay bales, flex posts, the screened fence, stanchions, the gazebo,
 *    Jumbotrons, tents, Type III barricades.
 *
 * Draw budget: paint 1, lettering 1 per 64 m cell with letters (3), dressing (see dressing.ts). Static (C5).
 * Root group name: 'race'.
 */

export type Ground = (x: number, y: number) => number;

const WHITE = new THREE.Color('#f4f2ec');
/** paint lifted this far over the terrain (m), over the street markings (which sit at 0.025) */
const LIFT = 0.05;
/** transverse lines (start, zones, lanes' end, finish): 6 in; lane lines 3.5 in (CourseDescription.tex "Lines") */
const LINE = 0.15;
const LANE_LINE = 0.09;
/** the perfect third's green edge (the HUD's colour for a perfect hand-off): muted, thin, just inside each lane (or the road) */
const PERFECT = new THREE.Color('#4f9a5c');
const PERFECT_W = 0.08;
const PERFECT_INSET = 0.16;
/** "HAND-OFF" in a lane (T12) and across the road (T34, T45): width across, cap height along the road (m) */
const ZONE_TEXT_LANE = { w: 1.7, h: 0.9 };
const ZONE_TEXT_ROAD = { w: 3.4, h: 1.2 };
/** the lettering starts this far past the zone's first line (m) */
const ZONE_TEXT_AT = 1.6;

export interface CourseMarkers {
  group: THREE.Group;
  /** a draped translucent line along the course (overlay / debug), created on first call */
  showLine(on: boolean): void;
  /** the barricades across the course's side streets */
  showBarricades(on: boolean): void;
  dispose(): void;
}

/** Collects draped, upward-facing paint triangles (local metres in, three.js out). */
class Paint {
  readonly pos: number[] = [];
  readonly col: number[] = [];
  constructor(private readonly ground: Ground) {}

  private v(x: number, y: number) { return [x, this.ground(x, y) + LIFT, -y]; }

  /** a quad from four local (x, y) corners in order around it, both triangles facing up */
  quad(c: [number, number][], colour = WHITE) {
    const q = c.map(([x, y]) => this.v(x, y));
    for (const [a, b, d] of [[0, 1, 2], [0, 2, 3]]) {
      const A = q[a], B = q[b], D = q[d];
      // (B - A) x (D - A), y component: > 0 faces up
      const ny = (B[2] - A[2]) * (D[0] - A[0]) - (B[0] - A[0]) * (D[2] - A[2]);
      const tri = ny >= 0 ? [A, B, D] : [A, D, B];
      for (const p of tri) { this.pos.push(...p); this.col.push(colour.r, colour.g, colour.b); }
    }
  }

  /** a line across the course at s from lat0 to lat1 (+ = left), `depth` m along it from s - depth / 2 */
  across(course: Course, s: number, lat0: number, lat1: number, depth = LINE, colour = WHITE) {
    const p = course.sample(s);
    const nx = -p.ty, ny = p.tx;
    const n = Math.max(1, Math.ceil(Math.abs(lat1 - lat0) / 1.0));
    for (let i = 0; i < n; i++) {
      const l0 = lat0 + ((lat1 - lat0) * i) / n, l1 = lat0 + ((lat1 - lat0) * (i + 1)) / n;
      const c = (a: number, l: number): [number, number] => [p.x + p.tx * a + nx * l, p.y + p.ty * a + ny * l];
      this.quad([c(-depth / 2, l0), c(depth / 2, l0), c(depth / 2, l1), c(-depth / 2, l1)], colour);
    }
  }

  /** a line along the course from s0 to s1 at lat(s), `width` m wide, in about 1 m pieces */
  along(course: Course, s0: number, s1: number, lat: (s: number) => number, width = LANE_LINE, colour = WHITE) {
    const n = Math.max(1, Math.ceil((s1 - s0) / 1.0));
    let prev: [number, number][] | null = null;
    for (let i = 0; i <= n; i++) {
      const s = s0 + ((s1 - s0) * i) / n;
      const p = course.sample(s);
      const l = lat(s);
      const nx = -p.ty, ny = p.tx;
      const cur: [number, number][] = [[p.x + nx * (l - width / 2), p.y + ny * (l - width / 2)], [p.x + nx * (l + width / 2), p.y + ny * (l + width / 2)]];
      if (prev) this.quad([prev[0], cur[0], cur[1], prev[1]], colour);
      prev = cur;
    }
  }

  /** a V in a lane pointing along the course, its point at s (arms `len` m back, spread `spread` m) */
  vee(course: Course, s: number, lat: number, len = 1.2, spread = 0.9, width = 0.12) {
    for (const side of [-1, 1]) {
      const a = course.sample(s - len), b = course.sample(s);
      const la = lat + (side * spread) / 2;
      const ax = a.x - a.ty * la, ay = a.y + a.tx * la, bx = b.x - b.ty * lat, by = b.y + b.tx * lat;
      const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1;
      const ox = (-dy / L) * (width / 2), oy = (dx / L) * (width / 2);
      this.quad([[ax - ox, ay - oy], [bx - ox, by - oy], [bx + ox, by + oy], [ax + ox, ay + oy]]);
    }
  }

  geometry(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.computeVertexNormals();
    g.computeBoundingSphere();
    return g;
  }
}

/** The painted lines of the course (one geometry). */
function paintLines(course: Course, ground: Ground, zones: readonly HandoffZone[]): THREE.BufferGeometry {
  const P = new Paint(ground);
  const L = course.data.lanes;
  const halfW = (s: number) => course.sample(s).w / 2;
  if (L) {
    const edge = (j: number) => (s: number) => course.laneLat(0, s, true)! + L.width * j;
    // each lane's start line across that lane (measured to its edge farthest from Hill 1), a V just behind it
    for (let k = 0; k < 3; k++) {
      const s = L.start[k] - LINE / 2;
      P.across(course, s, edge(k)(s), edge(k + 1)(s));
      P.vee(course, s - 1.0, course.laneLat(k, s)!);
    }
    // lane lines: from behind the first start line to the line across all three that ends them
    for (let j = 0; j <= 3; j++) P.along(course, L.start[0] - 4, L.end, edge(j));
    P.across(course, L.end, edge(0)(L.end), edge(3)(L.end));
  } else {
    P.across(course, course.start - LINE / 2, -halfW(course.start), halfW(course.start));
  }
  // transition zones: per lane (each lane's lines staggered) or across the road; a thin green edge marks the middle
  // third, where a hand-off is perfect (src/race/handoff.ts gradeHandoff), matching the HUD's green target
  for (const z of zones) {
    for (const s0 of [z.a, z.b]) {
      if (z.lane && L) {
        for (let k = 0; k < 3; k++) {
          const s = s0 + k * z.lane;
          P.across(course, s, course.laneLat(k, s, true)!, course.laneLat(k + 1, s, true)!);
        }
      } else P.across(course, s0, -halfW(s0), halfW(s0));
    }
    const g0 = z.a + z.length / 3, g1 = z.a + (2 * z.length) / 3;
    if (z.lane && L) {
      for (let k = 0; k < 3; k++) {
        const d = k * z.lane;
        P.along(course, g0 + d, g1 + d, (s) => course.laneLat(k, s, true)! + PERFECT_INSET, PERFECT_W, PERFECT);
        P.along(course, g0 + d, g1 + d, (s) => course.laneLat(k + 1, s, true)! - PERFECT_INSET, PERFECT_W, PERFECT);
      }
    } else for (const side of [-1, 1]) P.along(course, g0, g1, (s) => side * (halfW(s) - 0.7), PERFECT_W, PERFECT);
  }
  // the finish: plain white across the whole road, measured to the edge nearest Hill 5
  P.across(course, course.finish + LINE / 2, -halfW(course.finish), halfW(course.finish));
  return P.geometry();
}

/** "HAND-OFF" just past each zone's first line: in each lane (T12) or across the road (T34, T45). */
function zoneText(course: Course, zones: readonly HandoffZone[]): GroundText[] {
  const out: GroundText[] = [];
  const L = course.data.lanes;
  for (const z of zones) {
    const lanes = z.lane && L ? [0, 1, 2] : [-1];
    for (const k of lanes) {
      const t = k >= 0 ? ZONE_TEXT_LANE : ZONE_TEXT_ROAD;
      const s = z.a + (k >= 0 ? k * z.lane : 0) + ZONE_TEXT_AT + t.h / 2;
      const p = course.sample(s);
      const lat = k >= 0 ? course.laneLat(k, s)! : 0;
      out.push({
        id: `race-${z.id}-${k + 1}`, text: 'HAND-OFF', x: p.x - p.ty * lat, y: p.y + p.tx * lat,
        heading: compassDeg(p.tx, p.ty), height: t.h, width: Math.min(t.w, p.w - 1), font: 'sans-bold', colour: '#f4f2ec', opacity: 0.92,
      });
    }
  }
  return out;
}

export function buildMarkers(course: Course, ground: Ground, zones: readonly HandoffZone[] = []): CourseMarkers {
  const t0 = performance.now();
  const group = new THREE.Group();
  group.name = 'race';
  const hard = landscapeMaterial('object');

  const paint = new THREE.Mesh(paintLines(course, ground, zones), hard);
  paint.name = 'race:lines';
  paint.receiveShadow = true;
  paint.userData.collider = false;
  group.add(paint);

  // the zones' lettering: real glyphs, the ground-text program (its own atlas and material)
  const text = buildGroundText(zoneText(course, zones), ground, 'race-text');
  group.add(text.group);

  const dressing = buildDressing(course, ground, hard);
  group.add(dressing.group);

  group.traverse((o) => { if (o.matrixAutoUpdate) { o.matrixAutoUpdate = false; o.updateMatrix(); } });
  group.updateMatrixWorld(true);
  performance.measure('cm:race-markers', { start: t0, end: performance.now() });

  let line: THREE.Mesh | null = null;
  return {
    group,
    showBarricades(on: boolean) {
      if (dressing.barricades.visible === on) return;
      dressing.barricades.visible = on;
      dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'race', id: 'barricades' } }));
    },
    showLine(on: boolean) {
      if (on && !line) {
        const pos: number[] = [];
        const half = 1.1;
        const step = 2;
        for (let s = 0; s + step <= course.end; s += step) {
          const a = course.sample(s), b = course.sample(s + step);
          const ql = (p: typeof a, l: number) => { const x = p.x - p.ty * l, y = p.y + p.tx * l; return [x, ground(x, y) + 0.15, -y]; };
          const q = [ql(a, -half), ql(b, -half), ql(b, half), ql(a, half)];
          for (const i of [0, 2, 1, 0, 3, 2]) pos.push(...q[i]);
        }
        const geo = new THREE.BufferGeometry();
        geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        line = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: '#ff1f4b', transparent: true, opacity: 0.75, depthWrite: false, side: THREE.DoubleSide }));
        line.name = 'race:line';
        line.renderOrder = 5;
        line.frustumCulled = false;
        group.add(line);
        dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'race', id: 'line' } }));
      }
      if (line) line.visible = on;
    },
    dispose() {
      group.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) m.geometry.dispose();
      });
      dressing.dispose();
      group.removeFromParent();
    },
  };
}
