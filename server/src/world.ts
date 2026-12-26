import { createHash, randomBytes, randomInt } from 'node:crypto';
import type { WebSocket } from 'ws';
import {
  ANIM_MAX, CLIENT_SEND_HZ, CLOSE, COSTUME_MAX, INTEREST_RADIUS, PROTOCOL_VERSION, SERVER_TICK_HZ, STATE_LEN,
  sanitizeName, sanitizeToken, validKey, validSessionToken, validState, type Limits, type RosterEntry, type StateTuple,
} from '../../src/net/protocol.ts';
import { TokenBucket } from './limits.ts';
import type { ClientInfo, SharedStore, Subscriber } from './store.ts';

export interface WorldOptions {
  maxPlayers: number;
  /** client message token bucket */
  msgRate: number;
  msgBurst: number;
  /** close a client after this many dropped (over-rate) messages within 10 s */
  maxDrops: number;
  maxMessage: number;
  /** movement budget, m/s; a longer jump is a teleport */
  maxSpeed: number;
  teleportEveryMs: number;
  helloTimeoutMs: number;
  heartbeatMs: number;
  /** a shared-state member (racer) not connected for this long is removed from what it holds (store.sweep) */
  memberGraceMs: number;
  log: (msg: string) => void;
  /** display names this returns true for are refused (data/name_filter.json through src/net/nameFilter.ts) */
  nameBlocked?: (name: string) => boolean;
  /** identities refused at hello (admin bans, server/src/admin.ts) */
  uidBanned?: (uid: string) => boolean;
}

/** A connected player as the operator sees it (GET /admin/players). */
export interface AdminPlayer {
  id: number;
  uid?: string;
  name: string;
  ip: string;
  costume?: string;
  /** x, y, z in three.js world metres, when the player has sent a state */
  at?: [number, number, number];
}

export const DEFAULT_WORLD: WorldOptions = {
  maxPlayers: 64,
  msgRate: 40,
  msgBurst: 80,
  maxDrops: 150,
  maxMessage: 8192,
  // fly sprint is 75 m/s; swing and buggy stay below that. Slack for bunched packets comes from the budget cap.
  maxSpeed: 120,
  teleportEveryMs: 2000,
  helloTimeoutMs: 5000,
  heartbeatMs: 10000,
  memberGraceMs: 30000,
  log: () => {},
};

/** Distance tiers (m) and how many ticks apart a player in that tier is sent (15 Hz tick). */
const TIERS: [number, number][] = [[60, 1], [150, 2], [INTEREST_RADIUS, 3], [Infinity, 30]];

interface Conn extends Subscriber {
  id: number;
  ws: WebSocket;
  info: ClientInfo;
  joined: boolean;
  costume: string | undefined;
  state: StateTuple | null;
  anim: string;
  /** bumps on every accepted state */
  seq: number;
  teleports: number;
  /** cached snapshot entry JSON for this tick */
  entry: string;
  lastMoveAt: number;
  /** server clock (ms) when the current state arrived */
  stateAt: number;
  moveBudget: number;
  tpBucket: TokenBucket;
  msgBucket: TokenBucket;
  nameBucket: TokenBucket;
  drops: number;
  dropWindowAt: number;
  errAt: Map<string, number>;
  alive: boolean;
  /** kicked or gone: every further message from this socket is ignored */
  dead: boolean;
  /** what we last sent this connection, per other player id: that player's seq */
  sentSeq: Map<number, number>;
  helloTimer: ReturnType<typeof setTimeout> | null;
}

/**
 * One world room: every joined player sees every other (subject to interest management). Designed so a
 * front end can later route connections to several World instances (shards by area or by load); nothing
 * here is global except the shared store, which shards would share.
 */
export class World {
  readonly opts: WorldOptions;
  readonly store: SharedStore;
  private readonly conns = new Map<number, Conn>();
  // connection ids start at a random point: never handed out twice across restarts (ops are stamped with uids,
  // but a fresh id per server lifetime also keeps logs and player lists unambiguous)
  private nextId = randomInt(1, 1_000_000_000);
  private tick = 0;
  private readonly t0 = performance.now();
  private tickTimer: ReturnType<typeof setInterval>;
  private beatTimer: ReturnType<typeof setInterval>;
  private sweepTimer: ReturnType<typeof setInterval>;
  /** uid -> when its last connection closed (performance.now()) */
  private readonly goneAt = new Map<string, number>();
  /** counters for /health and tests */
  readonly stats = { joins: 0, leaves: 0, rejectedStates: 0, rateDrops: 0, kicked: 0, snapshotsSent: 0, bytesOut: 0 };

