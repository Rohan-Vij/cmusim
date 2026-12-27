import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { finalizeMaterial } from '../render/materials';
import type { Course, CourseClosure } from './core';

/**
 * Raceday course furniture (data/race/RESEARCH.md), placed from course.json (sections, `lanes`, `chute`, `marks`,
 * `closures`, all m along the course):
 *  - hay bales: plain straw small squares laid long side along the curb, two high in running bond, a wall on both
 *    curbs through the Chute and up Frew St past the crosswalk (outside from 68 m before the apex, inside from 28 m)
 *  - yellow flex posts at the edge of Frew St's south-side bike lane: a near-continuous picket at the Chute exit
 *    by Scaife, then spaced posts to the finish
 *  - the tall black chain-link fence with dark privacy screening along the south side of Hills 4 and 5
 *  - crowd-control stanchions with rope: both sides of Hill 2 from the 1-2 transition to the end of the lanes, 3 ft
 *    outside the outer lanes; the north curb of Hill 5 for the last 200 ft; both curbs at the finish (chain)
 *  - the white gazebo with its green roof on the lawn inside the Chute
 *  - two Jumbotrons on trailers: the top of the hill by the Hall of the Arts and the Chute
 *  - white pop-up tents: staging at the Highmark corner by the start, the row on Frew St's north side by the finish
 *    (the BAA tent's red banner)
 *  - Type III "ROAD CLOSED" barricades across every closed side street (course.json `closures`) and the Scaife
 *    driveway
 *  - the fire plug in the grass before Porter Hall's Window 7 (Window n = chute.window1 + 3.6 (n - 1))
 *
 * Materials: the landscape's shared vertex-colour 'hard' program for everything (merged per 128 m cell, bales and
 * posts instanced per cell), and one canvas-textured material for the barricade rails and the ROAD CLOSED sign
 * face (the lettering is a canvas font, real glyphs; the same program the old banners used).
 */

type Ground = (x: number, y: number) => number;
type Item = { m: THREE.Matrix4; c: THREE.Color };

const CELL = 128;
const C = (hex: string) => new THREE.Color(hex);
const WHITE = C('#f2f1ec');
const STRAW = C('#d2ad5c');
const FLEX = C('#f2c418');
const REFLECT = C('#f4f4f0');
const BLACK = C('#1d1f22');
const SCREEN = C('#232a26');
const STEEL = C('#7d848c');
const DARK = C('#2b2e33');
const ROOF_GREEN = C('#3f6b4a');
const ROPE = C('#b3202e');
const CHAIN = C('#9aa0a6');
const RED = C('#c41230');
const TIRE = C('#18191b');
const HYDRANT = C('#e3b51c');

const UP = new THREE.Vector3(0, 1, 0);

/** three.js matrix: at local (x, y) with ground + dz, the object's +X along compass-local direction (tx, ty) */
function pose(g: Ground, x: number, y: number, tx: number, ty: number, dz = 0, sx = 1, sy = 1, sz = 1): THREE.Matrix4 {
  return new THREE.Matrix4().compose(new THREE.Vector3(x, g(x, y) + dz, -y), new THREE.Quaternion().setFromAxisAngle(UP, Math.atan2(ty, tx)), new THREE.Vector3(sx, sy, sz));
}

/** a non-indexed geometry with one vertex colour, no uv */
function tint(geo: THREE.BufferGeometry, c: THREE.Color): THREE.BufferGeometry {
  const g = geo.index ? geo.toNonIndexed() : geo;
  g.deleteAttribute('uv');
  const n = g.getAttribute('position').count;
  const col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) col.set([c.r, c.g, c.b], i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}
const box = (w: number, h: number, d: number, c: THREE.Color, x = 0, y = h / 2, z = 0) => tint(new THREE.BoxGeometry(w, h, d).translate(x, y, z), c);
const cyl = (r0: number, r1: number, h: number, seg: number, c: THREE.Color, x = 0, y = h / 2, z = 0) => tint(new THREE.CylinderGeometry(r0, r1, h, seg, 1, false).translate(x, y, z), c);
const merge = (gs: THREE.BufferGeometry[]) => mergeGeometries(gs)!;

