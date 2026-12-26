import * as THREE from 'three';

/**
 * A box (local frame) where the terrain is not drawn below a height, for a bore through the heightfield
 * (src/railway.ts: the Schenley Tunnel's opening, where the terrain steps from the cut floor up to the hill over the
 * bore inside the portal's headwall). (x, y) = a point on the box's axis, (dx, dy) the unit axis, u0..u1 the span along
 * it from that point, half the half width across it, zTop the height under which the ground is cut.
 */
export interface GroundHole { x: number; y: number; dx: number; dy: number; u0: number; u1: number; half: number; zTop: number }

/**
 * Cut the hole out of a terrain tile's triangles, along the box's own planes, so its edge is exact. In the mesh and not
 * in the shader: a `discard` there, for one tunnel mouth, turned off early depth rejection for every ground pixel, and
 * the ground behind every building was shaded. Positions are three coords (x east, y up, z = -north).
 * True when the geometry changed; it must not be on the GPU yet.
 */
export function cutHole(geo: THREE.BufferGeometry, h: GroundHole): boolean {
  const pos = geo.getAttribute('position') as THREE.BufferAttribute, nrm = geo.getAttribute('normal') as THREE.BufferAttribute, index = geo.index!;
  if (!pos.array || !nrm.array) { console.warn('[terrain] a hole came after the tile was uploaded: not cut'); return false; }
  const P = Array.from(pos.array), N = Array.from(nrm.array), ns = nrm.itemSize, src = index.array, out: number[] = [];
  /** > 0 inside, per plane: both ends, both sides, the top */
  const side = (k: number, v: number) => {
    const rx = P[v * 3] - h.x, ry = -P[v * 3 + 2] - h.y;
    if (k === 4) return h.zTop - P[v * 3 + 1];
    if (k < 2) { const u = rx * h.dx + ry * h.dy; return k ? h.u1 - u : u - h.u0; }
    const a = h.dx * ry - h.dy * rx;
    return k === 2 ? h.half - a : h.half + a;
  };
  // one vertex per cut edge and plane, shared by the triangles on both sides: no cracks
  const made = new Map<string, number>();
  const cross = (k: number, a: number, b: number) => {
    if (a > b) [a, b] = [b, a];
    const key = `${k},${a},${b}`;
    let v = made.get(key);
    if (v !== undefined) return v;
    const fa = side(k, a), t = fa / (fa - side(k, b));
    v = P.length / 3;
    for (let c = 0; c < 3; c++) P.push(P[a * 3 + c] + (P[b * 3 + c] - P[a * 3 + c]) * t);
    for (let c = 0; c < ns; c++) N.push(Math.round(N[a * ns + c] + (N[b * ns + c] - N[a * ns + c]) * t));
    made.set(key, v);
    return v;
  };
  const fan = (p: number[]) => { for (let i = 1; i + 1 < p.length; i++) out.push(p[0], p[i], p[i + 1]); };
  let changed = false;
  for (let i = 0; i < src.length; i += 3) {
    // plane by plane, what lies outside is kept and the rest goes on: what is left at the end is in the hole
    // (no early way out: the triangle across an edge must cut that edge at the same points)
    let rest = [src[i], src[i + 1], src[i + 2]];
    const kept: number[][] = [];
    for (let k = 0; k < 5 && rest.length; k++) {
      const f = rest.map((v) => side(k, v)), inn: number[] = [], off: number[] = [];
      for (let j = 0; j < rest.length; j++) {
        const a = rest[j], b = rest[(j + 1) % rest.length], fa = f[j], fb = f[(j + 1) % rest.length];
        if (fa >= 0) inn.push(a);
        if (fa <= 0) off.push(a);
        if ((fa > 0 && fb < 0) || (fa < 0 && fb > 0)) { const v = cross(k, a, b); inn.push(v); off.push(v); }
      }
      if (off.length > 2 && f.some((v) => v < 0)) kept.push(off);
      rest = f.some((v) => v > 0) && inn.length > 2 ? inn : [];
    }
    if (rest.length) changed = true;
    for (const p of kept) fan(p);
  }
  if (!changed) return false;
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3));
  const n = new THREE.BufferAttribute(new (nrm.array.constructor as Int16ArrayConstructor)(N), ns, nrm.normalized);
  n.onUploadCallback = nrm.onUploadCallback;
  geo.setAttribute('normal', n);
  geo.setIndex(new THREE.BufferAttribute(P.length / 3 > 65535 ? new Uint32Array(out) : new Uint16Array(out), 1));
  return true;
}
