import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { BLACK, printUv, RED, WHITE, type Print } from './art';
import { CANOPY, CAR, SIGN, TABLE } from './place';

/**
 * The booth as one geometry (booth frame, src/booth/place.ts): canopy, table with its cloth, pull-up sign, laptop, helmet, flyers,
 * stickers, two folding chairs and a spare wheel. Vertex colours times the print canvas (art.ts; plain parts sample its white);
 * `booth` = (how much weather reaches it, how much it glows), read by the material in index.ts.
 * Also the plain solids that stand in for it: what casts its shadow, and what the player bumps into.
 */
const DEG = Math.PI / 180;
const EAVE = 2.16, PEAK = 2.98, DROP = 0.27;
/** how far things reach into the lawn, which is not quite level */
const DIG = 0.12;
const STEEL = '#9ba0a6', DARK = '#26282d', RUBBER = '#1b1c1e', SAND = '#33363b';
/** weather under the canopy: what the wind blows in */
const DRY = 0.12;

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const M = (x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) => new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')).setPosition(x, y, z);

interface Look { print?: Print; open?: number; glow?: number }

class Kit {
  readonly parts: THREE.BufferGeometry[] = [];
  /** a painted solid (its own uv dropped) */
  add(g: THREE.BufferGeometry, colour: string, m?: THREE.Matrix4, { open = 1, glow = 0 }: Look = {}) {
    const o = g.index ? g.toNonIndexed() : g;
    if (m) o.applyMatrix4(m);
    const n = o.getAttribute('position').count, [u, v] = printUv('plain');
    this.finish(o, n, colour, new Float32Array(n * 2).map((_, i) => (i % 2 ? v : u)), open, glow);
  }
  box(w: number, h: number, d: number, colour: string, m: THREE.Matrix4, look?: Look) { this.add(new THREE.BoxGeometry(w, h, d), colour, m, look); }
  /** a tube from a to b */
  rod(a: THREE.Vector3, b: THREE.Vector3, r: number, colour: string, look?: Look, sides = 6) {
    const d = b.clone().sub(a), l = d.length();
    this.add(new THREE.CylinderGeometry(r, r, l, sides), colour,
      new THREE.Matrix4().compose(a.clone().addScaledVector(d, 0.5), new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.divideScalar(l)), V(1, 1, 1)), look);
  }
  /** a flat piece by its corners, counter-clockwise from the bottom left as seen from its front */
  quad(a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, colour: string, { print = 'plain', open = 1, glow = 0 }: Look = {}) {
    const g = new THREE.BufferGeometry().setFromPoints([a, b, c, a, c, d]);
    g.computeVertexNormals();
    const [u0, v0, u1, v1] = printUv(print);
    this.finish(g, 6, colour, new Float32Array([u0, v0, u1, v0, u1, v1, u0, v0, u1, v1, u0, v1]), open, glow);
  }
  tri(a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, colour: string, look: Look) { this.quad(a, b, c, c, colour, look); }
  /** a printed face of w x h, facing +z before m */
  face(w: number, h: number, m: THREE.Matrix4, look: Look, colour = '#ffffff') {
    const p = [V(-w / 2, -h / 2, 0), V(w / 2, -h / 2, 0), V(w / 2, h / 2, 0), V(-w / 2, h / 2, 0)].map((q) => q.applyMatrix4(m));
    this.quad(p[0], p[1], p[2], p[3], colour, look);
  }
  private finish(g: THREE.BufferGeometry, n: number, colour: string, uv: Float32Array, open: number, glow: number) {
    const c = new THREE.Color(colour);
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).map((_, i) => (i % 3 === 0 ? c.r : i % 3 === 1 ? c.g : c.b)), 3));
    g.setAttribute('booth', new THREE.BufferAttribute(new Float32Array(n * 2).map((_, i) => (i % 2 ? glow : open)), 2));
    this.parts.push(g);
  }
}

