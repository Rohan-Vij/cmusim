import * as THREE from 'three';
import type { AvatarModule, PlayerState } from './contracts';
import type { Actor, Shot } from './shots';
import type { ActorPose } from './timeline';

/**
 * Actors in a shot (buggies, people, the Fence being painted): a registry of factories by `kind`, with
 * placeholders for the features still in flight. A feature registers the real thing with
 * `cmusim.cinematic.registerActor(kind, factory)` (or src/cinematic/index.ts finds src/avatar/index.ts on
 * its own); the final capture then shows it with no change to scripts/cinematic/shots.json.
 * Actors are driven as a pure function of shot time (src/cinematic/timeline.ts actorPose()).
 */
export interface ActorContext {
  scene: THREE.Scene;
  shot: Shot;
  ground(x: number, y: number): number;
  /** the shot camera (camera-facing effects such as the swing web) */
  camera?: THREE.Camera;
}

export interface ActorInstance {
  object: THREE.Object3D;
  /** place the actor for shot-local time `local` */
  update(pose: ActorPose, local: number, dt: number): void;
  dispose(): void;
}

export type ActorFactory = (actor: Actor, ctx: ActorContext) => ActorInstance | Promise<ActorInstance>;

const registry = new Map<string, ActorFactory>();
const real = new Set<string>();

/** register a real implementation (replaces the placeholder for that kind) */
export function registerActor(kind: string, factory: ActorFactory) {
  registry.set(kind, factory);
  real.add(kind);
}

export const isPlaceholder = (kind: string) => !real.has(kind);

export async function createActor(actor: Actor, ctx: ActorContext): Promise<ActorInstance> {
  const f = registry.get(actor.kind) ?? PLACEHOLDERS[actor.kind] ?? markerActor;
  const inst = await f(actor, ctx);
  inst.object.name = `cinematic-actor:${actor.id}`;
  inst.object.userData.dynamic = true; // C5
  inst.object.traverse((o) => { o.userData.collider = false; });
  return inst;
}

// ------------------------------------------------------------------ helpers

const rad = (deg: number) => (deg * Math.PI) / 180;
/** compass heading → rotation about +Y for a model whose nose points down -Z (north) */
const yawFor = (heading: number) => -rad(heading);

function std(color: THREE.ColorRepresentation, rough = 0.6, metal = 0): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal });
}

function disposeTree(root: THREE.Object3D) {
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    m.geometry.dispose();
    for (const mat of Array.isArray(m.material) ? m.material : [m.material]) {
      for (const v of Object.values(mat)) if (v instanceof THREE.Texture) v.dispose();
      mat.dispose();
    }
  });
  root.removeFromParent();
}

function shadowy(root: THREE.Object3D) {
  root.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; o.receiveShadow = true; } });
}

// ------------------------------------------------------------------ placeholders

/**
 * CMU buggy stand-in: a low, glossy torpedo (about 2.6 m long, 0.5 m tall) a few centimetres off the
 * road on three small wheels, nose first along the path. The D2 buggy replaces it (kind 'buggy').
 */
function buggyPlaceholder(actor: Actor): ActorInstance {
  const root = new THREE.Group();
  const color = actor.json.color ?? '#c41230';
  // an elongated ellipsoid (no CapsuleGeometry: three.js lives in the main chunk, and a class only this chunk
  // used would be pulled into it, against the main-chunk budget)
  const shell = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12), std(color, 0.25, 0.1));
  shell.scale.set(0.32, 0.24, 1.3);
  shell.position.y = 0.33;
  const canopy = new THREE.Mesh(new THREE.SphereGeometry(0.2, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), std('#141820', 0.08, 0.4));
  canopy.scale.set(1, 0.7, 2.2);
  canopy.position.set(0, 0.48, -0.55);
  const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.02, 2.2), std('#f1eee8', 0.4));
  stripe.position.set(0, 0.56, 0.1);
  const wheelGeo = new THREE.CylinderGeometry(0.1, 0.1, 0.05, 16);
  const wheelMat = std('#1b1b1b', 0.8);
  const wheels: THREE.Mesh[] = [];
  for (const [x, z] of [[0, -1.05], [-0.22, 0.85], [0.22, 0.85]] as const) {
    const w = new THREE.Mesh(wheelGeo, wheelMat);
    w.rotation.z = Math.PI / 2;
    w.position.set(x, 0.1, z);
    wheels.push(w);
    root.add(w);
  }
  root.add(shell, canopy, stripe);
  shadowy(root);
  return {
    object: root,
    update(pose) {
      root.position.set(pose.pos[0], pose.pos[1], pose.pos[2]);
      root.rotation.set(0, yawFor(pose.heading), 0);
      for (const w of wheels) w.rotation.x = -pose.travelled / 0.1;
    },
    dispose: () => disposeTree(root),
  };
}

