import fs from 'node:fs';
import path from 'node:path';
import { validKey } from '../../src/net/protocol.ts';
import { TokenBucket } from './limits.ts';

/** Who sent an op (passed to validate / apply). */
export interface ClientInfo {
  /** this connection */
  id: number;
  /** stable identity across reconnects and restarts (from the client's session token); the `by` of its ops */
  uid?: string;
  name: string;
  ip: string;
}

/** the identity ops are stamped with */
export const whoOf = (info: ClientInfo): string | number => info.uid ?? info.id;

/** A per-key rule set. Register with SharedStore.registerKey(key | 'prefix:*', spec). */
export interface KeySpec<S = any, O = any> {
  /** value of a key nobody has written yet (a function for mutable values, so keys don't share one object) */
  initial: S | (() => S);
  /** reject anything malformed or not allowed; the op is untrusted JSON */
  validate(op: unknown, client: ClientInfo, state: S): boolean;
  /** pure-ish reducer: return the new state (may mutate and return `state` for big values) */
  apply(state: S, op: O, client: ClientInfo | null): S;
  /** per client and key; default 10 (every client is also held to the store's per-connection rate across keys) */
  maxOpsPerSec?: number;
  /** 'prefix:*' families only: most distinct keys the family may hold (default 64); ops on new names beyond it get 'limit' */
  maxKeys?: number;
  /** write ops to the event log and the value to the snapshot; default false (in memory only) */
  persist: boolean;
  /**
   * broadcast only the op (clients reduce it themselves); default false: ops carry the new value. A function picks
   * per op (the Fence: strokes go as deltas, admin repaints / rollbacks carry the whole value)
   */
  delta?: boolean | ((op: O) => boolean);
  /**
   * Exact keys only: identities (ClientInfo.uid / id) the value holds a place for (a race's racers). With onGone,
   * SharedStore.sweep() applies onGone's ops as each identity that is no longer around (it left the race).
   */
  members?(state: S): string[];
  onGone?(state: S, who: string): O[];
}

/** Something that receives broadcasts (a connection). */
export interface Subscriber {
  info: ClientInfo;
  send(data: string): void;
  /** per-key op buckets, owned by the store */
  opBuckets?: Map<string, TokenBucket>;
  /** op bucket across every key, owned by the store */
  opBucket?: TokenBucket;
  /** keys this subscriber is subscribed to, owned by the store */
  subKeys?: Set<string>;
}

/** Per-connection limits that hold whatever the key specs say. */
export interface StoreLimits {
  /** ops per second per connection across all keys (token bucket refill) and its burst */
  opsPerSec: number;
  opsBurst: number;
  /** distinct keys one connection may write to, and subscribe to */
  maxKeysPerConn: number;
  maxSubsPerConn: number;
}

export const DEFAULT_STORE_LIMITS: StoreLimits = { opsPerSec: 30, opsBurst: 60, maxKeysPerConn: 32, maxSubsPerConn: 32 };
const DEFAULT_FAMILY_KEYS = 64;

export type RejectCode = 'unknown-key' | 'invalid' | 'rate' | 'limit';
export type OpResult = { ok: true; seq: number } | { ok: false; code: RejectCode };

interface Pending {
  line?: string;
  deliver: () => void;
}

/**
 * Shared key/value store with an append-only event log.
 *
 * - Keys are registered with a validator and a reducer (KeySpec); unknown keys are refused.
 * - Persistent keys: every accepted op is appended to `<dir>/events.jsonl` before it is broadcast, so an
 *   acknowledged op survives a crash (ops are batched per event-loop turn into one synchronous append).
 *   `<dir>/state.json` is a periodic snapshot (every 5 s while dirty, and on close); on start the store loads
 *   it and replays the newer events. The log is never rewritten: it is also the history (race results...).
 * - appendEvent(type, data) logs other facts (e.g. a finished race) to the same file.
 * - A key exists (in memory, in the snapshot) only once an op on it was applied: reading or subscribing to an
 *   unwritten key returns its initial value without storing it. Families ('prefix:*') hold at most `maxKeys`
 *   names. Every connection is held to StoreLimits across keys (op rate, keys written, subscriptions).
 */
export class SharedStore {
  readonly dir: string | null;
  private readonly specs = new Map<string, KeySpec>();
  private readonly prefixes: [string, KeySpec][] = [];
  private readonly values = new Map<string, unknown>();
  /** stored keys per family prefix */
  private readonly familyCount = new Map<string, number>();
  readonly limits: StoreLimits;
  private writing = false;
  private tmpN = 0;
  private readonly subs = new Map<string, Set<Subscriber>>();
  private seq = 0;
  private snapshotSeq = 0;
  private dirty = false;
  private pending: Pending[] = [];
  private flushScheduled = false;
  private snapshotTimer: ReturnType<typeof setInterval> | null = null;
  private readonly log: (msg: string) => void;
  private closed = false;

