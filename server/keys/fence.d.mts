// Types for server/keys/fence.mjs (plain ESM, run by Node as is) as the server's typecheck sees it.
import type { IncomingMessage, ServerResponse } from 'node:http';

export interface FenceStoreHandle {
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
