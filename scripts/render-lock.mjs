// Machine-wide render semaphore: at most SLOTS headless renders run at once, no matter how many agents or
// worktrees are active (the user's PC can't take more in parallel), and real-GPU benchmarks run ALONE.
//
//   node scripts/render-lock.mjs acquire <owner> [--timeout 1800]         blocks until <owner> holds a slot
//   node scripts/render-lock.mjs acquire <owner> --gpu [--timeout 1800]   exclusive: blocks until no slot is held,
//                                                                          then keeps every other acquire waiting
//   node scripts/render-lock.mjs release <owner>                           frees <owner>'s slot / exclusive lock
//   node scripts/render-lock.mjs status                                    lists the holders (and a waiting --gpu)
//
// REAL-GPU BENCHMARKS (the user's Chrome, `?bench`, fps / GPU ms of any kind) MUST use `acquire <label> --gpu`:
// a headless SwiftShader render running at the same time takes CPU, memory bandwidth and (on the iGPU laptop)
// the same shared memory as the GPU, so a plain slot is not enough for trustworthy numbers.
//
// scripts/shot.mjs, scripts/probe.mjs and scripts/counts.mjs take a plain slot automatically. Agents that drive
// Chrome must acquire before opening the tab and release right after closing it (always, even on failure).
// Re-acquiring with the same owner is a no-op (re-entrant; the exclusive holder may also take plain acquires).
// First come, first served: every waiting acquire (plain or --gpu) holds a ticket file and only the oldest live ticket may
// take the lock, so one lane's back-to-back runs can't starve another's. A ticket not refreshed for 15 s is dropped.
// CMUSIM_LOCK_FIRST=1 puts a ticket ahead of the ordinary ones (release measurements only; first come among themselves).
// A waiting --gpu acquire blocks NEW plain acquires (so a steady stream of screenshots can't starve a bench) and
// heartbeats its record; a waiter that stops heartbeating (killed) is dropped after 30 s.
// Slots older than 10 min, and an exclusive lock older than 30 min, are treated as stale (crashed holder) and freed.
// Slot count: env CMUSIM_RENDER_SLOTS (default 3 = practical max on this 8-core laptop with ~1 GB RAM per
// SwiftShader render; drop to 1 when the PC needs headroom).
//
// JS: import { acquire, release, status } from './render-lock.mjs';
//     await acquire(owner)                       plain slot (legacy form: acquire(owner, timeoutS))
//     await acquire(owner, { exclusive: true })  GPU-exclusive; options: { exclusive, timeout (s) }
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const SLOTS = Math.max(1, Number(process.env.CMUSIM_RENDER_SLOTS) || 3);
const STALE_MS = 10 * 60 * 1000;
const GPU_STALE_MS = 30 * 60 * 1000;
const WAIT_STALE_MS = 30 * 1000;
// lock directory: env CMUSIM_RENDER_LOCK_DIR (tests use a private one), default the OS temp dir
const DIR = process.env.CMUSIM_RENDER_LOCK_DIR || os.tmpdir();
const slotPath = (i) => path.join(DIR, `cmusim-render.slot${i}.lock`);
const GPU = path.join(DIR, 'cmusim-render.gpu.lock');
// legacy single-lock file from the 1-slot version: honour it as an extra occupied slot until it goes stale
const LEGACY = path.join(DIR, 'cmusim-render.lock');

function read(p) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return null; }
}
const rm = (p) => { try { fs.unlinkSync(p); } catch {} };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function holders() {
  const out = [];
  for (let i = 0; i < SLOTS; i++) { const h = read(slotPath(i)); if (h) out.push({ slot: i, ...h }); }
  const legacy = read(LEGACY);
  if (legacy) out.push({ slot: 'legacy', ...legacy });
  return out;
}

/** the exclusive (--gpu) record, if live: { owner, pid, at, state: 'waiting' | 'held' } */
function gpuHolder() {
  const g = read(GPU);
  if (!g) return null;
  const age = Date.now() - g.at;
  if ((g.state === 'waiting' && age > WAIT_STALE_MS) || age > GPU_STALE_MS) { rm(GPU); return null; }
  return g;
}

