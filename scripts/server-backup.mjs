// Pull a backup of a running multiplayer server's persisted files through its /admin/backup API
// (server/src/admin.ts, server/src/backup.ts; docs/DEPLOY.md "Backups"):
//
//   CMUSIM_ADMIN_TOKEN=<token> node scripts/server-backup.mjs [--url https://mp.cmusim.com | --dev] [--out backups]
//
// Writes <out>/<host>/<UTC timestamp>/{state.json, events.jsonl, bans.json, fence/...} and prints the directory.
// Run it nightly from any machine (Task Scheduler, cron, a CI schedule); the server also keeps its own daily copies
// on the volume (<data>/backups, CMUSIM_BACKUP_DAYS) and Fly snapshots the volume daily.
// Restore: stop the machine, put the files back under /data (fly ssh sftp shell, `put`), start it.
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const opt = (n) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : undefined; };
const base = (opt('url') ?? (args.includes('--dev') ? 'https://mp-dev.cmusim.com' : 'https://mp.cmusim.com')).replace(/\/+$/, '').replace(/^ws(s?):/, 'http$1:');
const outRoot = opt('out') ?? 'backups';
const token = process.env.CMUSIM_ADMIN_TOKEN;
if (!token) { console.error('set CMUSIM_ADMIN_TOKEN in the environment'); process.exit(2); }
const headers = { authorization: `Bearer ${token}` };

const list = await fetch(`${base}/admin/backup`, { headers });
if (!list.ok) { console.error(`${list.status} ${await list.text()}`); process.exit(1); }
const { files } = await list.json();
const dir = path.join(outRoot, new URL(base).host, new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19));
let bytes = 0;
for (const f of files) {
  const r = await fetch(`${base}/admin/backup/${f.name}`, { headers });
  if (!r.ok) { console.error(`${f.name}: ${r.status} ${await r.text()}`); process.exit(1); }
  const buf = Buffer.from(await r.arrayBuffer());
  const to = path.join(dir, f.name);
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.writeFileSync(to, buf);
  bytes += buf.length;
}
console.log(JSON.stringify({ dir, files: files.length, bytes }));
