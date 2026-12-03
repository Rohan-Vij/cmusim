import fs from 'node:fs';
import path from 'node:path';

export interface Ban { until: number | null; note?: string; at: number }
interface BanFile { ips: Record<string, Ban>; uids: Record<string, Ban> }

/**
 * Operator bans (server/src/admin.ts): by IP (refused at the WebSocket upgrade) or by identity (refused at hello;
 * weaker, a new tab gets a new identity). Persisted in <data>/bans.json; memory only without a data directory.
 * A ban has an optional end (`until`, epoch ms); expired bans are dropped when read.
 */
export class Bans {
  private data: BanFile = { ips: {}, uids: {} };
  private readonly file: string | null;

  constructor(dataDir: string | null) {
    this.file = dataDir ? path.join(dataDir, 'bans.json') : null;
    if (this.file && fs.existsSync(this.file)) {
      try {
        const d = JSON.parse(fs.readFileSync(this.file, 'utf8')) as Partial<BanFile>;
        this.data = { ips: d.ips ?? {}, uids: d.uids ?? {} };
      } catch { /* unreadable: start empty, the next write replaces it */ }
    }
  }

  private live(map: Record<string, Ban>, k: string): boolean {
    const b = map[k];
    if (!b) return false;
    if (b.until != null && b.until < Date.now()) { delete map[k]; return false; }
    return true;
  }

  ipBanned(ip: string): boolean { return this.live(this.data.ips, ip); }
  uidBanned(uid: string): boolean { return this.live(this.data.uids, uid); }

  ban(o: { ip?: string; uid?: string; hours?: number; note?: string }): void {
    const b: Ban = { at: Date.now(), until: o.hours && o.hours > 0 ? Date.now() + o.hours * 3600_000 : null };
    if (o.note) b.note = String(o.note).slice(0, 200);
    if (o.ip) this.data.ips[o.ip] = b;
    if (o.uid) this.data.uids[o.uid] = b;
    this.save();
  }

  unban(o: { ip?: string; uid?: string }): boolean {
    const had = (o.ip != null && o.ip in this.data.ips) || (o.uid != null && o.uid in this.data.uids);
    if (o.ip) delete this.data.ips[o.ip];
    if (o.uid) delete this.data.uids[o.uid];
    this.save();
    return had;
  }

  list(): BanFile {
    for (const k of Object.keys(this.data.ips)) this.live(this.data.ips, k);
    for (const k of Object.keys(this.data.uids)) this.live(this.data.uids, k);
    return this.data;
  }

  private save() {
    if (!this.file) return;
    const tmp = `${this.file}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(this.data, null, 1));
    fs.renameSync(tmp, this.file);
  }
}
