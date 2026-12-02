import type * as THREE from 'three';
import { costumeFor, LocalAvatar, createAvatar, preloadAvatar } from '../avatar';
import type { Multiplayer } from '../net';
import type { Player } from '../player';
import type { Terrain } from '../terrain';
import type { NameEntry } from '../ui/nameEntry';

/**
 * The people layer of the shell, kept out of the main chunk: the local character with its third-person camera
 * (src/avatar, V toggles first person), the name from the loader prompt (src/ui/nameEntry.ts) and, with
 * ?server[=ws://host:port] or VITE_CMUSIM_SERVER, the shared world (src/net, its own chunk; ?server=off plays alone).
 * src/main.ts calls startSocial() after the spawn and before the warm-up, so the avatar programs compile in the loader.
 */
export interface Social {
  me: LocalAvatar;
  net: Multiplayer | null;
  /** per frame after the controller; `moveCamera` false while the bench drives the camera */
  update(dt: number, moveCamera: boolean): void;
  /** after a teleport: the camera rig snaps, the avatar faces the view, remote clients snap instead of sliding */
  teleported(): void;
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
    scene, camera, state: player, collider: () => player.collider, groundY: (x, z) => o.terrain.heightAt(x, -z), name, costume,
  });
  o.log('avatar', `${me.view} person | V switches, wheel zooms | ${name ? `name "${name}"` : 'no name'}`);

  let net: Multiplayer | null = null;
  const fallback = import.meta.env.VITE_CMUSIM_SERVER as string | undefined;
  if (o.params.has('server') || fallback) {
    const m = await import('../net');
    const url = m.serverUrl(o.params, fallback);
    if (url) {
      net = m.startMultiplayer({
        url, scene, camera, source: player, name: name || undefined, costume, createAvatar, anim: () => me.avatar.anim,
      });
      o.log('net', `multiplayer | ${url}`);
    }
  }
  nameEntry.onChange((n) => { me.setName(n); net?.setName(n); });

  return {
    me, net,
    update(dt, moveCamera) {
      me.update(dt, moveCamera);
      net?.update(dt);
    },
    teleported() {
      me.rig.snap();
      me.avatar.faceHeading();
      net?.teleported();
    },
  };
}
