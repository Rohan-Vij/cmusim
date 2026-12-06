import type * as THREE from 'three';
import { costumeFor, LocalAvatar, createAvatar, preloadAvatar, type Avatar } from '../avatar';
import type { Multiplayer } from '../net';
import type { AvatarInstance } from '../avatar/types';
import type { Player } from '../player';
import type { PlayerState } from '../player/state';
import type { Terrain } from '../terrain';
import type { NameEntry } from '../ui/nameEntry';
import { DEFAULT_SERVER, DEV_TOOLS } from './buildMode';

/**
 * The people layer of the shell, kept out of the main chunk: the local character with its third-person camera
 * (src/avatar, V toggles first person), the name from the loader prompt (src/ui/nameEntry.ts) and, with
 * the build's server (src/app/buildMode.ts) or, in dev and local builds, ?server[=ws://host:port], the shared world (src/net, its own chunk; ?server=off plays alone).
 * src/main.ts calls startSocial() after the spawn and before the warm-up, so the avatar programs compile in the loader.
 */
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
  const costume = costumeFor(name);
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
    av.update = (state, anim, dt) => { update(state, decode(anim), dt); for (const h of remoteHooks) h(av, anim); };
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
        anim: (s) => sendAnim?.(s) || me.avatar.anim,
      });
      o.log('net', `multiplayer | ${url}`);
    }
  }
  nameEntry.onChange((n) => { me.setName(n); net?.setName(n); });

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
    teleported() {
      me.rig.snap();
      me.avatar.faceHeading();
      net?.teleported();
    },
  };
}
