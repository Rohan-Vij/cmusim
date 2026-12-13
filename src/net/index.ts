import type * as THREE from 'three';
import type { AvatarFactory } from './avatarTypes';
import { NetClient, type NetStatus } from './client';
import { createFallbackAvatar } from './fallbackAvatar';
import type { SharedStateClient } from './shared';
import type { PlayerState, PlayersSource, PlayerStateSource } from './types';
import { RemoteAvatars } from './view';

export { NetClient, deriveAnim, type NetStatus } from './client';
export { RemotePlayers } from './players';
export { SharedState, type SharedStateClient } from './shared';
export type { PlayersSource, RemotePlayer, PlayerState, PlayerStateSource } from './types';

/** localStorage key for the player's chosen name (shared with the avatar package's name entry). */
export const NAME_KEY = 'cmusim:name';

export interface MultiplayerOptions {
  /** ws:// or wss:// server URL (see serverUrl()) */
  url: string;
  scene: THREE.Scene;
  camera: THREE.Camera;
  /** the local player (the Player controller, a PlayerStateSource) */
  source: PlayerStateSource;
  /** default: localStorage[NAME_KEY], else the server assigns "Guest N" */
  name?: string;
  costume?: string;
  /** createAvatar from src/avatar; default: the built-in placeholder person + name label */
  createAvatar?: AvatarFactory;
  /** local animation id (default deriveAnim) */
  anim?: (s: PlayerState) => string;
  /** nearest avatars drawn (default 16) */
  maxVisible?: number;
}

export interface Multiplayer {
  client: NetClient;
  players: PlayersSource;
  shared: SharedStateClient;
  view: RemoteAvatars;
  readonly status: NetStatus;
  /** once per frame, after the local player moved */
  update(dt: number): void;
  setName(name: string): void;
  /** wear another costume (src/avatar/costume.ts string); the caller paces it (the server rate-limits) */
  setCostume(costume: string): void;
  /** call after a teleport (place change, map click) so remote clients snap instead of sliding */
  teleported(): void;
  dispose(): void;
}

/**
 * The server URL for this page, or null for single-player:
 *   ?server=off           single-player
 *   ?server=ws://host:p   that server (http(s):// is accepted and turned into ws(s)://)
 *   ?server               ws(s)://<page host>:8787
 *   otherwise             `fallback` (the integrator passes import.meta.env.VITE_CMUSIM_SERVER)
 */
export function serverUrl(params: URLSearchParams, fallback?: string | null): string | null {
  let raw = params.has('server') ? params.get('server') ?? '' : fallback ?? '';
  raw = raw.trim();
  if (raw === 'off' || raw === 'none' || raw === '0') return null;
  if (raw === '' && params.has('server')) {
    const secure = typeof location !== 'undefined' && location.protocol === 'https:';
    const host = typeof location !== 'undefined' ? location.hostname : 'localhost';
    return `${secure ? 'wss' : 'ws'}://${host}:8787`;
  }
  if (!raw) return null;
  raw = raw.replace(/^http(s?):\/\//i, 'ws$1://');
  if (!/^wss?:\/\//i.test(raw)) raw = `ws://${raw}`;
  try { return new URL(raw).toString(); } catch { return null; }
}

function storedName(): string | undefined {
  try { return localStorage.getItem(NAME_KEY) ?? undefined; } catch { return undefined; }
}

/**
 * Join the shared world: connects (with auto-reconnect), sends the local player at 15 Hz, and draws the
 * other players. Construct it before the shader warm-up so the avatar programs compile in the loader.
 */
export function startMultiplayer(opts: MultiplayerOptions): Multiplayer {
  const t0 = performance.now();
  const client = new NetClient({
    url: opts.url, source: opts.source, name: opts.name ?? storedName(), costume: opts.costume, anim: opts.anim,
  });
  const camera = opts.camera;
  const factory: AvatarFactory = opts.createAvatar ?? ((o) => createFallbackAvatar({ ...o, camera, seed: o.name }));
  const view = new RemoteAvatars(client.players, { camera, factory, maxVisible: opts.maxVisible });
  opts.scene.add(view.group);
  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'players' } }));
  performance.measure?.('cm:net', { start: t0, end: performance.now() });
  return {
    client,
    players: client.players,
    shared: client.shared,
    view,
    get status() { return client.status; },
    update(dt: number) {
      client.update(dt);
      view.update(dt);
    },
    setCostume(costume: string) { client.setCostume(costume); },
    setName(name: string) {
      client.setName(name);
      try { localStorage.setItem(NAME_KEY, client.name); } catch { /* private mode */ }
    },
    teleported() { client.teleported(); },
    dispose() {
      client.disconnect();
      view.dispose();
    },
  };
}
