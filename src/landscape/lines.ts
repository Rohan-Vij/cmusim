import * as THREE from 'three';
import type { LandLine, LandObject, XY } from '../data';
import { finalizeMaterial, landscapeMaterial } from '../render/materials';
import { foliageMaterial } from './foliage';
import { Kit, TiledKit } from './objects';
import { cumLen, densify, drape, along, freeze, GeoBuilder, lodByTile, measureStep, offsetPath, shadowBySize, tile, TiledBuilder, vnoise2, type Ground } from './util';

/** Linear landscape features: walls (with coping), hedges (leafy swept volume), metal / picket /
 *  chain-link / split-rail fences, lattice screens, gabion walls, gates between piers, railings, handrails,
 *  guardrails, jersey barriers, lawn edging, rope fences, curbs. */

const MATERIAL_COLOUR: Record<string, string> = {
  concrete: '#bdb6a8', stone: '#a69c8a', brick: '#9a5440', granite: '#a4a09a', wood: '#7a5b43', metal: '#3c3f43',
};
const DEFAULTS: Record<string, { colour: string; sink: number }> = {
  wall: { colour: '#b9ae9c', sink: 0.5 },
  seat_wall: { colour: '#c9c2b5', sink: 0.3 },
  retaining_wall: { colour: '#b5ad9f', sink: 1.5 },
  planter_edge: { colour: '#bdb5a6', sink: 0.2 },
  curb: { colour: '#c4c0b8', sink: 0.2 },
};

export function sweep(gb: GeoBuilder, path: XY[], profile: [number, number][], ground: Ground, colours: THREE.Color[], caps = false, closed = false) {
  const pts = closed ? [...path, path[0]] : path;
  if (pts.length < 2) return;
  const secs = profile.map(([u]) => offsetPath(pts, u));
  const P = (i: number, k: number) => {
    const [x, y] = secs[k][i];
    return [x, ground(x, y) + profile[k][1], -y];
  };
  for (let i = 0; i < pts.length - 1; i++) {
    for (let k = 0; k < profile.length - 1; k++) {
      // profile runs from the right side to the left over the top: (i,k),(i+1,k),(i+1,k+1),(i,k+1) is CCW outside
      gb.quad(P(i, k), P(i + 1, k), P(i + 1, k + 1), P(i, k + 1), colours[k]);
    }
  }
  if (caps && !closed) {
    const n = pts.length - 1;
    for (let k = 1; k < profile.length - 1; k++) {
      gb.tri(P(0, 0), P(0, k + 1), P(0, k), colours[0]);
      gb.tri(P(n, 0), P(n, k), P(n, k + 1), colours[0]);
    }
  }
}

