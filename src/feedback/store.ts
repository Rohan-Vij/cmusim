import { foldLines, type FeedbackTag } from './types';

/**
 * Tag persistence, three ways:
 *   1. localStorage (`cmusim:feedback`), always, wrapped in try/catch (private windows, quota)
 *   2. the dev server endpoint `/__cmusim/feedback` (scripts/vite-feedback.mjs, `npm run dev` / `vite preview`),
 *      which appends JSONL to <main checkout>/data/feedback/feedback.jsonl and writes thumbs/<id>.jpg
 *   3. a JSON download of every tag when the endpoint is unreachable (static hosting) or on request
 * Tags that did not reach the server keep `synced: false` and are retried on the next save or load.
 */

export const ENDPOINT = '/__cmusim/feedback';
const KEY = 'cmusim:feedback';

export class FeedbackStore {
  tags: FeedbackTag[] = [];
  /** null until the first request answered; false when there is no dev endpoint */
  serverOk: boolean | null = null;
  file: string | null = null;
  private readonly listeners = new Set<() => void>();

  constructor() {
    this.tags = this.readLocal();
  }

  onChange(fn: () => void) { this.listeners.add(fn); return () => this.listeners.delete(fn); }
  private emit() { for (const f of this.listeners) f(); }

  private readLocal(): FeedbackTag[] {
    try {
      const raw = localStorage.getItem(KEY);
      const v = raw ? JSON.parse(raw) : [];
      return Array.isArray(v) ? v : [];
    } catch { return []; }
  }

  private writeLocal() {
    let tags = this.tags;
    for (let attempt = 0; attempt < 4; attempt++) {
      try {
        localStorage.setItem(KEY, JSON.stringify(tags));
        return;
      } catch {
        // over quota: drop thumbnails of synced tags (they are on disk), then of the oldest half
        tags = tags.map((t, i) => (attempt === 0 ? (t.synced ? { ...t, thumbnail: null } : t) : i < tags.length / 2 ** (attempt - 1) ? { ...t, thumbnail: null } : t));
      }
    }
  }

  /** Merge the server's tags (disk is the source of truth for synced tags), then push unsynced local ones. */
  async load(): Promise<void> {
    try {
      const r = await fetch(ENDPOINT, { headers: { accept: 'application/json' } });
      if (!r.ok) throw new Error(String(r.status));
      const body = (await r.json()) as { file?: string; tags?: FeedbackTag[] };
      this.serverOk = true;
      this.file = body.file ?? null;
      const server = new Map((body.tags ?? []).map((t) => [t.id, t]));
      const merged: FeedbackTag[] = [];
      for (const t of this.tags) {
        const s = server.get(t.id);
        if (s) { merged.push({ ...s, thumbnail: t.thumbnail ?? s.thumbnail, synced: true }); server.delete(t.id); }
        else if (t.synced === false) merged.push(t); // made offline: still to send
        // synced locally but gone from disk: deleted elsewhere
      }
      for (const s of server.values()) merged.push({ ...s, synced: true });
      merged.sort((a, b) => a.time.localeCompare(b.time));
      this.tags = merged;
      this.writeLocal();
      this.emit();
      for (const t of merged.filter((x) => x.synced === false)) await this.post({ op: 'save', ...t });
    } catch {
      this.serverOk = false;
      this.emit();
    }
  }

  private async post(body: Record<string, unknown>): Promise<boolean> {
    try {
      const r = await fetch(ENDPOINT, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const res = (await r.json()) as { ok?: boolean; file?: string };
      this.serverOk = true;
      if (res.file) this.file = res.file;
      if (body.op === 'save' && typeof body.id === 'string') {
        const t = this.tags.find((x) => x.id === body.id);
        if (t) { t.synced = true; this.writeLocal(); }
      }
      return true;
    } catch {
      this.serverOk = false;
      return false;
    }
  }

  /** Save (create or replace) a tag. Resolves true when the dev server stored it. */
  async save(tag: FeedbackTag): Promise<boolean> {
    tag.synced = false;
    const i = this.tags.findIndex((t) => t.id === tag.id);
    if (i >= 0) this.tags[i] = tag; else this.tags.push(tag);
    this.writeLocal();
    this.emit();
    const { synced: _s, status: _st, resolution: _r, ...line } = tag;
    void _s; void _st; void _r;
    const ok = await this.post({ op: 'save', ...line });
    this.emit();
    return ok;
  }

  async remove(id: string): Promise<boolean> {
    this.tags = this.tags.filter((t) => t.id !== id);
    this.writeLocal();
    this.emit();
    const ok = await this.post({ op: 'delete', id, time: new Date().toISOString() });
    this.emit();
    return ok;
  }

  /** Download every tag as JSONL in the on-disk format (the fallback when there is no dev server). */
  download() {
    const lines = this.tags.map((t) => { const { synced: _s, ...rest } = t; void _s; return JSON.stringify({ op: 'save', ...rest }); }).join('\n') + '\n';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([lines], { type: 'application/x-ndjson' }));
    a.download = `cmusim-feedback-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.jsonl`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
}

export { foldLines };
