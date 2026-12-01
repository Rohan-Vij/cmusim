import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { CrowdSystem } from '../characters/crowd';
import type { Streets } from '../data';
import { landscapeMaterial } from '../render/materials';

/**
 * Synthetic content load for capacity planning (future hero buildings + characters).
 *
 *   ?stress=N    N copies of the heaviest hand-built glTF building (or a ~35k-tri, 16-mesh stand-in when
 *                no model is loaded), each with its own geometry buffers (so GPU memory and the geometry
 *                count grow like N real buildings), shared materials, spread on a golden-angle spiral
 *                120-230 m from the campus centre and set on the terrain. Not added to the collider.
 *                &stressshare=1 shares geometry between copies instead (draw-call / triangle load only).
 *                Small parts of the copies (bounding radius < 1.5 m) cast into the near cascade only (C2).
 *   &crowd=M     M people walking the sidewalks of every OSM road: a CrowdSystem (src/characters/crowd.ts):
 *                64 m cells × 2 LODs, frustum-culled, tiered ticks, near-cascade shadows. &crowdseed=S
 *                picks the spawn (default 1).
 *                &crowddraw=mesh keeps the old path instead: every person its own Mesh (M draw calls, like
 *                unbatched skinned characters), all updated every frame.
 */
export interface StressOptions {
  scene: THREE.Scene;
  models: { building: { id: string; name: string }; root: THREE.Object3D }[];
  streets: Streets;
  ground: (x: number, y: number) => number;
  /** half extent of the world (m) */
  half: number;
  buildings: number;
  crowd: number;
  shareGeometry: boolean;
  crowdMeshes: boolean;
  /** camera the crowd LODs / ticks / culling follow (required for the CrowdSystem path) */
  camera?: THREE.Camera;
  /** initial quality preset (shadow distance of the crowd) */
  quality?: string;
  crowdSeed?: number;
}

export interface Stress {
  group: THREE.Group;
  /** which building was copied, and its size */
  source: string;
  sourceTriangles: number;
  /** the CrowdSystem (crowd=N without crowddraw=mesh) */
  crowd: CrowdSystem | null;
  update(dt: number): void;
}

export function triangles(root: THREE.Object3D): number {
  let n = 0;
  root.traverse((o) => {
    const g = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh).geometry : null;
    if (g) n += (g.index ? g.index.count : g.getAttribute('position').count) / 3;
  });
  return Math.round(n);
}

/** ~35k triangles in 16 meshes / 4 materials: a stand-in for a hand-built hero building. */
function standIn(ground: (x: number, y: number) => number): THREE.Object3D {
  const root = new THREE.Group();
  root.name = 'stress:standin';
  const mats = ['#9c8f80', '#7f8a92', '#b5a58c', '#5d6670'].map((c) => {
    const m = landscapeMaterial('object');
    m.color.set(c);
    return m;
  });
  const base = ground(0, 0);
  for (let i = 0; i < 16; i++) {
    const w = 14 + (i % 4) * 4, d = 12 + ((i >> 2) % 3) * 5, h = 10 + (i % 5) * 6;
    // 12·s² triangles per box (s segments per edge): s = 13.5 → ~2.2k each, ~35k total
    const s = i % 2 ? 14 : 13;
    const g = new THREE.BoxGeometry(w, h, d, s, s, s);
    const col = new Float32Array(g.getAttribute('position').count * 3).fill(1);
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const m = new THREE.Mesh(g, mats[i % 4]);
    m.position.set(((i % 4) - 1.5) * 26, base + h / 2, (Math.floor(i / 4) - 1.5) * 22);
    m.castShadow = m.receiveShadow = true;
    root.add(m);
  }
  return root;
}