/** Geometry merged per CELL m cell, one mesh each. */
class Buckets {
  readonly cells = new Map<string, THREE.BufferGeometry[]>();
  /** a copy of geo moved by m, in the cell of m's position */
  add(geo: THREE.BufferGeometry, m: THREE.Matrix4) {
    const p = new THREE.Vector3().setFromMatrixPosition(m);
    this.put(geo.clone().applyMatrix4(m), p.x, -p.z);
  }
  /** geo (already in place) in the cell of local (x, y) */
  put(geo: THREE.BufferGeometry, x: number, y: number) {
    const k = `${Math.floor(x / CELL)},${Math.floor(y / CELL)}`;
    let list = this.cells.get(k);
    if (!list) this.cells.set(k, (list = []));
    list.push(geo);
  }
  meshes(name: string, mat: THREE.Material, cast: boolean): THREE.Mesh[] {
    const out: THREE.Mesh[] = [];
    for (const [k, list] of this.cells) {
      const m = new THREE.Mesh(merge(list), mat);
      m.name = `${name}:${k}`;
      m.castShadow = cast;
      m.receiveShadow = true;
      m.userData.collider = false;
      if (cast) m.userData.shadowMaxDist = 150;
      m.geometry.computeBoundingSphere();
      out.push(m);
    }
    return out;
  }
}

/** Instances bucketed per CELL m cell (one InstancedMesh each, tight bounds). */
function instanced(name: string, geo: THREE.BufferGeometry, mat: THREE.Material, items: Item[], cast: boolean, shadowDist = 80): THREE.Object3D[] {
  const cells = new Map<string, Item[]>();
  const p = new THREE.Vector3();
  for (const it of items) {
    p.setFromMatrixPosition(it.m);
    const k = `${Math.floor(p.x / CELL)},${Math.floor(-p.z / CELL)}`;
    let list = cells.get(k);
    if (!list) cells.set(k, (list = []));
    list.push(it);
  }
  const out: THREE.Object3D[] = [];
  for (const [k, list] of cells) {
    const inst = new THREE.InstancedMesh(geo, mat, list.length);
    inst.name = `${name}:${k}`;
    list.forEach((it, i) => { inst.setMatrixAt(i, it.m); inst.setColorAt(i, it.c); });
    inst.instanceMatrix.needsUpdate = true;
    inst.instanceColor!.needsUpdate = true;
    inst.computeBoundingBox();
    inst.computeBoundingSphere();
    inst.castShadow = cast;
    inst.receiveShadow = true;
    inst.userData.collider = false;
    if (cast) {
      inst.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
      inst.userData.shadowMaxDist = shadowDist;
    }
    out.push(inst);
  }
  return out;
}

/** deterministic 0..1 noise */
const hash = (k: number) => { const s = Math.sin(k * 12.9898 + 78.233) * 43758.5453; return s - Math.floor(s); };

// ------------------------------------------------------------------------------------------ the sign texture
/**
 * One small canvas: row 0 the Type III rail (orange and white 45° stripes, 4 m of rail across the width), below it
 * the R11-2 ROAD CLOSED sign (black on white, 48 x 30 in). The lettering is the canvas's font renderer: real glyphs.
 */
const RAIL_V = [0.875, 1.0];
const RAIL_M = 4.0;
const SIGN_UV = { u0: 0, u1: 0.4, v0: 0.375, v1: 0.875 };
function signTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 512;
  const x = c.getContext('2d')!;
  // rail: stripes 6 in wide at 45° (4 m = 1024 px; a 0.25 m rail = 64 px)
  x.fillStyle = '#f4f4f0';
  x.fillRect(0, 0, 1024, 64);
  x.fillStyle = '#f0651f';
  const st = (0.1524 / RAIL_M) * 1024 * Math.SQRT2;
  for (let i = -4; i < 1024 / st + 4; i += 2) {
    x.beginPath();
    x.moveTo(i * st, 64); x.lineTo((i + 1) * st, 64); x.lineTo((i + 1) * st + 64, 0); x.lineTo(i * st + 64, 0);
    x.closePath(); x.fill();
  }
  // ROAD CLOSED: 410 x 256 px
  const S = { x: 0, y: 64, w: 410, h: 256 };
  x.fillStyle = '#111';
  x.fillRect(S.x, S.y, S.w, S.h);
  x.fillStyle = '#f7f7f2';
  x.fillRect(S.x + 6, S.y + 6, S.w - 12, S.h - 12);
  x.fillStyle = '#111';
  x.fillRect(S.x + 14, S.y + 14, S.w - 28, S.h - 28);
  x.fillStyle = '#f7f7f2';
  x.fillRect(S.x + 20, S.y + 20, S.w - 40, S.h - 40);
  x.fillStyle = '#111';
  x.textAlign = 'center';
  x.textBaseline = 'middle';
  x.font = 'bold 92px "Highway Gothic", "Roboto Condensed", "Arial Narrow", Arial, sans-serif';
  x.fillText('ROAD', S.x + S.w / 2, S.y + 82, S.w - 60);
  x.fillText('CLOSED', S.x + S.w / 2, S.y + 178, S.w - 60);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  t.flipY = true;
  return t;
}