function clearStale() {
  for (const p of [...Array.from({ length: SLOTS }, (_, i) => slotPath(i)), LEGACY]) {
    const h = read(p);
    if (h && Date.now() - h.at > STALE_MS) rm(p);
  }
  gpuHolder();
}

const stamp = (owner, extra = {}) => JSON.stringify({ owner, pid: process.pid, at: Date.now(), ...extra });

// ---- the queue
const TICKET = 'cmusim-render.queue.';
const TICKET_STALE_MS = 15 * 1000;
let seq = 0;
/** take a ticket; first(): refresh it and tell whether every older ticket is gone or dead */
function ticket(owner) {
  const at = process.env.CMUSIM_LOCK_FIRST ? Date.now() - 1e12 : Date.now();
  const name = `${TICKET}${String(at).padStart(15, '0')}.${process.pid}.${seq++}.lock`, file = path.join(DIR, name);
  const write = () => fs.writeFileSync(file, stamp(owner));
  const drop = () => rm(file);
  let beat = Date.now();
  write();
  process.on('exit', drop);
  return {
    first() {
      if (Date.now() - beat > 3000 || !fs.existsSync(file)) { write(); beat = Date.now(); }
      for (const f of fs.readdirSync(DIR)) {
        if (!f.startsWith(TICKET) || f >= name) continue;
        let age = Infinity;
        try { age = Date.now() - fs.statSync(path.join(DIR, f)).mtimeMs; } catch { continue; } // just removed
        if (age < TICKET_STALE_MS) return false;
        rm(path.join(DIR, f));
      }
      return true;
    },
    done() { process.off('exit', drop); drop(); },
  };
}
const queue = () => fs.readdirSync(DIR).filter((f) => f.startsWith(TICKET)).sort().map((f) => read(path.join(DIR, f))?.owner).filter(Boolean);

async function acquireSlot(owner, timeoutS, turn) {
  const t0 = Date.now();
  let announced = false;
  for (;;) {
    clearStale();
    const g = gpuHolder();
    if (g && g.owner === owner && g.state === 'held') return true; // the exclusive holder already owns the machine
    const hs = holders();
    const mine = hs.find((h) => h.owner === owner && h.slot !== 'legacy');
    if (mine) { fs.writeFileSync(slotPath(mine.slot), stamp(owner)); return true; }
    const first = turn.first(); // also refreshes our ticket, so ask even while the gpu lock is held
    if (!g && first) {
      const capacity = SLOTS - (hs.some((h) => h.slot === 'legacy') ? 1 : 0);
      const used = hs.filter((h) => h.slot !== 'legacy').length;
      if (used < capacity) {
        for (let i = 0; i < SLOTS; i++) {
          try {
            fs.writeFileSync(slotPath(i), stamp(owner), { flag: 'wx' });
            // an exclusive acquire may have appeared between our check and the write: back off if so
            if (gpuHolder()) { rm(slotPath(i)); break; }
            return true;
          } catch (e) { if (e.code !== 'EEXIST') throw e; }
        }
      }
    }
    const who = [...hs.map((h) => h.owner), ...(g ? [`${g.owner} (gpu, ${g.state})`] : [])];
    if (!announced) { console.log(`render slots busy (${who.join(', ')}) — waiting…`); announced = true; }
    if (Date.now() - t0 > timeoutS * 1000) throw new Error(`timed out waiting for a render slot (held by ${who.join(', ')})`);
    await sleep(1000);
  }
}

