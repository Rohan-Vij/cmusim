import * as THREE from 'three';
import type { ActorContext, ActorFactory, ActorInstance } from './actors';
import type { Actor } from './shots';
import type { ActorPose } from './timeline';

/**
 * The real Fence (src/fence, D2) as a cinematic actor: a fresh coat goes onto it as a painter walks along it.
 *
 * The paint is a pure function of the actor's pose (so of shot time): the actor follows the same path at the same
 * speed as the painter, the wet edge is the painter's position projected onto the fence plus `lead` metres, and
 * every stroke left of the edge is on. Strokes go straight into the fence's confirmed atlas (atlas.apply, the
 * renderer's own splat pass); a seek backwards resets the atlas to the base coat and replays. Nothing is sent to the
 * shared 'fence' key. A small mist of the paint colour flies from the painter's hand to the edge while it moves.
 *
 * shots.json:
 *   { "id": "fence", "kind": "fence", "path": <the painter's path>, "speed": <the painter's speed>,
 *     "paint": { "rail": "#c41230", "post": "#f4f1ea" }, "lead": 0.35 }
 * Without a path, `progress: [from, to]` (0..1 along the fence) runs over the shot instead.
 */
export interface FenceLike {
  atlas: { reset(base: { rail: number; post: number }): void; apply(op: StrokeLike): void };
  layout: {
    spec: { length: number; bays: number; rail?: { centers: number[] } };
    islands: { id: number; kind: 'post' | 'rail'; index: number; rail?: number; x: number; y: number; w: number; h: number }[];
  };
  placement: { center: number[]; bearing: number; base?: { rail: string; post: string } };
  toWorld(x: number, y: number, z: number, out?: THREE.Vector3): THREE.Vector3;
}

interface StrokeLike { t: 's'; id: string; i: number; c: number; r: number; p: number[] }

const PT = 4; // quarter texels (src/fence/core.ts PT_SCALE)
const hex = (s: string | undefined, d: number) => (s ? parseInt(s.replace('#', ''), 16) & 0xffffff : d);

/** the coat as strokes, each tagged with the along-fence position (m, 0 = middle) where it lands */
function coat(f: FenceLike, rail: number, post: number): { s: number; op: StrokeLike }[] {
  const { length, bays } = f.layout.spec;
  const bay = length / bays;
  const postAt = (k: number) => -length / 2 + k * bay;
  const out: { s: number; op: StrokeLike }[] = [];
  let n = 0;
  const R = 34;
  for (const isl of f.layout.islands) {
    if (isl.kind === 'rail') {
      // ~0.5 m columns along the bay, a few horizontal passes round the rail each
      const cols = Math.max(1, Math.round(isl.w / 80));
      const bands = Math.max(2, Math.ceil(isl.h / (R * 1.15)));
      for (let c = 0; c < cols; c++) {
        const x0 = isl.x + (isl.w * c) / cols - (c ? 6 : -2), x1 = isl.x + (isl.w * (c + 1)) / cols + (c < cols - 1 ? 6 : -2);
        for (let b = 0; b < bands; b++) {
          const y = isl.y + ((b + 0.5) * isl.h) / bands;
          const p: number[] = [];
          const steps = Math.max(2, Math.ceil((x1 - x0) / 18));
          for (let k = 0; k <= steps; k++) {
            const x = x0 + ((x1 - x0) * k) / steps;
            const wob = Math.sin(k * 1.7 + b * 2.1 + c) * R * 0.18;
            p.push(Math.round(x * PT), Math.round(Math.min(isl.y + isl.h - 2, Math.max(isl.y + 2, y + wob)) * PT));
          }
          out.push({ s: postAt(isl.index) + (bay * (c + 0.5)) / cols, op: { t: 's', id: `cine-${n++}`, i: isl.id, c: rail, r: R, p } });
        }
      }
    } else {
      // posts: vertical passes all the way round, twice (the second offset by half a column) for an opaque coat
      const cols = Math.max(2, Math.ceil(isl.w / (R * 1.1)));
      for (let c = 0; c < cols * 2; c++) {
        const x = isl.x + (((c % cols) + 0.5 + (c >= cols ? 0.5 : 0)) * isl.w) / cols;
        const p: number[] = [];
        const steps = Math.max(2, Math.ceil(isl.h / 20));
        for (let k = 0; k <= steps; k++) {
          const y = isl.y + 2 + ((isl.h - 4) * k) / steps;
          p.push(Math.round((x + Math.sin(k * 1.3 + c) * R * 0.15) * PT), Math.round(y * PT));
        }
        out.push({ s: postAt(isl.index), op: { t: 's', id: `cine-${n++}`, i: isl.id, c: post, r: R, p } });
      }
    }
  }
  out.sort((a, b) => a.s - b.s || a.op.i - b.op.i);
  return out;
}

