import type * as THREE from 'three';
import { costumeFor, LocalAvatar, createAvatar, preloadAvatar, type Avatar } from '../avatar';
import { COSTUME_EVENT, loadCostume } from '../avatar/costume';
import type { Multiplayer } from '../net';
import type { AvatarInstance } from '../avatar/types';
import type { Player } from '../player';
import type { PlayerState } from '../player/state';
import type { Terrain } from '../terrain';
import type { NameEntry } from '../ui/nameEntry';
import { DEFAULT_SERVER, DEV_TOOLS } from './buildMode';

/** the animation id a crouching player sends */
const CROUCH = 'crouch';

/**
 * The people layer of the shell, kept out of the main chunk: the local character with its third-person camera
 * (src/avatar, V toggles first person), the name from the loader prompt (src/ui/nameEntry.ts) and, with
 * the build's server (src/app/buildMode.ts) or, in dev and local builds, ?server[=ws://host:port], the shared world (src/net, its own chunk; ?server=off plays alone).
 * src/main.ts calls startSocial() after the spawn and before the warm-up, so the avatar programs compile in the loader.
 *
 * Costume: the stored one (src/avatar/costume.ts loadCostume), else the look the name gives (and it follows a rename).
 * The wardrobe (src/ui/wardrobe.ts, I or the loader's "look" line) announces each change with COSTUME_EVENT: the local
 * avatar wears it at once, and the server hears it at most every COSTUME_GAP ms (it rate-limits names and costumes
 * together to a burst of 2, then one per 2 s), the last one always.
 */
const COSTUME_GAP = 2300;
export interface Social {
  me: LocalAvatar;
  net: Multiplayer | null;
  /** the multiplayer server's ws(s):// address, null when playing alone */
  serverUrl: string | null;
  /** the name typed on the loader (or stored) */
  name(): string;
  /** per frame after the controller; `moveCamera` false while the bench drives the camera */
  update(dt: number, moveCamera: boolean): void;
  /** after a teleport: the camera rig snaps, the avatar faces the view, remote clients snap instead of sliding */
  teleported(): void;
  /**
   * The animation id sent to other players when `fn` returns one (else the local avatar's clip). Ids are 1-16 chars
   * of [a-z0-9_-]: the swing sends its web anchor ('w' + 9 base-36 digits), the buggy 'drive-<variant>'.
   */
  setSendAnim(fn: ((s: PlayerState) => string | null) | null): void;
  /** Map a received animation id to an avatar clip ('drive-comet' → 'drive'); the first decoder that answers wins. */
  addAnimDecoder(fn: (anim: string) => string | null): void;
  /** Called after each remote avatar's per-frame update with the animation id it received (the spray can in their hand). */
  onRemoteAvatar(fn: (avatar: Avatar, anim: string) => void): void;
  /** open / close the wardrobe (the I key) */
  toggleWardrobe(): void;
}

export async function startSocial(o: {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  player: Player;
  terrain: Terrain;
  params: URLSearchParams;
  nameEntry: NameEntry;
  log: (tag: string, text: string) => void;
}): Promise<Social> {
  const { scene, camera, player, nameEntry } = o;
  await preloadAvatar();
  const name = nameEntry.get();
  let costume = loadCostume() ?? costumeFor(name);
  const me = new LocalAvatar({
    scene, camera, state: player, collider: () => player.collider, groundY: (x, z, y) => o.terrain.heightAt(x, -z, y), name, costume,
  });
  o.log('avatar', `${me.view} person | V switches, wheel zooms | ${name ? `name "${name}"` : 'no name'}`);

  let sendAnim: ((s: PlayerState) => string | null) | null = null;
  const decoders: ((anim: string) => string | null)[] = [];
  const decode = (a: string) => { for (const d of decoders) { const r = d(a); if (r) return r; } return a; };
  // remote avatars play the decoded clip (feature anims carry data the avatar has no clip for)
  const remoteHooks: ((avatar: Avatar, anim: string) => void)[] = [];
  const remoteAvatar = (opts: { name?: string; costume?: string }): AvatarInstance => {
    const av = createAvatar(opts);
    const update = av.update.bind(av);
    av.update = (state, anim, dt) => {
      // crouching has no clip: the skeleton bends under whatever the state asks for (an older client shows idle)
      state.crouching = anim === CROUCH;
      update(state, state.crouching ? '' : decode(anim), dt);
      for (const h of remoteHooks) h(av, anim);
    };
    return av;
  };
  let net: Multiplayer | null = null;
  let serverUrl: string | null = null;
  // the build's server (vite.config.ts: production wss://mp.cmusim.com, dev wss://mp-dev.cmusim.com, local none);
  // ?server= overrides it only where developer tools are on (dev and local builds)
  const fallback = DEFAULT_SERVER || undefined;
  const params = DEV_TOOLS ? o.params : new URLSearchParams();
  if (params.has('server') || fallback) {
    const m = await import('../net');
    const url = m.serverUrl(params, fallback);
    if (url) {
      serverUrl = url;
      net = m.startMultiplayer({
        url, scene, camera, source: player, name: name || undefined, costume, createAvatar: remoteAvatar,
        anim: (s) => sendAnim?.(s) || (s.crouching ? CROUCH : me.avatar.anim),
      });
      o.log('net', `multiplayer | ${url}`);
    }
  }
  // costume: wear changes at once, tell the server at most every COSTUME_GAP ms (the last one always goes)
  let sentCostume = costume, sentAt = -Infinity, costumeTimer = 0;
  const flushCostume = () => {
    costumeTimer = 0;
    if (!net || costume === sentCostume) return;
    net.setCostume(costume);
    sentCostume = costume;
    sentAt = performance.now();
  };
  const wear = (c: string) => {
    if (!me.avatar.setCostume(c)) return;
    costume = me.avatar.costume;
    if (!net || costumeTimer) return;
    costumeTimer = window.setTimeout(flushCostume, Math.max(0, sentAt + COSTUME_GAP - performance.now()));
  };
  addEventListener(COSTUME_EVENT, (e) => {
    const c = (e as CustomEvent<{ costume?: string }>).detail?.costume;
    if (c) wear(c);
  });
  nameEntry.onChange((n) => {
    me.setName(n);
    net?.setName(n);
    if (!loadCostume()) wear(costumeFor(n)); // no costume chosen: the look follows the name
  });
  const wardrobe = () => import('../ui/wardrobe');
  // over the loading / pause screen it is not a world panel: closing it must not take the pointer
  const toggleWardrobe = () => void wardrobe().then((m) => m.toggleWardrobe({
    name: () => nameEntry.get(), inWorld: document.getElementById('overlay')?.hidden !== false, controls: player.controls,
  }));
  addEventListener('keydown', (e) => {
    if (e.code !== 'KeyI' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target as HTMLElement | null;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
    toggleWardrobe();
  });

  let modeCamera = false;
  return {
    me, net, serverUrl,
    name: () => nameEntry.get(),
    update(dt, moveCamera) {
      // a movement mode that places the camera itself (the buggy) pauses the rig; it snaps back when that ends
      const owned = player.modeOwnsCamera;
      if (modeCamera && !owned) { me.rig.snap(); me.avatar.faceHeading(); }
      modeCamera = owned;
      me.update(dt, moveCamera && !owned);
      net?.update(dt);
    },
    setSendAnim(fn) { sendAnim = fn; },
    addAnimDecoder(fn) { decoders.push(fn); },
    onRemoteAvatar(fn) { remoteHooks.push(fn); },
    toggleWardrobe,
    teleported() {
      me.rig.snap();
      me.avatar.faceHeading();
      net?.teleported();
    },
  };
}
