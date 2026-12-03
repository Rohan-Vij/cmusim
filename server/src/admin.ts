import { createHash, timingSafeEqual } from 'node:crypto';
import fs from 'node:fs';
import type http from 'node:http';
import path from 'node:path';
import type { FenceStoreHandle } from '../keys/fence.mjs';
import { BACKUP_FILES, copyBackup, listBackups } from './backup.ts';
import type { Bans } from './bans.ts';
import type { SharedStore } from './store.ts';
import type { World } from './world.ts';

/**
 * Operator HTTP API under /admin/, for moderation and backups (docs/DEPLOY.md, "Moderation"). Every request needs
 * `Authorization: Bearer <CMUSIM_ADMIN_TOKEN>`; without a token of 16+ characters configured, /admin/ answers 404.
 * scripts/server-admin.mjs and scripts/server-backup.mjs are the clients.
 *
 *   GET  /admin/status                         players, uptime, seq, bans, daily backups
 *   GET  /admin/players                        id, uid, name, ip, position of everyone online
 *   POST /admin/kick      {id | uid | ip}      close their connections
 *   GET  /admin/bans
 *   POST /admin/ban       {ip | uid, hours?, note?}   also kicks them; no hours = until lifted
 *   POST /admin/unban     {ip | uid}
 *   GET  /admin/fence?limit=N&author=uid       recent strokes of this coat (newest last) and a per-author summary
 *   POST /admin/fence/rollback {author | since | ids}   remove an author's strokes, everything from seq `since` on,
 *                                                       or the listed stroke ids (rebuilt from the log; logged)
 *   POST /admin/fence/repaint  {base?}         wipe to a fresh coat (a new epoch; the old strokes stay in the log)
 *   GET  /admin/backup                         the persisted files (name, size, mtime) and the daily copies
 *   GET  /admin/backup/<name>                  one of them, raw (e.g. /admin/backup/fence/log.jsonl)
 *   POST /admin/backup/now                     make today's copy on the volume now
 */
export interface AdminOptions {
  token: string;
  dataDir: string | null;
  world: World;
  store: SharedStore;
  fence: FenceStoreHandle;
  bans: Bans;
  started: number;
  log: (m: string) => void;
}

const MAX_BODY = 16 * 1024;

