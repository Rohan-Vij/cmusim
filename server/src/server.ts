import http from 'node:http';
import { WebSocketServer } from 'ws';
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
  /** allowed Origin headers (browser clients); empty = any */
  origins?: string[];
  /** take the client IP from X-Forwarded-For (only behind a trusted proxy) */
  trustProxy?: boolean;
  /** state.json snapshot period (ms), default 5000 */
  snapshotEveryMs?: number;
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
  const features = registerKeys(store, { dataDir: opts.dataDir, log });
  const loaded = store.load();
  if (opts.dataDir) log(`store: ${loaded.keys} keys from the snapshot, ${loaded.replayed} events replayed (seq ${store.lastSeq})`);
  const world = new World(store, opts);
  const maxPerIp = opts.maxPerIp ?? 8;
  const perIp = new Map<string, number>();
  const started = Date.now();

  const httpServer = http.createServer((req, res) => {
    if (req.url === '/health') {
      res.writeHead(200, { 'content-type': 'application/json', 'access-control-allow-origin': '*' });
      res.end(JSON.stringify({ ok: true, players: world.playerCount, uptime: Math.round((Date.now() - started) / 1000), seq: store.lastSeq }));
      return;
    }
    if (features.handleHttp(req, res)) return;
    res.writeHead(200, { 'content-type': 'text/plain' });
    res.end('cmusim multiplayer server: connect with a WebSocket\n');
  });

  const wss = new WebSocketServer({
    server: httpServer,
    maxPayload: world.opts.maxMessage,
    perMessageDeflate: false, // small, frequent messages: compression costs more CPU than it saves
    verifyClient: (info: { origin: string; req: http.IncomingMessage }) => {
      if (opts.origins?.length && !opts.origins.includes(info.origin)) return false;
      return (perIp.get(clientIp(info.req, opts.trustProxy)) ?? 0) < maxPerIp;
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
      world.close();
      store.close();
      for (const ws of wss.clients) ws.terminate();
      wss.close();
      httpServer.close(() => { void features.close().finally(resolve); });
      httpServer.closeAllConnections?.();
    })),
  };
}

function clientIp(req: http.IncomingMessage, trustProxy?: boolean): string {
  if (trustProxy) {
    const xff = req.headers['x-forwarded-for'];
    const first = (Array.isArray(xff) ? xff[0] : xff)?.split(',')[0]?.trim();
    if (first) return first;
  }
  return req.socket.remoteAddress ?? '?';
}
