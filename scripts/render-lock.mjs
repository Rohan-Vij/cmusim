// Machine-wide render lock: only ONE headless render / real-GPU benchmark runs at a time,
// no matter how many agents or worktrees are active (the user's PC can't take parallel renders).
//
//   node scripts/render-lock.mjs acquire <owner> [--timeout 1800]   blocks until the lock is ours
//   node scripts/render-lock.mjs release <owner>
//   node scripts/render-lock.mjs status
//
// scripts/shot.mjs takes the lock automatically. Agents that drive Chrome for a benchmark must
// acquire before opening the tab and release right after closing it. Locks older than 10 min
// (crashed holder) are treated as stale and broken.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const LOCK = path.join(os.tmpdir(), 'cmusim-render.lock');
const STALE_MS = 10 * 60 * 1000;

function read() {
  try { return JSON.parse(fs.readFileSync(LOCK, 'utf8')); } catch { return null; }
}

export async function acquire(owner, timeoutS = 1800) {
  const t0 = Date.now();
  let announced = false;
  for (;;) {
    try {
      fs.writeFileSync(LOCK, JSON.stringify({ owner, pid: process.pid, at: Date.now() }), { flag: 'wx' });
      return true;
    } catch (e) {
      if (e.code !== 'EEXIST') throw e;
      const cur = read();
      if (cur && cur.owner === owner) { fs.writeFileSync(LOCK, JSON.stringify({ ...cur, at: Date.now() })); return true; }
      if (!cur || Date.now() - cur.at > STALE_MS) { try { fs.unlinkSync(LOCK); } catch {} continue; }
      if (!announced) { console.log(`render lock held by "${cur.owner}" — waiting…`); announced = true; }
      if (Date.now() - t0 > timeoutS * 1000) throw new Error(`timed out waiting for render lock (held by ${cur.owner})`);
      await new Promise((r) => setTimeout(r, 1500));
    }
  }
}

export function release(owner) {
  const cur = read();
  if (cur && (cur.owner === owner || owner === '--force')) fs.unlinkSync(LOCK);
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, '/').replace(/^([A-Za-z]):/, '/$1:')}` || process.argv[1]?.endsWith('render-lock.mjs')) {
  const [cmd, owner = `pid${process.pid}`] = process.argv.slice(2);
  const ti = process.argv.indexOf('--timeout');
  if (cmd === 'acquire') { await acquire(owner, ti > 0 ? Number(process.argv[ti + 1]) : 1800); console.log(`render lock acquired by ${owner}`); }
  else if (cmd === 'release') { release(owner); console.log(`render lock released by ${owner}`); }
  else if (cmd === 'status') console.log(read() ? JSON.stringify(read()) : 'free');
  else { console.log('usage: render-lock.mjs acquire|release|status <owner>'); process.exit(2); }
}
