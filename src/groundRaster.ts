/**
 * The ground map's rasters (src/groundcover.ts GroundMap), without three.js or a DOM: src/ground.worker.ts runs them off the main
 * thread.
 */
export interface GroundBounds { x0: number; y0: number; w: number; d: number }

export const RES = 4096;
export const COL_RES = 2048;
/** range of the edge-distance channel (B), in texels; must match G_EDGE_R in the GLSL */
export const EDGE_R = 2;
export const CANOPY_RES = 1024;

/** a feature with its material slot and pattern angle (0..255) worked out */
export interface RasterFeature {
  slot: number; ang: number; rings: [number, number][][];
  /** slots it may cover: painted after all others, and dropped unless it lies whole on them */
  onto?: number[];
}
export interface GroundJob {
  bounds: GroundBounds;
  features: RasterFeature[];
  /** per slot: sRGB colour (0..255, fractional), 255 where it is natural ground */
  lut: Float64Array;
  /** per slot: 1 where people walk on it (paving, not roads): the lawn beside it is trodden */
  walk: Uint8Array;
  /** x, y, crown radius per tree */
  trees: Float64Array;
}
export interface GroundRasters {
  /**
   * RGBA per texel: slot, angle, edge distance (0..255 = 0..EDGE_R texels), slot across the edge. 255 also promises
   * that no neighbouring texel is within EDGE_R of an edge (254 = this one isn't, a neighbour is), so the shader can
   * skip its four edge taps there.
   */
  ids: Uint8Array<ArrayBuffer>;
  colour: Uint8Array<ArrayBuffer>;
  /** RG per texel: tree canopy, share of walked paving */
  canopy: Uint8Array<ArrayBuffer>;
}

// scratch buffers for the scanline fill (grown on demand, reused by every feature: no per-row garbage)
let edgeBuf = new Float64Array(4096);
let xsBuf = new Float64Array(256);
const LITTLE_ENDIAN = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;

export function rasterGround(job: GroundJob): GroundRasters {
  const ids = new Uint8Array(RES * RES * 4), ids32 = LITTLE_ENDIAN ? new Uint32Array(ids.buffer) : null;
  // everything starts as base, far from any edge
  if (ids32) ids32.fill(255 << 16);
  else for (let o = 0; o < ids.length; o += 4) ids[o + 2] = 255;
  for (const f of job.features) if (!f.onto) fill(ids, ids32, job.bounds, f);
  const patches = job.features.filter((f) => f.onto && liesOn(ids, job.bounds, f.rings[0], f.onto));
  for (const f of patches) fill(ids, ids32, job.bounds, f);
  for (const f of job.features) if (!f.onto) edges(ids, job.bounds, f);
  for (const f of patches) edges(ids, job.bounds, f);
  return { ids, colour: colourMap(ids, job.lut), canopy: pavedMap(canopyMap(job.trees, job.bounds), ids, job.walk) };
}

/** room a patch keeps from the edge of what it lies on (m): over EDGE_R texels, so the two edges never share a texel */
const PATCH_ROOM = 1;
/** Is everything along `ring`, and PATCH_ROOM outside it, one of the slots `on`? (tested every ~0.6 m) */
function liesOn(ids: Uint8Array, b: GroundBounds, ring: [number, number][], on: number[]): boolean {
  let cx = 0, cy = 0;
  for (const [x, y] of ring) { cx += x / ring.length; cy += y / ring.length; }
  for (let k = 0; k < ring.length; k++) {
    const [x0, y0] = ring[k], [x1, y1] = ring[(k + 1) % ring.length], n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.6);
    for (let s = 0; s < n; s++) {
      const x = x0 + ((x1 - x0) * s) / n, y = y0 + ((y1 - y0) * s) / n, r = Math.hypot(x - cx, y - cy) || 1;
      for (const grow of [0, PATCH_ROOM / r]) {
        const i = Math.floor(((x + (x - cx) * grow - b.x0) / b.w) * RES), j = Math.floor(((y + (y - cy) * grow - b.y0) / b.d) * RES);
        if (i < 0 || j < 0 || i >= RES || j >= RES || !on.includes(ids[(j * RES + i) * 4])) return false;
      }
    }
  }
  return true;
}