  constructor(opts: { dir?: string | null; log?: (msg: string) => void; snapshotEveryMs?: number; limits?: Partial<StoreLimits> } = {}) {
    this.dir = opts.dir ?? null;
    this.log = opts.log ?? (() => {});
    this.limits = { ...DEFAULT_STORE_LIMITS, ...opts.limits };
    if (this.dir) {
      fs.mkdirSync(this.dir, { recursive: true });
      this.snapshotTimer = setInterval(() => this.snapshotAsync(), opts.snapshotEveryMs ?? 5000);
      this.snapshotTimer.unref?.();
    }
  }

  get eventsPath() { return this.dir ? path.join(this.dir, 'events.jsonl') : null; }
  get statePath() { return this.dir ? path.join(this.dir, 'state.json') : null; }
  get lastSeq() { return this.seq; }

  /** `key` is exact, or a prefix pattern ending in '*' ('race:*' covers 'race:1', 'race:spring'). */
  registerKey<S, O>(key: string, spec: KeySpec<S, O>): void {
    if (key.endsWith('*')) this.prefixes.push([key.slice(0, -1), spec as KeySpec]);
    else this.specs.set(key, spec as KeySpec);
  }

  spec(key: string): KeySpec | undefined {
    return this.match(key)?.[1];
  }

  /** [family prefix ('' for an exact key), spec] */
  private match(key: string): [string, KeySpec] | undefined {
    if (!validKey(key)) return undefined;
    const exact = this.specs.get(key);
    if (exact) return ['', exact];
    let best: [string, KeySpec] | undefined;
    for (const p of this.prefixes) if (key.startsWith(p[0]) && (!best || p[0].length > best[0].length)) best = p;
    return best;
  }

  /** The key's value, or its initial value when nobody has written it (not stored: only applied ops store). */
  get(key: string): unknown {
    if (this.values.has(key)) return this.values.get(key);
    const spec = this.spec(key);
    if (!spec) return undefined;
    return typeof spec.initial === 'function' ? (spec.initial as () => unknown)() : structuredClone(spec.initial);
  }

  private set(key: string, v: unknown) {
    if (!this.values.has(key)) {
      const fam = this.match(key)?.[0];
      if (fam) this.familyCount.set(fam, (this.familyCount.get(fam) ?? 0) + 1);
    }
    this.values.set(key, v);
  }

  /** a new name in a family that is full */
  private familyFull(key: string): boolean {
    if (this.values.has(key)) return false;
    const m = this.match(key);
    if (!m || !m[0]) return false;
    return (this.familyCount.get(m[0]) ?? 0) >= (m[1].maxKeys ?? DEFAULT_FAMILY_KEYS);
  }

  /** Load the snapshot and replay newer events. Call after every key is registered. */
  load(): { keys: number; replayed: number } {
    if (!this.dir) return { keys: 0, replayed: 0 };
    let keys = 0, replayed = 0;
    const sp = this.statePath!;
    // temp files of snapshots cut short by a crash
    for (const f of fs.readdirSync(this.dir)) if (/^state\.json\.\d+\.tmp$/.test(f)) fs.rmSync(path.join(this.dir, f), { force: true });
    if (fs.existsSync(sp)) {
      try {
        const snap = JSON.parse(fs.readFileSync(sp, 'utf8')) as { seq: number; values: Record<string, unknown> };
        this.seq = this.snapshotSeq = snap.seq | 0;
        for (const [k, v] of Object.entries(snap.values ?? {})) {
          if (this.spec(k)?.persist) { this.set(k, v); keys++; }
        }
      } catch (e) {
        this.log(`store: state.json unreadable (${(e as Error).message}); rebuilding from the event log`);
        this.seq = this.snapshotSeq = 0;
        this.values.clear();
        this.familyCount.clear();
      }
    }
    const ep = this.eventsPath!;
    if (fs.existsSync(ep)) {
      const buf = fs.readFileSync(ep);
      // a crash mid-append leaves a torn last line: cut it off, or the next append is glued onto it and that
      // acknowledged op is unreadable on the following restart
      if (buf.length && buf[buf.length - 1] !== 0x0a) {
        const keep = buf.lastIndexOf(0x0a) + 1;
        fs.truncateSync(ep, keep);
        this.log(`store: dropped a torn last line in events.jsonl (${buf.length - keep} bytes)`);
      }
      for (const line of buf.toString('utf8').split('\n')) {
        if (!line) continue;
        let ev: { seq: number; k?: string; o?: unknown };
        try { ev = JSON.parse(line); } catch { continue; } // a torn last line after a crash
        if (typeof ev.seq !== 'number') continue;
        if (ev.seq > this.seq) this.seq = ev.seq;
        if (ev.seq <= this.snapshotSeq || typeof ev.k !== 'string') continue;
        const spec = this.spec(ev.k);
        if (!spec?.persist) continue;
        try {
          this.set(ev.k, spec.apply(this.get(ev.k), ev.o, null));
          replayed++;
        } catch (e) {
          this.log(`store: replay of #${ev.seq} on ${ev.k} failed: ${(e as Error).message}`);
        }
      }
    }
    if (replayed) this.dirty = true;
    return { keys, replayed };
  }

