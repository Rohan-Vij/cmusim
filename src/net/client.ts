import { RemotePlayers } from './players';
import {
  ANIM_MAX, CLIENT_SEND_HZ, CLOSE, COSTUME_CLASSIC, COSTUME_MAX, fitCostume, modeIndex, PROTOCOL_VERSION, q2, q3, sanitizeName, sanitizeToken,
  ENTRY_LEN, STATE_LEN, validSessionToken, validState, type Limits, type ServerMsg, type SnapshotEntry, type StateTuple,
} from './protocol';
import { SharedState } from './shared';
import type { PlayerState, PlayerStateSource } from './types';

export type NetStatus = 'offline' | 'connecting' | 'online';

export interface NetClientOptions {
  /** ws:// or wss:// URL of the server */
  url: string;
  /** the local player */
  source: PlayerStateSource;
  name?: string;
  costume?: string;
  /** local animation id; default deriveAnim(state) */
  anim?: (state: PlayerState) => string;
  /** WebSocket constructor (browser and Node 22+ have a global one) */
  WebSocketImpl?: typeof WebSocket;
  /** status / warning lines; default console.info, printed once per state change, never per retry */
  log?: (msg: string) => void;
  /** don't connect in the constructor (tests); call connect() */
  manual?: boolean;
}

/** Default animation id from the movement state (the avatar package may map these to clips). */
export function deriveAnim(s: PlayerState): string {
  if (s.mode !== 'walk') return s.mode; // 'fly' | 'swing' | 'drive'
  if (!s.grounded) return s.velocity.y > 0.5 ? 'jump' : 'fall';
  const h = Math.hypot(s.velocity.x, s.velocity.z);
  return h > 3 ? 'run' : h > 0.2 ? 'walk' : 'idle';
}

const SEND_INTERVAL = 1000 / CLIENT_SEND_HZ;
const PING_INTERVAL = 2000;
const SILENCE_TIMEOUT = 15000;
const BACKOFF_MIN = 1000;
const BACKOFF_MAX = 30000;
/** client-side teleport detection: a jump this long since the last send is flagged as a teleport */
const TELEPORT_DIST = 40;
/** where this tab keeps its session token (per tab, survives reloads; a second tab gets its own identity) */
const SESSION_KEY = 'cmusim:session';

function storage(): Storage | null {
  try { return (globalThis as { sessionStorage?: Storage }).sessionStorage ?? null; } catch { return null; }
}

/**
 * Connection to the multiplayer server. Owns the remote player list (`players`, a PlayersSource) and the
 * shared-state cache (`shared`, a SharedStateClient).
 *
 * - connect(url) / auto-reconnect with exponential backoff and jitter (1 s .. 30 s); a lost server leaves
 *   the game in single-player, with one log line, not one per retry.
 * - update(dt) once per frame: sends the local state at 15 Hz when it changed (quantized), estimates the
 *   server clock from pings and interpolates the remote players ~100 ms behind it.
 */
export class NetClient {
  readonly players = new RemotePlayers();
  readonly shared: SharedState;
  status: NetStatus = 'offline';
  /** our id on the server while online (this connection: players, snapshots) */
  id: number | null = null;
  /** our stable shared-state identity (the `by` of our ops; kept across reconnects and server restarts) */
  uid: string | null = null;
  /** the secret that keeps `uid`: issued by the server, sent back in every hello */
  private token: string | null = null;
  /** our name as the server accepted it */
  name: string;
  costume: string | undefined;
  limits: Limits | null = null;
  /** round-trip time of the best recent ping (ms) */
  rtt = 0;
  /** counters for the HUD / tests */
  readonly stats = { sent: 0, received: 0, bytesIn: 0, bytesOut: 0, reconnects: 0, rejected: 0 };

  private url: string;
  private readonly source: PlayerStateSource;
  private readonly animFn: (s: PlayerState) => string;
  private readonly WS: typeof WebSocket | undefined;
  private readonly log: (msg: string) => void;
  private ws: WebSocket | null = null;
  private wanted = false;
  private attempt = 0;
  private retryTimer: ReturnType<typeof setTimeout> | null = null;
  private lastMsgAt = 0;
  private lastUpdateAt = 0;
  private sendAt = 0;
  private pingAt = 0;
  private readonly lastSent: number[] = new Array(STATE_LEN).fill(NaN);
  private lastSentAnim = '';
  private lastSentAt = 0;
  private forceSend = true;
  private pendingTeleport = false;
  /** server clock = performance.now() + offset */
  private offset = 0;
  private haveOffset = false;
  private readonly clockSamples: { rtt: number; offset: number }[] = [];
  private readonly statusCbs = new Set<(s: NetStatus) => void>();
  private readonly msgCbs = new Set<(m: ServerMsg) => void>();
  private loggedOffline = false;
  private readonly tuple: number[] = new Array(STATE_LEN).fill(0);