/** Exact even-odd scanline fill of a feature's rings (pixel centres). Allocation-free per row. */
function fill(ids: Uint8Array, ids32: Uint32Array | null, b: GroundBounds, f: RasterFeature) {
  const { slot, ang } = f;
  const { x0, y0, w, d } = b;
  const sx = RES / w, sy = RES / d;
  let nv = 0;
  for (const ring of f.rings) nv += ring.length;
  if (edgeBuf.length < nv * 4) edgeBuf = new Float64Array(nv * 8);
  if (xsBuf.length < nv) xsBuf = new Float64Array(nv * 2);
  const edges = edgeBuf; // x0, y0, x1, y1 in pixel space
  const xs = xsBuf;
  let ne = 0;
  let ymin = Infinity, ymax = -Infinity;
  for (const ring of f.rings) {
    const n = ring.length;
    for (let i = 0; i < n; i++) {
      const a = ring[i], c = ring[i + 1 === n ? 0 : i + 1];
      const ay = (a[1] - y0) * sy, cy = (c[1] - y0) * sy;
      if (ay === cy) continue;
      edges[ne] = (a[0] - x0) * sx; edges[ne + 1] = ay; edges[ne + 2] = (c[0] - x0) * sx; edges[ne + 3] = cy;
      ne += 4;
      if (ay < ymin) ymin = ay;
      if (cy < ymin) ymin = cy;
      if (ay > ymax) ymax = ay;
      if (cy > ymax) ymax = cy;
    }
  }
  const j0 = Math.max(0, Math.ceil(ymin - 0.5)), j1 = Math.min(RES - 1, Math.floor(ymax - 0.5));
  const packed = (slot | (ang << 8) | (255 << 16) | (slot << 24)) >>> 0; // little-endian (slot, angle, far, slot)
  for (let j = j0; j <= j1; j++) {
    const yc = j + 0.5;
    let nx = 0;
    for (let e = 0; e < ne; e += 4) {
      const ay = edges[e + 1], cy = edges[e + 3];
      if ((ay <= yc) !== (cy <= yc)) {
        const t = (yc - ay) / (cy - ay);
        const x = edges[e] + (edges[e + 2] - edges[e]) * t;
        // insertion sort (a handful of crossings per row)
        let q = nx++;
        while (q > 0 && xs[q - 1] > x) { xs[q] = xs[q - 1]; q--; }
        xs[q] = x;
      }
    }
    const row = j * RES;
    for (let k = 0; k + 1 < nx; k += 2) {
      const i0 = Math.max(0, Math.ceil(xs[k] - 0.5)), i1 = Math.min(RES - 1, Math.floor(xs[k + 1] - 0.5));
      if (i1 < i0) continue;
      if (ids32) ids32.fill(packed, row + i0, row + i1 + 1);
      else for (let i = i0; i <= i1; i++) { const o = (row + i) * 4; ids[o] = slot; ids[o + 1] = ang; ids[o + 2] = 255; ids[o + 3] = slot; }
    }
  }
}

/**
 * Edge distances, after every feature is painted. For each texel within EDGE_R of one of the
 * feature's edges: the exact distance to the segment, kept when the final map has the feature's
 * class on exactly one side of the edge (sampled 0.75 texel either side) and it beats the texel's
 * current distance. Edges painted over by later features (on either side, or on the inside: a
 * lawn's edge under a walk) are ignored, so the result only depends on the final map, not on paint
 * order, and a boundary's distances all come from the edge that really draws it.
 */
