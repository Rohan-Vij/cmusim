/**
 * The Fence's procedural geometry, in the fence's own frame: x along the fence (0 at the middle), y up from
 * the ground at the middle, z across (+z = the front, the side facing the camera at `heading`+90).
 *
 * Seven fat posts and two rails per bay, all made of "paint cake": superellipse cross-sections (core.ts)
 * with low-frequency lumps, rails that thicken towards the posts where paint pools, a sagging underside,
 * posts with a flared foot puddle and a domed top. Every surface is unwrapped onto its own atlas island
 * (core.makeLayout): rails by arc length around the section (seam on the underside), posts round the
 * section (seam at the back) and up the meridian. ~7k triangles.
 */
import * as THREE from 'three';
import {
  ATLAS_H, ATLAS_W, postSection, railSection, railThetaAt,
  type Island, type Layout,
} from './core';

const RAIL_ALONG = 14;
const RAIL_AROUND = 18;
const POST_AROUND = 18;

/** periodic-in-t noise: samples the 2D noise along a circle, so t = 0 and t = 1 agree (no crease at the seam) */
function cnoise(u: number, t: number, r: number, seed: number): number {
  const a = t * Math.PI * 2;
  return 0.5 * (vnoise(u + Math.cos(a) * r, Math.sin(a) * r, seed) + vnoise(u * 0.7 + 17.3 + Math.sin(a) * r, Math.cos(a) * r + 9.1, seed + 7));
}
const hashf = (i: number, seed: number) => vnoise(i * 1.618 + 0.37, seed * 0.731 + 0.11, seed);

/** smooth value noise, deterministic */
function vnoise(x: number, y: number, seed: number): number {
  const h = (i: number, j: number) => {
    let n = Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(seed, 1442695041);
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
  };
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const a = h(xi, yi), b = h(xi + 1, yi), c = h(xi, yi + 1), d = h(xi + 1, yi + 1);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

class Builder {
  pos: number[] = [];
  uv: number[] = [];
  idx: number[] = [];
  /** pairs of vertex indices sharing a position across a UV seam (normals get averaged) */
  seams: [number, number][] = [];
  vertex(x: number, y: number, z: number, u: number, v: number): number {
    this.pos.push(x, y, z);
    this.uv.push(u / ATLAS_W, v / ATLAS_H);
    return this.pos.length / 3 - 1;
  }
  /** grid of (rows + 1) × (cols + 1) vertices starting at index `base`, quads (r, c) → triangles */
  grid(base: number, rows: number, cols: number, flip = false): void {
    const w = cols + 1;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const a = base + r * w + c, b = a + 1, d = a + w, e = d + 1;
        if (flip) this.idx.push(a, d, b, b, d, e);
        else this.idx.push(a, b, d, b, e, d);
      }
    }
  }
  geometry(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setIndex(this.idx);
    g.computeVertexNormals();
    const n = g.getAttribute('normal') as THREE.BufferAttribute;
    for (const [a, b] of this.seams) {
      const x = n.getX(a) + n.getX(b), y = n.getY(a) + n.getY(b), z = n.getZ(a) + n.getZ(b);
      const l = Math.hypot(x, y, z) || 1;
      n.setXYZ(a, x / l, y / l, z / l);
      n.setXYZ(b, x / l, y / l, z / l);
    }
    g.computeBoundingBox();
    g.computeBoundingSphere();
    return g;
  }
}

export interface FenceFrame {
  /** post x positions along the fence (m, 0 = middle) */
  posts: number[];
  /** ground height (relative to the fence origin) at post k */
  ground: number[];
}

export function postPositions(layout: Layout): number[] {
  const { length, bays } = layout.spec;
  return Array.from({ length: bays + 1 }, (_, k) => -length / 2 + (k * length) / bays);
}

