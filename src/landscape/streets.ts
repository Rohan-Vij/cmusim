import * as THREE from 'three';
import type { Crosswalk, Marking, Streets, XY } from '../data';
import { finalizeMaterial } from '../render/materials';
import { sweep } from './lines';
import { cumLen, drape, freeze, GLSL_NOISE, lodByTile, measureStep, offsetPath, slice, TiledBuilder, type Ground } from './util';

/**
 * Streetscape draped on the terrain: lane / centre / bike / stop-bar lines, parking stall lines,
 * crosswalk bars (continental zebra, ladder, transverse lines), manhole covers + storm drains (all as
 * decals with worn-paint breakup), and 3D curbs along road edges (gutter pan, 15 cm face, top,
 * and a back slope that lifts the sidewalk edge).
 * Every layer is split into 64 m tiles (`streets:<layer>:<i>,<j>`) with tight bounds, so only the
 * tiles in view are drawn; paths are draped adaptively (util.drape) instead of every metre.
 * Paint, decals and curbs are too thin to cast shadows.
 */

const PAINT: Record<string, string> = { white: '#f0efea', yellow: '#e6b520', blue: '#2a66c8', red: '#c42a2e', green: '#3a9a4a' };
const LIFT = 0.025;

class Decals {
  gb = new TiledBuilder();
  constructor(private ground: Ground) {}
  /** strip of width w centred `off` m to the right of the path */
  strip(path: XY[], w: number, colour: THREE.Color, off = 0, lift = LIFT) {
    const p = drape(path, this.ground);
    if (p.length < 2) return;
    const L = offsetPath(p, off - w / 2), R = offsetPath(p, off + w / 2);
    const P = (q: XY) => [q[0], this.ground(q[0], q[1]) + lift, -q[1]];
    for (let i = 0; i < p.length - 1; i++) {
      // CCW seen from above in three coords
      this.gb.quad(P(L[i]), P(R[i]), P(R[i + 1]), P(L[i + 1]), colour);
    }
  }
  dashed(path: XY[], w: number, colour: THREE.Color, on: number, off: number, lateral = 0) {
    const cum = cumLen(path), L = cum[cum.length - 1];
    for (let d = 0; d < L; d += on + off) this.strip(slice(path, cum, d, Math.min(d + on, L)), w, colour, lateral);
  }
  marking(m: Marking) {
    const c = new THREE.Color(PAINT[m.colour] ?? PAINT.white);
    const w = m.width || 0.12;
    const [on, off] = m.dash ?? (m.style === 'dotted' ? [0.4, 0.6] : [3, 9]);
    switch (m.style) {
      case 'double': this.strip(m.path, w, c, -w * 1.4); this.strip(m.path, w, c, w * 1.4); break;
      case 'double_dashed': this.dashed(m.path, w, c, on, off, -w * 1.4); this.dashed(m.path, w, c, on, off, w * 1.4); break;
      case 'dashed': case 'dotted': this.dashed(m.path, w, c, on, off); break;
      default: this.strip(m.path, w, c);
    }
  }
  crosswalk(cw: Crosswalk) {
    const c = new THREE.Color(PAINT.white);
    const dx = cw.b[0] - cw.a[0], dy = cw.b[1] - cw.a[1];
    const L = Math.hypot(dx, dy);
    if (L < 0.5) return;
    const tx = dx / L, ty = dy / L, nx = ty, ny = -tx;
    const hw = cw.width / 2;
    if (cw.style !== 'lines') {
      const bar = 0.6, gap = 0.6;
      const n = Math.max(1, Math.floor((L - 0.2 + gap) / (bar + gap)));
      const s0 = (L - (n * bar + (n - 1) * gap)) / 2;
      for (let k = 0; k < n; k++) {
        const s = s0 + k * (bar + gap) + bar / 2;
        const px = cw.a[0] + tx * s, py = cw.a[1] + ty * s;
        this.strip([[px - nx * hw, py - ny * hw], [px + nx * hw, py + ny * hw]], bar, c);
      }
    }
    if (cw.style !== 'zebra') {
      for (const sgn of [-1, 1]) {
        const ox = nx * (hw + 0.15) * sgn, oy = ny * (hw + 0.15) * sgn;
        this.strip([[cw.a[0] + ox, cw.a[1] + oy], [cw.b[0] + ox, cw.b[1] + oy]], 0.3, c);
      }
    }
  }
  disc(x: number, y: number, r: number, colour: THREE.Color, seg = 16, lift = LIFT + 0.004) {
    const z = (px: number, py: number) => this.ground(px, py) + lift;
    for (let i = 0; i < seg; i++) {
      const a0 = (i / seg) * Math.PI * 2, a1 = ((i + 1) / seg) * Math.PI * 2;
      const p0: XY = [x + Math.cos(a0) * r, y + Math.sin(a0) * r], p1: XY = [x + Math.cos(a1) * r, y + Math.sin(a1) * r];
      this.gb.tri([x, z(x, y), -y], [p0[0], z(...p0), -p0[1]], [p1[0], z(...p1), -p1[1]], colour);
    }
  }
  rect(x: number, y: number, headingDeg: number, w: number, d: number, colour: THREE.Color, lift = LIFT + 0.004) {
    const h = THREE.MathUtils.degToRad(headingDeg);
    const fx = Math.sin(h), fy = Math.cos(h), rx = fy, ry = -fx;
    const pts: XY[] = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [x + rx * a * w / 2 + fx * b * d / 2, y + ry * a * w / 2 + fy * b * d / 2]);
    this.strip([lerpMid(pts[0], pts[3]), lerpMid(pts[1], pts[2])], d, colour, 0, lift);
  }
}
const lerpMid = (a: XY, b: XY): XY => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];