const MIST = 90;

export function fencePainterFactory(fence: FenceLike): ActorFactory {
  return (actor: Actor, ctx: ActorContext): ActorInstance => {
    const j = actor.json as Actor['json'] & { paint?: { rail?: string; post?: string }; lead?: number };
    const base = { rail: hex(fence.placement.base?.rail, 0x2b4fa3), post: hex(fence.placement.base?.post, 0x3c9a4a) };
    const railC = hex(j.paint?.rail, 0xc41230), postC = hex(j.paint?.post, 0xf4f1ea);
    const strokes = coat(fence, railC, postC);
    const L = fence.layout.spec.length;
    const brg = (fence.placement.bearing * Math.PI) / 180;
    const ux = Math.sin(brg), uy = Math.cos(brg);
    const [cx, cy] = fence.placement.center;
    const lead = j.lead ?? 0.35;
    let applied = 0;
    fence.atlas.reset(base);

    // mist: points from the hand to the wet edge, recycled; positions are a function of time
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(MIST * 3);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
    const mat = new THREE.PointsMaterial({ color: railC, size: 0.06, transparent: true, opacity: 0.6, depthWrite: false });
    const mist = new THREE.Points(geo, mat);
    mist.frustumCulled = false;
    mist.visible = false;
    const root = new THREE.Group();
    root.add(mist);
    const hand = new THREE.Vector3(), edge = new THREE.Vector3();
    const hash = (i: number, k: number) => { const s = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return s - Math.floor(s); };

    const edgeAt = (pose: ActorPose, local: number) => {
      if (actor.path) {
        const x = pose.pos[0], y = -pose.pos[2];
        return (x - cx) * ux + (y - cy) * uy + lead;
      }
      const pr = j.progress ?? [0, 1];
      const u = Math.min(Math.max(local / Math.max(ctx.shot.duration, 1e-3), 0), 1);
      return -L / 2 + L * (pr[0] + (pr[1] - pr[0]) * u);
    };

    return {
      object: root,
      update(pose, local) {
        const e = edgeAt(pose, local);
        let want = 0;
        while (want < strokes.length && strokes[want].s <= e) want++;
        if (want < applied) { fence.atlas.reset(base); applied = 0; }
        for (; applied < want; applied++) fence.atlas.apply(strokes[applied].op);
        // mist while the painter moves along the fence
        const on = !!actor.path && pose.moving && e > -L / 2 && e < L / 2 + lead;
        mist.visible = on;
        if (!on) return;
        mat.color.setHex(railC);
        // the wet edge on the fence's south face at upper-rail height; the can a quarter of the way out from the chest
        fence.toWorld(e - lead * 0.5, 0.72, 0.2, edge);
        hand.set(pose.pos[0], pose.pos[1] + 1.25, pose.pos[2]).lerp(edge, 0.25);
        for (let i = 0; i < MIST; i++) {
          // particle i lives 0.25 s and is reborn with a new jitter (a hash of its index and generation)
          const life = 0.25, period = life;
          const age = ((local + (i / MIST) * period) % period) / period;
          const sx = (hash(i, Math.floor((local + (i / MIST) * period) / period)) - 0.5) * 0.35;
          const sy = (hash(i + 7, Math.floor((local + (i / MIST) * period) / period)) - 0.5) * 0.3;
          const o = i * 3;
          pos[o] = hand.x + (edge.x - hand.x) * age + sx * age * ux;
          pos[o + 1] = hand.y + (edge.y - hand.y) * age + sy * age;
          pos[o + 2] = hand.z + (edge.z - hand.z) * age - sx * age * uy;
        }
        (geo.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
      },
      dispose() {
        // leave the finished coat on: later shots see the painted Fence
        for (; applied < strokes.length; applied++) fence.atlas.apply(strokes[applied].op);
        geo.dispose();
        mat.dispose();
        root.removeFromParent();
      },
    };
  };
}

/** Paint the whole coat (the state every shot but the painting one sees). */
export function paintFenceFinished(fence: FenceLike, paint?: { rail?: string; post?: string }) {
  const base = { rail: hex(fence.placement.base?.rail, 0x2b4fa3), post: hex(fence.placement.base?.post, 0x3c9a4a) };
  fence.atlas.reset(base);
  for (const s of coat(fence, hex(paint?.rail, 0xc41230), hex(paint?.post, 0xf4f1ea))) fence.atlas.apply(s.op);
}

// ------------------------------------------------------------------ a student spray-painting the Fence

/**
 * kind 'sprayer': a student facing the Fence with a can, spraying it in passes (the avatar's 'spray' clip, pinned to
 * shot time), a spray cone from the nozzle to where it lands, and the paint going on there.
 *
 *   { "id": "painter", "kind": "sprayer", "at": [x, y], "heading": 15.2, "color": "#c41230",
 *     "amp": 0.5, "phase": 0.2, "costume": "s2h2", "prepaint": [[-8.25, -1.9]] }
 *
 * The student stands at `at` facing `heading` (towards the Fence). The sweep is centred on `at` projected onto the
 * Fence, `amp` metres either way, on the face the student stands in front of. The aim follows the clip: one loop
 * of SPRAY_PERIOD s is two passes, to the student's right along the upper rail and back along the lower one
 * (blender/characters/src/build_student.py pose_spray: offset sin(2 pi p), band tanh(3 cos(2 pi p)) / tanh(3)), and
 * `phase` (s) shifts the clip. The paint is short strokes along each pass in time order, through the atlas's own
 * splat pass: spray discs with their flow, so a second pass over the first builds the coat up. Sprayers in a shot
 * share one replay (a seek back resets the atlas and replays it), and `prepaint` ranges (along-Fence metres,
 * 0 = the middle) get a full coat before the shot: the work already done. After the shot the Fence gets its
 * finished coat back (paintFenceFinished), as every other shot sees it.
 */
export const SPRAY_PERIOD = 1.6;
const SPRAY_STEP = 1 / 60;
/** samples per stroke (0.1 s): short enough that the wet edge keeps up with the cone */
const SPRAY_CHUNK = 6;
/** nozzle radius, texels (0.25 m) */
const SPRAY_R = 40;
/** |band| above this: the can is on a rail (it turns round in between) */
const SPRAY_ON = 0.8;
const SPRAY_N = 160;
/** the rail's half thickness: its face in front of the centreline (m) */
const RAIL_FACE = 0.17;

interface SprayJob { t: number; op: StrokeLike }
interface SprayReplay { shot: unknown; jobs: SprayJob[]; pre: StrokeLike[]; applied: number; last: number; users: number; sorted: boolean }
let replay: SprayReplay | null = null;

/** the aim at clip phase u (loops): along-Fence offset x (-1..1, + = the student's right) and band (-1 lower … 1 upper rail) */
export function sprayAim(u: number): { x: number; band: number } {
  const a = 2 * Math.PI * u;
  return { x: Math.sin(a), band: Math.tanh(3 * Math.cos(a)) / Math.tanh(3) };
}

const baseCoat = (f: FenceLike) => ({ rail: hex(f.placement.base?.rail, 0x2b4fa3), post: hex(f.placement.base?.post, 0x3c9a4a) });

export function sprayerFactory(fence: FenceLike): ActorFactory {
  return async (actor: Actor, ctx: ActorContext): Promise<ActorInstance> => {
    const j = actor.json as Actor['json'] & { amp?: number; phase?: number; prepaint?: number[][]; costume?: string };
    const { createAvatar } = await import('../avatar');
    const av = createAvatar({ name: '', costume: j.costume ?? 's2h2' });
    const colour = hex(j.color, 0xc41230);
    const { length: L, bays } = fence.layout.spec;
    const bay = L / bays;
    const centers = fence.layout.spec.rail?.centers ?? [0.47, 0.82];
    const lo = centers[0], hi = centers[centers.length - 1];
    const brg = (fence.placement.bearing * Math.PI) / 180;
    const ux = Math.sin(brg), uy = Math.cos(brg); // along the Fence (its frame's +x)
    const nx = -uy, ny = ux; // to its right-hand side (+z, the south face): the bearing + 90
    const [cx, cy] = fence.placement.center;
    const ax = actor.at ? actor.at[0] : cx, ay = actor.at ? -actor.at[2] : cy;
    const s0 = (ax - cx) * ux + (ay - cy) * uy;
    // +1: in front of the +z face, facing -z (the student's right is then the Fence's +x); -1: the other side
    const side = (ax - cx) * nx + (ay - cy) * ny >= 0 ? 1 : -1;
    const amp = j.amp ?? 0.5;
    const off = j.phase ?? 0;
    const railIsland = (r: number, b: number) => fence.layout.islands.find((i) => i.kind === 'rail' && i.rail === r && i.index === b) ?? null;
    const face = side > 0 ? 0.25 : 0.75; // arc fraction round the rail section: the front (+z) or the back
    const aimAt = (t: number) => sprayAim((t + off) / SPRAY_PERIOD);

    // ---- this student's strokes, in time order, into the shot's shared replay
    if (!replay || replay.shot !== ctx.shot) {
      replay = { shot: ctx.shot, jobs: [], pre: [], applied: 0, last: -1, users: 0, sorted: false };
      fence.atlas.reset(baseCoat(fence));
    }
    const rp = replay;
    rp.users++;
    rp.sorted = false;
    let n = 0;
    let pts: number[] = [];
    let isl: { id: number; x: number; y: number; w: number; h: number } | null = null;
    const flush = (t: number) => {
      if (isl && pts.length >= 4) rp.jobs.push({ t, op: { t: 's', id: `spray-${actor.id}-${n++}`, i: isl.id, c: colour, r: SPRAY_R, p: pts } });
      pts = [];
      isl = null;
    };
    const total = Math.ceil(ctx.shot.duration / SPRAY_STEP) + 1;
    for (let k = 0; k < total; k++) {
      const t = k * SPRAY_STEP;
      const a = aimAt(t);
      const s = s0 + side * a.x * amp;
      const b = Math.floor((s + L / 2) / bay);
      const target = Math.abs(a.band) > SPRAY_ON && b >= 0 && b < bays ? railIsland(a.band > 0 ? centers.length - 1 : 0, b) : null;
      if (target !== isl || pts.length / 2 > SPRAY_CHUNK) {
        // a full chunk: the next stroke starts where this one ended, so the line stays continuous
        const keep = target && target === isl ? pts.slice(-2) : null;
        flush(t);
        if (keep) { isl = target; pts = keep; }
      }
      if (!target) continue;
      isl = target;
      const fx = Math.min(Math.max((s - (-L / 2 + b * bay)) / bay, 0.004), 0.996);
      const wob = Math.sin(t * 7.3 + off * 3.1) * 4;
      pts.push(Math.round((target.x + fx * target.w) * PT), Math.round((target.y + face * target.h + wob) * PT));
    }
    flush(ctx.shot.duration);
    for (const [a, b] of j.prepaint ?? []) {
      for (const st of coat(fence, colour, 0xf4f1ea)) if (st.s >= a && st.s < b) rp.pre.push({ ...st.op, id: `${st.op.id}-${actor.id}` });
    }
    const advance = (local: number) => {
      if (!rp.sorted) { rp.jobs.sort((p, q) => p.t - q.t); rp.sorted = true; }
      if (local < rp.last) { fence.atlas.reset(baseCoat(fence)); rp.applied = 0; rp.last = -1; }
      if (rp.last === -1) for (const op of rp.pre) fence.atlas.apply(op);
      while (rp.applied < rp.jobs.length && rp.jobs[rp.applied].t <= local + 1e-6) fence.atlas.apply(rp.jobs[rp.applied++].op);
      rp.last = local;
    };

    // ---- the can and the spray
    const root = new THREE.Group();
    root.add(av.object);
    const can = new THREE.Group();
    const metal = new THREE.MeshStandardMaterial({ color: 0xd4d4d4, roughness: 0.28, metalness: 0.85 });
    const paintMat = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.55 });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.033, 0.033, 0.19, 14), metal);
    const label = new THREE.Mesh(new THREE.CylinderGeometry(0.0336, 0.0336, 0.09, 14, 1, true), paintMat);
    const capM = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.027, 0.035, 12), paintMat);
    capM.position.y = 0.112;
    can.add(body, label, capM);
    can.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(SPRAY_N * 3);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
    const mistMat = new THREE.PointsMaterial({ color: colour, size: 0.02, transparent: true, opacity: 0.85, depthWrite: false });
    const mist = new THREE.Points(geo, mistMat);
    mist.frustumCulled = false;
    const coneGeo = new THREE.ConeGeometry(1, 1, 24, 1, true);
    coneGeo.translate(0, -0.5, 0); // apex at the origin, opening along -y
    const coneMat = new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity: 0.14, depthWrite: false, side: THREE.DoubleSide });
    const cone = new THREE.Mesh(coneGeo, coneMat);
    cone.frustumCulled = false;
    root.add(can, mist, cone);

    const state = { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk' as const, speed: 0 };
    const hand = new THREE.Vector3(), fore = new THREE.Vector3(), dir = new THREE.Vector3(), up = new THREE.Vector3();
    const nozzle = new THREE.Vector3(), hit = new THREE.Vector3(), tmp = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
    const m4 = new THREE.Matrix4(), Y = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);
    const hash = (i: number, k: number) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
    const fenceY = (x: number, y: number) => ctx.ground(x, y); // the rails follow the ground between the posts

    return {
      object: root,
      update(pose, local) {
        advance(local);
        state.position.set(pose.pos[0], pose.pos[1], pose.pos[2]);
        state.heading = -(pose.heading * Math.PI) / 180;
        av.update(state as unknown as Parameters<typeof av.update>[0], 'spray', 0);
        av.pose('spray', local + off);
        const hb = av.bone('hand_R'), fb = av.bone('forearm_R');
        if (!hb || !fb) { can.visible = mist.visible = cone.visible = false; return; }
        hb.updateWorldMatrix(true, false);
        fb.updateWorldMatrix(true, false);
        hand.setFromMatrixPosition(hb.matrixWorld);
        fore.setFromMatrixPosition(fb.matrixWorld);
        dir.subVectors(hand, fore).normalize(); // along the forearm, to the fingers
        // the can in the fist: upright (square to the forearm), nozzle on top
        up.copy(Y).addScaledVector(dir, -Y.dot(dir)).normalize();
        can.position.copy(hand).addScaledVector(dir, 0.07).addScaledVector(up, -0.02);
        m4.makeBasis(tmp.crossVectors(up, dir).normalize(), up, dir);
        can.quaternion.setFromRotationMatrix(m4);
        can.visible = true;
        nozzle.copy(can.position).addScaledVector(up, 0.125).addScaledVector(dir, 0.02);
        // where it lands: the aim's point on the rail face (the band picks the rail)
        const a = aimAt(local);
        const on = Math.abs(a.band) > SPRAY_ON;
        mist.visible = cone.visible = on;
        if (!on) return;
        const s = s0 + side * a.x * amp;
        fence.toWorld(s, 0, side * RAIL_FACE, hit);
        hit.y = fenceY(hit.x, -hit.z) + (a.band > 0 ? hi : lo);
        const d = nozzle.distanceTo(hit);
        dir.subVectors(hit, nozzle).normalize();
        cone.position.copy(nozzle);
        cone.quaternion.setFromUnitVectors(DOWN, dir);
        cone.scale.set(0.11, d, 0.11);
        // droplets: each crosses from the nozzle to the surface in 0.16 s, spreading to the cone's radius
        e1.crossVectors(dir, Math.abs(dir.y) > 0.9 ? tmp.set(1, 0, 0) : Y).normalize();
        e2.crossVectors(dir, e1);
        const life = 0.16;
        for (let i = 0; i < SPRAY_N; i++) {
          const ph = local / life + i / SPRAY_N;
          const age = ph - Math.floor(ph), gen = Math.floor(ph);
          const r = Math.sqrt(hash(i, gen)) * 0.11 * age, th = hash(i + 31, gen) * Math.PI * 2;
          const c = Math.cos(th) * r, sn = Math.sin(th) * r, o = i * 3;
          pos[o] = nozzle.x + (hit.x - nozzle.x) * age + e1.x * c + e2.x * sn;
          pos[o + 1] = nozzle.y + (hit.y - nozzle.y) * age + e1.y * c + e2.y * sn;
          pos[o + 2] = nozzle.z + (hit.z - nozzle.z) * age + e1.z * c + e2.z * sn;
        }
        (geo.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
      },
      dispose() {
        if (--rp.users <= 0) {
          if (replay === rp) replay = null;
          paintFenceFinished(fence);
        }
        av.dispose();
        for (const g of [body.geometry, label.geometry, capM.geometry, geo, coneGeo]) g.dispose();
        for (const mt of [metal, paintMat, mistMat, coneMat]) mt.dispose();
        root.removeFromParent();
      },
    };
  };
}
