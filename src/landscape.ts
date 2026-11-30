import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Landscape, Tree, XY } from './data';
import type { Terrain } from './terrain';

// Everything here is built in three.js coords: X = east, Y = up, Z = -north.

const LINE_STYLE: Record<string, { colour: string; minW?: number; sink: number }> = {
  hedge: { colour: '#4f7a37', sink: 0.1 },
  wall: { colour: '#b9ae9c', sink: 0.6 },
  seat_wall: { colour: '#c9c2b5', sink: 0.3 },
  retaining_wall: { colour: '#b5ad9f', sink: 1.5 },
  fence: { colour: '#3c3f42', sink: 0.1, minW: 0.05 },
  railing: { colour: '#45484c', sink: 0.1, minW: 0.05 },
  curb: { colour: '#c4c0b8', sink: 0.2 },
  planter_edge: { colour: '#bdb5a6', sink: 0.2 },
};
const STEP_COLOURS: Record<string, string> = { concrete: '#c8c4bb', stone: '#b9b0a0', brick: '#a46552' };

export interface LandscapeMeshes {
  group: THREE.Group;
  colliders: THREE.Mesh[];
}

export function buildLandscape(land: Landscape, trees: Tree[], terrain: Terrain): LandscapeMeshes {
  const group = new THREE.Group();
  group.name = 'landscape';
  const colliders: THREE.Mesh[] = [];
  const ground = (x: number, y: number) => terrain.heightAt(x, y);

  // ---- walls, hedges, fences, curbs
  const lineGeo = new GeoBuilder();
  for (const l of land.lines) {
    if (l.type === 'bollard_row') continue;
    const st = LINE_STYLE[l.type] ?? LINE_STYLE.wall;
    const pts = l.closed ? [...l.path, l.path[0]] : l.path;
    const c = new THREE.Color(st.colour);
    for (let i = 0; i < pts.length - 1; i++) {
      const [a, b] = [pts[i], pts[i + 1]];
      const za = ground(a[0], a[1]), zb = ground(b[0], b[1]);
      const top = l.type === 'retaining_wall' ? Math.max(za, zb) + l.height : 0;
      lineGeo.wallSegment(a, b, Math.max(l.width, st.minW ?? 0),
        za - st.sink, zb - st.sink,
        top || za + l.height, top || zb + l.height, c);
    }
  }
  const lineMesh = lineGeo.mesh(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, flatShading: true }));
  if (lineMesh) { group.add(lineMesh); colliders.push(lineMesh); }

  // ---- steps (one solid block per tread)
  const stepGeo = new GeoBuilder();
  for (const s of land.steps) {
    const zB = s.zBottom ?? (ground(...s.bottom[0]) + ground(...s.bottom[1])) / 2;
    const zT = s.zTop ?? (ground(...s.top[0]) + ground(...s.top[1])) / 2;
    const c = new THREE.Color(STEP_COLOURS[s.material] ?? STEP_COLOURS.concrete);
    for (let k = 0; k < s.risers; k++) {
      const t0 = k / s.risers, t1 = (k + 1) / s.risers;
      const quad: XY[] = [lerp2(s.bottom[0], s.top[0], t0), lerp2(s.bottom[1], s.top[1], t0),
        lerp2(s.bottom[1], s.top[1], t1), lerp2(s.bottom[0], s.top[0], t1)];
      stepGeo.prism(quad, Math.min(zB, zT) - 0.6, zB + (zT - zB) * t1, c);
    }
  }
  const stepMesh = stepGeo.mesh(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, flatShading: true }));
  if (stepMesh) { group.add(stepMesh); colliders.push(stepMesh); }

  // ---- street furniture (instanced per type)
  const byType = new Map<string, { x: number; y: number; heading: number }[]>();
  for (const o of land.objects) (byType.get(o.type) ?? byType.set(o.type, []).get(o.type)!).push(o);
  for (const l of land.lines.filter((l) => l.type === 'bollard_row')) {
    const pts = l.path;
    for (let i = 0; i < pts.length - 1; i++) {
      const len = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
      for (let d = 0; d <= len; d += 1.6) {
        const p = lerp2(pts[i], pts[i + 1], d / Math.max(len, 1e-6));
        (byType.get('bollard') ?? byType.set('bollard', []).get('bollard')!).push({ x: p[0], y: p[1], heading: 0 });
      }
    }
  }
  const objMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, flatShading: true });
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  for (const [type, items] of byType) {
    const geo = OBJECT_GEOS[type]?.() ?? OBJECT_GEOS.sculpture();
    const inst = new THREE.InstancedMesh(geo, objMat, items.length);
    items.forEach((o, k) => {
      q.setFromAxisAngle(up, THREE.MathUtils.degToRad(-o.heading));
      m.compose(new THREE.Vector3(o.x, ground(o.x, o.y), -o.y), q, new THREE.Vector3(1, 1, 1));
      inst.setMatrixAt(k, m);
    });
    inst.castShadow = inst.receiveShadow = true;
    inst.name = `objects:${type}`;
    group.add(inst);
  }

  group.add(buildTrees(trees, ground));
  return { group, colliders };
}