export function createAdmin(o: AdminOptions): (req: http.IncomingMessage, res: http.ServerResponse, ip: string) => boolean {
  const enabled = o.token.length >= 16;
  const want = createHash('sha256').update(o.token).digest();
  const failures = new Map<string, { n: number; at: number }>();

  const authorized = (req: http.IncomingMessage): boolean => {
    const h = req.headers.authorization ?? '';
    const m = /^Bearer\s+(.+)$/i.exec(h);
    if (!m) return false;
    return timingSafeEqual(createHash('sha256').update(m[1].trim()).digest(), want);
  };

  const send = (res: http.ServerResponse, status: number, body: unknown) => {
    res.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' });
    res.end(JSON.stringify(body, null, 1));
  };

  const readBody = (req: http.IncomingMessage): Promise<Record<string, unknown>> => new Promise((resolve, reject) => {
    let size = 0;
    const chunks: Buffer[] = [];
    req.on('data', (c: Buffer) => {
      size += c.length;
      if (size > MAX_BODY) { reject(new Error('body too large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => {
      if (!chunks.length) { resolve({}); return; }
      try {
        const v = JSON.parse(Buffer.concat(chunks).toString('utf8'));
        resolve(v && typeof v === 'object' && !Array.isArray(v) ? v : {});
      } catch { reject(new Error('body is not JSON')); }
    });
    req.on('error', reject);
  });

  const str = (v: unknown, max = 128) => (typeof v === 'string' && v.length > 0 ? v.slice(0, max) : undefined);

  const fenceSummary = (limit: number, author?: string) => {
    const st = o.fence.state;
    const recs = o.fence.readEpoch(st.epoch);
    const removed = new Set<number>();
    for (const r of recs) if (r.t === 'rollback') for (const q of r.removed ?? []) removed.add(q);
    const authors = new Map<string, { uid: string; name?: string; strokes: number; first: number; last: number }>();
    const strokes: { q?: number; id?: string; a?: string; ts?: number; points: number }[] = [];
    for (const r of recs) {
      if (r.t !== 's' || removed.has(r.q ?? -1)) continue;
      const a = String(r.a ?? '?');
      let s = authors.get(a);
      if (!s) authors.set(a, (s = { uid: a, name: o.world.namesSeen.get(a), strokes: 0, first: r.ts ?? 0, last: 0 }));
      s.strokes++;
      s.last = r.ts ?? s.last;
      if (!author || a === author) strokes.push({ q: r.q, id: r.id, a, ts: r.ts, points: (r.p?.length ?? 0) / 2 });
    }
    return {
      epoch: st.epoch, seq: st.seq,
      authors: [...authors.values()].sort((x, y) => y.last - x.last),
      strokes: strokes.slice(-limit),
    };
  };

  const fenceOp = (op: Record<string, unknown>) => {
    const r = o.store.adminOp('fence', { ...op, token: o.token });
    return r;
  };

  const route = async (req: http.IncomingMessage, res: http.ServerResponse, url: URL) => {
    const p = url.pathname.replace(/\/+$/, '');
    const get = req.method === 'GET', post = req.method === 'POST';
    if (get && p === '/admin/status') {
      send(res, 200, {
        players: o.world.playerCount, uptime: Math.round((Date.now() - o.started) / 1000), seq: o.store.lastSeq,
        bans: o.bans.list(), backups: o.dataDir ? listBackups(o.dataDir) : [], dataDir: o.dataDir, stats: o.world.stats,
      });
      return;
    }
    if (get && p === '/admin/players') { send(res, 200, { players: o.world.adminPlayers() }); return; }
    if (post && p === '/admin/kick') {
      const b = await readBody(req);
      const id = typeof b.id === 'number' ? b.id : undefined, uid = str(b.uid), ip = str(b.ip);
      if (id == null && !uid && !ip) { send(res, 400, { error: 'give id, uid or ip' }); return; }
      const n = o.world.kickWhere((pl) => (id != null && pl.id === id) || (!!uid && pl.uid === uid) || (!!ip && pl.ip === ip));
      o.log(`admin: kick ${JSON.stringify({ id, uid, ip })} -> ${n}`);
      send(res, 200, { kicked: n });
      return;
    }
    if (get && p === '/admin/bans') { send(res, 200, o.bans.list()); return; }
    if (post && (p === '/admin/ban' || p === '/admin/unban')) {
      const b = await readBody(req);
      const uid = str(b.uid), ip = str(b.ip);
      if (!uid && !ip) { send(res, 400, { error: 'give uid or ip' }); return; }
      if (p === '/admin/unban') { send(res, 200, { lifted: o.bans.unban({ uid, ip }) }); o.log(`admin: unban ${uid ?? ''} ${ip ?? ''}`); return; }
      const hours = typeof b.hours === 'number' && b.hours > 0 ? b.hours : undefined;
      o.bans.ban({ uid, ip, hours, note: str(b.note, 200) });
      const n = o.world.kickWhere((pl) => (!!uid && pl.uid === uid) || (!!ip && pl.ip === ip), 'banned');
      o.log(`admin: ban ${uid ?? ''} ${ip ?? ''} ${hours ? `${hours} h` : 'until lifted'} (kicked ${n})`);
      send(res, 200, { banned: true, kicked: n });
      return;
    }
    if (get && p === '/admin/fence') {
      const limit = Math.max(1, Math.min(5000, Number(url.searchParams.get('limit')) || 200));
      send(res, 200, fenceSummary(limit, url.searchParams.get('author') ?? undefined));
      return;
    }
    if (post && p === '/admin/fence/rollback') {
      const b = await readBody(req);
      const op: Record<string, unknown> = { t: 'rollback' };
      if (str(b.author, 64)) op.author = str(b.author, 64);
      if (Number.isInteger(b.since)) op.since = b.since;
      if (Array.isArray(b.ids)) op.ids = b.ids.filter((s) => typeof s === 'string').slice(0, 1000);
      if (!op.author && op.since == null && !(op.ids as string[] | undefined)?.length) { send(res, 400, { error: 'give author, since or ids' }); return; }
      const r = fenceOp(op);
      o.log(`admin: fence rollback ${JSON.stringify({ author: op.author, since: op.since, ids: (op.ids as string[] | undefined)?.length })} -> ${r.ok ? `${(op.removed as number[] | undefined)?.length ?? 0} strokes removed` : r.code}`);
      send(res, r.ok ? 200 : 409, r.ok ? { removed: (op.removed as number[] | undefined)?.length ?? 0 } : { error: r.code });
      return;
    }
    if (post && p === '/admin/fence/repaint') {
      const b = await readBody(req);
      const op: Record<string, unknown> = { t: 'repaint' };
      if (b.base != null) op.base = b.base;
      const r = fenceOp(op);
      o.log(`admin: fence repaint -> ${r.ok ? `epoch ${o.fence.state.epoch}` : r.code}`);
      send(res, r.ok ? 200 : 409, r.ok ? { epoch: o.fence.state.epoch } : { error: r.code });
      return;
    }
    if (p === '/admin/backup' || p.startsWith('/admin/backup/')) {
      if (!o.dataDir) { send(res, 404, { error: 'memory-only server: nothing to back up' }); return; }
      const name = p.slice('/admin/backup/'.length);
      if (post && name === 'now') { send(res, 200, { dir: copyBackup(o.dataDir, o.store) }); return; }
      if (!get) { send(res, 405, { error: 'method' }); return; }
      if (p === '/admin/backup') {
        o.store.flush();
        const files = BACKUP_FILES.map((n) => {
          const f = path.join(o.dataDir!, n);
          if (!fs.existsSync(f)) return null;
          const s = fs.statSync(f);
          return { name: n, size: s.size, mtime: s.mtime.toISOString() };
        }).filter(Boolean);
        send(res, 200, { files, daily: listBackups(o.dataDir) });
        return;
      }
      if (!(BACKUP_FILES as readonly string[]).includes(name)) { send(res, 404, { error: 'not a backup file' }); return; }
      if (name === 'state.json') o.store.snapshot();
      else o.store.flush();
      const f = path.join(o.dataDir, name);
      if (!fs.existsSync(f)) { send(res, 404, { error: 'not written yet' }); return; }
      res.writeHead(200, { 'content-type': 'application/octet-stream', 'cache-control': 'no-store', 'content-length': fs.statSync(f).size });
      fs.createReadStream(f).pipe(res);
      return;
    }
    send(res, 404, { error: 'unknown admin route' });
  };

  return (req, res, ip) => {
    const url = new URL(req.url ?? '/', 'http://x');
    if (url.pathname !== '/admin' && !url.pathname.startsWith('/admin/')) return false;
    if (!enabled) { res.writeHead(404); res.end(); return true; }
    const now = Date.now();
    const f = failures.get(ip);
    if (f && now - f.at < 600_000 && f.n >= 20) { send(res, 429, { error: 'too many failed attempts' }); return true; }
    if (!authorized(req)) {
      const g = f && now - f.at < 600_000 ? f : { n: 0, at: now };
      g.n++;
      failures.set(ip, g);
      if (failures.size > 10_000) failures.delete(failures.keys().next().value!);
      send(res, 401, { error: 'unauthorized' });
      return true;
    }
    route(req, res, url).catch((e: Error) => { if (!res.headersSent) send(res, 400, { error: e.message }); else res.destroy(); });
    return true;
  };
}