function edges(ids: Uint8Array, b: GroundBounds, f: RasterFeature) {
  const { x0, y0, w, d } = b;
  const sx = RES / w, sy = RES / d;
  const R = EDGE_R, RN = R + 1.5, top = RES - 1, fs = f.slot;
  const slotAt = (px: number, py: number) => {
    const i = px < 0 ? 0 : px >= RES ? top : px | 0;
    const j = py < 0 ? 0 : py >= RES ? top : py | 0;
    return ids[(j * RES + i) * 4];
  };
  for (const ring of f.rings) {
    const n = ring.length;
    for (let e = 0; e < n; e++) {
      const a = ring[e], c = ring[e + 1 === n ? 0 : e + 1];
      const ax = (a[0] - x0) * sx, ay = (a[1] - y0) * sy;
      const dx = (c[0] - x0) * sx - ax, dy = (c[1] - y0) * sy - ay;
      const L2 = dx * dx + dy * dy;
      if (L2 < 1e-10) continue;
      const L = Math.sqrt(L2), nx = -dy / L, ny = dx / L;
      const ylo = Math.min(ay, ay + dy), yhi = Math.max(ay, ay + dy);
      const j0 = Math.max(0, Math.floor(ylo - RN - 0.5)), j1 = Math.min(top, Math.ceil(yhi + RN - 0.5));
      for (let j = j0; j <= j1; j++) {
        const yc = j + 0.5;
        // x extent of the segment within RN rows of this one
        let xa: number, xb: number;
        if (Math.abs(dy) < 1e-9) { xa = Math.min(ax, ax + dx); xb = Math.max(ax, ax + dx); } else {
          let t0 = (yc - RN - ay) / dy, t1 = (yc + RN - ay) / dy;
          if (t0 > t1) { const q = t0; t0 = t1; t1 = q; }
          t0 = t0 < 0 ? 0 : t0 > 1 ? 1 : t0; t1 = t1 < 0 ? 0 : t1 > 1 ? 1 : t1;
          const xp = ax + dx * t0, xq = ax + dx * t1;
          xa = Math.min(xp, xq); xb = Math.max(xp, xq);
        }
        const i0 = Math.max(0, Math.floor(xa - RN - 0.5)), i1 = Math.min(top, Math.ceil(xb + RN - 0.5));
        const row = j * RES;
        for (let i = i0; i <= i1; i++) {
          const xc = i + 0.5;
          let t = ((xc - ax) * dx + (yc - ay) * dy) / L2;
          const clamped = t <= 0 || t >= 1;
          t = t < 0 ? 0 : t > 1 ? 1 : t;
          const qx = ax + dx * t, qy = ay + dy * t;
          const ux = xc - qx, uy = yc - qy;
          const u = Math.sqrt(ux * ux + uy * uy);
          if (u >= RN) continue;
          const o = (row + i) * 4;
          if (ids[o + 2] === 255) ids[o + 2] = 254; // near an edge, if only a neighbour's
          if (u >= R) continue;
          const q = Math.round((u / R) * 255);
          if (q >= ids[o + 2]) continue;
          // the classes on both sides of the edge (past a segment end: along the texel's direction)
          let mx = nx, my = ny;
          if (clamped && u > 0.25) { mx = ux / u; my = uy / u; }
          // a real boundary has this feature's class on exactly one side (an edge painted over on its inside, like
          // a lawn's edge under a walk, is not one), and the texel is on one of the two sides
          const sp = ids[o];
          const s1 = slotAt(qx + mx * 0.75, qy + my * 0.75), s2 = slotAt(qx - mx * 0.75, qy - my * 0.75);
          if ((s1 === fs) === (s2 === fs) || (sp !== s1 && sp !== s2)) continue;
          const across = s1 !== sp ? s1 : s2;
          ids[o + 2] = q;
          ids[o + 3] = across;
        }
      }
    }
  }
}

