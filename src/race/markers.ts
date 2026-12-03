import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { finalizeMaterial, landscapeMaterial } from '../render/materials';
import { textAtlas, textMaterial } from '../render/text';
import type { Course } from './core';
import type { HandoffZone } from './handoff';

/**
 * Course furniture, built once before the loader's warm-up (so its programs compile there) and never toggled:
 * the start and finish gantries with their banners, the painted start line and chequered finish line, the two white
 * lines of each hand-off zone (across the road, or per lane when staggered) (src/race/handoff.ts) with "HAND-OFF" lettered on the road between them (sign-text
 * glyphs), cones at every checkpoint gate, hay bales on the outside of the Chute and a run of plastic barriers on its
 * inside.
 *
 * Draw budget: gantry structure 1 draw, banners 1, paint 1, zone lettering 1 (the sign-text program, compiled with
 * the landscape's signs), plus one instanced draw per 64 m cell (C3) for the
 * cones, bales and barriers (all on the landscape's shared vertex-colour program; ~8 draws). Static (C5).
 * Root group name: 'race'.
 */

export type Ground = (x: number, y: number) => number;

const RED = new THREE.Color('#c41230');
const WHITE = new THREE.Color('#f4f2ec');
const STEEL = new THREE.Color('#8a8f96');
const CONE = new THREE.Color('#ff6a13');
const STRAW = new THREE.Color('#d8b35a');

/** three.js position of local (x, y) at ground + dz */
const v3 = (g: Ground, x: number, y: number, dz = 0) => new THREE.Vector3(x, g(x, y) + dz, -y);

function coloured(geo: THREE.BufferGeometry, c: THREE.Color): THREE.BufferGeometry {
  const g = geo.index ? geo.toNonIndexed() : geo;
  const n = g.getAttribute('position').count;
  const col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) col.set([c.r, c.g, c.b], i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.deleteAttribute('uv');
  return g;
}

/** Instances bucketed into 64 m cells (C3): one InstancedMesh per cell with tight bounds. */
function instancedByCell(name: string, geo: THREE.BufferGeometry, mat: THREE.Material, items: { m: THREE.Matrix4; c: THREE.Color }[], cast: boolean): THREE.Object3D[] {
  const cells = new Map<string, typeof items>();
  const p = new THREE.Vector3();
  for (const it of items) {
    p.setFromMatrixPosition(it.m);
    const k = `${Math.floor(p.x / 64)},${Math.floor(-p.z / 64)}`;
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
    if (cast) {
      inst.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
      inst.userData.shadowMaxDist = 120;
    }
    out.push(inst);
  }
  return out;
}

/** Pose matrix at local (x, y) facing compass direction (tx, ty), sitting on the ground (+ dz). */
function poseAt(g: Ground, x: number, y: number, tx: number, ty: number, dz: number, scale = 1): THREE.Matrix4 {
  const yaw = Math.atan2(ty, tx); // rotates the object's +X onto local (tx, ty), i.e. three.js (tx, 0, -ty)
  return new THREE.Matrix4().compose(v3(g, x, y, dz), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(scale, scale, scale));
}

function bannerTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 256;
  const ctx = c.getContext('2d')!;
  const row = (y: number, text: string, chequer: boolean) => {
    ctx.fillStyle = '#c41230';
    ctx.fillRect(0, y, 1024, 128);
    if (chequer) {
      for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) {
        ctx.fillStyle = (i + j) % 2 ? '#111' : '#f4f2ec';
        ctx.fillRect(i * 16, y + j * 32, 16, 32);
        ctx.fillRect(1024 - 96 + i * 16, y + j * 32, 16, 32);
      }
    }
    ctx.fillStyle = '#f4f2ec';
    ctx.fillRect(chequer ? 104 : 0, y + 8, chequer ? 816 : 1024, 4);
    ctx.fillRect(chequer ? 104 : 0, y + 116, chequer ? 816 : 1024, 4);
    ctx.font = 'bold 78px "Segoe UI", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 512, y + 60);
    ctx.font = '600 20px "Segoe UI", system-ui, sans-serif';
    ctx.fillText('S W E E P S T A K E S   ·   C M U   B U G G Y', 512, y + 104);
  };
  row(0, 'START', false);
  row(128, 'FINISH', true);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/** A plane between two road-edge posts, uv rows v0..v1 of the banner atlas; one face each way. */