/** the four corners of the canopy, turned a quarter each: side 0 is the front */
const side = (i: number) => new THREE.Matrix4().makeRotationY(i * 90 * DEG);

function canopy(k: Kit) {
  const s = CANOPY / 2, shade: Look = { open: 0 };
  for (let i = 0; i < 4; i++) {
    const m = side(i), at = (x: number, y: number, z: number) => V(x, y, z).applyMatrix4(m);
    // the roof: black, with a red band along the eave; its underside; the printed valance and its back
    const t = 0.16, y1 = EAVE + (PEAK - EAVE) * t, q = s * (1 - t), top = at(0, PEAK, 0);
    k.quad(at(s, EAVE, -s), at(-s, EAVE, -s), at(-q, y1, -q), at(q, y1, -q), RED);
    k.tri(at(q, y1, -q), at(-q, y1, -q), top, BLACK, {});
    k.tri(at(-s, EAVE - 0.004, -s), at(s, EAVE - 0.004, -s), at(0, PEAK - 0.012, 0), '#2c2e33', shade);
    k.quad(at(s, EAVE - DROP, -s), at(-s, EAVE - DROP, -s), at(-s, EAVE, -s), at(s, EAVE, -s), '#ffffff', { print: 'valance' });
    k.quad(at(-s, EAVE - DROP, -s + 0.006), at(s, EAVE - DROP, -s + 0.006), at(s, EAVE, -s + 0.006), at(-s, EAVE, -s + 0.006), '#7d1426', shade);
    // a leg with its foot and a sand bag, and the scissor truss under the eave
    const p = s - 0.05;
    k.box(0.04, EAVE + DIG, 0.04, STEEL, M(0, 0, 0).premultiply(new THREE.Matrix4().setPosition(at(p, (EAVE - DIG) / 2, -p))), { open: 0.5 });
    k.box(0.12, 0.02, 0.12, DARK, new THREE.Matrix4().setPosition(at(p, 0.02, -p)), { open: 0.5 });
    k.add(new THREE.SphereGeometry(0.13, 8, 5).scale(1.15, 0.5, 0.8), SAND, m.clone().multiply(M(p - 0.05, 0.05, -p + 0.1, 0, 0.6)), { open: 0.5 });
    for (const [a, b] of [[-p, 0], [0, p]]) for (const up of [0, 1]) {
      k.rod(at(a, EAVE - 0.05 - up * 0.3, -p), at(b, EAVE - 0.35 + up * 0.3, -p), 0.009, STEEL, shade, 4);
    }
  }
  // the lamp: an LED bar hung under the peak
  k.rod(V(0, PEAK - 0.02, 0), V(0, LAMP_Y, 0), 0.006, DARK, shade, 4);
  k.box(0.72, 0.035, 0.07, DARK, M(0, LAMP_Y + 0.02, 0), shade);
  k.box(0.68, 0.03, 0.05, '#ffd9a0', M(0, LAMP_Y - 0.008, 0), { open: 0, glow: 1 });
}
/** height of the lamp over the ground */
export const LAMP_Y = 2.3;

function table(k: Kit) {
  const { x, z, w, d, h } = TABLE, l = x - w / 2, r = x + w / 2, f = z - d / 2, b = z + d / 2, dry: Look = { open: DRY };
  k.box(w, 0.03, d, BLACK, M(x, h - 0.015, z), dry);
  // the cloth: printed in front, plain at the ends, a short drop behind over the legs
  const e = 0.012;
  k.quad(V(r + e, -DIG, f - e), V(l - e, -DIG, f - e), V(l - e, 0, f - e), V(r + e, 0, f - e), BLACK, { open: 0.5 });
  k.quad(V(r + e, 0, f - e), V(l - e, 0, f - e), V(l - e, h + 0.002, f - e), V(r + e, h + 0.002, f - e), '#ffffff', { print: 'table', open: 0.5 });
  for (const [px, s] of [[l - e, 1], [r + e, -1]]) {
    const p = [V(px, -DIG, f - e), V(px, -DIG, b), V(px, h + 0.002, b), V(px, h + 0.002, f - e)];
    if (s < 0) p.reverse();
    k.quad(p[0], p[1], p[2], p[3], BLACK, dry);
    k.quad(p[3], p[2], p[1], p[0], DARK, dry);
  }
  k.quad(V(l, h - 0.2, b + e), V(r, h - 0.2, b + e), V(r, h, b + e), V(l, h, b + e), BLACK, dry);
  for (const px of [l + 0.1, r - 0.1]) k.rod(V(px, -DIG, b - 0.08), V(px, h, b - 0.08), 0.014, STEEL, dry);
}