/** The classes' colours at half resolution, anti-aliased across edges (what the ground shows from afar). */
function colourMap(ids: Uint8Array, lut: Float64Array): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(COL_RES * COL_RES * 4);
  // a 2×2 block of one slot, away from any edge (most of the map), is a table lookup
  const solid = new Uint8Array(256 * 4);
  for (let q = 0; q < 1024; q++) solid[q] = lut[q];
  const solid32 = LITTLE_ENDIAN ? new Uint32Array(solid.buffer) : null;
  const out32 = LITTLE_ENDIAN ? new Uint32Array(out.buffer) : null;
  const ROW = RES * 4; // bytes per id-map row
  // a texel whose centre is within half a texel of an edge is partly covered by the class across it:
  // coverage of its own class ≈ 0.5 + distance (texels), so the colour map is anti-aliased too
  const HALF = Math.ceil((0.5 / EDGE_R) * 255);
  const acc = [0, 0, 0, 0];
  const add = (o: number) => {
    const s = ids[o] << 2;
    const q = ids[o + 2];
    if (q >= HALF) { acc[0] += lut[s]; acc[1] += lut[s + 1]; acc[2] += lut[s + 2]; acc[3] += lut[s + 3]; return; }
    const cov = 0.5 + (q / 255) * EDGE_R, x = ids[o + 3] << 2;
    acc[0] += lut[x] + (lut[s] - lut[x]) * cov; acc[1] += lut[x + 1] + (lut[s + 1] - lut[x + 1]) * cov;
    acc[2] += lut[x + 2] + (lut[s + 2] - lut[x + 2]) * cov; acc[3] += lut[x + 3] + (lut[s + 3] - lut[x + 3]) * cov;
  };
  // 2×2 box filter (RES = 2 × COL_RES)
  for (let j = 0; j < COL_RES; j++) {
    const r0 = 2 * j * ROW, r1 = r0 + ROW;
    let o = j * COL_RES * 4;
    for (let x = 0; x < ROW; x += 8, o += 4) {
      const a = r0 + x, b = a + 4, c = r1 + x, e = c + 4;
      const sa = ids[a];
      if (sa === ids[b] && sa === ids[c] && sa === ids[e] &&
          ids[a + 2] >= HALF && ids[b + 2] >= HALF && ids[c + 2] >= HALF && ids[e + 2] >= HALF) {
        if (out32) out32[o >> 2] = solid32![sa];
        else { const q = sa << 2; out[o] = solid[q]; out[o + 1] = solid[q + 1]; out[o + 2] = solid[q + 2]; out[o + 3] = solid[q + 3]; }
        continue;
      }
      acc[0] = acc[1] = acc[2] = acc[3] = 0;
      add(a); add(b); add(c); add(e);
      out[o] = acc[0] / 4; out[o + 1] = acc[1] / 4; out[o + 2] = acc[2] / 4; out[o + 3] = acc[3] / 4;
    }
  }
  return out;
}

/**
 * G of the canopy map: how much of each of its texels (4 x 4 id texels) is paving people walk on. Read bilinearly it is
 * about half along a walk's straight edge, nothing a texel away, and more than half in the corner between two walks,
 * where they cut across: what lawn wear follows (gLawnWear in landscape/lawn.ts).
 */
export function pavedMap(out: Uint8Array<ArrayBuffer>, ids: Uint8Array, walk: Uint8Array): Uint8Array<ArrayBuffer> {
  const K = RES / CANOPY_RES, A = K * K;
  for (let j = 0; j < CANOPY_RES; j++) {
    for (let i = 0; i < CANOPY_RES; i++) {
      const at = (j * CANOPY_RES + i) * 2 + 1, solid = ((j * K + 1) * RES + i * K + 1) * 4;
      // (a 255 distance: no edge within two texels of its neighbours either, so the whole block is one slot)
      if (ids[solid + 2] === 255) { out[at] = walk[ids[solid]] * 255; continue; }
      let n = 0;
      for (let v = 0; v < K; v++) {
        for (let o = ((j * K + v) * RES + i * K) * 4, e = o + K * 4; o < e; o += 4) n += walk[ids[o]];
      }
      out[at] = Math.round((n / A) * 255);
    }
  }
  return out;
}

/** Soft tree-canopy coverage (shade + leaf litter under trees), in R of an RG map. */
function canopyMap(trees: Float64Array, b: GroundBounds): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(CANOPY_RES * CANOPY_RES * 2);
  const { x0, y0, w, d } = b;
  const sx = CANOPY_RES / w, sy = CANOPY_RES / d;
  for (let t = 0; t < trees.length; t += 3) {
    const r = Math.max(trees[t + 2], 1.2) * 1.1;
    const ci = (trees[t] - x0) * sx, cj = (trees[t + 1] - y0) * sy, rp = r * sx;
    for (let j = Math.max(0, Math.floor(cj - rp)); j <= Math.min(CANOPY_RES - 1, Math.ceil(cj + rp)); j++) {
      for (let i = Math.max(0, Math.floor(ci - rp)); i <= Math.min(CANOPY_RES - 1, Math.ceil(ci + rp)); i++) {
        const q = Math.hypot(i + 0.5 - ci, j + 0.5 - cj) / rp;
        if (q >= 1) continue;
        const v = Math.round(255 * (1 - q * q));
        const o = (j * CANOPY_RES + i) * 2;
        if (v > out[o]) out[o] = v;
      }
    }
  }
  return out;
}