  constructor(store: SharedStore, opts: Partial<WorldOptions> = {}) {
    const given = Object.fromEntries(Object.entries(opts).filter(([, v]) => v !== undefined));
    this.opts = { ...DEFAULT_WORLD, ...given };
    this.store = store;
    this.tickTimer = setInterval(() => this.step(), 1000 / SERVER_TICK_HZ);
    this.beatTimer = setInterval(() => this.heartbeat(), this.opts.heartbeatMs);
    this.sweepTimer = setInterval(() => this.sweep(), Math.max(1000, Math.min(15000, this.opts.memberGraceMs / 2)));
    this.sweepTimer.unref?.();
  }

  /** a member is around when connected, or gone (or unseen since startup) for less than memberGraceMs */
  private present(uid: string, now = performance.now()): boolean {
    for (const c of this.conns.values()) if (c.joined && c.info.uid === uid) return true;
    return now - (this.goneAt.get(uid) ?? this.t0) < this.opts.memberGraceMs;
  }

  /** Drop the places (racers, lobby hosts) of identities that went away; called periodically. */
  sweep(): number {
    const now = performance.now();
    for (const [uid, at] of this.goneAt) if (now - at > this.opts.memberGraceMs * 4) this.goneAt.delete(uid);
    return this.store.sweep((uid) => this.present(uid, now));
  }

  get limits(): Limits {
    const o = this.opts;
    return { maxPlayers: o.maxPlayers, msgRate: o.msgRate, msgBurst: o.msgBurst, maxMessage: o.maxMessage, maxSpeed: o.maxSpeed, teleportEveryMs: o.teleportEveryMs, costume: COSTUME_MAX };
  }

  /** server clock in ms (what snapshots and pongs carry) */
  now(): number {
    return Math.round(performance.now() - this.t0);
  }

  get playerCount(): number {
    let n = 0;
    for (const c of this.conns.values()) if (c.joined) n++;
    return n;
  }

  roster(): RosterEntry[] {
    const out: RosterEntry[] = [];
    for (const c of this.conns.values()) {
      if (!c.joined) continue;
      const e: RosterEntry = { id: c.id, name: c.info.name, uid: c.info.uid };
      if (c.costume) e.costume = c.costume;
      out.push(e);
    }
    return out;
  }

  /** a display name the filter allows, else '' */
  private cleanName(raw: unknown): string {
    const name = sanitizeName(raw);
    return name && this.opts.nameBlocked?.(name) ? '' : name;
  }

  /** every joined player with IP and position (operators only: GET /admin/players) */
  adminPlayers(): AdminPlayer[] {
    const out: AdminPlayer[] = [];
    for (const c of this.conns.values()) {
      if (!c.joined) continue;
      const p: AdminPlayer = { id: c.id, uid: c.info.uid, name: c.info.name, ip: c.info.ip };
      if (c.costume) p.costume = c.costume;
      if (c.state) p.at = [c.state[0], c.state[1], c.state[2]];
      out.push(p);
    }
    return out;
  }

  /** the last display name each identity used this server lifetime (admin listings of fence authors) */
  readonly namesSeen = new Map<string, string>();
  private noteName(c: Conn) {
    if (!c.info.uid) return;
    this.namesSeen.delete(c.info.uid);
    this.namesSeen.set(c.info.uid, c.info.name);
    if (this.namesSeen.size > 5000) this.namesSeen.delete(this.namesSeen.keys().next().value!);
  }

  /** Close every connection `match` picks (operator kick / ban). Returns how many. */
  kickWhere(match: (p: AdminPlayer) => boolean, reason = 'removed by an operator'): number {
    let n = 0;
    for (const c of [...this.conns.values()]) {
      if (c.dead || !match({ id: c.id, uid: c.info.uid, name: c.info.name, ip: c.info.ip })) continue;
      this.kick(c, CLOSE.kicked, reason);
      n++;
    }
    return n;
  }

