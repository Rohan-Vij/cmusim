/**
 * Wire protocol shared by the browser client (src/net/client.ts) and the Node server (server/src/*.ts).
 *
 * This file has no imports, so the server can load it directly with Node's type stripping
 * (`import ... from '../../src/net/protocol.ts'`). Keep it that way: plain functions and types only,
 * no enums or other non-erasable syntax.
 *
 * Messages are compact JSON objects with a one- or two-letter `t` tag. Player state travels as a flat
 * number array (see StateTuple) quantized to centimetres / milliradians. docs/MULTIPLAYER.md describes
 * every message, the limits and the timings.
 */

export const PROTOCOL_VERSION = 1;

/** Client -> server player state rate (Hz). The client sends only when the quantized state changed. */
export const CLIENT_SEND_HZ = 15;
/** Server tick: snapshots go out at this rate to the nearest players, less often to farther ones. */
export const SERVER_TICK_HZ = 15;
/** Remote players render this far (ms) behind the newest server time, at least (more for sparse senders). */
export const INTERP_DELAY_MS = 100;
/** Extrapolate at most this long (ms) past the newest sample, then hold. */
export const MAX_EXTRAPOLATE_MS = 250;
/** Interest radius (m): players beyond it are sent only as a slow minimap trickle. */
export const INTEREST_RADIUS = 300;

export const MODES = ['walk', 'fly', 'swing', 'drive'] as const;
export type Mode = (typeof MODES)[number];

export const NAME_MAX = 20;
export const ANIM_MAX = 16;
export const COSTUME_MAX = 128;
/** what servers before `Limits.costume` take */
export const COSTUME_CLASSIC = 24;

/**
 * Player state on the wire, all in three.js world space (metres; X east, Y up, Z south):
 * [x, y, z, vx, vy, vz, heading, pitch, modeIndex, grounded (0|1), speed]
 */
export type StateTuple = [number, number, number, number, number, number, number, number, number, number, number];
export const STATE_LEN = 11;

/**
 * Snapshot entry (server -> client): [id, ...StateTuple, anim, teleportCount, age].
 * teleportCount increases whenever the server accepted a jump (explicit or over the speed budget), so the
 * receiver snaps instead of interpolating across it. age = ms between the server receiving this state and
 * the snapshot's ts: the sample's time is ts - age, so tick phase and interest-management skips add no
 * timing jitter.
 */
export type SnapshotEntry = [number, ...StateTuple, string, number, number];
export const ENTRY_LEN = STATE_LEN + 4;

// ---- client -> server ----
export type ClientMsg =
  /** tok: the session token the server issued in an earlier 'welcome' (keeps the player's shared-state identity) */
  | { t: 'hello'; v: number; name?: string; costume?: string; tok?: string }
  | { t: 's'; d: StateTuple; a: string; tp?: 1 }
  | { t: 'name'; name: string }
  | { t: 'costume'; costume: string }
  | { t: 'ping'; c: number }
  | { t: 'sub'; k: string }
  | { t: 'unsub'; k: string }
  | { t: 'op'; k: string; o: unknown; r?: number };

// ---- server -> client ----
/** id: this connection (players, snapshots); uid: the stable identity shared state uses (the `by` of ops, racers) */
export interface RosterEntry { id: number; name: string; costume?: string; uid?: string }
export type ServerMsg =
  /** uid: this player's stable shared-state id; tok: the secret that keeps it (send it back in the next hello) */
  | { t: 'welcome'; id: number; uid: string; tok: string; name: string; ts: number; hz: number; send: number; players: RosterEntry[]; limits: Limits }
  | { t: 'join'; id: number; name: string; costume?: string; uid?: string }
  | { t: 'leave'; id: number }
  | { t: 'name'; id: number; name: string }
  | { t: 'costume'; id: number; costume: string }
  | { t: 'S'; ts: number; p: SnapshotEntry[] }
  | { t: 'pong'; c: number; s: number }
  | { t: 'sv'; k: string; v: unknown }
  | { t: 'so'; k: string; o: unknown; v?: unknown; by: string | number; r?: number }
  | { t: 'sr'; k: string; c: string; r?: number }
  | { t: 'err'; c: string; m?: string }
  | { t: 'full'; max: number };

/** Server limits, announced in 'welcome' so clients can stay inside them. */
export interface Limits {
  maxPlayers: number;
  /** messages per second (token bucket refill) and burst size, per connection */
  msgRate: number;
  msgBurst: number;
  /** max bytes per message */
  maxMessage: number;
  /** movement budget (m/s) before a jump counts as a teleport */
  maxSpeed: number;
  /** accepted teleports: one per this many ms, with a small burst */
  teleportEveryMs: number;
  /** longest costume string (absent: COSTUME_CLASSIC) */
  costume?: number;
}

