// Operator commands for a running multiplayer server's /admin/ API (server/src/admin.ts, docs/DEPLOY.md "Moderation").
// The token comes from the environment, never the command line: CMUSIM_ADMIN_TOKEN=<token> (the value given to
// `fly secrets set`). The server is --url, default https://mp.cmusim.com (--dev = https://mp-dev.cmusim.com).
//
//   node scripts/server-admin.mjs status
//   node scripts/server-admin.mjs players                       who is online: id, uid, name, ip, position
//   node scripts/server-admin.mjs kick --id 123 | --uid u1a2b... | --ip 1.2.3.4
//   node scripts/server-admin.mjs ban --ip 1.2.3.4 [--hours 24] [--note "spam"]    (also kicks; --uid works too)
//   node scripts/server-admin.mjs unban --ip 1.2.3.4
//   node scripts/server-admin.mjs bans
//   node scripts/server-admin.mjs fence [--limit 50] [--author u1a2b...]   recent strokes + who painted how much
//   node scripts/server-admin.mjs fence-rollback --author u1a2b...          remove everything one identity painted
//   node scripts/server-admin.mjs fence-rollback --since 4812               remove every stroke from seq 4812 on
//   node scripts/server-admin.mjs fence-rollback --ids id1,id2
//   node scripts/server-admin.mjs fence-repaint                             wipe the whole Fence (a fresh coat)
const args = process.argv.slice(2);
const cmd = args[0];
const opt = (n) => { const i = args.indexOf(`--${n}`); return i >= 0 ? args[i + 1] : undefined; };
const base = (opt('url') ?? (args.includes('--dev') ? 'https://mp-dev.cmusim.com' : 'https://mp.cmusim.com')).replace(/\/+$/, '').replace(/^ws(s?):/, 'http$1:');
const token = process.env.CMUSIM_ADMIN_TOKEN;
if (!cmd || cmd === 'help' || cmd === '--help') {
  console.log((await import('node:fs')).readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n'));
  process.exit(0);
}
if (!token) { console.error('set CMUSIM_ADMIN_TOKEN in the environment'); process.exit(2); }

async function call(method, p, body) {
  const r = await fetch(base + p, {
    method, headers: { authorization: `Bearer ${token}`, ...(body ? { 'content-type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await r.text();
  if (!r.ok) { console.error(`${r.status} ${text}`); process.exit(1); }
  console.log(text);
}

const who = () => {
  const b = {};
  if (opt('id')) b.id = Number(opt('id'));
  if (opt('uid')) b.uid = opt('uid');
  if (opt('ip')) b.ip = opt('ip');
  return b;
};

switch (cmd) {
  case 'status': await call('GET', '/admin/status'); break;
  case 'players': await call('GET', '/admin/players'); break;
  case 'bans': await call('GET', '/admin/bans'); break;
  case 'kick': await call('POST', '/admin/kick', who()); break;
  case 'ban': await call('POST', '/admin/ban', { ...who(), hours: opt('hours') ? Number(opt('hours')) : undefined, note: opt('note') }); break;
  case 'unban': await call('POST', '/admin/unban', who()); break;
  case 'fence': {
    const q = new URLSearchParams();
    if (opt('limit')) q.set('limit', opt('limit'));
    if (opt('author')) q.set('author', opt('author'));
    await call('GET', `/admin/fence?${q}`);
    break;
  }
  case 'fence-rollback': {
    const b = {};
    if (opt('author')) b.author = opt('author');
    if (opt('since')) b.since = Number(opt('since'));
    if (opt('ids')) b.ids = opt('ids').split(',');
    await call('POST', '/admin/fence/rollback', b);
    break;
  }
  case 'fence-repaint': await call('POST', '/admin/fence/repaint', {}); break;
  default: console.error(`unknown command ${cmd} (try: node scripts/server-admin.mjs help)`); process.exit(2);
}
