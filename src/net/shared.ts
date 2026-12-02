/**
 * Shared, server-authoritative key/value state (the Fence paint, buggy races, ...).
 *
 * Every key is registered on the server (server/src/keys.ts) with a validator and a reducer. Clients
 * subscribe to a key and send ops; the server validates each op, applies it, persists it when the key is
 * persistent, and broadcasts it to the key's subscribers. A key registered with `delta: true` broadcasts
 * only the op (for big values like the fence bitmap); the client then needs the same reducer, registered
 * here with `reducer(key, apply)`, to keep its copy current. Other keys carry the new value with every op.
 */
export interface SharedStateClient {
  get<T = unknown>(key: string): T | undefined;
  /** cb(value, op): called with the full value on (re)subscribe (op undefined) and after every applied op */
  subscribe(key: string, cb: (value: unknown, op?: unknown) => void): () => void;
  /** server validates + applies + broadcasts; rejections go to onReject listeners */
  send(key: string, op: unknown): void;
}

export type Reducer = (state: unknown, op: unknown) => unknown;

/** What SharedState needs from the connection. */
export interface SharedTransport {
  connected(): boolean;
  sendRaw(msg: object): void;
  /** this connection's player id as the server assigned it (null offline) */
  id?(): number | string | null;
}

/**
 * Client-side cache behind SharedStateClient. NetClient owns one and feeds it server messages; it
 * resubscribes every key after a reconnect. Offline, send() applies ops through a registered reducer
 * locally (single-player still works); without a reducer the op is dropped.
 */
export class SharedState implements SharedStateClient {
  private readonly values = new Map<string, unknown>();
  private readonly subs = new Map<string, Set<(value: unknown, op?: unknown) => void>>();
  private readonly reducers = new Map<string, Reducer>();
  private readonly rejectCbs = new Set<(key: string, code: string, req?: number) => void>();
  private nextReq = 1;
  private readonly transport: SharedTransport;

  // (no parameter properties: this file also runs under Node's type stripping in the server tests)
  constructor(transport: SharedTransport) {
    this.transport = transport;
  }

  get<T = unknown>(key: string): T | undefined {
    return this.values.get(key) as T | undefined;
  }

  /** true while the connection is up (ops go to the server; offline they reduce locally) */
  get connected(): boolean { return this.transport.connected(); }

  /** this client's id as the server knows it (the `by` the server stamps on ops), undefined offline */
  get id(): string | undefined {
    const id = this.transport.id?.();
    return id == null ? undefined : String(id);
  }

  subscribe(key: string, cb: (value: unknown, op?: unknown) => void): () => void {
    let set = this.subs.get(key);
    if (!set) {
      set = new Set();
      this.subs.set(key, set);
      if (this.transport.connected()) this.transport.sendRaw({ t: 'sub', k: key });
    }
    set.add(cb);
    if (this.values.has(key)) cb(this.values.get(key));
    return () => {
      const s = this.subs.get(key);
      if (!s) return;
      s.delete(cb);
      if (s.size === 0) {
        this.subs.delete(key);
        if (this.transport.connected()) this.transport.sendRaw({ t: 'unsub', k: key });
      }
    };
  }

  /** returns the request id when the op went to the server (a rejection names it: onReject's `req`) */
  send(key: string, op: unknown): number | undefined {
    if (this.transport.connected()) {
      const r = this.nextReq++;
      this.transport.sendRaw({ t: 'op', k: key, o: op, r });
      return r;
    }
    const reduce = this.reducers.get(key) ?? this.prefixReducer(key);
    if (!reduce) return undefined;
    const v = reduce(this.values.get(key), op);
    this.values.set(key, v);
    this.emit(key, v, op);
    return undefined;
  }

  /** Register the key's reducer (same function as the server's apply) for delta keys and offline play. */
  reducer(key: string, apply: Reducer): void {
    this.reducers.set(key, apply);
  }

  /** Listen for rejected ops: (key, code, req) with codes like 'invalid', 'rate', 'unknown-key'; req is send()'s id. */
  onReject(cb: (key: string, code: string, req?: number) => void): () => void {
    this.rejectCbs.add(cb);
    return () => this.rejectCbs.delete(cb);
  }

  // ---- called by NetClient ----

  /** After (re)connecting: subscribe every key that has listeners. */
  resubscribe(): void {
    for (const k of this.subs.keys()) this.transport.sendRaw({ t: 'sub', k });
  }

  handle(msg: { t: string; k?: string; v?: unknown; o?: unknown; c?: string; r?: number }): boolean {
    const k = msg.k;
    if (typeof k !== 'string') return false;
    if (msg.t === 'sv') {
      this.values.set(k, msg.v);
      this.emit(k, msg.v);
      return true;
    }
    if (msg.t === 'so') {
      let v: unknown;
      if ('v' in msg) v = msg.v;
      else {
        const reduce = this.reducers.get(k) ?? this.prefixReducer(k);
        v = reduce ? reduce(this.values.get(k), msg.o) : this.values.get(k);
      }
      this.values.set(k, v);
      this.emit(k, v, msg.o);
      return true;
    }
    if (msg.t === 'sr') {
      const req = typeof msg.r === 'number' ? msg.r : undefined;
      for (const cb of [...this.rejectCbs]) cb(k, msg.c ?? 'rejected', req);
      return true;
    }
    return false;
  }

  private prefixReducer(key: string): Reducer | undefined {
    for (const [pattern, r] of this.reducers) {
      if (pattern.endsWith('*') && key.startsWith(pattern.slice(0, -1))) return r;
    }
    return undefined;
  }

  private emit(key: string, v: unknown, op?: unknown) {
    const set = this.subs.get(key);
    if (set) for (const cb of [...set]) cb(v, op);
  }
}