  constructor(opts: NetClientOptions) {
    this.url = opts.url;
    this.source = opts.source;
    this.name = sanitizeName(opts.name ?? '');
    this.costume = opts.costume ? sanitizeToken(opts.costume, COSTUME_MAX, '') || undefined : undefined;
    this.animFn = opts.anim ?? deriveAnim;
    this.WS = opts.WebSocketImpl ?? (globalThis as { WebSocket?: typeof WebSocket }).WebSocket;
    this.log = opts.log ?? ((m) => console.info(`[net] ${m}`));
    try { const t = storage()?.getItem(SESSION_KEY); if (validSessionToken(t)) this.token = t; } catch { /* blocked storage */ }
    this.shared = new SharedState({ connected: () => this.status === 'online', sendRaw: (m) => this.sendRaw(m), id: () => (this.status === 'online' ? this.uid ?? this.id : null) });
    if (!opts.manual) this.connect();
  }

  /** (Re)connect, to `url` when given. Reconnects automatically until disconnect(). */
  connect(url?: string): void {
    if (url) this.url = url;
    this.wanted = true;
    this.attempt = 0;
    this.open();
  }

  /** Close and stay offline. */
  disconnect(): void {
    this.wanted = false;
    if (this.retryTimer) clearTimeout(this.retryTimer);
    this.retryTimer = null;
    const ws = this.ws;
    this.ws = null;
    if (ws) {
      ws.onopen = ws.onmessage = ws.onerror = ws.onclose = null;
      try { ws.close(1000, 'bye'); } catch { /* already closed */ }
    }
    this.goOffline();
  }

  setName(name: string): void {
    this.name = sanitizeName(name);
    if (this.status === 'online') this.sendRaw({ t: 'name', name: this.name });
  }

  setCostume(costume: string): void {
    this.costume = sanitizeToken(costume, COSTUME_MAX, '') || undefined;
    if (this.status === 'online') this.sendCostume();
  }

  /** the whole costume, or its classic part to a server from before the longer strings */
  private sendCostume(): void {
    const costume = this.costume && fitCostume(this.costume, this.limits?.costume ?? COSTUME_CLASSIC);
    if (costume) this.sendRaw({ t: 'costume', costume });
  }

  /** Mark the next state as a teleport (the server allows a few; remote clients snap instead of sliding). */
  teleported(): void {
    this.pendingTeleport = true;
    this.forceSend = true;
  }

  onStatus(cb: (s: NetStatus) => void): () => void {
    this.statusCbs.add(cb);
    return () => this.statusCbs.delete(cb);
  }

  /** Every parsed server message (after the client handled it). */
  onMessage(cb: (m: ServerMsg) => void): () => void {
    this.msgCbs.add(cb);
    return () => this.msgCbs.delete(cb);
  }

  /** Estimated server clock (ms). */
  serverNow(now = performance.now()): number {
    return now + this.offset;
  }

  /** Once per frame. `now` is injectable for deterministic tests. */
  update(_dt: number, now = performance.now()): void {
    // a stalled loop (hidden tab, long frame, debugger) hasn't processed its queued messages yet: don't
    // mistake that for a silent server
    if (now - this.lastUpdateAt > 3000) this.lastMsgAt = Math.max(this.lastMsgAt, now);
    this.lastUpdateAt = now;
    if (this.status === 'online') {
      if (now - this.lastMsgAt > SILENCE_TIMEOUT) {
        this.log('server silent, reconnecting');
        const ws = this.ws;
        this.ws = null;
        if (ws) {
          ws.onopen = ws.onmessage = ws.onerror = ws.onclose = null;
          try { ws.close(4000, 'silent'); } catch { /* ignore */ }
        }
        this.drop();
        if (this.wanted) this.scheduleRetry();
      } else {
        if (now >= this.pingAt) {
          this.pingAt = now + PING_INTERVAL;
          this.sendRaw({ t: 'ping', c: Math.round(now * 10) / 10 });
        }
        if (now >= this.sendAt) this.maybeSendState(now);
      }
    }
    this.players.update(this.serverNow(now));
  }

