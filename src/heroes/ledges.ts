import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { bake, type Item } from './proxies';
import { resolveMaterial } from './materialLibrary';

/**
 * Where water runs down a hero's walls: strips under its sills, string courses and ledges, for src/render/streaks.ts.
 * Build time only (src/heroes/bake.ts). A ledge is found by its underside: a free, level edge of a downward face (its
 * outer edge) with masonry wall behind it, 2 cm to 0.7 m in. The wall is felt with rays every CELL m along the edge and
 * DROP m down, so a strip stops at a window head, an arch or the next ledge.
 */
const CELL = 0.4, DROP = 0.2, MAX_DROP = 1.8, MIN_DROP = 0.6;
/** ledge depth (m): less is a joint, more a canopy or balcony that keeps its wall dry */
const DEPTH = [0.02, 0.7];
/** strips per hero: the longest are kept */
const MAX_STRIPS = 260;
/** distance off the wall (m) */
const LIFT = 0.005;

interface Strip { a: [number, number, number]; b: [number, number, number]; drop: number; w: number }

/** the strips as records of src/render/streaks.ts stripGeometry(), or null */
export function ledgeStreaks(visual: Item[]): Int32Array | null {
  // every opaque triangle, with its masonry code
  const items = visual.filter((it) => !resolveMaterial(it.material).material.transparent);
  if (!items.length) return null;
  const { geometry, sources } = bake(items, null);
  const pos = geometry.getAttribute('position').array as Float32Array, index = geometry.index!.array;
  const tris = index.length / 3, code = new Uint8Array(tris);
  sources.forEach((s, i) => code.fill(resolveMaterial(items[i].material).masonry, s.start, s.start + s.count));

  // free edges of level downward faces (an edge two of them share is inside a larger underside)
  const edges = new Map<string, { p: number[]; q: number[]; o: number[]; n: number }>();
  const key = (v: number[]) => v.map((x) => Math.round(x * 500)).join(',');
  const V = (i: number) => [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]];
  for (let t = 0; t < tris; t++) {
    const v = [V(index[t * 3]), V(index[t * 3 + 1]), V(index[t * 3 + 2])];
    const e1 = v[1].map((x, k) => x - v[0][k]), e2 = v[2].map((x, k) => x - v[0][k]);
    const nx = e1[1] * e2[2] - e1[2] * e2[1], ny = e1[2] * e2[0] - e1[0] * e2[2], nz = e1[0] * e2[1] - e1[1] * e2[0];
    if (ny > -0.97 * Math.hypot(nx, ny, nz) || ny === 0) continue;
    for (let k = 0; k < 3; k++) {
      const p = v[k], q = v[(k + 1) % 3], kp = key(p), kq = key(q), id = kp < kq ? `${kp}|${kq}` : `${kq}|${kp}`;
      const e = edges.get(id);
      if (e) e.n++; else edges.set(id, { p, q, o: v[(k + 2) % 3], n: 1 });
    }
  }

  const bvh = new MeshBVH(geometry, { indirect: true });
  const ray = new THREE.Ray();
  const strips: Strip[] = [];
  /** the wall met from (x, y, z) along (dx, dz): its distance, or -1 if it isn't upright masonry facing back */
  const wall = (x: number, y: number, z: number, dx: number, dz: number, reach: number) => {
    ray.origin.set(x, y, z); ray.direction.set(dx, 0, dz);
    const h = bvh.raycastFirst(ray, THREE.DoubleSide, 0, reach);
    if (!h || h.faceIndex == null || !code[h.faceIndex] || !h.face) return -1;
    return h.face.normal.x * dx + h.face.normal.z * dz < -0.95 ? h.distance : -1; // (its outside: a sill's back edge lies inside the wall)
  };
  for (const { p, q, o, n } of edges.values()) {
    const dx = q[0] - p[0], dz = q[2] - p[2], len = Math.hypot(dx, dz);
    if (n !== 1 || len < 0.35 || Math.abs(q[1] - p[1]) > 0.01) continue;
    const ux = dx / len, uz = dz / len;
    let ix = -uz, iz = ux; // into the ledge: towards the triangle's third corner
    if ((o[0] - p[0]) * ix + (o[2] - p[2]) * iz < 0) { ix = -ix; iz = -iz; }
    const cells = Math.max(1, Math.round(len / CELL)), step = len / cells, out = 0.03;
    const at = (s: number, y: number) => wall(p[0] + ux * s - ix * out, y, p[2] + uz * s - iz * out, ix, iz, DEPTH[1] + out);
    /** the whole width of cell c has the wall at distance d (or meets it at any, d < 0), y: a strip must not hang past a corner */
    const flush = (c: number, y: number, d: number) => {
      for (const k of [0.5, 0.02, 0.98]) { const w = at((c + k) * step, y); if (w < 0 || (d >= 0 && Math.abs(w - d) > 0.012)) return -1; if (d < 0) d = w; }
      return d;
    };
    let run: { from: number; to: number; d: number; drop: number } | null = null;
    const close = () => {
      if (run && run.drop >= MIN_DROP) {
        const d = run.d - out - LIFT, r = run;
        const P = (s: number): [number, number, number] => [p[0] + ux * s + ix * d, p[1], p[2] + uz * s + iz * d];
        strips.push({ a: P(r.from * step), b: P(r.to * step), drop: r.drop, w: (r.to - r.from) * step });
      }
      run = null;
    };
    for (let c = 0; c < cells; c++) {
      const d = flush(c, p[1] - 0.05, -1);
      let drop = 0;
      if (d - out > DEPTH[0]) for (drop = DROP; drop < MAX_DROP && flush(c, p[1] - drop - DROP / 2, d) >= 0; drop += DROP);
      if (run && (Math.abs(run.d - d) > 0.012 || Math.abs(run.drop - drop) > 0.41)) close();
      if (drop < MIN_DROP) { close(); continue; }
      if (run) { run.to = c + 1; run.drop = Math.min(run.drop, drop); } else run = { from: c, to: c + 1, d, drop };
    }
    close();
  }
  if (!strips.length) return null;
  strips.sort((a, b) => b.w - a.w);
  strips.length = Math.min(strips.length, MAX_STRIPS);
  // wall by wall, each from the bottom up and along: neighbours differ little, so the records compress well
  const rec = strips.map(({ a, b, drop }) => {
    const f = [Math.round(a[0] * 1000), Math.round(a[1] * 1000), Math.round(a[2] * 1000), Math.round((b[0] - a[0]) * 1000), Math.round((b[2] - a[2]) * 1000), Math.round(drop * 1000)];
    const l = Math.hypot(f[3], f[4]), ux = f[3] / l, uz = f[4] / l;
    return { f, dir: Math.round(Math.atan2(uz, ux) * 40), plane: Math.round((f[0] * uz - f[2] * ux) / 50), y: Math.round(f[1] / 100), s: f[0] * ux + f[2] * uz };
  }).sort((a, b) => a.dir - b.dir || a.plane - b.plane || a.y - b.y || a.s - b.s);
  return Int32Array.from(rec.flatMap((r) => r.f));
}
