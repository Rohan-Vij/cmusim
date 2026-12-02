// In-page half of scripts/walk-audit.mjs: served by the Vite dev server and imported into the running app,
// so it shares the app's three.js and collider modules. Works with any Player that has update(dt), spawn(),
// feet, fly and collider (input is synthetic key events + camera yaw), so it can audit older controllers too.
//
// A run spawns the player, holds W (+ Shift) towards a target for a fixed number of stepped updates
// (player.update(1/30), never wall-clock frames) and checks after every step:
//   tunnel   the chest (0.9 m and 1.5 m above the feet) crossed a collider surface between two steps
//   visual   the chest crossed a visual hero surface (the hero's LOD1 shell): a collider gap or inset
//   inside   (information, not a failure) the run ended inside a building footprint, boxed in: true for
//            arcades, undercrofts and deep recesses as well, so it is a list to look at, not a verdict
//   under    the feet ended more than 0.3 m under the terrain
//   trunk    the chest ended inside a tree trunk
// A run fails on tunnel, visual, under or trunk. It also records the closest the eye came to any surface (eyeNear, m; under 0.1 the near plane cuts through).
import * as THREE from 'three';
import { ColliderSet } from '/src/physics/colliders.ts';

const DT = 1 / 30;
// flyroof: normal fly speed (25 m/s) at upper-floor and roof heights of a hero (alts: fractions of its height)
const SPEED = { walk: 1.5, run: 4.5, fly: 25, flyfast: 75, flyroof: 25 };
const FLY = new Set(['fly', 'flyfast', 'flyroof']);

