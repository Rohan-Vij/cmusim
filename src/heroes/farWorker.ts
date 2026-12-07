import { computeFar, type FarInput } from './far';

/**
 * Worker for the heroes' LOD2 far levels (src/heroes/far.ts computeFar): receives a hero's FarInput
 * (transferred copies), returns the far geometry's arrays (transferred). One worker, used by HeroManager.
 */
const ctx = self as unknown as {
  onmessage: ((e: MessageEvent) => void) | null;
  postMessage(message: unknown, transfer?: Transferable[]): void;
};

ctx.onmessage = (e: MessageEvent<{ id: number; input: FarInput }>) => {
  const { id, input } = e.data;
  try {
    const out = computeFar(input);
    ctx.postMessage({ id, out }, [out.position.buffer, out.normal.buffer, ...out.attrs.map((a) => a.array.buffer)] as ArrayBuffer[]);
  } catch (err) {
    ctx.postMessage({ id, error: String(err) });
  }
};