function bannerGeometry(a: THREE.Vector3, b: THREE.Vector3, bottom: number, top: number, v0: number, v1: number): THREE.BufferGeometry {
  const pos: number[] = [], uv: number[] = [], nrm: number[] = [];
  const quad = (p: THREE.Vector3, q: THREE.Vector3, flip: boolean) => {
    const n = new THREE.Vector3().subVectors(q, p).cross(new THREE.Vector3(0, 1, 0)).normalize();
    if (flip) n.negate();
    const pts = [[p, bottom, 0], [q, bottom, 1], [q, top, 1], [p, top, 0]] as const;
    const order = flip ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3];
    for (const k of order) {
      const [pt, h, u] = pts[k];
      pos.push(pt.x, h, pt.z);
      uv.push(flip ? 1 - u : u, h === bottom ? v0 : v1);
      nrm.push(n.x, n.y, n.z);
    }
  };
  // front reads left-to-right for a racer approaching (a = left post); the back face reads correctly from behind
  quad(a, b, false);
  quad(b, a, false);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return g;
}

/** Strip of quads draped on the ground across the road at arc length s (depth along the course, cells across). */
function paintStrip(course: Course, g: Ground, s: number, depth: number, chequer: boolean, paint = WHITE, across: [number, number] = [0, 1]): THREE.BufferGeometry {
  const p = course.sample(s);
  // (`across`: the share of the road it spans, from its right edge: one lane's third)
  const half = (p.w / 2) * (across[1] - across[0]);
  const mid = (p.w / 2) * (across[0] + across[1] - 1);
  const nx = -p.ty, ny = p.tx; // left normal
  const cell = chequer ? depth / 2 : depth;
  const rows = chequer ? 2 : 1;
  const cols = chequer ? Math.max(2, Math.round((2 * half) / cell)) : Math.max(1, Math.round(2 * half));
  const cw = (2 * half) / cols;
  const pos: number[] = [], col: number[] = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const colr = chequer ? ((r + c) % 2 ? new THREE.Color('#151515') : WHITE) : paint;
    const a0 = -depth / 2 + r * (depth / rows), a1 = a0 + depth / rows;
    const l0 = mid - half + c * cw, l1 = l0 + cw;
    const corner = (a: number, l: number) => {
      const x = p.x + p.tx * a + nx * l, y = p.y + p.ty * a + ny * l;
      return [x, g(x, y) + 0.05, -y];
    };
    const q = [corner(a0, l0), corner(a1, l0), corner(a1, l1), corner(a0, l1)];
    for (const k of [0, 1, 2, 0, 2, 3]) { pos.push(...q[k]); col.push(colr.r, colr.g, colr.b); }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.computeVertexNormals();
  // the strips were wound for local (x, y); flip to face up in three.js if needed
  const n = geo.getAttribute('normal');
  if (n.getY(0) < 0) {
    const idx = pos.length / 9;
    for (let t = 0; t < idx; t++) {
      for (let k = 0; k < 3; k++) {
        const i = t * 9 + 3 + k, j = t * 9 + 6 + k;
        [pos[i], pos[j]] = [pos[j], pos[i]];
      }
    }
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.computeVertexNormals();
  }
  return geo;
}

export interface CourseMarkers {
  group: THREE.Group;
  /** a draped translucent line along the course (overlay / debug), created on first call */
  showLine(on: boolean): void;
  dispose(): void;
}

/** hand-off zone paint: the lines' depth along the road (m) and colour; the lettering's size (m) and draw distance */
const HANDOFF_LINE = 0.3;
// white, like the real ones (data/race/RESEARCH.md "Transition-zone lines")
const ZONE_PAINT = WHITE;
const ZONE_TEXT = { w: 3.4, h: 0.85, stretch: 2.4, at: 1.9, dist: 80 };
const zoneFace = () => textAtlas().face(['HAND-OFF'], ZONE_TEXT.w, ZONE_TEXT.h, { font: 'sans-bold', colour: '#f4f2ec', background: 'none', align: 'center' });