export async function run(app, opts = {}) {
  const t0 = performance.now();
  const { player, scene, terrain, camera } = app;
  const only = opts.only ? new Set(opts.only) : null;
  const want = (c) => !only || only.has(c);
  await player.collider.ready;
  if (player.ready) await player.ready;
  // synthetic key events drive the controller here, with no pointer lock
  const requireLock = player.requireLock;
  player.requireLock = false;
  // the controller may still be fetching its tree trunks
  for (let i = 0; i < 50 && player.motor && !player.motor.world.trunks; i++) await new Promise((r) => setTimeout(r, 100));
  const json = (u) => fetch(u).then((r) => r.json());
  const [bjson, land, bridgesJson, treesJson] = await Promise.all([json('/data/buildings.json'), json('/data/landscape.json'), json('/data/bridges.json'), json('/data/trees.json')]);
  const ground = (x, y) => terrain.heightAt(x, y);

  // ---- visual geometry: every hero's LOD1 shell, one body per hero
  const visual = new ColliderSet();
  const heroes = [];
  scene.traverse((o) => {
    if (!o.name?.startsWith('model:') || !o.isLOD) return;
    const shell = o.levels?.[1]?.object;
    const collider = o.children.find((c) => c.name?.startsWith('collider:')) ?? shell;
    if (!shell?.isMesh) return;
    o.updateMatrixWorld(true);
    visual.add(o.name, [shell], { sync: true });
    const box = new THREE.Box3().setFromObject(collider ?? shell, true);
    heroes.push({ id: o.name, slug: o.userData.hero?.slug ?? o.name, box });
  });
  await visual.ready;

  // ---- input: synthetic keys (the controller listens on window), yaw on the camera
  const held = new Set();
  const keys = (codes) => {
    for (const c of [...held]) if (!codes.includes(c)) { dispatchEvent(new KeyboardEvent('keyup', { code: c })); held.delete(c); }
    for (const c of codes) if (!held.has(c)) { dispatchEvent(new KeyboardEvent('keydown', { code: c })); held.add(c); }
  };
  const ray = new THREE.Ray();
  const a = new THREE.Vector3(), b = new THREE.Vector3(), eye = new THREE.Vector3();
  const crosses = (set, from, to, filter) => {
    const len = from.distanceTo(to);
    if (len < 1e-6) return null;
    ray.origin.copy(from);
    ray.direction.subVectors(to, from).divideScalar(len);
    const hit = set.raycastFirst(ray, THREE.DoubleSide, 0, len, filter);
    return hit && hit.distance < len - 1e-5 ? hit : null;
  };
  // nearest surface distance (up to `max`) from a point, over a ColliderSet
  const nearest = (set, p, max) => {
    let best = max;
    const box = new THREE.Box3(p.clone().subScalar(max), p.clone().addScalar(max));
    const tp = new THREE.Vector3();
    set.shapecast({
      intersectsBounds: (bx) => bx.intersectsBox(box),
      intersectsTriangle: (tri) => { tri.closestPointToPoint(p, tp); const d = tp.distanceTo(p); if (d < best) best = d; return false; },
    });
    return best;
  };
  // inside a building: the chest is inside a footprint (procedural part or hero) by at least 0.5 m and under its
  // top, and boxed in (7 of 8 horizontal rays and the up ray hit something within 25 m). Footprints make standing
  // against a wall or under an eave never count; the rays let arcades and open undercrofts pass.
  const footprints = [];
  for (const bd of bjson.buildings) for (const part of bd.parts ?? []) {
    if (!part.outer?.length || part.kind === 'outline') continue;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const [px, py] of part.outer) { x0 = Math.min(x0, px); y0 = Math.min(y0, py); x1 = Math.max(x1, px); y1 = Math.max(y1, py); }
    const top = Math.max(...(part.wallTop ?? [1e9]), ...(part.roofFaces ?? []).flatMap((f) => f.ring.map((q) => q[2] ?? -1e9)));
    footprints.push({ ring: part.outer, x0, y0, x1, y1, top: Number.isFinite(top) ? top : 1e9 });
  }
  const insideRing = (x, y, r) => {
    let c = false;
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [xi, yi] = r[i], [xj, yj] = r[j];
      if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
    }
    return c;
  };
  const edgeDist = (x, y, r) => {
    let d = Infinity;
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [ax, ay] = r[j], [bx, by] = r[i];
      const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy || 1;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2));
      d = Math.min(d, Math.hypot(x - ax - t * dx, y - ay - t * dy));
    }
    return d;
  };
  const inFootprint = (x, y, z) => footprints.some((f) => x > f.x0 && x < f.x1 && y > f.y0 && y < f.y1 && z < f.top && insideRing(x, y, f.ring) && edgeDist(x, y, f.ring) > 0.5);
  const hitAny = (p, dx, dy, dz, max) => {
    ray.origin.copy(p); ray.direction.set(dx, dy, dz);
    return !!(player.collider.raycastFirst(ray, THREE.DoubleSide, 0, max) || visual.raycastFirst(ray, THREE.DoubleSide, 0, max));
  };
  const enclosed = (p) => {
    if (!inFootprint(p.x, -p.z, p.y)) return false;
    if (!hitAny(p, 0, 1, 0, 40)) return false;
    let n = 0;
    for (let k = 0; k < 8; k++) { const ang = (k / 8) * Math.PI * 2; if (hitAny(p, Math.cos(ang), 0, Math.sin(ang), 25)) n++; }
    return n >= 7;
  };
  const trees = (treesJson.trees ?? treesJson).filter((t) => t.h > 1.5);
  const trunkR = (t) => Math.min(0.55, Math.max(0.12, (t.kind === 'conifer' ? 0.06 : 0.075) * t.r));
  const treeCells = new Map();
  for (const t of trees) { const k = `${Math.floor(t.x / 8)},${Math.floor(t.y / 8)}`; (treeCells.get(k) ?? treeCells.set(k, []).get(k)).push(t); }
  const inTrunk = (x, y, z) => {
    for (let i = Math.floor(x / 8) - 1; i <= Math.floor(x / 8) + 1; i++) for (let j = Math.floor(y / 8) - 1; j <= Math.floor(y / 8) + 1; j++) {
      for (const t of treeCells.get(`${i},${j}`) ?? []) {
        const g = ground(t.x, t.y);
        if (z < g || z > g + Math.max(1.8, t.h * 0.3)) continue;
        if (Math.hypot(x - t.x, y - t.y) < trunkR(t)) return t.id;
      }
    }
    return null;
  };

  const rows = new Map();
  const failures = [];
  let steps = 0, updateMs = 0, maxUpdateMs = 0, skipped = 0;
  const row = (cat, target) => {
    const key = `${cat}|${target}`;
    return rows.get(key) ?? rows.set(key, { cat, target, runs: 0, tunnel: 0, visual: 0, enclosed: 0, under: 0, trunk: 0, failed: 0, eyeNear: Infinity, blocked: 0 }).get(key);
  };

  /**
   * One stepped run. x, y local; heading compass degrees; mode walk | run | fly | flyfast | flyroof; alt metres above ground
   * (fly); frames stepped updates. Returns the end state.
   */
  const runPath = ({ cat, target, x, y, heading, mode, alt = 1, frames, visualFilter, pitch = 0, keysHeld }) => {
    const r = row(cat, target);
    r.runs++;
    keys([]);
    player.fly = false;
    player.spawn(x, y, heading);
    if (FLY.has(mode)) {
      player.fly = true;
      player.feet.y = ground(x, y) + alt;
    }
    camera.rotation.set(THREE.MathUtils.degToRad(pitch), THREE.MathUtils.degToRad(-heading), 0, 'YXZ');
    // a start inside or touching geometry is an audit artefact (the push-out would read as tunnelling): skip it
    for (const h of [0.9, 1.5]) {
      a.set(player.feet.x, player.feet.y + h, player.feet.z);
      if (nearest(player.collider, a, 0.32) < 0.31 || inTrunk(player.feet.x, -player.feet.z, player.feet.y + h)) { r.runs--; r.skipped = (r.skipped ?? 0) + 1; skipped++; return { failed: false, skipped: true, travelled: 0 }; }
    }
    keys(keysHeld ?? (mode === 'walk' || mode === 'fly' || mode === 'flyroof' ? ['KeyW'] : ['KeyW', 'ShiftLeft']));
    const f = { tunnel: null, visual: null, enclosed: false, under: false, trunk: null };
    let eyeNear = Infinity, eyeNearAt = null;
    const start = player.feet.clone();
    const heights = [0.9, 1.5];
    for (let i = 0; i < frames; i++) {
      const prev = player.feet.clone();
      const u0 = performance.now();
      player.update(DT);
      const du = performance.now() - u0;
      updateMs += du; if (du > maxUpdateMs) maxUpdateMs = du;
      steps++;
      const cur = player.feet;
      for (const h of heights) {
        a.set(prev.x, prev.y + h, prev.z); b.set(cur.x, cur.y + h, cur.z);
        if (!f.tunnel) { const hit = crosses(player.collider, a, b); if (hit) f.tunnel = { at: [+b.x.toFixed(2), +(-b.z).toFixed(2), +b.y.toFixed(2)], body: hit.cmBody, step: i }; }
        if (!f.visual) { const hit = crosses(visual, a, b, visualFilter); if (hit) f.visual = { at: [+b.x.toFixed(2), +(-b.z).toFixed(2), +b.y.toFixed(2)], body: hit.cmBody, step: i }; }
      }
      eye.set(cur.x, cur.y + 1.65, cur.z);
      if (i % 3 === 0 || i === frames - 1) {
        const d = Math.min(nearest(player.collider, eye, 0.3), nearest(visual, eye, 0.3));
        if (d < eyeNear) { eyeNear = d; eyeNearAt = [+eye.x.toFixed(2), +(-eye.z).toFixed(2), +eye.y.toFixed(2)]; }
      }
      if (!f.trunk) { const t = inTrunk(cur.x, -cur.z, cur.y + 1.0); if (t) f.trunk = t; }
    }
    keys([]);
    const end = player.feet.clone();
    a.set(end.x, end.y + 1.0, end.z);
    f.enclosed = enclosed(a);
    f.under = end.y < terrain.heightAt(end.x, -end.z) - 0.3;
    if (f.tunnel) r.tunnel++;
    if (f.visual) r.visual++;
    if (f.enclosed) r.enclosed++;
    if (f.under) r.under++;
    if (f.trunk) r.trunk++;
    if (eyeNear < r.eyeNear) { r.eyeNear = eyeNear; r.eyeNearAt = eyeNearAt; r.eyeNearRun = { mode, from: [+x.toFixed(2), +y.toFixed(2)], heading: Math.round(heading), alt }; }
    const failed = !!(f.tunnel || f.visual || f.under || f.trunk);
    if (failed) {
      r.failed++;
      failures.push({ cat, target, mode, from: [+x.toFixed(2), +y.toFixed(2)], heading: Math.round(heading), alt, ...pick(f), end: [+end.x.toFixed(2), +(-end.z).toFixed(2), +end.y.toFixed(2)] });
    }
    return { start, end, failed, eyeNear, travelled: Math.hypot(end.x - start.x, end.z - start.z) };
  };
  const pick = (f) => Object.fromEntries(Object.entries(f).filter(([, val]) => val));
  const bearing = (dx, dy) => ((Math.atan2(dx, dy) * 180) / Math.PI + 360) % 360;

  /** Approach the first surface hit by a chest-height ray from (px, py) towards (cx, cy) and press into it. */
  const approach = (cat, target, px, py, cx, cy, filter, modes, alts = { fly: 1, flyfast: 1 }) => {
    const dx = cx - px, dy = cy - py, l = Math.hypot(dx, dy);
    const ux = dx / l, uy = dy / l;
    const z0 = ground(px, py) + 1.2;
    ray.origin.set(px, z0, -py); ray.direction.set(ux, 0, -uy);
    const hit = visualFilter(filter) ?? player.collider.raycastFirst(ray, THREE.DoubleSide, 0, l + 50, filter?.collider);
    if (!hit) return 0;
    const hx = hit.point.x, hy = -hit.point.z;
    let n = 0;
    for (const off of opts.offsets ?? [0, 40]) {
      const hd = bearing(ux, uy) + off;
      const rad = THREE.MathUtils.degToRad(hd);
      for (const mode of modes) {
        const back = mode === 'flyfast' ? 45 : mode === 'flyroof' ? 30 : mode === 'fly' ? 12 : 3.5;
        const sx = hx - Math.sin(rad) * back, sy = hy - Math.cos(rad) * back;
        const frames = Math.ceil(((back / SPEED[mode]) + (mode === 'flyfast' ? 1.2 : 0.6) + 2.0) / DT);
        for (const alt of [alts[mode] ?? 1].flat()) {
          runPath({ cat, target, x: sx, y: sy, heading: hd, mode, alt, frames, visualFilter: filter?.visual });
          n++;
        }
      }
    }
    return n;
    function visualFilter(fl) {
      if (!fl?.visual) return null;
      return visual.raycastFirst(ray, THREE.DoubleSide, 0, l + 50, fl.visual);
    }
  };

  const modesFull = opts.modes ?? ['walk', 'run', 'fly', 'flyfast', 'flyroof'];
  const angles = opts.angles ?? 16;

  // ---- heroes
  if (want('hero')) {
    for (const h of heroes) {
      if (opts.hero && !opts.hero.includes(h.slug)) continue;
      const c = h.box.getCenter(new THREE.Vector3());
      const size = h.box.getSize(new THREE.Vector3());
      const R = Math.hypot(size.x, size.z) / 2 + 30;
      const cx = c.x, cy = -c.z;
      const filter = { visual: (id) => id === h.id, collider: (id) => id === h.id };
      for (let k = 0; k < angles; k++) {
        const ang = (k / angles) * Math.PI * 2;
        const tall = h.box.max.y - ground(cx, cy); // roof height over the grade at the centre
        approach('hero', h.slug, cx + Math.cos(ang) * R, cy + Math.sin(ang) * R, cx, cy, filter, modesFull,
          { fly: 1, flyfast: Math.max(1, size.y * 0.5), flyroof: [0.6, 0.85].map((f) => Math.max(4, tall * f)) });
      }
    }
  }

  // ---- procedural buildings: the nearest to campus centre that are not heroes
  if (want('procedural')) {
    const heroIds = new Set(heroes.map((h) => h.id.slice(6)));
    const list = bjson.buildings.filter((bd) => !bd.model && !heroIds.has(bd.id) && bd.parts?.length)
      .map((bd) => {
        const ring = bd.parts[0].outer;
        let sx = 0, sy = 0; for (const p of ring) { sx += p[0]; sy += p[1]; }
        return { id: bd.id, name: bd.name, x: sx / ring.length, y: sy / ring.length, ring };
      })
      .filter((bd) => Math.hypot(bd.x - 60, bd.y + 150) < 320)
      .sort((p, q) => Math.hypot(p.x - 60, p.y + 150) - Math.hypot(q.x - 60, q.y + 150))
      .slice(0, opts.procedural ?? 30);
    for (const bd of list) {
      let R = 0; for (const p of bd.ring) R = Math.max(R, Math.hypot(p[0] - bd.x, p[1] - bd.y));
      const filter = { collider: (id) => id === 'procedural' };
      for (let k = 0; k < 8; k++) {
        const ang = (k / 8) * Math.PI * 2;
        approach('procedural', 'procedural', bd.x + Math.cos(ang) * (R + 20), bd.y + Math.sin(ang) * (R + 20), bd.x, bd.y, filter, ['walk', 'run', 'flyfast'], { flyfast: 2 });
      }
    }
  }

  // ---- landscape lines (walls, fences, railings, hedges, planter edges): perpendicular from both sides
  if (want('landscape')) {
    const tall = land.lines.filter((ln) => (ln.height ?? 0) >= 0.5 && ln.type !== 'curb' && ln.type !== 'lawn_edge');
    for (const ln of tall.slice(0, opts.lines ?? 80)) {
      const p = ln.path;
      const i = Math.floor((p.length - 1) / 2);
      const p0 = p[i], p1 = p[i + 1] ?? p[i - 1];
      const mx = (p0[0] + p1[0]) / 2, my = (p0[1] + p1[1]) / 2;
      const dx = p1[0] - p0[0], dy = p1[1] - p0[1], l = Math.hypot(dx, dy) || 1;
      const nx = -dy / l, ny = dx / l;
      const filter = { collider: (id) => id === 'landscape' };
      for (const s of [1, -1]) approach('landscape', ln.type, mx + nx * s * 6, my + ny * s * 6, mx, my, filter, ['walk', 'run', 'flyfast'], { flyfast: 0.3 });
    }
    // site objects at least 0.5 m tall (planters, kiosks, bus shelters, benches, bollards)
    const objs = land.objects.filter((o) => /planter|bollard|bench|kiosk|bus_shelter|electrical_box|info_board|picnic|trash/.test(o.type)).slice(0, opts.objects ?? 40);
    for (const o of objs) {
      for (let k = 0; k < 4; k++) {
        const ang = (k / 4) * Math.PI * 2 + 0.3;
        approach('object', o.type, o.x + Math.cos(ang) * 5, o.y + Math.sin(ang) * 5, o.x, o.y, { collider: (id) => id === 'landscape' }, ['walk', 'run'], {});
      }
    }
    // steps and ramps: walk up and down the middle; they must climb (no wall) and never tunnel
    for (const st of [...land.steps.map((s) => ({ ...s, kind: 'steps' })), ...(land.ramps ?? []).map((s) => ({ ...s, kind: 'ramp' }))]) {
      const bx = (st.bottom[0][0] + st.bottom[1][0]) / 2, by = (st.bottom[0][1] + st.bottom[1][1]) / 2;
      const tx = (st.top[0][0] + st.top[1][0]) / 2, ty = (st.top[0][1] + st.top[1][1]) / 2;
      const l = Math.hypot(tx - bx, ty - by), ux = (tx - bx) / l, uy = (ty - by) / l;
      for (const [mode, up] of [['walk', true], ['walk', false], ['run', true], ['run', false]]) {
        const sx = up ? bx - ux * 2 : tx + ux * 2, sy = up ? by - uy * 2 : ty + uy * 2;
        const hd = bearing(up ? ux : -ux, up ? uy : -uy);
        const res = runPath({ cat: st.kind, target: st.id.split(':')[1] ?? st.id, x: sx, y: sy, heading: hd, mode, frames: Math.ceil((l + 4) / SPEED[mode] / DT) });
        const r = row(st.kind, st.id.split(':')[1] ?? st.id);
        if (!res.skipped && res.travelled < l + 2) r.blocked++;
      }
    }
  }

  // ---- bridges: along the deck both ways (must stay on it), across into the parapets
  if (want('bridges')) {
    for (const br of bridgesJson.bridges) {
      const p = br.path;
      if (!p || p.length < 2) continue;
      const a0 = p[0], a1 = p[p.length - 1];
      const L = Math.hypot(a1[0] - a0[0], a1[1] - a0[1]);
      for (const [from, to] of [[a0, a1], [a1, a0]]) {
        const hd = bearing(to[0] - from[0], to[1] - from[1]);
        const ux = (to[0] - from[0]) / L, uy = (to[1] - from[1]) / L;
        const res = runPath({ cat: 'bridge', target: br.name || br.id, x: from[0] + ux * 1, y: from[1] + uy * 1, heading: hd, mode: 'run', frames: Math.ceil((L - 2) / 4.5 / DT) });
        void res;
      }
      // into each parapet at mid-span
      const m = p[Math.floor(p.length / 2)], m1 = p[Math.min(p.length - 1, Math.floor(p.length / 2) + 1)];
      const dx = m1[0] - m[0], dy = m1[1] - m[1], l = Math.hypot(dx, dy) || 1;
      const nx = -dy / l, ny = dx / l;
      for (const s of [1, -1]) {
        for (const mode of ['walk', 'run']) {
          const deckZ = m[2];
          const startZ = Number.isFinite(deckZ) ? deckZ : ground(m[0], m[1]);
          keys([]);
          player.fly = false;
          // stand on the deck centre (the ground probe snaps down onto it), then walk sideways into the parapet
          const hd = bearing(nx * s, ny * s);
          player.spawn(m[0], m[1], hd);
          player.feet.y = startZ + 0.3;
          for (let i = 0; i < 3; i++) player.update(DT);
          player.fly = false;
          keys(mode === 'walk' ? ['KeyW'] : ['KeyW', 'ShiftLeft']);
          let tunnel = null;
          for (let i = 0; i < Math.ceil(((br.width ?? 8) / 2 + 3) / SPEED[mode] / DT); i++) {
            const prev = player.feet.clone();
            player.update(DT);
            steps++;
            a.set(prev.x, prev.y + 1.0, prev.z); b.set(player.feet.x, player.feet.y + 1.0, player.feet.z);
            if (!tunnel) tunnel = crosses(player.collider, a, b);
          }
          keys([]);
          const r = row('bridge-parapet', br.name || br.id);
          r.runs++;
          const fell = player.feet.y < startZ - 1.0;
          if (tunnel || fell) {
            r.failed++; if (tunnel) r.tunnel++;
            if (fell) r.under++;
            if (failures.length < (opts.maxFailures ?? 60)) failures.push({ cat: 'bridge-parapet', target: br.name || br.id, mode, at: [m[0], m[1]], fell, tunnel: tunnel ? tunnel.cmBody : undefined, endZ: +player.feet.y.toFixed(2), deckZ: startZ });
          }
        }
      }
    }
  }

  // ---- trees: into trunks from four sides
  if (want('trees')) {
    const near = trees.filter((t) => Math.hypot(t.x - 60, t.y + 150) < 260 && t.r > 2).slice(0, opts.trees ?? 60);
    for (const t of near) {
      for (let k = 0; k < 4; k++) {
        const ang = (k / 4) * Math.PI * 2 + 0.2;
        const sx = t.x + Math.cos(ang) * 4, sy = t.y + Math.sin(ang) * 4;
        for (const mode of ['walk', 'run', 'flyfast']) {
          const back = mode === 'flyfast' ? 30 : 4;
          const px = t.x + Math.cos(ang) * back, py = t.y + Math.sin(ang) * back;
          void sx; void sy;
          runPath({ cat: 'tree', target: 'trunks', x: px, y: py, heading: bearing(t.x - px, t.y - py), mode, alt: 1.0, frames: Math.ceil((back / SPEED[mode] + 1.5) / DT) });
        }
      }
    }
  }

  // ---- named passages: walk them end to end; they must be passable at eye height without popping up
  const passages = [];
  if (want('passage')) {
    for (const ps of opts.passages ?? []) {
      for (const mode of ['walk', 'run']) {
        const L = Math.hypot(ps.to[0] - ps.from[0], ps.to[1] - ps.from[1]);
        const hd = bearing(ps.to[0] - ps.from[0], ps.to[1] - ps.from[1]);
        const frames = Math.ceil((L / SPEED[mode] + 1) / DT);
        keys([]);
        player.fly = false;
        player.spawn(ps.from[0], ps.from[1], hd);
        keys(mode === 'walk' ? ['KeyW'] : ['KeyW', 'ShiftLeft']);
        let maxAbove = 0, minHead = Infinity, tunnel = null, eyeMin = Infinity, progress = 0, lateral = 0;
        const ux = (ps.to[0] - ps.from[0]) / L, uy = (ps.to[1] - ps.from[1]) / L;
        const trace = [];
        for (let i = 0; i < frames; i++) {
          const prev = player.feet.clone();
          player.update(DT);
          steps++;
          const f = player.feet;
          const ex = f.x - ps.from[0], ey = -f.z - ps.from[1];
          const along = ex * ux + ey * uy;
          if (along > L + 0.5) break;
          progress = Math.max(progress, along);
          lateral = Math.max(lateral, Math.abs(-ex * uy + ey * ux));
          const above = f.y - terrain.heightAt(f.x, -f.z);
          if (above > maxAbove) maxAbove = above;
          a.set(prev.x, prev.y + 1.2, prev.z); b.set(f.x, f.y + 1.2, f.z);
          if (!tunnel) tunnel = crosses(player.collider, a, b);
          // clearance over the eye
          ray.origin.set(f.x, f.y + 1.65, f.z); ray.direction.set(0, 1, 0);
          const up = player.collider.raycastFirst(ray, THREE.DoubleSide, 0, 30);
          if (up) minHead = Math.min(minHead, up.distance);
          eye.set(f.x, f.y + 1.65, f.z);
          if (i % 3 === 0) eyeMin = Math.min(eyeMin, nearest(player.collider, eye, 0.3), nearest(visual, eye, 0.3));
          if (i % 15 === 0) trace.push([+f.x.toFixed(1), +(-f.z).toFixed(1), +f.y.toFixed(2), +above.toFixed(2)]);
        }
        keys([]);
        const ok = progress >= L - 0.3 && lateral < 1.2 && !tunnel && maxAbove < (ps.maxAbove ?? 0.6);
        passages.push({ name: ps.name, mode, length: +L.toFixed(1), progress: +progress.toFixed(2), lateral: +lateral.toFixed(2), ok,
          maxFeetAboveTerrain: +maxAbove.toFixed(2), minHeadroomOverEye: Number.isFinite(minHead) ? +minHead.toFixed(2) : null,
          eyeNear: Number.isFinite(eyeMin) ? +eyeMin.toFixed(2) : null, tunnel: tunnel ? tunnel.cmBody : null, trace });
      }
    }
  }

  keys([]);
  player.requireLock = requireLock;
  const table = [...rows.values()].map((r) => ({ ...r, eyeNear: Number.isFinite(r.eyeNear) ? +r.eyeNear.toFixed(3) : null }));
  const severity = (f) => (f.tunnel ? 0 : f.under ? 1 : f.visual ? 2 : f.trunk ? 3 : f.fell ? 1 : 4);
  failures.sort((p, q) => severity(p) - severity(q));
  failures.length = Math.min(failures.length, opts.maxFailures ?? 80);
  const totals = table.reduce((t, r) => { for (const k of ['runs', 'tunnel', 'visual', 'enclosed', 'under', 'trunk', 'failed', 'blocked']) t[k] = (t[k] ?? 0) + r[k]; return t; }, {});
  return {
    controller: player.motor ? 'swept capsule' : 'legacy',
    table, totals, failures, passages, skippedStarts: skipped,
    steps, ms: Math.round(performance.now() - t0), updateMsAvg: +(updateMs / Math.max(1, steps)).toFixed(3), updateMsMax: +maxUpdateMs.toFixed(2),
  };
}

