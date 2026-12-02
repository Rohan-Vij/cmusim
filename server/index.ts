/**
 * CMU Sim multiplayer server.
 *
 *   npm run server                     (from the repo root; installs server deps on first run)
 *   node server/index.ts --port 8787 --data server/data
 *
 * Options (flag or environment variable):
 *   --port / PORT                 default 8787 (0 = any free port)
 *   --host / HOST                 default 0.0.0.0
 *   --data / CMUSIM_DATA          state.json + events.jsonl directory, default server/data; "none" = memory only
 *   --max-players / MAX_PLAYERS   default 64
 *   --max-per-ip / MAX_PER_IP     default 8
 *   --origins / CMUSIM_ORIGINS    comma-separated allowed Origin headers, default any
 *   --trust-proxy / TRUST_PROXY   read the client IP from X-Forwarded-For
 *   --snapshot-ms / CMUSIM_SNAPSHOT_MS   state.json snapshot period, default 5000
 *   --member-grace-ms / CMUSIM_MEMBER_GRACE_MS   a racer away this long leaves its race, default 30000
 *   --quiet                       no join/leave lines
 *
 * Prints one JSON line {"listening": <port>} once ready (scripts and tests read it).
 */
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { startServer } from './src/server.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const { values: a } = parseArgs({
  options: {
    port: { type: 'string' },
    host: { type: 'string' },
    data: { type: 'string' },
    'max-players': { type: 'string' },
    'max-per-ip': { type: 'string' },
    origins: { type: 'string' },
    'trust-proxy': { type: 'boolean' },
    'snapshot-ms': { type: 'string' },
    'member-grace-ms': { type: 'string' },
    quiet: { type: 'boolean' },
  },
  allowPositionals: false,
});
const env = process.env;
const num = (v: string | undefined, d: number) => (v != null && v !== '' && Number.isFinite(Number(v)) ? Number(v) : d);
const dataArg = a.data ?? env.CMUSIM_DATA ?? path.join(here, 'data');
const quiet = a.quiet ?? false;
const log = (m: string) => { if (!quiet) console.log(`${new Date().toISOString()} ${m}`); };

const server = await startServer({
  port: num(a.port ?? env.PORT, 8787),
  host: a.host ?? env.HOST ?? '0.0.0.0',
  dataDir: dataArg === 'none' ? null : path.resolve(dataArg),
  maxPlayers: num(a['max-players'] ?? env.MAX_PLAYERS, 64),
  maxPerIp: num(a['max-per-ip'] ?? env.MAX_PER_IP, 8),
  origins: (a.origins ?? env.CMUSIM_ORIGINS ?? '').split(',').map((s) => s.trim()).filter(Boolean),
  trustProxy: a['trust-proxy'] ?? env.TRUST_PROXY === '1',
  snapshotEveryMs: num(a['snapshot-ms'] ?? env.CMUSIM_SNAPSHOT_MS, 5000),
  memberGraceMs: num(a['member-grace-ms'] ?? env.CMUSIM_MEMBER_GRACE_MS, 30000),
  log,
});
console.log(JSON.stringify({ listening: server.port }));
log(`cmusim server on ws://localhost:${server.port} (data: ${dataArg === 'none' ? 'memory only' : path.resolve(dataArg)})`);

let stopping = false;
const stop = (sig: string) => {
  if (stopping) return;
  stopping = true;
  log(`${sig}: saving state and closing`);
  void server.close().then(() => process.exit(0));
  setTimeout(() => process.exit(0), 3000).unref();
};
for (const sig of ['SIGINT', 'SIGTERM', 'SIGBREAK', 'SIGHUP'] as const) process.on(sig, () => stop(sig));
