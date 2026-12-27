import * as THREE from 'three';
import type { BoothHandle } from '../booth';
import type { FenceHandle } from '../fence';
import type { SwingInstall } from '../movement/swing';
import type { Parking } from '../parking';
import type { RemoteWebs } from '../movement/swing/remote';
import type { Player } from '../player';
import type { RaceInstall } from '../race';
import type { BuggyHandle as RaceBuggy } from '../race/contracts';
import type { Terrain } from '../terrain';
import type { TouchControls } from '../ui/touch';
import type { BuggySystem } from '../vehicles';
import type { Social } from './social';
import { CrownVolumes } from '../avatar/crowns';
import { DEV_TOOLS } from './buildMode';

/**
 * The play layer of the shell (Phase D2): web swinging, buggies, the Fence and race mode, wired onto the walking
 * controller, the avatar and multiplayer. Its own chunk; each feature is its own chunk too, loaded in parallel.
 * src/main.ts calls startPlay() after startSocial() and before the warm-up (every feature's programs compile in the
 * loader), then play.update(dt) after social.update() in the render loop. docs/CONTROLS.md has the key map.
 *
 * - swing ('swing' mode): left mouse holds a web, right mouse zips; a mode trigger asks the swing every frame while
 *   walking (not flying, not with the spray can out). The avatar plays the swing's clip, the third-person rig takes
 *   its camera hints, and the anchor travels in the multiplayer animation id so others see the web (RemoteWebs).
 * - buggies ('drive' mode, owns the camera): B spawns, E gets in / out, C switches the view; remote drivers get a
 *   buggy (RemoteBuggies) whose variant travels as 'drive-<variant>'.
 * - the Fence: P equips the can; strokes go through shared key 'fence' (server/keys/fence.mjs) when online.
 * - the Carnegie Mellon Racing booth on the Cut: scenery with a prompt (E) and a panel that links to the club's join page.
 * - race mode: R opens the lobby; the start grid spawns a real buggy through the adapter below (hold on the grid,
 *   pushers on the hills); shared key 'race' (server/keys/race.mjs) when online, an offline time trial otherwise.
 * - touch controls (src/ui/touch, own chunk): on phones and tablets only (a coarse primary pointer; ?touch forces them,
 *   ?touch=off leaves them out), installed here before the loader says "tap to enter", since entering needs their
 *   virtual pointer lock. They drive all of the above through the same keys, mouse buttons and input axis.
 */
export interface PlayDeps {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  terrain: Terrain;
  player: Player;
  social: Social;
  data: {
    trees: { x: number; y: number; z?: number; h?: number }[];
    streets: Parameters<typeof import('../vehicles').createBuggySystem>[0]['streets'];
  };
  log: (tag: string, text: string) => void;
  /** take the vehicles within r of local x, y off the road (a race's grid forms there) */
  clearTraffic?: (x: number, y: number, r: number) => void;
}

export interface Play {
  swing: SwingInstall;
  buggies: BuggySystem;
  fence: FenceHandle;
  race: RaceInstall;
  /** the racing club's booth on the Cut (null if its chunk failed) */
  booth: BoothHandle | null;
  /** parked cars in the surface lots (null if their data failed to load) */
  parking: Parking | null;
  /** per frame, after player.update(dt) and social.update() */
  update(dt: number): void;
  /** real actors for the cinematic (src/cinematic reads app.cinematicActors when it installs) */
  cinematicActors: Record<string, unknown>;
  /** tree crowns the swing camera keeps out of (also for checks) */
  crowns: CrownVolumes;
  /** the on-screen controls, on touch devices only (null elsewhere) */
  touch: TouchControls | null;
}

const DEG = Math.PI / 180;

/** ws(s)://host:port/path → http(s)://host:port/ (what the server's HTTP routes resolve against) */
function httpBase(ws: string | null): string | null {
  if (!ws) return null;
  try {
    const u = new URL(ws);
    u.protocol = u.protocol === 'wss:' ? 'https:' : 'http:';
    u.pathname = '/';
    u.search = '';
    return u.href;
  } catch { return null; }
}

