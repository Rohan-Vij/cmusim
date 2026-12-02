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
  layout: { spec: { length: number; bays: number }; islands: { id: number; kind: 'post' | 'rail'; index: number; x: number; y: number; w: number; h: number }[] };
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