/** a vertical textured quad (both faces) from local a to b, bottom h0 .. top h1 over ground at each end */
function texQuad(g: Ground, a: [number, number], b: [number, number], h0: number, h1: number, u: [number, number], v: [number, number], out: { pos: number[]; uv: number[]; nrm: number[] }, base?: number) {
  const ga = base ?? g(a[0], a[1]), gb = base ?? g(b[0], b[1]);
  const A0 = [a[0], ga + h0, -a[1]], B0 = [b[0], gb + h0, -b[1]], B1 = [b[0], gb + h1, -b[1]], A1 = [a[0], ga + h1, -a[1]];
  const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1;
  // normal of the front face: right of a->b in local (dy, -dx), three.js (dy, 0, dx)
  const n = [dy / L, 0, dx / L];
  const face = (P: number[][], uvs: number[][], nn: number[]) => {
    for (const i of [0, 1, 2, 0, 2, 3]) { out.pos.push(...P[i]); out.uv.push(...uvs[i]); out.nrm.push(...nn); }
  };
  const uvF = [[u[0], v[0]], [u[1], v[0]], [u[1], v[1]], [u[0], v[1]]];
  // front: A0 B0 B1 A1 counter-clockwise seen from the normal's side
  const front = [A0, B0, B1, A1];
  const cross = (() => { const e1 = [B0[0] - A0[0], B0[1] - A0[1], B0[2] - A0[2]], e2 = [B1[0] - A0[0], B1[1] - A0[1], B1[2] - A0[2]]; return [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]; })();
  const ccw = cross[0] * n[0] + cross[2] * n[2] > 0;
  face(ccw ? front : [A0, A1, B1, B0], ccw ? uvF : [uvF[0], uvF[3], uvF[2], uvF[1]], n);
  // back: mirrored so it reads the same way from behind
  const back = [B0, A0, A1, B1];
  face(ccw ? back : [B0, B1, A1, A0], ccw ? uvF : [uvF[0], uvF[3], uvF[2], uvF[1]], [-n[0], 0, -n[2]]);
}

// ------------------------------------------------------------------------------------------ props
/** small square bale: 0.95 x 0.36 x 0.46 m, two twine bands (length along +X) */
function baleGeometry(): THREE.BufferGeometry {
  return merge([
    box(0.95, 0.36, 0.46, WHITE),
    box(0.025, 0.364, 0.464, C('#d8cdb0'), -0.24),
    box(0.025, 0.364, 0.464, C('#d8cdb0'), 0.24),
  ]);
}

/** a tube of `seg` sides from y0 up, banded: [height, colour] pieces in order (open bottom, capped top) */
function bandedTube(r: number, seg: number, y0: number, bands: [number, THREE.Color][]): THREE.BufferGeometry {
  const gs: THREE.BufferGeometry[] = [];
  let y = y0;
  bands.forEach(([h, c], i) => {
    gs.push(tint(new THREE.CylinderGeometry(r, r, h, seg, 1, true).translate(0, y + h / 2, 0), c));
    if (i === bands.length - 1) gs.push(tint(new THREE.CircleGeometry(r, seg).rotateX(-Math.PI / 2).translate(0, y + h, 0), c));
    y += h;
  });
  return merge(gs);
}

/** flex post: 0.9 m yellow tube with two white reflective bands on a black base */
function flexGeometry(): THREE.BufferGeometry {
  return merge([
    tint(new THREE.CylinderGeometry(0.09, 0.11, 0.04, 5, 1, true).translate(0, 0.02, 0), BLACK),
    bandedTube(0.04, 5, 0.03, [[0.62, FLEX], [0.07, REFLECT], [0.06, FLEX], [0.07, REFLECT], [0.05, FLEX]]),
  ]);
}