  // ---- connection ----

  private open() {
    if (!this.WS) { this.log('no WebSocket available, playing offline'); return; }
    if (this.retryTimer) { clearTimeout(this.retryTimer); this.retryTimer = null; }
    if (this.ws) {
      this.ws.onopen = this.ws.onmessage = this.ws.onerror = this.ws.onclose = null;
      try { this.ws.close(); } catch { /* ignore */ }
    }
    this.setStatus('connecting');
    let ws: WebSocket;
    try {
      ws = new this.WS(this.url);
    } catch (e) {
      this.log(`bad server URL ${this.url}: ${(e as Error).message}`);
      this.wanted = false;
      this.goOffline();
      return;
    }
    this.ws = ws;
    ws.onopen = () => {
      const hello: Record<string, unknown> = { t: 'hello', v: PROTOCOL_VERSION };
      if (this.name) hello.name = this.name;
      const classic = this.costume && fitCostume(this.costume, COSTUME_CLASSIC); // what this server takes is not known yet
      if (classic) hello.costume = classic;
      if (this.token) hello.tok = this.token;
      this.sendRaw(hello, true);
    };
    ws.onmessage = (ev) => this.onData(ev.data);
    ws.onerror = () => { /* the close event follows; reported there */ };
    ws.onclose = (ev) => {
      if (this.ws !== ws) return;
      this.ws = null;
      const wasOnline = this.status === 'online';
      this.drop();
      if (ev.code === CLOSE.version) {
        this.log('server speaks another protocol version; playing offline');
        this.wanted = false;
        return;
      }
      if (wasOnline) this.log(`disconnected (${ev.code}${ev.reason ? ` ${ev.reason}` : ''}), reconnecting`);
      if (!this.wanted) return;
      const full = ev.code === CLOSE.full;
      this.scheduleRetry(full ? BACKOFF_MAX : undefined);
    };
  }

  private scheduleRetry(fixed?: number) {
    const base = fixed ?? Math.min(BACKOFF_MAX, BACKOFF_MIN * 2 ** this.attempt);
    this.attempt++;
    if (this.attempt === 3 && !this.loggedOffline) {
      this.loggedOffline = true;
      this.log(`server ${this.url} unreachable, playing offline (retrying in the background)`);
    }
    const delay = base * (0.5 + Math.random() * 0.5);
    this.retryTimer = setTimeout(() => { this.retryTimer = null; if (this.wanted) { this.stats.reconnects++; this.open(); } }, delay);
  }

  /** Connection gone: clear remote players, go offline (a retry may follow). */
  private drop() {
    this.id = null;
    this.players.clear();
    this.goOffline();
  }

  private goOffline() {
    this.setStatus('offline');
  }

  private setStatus(s: NetStatus) {
    if (this.status === s) return;
    this.status = s;
    for (const cb of [...this.statusCbs]) cb(s);
  }

  private sendRaw(msg: object, evenIfNotOnline = false) {
    const ws = this.ws;
    if (!ws || ws.readyState !== 1 || (!evenIfNotOnline && this.status !== 'online')) return;
    const s = JSON.stringify(msg);
    this.stats.bytesOut += s.length;
    ws.send(s);
  }

  private onData(raw: unknown) {
    if (typeof raw !== 'string') return;
    this.lastMsgAt = performance.now();
    this.stats.received++;
    this.stats.bytesIn += raw.length;
    let m: ServerMsg;
    try { m = JSON.parse(raw) as ServerMsg; } catch { return; }
    if (!m || typeof m !== 'object') return;
    this.handle(m);
    for (const cb of [...this.msgCbs]) cb(m);
  }