/** Free height map around a point: per cell, the walkable floor and the clearance above it (for finding passages). */
export function clearanceMap(app, { x, y, w = 40, h = 40, cell = 1 }) {
  const { player, terrain } = app;
  const ray = new THREE.Ray();
  const out = [];
  for (let j = 0; j < h / cell; j++) {
    let line = '';
    for (let i = 0; i < w / cell; i++) {
      const px = x - w / 2 + i * cell, py = y + h / 2 - j * cell;
      const g = terrain.heightAt(px, py);
      // floor: highest surface within 0.4 m above the terrain, else the terrain
      let floor = g;
      ray.origin.set(px, g + 0.4, -py);
      const f = player.collider.raycastFirst(ray, THREE.DoubleSide, 0, 1);
      if (f) floor = Math.max(g, f.point.y);
      ray.origin.set(px, floor + 0.05, -py); ray.direction.set(0, 1, 0);
      const up = player.collider.raycastFirst(ray, THREE.DoubleSide, 0, 40);
      const clear = up ? up.distance : 99;
      // '.' open sky, digit = clearance in metres (9 = 9+), '#' = blocked (< 1.85 m)
      line += !up ? '.' : clear < 1.85 ? '#' : String(Math.min(9, Math.floor(clear)));
    }
    out.push(line);
  }
  return out;
}

export { DT };