/** stanchion: white post on a weighted base */
function stanchionGeometry(): THREE.BufferGeometry {
  return merge([
    tint(new THREE.CylinderGeometry(0.15, 0.17, 0.05, 6, 1, true).translate(0, 0.025, 0), WHITE),
    tint(new THREE.CircleGeometry(0.15, 6).rotateX(-Math.PI / 2).translate(0, 0.05, 0), WHITE),
    bandedTube(0.025, 4, 0.05, [[0.95, WHITE]]),
  ]);
}

/** The gazebo: an octagonal open pavilion, white posts and rails, green roof with a finial (centre at 0). */
function gazebo(r = 3.1): THREE.BufferGeometry {
  const gs: THREE.BufferGeometry[] = [];
  const n = 8;
  const floorH = 0.35;
  gs.push(tint(new THREE.CylinderGeometry(r + 0.25, r + 0.35, floorH, n).translate(0, floorH / 2, 0).rotateY(Math.PI / n), C('#c9c3b8')));
  // two steps on the +X side
  gs.push(box(0.9, 0.12, 1.6, C('#c9c3b8'), r + 0.65, 0.06));
  gs.push(box(0.45, 0.24, 1.6, C('#c9c3b8'), r + 0.42, 0.12));
  const postH = 2.55;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2, b = ((i + 1) / n) * Math.PI * 2;
    const px = Math.cos(a) * r, pz = Math.sin(a) * r;
    gs.push(box(0.16, postH, 0.16, WHITE, px, floorH + postH / 2, pz));
    const qx = Math.cos(b) * r, qz = Math.sin(b) * r;
    const mx = (px + qx) / 2, mz = (pz + qz) / 2, len = Math.hypot(qx - px, qz - pz);
    const yaw = -Math.atan2(qz - pz, qx - px);
    const beam = (h: number, y: number, t = 0.1) => gs.push(box(len, h, t, WHITE).rotateY(yaw).translate(mx, y, mz));
    beam(0.28, floorH + postH - 0.14, 0.14); // ring beam / fascia
    if (i !== 0) {
      beam(0.07, floorH + 0.9, 0.08); // top rail (open on the step side)
      beam(0.06, floorH + 0.12, 0.08);
      for (let k = 1; k < 6; k++) {
        const t = k / 6;
        gs.push(box(0.04, 0.72, 0.04, WHITE, px + (qx - px) * t, floorH + 0.5, pz + (qz - pz) * t));
      }
    }
  }
  // roof: an eight-sided cone, overhanging, a white collar and a finial
  const roofBase = floorH + postH;
  gs.push(tint(new THREE.ConeGeometry(r + 0.6, 1.7, n, 1, true).rotateY(Math.PI / n).translate(0, roofBase + 0.85, 0), ROOF_GREEN));
  gs.push(tint(new THREE.CylinderGeometry(r + 0.6, r + 0.6, 0.02, n).rotateY(Math.PI / n).translate(0, roofBase, 0), WHITE));
  gs.push(cyl(0.05, 0.12, 0.55, 6, WHITE, 0, roofBase + 1.75));
  return merge(gs);
}

/** Jumbotron on a trailer, screen facing +X (its long side along Z). */
function jumbotron(): THREE.BufferGeometry {
  const gs: THREE.BufferGeometry[] = [];
  const W = 5.4, H = 3.0, bottom = 2.6;
  gs.push(box(1.4, 0.75, 6.0, C('#d9d9d4'), 0, 0.85)); // trailer body
  gs.push(box(0.3, 0.1, 1.6, STEEL, 0, 0.55, 3.6)); // tongue
  for (const z of [-0.6, 0.6]) for (const x of [-0.75, 0.75]) gs.push(tint(new THREE.CylinderGeometry(0.36, 0.36, 0.22, 10).rotateX(Math.PI / 2).rotateY(Math.PI / 2).translate(x, 0.36, z), TIRE));
  for (const z of [-2.6, 2.6]) for (const x of [-0.55, 0.55]) gs.push(box(0.12, 0.5, 0.12, STEEL, x, 0.25, z)); // outrigger jacks
  gs.push(box(0.35, bottom + 0.3, 0.35, DARK, -0.2, (bottom + 0.3) / 2, 0)); // mast
  gs.push(box(0.35, H + 0.36, W + 0.36, DARK, -0.15, bottom + H / 2, 0)); // cabinet
  gs.push(box(0.04, H, W, C('#0c1016'), 0.05, bottom + H / 2, 0)); // the dark screen face
  gs.push(box(0.6, 0.5, 0.8, STEEL, 0.1, 1.48, -2.3)); // generator
  return merge(gs);
}