  accept(ws: WebSocket, ip: string): void {
    const id = this.nextId++;
    const now = performance.now();
    const o = this.opts;
    const c: Conn = {
      id, ws, info: { id, name: '', ip }, joined: false, costume: undefined,
      state: null, anim: 'idle', seq: 0, teleports: 0, entry: '',
      lastMoveAt: now, stateAt: 0, moveBudget: 0,
      tpBucket: new TokenBucket(1000 / o.teleportEveryMs, 3, now),
      msgBucket: new TokenBucket(o.msgRate, o.msgBurst, now),
      nameBucket: new TokenBucket(0.5, 2, now),
      drops: 0, dropWindowAt: now, errAt: new Map(), alive: true, dead: false, sentSeq: new Map(),
      helloTimer: null,
      send: (data: string) => {
        if (ws.readyState === 1) { ws.send(data); this.stats.bytesOut += data.length; }
      },
    };
    c.helloTimer = setTimeout(() => { if (!c.joined) this.kick(c, CLOSE.helloTimeout, 'no hello'); }, o.helloTimeoutMs);
    this.conns.set(id, c);
    ws.on('message', (data, isBinary) => this.onMessage(c, data as Buffer, isBinary));
    ws.on('pong', () => { c.alive = true; });
    ws.on('close', () => this.remove(c));
    ws.on('error', () => this.remove(c));
  }

  close(): void {
    clearInterval(this.tickTimer);
    clearInterval(this.beatTimer);
    clearInterval(this.sweepTimer);
    for (const c of this.conns.values()) {
      try { c.ws.close(CLOSE.shutdown, 'server shutting down'); } catch { /* ignore */ }
    }
  }

  // ---- messages ----

  private onMessage(c: Conn, data: Buffer, isBinary: boolean) {
    // messages already buffered (or still arriving) after a kick must not rename, broadcast or write state
    if (c.dead) return;
    c.alive = true;
    const now = performance.now();
    if (!c.msgBucket.take(1, now)) {
      this.stats.rateDrops++;
      if (now - c.dropWindowAt > 10000) { c.dropWindowAt = now; c.drops = 0; }
      if (++c.drops > this.opts.maxDrops) { this.kick(c, CLOSE.rate, 'rate limit'); return; }
      this.err(c, 'rate', now);
      return;
    }
    if (isBinary || data.length > this.opts.maxMessage) { this.kick(c, CLOSE.bad, 'bad message'); return; }
    let m: Record<string, unknown>;
    try { m = JSON.parse(data.toString('utf8')); } catch { this.kick(c, CLOSE.bad, 'bad json'); return; }
    if (!m || typeof m !== 'object' || typeof m.t !== 'string') { this.kick(c, CLOSE.bad, 'bad message'); return; }

    if (!c.joined) {
      if (m.t !== 'hello') { this.kick(c, CLOSE.bad, 'hello first'); return; }
      this.hello(c, m);
      return;
    }
    switch (m.t) {
      case 's': this.onState(c, m, now); break;
      case 'ping': c.send(JSON.stringify({ t: 'pong', c: typeof m.c === 'number' ? m.c : 0, s: this.now() })); break;
      case 'name': {
        if (!c.nameBucket.take(1, now)) { this.err(c, 'rate', now); break; }
        const name = this.cleanName(m.name);
        if (!name) { if (sanitizeName(m.name)) this.err(c, 'name', now); break; }
        if (name === c.info.name) break;
        c.info.name = name;
        this.noteName(c);
        this.broadcast(JSON.stringify({ t: 'name', id: c.id, name }));
        break;
      }
      case 'costume': {
        if (!c.nameBucket.take(1, now)) { this.err(c, 'rate', now); break; }
        const costume = sanitizeToken(m.costume, COSTUME_MAX, '');
        if (!costume || costume === c.costume) break;
        c.costume = costume;
        this.broadcast(JSON.stringify({ t: 'costume', id: c.id, costume }));
        break;
      }
      case 'sub': {
        const res = validKey(m.k) ? this.store.subscribe(m.k, c) : 'unknown-key';
        if (res !== true) c.send(JSON.stringify({ t: 'sr', k: String(m.k).slice(0, 64), c: res }));
        break;
      }
      case 'unsub':
        if (validKey(m.k)) this.store.unsubscribe(m.k, c);
        break;
      case 'op': {
        const r = typeof m.r === 'number' ? m.r : undefined;
        if (!validKey(m.k)) { c.send(JSON.stringify({ t: 'sr', k: '', c: 'unknown-key', r })); break; }
        const res = this.store.op(m.k, m.o, c, r);
        if (!res.ok) c.send(JSON.stringify({ t: 'sr', k: m.k, c: res.code, r }));
        break;
      }
      case 'hello': break; // repeated hello: ignore
      default: this.err(c, 'unknown', now);
    }
  }