/** ground under the fence at along-position x, interpolated between the posts */
function groundAt(frame: FenceFrame, x: number): number {
  const p = frame.posts;
  if (x <= p[0]) return frame.ground[0];
  for (let k = 1; k < p.length; k++) {
    if (x <= p[k]) { const t = (x - p[k - 1]) / (p[k] - p[k - 1]); return frame.ground[k - 1] + (frame.ground[k] - frame.ground[k - 1]) * t; }
  }
  return frame.ground[p.length - 1];
}

function rail(b: Builder, layout: Layout, frame: FenceFrame, isl: Island): void {
  const spec = layout.spec;
  const x0 = frame.posts[isl.index], x1 = frame.posts[isl.index + 1];
  const a = spec.rail.thickness / 2, h = spec.rail.height / 2;
  const cy = spec.rail.centers[isl.rail];
  const seed = isl.id * 31 + 7;
  const base = b.pos.length / 3;
  // a few globs of paint per bay (where someone overdid it), at a seeded spot and angle
  const globs = [0, 1, 2, 3].map((g) => ({
    x: x0 + 0.25 + hashf(g, seed) * (x1 - x0 - 0.5), th: hashf(g + 9, seed) * Math.PI * 2, a: 0.08 + 0.14 * hashf(g + 19, seed),
  }));
  for (let i = 0; i <= RAIL_ALONG; i++) {
    const s = i / RAIL_ALONG;
    const x = x0 + (x1 - x0) * s;
    // pooled paint near the posts, a slight sag in the middle of the bay, the cake's thickness wandering
    const toPost = Math.min(x - x0, x1 - x);
    const pool = 1 + 0.2 * Math.exp(-((toPost / 0.3) ** 2));
    const sag = -0.014 * Math.sin(Math.PI * s);
    const thick = 1 + 0.12 * (vnoise(x * 0.9, 3.3, seed + 3) - 0.5);
    for (let j = 0; j <= RAIL_AROUND; j++) {
      const t = j / RAIL_AROUND;
      const th = railThetaAt(layout, t);
      const [sz, sy] = railSection(th, a, h);
      let lump = 1 + 0.17 * (cnoise(x * 1.5, t, 1.3, seed) - 0.5) + 0.07 * (cnoise(x * 4.6, t, 2.6, seed + 1) - 0.5);
      for (const g of globs) {
        const dth = Math.atan2(Math.sin(th - g.th), Math.cos(th - g.th));
        lump += g.a * Math.exp(-(((x - g.x) / 0.13) ** 2) - (dth / 0.7) ** 2);
      }
      // paint creeps down: the underside sags in lumpy runs
      const under = Math.max(0, -Math.cos(th)) ** 2 * (0.012 + 0.03 * vnoise(x * 5.5, 0.5, seed + 2));
      const k = pool * lump * thick;
      b.vertex(x, groundAt(frame, x) + cy + sag + sy * k - under, sz * k, isl.x + s * isl.w, isl.y + t * isl.h);
    }
  }
  // seam (t = 0 and t = 1 share positions; the lump noise uses t, so pin both ends to t = 0's value)
  const w = RAIL_AROUND + 1;
  const P = b.pos;
  for (let i = 0; i <= RAIL_ALONG; i++) {
    const v0 = base + i * w, v1 = v0 + RAIL_AROUND;
    P[v1 * 3] = P[v0 * 3]; P[v1 * 3 + 1] = P[v0 * 3 + 1]; P[v1 * 3 + 2] = P[v0 * 3 + 2];
    b.seams.push([v0, v1]);
  }
  b.grid(base, RAIL_ALONG, RAIL_AROUND, true);
}