/** pop-up canopy tent, 3 x 3 m (a red valance when `banner`). */
function tent(banner = false): THREE.BufferGeometry {
  const gs: THREE.BufferGeometry[] = [];
  const s = 3.0, eave = 2.15;
  for (const x of [-1, 1]) for (const z of [-1, 1]) gs.push(box(0.04, eave, 0.04, C('#b9bcc0'), (x * s) / 2, eave / 2, (z * s) / 2));
  gs.push(tint(new THREE.ConeGeometry(s / Math.SQRT2 + 0.02, 0.75, 4, 1, true).rotateY(Math.PI / 4).translate(0, eave + 0.375, 0), WHITE));
  const val = banner ? RED : WHITE;
  for (const [w, d, x, z] of [[s, 0.02, 0, s / 2], [s, 0.02, 0, -s / 2], [0.02, s, s / 2, 0], [0.02, s, -s / 2, 0]] as const) gs.push(box(w, 0.25, d, val, x, eave - 0.1, z));
  // a table under it
  gs.push(box(1.8, 0.04, 0.75, WHITE, 0, 0.72, 0.6));
  for (const x of [-0.82, 0.82]) for (const z of [0.28, 0.92]) gs.push(box(0.03, 0.7, 0.03, C('#7e8388'), x, 0.35, z));
  return merge(gs);
}

/** the Type III frame (two A-frame legs, along X = the barricade's length), without the textured rails */
function typeIIIFrame(len: number): THREE.BufferGeometry {
  const gs: THREE.BufferGeometry[] = [];
  for (const x of [-len / 2 + 0.15, len / 2 - 0.15]) {
    for (const z of [-0.32, 0.32]) gs.push(box(0.05, 1.55, 0.05, WHITE).rotateX(z > 0 ? -0.2 : 0.2).translate(x, 0, z * 0.25));
    gs.push(box(0.06, 0.05, 0.7, WHITE, x, 0.08));
  }
  // sign post up the middle
  gs.push(box(0.05, 2.1, 0.05, WHITE, 0, 1.05, 0.05));
  return merge(gs);
}

/** fire hydrant */
function hydrant(): THREE.BufferGeometry {
  return merge([
    cyl(0.16, 0.18, 0.08, 10, HYDRANT),
    cyl(0.11, 0.12, 0.55, 10, HYDRANT, 0, 0.35),
    cyl(0.14, 0.14, 0.05, 10, HYDRANT, 0, 0.64),
    cyl(0.05, 0.11, 0.14, 10, C('#9aa2a6'), 0, 0.73),
    tint(new THREE.CylinderGeometry(0.045, 0.045, 0.3, 8).rotateZ(Math.PI / 2).translate(0, 0.45, 0), C('#9aa2a6')),
    tint(new THREE.CylinderGeometry(0.06, 0.06, 0.12, 8).rotateX(Math.PI / 2).translate(0, 0.45, 0.12), C('#9aa2a6')),
  ]);
}

// ------------------------------------------------------------------------------------------ build
export interface CourseDressing {
  group: THREE.Group;
  /** the Type III barricades, in `group` */
  barricades: THREE.Group;
  /** what it costs: meshes (draws when all in view) and triangles */
  stats: { meshes: number; triangles: number; bales: number; flexPosts: number; stanchions: number };
  dispose(): void;
}

