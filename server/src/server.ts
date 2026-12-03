import fs from 'node:fs';
import http from 'node:http';
import { WebSocketServer } from 'ws';
import { makeNameFilter } from '../../src/net/nameFilter.ts';
import { createAdmin } from './admin.ts';
import { startDailyBackups } from './backup.ts';
import { Bans } from './bans.ts';
import { registerKeys } from './keys.ts';
import { SharedStore } from './store.ts';
import { World, type WorldOptions } from './world.ts';

export interface ServerOptions extends Partial<WorldOptions> {
  port: number;
  host?: string;
  /** directory for state.json + events.jsonl; null keeps everything in memory */
  dataDir: string | null;
  /** max simultaneous connections per IP */
  maxPerIp?: number;
  /** allowed Origin headers (browser clients); empty = any. `*` matches within one DNS label: https://cmusim-dev.*.workers.dev */
  origins?: string[];
  /** take the client IP from Fly-Client-IP / the last X-Forwarded-For hop (only behind a trusted proxy) */
  trustProxy?: boolean;
  /** state.json snapshot period (ms), default 5000 */
  snapshotEveryMs?: number;
  /** operator token for /admin/ and the Fence's admin ops (>= 16 chars; empty = both disabled) */
  adminToken?: string;
  /** daily copies kept in <data>/backups (0 = none), default 7 */
  backupDays?: number;
  /** display-name word list (JSON, see src/net/nameFilter.ts); default data/name_filter.json, null = no filter */
  nameFilterFile?: string | null;
}

const NAME_FILTER = new URL('../../data/name_filter.json', import.meta.url);

/** Origin allow-list check; null when every origin is allowed. Entries may use `*` for one DNS label. */
export function originMatcher(list: string[] | undefined): ((origin: string | undefined) => boolean) | null {
  if (!list?.length) return null;
  const exact = new Set<string>();
  const patterns: RegExp[] = [];
  for (const raw of list) {
    const e = raw.trim().replace(/\/+$/, '').toLowerCase();
    if (!e) continue;
    if (e.includes('*')) patterns.push(new RegExp(`^${e.split('*').map((s) => s.replace(/[.?+^$()[\]{}|\\]/g, '\\$&')).join('[a-z0-9-]+')}$`));
    else exact.add(e);
  }
  return (origin) => {
    if (!origin) return false;
    const o = origin.toLowerCase();
    return exact.has(o) || patterns.some((r) => r.test(o));
  };
}

export interface RunningServer {
  port: number;
  world: World;
  store: SharedStore;
  close(): Promise<void>;
}

/**
 * HTTP server with the WebSocket endpoint (any path) and GET /health. One World room for now; a router
 * could pick a World per connection later (shards).
 */
export async function startServer(opts: ServerOptions): Promise<RunningServer> {
  const log = opts.log ?? (() => {});
  const store = new SharedStore({ dir: opts.dataDir, log, snapshotEveryMs: opts.snapshotEveryMs });
  const adminToken = opts.adminToken ?? '';
  const features = registerKeys(store, { dataDir: opts.dataDir, log, adminToken: adminToken || undefined });
  const loaded = store.load();
  if (opts.dataDir) log(`store: ${loaded.keys} keys from the snapshot, ${loaded.replayed} events replayed (seq ${store.lastSeq})`);
  const bans = new Bans(opts.dataDir);
  const filterFile = opts.nameFilterFile === undefined ? NAME_FILTER : opts.nameFilterFile;
  const nameBlocked = filterFile ? makeNameFilter(JSON.parse(fs.readFileSync(filterFile, 'utf8'))) : undefined;
  const world = new World(store, { ...opts, nameBlocked, uidBanned: (uid) => bans.uidBanned(uid) });
  const maxPerIp = opts.maxPerIp ?? 8;
  const perIp = new Map<string, number>();
  const started = Date.now();
  const originOk = originMatcher(opts.origins);
  const admin = createAdmin({ token: adminToken, dataDir: opts.dataDir, world, store, fence: features.fence, bans, started, log });
  const stopBackups = opts.dataDir
    ? startDailyBackups({ dataDir: opts.dataDir, store, keepDays: opts.backupDays ?? 7, log })
    : () => {};

  const httpServer = http.createServer((req, res) => {
    if (req.url === '/health') {
      res.writeHead(200, { 'content-type': 'application/json', 'access-control-allow-origin': '*' });
      res.end(JSON.stringify({ ok: true, players: world.playerCount, uptime: Math.round((Date.now() - started) / 1000), seq: store.lastSeq }));
      return;
    }
    if (admin(req, res, clientIp(req, opts.trustProxy))) return;
    if (features.handleHttp(req, res)) return;
    res.writeHead(200, { 'content-type': 'text/plain' });
    res.end('cmusim multiplayer server: connect with a WebSocket\n');
  });

  const wss = new WebSocketServer({
    server: httpServer,
    maxPayload: world.opts.maxMessage,
    perMessageDeflate: false, // small, frequent messages: compression costs more CPU than it saves
    verifyClient: (info: { origin: string; req: http.IncomingMessage }) => {
      if (originOk && !originOk(info.origin)) return false;
      const ip = clientIp(info.req, opts.trustProxy);
      if (bans.ipBanned(ip)) return false;
      return (perIp.get(ip) ?? 0) < maxPerIp;
    },
  });
  wss.on('connection', (ws, req) => {
    const ip = clientIp(req, opts.trustProxy);
    perIp.set(ip, (perIp.get(ip) ?? 0) + 1);
    ws.on('close', () => {
      const n = (perIp.get(ip) ?? 1) - 1;
      if (n <= 0) perIp.delete(ip); else perIp.set(ip, n);
    });
    world.accept(ws, ip);
  });

  await new Promise<void>((resolve, reject) => {
    httpServer.once('error', reject);
    httpServer.listen(opts.port, opts.host ?? '0.0.0.0', () => resolve());
  });
  const addr = httpServer.address();
  const port = typeof addr === 'object' && addr ? addr.port : opts.port;

  let closing: Promise<void> | null = null;
  return {
    port, world, store,
    close: () => (closing ??= new Promise<void>((resolve) => {
      stopBackups();
      world.close();
      store.close();
      for (const ws of wss.clients) ws.terminate();
      wss.close();
      httpServer.close(() => { void features.close().finally(resolve); });
      httpServer.closeAllConnections?.();
    })),
  };
}

/**
 * The client's IP. Behind a proxy (trustProxy): Fly's Fly-Client-IP when present, else the last X-Forwarded-For
 * hop, the one the proxy itself appended (earlier entries come from the client and can be forged).
 */
export function clientIp(req: http.IncomingMessage, trustProxy?: boolean): string {
  if (trustProxy) {
    const fly = req.headers['fly-client-ip'];
    const f = (Array.isArray(fly) ? fly[0] : fly)?.trim();
    if (f) return f;
    const xff = req.headers['x-forwarded-for'];
    const last = (Array.isArray(xff) ? xff.join(',') : xff)?.split(',').map((s) => s.trim()).filter(Boolean).pop();
    if (last) return last;
  }
  return req.socket.remoteAddress ?? '?';
}