// ---------------------------------------------------------------------------- hedges
function hedgeGeometry(l: LandLine, ground: Ground): THREE.BufferGeometry {
  const w = Math.max(l.width, 0.3), h = Math.max(l.height, 0.3);
  const path = densify(l.closed ? [...l.path, l.path[0]] : l.path, 0.35);
  const prof: [number, number][] = [[0.46, -0.1], [0.5, 0.3], [0.49, 0.62], [0.42, 0.86], [0.24, 0.98], [0, 1.0], [-0.24, 0.98], [-0.42, 0.86], [-0.49, 0.62], [-0.5, 0.3], [-0.46, -0.1]];
  const secs = prof.map(([u]) => offsetPath(path, u * w));
  const pos: number[] = [], col: number[] = [], idx: number[] = [];
  const base = new THREE.Color(l.colour ?? '#3f6a2c');
  const c = new THREE.Color();
  const seed = l.id.length * 13.7;
  const ring = (i: number) => {
    for (let k = 0; k < prof.length; k++) {
      const [x, y] = secs[k][i];
      const n1 = vnoise2(x * 1.7, y * 1.7, seed) - 0.5, n2 = vnoise2(x * 4.1 + 3, y * 4.1, seed + 1) - 0.5;
      const v = prof[k][1];
      const bulge = v > 0 ? (n1 * 0.16 + n2 * 0.08) : 0;
      const ux = secs[k][i][0] - secs[5][i][0], uy = secs[k][i][1] - secs[5][i][1];
      const ul = Math.hypot(ux, uy) || 1;
      const hx = x + (ux / ul) * bulge * (Math.abs(prof[k][0]) > 0.1 ? 1 : 0);
      const hy = y + (uy / ul) * bulge * (Math.abs(prof[k][0]) > 0.1 ? 1 : 0);
      const z = ground(x, y) + v * h + (v > 0.9 ? bulge * 0.6 : 0);
      pos.push(hx, z, -hy);
      const ao = 0.62 + 0.38 * Math.min(Math.max(v, 0), 1);
      c.copy(base).multiplyScalar(ao * (0.9 + n2 * 0.5)).offsetHSL(n1 * 0.03, 0, 0);
      col.push(c.r, c.g, c.b);
    }
  };
  for (let i = 0; i < path.length; i++) ring(i);
  const K = prof.length;
  for (let i = 0; i < path.length - 1; i++) {
    for (let k = 0; k < K - 1; k++) {
      const a = i * K + k, b = (i + 1) * K + k, cc = (i + 1) * K + k + 1, d = i * K + k + 1;
      idx.push(a, b, cc, a, cc, d);
    }
  }
  if (!l.closed) {
    // rounded end caps: fan to a point pushed out along the path
    for (const [i, dir] of [[0, -1], [path.length - 1, 1]] as const) {
      const j = dir < 0 ? 1 : path.length - 2;
      const tx = path[i][0] - path[j][0], ty = path[i][1] - path[j][1];
      const tl = Math.hypot(tx, ty) || 1;
      const cx = path[i][0] + (tx / tl) * w * 0.35, cy = path[i][1] + (ty / tl) * w * 0.35;
      const ci = pos.length / 3;
      pos.push(cx, ground(cx, cy) + h * 0.55, -cy);
      c.copy(base).multiplyScalar(0.85);
      col.push(c.r, c.g, c.b);
      for (let k = 0; k < K - 1; k++) {
        if (dir < 0) idx.push(ci, i * K + k, i * K + k + 1);
        else idx.push(ci, i * K + k + 1, i * K + k);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

// ---------------------------------------------------------------------------- chain link
const meshTex: Record<string, THREE.Texture> = {};
/**
 * Cut-out mesh panels. `alphaTest` 0.5 for fences (the mesh thins away with distance, as real chain link does); a
 * tennis net uses a low cut-off so its finer, denser mesh still reads as a dark band from across the courts.
 * `lattice`: the wide crossed slats of a garden lattice screen (matte, not metal).
 */
function chainlinkMaterial(alphaTest = 0.5, kind: 'chain' | 'lattice' = 'chain') {
  let tex = meshTex[kind];
  if (!tex) {
    const cv = document.createElement('canvas');
    cv.width = cv.height = 64;
    const ctx = cv.getContext('2d')!;
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, 64, 64);
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = kind === 'lattice' ? 14 : 5;
    ctx.beginPath();
    ctx.moveTo(0, 32); ctx.lineTo(32, 0); ctx.lineTo(64, 32); ctx.lineTo(32, 64); ctx.closePath();
    ctx.stroke();
    tex = meshTex[kind] = new THREE.CanvasTexture(cv);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.anisotropy = 4;
  }
  // the mesh's colour per fence (vertex colours: galvanised '#a4a8ab' unless the line gives one, e.g. black vinyl)
  const metal = kind === 'chain';
  const mat = new THREE.MeshStandardMaterial({ color: '#ffffff', vertexColors: true, metalness: metal ? 0.5 : 0, roughness: metal ? 0.5 : 0.85, alphaMap: tex, alphaTest, side: THREE.DoubleSide });
  return finalizeMaterial(mat, 'hard');
}

type Panels = Map<string, { pos: number[]; uv: number[]; col: number[] }>;
/**
 * chain-link panels into per-tile position/uv/colour arrays (tile of each panel's midpoint); `h` the top over the
 * ground at a fraction u of the way along (a tennis net's sag), `cell` the mesh's diamond size (m)
 */
function chainlinkPanels(path: XY[], h: number | ((u: number) => number), ground: Ground, out: Panels, colour = '#a4a8ab', cell = 0.06, step = 1.5) {
  const pts = densify(path, step);
  const cum = cumLen(pts);
  const L = cum[cum.length - 1] || 1;
  const top = typeof h === 'number' ? () => h : h;
  const c = new THREE.Color(colour);
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1];
    const tk = tile((ax + bx) / 2, (ay + by) / 2).join(',');
    let t = out.get(tk);
    if (!t) out.set(tk, (t = { pos: [], uv: [], col: [] }));
    const { pos, uv, col } = t;
    const za = ground(ax, ay), zb = ground(bx, by);
    const ua = cum[i] / cell, ub = cum[i + 1] / cell;
    const ha = top(cum[i] / L), hb = top(cum[i + 1] / L);
    const quad = [[ax, za + 0.04, ay, ua, 0.04 / cell], [bx, zb + 0.04, by, ub, 0.04 / cell], [bx, zb + hb, by, ub, hb / cell], [ax, za + ha, ay, ua, ha / cell]];
    for (const k of [0, 1, 2, 0, 2, 3]) {
      const q = quad[k];
      pos.push(q[0], q[1], -q[2]);
      uv.push(q[3], q[4]);
      col.push(c.r, c.g, c.b);
    }
  }
}

// ---------------------------------------------------------------------------- posts + rails
function postsAlong(path: XY[], spacing: number) {
  const cum = cumLen(path);
  const L = cum[cum.length - 1];
  const n = Math.max(1, Math.round(L / spacing));
  const out: XY[] = [];
  for (let k = 0; k <= n; k++) out.push(along(path, cum, (k / n) * L).p);
  return out;
}
const V3 = (p: XY, z: number) => new THREE.Vector3(p[0], z, -p[1]);

/** rail at height z above the ground, draped adaptively (straight where the ground is) */
function railLine(k: Kit, path: XY[], ground: Ground, z: number, r: number, c: string, seg = 5) {
  k.rail(drape(path, ground, 1, 0.03, 12).map((p) => V3(p, ground(...p) + z)), r, c, seg);
}

export interface LineMeshes { meshes: THREE.Object3D[]; colliders: THREE.Mesh[]; bollards: LandObject[] }

export function buildLines(lines: LandLine[], ground: Ground): LineMeshes {
  const t0 = performance.now();
  // walls / metalwork / chain-link go into 64 m tile meshes (`lines:<layer>:<i>,<j>`); hedges stay
  // one mesh each (their wind sway is relative to the mesh origin)
  const wallGeo: GeoBuilder = new TiledBuilder();
  const kit = new TiledKit();
  const hedges: THREE.BufferGeometry[] = [];
  const chain: Panels = new Map();
  const nets: Panels = new Map();
  const lattice: Panels = new Map();
  const bollards: LandObject[] = [];
  for (const l of lines) {
    const path = l.closed ? [...l.path, l.path[0]] : l.path;
    const t = l.type;
    if (t === 'bollard_row') {
      const cum = cumLen(path), L = cum[cum.length - 1];
      for (let d = 0, j = 0; d <= L + 1e-6; d += 1.6, j++) {
        const p = along(path, cum, d).p;
        bollards.push({ id: `${l.id}.${j}`, type: 'bollard', x: p[0], y: p[1], heading: 0, colour: l.colour });
      }
      continue;
    }
    if (t === 'hedge') { hedges.push(hedgeGeometry(l, ground)); continue; }
    const colour = l.colour ?? (l.material ? MATERIAL_COLOUR[l.material] : undefined);
    if (t in DEFAULTS) {
      const st = DEFAULTS[t];
      const c = new THREE.Color(colour ?? st.colour);
      const cap = (l.cap ?? t !== 'curb') && l.width >= 0.12;
      const capC = c.clone().multiplyScalar(1.08);
      const dpath = densify(path, 2);
      // retaining walls: level top at the highest ground along each run + height
      const zs = dpath.map((p) => ground(p[0], p[1]));
      // a retaining wall's foot goes down to the lower of the ground at its two faces (it stands on a step: the
      // ground under its centre line can be half way up, which would leave the step showing under the wall)
      const foot = t !== 'retaining_wall' ? zs : dpath.map((p, i) => {
        const q = dpath[Math.min(i + 1, dpath.length - 1)], o = dpath[Math.max(i - 1, 0)];
        const dx = q[0] - o[0], dy = q[1] - o[1], n = Math.hypot(dx, dy) || 1, w = l.width / 2;
        const nx = -dy / n * w, ny = dx / n * w;
        return Math.min(zs[i], ground(p[0] + nx, p[1] + ny), ground(p[0] - nx, p[1] - ny));
      });
      for (let i = 0; i < dpath.length - 1; i++) {
        const [a, b] = [dpath[i], dpath[i + 1]];
        const za = zs[i], zb = zs[i + 1];
        let ta = za + l.height, tb = zb + l.height;
        if (t === 'retaining_wall') { const top = l.top ?? Math.max(za, zb) + l.height; ta = tb = top; }
        const th = cap ? 0.06 : 0;
        wallGeo.wallSegment(a, b, l.width, foot[i] - st.sink, foot[i + 1] - st.sink, ta - th, tb - th, c, i === 0 || i === dpath.length - 2);
        if (cap) wallGeo.wallSegment(a, b, l.width + 0.06, ta - th, tb - th, ta, tb, capC, true);
      }
      continue;
    }
    const metal = colour ?? '#2b2e31';
    const h = l.height;
    switch (t) {
      case 'fence': {
        for (const p of postsAlong(path, 2.4)) k_post(kit, p, ground, h + 0.06, 0.035, metal);
        railLine(kit, path, ground, h - 0.1, 0.02, metal, 4);
        railLine(kit, path, ground, 0.12, 0.02, metal, 4);
        for (const p of postsAlong(path, 0.13)) kit.bar(V3(p, ground(...p) + 0.05), V3(p, ground(...p) + h), 0.009, metal, 4);
        break;
      }
      case 'picket_fence': {
        const c = colour ?? '#eeeeea';
        for (const p of postsAlong(path, 2.4)) k_post(kit, p, ground, h + 0.05, 0.045, c);
        railLine(kit, path, ground, h * 0.8, 0.025, c, 4);
        railLine(kit, path, ground, 0.2, 0.025, c, 4);
        for (const p of postsAlong(path, 0.15)) kit.bar(V3(p, ground(...p) + 0.05), V3(p, ground(...p) + h), 0.035, c, 4);
        break;
      }
      case 'railing': case 'handrail': {
        const c = colour ?? (t === 'railing' ? '#45484c' : '#8e9296');
        const hh = h || 1.0;
        for (const p of postsAlong(path, t === 'railing' ? 1.5 : 2.0)) kit.bar(V3(p, ground(...p) - 0.05), V3(p, ground(...p) + hh), 0.022, c, 5);
        railLine(kit, path, ground, hh, 0.028, c, 6);
        if (t === 'railing') railLine(kit, path, ground, hh * 0.5, 0.016, c, 4);
        break;
      }
      case 'chainlink_fence': {
        const c = colour ?? '#9fa3a6';
        for (const p of postsAlong(path, 3)) kit.bar(V3(p, ground(...p) - 0.2), V3(p, ground(...p) + h + 0.05), 0.04, c, 6);
        railLine(kit, path, ground, h, 0.021, c, 5);
        railLine(kit, path, ground, 0.05, 0.006, c, 3);
        chainlinkPanels(path, h, ground, chain, colour);
        break;
      }
      case 'tennis_net': {
        // ITF: 1.07 m at the posts, 0.914 m at the centre strap; the path runs post to post. Black square mesh
        // (the chain-link panels with a finer cell), a white headband over the top and the white centre strap.
        const hp = h || 1.07, hc = 0.914;
        const sag = (u: number) => hc + (hp - hc) * (2 * u - 1) ** 2;
        chainlinkPanels(path, (u) => sag(u) - 0.05, ground, nets, colour ?? '#1b1d1f', 0.045, 0.5);
        const pts = densify(path, 0.5), cum = cumLen(pts), L = cum[cum.length - 1] || 1;
        kit.rail(pts.map((p, i) => V3(p, ground(...p) + sag(cum[i] / L) - 0.025)), 0.028, '#f2f2ee', 4);
        const mid = along(path, cumLen(path), L / 2).p;
        kit.bar(V3(mid, ground(...mid)), V3(mid, ground(...mid) + hc), 0.025, '#f2f2ee', 4);
        for (const p of [path[0], path[path.length - 1]]) kit.bar(V3(p, ground(...p) - 0.1), V3(p, ground(...p) + hp + 0.03), 0.04, '#2a2d30', 8);
        break;
      }
      case 'guardrail': {
        const c = colour ?? '#a7abad';
        for (const p of postsAlong(path, 1.9)) k_post(kit, p, ground, 0.7, 0.07, '#7d6a55');
        for (const [z, r] of [[0.52, 0.035], [0.6, 0.045], [0.68, 0.035]] as const) railLine(kit, path, ground, z, r, c, 4);
        break;
      }
      case 'rope_fence': {
        const c = colour ?? '#3a3d40';
        const posts = postsAlong(path, 2);
        for (const p of posts) kit.bar(V3(p, ground(...p) - 0.1), V3(p, ground(...p) + (h || 0.9)), 0.04, c, 6);
        for (let i = 0; i < posts.length - 1; i++) {
          const a = posts[i], b = posts[i + 1], m: XY = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
          const top = (h || 0.9) - 0.08;
          kit.bar(V3(a, ground(...a) + top), V3(m, ground(...m) + top - 0.18), 0.012, '#c9b48a', 4);
          kit.bar(V3(m, ground(...m) + top - 0.18), V3(b, ground(...b) + top), 0.012, '#c9b48a', 4);
        }
        break;
      }
      case 'jersey_barrier': {
        const c = [new THREE.Color(colour ?? '#c4c0b6')];
        const hh = h || 0.81;
        sweep(wallGeo, densify(path, 1.5), [[0.3, -0.05], [0.3, 0.08], [0.18, 0.25], [0.08, hh], [-0.08, hh], [-0.18, 0.25], [-0.3, 0.08], [-0.3, -0.05]],
          ground, Array(7).fill(c[0]), true);
        break;
      }
      case 'split_rail_fence': {
        // weathered timber posts every 3 m (a little out of true), two rails per bay (three over 1.3 m)
        const c = colour ?? '#8a7560', hh = h || 1.1;
        const posts = postsAlong(path, 3);
        const rails = hh > 1.3 ? [0.3, 0.62, 0.92] : [0.38, 0.85];
        posts.forEach((p, i) => {
          const z = ground(...p), lean = ((i * 37) % 7 - 3) * 0.006;
          kit.bar(V3(p, z - 0.2), new THREE.Vector3(p[0] + lean, z + hh, -p[1] - lean), 0.075, c, 6);
          if (i === 0) return;
          const q = posts[i - 1], zq = ground(...q);
          for (const f of rails) kit.bar(V3(q, zq + hh * f), V3(p, z + hh * f + ((i * 13) % 5 - 2) * 0.01), 0.055, c, 5);
        });
        break;
      }
      case 'lattice_screen': {
        // framed lattice panels between square posts (white unless coloured / wood)
        const c = colour ?? (l.material === 'wood' ? '#8b6a4c' : '#ece8de'), hh = h || 1.8;
        for (const p of postsAlong(path, 2.4)) k_post(kit, p, ground, hh + 0.05, 0.05, c);
        railLine(kit, path, ground, hh, 0.035, c, 4);
        railLine(kit, path, ground, 0.08, 0.03, c, 4);
        chainlinkPanels(path, hh - 0.02, ground, lattice, c, 0.3);
        break;
      }
      case 'gabion_wall': {
        // wire baskets of stone: 1 m courses, each basket a slightly different stone tone, galvanised wire seams
        const hh = h || 1, w = Math.max(l.width, 0.5);
        const base = new THREE.Color(colour ?? '#77746d');
        const courses = Math.max(1, Math.round(hh));
        const ch = hh / courses;
        const dp = densify(path, 1);
        const cum = cumLen(dp), L = cum[cum.length - 1];
        const nb = Math.max(1, Math.round(L));
        const pts = Array.from({ length: nb + 1 }, (_, i) => along(dp, cum, (i / nb) * L).p);
        for (let i = 0; i < nb; i++) {
          const a = pts[i], b = pts[i + 1], za = ground(...a), zb = ground(...b);
          for (let r = 0; r < courses; r++) {
            const tone = base.clone().multiplyScalar(0.8 + 0.4 * vnoise2(i * 1.7, r * 2.3, 5.1));
            const set = r * 0.08; // each course stepped back a little on the right-hand (soil) side
            wallGeo.wallSegment(a, b, w - set, (r ? za + r * ch : za - 0.2), (r ? zb + r * ch : zb - 0.2), za + (r + 1) * ch, zb + (r + 1) * ch, tone, true);
          }
          for (const s of [-1, 1]) {
            const dx = b[0] - a[0], dy = b[1] - a[1], n = Math.hypot(dx, dy) || 1, o = (w / 2 + 0.01) * s;
            const ox = (dy / n) * o, oy = (-dx / n) * o;
            kit.bar(new THREE.Vector3(a[0] + ox, za, -(a[1] + oy)), new THREE.Vector3(a[0] + ox, za + hh, -(a[1] + oy)), 0.008, '#b8bcbf', 3);
          }
        }
        for (let r = 0; r <= courses; r++) for (const s of [-1, 1]) railLine(kit, offsetPath(dp, (w / 2 + 0.01) * s), ground, r * ch, 0.008, '#b8bcbf', 3);
        break;
      }
      case 'gate': {
        // a gate leaf between two piers at the path's ends: masonry (or `material`) piers, a metal picket leaf
        // (or a boarded wooden one with material "wood"), `height` = the leaf
        const a = path[0], b = path[path.length - 1], hh = h || 1.5;
        const pierC = new THREE.Color(l.material && l.material !== 'wood' && l.material !== 'metal' ? MATERIAL_COLOUR[l.material] : '#a69c8a');
        const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
        if (L < 0.8) break;
        const tx = dx / L, ty = dy / L, pw = Math.min(0.5, L * 0.15);
        for (const [p, s] of [[a, 1], [b, -1]] as const) {
          const c0: XY = [p[0] + tx * pw / 2 * s, p[1] + ty * pw / 2 * s];
          const p0: XY = [c0[0] - tx * pw / 2, c0[1] - ty * pw / 2], p1: XY = [c0[0] + tx * pw / 2, c0[1] + ty * pw / 2];
          const z = ground(...c0);
          wallGeo.wallSegment(p0, p1, pw, z - 0.3, z - 0.3, z + hh + 0.25, z + hh + 0.25, pierC, true);
          wallGeo.wallSegment([p0[0] - tx * 0.04, p0[1] - ty * 0.04], [p1[0] + tx * 0.04, p1[1] + ty * 0.04], pw + 0.08, z + hh + 0.25, z + hh + 0.25, z + hh + 0.33, z + hh + 0.33, pierC.clone().multiplyScalar(1.06), true);
        }
        const g0: XY = [a[0] + tx * (pw + 0.03), a[1] + ty * (pw + 0.03)], g1: XY = [b[0] - tx * (pw + 0.03), b[1] - ty * (pw + 0.03)];
        const za = ground(...g0) + 0.06, zb = ground(...g1) + 0.06;
        const wood = l.material === 'wood';
        const c = colour ?? (wood ? '#7a5b43' : '#2b2e31');
        const gl = Math.hypot(g1[0] - g0[0], g1[1] - g0[1]);
        const n = Math.max(2, Math.round(gl / (wood ? 0.15 : 0.13)));
        for (const f of [0.08, 0.92]) kit.bar(V3([g0[0], g0[1]], za + (hh - 0.06) * f), V3([g1[0], g1[1]], zb + (hh - 0.06) * f), wood ? 0.04 : 0.022, c, 4);
        for (let i = 0; i <= n; i++) {
          const f = i / n, p: XY = [g0[0] + (g1[0] - g0[0]) * f, g0[1] + (g1[1] - g0[1]) * f], z = za + (zb - za) * f;
          if (wood) kit.box(gl / n * 0.94, hh - 0.06, 0.03, c, p[0], z + (hh - 0.06) / 2, -p[1], 'hard', Math.atan2(ty, tx));
          else kit.bar(V3(p, z), V3(p, z + hh - 0.06 + (i === 0 || i === n ? 0 : 0.08)), i === 0 || i === n ? 0.03 : 0.012, c, 4);
        }
        break;
      }
      case 'lawn_edge': {
        const c = new THREE.Color(colour ?? (l.material === 'brick' ? '#9a5440' : l.material === 'concrete' ? '#bdb6a8' : '#3a3634'));
        const w = Math.max(l.width, 0.01) / 2, hh = Math.min(h, 0.15);
        sweep(wallGeo, densify(path, 1), [[w, -0.05], [w, hh], [-w, hh], [-w, -0.05]], ground, [c, c, c], true);
        break;
      }
      default: {
        // unknown -> plain wall
        const c = new THREE.Color(colour ?? '#b9ae9c');
        const dpath = densify(path, 2);
        for (let i = 0; i < dpath.length - 1; i++) {
          const za = ground(...dpath[i]), zb = ground(...dpath[i + 1]);
          wallGeo.wallSegment(dpath[i], dpath[i + 1], l.width, za - 0.3, zb - 0.3, za + l.height, zb + l.height, c);
        }
      }
    }
  }
  const meshes: THREE.Object3D[] = [];
  const colliders: THREE.Mesh[] = [];
  for (const wm of (wallGeo as TiledBuilder).meshes('lines:walls', landscapeMaterial('line'))) {
    shadowBySize(wm, ground); // lawn edges / curbs / low seat walls don't cast
    meshes.push(wm);
    colliders.push(wm);
  }
  const metal = kit.meshes('lines:metalwork', landscapeMaterial('object'));
  for (const km of metal) km.userData.shadowCascade = 'near'; // thin bars: near cascade only
  meshes.push(...lodByTile('lines:metalwork', metal, 'detail'));
  if (hedges.length) {
    // one mesh per hedge with its origin at the hedge's base, so the pipeline's foliage wind sway
    // (height above the object origin) bends the top, not the whole hedge by its terrain elevation
    const mat = foliageMaterial({ leafScale: 7, clump: 0.9 });
    for (const g of hedges) {
      g.computeBoundingBox();
      const bb = g.boundingBox!;
      const o = new THREE.Vector3((bb.min.x + bb.max.x) / 2, bb.min.y + 0.1, (bb.min.z + bb.max.z) / 2);
      g.translate(-o.x, -o.y, -o.z);
      g.computeBoundingSphere();
      const hm = new THREE.Mesh(g, mat);
      hm.position.copy(o);
      hm.castShadow = hm.receiveShadow = true;
      hm.userData.shadowCascade = 'near';
      hm.name = 'lines:hedge';
      meshes.push(freeze(hm, false));
      colliders.push(hm);
    }
  }
  for (const [name, panelsByTile, alphaTest] of [['chainlink', chain, 0.5], ['net', nets, 0.12], ['lattice', lattice, 0.5]] as const) {
    if (!panelsByTile.size) continue;
    const mat = chainlinkMaterial(alphaTest, name === 'lattice' ? 'lattice' : 'chain');
    const panels: THREE.Mesh[] = [];
    for (const [k, { pos, uv, col }] of panelsByTile) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
      g.computeVertexNormals();
      g.computeBoundingSphere();
      const cm = new THREE.Mesh(g, mat);
      cm.castShadow = true;
      cm.userData.shadowCascade = 'near';
      cm.name = `lines:${name}:${k}`;
      cm.userData.tile = k.split(',').map(Number);
      panels.push(freeze(cm, false));
      colliders.push(cm);
    }
    meshes.push(...lodByTile(`lines:${name}`, panels, 'detail'));
  }
  measureStep('lines', t0);
  return { meshes, colliders, bollards };
}

function k_post(kit: Kit, p: XY, ground: Ground, h: number, half: number, c: string) {
  const z = ground(p[0], p[1]);
  kit.box(half * 2, h + 0.1, half * 2, c, p[0], z - 0.1 + (h + 0.1) / 2, -p[1]);
}