/** A placeholder pedestrian (feet at the origin, facing +X), vertex-coloured: legs, torso, head. */
function personGeometry(): THREE.BufferGeometry {
  const part = (g: THREE.BufferGeometry, y: number, colour: string, x = 0, z = 0) => {
    g = g.toNonIndexed();
    g.translate(x, y, z);
    const c = new THREE.Color(colour);
    const n = g.getAttribute('position').count;
    const col = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) col.set([c.r, c.g, c.b], i * 3);
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.deleteAttribute('uv');
    return g;
  };
  const legs = [-0.1, 0.1].map((z) => part(new THREE.CylinderGeometry(0.075, 0.065, 0.85, 7), 0.425, '#2f3442', 0, z));
  const torso = part(new THREE.CylinderGeometry(0.2, 0.17, 0.62, 9), 1.16, '#8a3b3b');
  const arms = [-0.25, 0.25].map((z) => part(new THREE.CylinderGeometry(0.055, 0.05, 0.58, 6), 1.12, '#8a3b3b', 0, z));
  const head = part(new THREE.SphereGeometry(0.115, 10, 7), 1.6, '#c99a78');
  return mergeGeometries([...legs, torso, ...arms, head], false)!;
}

type Path = { pts: THREE.Vector2[]; cum: number[]; len: number };

/** Sidewalk centrelines: every road offset to both sides by half its width + 2.2 m, clipped to the world. */
function sidewalks(streets: Streets, half: number): Path[] {
  const out: Path[] = [];
  for (const r of streets.roads) {
    for (const side of [1, -1]) {
      const off = (r.width / 2 + 2.2) * side;
      const pts: THREE.Vector2[] = [];
      for (let i = 0; i < r.path.length; i++) {
        const a = r.path[Math.max(0, i - 1)], b = r.path[Math.min(r.path.length - 1, i + 1)];
        const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
        const p = new THREE.Vector2(r.path[i][0] - (dy / l) * off, r.path[i][1] + (dx / l) * off);
        if (Math.abs(p.x) < half - 5 && Math.abs(p.y) < half - 5) pts.push(p);
      }
      if (pts.length < 2) continue;
      const cum = [0];
      for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + pts[i].distanceTo(pts[i - 1]));
      if (cum[cum.length - 1] > 20) out.push({ pts, cum, len: cum[cum.length - 1] });
    }
  }
  return out;
}