function paintMaterial() {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vPW;\n${GLSL_NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          vec2 p = vPW.xz;
          float wear = lsNoise(p * 0.9) * 0.6 + lsNoise(p * 7.0) * 0.4;
          float grit = lsHash12(floor(p * 70.0));
          if (wear * 0.75 + grit * 0.35 > 0.86) discard;
          diffuseColor.rgb *= 0.88 + 0.12 * lsNoise(p * 3.0);
        }`);
  };
  mat.customProgramCacheKey = () => 'cmusim-paint';
  return finalizeMaterial(mat, 'ground');
}

function decalMaterial() {
  return finalizeMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.3, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), 'ground');
}

export interface StreetOptions { markings: Marking[]; crosswalks: Crosswalk[] }

export function buildStreets(streets: Streets, extra: StreetOptions, ground: Ground): THREE.Group {
  const t0 = performance.now();
  const g = new THREE.Group();
  g.name = 'streets';
  const paint = new Decals(ground);
  for (const m of [...streets.markings, ...extra.markings]) paint.marking(m);
  for (const c of [...streets.crosswalks, ...extra.crosswalks]) paint.crosswalk(c);
  // paint and iron decals fade out with distance (DRAW_DIST.paint per quality), curbs a little later
  for (const l of lodByTile('streets:paint', paint.gb.meshes('streets:paint', paintMaterial(), false), 'paint')) g.add(l);

  const iron = new Decals(ground);
  const ironC = new THREE.Color('#3a3a3c'), rim = new THREE.Color('#58585a'), slot = new THREE.Color('#151516');
  for (const f of streets.fixtures) {
    if (f.type === 'manhole') {
      iron.disc(f.x, f.y, 0.36, rim);
      iron.disc(f.x, f.y, 0.31, ironC, 16, LIFT + 0.006);
    } else {
      iron.rect(f.x, f.y, f.heading, 0.9, 0.45, rim);
      for (let k = 0; k < 6; k++) {
        const h = THREE.MathUtils.degToRad(f.heading);
        const o = (k - 2.5) * 0.13;
        iron.rect(f.x + Math.cos(h) * o, f.y - Math.sin(h) * o, f.heading, 0.05, 0.36, slot, LIFT + 0.007);
      }
    }
  }
  for (const l of lodByTile('streets:fixtures', iron.gb.meshes('streets:fixtures', decalMaterial(), false), 'paint')) g.add(l);

  // curbs: roadway on the LEFT of the path (u < 0), sidewalk on the right (u > 0)
  const cb = new TiledBuilder();
  const gutter = new THREE.Color('#a8a49b'), face = new THREE.Color('#bdb8ae'), topC = new THREE.Color('#cbc6bc'), back = new THREE.Color('#c4bfb5');
  const prof: [number, number][] = [[-0.42, 0.006], [-0.02, 0.012], [0.0, 0.15], [0.03, 0.17], [0.16, 0.17], [0.85, 0.012]];
  // sweep() wants the profile ordered right -> left (sidewalk -> road)
  const swept = [...prof].reverse();
  for (const c of streets.curbs) {
    const path = drape(c.path, ground);
    sweep(cb, path, swept, ground, [back, topC, topC, face, gutter]);
  }
  const curbMat = finalizeMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }), 'hard');
  for (const l of lodByTile('streets:curbs', cb.meshes('streets:curbs', curbMat, false), 'detail')) g.add(l);
  freeze(g, false);
  measureStep('streets', t0);
  return g;
}