function onTheTable(k: Kit) {
  const y = TABLE.h + 0.001, z = TABLE.z, dry: Look = { open: DRY };
  // laptop, its screen to the visitors
  const lap = M(0.02, y, z + 0.06, 0, Math.PI + 0.12);
  k.box(0.33, 0.016, 0.23, '#8d9096', lap.clone().multiply(M(0, 0.008, 0)), dry);
  k.box(0.29, 0.002, 0.1, '#1d1e21', lap.clone().multiply(M(0, 0.0165, -0.03)), dry);
  const lid = lap.clone().multiply(M(0, 0.016, -0.115, -14 * DEG)).multiply(M(0, 0.108, 0));
  k.box(0.33, 0.215, 0.008, '#8d9096', lid, dry);
  k.face(0.312, 0.195, lid.clone().multiply(M(0, 0, 0.0045)), { print: 'screen', open: 0, glow: 0.32 });
  // helmet: shell, visor, chin bar
  const hel = M(0.62, y + 0.135, z + 0.02, 0, Math.PI - 0.35);
  k.add(new THREE.SphereGeometry(0.135, 20, 14).scale(0.92, 1, 1.08), RED, hel.clone(), dry);
  k.add(new THREE.SphereGeometry(0.1385, 18, 6, Math.PI * 0.12, Math.PI * 0.76, 1.22, 0.62).scale(0.92, 1, 1.08), '#0d0f12', hel.clone(), dry);
  for (const [phi, down] of [[0.5, 1.2], [1.5, 1.6]]) k.add(new THREE.SphereGeometry(0.1375, 6, 12, Math.PI * phi - 0.17, 0.34, 0.02, down).scale(0.92, 1, 1.08), WHITE, hel.clone(), dry);
  k.add(new THREE.CylinderGeometry(0.105, 0.112, 0.03, 18), BLACK, hel.clone().multiply(M(0, -0.12, 0)), dry);
  // flyers: a stack and three beside it, tops towards the staff
  const flat = (px: number, pz: number, turn: number, h: number) => M(px, y + h, pz, 0, Math.PI + turn).multiply(M(0, 0, 0, -Math.PI / 2));
  k.box(0.15, 0.03, 0.2, '#e7e4dc', M(-0.36, y + 0.015, z - 0.1, 0, 0.06), dry);
  k.face(0.15, 0.2, flat(-0.36, z - 0.1, 0.06, 0.0305), { print: 'flyer', open: DRY });
  [[-0.56, 0.32], [-0.66, 0.12], [-0.76, -0.14]].forEach(([px, a], i) => k.face(0.15, 0.2, flat(px, z - 0.12, a, 0.002 + i * 0.0015), { print: 'flyer', open: DRY }));
  // stickers
  const [u0, v0, u1, v1] = printUv('sticker');
  for (const [px, pz, a] of [[0.3, -0.24, 0.3], [0.39, -0.27, -0.5], [0.35, -0.16, 1.1], [0.27, -0.13, -0.2], [0.45, -0.18, 0.1]]) {
    const g = new THREE.CircleGeometry(0.036, 14).toNonIndexed(), uv = Array.from(g.getAttribute('uv').array);
    k.add(g, '#ffffff', flat(px, z + pz, a, 0.002 + Math.abs(a) * 0.001), dry);
    k.parts[k.parts.length - 1].setAttribute('uv', new THREE.Float32BufferAttribute(uv.map((t, i) => (i % 2 ? v0 + t * (v1 - v0) : u0 + t * (u1 - u0))), 2));
  }
}

