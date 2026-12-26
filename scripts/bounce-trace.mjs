// Ray tracing for scripts/bounce-bake.mjs: a binned-SAH tree over a triangle soup, flat typed arrays that threads share.
const LEAF = 4, BINS = 12;
const shared = (Type, n) => new Type(new SharedArrayBuffer(n * Type.BYTES_PER_ELEMENT));

/**
 * @param {Float32Array} tris 9 floats per triangle
 * @returns {{ box: Float32Array, link: Int32Array, tri: Float32Array, id: Uint32Array }} per inner node both children's
 * bounds (12 floats: min xyz, max xyz, twice) and links (>= 0: inner node; < 0: leaf, ~(first << 3 | count)); triangles in
 * leaf order as corner + two edges, `id` = their place in `tris`
 */
export function buildTree(tris) {
  const n = tris.length / 9;
  const lo = new Float32Array(n * 3), hi = new Float32Array(n * 3), id = shared(Uint32Array, n);
  for (let i = 0; i < n; i++) {
    id[i] = i;
    for (let c = 0; c < 3; c++) {
      const a = tris[i * 9 + c], b = tris[i * 9 + 3 + c], d = tris[i * 9 + 6 + c];
      lo[i * 3 + c] = Math.min(a, b, d) - 1e-4; hi[i * 3 + c] = Math.max(a, b, d) + 1e-4;
    }
  }
  const box = shared(Float32Array, Math.max(n, 1) * 12), link = shared(Int32Array, Math.max(n, 1) * 2);
  let nodes = 0;
  const bounds = (s, e, out) => {
    out[0] = out[1] = out[2] = Infinity; out[3] = out[4] = out[5] = -Infinity;
    for (let i = s; i < e; i++) { const t = id[i] * 3; for (let c = 0; c < 3; c++) { if (lo[t + c] < out[c]) out[c] = lo[t + c]; if (hi[t + c] > out[c + 3]) out[c + 3] = hi[t + c]; } }
    return out;
  };
  const area = (b, o) => { const x = b[o + 3] - b[o], y = b[o + 4] - b[o + 1], z = b[o + 5] - b[o + 2]; return x < 0 ? 0 : x * y + y * z + z * x; };
  const count = new Int32Array(BINS), bb = new Float32Array(BINS * 6), left = new Float32Array(BINS), acc = new Float32Array(6);
  /** index of the split of [s, e), which it partitions */
  const split = (s, e) => {
    let best = Infinity, axis = -1, cut = 0, min = 0, k = 0;
    for (let c = 0; c < 3; c++) {
      let a = Infinity, b = -Infinity;
      for (let i = s; i < e; i++) { const m = lo[id[i] * 3 + c] + hi[id[i] * 3 + c]; if (m < a) a = m; if (m > b) b = m; }
      if (b - a < 1e-6) continue;
      const kk = BINS * 0.9999 / (b - a);
      count.fill(0);
      for (let i = 0; i < BINS * 6; i++) bb[i] = i % 6 < 3 ? Infinity : -Infinity;
      for (let i = s; i < e; i++) {
        const t = id[i] * 3, q = Math.floor((lo[t + c] + hi[t + c] - a) * kk), o = q * 6;
        count[q]++;
        for (let d = 0; d < 3; d++) { if (lo[t + d] < bb[o + d]) bb[o + d] = lo[t + d]; if (hi[t + d] > bb[o + d + 3]) bb[o + d + 3] = hi[t + d]; }
      }
      const grow = (q) => { for (let d = 0; d < 3; d++) { acc[d] = Math.min(acc[d], bb[q * 6 + d]); acc[d + 3] = Math.max(acc[d + 3], bb[q * 6 + d + 3]); } };
      acc.fill(Infinity, 0, 3); acc.fill(-Infinity, 3);
      for (let q = 0, m = 0; q < BINS - 1; q++) { grow(q); m += count[q]; left[q] = m * area(acc, 0); }
      acc.fill(Infinity, 0, 3); acc.fill(-Infinity, 3);
      for (let q = BINS - 1, m = 0; q > 0; q--) { grow(q); m += count[q]; const cost = left[q - 1] + m * area(acc, 0); if (cost < best) { best = cost; axis = c; cut = q; min = a; k = kk; } }
    }
    if (axis < 0) return (s + e) >> 1;
    let i = s, j = e - 1;
    while (i <= j) {
      const t = id[i] * 3 + axis;
      if (Math.floor((lo[t] + hi[t] - min) * k) < cut) i++;
      else { const x = id[i]; id[i] = id[j]; id[j--] = x; }
    }
    return i === s || i === e ? (s + e) >> 1 : i;
  };
  const tmp = new Float32Array(6), todo = [];
  const child = (node, side, s, e) => {
    box.set(bounds(s, e, tmp), node * 12 + side * 6);
    if (e - s <= LEAF) link[node * 2 + side] = ~((s << 3) | (e - s));
    else { link[node * 2 + side] = nodes; todo.push(nodes++, s, e); }
  };
  nodes = 1; todo.push(0, 0, n);
  while (todo.length) { const e = todo.pop(), s = todo.pop(), node = todo.pop(), m = split(s, e); child(node, 0, s, m); child(node, 1, m, e); }
  const tri = shared(Float32Array, n * 9);
  for (let i = 0; i < n; i++) {
    const t = id[i] * 9, o = i * 9;
    for (let c = 0; c < 3; c++) { tri[o + c] = tris[t + c]; tri[o + 3 + c] = tris[t + 3 + c] - tris[t + c]; tri[o + 6 + c] = tris[t + 6 + c] - tris[t + c]; }
  }
  return { box, link, tri, id };
}