// ---------------------------------------------------------------------------- trees
function buildTrees(trees: Tree[], ground: (x: number, y: number) => number) {
  const g = new THREE.Group();
  g.name = 'trees';
  const trunkGeo = new THREE.CylinderGeometry(0.6, 1, 1, 6).translate(0, 0.5, 0);
  const crownGeo = new THREE.IcosahedronGeometry(1, 1);
  const coneGeo = new THREE.ConeGeometry(1, 1, 8).translate(0, 0.5, 0);
  const trunkMat = new THREE.MeshStandardMaterial({ color: '#5b4636', roughness: 1, flatShading: true });
  const leafMat = new THREE.MeshStandardMaterial({ roughness: 0.9, flatShading: true });
  const trunks = new THREE.InstancedMesh(trunkGeo, trunkMat, trees.length);
  const decid = trees.filter((t) => t.kind !== 'conifer');
  const conif = trees.filter((t) => t.kind === 'conifer');
  const crowns = new THREE.InstancedMesh(crownGeo, leafMat, decid.length);
  const cones = new THREE.InstancedMesh(coneGeo, leafMat, conif.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color();
  const rnd = (s: string) => { let h = 2166136261; for (const ch of s) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return ((h >>> 0) % 1000) / 1000; };
  trees.forEach((t, k) => {
    const z = ground(t.x, t.y);
    const conifer = t.kind === 'conifer';
    const trunkH = conifer ? t.h * 0.25 : Math.max(t.h * 0.45, 1.6);
    const trunkR = Math.min(0.08 + t.h * 0.018, 0.6);
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd(t.id) * Math.PI * 2);
    m.compose(new THREE.Vector3(t.x, z - 0.2, -t.y), q, new THREE.Vector3(trunkR, trunkH + 0.2, trunkR));
    trunks.setMatrixAt(k, m);
  });
  decid.forEach((t, k) => {
    const z = ground(t.x, t.y);
    const r = Math.max(t.r, 1.2) * (t.kind === 'ornamental' ? 0.9 : 1.1); // leaf-off lidar under-reports crowns
    const rv = Math.min(Math.max(t.h * 0.32, 1), r * 1.05);
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd(t.id) * Math.PI * 2);
    m.compose(new THREE.Vector3(t.x, z + t.h - rv, -t.y), q, new THREE.Vector3(r, rv, r));
    crowns.setMatrixAt(k, m);
    const v = rnd(t.id + 'c');
    c.setHSL(t.kind === 'ornamental' ? 0.08 + v * 0.05 : 0.24 + v * 0.07, 0.38 + v * 0.15, 0.27 + v * 0.1);
    crowns.setColorAt(k, c);
  });
  conif.forEach((t, k) => {
    const z = ground(t.x, t.y);
    q.identity();
    m.compose(new THREE.Vector3(t.x, z + t.h * 0.15, -t.y), q, new THREE.Vector3(Math.max(t.r, 1), t.h * 0.85, Math.max(t.r, 1)));
    cones.setMatrixAt(k, m);
    cones.setColorAt(k, c.setHSL(0.33, 0.35, 0.2 + rnd(t.id) * 0.06));
  });
  for (const im of [trunks, crowns, cones]) {
    im.castShadow = true;
    im.receiveShadow = true;
    if (im.instanceColor) im.instanceColor.needsUpdate = true;
    g.add(im);
  }
  return g;
}

// ---------------------------------------------------------------------------- geometry helpers
const lerp2 = (a: XY, b: XY, t: number): XY => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

