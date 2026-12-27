import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { register as registerFence, type FenceStoreHandle } from '../keys/fence.mjs';
import { register as registerRace, registerStreet } from '../keys/race.mjs';
import type { SharedStore } from './store.ts';

/** Feature keys that keep their own files or serve HTTP (the Fence). */
export interface FeatureKeys {
  fence: FenceStoreHandle;
  /** answers the feature HTTP routes (GET /fence/atlas.png); true when it handled the request */
  handleHttp(req: import('node:http').IncomingMessage, res: import('node:http').ServerResponse): boolean;
  close(): Promise<void>;
}

/**
 * Every shared-state key the server accepts. A feature that needs shared state (the Fence, buggy races)
 * adds its registration here (or in its own file called from here):
 *
 *   store.registerKey('fence', {
 *     initial: () => ({ strokes: [] }),
 *     validate: (op, client, state) => ...,   // untrusted JSON: check every field
 *     apply: (state, op) => ...,               // also runs on replay at startup (client is null then)
 *     maxOpsPerSec: 20, persist: true, delta: true,
 *   });
 *
 * Keys are exact names or 'prefix:*' families. Unknown keys are refused.
 */
export function registerKeys(store: SharedStore, opts: { dataDir?: string | null; log?: (m: string) => void; adminToken?: string } = {}): FeatureKeys {
  // counter:<name>: a persistent integer, op { add: -10..10 }. The template for new keys, and the store's test key.
  // At most 16 names ever (they persist): an open family must not let clients mint keys without bound.
  store.registerKey<number, { add: number }>('counter:*', {
    initial: 0,
    persist: true,
    maxOpsPerSec: 10,
    maxKeys: 16,
    validate: (op) => {
      if (!op || typeof op !== 'object' || Object.keys(op).length !== 1) return false;
      const add = (op as { add?: unknown }).add;
      return typeof add === 'number' && Number.isInteger(add) && Math.abs(add) <= 10;
    },
    apply: (state, op) => state + op.add,
  });

  // race: lobbies, server-timed checkpoints, finish order, leaderboard (server/keys/race.mjs, rules in src/race/core.ts)
  registerRace(store);
  // street-race: the same for the race car's course
  registerStreet(store);

  // fence: spray paint (server/keys/fence.mjs). It persists itself under <data>/fence (log, raster, PNG snapshot);
  // memory-only servers (tests) get a throwaway directory. Strokes broadcast as deltas (the client folds them into
  // its atlas); repaint / rollback carry the whole value. Snapshots are served at /fence/atlas.png and the client
  // resolves that path against the server's address.
  const dir = opts.dataDir ? path.join(opts.dataDir, 'fence') : fs.mkdtempSync(path.join(os.tmpdir(), 'cmusim-fence-'));
  const fence = registerFence({
    registerKey: (key: string, spec: Record<string, unknown>) =>
      store.registerKey(key, { ...spec, delta: (op: { t?: string }) => op?.t === 's' } as never),
  }, { dir, snapshotUrl: '/fence/atlas.png', adminToken: opts.adminToken, log: (m: string) => opts.log?.(`fence: ${m}`) });
  return {
    fence,
    handleHttp: (req, res) => fence.handleHttp(req, res),
    close: async () => {
      await fence.close();
      if (!opts.dataDir) fs.rmSync(dir, { recursive: true, force: true });
    },
  };
}