  private hello(c: Conn, m: Record<string, unknown>) {
    if (c.helloTimer) { clearTimeout(c.helloTimer); c.helloTimer = null; }
    if (m.v !== PROTOCOL_VERSION) {
      c.send(JSON.stringify({ t: 'err', c: 'version', m: `server speaks protocol ${PROTOCOL_VERSION}` }));
      this.kick(c, CLOSE.version, 'protocol version');
      return;
    }
    if (this.playerCount >= this.opts.maxPlayers) {
      c.send(JSON.stringify({ t: 'full', max: this.opts.maxPlayers }));
      this.kick(c, CLOSE.full, 'world full');
      return;
    }
    c.info.name = this.cleanName(m.name) || `Guest ${c.id}`;
    c.costume = sanitizeToken(m.costume, COSTUME_MAX, '') || undefined;
    // identity: the session token this client was given before (a reconnect, a reload, a server restart) keeps its
    // uid; none, a malformed one, or one another live connection holds gets a fresh random token. The uid is a hash
    // of the token, so the uid (broadcast in ops and the roster) never reveals the token.
    let tok = validSessionToken(m.tok) ? m.tok : null;
    if (tok) {
      const uid = uidOf(tok);
      for (const o of this.conns.values()) if (o !== c && o.joined && o.info.uid === uid) { tok = null; break; }
    }
    tok ??= randomBytes(24).toString('base64url');
    c.info.uid = uidOf(tok);
    if (this.opts.uidBanned?.(c.info.uid)) { this.kick(c, CLOSE.kicked, 'banned'); return; }
    this.noteName(c);
    this.goneAt.delete(c.info.uid);
    c.joined = true;
    this.stats.joins++;
    c.send(JSON.stringify({
      t: 'welcome', id: c.id, uid: c.info.uid, tok, name: c.info.name, ts: this.now(), hz: SERVER_TICK_HZ, send: CLIENT_SEND_HZ,
      players: this.roster(), limits: this.limits,
    }));
    const join: RosterEntry & { t: string } = { t: 'join', id: c.id, name: c.info.name, uid: c.info.uid };
    if (c.costume) join.costume = c.costume;
    this.broadcast(JSON.stringify(join), c);
    this.opts.log(`join #${c.id} ${c.info.uid} "${c.info.name}" from ${c.info.ip} (${this.playerCount} online)`);
  }

  private onState(c: Conn, m: Record<string, unknown>, now: number) {
    const d = m.d;
    if (!validState(d)) { this.reject(c, 'state', now); return; }
    const anim = sanitizeToken(m.a, ANIM_MAX, 'idle');
    const o = this.opts;
    const cap = o.maxSpeed * 1.5 + 10;
    c.moveBudget = Math.min(cap, c.moveBudget + ((now - c.lastMoveAt) / 1000) * o.maxSpeed);
    c.lastMoveAt = now;
    if (c.state) {
      const dx = d[0] - c.state[0], dy = d[1] - c.state[1], dz = d[2] - c.state[2];
      const dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
      if (m.tp === 1 || dist > c.moveBudget) {
        if (!c.tpBucket.take(1, now)) { this.reject(c, 'speed', now); return; }
        c.teleports++;
        c.moveBudget = cap;
      } else {
        c.moveBudget -= dist;
      }
    } else {
      c.moveBudget = cap;
    }
    // copy: never keep the parsed array (it is the client's object)
    const s = (c.state ??= new Array(STATE_LEN).fill(0) as StateTuple);
    for (let i = 0; i < STATE_LEN; i++) s[i] = d[i];
    c.anim = anim;
    c.stateAt = this.now();
    c.seq++;
  }