/** A person stand-in (CMU-red hoodie, jeans), swinging its legs by distance travelled. */
function personPlaceholder(actor: Actor): ActorInstance {
  const root = new THREE.Group();
  const hoodie = std(actor.json.color ?? '#b0102a', 0.85);
  const jeans = std('#2b3f66', 0.9);
  const skin = std('#c99a7a', 0.7);
  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), hoodie);
  body.scale.set(0.22, 0.36, 0.16);
  body.position.y = 1.22;
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.11, 16, 12), skin);
  head.position.y = 1.62;
  const hood = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), hoodie);
  hood.position.set(0, 1.63, 0.02);
  const legGeo = new THREE.CylinderGeometry(0.075, 0.065, 0.86, 8);
  legGeo.translate(0, -0.43, 0);
  const legs = [-0.1, 0.1].map((x) => { const l = new THREE.Mesh(legGeo, jeans); l.position.set(x, 0.86, 0); return l; });
  const armGeo = new THREE.CylinderGeometry(0.06, 0.05, 0.6, 8);
  armGeo.translate(0, -0.3, 0);
  const arms = [-0.27, 0.27].map((x) => { const a = new THREE.Mesh(armGeo, hoodie); a.position.set(x, 1.42, 0); return a; });
  root.add(body, head, hood, ...legs, ...arms);
  shadowy(root);
  const pose = actor.json.anim ?? 'walk';
  return {
    object: root,
    update(p, local) {
      root.position.set(p.pos[0], p.pos[1], p.pos[2]);
      root.rotation.set(0, yawFor(p.heading), 0);
      const swing = p.moving ? Math.sin(p.travelled * 3.1) * 0.5 : 0;
      legs[0].rotation.x = swing; legs[1].rotation.x = -swing;
      if (pose === 'paint' || pose === 'spray') {
        // right arm up at the fence, moving with a slow spray rhythm
        arms[1].rotation.set(-1.9 + 0.25 * Math.sin(local * 5.3), 0, 0.15 * Math.sin(local * 2.1));
        arms[0].rotation.x = -0.2;
      } else {
        arms[0].rotation.x = -swing * 0.8; arms[1].rotation.x = swing * 0.8;
      }
    },
    dispose: () => disposeTree(root),
  };
}

/**
 * The Fence stand-in: a thick, many-times-painted slab along the OSM line (path: its two end points), with a
 * fresh coat of CMU red and white lettering spreading over it as `progress` [from, to] runs over the shot.
 * The D2 fence (a shared, server-synced paintable object) replaces it (kind 'fence').
 */