/** @returns trace(ox, oy, oz, dx, dy, dz) → distance of the first hit (Infinity: none); trace.hit = its triangle, trace.back = seen from behind */
export function tracer({ box, link, tri, id }) {
  const stack = new Int32Array(96), dist = new Float32Array(96);
  function trace(ox, oy, oz, dx, dy, dz) {
    const ix = 1 / (dx || 1e-12), iy = 1 / (dy || 1e-12), iz = 1 / (dz || 1e-12);
    let best = Infinity, hit = -1, back = false, sp = 0, node = 0;
    for (;;) {
      if (node >= 0) {
        const o = node * 12;
        let a = (box[o] - ox) * ix, b = (box[o + 3] - ox) * ix, n0 = a < b ? a : b, f0 = a < b ? b : a;
        a = (box[o + 1] - oy) * iy; b = (box[o + 4] - oy) * iy;
        if (a < b) { if (a > n0) n0 = a; if (b < f0) f0 = b; } else { if (b > n0) n0 = b; if (a < f0) f0 = a; }
        a = (box[o + 2] - oz) * iz; b = (box[o + 5] - oz) * iz;
        if (a < b) { if (a > n0) n0 = a; if (b < f0) f0 = b; } else { if (b > n0) n0 = b; if (a < f0) f0 = a; }
        a = (box[o + 6] - ox) * ix; b = (box[o + 9] - ox) * ix;
        let n1 = a < b ? a : b, f1 = a < b ? b : a;
        a = (box[o + 7] - oy) * iy; b = (box[o + 10] - oy) * iy;
        if (a < b) { if (a > n1) n1 = a; if (b < f1) f1 = b; } else { if (b > n1) n1 = b; if (a < f1) f1 = a; }
        a = (box[o + 8] - oz) * iz; b = (box[o + 11] - oz) * iz;
        if (a < b) { if (a > n1) n1 = a; if (b < f1) f1 = b; } else { if (b > n1) n1 = b; if (a < f1) f1 = a; }
        const in0 = f0 >= 0 && n0 <= f0 && n0 < best, in1 = f1 >= 0 && n1 <= f1 && n1 < best;
        if (in0 && in1) {
          const l = link[node * 2], r = link[node * 2 + 1];
          if (n0 <= n1) { stack[sp] = r; dist[sp++] = n1; node = l; } else { stack[sp] = l; dist[sp++] = n0; node = r; }
          continue;
        }
        if (in0) { node = link[node * 2]; continue; }
        if (in1) { node = link[node * 2 + 1]; continue; }
      } else {
        const l = ~node, first = l >> 3, end = first + (l & 7);
        for (let t = first, o = first * 9; t < end; t++, o += 9) {
          const ax = tri[o + 3], ay = tri[o + 4], az = tri[o + 5], bx = tri[o + 6], by = tri[o + 7], bz = tri[o + 8];
          const px = dy * bz - dz * by, py = dz * bx - dx * bz, pz = dx * by - dy * bx, det = ax * px + ay * py + az * pz;
          if (det > -1e-12 && det < 1e-12) continue;
          const inv = 1 / det, sx = ox - tri[o], sy = oy - tri[o + 1], sz = oz - tri[o + 2], u = (sx * px + sy * py + sz * pz) * inv;
          if (u < 0 || u > 1) continue;
          const qx = sy * az - sz * ay, qy = sz * ax - sx * az, qz = sx * ay - sy * ax, v = (dx * qx + dy * qy + dz * qz) * inv;
          if (v < 0 || u + v > 1) continue;
          const d = (bx * qx + by * qy + bz * qz) * inv;
          if (d > 1e-4 && d < best) { best = d; hit = t; back = det < 0; }
        }
      }
      do { if (!sp) { trace.hit = hit < 0 ? -1 : id[hit]; trace.back = back; return best; } } while (dist[--sp] >= best);
      node = stack[sp];
    }
  }
  trace.hit = -1;
  trace.back = false;
  return trace;
}