function chairs(k: Kit) {
  const dry: Look = { open: DRY };
  for (const [x, turn] of [[-0.48, 0.14], [0.5, -0.2]]) {
    const c = M(x, 0, 0.28, 0, turn), at = (px: number, py: number, pz: number) => V(px, py, pz).applyMatrix4(c);
    k.box(0.4, 0.025, 0.38, DARK, c.clone().multiply(M(0, 0.45, 0)), dry);
    k.box(0.4, 0.2, 0.02, DARK, c.clone().multiply(M(0, 0.76, 0.225, 0.1)), dry);
    for (const s of [-0.2, 0.2]) {
      k.rod(at(s, -DIG / 2, -0.2), at(s, 0.88, 0.235), 0.011, STEEL, dry);
      k.rod(at(s * 0.9, -DIG / 2, 0.24), at(s * 0.9, 0.44, -0.12), 0.011, STEEL, dry);
    }
  }
}

function sign(k: Kit) {
  const { x, z, w, h } = SIGN, y0 = 0.09, at = M(x, 0, z, 0, Math.PI);
  k.box(w + 0.05, 0.1, 0.16, STEEL, at.clone().multiply(M(0, 0.03, 0)));
  k.box(0.5, 0.03, 0.42, STEEL, at.clone().multiply(M(0, -0.005, 0)));
  k.rod(V(x, y0, z + 0.03), V(x, y0 + h, z + 0.012), 0.01, STEEL);
  k.box(w + 0.01, 0.03, 0.022, STEEL, at.clone().multiply(M(0, y0 + h, 0)));
  k.face(w, h, at.clone().multiply(M(0, y0 + h / 2, 0.004)), { print: 'sign' });
  k.face(w, h, M(x, y0 + h / 2, z + 0.004), {}, '#b9b8b4');
}

/** the spare: a slick on a rim, leaning on the end of the table */
function spareWheel(k: Kit) {
  const R = 0.23, half = 0.095, m = M(TABLE.x - TABLE.w / 2 - 0.17, R - 0.012, TABLE.z - 0.1, 0, 0.12, -13 * DEG).multiply(M(0, 0, 0, 0, 0, Math.PI / 2)), look: Look = { open: 0.6 };
  const tyre = [[0.13, -half + 0.012], [0.15, -half], [0.2, -half - 0.004], [R - 0.008, -half + 0.016], [R, -half + 0.034], [R, half - 0.034], [R - 0.008, half - 0.016], [0.2, half + 0.004], [0.15, half], [0.13, half - 0.012]];
  k.add(new THREE.LatheGeometry(tyre.map(([r, y]) => new THREE.Vector2(r, y)), 28), RUBBER, m.clone(), look);
  const rim = [[0.122, half - 0.05], [0.126, half - 0.014], [0.133, half - 0.01], [0.133, -half + 0.01], [0.122, -half + 0.014]];
  k.add(new THREE.LatheGeometry(rim.map(([r, y]) => new THREE.Vector2(r, y)), 24), '#3a3c41', m.clone(), look);
  const y = half - 0.045;
  k.add(new THREE.CylinderGeometry(0.032, 0.036, 0.05, 12), '#5a5d63', m.clone().multiply(M(0, y, 0)), look);
  for (let i = 0; i < 5; i++) k.box(0.1, 0.018, 0.03, '#44474c', m.clone().multiply(M(0, y, 0, 0, (i * 72) * DEG)).multiply(M(0.078, 0, 0)), look);
  k.add(new THREE.CylinderGeometry(0.128, 0.128, 0.006, 24), '#0c0d0f', m.clone().multiply(M(0, y - 0.03, 0)), look);
}