function fencePlaceholder(actor: Actor, ctx: ActorContext): ActorInstance {
  const pts = actor.json.path ?? [];
  const a = pts[0] ?? actor.json.at ?? [0, 0], b = pts[pts.length - 1] ?? [a[0] + 10, a[1]];
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const H = 1.9, T = 0.5;
  const canvas = document.createElement('canvas');
  canvas.width = 1024; canvas.height = 128;
  const g = canvas.getContext('2d')!;
  // layers of old paint: deterministic blobs (seeded), so every capture paints the same fence
  let seed = 1337;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const old = ['#2e6db4', '#f2c230', '#3a9b4c', '#e85d9c', '#ffffff', '#6b3fa0', '#ff7a1a', '#111111'];
  g.fillStyle = '#d9d2c3';
  g.fillRect(0, 0, 1024, 128);
  for (let i = 0; i < 90; i++) {
    g.fillStyle = old[Math.floor(rnd() * old.length)];
    g.beginPath();
    g.ellipse(rnd() * 1024, rnd() * 128, 20 + rnd() * 90, 10 + rnd() * 50, rnd() * 3, 0, Math.PI * 2);
    g.fill();
  }
  const base = g.getImageData(0, 0, 1024, 128);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  const side = std('#cfc6b6', 0.85);
  const face = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.55 });
  // box faces: +x, -x, +y, -y, +z (front, towards the south-east of the line), -z (back)
  const slab = new THREE.Mesh(new THREE.BoxGeometry(len, H, T), [side, side, side, side, face, face]);
  const root = new THREE.Group();
  const cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2;
  const gz = Math.min(ctx.ground(a[0], a[1]), ctx.ground(b[0], b[1]), ctx.ground(cx, cy));
  slab.position.set(0, H / 2, 0);
  root.add(slab);
  root.position.set(cx, gz, -cy);
  root.rotation.y = Math.atan2(b[1] - a[1], b[0] - a[0]); // local +x along a → b (world x east, z = -north)
  shadowy(root);
  const [p0, p1] = [actor.json.progress?.[0] ?? 0, actor.json.progress?.[1] ?? 1];
  let drawn = -1;
  const paint = (p: number) => {
    g.putImageData(base, 0, 0);
    const edge = 1024 * p;
    g.fillStyle = '#c41230';
    g.fillRect(0, 0, edge, 128);
    // a ragged wet edge
    for (let y = 0; y < 128; y += 8) g.fillRect(edge, y, 6 + 10 * Math.abs(Math.sin(y * 0.7 + p * 40)), 8);
    g.save();
    g.beginPath();
    g.rect(0, 0, Math.max(0, edge - 60), 128);
    g.clip();
    g.fillStyle = '#ffffff';
    g.font = 'bold 96px Impact, "Arial Black", sans-serif';
    g.textBaseline = 'middle';
    g.textAlign = 'center';
    g.fillText('CMU SIM', 512, 68);
    g.restore();
    tex.needsUpdate = true;
  };
  paint(p0);
  return {
    object: root,
    update(_pose, local) {
      const p = p0 + (p1 - p0) * Math.min(Math.max(local / Math.max(ctx.shot.duration, 1e-3), 0), 1);
      const q = Math.round(p * 400) / 400;
      if (q !== drawn) { drawn = q; paint(q); }
    },
    dispose: () => disposeTree(root),
  };
}

/** Unknown kinds: a small labelled post, so a typo'd or unregistered actor is visible in the preview. */
function markerActor(): ActorInstance {
  const root = new THREE.Mesh(new THREE.ConeGeometry(0.4, 1.5, 12), std('#ff00ff', 0.5));
  root.geometry.translate(0, 0.75, 0);
  return {
    object: root,
    update(p) { root.position.set(p.pos[0], p.pos[1], p.pos[2]); },
    dispose: () => disposeTree(root),
  };
}

// ------------------------------------------------------------------ the web-swinger

/**
 * A web-swinger: the avatar (kind 'avatar', real or placeholder) flying along its path, with the D2 swing's web
 * (src/movement/swing/fx.ts SwingFx) from the hand to an anchor while a web is on. `webs` lists the anchors as
 * fractions `u: [attach, release]` of the path length and `anchor: [x, y, alt]` (alt above the terrain there).
 * The clip is 'swing' while attached and 'fall' between webs; the web shoots out over the last 0.12 s before it
 * sticks (a puff at the anchor), so everything follows from the distance travelled, i.e. from shot time.
 */