function post(b: Builder, layout: Layout, frame: FenceFrame, isl: Island): void {
  const spec = layout.spec;
  const mer = layout.postMeridian, len = layout.postMeridianLen, total = len[len.length - 1];
  const px = frame.posts[isl.index], gy = frame.ground[isl.index];
  const a = spec.post.width / 2;
  const seed = isl.id * 17 + 3;
  const base = b.pos.length / 3;
  // the seam faces the back (-z): phi starts there
  const phi0 = -Math.PI / 2;
  for (let i = 0; i < mer.length; i++) {
    const [rs, hy] = mer[i];
    const apex = i === mer.length - 1;
    for (let j = 0; j <= POST_AROUND; j++) {
      const t = j / POST_AROUND;
      const phi = phi0 + t * Math.PI * 2;
      const [sx, sz] = postSection(phi, a);
      // lumps (periodic round the post), and paint pooled where the rails run into it
      let lump = 1 + 0.13 * (cnoise(hy * 2.2, t, 1.2, seed) - 0.5) + 0.05 * (cnoise(hy * 7, t, 2.5, seed + 1) - 0.5);
      for (const c of spec.rail.centers) lump += 0.08 * Math.exp(-(((hy - c) / 0.16) ** 2));
      const r = rs * (apex ? 1 : lump);
      const top = apex ? 0.015 * (hashf(isl.index, seed) - 0.5) : 0;
      b.vertex(px + sx * r, gy + hy + top, sz * r, isl.x + t * isl.w, isl.y + (len[i] / total) * isl.h);
    }
  }
  const w = POST_AROUND + 1;
  const P = b.pos;
  for (let i = 0; i < mer.length; i++) {
    const v0 = base + i * w, v1 = v0 + POST_AROUND;
    P[v1 * 3] = P[v0 * 3]; P[v1 * 3 + 1] = P[v0 * 3 + 1]; P[v1 * 3 + 2] = P[v0 * 3 + 2];
    b.seams.push([v0, v1]);
  }
  b.grid(base, mer.length - 1, POST_AROUND, true);
}

/** the visual fence geometry (one mesh, one material) */
export function buildFenceGeometry(layout: Layout, frame: FenceFrame): THREE.BufferGeometry {
  const b = new Builder();
  for (const isl of layout.islands) {
    if (isl.kind === 'rail') rail(b, layout, frame, isl);
    else post(b, layout, frame, isl);
  }
  return b.geometry();
}

/** collision proxy: one box per post and one slab per bay (rails + the gap between them), ~100 triangles */
export function buildColliderGeometry(layout: Layout, frame: FenceFrame): THREE.BufferGeometry {
  const spec = layout.spec;
  const parts: THREE.BufferGeometry[] = [];
  const box = (cx: number, cy: number, cz: number, sx: number, sy: number, sz: number) => {
    const g = new THREE.BoxGeometry(sx, sy, sz);
    g.translate(cx, cy, cz);
    parts.push(g);
  };
  const pw = spec.post.width * 1.05;
  for (let k = 0; k < frame.posts.length; k++) box(frame.posts[k], frame.ground[k] + (spec.post.height + 0.06) / 2, 0, pw, spec.post.height + 0.06, pw);
  const lo = spec.rail.centers[0] - spec.rail.height / 2, hi = spec.rail.centers[spec.rail.centers.length - 1] + spec.rail.height / 2;
  for (let k = 0; k + 1 < frame.posts.length; k++) {
    const x0 = frame.posts[k], x1 = frame.posts[k + 1];
    const g = (frame.ground[k] + frame.ground[k + 1]) / 2;
    box((x0 + x1) / 2, g + (lo + hi) / 2, 0, x1 - x0, hi - lo, spec.rail.thickness);
  }
  // merge (positions only)
  let n = 0;
  for (const p of parts) n += p.index!.count;
  const pos = new Float32Array(n * 3);
  let o = 0;
  for (const p of parts) {
    const P = p.getAttribute('position'), I = p.index!;
    for (let i = 0; i < I.count; i++, o += 3) { const v = I.getX(i); pos[o] = P.getX(v); pos[o + 1] = P.getY(v); pos[o + 2] = P.getZ(v); }
    p.dispose();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.computeBoundingBox();
  return g;
}
