// Machine-wide render semaphore: at most SLOTS headless renders / real-GPU benchmarks run at once,
// no matter how many agents or worktrees are active (the user's PC can't take more in parallel).
//
//   node scripts/render-lock.mjs acquire <owner> [--timeout 1800]   blocks until <owner> holds a slot
//   node scripts/render-lock.mjs release <owner>
//   node scripts/render-lock.mjs status
//
// scripts/shot.mjs takes a slot automatically. Agents that drive Chrome for a benchmark/survey must
// acquire before opening the tab and release right after closing it. Re-acquiring with the same owner
// is a no-op (re-entrant). Slots older than 10 min (crashed holder) are treated as stale and freed.
// Slot count: env CMUSIM_RENDER_SLOTS (default 3 = practical max on this 8-core laptop with ~1 GB RAM per SwiftShader render; drop to 1 when the PC needs headroom).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const SLOTS = Math.max(1, Number(process.env.CMUSIM_RENDER_SLOTS) || 3);
const STALE_MS = 10 * 60 * 1000;
const slotPath = (i) => path.join(os.tmpdir(), `cmusim-render.slot${i}.lock`);
// legacy single-lock file from the 1-slot version: honour it as an extra occupied slot until it goes stale
const LEGACY = path.join(os.tmpdir(), 'cmusim-render.lock');

function read(p) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return null; }
}

function holders() {
  const out = [];
  for (let i = 0; i < SLOTS; i++) { const h = read(slotPath(i)); if (h) out.push({ slot: i, ...h }); }
  const legacy = read(LEGACY);
  if (legacy) out.push({ slot: 'legacy', ...legacy });
  return out;
}

function clearStale() {
  for (const p of [...Array.from({ length: SLOTS }, (_, i) => slotPath(i)), LEGACY]) {
    const h = read(p);
    if (h && Date.now() - h.at > STALE_MS) { try { fs.unlinkSync(p); } catch {} }
  }
}

export async function acquire(owner, timeoutS = 1800) {
  const t0 = Date.now();
  let announced = false;
  for (;;) {
    clearStale();
    const hs = holders();
    const mine = hs.find((h) => h.owner === owner && h.slot !== 'legacy');
    if (mine) { fs.writeFileSync(slotPath(mine.slot), JSON.stringify({ owner, pid: process.pid, at: Date.now() })); return true; }
    const capacity = SLOTS - (hs.some((h) => h.slot === 'legacy') ? 1 : 0);
    const used = hs.filter((h) => h.slot !== 'legacy').length;
    if (used < capacity) {
      for (let i = 0; i < SLOTS; i++) {
        try {
          fs.writeFileSync(slotPath(i), JSON.stringify({ owner, pid: process.pid, at: Date.now() }), { flag: 'wx' });
          return true;
        } catch (e) { if (e.code !== 'EEXIST') throw e; }
      }
    }
    if (!announced) { console.log(`render slots busy (${hs.map((h) => h.owner).join(', ')}) — waiting…`); announced = true; }
    if (Date.now() - t0 > timeoutS * 1000) throw new Error(`timed out waiting for a render slot (held by ${hs.map((h) => h.owner).join(', ')})`);
    await new Promise((r) => setTimeout(r, 1500));
  }
}

export function release(owner) {
  for (let i = 0; i < SLOTS; i++) {
    const h = read(slotPath(i));
    if (h && (h.owner === owner || owner === '--force')) { try { fs.unlinkSync(slotPath(i)); } catch {} }
  }
  const legacy = read(LEGACY);
  if (legacy && (legacy.owner === owner || owner === '--force')) { try { fs.unlinkSync(LEGACY); } catch {} }
}

if (process.argv[1]?.replace(/\\/g, '/').endsWith('scripts/render-lock.mjs')) {
  const [cmd, owner = `pid${process.pid}`] = process.argv.slice(2);
  const ti = process.argv.indexOf('--timeout');
  if (cmd === 'acquire') { await acquire(owner, ti > 0 ? Number(process.argv[ti + 1]) : 1800); console.log(`render slot acquired by ${owner}`); }
  else if (cmd === 'release') { release(owner); console.log(`render slot released by ${owner}`); }
  else if (cmd === 'status') { const hs = holders(); console.log(hs.length ? `${hs.length}/${SLOTS} busy: ${JSON.stringify(hs)}` : `free (${SLOTS} slots)`); }
  else { console.log('usage: render-lock.mjs acquire|release|status <owner>'); process.exit(2); }
}