async function acquireExclusive(owner, timeoutS, turn) {
  const t0 = Date.now();
  let announced = false;
  // 1. claim the exclusive record (one --gpu at a time); while we wait for slots it blocks new plain acquires
  for (;;) {
    clearStale();
    const g = gpuHolder();
    if (g && g.owner === owner) {
      if (g.state === 'held') { fs.writeFileSync(GPU, stamp(owner, { state: 'held' })); return true; }
      break;
    }
    const first = turn.first();
    if (!g && first) {
      try { fs.writeFileSync(GPU, stamp(owner, { state: 'waiting' }), { flag: 'wx' }); break; } catch (e) { if (e.code !== 'EEXIST') throw e; }
      continue;
    }
    if (!announced) { console.log(`gpu lock ${g ? `held by ${g.owner} (${g.state})` : 'free, others are ahead'} — waiting…`); announced = true; }
    if (Date.now() - t0 > timeoutS * 1000) throw new Error(`timed out waiting for the gpu lock (held by ${g?.owner ?? 'nobody; others are ahead'})`);
    await sleep(500);
  }
  // 2. wait for every slot to drain (our own slot, if any, doesn't count), heartbeating the record
  announced = false;
  try {
    for (;;) {
      clearStale();
      const busy = holders().filter((h) => h.owner !== owner);
      turn.first(); // keep the ticket alive while the slots drain
      if (!busy.length) { fs.writeFileSync(GPU, stamp(owner, { state: 'held' })); return true; }
      fs.writeFileSync(GPU, stamp(owner, { state: 'waiting' }));
      if (!announced) { console.log(`gpu lock: waiting for ${busy.map((h) => h.owner).join(', ')} to finish…`); announced = true; }
      if (Date.now() - t0 > timeoutS * 1000) throw new Error(`timed out waiting for render slots to drain (${busy.map((h) => h.owner).join(', ')})`);
      await sleep(500);
    }
  } catch (e) {
    rm(GPU);
    throw e;
  }
}

/** acquire(owner, { exclusive?, timeout? }) — or the legacy acquire(owner, timeoutS). */
export async function acquire(owner, opts = {}) {
  const o = typeof opts === 'number' ? { timeout: opts } : opts;
  const timeoutS = o.timeout ?? 1800;
  const turn = ticket(owner);
  try {
    return await (o.exclusive ? acquireExclusive(owner, timeoutS, turn) : acquireSlot(owner, timeoutS, turn));
  } finally {
    turn.done();
  }
}

export function release(owner) {
  for (let i = 0; i < SLOTS; i++) {
    const h = read(slotPath(i));
    if (h && (h.owner === owner || owner === '--force')) rm(slotPath(i));
  }
  const legacy = read(LEGACY);
  if (legacy && (legacy.owner === owner || owner === '--force')) rm(LEGACY);
  const g = read(GPU);
  if (g && (g.owner === owner || owner === '--force')) rm(GPU);
}

export function status() {
  clearStale();
  return { slots: SLOTS, holders: holders(), gpu: gpuHolder(), queue: queue() };
}

if (process.argv[1]?.replace(/\\/g, '/').endsWith('scripts/render-lock.mjs')) {
  const argv = process.argv.slice(2);
  const ti = argv.indexOf('--timeout');
  const pos = argv.filter((a, i) => !a.startsWith('--') && !(i > 0 && argv[i - 1] === '--timeout'));
  const [cmd, owner = `pid${process.pid}`] = pos;
  const exclusive = argv.includes('--gpu');
  if (cmd === 'acquire') {
    await acquire(owner, { exclusive, timeout: ti >= 0 ? Number(argv[ti + 1]) : 1800 });
    console.log(exclusive ? `gpu lock (exclusive) acquired by ${owner}` : `render slot acquired by ${owner}`);
  } else if (cmd === 'release') {
    release(argv.includes('--force') ? '--force' : owner);
    console.log(`render lock released by ${owner}`);
  } else if (cmd === 'status') {
    const s = status();
    const lines = [s.holders.length ? `${s.holders.length}/${s.slots} slots busy: ${JSON.stringify(s.holders)}` : `slots free (${s.slots})`];
    if (s.gpu) lines.push(`gpu: ${s.gpu.owner} ${s.gpu.state} since ${new Date(s.gpu.at).toISOString()}`);
    if (s.queue.length) lines.push(`queue: ${s.queue.join(', ')}`);
    console.log(lines.join('\n'));
  } else { console.log('usage: render-lock.mjs acquire <owner> [--gpu] [--timeout s] | release <owner> | status'); process.exit(2); }
}