export function buildStress(o: StressOptions): Stress {
  const group = new THREE.Group();
  group.name = 'stress';
  let rng = 0x2f6e2b1;
  const rand = () => ((rng = (rng * 1664525 + 1013904223) >>> 0) / 4294967296);

  // ---- buildings
  let source = 'stand-in', sourceTriangles = 0;
  if (o.buildings > 0) {
    const heaviest = o.models.map((m) => ({ m, tris: triangles(m.root) })).sort((a, b) => b.tris - a.tris)[0];
    const proto = heaviest ? heaviest.m.root : standIn(o.ground);
    source = heaviest ? heaviest.m.building.name || heaviest.m.building.id : 'stand-in';
    sourceTriangles = triangles(proto);
    proto.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(proto);
    const c = box.getCenter(new THREE.Vector3());
    const protoGround = heaviest ? o.ground(c.x, -c.z) : o.ground(0, 0);
    for (let i = 0; i < o.buildings; i++) {
      const r = 120 + 110 * Math.sqrt((i + 0.5) / o.buildings);
      const a = i * 2.399963;
      const x = Math.cos(a) * r, y = Math.sin(a) * r;
      const copy = proto.clone(true);
      if (!o.shareGeometry) copy.traverse((m) => { if ((m as THREE.Mesh).isMesh) (m as THREE.Mesh).geometry = (m as THREE.Mesh).geometry.clone(); });
      copy.position.sub(new THREE.Vector3(c.x, protoGround, c.z));
      const pivot = new THREE.Group();
      pivot.name = `stress:building:${i}`;
      pivot.position.set(x, o.ground(x, y), -y);
      pivot.rotation.y = rand() * Math.PI * 2;
      pivot.add(copy);
      group.add(pivot);
    }
    // small parts (railings, mullions, fixtures) shadow only into the near cascade (C2)
    group.traverse((m) => {
      const mesh = m as THREE.Mesh;
      if (!mesh.isMesh) return;
      if (!mesh.geometry.boundingSphere) mesh.geometry.computeBoundingSphere();
      if (mesh.geometry.boundingSphere!.radius < 1.5) mesh.userData.shadowCascade = 'near';
    });
  }

  // ---- crowd: the CrowdSystem (unless &crowddraw=mesh asks for the old one-mesh-per-person path)
  if (o.crowd > 0 && !o.crowdMeshes && o.camera) {
    const crowd = new CrowdSystem({ streets: o.streets, ground: o.ground, half: o.half, camera: o.camera, quality: o.quality });
    crowd.spawn(o.crowd, o.crowdSeed ?? 1);
    crowd.group.name = 'stress:crowd';
    group.add(crowd.group);
    return { group, source, sourceTriangles, crowd, update: (dt) => crowd.update(dt) };
  }

  // ---- crowd
  const people: { path: Path; s: number; dir: number; speed: number; phase: number; seg: number }[] = [];
  const paths = o.crowd > 0 ? sidewalks(o.streets, o.half) : [];
  const total = paths.reduce((a, p) => a + p.len, 0);
  for (let i = 0; i < o.crowd && paths.length; i++) {
    let pick = rand() * total, k = 0;
    while (k < paths.length - 1 && pick > paths[k].len) pick -= paths[k++].len;
    people.push({ path: paths[k], s: pick, dir: rand() < 0.5 ? 1 : -1, speed: 1.1 + rand() * 0.6, phase: rand() * 6.28, seg: 0 });
  }
  let inst: THREE.InstancedMesh | null = null;
  const meshes: THREE.Mesh[] = [];
  if (people.length) {
    const geo = personGeometry();
    const mat = landscapeMaterial('object');
    if (o.crowdMeshes) {
      for (let i = 0; i < people.length; i++) {
        const m = new THREE.Mesh(geo, mat);
        m.castShadow = m.receiveShadow = true;
        m.matrixAutoUpdate = false;
        meshes.push(m);
        group.add(m);
      }
    } else {
      inst = new THREE.InstancedMesh(geo, mat, people.length);
      inst.name = 'stress:crowd';
      inst.castShadow = inst.receiveShadow = true;
      inst.frustumCulled = false; // instances move every frame; the static bounding sphere would be wrong
      const tint = new THREE.Color();
      for (let i = 0; i < people.length; i++) inst.setColorAt(i, tint.setHSL(rand(), 0.35, 0.55 + rand() * 0.4));
      group.add(inst);
    }
  }

  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), pos = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  const update = (dt: number) => {
    if (!people.length) return;
    dt = Math.min(dt, 0.1);
    for (let i = 0; i < people.length; i++) {
      const p = people[i], path = p.path;
      p.s += p.dir * p.speed * dt;
      if (p.s < 0) { p.s = -p.s; p.dir = 1; }
      if (p.s > path.len) { p.s = 2 * path.len - p.s; p.dir = -1; }
      while (p.seg > 0 && path.cum[p.seg] > p.s) p.seg--;
      while (p.seg < path.pts.length - 2 && path.cum[p.seg + 1] < p.s) p.seg++;
      const a = path.pts[p.seg], b = path.pts[p.seg + 1];
      const l = path.cum[p.seg + 1] - path.cum[p.seg] || 1;
      const t = (p.s - path.cum[p.seg]) / l;
      const x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t;
      p.phase += dt * p.speed * 5.2;
      const heading = Math.atan2(b.y - a.y, b.x - a.x) + (p.dir < 0 ? Math.PI : 0);
      pos.set(x, o.ground(x, y) + Math.abs(Math.sin(p.phase)) * 0.05, -y);
      q.setFromEuler(e.set(Math.sin(p.phase) * 0.04, heading, 0, 'YXZ'));
      m4.compose(pos, q, one);
      if (inst) inst.setMatrixAt(i, m4);
      else { meshes[i].matrix.copy(m4); meshes[i].matrixWorldNeedsUpdate = true; }
    }
    if (inst) inst.instanceMatrix.needsUpdate = true;
  };
  update(0);
  return { group, source, sourceTriangles, crowd: null, update };
}