export function boothGeometry(): THREE.BufferGeometry {
  const k = new Kit();
  canopy(k); table(k); onTheTable(k); chairs(k); sign(k); spareWheel(k);
  const g = mergeGeometries(k.parts)!;
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

const solid = (parts: THREE.BufferGeometry[]) => {
  const g = mergeGeometries(parts.map((p) => { const o = p.index ? p.toNonIndexed() : p; for (const a of Object.keys(o.attributes)) if (a !== 'position' && a !== 'normal') o.deleteAttribute(a); return o; }))!;
  g.computeBoundingSphere();
  return g;
};
const block = (w: number, h: number, d: number, x: number, y: number, z: number) => new THREE.BoxGeometry(w, h, d).translate(x, y, z);
const roof = () => new THREE.ConeGeometry((CANOPY / 2) * Math.SQRT2, PEAK - EAVE, 4).rotateY(Math.PI / 4).translate(0, (PEAK + EAVE) / 2, 0);
const legs = (t: number) => [-1, 1].flatMap((x) => [-1, 1].map((z) => block(t, EAVE + 0.3, t, x * (CANOPY / 2 - 0.05), (EAVE - 0.3) / 2, z * (CANOPY / 2 - 0.05))));
const furniture = () => [
  block(TABLE.w, TABLE.h + 0.3, TABLE.d, TABLE.x, (TABLE.h - 0.3) / 2, TABLE.z),
  block(SIGN.w, SIGN.h + 0.3, 0.08, SIGN.x, (SIGN.h - 0.1) / 2, SIGN.z),
];

const carAt = (up: number) => M(CAR.x, up, CAR.z, 0, -CAR.turn * DEG);

/**
 * What casts the shadow, a few hundred triangles. The car's part stays inside its bodywork, so it doesn't darken it.
 * `car`: the show car's ground over the booth's (null: no car).
 */
export function boothShadow(car: number | null): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [roof(), block(CANOPY, DROP, CANOPY, 0, EAVE - DROP / 2, 0), ...legs(0.05), ...furniture()];
  for (const x of [-0.48, 0.5]) parts.push(block(0.36, 0.02, 0.34, x, 0.44, 0.28), block(0.36, 0.18, 0.015, x, 0.76, 0.5));
  if (car !== null) {
    const wheel = (x: number, z: number) => new THREE.CylinderGeometry(0.17, 0.17, 0.15, 12).rotateZ(Math.PI / 2).translate(x, 0.2, z);
    const w = CAR.w / 2 - 0.12;
    parts.push(...[
      block(1.1, 0.1, 1.3, 0, 0.1, 0.3), block(0.36, 0.2, 2.2, 0, 0.2, -0.1), block(1.25, 0.04, 0.4, 0, 0.08, -1.25), block(0.9, 0.25, 0.3, 0, 0.88, 1.25),
      block(0.04, 0.75, 0.04, 0, 0.5, 1.15), wheel(-w, -0.78), wheel(w, -0.78), wheel(-w, 0.78), wheel(w, 0.78),
    ].map((g) => g.applyMatrix4(carAt(car))));
  }
  return solid(parts);
}

/** what the player, the camera and the cars bump into; `carY`: the show car's ground over the booth's */
export function boothSolids(car: number | null): THREE.BufferGeometry {
  const parts = [roof(), ...legs(0.1), ...furniture(), block(0.42, 1.1, 0.5, -0.48, 0.35, 0.28), block(0.42, 1.1, 0.5, 0.5, 0.35, 0.28),
    block(0.3, 0.7, 0.5, TABLE.x - TABLE.w / 2 - 0.17, 0.12, TABLE.z - 0.1)];
  if (car !== null) {
    const m = carAt(car);
    parts.push(block(CAR.w, 0.9, CAR.l, 0, 0.15, 0).applyMatrix4(m), block(0.9, 0.6, 1.1, 0, 0.85, 0.75).applyMatrix4(m));
  }
  return solid(parts);
}