class GeoBuilder {
  pos: number[] = [];
  col: number[] = [];
  private tri(a: number[], b: number[], c: number[], colour: THREE.Color) {
    this.pos.push(...a, ...b, ...c);
    for (let i = 0; i < 3; i++) this.col.push(colour.r, colour.g, colour.b);
  }
  /** quad a,b,c,d counter-clockwise when seen from the outside */
  quad(a: number[], b: number[], c: number[], d: number[], colour: THREE.Color) {
    this.tri(a, b, c, colour);
    this.tri(a, c, d, colour);
  }
  /** Box along segment a->b (local xy) with per-end bottom/top heights. */
  wallSegment(a: XY, b: XY, width: number, b0: number, b1: number, t0: number, t1: number, c: THREE.Color) {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len < 1e-3) return;
    const nx = (dy / len) * width / 2, ny = (-dx / len) * width / 2; // right-hand normal
    const P = (p: XY, s: number, z: number) => [p[0] + nx * s, z, -(p[1] + ny * s)];
    const aR0 = P(a, 1, b0), bR0 = P(b, 1, b1), bR1 = P(b, 1, t1), aR1 = P(a, 1, t0);
    const aL0 = P(a, -1, b0), bL0 = P(b, -1, b1), bL1 = P(b, -1, t1), aL1 = P(a, -1, t0);
    this.quad(aR0, bR0, bR1, aR1, c);   // right side
    this.quad(bL0, aL0, aL1, bL1, c);   // left side
    this.quad(aR1, bR1, bL1, aL1, c);   // top
    this.quad(aL0, aR0, aR1, aL1, c);   // start cap
    this.quad(bR0, bL0, bL1, bR1, c);   // end cap
  }
  /** Vertical prism over a CCW quad/polygon (local xy) from zb to zt. */
  prism(poly: XY[], zb: number, zt: number, c: THREE.Color) {
    const ccw = area(poly) > 0 ? poly : [...poly].reverse();
    const P = (p: XY, z: number) => [p[0], z, -p[1]];
    for (let i = 0; i < ccw.length; i++) {
      const a = ccw[i], b = ccw[(i + 1) % ccw.length];
      this.quad(P(a, zb), P(b, zb), P(b, zt), P(a, zt), c);
    }
    for (let i = 1; i < ccw.length - 1; i++) this.tri(P(ccw[0], zt), P(ccw[i], zt), P(ccw[i + 1], zt), c);
  }
  mesh(mat: THREE.Material) {
    if (!this.pos.length) return null;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, mat);
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  }
}

function area(p: XY[]) {
  let s = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length];
    s += x0 * y1 - x1 * y0;
  }
  return s / 2;
}

/** Object geometries in three coords, origin at ground, "front" facing -Z (north) before heading rotation. */
function part(geo: THREE.BufferGeometry, colour: string, x = 0, y = 0, z = 0) {
  const g = (geo.index ? geo.toNonIndexed() : geo).translate(x, y, z);
  g.deleteAttribute('uv');
  const c = new THREE.Color(colour);
  const n = g.getAttribute('position').count;
  g.setAttribute('color', new THREE.Float32BufferAttribute(new Array(n).fill(0).flatMap(() => [c.r, c.g, c.b]), 3));
  return g;
}
const merge = (...gs: THREE.BufferGeometry[]) => mergeGeometries(gs, false)!;
const METAL = '#3a3d40', WOOD = '#8a6446', CONCRETE = '#bdb8ae', LEAF = '#4d7a35';