/**
 * "HAND-OFF" across each zone, just past its first line, reading from an approaching buggy: a face of the shared
 * sign-text atlas (src/render/text.ts: real font glyphs on the one sign-text program) on a quad lying on the road,
 * stretched along it like road lettering (it's read at a glancing angle). One merged mesh; null without zones, or
 * when the atlas has no room left (the landscape's signs fill it at boot, before the race installs: then the zones
 * are the lines alone, and the HUD prompt names them).
 */
function zoneLettering(course: Course, ground: Ground, zones: readonly HandoffZone[]): THREE.Mesh | null {
  if (!zones.length) return null;
  const rect = zoneFace();
  if (!rect) { console.warn('[race] hand-off lettering: no room in the sign-text atlas'); return null; }
  const pos: number[] = [], nrm: number[] = [], uv: number[] = [], dist: number[] = [], idx: number[] = [];
  const N = 4; // rows along the road, draped
  const len = ZONE_TEXT.h * ZONE_TEXT.stretch;
  for (const z of zones) {
    // (past every lane's first line when they're staggered)
    const s0 = z.a + Math.max(ZONE_TEXT.at, 2 * z.lane + 0.8);
    const base = pos.length / 3;
    for (let r = 0; r <= N; r++) {
      const p = course.sample(s0 + (r / N) * len);
      const w = Math.min(ZONE_TEXT.w, p.w - 0.8);
      for (let c = 0; c <= 1; c++) {
        // left to right as the driver sees it: from the left of travel (+lat) to the right
        const lat = (0.5 - c) * w;
        const x = p.x - p.ty * lat, y = p.y + p.tx * lat;
        pos.push(x, ground(x, y) + 0.06, -y);
        nrm.push(0, 1, 0);
        uv.push(c ? rect.u1 : rect.u0, rect.v0 + (rect.v1 - rect.v0) * (r / N));
        dist.push(ZONE_TEXT.dist);
      }
    }
    // counter-clockwise seen from above (three.js: +y up)
    for (let r = 0; r < N; r++) {
      const i = base + r * 2;
      idx.push(i, i + 1, i + 3, i, i + 3, i + 2);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('textDist', new THREE.Float32BufferAttribute(dist, 1));
  g.setIndex(idx);
  // wound for one handedness: check the first triangle faces up, else flip them all
  const a = new THREE.Vector3().fromArray(pos, idx[0] * 3), b = new THREE.Vector3().fromArray(pos, idx[1] * 3), c = new THREE.Vector3().fromArray(pos, idx[2] * 3);
  if (b.sub(a).cross(c.sub(a)).y < 0) {
    for (let i = 0; i < idx.length; i += 3) [idx[i + 1], idx[i + 2]] = [idx[i + 2], idx[i + 1]];
    g.setIndex(idx);
  }
  g.computeBoundingBox();
  g.computeBoundingSphere();
  const m = new THREE.Mesh(g, textMaterial());
  m.name = 'race:handoff-text';
  m.castShadow = false;
  m.receiveShadow = true;
  m.userData.collider = false;
  m.userData.signText = true;
  return m;
}

export function buildMarkers(course: Course, ground: Ground, zones: readonly HandoffZone[] = []): CourseMarkers {
  const t0 = performance.now();
  const group = new THREE.Group();
  group.name = 'race';
  const hard = landscapeMaterial('object');
  const structure: THREE.BufferGeometry[] = [];
  const banners: THREE.BufferGeometry[] = [];

  // gantries: posts just off the road edge, a truss beam, a banner under it
  const gantry = (s: number, v0: number, v1: number) => {
    const p = course.sample(s);
    const off = p.w / 2 + 0.7;
    const L = [p.x - p.ty * off, p.y + p.tx * off], R = [p.x + p.ty * off, p.y - p.tx * off];
    const gl = ground(L[0], L[1]), gr = ground(R[0], R[1]);
    const top = Math.max(gl, gr) + 5.2;
    for (const [x, y, gz] of [[L[0], L[1], gl], [R[0], R[1], gr]]) {
      const h = top - gz + 0.25;
      const post = new THREE.CylinderGeometry(0.11, 0.13, h, 8).translate(x, gz + h / 2, -y);
      structure.push(coloured(post, STEEL));
      structure.push(coloured(new THREE.BoxGeometry(0.6, 0.12, 0.6).translate(x, gz + 0.06, -y), STEEL));
    }
    const a = new THREE.Vector3(L[0], 0, -L[1]), b = new THREE.Vector3(R[0], 0, -R[1]);
    const mid = a.clone().add(b).multiplyScalar(0.5);
    const span = a.distanceTo(b);
    const beam = new THREE.BoxGeometry(span, 0.32, 0.32);
    beam.rotateY(Math.atan2(-(b.z - a.z), b.x - a.x));
    beam.translate(mid.x, top + 0.1, mid.z);
    structure.push(coloured(beam, STEEL));
    // inset the banner from the posts
    const ia = a.clone().lerp(b, 0.03), ib = b.clone().lerp(a, 0.03);
    banners.push(bannerGeometry(ia, ib, top - 1.25, top - 0.06, v0, v1));
  };
  gantry(course.start, 0.5, 1.0);
  gantry(course.finish, 0.0, 0.5);

  const struct = new THREE.Mesh(mergeGeometries(structure)!, hard);
  struct.name = 'race:gantries';
  struct.castShadow = true;
  struct.receiveShadow = true;
  struct.userData.shadowMaxDist = 200;
  group.add(struct);

  const bannerMat = finalizeMaterial(new THREE.MeshStandardMaterial({ map: bannerTexture(), roughness: 0.8, side: THREE.FrontSide }), 'hard');
  const ban = new THREE.Mesh(mergeGeometries(banners)!, bannerMat);
  ban.name = 'race:banners';
  ban.castShadow = true;
  ban.customDepthMaterial = plainDepth();
  ban.userData.shadowMaxDist = 200;
  group.add(ban);

  // painted lines: start (white bar), finish (chequer), and the two lines of each hand-off zone (yellow)
  const lines = [
    paintStrip(course, ground, course.start, 0.4, false),
    paintStrip(course, ground, course.finish, 1.2, true),
  ];
  for (const z of zones) {
    // across the road, or (staggered lines) across each of three lanes, Lane 1 in the middle (the grid's lane order)
    if (!z.lane) for (const s of [z.a, z.b]) lines.push(paintStrip(course, ground, s, HANDOFF_LINE, false, ZONE_PAINT));
    else for (let k = 0; k < 3; k++) {
      const c = [1, 0, 2][k];
      for (const s of [z.a, z.b]) lines.push(paintStrip(course, ground, s + k * z.lane, HANDOFF_LINE, false, ZONE_PAINT, [c / 3, (c + 1) / 3]));
    }
  }
  const paint = new THREE.Mesh(mergeGeometries(lines)!, hard);
  paint.name = 'race:lines';
  paint.receiveShadow = true;
  group.add(paint);
  // the zones' lettering, painted on the road past the first line: real glyphs from the sign-text atlas
  const letters = zoneLettering(course, ground, zones);
  if (letters) group.add(letters);

  // cones at both ends of every checkpoint gate
  const cones: { m: THREE.Matrix4; c: THREE.Color }[] = [];
  for (const gt of course.gates) {
    const p = course.sample(gt.s);
    for (const side of [-1, 1]) {
      const off = side * (p.w / 2 + 0.5);
      cones.push({ m: poseAt(ground, p.x - p.ty * off, p.y + p.tx * off, p.tx, p.ty, 0), c: WHITE });
    }
  }
  const coneGeo = coloured(mergeGeometries([
    new THREE.ConeGeometry(0.17, 0.62, 10, 1, true).translate(0, 0.33, 0),
    new THREE.BoxGeometry(0.42, 0.03, 0.42).translate(0, 0.015, 0),
  ].map((x) => x.toNonIndexed()))!, WHITE);
  // a white reflective band: recolour the upper-middle cone vertices
  {
    const pos = coneGeo.getAttribute('position'), col = coneGeo.getAttribute('color');
    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i);
      const c = y > 0.36 && y < 0.48 ? WHITE : y > 0.03 ? CONE : new THREE.Color('#2a2a2a');
      col.setXYZ(i, c.r, c.g, c.b);
    }
  }
  for (const o of instancedByCell('race:cones', coneGeo, hard, cones, false)) group.add(o);

  // the Chute: hay bales on the outside of the turn, barriers on the inside
  const { apex, flag, window0 } = course.data.chute;
  const turnSign = Math.sign(course.curvature(apex, 10)) || -1; // - = right turn
  const outer = -turnSign; // outside of a right turn is the left (+lat)
  const bales: { m: THREE.Matrix4; c: THREE.Color }[] = [];
  const baleGeo = coloured(new THREE.BoxGeometry(1.0, 0.5, 0.48).translate(0, 0.25, 0), WHITE);
  const tint = (k: number) => STRAW.clone().offsetHSL(0, 0, ((Math.sin(k * 12.9898) * 43758.5453) % 1) * 0.06);
  let k = 0;
  for (let s = Math.max(flag, apex - 70); s <= Math.min(window0, apex + 35); s += 1.05) {
    const p = course.sample(s);
    const off = outer * (p.w / 2 + 0.9);
    const x = p.x - p.ty * off, y = p.y + p.tx * off;
    bales.push({ m: poseAt(ground, x, y, p.tx, p.ty, 0), c: tint(k++) });
    if (Math.abs(s - apex) < 22) bales.push({ m: poseAt(ground, x, y, p.tx, p.ty, 0.5), c: tint(k++) });
  }
  for (const o of instancedByCell('race:bales', baleGeo, hard, bales, false)) group.add(o);

  const barrierGeo = coloured(mergeGeometries([
    new THREE.BoxGeometry(1.9, 0.75, 0.28).translate(0, 0.42, 0),
    new THREE.BoxGeometry(1.9, 0.06, 0.5).translate(0, 0.03, 0),
  ].map((x) => x.toNonIndexed()))!, WHITE);
  const barriers: { m: THREE.Matrix4; c: THREE.Color }[] = [];
  let bi = 0;
  for (let s = apex - 30; s <= apex + 12; s += 2) {
    const p = course.sample(s);
    const off = -outer * (p.w / 2 + 0.6);
    barriers.push({ m: poseAt(ground, p.x - p.ty * off, p.y + p.tx * off, p.tx, p.ty, 0), c: bi++ % 2 ? WHITE : RED });
  }
  for (const o of instancedByCell('race:barriers', barrierGeo, hard, barriers, false)) group.add(o);

  group.traverse((o) => { o.matrixAutoUpdate = false; o.updateMatrix(); });
  group.updateMatrixWorld(true);
  performance.measure('cm:race-markers', { start: t0, end: performance.now() });

  let line: THREE.Mesh | null = null;
  return {
    group,
    showLine(on: boolean) {
      if (on && !line) {
        const pos: number[] = [];
        const half = 1.1;
        const step = 2;
        for (let s = 0; s + step <= course.end; s += step) {
          const a = course.sample(s), b = course.sample(s + step);
          const ql = (p: typeof a, l: number) => { const x = p.x - p.ty * l, y = p.y + p.tx * l; return [x, ground(x, y) + 0.15, -y]; };
          const q = [ql(a, -half), ql(b, -half), ql(b, half), ql(a, half)];
          for (const i of [0, 2, 1, 0, 3, 2]) pos.push(...q[i]);
        }
        const geo = new THREE.BufferGeometry();
        geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        line = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: '#ff1f4b', transparent: true, opacity: 0.75, depthWrite: false, side: THREE.DoubleSide }));
        line.name = 'race:line';
        line.renderOrder = 5;
        line.frustumCulled = false;
        group.add(line);
        dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'race', id: 'line' } }));
      }
      if (line) line.visible = on;
    },
    dispose() {
      group.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) m.geometry.dispose();
      });
      bannerMat.map?.dispose();
      bannerMat.dispose();
      group.removeFromParent();
    },
  };
}

/**
 * Shadow depth for an opaque textured caster without the texture: three copies `material.map` onto whatever depth
 * material renders a caster, which makes a `uv` depth program that nothing else uses (and that compiled late, the
 * first time the caster came within its shadow distance). This one ignores the map, so the plain depth program
 * every untextured caster already uses draws it.
 */
function plainDepth(): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial();
  Object.defineProperty(m, 'map', { get: () => null, set: () => { /* opaque: the colour never matters to depth */ } });
  return m;
}