  private reject(c: Conn, code: string, now: number) {
    this.stats.rejectedStates++;
    this.err(c, code, now);
  }

  /** Error notice, at most one per code per second per client. */
  private err(c: Conn, code: string, now: number) {
    const at = c.errAt.get(code) ?? -Infinity;
    if (now - at < 1000) return;
    c.errAt.set(code, now);
    c.send(JSON.stringify({ t: 'err', c: code }));
  }

  private kick(c: Conn, code: number, reason: string) {
    if (c.dead) return; // one kick per connection (a flood would otherwise log and count one per message)
    this.stats.kicked++;
    this.opts.log(`kick #${c.id} "${c.info.name}": ${reason}`);
    this.remove(c);
    const ws = c.ws;
    // frames still arrive (the close handshake needs them) but nothing reads their messages any more
    ws.removeAllListeners('message');
    try { ws.close(code, reason); } catch { /* ignore */ }
    // don't wait for the close handshake
    setTimeout(() => { try { ws.terminate(); } catch { /* ignore */ } }, 1000).unref?.();
  }

  private remove(c: Conn) {
    c.dead = true;
    if (!this.conns.delete(c.id)) return;
    if (c.helloTimer) clearTimeout(c.helloTimer);
    this.store.dropSubscriber(c);
    for (const other of this.conns.values()) other.sentSeq.delete(c.id);
    if (c.joined) {
      if (c.info.uid) this.goneAt.set(c.info.uid, performance.now());
      this.stats.leaves++;
      this.broadcast(JSON.stringify({ t: 'leave', id: c.id }));
      this.opts.log(`leave #${c.id} "${c.info.name}" (${this.playerCount} online)`);
    }
  }

  private broadcast(data: string, except?: Conn) {
    for (const c of this.conns.values()) if (c.joined && c !== except) c.send(data);
  }

  // ---- tick ----

  private step() {
    this.tick++;
    const ts = this.now();
    const movers: Conn[] = [];
    for (const c of this.conns.values()) {
      if (!c.joined || !c.state) continue;
      movers.push(c);
      c.entry = JSON.stringify([c.id, ...c.state, c.anim, c.teleports, Math.max(0, ts - c.stateAt)]);
    }
    if (movers.length < 2) return;
    for (const to of movers) {
      if (to.ws.bufferedAmount > 256 * 1024) continue; // slow consumer: skip a tick rather than queue forever
      const parts: string[] = [];
      const [x, y, z] = to.state!;
      for (const p of movers) {
        if (p === to || to.sentSeq.get(p.id) === p.seq) continue;
        const dx = p.state![0] - x, dy = p.state![1] - y, dz = p.state![2] - z;
        const dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
        let every = 1;
        for (const [r, e] of TIERS) if (dist < r) { every = e; break; }
        // first sight of a player goes out at once; otherwise stagger by id so tiers spread over ticks
        if (every > 1 && to.sentSeq.has(p.id) && (this.tick + p.id) % every !== 0) continue;
        to.sentSeq.set(p.id, p.seq);
        parts.push(p.entry);
      }
      if (!parts.length) continue;
      to.send(`{"t":"S","ts":${ts},"p":[${parts.join(',')}]}`);
      this.stats.snapshotsSent++;
    }
  }

  private heartbeat() {
    for (const c of this.conns.values()) {
      if (!c.alive) { this.opts.log(`timeout #${c.id}`); try { c.ws.terminate(); } catch { /* ignore */ } this.remove(c); continue; }
      c.alive = false;
      try { c.ws.ping(); } catch { /* ignore */ }
    }
  }
}

/** the public identity of a session token: 'u' + 15 hex chars of its SHA-256 (fits race ids' 16-char alphanumerics) */
export function uidOf(token: string): string {
  return 'u' + createHash('sha256').update(token).digest('hex').slice(0, 15);
}