export function buildDressing(course: Course, ground: Ground, hard: THREE.Material): CourseDressing {
  const group = new THREE.Group();
  group.name = 'race:dressing';
  const solid = new Buckets();
  const at = (s: number, lat: number) => {
    const p = course.sample(s);
    return { x: p.x - p.ty * lat, y: p.y + p.tx * lat, tx: p.tx, ty: p.ty, w: p.w, z: p.z };
  };
  const half = (s: number) => course.sample(s).w / 2;
  const { apex } = course.data.chute;
  const marks = course.data.marks ?? {};
  const L = course.data.lanes;
  const sec = (id: string) => course.data.sections.find((x) => x.id === id);

  // ---- hay bales: both curbs of the Chute and up Frew St, two high in running bond
  const bales: Item[] = [];
  const baleEnd = (marks.frewCrosswalk ?? apex + 53) + 9;
  const baleWall = (side: 1 | -1, s0: number, s1: number) => {
    const LEN = 0.97;
    for (let layer = 0; layer < 2; layer++) {
      let k = 0;
      for (let s = s0 + layer * LEN * 0.5; s <= s1; s += LEN, k++) {
        const j = hash(s * 7.1 + layer * 3.3 + side);
        const lat = side * (half(s) + 0.42 + (j - 0.5) * 0.06);
        const p = at(s, lat);
        const yaw = (hash(s * 3.7 + layer) - 0.5) * 0.06;
        const tx = p.tx * Math.cos(yaw) - p.ty * Math.sin(yaw), ty = p.tx * Math.sin(yaw) + p.ty * Math.cos(yaw);
        bales.push({ m: pose(ground, p.x, p.y, tx, ty, layer * 0.36 - 0.01), c: STRAW.clone().offsetHSL((j - 0.5) * 0.02, (hash(k + side * 91) - 0.5) * 0.1, (j - 0.5) * 0.08) });
      }
    }
  };
  // (course.json `bales`: the runs, with the outside wall open at the Schenley Bridge; else one run a side)
  const runs = course.data.bales ?? { left: [[apex - 68, baleEnd]], right: [[apex - 28, baleEnd]] };
  for (const [a, b] of runs.left) baleWall(1, a, b); // outside
  for (const [a, b] of runs.right) baleWall(-1, a, b); // inside
  // (no shadows: an instanced caster would need a depth program of its own)
  for (const o of instanced('race:bales', baleGeometry(), hard, bales, false)) group.add(o);

  // ---- yellow flex posts at the bike-lane edge on Frew St's south side (right going east), on the asphalt
  const posts: Item[] = [];
  const scaife = marks.scaifeDriveway ?? apex + 124;
  const postLat = (s: number) => -(half(s) - 0.8);
  for (let s = baleEnd + 2; s < course.finish + 12; ) {
    const p = at(s, postLat(s));
    posts.push({ m: pose(ground, p.x, p.y, p.tx, p.ty), c: WHITE });
    s += s < scaife + 6 ? 1.2 : 6.1;
  }
  for (const o of instanced('race:flexposts', flexGeometry(), hard, posts, false)) group.add(o);

  // ---- the screened fence along the south side of Hills 4 and 5
  const h4 = sec('hill4'), h5 = sec('hill5');
  if (h4 && h5) {
    const fenceLat = (s: number) => -(half(s) + 3.4);
    const FH = 2.1;
    const s0 = h4.from - 14, s1 = course.finish + 6;
    let prev: { x: number; y: number; g: number } | null = null;
    for (let s = s0; s <= s1 + 1e-6; s += 3.0) {
      const p = at(s, fenceLat(s));
      const g = ground(p.x, p.y);
      solid.add(box(0.06, FH + 0.05, 0.06, BLACK), pose(ground, p.x, p.y, p.tx, p.ty));
      if (prev) {
        // the screen: a dark panel between the posts, both faces; the top rail over it
        const A = [prev.x, prev.g, -prev.y], B = [p.x, g, -p.y];
        const quad = [[A[0], A[1] + 0.08, A[2]], [B[0], B[1] + 0.08, B[2]], [B[0], B[1] + FH - 0.05, B[2]], [A[0], A[1] + FH - 0.05, A[2]]];
        const dx = B[0] - A[0], dz = B[2] - A[2], l = Math.hypot(dx, dz) || 1;
        const pos: number[] = [], nrm: number[] = [];
        for (const [ord, sgn] of [[[0, 1, 2, 0, 2, 3], 1], [[0, 2, 1, 0, 3, 2], -1]] as const) {
          for (const i of ord) { pos.push(...quad[i]); nrm.push((sgn * -dz) / l, 0, (sgn * dx) / l); }
        }
        const sg = new THREE.BufferGeometry();
        sg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        sg.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
        solid.put(tint(sg, SCREEN), (prev.x + p.x) / 2, (prev.y + p.y) / 2);
        const mx = (A[0] + B[0]) / 2, mz = (A[2] + B[2]) / 2;
        solid.add(box(l, 0.045, 0.045, BLACK).rotateY(-Math.atan2(dz, dx)), new THREE.Matrix4().makeTranslation(mx, (A[1] + B[1]) / 2 + FH, mz));
      }
      prev = { x: p.x, y: p.y, g };
    }
  }

  // ---- crowd-control stanchions with rope (Hill 2) or chain (the finish)
  const stanchions: Item[] = [];
  const rope = (pts: { x: number; y: number }[], colour: THREE.Color) => {
    const gs: THREE.BufferGeometry[] = [];
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i];
      const ga = ground(a.x, a.y) + 0.92, gb = ground(b.x, b.y) + 0.92;
      // three pieces sagging 8 cm in the middle
      const P = (t: number) => new THREE.Vector3(a.x + (b.x - a.x) * t, ga + (gb - ga) * t - 0.08 * 4 * t * (1 - t), -(a.y + (b.y - a.y) * t));
      for (let k = 0; k < 3; k++) {
        const u = P(k / 3), v = P((k + 1) / 3);
        const len = u.distanceTo(v);
        const g = tint(new THREE.BoxGeometry(len, 0.022, 0.022), colour);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), v.clone().sub(u).normalize());
        gs.push(g.applyMatrix4(new THREE.Matrix4().compose(u.clone().add(v).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1))));
      }
    }
    if (gs.length) solid.put(merge(gs), (pts[0].x + pts[pts.length - 1].x) / 2, (pts[0].y + pts[pts.length - 1].y) / 2);
  };
  const stanchionRun = (s0: number, s1: number, lat: (s: number) => number, colour: THREE.Color, spacing = 2.4) => {
    const pts: { x: number; y: number }[] = [];
    for (let s = s0; s <= s1 + 1e-6; s += spacing) {
      const p = at(s, lat(s));
      stanchions.push({ m: pose(ground, p.x, p.y, p.tx, p.ty), c: WHITE });
      pts.push(p);
      // one rope segment per ~12 posts merged together (keeps the pieces in their cells)
      if (pts.length >= 12) { rope(pts.splice(0, pts.length - 1), colour); }
    }
    rope(pts, colour);
  };
  const t12 = course.data.transitions?.find((t) => t.id === 't12');
  if (L && t12) {
    const right = (s: number) => course.laneLat(0, s, true)! - 0.91;
    const left = (s: number) => course.laneLat(3, s, true)! + 0.91;
    stanchionRun(t12.from, L.end, right, ROPE);
    stanchionRun(t12.from, L.end, left, ROPE);
  }
  stanchionRun(course.finish - 61, course.finish + 8, (s) => half(s) + 0.25, CHAIN);
  stanchionRun(course.finish - 25, course.finish + 8, (s) => -(half(s) + 0.4), CHAIN);
  for (const o of instanced('race:stanchions', stanchionGeometry(), hard, stanchions, false)) group.add(o);

  // ---- the gazebo, on the lawn inside the Chute (right of the turn), its steps toward the corner
  {
    const p = at(apex + 4, -(half(apex + 4) + 13));
    const c = course.sample(apex);
    solid.add(gazebo(), pose(ground, p.x, p.y, -(c.x - p.x), -(c.y - p.y), -0.05));
  }

  // ---- Jumbotrons: the top of the hill (west side, by the Hall of the Arts) and the Chute (outside, facing the
  // crowd on the Flagstaff Hill lawn)
  const jumbo = jumbotron();
  {
    const s = (marks.techFrew ?? course.start + 136) - 10;
    const p = at(s, -(half(s) + 7.5));
    // screen (+X) faces across the road (left normal), toward the crowd at the top of the hill
    solid.add(jumbo, pose(ground, p.x, p.y, -p.ty, p.tx));
  }
  {
    const s = apex - 30;
    const p = at(s, half(s) + 9);
    solid.add(jumbo, pose(ground, p.x, p.y, p.ty, -p.tx));
  }

  // ---- tents: staging at the Highmark corner (east side by the start), the row by the finish (north side)
  {
    const tA = tent(), tB = tent(true);
    for (const [s, lat] of [[course.start - 2, 1], [course.start + 2, 1], [course.start + 6, 1]] as const) {
      const p = at(s, lat * (half(s) + 4.2));
      solid.add(tA, pose(ground, p.x, p.y, p.tx, p.ty));
    }
    let i = 0;
    for (let s = course.finish - 42; s <= course.finish - 9; s += 3.3, i++) {
      const p = at(s, half(s) + 4.6);
      solid.add(i === 3 ? tB : tA, pose(ground, p.x, p.y, p.tx, p.ty));
    }
  }

  // ---- the fire plug in the grass before Window 7 (Porter Hall)
  const { window1, windowPitch } = course.data.chute;
  if (window1 != null) {
    const s = window1 + (windowPitch ?? 3.6) * 6 - 1.6;
    const p = at(s, half(s) + 3.2);
    solid.add(hydrant(), pose(ground, p.x, p.y, p.tx, p.ty));
  }

  // ---- Type III barricades (frames solid; rails and ROAD CLOSED signs textured)
  const tex = { pos: [] as number[], uv: [] as number[], nrm: [] as number[] };
  const closures: CourseClosure[] = [...(course.data.closures ?? [])];
  if (marks.scaifeDriveway != null) {
    const s = marks.scaifeDriveway;
    const p = at(s, half(s) + 2.6);
    closures.push({ x: p.x, y: p.y, heading: (Math.atan2(-p.ty, p.tx) * 180) / Math.PI, width: 5.5, s, note: 'Scaife driveway' });
  }
  // (a group of their own: the street race runs down some of the streets they close)
  const barricades = new THREE.Group(), frames = new Buckets();
  barricades.name = 'race:barricades';
  group.add(barricades);
  for (const cl of closures) {
    // the barricade runs across the side street: perpendicular to its heading
    const h = (cl.heading * Math.PI) / 180;
    const fx = Math.sin(h), fy = Math.cos(h); // along the side street
    const ax = fy, ay = -fx; // across it
    const n = Math.max(1, Math.round(cl.width / 2.6));
    const len = Math.min(2.4, cl.width / n - 0.2);
    for (let i = 0; i < n; i++) {
      const o = (i + 0.5) * (cl.width / n) - cl.width / 2;
      const cx = cl.x + ax * o, cy = cl.y + ay * o;
      const g0 = ground(cx, cy);
      frames.add(typeIIIFrame(len), pose(ground, cx, cy, ax, ay));
      const A: [number, number] = [cx - (ax * len) / 2, cy - (ay * len) / 2], B: [number, number] = [cx + (ax * len) / 2, cy + (ay * len) / 2];
      for (const y of [0.42, 0.85, 1.28]) texQuad(ground, A, B, y, y + 0.2, [0, len / RAIL_M], [RAIL_V[0], RAIL_V[1]], tex, g0);
      if (i === Math.floor((n - 1) / 2)) {
        const sw = 1.22, sh = 0.76;
        const SA: [number, number] = [cx - (ax * sw) / 2, cy - (ay * sw) / 2], SB: [number, number] = [cx + (ax * sw) / 2, cy + (ay * sw) / 2];
        texQuad(ground, SA, SB, 1.55, 1.55 + sh, [SIGN_UV.u0, SIGN_UV.u1], [SIGN_UV.v0, SIGN_UV.v1], tex, g0);
      }
    }
  }
  const signTex = signTexture();
  const signMat = finalizeMaterial(new THREE.MeshStandardMaterial({ map: signTex, roughness: 0.7 }), 'hard');
  if (tex.pos.length) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(tex.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(tex.nrm, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(tex.uv, 2));
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, signMat);
    m.name = 'race:barricade-faces';
    m.castShadow = true;
    m.receiveShadow = true;
    m.userData.shadowMaxDist = 100;
    m.customDepthMaterial = plainDepth();
    m.userData.collider = false;
    barricades.add(m);
  }

  for (const m of frames.meshes('race:barricades', hard, true)) barricades.add(m);
  for (const m of solid.meshes('race:furniture', hard, true)) group.add(m);

  let meshes = 0, triangles = 0;
  group.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const t = (m.geometry.index ? m.geometry.index.count : m.geometry.getAttribute('position').count) / 3;
    meshes++;
    triangles += t * ((o as THREE.InstancedMesh).isInstancedMesh ? (o as THREE.InstancedMesh).count : 1);
  });
  const stats = { meshes, triangles: Math.round(triangles), bales: bales.length, flexPosts: posts.length, stanchions: stanchions.length };
  group.userData.stats = stats;
  return {
    group,
    barricades,
    stats,
    dispose() {
      signTex.dispose();
      signMat.dispose();
    },
  };
}

/**
 * Shadow depth for an opaque textured caster without the texture: three copies `material.map` onto whatever depth
 * material renders a caster, which makes a `uv` depth program that nothing else uses. This one ignores the map, so
 * the plain depth program every untextured caster already uses draws it.
 */
function plainDepth(): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial();
  Object.defineProperty(m, 'map', { get: () => null, set: () => { /* opaque: the colour never matters to depth */ } });
  return m;
}
