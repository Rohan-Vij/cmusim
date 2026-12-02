import fs from 'node:fs';
import path from 'node:path';
import { validKey } from '../../src/net/protocol.ts';
import { TokenBucket } from './limits.ts';

/** Who sent an op (passed to validate / apply). */
export interface ClientInfo {
  id: number;
  name: string;
  ip: string;
}

/** A per-key rule set. Register with SharedStore.registerKey(key | 'prefix:*', spec). */
export interface KeySpec<S = any, O = any> {
  /** value of a key nobody has written yet (a function for mutable values, so keys don't share one object) */
  initial: S | (() => S);
  /** reject anything malformed or not allowed; the op is untrusted JSON */
  validate(op: unknown, client: ClientInfo, state: S): boolean;
  /** pure-ish reducer: return the new state (may mutate and return `state` for big values) */
  apply(state: S, op: O, client: ClientInfo | null): S;
  /** per client and key; default 10 */
  maxOpsPerSec?: number;
  /** write ops to the event log and the value to the snapshot; default false (in memory only) */
  persist: boolean;
  /** broadcast only the op (clients reduce it themselves); default false: ops carry the new value */
  delta?: boolean;
}

/** Something that receives broadcasts (a connection). */
export interface Subscriber {
  info: ClientInfo;
  send(data: string): void;
  /** per-key op buckets, owned by the store */
  opBuckets?: Map<string, TokenBucket>;
}

export type OpResult = { ok: true; seq: number } | { ok: false; code: 'unknown-key' | 'invalid' | 'rate' };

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
 */
export class SharedStore {
  readonly dir: string | null;
  private readonly specs = new Map<string, KeySpec>();
  private readonly prefixes: [string, KeySpec][] = [];
  private readonly values = new Map<string, unknown>();
  private readonly subs = new Map<string, Set<Subscriber>>();
  private seq = 0;
  private snapshotSeq = 0;
  private dirty = false;
  private pending: Pending[] = [];
  private flushScheduled = false;
  private snapshotTimer: ReturnType<typeof setInterval> | null = null;
  private readonly log: (msg: string) => void;
  private closed = false;

  constructor(opts: { dir?: string | null; log?: (msg: string) => void; snapshotEveryMs?: number } = {}) {
    this.dir = opts.dir ?? null;
    this.log = opts.log ?? (() => {});
    if (this.dir) {
      fs.mkdirSync(this.dir, { recursive: true });
      this.snapshotTimer = setInterval(() => this.snapshot(), opts.snapshotEveryMs ?? 5000);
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
    if (!validKey(key)) return undefined;
    const exact = this.specs.get(key);
    if (exact) return exact;
    let best: [string, KeySpec] | undefined;
    for (const p of this.prefixes) if (key.startsWith(p[0]) && (!best || p[0].length > best[0].length)) best = p;
    return best?.[1];
  }

  get(key: string): unknown {
    if (this.values.has(key)) return this.values.get(key);
    const spec = this.spec(key);
    if (!spec) return undefined;
    const v = typeof spec.initial === 'function' ? (spec.initial as () => unknown)() : structuredClone(spec.initial);
    this.values.set(key, v);
    return v;
  }

  /** Load the snapshot and replay newer events. Call after every key is registered. */
  load(): { keys: number; replayed: number } {
    if (!this.dir) return { keys: 0, replayed: 0 };
    let keys = 0, replayed = 0;
    const sp = this.statePath!;
    if (fs.existsSync(sp)) {
      try {
        const snap = JSON.parse(fs.readFileSync(sp, 'utf8')) as { seq: number; values: Record<string, unknown> };
        this.seq = this.snapshotSeq = snap.seq | 0;
        for (const [k, v] of Object.entries(snap.values ?? {})) {
          if (this.spec(k)?.persist) { this.values.set(k, v); keys++; }
        }
      } catch (e) {
        this.log(`store: state.json unreadable (${(e as Error).message}); rebuilding from the event log`);
        this.seq = this.snapshotSeq = 0;
        this.values.clear();
      }
    }
    const ep = this.eventsPath!;
    if (fs.existsSync(ep)) {
      for (const line of fs.readFileSync(ep, 'utf8').split('\n')) {
        if (!line) continue;
        let ev: { seq: number; k?: string; o?: unknown };
        try { ev = JSON.parse(line); } catch { continue; } // a torn last line after a crash
        if (typeof ev.seq !== 'number') continue;
        if (ev.seq > this.seq) this.seq = ev.seq;
        if (ev.seq <= this.snapshotSeq || typeof ev.k !== 'string') continue;
        const spec = this.spec(ev.k);
        if (!spec?.persist) continue;
        try {
          this.values.set(ev.k, spec.apply(this.get(ev.k), ev.o, null));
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

  subscribe(key: string, sub: Subscriber): boolean {
    if (!this.spec(key)) return false;
    let set = this.subs.get(key);
    if (!set) this.subs.set(key, (set = new Set()));
    set.add(sub);
    sub.send(JSON.stringify({ t: 'sv', k: key, v: this.get(key) }));
    return true;
  }

  unsubscribe(key: string, sub: Subscriber): void {
    const set = this.subs.get(key);
    if (!set) return;
    set.delete(sub);
    if (set.size === 0) this.subs.delete(key);
  }

  dropSubscriber(sub: Subscriber): void {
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
    const buckets = (from.opBuckets ??= new Map());
    let bucket = buckets.get(key);
    if (!bucket) {
      const rate = spec.maxOpsPerSec ?? 10;
      buckets.set(key, (bucket = new TokenBucket(rate, Math.max(1, rate * 2))));
    }
    if (!bucket.take()) return { ok: false, code: 'rate' };
    const state = this.get(key);
    let ok = false;
    try { ok = spec.validate(op, from.info, state) === true; } catch { ok = false; }
    if (!ok) return { ok: false, code: 'invalid' };
    const next = spec.apply(state, op, from.info);
    this.values.set(key, next);
    const seq = ++this.seq;
    const msg: Record<string, unknown> = { t: 'so', k: key, o: op, by: from.info.id };
    if (!spec.delta) msg.v = next;
    const shared = JSON.stringify(msg);
    const own = req !== undefined ? JSON.stringify({ ...msg, r: req }) : shared;
    const subs = this.subs.get(key);
    const deliver = () => {
      if (subs) for (const s of subs) s.send(s === from ? own : shared);
      if (!subs?.has(from)) from.send(own);
    };
    let line: string | undefined;
    if (spec.persist && this.dir) {
      line = JSON.stringify({ seq, ts: new Date().toISOString(), k: key, o: op, by: `${from.info.name}#${from.info.id}` });
      this.dirty = true;
    }
    this.queue({ line, deliver });
    return { ok: true, seq };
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

  /** Write state.json (atomically: temp file + rename) when something changed. */
  snapshot(): void {
    if (!this.dir || !this.dirty) return;
    this.flush();
    const values: Record<string, unknown> = {};
    for (const [k, v] of this.values) if (this.spec(k)?.persist) values[k] = v;
    const tmp = this.statePath + '.tmp';
    fs.writeFileSync(tmp, JSON.stringify({ seq: this.seq, savedAt: new Date().toISOString(), values }));
    fs.renameSync(tmp, this.statePath!);
    this.snapshotSeq = this.seq;
    this.dirty = false;
  }

  close(): void {
    if (this.closed) return;
    this.closed = true;
    if (this.snapshotTimer) clearInterval(this.snapshotTimer);
    this.flush();
    this.snapshot();
  }
}
