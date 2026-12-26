import { loadBounce } from './bounceLoad';

/** Fetches and unpacks the bounced-light grid off the main thread (src/render/bounce.ts). */
const scope = self as unknown as { onmessage: (e: MessageEvent<string>) => void; postMessage(m: unknown, transfer?: Transferable[]): void };
scope.onmessage = async ({ data: url }) => {
  try {
    const r = await loadBounce(url);
    scope.postMessage(r, [r.vis.buffer, r.data.sky.buffer, r.data.red.buffer, r.data.blue.buffer, r.data.sun.buffer]);
  } catch (e) { scope.postMessage({ error: String(e) }); }
};
