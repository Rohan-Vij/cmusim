/**
 * FenceSync: keeps the local paint atlas in step with shared key 'fence'.
 *
 * Every client paints the server's strokes into its "confirmed" atlas in server order, so all clients
 * (and the server's snapshot raster) hold the same image. The local player's strokes show at once as a
 * "pending" overlay drawn over the confirmed atlas until the server echoes them back, then they are
 * painted into the confirmed atlas in their server position.
 *
 * Offline (no SharedStateClient, or no 'fence' value received yet): strokes go straight into the
 * confirmed atlas. A pending stroke that is never echoed is dropped when other server traffic arrived
 * after it (the server rejected it) and kept locally when nothing did (the connection is gone).
 *
 * Only type imports: Node runs this file as is in the server tests (server/keys/fence.test.mjs).
 */
import type { BaseCoat, FenceOp, FenceSnapshot, FenceState, StrokeOp } from './core';
import type { SharedStateClient } from './iface';

export interface AtlasBackend {
  /** confirmed atlas = the base coat */
  reset(base: BaseCoat): void;
  /** confirmed atlas = the snapshot image */
  loadSnapshot(snap: FenceSnapshot, base: BaseCoat): Promise<void>;
  /** paint one stroke into the confirmed atlas */
  apply(op: StrokeOp): void;
  /** shown atlas = confirmed + these strokes on top (empty: the confirmed atlas itself) */
  setPending(ops: StrokeOp[]): void;
}

export const FENCE_KEY = 'fence';

interface Pending { op: StrokeOp; at: number; heardAfter: boolean }

export class FenceSync {
  /** true once the server's 'fence' value arrived (and until the connection is judged lost) */
  online = false;
  epoch = 0;
  rev = -1;
  base: BaseCoat;
  /** strokes painted into the confirmed atlas since the last load / repaint (ids) */
  private applied = new Set<string>();
  private lastSeq = 0;
  private pending = new Map<string, Pending>();
  private loading: Promise<void> | null = null;
  private queue: { value: unknown; op: FenceOp }[] = [];
  private unsub: (() => void) | null = null;
  /** counters for the HUD / tests */
  readonly stats = { applied: 0, echoed: 0, dropped: 0, keptOffline: 0, loads: 0, repaints: 0 };
  timeoutMs: number;
  private now: () => number;

  private backend: AtlasBackend;
  private shared: SharedStateClient | null;

  constructor(backend: AtlasBackend, shared: SharedStateClient | null, opts: { base: BaseCoat; now?: () => number; timeoutMs?: number }) {
    this.backend = backend;
    this.shared = shared;
    this.base = opts.base;
    this.now = opts.now ?? (() => performance.now());
    this.timeoutMs = opts.timeoutMs ?? 4000;
  }

  start(): void {
    this.backend.reset(this.base);
    if (!this.shared) return;
    this.unsub = this.shared.subscribe(FENCE_KEY, (value, op) => this.onMessage(value, op as FenceOp | undefined));
    const v = this.shared.get(FENCE_KEY);
    if (v) void this.load(v);
  }

  stop(): void { this.unsub?.(); this.unsub = null; }

  /** a finished local stroke (already clean and within the rate limits) */
  paint(op: StrokeOp): void {
    const sendable = this.shared && this.online && (this.shared as { connected?: boolean }).connected !== false;
    if (!sendable) {
      this.commit(op);
      return;
    }
    this.pending.set(op.id, { op, at: this.now(), heardAfter: false });
    this.showPending();
    this.shared!.send(FENCE_KEY, op);
  }

  /** a stroke still being drawn (shown as pending, not sent) */
  preview(op: StrokeOp | null): void {
    this.showPending(op);
  }

  /** call every frame or so: expires pending strokes */
  tick(): void {
    if (!this.pending.size) return;
    const t = this.now();
    let changed = false;
    for (const [id, p] of this.pending) {
      if (t - p.at < this.timeoutMs) continue;
      this.pending.delete(id);
      changed = true;
      if (p.heardAfter) { this.stats.dropped++; continue; } // the server answered others, not this: rejected
      this.online = false; // nothing came back at all: treat as offline, keep the paint locally
      this.stats.keptOffline++;
      this.commit(p.op);
    }
    if (changed) this.showPending();
  }

  get pendingCount(): number { return this.pending.size; }

  onMessage(value: unknown, op?: FenceOp): void {
    if (!op) { if (value) void this.load(value); return; }
    for (const p of this.pending.values()) p.heardAfter = true;
    if (this.loading) { this.queue.push({ value, op }); return; }
    this.handle(value, op);
  }

  private handle(value: unknown, op: FenceOp): void {
    if (op.t === 's') {
      const mine = this.pending.delete(op.id);
      if (mine) this.stats.echoed++;
      if (op.q != null) {
        if (op.q <= this.lastSeq) { if (mine) this.showPending(); return; }
        this.lastSeq = op.q;
      }
      if (this.applied.has(op.id)) { if (mine) this.showPending(); return; }
      this.commit(op);
      if (mine || this.pending.size) this.showPending();
      return;
    }
    if (op.t === 'repaint') {
      const o = op as FenceOp & { epoch?: number };
      this.epoch = o.epoch ?? this.epoch + 1;
      if (op.base) this.base = op.base;
      if (op.q != null) this.lastSeq = op.q;
      this.applied.clear();
      this.pending.clear();
      this.stats.repaints++;
      this.backend.reset(this.base);
      this.backend.setPending([]);
      return;
    }
    if (op.t === 'rollback') {
      const v = value ?? this.shared?.get(FENCE_KEY);
      if (v) void this.load(v);
    }
  }

  private commit(op: StrokeOp): void {
    this.applied.add(op.id);
    if (this.applied.size > 20000) this.applied.clear(); // ids are only needed around a reload
    this.stats.applied++;
    this.backend.apply(op);
  }

  private showPending(extra?: StrokeOp | null): void {
    const ops = [...this.pending.values()].map((p) => p.op);
    if (extra) ops.push(extra);
    this.backend.setPending(ops);
  }

  /** (re)build the confirmed atlas from a full 'fence' value: snapshot (or base coat) + the strokes after it */
  load(raw: unknown): Promise<void> {
    const v = raw as FenceState;
    if (!v || typeof v !== 'object' || v.v !== 1 || !Array.isArray(v.ops)) return Promise.resolve();
    const prev = this.loading;
    const run = (async () => {
      if (prev) await prev.catch(() => {});
      this.stats.loads++;
      this.online = true;
      this.epoch = v.epoch;
      this.rev = v.rev;
      this.base = v.base ?? this.base;
      this.applied.clear();
      if (v.snap) {
        try { await this.backend.loadSnapshot(v.snap, this.base); }
        catch (e) { console.warn('[fence] snapshot failed, showing the base coat', e); this.backend.reset(this.base); }
      } else this.backend.reset(this.base);
      this.lastSeq = v.snap?.seq ?? 0;
      for (const op of v.ops) {
        if (op.q != null && op.q <= this.lastSeq) continue;
        if (op.q != null) this.lastSeq = op.q;
        this.commit(op);
      }
      // strokes of ours the snapshot already has are echoed in it
      for (const op of v.ops) if (this.pending.delete(op.id)) this.stats.echoed++;
    })();
    this.loading = run;
    return run.finally(() => {
      if (this.loading !== run) return;
      this.loading = null;
      const q = this.queue;
      this.queue = [];
      for (const m of q) this.onMessage(m.value, m.op);
      this.showPending();
    });
  }
}