  // ---- subscriptions ----

  /** Subscribe and send the current value; 'limit' past StoreLimits.maxSubsPerConn. */
  subscribe(key: string, sub: Subscriber): true | 'unknown-key' | 'limit' {
    if (!this.spec(key)) return 'unknown-key';
    const mine = (sub.subKeys ??= new Set());
    if (!mine.has(key) && mine.size >= this.limits.maxSubsPerConn) return 'limit';
    mine.add(key);
    let set = this.subs.get(key);
    if (!set) this.subs.set(key, (set = new Set()));
    set.add(sub);
    sub.send(JSON.stringify({ t: 'sv', k: key, v: this.get(key) }));
    return true;
  }

  unsubscribe(key: string, sub: Subscriber): void {
    sub.subKeys?.delete(key);
    const set = this.subs.get(key);
    if (!set) return;
    set.delete(sub);
    if (set.size === 0) this.subs.delete(key);
  }

  dropSubscriber(sub: Subscriber): void {
    sub.subKeys?.clear();
    for (const [k, set] of this.subs) {
      set.delete(sub);
      if (set.size === 0) this.subs.delete(k);
    }
  }

  // ---- writes ----

  /** Validate, apply, log and broadcast one client op. `req` is echoed to the sender. */
  op(key: string, op: unknown, from: Subscriber, req?: number): OpResult {
    const spec = this.spec(key);
    if (!spec) return { ok: false, code: 'unknown-key' };
    const L = this.limits;
    const buckets = (from.opBuckets ??= new Map());
    let bucket = buckets.get(key);
    if (!bucket) {
      // a fresh bucket per key name would otherwise hand out a fresh burst for every new name
      if (buckets.size >= L.maxKeysPerConn) return { ok: false, code: 'limit' };
      const rate = spec.maxOpsPerSec ?? 10;
      buckets.set(key, (bucket = new TokenBucket(rate, Math.max(1, rate * 2))));
    }
    const conn = (from.opBucket ??= new TokenBucket(L.opsPerSec, L.opsBurst));
    if (!conn.take()) return { ok: false, code: 'rate' };
    if (!bucket.take()) return { ok: false, code: 'rate' };
    return this.commit(key, spec, op, from, req);
  }

  /**
   * An operator's op (server/src/admin.ts): validated, applied, logged and broadcast like a client op, without the
   * client rate limits, as identity `admin`.
   */
  adminOp(key: string, op: unknown): OpResult {
    const spec = this.spec(key);
    if (!spec) return { ok: false, code: 'unknown-key' };
    return this.commit(key, spec, op, { info: { id: 0, uid: 'admin', name: 'admin', ip: '' }, send: () => {} });
  }

  /** validate, apply, log and broadcast (no rate limits: op() checks those) */
  private commit(key: string, spec: KeySpec, op: unknown, from: Subscriber, req?: number): OpResult {
    const state = this.get(key);
    let ok = false;
    try { ok = spec.validate(op, from.info, state) === true; } catch { ok = false; }
    if (!ok) return { ok: false, code: 'invalid' };
    if (this.familyFull(key)) return { ok: false, code: 'limit' };
    const next = spec.apply(state, op, from.info);
    this.set(key, next);
    const seq = ++this.seq;
    const msg: Record<string, unknown> = { t: 'so', k: key, o: op, by: whoOf(from.info) };
    if (!(typeof spec.delta === 'function' ? spec.delta(op) : spec.delta)) msg.v = next;
    const shared = JSON.stringify(msg);
    const own = req !== undefined ? JSON.stringify({ ...msg, r: req }) : shared;
    const subs = this.subs.get(key);
    const deliver = () => {
      if (subs) for (const s of subs) s.send(s === from ? own : shared);
      if (!subs?.has(from)) from.send(own);
    };
    let line: string | undefined;
    if (spec.persist && this.dir) {
      line = JSON.stringify({ seq, ts: new Date().toISOString(), k: key, o: op, by: `${from.info.name}#${from.info.id}${from.info.uid ? `/${from.info.uid}` : ''}` });
      this.dirty = true;
    }
    this.queue({ line, deliver });
    return { ok: true, seq };
  }