/** WebSocket close codes the server uses (4000-4999 is the application range). */
export const CLOSE = {
  version: 4002,
  full: 4003,
  helloTimeout: 4004,
  bad: 4005,
  rate: 4008,
  /** removed by an operator (kick or ban) */
  kicked: 4009,
  shutdown: 4010,
} as const;

/** World bounds (three.js metres) a position must lie in. The map is ~1 km; this leaves room for growth. */
export const BOUNDS = { minX: -5000, maxX: 5000, minY: -500, maxY: 3000, minZ: -5000, maxZ: 5000 };

// ---- helpers shared by both sides ----

/** Round to centimetres (positions, velocities) or milliradians (angles). */
export const q2 = (v: number) => Math.round(v * 100) / 100;
export const q3 = (v: number) => Math.round(v * 1000) / 1000;

export function modeIndex(mode: string): number {
  const i = (MODES as readonly string[]).indexOf(mode);
  return i < 0 ? 0 : i;
}

export function modeName(i: number): Mode {
  return MODES[i] ?? 'walk';
}

/** Wrap an angle to (-PI, PI]. */
export function wrapAngle(a: number): number {
  a = (a + Math.PI) % (Math.PI * 2);
  if (a < 0) a += Math.PI * 2;
  return a - Math.PI;
}

/**
 * Display-name rules, applied by the server (authoritative) and the client (so the local preview matches):
 * NFKC, no control/format/private-use characters, no angle brackets or quotes, whitespace collapsed,
 * at most NAME_MAX code points. Returns '' when nothing usable is left (the server then assigns "Guest N").
 */
export function sanitizeName(raw: unknown): string {
  if (typeof raw !== 'string') return '';
  let s = raw.slice(0, 200).normalize('NFKC');
  s = s.replace(/[\p{C}<>"'`\\]/gu, '');
  s = s.replace(/\s+/gu, ' ').trim();
  const cps = Array.from(s);
  if (cps.length > NAME_MAX) s = cps.slice(0, NAME_MAX).join('').trim();
  return s;
}

/** Animation / costume ids: short lowercase tokens. Returns fallback when invalid. */
export function sanitizeToken(raw: unknown, max: number, fallback: string): string {
  if (typeof raw !== 'string' || raw.length === 0 || raw.length > max) return fallback;
  return /^[a-z0-9_-]+$/i.test(raw) ? raw.toLowerCase() : fallback;
}

/**
 * A costume string for a server that takes `max` characters: whole when it fits, else its classic part, the pairs before
 * the first 'x' block (src/avatar/costume.ts), which every client understands.
 */
export function fitCostume(costume: string, max: number): string {
  if (costume.length <= max) return costume;
  let n = 0;
  while (n + 1 < costume.length && costume[n] !== 'x') n += 2;
  return n > 0 && n <= max ? costume.slice(0, n) : '';
}

/** Session tokens (issued by the server in 'welcome', sent back in 'hello'): 22-64 chars of base64url. */
export function validSessionToken(t: unknown): t is string {
  return typeof t === 'string' && t.length >= 22 && t.length <= 64 && /^[A-Za-z0-9_-]+$/.test(t);
}

/** Shared-state key names: 1-64 chars of [a-z0-9:_.-]. */
export function validKey(k: unknown): k is string {
  return typeof k === 'string' && k.length > 0 && k.length <= 64 && /^[a-z0-9:_.-]+$/i.test(k);
}

/** True when d is a well-formed StateTuple inside BOUNDS. */
export function validState(d: unknown): d is StateTuple {
  if (!Array.isArray(d) || d.length !== STATE_LEN) return false;
  for (let i = 0; i < STATE_LEN; i++) if (typeof d[i] !== 'number' || !Number.isFinite(d[i])) return false;
  const [x, y, z, vx, vy, vz, , , m, g, sp] = d as number[];
  if (x < BOUNDS.minX || x > BOUNDS.maxX || y < BOUNDS.minY || y > BOUNDS.maxY || z < BOUNDS.minZ || z > BOUNDS.maxZ) return false;
  if (Math.abs(vx) > 1000 || Math.abs(vy) > 1000 || Math.abs(vz) > 1000 || Math.abs(sp) > 1000) return false;
  if (!Number.isInteger(m) || m < 0 || m >= MODES.length) return false;
  return g === 0 || g === 1;
}
