import fs from 'node:fs';
import path from 'node:path';
import type { SharedStore } from './store.ts';

/**
 * Everything the server persists, relative to the data directory. The admin endpoint serves exactly these
 * (GET /admin/backup/<name>) and the daily copy takes these; scripts/server-backup.mjs pulls them off the machine.
 *   state.json, events.jsonl      the shared-state snapshot and its append-only log (races, counters)
 *   fence/*                       the Fence: its own log (every stroke and admin op), snapshot image and raster
 *   bans.json                     operator bans
 */
export const BACKUP_FILES = [
  'state.json', 'events.jsonl', 'bans.json',
  'fence/meta.json', 'fence/log.jsonl', 'fence/raster.bin.gz', 'fence/atlas.png',
] as const;

const DAY = /^\d{4}-\d{2}-\d{2}$/;

/**
 * Copy every persisted file into <data>/backups/<YYYY-MM-DD>/ (UTC; an existing copy of that day is replaced).
 * The store is flushed and snapshotted first, so state.json and events.jsonl agree. Returns the directory.
 */
export function copyBackup(dataDir: string, store: SharedStore, day = new Date().toISOString().slice(0, 10)): string {
  store.flush();
  store.snapshot();
  const dir = path.join(dataDir, 'backups', day);
  const tmp = `${dir}.tmp`;
  fs.rmSync(tmp, { recursive: true, force: true });
  for (const name of BACKUP_FILES) {
    const from = path.join(dataDir, name);
    if (!fs.existsSync(from)) continue;
    fs.mkdirSync(path.dirname(path.join(tmp, name)), { recursive: true });
    fs.copyFileSync(from, path.join(tmp, name));
  }
  fs.mkdirSync(tmp, { recursive: true });
  fs.rmSync(dir, { recursive: true, force: true });
  fs.renameSync(tmp, dir);
  return dir;
}

/** the daily copies, oldest first */
export function listBackups(dataDir: string): string[] {
  const root = path.join(dataDir, 'backups');
  if (!fs.existsSync(root)) return [];
  return fs.readdirSync(root).filter((d) => DAY.test(d)).sort();
}

/**
 * One copy per UTC day on the server's own volume (checked hourly, first a minute after start), keeping `keepDays`.
 * This guards against a bad rollback or a corrupted file; it is on the same disk, so keep pulling copies off the
 * machine too (scripts/server-backup.mjs, Fly volume snapshots). keepDays <= 0 turns it off.
 */
export function startDailyBackups(o: { dataDir: string; store: SharedStore; keepDays: number; log: (m: string) => void }): () => void {
  if (o.keepDays <= 0) return () => {};
  const run = () => {
    try {
      const today = new Date().toISOString().slice(0, 10);
      const have = listBackups(o.dataDir);
      if (!have.includes(today)) o.log(`backup: ${copyBackup(o.dataDir, o.store, today)}`);
      for (const old of listBackups(o.dataDir).slice(0, -o.keepDays)) {
        fs.rmSync(path.join(o.dataDir, 'backups', old), { recursive: true, force: true });
      }
    } catch (e) {
      o.log(`backup failed: ${(e as Error).message}`);
    }
  };
  const first = setTimeout(run, 60_000);
  const hourly = setInterval(run, 3600_000);
  first.unref?.();
  hourly.unref?.();
  return () => { clearTimeout(first); clearInterval(hourly); };
}