  /**
   * For every exact key whose spec lists members: each member `present(who)` says is gone gets the spec's onGone
   * ops applied as itself (validated, logged and broadcast like a client op). The World calls this periodically.
   * Returns the number of ops applied.
   */
  sweep(present: (who: string) => boolean): number {
    let n = 0;
    for (const [key, spec] of this.specs) {
      if (!spec.members || !spec.onGone || !this.values.has(key)) continue;
      const gone = [...new Set(spec.members(this.values.get(key)))].filter((w) => !present(w));
      for (const who of gone) {
        const sub: Subscriber = { info: { id: 0, uid: who, name: 'server', ip: '' }, send: () => {} };
        for (const op of spec.onGone(this.values.get(key), who)) if (this.commit(key, spec, op, sub).ok) n++;
      }
    }
    return n;
  }

  /** Append a server-side fact (race result, moderation note...) to the event log. */
  appendEvent(type: string, data: unknown): number {
    const seq = ++this.seq;
    if (this.dir) this.queue({ line: JSON.stringify({ seq, ts: new Date().toISOString(), e: type, d: data }), deliver: () => {} });
    return seq;
  }

  /** Read logged facts back (newest last). Reads the file: meant for occasional queries, not per tick. */
  readEvents(opts: { type?: string; key?: string; limit?: number } = {}): Record<string, unknown>[] {
    this.flush();
    const ep = this.eventsPath;
    if (!ep || !fs.existsSync(ep)) return [];
    const out: Record<string, unknown>[] = [];
    for (const line of fs.readFileSync(ep, 'utf8').split('\n')) {
      if (!line) continue;
      try {
        const ev = JSON.parse(line);
        if (opts.type && ev.e !== opts.type) continue;
        if (opts.key && ev.k !== opts.key) continue;
        out.push(ev);
      } catch { /* torn line */ }
    }
    return opts.limit ? out.slice(-opts.limit) : out;
  }

  private queue(p: Pending) {
    this.pending.push(p);
    if (!this.flushScheduled) {
      this.flushScheduled = true;
      setImmediate(() => this.flush());
    }
  }

  /** Write queued log lines (one synchronous append), then deliver their broadcasts. */
  flush(): void {
    this.flushScheduled = false;
    if (!this.pending.length) return;
    const batch = this.pending;
    this.pending = [];
    const lines = batch.filter((p) => p.line).map((p) => p.line + '\n').join('');
    if (lines && this.eventsPath) fs.appendFileSync(this.eventsPath, lines);
    for (const p of batch) p.deliver();
  }

  /** The snapshot body: every persistent value as of the current seq (consistent with the log at that seq). */
  private snapshotBody(): string {
    this.flush();
    const values: Record<string, unknown> = {};
    for (const [k, v] of this.values) if (this.spec(k)?.persist) values[k] = v;
    this.snapshotSeq = this.seq;
    this.dirty = false;
    return JSON.stringify({ seq: this.seq, savedAt: new Date().toISOString(), values });
  }

  /** Write state.json now (atomically: temp file + rename) when something changed. */
  snapshot(): void {
    if (!this.dir || !this.dirty) return;
    const tmp = `${this.statePath}.${++this.tmpN}.tmp`;
    fs.writeFileSync(tmp, this.snapshotBody());
    fs.renameSync(tmp, this.statePath!);
  }

  /**
   * The periodic snapshot, off the event loop: the body is built synchronously (one consistent cut), then
   * written and renamed asynchronously. An older snapshot landing after a newer one is still correct: load()
   * replays every logged op after the snapshot's seq.
   */
  private snapshotAsync(): void {
    if (!this.dir || !this.dirty || this.writing) return;
    const body = this.snapshotBody();
    const tmp = `${this.statePath}.${++this.tmpN}.tmp`;
    this.writing = true;
    fs.promises.writeFile(tmp, body)
      .then(() => fs.promises.rename(tmp, this.statePath!))
      .catch((e: Error) => {
        this.dirty = true;
        this.log(`store: snapshot failed (${e.message})`);
        return fs.promises.rm(tmp, { force: true }).catch(() => {});
      })
      .finally(() => { this.writing = false; });
  }

  close(): void {
    if (this.closed) return;
    this.closed = true;
    if (this.snapshotTimer) clearInterval(this.snapshotTimer);
    this.flush();
    this.snapshot();
  }
}