interface WebJson { u: number[]; anchor: number[] }

async function swingerActor(actor: Actor, ctx: ActorContext): Promise<ActorInstance> {
  const json = { ...actor.json, anim: 'fall' };
  const body = await (registry.get('avatar') ?? personPlaceholder)({ ...actor, json }, ctx);
  const { SwingFx } = await import('../movement/swing/fx');
  const fx = new SwingFx();
  const root = new THREE.Group();
  root.add(body.object, fx.group);
  const total = actor.path?.length ?? 1;
  const webs = ((actor.json as { webs?: WebJson[] }).webs ?? []).map((w) => {
    const [x, y, alt = 0] = w.anchor;
    return { d0: w.u[0] * total, d1: w.u[1] * total, at: new THREE.Vector3(x, ctx.ground(x, y) + alt, -y) };
  });
  const hand = new THREE.Vector3();
  let lastD = -1;
  return {
    object: root,
    update(pose, local, dt) {
      const d = pose.travelled;
      const shoot = Math.max(0.5, actor.speed * 0.12);
      const w = webs.find((q) => d >= q.d0 - shoot && d <= q.d1) ?? null;
      json.anim = w && d >= w.d0 ? 'swing' : 'fall';
      body.update(pose, local, dt);
      if (w && lastD < w.d0 && d >= w.d0 && lastD >= 0) fx.puff(w.at);
      lastD = d;
      hand.set(pose.pos[0], pose.pos[1] + 1.85, pose.pos[2]);
      const tip = w ? Math.min(1, Math.max(0.02, (d - (w.d0 - shoot)) / shoot)) : 0;
      if (ctx.camera) fx.update(hand, w ? w.at : null, tip, 0, ctx.camera, dt);
    },
    dispose() {
      fx.dispose();
      body.dispose();
      root.removeFromParent();
    },
  };
}

const PLACEHOLDERS: Record<string, ActorFactory> = {
  buggy: buggyPlaceholder,
  avatar: personPlaceholder,
  person: personPlaceholder,
  fence: fencePlaceholder,
};
// not a stand-in: it wraps whichever avatar is registered
registerActor('swinger', swingerActor);

// ------------------------------------------------------------------ the D1 avatar, when it exists

/**
 * src/avatar/index.ts (Phase D1) is found at build time (import.meta.glob), so the cinematic uses the real
 * hoodie-and-jeans avatar for kind 'avatar' with no hookup. Poses carry compass degrees (ARCHITECTURE.md
 * "Coordinate frame"); PlayerState.heading is the three.js yaw in radians (0 = north, positive = west), so the
 * avatar gets -rad(heading).
 */
const avatarModules = import.meta.glob('../avatar/index.ts');

export async function useRealAvatar(): Promise<boolean> {
  const load = Object.values(avatarModules)[0];
  if (!load) return false;
  try {
    const mod = (await load()) as Partial<AvatarModule>;
    if (typeof mod.createAvatar !== 'function') return false;
    const create = mod.createAvatar;
    registerActor('avatar', async (actor) => {
      const av = await create({ name: actor.json.name, costume: (actor.json as { costume?: string }).costume ?? actor.json.color });
      const state: PlayerState = {
        position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0,
        grounded: true, mode: 'walk', speed: 0,
      };
      return {
        object: av.object,
        update(p, _local, dt) {
          state.position.set(p.pos[0], p.pos[1], p.pos[2]);
          state.heading = -rad(p.heading);
          const v = p.speed;
          state.velocity.set(Math.sin(rad(p.heading)) * v, 0, -Math.cos(rad(p.heading)) * v);
          state.speed = v;
          const anim = actor.json.anim ?? (v > 3 ? 'run' : v > 0.2 ? 'walk' : 'idle');
          av.update(state, anim, dt);
        },
        dispose: () => av.dispose(),
      };
    });
    return true;
  } catch (e) {
    console.warn('[cinematic] src/avatar/index.ts failed to load; using the placeholder', e);
    return false;
  }
}