const OBJECT_GEOS: Record<string, () => THREE.BufferGeometry> = {
  bench: () => merge(
    part(new THREE.BoxGeometry(1.8, 0.06, 0.45), WOOD, 0, 0.45, 0),
    part(new THREE.BoxGeometry(1.8, 0.35, 0.05), WOOD, 0, 0.72, 0.22),
    part(new THREE.BoxGeometry(0.06, 0.45, 0.45), METAL, -0.75, 0.22, 0),
    part(new THREE.BoxGeometry(0.06, 0.45, 0.45), METAL, 0.75, 0.22, 0)),
  lamp: () => merge(
    part(new THREE.CylinderGeometry(0.05, 0.07, 4, 6), METAL, 0, 2, 0),
    part(new THREE.CylinderGeometry(0.22, 0.12, 0.35, 8), '#f3ead2', 0, 4.1, 0)),
  light_post_tall: () => merge(
    part(new THREE.CylinderGeometry(0.07, 0.12, 9, 6), METAL, 0, 4.5, 0),
    part(new THREE.BoxGeometry(0.25, 0.12, 0.7), '#d8d6cf', 0, 9, -0.3)),
  bollard: () => part(new THREE.CylinderGeometry(0.11, 0.12, 0.9, 8), '#4a4d50', 0, 0.45, 0),
  bike_rack: () => merge(
    part(new THREE.BoxGeometry(0.05, 0.8, 0.05), METAL, -0.35, 0.4, 0),
    part(new THREE.BoxGeometry(0.05, 0.8, 0.05), METAL, 0.35, 0.4, 0),
    part(new THREE.BoxGeometry(0.75, 0.05, 0.05), METAL, 0, 0.8, 0)),
  trash: () => part(new THREE.CylinderGeometry(0.3, 0.3, 0.95, 10), '#2f4a3a', 0, 0.475, 0),
  planter: () => merge(part(new THREE.BoxGeometry(1.2, 0.6, 1.2), CONCRETE, 0, 0.3, 0),
    part(new THREE.IcosahedronGeometry(0.6, 0), LEAF, 0, 0.9, 0)),
  table: () => merge(part(new THREE.CylinderGeometry(0.5, 0.5, 0.05, 12), METAL, 0, 0.75, 0),
    part(new THREE.CylinderGeometry(0.04, 0.04, 0.75, 6), METAL, 0, 0.375, 0)),
  chair: () => merge(part(new THREE.BoxGeometry(0.45, 0.05, 0.45), METAL, 0, 0.45, 0),
    part(new THREE.BoxGeometry(0.45, 0.45, 0.04), METAL, 0, 0.7, 0.2),
    part(new THREE.BoxGeometry(0.04, 0.45, 0.04), METAL, 0, 0.22, 0)),
  umbrella: () => merge(part(new THREE.CylinderGeometry(0.03, 0.03, 2.4, 6), METAL, 0, 1.2, 0),
    part(new THREE.ConeGeometry(1.3, 0.5, 8), '#c41230', 0, 2.4, 0)),
  sign: () => merge(part(new THREE.BoxGeometry(0.08, 2.2, 0.08), METAL, 0, 1.1, 0),
    part(new THREE.BoxGeometry(0.9, 0.6, 0.05), '#c41230', 0, 1.9, 0)),
  flagpole: () => merge(part(new THREE.CylinderGeometry(0.05, 0.09, 10, 6), '#cfcfcf', 0, 5, 0),
    part(new THREE.BoxGeometry(1.5, 0.9, 0.02), '#c41230', 0.78, 9.3, 0)),
  sculpture: () => merge(part(new THREE.BoxGeometry(0.8, 0.5, 0.8), CONCRETE, 0, 0.25, 0),
    part(new THREE.TorusKnotGeometry(0.4, 0.12, 48, 6), '#8f8a84', 0, 1.2, 0)),
  boulder: () => part(new THREE.IcosahedronGeometry(0.6, 0).scale(1, 0.7, 0.9), '#8c877e', 0, 0.3, 0),
  shrub: () => part(new THREE.IcosahedronGeometry(0.6, 1).scale(1, 0.8, 1), LEAF, 0, 0.45, 0),
  fire_hydrant: () => merge(part(new THREE.CylinderGeometry(0.12, 0.14, 0.7, 8), '#c8a21a', 0, 0.35, 0),
    part(new THREE.SphereGeometry(0.13, 8, 4), '#c8a21a', 0, 0.72, 0)),
  // mast arm reaches toward -Z (heading direction) over the roadway
  traffic_signal: () => merge(part(new THREE.CylinderGeometry(0.12, 0.16, 6.5, 8), '#5d6165', 0, 3.25, 0),
    part(new THREE.BoxGeometry(0.12, 0.12, 7), '#5d6165', 0, 6.3, -3.5),
    part(new THREE.BoxGeometry(0.35, 1.0, 0.3), '#2c2f33', 0, 5.6, -4.5),
    part(new THREE.BoxGeometry(0.35, 1.0, 0.3), '#2c2f33', 0, 5.6, -6.6),
    part(new THREE.BoxGeometry(0.3, 0.9, 0.25), '#2c2f33', 0, 2.8, -0.25)),
  kiosk: () => merge(part(new THREE.BoxGeometry(3, 2.6, 2.2), '#d9d4c8', 0, 1.3, 0),
    part(new THREE.BoxGeometry(3.6, 0.15, 2.8), '#c41230', 0, 2.7, 0)),
  bike_repair_station: () => merge(part(new THREE.BoxGeometry(0.25, 1.5, 0.2), '#c41230', 0, 0.75, 0),
    part(new THREE.BoxGeometry(0.6, 0.06, 0.06), METAL, 0, 1.4, -0.1)),
  bus_shelter: () => merge(part(new THREE.BoxGeometry(3.6, 0.1, 1.6), METAL, 0, 2.5, 0),
    part(new THREE.BoxGeometry(3.6, 2.4, 0.04), '#a8c4d4', 0, 1.25, 0.75),
    part(new THREE.BoxGeometry(0.04, 2.4, 1.5), '#a8c4d4', -1.78, 1.25, 0),
    part(new THREE.BoxGeometry(1.6, 0.06, 0.4), WOOD, 0, 0.45, 0.45)),
};