  private handle(m: ServerMsg) {
    const now = performance.now();
    switch (m.t) {
      case 'welcome': {
        this.id = m.id;
        this.uid = typeof m.uid === 'string' ? m.uid : null;
        if (validSessionToken(m.tok) && m.tok !== this.token) {
          this.token = m.tok;
          try { storage()?.setItem(SESSION_KEY, m.tok); } catch { /* blocked storage: a new identity next session */ }
        }
        this.name = m.name;
        this.limits = m.limits;
        this.attempt = 0;
        this.loggedOffline = false;
        if (!this.haveOffset) { this.offset = m.ts - now; this.haveOffset = true; }
        this.clockSamples.length = 0;
        this.players.clear();
        for (const r of m.players) if (r.id !== m.id) this.players.join(r);
        this.forceSend = true;
        this.sendAt = 0;
        this.pingAt = 0;
        this.setStatus('online');
        this.log(`online as "${m.name}" (#${m.id}, ${m.players.length} in world)`);
        this.shared.resubscribe();
        this.sendCostume();
        break;
      }
      case 'join': if (m.id !== this.id) this.players.join(m); break;
      case 'leave': this.players.leave(m.id); break;
      case 'name':
        if (m.id === this.id) this.name = m.name;
        else this.players.rename(m.id, m.name);
        break;
      case 'costume': if (m.id !== this.id) this.players.setCostume(m.id, m.costume); break;
      case 'S': {
        if (!this.haveOffset) { this.offset = m.ts - now; this.haveOffset = true; }
        for (const e of m.p as SnapshotEntry[]) {
          if (!Array.isArray(e) || e.length !== ENTRY_LEN) continue;
          const d = e.slice(1, 1 + STATE_LEN);
          if (!validState(d)) continue;
          const age = Math.max(0, Math.min(5000, Number(e[STATE_LEN + 3]) || 0));
          this.players.ingest(e[0], m.ts - age, d, String(e[STATE_LEN + 1]), Number(e[STATE_LEN + 2]) || 0, now);
        }
        break;
      }
      case 'pong': {
        const rtt = now - m.c;
        if (rtt < 0 || rtt > 10000) break;
        this.clockSamples.push({ rtt, offset: m.s + rtt / 2 - now });
        if (this.clockSamples.length > 8) this.clockSamples.shift();
        let best = this.clockSamples[0];
        for (const c of this.clockSamples) if (c.rtt < best.rtt) best = c;
        this.rtt = best.rtt;
        // slew towards the best estimate instead of jumping (avoids remote players hopping)
        const target = best.offset;
        this.offset = this.haveOffset && Math.abs(target - this.offset) < 250 ? this.offset + (target - this.offset) * 0.3 : target;
        this.haveOffset = true;
        break;
      }
      case 'err':
        this.stats.rejected++;
        if (m.c === 'version') this.log('protocol version mismatch');
        else if (m.c === 'name') this.log('name refused by the server (others still see the previous one)');
        break;
      case 'full':
        this.log(`server full (${m.max} players); retrying later`);
        break;
      default:
        this.shared.handle(m as { t: string });
    }
  }

  // ---- state ----

  private maybeSendState(now: number) {
    const s = this.source.getState();
    const d = this.tuple;
    d[0] = q2(s.position.x); d[1] = q2(s.position.y); d[2] = q2(s.position.z);
    d[3] = q2(s.velocity.x); d[4] = q2(s.velocity.y); d[5] = q2(s.velocity.z);
    d[6] = q3(s.heading); d[7] = q3(s.pitch);
    d[8] = modeIndex(s.mode); d[9] = s.grounded ? 1 : 0; d[10] = q2(s.speed);
    const anim = sanitizeToken(this.animFn(s), ANIM_MAX, 'idle');
    let changed = this.forceSend || anim !== this.lastSentAnim;
    for (let i = 0; !changed && i < STATE_LEN; i++) if (d[i] !== this.lastSent[i]) changed = true;
    if (!changed) return;
    if (!validState(d)) return; // NaN or out of the world: don't send garbage
    let tp = this.pendingTeleport;
    if (!tp && Number.isFinite(this.lastSent[0])) {
      const dx = d[0] - this.lastSent[0], dy = d[1] - this.lastSent[1], dz = d[2] - this.lastSent[2];
      const dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
      const elapsed = Math.max(now - this.lastSentAt, SEND_INTERVAL) / 1000;
      const max = this.limits?.maxSpeed ?? 150;
      if (dist > TELEPORT_DIST && dist / elapsed > max * 0.8) tp = true;
    }
    const msg: { t: 's'; d: StateTuple; a: string; tp?: 1 } = { t: 's', d: d.slice() as StateTuple, a: anim };
    if (tp) msg.tp = 1;
    this.sendRaw(msg);
    for (let i = 0; i < STATE_LEN; i++) this.lastSent[i] = d[i];
    this.lastSentAnim = anim;
    this.lastSentAt = now;
    this.forceSend = false;
    this.pendingTeleport = false;
    this.stats.sent++;
    // fixed cadence: never faster than CLIENT_SEND_HZ, without drifting when frames are late
    this.sendAt = now - this.sendAt > SEND_INTERVAL ? now + SEND_INTERVAL : this.sendAt + SEND_INTERVAL;
  }
}
