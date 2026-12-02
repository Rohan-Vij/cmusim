// Types for server/keys/fence.mjs (plain ESM, run by Node as is) as the server's typecheck sees it.
import type { IncomingMessage, ServerResponse } from 'node:http';

/** one record of the fence log: a stroke ({t: 's', id, p, a: author uid, ts, q}) or an admin op */
export interface FenceLogOp { t: string; id?: string; p?: number[]; a?: string; ts?: number; q?: number; removed?: number[]; [k: string]: unknown }

export interface FenceStoreHandle {
  /** the live state: epoch (bumped by a repaint) and the last sequence number */
  readonly state: { epoch: number; seq: number };
  /** every log record of an epoch, oldest first (reads log.jsonl) */
  readEpoch(epoch: number): FenceLogOp[];
  handleHttp(req: IncomingMessage, res: ServerResponse): boolean;
  close(): Promise<void>;
}

export interface FenceRegistry {
  registerKey(key: string, spec: Record<string, unknown>): void;
}

export function register(registry: FenceRegistry, opts?: {
  dir?: string; snapshotUrl?: string; adminToken?: string; log?: (msg: string) => void;
}): FenceStoreHandle;
export default register;