export async function startPlay(d: PlayDeps): Promise<Play> {
  const t0 = performance.now();
  const { scene, camera, renderer, terrain, player, social } = d;
  const net = social.net;
  const touchFlag = new URLSearchParams(location.search).get('touch');
  const touchModule = touchFlag === 'off' ? null
    : touchFlag != null || matchMedia('(pointer: coarse)').matches ? import('../ui/touch') : null;
  const [swingMod, vehiclesMod, fenceMod, raceMod] = await Promise.all([
    import('../movement/swing'), import('../vehicles'), import('../fence'), import('../race'),
  ]);
  // parked cars in the surface lots: scenery, but they collide (walkers, the camera, buggies), so they go into
  // player.collider here alongside the Fence; their own chunk, built while the features below load
  const parkingPromise = import('../parking')
    .then((m) => m.installParking({ scene, terrain, player }))
    .catch((e: unknown) => { console.warn('parked cars:', e); return null; });

  // ---- buggies: the 'drive' mode registers itself with the controller (host)
  const buggies = vehiclesMod.createBuggySystem({
    scene, camera, terrain, streets: d.data.streets, collider: () => player.collider, trunks: () => player.motor?.world.trunks, boxes: () => player.motor?.world.boxes,
    host: player, player, players: net?.players ?? null,
  });
  const preload = buggies.preload();

  // ---- the Fence (adds its collision body to player.collider; compiles its own programs)
  const fencePromise = fenceMod.installFence({ scene, camera, renderer, terrain, player }, {
    shared: net?.shared ?? null, author: social.name() || 'p', snapshotBase: httpBase(social.serverUrl),
  });

  // ---- web swing
  const swing = swingMod.createSwing({ scene, trees: d.data.trees, host: player, buttons: { swing: 'fire', zip: 'altFire' } });

  const [fence, parking] = await Promise.all([fencePromise, parkingPromise, preload]);

  // ---- Carnegie Mellon Racing's booth on the Cut, with the race car's model (loaded above) on show
  const booth = await import('../booth').then((m) => m.installBooth({ scene, camera, terrain, player }, {
    car: buggies.models.create(vehiclesMod.FREE_RIDE), busy: () => fence.tool.equipped || !!buggies.nearest(),
    drive: (pos, yaw) => buggies.spawnInFront(vehiclesMod.FREE_RIDE, { pos, yaw }),
  })).catch((e: unknown) => { console.warn('the booth:', e); return null; });

  // ---- race mode, with real buggies on the grid
  // while the race owns the buggy, E doesn't get out (R -> Leave does) and the HUD shows the race keys
  const raceLock = {
    toast: 'In a race: press R and Leave to get out',
  };
  const carLock = { toast: '', car: () => race.street?.reset() };
  const ride = (lock: NonNullable<typeof buggies.exitLock>, variant?: string) => (at: THREE.Vector3, headingDeg: number): RaceBuggy => {
    const h = buggies.spawnBuggy({ x: at.x, z: at.z }, -headingDeg * DEG, variant, { keep: true })!;
    const body = h.body;
    const state = { position: body.pos, velocity: new THREE.Vector3(), speed: 0 };
    const release = () => {
      if (buggies.exitLock === lock && (!buggies.driving || buggies.driving === h)) buggies.exitLock = null;
      if (!buggies.driving || buggies.driving === h) { buggies.mode.pushView = 0; buggies.mode.assist = 0; }
    };
    // the push bar's handle in the body frame (blender/vehicles/build_buggies.py build_pushbar: a post 0.24 m long
    // leaning back 18° from the shell top at 0.9 of the length, 4 cm aft; the handle across its top)
    const sp = h.body.spec, sec = sp.section(0.9), lean = 18 * DEG;
    const bar = new THREE.Vector3(0, sec.zc + sec.up - 0.01 + 0.235 * Math.cos(lean), sp.length * 0.4 + 0.04 + 0.235 * Math.sin(lean));
    return {
      object: h.visual.root,
      getState: () => { state.speed = body.speed; body.velocity(state.velocity); return state; },
      place: (p, hd) => { body.place(p.x, p.z, -hd * DEG, buggies.world, p.y); h.visual.sync(body); },
      enter: () => {
        if (buggies.driving && buggies.driving !== h) { buggies.exitLock = null; buggies.exit(); }
        if (buggies.driving !== h) buggies.enter(h);
        if (buggies.driving === h) buggies.exitLock = lock;
      },
      exit: () => { release(); if (buggies.driving === h) buggies.exit(); },
      hold: (on) => { body.held = on; if (!on) body.wake(); },
      // the pushers push a driven buggy only, never an empty one
      push: (n) => { body.pushForce = buggies.driving === h ? n : 0; },
      pushBar: (out) => out.copy(bar).applyQuaternion(body.quaternion).add(body.pos),
      pushView: (k) => { if (buggies.driving === h) buggies.mode.pushView = k; },
      assist: (k) => { if (buggies.driving === h) buggies.mode.assist = k; },
      shove: (on) => { body.racePush = on && buggies.driving === h; },
      release,
      dispose: () => { release(); h.remove(); },
    };
  };
  const spawnBuggy = ride(raceLock);
  const race = raceMod.installRace({ scene, camera, terrain, player }, {
    shared: net?.shared ?? null, players: net?.players ?? null, spawnBuggy, name: () => social.name() || 'Racer',
    street: {
      spawnCar: ride(carLock, vehiclesMod.FREE_RIDE), clearTraffic: d.clearTraffic,
      // (from a step below the deck's height so far: its own surface, not what crosses over it)
      road: (x, y, near) => {
        const g = terrain.heightAt(x, y), hit = buggies.world.raycast?.(new THREE.Vector3(x, Math.max(g, near) + 0.8, -y), new THREE.Vector3(0, -1, 0), 1.8);
        return hit && hit.normal.y > 0.6 && hit.point.y > g ? hit.point.y : g;
      },
    },
  });
  // no kerb across the race line: the street data closes a corner island over the Chute apex
  buggies.openCurbs(race.course.corridor(raceMod.COURSE_KERB_FREE));

  // ---- the swing trigger: while walking, not with the can out or the race lobby open
  player.addModeTrigger((ctx) => {
    const blocked = player.fly || fence.tool.equipped || race.controller.hud.lobbyOpen;
    // wants() tracks button edges: ask it every frame, act only when nothing blocks
    const want = swing.mode.wants(ctx);
    if (blocked || !want) return false;
    player.setMode('swing');
    return true;
  });

  // ---- avatar + camera + multiplayer
  const me = social.me;
  // the can held down while standing on the ground: the spray-painting clip (it sweeps on its own)
  me.animOverride = (s) => (s.mode === 'swing' ? swing.mode.anim
    : fence.tool.spraying && s.grounded && Math.hypot(s.velocity.x, s.velocity.z) < 0.6 ? 'spray' : null);
  me.cameraHints = () => (player.activeMode === swing.mode ? swing.mode.hints : null);
  // while swinging the boom also stays out of tree crowns (the swing's anchors): no screen full of leaves
  const crowns = new CrownVolumes(d.data.trees);
  me.hintObstacles = (o, dir, max) => crowns.cast(o, dir, max);
  // the spray can: in the avatar's right hand in third person, in the view in first person (or with the body hidden)
  const holder = { avatar: me.avatar, first: false };
  fence.tool.holder = () => { holder.first = me.view === 'first' || me.avatar.hideBody; return holder; };
  social.setSendAnim((s) => {
    if (s.mode === 'swing') return swingMod.encodeSwingAnim(swing.mode) ?? swing.mode.anim;
    if (s.mode === 'drive' && buggies.driving) return `drive-${buggies.driving.variant}`;
    // spraying: the clip plus the paint colour, so others see the can in your hand and the mist in your colour
    if (me.avatar.anim === 'spray' && fence.tool.spraying) return `spray-${fence.tool.color.toString(16).padStart(6, '0')}`;
    return null;
  });
  social.addAnimDecoder((a) => (swingMod.decodeSwingAnim(a) ? 'swing' : a.startsWith('drive-') ? 'drive' : a.startsWith('spray-') ? 'spray' : null));
  social.onRemoteAvatar((av, anim) => {
    const m = /^spray(?:-([0-9a-f]{6}))?$/.exec(anim);
    if (m) fence.tool.remote(av, m[1] ? parseInt(m[1], 16) : 0xc41230);
  });
  let webs: RemoteWebs | null = null;
  if (net) {
    webs = new swingMod.RemoteWebs(net.players, camera);
    scene.add(webs.group);
  }

  // ---- cinematic actors: the real buggy models, and the real Fence (already in the scene)
  const cinematicActors = {
    buggy: (actor: { json: { variant?: string; color?: string } }) => {
      // the shot's variant, else the one whose livery is nearest the shot's colour
      const want = new THREE.Color(actor.json.color ?? '#c41230');
      const near = (hex: string) => { const c = new THREE.Color(hex); return (c.r - want.r) ** 2 + (c.g - want.g) ** 2 + (c.b - want.b) ** 2; };
      const variant = actor.json.variant && vehiclesMod.BUGGY_IDS.includes(actor.json.variant) ? actor.json.variant
        : [...vehiclesMod.BUGGY_SPECS].sort((a, b) => near(a.livery.base) - near(b.livery.base))[0].id;
      const vis = buggies.models.create(variant);
      vis.setOccupied(true);
      const body = new vehiclesMod.BuggyBody(vehiclesMod.buggySpec(variant));
      return {
        object: vis.root,
        update(pose: { pos: number[]; heading: number; speed: number; travelled: number }, _local: number, dt: number) {
          body.pose(pose.pos[0], null, pose.pos[2], -pose.heading * DEG, pose.speed, dt, buggies.world);
          // wheel spin from the distance travelled: the same at frame i however it was reached
          for (let i = 0; i < body.spin.length; i++) body.spin[i] = pose.travelled / body.spec.wheelRadius;
          vis.sync(body);
        },
        dispose: () => vis.dispose(),
      };
    },
    fence: () => ({ object: new THREE.Group(), update() { /* the real, shared Fence is in the scene */ }, dispose() {} }),
  };

  // ---- touch controls: they replace the pointer lock, so before the loader offers to enter
  const touch = touchModule ? (await touchModule).installTouch({
    camera, player, rig: social.me.rig, buggies, race, fence, booth, log: d.log, tags: DEV_TOOLS,
    hidden: new URLSearchParams(location.search).has('nohud'),
  }) : null;

  const online = net ? ` | online via ${social.serverUrl}` : ' | offline';
  d.log('play', `web swing (left / right mouse) | buggies (B, E) | the Fence (P)${online} | race mode (R), course ${(race.course.length / 1000).toFixed(2)} km`);
  performance.measure('cm:play', { start: t0, end: performance.now() });

  return {
    swing, buggies, fence, race, booth, parking, cinematicActors, crowns, touch,
    update(dt: number) {
      touch?.update(dt);
      parking?.update(dt);
      buggies.update(dt);
      fence.update(dt);
      booth?.update();
      race.update(dt);
      webs?.update(dt);
    },
  };
}
